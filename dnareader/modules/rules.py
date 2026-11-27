"""Regel-Engine für kuratierte Varianten (Merkmale, Anlageträger, Risikovarianten,
belastende Themen). Die Regeln stehen in knowledge/*.yaml.

kind: map    – jede Variante wird als Zahl der Alt-Allele (0/1/2) gezählt; `outcomes` ist
               nach diesen Zahlen verschlüsselt ("1" bzw. "1/0" bei mehreren Varianten,
               '*' als Platzhalter). Fehlt eine Variante, ist der Befund nicht bestimmbar.
               `implausible` nennt Kombinationen, die mehr Varianten verlangen würden,
               als zwei Genkopien tragen können.
kind: panel  – mehrere Varianten desselben Gens; gezählt wird die Summe der Alt-Allele
               über alle messbaren Varianten (`none` / `one` / `many`).
sex          – optional "männlich" oder "weiblich": Die Regel gilt nur für dieses genetische
               Geschlecht; bei anderem oder unklarem Geschlecht entfällt der Befund.
"""

from functools import lru_cache

import yaml

from .. import config
from ..findings import OK, RARE_NOTE, UNDETERMINED, Finding, alt_count, genotype_entry

RULE_FILES = {
    "traits": "traits.yaml",
    "risk": "risk_variants.yaml",
    "carrier": "carrier.yaml",
    "sensitive": "sensitive.yaml",
    "pgx": "pgx.yaml",
}


@lru_cache
def load_yaml(name: str) -> dict:
    with open(config.KNOWLEDGE_DIR / name, encoding="utf-8") as f:
        return yaml.safe_load(f)


def all_rules() -> list[tuple[str, dict]]:
    return [
        (module, rule)
        for module, filename in RULE_FILES.items()
        for rule in load_yaml(filename).get("rules", [])
    ]


def rule_rsids() -> list[str]:
    return [v["rsid"] for _, rule in all_rules() for v in rule["variants"]]


def applies_to(rule: dict, sex: str | None) -> bool:
    """Gilt die Regel für dieses genetische Geschlecht? Regeln ohne `sex` gelten immer."""
    return rule.get("sex") is None or rule["sex"] == sex


def run(gts: dict) -> list[Finding]:
    return [evaluate(module, rule, gts) for module, rule in all_rules()]


def evaluate(module: str, rule: dict, gts: dict) -> Finding:
    variants = rule["variants"]
    f = Finding(
        id=rule["id"],
        module=module,
        category=rule["category"],
        title=rule["title"],
        confidence=rule.get("confidence", "C"),
        gene=rule.get("gene"),
        genotypes=[genotype_entry(v["rsid"], gts, v.get("name")) for v in variants],
        drugs=list(rule.get("drugs", [])),
        notes=list(rule.get("notes", [])),
        sources=list(rule.get("sources", [])),
        sensitive_topic=rule.get("sensitive_topic"),
    )
    counts =[alt_count(gts.get(v["rsid"]), v["ref"], v["alt"]) for v in variants]

    if rule.get("kind", "map") == "panel":
        outcome = _panel_outcome(rule, variants, counts, gts, f)
    else:
        outcome = _map_outcome(rule, variants, counts, gts, f)
    if outcome is None:
        return f

    f.status = OK
    f.level = outcome.get("level", "info")
    f.summary = outcome["summary"]
    f.detail = outcome.get("detail", "")
    f.risk = list(outcome.get("risk", []))
    if rule.get("rare") and any(counts):
        f.notes.insert(0, RARE_NOTE)
    return f


def _undetermined(f: Finding, variants, counts, gts) -> None:
    f.status = UNDETERMINED
    f.summary = "Nicht bestimmbar: " + "; ".join(missing_reasons(variants, counts, gts)) + "."


def missing_reasons(variants, counts, gts) -> list[str]:
    reasons = []
    for v, c in zip(variants, counts):
        if c is not None:
            continue
        label = v.get("name") or v.get("allele") or v["rsid"]
        if v["rsid"] not in gts:
            reasons.append(f"{label} ist nicht auf dem Chip")
        elif gts[v["rsid"]] is None:
            reasons.append(f"{label} wurde nicht gemessen (No-Call)")
        else:
            reasons.append(
                f"{label} hat den unerwarteten Genotyp {gts[v['rsid']]} "
                f"(erwartet {v['ref']}/{v['alt']})"
            )
    return reasons


def _map_outcome(rule, variants, counts, gts, f):
    if any(c is None for c in counts):
        _undetermined(f, variants, counts, gts)
        return None
    key = [str(c) for c in counts]

    def matches(pattern) -> bool:
        parts = str(pattern).split("/")
        return len(parts) == len(key) and all(p in ("*", k) for p, k in zip(parts, key))

    f.status = UNDETERMINED
    if any(matches(p) for p in rule.get("implausible", [])):
        f.summary = (
            "Nicht bestimmbar: Die gemessene Kombination ist biologisch kaum möglich "
            "und spricht für einen Messfehler."
        )
        return None
    for pattern, outcome in rule["outcomes"].items():
        if matches(pattern):
            return outcome
    f.summary = "Nicht bestimmbar: Für diese Genotyp-Kombination ist keine Aussage hinterlegt."
    return None


def _panel_outcome(rule, variants, counts, gts, f):
    measured = [c for c in counts if c is not None]
    if not measured:
        _undetermined(f, variants, counts, gts)
        return None
    f.notes.append(f"{len(measured)} von {len(variants)} Varianten dieses Panels wurden gemessen.")
    total = sum(measured)
    panel = rule["panel"]
    return panel["none"] if total == 0 else panel["one"] if total == 1 else panel["many"]
