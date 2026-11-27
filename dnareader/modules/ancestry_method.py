"""Wie die Abstammung zustande kommt, in Zahlen: was gemessen, was ergänzt und womit
verglichen wird. Grundlage der Ansicht „So wird gerechnet“. Enthält nur Zählungen und
feste Texte, keine Genotypen.

Der Zeitstrahl ordnet jede Gruppe der Referenzen einer Epoche zu; die Zahl der Funde je
Eintrag stammt aus den geladenen Referenzen selbst.
"""

import json
import re

from .. import impute, store
from ..refdata import aadr, ebc

PANEL_PEOPLE, PANEL_POPULATIONS = 2504, 26   # 1000 Genomes, Phase 3
GENOME_BASES = 3_100_000_000
PANEL_ID = re.compile("(HG|NA)[0-9]{5}[.]")   # HGDP-Kennungen (HGDP00511) gehören nicht dazu

# (Zeit, Titel, Text, Referenz, Gruppen). Referenz: "deep" = tiefe, "historic" = historische
# Abstammung. Zeitlich geordnet, älteste zuerst.
TIMELINE = [
    ("vor 45.000 Jahren", "Ust-Ischim, Sibirien",
     "Einer der ältesten modernen Menschen, deren Erbgut entziffert ist. Er lebte kurz nach der "
     "Trennung der Vorfahren von Europäern und Ostasiaten und dient als ferner Bezugspunkt.",
     "deep", ["ustishim"]),
    ("vor 38.000 bis 32.000 Jahren", "Eiszeitjäger aus Kostenki, Sungir und vom Jana-Fluss",
     "Jäger der Mammutsteppe zwischen Don und Ostsibirien. An ihnen lässt sich ablesen, wie weit "
     "eine Verwandtschaft zurückreicht.",
     "deep", ["kostenki", "sunghir", "yana"]),
    ("vor 15.000 bis 8.000 Jahren", "Jäger und Sammler Europas",
     "Die Bevölkerung nach der Eiszeit, von Luxemburg bis zum Eisernen Tor an der Donau, dazu ihre "
     "Verwandten in Karelien und im Kaukasus. Eine der drei Wurzeln heutiger Europäer.",
     "deep", ["whg", "irongates", "epigravettian", "ehg", "chg"]),
    ("vor 15.000 bis 3.500 Jahren", "Bezugsgruppen aus Asien, Amerika und Nordafrika",
     "Funde vom Amur, aus Nordchina, Alaska, Kasachstan, Marokko und von der Kola-Halbinsel. Sie "
     "zeigen an, ob Herkunft von außerhalb Europas mitspielt.",
     "deep", ["amur", "eastasia", "usr1", "botai", "iberomaurusian", "siberia"]),
    ("8500 bis 6000 v. Chr.", "Erste Bauern in Anatolien, der Levante und im Iran",
     "Aus Anatolien brachten ihre Nachfahren ab etwa 6500 v. Chr. den Ackerbau nach Europa – die "
     "zweite Wurzel.",
     "deep", ["eef", "turkey_ppn", "levant_ppn", "neareast"]),
    ("4500 bis 2500 v. Chr.", "Steppenhirten zwischen Wolga und Ural",
     "Die Jamnaja-Kultur und ihre Vorläufer von Chwalynsk. Ihre Nachfahren erreichten ab etwa "
     "3000 v. Chr. Mitteleuropa – die dritte Wurzel.",
     "deep", ["steppe", "khvalynsk"]),
    ("5200 bis 2300 v. Chr.", "Bandkeramiker, Schnurkeramiker, Glockenbecher-Leute, Iberer",
     "Prüfgruppen: Ihre Zusammensetzung ist aus der Forschung bekannt. An ihnen wird getestet, ob "
     "das Verfahren die richtigen Anteile findet.",
     "deep", ["lbk", "cordedware", "bellbeaker", "iberia_c"]),
    ("1000 v. Chr. bis 50 v. Chr.", "Hallstatt- und La-Tène-Kultur und ihre Nachbarn",
     "Die Welt der Kelten zwischen Ostfrankreich und Böhmen, dazu Britannien, Iberer, Etrusker, der "
     "Balkan, das Baltikum, Skythen und Sarmaten.",
     "historic", ["central", "hungary_latene", "britain_ia", "iberia", "italic", "balkan", "baltic",
                  "scythians", "sarmatians"]),
    ("1. bis 4. Jahrhundert", "Germanen der Kaiserzeit",
     "Tote aus Dänemark und Südschweden, darunter die Krieger aus dem Moor von Alken Enge, und "
     "Goten der Wielbark-Kultur.",
     "historic", ["north", "wielbark"]),
    ("1. bis 3. Jahrhundert", "Rom zur Kaiserzeit",
     "Bewohner der Hauptstadt des Reiches, viele mit Wurzeln im östlichen Mittelmeerraum.",
     "historic", ["med"]),
    ("5. bis 10. Jahrhundert", "Stämme der Völkerwanderung und des frühen Mittelalters",
     "Sachsen, Friesen, Angelsachsen, Langobarden, Bajuwaren, Alamannen und die Menschen im "
     "fränkischen Rheinland und in Belgien. An ihnen sieht man, wo zwischen den Quellen ein Stamm lag.",
     "historic", ["saxons", "frisians", "anglosaxons", "lombards", "bavarians", "alamanni", "rhineland",
                  "belgium"]),
    ("8. bis 13. Jahrhundert", "Wikinger und ihre Nachfahren",
     "Funde aus Dänemark, Schweden, Norwegen, Schleswig und der Handelsstadt Staraja Ladoga.",
     "historic", ["vikings_dk", "vikings_se", "norway", "denmark_med", "schleswig", "ladoga"]),
    ("9. bis 12. Jahrhundert", "Slawen",
     "Menschen aus der Frühzeit Polens, dazu Slawen aus der Ukraine, der Slowakei, Russland und vom "
     "Balkan.",
     "historic", ["slavic", "slavs_east", "slavs_balkan"]),
]


def _roles(meta: dict, kinds: tuple[str, ...]) -> dict:
    """Zählung einer Referenz: Funde je Gruppe ohne den Bezugspunkt (heutige Menschen)."""
    base = meta["outgroups"][0]
    groups = {g: len(meta["groups"][g]) for kind in kinds for g in meta[kind] if g != base}
    return {"groups": groups, "finds": sum(groups.values()), "outgroups": len(meta["outgroups"]),
            "sources": len(meta["sources"]) + len(meta["extra"]), "snps": meta["n_snps"]}


def facts(con) -> dict:
    qc = store.get_meta(con, "qc") or {}
    imputation = store.get_meta(con, "imputation") if impute.done_for(con) else None
    references = {}
    if aadr.ancient_available():
        meta = json.loads((aadr.aadr_dir() / "ancient.json").read_text(encoding="utf-8"))
        references["deep"] = _roles(meta, ("sources", "extra", "outgroups", "checks"))
    if aadr.historic_available():
        meta = json.loads((aadr.aadr_dir() / "historic.json").read_text(encoding="utf-8"))
        references["historic"] = _roles(meta, ("sources", "extra", "outgroups", "comparison"))
    modern = None
    if aadr.available():
        people = json.loads((aadr.aadr_dir() / "modern.json").read_text(encoding="utf-8"))["people"]
        # ein Teil dieser Menschen gehört auch zum 1000-Genomes-Panel (Kennungen HG00096, NA12878 …)
        shared = sum(bool(PANEL_ID.match(p["id"])) for p in people)
        groups = {p["group"] for p in people}
        if ebc.available():
            extra = json.loads((ebc.ebc_dir() / "modern_extra.json").read_text(encoding="utf-8"))["people"]
            people = people + extra
            groups |= {p["group"] for p in extra}
        modern = {"people": len(people), "populations": len(groups), "in_panel": shared}
    timeline = [
        {"when": when, "title": title, "text": text, "use": use,
         "finds": sum(references[use]["groups"].get(g, 0) for g in groups)}
        for when, title, text, use, groups in TIMELINE if use in references
    ]
    return {
        "chip": qc.get("called"),
        "chip_share": qc["called"] / GENOME_BASES if qc.get("called") else None,
        "imputation": {"imputed": imputation["imputed"], "confident": imputation["confident"]}
        if imputation else None,
        "panel": {"people": PANEL_PEOPLE, "populations": PANEL_POPULATIONS},
        "modern": modern,
        "people": PANEL_PEOPLE + (modern["people"] - modern["in_panel"] if modern else 0),
        "deep": {k: v for k, v in references["deep"].items() if k != "groups"} if "deep" in references else None,
        "historic": {k: v for k, v in references["historic"].items() if k != "groups"}
        if "historic" in references else None,
        "finds": sum(r["finds"] for r in references.values()),
        "timeline": [t for t in timeline if t["finds"]],
    }
