"""Homozygote Abschnitte (runs of homozygosity, ROH): lange Strecken, auf denen beide
Genkopien identisch sind. Sie entstehen, wenn beide Eltern denselben Abschnitt von einem
gemeinsamen Vorfahren geerbt haben. Viele lange Abschnitte sprechen für nahe Verwandtschaft
der Eltern, wenige kurze sind bei jedem Menschen normal.
"""

import numpy as np

from .. import config

MIN_LENGTH = 1_500_000   # kürzere Abschnitte sind bei jedem Menschen häufig
MIN_SNPS = 100
MAX_GAP = 1_000_000      # größere Lücken ohne SNPs (z. B. Zentromere) trennen Abschnitte
HET_SPACING = 50         # ein einzelner gemischterbiger SNP gilt als Messfehler, wenn die
                         # nächsten gemischterbigen mindestens so viele SNPs entfernt sind
LONG = 8_000_000         # Abschnitte dieser Länge stammen meist aus den letzten Generationen
AUTOSOME_LENGTH = 2_881_000_000


def find_runs(pos: np.ndarray, het: np.ndarray) -> list[tuple[int, int, int]]:
    """Abschnitte eines Chromosoms als (Start, Ende, SNP-Zahl). pos aufsteigend sortiert,
    het True für gemischterbige SNPs. Vereinzelte gemischterbige SNPs werden toleriert."""
    het_index = np.nonzero(het)[0]
    # ein Het ist "vereinzelt", wenn beide Nachbar-Hets weit genug weg sind
    padded = np.concatenate([[-10**9], het_index, [10**9]])
    isolated = (np.diff(padded)[:-1] >= HET_SPACING) & (np.diff(padded)[1:] >= HET_SPACING)
    breaking = np.zeros(len(pos), dtype=bool)
    breaking[het_index[~isolated]] = True
    breaking[1:] |= np.diff(pos) > MAX_GAP   # der SNP nach einer großen Lücke beginnt neu

    runs, start = [], None
    for i in range(len(pos)):
        gap_before = i > 0 and pos[i] - pos[i - 1] > MAX_GAP
        if start is not None and (het[i] and breaking[i] or gap_before):
            runs.append((start, i - 1))
            start = None
        if start is None and not (het[i] and breaking[i]):
            start = i
    if start is not None:
        runs.append((start, len(pos) - 1))
    return [
        (int(pos[a]), int(pos[b]), b - a + 1) for a, b in runs
        if pos[b] - pos[a] >= MIN_LENGTH and b - a + 1 >= MIN_SNPS
    ]


def compute(con) -> dict:
    segments = []
    for chrom in config.AUTOSOMES:
        rows = con.execute(
            """SELECT pos, genotype[1] <> genotype[2] AS het FROM genotypes
               WHERE chrom = ? AND regexp_full_match(genotype, '[ACGT]{2}') ORDER BY pos""",
            [chrom],
        ).fetchnumpy()
        if len(rows["pos"]) < MIN_SNPS:
            continue
        for start, end, snps in find_runs(rows["pos"].astype(np.int64), rows["het"].astype(bool)):
            segments.append({"chrom": chrom, "start": start, "end": end, "snps": snps})
    total = sum(s["end"] - s["start"] for s in segments)
    long_ones = [s for s in segments if s["end"] - s["start"] >= LONG]
    return {
        "segments": len(segments),
        "total_mb": total / 1e6,
        "share": total / AUTOSOME_LENGTH,
        "long_segments": len(long_ones),
        "longest_mb": max((s["end"] - s["start"] for s in segments), default=0) / 1e6,
        "list": sorted(segments, key=lambda s: s["start"] - s["end"])[:15],
    }
