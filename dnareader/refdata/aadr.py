"""Allen Ancient DNA Resource (AADR, Reich-Labor, Harvard; Lizenz CC0), Version 66.

Zwei Datensätze daraus:
  - "ho" (Human Origins, rund 277.000 SNPs): heutige Menschen aus vielen einzelnen
    Populationen, darunter deutlich mehr europäische als im 1000-Genomes-Panel. Behalten
    werden die heutigen Personen aus Europa, dem Kaukasus, dem Nahen Osten und Nordafrika.
  - "k1240" (rund 1,2 Millionen SNPs): Erbgut aus Skelettfunden und vollständig
    sequenzierte heutige Menschen. Daraus stammen die Allelfrequenzen der
    vorgeschichtlichen Gruppen und der Außengruppen für die tiefe Abstammung und die der
    Gruppen von der Eisenzeit bis ins Mittelalter für die historische Abstammung.

Die Genotypdateien sind mehrere Gigabyte groß, aber nach Personen geordnet. Geladen werden
deshalb nur die Datensätze der gebrauchten Personen (Teilabrufe, mehrere gleichzeitig),
zusammen rund 0,7 GB. Auf der Platte bleiben davon nur die Frequenzen je Gruppe.
"""

import csv
import json
import math
import os
import re
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from .. import store
from . import USER_AGENT, download, ref_dir, retryable

BASE = "https://dataverse.harvard.edu/api/access/datafile/"
DATASETS = {
    "ho": {"ind": "13994523", "snp": "13994524", "anno": "13994525", "geno": "13994522",
           "col_snps": 29},
    "k1240": {"ind": "13994513", "snp": "13994514", "anno": "13994515", "geno": "13994829",
              "col_snps": 26},
}
# Spalten der Annotationstabelle (in beiden Datensätzen gleich)
COL_ID, COL_PERSON, COL_DATE, COL_GROUP, COL_COUNTRY, COL_LAT, COL_LON, COL_ASSESSMENT = \
    0, 2, 10, 14, 16, 17, 18, 47
# Westeurasien: Europa, Kaukasus, Naher Osten, Nordafrika
LAT, LON = (25.0, 72.0), (-25.0, 60.0)
_SUSPECT = re.compile(r"(QCremove|Discovery|WGA|contam|Ignore|-o|_o\d|-rel|dup)", re.I)
MIN_GROUP_SIZE = 4
HEADER_BYTES = 48
ATTEMPTS = 6
MAX_RUN = 150   # höchstens so viele Personen je Teilabruf
WORKERS = 6     # gleichzeitige Teilabrufe
ANCIENT_DATASET = "k1240"


def aadr_dir() -> Path:
    d = ref_dir() / "aadr"
    d.mkdir(exist_ok=True)
    return d


def path(dataset: str, kind: str) -> Path:
    return aadr_dir() / f"{dataset}.{kind}"


def available() -> bool:
    return (aadr_dir() / "modern.npy").exists() and (aadr_dir() / "modern.json").exists()


def ancient_available() -> bool:
    """Liegt die Referenz für die tiefe Abstammung in der aktuellen Fassung vor?"""
    meta = aadr_dir() / "ancient.json"
    if not ((aadr_dir() / "ancient.npy").exists() and meta.exists() and path("deep", "snp").exists()):
        return False
    return json.loads(meta.read_text(encoding="utf-8")).get("version") == ANCIENT_VERSION


def fetch_tables(dataset: str, log=print) -> None:
    for kind in ("ind", "snp", "anno"):
        download(BASE + DATASETS[dataset][kind], path(dataset, kind), log=log)


def historic_available() -> bool:
    """Liegt die Referenz für die historische Abstammung passend zur tiefen vor? Beide teilen
    sich die SNP-Auswahl."""
    meta = aadr_dir() / "historic.json"
    if not ((aadr_dir() / "historic.npy").exists() and meta.exists() and ancient_available()):
        return False
    stored = json.loads(meta.read_text(encoding="utf-8"))
    return stored.get("version") == HISTORIC_VERSION and stored.get("ancient_version") == ANCIENT_VERSION


def fetch(log=print) -> None:
    if available() and ancient_available() and historic_available():
        log("  vorhanden: Referenzen aus dem AADR")
        return
    if not available():
        fetch_tables("ho", log)
        build(log)
    if ancient_available() and historic_available():
        return
    fetch_tables(ANCIENT_DATASET, log)
    if not ancient_available():
        build_ancient(log)
    if not historic_available():
        build_historic(log)
    for kind in ("ind", "snp", "anno"):   # nur für den Aufbau gebraucht
        path(ANCIENT_DATASET, kind).unlink()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _resolve(url: str) -> str:
    """Folgt der Weiterleitung des Archivs zum eigentlichen Speicherort der Datei."""
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        opener.open(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=120).close()
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
            return e.headers["Location"]
        raise
    return url


class Records:
    """Liest einzelne Personen aus der Genotypdatei eines Datensatzes (Format TGENO: 48 Byte
    Dateikopf, danach je Person ein Datensatz mit 2 Bit je SNP). Liegt die Datei lokal vor,
    wird sie benutzt; sonst kommen die Datensätze per Teilabruf vom Server."""

    def __init__(self, dataset: str, log=print):
        self.dataset, self.log = dataset, log
        self.local = path(dataset, "geno")
        self.url: str | None = None
        self._resolving = threading.Lock()
        self.loaded, self.next_report = 0, 50 << 20   # Fortschritt über alle Abrufe hinweg
        self.size: int | None = self.local.stat().st_size if self.local.exists() else None
        header = self._read(0, HEADER_BYTES).split(b"\x00")[0].split()
        if header[0] != b"TGENO":
            raise RuntimeError(f"Unerwartetes Genotypformat: {header[0]!r}")
        self.n_people, self.n_snps = int(header[1]), int(header[2])
        self.record = math.ceil(self.n_snps / 4)
        # Layout geprüft an einer Person, die auch im 1000-Genomes-Panel ist (99,9 % gleiche
        # Genotypen): Dateigröße = Kopf + Personen x Datensatzlänge.
        expected = HEADER_BYTES + self.n_people * self.record
        if self.size != expected:
            raise RuntimeError(f"Genotypdatei hat {self.size} Byte, erwartet {expected}")

    def _read(self, start: int, length: int) -> bytes:
        if self.local.exists():
            with open(self.local, "rb") as f:
                f.seek(start)
                return f.read(length)
        for attempt in range(1, ATTEMPTS + 1):
            try:
                with self._resolving:
                    if self.url is None:
                        self.url = _resolve(BASE + DATASETS[self.dataset]["geno"])
                    url = self.url
                req = urllib.request.Request(url, headers={
                    "User-Agent": USER_AGENT, "Range": f"bytes={start}-{start + length - 1}"})
                with urllib.request.urlopen(req, timeout=180) as r:
                    # Ein Server, der den Teilabruf übergeht, würde die ganze Datei schicken.
                    if r.status != 206:
                        raise ConnectionError(f"Server liefert keinen Teilabruf (Status {r.status})")
                    body = r.read()
                    total = (r.headers.get("Content-Range") or "").rpartition("/")[2]
                if len(body) != length:
                    raise ConnectionError("Teilabruf unvollständig")
                self.size = int(total) if total.isdigit() else self.size
                return body
            except Exception as e:
                if not retryable(e) or attempt == ATTEMPTS:
                    raise
                self.url = None   # die Adresse des Speicherorts gilt nur begrenzte Zeit
                self.log(f"  Verbindung unterbrochen, neuer Versuch ({attempt + 1} von {ATTEMPTS}) …")
                time.sleep(10 * attempt)
        raise AssertionError("unerreichbar")

    def rows(self, rows: list[int]) -> np.ndarray:
        """Datensätze der genannten Personen (Zeilen in der übergebenen Reihenfolge).
        Unmittelbar aufeinanderfolgende Personen kommen in einem Abruf; vom Server laufen
        mehrere Abrufe gleichzeitig."""
        out = np.empty((len(rows), self.record), dtype=np.uint8)
        order = sorted(range(len(rows)), key=lambda k: rows[k])
        runs, i = [], 0
        while i < len(order):
            j = i
            while (j + 1 < len(order) and rows[order[j + 1]] - rows[order[j]] <= 1
                   and rows[order[j + 1]] - rows[order[i]] < MAX_RUN):
                j += 1
            runs.append((i, j))
            i = j + 1

        def load(run: tuple[int, int]) -> bytes:
            first, last = rows[order[run[0]]], rows[order[run[1]]]
            return self._read(HEADER_BYTES + first * self.record, (last - first + 1) * self.record)

        remote = not self.local.exists()
        with ThreadPoolExecutor(WORKERS if remote else 1) as pool:
            for (i, j), block in zip(runs, pool.map(load, runs)):
                first = rows[order[i]]
                for k in order[i:j + 1]:
                    out[k] = np.frombuffer(block, np.uint8, self.record, (rows[k] - first) * self.record)
                self.loaded += len(block)
                if remote and self.loaded >= self.next_report:
                    self.log(f"  {self.dataset}: {self.loaded >> 20} MB geladen")
                    self.next_report = self.loaded + (50 << 20)
        return out


def _number(text: str) -> float | None:
    try:
        return float(text)
    except ValueError:
        return None


def _order(dataset: str) -> dict[str, int]:
    """Kennung -> Zeile in der Genotypdatei."""
    with open(path(dataset, "ind"), encoding="utf-8", errors="replace") as f:
        return {line.split()[0]: i for i, line in enumerate(f) if line.strip()}


def _annotation(dataset: str):
    with open(path(dataset, "anno"), encoding="utf-8", errors="replace", newline="") as f:
        rows = csv.reader(f, delimiter="\t")
        next(rows)
        yield from rows


def select_individuals() -> list[dict]:
    """Heutige Personen aus Westeurasien mit sauberer Gruppenzuordnung, jede Person einmal."""
    order = _order("ho")
    chosen, seen = [], set()
    for r in _annotation("ho"):
        lat, lon = _number(r[COL_LAT]), _number(r[COL_LON])
        group = r[COL_GROUP].strip()
        inside = lat is not None and lon is not None and \
            LAT[0] <= lat <= LAT[1] and LON[0] <= lon <= LON[1]
        if (
            r[COL_DATE].strip() not in ("0", "0.0")
            or not (inside or group == "CEU")  # CEU: Nordwesteuropäer, in Utah beprobt
            or _SUSPECT.search(group)
            or not r[COL_ASSESSMENT].strip().upper().startswith("PASS")
            or r[COL_ID] not in order
            or r[COL_PERSON] in seen
        ):
            continue
        seen.add(r[COL_PERSON])
        chosen.append({
            "id": r[COL_ID], "row": order[r[COL_ID]], "group": group,
            "country": r[COL_COUNTRY].strip(), "lat": lat, "lon": lon,
        })
    sizes: dict[str, int] = {}
    for c in chosen:
        sizes[c["group"]] = sizes.get(c["group"], 0) + 1
    return sorted((c for c in chosen if sizes[c["group"]] >= MIN_GROUP_SIZE),
                  key=lambda c: c["row"])


def build(log=print) -> dict:
    """Zieht die heutigen Westeurasier aus dem Human-Origins-Datensatz."""
    people = select_individuals()
    records = Records("ho", log)
    np.save(aadr_dir() / "modern.npy", records.rows([p["row"] for p in people]))
    meta = {"n_snps": records.n_snps, "people": people}
    (aadr_dir() / "modern.json").write_text(json.dumps(meta), encoding="utf-8")
    log(f"  {len(people)} Personen aus {len({p['group'] for p in people})} Populationen behalten")
    return meta


def _accepted(assessment: str, modern_genome: bool) -> bool:
    """Bewertung des Datensatzes: Skelettfunde nur mit PASS. Vollständig sequenzierte heutige
    Menschen (HGDP, SGDP) führt Version 66 als PROVISIONAL_PASS; sie zählen mit."""
    assessment = assessment.strip().upper()
    return assessment.startswith("PASS") or (
        modern_genome and assessment.startswith(("PROVISIONAL_PASS", "MERGE_PASS")))


def select_groups(groups: dict[str, list[str]], dataset: str = ANCIENT_DATASET,
                  limit: int = 40) -> dict[str, list[dict]]:
    """Individuen für benannte Gruppen (Bezeichnung -> Gruppennamen des Datensatzes): je
    Person die Fassung mit den meisten SNPs, je Bezeichnung höchstens `limit` Personen (die
    mit den meisten SNPs)."""
    order = _order(dataset)
    col_snps = DATASETS[dataset]["col_snps"]
    label_of = {name: label for label, names in groups.items() for name in names}
    best: dict[tuple[str, str], dict] = {}
    for r in _annotation(dataset):
        label = label_of.get(r[COL_GROUP].strip())
        modern_genome = r[COL_DATE].strip() in ("0", "0.0") and r[COL_ID].endswith(("DG", "SG"))
        if label is None or r[COL_ID] not in order or not _accepted(r[COL_ASSESSMENT], modern_genome):
            continue
        snps = int(r[col_snps]) if r[col_snps].strip().isdigit() else 0
        key = (label, r[COL_PERSON])
        if key not in best or snps > best[key]["snps"]:
            best[key] = {"id": r[COL_ID], "row": order[r[COL_ID]], "group": r[COL_GROUP].strip(),
                         "snps": snps, "date": _number(r[COL_DATE])}
    chosen: dict[str, list[dict]] = {label: [] for label in groups}
    for (label, _), person in best.items():
        chosen[label].append(person)
    return {label: sorted(people, key=lambda p: -p["snps"])[:limit]
            for label, people in chosen.items()}


def group_frequencies(chosen: dict[str, list[dict]], records: Records,
                      snp_index: np.ndarray | None = None) -> np.ndarray:
    """Frequenz des ersten Allels je Gruppe und SNP (Gruppen x SNPs); NaN, wo kein
    Individuum der Gruppe einen Wert hat. `snp_index` beschränkt auf diese SNPs."""
    snp_index = np.arange(records.n_snps) if snp_index is None else np.asarray(snp_index)
    freq = np.full((len(chosen), len(snp_index)), np.nan, dtype=np.float32)
    for g, people in enumerate(chosen.values()):
        alleles, called = np.zeros(len(snp_index)), np.zeros(len(snp_index))
        for row in records.rows([p["row"] for p in people]):
            counts = decode(row[None, :], snp_index)[0]
            alleles += np.maximum(counts, 0)
            called += counts >= 0
        np.divide(alleles, 2 * called, out=freq[g], where=called > 0, casting="unsafe")
    return freq


# Gruppen für die tiefe Abstammung (Namen wie im Datensatz). Auswahl und Schwellen sind an
# Einzelpersonen aus rund 40 heutigen Populationen und an vorgeschichtlichen Gruppen mit
# bekannter Zusammensetzung erprobt.
ANCIENT_VERSION = 3   # erhöhen, wenn sich Gruppen, SNP-Auswahl oder Datensatz ändern
# Quellen: die drei Gruppen, aus denen sich heutige Europäer im Kern zusammensetzen.
ANCIENT_SOURCES = {
    "whg": ["Luxembourg_Loschbour_Mesolithic", "France_Mesolithic", "France_GrandEst_Mesolithic",
            "France_HautsdeFrance_Mesolithic", "Belgium_Mesolithic", "Netherlands_Mesolithic",
            "England_Mesolithic", "Germany_BadDurrenberg_Mesolithic", "Germany_Bockstein_Mesolithic",
            "Germany_Bottendorf_Mesolithic"],
    "eef": ["Turkey_N"],
    "steppe": ["Russia_Samara_EBA_Yamnaya"],
}
# Zusatzquellen, die nur hinzukommen, wenn sie einen deutlichen Beitrag leisten: Herkunft aus
# Nordasien (Finnen, Samen, viele Russen) und spätere Zuwanderung aus dem Nahen Osten
# (Südeuropa, Balkan, Kaukasus).
ANCIENT_EXTRA = {
    "siberia": ["Russia_BolshoyOleniyOstrov_MBA", "Russia_BolshoyOleniyOstrov_BA"],
    "neareast": ["Iran_GanjDareh_N"],
}
# Außengruppen: Menschen, die mit den Quellen unterschiedlich eng verwandt sind; die erste
# ist der Bezugspunkt. Bis auf den Bezugspunkt alles Skelettfunde: Heutige Außengruppen
# ziehen heutige Ziele messtechnisch an und täuschen so kleine Anteile vor. Je näher eine
# Außengruppe einer Quelle steht, desto schärfer trennt sie – daher die Vorläufer und
# Verwandten der Quellen (Epigravettien, Eisernes Tor, anatolische und levantinische
# Vorbauern, Chwalynsk).
ANCIENT_OUTGROUPS = {
    "mbuti": ["Mbuti"],
    "ustishim": ["Russia_UstIshim_IUP"],
    "kostenki": ["Russia_Kostenki_UP"],
    "sunghir": ["Russia_Sunghir_UP"],
    "yana": ["Russia_YanaRiver_UP"],
    "usr1": ["USA_AncientBeringian"],
    "botai": ["Kazakhstan_Botai_Eneolithic"],
    "ehg": ["Russia_Karelia_Mesolithic", "Russia_Karelia_Mesolithic_HG"],
    "chg": ["Georgia_KotiasKlde_Mesolithic", "Georgia_Satsurblia_LateUP"],
    "irongates": ["Serbia_IronGates_Mesolithic"],
    "epigravettian": ["Italy_Abruzzo_Epigravettian", "Italy_Sicily_Epigravettian",
                      "Italy_FriuliVeneziaGiulia_Epigravettian"],
    "khvalynsk": ["Russia_Saratov_Eneolithic_Khvalynsk", "Russia_Samara_Eneolithic_Khvalynsk"],
    "turkey_ppn": ["Turkey_PPN", "Turkey_PPNA"],
    "levant_ppn": ["Jordan_PPNB", "Jordan_PPNB_LN", "Jordan_PPNC", "Israel_PPNB_LN"],
    "iberomaurusian": ["Morocco_Iberomaurusian", "Morocco_KafTahtelGhar_Iberomaurusian"],
    "eastasia": ["China_Henan_Pingliangtaisite_LN", "China_Henan_Wadiansite_LN",
                 "China_Henan_Haojiatai_LN", "China_Henan_Wadian_LN", "China_Henan_Xiaowusite_MN",
                 "China_Shandong_Dinggong_LN", "China_Shandong_Chengziya_LN",
                 "China_Shanxi_Shengedaliang_LN"],
    "amur": ["China_AmurRiverBasin_N", "China_AmurRiverBasin_Mesolithic",
             "China_AmurRiverBasin_LatePaleolithic", "China_AmurRiverBasin_UP"],
}
# Vorgeschichtliche Gruppen, deren Zusammensetzung aus der Forschung bekannt ist (Prüfziele)
ANCIENT_CHECKS = {
    "lbk": ["Germany_HalberstadtSonntagsfeld_EN_LBK", "Germany_DerenburgMeerenstieg2_N_LBK"],
    "cordedware": ["Germany_Esperstedt_CordedWare", "Czechia_EBA_CordedWare"],
    "bellbeaker": ["Germany_IrlbachLKR_BellBeaker", "Germany_StkrStraubing_BellBeaker",
                   "Germany_OsterhofenAltenmarkt_BellBeaker"],
    "iberia_c": ["Spain_SE_Iberia_C", "Spain_SW_Iberia_C"],
}
# Vollständig sequenzierte heutige Menschen, zum Vergleich
ANCIENT_COMPARISON = {name: [name] for name in (
    "CEU", "GBR", "FIN", "IBS", "TSI", "French", "Sardinian", "Basque", "Orcadian",
    "Italian_North", "Russian")}
LIMITS = {"checks": 25, "comparison": 20}   # sonst höchstens 40 Individuen je Gruppe
# Nur Transversionen (A/C, G/T): Sie sind frei von den typischen Schäden alter DNA (C wird
# zu T, G zu A gelesen) und dabei strangeindeutig. Mit allen SNPs ändern sich die Anteile um
# ein bis zwei Prozentpunkte, die Anpassung wird aber merklich schlechter.
TRANSVERSIONS = ("AC", "CA", "GT", "TG")


def build_ancient(log=print) -> dict:
    """Allelfrequenzen der Quellen, Außengruppen, Prüf- und Vergleichsgruppen für die tiefe
    Abstammung, dazu die Liste der verwendeten SNPs (deep.snp)."""
    kinds = {"sources": ANCIENT_SOURCES, "extra": ANCIENT_EXTRA, "outgroups": ANCIENT_OUTGROUPS,
             "checks": ANCIENT_CHECKS, "comparison": ANCIENT_COMPARISON}
    chosen: dict[str, list[dict]] = {}
    for kind, groups in kinds.items():
        chosen |= select_groups(groups, limit=LIMITS.get(kind, 40))
    empty = [label for label, people in chosen.items() if not people]
    if empty:
        raise RuntimeError(f"Im Datensatz fehlen Gruppen: {', '.join(empty)}")

    keep, lines = [], []
    with open(path(ANCIENT_DATASET, "snp"), encoding="utf-8") as f:
        for i, line in enumerate(f):
            _, chrom, _, _, a1, a2 = line.split()
            if chrom.isdigit() and int(chrom) <= 22 and a1 + a2 in TRANSVERSIONS:
                keep.append(i)
                lines.append(line)
    keep = np.array(keep)
    freq = group_frequencies(chosen, Records(ANCIENT_DATASET, log), keep)
    path("deep", "snp").write_text("".join(lines), encoding="utf-8", newline="\n")
    np.save(aadr_dir() / "deep_index.npy", keep.astype(np.int32))
    np.save(aadr_dir() / "ancient.npy", freq.astype(np.float16))
    meta = {"version": ANCIENT_VERSION, "dataset": ANCIENT_DATASET, "n_snps": int(len(keep)),
            "groups": {label: [p["id"] for p in people] for label, people in chosen.items()}}
    meta |= {kind: list(groups) for kind, groups in kinds.items()}
    (aadr_dir() / "ancient.json").write_text(json.dumps(meta), encoding="utf-8")
    log(f"  {sum(len(p) for p in chosen.values())} Individuen in {len(chosen)} Gruppen, "
        f"{len(keep)} SNPs")
    return meta


# Gruppen für die historische Abstammung (Eisenzeit bis Mittelalter; Namen wie im Datensatz).
# Erprobt an vollständig sequenzierten heutigen Einzelpersonen aus rund 30 Populationen und an
# Fundgruppen, die aus dem Modell herausgenommen wurden (Einzelheiten in
# `modules/ancestry_historic.py`).
HISTORIC_VERSION = 1   # erhöhen, wenn sich Gruppen oder Auswahlregeln ändern
# Quellen. "north": Dänemark und Südschweden zur römischen Kaiserzeit – die am besten belegte
# Bevölkerung im Kerngebiet der Germanen (im übrigen Norddeutschland wurden die Toten damals
# verbrannt, von dort gibt es kein Erbgut). "central": Hallstatt- und La-Tène-Kultur zwischen
# Ostfrankreich und Böhmen. "slavic": Polen der frühen Piastenzeit.
HISTORIC_SOURCES = {
    "north": ["Denmark_IA", "Denmark_Alken_Enge_EarlyRomanBogWar", "Denmark_Asnaes_EarlyRoman",
              "Denmark_Bulbjerg_Roman", "Denmark_Landledgard_EarlyRoman", "Denmark_Lillevasby_EarlyRoman",
              "Denmark_MosedeFort_EarlyRoman", "Denmark_Regnemark_LateRoman",
              "Denmark_SOEL_964_Engbjerg_LateRoman", "Denmark_Sanddal_Roman", "Denmark_Simonsborg_EarlyRoman",
              "Denmark_Skovgarde_LateRoman", "Denmark_Lundbjerggard_Roman", "Denmark_VindingeVestIII_Roman",
              "Sweden_AlbacksbackenMaglarp_EarlyRoman", "Sweden_AlbacksbackenMaglarp_Roman"],
    "central": ["Czechia_IA_LaTene", "Czechia_Radovesice_II_IA_LaTene", "Austria_IA_LaTene",
                "Slovakia_LIA_LaTene", "France_Bucy_le_Long_IA_LaTene", "France_GrandEst_IA2",
                "France_GrandEst_Aube_IA", "France_Vix_Les_Tillies_IA_LaTene", "France_GrandEst_HautRhin_IA",
                "France_Les_Moidons_IA_Hallstatt", "France_Parancot_IA_Hallstatt",
                "Germany_Magdalenenberg_IA_Hallstatt", "Austria_Hallstatt_IA_Hallstatt",
                "Czechia_IA_Hallstatt", "Germany_EberdingenHochdorfBiegel_IA_Hallstatt"],
    "slavic": ["Poland_EarlySlav", "Poland_EarlyMedieval_Slav", "Poland_IA"],
}
# Zusatzquelle, nur bei deutlichem Beitrag: Rom zur Kaiserzeit, geprägt von Zuwanderung aus
# dem östlichen Mittelmeerraum. Mit ihr lassen sich auch Süd- und Südosteuropäer beschreiben.
HISTORIC_EXTRA = {
    "med": ["Italy_Lazio_ImperialRoman_Roman", "Italy_Lazio_LateAntiquity_ImperialRoman_Roman"],
}
# Außengruppen. Die Quellen stehen sich so nahe, dass entfernte Außengruppen sie nicht trennen
# (mit denen der tiefen Abstammung liegt der Fehler bei mehreren hundert Prozentpunkten).
# Trennscharf sind erst Gruppen, die je einer Quelle nahestehen: ihre Nachfahren und Nachbarn
# an anderen Fundorten. Sie müssen selbst nicht ungemischt sein. Der Bezugspunkt (Mbuti)
# kommt aus der Referenz der tiefen Abstammung.
HISTORIC_BASE = "mbuti"
HISTORIC_OUTGROUPS = {
    "saxons": ["Germany_Drantum_Medieval_Saxon", "Germany_Anderten_Medieval_Saxon",
               "Germany_Dunum_Medieval_Saxon", "Germany_Hiddestorf_EarlyMedieval_Saxon"],
    "frisians": ["Netherlands_Friesland_Medieval_Saxon", "Netherlands_EarlyMedieval_Saxon",
                 "Netherlands_Medieval_Saxon", "Netherlands_Hogebeintum_IA_Frisian",
                 "Netherlands_Oosterbeintum_IA_Frisian"],
    "vikings_dk": ["Denmark_Viking", "Denmark_EarlyViking", "Denmark_Bogovej_Viking",
                   "Denmark_Kaagarden_Viking", "Denmark_Trelleborg_Viking_Viking"],
    "vikings_se": ["Sweden_Viking", "Sweden_LN_Viking"],
    "norway": ["Norway_Viking", "Norway_IA", "Norway_Skongeneshelleren_IA",
               "Norway_JoaNamsosM_IA_LateGermanic", "Norway_VikKlepp_IA_LateGermanic"],
    "wielbark": ["Poland_IA_Wielbark", "Poland_Roman_Wielbark"],
    "anglosaxons": ["England_EarlyMedieval_Saxon", "England_Saxon"],
    "denmark_med": ["Denmark_Medieval"],
    "lombards": ["Hungary_Lombards", "Italy_Piedmont_North_EarlyMedieval_Lombards-1"],
    "britain_ia": ["England_MIA", "England_LIA", "England_LIA_MIA", "England_IA", "England_EIA",
                   "Scotland_LIA", "Scotland_LIA_MIA"],
    "hungary_latene": ["Hungary_IA_LaTene"],
    "belgium": ["Belgium_EarlyMedieval"],
    "iberia": ["Spain_IA", "Spain_LIA", "Spain_IA_CeltIberian"],
    "italic": ["Italy_Lazio_IA_Etruscan", "Italy_Lazio_IA_a_Etruscan", "Italy_Lazio_IA_c_Etruscan",
               "Italy_Lazio_IA_c_IA_d_Etruscan", "Italy_Tuscany_IA_a_IA_b_Etruscan",
               "Italy_Tuscany_IA_b_IA_c_Etruscan"],
    "balkan": ["Croatia_EIA", "NorthMacedonia_IA", "Bulgaria_KapitanAndreevo_EIA", "Albania_Cinamak_IA"],
    "slavs_east": ["Ukraine_EarlyMedieval", "Slovakia_CiferPac_Medieval_Avar_Slav", "Czechia_Medieval",
                   "Russia_Ivanovo_Medieval", "Russia_EarlyMedieval_Viking_OldRus",
                   "Russia_Ivanovo_EarlyMedieval"],
    "slavs_balkan": ["Croatia_EarlyMedieval", "Serbia_EarlyMedieval_Byzantine_Slav",
                     "Serbia_Medieval_Byzantine_Slav"],
    "ladoga": ["Russia_Viking"],
    "baltic": ["Latvia_LBA_FlatGraves", "Lithuania_MigrationPeriod", "Estonia_LBA_StoneCistGraves",
               "Estonia_EIA_TarandGraves"],
    "sarmatians": ["Russia_Sarmatian", "Russia_EarlySarmatian", "Russia_LateSarmatian",
                   "Kazakhstan_IA_Sarmatian"],
    "scythians": ["Ukraine_LIA_Scythian", "Ukraine_MIA_Scythian"],
}
# Weitere Fundgruppen nur zum Vergleich
HISTORIC_COMPARISON = {
    "bavarians": ["Germany_Straubing_EarlyMedieval", "Germany_Straubing_EarlyMedieval-1",
                  "Germany_AltenerdingKlettham_EarlyMedieval"],
    "alamanni": ["Germany_Niederstotzingen_EarlyMedieval"],
    "rhineland": ["Germany_AltInden_EarlyMedieval"],
    "schleswig": ["Germany_Schleswig_LateMedieval"],
}
# Je Gruppenname des Datensatzes (Fundort oder Fundgruppe) höchstens so viele Personen, damit
# große Gräberfelder die kleinen nicht verdrängen. Mehr bringt nichts: Die Genauigkeit hängt
# am Erbgut der einen untersuchten Person (gemessen mit 25, 40 und 80 je Gruppe).
HISTORIC_PER_GROUP, HISTORIC_MIN_SNPS = 30, 100_000
# Die slawischen Funde sind nur dünn sequenziert (meist unter 150.000 SNPs je Person); die
# Menge gleicht das aus, deshalb gelten für sie eine niedrigere Schwelle und eine höhere Zahl.
HISTORIC_THIN = {name: (20_000, 90) for name in HISTORIC_SOURCES["slavic"]}


def select_sites(groups: dict[str, list[str]], dataset: str = ANCIENT_DATASET) -> dict[str, list[dict]]:
    """Individuen für benannte Gruppen wie `select_groups`, aber mit Obergrenze und
    Mindestzahl an SNPs je Gruppenname des Datensatzes. Zugelassen sind auch vorläufig
    freigegebene Datensätze (PROVISIONAL_PASS): Die Funde der dänischen Kaiserzeit und viele
    der Hallstatt- und La-Tène-Kultur führt Version 66 erst so."""
    order = _order(dataset)
    col_snps = DATASETS[dataset]["col_snps"]
    label_of = {name: label for label, names in groups.items() for name in names}
    best: dict[str, dict] = {}
    for r in _annotation(dataset):
        name = r[COL_GROUP].strip()
        snps = int(r[col_snps]) if r[col_snps].strip().isdigit() else 0
        if (
            name not in label_of or r[COL_ID] not in order
            or not r[COL_ASSESSMENT].strip().upper().startswith(("PASS", "PROVISIONAL_PASS"))
            or snps < HISTORIC_THIN.get(name, (HISTORIC_MIN_SNPS, 0))[0]
        ):
            continue
        if r[COL_PERSON] not in best or snps > best[r[COL_PERSON]]["snps"]:
            best[r[COL_PERSON]] = {"id": r[COL_ID], "row": order[r[COL_ID]], "group": name, "snps": snps}
    by_name: dict[str, list[dict]] = {}
    for person in best.values():
        by_name.setdefault(person["group"], []).append(person)
    chosen: dict[str, list[dict]] = {label: [] for label in groups}
    for name, people in by_name.items():
        limit = HISTORIC_THIN.get(name, (0, HISTORIC_PER_GROUP))[1]
        chosen[label_of[name]] += sorted(people, key=lambda p: -p["snps"])[:limit]
    return chosen


def build_historic(log=print) -> dict:
    """Allelfrequenzen der Quellen, Außen- und Vergleichsgruppen für die historische
    Abstammung, an denselben SNPs wie die tiefe Abstammung (deep.snp)."""
    kinds = {"sources": HISTORIC_SOURCES, "extra": HISTORIC_EXTRA, "outgroups": HISTORIC_OUTGROUPS,
             "comparison": HISTORIC_COMPARISON}
    chosen: dict[str, list[dict]] = {}
    for groups in kinds.values():
        chosen |= select_sites(groups)
    empty = [label for label, people in chosen.items() if not people]
    if empty:
        raise RuntimeError(f"Im Datensatz fehlen Gruppen: {', '.join(empty)}")
    log(f"  historische Abstammung: {sum(len(p) for p in chosen.values())} Individuen in "
        f"{len(chosen)} Gruppen")
    keep = np.load(aadr_dir() / "deep_index.npy")
    freq = group_frequencies(chosen, Records(ANCIENT_DATASET, log), keep)
    deep_freq, deep = load_ancient()
    base = deep_freq[list(deep["groups"]).index(HISTORIC_BASE)]
    np.save(aadr_dir() / "historic.npy", np.vstack([base[None, :], freq]).astype(np.float16))
    meta = {"version": HISTORIC_VERSION, "ancient_version": ANCIENT_VERSION, "n_snps": int(len(keep)),
            "groups": {HISTORIC_BASE: deep["groups"][HISTORIC_BASE]}
            | {label: [p["id"] for p in people] for label, people in chosen.items()}}
    meta |= {kind: list(groups) for kind, groups in kinds.items()}
    meta["outgroups"] = [HISTORIC_BASE] + meta["outgroups"]
    (aadr_dir() / "historic.json").write_text(json.dumps(meta), encoding="utf-8")
    return meta


def load_historic() -> tuple[np.ndarray, dict]:
    meta = json.loads((aadr_dir() / "historic.json").read_text(encoding="utf-8"))
    return np.load(aadr_dir() / "historic.npy").astype(np.float64), meta


def load_ancient() -> tuple[np.ndarray, dict]:
    meta = json.loads((aadr_dir() / "ancient.json").read_text(encoding="utf-8"))
    return np.load(aadr_dir() / "ancient.npy").astype(np.float64), meta


def snps_available(dataset: str = "ho") -> bool:
    return path(dataset, "snp").exists()


def load_snps(con, dataset: str = "ho") -> None:
    """Liest die SNP-Liste eines Datensatzes einmal in die Datenbank (Tabelle <dataset>_snp):
    Autosomen, ohne strangsymmetrische SNPs. idx ist die Spalte in den Genotypdaten."""
    source = path(dataset, "snp")
    table = f"{dataset}_snp"
    # Größe und Änderungszeit: eine neu gebaute Liste wird auch bei gleicher Größe neu gelesen
    stamp = [source.stat().st_size, source.stat().st_mtime_ns]
    if store.get_meta(con, table) == stamp and store.has_table(con, table):
        return
    index_file = aadr_dir() / f"{dataset}_index_{os.getpid()}.tsv"
    with open(source, encoding="utf-8") as src, open(index_file, "w", newline="\n") as out:
        out.write("idx\tchrom\tpos\ta1\ta2\n")
        for idx, line in enumerate(src):
            _, chrom, _, pos, a1, a2 = line.split()
            out.write(f"{idx}\t{chrom}\t{pos}\t{a1}\t{a2}\n")
    con.execute(
        f"""CREATE OR REPLACE TABLE {table} AS
           SELECT * FROM read_csv(?, delim = '\t', header = true,
               types = {{'idx': 'BIGINT', 'chrom': 'VARCHAR', 'pos': 'BIGINT',
                        'a1': 'VARCHAR', 'a2': 'VARCHAR'}})
           WHERE regexp_full_match(chrom, '[0-9]+') AND CAST(chrom AS INTEGER) <= 22
             AND (a1 || a2) NOT IN ('AT', 'TA', 'CG', 'GC')""",
        [str(index_file)],
    )
    index_file.unlink()
    store.set_meta(con, table, stamp)


def load() -> tuple[np.ndarray, dict]:
    meta = json.loads((aadr_dir() / "modern.json").read_text(encoding="utf-8"))
    return np.load(aadr_dir() / "modern.npy", mmap_mode="r"), meta


def decode(packed: np.ndarray, snp_index: np.ndarray) -> np.ndarray:
    """Zahl der Referenzallele (erstes Allel der SNP-Liste) je Person und SNP; -1 = fehlt.
    Je Byte stehen vier SNPs, der erste in den höchsten Bits."""
    snp_index = np.asarray(snp_index)
    values = (np.asarray(packed[:, snp_index // 4]) >> (6 - 2 * (snp_index % 4))) & 3
    return np.where(values == 3, -1, values).astype(np.int8)
