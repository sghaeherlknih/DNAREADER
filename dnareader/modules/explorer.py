"""SNP-Explorer: Suche nach rsID, Position, Bereich oder Gen der kuratierten Regeln."""

import re

from .. import store
from . import clinvar, gwas, pgx, rules

_RSID = re.compile(r"^rs\d+$", re.I)
_REGION = re.compile(r"^(?:chr)?([0-9]{1,2}|X|Y|MT|M):(\d+)(?:-(\d+))?$", re.I)
_COLUMNS = ["rsid", "chrom", "pos", "genotype"]


def curated_index() -> dict[str, list[dict]]:
    """rsID -> kuratierte Regeln, in denen der SNP vorkommt."""
    index: dict[str, list[dict]] = {}
    for _, rule in rules.all_rules():
        ref = {
            "id": rule["id"],
            "title": rule["title"],
            "category": rule["category"],
            "gene": rule.get("gene"),
            "sensitive_topic": rule.get("sensitive_topic"),
        }
        for v in rule["variants"]:
            index.setdefault(v["rsid"], []).append(ref | {"variant": v.get("name")})
    for gene in pgx.genes():
        ref = {"id": gene["id"], "title": gene["title"], "category": "pharma",
               "gene": gene["gene"], "sensitive_topic": None}
        for v in gene["variants"]:
            index.setdefault(v["rsid"], []).append(ref | {"variant": v["allele"]})
    return index


def search(con, query: str, limit: int = 50) -> dict:
    q = query.strip()
    if not q or not store.has_genotypes(con):
        return {"rows": [], "mode": "leer"}
    index = curated_index()

    if _RSID.match(q):
        q = q.lower()
        rows = con.execute(
            """SELECT rsid, chrom, pos, genotype FROM genotypes
               WHERE rsid = ? OR rsid LIKE ? ORDER BY length(rsid), rsid LIMIT ?""",
            [q, q + "%", limit],
        ).fetchall()
        mode = "rsid"
    elif m := _REGION.match(q):
        chrom = m.group(1).upper()
        chrom = "MT" if chrom == "M" else chrom
        start = int(m.group(2))
        end = int(m.group(3)) if m.group(3) else start
        rows = con.execute(
            """SELECT rsid, chrom, pos, genotype FROM genotypes
               WHERE chrom = ? AND pos BETWEEN ? AND ? ORDER BY pos LIMIT ?""",
            [chrom, min(start, end), max(start, end), limit],
        ).fetchall()
        mode = "region"
    else:
        needle = q.lower()
        wanted = [
            rsid for rsid, refs in index.items()
            if any(needle in (r["gene"] or "").lower() or needle in r["title"].lower()
                   for r in refs)
        ]
        rows = con.execute(
            """SELECT rsid, chrom, pos, genotype FROM genotypes
               WHERE rsid IN (SELECT unnest(?)) ORDER BY chrom, pos LIMIT ?""",
            [wanted, limit],
        ).fetchall() if wanted else []
        mode = "gen"

    return {
        "mode": mode,
        "rows": [
            dict(zip(_COLUMNS, row)) | {"curated": bool(index.get(row[0]))} for row in rows
        ],
    }


def snp(con, rsid: str, revealed: set[str]) -> dict | None:
    rsid = rsid.strip().lower()
    if not store.has_genotypes(con):
        return None
    row = con.execute(
        "SELECT rsid, chrom, pos, genotype FROM genotypes WHERE rsid = ?", [rsid]
    ).fetchone()
    refs = curated_index().get(rsid, [])
    related = [
        # Bei verdeckten Themen nur der Verweis auf das Thema, keine Deutung.
        {"hidden_topic": r["sensitive_topic"]}
        if r["sensitive_topic"] and r["sensitive_topic"] not in revealed
        else r
        for r in refs
    ]
    genotype = row[3] if row else None
    return {
        "rsid": rsid,
        "on_chip": row is not None,
        **(dict(zip(_COLUMNS, row)) if row else {}),
        "related": related,
        "clinvar": clinvar.at_position(con, row[1], row[2], genotype, revealed)
        if row else {"entries": [], "hidden": 0},
        "gwas": gwas.for_snp(con, rsid, genotype, revealed),
    }
