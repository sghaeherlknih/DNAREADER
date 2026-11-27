"""Verwandtschaft zwischen der eingelesenen Probe und der Rohdatei einer zweiten Person.

Verfahren: KING-robust (Manichaikul et al. 2010). Es zählt an allen gemeinsamen SNPs, wie
oft beide Personen gemischterbig sind und wie oft sie entgegengesetzt reinerbig sind (AA
gegen BB, „IBS0“). Daraus ergibt sich der Verwandtschaftskoeffizient, ohne dass
Allelfrequenzen einer Bevölkerung gebraucht werden.

Die zweite Datei wird nur für den Vergleich gelesen und danach verworfen.
"""

from pathlib import Path

from .. import config
from ..io import rawdata

MIN_SNPS = 50_000
# Erwartete Koeffizienten: eineiig 0,5; ersten Grades 0,25; zweiten 0,125; dritten 0,0625.
# Die Grenzen liegen jeweils in der geometrischen Mitte (wie im KING-Programm).
DEGREES = [
    (0.354, "identisch", "Dieselbe Person oder eineiige Zwillinge."),
    (0.177, "ersten Grades", ""),
    (0.0884, "zweiten Grades", "Halbgeschwister, Großeltern und Enkel, Onkel oder Tante und Neffe oder Nichte."),
    (0.0442, "dritten Grades", "Cousin oder Cousine ersten Grades, Urgroßeltern und Urenkel."),
]
PARENT_CHILD_IBS0 = 0.001   # Eltern und Kinder teilen an jeder Stelle mindestens ein Allel


def compare(con, path: Path) -> dict:
    rawdata.load(con, Path(path), table="kinship_other")
    try:
        n, het_a, het_b, het_both, ibs0 = con.execute(
            """
            SELECT count(*),
                   count(*) FILTER (WHERE a.genotype[1] <> a.genotype[2]),
                   count(*) FILTER (WHERE b.genotype[1] <> b.genotype[2]),
                   count(*) FILTER (WHERE a.genotype[1] <> a.genotype[2]
                                      AND b.genotype[1] <> b.genotype[2]),
                   count(*) FILTER (WHERE a.genotype[1] = a.genotype[2]
                                      AND b.genotype[1] = b.genotype[2]
                                      AND a.genotype[1] <> b.genotype[1])
            FROM genotypes a JOIN kinship_other b ON a.chrom = b.chrom AND a.pos = b.pos
            WHERE a.chrom IN (SELECT unnest(?))
              AND regexp_full_match(a.genotype, '[ACGT]{2}')
              AND regexp_full_match(b.genotype, '[ACGT]{2}')
            """,
            [config.AUTOSOMES],
        ).fetchone()
    finally:
        con.execute("DROP TABLE IF EXISTS kinship_other")
    if n < MIN_SNPS:
        return {"available": False,
                "reason": f"Nur {n} gemeinsame SNPs – zu wenig für einen Vergleich. Die Chips "
                          "verschiedener Anbieter überschneiden sich teils nur wenig."}
    return {"available": True, "snps": n} | classify(het_a, het_b, het_both, ibs0, n)


def classify(het_a: int, het_b: int, het_both: int, ibs0: int, n: int) -> dict:
    fewer = min(het_a, het_b)
    kinship = (het_both - 2 * ibs0) / (2 * fewer) + 0.5 - (het_a + het_b) / (4 * fewer)
    ibs0_share = ibs0 / n
    degree, note = next(((d, t) for limit, d, t in DEGREES if kinship > limit),
                        ("nicht nachweisbar verwandt", ""))
    if degree == "ersten Grades":
        relation = ("Elternteil und Kind" if ibs0_share < PARENT_CHILD_IBS0 else "Vollgeschwister")
        note = ("Ihr teilt an praktisch jeder Stelle mindestens ein Allel – das Muster von "
                "Elternteil und Kind." if relation == "Elternteil und Kind" else
                "Es gibt Stellen ohne gemeinsames Allel – das Muster von Vollgeschwistern.")
    elif degree == "nicht nachweisbar verwandt":
        relation = "keine nahe Verwandtschaft"
        note = ("Eine Verwandtschaft bis etwa zum dritten Grad ist damit sehr unwahrscheinlich. "
                "Entferntere Verwandte (ab Cousins zweiten Grades) erkennt dieses Verfahren nicht.")
    else:
        relation = f"Verwandtschaft {degree}"
    return {
        "kinship": kinship,
        "shared": max(0.0, min(1.0, 2 * kinship)),   # erwarteter Anteil gemeinsam geerbter DNA
        "ibs0_share": ibs0_share,
        "degree": degree,
        "relation": relation,
        "note": note,
    }
