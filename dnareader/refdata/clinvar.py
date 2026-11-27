"""ClinVar (NCBI): klinisch bewertete Varianten. Importiert werden Einzelbasen-Varianten
mit GRCh37-Koordinaten; nur diese lassen sich mit Chip-Genotypen abgleichen."""

from datetime import datetime
from pathlib import Path

from .. import store
from . import download, ref_dir, topic_case_sql

URL = "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz"
FILENAME = "clinvar_variant_summary.txt.gz"


def fetch(force: bool = False, log=print) -> Path:
    return download(URL, ref_dir() / FILENAME, force, log)


def load(con, path: Path) -> int:
    topic = topic_case_sql('"GeneSymbol"', '"PhenotypeList"', "clinvar_keywords")
    con.execute(
        f"""
        CREATE OR REPLACE TABLE clinvar AS
        SELECT
            TRY_CAST("VariationID" AS BIGINT) AS variation_id,
            "Name" AS name,
            "GeneSymbol" AS gene,
            "ClinicalSignificance" AS significance,
            "ReviewStatus" AS review_status,
            CASE
                WHEN "ReviewStatus" = 'practice guideline' THEN 4
                WHEN "ReviewStatus" = 'reviewed by expert panel' THEN 3
                WHEN "ReviewStatus" = 'criteria provided, multiple submitters, no conflicts' THEN 2
                WHEN "ReviewStatus" LIKE 'criteria provided%' THEN 1
                ELSE 0
            END AS stars,
            CASE WHEN "RS# (dbSNP)" NOT IN ('-1', '') THEN 'rs' || "RS# (dbSNP)" END AS rsid,
            "PhenotypeList" AS phenotypes,
            "Chromosome" AS chrom,
            TRY_CAST("PositionVCF" AS BIGINT) AS pos,
            "ReferenceAlleleVCF" AS ref,
            "AlternateAlleleVCF" AS alt,
            {topic} AS topic
        FROM read_csv(?, delim = '\t', header = true, all_varchar = true, quote = '',
                      compression = 'gzip', max_line_size = 20000000)
        WHERE "Assembly" = 'GRCh37'
          AND "Type" = 'single nucleotide variant'
          AND length("ReferenceAlleleVCF") = 1 AND length("AlternateAlleleVCF") = 1
          AND TRY_CAST("PositionVCF" AS BIGINT) > 0
        """,
        [str(path)],
    )
    n = con.execute("SELECT count(*) FROM clinvar").fetchone()[0]
    store.set_meta(con, "ref_clinvar", {
        "rows": n,
        "file_date": datetime.fromtimestamp(path.stat().st_mtime).date().isoformat(),
        "imported_at": datetime.now().isoformat(timespec="seconds"),
    })
    return n
