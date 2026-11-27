"""Mischungsanteile aus f4-Statistiken (Verfahren qpAdm: Haak et al. 2015, Nature 522:207;
Harney et al. 2021, Genetics 217(4)).

Idee: f4(Ziel − Quelle; Außengruppe A − Außengruppe B) misst, ob Ziel und Quelle sich darin
unterscheiden, wie eng sie mit A und B verwandt sind. Ist das Ziel eine Mischung der Quellen,
dann gibt es Gewichte, mit denen sich diese Unterschiede über alle Außengruppen zu null
aufheben. Die Statistik ist linear in den Allelfrequenzen; deshalb verfälschen weder kleine
Stichproben der Quellen noch die Drift, die das Ziel seit der Mischung erlebt hat, das Ergebnis.

Gesucht sind die Gewichte w (Summe 1), für die die gewichtete Kombination w·X der f4-Zeilen
am besten zu null passt – gemessen mit ihrer eigenen Kovarianz:

    Chi² (w) = (w·X) S(w)⁻¹ (w·X)ᵀ,   S(w) = Kovarianz von w·X

Das ist genau die Anpassung einer Matrix vom Rang (Quellen − 1) an X, wie qpAdm sie
vornimmt, nur in den wenigen Unbekannten w geschrieben. Die Unsicherheit stammt aus einem
Block-Jackknife über Genomabschnitte.
"""

import math

import numpy as np

MAX_ITERATIONS = 200
TOLERANCE = 1e-10


def block_sums(target: np.ndarray, left: np.ndarray, right: np.ndarray,
               block: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Summen von (Ziel − Quelle_i) · (Außen_0 − Außen_j) je Genomblock.

    target: Allelfrequenz des Ziels je SNP; left: Quellen × SNPs; right: Außengruppen × SNPs;
    fehlende Werte als NaN. Gezählt werden nur SNPs, die überall vorliegen.
    Gibt (Summen[Block, Quelle, Außengruppe − 1], SNPs je Block) zurück."""
    ok = np.isfinite(target) & np.isfinite(left).all(axis=0) & np.isfinite(right).all(axis=0)
    _, block = np.unique(block[ok], return_inverse=True)
    n_blocks = int(block.max()) + 1 if len(block) else 0
    target, left, right = target[ok], left[:, ok], right[:, ok]
    sums = np.empty((n_blocks, len(left), len(right) - 1))
    for i in range(len(left)):
        d_left = target - left[i]
        for j in range(1, len(right)):
            sums[:, i, j - 1] = np.bincount(block, weights=d_left * (right[0] - right[j]),
                                            minlength=n_blocks)
    return sums, np.bincount(block, minlength=n_blocks).astype(float)


def jackknife(sums: np.ndarray, counts: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """f4-Matrix aus allen Blöcken, die Matrizen bei je einem ausgelassenen Block und die
    Kovarianz der Matrixeinträge (gewichtetes Block-Jackknife nach Busing et al. 1999)."""
    total, n = sums.sum(axis=0), counts.sum()
    estimate = total / n
    leave_out = (total - sums) / (n - counts)[:, None, None]
    h = (n / counts)[:, None]
    flat = estimate.reshape(-1)
    pseudo = h * flat - (h - 1) * leave_out.reshape(len(counts), -1)
    centred = pseudo - (len(counts) * flat - ((1 - counts / n)[:, None]
                                               * leave_out.reshape(len(counts), -1)).sum(axis=0))
    cov = (centred / (h - 1)).T @ centred / len(counts)
    return estimate, leave_out, cov


def statistic(weights: np.ndarray, x: np.ndarray, q4: np.ndarray) -> float:
    """Chi-Quadrat der Kombination weights·X gegen null. q4 ist die Kovarianz der Einträge
    von X in der Form [Quelle, Außengruppe, Quelle, Außengruppe]."""
    y = weights @ x
    s = np.einsum("i,imjn,j->mn", weights, q4, weights)
    return float(y @ np.linalg.solve(s, y))


def solve(x: np.ndarray, q4: np.ndarray, start: np.ndarray | None = None) -> np.ndarray:
    """Gewichte mit Summe 1, die `statistic` minimieren.

    Am Minimum gilt (G − M)·w = 0 mit G = X S⁻¹ Xᵀ und M[i,j] = z·Q[i,·,j,·]·z, z = S⁻¹(w·X);
    G und M hängen selbst von w ab. Deshalb wird wiederholt ein Eigenvektor von G − M
    bestimmt, bis sich w nicht mehr ändert. Dieselbe Bedingung erfüllen auch Maxima; daher
    wird unter den Eigenvektoren der mit der kleinsten Statistik gewählt, und zurück kommt
    das beste w, das unterwegs auftrat.

    Ohne `start` beginnt die Suche bei der verallgemeinerten Kleinste-Quadrate-Lösung unter
    der Nebenbedingung Summe = 1 (w = G⁻¹1 / 1ᵀG⁻¹1, mit S(w) nachgeführt). Ein Start beim
    kleinsten Eigenvektor von G allein kann bei schlecht passenden Zielen zu einem Vektor mit
    Summe nahe null und damit weit weg von jeder sinnvollen Lösung führen. `start`: Lösung
    eines fast gleichen Problems (beim Jackknife die aus allen Blöcken)."""
    n = x.shape[0]
    if n == 1:
        return np.array([1.0])
    ones = np.ones(n)

    def gram(w):
        s = np.einsum("i,imjn,j->mn", w, q4, w)
        return s, x @ np.linalg.solve(s, x.T)

    if start is None:
        w = ones / n
        for _ in range(6):
            _, g = gram(w)
            u = np.linalg.lstsq(g, ones, rcond=None)[0]
            if abs(u.sum()) < 1e-12:
                break
            w = u / u.sum()
    else:
        w = np.asarray(start, dtype=float)
    best, best_value = w, statistic(w, x, q4)
    for iteration in range(MAX_ITERATIONS):
        s, g = gram(w)
        z = np.linalg.solve(s, w @ x)
        g = g - np.einsum("m,imjn,n->ij", z, q4, z)
        _, vectors = np.linalg.eigh((g + g.T) / 2)
        candidates = [v / v.sum() for v in vectors.T if abs(v.sum()) > 1e-8]
        if not candidates:
            break
        new = min(candidates, key=lambda c: statistic(c, x, q4))
        if iteration >= 30:    # schwingt die Folge, hilft Dämpfung
            new = (new + w) / 2
        done = np.abs(new - w).max() < TOLERANCE
        w = new
        value = statistic(w, x, q4)
        if value < best_value:
            best, best_value = w, value
        if done:
            break
    return best


def chi2_sf(x: float, dof: int) -> float:
    """Überschreitungswahrscheinlichkeit der Chi-Quadrat-Verteilung (regularisierte obere
    unvollständige Gammafunktion; Reihe bzw. Kettenbruch nach Numerical Recipes)."""
    if x <= 0 or dof <= 0:
        return 1.0
    a, x = dof / 2.0, x / 2.0
    log_prefactor = -x + a * math.log(x) - math.lgamma(a)
    if x < a + 1:
        term = total = 1.0 / a
        for n in range(1, 500):
            term *= x / (a + n)
            total += term
            if abs(term) < abs(total) * 1e-14:
                break
        return max(0.0, 1.0 - total * math.exp(log_prefactor))
    tiny = 1e-300
    b = x + 1.0 - a
    c, d = 1.0 / tiny, 1.0 / b
    fraction = d
    for n in range(1, 500):
        an = -n * (n - a)
        b += 2.0
        d = an * d + b
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = b + an / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        fraction *= delta
        if abs(delta - 1.0) < 1e-14:
            break
    return min(1.0, fraction * math.exp(log_prefactor))


def point(sums: np.ndarray, counts: np.ndarray) -> np.ndarray:
    """Nur die Mischungsanteile, ohne Standardfehler (schnell)."""
    n_left, m = sums.shape[1:]
    x, _, cov = jackknife(sums, counts)
    return solve(x, cov.reshape(n_left, m, n_left, m))


def estimate(sums: np.ndarray, counts: np.ndarray) -> dict:
    """Mischungsanteile der Quellen mit Standardfehlern und Güte der Anpassung.

    Der p-Wert prüft, ob das Ziel als Mischung genau dieser Quellen erklärbar ist; kleine
    Werte heißen, dass das Modell nicht passt."""
    n_left, m = sums.shape[1:]
    x, leave_out, cov = jackknife(sums, counts)
    q4 = cov.reshape(n_left, m, n_left, m)
    weights = solve(x, q4)
    chisq, dof = statistic(weights, x, q4), m - n_left + 1
    # Standardfehler: dieselbe Schätzung bei je einem ausgelassenen Block
    n = counts.sum()
    drops = np.array([solve(lo, q4, start=weights) for lo in leave_out])
    h = (n / counts)[:, None]
    pseudo = h * weights - (h - 1) * drops
    centre = len(counts) * weights - ((1 - counts / n)[:, None] * drops).sum(axis=0)
    se = np.sqrt((((pseudo - centre) ** 2) / (h - 1)).sum(axis=0) / len(counts))
    return {"weights": weights, "se": se, "chisq": chisq, "dof": dof, "p": chi2_sf(chisq, dof),
            "snps": int(n), "blocks": len(counts)}


def best_model(sums: np.ndarray, counts: np.ndarray, tolerance: float = 0.0) -> dict:
    """Schätzt mit allen Quellen; bekommt eine Quelle einen negativen Anteil, wird sie
    gestrichen und mit den übrigen neu geschätzt (ein negativer Anteil hat keine Deutung).
    `sources` nennt die Indizes der verwendeten Quellen."""
    sources = list(range(sums.shape[1]))
    while True:
        result = estimate(sums[:, sources], counts)
        worst = int(np.argmin(result["weights"]))
        if result["weights"][worst] >= -tolerance or len(sources) == 1:
            return result | {"sources": sources}
        del sources[worst]
