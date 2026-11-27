"""HLA-Typen aus den SNPs der HLA-Region vorhersagen.

Ein einzelner Marker-SNP trifft einen HLA-Typ nur ungefähr. Hier lernt für jeden klinisch
wichtigen Typ ein Modell (logistische Regression mit Ridge-Strafe) aus allen Chip-SNPs im
Umkreis des Gens, welche Personen des 1000-Genomes-Panels Träger sind – deren HLA-Typen sind
im Labor bestimmt. Wie gut das Modell trifft, wird per Kreuzvalidierung gemessen und beim
Befund angegeben. Eine vollwertige HLA-Typisierung ersetzt das nicht.
"""

import numpy as np

from .. import panel, store
from ..findings import Finding
from ..refdata import hla as ref

WINDOW = 500_000
RIDGE = 5.0
FOLDS = 5
MIN_CARRIERS = 25
# Mitte der Gene auf Chromosom 6 (GRCh37)
GENE_POSITION = {"A": 29_912_000, "C": 31_238_000, "B": 31_323_000,
                 "DRB1": 32_552_000, "DQB1": 32_631_000}
PGX_SOURCE = {"label": "CPIC-Leitlinien zu HLA-Typen", "url": "https://cpicpgx.org/genes-drugs/"}

TARGETS = [
    {"id": "hla_b5701", "gene": "B", "allele": "57:01", "name": "HLA-B*57:01", "category": "pharma",
     "replaces": "hla_b5701", "drugs": ["Abacavir", "Flucloxacillin"], "carrier_level": "hoch",
     "carrier": "Etwa die Hälfte der Träger entwickelt unter Abacavir eine schwere Überempfindlichkeitsreaktion; das Medikament ist bei Trägern kontraindiziert. Auch das Risiko einer Leberschädigung durch Flucloxacillin ist erhöht.",
     "clear": "Das Risiko einer Abacavir-Überempfindlichkeit ist gering. Vor einer Abacavir-Therapie wird trotzdem immer ein klinischer HLA-Test gemacht.",
     "source": PGX_SOURCE},
    {"id": "hla_a3101", "gene": "A", "allele": "31:01", "name": "HLA-A*31:01", "category": "pharma",
     "drugs": ["Carbamazepin"], "carrier_level": "erhoeht",
     "carrier": "Träger haben unter Carbamazepin ein erhöhtes Risiko für schwere Hautreaktionen. CPIC empfiehlt, bei Trägern auf Carbamazepin zu verzichten, wenn es Alternativen gibt.",
     "clear": "Kein Hinweis auf ein erhöhtes Risiko für Carbamazepin-Hautreaktionen durch diesen Typ.",
     "source": PGX_SOURCE},
    {"id": "hla_b1502", "gene": "B", "allele": "15:02", "name": "HLA-B*15:02", "category": "pharma",
     "drugs": ["Carbamazepin", "Oxcarbazepin", "Phenytoin"], "carrier_level": "hoch",
     "carrier": "Träger haben unter Carbamazepin, Oxcarbazepin und Phenytoin ein stark erhöhtes Risiko für lebensbedrohliche Hautreaktionen (Stevens-Johnson-Syndrom). Der Typ kommt fast nur bei südostasiatischer Herkunft vor.",
     "clear": "Der Typ kommt fast nur bei südostasiatischer Herkunft vor und liegt hier wahrscheinlich nicht vor.",
     "source": PGX_SOURCE},
    {"id": "hla_b5801", "gene": "B", "allele": "58:01", "name": "HLA-B*58:01", "category": "pharma",
     "drugs": ["Allopurinol"], "carrier_level": "hoch",
     "carrier": "Träger haben unter Allopurinol ein stark erhöhtes Risiko für schwere Hautreaktionen; CPIC rät bei Trägern von Allopurinol ab.",
     "clear": "Kein Hinweis auf ein erhöhtes Risiko für schwere Allopurinol-Hautreaktionen durch diesen Typ.",
     "source": PGX_SOURCE},
    {"id": "hla_b27_typed", "gene": "B", "allele": "27", "name": "HLA-B27", "category": "gesundheit",
     "replaces": "hla_b27", "carrier_level": "info",
     "carrier": "Etwa 6–9 % der Mitteleuropäer tragen B27. Nur ein kleiner Teil erkrankt an Morbus Bechterew (etwa 2–5 %); bei chronischem tiefem Rückenschmerz mit Morgensteifigkeit ist der Befund aber ein wichtiger Hinweis für die Rheumatologie.",
     "clear": "Über 90 % der Menschen mit Morbus Bechterew sind B27-positiv; ohne B27 ist die Erkrankung selten.",
     "source": {"label": "Evans et al. 2011, Nat Genet", "url": "https://pubmed.ncbi.nlm.nih.gov/21743469/"}},
]
CELIAC = {"DQ2.5": "02:01", "DQ8": "03:02", "DQ2.2": "02:02"}


def carries(typed: dict, gene: str, allele: str) -> bool | None:
    """Trägt die Person den Typ? None, wenn das Gen nicht typisiert ist."""
    if gene not in typed:
        return None
    return any(option.startswith(allele) for entry in typed[gene] for option in entry.split("/"))


def fit_logistic(x: np.ndarray, y: np.ndarray, ridge: float = RIDGE, iterations: int = 30) -> np.ndarray:
    """Logistische Regression mit Ridge-Strafe (Newton-Verfahren). x enthält bereits eine
    Einser-Spalte an erster Stelle; der Achsenabschnitt bleibt unbestraft."""
    beta = np.zeros(x.shape[1])
    penalty = np.eye(x.shape[1]) * ridge
    penalty[0, 0] = 0.0
    for _ in range(iterations):
        p = 1.0 / (1.0 + np.exp(-np.clip(x @ beta, -30, 30)))
        gradient = x.T @ (p - y) + penalty @ beta
        hessian = (x * (p * (1.0 - p))[:, None]).T @ x + penalty
        step = np.linalg.solve(hessian, gradient)
        beta -= step
        if np.abs(step).max() < 1e-6:
            break
    return beta


def predict(x: np.ndarray, beta: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x @ beta, -30, 30)))


def cross_validate(x: np.ndarray, y: np.ndarray, seed: int = 1) -> dict:
    """Vorhersagen für jede Person aus einem Modell, das sie nicht gesehen hat."""
    rng = np.random.default_rng(seed)
    fold = np.empty(len(y), dtype=int)
    for value in (0, 1):  # Träger gleichmäßig auf die Teile verteilen
        members = rng.permutation(np.nonzero(y == value)[0])
        fold[members] = np.arange(len(members)) % FOLDS
    held_out = np.empty(len(y))
    for k in range(FOLDS):
        train = fold != k
        held_out[~train] = predict(x[~train], fit_logistic(x[train], y[train]))
    called = held_out >= 0.5
    carriers, others = y == 1, y == 0
    return {
        "sensitivity": float((called & carriers).sum() / max(carriers.sum(), 1)),
        "specificity": float((~called & others).sum() / max(others.sum(), 1)),
        "ppv": float((called & carriers).sum() / max(called.sum(), 1)),
        "carriers": int(carriers.sum()), "samples": int(len(y)),
    }


def region_snps(con, chrom: str, centre: int, window: int = WINDOW):
    """Chip-SNPs im Umkreis einer Stelle: (Index im Panel, eigene Alt-Allel-Zahl)."""
    result = con.execute(
        """
        SELECT b.idx, length(g.genotype) - length(replace(g.genotype, b.alt, '')) AS dosage
        FROM panel_bim b JOIN genotypes g ON g.chrom = b.chrom AND g.pos = b.pos
        WHERE b.chrom = ? AND b.pos BETWEEN ? AND ? AND b.unique_pos
          AND regexp_full_match(g.genotype, '[ACGT]{2}')
          AND length(replace(replace(g.genotype, b.ref, ''), b.alt, '')) = 0
        ORDER BY b.idx
        """,
        [chrom, centre - window, centre + window],
    ).fetchnumpy()
    return result["idx"].astype(np.int64), result["dosage"].astype(np.float64)


def predict_carrier(con, bed, labels: dict, table, group, exclude, chrom: str, centre: int,
                    window: int = WINDOW) -> dict:
    """Wahrscheinlichkeit, dass die eigene Probe ein Merkmal trägt, das bei den
    Referenzpersonen bekannt ist (labels: Person -> True/False), vorhergesagt aus den
    Chip-SNPs der Umgebung – samt per Kreuzvalidierung gemessener Treffsicherheit."""
    idx, own = region_snps(con, chrom, centre, window)
    if len(idx) < 30:
        return {"available": False, "reason": f"Nur {len(idx)} Chip-SNPs in der Region."}
    rows = [i for i, s in enumerate(bed.samples) if s not in exclude and labels.get(s) is not None]
    y_all = np.array([labels[bed.samples[i]] for i in rows], dtype=float)
    in_group = np.array([group is None or table[bed.samples[i]]["superpop"] == group for i in rows])
    # in der eigenen Weltregion lernen, wenn es dort genug Träger gibt – die Kopplung
    # zwischen den SNPs und dem Merkmal unterscheidet sich zwischen Bevölkerungen
    enough = min(y_all[in_group].sum(), (1 - y_all[in_group]).sum()) >= MIN_CARRIERS
    use = in_group if enough else np.ones(len(rows), dtype=bool)
    if min(y_all[use].sum(), (1 - y_all[use]).sum()) < MIN_CARRIERS:
        return {"available": False,
                "reason": "Zu wenige Träger unter den Referenzpersonen, um ein Modell zu lernen."}
    genotypes = bed.read(idx)[:, np.array(rows)[use]].astype(np.float64)
    mean, sd = genotypes.mean(axis=1), genotypes.std(axis=1)
    keep = sd > 0.1
    features = ((genotypes[keep] - mean[keep, None]) / sd[keep, None]).T
    x = np.column_stack([np.ones(len(features)), features])
    y = y_all[use]
    quality = cross_validate(x, y)
    own_x = np.concatenate([[1.0], (own[keep] - mean[keep]) / sd[keep]])
    probability = float(predict(own_x[None, :], fit_logistic(x, y))[0])
    return {"available": True, "probability": probability, "snps": int(keep.sum()),
            "trained_on": "eigene Weltregion" if use is in_group else "alle Weltregionen", **quality}


def _call(con, bed, typed, table, group, exclude, gene: str, allele: str) -> dict:
    """Trägerwahrscheinlichkeit für einen HLA-Typ samt gemessener Treffsicherheit."""
    labels = {s: carries(t, gene, allele) for s, t in typed.items()}
    return predict_carrier(con, bed, labels, table, group, exclude, "6", GENE_POSITION[gene])


def _quality_note(call: dict) -> str:
    return (f"Treffsicherheit des Modells, gemessen an {call['samples']} Referenzpersonen "
            f"({call['trained_on']}, davon {call['carriers']} Träger): erkennt "
            f"{round(call['sensitivity'] * 100)} % der Träger, stuft "
            f"{round(call['specificity'] * 100)} % der Nicht-Träger richtig ein. Von den als Träger "
            f"Eingestuften sind {round(call['ppv'] * 100)} % tatsächlich Träger. "
            f"Grundlage: {call['snps']} SNPs um das Gen.")


def _confidence(call: dict) -> str:
    return "B" if call["sensitivity"] >= 0.9 and call["ppv"] >= 0.9 else "C"


def _verdict(probability: float) -> str:
    return "carrier" if probability >= 0.8 else "clear" if probability <= 0.2 else "unsure"


def compute(con, exclude_samples=()) -> list[dict]:
    """Befunde zu den klinisch wichtigen HLA-Typen. Braucht das auf den Chip zugeschnittene
    Panel (panel.build) und die HLA-Typen der Referenzpersonen."""
    if not ref.available() or not panel.built_for(con):
        return []
    bed = panel.Bed()
    typed, table = ref.load(), panel.sample_table()
    stored = store.get_meta(con, "ancestry")
    group = None
    if stored and stored["source"] == store.get_meta(con, "source") and stored["result"].get("available"):
        top = stored["result"]["superpopulations"][0]
        group = top["id"] if top["share"] >= 0.8 else None
    exclude = set(exclude_samples)
    findings = []

    for target in TARGETS:
        call = _call(con, bed, typed, table, group, exclude, target["gene"], target["allele"])
        f = Finding(id=target["id"], module="hla", category=target["category"],
                    title=f"{target['name']} (aus SNPs vorhergesagt)", gene=f"HLA-{target['gene']}",
                    drugs=target.get("drugs", []), sources=[target["source"]])
        if not call["available"]:
            f.status, f.summary = "nicht_bestimmbar", "Nicht bestimmbar: " + call["reason"]
        else:
            verdict, p = _verdict(call["probability"]), round(call["probability"] * 100)
            f.confidence = _confidence(call)
            f.notes = [_quality_note(call),
                       "Vorhersage aus SNPs, keine HLA-Typisierung. Vor einer Therapieentscheidung "
                       "gehört ein klinischer HLA-Test."]
            if verdict == "carrier":
                f.level, f.detail = target["carrier_level"], target["carrier"]
                f.summary = f"Wahrscheinlich Träger von {target['name']} (Wahrscheinlichkeit {p} %)."
            elif verdict == "clear":
                f.level, f.detail = "normal", target["clear"]
                f.summary = f"Wahrscheinlich kein {target['name']} (Träger-Wahrscheinlichkeit {p} %)."
            else:
                f.level, f.confidence = "info", "C"
                f.summary = f"Unklar, ob {target['name']} vorliegt (Träger-Wahrscheinlichkeit {p} %)."
                f.detail = "Die SNPs der Region erlauben keine eindeutige Zuordnung."
        findings.append(f.to_dict() | {"replaces": target.get("replaces")})

    findings.append(_celiac(con, bed, typed, table, group, exclude))
    return findings


def _celiac(con, bed, typed, table, group, exclude) -> dict:
    calls = {name: _call(con, bed, typed, table, group, exclude, "DQB1", allele)
             for name, allele in CELIAC.items()}
    f = Finding(
        id="celiac_hla_typed", module="hla", category="gesundheit", gene="HLA-DQB1",
        title="Zöliakie – HLA-Risikotypen (aus SNPs vorhergesagt)",
        sources=[{"label": "Monsuur et al. 2008, PLoS One", "url": "https://pubmed.ncbi.nlm.nih.gov/18509540/"}],
    )
    if not all(c["available"] for c in calls.values()):
        f.status = "nicht_bestimmbar"
        f.summary = "Nicht bestimmbar: " + next(c["reason"] for c in calls.values() if not c["available"])
        return f.to_dict() | {"replaces": "celiac_hla"}
    verdicts = {name: _verdict(c["probability"]) for name, c in calls.items()}
    present = [name for name, v in verdicts.items() if v == "carrier"]
    f.confidence = max(_confidence(c) for c in calls.values())  # die schwächste der drei Stufen
    f.notes = [f"{name}: Träger-Wahrscheinlichkeit {round(c['probability'] * 100)} %. " + _quality_note(c)
               for name, c in calls.items()]
    f.notes.append("Vorhersage aus SNPs über das Gen HLA-DQB1; das zweite beteiligte Gen (HLA-DQA1) "
                   "wird nicht eigens geprüft.")
    if present:
        f.level = "info"
        f.summary = "HLA-Risikotyp für Zöliakie wahrscheinlich vorhanden: " + ", ".join(present) + "."
        f.detail = ("Etwa 30–40 % der Europäer tragen einen dieser Typen, aber nur ein kleiner Teil "
                    "erkrankt. Der Befund ist Voraussetzung, kein Nachweis. Bei passenden Beschwerden "
                    "hilft ein Antikörpertest.")
        f.risk = [{"label": "Lebenszeitrisiko Zöliakie", "value": "etwa 3 % (Bevölkerung: rund 1 %)"}]
    elif all(v == "clear" for v in verdicts.values()):
        f.level = "normal"
        f.summary = "Weder DQ2.5 noch DQ8 noch DQ2.2 – Zöliakie sehr unwahrscheinlich."
        f.detail = ("Fast alle Zöliakie-Betroffenen tragen einen dieser drei Typen. Ohne sie ist die "
                    "Erkrankung sehr unwahrscheinlich.")
        f.risk = [{"label": "Lebenszeitrisiko Zöliakie", "value": "deutlich unter 1 %"}]
    else:
        f.level, f.confidence = "info", "C"
        f.summary = "Unklar, ob ein HLA-Risikotyp für Zöliakie vorliegt."
        f.detail = "Für mindestens einen der drei Typen erlauben die SNPs keine eindeutige Zuordnung."
    return f.to_dict() | {"replaces": "celiac_hla"}


def stored(con) -> tuple[list[Finding], set[str]]:
    """Gespeicherte Befunde und die Kennungen der einfacheren Befunde, die sie ersetzen."""
    meta = store.get_meta(con, "hla")
    if not meta or meta["source"] != store.get_meta(con, "source"):
        return [], set()
    findings, replaced = [], set()
    for entry in meta["findings"]:
        entry = dict(entry)
        replaces = entry.pop("replaces", None)
        finding = Finding(**entry)
        findings.append(finding)
        if replaces and finding.status == "ok":
            replaced.add(replaces)
    return findings, replaced
