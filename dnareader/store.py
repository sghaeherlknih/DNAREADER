"""DuckDB-Zugriff: Genotypen, Metadaten und der Aufdeck-Status belastender Themen."""

import json
from datetime import datetime
from pathlib import Path

import duckdb

from . import config, qc
from .io import rawdata


def connect(path: Path | None = None) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(path or config.db_path()))
    con.execute("CREATE TABLE IF NOT EXISTS meta (key VARCHAR PRIMARY KEY, value VARCHAR)")
    con.execute("CREATE TABLE IF NOT EXISTS reveals (topic VARCHAR PRIMARY KEY)")
    return con


def has_table(con, name: str) -> bool:
    return con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_name = ?", [name]
    ).fetchone()[0] > 0


def has_genotypes(con) -> bool:
    return has_table(con, "genotypes")


def set_meta(con, key: str, value) -> None:
    con.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", [key, json.dumps(value)])


def get_meta(con, key: str, default=None):
    row = con.execute("SELECT value FROM meta WHERE key = ?", [key]).fetchone()
    return json.loads(row[0]) if row else default


def import_file(con, path: Path, display_name: str | None = None) -> dict:
    """Liest eine Rohdatendatei ein, berechnet die QC und setzt den Aufdeck-Status zurück."""
    loaded = rawdata.load(con, Path(path))
    con.execute("DELETE FROM reveals")
    # eigene Messwerte gehören zur Person der vorigen Datei
    con.execute("DROP TABLE IF EXISTS measurements")
    stats = qc.compute(con)
    set_meta(con, "source", {
        "filename": display_name or Path(path).name,
        "imported_at": datetime.now().isoformat(timespec="seconds"),
        "snps": loaded.snps,
        "format": loaded.vendor,
    })
    set_meta(con, "qc", stats)
    return stats


def genotypes(con, rsids) -> dict[str, str | None]:
    """rsID -> Genotyp. Fehlt der Schlüssel, ist der SNP nicht auf dem Chip; None = No-Call."""
    rsids = list(dict.fromkeys(rsids))
    if not rsids or not has_genotypes(con):
        return {}
    rows = con.execute(
        "SELECT rsid, genotype FROM genotypes WHERE rsid IN (SELECT unnest(?))", [rsids]
    ).fetchall()
    return dict(rows)


def revealed_topics(con) -> set[str]:
    return {r[0] for r in con.execute("SELECT topic FROM reveals").fetchall()}


def reveal(con, topic: str) -> None:
    con.execute("INSERT OR IGNORE INTO reveals VALUES (?)", [topic])


def hide(con, topic: str) -> None:
    con.execute("DELETE FROM reveals WHERE topic = ?", [topic])
