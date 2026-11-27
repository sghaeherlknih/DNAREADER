"""Referenzpanel passend zum eigenen Chip: Aus dem 1000-Genomes-Panel werden die SNPs
herausgezogen, die auch in der eingelesenen Datei vorkommen (PLINK-bed-Format), und die
eigenen Genotypen werden darauf ausgerichtet."""

from pathlib import Path

import numpy as np

from . import config, store
from .refdata import kgp

NAME = "chip"
# .bed: 2 Bit je Person; Wert 0 = zwei A1-Allele, 1 = fehlt, 2 = eines, 3 = keines.
# plink2 schreibt das Alt-Allel als A1, die Tabelle liefert also Alt-Allel-Zahlen.
_DECODE = np.array([2, -1, 1, 0], dtype=np.int8)
_LOOKUP = np.array(
    [[_DECODE[(byte >> shift) & 3] for shift in (0, 2, 4, 6)] for byte in range(256)],
    dtype=np.int8,
)


def chip_dir() -> Path:
    return config.work_dir()


def prefix() -> Path:
    return chip_dir() / NAME


def chip_fingerprint(con) -> str:
    """Kennung der autosomalen SNP-Positionen der eingelesenen Datei. Das Panel hängt nur
    von den Positionen ab: Dateien vom selben Chip teilen sich ein Panel."""
    n, mix = con.execute(
        """SELECT count(*), bit_xor(hash(chrom, pos)) FROM genotypes
           WHERE chrom IN (SELECT unnest(?))""",
        [config.AUTOSOMES],
    ).fetchone()
    return f"{n}:{mix}"


def built_for(con) -> bool:
    """Passt das gebaute Panel zur aktuell eingelesenen Datei?"""
    meta = store.get_meta(con, "panel")
    return bool(
        meta and store.has_genotypes(con) and meta.get("fingerprint") == chip_fingerprint(con)
        and prefix().with_suffix(".bed").exists() and store.has_table(con, "panel_bim")
    )


def build(con, log=print) -> dict:
    """Zieht die Chip-SNPs (Autosomen) aus dem 1000-Genomes-Panel."""
    if not kgp.available():
        raise RuntimeError("Referenzpanel fehlt – zuerst 'dnareader fetch-reference' ausführen.")
    positions = con.execute(
        """SELECT DISTINCT chrom, pos FROM genotypes
           WHERE chrom IN (SELECT unnest(?))
           ORDER BY CAST(chrom AS INTEGER), pos""",
        [config.AUTOSOMES],
    ).fetchall()
    ranges = chip_dir() / "positions.txt"
    with open(ranges, "w", newline="\n") as f:
        f.writelines(f"{chrom}\t{pos}\t{pos}\n" for chrom, pos in positions)

    log(f"  {len(positions):,} Positionen aus dem Panel ziehen (einige Minuten) …".replace(",", "."))
    kgp.plink2(
        "--pfile", kgp.panel_dir() / kgp.PANEL, "vzs",
        "--chr", "1-22",
        "--extract", "bed1", ranges,
        "--snps-only", "just-acgt", "--max-alleles", "2",
        "--set-all-var-ids", "@:#:$r:$a",
        "--make-bed", "--out", prefix(),
    )
    ranges.unlink()

    log("  SNPs für die Abstammungsanalyse ausdünnen (Kopplungsungleichgewicht) …")
    kgp.plink2(
        "--bfile", prefix(), "--maf", "0.05",
        "--indep-pairwise", "500kb", "0.2", "--out", prefix(),
    )

    # Die Zeilennummer der .bim-Datei ist der Index in die .bed-Datei; sie wird hier
    # ausdrücklich mitgeschrieben, statt sich auf die Lesereihenfolge zu verlassen.
    with open(str(prefix()) + ".prune.in", encoding="utf-8") as f:
        pruned_ids = {line.strip() for line in f}
    index_file = chip_dir() / "index.tsv"
    with open(prefix().with_suffix(".bim"), encoding="utf-8") as bim, \
            open(index_file, "w", encoding="utf-8", newline="\n") as out:
        out.write("idx\tchrom\tpos\talt\tref\tpruned\n")
        for idx, line in enumerate(bim):
            chrom, var_id, _, pos, alt, ref = line.split()
            out.write(f"{idx}\t{chrom}\t{pos}\t{alt}\t{ref}\t{int(var_id in pruned_ids)}\n")
    con.execute(
        """
        CREATE OR REPLACE TABLE panel_bim AS
        SELECT idx, chrom, pos, alt, ref, pruned = 1 AS pruned,
               count(*) OVER (PARTITION BY chrom, pos) = 1 AS unique_pos
        FROM read_csv(?, delim = '\t', header = true,
                      types = {'idx': 'BIGINT', 'chrom': 'VARCHAR', 'pos': 'BIGINT',
                               'alt': 'VARCHAR', 'ref': 'VARCHAR', 'pruned': 'INTEGER'})
        """,
        [str(index_file)],
    )
    index_file.unlink()
    snps, pruned = con.execute(
        "SELECT count(*), count(*) FILTER (WHERE pruned) FROM panel_bim"
    ).fetchone()
    meta = {
        "fingerprint": chip_fingerprint(con),
        "chip_positions": len(positions),
        "snps": snps,
        "pruned": pruned,
    }
    store.set_meta(con, "panel", meta)
    return meta


class Bed:
    """Lesender Zugriff auf die Genotypen des Panels (Alt-Allel-Zahlen 0/1/2, -1 = fehlt)."""

    def __init__(self, bed_prefix: Path | None = None):
        bed_prefix = bed_prefix or prefix()
        with open(bed_prefix.with_suffix(".fam"), encoding="utf-8") as f:
            self.samples = [line.split()[1] for line in f]
        with open(bed_prefix.with_suffix(".bed"), "rb") as f:
            if f.read(3) != b"\x6c\x1b\x01":
                raise ValueError("Unerwartetes .bed-Format (erwartet SNP-major)")
        bytes_per_snp = -(-len(self.samples) // 4)
        self._data = np.memmap(bed_prefix.with_suffix(".bed"), dtype=np.uint8, mode="r", offset=3)
        self._data = self._data.reshape(-1, bytes_per_snp)
        self.n_snps = self._data.shape[0]

    def read(self, idx) -> np.ndarray:
        """Matrix (SNPs x Personen) für die Zeilen idx."""
        raw = np.asarray(self._data[np.asarray(idx)])
        return _LOOKUP[raw].reshape(len(raw), -1)[:, : len(self.samples)]


def sample_table() -> dict[str, dict]:
    """IID -> {sex, superpop, pop} aus der Probenliste des Panels."""
    out = {}
    with open(kgp.panel_dir() / f"{kgp.PANEL}.psam", encoding="utf-8") as f:
        header = f.readline().lstrip("#").split()
        for line in f:
            row = dict(zip(header, line.split()))
            out[row["IID"]] = {
                "sex": row.get("SEX"), "superpop": row["SuperPop"], "pop": row["Population"],
            }
    return out


def user_dosages(con, pruned_only: bool = False):
    """Eigene Alt-Allel-Zahlen, ausgerichtet am Panel.

    Gibt (idx, dosage, chrom) als numpy-Arrays zurück – nur SNPs, deren Genotyp gemessen ist
    und ausschließlich aus Referenz- und Alt-Allel des Panels besteht. Strangsymmetrische
    SNPs (A/T, C/G) bleiben außen vor."""
    result = con.execute(
        f"""
        SELECT b.idx,
               length(g.genotype) - length(replace(g.genotype, b.alt, '')) AS dosage,
               CAST(b.chrom AS INTEGER) AS chrom
        FROM panel_bim b
        JOIN genotypes g ON g.chrom = b.chrom AND g.pos = b.pos
        WHERE b.unique_pos {"AND b.pruned" if pruned_only else ""}
          AND regexp_full_match(g.genotype, '[ACGT]{{2}}')
          AND length(replace(replace(g.genotype, b.ref, ''), b.alt, '')) = 0
          AND (b.ref || b.alt) NOT IN ('AT', 'TA', 'CG', 'GC')
        ORDER BY b.idx
        """
    ).fetchnumpy()
    return (result["idx"].astype(np.int64), result["dosage"].astype(np.int8),
            result["chrom"].astype(np.int16))


def allele_mismatches(con) -> dict:
    """Wie viele Chip-SNPs passen an Panel-Positionen nicht zu den Panel-Allelen?
    Ein hoher Anteil deutet auf falschen Build oder Strang."""
    total, bad = con.execute(
        """
        SELECT count(*),
               count(*) FILTER (WHERE length(replace(replace(g.genotype, b.ref, ''), b.alt, '')) > 0)
        FROM panel_bim b JOIN genotypes g ON g.chrom = b.chrom AND g.pos = b.pos
        WHERE b.unique_pos AND regexp_full_match(g.genotype, '[ACGT]{2}')
        """
    ).fetchone()
    return {"compared": total, "mismatched": bad}
