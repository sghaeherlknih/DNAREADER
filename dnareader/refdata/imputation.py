"""Werkzeuge für die Imputation: Beagle (Browning-Labor, University of Washington), eine
portable Java-Laufzeit (Eclipse Temurin, ohne Installation) und eine genetische Karte.

Beagle ergänzt nicht gemessene Genotypen statistisch aus den Haplotypen des
1000-Genomes-Panels.
"""

import gzip
import json
import re
import urllib.request
import zipfile
from pathlib import Path

from .. import config
from . import USER_AGENT, download, ref_dir

BEAGLE_PAGE = "https://faculty.washington.edu/browning/beagle/"
JRE_API = ("https://api.adoptium.net/v3/assets/latest/21/hotspot"
           "?architecture=x64&image_type=jre&os=windows")
# Rekombinationskarte (HapMap, hg19) aus der Eagle-Distribution des Broad Institute
MAP_URL = ("https://storage.googleapis.com/broad-alkesgroup-public/Eagle/downloads/tables/"
           "genetic_map_hg19_withX.txt.gz")


def tools_dir() -> Path:
    d = config.data_dir() / "tools"
    d.mkdir(parents=True, exist_ok=True)
    return d


def beagle_jar() -> Path:
    return tools_dir() / "beagle.jar"


def java_exe() -> Path | None:
    return next(iter((tools_dir() / "jre").glob("*/bin/java.exe")), None)


def map_dir() -> Path:
    d = ref_dir() / "maps"
    d.mkdir(exist_ok=True)
    return d


def map_file(chrom: int) -> Path:
    return map_dir() / f"chr{chrom}.map"


def available() -> bool:
    return bool(beagle_jar().exists() and java_exe() and map_file(22).exists())


def _read(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def fetch(log=print) -> None:
    if beagle_jar().exists():
        log("  vorhanden: beagle.jar")
    else:
        # Der Dateiname trägt die Version; der aktuelle steht auf der Projektseite.
        page = _read(BEAGLE_PAGE + "beagle.html").decode("utf-8", "replace")
        m = re.search(r"beagle\.[0-9A-Za-z]+\.[0-9a-f]+\.jar", page)
        if not m:
            raise RuntimeError(f"Kein Beagle-Download auf {BEAGLE_PAGE} gefunden")
        download(BEAGLE_PAGE + m.group(0), beagle_jar(), log=log)

    if java_exe():
        log("  vorhanden: Java-Laufzeit")
    else:
        package = json.loads(_read(JRE_API))[0]["binary"]["package"]
        archive = download(package["link"], tools_dir() / "jre.zip", log=log)
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(tools_dir() / "jre")
        archive.unlink()

    if map_file(22).exists():
        log("  vorhanden: genetische Karte")
    else:
        archive = download(MAP_URL, map_dir() / "genetic_map_hg19.txt.gz", log=log)
        _split_map(archive)
        archive.unlink()


def _split_map(archive: Path) -> None:
    """Zerlegt die Karte je Chromosom ins PLINK-Format (chr, ID, cM, Position)."""
    outputs = {}
    with gzip.open(archive, "rt", encoding="utf-8") as f:
        next(f)  # Kopfzeile: chr position COMBINED_rate(cM/Mb) Genetic_Map(cM)
        for line in f:
            chrom, pos, _, cm = line.split()
            if not chrom.isdigit() or int(chrom) > 22:
                continue
            out = outputs.get(chrom)
            if out is None:
                out = outputs[chrom] = open(map_file(int(chrom)), "w", newline="\n")
            out.write(f"{chrom}\t.\t{cm}\t{pos}\n")
    for out in outputs.values():
        out.close()
