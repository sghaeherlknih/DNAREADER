"""Väterliche Linie: Y-Haplogruppe mit yhaplo (23andMe, Poznik 2016). Das Y-Chromosom wird
unverändert vom Vater an den Sohn weitergegeben; seine Varianten ordnen einen Mann einem
Ast des weltweiten Stammbaums der Vaterlinien zu.

yhaplo ist kein PyPI-Paket; fehlt es, meldet das Modul das, statt zu raten.
"""

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

from .. import config, store

SAMPLE = "PROBE"
MIN_SNPS = 200


def available() -> bool:
    return importlib.util.find_spec("yhaplo") is not None


def work_dir() -> Path:
    d = config.work_dir() / "ychr"
    d.mkdir(exist_ok=True)
    return d


def compute(con) -> dict:
    sex = (store.get_meta(con, "qc") or {}).get("sex")
    if sex != "männlich":
        return {"available": False,
                "reason": "Eine Y-Haplogruppe gibt es nur bei genetisch männlichem Geschlecht."
                if sex == "weiblich" else
                "Das genetische Geschlecht ließ sich nicht sicher bestimmen."}
    rows = con.execute(
        """SELECT pos, genotype FROM genotypes
           WHERE chrom = 'Y' AND regexp_full_match(genotype, '[ACGT]{1,2}') ORDER BY pos"""
    ).fetchall()
    # Das Y-Chromosom liegt einfach vor; gemischte Angaben sind Messfehler und entfallen.
    calls = [(pos, gt[0]) for pos, gt in rows if len(set(gt)) == 1]
    if len(calls) < MIN_SNPS:
        return {"available": False,
                "reason": f"Nur {len(calls)} verwertbare Y-SNPs – zu wenig für eine Zuordnung."}
    if not available():
        return {"available": False, "reason": "Das Programm yhaplo ist nicht installiert."}

    genos = work_dir() / f"{SAMPLE}.genos.txt"
    with open(genos, "w", newline="\n") as f:
        f.write("ID\t" + "\t".join(str(pos) for pos, _ in calls) + "\n")
        f.write(SAMPLE + "\t" + "\t".join(allele for _, allele in calls) + "\n")
    done = subprocess.run(
        [sys.executable, "-c", "import sys; from yhaplo.cli.yhaplo import main; sys.exit(main())",
         "-i", str(genos), "-o", str(work_dir())],
        capture_output=True, text=True,
        cwd=work_dir(),   # yhaplo legt Hilfsdateien im aktuellen Verzeichnis ab
    )
    result = next(work_dir().glob("haplogroups.*.txt"), None)
    if done.returncode != 0 or result is None:
        tail = (done.stdout + done.stderr).strip().splitlines()[-4:]
        return {"available": False, "reason": "yhaplo ist fehlgeschlagen: " + " | ".join(tail)}
    # Zeile: ID, Haplogruppe nach definierendem SNP (zweimal), Haplogruppe in YCC-Schreibweise
    fields = result.read_text(encoding="utf-8").split()
    for leftover in work_dir().iterdir():
        shutil.rmtree(leftover) if leftover.is_dir() else leftover.unlink()
    ycc = fields[-1]
    branch = max((b for b in BRANCHES if ycc.startswith(b)), key=len, default=None)
    return {"available": True, "snps": len(calls), "by_snp": fields[1], "ycc": ycc,
            "branch": branch, "origin": BRANCHES.get(branch)}


def mitochondrial(con) -> dict:
    """Mütterliche Linie: braucht mitochondriale SNPs, die nicht jeder Chip trägt."""
    n = con.execute("SELECT count(*) FROM genotypes WHERE chrom = 'MT'").fetchone()[0]
    return {"available": False,
            "reason": "Die Datei enthält keine mitochondrialen SNPs. Die mütterliche Linie lässt "
                      "sich daraus nicht bestimmen." if n == 0 else
                      f"Die Datei enthält {n} mitochondriale SNPs; ihre Auswertung ist noch nicht "
                      "umgesetzt."}


# Hauptäste des Stammbaums der Vaterlinien und wo sie heute am häufigsten sind
BRANCHES = {
    "A": "Afrika; die ältesten Verzweigungen des Stammbaums",
    "B": "Afrika südlich der Sahara",
    "C": "Ost- und Zentralasien, Ozeanien, Nordamerika",
    "D": "Japan, Tibet, Andamanen",
    "E1b1a": "Afrika südlich der Sahara",
    "E1b1b": "Nordafrika, Horn von Afrika, Mittelmeerraum",
    "E": "Afrika und Mittelmeerraum",
    "G": "Kaukasus und Naher Osten; in Europa verbreitet seit den ersten Ackerbauern",
    "H": "Südasien",
    "I1": "Skandinavien und Nordeuropa",
    "I2": "Balkan, Sardinien und Westeuropa",
    "I": "Europa",
    "J1": "Arabische Halbinsel, Naher Osten, Kaukasus",
    "J2": "östlicher Mittelmeerraum, Anatolien, Naher Osten",
    "J": "Naher Osten und Mittelmeerraum",
    "L": "Südasien",
    "N": "Nordeurasien, Finnland und Baltikum",
    "O": "Ost- und Südostasien",
    "Q": "Sibirien und indigene Bevölkerung Amerikas",
    "R1a": "Osteuropa, Zentral- und Südasien",
    "R1b": "Westeuropa; dort die häufigste Vaterlinie",
    "R2": "Südasien",
    "R": "Eurasien",
    "T": "Naher Osten, Ostafrika, vereinzelt Europa",
}
