"""ClinVar-Abgleich: pathogene und wahrscheinlich pathogene Varianten, deren Alt-Allel
im eigenen Genotyp tatsächlich vorkommt."""

import re

from .. import config, store
from ..findings import RARE_NOTE, Finding
from ..refdata import kgp

COMMON_FREQUENCY = 0.01  # ab 1 % Allelhäufigkeit ist "pathogen" zweifelhaft
_SIGNIFICANT = "(c.significance LIKE 'Pathogenic%' OR c.significance LIKE 'Likely pathogenic%')"
_HITS = f"""
    SELECT c.variation_id, c.name, c.gene, c.significance, c.stars, c.phenotypes,
           c.ref, c.alt, c.topic, g.rsid, g.genotype, g.chrom, g.pos
    FROM genotypes g
    JOIN clinvar c ON g.chrom = c.chrom AND g.pos = c.pos
    WHERE g.genotype IS NOT NULL
      AND {_SIGNIFICANT}
      AND contains(g.genotype, c.alt)
      -- der Genotyp darf nur aus Referenz- und Alt-Allel bestehen
      AND length(replace(replace(g.genotype, c.ref, ''), c.alt, '')) = 0
      AND g.rsid NOT IN (SELECT unnest(?))
    ORDER BY c.stars DESC, c.gene, c.variation_id
"""
_LABELS = [
    ("Pathogenic/Likely pathogenic", "Pathogen bis wahrscheinlich pathogen"),
    ("Likely pathogenic", "Wahrscheinlich pathogen"),
    ("Pathogenic", "Pathogen"),
]
_UNINFORMATIVE = {"not provided", "not specified", "see cases", ""}


def available(con) -> bool:
    return store.has_table(con, "clinvar")


def run(con, exclude_rsids=(), sex: str | None = None) -> list[Finding]:
    """exclude_rsids: SNPs, die schon ein kuratierter Befund abdeckt."""
    if not available(con) or not store.has_genotypes(con):
        return []
    rows = con.execute(_HITS, [list(exclude_rsids)]).fetchall()
    frequencies = {}
    if store.has_table(con, "clinvar_freq"):
        frequencies = {
            r[0]: {"in_panel": r[1], "all": r[2], "eur": r[3]}
            for r in con.execute("SELECT * FROM clinvar_freq").fetchall()
        }
    return [_finding(*row[:12], sex=sex, freq=frequencies.get(row[0])) for row in rows]


def annotate_frequencies(con, log=print) -> int:
    """Schlägt für jeden Treffer nach, wie häufig das Alt-Allel unter den 2.504 Personen des
    1000-Genomes-Panels ist. Das hilft, zwei Arten zweifelhafter Treffer zu erkennen:
    Varianten, die für eine Krankheitsursache zu häufig sind, und Varianten, die im Panel
    gar nicht vorkommen (dann ist ein Chip-Messfehler besonders wahrscheinlich)."""
    # das Panel enthält die Autosomen und X; für MT und Y gibt es keine Häufigkeiten
    hits = [h for h in con.execute(_HITS, [[]]).fetchall() if h[11].isdigit() or h[11] == "X"]
    con.execute(
        """CREATE OR REPLACE TABLE clinvar_freq (
               variation_id BIGINT, in_panel BOOLEAN, af_all DOUBLE, af_eur DOUBLE)"""
    )
    if not hits or not kgp.available():
        return 0
    work = config.work_dir()
    ranges = work / "clinvar_hits.txt"
    with open(ranges, "w", newline="\n") as f:
        f.writelines(f"{chrom}\t{pos}\t{pos}\n" for chrom, pos in {(h[11], h[12]) for h in hits})
    found: dict[str, dict] = {}
    for key, extra in (("all", []), ("eur", ["--keep-if", "SuperPop == EUR"])):
        out = work / f"clinvar_{key}"
        kgp.plink2("--pfile", kgp.panel_dir() / kgp.PANEL, "vzs", "--extract", "bed1", ranges,
                   *extra, "--freq", "cols=chrom,pos,ref,alt,altfreq", "--out", out)
        with open(f"{out}.afreq", encoding="utf-8") as f:
            header = f.readline().lstrip("#").split()
            for line in f:
                row = dict(zip(header, line.split()))
                chrom, pos, ref = row["CHROM"], row["POS"], row["REF"]
                for alt, freq in zip(row["ALT"].split(","), row["ALT_FREQS"].split(",")):
                    found.setdefault(f"{chrom}:{pos}:{ref}:{alt}", {})[key] = float(freq)
        for leftover in work.glob(f"clinvar_{key}.*"):
            leftover.unlink()
    ranges.unlink()
    for h in hits:
        entry = found.get(f"{h[11]}:{h[12]}:{h[6]}:{h[7]}")
        con.execute("INSERT INTO clinvar_freq VALUES (?, ?, ?, ?)",
                    [h[0], entry is not None, (entry or {}).get("all"), (entry or {}).get("eur")])
    log(f"  {len(hits)} Treffer geprüft")
    return len(hits)


def _finding(variation_id, name, gene, significance, stars, phenotypes, ref, alt, topic,
             rsid, genotype, chrom, sex, freq=None) -> Finding:
    copies = genotype.count(alt)
    if chrom == "MT":
        zygosity, single = "mitochondriale Variante", False
    elif chrom in ("X", "Y") and sex == "männlich":
        zygosity, single = "hemizygot (eine Kopie, kein zweites X)", False
    elif copies == 2:
        zygosity, single = "homozygot (zwei Kopien)", False
    else:
        zygosity, single = "heterozygot (eine Kopie)", True

    label = next((de for en, de in _LABELS if significance.startswith(en)), significance)
    diseases = [p for p in (phenotypes or "").split("|") if p.strip().lower() not in _UNINFORMATIVE]
    diseases = list(dict.fromkeys(diseases))

    notes = [RARE_NOTE]
    if single:
        notes.append(
            "Eine Kopie: Bei rezessiv vererbten Erkrankungen bedeutet das Anlageträger ohne "
            "eigene Erkrankung. Den Erbgang nennt ClinVar an dieser Stelle nicht."
        )
    if stars == 0:
        notes.append("Die Einstufung in ClinVar stammt ohne nachvollziehbare Bewertungskriterien "
                     "(0 Sterne) und ist entsprechend unsicher.")
    if significance not in dict(_LABELS):
        notes.append(f"Vollständige ClinVar-Einstufung: {significance}.")

    level = "info" if stars == 0 else "erhoeht" if single else "hoch"
    risk = []
    if freq is not None:
        if not freq["in_panel"]:
            notes.insert(1, "Unter den 2.504 Personen des 1000-Genomes-Panels kommt diese Variante "
                            "nicht vor. Je seltener eine Variante, desto wahrscheinlicher ist ein "
                            "Messfehler des Chips.")
        else:
            share = freq["eur"] if freq["eur"] is not None else freq["all"]
            risk.append({"label": "Häufigkeit des Allels (1000 Genomes, Europa)",
                         "value": f"{share * 100:.2f} %".replace(".", ",")})
            if max(freq["all"] or 0.0, freq["eur"] or 0.0) >= COMMON_FREQUENCY:
                level = "info"
                notes.insert(0, "Für eine krankheitsverursachende Variante ist dieses Allel "
                                "ungewöhnlich häufig. Solche Einträge sind meist Risikofaktoren mit "
                                "kleinem Effekt, nur bei zwei Kopien bedeutsam oder umstritten "
                                "eingestuft – die Einstufung „pathogen“ ist mit Vorsicht zu lesen.")

    return Finding(
        id=f"clinvar_{variation_id}",
        module="clinvar",
        category="gesundheit",
        title=_title(gene, name),
        summary=f"{label} laut ClinVar ({stars} von 4 Sternen) – {zygosity}.",
        detail=(
            ("Zugeordnete Erkrankungen: " + "; ".join(diseases[:6])
             + (" und weitere" if len(diseases) > 6 else "") + ". ")
            if diseases else ""
        ) + f"Variante: {name} ({ref}>{alt}).",
        level=level,
        risk=risk,
        confidence="A" if stars >= 2 else "B" if stars == 1 else "C",
        gene=gene,
        genotypes=[{"rsid": rsid, "name": None, "genotype": genotype, "on_chip": True}],
        notes=notes,
        sources=[{"label": f"ClinVar-Eintrag {variation_id}",
                  "url": f"https://www.ncbi.nlm.nih.gov/clinvar/variation/{variation_id}/"}],
        sensitive_topic=topic,
    )


def _title(gene: str, name: str) -> str:
    m = re.search(r"\((p\.[^)]+)\)", name) or re.search(r":((?:c|m|n|g)\.[^ ]+)", name)
    return f"{gene} {m.group(1)}" if m else f"{gene}: {name}"


def reference_check(con) -> dict | None:
    """Plausibilitätsprüfung von Build und Strang: An ClinVar-Positionen sollte fast jeder
    Genotyp das GRCh37-Referenzallel enthalten. Bei falschem Build oder Strang bricht der
    Anteil deutlich ein."""
    if not available(con) or not store.has_genotypes(con):
        return None
    sites, with_ref = con.execute(
        """
        WITH sites AS (SELECT chrom, pos, any_value(ref) AS ref FROM clinvar GROUP BY chrom, pos)
        SELECT count(*), count(*) FILTER (WHERE contains(g.genotype, s.ref))
        FROM genotypes g JOIN sites s ON g.chrom = s.chrom AND g.pos = s.pos
        WHERE regexp_full_match(g.genotype, '[ACGT]+')
        """
    ).fetchone()
    if not sites:
        return None
    return {"sites": sites, "share": with_ref / sites}


def at_position(con, chrom: str, pos: int, genotype: str | None, revealed: set[str]) -> dict:
    """Alle ClinVar-Einträge an einer Position für den Explorer."""
    if not available(con):
        return {"entries": [], "hidden": 0}
    rows = con.execute(
        """SELECT variation_id, name, gene, significance, stars, ref, alt, topic
           FROM clinvar WHERE chrom = ? AND pos = ? ORDER BY stars DESC""",
        [chrom, pos],
    ).fetchall()
    entries, hidden = [], 0
    for variation_id, name, gene, significance, stars, ref, alt, topic in rows:
        if topic and topic not in revealed:
            hidden += 1
            continue
        entries.append({
            "variation_id": variation_id, "name": name, "gene": gene,
            "significance": significance, "stars": stars, "ref": ref, "alt": alt,
            "copies": genotype.count(alt) if genotype else None,
        })
    return {"entries": entries, "hidden": hidden}
