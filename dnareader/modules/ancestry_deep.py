"""Tiefe Abstammung: Anteile der vorgeschichtlichen Gruppen, aus denen sich heutige Europäer
zusammensetzen (Lazaridis et al. 2014, Nature 513:409; Haak et al. 2015, Nature 522:207):
  - Jäger und Sammler, die nach der Eiszeit in West- und Mitteleuropa lebten
  - frühe Bauern, die ab etwa 6500 v. Chr. aus Anatolien einwanderten
  - Steppenhirten der Jamnaja-Kultur, die ab etwa 3000 v. Chr. aus der Steppe nördlich des
    Schwarzen Meers kamen
Zwei weitere Quellen kommen nur hinzu, wenn sie einen deutlichen Beitrag leisten: Herkunft
aus Nordasien (Finnen, Samen, viele Russen; Lamnidis et al. 2018, Nat Commun 9:5018) und
spätere Zuwanderung aus dem Nahen Osten (Südeuropa, Balkan, Kaukasus; Lazaridis et al. 2016,
Nature 536:419).

Verglichen wird mit Erbgut aus Skelettfunden (Allen Ancient DNA Resource; Mallick et al.
2024, Sci Data 11:182). Das Verfahren steht in `qpadm.py`, Gruppen und SNP-Auswahl in
`refdata/aadr.py`. Passt das Modell nicht zur Probe, wird das gemeldet statt Zahlen auszugeben.

Erprobt an vollständig sequenzierten heutigen Einzelpersonen aus rund 40 Populationen:
  - Nordwest-, Mittel- und Nordeuropäer: drei Quellen; Standardfehler rund 1,2 / 2,0 / 2,2
    Prozentpunkte (Jäger / Bauern / Steppe)
  - Finnen, Russen, Samen: zusätzlich Nordasien (z-Wert 7 bis 10; sonst höchstens 2,7)
  - Toskaner, Bulgaren, Griechen, Albaner, ein Teil der Sarden und Spanier: zusätzlich Naher
    Osten (z-Wert 3 bis 6)
  - Menschen aus Ost- und Südasien und Afrika: deutlich negative Anteile, also abgewiesen
"""

import json
from itertools import combinations

import numpy as np

from .. import store
from ..refdata import aadr
from . import ancestry_fine, qpadm

BLOCK_BP = 5_000_000    # Jackknife-Blöcke
MIN_SNPS = 40_000
Z_ADD = 3.0             # eine Zusatzquelle braucht mindestens diesen z-Wert …
MIN_EXTRA = 0.05        # … und diesen Anteil
MIN_Z = -2.5            # ein Anteil darf nur im Rahmen der Unsicherheit unter null liegen
# Güte der Anpassung (Chi-Quadrat, 12 bis 14 Freiheitsgrade). Gemessen: Europäer 18 bis 61,
# Kaukasus und Anatolien 16 bis 84; Palästinenser und Beduinen, denen eine Quelle aus der
# Levante fehlt, 105 bis 147.
MAX_CHISQ = 95.0
INTERVAL = 1.645        # 90-%-Bereich
# Ab diesem Anteil aus Afrika südlich der Sahara oder Amerika (laut Weltregionen-Analyse)
# gilt das Modell nicht: Dafür hat es keine Quellen, und die Anpassung allein verrät es nicht
# immer (geprüft an Menschen aus Puerto Rico und Kolumbien).
WORLD_LIMIT = 0.05

NOT_COVERED = ("Dieses Erbgut lässt sich nicht als Mischung der vorgeschichtlichen Gruppen "
               "beschreiben. Das Modell gilt für Menschen mit überwiegend europäischer Herkunft; "
               "für Vorfahren aus anderen Weltregionen fehlen ihm die passenden Quellen.")
OUTSIDE = ("Die Analyse der Weltregionen zeigt Herkunft aus Afrika südlich der Sahara oder aus "
           "Amerika. Dafür hat dieses Modell keine Quellen; seine Anteile wären irreführend.")

COMPONENTS = {
    "whg": {
        "name": "Jäger und Sammler",
        "period": "in Europa seit dem Ende der Eiszeit, vor über 8.000 Jahren",
        "text": "Die Menschen, die West- und Mitteleuropa vor der Landwirtschaft bewohnten. "
                "Verglichen wird mit Skelettfunden aus Frankreich, Luxemburg, Belgien, den "
                "Niederlanden, England und Deutschland.",
    },
    "eef": {
        "name": "Frühe Bauern aus Anatolien",
        "period": "Einwanderung ab etwa 6500 v. Chr.",
        "text": "Die ersten Ackerbauern, die sich von Anatolien über den Balkan und das "
                "Mittelmeer in ganz Europa ausbreiteten. Verglichen wird mit Funden aus der "
                "Jungsteinzeit der heutigen Türkei.",
    },
    "steppe": {
        "name": "Steppenhirten (Jamnaja)",
        "period": "Einwanderung ab etwa 3000 v. Chr.",
        "text": "Viehhirten aus der Steppe nördlich des Schwarzen und des Kaspischen Meers. Ihre "
                "Nachfahren prägten die Schnurkeramik- und Glockenbecher-Kultur. Verglichen wird "
                "mit Funden der Jamnaja-Kultur aus der Region Samara.",
    },
    "siberia": {
        "name": "Nordosteuropa mit nordasiatischer Herkunft",
        "period": "im Nordosten Europas seit etwa 1500 v. Chr.",
        "text": "Herkunft, wie sie Finnen, Samen und viele Russen zusätzlich tragen; sie kam "
                "vermutlich mit den Vorfahren der uralischen Sprachgruppen aus Nordasien. "
                "Verglichen wird mit Funden von der Kola-Halbinsel (Bolschoi Oleni Ostrow). Diese "
                "Menschen waren selbst schon gemischt, etwa zur Hälfte nordasiatisch; der rein "
                "nordasiatische Anteil ist also rund halb so groß wie der angezeigte.",
    },
    "neareast": {
        "name": "Spätere Herkunft aus dem Nahen Osten",
        "period": "Zuwanderung nach den drei großen Einwanderungen",
        "text": "Herkunft, die mit den frühen Bauern des iranischen Hochlands verwandt ist. Sie "
                "erreichte Südeuropa, den Balkan und den Kaukasus später, etwa über den östlichen "
                "Mittelmeerraum. Verglichen wird mit jungsteinzeitlichen Funden aus Ganj Dareh "
                "im Iran.",
    },
}
# Vergleichsbevölkerungen: vollständig sequenzierte Menschen (aus der Referenz) …
COMPARISON = {
    "Sardinian": "Sarden", "Basque": "Basken", "IBS": "Spanier", "TSI": "Toskaner",
    "Italian_North": "Norditaliener (Bergamo)", "French": "Franzosen", "GBR": "Briten",
    "Orcadian": "Orkney-Inseln", "CEU": "Nordwesteuropäer (in Utah beprobt)", "FIN": "Finnen",
    "Russian": "Russen",
}
# … und weitere aus dem Human-Origins-Datensatz (Array-Daten, rund ein Viertel der SNPs)
COMPARISON_ARRAY = {
    "English": "Engländer", "Norwegian": "Norweger", "Icelandic": "Isländer", "Czech": "Tschechen",
    "Hungarian": "Ungarn", "Croatian": "Kroaten", "Romanian": "Rumänen", "Bulgarian": "Bulgaren",
    "Albanian": "Albaner", "Greek": "Griechen", "Sicilian": "Sizilianer", "Ukrainian": "Ukrainer",
    "Belarusian": "Belarussen", "Lithuanian": "Litauer", "Estonian": "Esten",
}
CHECKS = {
    "lbk": ("Erste Bauern Mitteleuropas (Linearbandkeramik, um 5200 v. Chr.)",
            "bekannt: fast nur Bauern, wenige Prozent Jäger und Sammler"),
    "cordedware": ("Schnurkeramiker (Deutschland und Tschechien, um 2500 v. Chr.)",
                   "bekannt: rund drei Viertel Steppe"),
    "bellbeaker": ("Glockenbecher-Leute (Süddeutschland, um 2300 v. Chr.)",
                   "bekannt: rund die Hälfte Steppe"),
    "iberia_c": ("Kupferzeitliche Iberer (um 2800 v. Chr.)",
                 "bekannt: Bauern mit rund einem Fünftel Jäger und Sammler, noch keine Steppe"),
}


def model_key(extras: list[str]) -> str:
    """Kennung eines Modells: die verwendeten Zusatzquellen (leer = nur die drei Quellen)."""
    return "+".join(extras)


def _sums(target: np.ndarray, block: np.ndarray, freq: np.ndarray, meta: dict):
    """f4-Blocksummen für alle Quellen (erst die drei festen, dann die Zusatzquellen)."""
    labels = list(meta["groups"])
    names = meta["sources"] + meta["extra"]
    left = freq[[labels.index(s) for s in names]]
    right = freq[[labels.index(s) for s in meta["outgroups"]]]
    return names, *qpadm.block_sums(target, left, right, block)


def _choose(sums: np.ndarray, counts: np.ndarray, n_base: int) -> list[int]:
    """Die drei festen Quellen; eine Zusatzquelle kommt hinzu, solange die beste einen
    deutlichen Beitrag leistet."""
    used, candidates = list(range(n_base)), list(range(n_base, sums.shape[1]))
    while candidates:
        trials = []
        for c in candidates:
            r = qpadm.estimate(sums[:, used + [c]], counts)
            trials.append((float(r["weights"][-1] / r["se"][-1]), float(r["weights"][-1]), c))
        z, share, c = max(trials)
        if z < Z_ADD or share < MIN_EXTRA:
            break
        used.append(c)
        candidates.remove(c)
    return sorted(used)


def _fit(sums: np.ndarray, counts: np.ndarray, sources: list[int]) -> dict | None:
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
        if len(sources) == 1 or r["weights"][worst] / r["se"][worst] < MIN_Z:
            return None
        dropped[sources[worst]] = max(0.0, float(r["weights"][worst] + INTERVAL * r["se"][worst]))
        del sources[worst]


def _without_each_outgroup(sums: np.ndarray, counts: np.ndarray, sources: list[int]) -> np.ndarray:
    """Anteile, wenn je eine Außengruppe fehlt (der Bezugspunkt bleibt): zeigt, wie stark das
    Ergebnis an der Auswahl der Außengruppen hängt."""
    m = sums.shape[2]
    chosen = sums[:, sources]
    return np.array([qpadm.point(chosen[:, :, [k for k in range(m) if k != j]], counts)
                     for j in range(m)])


def _estimate(names: list[str], sums: np.ndarray, counts: np.ndarray, meta: dict,
              sources: list[str] | None, check_fit: bool, spread: bool) -> dict:
    out = {"snps": int(counts.sum())}
    if counts.sum() < MIN_SNPS:
        return out | {"fits": False, "reason": f"Nur {int(counts.sum())} gemeinsame SNPs mit den "
                                               "alten Genomen – zu wenig."}
    used = _choose(sums, counts, len(meta["sources"])) if sources is None \
        else sorted(names.index(s) for s in sources)
    fit = _fit(sums, counts, used)
    if fit is None or (check_fit and fit["chisq"] > MAX_CHISQ):
        return out | {"fits": False, "reason": NOT_COVERED}
    low = fit["weights"] - INTERVAL * fit["se"]
    high = fit["weights"] + INTERVAL * fit["se"]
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


def estimate(target: np.ndarray, block: np.ndarray, freq: np.ndarray, meta: dict,
             sources: list[str] | None = None, check_fit: bool = True, spread: bool = True) -> dict:
    """Anteile für ein Ziel (Allelfrequenz je SNP der Referenz, NaN = fehlt).

    Ohne `sources` wird das Modell gewählt: die drei festen Quellen, dazu Zusatzquellen mit
    deutlichem Beitrag. Mit `sources` wird genau dieses Modell gerechnet (für Vergleichswerte).
    `check_fit` prüft die Güte der Anpassung – sinnvoll nur für Einzelpersonen: Bei ganzen
    Gruppen sind die Fehler so klein, dass jedes vereinfachte Modell durchfällt. `spread`
    weitet die Spanne um die Abhängigkeit von der Auswahl der Außengruppen."""
    names, sums, counts = _sums(target, block, freq, meta)
    return _estimate(names, sums, counts, meta, sources, check_fit, spread)


def _blocks(con, n_snps: int) -> np.ndarray:
    """Jackknife-Block je SNP der Referenz."""
    aadr.load_snps(con, "deep")
    rows = con.execute(
        "SELECT idx, (CAST(chrom AS BIGINT) * 1000000000 + pos) // ? FROM deep_snp", [BLOCK_BP]
    ).fetchall()
    block = np.full(n_snps, -1, dtype=np.int64)
    block[[r[0] for r in rows]] = [r[1] for r in rows]
    return block


def _all_models(target: np.ndarray, block: np.ndarray, freq: np.ndarray, meta: dict) -> dict:
    """Anteile eines Ziels in jedem Modell (Kennung -> Anteile der verwendeten Quellen)."""
    names, sums, counts = _sums(np.where(block >= 0, target, np.nan), block, freq, meta)
    out = {}
    for size in range(len(meta["extra"]) + 1):
        for extras in combinations(meta["extra"], size):
            r = _estimate(names, sums, counts, meta, meta["sources"] + list(extras),
                          check_fit=False, spread=False)
            if r["fits"]:
                out[model_key(list(extras))] = [round(x, 4) for x in r["shares"]]
    return out


def reference(con, log=print) -> dict:
    """Dieselbe Schätzung für heutige Bevölkerungen (zum Vergleich, in jedem Modell) und für
    vorgeschichtliche Gruppen mit bekannter Zusammensetzung (zur Prüfung des Verfahrens).
    Hängt nur von den Referenzdaten ab und wird deshalb einmal berechnet und abgelegt."""
    cache = aadr.aadr_dir() / "ancient_reference.json"
    # alles, wovon die Vergleichswerte abhängen; ändert sich etwas davon, wird neu gerechnet
    key = {"version": aadr.ANCIENT_VERSION, "min_z": MIN_Z, "comparison": COMPARISON,
           "array": COMPARISON_ARRAY if aadr.available() else {}, "checks": list(CHECKS),
           "solver": 2}
    if cache.exists():
        stored = json.loads(cache.read_text(encoding="utf-8"))
        if stored.get("key") == key:
            return stored
    log("  Vergleichswerte für heutige und vorgeschichtliche Gruppen (einmalig)")
    freq, meta = aadr.load_ancient()
    block = _blocks(con, freq.shape[1])
    labels = list(meta["groups"])

    checks = []
    for label in meta["checks"]:
        shares = _all_models(freq[labels.index(label)], block, freq, meta).get("")
        if shares:
            checks.append({"name": CHECKS[label][0], "known": CHECKS[label][1],
                           "n": len(meta["groups"][label]), "shares": shares})
    populations = []
    for label, name in COMPARISON.items():
        if label in labels:
            populations.append({"name": name, "n": len(meta["groups"][label]), "array": False,
                                "models": _all_models(freq[labels.index(label)], block, freq, meta)})
    if aadr.available() and aadr.snps_available("ho"):
        aadr.load_snps(con, "ho")
        pairs = con.execute(
            """SELECT h.idx, d.idx, h.a1 = d.a1 FROM ho_snp h
               JOIN deep_snp d ON d.chrom = h.chrom AND d.pos = h.pos
               WHERE (h.a1 = d.a1 AND h.a2 = d.a2) OR (h.a1 = d.a2 AND h.a2 = d.a1)"""
        ).fetchall()
        ho_idx = np.array([p[0] for p in pairs])
        deep_idx = np.array([p[1] for p in pairs])
        same = np.array([p[2] for p in pairs])
        packed, modern = aadr.load()
        groups = np.array([p["group"] for p in modern["people"]])
        for label, name in COMPARISON_ARRAY.items():
            members = np.nonzero(groups == label)[0]
            if not len(members):
                continue
            counts = aadr.decode(packed[members], ho_idx).astype(np.float32)
            called = (counts >= 0).sum(axis=0)
            first = np.divide(np.maximum(counts, 0).sum(axis=0), 2 * called,
                              out=np.full(len(ho_idx), np.nan), where=called > 0)
            target = np.full(freq.shape[1], np.nan)
            target[deep_idx] = np.where(same, first, 1 - first)
            populations.append({"name": name, "n": int(len(members)), "array": True,
                                "models": _all_models(target, block, freq, meta)})
    result = {"key": key, "checks": checks,
              "populations": [p for p in populations if p["models"]]}
    cache.write_text(json.dumps(result), encoding="utf-8")
    return result


def _outside_europe(con) -> bool:
    """Zeigt die Weltregionen-Analyse Herkunft, für die das Modell keine Quellen hat?
    Nordasiatische Herkunft erscheint dort als Ostasien mit etwas Amerika (gemessen bei Samen
    und Russen); deshalb zählt Amerika nur, soweit es Ostasien übersteigt."""
    stored = store.get_meta(con, "ancestry")
    if not stored or stored.get("source") != store.get_meta(con, "source"):
        return False
    result = stored["result"]
    if not result.get("available"):
        return False
    share = {s["id"]: s["share"] for s in result["superpopulations"]}
    return (share.get("AFR", 0.0) >= WORLD_LIMIT
            or share.get("AMR", 0.0) - share.get("EAS", 0.0) >= WORLD_LIMIT)


def compute(con, log=print) -> dict:
    if not aadr.ancient_available():
        return {"available": False, "reason": "Die Referenz mit alten Genomen ist nicht geladen "
                                              "('dnareader fetch-reference' lädt sie nach)."}
    if _outside_europe(con):
        return {"available": False, "reason": OUTSIDE}
    freq, meta = aadr.load_ancient()
    idx, own, place, n_imputed = ancestry_fine.user_genotypes(con, "deep")
    target = np.full(freq.shape[1], np.nan)
    target[idx] = own / 2.0
    block = np.full(freq.shape[1], -1, dtype=np.int64)
    block[idx] = place // BLOCK_BP
    names, sums, counts = _sums(target, block, freq, meta)
    result = _estimate(names, sums, counts, meta, None, check_fit=True, spread=True)
    if not result["fits"]:
        return {"available": False, "reason": result["reason"], "snps": result["snps"]}
    log(f"  {result['snps']:,} SNPs".replace(",", "."))
    extras = [s for s in result["sources"] if s in meta["extra"]]
    # zur Einordnung: dieselbe Probe im einfachen Modell mit nur den drei festen Quellen
    simple = _estimate(names, sums, counts, meta, meta["sources"], check_fit=False, spread=False) \
        if extras else None
    return {
        "available": True,
        "snps": result["snps"],
        "snps_imputed": n_imputed,
        "model": model_key(extras),
        "components": [
            {"id": s, **COMPONENTS[s], "share": result["shares"][i], "low": result["low"][i],
             "high": result["high"][i], "individuals": len(meta["groups"][s])}
            for i, s in enumerate(result["sources"])
        ],
        "simple": simple["shares"] if simple and simple["fits"] else None,
        "reference": reference(con, log),
    }
