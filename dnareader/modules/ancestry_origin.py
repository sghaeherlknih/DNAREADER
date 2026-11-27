"""Was die Auswertungen zusammen über die Herkunft sagen – so genau, wie die Daten es hergeben.

Die Abstammungsseite zeigt vier Analysen nebeneinander. Hier wird daraus eine Aussage, die zur
Probe passt: für den einen „Herkunft aus Italien“, für den anderen „aus dem Raum zwischen
Frankreich, Polen und Schweden“.

Warum nicht immer ein Land? Gemessen wurde das so: Jedes Land wurde einmal ganz aus dem
Vergleich genommen – die Lage, in der Deutschland dauerhaft ist – und für seine Leute die
Aussage neu gebildet. Ergebnis bei 317 Personen aus 18 Ländern:

  - Das Land des Schwerpunkts traf nur in 6 % genau zu; in 53 % war es ein Nachbarland, in
    34 % ein ferneres. Ein Land ist kleiner als die Unsicherheit der Ortsschätzung (rund
    320 km), deshalb trägt diese Aussage nicht.
  - Der Großraum (Nord- und Westeuropa, Mittel- und Osteuropa, Südeuropa, Südosteuropa,
    Nordosteuropa) traf in 80 % zu.

Ein Land wird deshalb nur dann als Herkunft genannt, wenn eine Vergleichsbevölkerung so nah
liegt wie ihre eigenen Mitglieder – dann stammt die Probe aus deren Gegend. Sonst nennt das
Ergebnis die Nachbarn, zwischen denen die Probe liegt, und den Schwerpunkt als Ort auf der
Karte, nicht als Staatsangehörigkeit.

Die historischen Wurzeln kommen dazu, wenn das Modell der historischen Abstammung zur Probe
passt (bei Herkunft außerhalb Europas tut es das nicht und wird nicht gezeigt).
"""

import math

NEAR = 1.15        # bis hierhin so nah wie ein Mitglied dieser Bevölkerung
MIN_WEIGHT = 0.1   # ab diesem Gewicht zählt eine Nachbarbevölkerung
MIN_SIDES = 2      # auf so vielen Seiten müssen Nachbarn liegen
BETWEEN = 4        # so viele Nachbarländer werden genannt
ROOTS = 3          # so viele historische Gruppen werden genannt
SIDES = {"north": "Norden", "south": "Süden", "east": "Osten", "west": "Westen"}


def _side(place: dict, lat: float, lon: float) -> str:
    """In welcher Himmelsrichtung liegt ein Ort vom Schwerpunkt aus?"""
    dx = (lon - place["lon"]) * math.cos(math.radians(place["lat"]))
    dy = lat - place["lat"]
    if abs(dx) >= abs(dy):
        return "east" if dx > 0 else "west"
    return "north" if dy > 0 else "south"


def _roots(historic: dict | None) -> list[dict]:
    """Die historischen Fundgruppen, deren Anteile den eigenen am nächsten liegen."""
    if not (historic and historic.get("available")):
        return []
    reference = historic.get("reference") or {}
    sources = reference.get("sources") or []
    own = {c["id"]: c["share"] for c in historic["components"]}
    mine = [own.get(s, 0.0) for s in sources]
    rows = []
    for group in reference.get("historic") or []:
        if len(group.get("shares") or []) == len(mine):
            distance = sum(abs(a - b) for a, b in zip(group["shares"], mine))
            rows.append((distance, {"name": group["name"], "n": group["n"]}))
    return [row for _, row in sorted(rows, key=lambda r: r[0])[:ROOTS]]


def summary(fine: dict | None, historic: dict | None = None) -> dict | None:
    """Die Herkunftsaussage oder None, wenn die Daten keine hergeben."""
    if not (fine and fine.get("available")):
        return None
    place = fine.get("location")
    spread = fine.get("spread")
    if not (place and spread):
        return None
    # Nur Bevölkerungen mit einem Ort in Europa zählen. Die Nordwesteuropäer aus Utah (CEU)
    # liegen vielen Europäern am nächsten, ihr Land wäre aber die falsche Antwort.
    placed = {p["group"] for p in place.get("populations") or []}
    nearest = [p for p in fine.get("nearest") or [] if p["group"] in placed]
    if not nearest:
        return None

    neighbours = [n for n in place.get("neighbours") or [] if n["share"] >= MIN_WEIGHT and n["country"]]
    sides: dict[str, list[str]] = {}
    for n in neighbours:
        sides.setdefault(_side(place, n["lat"], n["lon"]), []).append(n["country"])
    between: list[str] = []
    for n in neighbours:
        if n["country"] not in between:
            between.append(n["country"])

    closest = nearest[0]
    kind, country = None, None
    if closest["distance"] <= NEAR * spread:
        # Eine Vergleichsbevölkerung sitzt so nah wie ihre eigenen Mitglieder: ihre Gegend
        kind, country = "direkt", closest["country"]
    elif len(sides) >= MIN_SIDES:
        # Zwischen den Nachbarn – ein einzelnes Land lässt sich daraus nicht ableiten
        kind = "dazwischen"

    macro = (fine.get("origin") or {}).get("macro") or []
    return {
        "kind": kind,
        "country": country,
        # Wo der Schwerpunkt auf der Karte liegt. Das ist ein Ort, keine Herkunftsangabe.
        "centre_country": place.get("country"),
        "between": between[:BETWEEN],
        "sides": {SIDES[side]: sorted(set(names)) for side, names in sides.items() if side in SIDES},
        "error_km": place["error_km"],
        "region": {"name": macro[0]["name"], "share": macro[0]["share"]} if macro else None,
        "closest": {"country": closest["country"], "group": closest["group"],
                    "ratio": closest["distance"] / spread},
        "roots": _roots(historic),
    }
