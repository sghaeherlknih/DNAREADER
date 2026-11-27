"""Einlesen von DNA-Rohdaten der gängigen Anbieter (Textdatei, ZIP oder GZ) nach DuckDB.

Alle unterstützten Anbieter liefern Genotypen auf dem Plus-Strang von GRCh37:
- MyHeritage, FamilyTreeDNA: CSV mit Kopfzeile RSID,CHROMOSOME,POSITION,RESULT
- 23andMe, Living DNA: Tabulatoren, Spalten rsid, chromosome, position, genotype; die
  Spaltennamen stehen nur in einer Kommentarzeile
- AncestryDNA: Tabulatoren, Kopfzeile rsid, chromosome, position, allele1, allele2

Kommentarzeilen beginnen mit '#'. No-Calls ('--', '00', leer) werden NULL.

Die Datei wird zuerst in eine bereinigte Arbeitskopie umgeschrieben (nur Datenzeilen,
einheitliche Zeilenenden) und in eine Zwischentabelle geladen. Erst wenn das gelungen ist und
Daten enthält, ersetzt sie die bisherige Tabelle – ein misslungener Import lässt die zuvor
eingelesene Datei unberührt.
"""

import gzip
import re
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import NamedTuple

import duckdb

from .. import config

HEADERS = {
    4: ({"rsid", "chromosome", "position"}, {"result", "genotype"}),
    5: ({"rsid", "chromosome", "position", "allele1"}, {"allele2"}),
}
VENDORS = [  # Stichwort in den Kommentarzeilen -> Anbieter
    ("23andme", "23andMe"), ("ancestrydna", "AncestryDNA"), ("myheritage", "MyHeritage"),
    ("living dna", "Living DNA"), ("livingdna", "Living DNA"),
    ("family tree dna", "FamilyTreeDNA"), ("familytreedna", "FamilyTreeDNA"),
]
# Ohne Hinweis in den Kommentaren bleibt nur der Aufbau: (Trennzeichen, Spaltenzahl)
BY_LAYOUT = {
    (",", 4): "MyHeritage oder FamilyTreeDNA", ("\t", 4): "23andMe oder Living DNA",
    ("\t", 5): "AncestryDNA",
}
SUPPORTED = "MyHeritage, FamilyTreeDNA, 23andMe, AncestryDNA und Living DNA"
# Genomversionen in Kommentarzeilen: Ein Hinweis auf Build 37 gibt den Ausschlag; nur
# Hinweise auf andere Versionen führen zur Ablehnung.
BUILD_37 = re.compile(r"(?:build|grch|ncbi)\W{0,3}37|hg19")
BUILD_OTHER = re.compile(r"(?:build|grch|ncbi)\W{0,3}(3[68])|hg(18|38)")


class ParseError(ValueError):
    pass


class Layout(NamedTuple):
    vendor: str
    delim: str
    columns: int   # 4: Genotyp in einer Spalte; 5: je Allel eine Spalte
    skip: int      # Zeilen vor der ersten Datenzeile


class Loaded(NamedTuple):
    snps: int
    vendor: str


def temp_dir() -> Path:
    """Arbeitsordner für entpackte und bereinigte Kopien – innerhalb des Datenordners, damit
    auch nach einem Absturz nichts in allgemeinen Temp-Ordnern zurückbleibt."""
    d = config.data_dir() / "tmp"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _members(zf: zipfile.ZipFile) -> list[str]:
    """Kandidaten für die Rohdatei in einem ZIP; Beigaben von macOS zählen nicht."""
    return [m for m in zf.namelist()
            if m.lower().endswith((".csv", ".txt")) and not m.startswith("__MACOSX/")
            and not Path(m).name.startswith("._")]


def _plain_text(path: Path, workdir: Path) -> Path:
    """Packt ZIP und GZ in das Arbeitsverzeichnis aus; andere Dateien bleiben, wo sie sind."""
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as zf:
            candidates = []
            for i, member in enumerate(_members(zf)):
                target = workdir / f"zip_{i}.txt"
                with zf.open(member) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                try:
                    detect(target)
                except ParseError:
                    continue
                candidates.append(target)
        if len(candidates) != 1:
            raise ParseError(
                "Das ZIP muss genau eine Rohdatendatei enthalten; erkannt wurden "
                f"{len(candidates)}.")
        return candidates[0]
    with open(path, "rb") as f:
        zipped = f.read(2) == b"\x1f\x8b"
    if zipped:
        target = workdir / "raw.txt"
        with gzip.open(path, "rb") as src, open(target, "wb") as dst:
            shutil.copyfileobj(src, dst)
        return target
    return path


def _check_build(comments: str) -> None:
    if BUILD_37.search(comments):
        return
    other = sorted({a or b for a, b in BUILD_OTHER.findall(comments)})
    if other:
        raise ParseError(
            f"Die Datei nennt die Genomversion {'/'.join(other)}; ausgewertet werden "
            "können nur Dateien mit Positionen nach GRCh37 (Build 37)."
        )


def _lines(path: Path):
    """Zeilen ohne Zeilenende; Bytes, die kein UTF-8 sind, werden ersetzt (sie kommen in
    gültigen Datenzeilen nicht vor)."""
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
        for line in f:
            yield line.rstrip("\r\n")


def detect(path: Path) -> Layout:
    """Erkennt Trennzeichen, Spaltenzahl und die erste Datenzeile; davor stehen nur
    Kommentare, Leerzeilen und höchstens eine Kopfzeile."""
    comments = []
    for i, line in enumerate(_lines(path)):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            comments.append(stripped.lower())
            continue
        delim = "\t" if "\t" in stripped else ","
        cells = [c.strip().strip('"').lower() for c in stripped.split(delim)]
        n = len(cells)
        is_header = n in HEADERS and HEADERS[n][0] <= set(cells) \
            and bool(HEADERS[n][1] & set(cells))
        is_data = n in HEADERS and cells[2].isdigit()
        if (delim, n) not in BY_LAYOUT or not (is_header or is_data):
            raise ParseError(
                f"Unbekanntes Rohdatenformat (unterstützt: {SUPPORTED}). "
                f"Erste Zeile: {stripped[:80]}"
            )
        text = " ".join(comments)
        _check_build(text)
        vendor = next((name for key, name in VENDORS if key in text), BY_LAYOUT[delim, n])
        return Layout(vendor, delim, n, i + is_header)
    raise ParseError("Datei enthält keine Daten")


def _clean_copy(source: Path, layout: Layout, target: Path) -> int:
    """Schreibt nur die Datenzeilen mit einheitlichem Zeilenende; gibt deren Zahl zurück."""
    count = 0
    with open(target, "w", encoding="utf-8", newline="\n") as out:
        for i, line in enumerate(_lines(source)):
            stripped = line.strip()
            if i < layout.skip or not stripped or stripped.startswith("#"):
                continue
            out.write(stripped + "\n")
            count += 1
    return count


def load(con: duckdb.DuckDBPyConnection, path: Path, table: str = "genotypes") -> Loaded:
    """Liest die Datei in eine Tabelle (Standard: `genotypes`). Der Tabellenname stammt immer
    aus dem Programm, nie aus einer Eingabe."""
    path = Path(path)
    if not path.is_file():
        raise ParseError(f"Datei nicht gefunden: {path}")
    staging = f"{table}_neu"
    try:
        with tempfile.TemporaryDirectory(dir=temp_dir()) as tmp:
            text_path = _plain_text(path, Path(tmp))
            layout = detect(text_path)
            clean = Path(tmp) / "clean.txt"
            if _clean_copy(text_path, layout, clean) == 0:
                raise ParseError("Datei enthält keine SNP-Zeilen")
            _create(con, staging, clean, layout)
    except ParseError:
        raise
    except (duckdb.Error, zipfile.BadZipFile, gzip.BadGzipFile, EOFError, OSError, UnicodeError) as e:
        con.execute(f"DROP TABLE IF EXISTS {staging}")
        raise ParseError(f"Die Datei ließ sich nicht lesen ({type(e).__name__}): "
                         f"{str(e).splitlines()[0][:200]}") from e
    n = con.execute(f"SELECT count(*) FROM {staging}").fetchone()[0]
    if n == 0:
        con.execute(f"DROP TABLE IF EXISTS {staging}")
        raise ParseError("Datei enthält keine SNP-Zeilen")
    # Erst jetzt die bisherige Tabelle ersetzen, in einem Schritt
    con.execute("BEGIN TRANSACTION")
    try:
        con.execute(f"DROP TABLE IF EXISTS {table}")
        con.execute(f"ALTER TABLE {staging} RENAME TO {table}")
        con.execute("COMMIT")
    except duckdb.Error:
        con.execute("ROLLBACK")
        raise
    return Loaded(n, layout.vendor)


def _create(con, table: str, clean: Path, layout: Layout) -> None:
    names = ["rsid", "chromosome", "position"] + (
        ["result"] if layout.columns == 4 else ["allele1", "allele2"])
    result = "result" if layout.columns == 4 else "coalesce(allele1, '') || coalesce(allele2, '')"
    con.execute(
        f"""
        CREATE OR REPLACE TABLE {table} AS
        WITH raw AS (
            SELECT * FROM read_csv(?, header = false, all_varchar = true, delim = ?,
                                   quote = '"', names = ?, compression = 'none',
                                   null_padding = true)
        ), norm AS (
            SELECT
                trim(rsid) AS rsid,
                -- 25/XY: pseudoautosomale Region, mit X-Koordinaten angegeben
                CASE regexp_replace(upper(trim(chromosome)), '^CHR', '')
                    WHEN 'M' THEN 'MT' WHEN '23' THEN 'X' WHEN '24' THEN 'Y'
                    WHEN '25' THEN 'X' WHEN 'XY' THEN 'X' WHEN '26' THEN 'MT'
                    ELSE regexp_replace(upper(trim(chromosome)), '^CHR', '')
                END AS chrom,
                TRY_CAST(trim(position) AS BIGINT) AS pos,
                regexp_replace(upper({result}), '\\s', '', 'g') AS gt
            FROM raw
        ), called AS (
            SELECT rsid, chrom, pos,
                   CASE WHEN regexp_full_match(gt, '[ACGTDI]{{2}}') THEN gt
                        -- Manche Anbieter schreiben bei nur einem Chromosom (X, Y, MT bei
                        -- Männern) ein einzelnes Allel; hier einheitlich doppelt.
                        WHEN regexp_full_match(gt, '[ACGTDI]') AND chrom IN ('X', 'Y', 'MT')
                            THEN gt || gt
                   END AS genotype
            FROM norm
            WHERE rsid IS NOT NULL AND rsid <> '' AND NOT starts_with(rsid, '#')
            -- doppelte rsID: die Zeile mit Messwert gewinnt
            QUALIFY row_number() OVER (PARTITION BY rsid ORDER BY genotype IS NULL, pos) = 1
        ), per_position AS (
            -- Mehrere Einträge an derselben Position (bei 23andMe etwa eine interne Kennung
            -- neben der rsID): einer bleibt, bevorzugt eine rsID mit Messwert. Widersprechen
            -- sich die Messwerte, gilt die Stelle als nicht gemessen.
            SELECT rsid, chrom, pos,
                   CASE WHEN pos > 0 AND count(DISTINCT genotype) OVER w > 1 THEN NULL
                        ELSE genotype END AS genotype,
                   row_number() OVER (w ORDER BY genotype IS NULL, NOT starts_with(lower(rsid), 'rs'), rsid) AS rank
            FROM called
            WINDOW w AS (PARTITION BY chrom, pos)
        )
        -- Position 0 oder leer: nicht kartiert (AncestryDNA: Chromosom 0), nicht zusammenfassen
        SELECT rsid, chrom, pos, genotype FROM per_position
        WHERE pos IS NULL OR pos <= 0 OR rank = 1
        """,
        [str(clean), layout.delim, names],
    )
