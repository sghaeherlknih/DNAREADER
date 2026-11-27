"""PharmCAT (Pharmacogenomics Clinical Annotation Tool, PharmGKB/CPIC, Lizenz MPL-2.0):
bestimmt aus den Genotypen die Star-Allele der pharmakogenetisch wichtigen Gene und
liefert die Leitlinien-Empfehlungen dazu. Läuft lokal mit der portablen Java-Laufzeit.

PharmCAT arbeitet mit GRCh38-Positionen, die Rohdaten liegen auf GRCh37. Die Zuordnung
läuft über die rsID jeder Position; die GRCh37-Koordinaten dazu kommen einmalig von Ensembl.
"""

import json
import re
import urllib.request
import zipfile
from pathlib import Path

from . import USER_AGENT, download, ref_dir
from .imputation import tools_dir

RELEASE_API = "https://api.github.com/repos/PharmGKB/PharmCAT/releases/latest"
ENSEMBL = "https://grch37.rest.ensembl.org/variation/homo_sapiens"
PRIMARY = {str(i) for i in range(1, 23)} | {"X", "Y", "MT"}


def pharmcat_dir() -> Path:
    d = ref_dir() / "pharmcat"
    d.mkdir(exist_ok=True)
    return d


def jar() -> Path:
    return tools_dir() / "pharmcat.jar"


def positions_vcf() -> Path:
    return pharmcat_dir() / "pharmcat_positions.vcf"


def mapping_file() -> Path:
    return pharmcat_dir() / "positions_grch37.json"


def available() -> bool:
    return jar().exists() and positions_vcf().exists() and mapping_file().exists()


def _json(url: str, payload: dict | None = None):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode() if payload else None,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                 "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def fetch(log=print) -> None:
    if not (jar().exists() and positions_vcf().exists()):
        release = _json(RELEASE_API)
        assets = {a["name"]: a["browser_download_url"] for a in release["assets"]}
        version = release["tag_name"].lstrip("v")
        download(assets[f"pharmcat-{version}-all.jar"], jar(), log=log)
        download(assets[f"pharmcat_positions_{version}.vcf"], positions_vcf(), log=log)
        (pharmcat_dir() / "version.txt").write_text(version, encoding="utf-8")
    else:
        log("  vorhanden: PharmCAT")
    if not mapping_file().exists():
        build_mapping(log)
    if not stylesheet().exists():
        fetch_stylesheet(log)


def stylesheet() -> Path:
    return pharmcat_dir() / "report.css"


def fetch_stylesheet(log=print) -> None:
    """Der HTML-Bericht von PharmCAT bindet sein Stylesheet von einem fremden Server ein.
    Damit beim Öffnen des Berichts nichts aus dem Internet geladen wird, wird es einmalig
    hier abgelegt und später in den Bericht eingesetzt."""
    with zipfile.ZipFile(jar()) as zf:
        for name in zf.namelist():
            if not name.endswith((".hbs", ".html")):
                continue
            m = re.search(r'<link[^>]+href="(https://[^"]+\.css)"',
                          zf.read(name).decode("utf-8", "replace"))
            if m:
                download(m.group(1), stylesheet(), log=log)
                return
    stylesheet().write_text("", encoding="utf-8")  # keine Vorlage gefunden: Bericht bleibt schlicht


def read_positions() -> list[dict]:
    """Die von PharmCAT ausgewerteten Positionen (GRCh38) in Dateireihenfolge."""
    rows = []
    with open(positions_vcf(), encoding="utf-8") as f:
        for line in f:
            if line.startswith("#"):
                continue
            chrom, pos, ids, ref, alt, _, _, info = line.rstrip("\n").split("\t")[:8]
            gene = next((p[3:] for p in info.split(";") if p.startswith("PX=")), "")
            rows.append({"chrom": chrom, "pos": int(pos), "ids": ids.split(";"), "ref": ref,
                         "alts": alt.split(","), "gene": gene})
    return rows


def build_mapping(log=print) -> dict:
    """rsID -> GRCh37-Position für alle Einzelbasen-Positionen von PharmCAT."""
    rows = read_positions()
    rsids = sorted({i for r in rows for i in r["ids"] if i.startswith("rs")})
    found = {}
    for start in range(0, len(rsids), 200):
        data = _json(ENSEMBL, {"ids": rsids[start:start + 200]})
        for key, entry in data.items():
            hits = [m for m in entry["mappings"] if m["seq_region_name"] in PRIMARY]
            if hits and hits[0]["start"] == hits[0]["end"]:
                value = {"chrom": hits[0]["seq_region_name"], "pos": hits[0]["start"],
                         "alleles": hits[0]["allele_string"].split("/"),
                         "strand": hits[0]["strand"]}
                for name in [key, *entry.get("synonyms", [])]:
                    if name in rsids:
                        found.setdefault(name, value)
    mapping_file().write_text(json.dumps(found), encoding="utf-8")
    log(f"  {len(found)} von {len(rsids)} PharmCAT-Positionen auf GRCh37 abgebildet")
    return found


def mapping() -> dict:
    return json.loads(mapping_file().read_text(encoding="utf-8"))
