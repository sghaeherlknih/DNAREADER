# DNAREADER

Lokales Auswertungstool für DNA-Rohdaten von MyHeritage, 23andMe, AncestryDNA,
FamilyTreeDNA und Living DNA. Die Datei wird ausschließlich auf dem eigenen Rechner
verarbeitet; der Server bindet nur an `127.0.0.1`, und die Oberfläche lädt nichts aus dem
Internet.

**Keine Diagnose.** Chip-Daten messen nur einen kleinen Teil des Genoms. Ein unauffälliges
Ergebnis schließt nichts aus, und seltene pathogene Treffer sind häufig Messfehler – vor
jeder Schlussfolgerung klinisch bestätigen lassen.

## Schnellstart

Voraussetzungen: Windows 10 oder 11 (64 Bit), [Git](https://git-scm.com), Python 3.12 oder
neuer (`winget install Python.Python.3.12`) und rund 14 GB freier Speicher. Die mitgeladenen
Werkzeuge (plink2, Java-Laufzeit) sind Windows-Programme.

```powershell
git clone <Adresse des Repositorys> DNAREADER
cd DNAREADER
.\einrichten.cmd
.\auswerten.cmd C:\Pfad\zur\Rohdatei.zip
```

- `einrichten.cmd` legt die Python-Umgebung an, installiert das Programm und lädt alle
  öffentlichen Referenzdaten (rund 5,6 GB Download, danach rund 9 GB auf der Platte, mit einer
  Auswertung rund 11 GB; je nach Leitung 30 bis 90 Minuten). Es lässt sich jederzeit erneut starten: Vorhandenes bleibt,
  Fehlendes wird nachgeholt.
- `auswerten.cmd` liest die Rohdatei ein, rechnet alle Auswertungen (20 bis 60 Minuten) und
  öffnet das Dashboard unter http://127.0.0.1:8765. Ohne Datei öffnet es nur das Dashboard
  mit der zuletzt ausgewerteten Datei.

Aktualisieren: `git pull`, dann `.\einrichten.cmd` und `.\auswerten.cmd <Rohdatei>` erneut.

## Die einzelnen Befehle

Die beiden Skripte rufen diese Befehle auf; sie lassen sich auch einzeln verwenden:

```powershell
# Einmalig: ClinVar, GWAS Catalog und PGS Catalog laden und importieren (rund 1 GB)
.\.venv\Scripts\dnareader.exe fetch-data

# Einmalig: plink2, 1000-Genomes-Panel, Beagle, PharmCAT, Abstammungsreferenzen (rund 4,5 GB)
.\.venv\Scripts\dnareader.exe fetch-reference

# Rohdatei einlesen (Textdatei, ZIP oder GZ; das Format wird erkannt)
.\.venv\Scripts\dnareader.exe analyze pfad\zur\Rohdatei.zip

# Abstammung, Imputation, Scores und alle weiteren aufwendigen Auswertungen berechnen
.\.venv\Scripts\dnareader.exe build-reference

# Dashboard starten; dort lässt sich eine Datei auch hochladen
.\.venv\Scripts\dnareader.exe serve

# Ohne eigene Daten ausprobieren: synthetische Beispieldatei erzeugen
.\.venv\Scripts\dnareader.exe demo
```

`fetch-data`, `analyze` und `build-reference` brauchen die Datenbank exklusiv – vorher
`serve` beenden. Die Ergebnisse der Scores erscheinen nur im Dashboard, nicht im Terminal.

### Unterstützte Rohdaten

| Anbieter | Format |
|---|---|
| MyHeritage, FamilyTreeDNA | CSV mit Kopfzeile `RSID,CHROMOSOME,POSITION,RESULT` |
| 23andMe, Living DNA | Tabulatoren: rsID, Chromosom, Position, Genotyp |
| AncestryDNA | Tabulatoren: rsID, Chromosom, Position, Allel 1, Allel 2 |

Alle müssen Positionen nach GRCh37 (Build 37) enthalten; das ist bei diesen Anbietern der
Standard. Nennt eine Datei eine andere Genomversion, wird sie abgewiesen. Geprüft sind die
Leser mit Referenzpersonen, die in alle drei Formate umgeschrieben wurden (identische
Genotyptabelle); eine echte Datei von 23andMe, AncestryDNA, FamilyTreeDNA oder Living DNA lag
beim Bau nicht vor. Die Auswertung selbst arbeitet mit Positionen und ist nicht an einen
bestimmten Chip gebunden.

## Datenschutz

Die eigenen Daten verlassen den Rechner nicht. Netzwerkzugriffe gibt es nur beim Laden der
öffentlichen Referenzdateien (`fetch-data`, `fetch-reference`). Jede Seite des Dashboards trägt eine Content-Security-Policy, die dem
Browser das Laden von fremden Servern verbietet; aus dem PharmCAT-Bericht werden fremde
Skripte, Bilder und Stylesheets entfernt, bevor er angezeigt wird. Die Links im SNP-Explorer
auf dbSNP, SNPedia und ClinVar öffnen beim Anklicken externe Seiten und übermitteln dabei die
nachgeschlagene rsID.

Das Repository enthält nur, was das Tool zum Laufen braucht: Programm, Oberfläche,
Wissensdateien und die beiden Skripte. Alles unter `data\` (Rohdaten, Datenbank,
Referenzdaten) ist von Git ausgeschlossen, ebenso Tabellen und Archive (`*.csv`, `*.zip`).
Eine Rohdatei, die man im Dashboard hochlädt, wird unter `data\raw\` abgelegt.

Mit `$env:DNAREADER_PROFILE = "test"` arbeiten alle Befehle in einer getrennten Datenbank
(`data\test.duckdb`, Zwischendateien unter `data\work\test`). So lassen sich Referenzpersonen
durchrechnen, ohne die eigene Auswertung anzufassen.

## Was ausgewertet wird

| Bereich | Inhalt | Quelle |
|---|---|---|
| Übersicht | Call-Rate, Heterozygotie, genetisches Geschlecht, Abgleich von Build und Strang | – |
| Gesundheit | Anlageträger-Status, häufige Risikovarianten, ClinVar-Treffer | `knowledge/carrier.yaml`, `risk_variants.yaml`, ClinVar |
| Gesundheit (Scores) | 24 polygene Scores (Erkrankungen und Messgrößen wie Körpergröße, LDL, Blutdruck) mit Perzentil, Unsicherheitsbereich und Abstammungskorrektur | PGS Catalog, Imputation gegen 1000 Genomes |
| Medikamente | Star-Allele, Metabolisierer-Typen und Leitlinien-Empfehlungen mit PharmCAT; eigene Regeln für Gene, die PharmCAT nicht aufrufen kann | PharmCAT (CPIC/PharmGKB), `knowledge/pgx.yaml` |
| Merkmale | Laktose, Koffein, Pigmentierung, Geschmack und weitere; erblicher Haarausfall bei Männern (polygener Score und der Abschnitt am Androgenrezeptor-Gen auf dem X-Chromosom) | `knowledge/traits.yaml`, PGS Catalog |
| HLA-Typen | Trägerstatus für B27, B\*57:01, A\*31:01, B\*15:02, B\*58:01 und die Zöliakie-Typen, aus den SNPs der Region vorhergesagt, mit gemessener Treffsicherheit | HLA-Typen der 1000-Genomes-Personen |
| Blutgruppe | AB0-Blutgruppe, aus den SNPs um das Gen vorhergesagt | 1000 Genomes (Deletion rs8176719 und rs8176746 als Lernbasis) |
| Abstammung | Mischungsanteile der Weltregionen mit Unsicherheit, genetische Karte (weltweit und innerhalb der Region) | 1000 Genomes Phase 3 |
| Abstammung (fein) | Herkunftsaussage, Schwerpunkt der Herkunft auf der Europakarte mit gemessener Abweichung, Herkunftsregionen in Prozent mit an Referenzpersonen gemessener Treffsicherheit, nächste Bevölkerungen | Human Origins (AADR) und Estonian Biocentre, zusammen 136 Bevölkerungen |
| Abstammung (historisch) | Anteile von Nordgermanen, Mitteleuropa der Eisenzeit (Kelten), Slawen und römischem Mittelmeerraum, mit Spanne und Vergleich mit historischen Stämmen und heutigen Bevölkerungen; siehe unten | Allen Ancient DNA Resource (Skelettfunde von der Eisenzeit bis ins Mittelalter), Verfahren qpAdm |
| Abstammung (tief) | Anteile der vorgeschichtlichen Gruppen, aus denen heutige Europäer hervorgingen, mit Spanne und Vergleich mit heutigen Bevölkerungen; siehe unten | Allen Ancient DNA Resource (Skelettfunde), Verfahren qpAdm |
| Elternlinien | Y-Haplogruppe (yhaplo), homozygote Abschnitte | ISOGG-Baum, eigene Genotypen |
| Verwandtschaft | Vergleich mit der Rohdatei einer zweiten Person (KING-robust); die zweite Datei wird nicht gespeichert | – |
| Eigene Messwerte | Freiwillige Eingabe von Laborwerten, Einordnung nach klinischen Schwellen, Gegenüberstellung mit den Genbefunden | `knowledge/measurements.yaml` |
| Gesamtbericht | Alle sichtbaren Befunde mit Einordnung auf einer druckbaren Seite | – |
| GWAS-Katalog | Alle genomweit signifikanten Assoziationen zu SNPs auf dem Chip | GWAS Catalog |
| SNP-Explorer | Beliebige rsID, Position oder Gen nachschlagen | alle Quellen |

Jede Befundkarte beantwortet dieselben Fragen: was der Befund bedeutet, wie er einzuschätzen
ist (Gewicht, Beleglage, Messweise) und ob etwas zu tun ist. Die Texte erzeugt
`dnareader/explain.py` aus den Eigenschaften des Befunds; die Seite „Begriffe“ erklärt die
wiederkehrenden Fachwörter.

Auf den Bereichsseiten trennt der Filter „Datengrundlage“ verlässlich gemessene Befunde von
statistisch geschätzten (Scores, HLA-Typen, Blutgruppe, imputierte Genotypen) und von
seltenen Treffern, die erst nach klinischer Bestätigung zählen.

Jeder Befund trägt eine Evidenzstufe (A = Leitlinie oder klinisch etabliert bis
D = spekulativ). Fehlt ein nötiger SNP auf dem Chip, lautet der Befund „nicht bestimmbar“ –
es wird nie stillschweigend der Normalfall angenommen.

### Belastende Themen

Befunde zu Alzheimer, Parkinson, erblichem Krebs, weiteren neurodegenerativen und erblichen
Herzerkrankungen bleiben verdeckt, bis das Thema im Dashboard bewusst aufgedeckt wird. Die
Schranke sitzt im Server: Vorher liefert die API diese Befunde gar nicht aus. Die Zuordnung
steht in `knowledge/sensitive.yaml`; nach Änderungen dort `fetch-data` erneut ausführen.

### So wird gerechnet

Die Abstammungsseite hat eine zweite Ansicht, die zeigt, wie die Zahlen zustande kommen: was
der Chip gemessen hat, was die Imputation ergänzt, mit wie vielen heutigen Menschen und
Skelettfunden verglichen wird, welches Verfahren welche Frage beantwortet, ein Zeitstrahl
der Vergleichsdaten von der Eiszeit bis heute und die gemessene Treffsicherheit. Die
Zählungen stammen aus den geladenen Referenzen (`dnareader/modules/ancestry_method.py`).

### Herkunft und Schwerpunkt

Innerhalb Europas spiegelt die Lage auf der genetischen Karte die Geografie. Die eigene Lage
wird deshalb als Mischung der zehn nächsten Bevölkerungen beschrieben und der Ort mit
denselben Gewichten zwischen ihren Beprobungsorten gemittelt. Das ersetzt die frühere
Aufteilung auf die fünf europäischen Populationen des 1000-Genomes-Panels, die für
Mitteleuropäer in die Irre führt (rechnerisch ein Drittel Toskaner und Iberer); sie steht
jetzt eingeklappt bei den Weltregionen.

Für Mitteleuropa fehlten im Human-Origins-Datensatz die Nachbarn: kein Deutschland,
Österreich, Dänemark, keine Niederlande und Schweiz, nur ein einziger Pole, keine Schweden,
Slowaken, Slowenen. Dazugekommen sind deshalb 184 Personen aus 19 Bevölkerungen aus dem
freien Archiv des Estonian Biocentre (`dnareader/refdata/ebc.py`). Weil deren Illumina-Chips
mit dem Affymetrix-Chip von Human Origins nur rund 35.000 Stellen teilen, rechnet die feinere
Abstammung auf diesen Stellen. Das kostet nichts: Mit je einer ganz weggelassenen Bevölkerung
gemessen, liegt die Ortsschätzung bei 317 km mittlerer Abweichung statt 341 km mit dem vollen
Human-Origins-Satz allein (vorher, ohne die SNP-Beschränkung: 412 km).

**Welche Aussage das Tool über die Herkunft macht** (`dnareader/modules/ancestry_origin.py`),
ist an Personen gemessen, deren Land einmal ganz aus dem Vergleich genommen wurde – die Lage,
in der Deutschland dauerhaft ist. Bei 317 Personen aus 18 Ländern:

- Das **Land** des Schwerpunkts traf nur in 6 % genau zu (53 % Nachbarland, 34 % ferner). Ein
  Land ist kleiner als die Unsicherheit von rund 320 km. Ein Land wird deshalb nur dann als
  Herkunft genannt, wenn eine Vergleichsbevölkerung so nah liegt wie ihre eigenen Mitglieder;
  sonst nennt das Ergebnis die Nachbarn, zwischen denen die Probe liegt.
- Der **Großraum** traf in 80 % zu.
- Der **Schwerpunkt als Ort** liegt im Median rund 320 km vom wahren Ort entfernt; die
  Abweichung, die das Dashboard nennt, stammt aus den Prüfpersonen im Umkreis von 1.000 km.

Für Deutschland gibt es keine frei verfügbaren Vergleichsdaten: Die einzigen 13 öffentlich
zugänglichen Personen, die „German“ heißen, haben keinen dokumentierten Beprobungsort und
liegen genetisch von Polen bis Frankreich auseinander; sie sind nicht verwendet. Große
deutsche Kohorten (NAKO, SOEP-G) geben Genotypen nur auf Forschungsantrag heraus.

### Historische Abstammung

Dasselbe Verfahren wie bei der tiefen Abstammung, aber mit Bevölkerungen aus den letzten
2.500 Jahren (`dnareader/modules/ancestry_historic.py`):

- drei feste Quellen: Nordgermanen (Dänemark und Südschweden, 1. bis 4. Jh.), Mitteleuropa
  der Eisenzeit (Hallstatt- und La-Tène-Kultur zwischen Ostfrankreich und Böhmen), Slawen
  (Polen, 10. bis 12. Jh.)
- eine Zusatzquelle bei deutlichem Beitrag: der römische Mittelmeerraum (Rom zur Kaiserzeit)
- 24 Außengruppen. Entfernte Außengruppen trennen so ähnliche Quellen nicht; trennscharf
  sind erst ihre Nachfahren und Nachbarn an anderen Fundorten (Sachsen, Friesen, Wikinger,
  Goten, Angelsachsen, britische Eisenzeit, Etrusker, Slawen anderer Gegenden und weitere)

Was die Zahlen leisten:

- **Einzelpersonen**: Die Spanne je Anteil reicht über ±12 bis ±15 Prozentpunkte. Das liegt
  am Erbgut der einen Person, nicht an der Datenmenge: Alle 1,1 Millionen SNPs statt der
  Transversionen oder 80 statt 25 Funde je Fundort verengen sie kaum. Verlässlich ist,
  welche Quelle überwiegt und welche kaum vorkommt.
- **„Germanisch“ ist im Erbgut unscharf.** Aus Norddeutschland gibt es vor dem Mittelalter
  kein Erbgut, weil die Toten verbrannt wurden. Die Germanen des Festlands trugen selbst
  viel vom Erbe der mitteleuropäischen Eisenzeit: Sachsen aus Niedersachsen (8. bis 10. Jh.)
  kommen auf rund 20 % Nordgermanen und 70 % Mitteleuropa, Friesen auf 60 und 40 %. Das
  Dashboard zeigt deshalb neben den eigenen Anteilen die von 15 historischen Gruppen und 19
  heutigen Bevölkerungen und nennt die ähnlichsten.

Geprüft wurde das so:

- **Referenzpersonen auf dem Chip-Layout** (Imputation ohne die Person selbst), verglichen
  mit dem Ergebnis aus ihrem vollständig sequenzierten Erbgut: Nordwesteuropäer 30/65/5
  gegen 31/67/2 (größte Abweichung 2,8 Prozentpunkte), Toskaner mit 57 gegen 55 %
  Mittelmeerraum (3,3 Punkte). Mit den wahren Genotypen an denselben SNPs ändert sich
  höchstens ein Punkt; die Imputation verfälscht also nicht.
- **Fundgruppen, aus den Quellen herausgenommen** und wie eine fremde Probe geschätzt:
  dänische Kaiserzeit 82 bis 106 % Nordgermanen, mittelalterliche Polen 80 bis 110 % Slawen.
  Für die Hallstatt- und La-Tène-Funde gelingt das nicht: Böhmen und Nordfrankreich
  unterscheiden sich fast so stark voneinander wie von den Nordgermanen; die Quelle ist ihr
  Mittel.
- **Einzelpersonen aus rund 30 heutigen Populationen** (Nordgermanen / Mitteleuropa /
  Slawen): Isländer 65/29/6, Nordwesteuropäer 45/48/8, Engländer 39/58/3, ein Pole 5/14/81,
  ein Tscheche 16/39/46; Norditaliener und Toskaner 56 bis 64 % Mittelmeerraum.
- **Bekanntes aus der Forschung**: Goten der Wielbark-Kultur 75 % Nordgermanen,
  Bajuwaren um 500 eine Mischung aus nördlicher und südlicher Herkunft, Wikinger aus
  Schweden mit deutlichem östlichem Anteil.
- **Menschen, für die Quellen fehlen** (Samen, Mari, Kaukasus, Anatolien, Iran, die meisten
  Sarden und Russen): abgewiesen; bei nordasiatischer Herkunft laut tiefer Abstammung wird
  das Modell gar nicht erst gerechnet.

### Tiefe Abstammung

Das Erbgut wird als Mischung vorgeschichtlicher Gruppen beschrieben, mit Erbgut aus
Skelettfunden als Vergleich (Verfahren qpAdm, `dnareader/modules/qpadm.py`):

- drei feste Quellen: Jäger und Sammler Westeuropas, frühe Bauern aus Anatolien,
  Steppenhirten der Jamnaja-Kultur
- zwei Zusatzquellen, die nur bei deutlichem Beitrag hinzukommen: Nordosteuropa mit
  nordasiatischer Herkunft (Finnen, Samen, viele Russen) und spätere Herkunft aus dem Nahen
  Osten (Südeuropa, Balkan, Kaukasus)
- 17 Außengruppen, bis auf den Bezugspunkt alles Skelettfunde, darunter die Vorläufer und
  Verwandten der Quellen; sie machen die Schätzung scharf
- nur Transversionen (rund 180.000 SNPs), weil sie von den typischen Schäden alter DNA
  frei sind

Geprüft wurde das so:

- **Referenzpersonen auf dem Chip-Layout** (Imputation ohne die Person selbst), verglichen
  mit dem Ergebnis aus ihrem vollständig sequenzierten Erbgut: Nordwesteuropäer höchstens
  0,6 Prozentpunkte Abweichung, Finnin 1,4 Punkte (mit nordasiatischer Zusatzquelle),
  Toskaner 1,2 Punkte (mit Zusatzquelle Naher Osten).
- **Einzelpersonen aus rund 40 heutigen Populationen**: Standardfehler bei Nordwest- und
  Mitteleuropäern rund 1,2 / 2,0 / 2,2 Prozentpunkte (Jäger / Bauern / Steppe); die
  Zusatzquellen werden bei Finnen, Russen und Samen bzw. in Südeuropa und auf dem Balkan
  gewählt, sonst nicht.
- **Vorgeschichtliche Gruppen mit bekannter Zusammensetzung**: Linearbandkeramik 97 %
  Bauern, Schnurkeramik 74 % Steppe, Glockenbecher in Süddeutschland 48 % Steppe,
  kupferzeitliche Iberer 3 % Steppe – wie in der Forschungsliteratur.
- **Menschen ohne europäische Herkunft** (Han, Yoruba, Punjabi, Palästinenser, Beduinen,
  Lateinamerikaner): abgewiesen.

Für Menschen mit Vorfahren aus Afrika, Asien oder Amerika gilt das Modell nicht. Das Tool
gibt dann keine Zahlen aus: Es prüft die Weltregionen-Analyse, die Vorzeichen der Anteile
und die Güte der Anpassung.

## Stand

Umgesetzt: Import (fünf Anbieter) und QC, kuratierte Befunde mit Einordnung in einfachen
Worten, Pharmakogenetik (PharmCAT), ClinVar mit Häufigkeitsprüfung, GWAS Catalog, Explorer,
Schranke für belastende Themen, Abstammung (1000 Genomes, Human Origins und alte Genome),
Imputation, polygene Risikoscores, HLA-Vorhersage, Blutgruppe, Verwandtschaftsvergleich,
Y-Haplogruppe, homozygote Abschnitte, eigene Messwerte, Gesamtbericht.

Bewusst nicht umgesetzt:
- **Pigmentierungsmodell HIrisPlex-S**: Die Modellkoeffizienten sind nicht frei
  nachprüfbar verfügbar; das offizielle Webtool würde ein Hochladen der Genotypen verlangen.
- **Mütterliche Linie**: Der MyHeritage-Chip enthält keine mitochondrialen SNPs.
- **Neandertaler-Anteil**: keine belastbare, frei verfügbare SNP-Liste.

Offen: Import von Sequenzierdaten (VCF, GRCh38), Phasierung über Eltern-Daten.

### Fremde Programme und Daten

`einrichten.cmd` lädt Programme und Daten Dritter von deren eigenen Servern; sie liegen
nicht im Repository. Jedes hat eigene Nutzungsbedingungen:

| Was | Wofür | Quelle |
|---|---|---|
| plink2 | Zuschnitt des Referenzpanels | cog-genomics.org |
| 1000 Genomes Phase 3 | Referenzpanel | über die plink2-Ressourcen |
| Beagle, Eclipse-Temurin-Java, genetische Karte | Imputation | University of Washington, Adoptium, Broad Institute |
| PharmCAT | Pharmakogenetik | pharmcat.org |
| yhaplo | Y-Haplogruppe | 23andMe (eigene Lizenz; vor anderer als privater Nutzung prüfen) |
| ClinVar, GWAS Catalog, PGS Catalog | Datenbanken | NCBI, EBI |
| Allen Ancient DNA Resource | Abstammungsreferenzen | Harvard Dataverse (CC0) |
| Natural Earth | Ländergrenzen der Europakarte (liegen vereinfacht in `web/europe.json`) | naturalearthdata.com (gemeinfrei) |
| Estonian Biocentre | heutige Bevölkerungen Europas (Polen, Schweden, Slowaken, Slowenen und weitere) | evolbio.ut.ee, „free data for academic research“ mit Bitte um Zitat: Kushniarevich et al. 2015 (PLoS ONE 10:e0135820), Behar et al. 2013 (Human Biology 85:859) |
