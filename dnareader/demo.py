"""Synthetische Beispieldatei im MyHeritage-Format, um das Tool ohne echte Daten zu
erproben. Die Genotypen sind gewürfelt und gehören zu keiner Person."""

import json
import random
from pathlib import Path

from . import config

HEADER = """# MyHeritage DNA raw data.
# SYNTHETISCHE DEMO-DATEI - keine echte Person. Erzeugt von DNAREADER.
# For each SNP, we provide the identifier, chromosome number, base pair position and genotype. The genotype is reported on the forward (+) strand with respect to the human reference build 37.
RSID,CHROMOSOME,POSITION,RESULT
"""

# Ungefähre Chromosomenlängen (GRCh37) in Mb
_LENGTHS = {
    "1": 249, "2": 243, "3": 198, "4": 191, "5": 181, "6": 171, "7": 159, "8": 146,
    "9": 141, "10": 136, "11": 135, "12": 134, "13": 115, "14": 107, "15": 103,
    "16": 90, "17": 81, "18": 78, "19": 59, "20": 63, "21": 48, "22": 51,
    "X": 155, "Y": 59,
}
_PAIRS = ["AG", "CT", "AC", "GT"]
NO_CALL_RATE = 0.004


def _diploid(rng, ref, alt, alt_freq):
    return "".join(sorted(alt if rng.random() < alt_freq else ref for _ in range(2)))


def write(path: Path, filler: int = 60_000, seed: int = 42, male: bool = True) -> int:
    rng = random.Random(seed)
    rows = []

    positions = json.loads(
        (config.KNOWLEDGE_DIR / "variant_positions.json").read_text(encoding="utf-8")
    )
    for rsid, v in positions.items():
        gt = _diploid(rng, v["ref"], v["alt"], v["alt_freq"] or 0.0)
        rows.append((rsid, v["chrom"], v["pos"], gt))

    total_mb = sum(_LENGTHS.values())
    for chrom, mb in _LENGTHS.items():
        if chrom == "Y" and not male:
            continue
        for _ in range(max(60, filler * mb // total_mb)):
            ref, alt = rng.choice(_PAIRS)
            pos = rng.randrange(100_000, mb * 1_000_000)
            if chrom == "Y" or (chrom == "X" and male):
                allele = alt if rng.random() < 0.3 else ref
                gt = allele * 2
            else:
                gt = _diploid(rng, ref, alt, rng.betavariate(0.8, 1.6))
            if rng.random() < NO_CALL_RATE:
                gt = "--"
            # Fantasie-Kennungen außerhalb des üblichen rsID-Bereichs
            rows.append((f"rs99{rng.randrange(10**8, 10**9)}", chrom, pos, gt))

    order = {c: i for i, c in enumerate(config.CHROMOSOMES)}
    rows.sort(key=lambda r: (order[r[1]], r[2]))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(HEADER)
        for rsid, chrom, pos, gt in rows:
            f.write(f'"{rsid}","{chrom}","{pos}","{gt}"\n')
    return len(rows)
