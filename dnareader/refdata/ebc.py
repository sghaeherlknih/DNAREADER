"""Genotypen heutiger Europäer aus dem freien Archiv des Estonian Biocentre (evolbio.ut.ee).

Warum: Der Human-Origins-Datensatz hat ausgerechnet in Mitteleuropa große Lücken. Deutschland,
Österreich, die Niederlande, Dänemark und die Schweiz fehlen ganz, Polen ist mit einer
einzigen Person vertreten, Schweden, die Slowakei und Slowenien gar nicht. Wer von dort
stammt, hat deshalb keine Nachbarn in der Nähe, und die Ortsschätzung greift daneben.

Von hier kommen Polen, Schweden, Slowaken und Slowenen dazu, außerdem mehr Kroaten, Griechen,
Sizilianer, Mittelitaliener, Moldauer, Letten, Belarussen und Russen. Deutsche sind auch hier
nicht zu haben: Die 13 Personen, die in einem der Sätze „German“ heißen, haben keinen
dokumentierten Beprobungsort und liegen genetisch weit auseinander (von Polen bis Frankreich);
sie bleiben außen vor.

Die Daten sind auf Illumina-Chips erhoben, Human Origins auf einem Affymetrix-Chip. Gemeinsam
haben beide rund 35.000 Stellen, auf die sich die feinere Abstammung dadurch beschränkt. Das
kostet nichts: Gemessen mit je einer ganz weggelassenen Bevölkerung liegt die Ortsschätzung
mit diesen Stellen und den zusätzlichen Gruppen bei 344 km mittlerer Abweichung, mit dem
vollen Human-Origins-Satz allein bei 412 km. Die Illumina-Stellen sind für Unterschiede
innerhalb Europas die besseren.

Die Daten stehen dort „for academic research“ mit der Bitte um Zitat der Arbeiten; beide
Arbeiten werden in der Oberfläche und im README genannt. Heruntergeladen wird direkt vom
Archiv, nichts davon liegt im Repository.
"""

import json
import re
from pathlib import Path

import numpy as np

from . import download, ref_dir
from . import aadr

BASE = "http://evolbio.ut.ee/"
SOURCES = {
    "slavic": {
        "prefix": "slavic/slavic_nomiss",
        "paper": "Kushniarevich et al. 2015, PLoS ONE 10:e0135820",
    },
    "khazar": {
        "prefix": "khazar/new_data_in_paper",
        "paper": "Behar et al. 2013, Human Biology 85:859",
    },
}
VERSION = 1
MIN_GROUP_SIZE = 3
# Die Dateien nennen nur Kennungen wie „Slovakia12“. Hier steht, wofür sie stehen:
# Kennung im Satz -> (Gruppenname, Land, Breite, Länge). Die Gruppennamen sind so gewählt,
# dass sie zu den Namen des Human-Origins-Datensatzes passen und `ancestry_fine.cluster_of`
# sie derselben Herkunftsregion zuordnet. Koordinaten sind der Mittelpunkt des Landes oder
# der genannten Region, wie sie die Annotation des AADR für ihre Gruppen auch verwendet.
GROUPS = {
    "Poland": ("Polish", "Poland", 52.0, 19.5),
    "Pole_Poland": ("Polish", "Poland", 52.0, 19.5),
    "pole": ("Polish", "Poland", 52.0, 19.5),
    "Sweden": ("Swedish", "Sweden", 59.3, 15.0),
    "Slovakia": ("Slovak", "Slovakia", 48.7, 19.5),
    "Slovenian": ("Slovenian", "Slovenia", 46.1, 14.8),
    "Croatia_Cro": ("Croatian", "Croatia", 45.5, 16.3),
    "Croatia_B-H": ("Croatian_Bosnia", "Bosnia-Herzegovina", 44.0, 17.8),
    "croatia_B-H": ("Croatian_Bosnia", "Bosnia-Herzegovina", 44.0, 17.8),
    "latvian": ("Latvian", "Latvia", 56.9, 24.6),
    "belarusian": ("Belarusian", "Belarus", 53.7, 27.9),
    "belorus": ("Belarusian", "Belarus", 53.7, 27.9),
    "Russia_Smol": ("Russian_Smolensk", "Russia", 54.8, 32.0),
    "Russia_Tver": ("Russian_Tver", "Russia", 56.9, 35.9),
    "Russia_Kostr": ("Russian_Kostroma", "Russia", 57.8, 41.0),
    "RusPinega": ("Russian_Archangelsk_Pinega", "Russia", 64.7, 43.4),
    "russianOrjol": ("Russian_Orjol", "Russia", 53.0, 36.1),
    "RussianOrjol": ("Russian_Orjol", "Russia", 53.0, 36.1),
    "russianKursk": ("Russian_Kursk", "Russia", 51.7, 36.2),
    "RussianKursk": ("Russian_Kursk", "Russia", 51.7, 36.2),
    "russianVoron": ("Russian_Voronezh", "Russia", 51.7, 39.2),
    "RussianVoron": ("Russian_Voronezh", "Russia", 51.7, 39.2),
    "moldavian_V": ("Moldavian", "Moldova", 47.0, 28.9),
    "gagauz": ("Gagauz", "Moldova", 46.3, 28.7),
    "Gagauz": ("Gagauz", "Moldova", 46.3, 28.7),
    "ItalyAbruzzo": ("Italian_Central", "Italy", 42.2, 13.8),
    "W-Sicily": ("Sicilian", "Italy", 37.8, 13.0),
    "C-Sicily": ("Sicilian", "Italy", 37.5, 14.1),
    "E-Sicily": ("Sicilian", "Italy", 37.5, 15.1),
    "Ag-Sicily": ("Sicilian", "Italy", 37.3, 13.6),
    "GreeceThessaly": ("Greek_Thessaly", "Greece", 39.6, 22.4),
    "GreeceCentr": ("Greek_Central", "Greece", 38.6, 22.4),
    "GreecePelop": ("Greek_Peloponnese", "Greece", 37.5, 22.4),
    "GreeceMaced": ("Greek_Macedonia", "Greece", 40.8, 22.0),
}
# „Slovakia12“, „pole12p_1m“: die laufende Nummer am Ende gehört nicht zum Namen
_NUMBER = re.compile(r"[-_]?[0-9]+[A-Za-z]?[0-9]*(_1m)?$")
_COMPLEMENT = {"A": "T", "T": "A", "C": "G", "G": "C"}
_AMBIGUOUS = ({"A", "T"}, {"C", "G"})


def ebc_dir() -> Path:
    d = ref_dir() / "ebc"
    d.mkdir(exist_ok=True)
    return d


def path(name: str, kind: str) -> Path:
    return ebc_dir() / f"{name}.{kind}"


def available() -> bool:
    meta = ebc_dir() / "modern_extra.json"
    if not ((ebc_dir() / "modern_extra.npy").exists() and meta.exists()):
        return False
    return json.loads(meta.read_text(encoding="utf-8")).get("version") == VERSION


def _ho_snps() -> dict[tuple[str, str], tuple[int, str, str]]:
    """Autosomale, strangeindeutige SNPs des Human-Origins-Satzes: (Chromosom, Position) ->
    (Zeile, erstes Allel, zweites Allel)."""
    out = {}
    for i, line in enumerate(open(aadr.path("ho", "snp"), encoding="utf-8")):
        _, chrom, _, pos, a1, a2 = line.split()
        if chrom.isdigit() and int(chrom) <= 22 and {a1, a2} not in _AMBIGUOUS:
            out[(chrom, pos)] = (i, a1, a2)
    return out


def _same_allele(x: str, y: str, a1: str, a2: str) -> bool | None:
    """Steht x für dasselbe Allel wie a1? None, wenn die Paare nicht zusammenpassen. Der
    Gegenstrang zählt mit: ein A/G-SNP kann anderswo als T/C notiert sein."""
    if {x, y} == {a1, a2}:
        return x == a1
    if {_COMPLEMENT.get(x), _COMPLEMENT.get(y)} == {a1, a2}:
        return _COMPLEMENT.get(x) == a1
    return None


def _mapping(name: str, ho: dict) -> dict[int, tuple[int, bool]]:
    """Gemeinsame SNPs: Zeile im Human-Origins-Satz -> (Zeile in dieser Datei, gleiche
    Allelrichtung?)."""
    out = {}
    for row, line in enumerate(open(path(name, "bim"), encoding="utf-8")):
        chrom, _, _, pos, x, y = line.split()
        entry = ho.get((chrom, pos))
        if entry is None or x == y or {x, y} in _AMBIGUOUS:
            continue
        same = _same_allele(x, y, entry[1], entry[2])
        if same is not None:
            out[entry[0]] = (row, same)
    return out


def _individuals(name: str) -> list[tuple[int, str, tuple]]:
    """Personen mit bekanntem Beprobungsort: (Zeile, Kennung, Eintrag aus GROUPS)."""
    out = []
    for row, line in enumerate(open(path(name, "fam"), encoding="utf-8")):
        if not line.strip():
            continue
        ident = line.split()[0]
        entry = GROUPS.get(_NUMBER.sub("", ident))
        if entry is not None:
            out.append((row, ident, entry))
    return out


def _allele_counts(name: str, rows: list[int], snps: np.ndarray, orientation: np.ndarray) -> np.ndarray:
    """Zahl des ersten Human-Origins-Allels je gewählter Person und SNP; -1 fehlt.
    PLINK-Format: je Byte vier Personen, zwei Bit je Person, niederwertige Bits zuerst."""
    n_people = sum(1 for line in open(path(name, "fam"), encoding="utf-8") if line.strip())
    n_snps = sum(1 for _ in open(path(name, "bim"), encoding="utf-8"))
    width = (n_people + 3) // 4
    raw = np.fromfile(path(name, "bed"), dtype=np.uint8)
    if raw[:3].tolist() != [0x6C, 0x1B, 0x01] or len(raw) - 3 != width * n_snps:
        raise RuntimeError(f"Unerwartetes PLINK-Format in {path(name, 'bed').name}")
    packed = raw[3:].reshape(n_snps, width)[snps]
    people = np.asarray(rows)
    codes = (packed[:, people // 4] >> (2 * (people % 4))) & 3
    # 0 = beide erstes Allel, 2 = gemischt, 3 = beide zweites Allel, 1 = fehlt
    counts = np.select([codes == 0, codes == 2, codes == 3], [2, 1, 0], default=-1).astype(np.int8)
    return np.where((counts >= 0) & ~orientation[:, None], 2 - counts, counts).astype(np.int8)


def build(log=print) -> dict:
    """Schreibt die Genotypen der zusätzlichen Personen an den Stellen, die beide Chips haben."""
    ho = _ho_snps()
    maps = {name: _mapping(name, ho) for name in SOURCES}
    shared = np.array(sorted(set.intersection(*(set(m) for m in maps.values()))))
    blocks, people, seen = [], [], set()
    for name, mapping in maps.items():
        chosen = [(row, ident, entry) for row, ident, entry in _individuals(name) if ident not in seen]
        seen.update(ident for _, ident, _ in chosen)
        if not chosen:
            continue
        order = np.array([mapping[s][0] for s in shared])
        orientation = np.array([mapping[s][1] for s in shared])
        blocks.append(_allele_counts(name, [row for row, _, _ in chosen], order, orientation).T)
        people += [{"id": f"{name}:{ident}", "group": group, "country": country,
                    "lat": lat, "lon": lon} for _, ident, (group, country, lat, lon) in chosen]
    sizes: dict[str, int] = {}
    for p in people:
        sizes[p["group"]] = sizes.get(p["group"], 0) + 1
    keep = [i for i, p in enumerate(people) if sizes[p["group"]] >= MIN_GROUP_SIZE]
    matrix = np.vstack(blocks)[keep]
    people = [people[i] for i in keep]
    np.save(ebc_dir() / "modern_extra.npy", matrix)
    meta = {"version": VERSION, "ho_index": [int(s) for s in shared], "people": people,
            "papers": [src["paper"] for src in SOURCES.values()]}
    (ebc_dir() / "modern_extra.json").write_text(json.dumps(meta), encoding="utf-8")
    log(f"  {len(people)} Personen aus {len({p['group'] for p in people})} Bevölkerungen, "
        f"{len(shared)} Stellen gemeinsam mit Human Origins")
    return meta


def fetch(log=print) -> None:
    if available():
        log("  vorhanden: zusätzliche heutige Bevölkerungen")
        return
    if not aadr.snps_available("ho"):
        raise RuntimeError("Die Human-Origins-SNP-Liste fehlt; zuerst die AADR-Referenz laden.")
    for name, source in SOURCES.items():
        for kind in ("bed", "bim", "fam"):
            download(f"{BASE}{source['prefix']}.{kind}", path(name, kind), log=log)
    build(log)
    for name in SOURCES:   # nur für den Aufbau gebraucht
        for kind in ("bed", "bim", "fam"):
            path(name, kind).unlink()


def load() -> tuple[np.ndarray, dict]:
    """Genotypen (Personen x gemeinsame SNPs) und die Beschreibung dazu."""
    meta = json.loads((ebc_dir() / "modern_extra.json").read_text(encoding="utf-8"))
    return np.load(ebc_dir() / "modern_extra.npy"), meta
