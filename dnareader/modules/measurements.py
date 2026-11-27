"""Freiwillige eigene Messwerte (Blutwerte, Blutdruck, BMI, Rauchen): Einordnung nach den
üblichen klinischen Schwellen und Gegenüberstellung mit den passenden genetischen Befunden.

Bewusst kein kombiniertes Rechenmodell: Für eine belastbare gemeinsame Risikozahl aus Genen
und Messwerten bräuchte es ein dafür validiertes Modell. Stattdessen wird gesagt, wie
Messwert und Veranlagung zueinander stehen – und dass im Zweifel der Messwert zählt.
"""

from .. import store
from .rules import load_yaml

NOTABLE = ("erhoeht", "hoch")


def definitions() -> list[dict]:
    return load_yaml("measurements.yaml")["measurements"]


def _ensure(con) -> None:
    con.execute("CREATE TABLE IF NOT EXISTS measurements (key VARCHAR PRIMARY KEY, value DOUBLE)")


def values(con) -> dict[str, float]:
    _ensure(con)
    return dict(con.execute("SELECT key, value FROM measurements").fetchall())


def save(con, updates: dict) -> None:
    """Speichert oder löscht (None) Werte; unplausible Eingaben werden abgelehnt."""
    _ensure(con)
    known = {d["id"]: d for d in definitions()}
    for key, value in updates.items():
        if key not in known:
            raise ValueError(f"Unbekannter Messwert: {key}")
        if value is None:
            con.execute("DELETE FROM measurements WHERE key = ?", [key])
            continue
        value = float(value)
        low, high = known[key].get("range", (0, 1))
        if not low <= value <= high:
            raise ValueError(f"{known[key]['label']}: {value} liegt außerhalb des plausiblen "
                             f"Bereichs ({low} bis {high} {known[key]['unit']}).")
        con.execute("INSERT OR REPLACE INTO measurements VALUES (?, ?)", [key, value])


def clear(con) -> None:
    _ensure(con)
    con.execute("DELETE FROM measurements")


def band(definition: dict, value: float, sex: str | None) -> dict:
    bands = definition.get("bands_by_sex", {}).get(sex) or definition["bands"]
    return next(b for b in bands if "below" not in b or value < b["below"])


def _relation(measured_level: str, finding: dict) -> str:
    genetic = finding["level"] in NOTABLE
    measured = measured_level in NOTABLE
    if measured and genetic:
        return "Messwert und Veranlagung zeigen in dieselbe Richtung."
    if genetic:
        return ("Die Veranlagung ist erhöht, der Messwert aber unauffällig. Der Messwert beschreibt "
                "den tatsächlichen Zustand und zählt mehr.")
    if measured:
        return ("Der Messwert ist auffällig, obwohl dieser genetische Befund es nicht ist. "
                "Messwerte gehen vor; die Genetik erklärt nur einen Teil.")
    return "Messwert und Veranlagung sind beide unauffällig."


def overview(con, findings: list[dict]) -> list[dict]:
    """Je Messwert: Eingabe, Einordnung und Verhältnis zu den sichtbaren genetischen Befunden.
    `findings` enthält nur, was die Schranke durchlässt – verdeckte Themen bleiben außen vor."""
    sex = (store.get_meta(con, "qc") or {}).get("sex")
    stored = values(con)
    by_id = {f["id"]: f for f in findings if f["status"] == "ok"}
    out = []
    for d in definitions():
        entry = {k: d.get(k) for k in ("id", "label", "unit", "range", "choice", "note", "source")}
        value = stored.get(d["id"])
        entry["value"] = value
        if value is not None:
            b = band(d, value, sex)
            entry["band"] = {"level": b["level"], "label": b["label"]}
            entry["related"] = [
                {"id": f["id"], "title": f["title"], "summary": f["summary"],
                 "category": f["category"], "relation": _relation(b["level"], f)}
                for f in (by_id.get(rid) for rid in d.get("related", [])) if f
            ]
        out.append(entry)
    return out
