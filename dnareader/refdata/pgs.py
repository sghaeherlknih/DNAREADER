"""PGS Catalog: Gewichtsdateien der ausgewählten polygenen Scores (auf GRCh37
harmonisiert). Die Auswahl steht in knowledge/pgs_selection.yaml."""

import gzip
from pathlib import Path

from .. import store
from ..modules.rules import load_yaml
from . import download, ref_dir

URL = ("https://ftp.ebi.ac.uk/pub/databases/spot/pgs/scores/{id}/ScoringFiles/Harmonized/"
       "{id}_hmPOS_GRCh37.txt.gz")


def selection() -> list[dict]:
    return load_yaml("pgs_selection.yaml")["scores"]


def pgs_dir() -> Path:
    d = ref_dir() / "pgs"
    d.mkdir(exist_ok=True)
    return d


def fetch(force: bool = False, log=print) -> list[Path]:
    return [
        download(URL.format(id=s["id"]), pgs_dir() / f"{s['id']}.txt.gz", force, log)
        for s in selection()
    ]


def _columns(path: Path) -> list[str]:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if not line.startswith("#"):
                return line.rstrip("\n").split("\t")
    return []


def load(con, log=print) -> int:
    """Liest alle Gewichtsdateien in die Tabelle pgs_weights (Autosomen, Einzelbasen)."""
    con.execute(
        """CREATE OR REPLACE TABLE pgs_weights (
               pgs_id VARCHAR, chrom VARCHAR, pos BIGINT, effect_allele VARCHAR,
               other_allele VARCHAR, weight DOUBLE)"""
    )
    summary = {}
    for s in selection():
        path = pgs_dir() / f"{s['id']}.txt.gz"
        cols = _columns(path)
        # Fehlt das zweite Allel in der Originaldatei, liefert die Harmonisierung es nach.
        other = [f'"{c}"' for c in ("other_allele", "hm_inferOtherAllele") if c in cols]
        other_sql = f"upper(coalesce({', '.join(other)}))" if other else "NULL"
        con.execute(
            f"""
            INSERT INTO pgs_weights
            SELECT ?, hm_chr, TRY_CAST(hm_pos AS BIGINT), upper(effect_allele), {other_sql},
                   TRY_CAST(effect_weight AS DOUBLE)
            FROM read_csv(?, delim = '\t', header = true, comment = '#', all_varchar = true,
                          quote = '')
            WHERE regexp_full_match(hm_chr, '[0-9]+') AND TRY_CAST(hm_pos AS BIGINT) > 0
              AND upper(effect_allele) IN ('A', 'C', 'G', 'T')
              AND TRY_CAST(effect_weight AS DOUBLE) IS NOT NULL
            """,
            [s["id"], str(path)],
        )
        n = con.execute("SELECT count(*) FROM pgs_weights WHERE pgs_id = ?", [s["id"]]).fetchone()[0]
        summary[s["id"]] = n
        log(f"  {s['id']} {s['title']}: " + f"{n:,} Varianten".replace(",", "."))
    store.set_meta(con, "ref_pgs", summary)
    return sum(summary.values())
