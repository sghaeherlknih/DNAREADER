"""Qualitätskontrolle der eingelesenen Genotypen."""

from . import config

_HET = "(length(genotype) = 2 AND genotype[1] <> genotype[2])"


def compute(con) -> dict:
    total, called = con.execute(
        "SELECT count(*), count(genotype) FROM genotypes"
    ).fetchone()

    per_chrom = {
        chrom: {"snps": n, "called": c}
        for chrom, n, c in con.execute(
            "SELECT chrom, count(*), count(genotype) FROM genotypes GROUP BY chrom"
        ).fetchall()
    }
    chrom_list = [
        {"chrom": c, **per_chrom[c]} for c in config.CHROMOSOMES if c in per_chrom
    ] + [
        {"chrom": c, **v} for c, v in sorted(per_chrom.items()) if c not in config.CHROMOSOMES
    ]

    auto_called, auto_het = con.execute(
        f"""SELECT count(genotype), count(*) FILTER (WHERE {_HET})
            FROM genotypes WHERE chrom IN (SELECT unnest(?))""",
        [config.AUTOSOMES],
    ).fetchone()

    x_called, x_het = con.execute(
        f"""SELECT count(genotype), count(*) FILTER (WHERE {_HET})
            FROM genotypes WHERE chrom = 'X' AND pos > ? AND pos < ?""",
        [config.X_PAR1_END, config.X_PAR2_START],
    ).fetchone()
    y_total, y_called = con.execute(
        "SELECT count(*), count(genotype) FROM genotypes WHERE chrom = 'Y'"
    ).fetchone()

    x_het_rate = x_het / x_called if x_called else None
    y_call_rate = y_called / y_total if y_total else None

    indels = con.execute(
        "SELECT count(*) FROM genotypes WHERE regexp_matches(genotype, '[DI]')"
    ).fetchone()[0]

    return {
        "snps": total,
        "called": called,
        "no_calls": total - called,
        "call_rate": called / total if total else None,
        "heterozygosity": auto_het / auto_called if auto_called else None,
        "indels": indels,
        "chromosomes": chrom_list,
        "sex": _infer_sex(x_called, x_het_rate, y_total, y_call_rate),
        "x_het_rate": x_het_rate,
        "y_call_rate": y_call_rate,
        "warnings": _warnings(total, called) + _sex_note(x_called, x_het_rate, y_total, y_call_rate),
    }


def _sex_note(x_called, x_het_rate, y_total, y_call_rate) -> list[str]:
    """Hinweis, wenn X- und Y-Daten nicht zusammenpassen. Das ist meist ein technisches
    Problem der Probe; selten steckt eine abweichende Zahl von Geschlechtschromosomen
    dahinter. Eine Diagnose ist das nicht."""
    if not x_called or x_called < 500 or not y_total or y_total < 50:
        return []
    has_y = y_call_rate > 0.5
    if has_y and x_het_rate > 0.10:
        return ["Die Daten zeigen ein Y-Chromosom und zugleich viele gemischterbige X-SNPs. Meist "
                "liegt das an einer verunreinigten Probe; selten an einem zusätzlichen "
                "X-Chromosom. Abklären lässt sich das nur mit einer Chromosomenanalyse."]
    if not has_y and x_het_rate < 0.02:
        return ["Die Daten zeigen kein Y-Chromosom und zugleich kaum gemischterbige X-SNPs. "
                "Mögliche Gründe sind eine enge Verwandtschaft der Eltern, ein Messproblem oder "
                "selten ein einzelnes X-Chromosom. Abklären lässt sich das nur mit einer "
                "Chromosomenanalyse."]
    return []


def _infer_sex(x_called, x_het_rate, y_total, y_call_rate) -> str:
    """'männlich', 'weiblich' oder 'unklar' aus X-Heterozygotie und Y-Calls."""
    if not x_called or x_called < 500:
        return "unklar"
    # Männer haben nur ein X: außerhalb der PAR kaum heterozygote Calls.
    x_male = x_het_rate < 0.02
    x_female = x_het_rate > 0.10
    if y_total and y_total >= 50:
        y_male = y_call_rate > 0.5
        if x_male and y_male:
            return "männlich"
        if x_female and not y_male:
            return "weiblich"
        return "unklar"
    if x_male:
        return "männlich"
    if x_female:
        return "weiblich"
    return "unklar"


def _warnings(total, called) -> list[str]:
    out = []
    if total < 400_000:
        out.append(
            f"Nur {total:,} SNPs – übliche Rohdateien enthalten etwa 600.000 bis 700.000."
            .replace(",", ".")
        )
    if total and called / total < 0.98:
        out.append(
            "Call-Rate unter 98 %. Die Probe hat überdurchschnittlich viele Messausfälle; "
            "Einzelbefunde sind entsprechend unsicherer."
        )
    return out
