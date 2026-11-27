"""Führt alle Module aus und wendet die Schranke für belastende Themen an."""

import json

from . import config, explain, impute, store
from .findings import Finding
from .modules import bloodgroup, clinvar, hla, pgx, pharmcat, prs, rules


def topics() -> list[dict]:
    return rules.load_yaml("sensitive.yaml")["topics"]


IMPUTED_MIN_PROB = 0.9


def imputed_genotypes(con, measured: dict) -> dict[str, tuple[str, float]]:
    """Statistisch ergänzte Genotypen für kuratierte SNPs, die auf dem Chip fehlen oder
    nicht gemessen wurden: rsID -> (Genotyp, Wahrscheinlichkeit). Nur sichere Schätzungen."""
    if not store.has_table(con, "imputed") or not impute.done_for(con):
        return {}
    positions = json.loads(
        (config.KNOWLEDGE_DIR / "variant_positions.json").read_text(encoding="utf-8")
    )
    wanted = {r: v for r, v in positions.items() if measured.get(r) is None}
    rows = con.execute(
        """SELECT chrom, pos, ref, alt, call, prob FROM imputed
           WHERE imputed AND prob >= ? AND (chrom, pos) IN (SELECT unnest(?), unnest(?))""",
        [IMPUTED_MIN_PROB, [v["chrom"] for v in wanted.values()],
         [v["pos"] for v in wanted.values()]],
    ).fetchall()
    by_position = {(chrom, pos): (ref, alt, call, prob) for chrom, pos, ref, alt, call, prob in rows}
    out = {}
    for rsid, v in wanted.items():
        hit = by_position.get((v["chrom"], v["pos"]))
        if hit and {hit[0], hit[1]} == {v["ref"], v["alt"]}:
            ref, alt, call, prob = hit
            out[rsid] = ("".join(sorted(alt * call + ref * (2 - call))), prob)
    return out


def _curated(gts: dict, imputed: dict, sex: str | None = None) -> list[Finding]:
    """Kuratierte Regeln. Imputierte Genotypen füllen Lücken – außer bei seltenen Varianten,
    die sich aus Nachbar-SNPs nicht verlässlich erschließen lassen. Regeln für nur ein
    Geschlecht entfallen, wenn das genetische Geschlecht abweicht oder unklar ist."""
    filled = gts | {rsid: gt for rsid, (gt, _) in imputed.items()}
    findings = [
        rules.evaluate(module, rule, gts if rule.get("rare") else filled)
        for module, rule in rules.all_rules() if rules.applies_to(rule, sex)
    ] + [pgx.evaluate(gene, gts if gene.get("rare") else filled) for gene in pgx.genes()]
    for f in findings:
        used = [g for g in f.genotypes if g["genotype"] and gts.get(g["rsid"]) is None]
        for g in used:
            g["imputed"] = imputed[g["rsid"]][1]
        if used:
            f.notes.insert(0, (
                "Nicht alle Genotypen sind gemessen: "
                + ", ".join(f"{g['rsid']} (Sicherheit {round(g['imputed'] * 100)} %)" for g in used)
                + " wurde aus benachbarten SNPs statistisch ergänzt (Imputation)."
            ))
    return findings


def run_all(con) -> list[Finding]:
    curated = rules.rule_rsids() + pgx.rsids()
    gts = store.genotypes(con, curated)
    sex = (store.get_meta(con, "qc") or {}).get("sex")
    official = pharmcat.stored(con)
    # Gene, die PharmCAT bestimmen konnte, ersetzen die eigene, einfachere Auswertung;
    # ebenso ersetzen die aus vielen SNPs vorhergesagten HLA-Typen die Einzel-Marker.
    covered = {f.gene for f in official if f.status == "ok"}
    hla_findings, replaced = hla.stored(con)
    own = [f for f in _curated(gts, imputed_genotypes(con, gts), sex)
           if not (f.category == "pharma" and f.gene in covered) and f.id not in replaced]
    return (own + official + hla_findings + bloodgroup.stored(con) + prs.stored(con)
            + clinvar.run(con, exclude_rsids=curated, sex=sex))


def gated(con, findings: list[Finding] | None = None) -> dict:
    """Befunde für die Ausgabe: Befunde verdeckter Themen fehlen vollständig; pro Thema
    wird nur gemeldet, wie viele Befunde dahinter liegen."""
    findings = run_all(con) if findings is None else findings
    revealed = store.revealed_topics(con)
    hidden_counts: dict[str, int] = {}
    visible = []
    for f in findings:
        if f.sensitive_topic and f.sensitive_topic not in revealed:
            hidden_counts[f.sensitive_topic] = hidden_counts.get(f.sensitive_topic, 0) + 1
        else:
            entry = f.to_dict()
            visible.append(entry | {"explanation": explain.explain(entry)})
    topic_list = [
        {
            "id": t["id"],
            "title": t["title"],
            "intro": t["intro"],
            "revealed": t["id"] in revealed,
            "hidden_findings": hidden_counts.get(t["id"], 0),
        }
        for t in topics()
    ]
    return {"findings": visible, "topics": topic_list}


DERIVED = {
    "ancestry": "Abstammung",
    "imputation": "Imputation",
    "prs": "Polygene Risikoscores",
    "pharmcat": "Pharmakogenetik mit PharmCAT",
    "hla": "HLA-Typen",
    "bloodgroup": "Blutgruppe",
    "ancestry_fine": "Feinere Abstammung",
    "ancestry_deep": "Tiefe Abstammung",
    "ancestry_historic": "Historische Abstammung",
    "lineage": "Elternlinien und homozygote Abschnitte",
}


def derived_status(con) -> list[dict]:
    """Welche der aufwendigen Auswertungen liegen für die eingelesene Datei schon vor?"""
    source = store.get_meta(con, "source")
    out = []
    for key, label in DERIVED.items():
        meta = store.get_meta(con, key)
        done = impute.done_for(con) if key == "imputation" else bool(meta and meta.get("source") == source)
        out.append({"id": key, "label": label, "done": done})
    return out


def refdata_status(con) -> dict:
    return {
        "clinvar": store.get_meta(con, "ref_clinvar"),
        "gwas": store.get_meta(con, "ref_gwas"),
    }
