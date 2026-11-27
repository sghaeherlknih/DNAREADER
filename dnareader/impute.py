"""Imputation mit Beagle: Aus den gemessenen Chip-SNPs und den Haplotypen des
1000-Genomes-Panels werden die Genotypen weiterer SNPs geschätzt – aller SNPs, die die
polygenen Scores und die kuratierten Regeln brauchen.

Ergebnis ist die Tabelle `imputed` mit erwarteter Alt-Allel-Zahl (dosage), dem
wahrscheinlichsten Genotyp (call) und dessen Wahrscheinlichkeit (prob) je SNP.
"""

import gzip
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

from . import config, panel, store
from .refdata import aadr, kgp, pharmcat
from .refdata import imputation as tools

NAME = "imp"


def prefix() -> Path:
    return panel.chip_dir() / NAME


def _snp_list_fingerprint(dataset: str) -> dict | None:
    """Günstiger Fingerabdruck einer SNP-Liste: Größe und Prüfsumme über die ersten und
    letzten 64 KB. Wird die Liste neu gebaut (etwa mit neuer AADR-Version), ändert sich
    der Schlüssel und die Imputation wird wiederholt; ein bloßes Neuschreiben mit gleichem
    Inhalt löst dagegen nichts aus."""
    source = aadr.path(dataset, "snp")
    if not source.exists():
        return None
    size = source.stat().st_size
    digest = hashlib.sha256()
    with source.open("rb") as f:
        digest.update(f.read(65536))
        if size > 65536:
            f.seek(max(65536, size - 65536))
            digest.update(f.read())
    return {"size": size, "sha256": digest.hexdigest()}


def _targets(con) -> dict:
    """Welche SNPs ergänzt werden: die der Scores und, wenn geladen, die der
    Human-Origins-Referenz für die feinere Abstammung."""
    targets = {"pgs": store.get_meta(con, "ref_pgs"),
               "ho": _snp_list_fingerprint("ho") or False,
               "pharmcat": pharmcat.available()}
    # erst mit der Referenz für die tiefe Abstammung kommt deren SNP-Liste hinzu
    deep = _snp_list_fingerprint("deep")
    return targets | ({"deep": deep} if deep else {})


def _key(con) -> dict:
    """Wovon das Ergebnis abhängt: eingelesene Datei und Auswahl der Ziel-SNPs."""
    return {"source": store.get_meta(con, "source")} | _targets(con)


def _reference_key(con) -> dict:
    return {"fingerprint": panel.chip_fingerprint(con)} | _targets(con)


def done_for(con) -> bool:
    meta = store.get_meta(con, "imputation")
    if not (meta and meta["key"] == _key(con) and store.has_table(con, "imputed")):
        return False
    # ältere Läufe kennen die Varianz-Spalte noch nicht und werden wiederholt
    return bool(con.execute(
        "SELECT count(*) FROM information_schema.columns "
        "WHERE table_name = 'imputed' AND column_name = 'variance'").fetchone()[0])


def build_reference(con, log=print) -> None:
    """Zieht Chip-SNPs, Score-SNPs und kuratierte SNPs als eigenes kleines Panel heraus."""
    if store.get_meta(con, "imputation_reference") == _reference_key(con) \
            and prefix().with_suffix(".pgen").exists() and store.has_table(con, "imp_pvar"):
        return
    if not store.has_table(con, "pgs_weights"):
        raise RuntimeError("Score-Gewichte fehlen – zuerst 'dnareader fetch-data' ausführen.")
    curated = json.loads(
        (config.KNOWLEDGE_DIR / "variant_positions.json").read_text(encoding="utf-8")
    )
    # SNP-Listen der beiden Abstammungsreferenzen (Human Origins, tiefe Abstammung)
    extra_tables = [name for name in ("ho", "deep") if aadr.snps_available(name)]
    for name in extra_tables:
        aadr.load_snps(con, name)
    # einzelne Zielpositionen: kuratierte Regeln und, wenn geladen, die von PharmCAT
    extra = {(v["chrom"], v["pos"]) for v in curated.values()}
    if pharmcat.available():
        extra |= {(v["chrom"], v["pos"]) for v in pharmcat.mapping().values()}
    extra = sorted(extra)
    positions = con.execute(
        f"""SELECT chrom, pos FROM (
               SELECT chrom, pos FROM genotypes WHERE chrom IN (SELECT unnest($1))
               UNION SELECT chrom, pos FROM pgs_weights
               UNION SELECT * FROM (SELECT unnest($2) AS chrom, unnest($3) AS pos)
               {" ".join(f"UNION SELECT chrom, pos FROM {name}_snp" for name in extra_tables)}
           ) WHERE chrom IN (SELECT unnest($1))
           ORDER BY CAST(chrom AS INTEGER), pos""",
        [config.AUTOSOMES, [c for c, _ in extra], [p for _, p in extra]],
    ).fetchall()
    ranges = panel.chip_dir() / "imp_positions.txt"
    with open(ranges, "w", newline="\n") as f:
        f.writelines(f"{chrom}\t{pos}\t{pos}\n" for chrom, pos in positions)

    log(f"  {len(positions):,} Positionen aus dem Panel ziehen …".replace(",", "."))
    kgp.plink2(
        "--pfile", kgp.panel_dir() / kgp.PANEL, "vzs", "--chr", "1-22",
        "--extract", "bed1", ranges,
        "--snps-only", "just-acgt", "--max-alleles", "2",
        "--set-all-var-ids", "@:#:$r:$a",
        "--make-pgen", "--out", prefix(),
    )
    ranges.unlink()

    index_file = panel.chip_dir() / "imp_index.tsv"
    with open(prefix().with_suffix(".pvar"), encoding="utf-8") as src, \
            open(index_file, "w", encoding="utf-8", newline="\n") as out:
        out.write("chrom\tpos\tid\tref\talt\n")
        for line in src:
            if not line.startswith("#"):
                out.write("\t".join(line.rstrip("\n").split("\t")[:5]) + "\n")
    con.execute(
        """
        CREATE OR REPLACE TABLE imp_pvar AS
        SELECT *, count(*) OVER (PARTITION BY chrom, pos) = 1 AS unique_pos
        FROM read_csv(?, delim = '\t', header = true,
                      types = {'chrom': 'VARCHAR', 'pos': 'BIGINT', 'id': 'VARCHAR',
                               'ref': 'VARCHAR', 'alt': 'VARCHAR'})
        """,
        [str(index_file)],
    )
    index_file.unlink()
    # Positionen mit mehreren Einträgen sind nicht eindeutig zuordenbar und bleiben außen vor.
    ids = panel.chip_dir() / "imp_unique.txt"
    with open(ids, "w", newline="\n") as f:
        f.writelines(row[0] + "\n" for row in con.execute(
            "SELECT id FROM imp_pvar WHERE unique_pos").fetchall())
    store.set_meta(con, "imputation_reference", _reference_key(con))


def _write_target(con, chrom: int, path: Path) -> int:
    rows = con.execute(
        """
        SELECT p.pos, p.id, p.ref, p.alt,
               length(g.genotype) - length(replace(g.genotype, p.alt, '')) AS dosage
        FROM imp_pvar p JOIN genotypes g ON g.chrom = p.chrom AND g.pos = p.pos
        WHERE p.chrom = ? AND p.unique_pos
          AND regexp_full_match(g.genotype, '[ACGT]{2}')
          AND length(replace(replace(g.genotype, p.ref, ''), p.alt, '')) = 0
        ORDER BY p.pos
        """,
        [str(chrom)],
    ).fetchall()
    calls = ("0/0", "0/1", "1/1")
    with gzip.open(path, "wt", encoding="utf-8", newline="\n", compresslevel=1) as f:
        f.write("##fileformat=VCFv4.2\n")
        f.write('##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n')
        f.write("#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tPROBE\n")
        for pos, var_id, ref, alt, dosage in rows:
            f.write(f"{chrom}\t{pos}\t{var_id}\t{ref}\t{alt}\t.\tPASS\t.\tGT\t{calls[dosage]}\n")
    return len(rows)


def _parse_output(vcf: Path, out) -> None:
    with gzip.open(vcf, "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith("#"):
                continue
            chrom, pos, _, ref, alt, _, _, info, fmt, sample = line.rstrip("\n").split("\t")
            values = dict(zip(fmt.split(":"), sample.split(":")))
            gt = values["GT"].replace("|", "/").split("/")
            call = sum(a == "1" for a in gt)
            dosage = float(values.get("DS", call))
            probs = [float(x) for x in values["GP"].split(",")] if "GP" in values else \
                [float(i == call) for i in range(3)]
            imputed = int("IMP" in info.split(";"))
            # Varianz der Alt-Allel-Zahl unter den Genotyp-Wahrscheinlichkeiten
            variance = max(0.0, probs[1] + 4.0 * probs[2] - (probs[1] + 2.0 * probs[2]) ** 2)
            out.write(f"{chrom}\t{pos}\t{ref}\t{alt}\t{dosage}\t{probs.index(max(probs))}"
                      f"\t{max(probs)}\t{variance:.6f}\t{imputed}\n")


def run(con, exclude_samples=(), log=print) -> dict:
    """exclude_samples: Panel-Personen, die Beagle nicht als Referenz nutzen soll (für Tests
    mit einer Datei, die selbst aus dem Panel stammt)."""
    if not tools.available():
        raise RuntimeError("Beagle fehlt – zuerst 'dnareader fetch-reference' ausführen.")
    build_reference(con, log)
    work = panel.chip_dir() / "beagle"
    work.mkdir(exist_ok=True)
    unique_ids = panel.chip_dir() / "imp_unique.txt"
    threads = max(1, (os.cpu_count() or 2) - 2)
    exclude_file = work / "exclude.txt"
    exclude_file.write_text("\n".join(exclude_samples) + "\n", encoding="utf-8")
    result_file = work / "imputed.tsv"

    with open(result_file, "w", encoding="utf-8", newline="\n") as out:
        out.write("chrom\tpos\tref\talt\tdosage\tcall\tprob\tvariance\timputed\n")
        for chrom in range(1, 23):
            started = time.perf_counter()
            ref_prefix = work / f"ref{chrom}"
            kgp.plink2("--pfile", prefix(), "--chr", chrom, "--extract", unique_ids,
                       "--export", "vcf", "bgz", "--out", ref_prefix)
            target = work / f"target{chrom}.vcf.gz"
            typed = _write_target(con, chrom, target)
            out_prefix = work / f"out{chrom}"
            command = [
                str(tools.java_exe()), "-Xmx10g", "-jar", str(tools.beagle_jar()),
                f"gt={target}", f"ref={ref_prefix}.vcf.gz", f"map={tools.map_file(chrom)}",
                f"out={out_prefix}", "gp=true", f"nthreads={threads}",
            ] + ([f"excludesamples={exclude_file}"] if exclude_samples else [])
            done = subprocess.run(command, capture_output=True, text=True)
            produced = Path(f"{out_prefix}.vcf.gz")
            if done.returncode != 0 or not produced.exists():
                tail = (done.stdout + done.stderr).strip().splitlines()[-10:]
                raise RuntimeError(f"Beagle ist auf Chromosom {chrom} fehlgeschlagen:\n" + "\n".join(tail))
            _parse_output(produced, out)
            for leftover in work.glob(f"*{chrom}.*"):
                if leftover.name.split(".")[0] in (f"ref{chrom}", f"target{chrom}", f"out{chrom}"):
                    leftover.unlink()
            log(f"  Chromosom {chrom}: {config.thousands(typed)} gemessene SNPs, "
                f"{time.perf_counter() - started:.0f} s")

    con.execute(
        """
        CREATE OR REPLACE TABLE imputed AS
        SELECT * REPLACE (imputed = 1 AS imputed)
        FROM read_csv(?, delim = '\t', header = true,
                      types = {'chrom': 'VARCHAR', 'pos': 'BIGINT', 'ref': 'VARCHAR',
                               'alt': 'VARCHAR', 'dosage': 'DOUBLE', 'call': 'INTEGER',
                               'prob': 'DOUBLE', 'variance': 'DOUBLE', 'imputed': 'INTEGER'})
        """,
        [str(result_file)],
    )
    result_file.unlink()
    exclude_file.unlink()
    total, n_imputed, mean_prob, confident = con.execute(
        """SELECT count(*), count(*) FILTER (WHERE imputed), avg(prob) FILTER (WHERE imputed),
                  count(*) FILTER (WHERE imputed AND prob >= 0.9) FROM imputed"""
    ).fetchone()
    meta = {
        "key": _key(con), "variants": total, "imputed": n_imputed, "mean_prob": mean_prob,
        "confident": confident, "excluded": list(exclude_samples),
    }
    store.set_meta(con, "imputation", meta)
    return meta
