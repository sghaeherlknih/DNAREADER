"""Polygene Risikoscores: gewichtete Summe über viele SNPs, eingeordnet gegen die
Referenzpersonen des 1000-Genomes-Panels, deren Score auf genau denselben SNPs berechnet
wird.

Eigene Genotypen: gemessene SNPs plus imputierte (erwartete Alt-Allel-Zahl). Zwei
Korrekturen machen die Einordnung genauer:
  - Abstammung: Scores verschieben sich entlang der genetischen Hauptachsen (in Europa etwa
    von Nord nach Süd). Der Vergleich erfolgt deshalb nach Herausrechnen der ersten vier
    Hauptkomponenten.
  - Imputation: Aus den Genotyp-Wahrscheinlichkeiten folgt, wie unsicher der eigene Score
    ist; daraus entsteht ein Bereich statt eines einzelnen Perzentils.
"""

import math

import numpy as np

from .. import config, impute, panel, store
from ..findings import Finding
from ..refdata import kgp, pgs

MIN_COVERAGE = 0.5
N_PCS = 4
# Die Varianz aus den Genotyp-Wahrscheinlichkeiten unterstellt unabhängige Fehler je SNP.
# Benachbarte SNPs irren aber gemeinsam; der Faktor gleicht das an die im Test mit
# Referenzpersonen beobachteten Abweichungen an (siehe scripts/verify_imputation.py):
# Bei zwei Personen und acht Scores lag der tatsächliche Fehler in 90 % der Fälle unter dem
# Vierfachen der so berechneten Standardabweichung.
UNCERTAINTY_INFLATION = 2.5
_MATCHED = """
    SELECT p.id, p.chrom, p.pos, p.ref, p.alt,
           sum(CASE WHEN w.effect_allele = p.alt THEN w.weight ELSE -w.weight END) AS weight,
           sum(abs(w.weight)) AS abs_weight
    FROM pgs_weights w
    JOIN imp_pvar p ON p.chrom = w.chrom AND p.pos = w.pos AND p.unique_pos
    WHERE w.pgs_id = ?
      AND ((w.effect_allele = p.alt AND (w.other_allele IS NULL OR contains(w.other_allele, p.ref)))
        OR (w.effect_allele = p.ref AND (w.other_allele IS NULL OR contains(w.other_allele, p.alt))))
    GROUP BY ALL
"""


def pct(x: float) -> str:
    return f"{round(x * 100)} %"


def normal_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def absolute_risk(z: float, or_per_sd: float, average_risk: float) -> float:
    """Individuelles Risiko im logistischen Modell: Die Chance ändert sich je
    Standardabweichung um den Faktor or_per_sd; der Achsenabschnitt ist so gewählt, dass
    das Mittel über alle Scores dem durchschnittlichen Risiko entspricht."""
    beta = math.log(or_per_sd)
    grid = np.linspace(-6.0, 6.0, 2401)
    density = np.exp(-0.5 * grid**2)
    density /= density.sum()

    def mean_risk(intercept):
        return float((density / (1.0 + np.exp(-(intercept + beta * grid)))).sum())

    lo, hi = -15.0, 15.0
    for _ in range(60):  # Bisektion; mean_risk wächst monoton mit dem Achsenabschnitt
        mid = (lo + hi) / 2.0
        lo, hi = (mid, hi) if mean_risk(mid) < average_risk else (lo, mid)
    return 1.0 / (1.0 + math.exp(-((lo + hi) / 2.0 + beta * z)))


def _panel_scores(con, pgs_id: str) -> tuple[dict[str, float], dict]:
    """Schreibt die Gewichte der SNPs, für die eine eigene Dosis vorliegt, und lässt plink2
    damit alle Referenzpersonen bewerten. Gibt deren Scores und die eigenen Kennzahlen zurück."""
    total, total_abs = con.execute(
        "SELECT count(*), sum(abs(weight)) FROM pgs_weights WHERE pgs_id = ?", [pgs_id]
    ).fetchone()
    rows = con.execute(
        f"""
        WITH m AS ({_MATCHED})
        SELECT m.id, m.alt, m.weight, m.abs_weight, i.dosage, i.imputed, i.prob, i.variance
        FROM m JOIN imputed i ON i.chrom = m.chrom AND i.pos = m.pos
                             AND i.ref = m.ref AND i.alt = m.alt
        """,
        [pgs_id],
    ).fetchall()
    stats = {"variants_total": total, "variants_used": len(rows)}
    if not rows or not total_abs:
        return {}, stats | {"coverage": 0.0}
    weights = np.array([r[2] for r in rows])
    dosage = np.array([r[4] for r in rows])
    imputed = np.array([r[5] for r in rows], dtype=bool)
    variance = np.array([r[7] for r in rows])
    stats |= {
        "coverage": float(sum(r[3] for r in rows) / total_abs),
        "user_score": float(weights @ dosage),
        "user_sd": float(np.sqrt(weights**2 @ variance)),
        "imputed_share": float(imputed.mean()),
        "imputed_certainty": float(np.mean([r[6] for r in rows if r[5]])) if imputed.any() else None,
    }

    work = panel.chip_dir() / "prs"
    work.mkdir(exist_ok=True)
    score_file = work / f"{pgs_id}.weights.tsv"
    with open(score_file, "w", newline="\n") as f:
        f.writelines(f"{var_id}\t{alt}\t{weight!r}\n" for var_id, alt, weight, *_ in rows)
    out = work / pgs_id
    kgp.plink2("--pfile", impute.prefix(), "--score", score_file, "1", "2", "3",
               "cols=scoresums", "--out", out)
    scores = {}
    with open(f"{out}.sscore", encoding="utf-8") as f:
        header = f.readline().lstrip("#").split()
        iid, value = header.index("IID"), header.index("SCORE1_SUM")
        for line in f:
            fields = line.split()
            scores[fields[iid]] = float(fields[value])
    for leftover in work.glob(f"{pgs_id}.*"):
        leftover.unlink()
    return scores, stats


def _ancestry(con) -> dict | None:
    stored = store.get_meta(con, "ancestry")
    result = stored["result"] if stored and stored["source"] == store.get_meta(con, "source") else None
    return result if result and result.get("available") else None


def _reference_group(result: dict | None) -> tuple[str | None, str, dict | None]:
    """Weltregion, gegen die verglichen wird (die eigene, wenn sie klar überwiegt), und die
    dazu passende Hauptkomponentenanalyse."""
    if not result:
        return None, "alle Weltregionen", None
    top = result["superpopulations"][0]
    regional = result.get("pca_regional")
    if top["share"] >= 0.8:
        return top["id"], top["name"], regional if regional and regional["superpop"] == top["id"] else None
    return None, "alle Weltregionen", result["pca"]


def position(own: float, scores: dict[str, float], ref_ids: list[str], pca: dict | None) -> dict:
    """Lage des eigenen Scores unter den Referenzpersonen, roh und – wenn Hauptkomponenten
    vorliegen – nach Herausrechnen der Abstammung."""
    reference = np.array([scores[i] for i in ref_ids])
    sd = reference.std(ddof=1)
    z_raw = (own - reference.mean()) / sd
    out = {"z": z_raw, "z_raw": z_raw, "sd": sd, "adjusted": False,
           "empirical": float((reference < own).mean()), "n": len(ref_ids)}
    if not pca or not pca.get("ids"):
        return out
    coords = {iid: sample[:N_PCS] for iid, sample in zip(pca["ids"], pca["samples"])}
    rows = [i for i in ref_ids if i in coords]
    if len(rows) < 50:
        return out
    x = np.column_stack([np.ones(len(rows)), np.array([coords[i] for i in rows])])
    y = np.array([scores[i] for i in rows])
    beta = np.linalg.lstsq(x, y, rcond=None)[0]
    residuals = y - x @ beta
    sd = residuals.std(ddof=N_PCS + 1)
    own_residual = own - np.array([1.0, *pca["user"][:N_PCS]]) @ beta
    return out | {"z": own_residual / sd, "sd": sd, "adjusted": True, "n": len(rows),
                  "empirical": float((residuals < own_residual).mean())}


def compute(con, log=print) -> list[dict]:
    if not impute.done_for(con):
        raise RuntimeError("Die Imputation für diese Datei fehlt.")
    sex = (store.get_meta(con, "qc") or {}).get("sex")
    group, group_name, pca = _reference_group(_ancestry(con))
    excluded = set((store.get_meta(con, "imputation") or {}).get("excluded", []))
    table = panel.sample_table()
    findings = []
    for spec in pgs.selection():
        if spec.get("sex") and spec["sex"] != sex:
            continue
        scores, stats = _panel_scores(con, spec["id"])
        ref_ids = [iid for iid in scores
                   if iid not in excluded and (group is None or table[iid]["superpop"] == group)]
        where = position(stats["user_score"], scores, ref_ids, pca) \
            if stats["coverage"] >= MIN_COVERAGE and len(ref_ids) >= 50 else None
        findings.append(_finding(spec, stats, where, group, group_name, sex).to_dict())
        # Ergebnisse gehören nicht ins Terminal: Manche Scores liegen hinter der Schranke.
        log(f"  {spec['title']}: {'berechnet' if findings[-1]['status'] == 'ok' else 'nicht bestimmbar'}")
    return findings


def _finding(spec, stats, where, group, group_name, sex) -> Finding:
    f = Finding(
        id=f"prs_{spec['id']}",
        module="prs",
        category=spec.get("category", "gesundheit"),
        title=f"{spec['title']} – polygener Score",
        confidence="B",
        sources=[spec["source"], {"label": f"PGS Catalog {spec['id']}",
                                  "url": f"https://www.pgscatalog.org/score/{spec['id']}/"}],
        sensitive_topic=spec.get("sensitive_topic"),
    )
    used, total = stats["variants_used"], stats["variants_total"]
    if not total:
        f.status = "nicht_bestimmbar"
        f.summary = ("Nicht bestimmbar: Die Gewichte dieses Scores sind noch nicht geladen. Server "
                     "beenden und 'dnareader fetch-data', danach 'dnareader build-reference' ausführen.")
        return f
    if where is None:
        f.status = "nicht_bestimmbar"
        f.summary = (f"Nicht bestimmbar: Nur {pct(stats['coverage'])} des Scores sind durch "
                     f"gemessene oder imputierte SNPs abgedeckt ({used} von {total}).")
        return f

    z = where["z"]
    spread = UNCERTAINTY_INFLATION * stats["user_sd"] / where["sd"]
    as_percent = lambda value: min(99, max(1, round(normal_cdf(value) * 100)))  # noqa: E731
    shown, low, high = as_percent(z), as_percent(z - 1.645 * spread), as_percent(z + 1.645 * spread)
    percentile = normal_cdf(z)
    # bei Merkmalen ohne "gut" und "schlecht" (Körpergröße) gibt es keine Warnstufe
    f.level = ("info" if spec.get("neutral") else
               "hoch" if percentile >= 0.95 else "erhoeht" if percentile >= 0.80 else "normal")
    label = ("deutlich überdurchschnittlich" if percentile >= 0.95 else
             "überdurchschnittlich" if percentile >= 0.80 else
             "unterdurchschnittlich" if percentile <= 0.20 else "durchschnittlich")
    f.summary = (f"Perzentil {shown} (Bereich {low}–{high}): höher als bei {shown} % der "
                 f"Referenzpersonen ({label}).")
    f.detail = (f"Polygener Score für {spec['trait']}. Er fasst {config.thousands(used)} SNPs "
                f"zusammen und wird mit {where['n']} Referenzpersonen "
                f"({group_name}) verglichen, deren Score auf denselben SNPs berechnet ist. "
                + spec.get("advice", ""))
    f.risk = [
        {"label": "Abstand vom Durchschnitt", "value": f"{z:+.2f} Standardabweichungen".replace(".", ",")},
        {"label": "Bereich durch Imputation (90 %)", "value": f"Perzentil {low} bis {high}"},
        {"label": "Perzentil (direkt ausgezählt)", "value": f"{round(where['empirical'] * 100)}"},
    ]
    if where["adjusted"]:
        f.risk.append({"label": "Perzentil ohne Abstammungskorrektur",
                       "value": f"{as_percent(where['z_raw'])}"})
    if spec.get("lifetime_risk"):
        risks = spec["lifetime_risk"]
        average = risks.get(sex) or sum(risks.values()) / len(risks)
        f.risk += [
            {"label": "Geschätztes Lebenszeitrisiko",
             "value": f"etwa {pct(absolute_risk(z, spec['or_per_sd'], average))} (Bereich "
                      f"{pct(absolute_risk(z - 1.645 * spread, spec['or_per_sd'], average))} bis "
                      f"{pct(absolute_risk(z + 1.645 * spread, spec['or_per_sd'], average))})"},
            {"label": "Durchschnittliches Lebenszeitrisiko", "value": f"etwa {pct(average)}"},
        ]
        f.sources.append(spec["lifetime_source"])
        f.notes.append(
            f"Das Lebenszeitrisiko ist eine Modellrechnung: {str(spec['or_per_sd']).replace('.', ',')}-fache Chance je "
            f"Standardabweichung ({spec['or_source']}), angewendet auf das durchschnittliche "
            "Risiko. Alter, Lebensstil und Familiengeschichte sind nicht berücksichtigt."
        )
    f.notes.append(
        f"Abdeckung: {pct(stats['coverage'])} des Score-Gewichts ({used:,} von {total:,} SNPs)"
        .replace(",", ".")
        + (f"; {pct(stats['imputed_share'])} davon imputiert mit mittlerer Sicherheit "
           f"{pct(stats['imputed_certainty'])}." if stats["imputed_certainty"] else ".")
    )
    f.notes.append(
        "Der Bereich gibt an, wie weit der Score durch die statistisch ergänzten Genotypen "
        "schwanken kann (90 %). Er sagt nichts darüber, wie gut der Score das Merkmal oder die "
        "Erkrankung überhaupt vorhersagt."
    )
    f.notes.append(
        "Die Abstammung ist herausgerechnet (erste vier Hauptkomponenten innerhalb der "
        "Vergleichsgruppe)." if where["adjusted"] else
        "Ohne Abstammungskorrektur, weil keine passende Hauptkomponentenanalyse vorliegt."
    )
    if group != "EUR":
        f.notes.append(
            "Polygene Scores sind überwiegend an Menschen europäischer Abstammung entwickelt und "
            "außerhalb davon weniger treffsicher."
            + (" Bei gemischter Herkunft ist das Perzentil nur eingeschränkt aussagekräftig."
               if group is None else "")
        )
    return f


def stored(con) -> list[Finding]:
    """Gespeicherte Befunde für die aktuell eingelesene Datei."""
    meta = store.get_meta(con, "prs")
    if not meta or meta["source"] != store.get_meta(con, "source"):
        return []
    return [Finding(**f) for f in meta["findings"]]
