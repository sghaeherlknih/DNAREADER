"""GWAS-Catalog-Abgleich: Assoziationen zu SNPs auf dem Chip, mit der Zahl der
getragenen Risiko-Allele."""

from .. import store

_COLUMNS = ["trait", "rsid", "genotype", "risk_allele", "copies", "effect", "is_beta",
            "ci_text", "p_value", "risk_allele_freq", "gene", "pubmed_id", "author", "year"]
_ORDER = {
    "effekt": "copies > 0 DESC, effect DESC NULLS LAST, p_value",
    "p": "p_value, effect DESC NULLS LAST",
    "merkmal": "trait, p_value",
}
_COPIES = "(length(g.genotype) - length(replace(g.genotype, w.risk_allele, '')))"


def available(con) -> bool:
    return store.has_table(con, "gwas")


def query(con, revealed: set[str], q: str = "", carried_only: bool = True,
          kind: str = "or", sort: str = "effekt", limit: int = 100, offset: int = 0) -> dict:
    """kind: 'or' = Odds Ratios (Krankheitsrisiken), 'beta' = Messgrößen, 'alle'."""
    if not available(con) or not store.has_genotypes(con):
        return {"available": False, "rows": [], "total": 0, "hidden": 0}

    where = ["g.genotype IS NOT NULL"]
    params: list = []
    if q.strip():
        where.append("(w.trait ILIKE ? OR w.gene ILIKE ? OR w.rsid = ?)")
        params += [f"%{q.strip()}%", f"%{q.strip()}%", q.strip().lower()]
    if carried_only:
        where.append(f"{_COPIES} > 0")
    if kind == "or":
        where.append("NOT w.is_beta AND w.effect >= 1")
    elif kind == "beta":
        where.append("w.is_beta")
    base = f"FROM gwas w JOIN genotypes g ON g.rsid = w.rsid WHERE {' AND '.join(where)}"
    visible = "(w.topic IS NULL OR w.topic IN (SELECT unnest(?)))"
    shown = list(revealed)

    total, hidden = con.execute(
        f"SELECT count(*) FILTER (WHERE {visible}), count(*) FILTER (WHERE NOT {visible}) {base}",
        [shown, shown] + params,
    ).fetchone()
    rows = con.execute(
        f"""SELECT w.trait, w.rsid, g.genotype, w.risk_allele, {_COPIES} AS copies, w.effect,
                   w.is_beta, w.ci_text, w.p_value, w.risk_allele_freq, w.gene, w.pubmed_id,
                   w.author, w.year
            {base} AND {visible}
            ORDER BY {_ORDER.get(sort, _ORDER['effekt'])}
            LIMIT ? OFFSET ?""",
        params + [shown, limit, offset],
    ).fetchall()
    return {
        "available": True,
        "rows": [dict(zip(_COLUMNS, r)) for r in rows],
        "total": total,
        "hidden": hidden,
    }


def for_snp(con, rsid: str, genotype: str | None, revealed: set[str]) -> dict:
    """Assoziationen eines SNPs für den Explorer."""
    if not available(con):
        return {"entries": [], "hidden": 0}
    rows = con.execute(
        """SELECT trait, risk_allele, effect, is_beta, p_value, pubmed_id, author, year, topic
           FROM gwas WHERE rsid = ? ORDER BY p_value LIMIT 200""",
        [rsid],
    ).fetchall()
    entries, hidden = [], 0
    for trait, allele, effect, is_beta, p, pubmed_id, author, year, topic in rows:
        if topic and topic not in revealed:
            hidden += 1
            continue
        entries.append({
            "trait": trait, "risk_allele": allele, "effect": effect, "is_beta": is_beta,
            "p_value": p, "pubmed_id": pubmed_id, "author": author, "year": year,
            "copies": genotype.count(allele) if genotype else None,
        })
    return {"entries": entries, "hidden": hidden}
