"""Druckbarer Gesamtbericht als eine einzige HTML-Seite ohne Skripte und ohne externe
Ressourcen. Enthält nur, was auch im Dashboard sichtbar ist: Befunde verdeckter Themen
fehlen, bis das Thema dort aufgedeckt wurde.

Zum Speichern als PDF: im Browser drucken und „Als PDF speichern“ wählen.
"""

from datetime import datetime
from html import escape

from . import analysis, store
from .modules import ancestry_origin
from .findings import CONFIDENCE

SECTIONS = [("gesundheit", "Gesundheit"), ("pharma", "Medikamente"), ("merkmale", "Merkmale")]
LEVELS = {"hoch": "Auffällig", "erhoeht": "Erhöht", "info": "Hinweis", "normal": "Unauffällig"}
ORDER = ["hoch", "erhoeht", "info", "normal"]
CSS = """
body { font: 11pt/1.5 "Segoe UI", system-ui, sans-serif; color: #1d2327; max-width: 820px; margin: 2rem auto; padding: 0 1rem; }
h1 { font-size: 20pt; margin-bottom: 0; } h2 { font-size: 14pt; margin-top: 2.2rem; border-bottom: 1px solid #ccc; padding-bottom: .2rem; }
h3 { font-size: 11.5pt; margin: 0 0 .2rem; } .muted { color: #5d676e; } .small { font-size: 9.5pt; }
.finding { border-left: 4px solid #999; padding: .4rem 0 .4rem .9rem; margin: 1rem 0; break-inside: avoid; }
.hoch { border-color: #b3261e; } .erhoeht { border-color: #b26a00; } .info { border-color: #4a6a8a; } .normal { border-color: #2f7d4f; }
.undetermined { border-left-style: dashed; }
.tag { font-size: 9pt; border: 1px solid #bbb; border-radius: 9px; padding: 0 .45rem; margin-left: .3rem; white-space: nowrap; }
p { margin: .25rem 0; } ul { margin: .2rem 0; padding-left: 1.2rem; } table { border-collapse: collapse; margin: .3rem 0; }
td { padding: .1rem 1rem .1rem 0; border-bottom: 1px solid #e3e3e3; } .box { background: #f4f3ef; padding: .6rem .9rem; border-radius: 6px; }
@media print { body { margin: 0; max-width: none; } a { color: inherit; text-decoration: none; } }
"""


def _p(text: str, cls: str = "") -> str:
    return f'<p class="{cls}">{escape(text)}</p>' if text else ""


def _finding(f: dict) -> str:
    ok = f["status"] == "ok"
    e = f["explanation"]
    genotypes = ", ".join(
        f"{g['rsid']} {('≈ ' if g.get('imputed') is not None else '') + g['genotype'] if g['genotype'] else '–'}"
        for g in f["genotypes"]
    )
    parts = [
        f'<div class="finding {f["level"] if ok else "undetermined"}">',
        f"<h3>{escape(f['title'])}"
        + (f'<span class="tag">{LEVELS[f["level"]]}</span>' if ok else "")
        + f'<span class="tag">Evidenz {escape(f["confidence"])}</span></h3>',
        f"<p><strong>{escape(f['summary'])}</strong></p>",
        _p("Einordnung: " + e["short"]),
    ]
    if ok:
        parts += [
            _p("Was das bedeutet: " + e["meaning"], "small") if e["meaning"] else "",
            '<ul class="small">' + "".join(f"<li>{escape(a)}</li>" for a in e["assessment"]) + "</ul>",
        ]
        if f["risk"]:
            parts.append('<table class="small">' + "".join(
                f"<tr><td>{escape(r['label'])}</td><td>{escape(str(r['value']))}</td></tr>"
                for r in f["risk"]) + "</table>")
        if f["drugs"]:
            parts.append(_p("Betroffene Wirkstoffe: " + ", ".join(f["drugs"]), "small"))
        if f["notes"]:
            parts.append('<ul class="small muted">' + "".join(
                f"<li>{escape(n)}</li>" for n in f["notes"]) + "</ul>")
    if genotypes:
        parts.append(_p("Genotypen: " + genotypes, "small muted"))
    sources = ", ".join(s["label"] for s in f["sources"] if not s["url"].startswith("/"))
    if sources:
        parts.append(_p("Quellen: " + sources, "small muted"))
    return "".join(parts) + "</div>"


def _ancestry(con, source) -> str:
    out = []
    stored = store.get_meta(con, "ancestry")
    if stored and stored["source"] == source and stored["result"].get("available"):
        r = stored["result"]
        out.append("<p>Weltregionen (1000 Genomes): " + escape(", ".join(
            f"{s['name']} {s['share'] * 100:.1f} % (± {s['se'] * 100:.1f})".replace(".", ",")
            for s in r["superpopulations"] if s["share"] >= 0.001)) + "</p>")
    fine = store.get_meta(con, "ancestry_fine")
    historic = store.get_meta(con, "ancestry_historic")
    origin = ancestry_origin.summary(
        fine["result"] if fine and fine["source"] == source else None,
        historic["result"] if historic and historic["source"] == source else None)
    if origin:
        if origin["kind"] == "direkt":
            herkunft = (f"{origin['country']} – die Vergleichsgruppe "
                        f"{origin['closest']['group'].replace('_', ' ')} liegt so nah wie ihre eigenen Mitglieder")
        elif origin["kind"] == "dazwischen" and origin["between"]:
            herkunft = ("Raum zwischen " + ", ".join(origin["between"])
                        + (f"; Schwerpunkt in {origin['centre_country']}" if origin["centre_country"] else "")
                        + " – ein einzelnes Land lässt sich daraus nicht ableiten")
        else:
            herkunft = f"Großraum: {origin['region']['name']}" if origin["region"] else ""
        if herkunft:
            out.append(_p(f"Herkunft: {herkunft} (Schwerpunkt auf rund {origin['error_km']:.0f} km genau)."
                          + (" Historisch am nächsten: " + ", ".join(r["name"] for r in origin["roots"]) + "."
                             if origin["roots"] else "")))
    if fine and fine["source"] == source and fine["result"].get("available"):
        out.append("<p>Genetisch nächste Populationen (Human Origins): " + escape(", ".join(
            f"{p['group'].replace('_', ' ')} ({p['country']})" for p in fine["result"]["nearest"][:6])) + "</p>")
        place = fine["result"].get("location")
        if place:
            where = (f"{abs(place['lat']):.1f}° {'N' if place['lat'] >= 0 else 'S'}, "
                     f"{abs(place['lon']):.1f}° {'O' if place['lon'] >= 0 else 'W'}").replace(".", ",")
            out.append(_p(f"Schwerpunkt der Herkunft: {where}"
                          + (f" ({place['country']})" if place["country"] else "")
                          + f"; in der Hälfte der Prüffälle näher als {place['error_km']:.0f} km am wahren Ort"))
    deep = store.get_meta(con, "ancestry_deep")
    if deep and deep["source"] == source and deep["result"].get("available"):
        out.append("<p>Vorgeschichtliche Gruppen (Vergleich mit alten Genomen): " + escape(", ".join(
            f"{c['name']} {c['share'] * 100:.0f} % ({c['low'] * 100:.0f}–{c['high'] * 100:.0f})"
            for c in deep["result"]["components"])) + "</p>")
    historic = store.get_meta(con, "ancestry_historic")
    if historic and historic["source"] == source and historic["result"].get("available"):
        out.append("<p>Historische Gruppen (Eisenzeit bis Mittelalter): " + escape(", ".join(
            f"{c['name']} {c['share'] * 100:.0f} % ({c['low'] * 100:.0f}–{c['high'] * 100:.0f})"
            for c in historic["result"]["components"])) + "</p>")
    lineage = store.get_meta(con, "lineage")
    if lineage and lineage["source"] == source:
        y, roh = lineage["y"], lineage["roh"]
        out.append(_p(f"Väterliche Linie: {y['by_snp']} ({y['ycc']})" + (
            f", Hauptast {y['branch']}: {y['origin']}" if y.get("origin") else "")
            if y["available"] else "Väterliche Linie: " + y["reason"]))
        out.append(_p("Mütterliche Linie: " + lineage["mt"]["reason"]))
        out.append(_p(f"Homozygote Abschnitte: {roh['share'] * 100:.2f} % des Genoms in "
                      f"{roh['segments']} Abschnitten, längster {roh['longest_mb']:.1f} Mb"
                      .replace(".", ",")))
    return "".join(out) or _p("Noch nicht berechnet.", "muted")


def build(con) -> str:
    source = store.get_meta(con, "source")
    qc = store.get_meta(con, "qc")
    data = analysis.gated(con)
    hidden = [t["title"] for t in data["topics"] if not t["revealed"] and t["hidden_findings"]]
    rank = lambda f: (9 if f["status"] != "ok" else ORDER.index(f["level"]), f["title"])  # noqa: E731
    body = [
        "<h1>DNA-Auswertung</h1>",
        _p(f"{source['filename']} · eingelesen am "
           f"{datetime.fromisoformat(source['imported_at']):%d.%m.%Y} · Bericht vom "
           f"{datetime.now():%d.%m.%Y}", "muted"),
        '<p class="box"><strong>Keine Diagnose.</strong> Ein SNP-Chip misst nur einen kleinen Teil '
        "des Genoms. Ein unauffälliges Ergebnis schließt nichts aus, und seltene Treffer sind "
        "häufig Messfehler. Auffällige Befunde vor jeder Schlussfolgerung klinisch bestätigen "
        "lassen; Medikamente nie eigenmächtig ändern.</p>",
        "<h2>Datenqualität</h2>",
        _p(f"{qc['snps']:,} SNPs, Call-Rate {qc['call_rate'] * 100:.2f} %, Heterozygotie "
           f"{(qc['heterozygosity'] or 0) * 100:.1f} %, genetisches Geschlecht (geschätzt): {qc['sex']}."
           .replace(",", "§").replace(".", ",").replace("§", ".")),
    ]
    if hidden:
        body.append(_p("Nicht im Bericht, weil im Dashboard nicht aufgedeckt: " + ", ".join(hidden) + ".", "muted"))
    for category, title in SECTIONS:
        findings = sorted((f for f in data["findings"] if f["category"] == category), key=rank)
        if findings:
            body.append(f"<h2>{title}</h2>" + "".join(_finding(f) for f in findings))
    body += ["<h2>Abstammung</h2>", _ancestry(con, source), "<h2>Evidenzstufen</h2>",
             "<ul class='small'>" + "".join(
                 f"<li><strong>{k}</strong>: {escape(v)}</li>" for k, v in CONFIDENCE.items()) + "</ul>"]
    return ("<!doctype html><html lang='de'><head><meta charset='utf-8'><title>DNA-Auswertung</title>"
            f"<style>{CSS}</style></head><body>{''.join(body)}</body></html>")
