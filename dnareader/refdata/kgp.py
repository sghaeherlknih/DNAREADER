"""1000 Genomes Phase 3 (2.504 Personen aus 26 Populationen, GRCh37) im PLINK2-Format,
dazu das Programm plink2 zum Aufbereiten. Quelle: https://www.cog-genomics.org/plink/2.0/

Das Panel liefert echte Vergleichspersonen für Abstammung und Risikoscores.
"""

import re
import subprocess
import urllib.request
import zipfile
from pathlib import Path

from .. import config
from . import USER_AGENT, download, ref_dir

PLINK_PAGE = "https://www.cog-genomics.org/plink/2.0/"
PANEL = "all_phase3"
FILES = {
    f"{PANEL}.pgen.zst": "https://www.dropbox.com/s/y6ytfoybz48dc0u/all_phase3.pgen.zst?dl=1",
    # Variantenliste ohne INFO-Spalte: gleiche Varianten, deutlich kleiner
    f"{PANEL}.pvar.zst": "https://www.dropbox.com/s/c95n8quqwqww4s0/all_phase3_noannot.pvar.zst?dl=1",
    f"{PANEL}.psam": ("https://www.dropbox.com/scl/fi/haqvrumpuzfutklstazwk/"
                      "phase3_corrected.psam?rlkey=0yyifzj2fb863ddbmsv4jkeq6&dl=1"),
}


def panel_dir() -> Path:
    d = ref_dir() / "kgp"
    d.mkdir(exist_ok=True)
    return d


def plink2_path() -> Path:
    return config.data_dir() / "tools" / "plink2.exe"


def available() -> bool:
    d = panel_dir()
    return plink2_path().exists() and all(
        (d / name).exists() for name in (f"{PANEL}.pgen", f"{PANEL}.pvar.zst", f"{PANEL}.psam")
    )


def plink2(*args, cwd: Path | None = None) -> str:
    """Ruft plink2 auf; bei Fehlern erscheint das Ende der plink2-Ausgabe in der Meldung."""
    result = subprocess.run(
        [str(plink2_path()), *map(str, args)], cwd=cwd, capture_output=True, text=True
    )
    if result.returncode != 0:
        tail = (result.stdout + result.stderr).strip().splitlines()[-12:]
        raise RuntimeError("plink2 ist fehlgeschlagen:\n" + "\n".join(tail))
    return result.stdout


def has_avx2() -> bool:
    """True, wenn die CPU AVX2 kann (nur unter Windows prüfbar, sonst False)."""
    try:
        import ctypes
        # PF_AVX2_INSTRUCTIONS_AVAILABLE = 40
        return bool(ctypes.windll.kernel32.IsProcessorFeaturePresent(40))
    except Exception:
        return False


def choose_plink2_link(page_html: str, avx2: bool) -> str:
    """Wählt den passenden Windows-Download von der plink2-Projektseite.

    Mit AVX2 der schnellere AVX2-Build, sonst der allgemeine 64-Bit-Build –
    der AVX2-Build stürzt auf CPUs ohne AVX2 ab.
    """
    # Der Dateiname trägt das Build-Datum; der aktuelle Link steht auf der Projektseite.
    generic = r'href="(https://[^"]*plink2_win64_\d+\.zip)"'
    patterns = [r'href="(https://[^"]*plink2_win_avx2_\d+\.zip)"', generic] if avx2 else [generic]
    for pattern in patterns:
        m = re.search(pattern, page_html)
        if m:
            return m.group(1)
    build = "AVX2- oder 64-Bit" if avx2 else "64-Bit (ohne AVX2)"
    raise RuntimeError(f"Kein Windows-Download ({build}) für plink2 auf {PLINK_PAGE} gefunden")


def _fetch_plink2(log) -> None:
    target = plink2_path()
    if target.exists():
        log("  vorhanden: plink2.exe")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(PLINK_PAGE, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        page = r.read().decode("utf-8", "replace")
    avx2 = has_avx2()
    if not avx2:
        log("  CPU ohne AVX2 erkannt: lade den allgemeinen 64-Bit-Build von plink2")
    archive = download(choose_plink2_link(page, avx2), target.parent / "plink2.zip", log=log)
    with zipfile.ZipFile(archive) as zf:
        target.write_bytes(zf.read("plink2.exe"))
    archive.unlink()


def fetch(log=print) -> None:
    _fetch_plink2(log)
    d = panel_dir()
    pgen = d / f"{PANEL}.pgen"
    for name, url in FILES.items():
        if name.endswith(".pgen.zst") and pgen.exists():
            log(f"  vorhanden: {pgen.name}")
            continue
        download(url, d / name, log=log)
    packed = d / f"{PANEL}.pgen.zst"
    if not pgen.exists():
        log("  entpacke Genotypen (einige Minuten) …")
        part = pgen.with_name(pgen.name + ".part")
        with open(part, "wb") as out:
            result = subprocess.run(
                [str(plink2_path()), "--zst-decompress", str(packed)], stdout=out,
                stderr=subprocess.PIPE,
            )
        if result.returncode != 0:
            part.unlink(missing_ok=True)
            raise RuntimeError("Entpacken fehlgeschlagen: " + result.stderr.decode(errors="replace")[-400:])
        part.replace(pgen)
    packed.unlink(missing_ok=True)
