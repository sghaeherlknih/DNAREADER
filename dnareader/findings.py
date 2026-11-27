"""Einheitliches Befundmodell. Alle Module liefern Finding-Objekte; UI, Schranke und
Berichtsexport arbeiten nur darauf."""

from dataclasses import asdict, dataclass, field

# Konfidenzstufen
CONFIDENCE = {
    "A": "Gut belegt (Leitlinie oder klinisch etablierte Variante)",
    "B": "Solide (mehrfach repliziert)",
    "C": "Vorläufig (einzelne Studien, kleiner Effekt)",
    "D": "Spekulativ",
}

OK = "ok"
UNDETERMINED = "nicht_bestimmbar"

RARE_NOTE = (
    "Seltene Variante aus Chip-Daten: Solche Treffer sind häufig Messfehler. Vor jeder "
    "Schlussfolgerung klinisch bestätigen lassen (humangenetische Beratung)."
)


@dataclass
class Finding:
    id: str
    module: str
    category: str  # gesundheit | pharma | merkmale | abstammung
    title: str
    status: str = OK
    summary: str = ""
    detail: str = ""
    level: str = "info"  # normal | info | erhoeht | hoch
    confidence: str = "C"
    gene: str | None = None
    genotypes: list[dict] = field(default_factory=list)  # {rsid, name, genotype, on_chip}
    risk: list[dict] = field(default_factory=list)  # {label, value}
    drugs: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    sources: list[dict] = field(default_factory=list)  # {label, url}
    sensitive_topic: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def genotype_entry(rsid: str, gts: dict, name: str | None = None) -> dict:
    return {
        "rsid": rsid,
        "name": name,
        "genotype": gts.get(rsid),
        "on_chip": rsid in gts,
    }


def alt_count(genotype: str | None, ref: str, alt: str) -> int | None:
    """Zahl der Alt-Allele; None bei No-Call oder wenn der Genotyp nicht zu ref/alt passt
    (z. B. Strangproblem oder drittes Allel)."""
    if not genotype or any(a not in (ref, alt) for a in genotype):
        return None
    return sum(a == alt for a in genotype)
