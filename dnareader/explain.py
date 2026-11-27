"""Einordnung jedes Befunds in einfachen Worten: was er bedeutet, wie verlässlich er ist,
wie viel Gewicht er hat und ob etwas zu tun ist.

Die Texte entstehen aus den Eigenschaften des Befunds (Art, Stufe, Evidenz, Messweise), damit
jede Karte dieselben vier Fragen beantwortet – auch Befunde aus Datenbanken, für die es
keinen handgeschriebenen Text gibt.
"""

from .findings import RARE_NOTE

# Was für eine Art von Aussage ist das? (je Modul, vor dem befundspezifischen Text)
CONCEPTS = {
    "traits": "Ein einzelner SNP, der ein körperliches Merkmal oder eine Stoffwechsel-Eigenheit "
              "beeinflusst.",
    "risk": "Eine häufige Variante, die die Wahrscheinlichkeit für eine Erkrankung etwas "
            "verschiebt. Solche Varianten trägt fast jeder Mensch in großer Zahl; jede einzelne "
            "wirkt nur wenig.",
    "carrier": "Eine klinisch bekannte Variante. Bei rezessiv vererbten Erkrankungen macht erst "
               "eine Variante auf beiden Genkopien krank; mit einer Kopie ist man gesunder "
               "Anlageträger und kann sie an Kinder weitergeben.",
    "sensitive": "Eine Variante mit möglicherweise großem Einfluss auf eine schwere Erkrankung.",
    "pgx": "Das Gen bestimmt mit, wie der Körper bestimmte Wirkstoffe abbaut, aktiviert oder "
           "transportiert. Die Schreibweise mit Sternchen (etwa *1/*2) benennt die beiden "
           "Genkopien; *1 steht für die übliche Form.",
    "pharmcat": "Das Gen bestimmt mit, wie der Körper bestimmte Wirkstoffe abbaut, aktiviert oder "
                "transportiert. Die Schreibweise mit Sternchen (etwa *1/*2) benennt die beiden "
                "Genkopien; *1 steht für die übliche Form. Der Metabolisierer-Typ fasst zusammen, "
                "ob Wirkstoffe schneller oder langsamer verarbeitet werden als üblich.",
    "clinvar": "ClinVar ist eine öffentliche Datenbank, in der Labore Varianten als "
               "krankheitsverursachend („pathogen“) oder harmlos einstufen. An dieser Stelle "
               "trägst du das als pathogen eingestufte Allel. Ob daraus eine Erkrankung folgt, "
               "hängt vom Erbgang ab: Bei rezessiven Erkrankungen bleibt eine einzelne Kopie "
               "folgenlos.",
    "blood": "Die Blutgruppe im AB0-System hängt davon ab, welche Zuckerketten das Gen ABO auf "
             "die roten Blutkörperchen setzt. Sie ist hier nicht direkt gemessen, sondern aus den "
             "SNPs um das Gen vorhergesagt.",
    "hla": "HLA-Gene steuern, welche Bruchstücke von Erregern und körpereigenen Stoffen das "
           "Immunsystem zu sehen bekommt. Bestimmte HLA-Typen gehen mit Autoimmunerkrankungen "
           "oder mit schweren Überempfindlichkeitsreaktionen auf einzelne Medikamente einher. "
           "Der Typ ist hier nicht direkt gemessen, sondern aus vielen SNPs der Region "
           "vorhergesagt.",
    "prs": "Ein polygener Score zählt sehr viele häufige Varianten mit jeweils winzigem Effekt "
           "zusammen. Das Perzentil sagt, wo du im Vergleich zu den Referenzpersonen liegst: "
           "Perzentil 80 heißt, 80 % von ihnen haben einen niedrigeren Score. Das beschreibt "
           "eine statistische Neigung, keine Vorhersage für den Einzelnen.",
}
EVIDENCE = {
    "A": ("gut belegt", "Der Zusammenhang ist gut belegt: Er steht in Leitlinien oder gilt als "
                        "klinisch etabliert."),
    "B": ("solide belegt", "Der Zusammenhang ist in mehreren großen Studien bestätigt."),
    "C": ("vorläufig", "Der Zusammenhang stammt aus einzelnen Studien; der Effekt ist klein oder "
                       "noch unsicher."),
    "D": ("spekulativ", "Der Zusammenhang ist spekulativ. Das Ergebnis hat eher Unterhaltungswert."),
}
WEIGHT = {
    "normal": "Unauffällig. Das heißt: An dieser Stelle gibt es keinen Hinweis. Andere Ursachen "
              "für dasselbe Merkmal oder dieselbe Erkrankung sind damit nicht ausgeschlossen.",
    "info": "Ein Hinweis ohne unmittelbare Bedeutung für die Gesundheit.",
    "erhoeht": "Eine Abweichung, die ein Risiko erhöht oder die Wirkung von Medikamenten "
               "verändert. Für sich genommen ist das keine Diagnose.",
    "hoch": "Ein Befund mit möglicherweise großer Bedeutung. Er zählt erst, wenn ein "
            "medizinisches Labor ihn bestätigt hat.",
}


# Wie belastbar ist die Datengrundlage eines Befunds? (Filter der Oberfläche)
RELIABILITY = {
    "gemessen": "Verlässlich gemessen",
    "geschaetzt": "Statistisch geschätzt",
    "bestaetigen": "Erst bestätigen lassen",
}


def _measurement(f: dict) -> tuple[str, str, str]:
    """(Kurzform, Satz, Schlüssel aus RELIABILITY) dazu, wie verlässlich die Genotypen
    hinter dem Befund sind."""
    module = f["module"]
    imputed = [g for g in f.get("genotypes", []) if g.get("imputed") is not None]
    if module == "prs":
        return ("aus Messung und Imputation",
                "Der Score beruht auf gemessenen und statistisch ergänzten Genotypen. Wie stark "
                "das Ergebnis dadurch schwanken kann, zeigt der angegebene Bereich.", "geschaetzt")
    if module in ("hla", "blood"):
        return ("aus SNPs vorhergesagt",
                "Das Ergebnis ist aus den SNPs der Region vorhergesagt, nicht im Labor bestimmt. "
                "Wie oft das Modell richtig liegt, steht in den Hinweisen.", "geschaetzt")
    if module == "pharmcat":
        if f.get("confidence") == "A":
            return ("fast vollständig gemessen",
                    "Fast alle ausgewerteten Positionen des Gens sind direkt gemessen.", "gemessen")
        return ("lückenhaft gemessen",
                "Nur ein Teil der ausgewerteten Positionen ist bekannt (siehe Datenlage). Ein "
                "seltenes Allel an einer unbekannten Stelle bliebe unentdeckt.", "geschaetzt")
    if imputed:
        share = min(g["imputed"] for g in imputed)
        return ("statistisch ergänzt",
                f"Der Genotyp ist nicht gemessen, sondern aus Nachbar-SNPs statistisch ergänzt "
                f"(Sicherheit {round(share * 100)} %).", "geschaetzt")
    if module == "clinvar" or RARE_NOTE in f.get("notes", []):
        return ("seltene Variante, Messung unsicher",
                "Seltene Varianten misst ein SNP-Chip unzuverlässig. Ein erheblicher Teil "
                "solcher Treffer stellt sich bei der Nachprüfung als Messfehler heraus.", "bestaetigen")
    return ("direkt gemessen",
            "Der Genotyp ist direkt gemessen. Häufige Varianten erfasst der Chip zuverlässig.",
            "gemessen")


def _action(f: dict) -> str:
    level, category, module = f["level"], f["category"], f["module"]
    rare = module == "clinvar" or RARE_NOTE in f.get("notes", [])
    if level == "hoch":
        return ("Vor jeder Schlussfolgerung klinisch bestätigen lassen und ärztlich oder "
                "humangenetisch besprechen.")
    if level == "erhoeht":
        if category == "pharma":
            return ("Wenn einer der genannten Wirkstoffe verordnet wird: Ärztin, Arzt oder "
                    "Apotheke auf das Ergebnis hinweisen. Nichts eigenmächtig ändern.")
        if rare:
            return ("Bei Kinderwunsch oder passenden Beschwerden klinisch bestätigen lassen; "
                    "sonst genügt es, den Befund zu kennen.")
        if module == "prs":
            return ("Kein Anlass zur Sorge, aber ein Grund mehr, die beeinflussbaren "
                    "Risikofaktoren im Blick zu behalten und Vorsorge wahrzunehmen.")
        return "Bei Gelegenheit ärztlich ansprechen; beeinflussbare Faktoren beachten."
    if level == "info" and rare:
        return "Kein Handlungsbedarf. Für die Familienplanung kann der Befund von Belang sein."
    return "Kein Handlungsbedarf."


def explain(f: dict) -> dict:
    """Einordnung eines Befunds (als dict, wie ihn die Oberfläche bekommt)."""
    if f["status"] != "ok":
        return {
            "short": "Keine Aussage möglich.",
            "meaning": CONCEPTS.get(f["module"], ""),
            "assessment": [
                "Zu diesem Befund fehlen die nötigen Daten. Das ist weder ein gutes noch ein "
                "schlechtes Zeichen – die Frage bleibt offen."
            ],
            "action": "Kein Handlungsbedarf. Wer es wissen möchte, braucht einen gezielten Test.",
        }
    evidence_short, evidence = EVIDENCE.get(f["confidence"], EVIDENCE["C"])
    measured_short, measured, reliability = _measurement(f)
    action = _action(f)
    return {
        "reliability": reliability,
        "short": f"{evidence_short.capitalize()}, {measured_short}. {action}",
        "meaning": " ".join(p for p in (CONCEPTS.get(f["module"], ""), f.get("detail", "")) if p),
        "assessment": [WEIGHT[f["level"]], evidence, measured],
        "action": action,
    }


# Erklärungen der wiederkehrenden Begriffe für die Hilfeseite
GLOSSARY = [
    ("Auffällig, Erhöht, Hinweis, Unauffällig",
     "Die farbige Stufe jeder Karte. „Auffällig“ sind Befunde mit möglicherweise großer "
     "Bedeutung, „Erhöht“ solche mit spürbarem Einfluss auf ein Risiko oder ein Medikament, "
     "„Hinweis“ ist Wissenswertes ohne unmittelbare Folge. „Unauffällig“ heißt nur: an dieser "
     "Stelle kein Hinweis."),
    ("Evidenz A bis D",
     "Wie gut der Zusammenhang zwischen Variante und Aussage belegt ist: A steht in Leitlinien "
     "oder ist klinisch etabliert, B ist mehrfach bestätigt, C stammt aus einzelnen Studien, "
     "D ist spekulativ."),
    ("Nicht bestimmbar",
     "Dem Chip fehlt ein nötiger SNP, oder die Messung ist ausgefallen. Das Tool nimmt dann "
     "nicht stillschweigend den Normalfall an."),
    ("Genotyp",
     "Die beiden Buchstaben an einer Stelle des Erbguts, je einer von Mutter und Vater. AG "
     "bedeutet: eine Kopie trägt A, die andere G."),
    ("Anlageträger",
     "Jemand mit einer krankheitsrelevanten Variante auf nur einer von zwei Genkopien. Bei "
     "rezessiven Erkrankungen bleibt das ohne Folgen für die eigene Gesundheit, kann aber für "
     "die Familienplanung wichtig sein."),
    ("Odds Ratio (Chancenverhältnis)",
     "Um welchen Faktor die Chance auf eine Erkrankung steigt. 1,3 ist ein kleiner Effekt, ab "
     "etwa 3 ein großer. Bei seltenen Erkrankungen bleibt das Risiko auch bei hoher Odds Ratio "
     "niedrig: Aus 1 von 1.000 werden bei einer Odds Ratio von 3 etwa 3 von 1.000."),
    ("Lebenszeitrisiko",
     "Die Wahrscheinlichkeit, im Lauf des Lebens zu erkranken. Die Angaben sind Durchschnitte "
     "aus großen Gruppen und berücksichtigen weder Alter noch Lebensstil."),
    ("Perzentil",
     "Die Position in einer Rangfolge von 1 bis 99. Perzentil 90 bei einem Risikoscore heißt: "
     "90 % der Vergleichspersonen haben einen niedrigeren Score."),
    ("Polygener Score",
     "Die Summe aus Tausenden bis Millionen häufiger Varianten mit jeweils winzigem Effekt. Er "
     "beschreibt eine erbliche Neigung und erklärt meist nur einen kleinen Teil des Risikos."),
    ("Imputation, „≈“ vor einem Genotyp",
     "Genotypen, die der Chip nicht misst, werden aus benachbarten SNPs und den Erbgut-Mustern "
     "von Referenzpersonen statistisch ergänzt. Bei häufigen Varianten trifft das in rund 98 % "
     "der Fälle zu, bei seltenen deutlich schlechter."),
    ("ClinVar-Sterne",
     "Wie gut die Einstufung einer Variante abgesichert ist: 0 Sterne ohne nachvollziehbare "
     "Kriterien, 1 ein einzelnes Labor, 2 mehrere Labore übereinstimmend, 3 Expertengremium, "
     "4 Leitlinie."),
    ("Metabolisierer-Typ",
     "Wie schnell ein Enzym Wirkstoffe umsetzt: langsam (Poor), intermediär, normal, schnell "
     "(Rapid) oder ultraschnell. Langsame Typen erreichen höhere Wirkstoffspiegel; bei "
     "Wirkstoffen, die erst im Körper aktiviert werden, ist es umgekehrt."),
    ("Warum seltene Treffer oft falsch sind",
     "Ein Chip misst jede Stelle mit einer kleinen Fehlerquote. Bei Varianten, die fast niemand "
     "trägt, gibt es deshalb mehr Fehlmessungen als echte Träger. Ein seltener Treffer ist ein "
     "Anlass zur Nachprüfung, kein Ergebnis."),
]
