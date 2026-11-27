"""Blutgruppe im AB0-System.

Die Blutgruppe 0 beruht auf einer Deletion (rs8176719), die ein SNP-Chip in der Regel nicht
misst, die Gruppe B auf dem SNP rs8176746. Bei den Personen des 1000-Genomes-Panels sind
beide bekannt. Aus den Chip-SNPs der Umgebung lernt ein Modell – dasselbe geprüfte Verfahren
wie bei den HLA-Typen –, wie viele 0- und B-Allele jemand trägt; daraus folgt die Blutgruppe.
"""

import json
from pathlib import Path

from .. import panel, store
from ..findings import Finding
from ..refdata import kgp
from . import hla

ABO_POSITION = 136_135_000   # Gen ABO auf Chromosom 9 (GRCh37)
WINDOW = 300_000
O_DELETION, B_SNP = "rs8176719", "rs8176746"


def truth_file() -> Path:
    return kgp.panel_dir() / "abo_truth.json"


def load_truth() -> dict:
    """Je Panel-Person die Zahl der 0-Allele (Deletion) und der B-Allele; einmalig aus dem
    Panel gezogen und abgelegt."""
    if truth_file().exists():
        return json.loads(truth_file().read_text(encoding="utf-8"))
    work = kgp.panel_dir() / "abo_tmp"
    kgp.plink2("--pfile", kgp.panel_dir() / kgp.PANEL, "vzs", "--snps", f"{O_DELETION},{B_SNP}",
               "--export", "A-transpose", "--out", work)
    counts = {}
    with open(str(work) + ".traw", encoding="utf-8") as f:
        samples = [s.split("_")[-1] for s in f.readline().rstrip("\n").split("\t")[6:]]
        for line in f:
            p = line.rstrip("\n").split("\t")
            rsid, counted, other = p[1], p[4], p[5]
            values = [int(float(x)) for x in p[6:]]
            if rsid == O_DELETION:
                # 0-Allel = die kürzere Form (Deletion)
                o_is_counted = len(counted) < len(other)
                counts["o"] = [v if o_is_counted else 2 - v for v in values]
            else:
                # B-Allel = T auf dem Plus-Strang
                counts["b"] = [v if counted == "T" else 2 - v for v in values]
    for leftover in kgp.panel_dir().glob("abo_tmp.*"):
        leftover.unlink()
    truth = {s: {"o": o, "b": b} for s, o, b in zip(samples, counts["o"], counts["b"])}
    truth_file().write_text(json.dumps(truth), encoding="utf-8")
    return truth


def decide(p_o_any: float, p_o_two: float, p_b: float) -> str | None:
    """Blutgruppe aus den drei Wahrscheinlichkeiten (mindestens ein 0-Allel, zwei 0-Allele,
    mindestens ein B-Allel); None, wenn eine davon zu unsicher ist."""
    def sure(p):
        return True if p >= 0.8 else False if p <= 0.2 else None

    any_o, two_o, b = sure(p_o_any), sure(p_o_two), sure(p_b)
    if None in (two_o, b) or (not two_o and any_o is None):
        return None
    if two_o:
        return None if b else "0"   # zwei 0-Allele und ein B-Allel schließen sich aus
    if not b:
        return "A"
    return "B" if any_o else "AB"


def compute(con, exclude_samples=()) -> dict:
    """Befund zur Blutgruppe. Braucht das auf den Chip zugeschnittene Panel."""
    if not panel.built_for(con):
        return {}
    bed, table, truth = panel.Bed(), panel.sample_table(), load_truth()
    stored = store.get_meta(con, "ancestry")
    group = None
    if stored and stored["source"] == store.get_meta(con, "source") and stored["result"].get("available"):
        top = stored["result"]["superpopulations"][0]
        group = top["id"] if top["share"] >= 0.8 else None
    questions = {
        "mindestens ein 0-Allel": {s: t["o"] >= 1 for s, t in truth.items()},
        "zwei 0-Allele": {s: t["o"] == 2 for s, t in truth.items()},
        "mindestens ein B-Allel": {s: t["b"] >= 1 for s, t in truth.items()},
    }
    calls = {name: hla.predict_carrier(con, bed, labels, table, group, set(exclude_samples),
                                       "9", ABO_POSITION, WINDOW)
             for name, labels in questions.items()}
    f = Finding(
        id="blutgruppe_ab0", module="blood", category="merkmale", title="Blutgruppe (AB0-System)",
        gene="ABO", confidence="B",
        sources=[{"label": "Yamamoto et al. 1990, Nature", "url": "https://pubmed.ncbi.nlm.nih.gov/2333095/"}],
    )
    if not all(c["available"] for c in calls.values()):
        f.status = "nicht_bestimmbar"
        f.summary = "Nicht bestimmbar: " + next(c["reason"] for c in calls.values() if not c["available"])
        return f.to_dict()
    group_called = decide(*(c["probability"] for c in calls.values()))
    f.notes = [f"Frage „{name}“: Wahrscheinlichkeit {round(c['probability'] * 100)} %. "
               f"Das Modell beantwortet sie bei {round(c['sensitivity'] * 100)} % der Träger und "
               f"{round(c['specificity'] * 100)} % der Nicht-Träger richtig "
               f"({c['samples']} Referenzpersonen, {c['trained_on']})."
               for name, c in calls.items()]
    f.notes.append("Seltene Untergruppen (etwa A2) und der Rhesusfaktor lassen sich so nicht "
                   "bestimmen. Für Transfusionen oder die Schwangerschaftsvorsorge zählt allein "
                   "die Blutgruppenbestimmung im Labor.")
    if group_called is None:
        f.level, f.confidence = "info", "C"
        f.summary = "Die Blutgruppe lässt sich aus den Daten nicht eindeutig ableiten."
        f.detail = "Mindestens eine der drei Teilfragen bleibt unsicher."
    else:
        f.level = "info"
        f.summary = f"Wahrscheinlich Blutgruppe {group_called}."
        f.detail = {
            "0": "Zwei 0-Allele: Auf den roten Blutkörperchen sitzen weder A- noch B-Merkmale. In Mitteleuropa haben etwa 41 % diese Blutgruppe.",
            "A": "Mindestens ein A-Allel und kein B-Allel. In Mitteleuropa haben etwa 43 % diese Blutgruppe.",
            "B": "Ein B-Allel neben einem 0-Allel. In Mitteleuropa haben etwa 11 % diese Blutgruppe.",
            "AB": "Ein B-Allel ohne 0-Allel: in aller Regel AB, selten zwei B-Allele (dann Blutgruppe B). In Mitteleuropa haben etwa 5 % die Blutgruppe AB.",
        }[group_called]
        if not all(c["sensitivity"] >= 0.9 and c["specificity"] >= 0.9 for c in calls.values()):
            f.confidence = "C"
    return f.to_dict()


def stored(con) -> list[Finding]:
    meta = store.get_meta(con, "bloodgroup")
    if not meta or meta["source"] != store.get_meta(con, "source") or not meta["finding"]:
        return []
    return [Finding(**meta["finding"])]
