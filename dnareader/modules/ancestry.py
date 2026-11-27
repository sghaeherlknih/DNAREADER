"""Abstammung gegen das 1000-Genomes-Panel.

Zwei Verfahren auf LD-ausgedünnten SNPs:
1. Überwachte Admixture-Schätzung: Die eigenen Genotypen werden als Mischung der
   Referenzpopulationen erklärt (Maximum-Likelihood per EM bei festen
   Populationsfrequenzen). Die Unsicherheit stammt aus einem Jackknife über Chromosomen.
2. Hauptkomponentenanalyse gemeinsam mit allen Referenzpersonen, für die Karte.
"""

import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from .. import config, panel

SUPERPOPS = {
    "EUR": "Europa",
    "AFR": "Afrika südlich der Sahara",
    "EAS": "Ostasien",
    "SAS": "Südasien",
    "AMR": "Amerika",
}
POPULATIONS = {
    "CEU": "Nordwesteuropäer (CEPH, Utah)",
    "GBR": "Briten (England und Schottland)",
    "FIN": "Finnen",
    "IBS": "Iberer (Spanien)",
    "TSI": "Toskaner (Italien)",
    "YRI": "Yoruba (Nigeria)",
    "LWK": "Luhya (Kenia)",
    "GWD": "Mandinka (Gambia)",
    "MSL": "Mende (Sierra Leone)",
    "ESN": "Esan (Nigeria)",
    "ASW": "Afroamerikaner (Südwesten der USA)",
    "ACB": "Afrokariben (Barbados)",
    "CHB": "Han-Chinesen (Peking)",
    "JPT": "Japaner (Tokio)",
    "CHS": "Südliche Han-Chinesen",
    "CDX": "Dai (Xishuangbanna, China)",
    "KHV": "Kinh (Vietnam)",
    "GIH": "Gujarati (Indien)",
    "PJL": "Punjabi (Lahore, Pakistan)",
    "BEB": "Bengalen (Bangladesch)",
    "STU": "Sri-Lanka-Tamilen",
    "ITU": "Telugu (Indien)",
    "MXL": "Mexikanischstämmige (Los Angeles)",
    "PUR": "Puerto-Ricaner",
    "CLM": "Kolumbianer (Medellín)",
    "PEL": "Peruaner (Lima)",
}
# Selbst gemischte Populationen taugen nicht als Quelle einer Mischungsschätzung.
ADMIXED = {"ASW", "ACB", "MXL", "PUR", "CLM"}
MIN_SNPS = 20_000
N_PCS = 10


def admixture(freqs: np.ndarray, dosage: np.ndarray, start: np.ndarray | None = None,
              max_iter: int = 300, tol: float = 1e-10) -> np.ndarray:
    """Mischungsanteile q (q >= 0, Summe 1), die die eigenen Genotypen am besten erklären.
    freqs: Alt-Allel-Frequenzen (Populationen x SNPs).

    Maximiert die Binomial-Likelihood mit dem Newton-Verfahren auf der Menge der Anteile
    über null. Die Likelihood ist konkav, das Ergebnis also das globale Optimum. (Das
    übliche EM kriecht, sobald sich Populationen ähneln, und bricht dann zu früh ab.)"""
    k, m = freqs.shape
    g = dosage.astype(np.float64)
    h = 2.0 - g
    f = freqs.astype(np.float64)
    scale = 2.0 * m

    def cost(q):
        p = q @ f
        return -(g @ np.log(p) + h @ np.log1p(-p)) / scale

    q = np.full(k, 1.0 / k) if start is None else start / start.sum()
    free = q > 0
    value = cost(q)
    for _ in range(max_iter):
        p = q @ f
        a, b = g / p, h / (1.0 - p)
        grad = -(f @ (a - b)) / scale
        hess = (f * (a / p + b / (1.0 - p))) @ f.T / scale

        # Newton-Schritt auf den freien Anteilen unter der Nebenbedingung Summe = 1
        n = int(free.sum())
        kkt = np.zeros((n + 1, n + 1))
        kkt[:n, :n] = hess[np.ix_(free, free)] + 1e-12 * np.eye(n)
        kkt[:n, n] = kkt[n, :n] = 1.0
        solution = np.linalg.lstsq(kkt, np.append(-grad[free], 0.0), rcond=None)[0]
        step = np.zeros(k)
        step[free] = solution[:n]
        multiplier = solution[n]
        decrement = -float(grad @ step)

        if decrement < tol:
            # Auf dieser Menge optimal. Ein auf null gesetzter Anteil wird wieder frei,
            # wenn die Likelihood durch ihn stiege (Gradient unter dem Multiplikator).
            gain = np.where(free, 0.0, -multiplier - grad)
            if gain.max() <= 1e-9:
                break
            free[int(gain.argmax())] = True
            continue

        # Schritt begrenzen, damit kein Anteil negativ wird, dann notfalls halbieren
        shrinking = free & (step < 0)
        limits = np.where(shrinking, -q / np.where(shrinking, step, -1.0), np.inf)
        t = min(1.0, float(limits.min()))
        at_bound = t == limits.min()
        while True:
            candidate = np.clip(q + t * step, 0.0, None)
            candidate_value = cost(candidate)
            if candidate_value <= value - 1e-4 * t * decrement or t < 1e-12:
                break
            t *= 0.5
            at_bound = False
        q, value = candidate, candidate_value
        if at_bound:
            hit = int(limits.argmin())
            q[hit] = 0.0
            free[hit] = False
        q /= q.sum()
    return q


def _jackknife(freqs, dosage, chrom, full):
    """Schätzungen bei Weglassen je eines Chromosoms -> Standardfehler."""
    def leave_out(c):
        return admixture(freqs[:, chrom != c], dosage[chrom != c], start=np.clip(full, 1e-4, None))

    # numpy gibt in den Matrixoperationen den GIL frei; die Läufe rechnen also parallel.
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as pool:
        return np.array(list(pool.map(leave_out, np.unique(chrom))))


def _se(reps: np.ndarray) -> np.ndarray:
    n = reps.shape[0]
    return np.sqrt((n - 1) / n * ((reps - reps.mean(axis=0)) ** 2).sum(axis=0))


def _pca(genotypes: np.ndarray, dosage: np.ndarray, n_pcs: int = N_PCS):
    """Gemeinsame PCA von Panel und eigener Probe; die letzte Zeile der Koordinaten ist
    die eigene. Eine gemeinsame Zerlegung vermeidet die Schrumpfung, die beim nachträglichen
    Projizieren einer einzelnen Probe entsteht."""
    m, n = genotypes.shape
    gram = np.zeros((n + 1, n + 1), dtype=np.float64)
    used = 0
    for start in range(0, m, 20_000):
        block = genotypes[start:start + 20_000].astype(np.float32)
        p = block.mean(axis=1, keepdims=True) / 2.0
        sd = np.sqrt(2.0 * p * (1.0 - p))
        # SNPs, die in dieser Referenzgruppe nicht variieren, tragen nichts bei
        varying = sd[:, 0] > 0.05
        x = np.hstack([block, dosage[start:start + 20_000, None].astype(np.float32)])
        x = ((x - 2.0 * p) / np.where(sd > 0, sd, 1.0))[varying]
        gram += x.T @ x
        used += int(varying.sum())
    gram /= used
    values, vectors = np.linalg.eigh(gram)
    order = np.argsort(values)[::-1][:n_pcs]
    coords = vectors[:, order] * np.sqrt(np.clip(values[order], 0, None))
    explained = values[order] / np.trace(gram)
    return coords, explained


def compute(con, exclude_samples=(), log=print) -> dict:
    """exclude_samples: Panel-Personen, die nicht als Referenz dienen sollen (für Tests mit
    einer Datei, die selbst aus dem Panel stammt)."""
    idx, dosage, chrom = panel.user_dosages(con, pruned_only=True)
    mismatches = panel.allele_mismatches(con)
    if len(idx) < MIN_SNPS:
        return {
            "available": False,
            "reason": f"Nur {len(idx)} gemeinsame SNPs mit dem Referenzpanel – zu wenig für eine "
                      "Abstammungsschätzung.",
            "mismatches": mismatches,
        }

    bed = panel.Bed()
    table = panel.sample_table()
    keep = np.array([s not in set(exclude_samples) for s in bed.samples])
    samples = [s for s, k in zip(bed.samples, keep) if k]
    pops = np.array([table[s]["pop"] for s in samples])
    supers = np.array([table[s]["superpop"] for s in samples])

    log(f"  {config.thousands(len(idx))} SNPs, {config.thousands(len(samples))} Referenzpersonen")
    genotypes = bed.read(idx)[:, keep]
    if (genotypes < 0).any():
        # fehlende Panel-Genotypen durch den gerundeten SNP-Mittelwert ersetzen
        means = np.where(genotypes >= 0, genotypes, 0).sum(axis=1) / (genotypes >= 0).sum(axis=1)
        rows, cols = np.nonzero(genotypes < 0)
        genotypes[rows, cols] = np.rint(means[rows]).astype(np.int8)

    sources = [p for p in POPULATIONS if p not in ADMIXED and (pops == p).any()]
    freqs = np.array([
        (genotypes[:, pops == p].sum(axis=1, dtype=np.float64) + 1.0) / (2.0 * (pops == p).sum() + 2.0)
        for p in sources
    ])
    log("  Mischungsanteile schätzen …")
    q = admixture(freqs, dosage)
    reps = _jackknife(freqs, dosage, chrom, q)
    q_se = _se(reps)

    source_super = np.array([table_super(p, pops, supers) for p in sources])
    super_ids = [s for s in SUPERPOPS if (source_super == s).any()]
    super_share = np.array([q[source_super == s].sum() for s in super_ids])
    super_se = _se(np.array([[r[source_super == s].sum() for s in super_ids] for r in reps]))

    log("  Hauptkomponenten berechnen …")
    coords, explained = _pca(genotypes, dosage)
    user, ref = coords[-1], coords[:-1]
    pop_ids = [p for p in POPULATIONS if (pops == p).any()]
    centroids = {p: ref[pops == p].mean(axis=0) for p in pop_ids}
    nearest = sorted(centroids, key=lambda p: float(np.linalg.norm(centroids[p] - user)))[:3]

    def pca_block(coords, explained, pops_here, sample_ids):
        ids = [p for p in pop_ids if (pops_here == p).any()]
        return {
            "explained": [float(x) for x in explained[:4]],
            "user": [round(float(x), 4) for x in coords[-1][:4]],
            # Kennungen der Referenzpersonen, in der Reihenfolge von "samples"
            "ids": list(sample_ids),
            "populations": [
                {"id": p, "name": POPULATIONS[p], "superpop": table_super(p, pops, supers)}
                for p in ids
            ],
            # je Referenzperson: PC1..PC4 und Index der Population
            "samples": [
                [round(float(x), 4) for x in row[:4]] + [ids.index(p)]
                for row, p in zip(coords[:-1], pops_here)
            ],
        }

    # Liegt die Herkunft klar in einer Weltregion, zeigt eine zweite Analyse nur mit deren
    # Referenzpersonen die feinere Struktur innerhalb der Region.
    regional = None
    top = super_ids[int(super_share.argmax())]
    if super_share.max() >= 0.8:
        inside = supers == top
        regional = {"superpop": top, "name": SUPERPOPS[top]} | pca_block(
            *_pca(genotypes[:, inside], dosage), pops[inside],
            [s for s, keep_it in zip(samples, inside) if keep_it],
        )

    return {
        "available": True,
        "snps": int(len(idx)),
        "reference_samples": len(samples),
        "mismatches": mismatches,
        "superpopulations": [
            {"id": s, "name": SUPERPOPS[s], "share": float(v), "se": float(e)}
            for s, v, e in sorted(zip(super_ids, super_share, super_se), key=lambda t: -t[1])
        ],
        "populations": [
            {"id": p, "name": POPULATIONS[p], "superpop": str(sp), "share": float(v), "se": float(e)}
            for p, sp, v, e in sorted(zip(sources, source_super, q, q_se), key=lambda t: -t[2])
        ],
        "nearest": [{"id": p, "name": POPULATIONS[p]} for p in nearest],
        "pca": pca_block(coords, explained, pops, samples),
        "pca_regional": regional,
    }


def table_super(pop: str, pops: np.ndarray, supers: np.ndarray) -> str:
    return str(supers[pops == pop][0])
