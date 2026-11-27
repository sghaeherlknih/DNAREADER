"""Pharmakogenetik: Star-Allele aus definierenden SNPs -> Diplotyp -> Metabolisierer-Typ.

Chip-Daten sind nicht phasiert. Zwei verschiedene Varianten werden deshalb auf
verschiedenen Genkopien angenommen (der mit Abstand häufigste Fall); bekannte
Kombinationen auf derselben Kopie (z. B. TPMT*3A) sind in `combos` hinterlegt.
"""

from ..findings import OK, RARE_NOTE, UNDETERMINED, Finding, alt_count, genotype_entry
from .rules import load_yaml, missing_reasons

REFERENCE_ALLELE = "*1"


def genes() -> list[dict]:
    return load_yaml("pgx.yaml")["star_genes"]


def rsids() -> list[str]:
    return [v["rsid"] for g in genes() for v in g["variants"]]


def run(gts: dict) -> list[Finding]:
    return [evaluate(g, gts) for g in genes()]


def evaluate(gene: dict, gts: dict) -> Finding:
    variants = gene["variants"]
    f = Finding(
        id=gene["id"],
        module="pgx",
        category="pharma",
        title=gene["title"],
        confidence=gene.get("confidence", "A"),
        gene=gene["gene"],
        genotypes=[genotype_entry(v["rsid"], gts, v["allele"]) for v in variants],
        drugs=list(gene.get("drugs", [])),
        notes=list(gene.get("notes", [])),
        sources=list(gene.get("sources", [])),
    )
    counts = [alt_count(gts.get(v["rsid"]), v["ref"], v["alt"]) for v in variants]

    required_missing = [
        (v, c) for v, c in zip(variants, counts) if c is None and v.get("required")
    ]
    if required_missing:
        f.status = UNDETERMINED
        vs, cs = zip(*required_missing)
        f.summary = "Nicht bestimmbar: " + "; ".join(missing_reasons(vs, cs, gts)) + "."
        return f

    unchecked = [v["allele"] for v, c in zip(variants, counts) if c is None]
    if unchecked:
        f.notes.append("Nicht geprüft (fehlt in den Daten): " + ", ".join(unchecked) + ".")

    values = {REFERENCE_ALLELE: 1.0} | {v["allele"]: float(v["value"]) for v in variants}
    alleles = [v["allele"] for v, c in zip(variants, counts) for _ in range(c or 0)]

    for combo in gene.get("combos", []):
        values[combo["allele"]] = float(combo["value"])
        applied = False
        while all(p in alleles for p in combo["parts"]):
            for p in combo["parts"]:
                alleles.remove(p)
            alleles.append(combo["allele"])
            applied = True
        if applied:
            f.notes.append(
                f"{combo['allele']} angenommen (beide Varianten auf derselben Genkopie, der "
                f"übliche Fall). Die seltene Alternative {'/'.join(combo['parts'])} lässt sich "
                "aus Chip-Daten nicht ausschließen."
            )

    if len(alleles) > 2:
        f.status = UNDETERMINED
        f.summary = (
            "Nicht eindeutig: Es wurden mehr als zwei Varianten gefunden ("
            + ", ".join(alleles)
            + "); ohne Phasierung lässt sich der Diplotyp nicht ableiten."
        )
        return f
    if len(set(alleles)) == 2:
        f.notes.append(
            "Angenommen wird, dass die beiden Varianten auf verschiedenen Genkopien liegen; "
            "aus Chip-Daten ist das nicht prüfbar."
        )
    if alleles and gene.get("rare"):
        f.notes.insert(0, RARE_NOTE)

    diplotype = sorted(alleles + [REFERENCE_ALLELE] * (2 - len(alleles)), key=_allele_key)
    score = sum(values[a] for a in diplotype)
    phenotype = next(
        (p for p in gene["phenotypes"] if p["min"] <= score <= p["max"]), None
    )
    if phenotype is None:
        f.status = UNDETERMINED
        f.summary = f"{'/'.join(diplotype)} – für diese Kombination ist kein Phänotyp hinterlegt."
        return f

    f.status = OK
    f.level = phenotype["level"]
    f.summary = f"{'/'.join(diplotype)} – {phenotype['label']}"
    f.detail = phenotype["text"]
    return f


def _allele_key(allele: str):
    digits = "".join(ch for ch in allele if ch.isdigit())
    return (not allele.startswith("*"), int(digits) if digits else 0, allele)
