"""Pfade und Konstanten. Das Datenverzeichnis lässt sich über DNAREADER_DATA umlegen."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR = Path(__file__).resolve().parent / "knowledge"
WEB_DIR = ROOT / "web"


def data_dir() -> Path:
    d = Path(os.environ.get("DNAREADER_DATA", ROOT / "data")).resolve()
    d.mkdir(parents=True, exist_ok=True)
    return d


def profile() -> str:
    """Name eines getrennten Arbeitsbereichs (Umgebungsvariable DNAREADER_PROFILE). Ein
    Profil hat eine eigene Datenbank und eigene Zwischendateien, teilt sich aber die
    heruntergeladenen Referenzdaten und Werkzeuge. Gedacht für Tests mit Referenzpersonen,
    ohne die eigentliche Auswertung anzufassen."""
    return os.environ.get("DNAREADER_PROFILE", "")


def db_path() -> Path:
    return data_dir() / f"{profile() or 'dnareader'}.duckdb"


def work_dir() -> Path:
    """Zwischendateien, die zur eingelesenen Datei gehören (auf den Chip zugeschnittenes Panel,
    PharmCAT-VCF, PRS- und Imputationsdateien). Sie enthalten persönliche Genotypen und liegen
    deshalb unter data/work, nicht bei den öffentlichen Referenzdaten in data/ref."""
    d = data_dir() / "work" / (profile() or "default")
    if not profile():
        # Ältere Versionen legten diese Dateien unter data/ref/panel ab. Einmalig umziehen,
        # damit nichts Persönliches im Referenzordner bleibt. Nur umbenennen, nie löschen.
        old = data_dir() / "ref" / "panel"
        if old.is_dir() and not d.exists():
            d.parent.mkdir(parents=True, exist_ok=True)
            try:
                old.rename(d)
            except OSError:
                return old   # Umzug gescheitert (z. B. Datei gesperrt): alter Ordner bleibt gültig
    d.mkdir(parents=True, exist_ok=True)
    return d


def thousands(n: int) -> str:
    """Ganze Zahl mit Punkt als Tausendertrenner (deutsche Schreibweise)."""
    return f"{n:,}".replace(",", ".")


HOST = "127.0.0.1"
PORT = 8765

AUTOSOMES = [str(i) for i in range(1, 23)]
CHROMOSOMES = AUTOSOMES + ["X", "Y", "MT"]

# Pseudoautosomale Regionen auf X (GRCh37); dort sind auch Männer heterozygot.
X_PAR1_END = 2_699_520
X_PAR2_START = 154_931_044
