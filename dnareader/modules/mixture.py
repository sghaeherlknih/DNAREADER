"""Mischungsmodell mit festen Quellen und Zusatzquellen, gerechnet mit `qpadm.py`.

Gemeinsamer Unterbau der tiefen und der historischen Abstammung: Beide beschreiben eine Probe
als Mischung benannter Gruppen und unterscheiden sich nur in den Gruppen und den Schwellen.

`freq` sind Allelfrequenzen (Gruppen x SNPs, NaN = fehlt), `meta` nennt dazu die Gruppen in
der Reihenfolge der Zeilen ("groups") und ihre Rollen: "sources" (immer im Modell), "extra"
(nur bei deutlichem Beitrag) und "outgroups" (die erste ist der Bezugspunkt).
"""

from dataclasses import dataclass
from itertools import combinations

import numpy as np

from . import qpadm


@dataclass(frozen=True)
class Rules:
    min_snps: int        # darunter wird nicht geschätzt
    z_add: float         # eine Zusatzquelle braucht mindestens diesen z-Wert …
    min_extra: float     # … und diesen Anteil
    min_z: float         # ein Anteil darf nur im Rahmen der Unsicherheit unter null liegen
    max_chisq: float     # schlechtere Anpassung heißt: das Modell passt nicht
    not_covered: str     # Meldung, wenn das Modell nicht passt
    interval: float = 1.645   # 90-%-Bereich


def model_key(extras: list[str]) -> str:
    """Kennung eines Modells: die verwendeten Zusatzquellen (leer = nur die festen Quellen)."""
    return "+".join(extras)


def sums(target: np.ndarray, block: np.ndarray, freq: np.ndarray, meta: dict):
    """f4-Blocksummen für alle Quellen (erst die festen, dann die Zusatzquellen)."""
    labels = list(meta["groups"])
    names = meta["sources"] + meta["extra"]
    left = freq[[labels.index(s) for s in names]]
    right = freq[[labels.index(s) for s in meta["outgroups"]]]
    return names, *qpadm.block_sums(target, left, right, block)


def _choose(sums: np.ndarray, counts: np.ndarray, n_base: int, rules: Rules) -> list[int]:
    """Die festen Quellen; eine Zusatzquelle kommt hinzu, solange die beste einen deutlichen
    Beitrag leistet."""
    used, candidates = list(range(n_base)), list(range(n_base, sums.shape[1]))
    while candidates:
        trials = []
        for c in candidates:
            r = qpadm.estimate(sums[:, used + [c]], counts)
            trials.append((float(r["weights"][-1] / r["se"][-1]), float(r["weights"][-1]), c))
        z, share, c = max(trials)
        if z < rules.z_add or share < rules.min_extra:
            break
        used.append(c)
        candidates.remove(c)
    return sorted(used)


def _fit(sums: np.ndarray, counts: np.ndarray, sources: list[int], rules: Rules) -> dict | None:
    """Schätzt mit den genannten Quellen. Eine Quelle mit negativem Anteil wird gestrichen,
    solange der Anteil im Rahmen der Unsicherheit liegt (er hat keine Deutung); liegt er
    deutlich unter null, passt das Modell nicht (None). `dropped`: gestrichene Quellen mit
    der Obergrenze ihres Anteils."""
    sources, dropped = list(sources), {}
    while True:
        r = qpadm.estimate(sums[:, sources], counts)
        worst = int(np.argmin(r["weights"]))
        if r["weights"][worst] >= 0:
            return r | {"sources": sources, "dropped": dropped}
        if len(sources) == 1 or r["weights"][worst] / r["se"][worst] < rules.min_z:
            return None
        dropped[sources[worst]] = max(0.0, float(r["weights"][worst] + rules.interval * r["se"][worst]))
        del sources[worst]


def _without_each_outgroup(sums: np.ndarray, counts: np.ndarray, sources: list[int]) -> np.ndarray:
    """Anteile, wenn je eine Außengruppe fehlt (der Bezugspunkt bleibt): zeigt, wie stark das
    Ergebnis an der Auswahl der Außengruppen hängt."""
    m = sums.shape[2]
    chosen = sums[:, sources]
    return np.array([qpadm.point(chosen[:, :, [k for k in range(m) if k != j]], counts)
                     for j in range(m)])


def estimate_sums(names: list[str], sums: np.ndarray, counts: np.ndarray, meta: dict, rules: Rules,
                  sources: list[str] | None = None, check_fit: bool = True, spread: bool = True) -> dict:
    """Wie `estimate`, aber aus fertigen Blocksummen (für mehrere Modelle derselben Probe)."""
    out = {"snps": int(counts.sum())}
    if counts.sum() < rules.min_snps:
        return out | {"fits": False, "reason": f"Nur {int(counts.sum())} gemeinsame SNPs mit den "
                                               "alten Genomen – zu wenig."}
    used = _choose(sums, counts, len(meta["sources"]), rules) if sources is None \
        else sorted(names.index(s) for s in sources)
    fit = _fit(sums, counts, used, rules)
    if fit is None or (check_fit and fit["chisq"] > rules.max_chisq):
        return out | {"fits": False, "reason": rules.not_covered}
    low = fit["weights"] - rules.interval * fit["se"]
    high = fit["weights"] + rules.interval * fit["se"]
    if spread:
        variants = _without_each_outgroup(sums, counts, fit["sources"])
        low, high = np.minimum(low, variants.min(axis=0)), np.maximum(high, variants.max(axis=0))
    shares, lows, highs = [], [], []
    for i in used:
        if i in fit["sources"]:
            k = fit["sources"].index(i)
            shares.append(float(fit["weights"][k]))
            lows.append(float(max(0.0, low[k])))
            highs.append(float(min(1.0, high[k])))
        else:   # gestrichene Quelle: Anteil null, Obergrenze aus der Schätzung mit ihr
            shares.append(0.0), lows.append(0.0), highs.append(fit["dropped"][i])
    return out | {"fits": True, "sources": [names[i] for i in used], "shares": shares,
                  "low": lows, "high": highs, "chisq": fit["chisq"], "dof": fit["dof"]}


def estimate(target: np.ndarray, block: np.ndarray, freq: np.ndarray, meta: dict, rules: Rules,
             sources: list[str] | None = None, check_fit: bool = True, spread: bool = True) -> dict:
    """Anteile für ein Ziel (Allelfrequenz je SNP der Referenz, NaN = fehlt).

    Ohne `sources` wird das Modell gewählt: die festen Quellen, dazu Zusatzquellen mit
    deutlichem Beitrag. Mit `sources` wird genau dieses Modell gerechnet (für Vergleichswerte).
    `check_fit` prüft die Güte der Anpassung – sinnvoll nur für Einzelpersonen: Bei ganzen
    Gruppen sind die Fehler so klein, dass jedes vereinfachte Modell durchfällt. `spread`
    weitet die Spanne um die Abhängigkeit von der Auswahl der Außengruppen."""
    names, block_sums, counts = sums(target, block, freq, meta)
    return estimate_sums(names, block_sums, counts, meta, rules, sources, check_fit, spread)


def all_models(target: np.ndarray, block: np.ndarray, freq: np.ndarray, meta: dict,
               rules: Rules) -> dict:
    """Anteile eines Ziels in jedem Modell (Kennung -> Anteile der verwendeten Quellen)."""
    names, block_sums, counts = sums(np.where(block >= 0, target, np.nan), block, freq, meta)
    out = {}
    for size in range(len(meta["extra"]) + 1):
        for extras in combinations(meta["extra"], size):
            r = estimate_sums(names, block_sums, counts, meta, rules, meta["sources"] + list(extras),
                              check_fit=False, spread=False)
            if r["fits"]:
                out[model_key(list(extras))] = [round(x, 4) for x in r["shares"]]
    return out
