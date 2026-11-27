"""Feinere Abstammung innerhalb Westeurasiens gegen den Human-Origins-Datensatz (viele
kleine Referenzpopulationen, je meist 10 bis 30 Personen).

Bei so kleinen Gruppen sind Allelfrequenzen zu verrauscht für eine Likelihood-Schätzung.
Stattdessen wird im Raum der Hauptkomponenten gearbeitet:
  - Abstand der eigenen Probe zu den Mittelpunkten der Populationen (nächste Populationen)
  - Mischungsmodell: die eigene Position als gewichtetes Mittel von Populationsmittelpunkten
Die Unsicherheit stammt aus wiederholtem Ziehen der Referenzpersonen (Bootstrap).

Dazu kommt eine Ortsschätzung: Innerhalb Europas spiegelt die Lage im Hauptkomponentenraum
die Geografie (Novembre et al. 2008, Nature 456:98). Der Schwerpunkt der eigenen Herkunft
wird deshalb zwischen den Beprobungsorten der nächsten Bevölkerungen interpoliert.
"""

import json

import numpy as np

from .. import config, impute, store
from ..refdata import aadr, ebc
from . import ancestry

MIN_SNPS = 20_000
THIN_BP = 25_000        # höchstens ein SNP je 25 kb, gegen Kopplungsungleichgewicht
N_PCS = 12
IMPUTED_MIN_PROB = 0.99
BOOTSTRAPS = 300
MAX_COMPONENTS = 3      # höchstens so viele Populationen im Mischungsmodell
NOISE_FACTOR = 1.5      # bis zum 1,5-Fachen der üblichen Streuung gilt eine Population als passend
MIN_GAIN = 0.2          # eine weitere Population muss den Restabstand um 20 % senken
MIN_SHARE = 0.1         # und mindestens 10 % Anteil bekommen
# dieselben Stellschrauben für die Herkunftsregionen (breitere Gruppen als Populationen)
ORIGIN_COMPONENTS = 3
ORIGIN_NOISE_FACTOR = 1.0
ORIGIN_MIN_GAIN = 0.2
# Ortsschätzung. Erprobt mit je einer weggelassenen Bevölkerung (so, wie ein Deutscher dasteht,
# für den es keine eigene Referenz gibt): mittlerer Fehler rund 300 km, für Bevölkerungen mit
# Nachbarn auf allen Seiten rund 280 bis 310 km. Eine Regression mit quadratischen Gliedern
# trifft ähnlich gut, schießt bei Menschen am Rand aber weit über Europa hinaus.
LOCATION_PCS = 7            # mehr Achsen bringen nichts, weniger kosten rund 100 km
LOCATION_NEIGHBOURS = 10    # zwischen so vielen nächsten Bevölkerungen wird interpoliert
LOCATION_PER_POPULATION = 12   # Prüfpersonen je Bevölkerung
LOCATION_RADIUS_KM = 1000   # die Trefferquote stammt von Prüfpersonen aus diesem Umkreis
LOCATION_MIN_CHECKS = 25
COAST_KM = 100              # so weit vor der Küste zählt noch das nächste Land
EUROPE = ("Nord- und Westeuropa", "Mittel- und Osteuropa", "Nordosteuropa", "Südosteuropa", "Südeuropa")

COUNTRIES = {
    "Albania": "Albanien", "Algeria": "Algerien", "Armenia": "Armenien", "Azerbaijan": "Aserbaidschan",
    "Belarus": "Belarus", "Bulgaria": "Bulgarien", "Croatia": "Kroatien", "Cyprus": "Zypern",
    "Czechia": "Tschechien", "Egypt": "Ägypten", "Estonia": "Estland", "Finland": "Finnland",
    "France": "Frankreich", "Georgia": "Georgien", "Greece": "Griechenland", "Hungary": "Ungarn",
    "Iceland": "Island", "Iran": "Iran", "Iraq": "Irak", "Israel": "Israel", "Italy": "Italien",
    "Jordan": "Jordanien", "Lebanon": "Libanon", "Libya": "Libyen", "Lithuania": "Litauen",
    "Malta": "Malta", "Moldova": "Moldau", "Montenegro": "Montenegro", "Morocco": "Marokko",
    "Norway": "Norwegen", "Poland": "Polen", "Romania": "Rumänien", "Russia": "Russland",
    "Saudi Arabia": "Saudi-Arabien", "Serbia": "Serbien", "Slovakia": "Slowakei",
    "Slovenia": "Slowenien", "Spain": "Spanien", "Sweden": "Schweden", "Switzerland": "Schweiz",
    "Syria": "Syrien", "Austria": "Österreich", "Belgium": "Belgien", "Denmark": "Dänemark",
    "Germany": "Deutschland", "Ireland": "Irland", "Latvia": "Lettland",
    "Netherlands": "Niederlande", "Portugal": "Portugal",
    "Bosnia-Herzegovina": "Bosnien und Herzegowina", "Bosnia and Herzegovina": "Bosnien und Herzegowina",
    "Tunisia": "Tunesien", "Turkey": "Türkei", "Ukraine": "Ukraine",
    "United Kingdom": "Vereinigtes Königreich", "USA": "USA", "Yemen": "Jemen",
}
REGIONS = {
    "Nordeuropa": ["Norway", "Iceland", "Finland", "Estonia", "Lithuania", "Latvia", "Sweden", "Denmark"],
    "West- und Mitteleuropa": ["United Kingdom", "Ireland", "France", "USA", "Germany", "Czechia",
                               "Hungary", "Poland", "Slovakia", "Austria", "Switzerland",
                               "Netherlands", "Belgium"],
    "Osteuropa": ["Belarus", "Ukraine", "Russia", "Moldova"],
    "Südeuropa": ["Spain", "Portugal", "Italy", "Malta"],
    "Balkan und Griechenland": ["Croatia", "Serbia", "Montenegro", "North Macedonia", "Albania",
                                "Greece", "Bulgaria", "Romania", "Bosnia and Herzegovina",
                                "Bosnia-Herzegovina", "Slovenia", "Cyprus"],
    "Kaukasus und Anatolien": ["Turkey", "Georgia", "Armenia", "Azerbaijan"],
}
OTHER_REGION = "Naher Osten und Nordafrika"


# Herkunftsregionen für die Anteilsschätzung: (Region, übergeordneter Großraum). Die
# Zuordnung läuft erst über den Namen der Population, dann über das Land der Beprobung.
MIN_CLUSTER_SIZE = 15   # kleinere Gruppen liefern zu verrauschte Allelfrequenzen
MACRO = {
    "Britische Inseln": "Nord- und Westeuropa",
    "Frankreich und Nordwesteuropa": "Nord- und Westeuropa",
    "Skandinavien": "Nord- und Westeuropa",
    "Östliches Mitteleuropa": "Mittel- und Osteuropa",
    "Osteuropa": "Mittel- und Osteuropa",
    "Baltikum": "Mittel- und Osteuropa",
    "Finnland und Nordrussland": "Nordosteuropa",
    "Balkan": "Südosteuropa",
    "Griechenland, Süditalien und Inseln": "Südeuropa",
    "Nord- und Mittelitalien": "Südeuropa",
    "Sardinien": "Südeuropa",
    "Iberische Halbinsel": "Südeuropa",
    "Basken": "Südeuropa",
    "Kaukasus": "Kaukasus und Anatolien",
    "Anatolien": "Kaukasus und Anatolien",
    "Wolga, Ural und Steppe": "Wolga, Ural und Steppe",
    "Naher Osten": "Naher Osten und Nordafrika",
    "Nordafrika": "Naher Osten und Nordafrika",
}
_BY_GROUP = [
    (("English", "Scottish", "Orcadian", "GBR", "Irish", "Welsh", "Shetlandic"), "Britische Inseln"),
    (("French", "CEU"), "Frankreich und Nordwesteuropa"),
    (("Norwegian", "Icelandic", "Swedish", "Danish"), "Skandinavien"),
    (("Czech", "Hungarian", "Polish", "Slovak", "Sorb"), "Östliches Mitteleuropa"),
    (("Finnish", "FIN", "Karelian", "Veps", "Saami", "Russian_Archangelsk"), "Finnland und Nordrussland"),
    (("Estonian", "Lithuanian", "Latvian"), "Baltikum"),
    (("Belarusian", "Ukrainian", "Russian"), "Osteuropa"),
    (("Bashkir", "Tatar", "Chuvash", "Udmurt", "Mordovian", "Besermyan", "Kalmyk", "Kazakh", "Nogai"),
     "Wolga, Ural und Steppe"),
    (("Adygei", "Abazin", "Abkhasian", "Avar", "Balkar", "Chechen", "Circassian", "Darginian",
      "Ingushian", "Kabardinian", "Kaitag", "Karachai", "Kubachinian", "Kumyk", "Lak", "Lezgin",
      "Ossetian", "Tabasaran", "Azeri", "Armenian", "Georgian", "Kurd", "Ezid"), "Kaukasus"),
    (("Basque",), "Basken"),
    (("Sardinian",), "Sardinien"),
    (("Italian_North", "Italian_Central", "TSI"), "Nord- und Mittelitalien"),
    (("Greek", "Italian_South", "Sicilian", "Maltese", "Cypriot"), "Griechenland, Süditalien und Inseln"),
    (("Spanish", "IBS", "Portuguese"), "Iberische Halbinsel"),
    (("Turkish",), "Anatolien"),
]
_BY_COUNTRY = {
    "Balkan": ["Croatia", "Serbia", "Montenegro", "Bosnia-Herzegovina", "Bosnia and Herzegovina",
               "North Macedonia", "Albania", "Bulgaria", "Romania", "Moldova", "Slovenia"],
    "Nordafrika": ["Morocco", "Algeria", "Tunisia", "Libya", "Egypt"],
    "Naher Osten": ["Israel", "Jordan", "Lebanon", "Syria", "Iraq", "Iran", "Saudi Arabia", "Yemen",
                    "Palestine"],
}


def cluster_of(person: dict) -> str | None:
    """Herkunftsregion einer Referenzperson. Jüdische Gemeinschaften bleiben außen vor: Sie
    sind untereinander sehr verschieden und einzeln zu klein für verlässliche Frequenzen."""
    group = person["group"]
    if group.startswith("Jew_"):
        return None
    for names, cluster in _BY_GROUP:
        if any(group == n or group.startswith(n + "_") for n in names):
            return cluster
    return next((c for c, countries in _BY_COUNTRY.items() if person["country"] in countries), None)


def _cluster_members(people: list[dict]) -> tuple[list[str], list[np.ndarray]]:
    clusters = np.array([cluster_of(p) or "" for p in people])
    names = [c for c in MACRO if (clusters == c).sum() >= MIN_CLUSTER_SIZE]
    return names, [np.nonzero(clusters == c)[0] for c in names]


def origin_mixture(target: np.ndarray, centroids: np.ndarray, noise: float) -> np.ndarray:
    """Anteile der Herkunftsregionen für eine Position auf der genetischen Karte: sparsames
    Mischungsmodell über die Mittelpunkte der Regionen."""
    chosen, weights, _ = sparse_mixture(target, centroids, noise, noise_factor=ORIGIN_NOISE_FACTOR,
                                        max_components=ORIGIN_COMPONENTS, min_gain=ORIGIN_MIN_GAIN)
    q = np.zeros(len(centroids))
    q[chosen] = weights
    return q


def origin_estimate(coords: np.ndarray, user: np.ndarray, people: list[dict], seed: int = 1) -> dict:
    """Anteile je Herkunftsregion.

    Eine Likelihood-Schätzung über Allelfrequenzen, wie sie für die Weltregionen taugt,
    versagt innerhalb Europas: Die Regionen ähneln sich so stark, dass selbst Menschen mit
    Herkunft aus einer einzigen Region als bunte Mischung erscheinen. Stattdessen wird die
    Position im Hauptkomponentenraum als sparsame Mischung der Regions-Mittelpunkte erklärt.
    Wie gut das trifft, wird an den Referenzpersonen selbst gemessen (siehe `accuracy`)."""
    names, members = _cluster_members(people)
    centroids = np.array([coords[m].mean(axis=0) for m in members])
    noise = float(np.median([np.linalg.norm(coords[m] - coords[m].mean(axis=0), axis=1).mean()
                             for m in members]))
    q = origin_mixture(user, centroids, noise)

    rng = np.random.default_rng(seed)
    draws = np.array([
        origin_mixture(user, np.array([coords[rng.choice(m, len(m))].mean(axis=0) for m in members]), noise)
        for _ in range(BOOTSTRAPS)
    ])
    low, high = np.percentile(draws, [5, 95], axis=0)
    macros = list(dict.fromkeys(MACRO[c] for c in names))
    member_of = {m: np.array([MACRO[c] == m for c in names]) for m in macros}
    macro_draws = {m: draws[:, member_of[m]].sum(axis=1) for m in macros}
    return {
        "regions": sorted((
            {"name": c, "macro": MACRO[c], "share": float(q[i]), "low": float(low[i]),
             "high": float(high[i]), "n": int(len(members[i])),
             "populations": sorted({people[j]["group"] for j in members[i]})}
            for i, c in enumerate(names)), key=lambda r: -r["share"]),
        "macro": sorted((
            {"name": m, "share": float(q[member_of[m]].sum()),
             "low": float(np.percentile(macro_draws[m], 5)),
             "high": float(np.percentile(macro_draws[m], 95))}
            for m in macros), key=lambda r: -r["share"]),
        "accuracy": origin_accuracy(coords, names, members, noise),
    }


def origin_accuracy(coords, names, members, noise, per_region: int = 20, seed: int = 2) -> dict:
    """Prüfung an Referenzpersonen bekannter Herkunft: Jede wird aus ihrer Region
    herausgenommen und dann wie eine fremde Probe eingeordnet. Zurück kommt, welcher Anteil
    im Mittel der eigenen Region und dem eigenen Großraum zugeschrieben wird."""
    rng = np.random.default_rng(seed)
    centroids = np.array([coords[m].mean(axis=0) for m in members])
    own_region, own_macro, per = [], [], {}
    for k, m in enumerate(members):
        shares = []
        for j in rng.choice(m, min(per_region, len(m)), replace=False):
            adjusted = centroids.copy()
            adjusted[k] = (centroids[k] * len(m) - coords[j]) / (len(m) - 1)
            q = origin_mixture(coords[j], adjusted, noise)
            same_macro = np.array([MACRO[c] == MACRO[names[k]] for c in names])
            shares.append(q[k])
            own_region.append(q[k])
            own_macro.append(q[same_macro].sum())
        per[names[k]] = float(np.mean(shares))
    return {"own_region": float(np.mean(own_region)), "own_macro": float(np.mean(own_macro)),
            "by_region": per}


def distance_km(lat1, lon1, lat2, lon2):
    """Entfernung auf der Erdkugel (Haversine)."""
    rad = np.pi / 180
    h = (np.sin((lat2 - lat1) * rad / 2) ** 2
         + np.cos(lat1 * rad) * np.cos(lat2 * rad) * np.sin((lon2 - lon1) * rad / 2) ** 2)
    return 12742 * np.arcsin(np.sqrt(h))


def country_at(lat: float, lon: float) -> str | None:
    """Land an einem Ort, nach den vereinfachten Ländergrenzen der Kartenansicht. Liegt der
    Ort knapp vor der Küste, zählt das nächste Land; auf offener See gibt es keins."""
    borders = json.loads((config.WEB_DIR / "europe.json").read_text(encoding="utf-8"))
    closest, name = COAST_KM, None
    for country in borders["countries"]:
        for ring in country["rings"]:
            inside = False
            for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
                if (y1 > lat) != (y2 > lat) and lon < x1 + (lat - y1) * (x2 - x1) / (y2 - y1):
                    inside = not inside
            if inside:
                return country["name"]
            corners = np.array(ring)
            away = float(distance_km(lat, lon, corners[:, 1], corners[:, 0]).min())
            if away < closest:
                closest, name = away, country["name"]
    return name


def locate(target: np.ndarray, centroids: np.ndarray, places: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Ort (Breite, Länge) einer Position auf der genetischen Karte: Sie wird als Mischung der
    nächsten Bevölkerungen beschrieben und der Ort mit denselben Gewichten gemittelt. Gibt
    dazu die Gewichte je Bevölkerung zurück."""
    near = np.argsort(np.linalg.norm(centroids - target, axis=1))[:LOCATION_NEIGHBOURS]
    weights = np.zeros(len(centroids))
    weights[near] = simplex_mixture(target, centroids[near], iterations=300)
    return weights @ places, weights


def location_estimate(coords: np.ndarray, user: np.ndarray, people: list[dict], seed: int = 3) -> dict | None:
    """Schwerpunkt der Herkunft in Europa. None, wenn die Probe nicht zwischen europäischen
    Bevölkerungen liegt.

    Die Trefferquote wird an den Referenzpersonen gemessen: Jede Bevölkerung wird einmal
    ganz herausgenommen und ihre Personen wie fremde Proben verortet."""
    coords, user = coords[:, :LOCATION_PCS], user[:LOCATION_PCS]
    groups = np.array([p["group"] for p in people])
    everyone = sorted(set(groups))
    all_centroids = np.array([coords[groups == g].mean(axis=0) for g in everyone])

    def describe(g: str) -> tuple[bool, bool]:
        """(europäisch?, mit Ort?) – die Nordwesteuropäer aus Utah sind europäisch, haben
        aber keinen Ort in Europa."""
        person = people[int(np.nonzero(groups == g)[0][0])]
        cluster = cluster_of(person)
        inside = cluster is not None and MACRO[cluster] in EUROPE
        return inside, (inside and person["country"] != "USA"
                        and person.get("lat") is not None and person.get("lon") is not None)

    kinds = {g: describe(g) for g in everyone}
    names = [g for g in everyone if kinds[g][1]]
    nearest = [everyone[i] for i in np.argsort(np.linalg.norm(all_centroids - user, axis=1))[:3]]
    if len(names) <= LOCATION_NEIGHBOURS or not all(kinds[g][0] for g in nearest):
        return None
    members = [np.nonzero(groups == g)[0] for g in names]
    country_of = {people[m[0]]["group"]: people[m[0]]["country"] for m in members}
    centroids = np.array([coords[m].mean(axis=0) for m in members])
    places = np.array([[np.mean([people[i]["lat"] for i in m]), np.mean([people[i]["lon"] for i in m])]
                       for m in members])
    (lat, lon), weights = locate(user, centroids, places)

    rng = np.random.default_rng(seed)
    checks = []   # (wahre Breite, wahre Länge, Fehler in km)
    for k, m in enumerate(members):
        rest = np.arange(len(names)) != k
        for i in rng.choice(m, min(LOCATION_PER_POPULATION, len(m)), replace=False):
            guess, _ = locate(coords[i], centroids[rest], places[rest])
            truth = (people[i]["lat"], people[i]["lon"])
            checks.append((*truth, float(distance_km(*truth, *guess))))
    checks = np.array(checks)
    local = checks[distance_km(checks[:, 0], checks[:, 1], lat, lon) <= LOCATION_RADIUS_KM, 2]
    error = float(np.median(local if len(local) >= LOCATION_MIN_CHECKS else checks[:, 2]))
    return {
        "lat": float(lat), "lon": float(lon), "country": country_at(float(lat), float(lon)),
        "error_km": error, "checked": int(len(local) if len(local) >= LOCATION_MIN_CHECKS else len(checks)),
        "populations": [{"group": g, "lat": round(float(la), 2), "lon": round(float(lo), 2)}
                        for g, (la, lo) in zip(names, places)],
        # zwischen diesen Bevölkerungen wurde der Ort gemittelt (Gewichte der Mischung)
        "neighbours": [
            {"group": names[k], "country": COUNTRIES.get(country_of[names[k]], country_of[names[k]]),
             "share": round(float(weights[k]), 3), "lat": round(float(places[k][0]), 2),
             "lon": round(float(places[k][1]), 2)}
            for k in np.argsort(weights)[::-1] if weights[k] >= 0.05],
    }


def region_of(country: str) -> str:
    return next((name for name, members in REGIONS.items() if country in members), OTHER_REGION)


def user_genotypes(con, dataset: str = "ho") -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """Eigene Zahl des ersten Allels je SNP des Datensatzes: gemessene SNPs, ergänzt um
    sicher imputierte. Gibt (SNP-Index, Zahl, Position als chrom*1e9+pos, Anzahl imputiert).
    `dataset` wählt die SNP-Liste: "ho" (Human Origins) oder "deep" (tiefe Abstammung)."""
    aadr.load_snps(con, dataset)
    snps = f"{dataset}_snp"
    use_imputed = store.has_table(con, "imputed") and impute.done_for(con)
    imputed_sql = f"""
        UNION ALL
        SELECT s.idx, CASE WHEN s.a1 = i.alt THEN i.call ELSE 2 - i.call END AS n,
               CAST(s.chrom AS BIGINT) * 1000000000 + s.pos AS place, true AS imputed
        FROM {snps} s JOIN imputed i ON i.chrom = s.chrom AND i.pos = s.pos
        WHERE i.imputed AND i.prob >= {IMPUTED_MIN_PROB}
          AND ((s.a1 = i.alt AND s.a2 = i.ref) OR (s.a1 = i.ref AND s.a2 = i.alt))
    """ if use_imputed else ""
    result = con.execute(
        f"""
        SELECT idx, first(n ORDER BY imputed) AS n, any_value(place) AS place,
               bool_and(imputed) AS imputed
        FROM (
            SELECT s.idx, length(g.genotype) - length(replace(g.genotype, s.a1, '')) AS n,
                   CAST(s.chrom AS BIGINT) * 1000000000 + s.pos AS place, false AS imputed
            FROM {snps} s JOIN genotypes g ON g.chrom = s.chrom AND g.pos = s.pos
            WHERE regexp_full_match(g.genotype, '[ACGT]{{2}}')
              AND length(replace(replace(g.genotype, s.a1, ''), s.a2, '')) = 0
            {imputed_sql}
        ) GROUP BY idx ORDER BY place
        """
    ).fetchnumpy()
    return (result["idx"].astype(np.int64), result["n"].astype(np.int8),
            result["place"].astype(np.int64), int(result["imputed"].sum()))


def simplex_mixture(target: np.ndarray, centroids: np.ndarray, iterations: int = 3000) -> np.ndarray:
    """Gewichte q >= 0 mit Summe 1, die |target - q @ centroids| minimieren
    (projizierter Gradientenabstieg mit Projektion auf den Simplex)."""
    k = centroids.shape[0]
    gram = centroids @ centroids.T
    linear = centroids @ target
    step = 1.0 / max(np.linalg.eigvalsh(gram)[-1], 1e-12)
    q = np.full(k, 1.0 / k)
    for _ in range(iterations):
        v = q - step * (gram @ q - linear)
        # Projektion auf den Simplex (Duchi et al. 2008)
        u = np.sort(v)[::-1]
        css = np.cumsum(u) - 1.0
        rho = np.nonzero(u - css / np.arange(1, k + 1) > 0)[0][-1]
        q_new = np.maximum(v - css[rho] / (rho + 1.0), 0.0)
        if np.abs(q_new - q).max() < 1e-10:
            return q_new
        q = q_new
    return q


def sparse_mixture(target: np.ndarray, centroids: np.ndarray, noise: float,
                   noise_factor: float = NOISE_FACTOR, max_components: int = MAX_COMPONENTS,
                   min_gain: float = MIN_GAIN) -> tuple[list[int], np.ndarray, float]:
    """Sparsames Mischungsmodell: beginnt mit der nächsten Population und nimmt eine weitere
    nur hinzu, wenn die Position damit deutlich besser getroffen wird.

    Ohne diese Sparsamkeit "erklärt" ein freies Modell auch das individuelle Rauschen einer
    einzelnen Person durch Scheinanteile ferner Populationen. `noise` ist die typische
    Entfernung einer Referenzperson vom Mittelpunkt ihrer eigenen Population: Liegt die
    Probe schon so nah an einer Population, gilt sie als erklärt."""
    distances = np.linalg.norm(centroids - target, axis=1)
    chosen = [int(distances.argmin())]
    weights, fit = np.array([1.0]), float(distances.min())
    while len(chosen) < max_components and fit > noise_factor * noise:
        best = None
        for k in range(len(centroids)):
            if k in chosen:
                continue
            q = simplex_mixture(target, centroids[chosen + [k]], iterations=400)
            candidate = float(np.linalg.norm(target - q @ centroids[chosen + [k]]))
            if best is None or candidate < best[2]:
                best = (k, q, candidate)
        if best is None or best[2] > fit * (1.0 - min_gain) or best[1].min() < MIN_SHARE:
            break
        chosen.append(best[0])
        weights, fit = best[1], best[2]
    return chosen, weights, fit


def analyse(coords: np.ndarray, user: np.ndarray, groups: np.ndarray, seed: int = 1) -> dict:
    """Nächste Populationen und Mischungsmodell im Hauptkomponentenraum."""
    names = sorted(set(groups))
    members = [np.nonzero(groups == g)[0] for g in names]
    centroids = np.array([coords[m].mean(axis=0) for m in members])
    distances = np.linalg.norm(centroids - user, axis=1)
    # typische Streuung der Referenzpersonen um den Mittelpunkt ihrer eigenen Population
    spread = float(np.median([
        np.linalg.norm(coords[m] - coords[m].mean(axis=0), axis=1).mean() for m in members
    ]))
    chosen, weights, fit = sparse_mixture(user, centroids, spread)

    # Unsicherheit der Anteile: Referenzpersonen der gewählten Populationen neu ziehen
    rng = np.random.default_rng(seed)
    draws = np.empty((BOOTSTRAPS, len(chosen)))
    for b in range(BOOTSTRAPS):
        resampled = np.array([coords[rng.choice(members[k], len(members[k]))].mean(axis=0)
                              for k in chosen])
        draws[b] = simplex_mixture(user, resampled, iterations=400) if len(chosen) > 1 else 1.0
    low, high = np.percentile(draws, [5, 95], axis=0)
    mixture, lows, highs = (np.zeros(len(names)) for _ in range(3))
    mixture[chosen], lows[chosen], highs[chosen] = weights, low, high
    return {
        "names": names, "distances": distances, "mixture": mixture, "low": lows, "high": highs,
        "fit": fit, "spread": spread,
    }


def embed(con, exclude_samples=(), log=print) -> dict:
    """Gemeinsame Hauptkomponentenanalyse der eigenen Probe mit den Referenzpersonen.
    Gibt entweder {'reason': ...} zurück oder Koordinaten, Personenliste und Kennzahlen."""
    if not aadr.available():
        return {"reason": "Die Human-Origins-Referenz ist nicht geladen."}
    # Die zusätzlichen Bevölkerungen stammen von Illumina-Chips; gerechnet wird dann nur auf
    # den Stellen, die beide Chips haben (siehe refdata/ebc.py).
    extra = ebc.load() if ebc.available() else None
    all_idx, all_own, place, n_imputed = user_genotypes(con)

    def thin(chosen):
        """Je ein SNP pro Fenster; die SNPs sind nach Position sortiert."""
        at = place[chosen]
        keep = np.concatenate([[True], np.diff(at // THIN_BP) != 0]) if len(at) else np.array([], bool)
        return all_idx[chosen][keep], all_own[chosen][keep]

    idx, own = np.array([], np.int64), np.array([], np.int8)
    if extra is not None:
        idx, own = thin(np.isin(all_idx, extra[1]["ho_index"]))
        if len(idx) < MIN_SNPS:
            # Ohne Imputation hat ein Chip zu wenige der Stellen, die beide Chips teilen.
            # Dann lieber alle Human-Origins-Stellen und die zusätzlichen Gruppen weglassen.
            extra = None
    if extra is None:
        idx, own = thin(np.ones(len(all_idx), bool))
    if len(idx) < MIN_SNPS:
        return {"reason": f"Nur {len(idx)} gemeinsame SNPs mit der Human-Origins-Referenz."}

    packed, meta = aadr.load()
    excluded = {s.split(".")[0] for s in exclude_samples}
    people = [p for p in meta["people"] if p["id"].split(".")[0] not in excluded]
    rows = np.array([i for i, p in enumerate(meta["people"]) if p["id"].split(".")[0] not in excluded])
    genotypes = aadr.decode(packed[rows], idx).T  # SNPs x Personen
    if extra is not None:
        column = {snp: i for i, snp in enumerate(extra[1]["ho_index"])}
        genotypes = np.hstack([genotypes, extra[0][:, [column[s] for s in idx]].T])
        people = people + extra[1]["people"]
    # SNPs mit vielen Lücken oder ohne Variation in der Referenz verwerfen
    missing = (genotypes < 0).mean(axis=1)
    filled = np.where(genotypes < 0, 0, genotypes)
    mean = filled.sum(axis=1) / np.maximum((genotypes >= 0).sum(axis=1), 1)
    good = (missing < 0.05) & (mean > 0.04) & (mean < 1.96)
    genotypes, own, mean = genotypes[good], own[good], mean[good]
    gaps = genotypes < 0
    genotypes[gaps] = np.rint(np.broadcast_to(mean[:, None], genotypes.shape)[gaps]).astype(np.int8)
    log(f"  {config.thousands(len(own))} SNPs, {config.thousands(len(people))} Referenzpersonen")
    coords, explained = ancestry._pca(genotypes, own, n_pcs=N_PCS)
    return {"ref": coords[:-1], "user": coords[-1], "explained": explained, "people": people,
            "snps": int(len(own)), "snps_imputed": n_imputed}


def compute(con, exclude_samples=(), log=print) -> dict:
    embedded = embed(con, exclude_samples, log)
    if "reason" in embedded:
        return {"available": False, "reason": embedded["reason"]}
    ref, user, explained, people = (embedded[k] for k in ("ref", "user", "explained", "people"))
    n_imputed = embedded["snps_imputed"]
    origin = origin_estimate(ref, user, people)
    groups = np.array([p["group"] for p in people])
    result = analyse(ref, user, groups)
    country = {p["group"]: p["country"] for p in people}
    size = {g: int((groups == g).sum()) for g in result["names"]}

    def describe(i: int) -> dict:
        g = result["names"][i]
        return {"group": g, "country": COUNTRIES.get(country[g], country[g]),
                "region": region_of(country[g]), "n": size[g]}

    order = np.argsort(result["distances"])
    regions = sorted({region_of(p["country"]) for p in people})
    region_share = {r: 0.0 for r in regions}
    for i, share in enumerate(result["mixture"]):
        region_share[region_of(country[result["names"][i]])] += float(share)
    return {
        "available": True,
        "snps": embedded["snps"],
        "snps_imputed": n_imputed,
        "reference_samples": len(people),
        "populations": len(result["names"]),
        "origin": origin,
        "location": location_estimate(ref, user, people),
        "nearest": [describe(i) | {"distance": float(result["distances"][i])} for i in order[:10]],
        "mixture": [
            describe(i) | {"share": float(result["mixture"][i]), "low": float(result["low"][i]),
                           "high": float(result["high"][i])}
            for i in np.argsort(result["mixture"])[::-1] if result["mixture"][i] >= 0.02
        ],
        "regions": [{"name": r, "share": s} for r, s in
                    sorted(region_share.items(), key=lambda t: -t[1]) if s >= 0.005],
        "fit": result["fit"],
        "spread": result["spread"],
        "pca": {
            "explained": [float(x) for x in explained[:4]],
            "user": [round(float(x), 4) for x in user[:4]],
            "populations": [{"id": r, "name": r, "superpop": r} for r in regions],
            "samples": [
                [round(float(x), 4) for x in row[:4]] + [regions.index(region_of(p["country"]))]
                for row, p in zip(ref, people)
            ],
        },
    }
