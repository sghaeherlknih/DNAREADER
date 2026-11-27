"""Historische Abstammung: Anteile der Bevölkerungen, die Europa zwischen Eisenzeit und
Mittelalter prägten – näher an der Gegenwart als die tiefe Abstammung und mit denselben
Mitteln gerechnet (`mixture.py`, `qpadm.py`, Erbgut aus Skelettfunden des AADR):
  - Nordgermanen: Dänemark und Südschweden zur römischen Kaiserzeit
  - Mitteleuropa der Eisenzeit: Hallstatt- und La-Tène-Kultur, die Welt der Kelten
  - Slawen: Polen des 10. bis 12. Jahrhunderts
  - nur bei deutlichem Beitrag: der römische Mittelmeerraum (Rom zur Kaiserzeit)

Was die Zahlen bedeuten und was nicht. Die drei Hauptquellen stehen sich genetisch sehr nahe
(FST 0,005 bis 0,009), viel näher als Jäger, Bauern und Steppenhirten der tiefen Abstammung.
Daraus folgt zweierlei:
  - Für eine einzelne Person reicht die Spanne je Anteil über rund ±12 bis ±15 Prozentpunkte.
    Sie hängt am Erbgut dieser einen Person: Mehr SNPs (alle 1,1 Millionen statt der
    Transversionen) oder größere Vergleichsgruppen verengen sie kaum. Bevölkerungsmittel
    sind dagegen scharf.
  - „Germanisch“ und „keltisch“ sind keine sauber getrennten Erbgut-Gruppen. Die Germanen des
    Festlands trugen selbst beides: Sachsen des 8. bis 10. Jahrhunderts aus Niedersachsen
    kommen auf rund 20 % Nordgermanen und 70 % Mitteleuropa der Eisenzeit. Aus
    Norddeutschland vor dem Mittelalter gibt es kein Erbgut, weil die Toten verbrannt wurden.
    Die Anteile beschreiben deshalb die Lage zwischen den Bezugsgruppen; was sie bedeuten,
    zeigen die mitgelieferten Vergleichswerte historischer Stämme und heutiger Bevölkerungen.

Gemessen (Transversionen, Chi-Quadrat bei 18 bis 20 Freiheitsgraden):
  - Fundgruppen, aus den Quellen herausgenommen und wie eine fremde Probe geschätzt:
    dänische Kaiserzeit 82 bis 106 % Nordgermanen, Polen 80 bis 110 % Slawen. Für die
    Hallstatt- und La-Tène-Funde gelingt das nicht: Böhmen und Nordfrankreich unterscheiden
    sich fast so stark voneinander wie von den Nordgermanen; die Quelle ist ihr Mittel.
  - heutige Einzelpersonen (vollständige Genome; Nordgermanen / Mitteleuropa / Slawen):
    Isländer 65/29/6, Nordwesteuropäer 45/48/8, Engländer 39/58/3, Franzosen 21/58/4 mit
    Mittelmeerraum bei jedem Zweiten, ein Pole 5/14/81, ein Tscheche 16/39/46; Norditaliener
    und Toskaner 56 bis 64 % Mittelmeerraum, eine Griechin 98 %. Chi-Quadrat 18 bis 56.
  - abgewiesen (deutlich negative Anteile oder Chi-Quadrat über 65): Samen, Mari, Menschen
    aus dem Kaukasus, Anatolien und dem Iran, die meisten Sarden und Russen.
  - eine Referenzperson des 1000-Genomes-Panels (Nordwesteuropäer) auf dem Chip-Layout mit
    Imputation gegen ihr vollständig sequenziertes Erbgut: 30/65/5 gegen 31/67/2, größte
    Abweichung 2,8 Prozentpunkte. Mit den wahren Genotypen an denselben SNPs 31/65/5 – die
    Imputation selbst verschiebt die Anteile also um höchstens einen halben Punkt. Ein
    Toskaner: 12/31/0 und 57 % Mittelmeerraum gegen 10/35/0 und 55 %, Abweichung 3,3 Punkte.
  - Alle 1,1 Millionen SNPs statt der Transversionen verschieben den slawischen Anteil um
    rund 7 Prozentpunkte nach unten (Schäden alter DNA in den dünn sequenzierten Funden) und
    verengen die Spanne nur um ein Siebtel; deshalb bleibt es bei den Transversionen.
"""

import dataclasses
import json

import numpy as np

from .. import store
from ..refdata import aadr
from . import ancestry_deep, ancestry_fine, mixture

MAX_CHISQ = 65.0
RULES = mixture.Rules(
    min_snps=ancestry_deep.MIN_SNPS, z_add=3.0, min_extra=0.05, min_z=-2.5, max_chisq=MAX_CHISQ,
    not_covered=("Dieses Erbgut lässt sich nicht als Mischung der historischen Gruppen beschreiben. "
                 "Das Modell gilt für Menschen mit Vorfahren aus Mittel-, West-, Nord- und Südeuropa "
                 "und dem slawischen Osten; für andere Herkunft – etwa baltische, finno-ugrische, "
                 "kaukasische oder außereuropäische – fehlen ihm die passenden Quellen."))
# Vergleichsgruppen: ganze Gruppen haben so kleine Fehler, dass fast jeder leicht negative
# Anteil „deutlich“ wäre. Für sie wird ein negativer Anteil deshalb immer gestrichen.
COMPARE = dataclasses.replace(RULES, min_z=-np.inf)
URALIC = ("Die tiefe Abstammung zeigt nordasiatische Herkunft, wie sie Finnen, Samen und viele "
          "Russen tragen. Dafür hat dieses Modell keine Quelle; seine Anteile wären irreführend.")
URALIC_LIMIT = 0.05
SIMILAR = 3   # so viele ähnlichste Vergleichsgruppen werden genannt
SHOW_EXTRA = 0.10   # ab diesem Anteil zählt die Zusatzquelle bei einer Vergleichsgruppe

COMPONENTS = {
    "north": {
        "name": "Nordgermanen",
        "period": "Dänemark und Südschweden, 1. bis 4. Jahrhundert",
        "text": "Menschen aus dem Kerngebiet der Germanen zur römischen Kaiserzeit, darunter die "
                "Toten aus dem Moor von Alken Enge. Aus Norddeutschland selbst gibt es aus dieser "
                "Zeit kein Erbgut, weil die Toten dort verbrannt wurden.",
    },
    "central": {
        "name": "Mitteleuropa der Eisenzeit (Kelten)",
        "period": "Hallstatt- und La-Tène-Kultur, 8. bis 1. Jahrhundert v. Chr.",
        "text": "Die Bevölkerung zwischen Ostfrankreich, Süddeutschland, Österreich und Böhmen, "
                "Trägerin der keltischen Kultur. Viel von ihr steckt auch in den germanischen "
                "Stämmen des Festlands, die später dort lebten.",
    },
    "slavic": {
        "name": "Slawen",
        "period": "Polen, 10. bis 12. Jahrhundert",
        "text": "Menschen aus der Frühzeit des polnischen Staates, wenige Jahrhunderte nach der "
                "Ausbreitung der Slawen über das östliche Mitteleuropa.",
    },
    "med": {
        "name": "Römischer Mittelmeerraum",
        "period": "Rom, 1. bis 3. Jahrhundert",
        "text": "Bewohner Roms und seiner Umgebung zur Kaiserzeit. Viele stammten aus dem "
                "östlichen Mittelmeerraum; ihre Herkunft findet sich heute vor allem in Süd- und "
                "Südosteuropa.",
    },
}
# Historische Gruppen, die zum Vergleich gezeigt werden (in dieser Reihenfolge)
GROUPS = {
    "frisians": "Friesen und Sachsen (Niederlande, 5. bis 10. Jh.)",
    "saxons": "Sachsen (Niedersachsen, 8. bis 10. Jh.)",
    "schleswig": "Schleswig (um 1100)",
    "rhineland": "Rheinland zur Merowingerzeit (Alt-Inden, um 600)",
    "alamanni": "Alamannen (Niederstotzingen, um 600)",
    "bavarians": "Bajuwaren (Bayern, um 500)",
    "belgium": "Belgien (7. bis 9. Jh.)",
    "anglosaxons": "Angelsachsen (England, 5. bis 8. Jh.)",
    "vikings_dk": "Wikinger aus Dänemark",
    "vikings_se": "Wikinger aus Schweden",
    "norway": "Norwegen (Eisenzeit und Wikinger)",
    "wielbark": "Goten (Wielbark-Kultur, Polen, 1. bis 4. Jh.)",
    "lombards": "Langobarden (Ungarn und Norditalien, 6. Jh.)",
    "ladoga": "Staraja Ladoga (Rus, um 1050)",
    "slavs_east": "Slawen in Tschechien, der Slowakei, der Ukraine und Russland (8. bis 14. Jh.)",
    "slavs_balkan": "Slawen auf dem Balkan (9. bis 12. Jh.)",
    "baltic": "Balten (Lettland, Litauen, Estland, Eisenzeit)",
    "britain_ia": "Britannien in der Eisenzeit (Kelten)",
    "hungary_latene": "Kelten in Ungarn (La-Tène-Kultur)",
    "italic": "Etrusker und Latiner (Mittelitalien, Eisenzeit)",
    "iberia": "Iberer und Keltiberer (Spanien, Eisenzeit)",
    "balkan": "Balkan in der Eisenzeit (Kroatien bis Bulgarien)",
}


# Heutige Bevölkerungen zum Vergleich (Kennungen wie in der tiefen Abstammung). Es fehlen die,
# die das Modell nicht beschreibt: Sarden, Basken, Finnen, Russen, Balten, Albaner.
MODERN = ("CEU", "GBR", "English", "Orcadian", "Norwegian", "Icelandic", "French", "IBS", "Italian_North",
          "TSI", "Sicilian", "Greek", "Czech", "Hungarian", "Croatian", "Romanian", "Bulgarian",
          "Ukrainian", "Belarusian")


def estimate(target: np.ndarray, block: np.ndarray, freq: np.ndarray, meta: dict,
             sources: list[str] | None = None, check_fit: bool = True, spread: bool = True) -> dict:
    """Anteile für ein Ziel (Allelfrequenz je SNP der Referenz, NaN = fehlt); Einzelheiten in
    `mixture.estimate`."""
    return mixture.estimate(target, block, freq, meta, RULES, sources, check_fit, spread)


def _without(meta: dict, label: str) -> dict:
    """Die Rollen ohne eine Außengruppe – für den Fall, dass sie selbst das Ziel ist."""
    return meta | {"outgroups": [o for o in meta["outgroups"] if o != label]}


def _shares(target: np.ndarray, block: np.ndarray, freq: np.ndarray, meta: dict) -> list[float] | None:
    """Anteile einer Vergleichsgruppe an allen Quellen (feste, dann Zusatzquellen). Die
    Zusatzquelle zählt nur ab einem nennenswerten Anteil; sonst gilt das einfache Modell."""
    models = mixture.all_models(target, block, freq, meta, COMPARE)
    wide = models.get(mixture.model_key(meta["extra"]))
    if wide and wide[-1] >= SHOW_EXTRA:
        return wide
    return models[""] + [0.0] * len(meta["extra"]) if "" in models else None


def reference(con, log=print) -> dict:
    """Dieselbe Schätzung für historische Fundgruppen und heutige Bevölkerungen. Hängt nur
    von den Referenzdaten ab und wird deshalb einmal berechnet und abgelegt."""
    cache = aadr.aadr_dir() / "historic_reference.json"
    array = {k: v for k, v in ancestry_deep.COMPARISON_ARRAY.items() if k in MODERN} if aadr.available() else {}
    key = {"version": aadr.HISTORIC_VERSION, "ancient": aadr.ANCIENT_VERSION, "groups": GROUPS,
           "modern": list(MODERN), "array": array, "show_extra": SHOW_EXTRA}
    if cache.exists():
        stored = json.loads(cache.read_text(encoding="utf-8"))
        if stored.get("key") == key:
            return stored
    log("  Vergleichswerte für historische Gruppen und heutige Bevölkerungen (einmalig, einige Minuten)")
    freq, meta = aadr.load_historic()
    block = ancestry_deep._blocks(con, freq.shape[1])
    labels = list(meta["groups"])
    historic = [
        {"name": name, "n": len(meta["groups"][label]),
         "shares": _shares(freq[labels.index(label)], block, freq, _without(meta, label))}
        for label, name in GROUPS.items() if label in labels
    ]
    deep_freq, deep_meta = aadr.load_ancient()
    populations = [
        {"name": name, "n": n, "array": is_array, "shares": _shares(target, block, freq, meta)}
        for label, name, n, is_array, target in ancestry_deep.modern_targets(con, deep_freq, deep_meta)
        if label in MODERN
    ]
    result = {"key": key, "sources": meta["sources"] + meta["extra"],
              "historic": [g for g in historic if g["shares"]],
              "populations": [p for p in populations if p["shares"]]}
    cache.write_text(json.dumps(result), encoding="utf-8")
    return result


def most_similar(shares: dict[str, float], reference: dict, count: int = SIMILAR) -> list[str]:
    """Die Vergleichsgruppen, deren Anteile den eigenen am nächsten liegen (eine nicht
    gewählte Zusatzquelle zählt als null)."""
    own = [shares.get(s, 0.0) for s in reference["sources"]]
    rows = [(float(np.abs(np.subtract(g["shares"], own)).sum()), g["name"])
            for g in reference["historic"] + reference["populations"]]
    return [name for _, name in sorted(rows)[:count]]


def _uralic(con) -> bool:
    """Hat die tiefe Abstammung die nordasiatische Zusatzquelle gewählt?"""
    stored = store.get_meta(con, "ancestry_deep")
    if not stored or stored.get("source") != store.get_meta(con, "source"):
        return False
    return any(c["id"] == "siberia" and c["share"] >= URALIC_LIMIT
               for c in stored["result"].get("components", []))


def compute(con, log=print) -> dict:
    if not aadr.historic_available():
        return {"available": False, "reason": "Die Referenz mit Funden von der Eisenzeit bis zum "
                                              "Mittelalter ist nicht geladen ('dnareader "
                                              "fetch-reference' lädt sie nach)."}
    if ancestry_deep._outside_europe(con):
        return {"available": False, "reason": ancestry_deep.OUTSIDE}
    if _uralic(con):
        return {"available": False, "reason": URALIC}
    freq, meta = aadr.load_historic()
    idx, own, place, n_imputed = ancestry_fine.user_genotypes(con, "deep")
    target = np.full(freq.shape[1], np.nan)
    target[idx] = own / 2.0
    block = np.full(freq.shape[1], -1, dtype=np.int64)
    block[idx] = place // ancestry_deep.BLOCK_BP
    names, sums, counts = mixture.sums(target, block, freq, meta)
    result = mixture.estimate_sums(names, sums, counts, meta, RULES)
    if not result["fits"]:
        return {"available": False, "reason": result["reason"], "snps": result["snps"]}
    log(f"  {result['snps']:,} SNPs".replace(",", "."))
    extras = [s for s in result["sources"] if s in meta["extra"]]
    # zur Einordnung: dieselbe Probe im einfachen Modell mit nur den drei festen Quellen
    simple = mixture.estimate_sums(names, sums, counts, meta, RULES, meta["sources"],
                                   check_fit=False, spread=False) if extras else None
    compared = reference(con, log)
    model = mixture.model_key(extras)
    return {
        "available": True,
        "snps": result["snps"],
        "snps_imputed": n_imputed,
        "model": model,
        "components": [
            {"id": s, **COMPONENTS[s], "share": result["shares"][i], "low": result["low"][i],
             "high": result["high"][i], "individuals": len(meta["groups"][s])}
            for i, s in enumerate(result["sources"])
        ],
        "simple": simple["shares"] if simple and simple["fits"] else None,
        "similar": most_similar(dict(zip(result["sources"], result["shares"])), compared),
        "reference": compared,
    }
