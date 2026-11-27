"""Pharmakogenetik mit PharmCAT: schreibt die eigenen Genotypen an den von PharmCAT
ausgewerteten Positionen als VCF (GRCh38), lässt PharmCAT lokal laufen und liest dessen
Bericht.

Gemessene Genotypen haben Vorrang; fehlt eine Position auf dem Chip, wird ein sicher
imputierter Genotyp verwendet. Alles andere bleibt ausdrücklich "nicht gemessen" – PharmCAT
nimmt dann nicht stillschweigend die Referenz an.
"""

import json
import re
import subprocess
from pathlib import Path

from .. import config, impute, store
from ..findings import Finding
from ..refdata import imputation as tools
from ..refdata import pharmcat as ref

IMPUTED_MIN_PROB = 0.9
SAMPLE = "PROBE"


def work_dir() -> Path:
    d = config.work_dir() / "pharmcat"
    d.mkdir(exist_ok=True)
    return d


def report_html() -> Path:
    return work_dir() / f"{SAMPLE}.report.html"


_EXTERNAL = r"(?:https?:)?//"


def offline_report() -> str:
    """Der PharmCAT-Bericht ohne alles, was beim Öffnen aus dem Internet geladen würde:
    fremde Skripte und Bilder entfallen, das Stylesheet wird aus der lokalen Kopie
    eingesetzt. Links zum Anklicken bleiben erhalten."""
    html = report_html().read_text(encoding="utf-8", errors="replace")
    html = re.sub(rf"<script\b[^>]*\bsrc\s*=\s*[\"']{_EXTERNAL}[^>]*>\s*</script>", "", html, flags=re.I)
    html = re.sub(rf"<img\b[^>]*\bsrc\s*=\s*[\"']{_EXTERNAL}[^>]*>", "", html, flags=re.I)
    css = ref.stylesheet().read_text(encoding="utf-8", errors="replace") if ref.stylesheet().exists() else ""
    # Verweise innerhalb des Stylesheets (Schriften) würden ebenfalls nachladen
    css = re.sub(rf"url\(\s*[\"']?{_EXTERNAL}[^)]*\)", "none", css)
    css = re.sub(r"@import[^;]+;", "", css)
    return re.sub(
        rf"<link\b[^>]*\bhref\s*=\s*[\"']{_EXTERNAL}[^>]*>",
        lambda _: f"<style>{css}</style>" if css else "", html, flags=re.I,
    )


def _own_genotypes(con, wanted: dict[tuple[str, int], int]) -> dict[int, tuple[str, bool]]:
    """Index der PharmCAT-Position -> (Genotyp als Buchstaben, imputiert?)."""
    chroms = [c for c, _ in wanted]
    positions = [p for _, p in wanted]
    out: dict[int, tuple[str, bool]] = {}
    if store.has_table(con, "imputed") and impute.done_for(con):
        for chrom, pos, ref_allele, alt, call in con.execute(
            """SELECT chrom, pos, ref, alt, call FROM imputed
               WHERE imputed AND prob >= ? AND (chrom, pos) IN (SELECT unnest(?), unnest(?))""",
            [IMPUTED_MIN_PROB, chroms, positions],
        ).fetchall():
            out[wanted[(chrom, pos)]] = (alt * call + ref_allele * (2 - call), True)
    for chrom, pos, genotype in con.execute(
        """SELECT chrom, pos, genotype FROM genotypes
           WHERE regexp_full_match(genotype, '[ACGT]{2}')
             AND (chrom, pos) IN (SELECT unnest(?), unnest(?))""",
        [chroms, positions],
    ).fetchall():
        out[wanted[(chrom, pos)]] = (genotype, False)  # gemessen schlägt imputiert
    return out


def build_vcf(con, path: Path) -> dict[str, dict]:
    """Schreibt das VCF für PharmCAT und gibt je Gen zurück, wie viele Positionen gemessen,
    imputiert oder unbekannt sind."""
    rows = ref.read_positions()
    mapping = ref.mapping()
    wanted = {}
    for idx, row in enumerate(rows):
        hit = next((mapping[i] for i in row["ids"] if i in mapping), None)
        if hit and len(row["ref"]) == 1 and all(len(a) == 1 for a in row["alts"]) \
                and row["ref"] in hit["alleles"]:
            wanted[(hit["chrom"], hit["pos"])] = idx
    own = _own_genotypes(con, wanted)

    coverage: dict[str, dict] = {}
    with open(ref.positions_vcf(), encoding="utf-8") as src, \
            open(path, "w", encoding="utf-8", newline="\n") as out:
        idx = 0
        for line in src:
            if line.startswith("##"):
                out.write(line)
                continue
            if line.startswith("#"):
                out.write("#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t" + SAMPLE + "\n")
                continue
            row = rows[idx]
            fields = line.rstrip("\n").split("\t")[:8]
            alleles = [row["ref"], *row["alts"]]
            genotype, imputed = own.get(idx, (None, False))
            stats = coverage.setdefault(row["gene"], {"positions": 0, "measured": 0, "imputed": 0})
            stats["positions"] += 1
            if genotype and all(a in alleles for a in genotype):
                call = "/".join(str(i) for i in sorted(alleles.index(a) for a in genotype))
                stats["imputed" if imputed else "measured"] += 1
            else:
                call = "./."
            out.write("\t".join(fields) + f"\tGT\t{call}\n")
            idx += 1
    return coverage


def run(con, log=print) -> list[dict]:
    """Lässt PharmCAT laufen und gibt die Befunde je Gen zurück."""
    if not ref.available() or not tools.java_exe():
        raise RuntimeError("PharmCAT fehlt – zuerst 'dnareader fetch-reference' ausführen.")
    vcf = work_dir() / f"{SAMPLE}.vcf"
    coverage = build_vcf(con, vcf)
    done = subprocess.run(
        [str(tools.java_exe()), "-jar", str(ref.jar()), "-vcf", str(vcf), "-o", str(work_dir()),
         "-bf", SAMPLE, "-reporterJson", "-reporterHtml"],
        capture_output=True, text=True,
        cwd=work_dir(),   # PharmCAT schreibt sein Protokoll ins aktuelle Verzeichnis
    )
    report = work_dir() / f"{SAMPLE}.report.json"
    if done.returncode != 0 or not report.exists():
        tail = (done.stdout + done.stderr).strip().splitlines()[-8:]
        raise RuntimeError("PharmCAT ist fehlgeschlagen:\n" + "\n".join(tail))
    findings = [f.to_dict() for f in parse_report(json.loads(report.read_text(encoding="utf-8")), coverage)]
    log(f"  {len(findings)} Gene ausgewertet")
    return findings


def _translate(phenotype: str) -> str:
    return PHENOTYPES.get(phenotype, phenotype)


def _level(phenotypes: list[str]) -> str:
    text = " ".join(phenotypes).lower()
    if any(w in text for w in ("poor", "deficient", "ultrarapid", "malignant", "positive")):
        return "erhoeht"
    if any(w in text for w in ("intermediate", "rapid", "decreased", "increased", "possible",
                               "indeterminate", "variable", "favorable", "unfavorable")):
        return "info"
    return "normal"


def _recommendations(report: dict, gene: str) -> list[str]:
    """Leitlinien-Empfehlungen (CPIC, sonst DPWG) für die Wirkstoffe, an denen das Gen
    beteiligt ist. Die Texte bleiben im englischen Original."""
    out, seen = [], set()
    for source in ("CPIC Guideline Annotation", "DPWG Guideline Annotation"):
        for drug, entry in sorted(report.get("drugs", {}).get(source, {}).items()):
            for guideline in entry.get("guidelines", []):
                for annotation in guideline.get("annotations", []):
                    keys = {k for item in annotation.get("lookupKey", []) for k in item}
                    text = (annotation.get("drugRecommendation") or "").strip()
                    if gene not in keys or not text or drug in seen:
                        continue
                    seen.add(drug)
                    strength = annotation.get("classification") or ""
                    out.append(f"{drug.capitalize()} ({source.split()[0]}"
                               + (f", {strength}" if strength else "") + f"): {text}")
    return out


def stored(con) -> list[Finding]:
    """Gespeicherte Befunde für die aktuell eingelesene Datei."""
    meta = store.get_meta(con, "pharmcat")
    if not meta or meta["source"] != store.get_meta(con, "source"):
        return []
    return [Finding(**f) for f in meta["findings"]]


def parse_report(report: dict, coverage: dict[str, dict]) -> list[Finding]:
    findings = []
    for gene, entry in sorted(report["genes"].items()):
        diplotypes = entry.get("recommendationDiplotypes") or entry.get("sourceDiplotypes") or []
        labels = list(dict.fromkeys(d["label"] for d in diplotypes))
        phenotypes = list(dict.fromkeys(p for d in diplotypes for p in d.get("phenotypes", [])))
        stats = coverage.get(gene, {"positions": 0, "measured": 0, "imputed": 0})
        known = stats["measured"] + stats["imputed"]
        f = Finding(
            id=f"pharmcat_{gene}",
            module="pharmcat",
            category="pharma",
            title=f"{gene} (PharmCAT)",
            gene=gene,
            confidence="A" if not stats["imputed"] else "B",
            drugs=[d["name"].capitalize() for d in entry.get("relatedDrugs", [])],
            sources=[{"label": "Vollständiger PharmCAT-Bericht (lokal)", "url": "/api/pharmcat/report"},
                     {"label": "PharmCAT", "url": "https://pharmcat.org/"}],
        )
        if stats["positions"]:
            f.notes.append(
                f"Datenlage: {stats['measured']} von {stats['positions']} ausgewerteten Positionen "
                f"gemessen, {stats['imputed']} statistisch ergänzt, "
                f"{stats['positions'] - known} unbekannt."
            )
        callable_ = labels and not all(label.startswith("Unknown") for label in labels)
        informative = [p for p in phenotypes if p not in ("No Result", "n/a")]
        if not callable_ or (stats["positions"] and not known):
            f.status = "nicht_bestimmbar"
            f.summary = "Nicht bestimmbar: PharmCAT kann dieses Gen aus den vorliegenden Daten nicht aufrufen."
            if gene in UNCALLABLE:
                f.notes.append(UNCALLABLE[gene])
            findings.append(f)
            continue

        f.level = _level(informative)
        if gene == "CYP3A5" and "Poor Metabolizer" in informative:
            f.level = "normal"
            f.notes.append("Kein aktives CYP3A5 ist bei Europäern der Normalfall; die "
                           "Standarddosierungen sind darauf ausgelegt.")
        share = known / stats["positions"] if stats["positions"] else 1.0
        f.confidence = "A" if share >= 0.9 and not stats["imputed"] else "B" if share >= 0.5 else "C"
        shown = labels[:3] + ([f"{len(labels) - 3} weitere"] if len(labels) > 3 else [])
        if len(informative) > 1:
            # Die möglichen Diplotypen führen zu verschiedenen Typen: kein eindeutiges Ergebnis.
            f.level, f.confidence = "info", "C"
            f.summary = " oder ".join(shown) + " – Metabolisierer-Typ nicht eindeutig"
            f.notes.append("Möglich sind: " + ", ".join(_translate(p) for p in informative)
                           + ". Welche Variante zutrifft, lässt sich aus den Daten nicht entscheiden.")
        else:
            f.summary = " oder ".join(shown) + (
                " – " + _translate(informative[0]) if informative else "")
        if share < 0.5:
            f.summary += f" (nur {known} von {stats['positions']} Positionen bekannt)"
        if len(labels) > 1:
            f.notes.append("Mehrere Diplotypen passen gleich gut zu den Daten; ohne Phasierung "
                           "lässt sich nicht entscheiden, welcher vorliegt.")
        uncalled = entry.get("uncalledHaplotypes") or []
        if uncalled:
            f.notes.append(
                f"{len(uncalled)} Allele ließen sich mangels Daten nicht prüfen ("
                + ", ".join(uncalled[:8]) + (" …" if len(uncalled) > 8 else "") + ")."
            )
        if stats["positions"] and known < stats["positions"]:
            f.notes.append("Fehlende Positionen wertet PharmCAT als unbekannt, nicht als unauffällig. "
                           "Ein seltenes Allel an einer solchen Stelle bliebe unentdeckt.")
        recommendations = _recommendations(report, gene)
        if f.level != "normal" and recommendations:
            f.detail = "Leitlinien-Empfehlungen (englisches Original): " + " | ".join(recommendations[:12])
        findings.append(f)
    return findings


PHENOTYPES = {
    "Normal Metabolizer": "Normaler Metabolisierer",
    "Intermediate Metabolizer": "Intermediärer Metabolisierer",
    "Poor Metabolizer": "Langsamer Metabolisierer (Poor Metabolizer)",
    "Rapid Metabolizer": "Schneller Metabolisierer (Rapid Metabolizer)",
    "Ultrarapid Metabolizer": "Ultraschneller Metabolisierer",
    "Likely Intermediate Metabolizer": "Wahrscheinlich intermediärer Metabolisierer",
    "Likely Poor Metabolizer": "Wahrscheinlich langsamer Metabolisierer",
    "Possible Intermediate Metabolizer": "Möglicherweise intermediärer Metabolisierer",
    "Indeterminate": "Unbestimmt",
    "Normal Function": "Normale Funktion",
    "Decreased Function": "Verminderte Funktion",
    "Possible Decreased Function": "Möglicherweise verminderte Funktion",
    "Poor Function": "Schlechte Funktion",
    "Increased Function": "Erhöhte Funktion",
    "Normal": "Normal",
    "Deficient": "Mangel",
    "Variable": "Variabel",
    "Uncertain Susceptibility": "Empfindlichkeit unklar",
    "Malignant Hyperthermia Susceptibility": "Anfälligkeit für maligne Hyperthermie",
    "ivacaftor non-responsive in CF patients": "kein Ansprechen auf Ivacaftor (nur bei Mukoviszidose relevant)",
    "ivacaftor responsive in CF patients": "Ansprechen auf Ivacaftor (nur bei Mukoviszidose relevant)",
}
UNCALLABLE = {
    "CYP2D6": "CYP2D6 ruft PharmCAT aus solchen Daten nicht auf: Genverdopplungen, Deletionen und "
              "Hybridgene lassen sich nur mit Sequenzierung bestimmen.",
    "HLA-A": "HLA-Typen lassen sich aus einzelnen SNPs nicht ablesen.",
    "HLA-B": "HLA-Typen lassen sich aus einzelnen SNPs nicht ablesen.",
    "MT-RNR1": "Mitochondriale Positionen sind nicht Teil der Auswertung.",
}
