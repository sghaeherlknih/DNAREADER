"""GWAS Catalog (EMBL-EBI/NHGRI): veröffentlichte Assoziationen zwischen SNPs und
Merkmalen. Importiert werden genomweit signifikante Einzel-SNP-Assoziationen mit
bekanntem Risiko-Allel."""

import zipfile
from datetime import datetime
from pathlib import Path

from .. import store
from . import download, ref_dir, topic_case_sql

URL = ("https://ftp.ebi.ac.uk/pub/databases/gwas/releases/latest/"
       "gwas-catalog-associations_ontology-annotated-full.zip")
FILENAME = "gwas_catalog_associations.zip"
P_THRESHOLD = 5e-8


def fetch(force: bool = False, log=print) -> Path:
    return download(URL, ref_dir() / FILENAME, force, log)


def _extract(path: Path) -> Path:
    with zipfile.ZipFile(path) as zf:
        members = [m for m in zf.namelist() if m.lower().endswith(".tsv")]
        if len(members) != 1:
            raise ValueError(f"Unerwarteter Inhalt im GWAS-Archiv: {zf.namelist()}")
        target = path.with_suffix(".tsv")
        target.write_bytes(zf.read(members[0]))
        return target


def load(con, path: Path) -> int:
    tsv = _extract(path)
    topic = topic_case_sql('"MAPPED_GENE"', "\"DISEASE/TRAIT\" || ' ' || \"MAPPED_TRAIT\"")
    try:
        con.execute(
            f"""
            CREATE OR REPLACE TABLE gwas AS
            WITH raw AS (
                SELECT *,
                       trim("SNPS") AS snp,
                       upper(trim(split_part("STRONGEST SNP-RISK ALLELE", '-', -1))) AS allele
                FROM read_csv(?, delim = '\t', header = true, all_varchar = true, quote = '',
                              max_line_size = 20000000)
            )
            SELECT
                "DISEASE/TRAIT" AS trait,
                "MAPPED_TRAIT" AS mapped_trait,
                snp AS rsid,
                allele AS risk_allele,
                TRY_CAST("RISK ALLELE FREQUENCY" AS DOUBLE) AS risk_allele_freq,
                TRY_CAST("P-VALUE" AS DOUBLE) AS p_value,
                TRY_CAST("OR or BETA" AS DOUBLE) AS effect,
                -- Der Katalog führt OR und Beta in einer Spalte; Betas erkennt man an der
                -- Einheit im Konfidenzintervall-Text ("unit increase/decrease").
                regexp_matches(coalesce("95% CI (TEXT)", ''), 'increase|decrease') AS is_beta,
                "95% CI (TEXT)" AS ci_text,
                "MAPPED_GENE" AS gene,
                "PUBMEDID" AS pubmed_id,
                "FIRST AUTHOR" AS author,
                left("DATE", 4) AS year,
                "STUDY ACCESSION" AS accession,
                {topic} AS topic
            FROM raw
            WHERE regexp_full_match(snp, 'rs[0-9]+')
              AND allele IN ('A', 'C', 'G', 'T')
              AND TRY_CAST("P-VALUE" AS DOUBLE) <= {P_THRESHOLD}
            """,
            [str(tsv)],
        )
    finally:
        tsv.unlink(missing_ok=True)
    n = con.execute("SELECT count(*) FROM gwas").fetchone()[0]
    store.set_meta(con, "ref_gwas", {
        "rows": n,
        "file_date": datetime.fromtimestamp(path.stat().st_mtime).date().isoformat(),
        "imported_at": datetime.now().isoformat(timespec="seconds"),
    })
    return n
