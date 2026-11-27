"""Kommandozeile: dnareader analyze <datei> | serve | demo."""

import webbrowser
from pathlib import Path

import typer

from . import analysis, config, store
from .io.rawdata import SUPPORTED, ParseError

app = typer.Typer(add_completion=False, pretty_exceptions_enable=False,
                  help="Lokale Auswertung von DNA-Rohdaten (MyHeritage, 23andMe, AncestryDNA u. a.).")


def _pct(x) -> str:
    return "–" if x is None else f"{x * 100:.2f} %".replace(".", ",")


def _connect():
    """Öffnet die Datenbank; ist sie von einem anderen DNAREADER-Prozess belegt, endet der
    Befehl mit einem Hinweis statt mit einer Fehlerkaskade."""
    import time

    import duckdb

    # Direkt nacheinander gestartete Befehle: Windows gibt die Datei des vorigen Befehls
    # manchmal erst einen Augenblick nach dessen Ende frei. Deshalb kurz Geduld haben.
    for attempt in range(20):
        try:
            return store.connect()
        except duckdb.IOException as e:
            failure = e
            time.sleep(0.5)
    try:
        raise failure
    except duckdb.IOException as e:
        typer.echo(
            "Die Datenbank ist gerade belegt: Ein anderer DNAREADER-Befehl läuft noch "
            "(z. B. 'serve' oder 'build-reference'). Bitte warten, bis er fertig ist, "
            "oder ihn beenden, und dann erneut versuchen.", err=True)
        raise typer.Exit(1) from e


@app.command()
def analyze(datei: Path = typer.Argument(..., help=f"Rohdaten von {SUPPORTED} (Textdatei oder ZIP)")):
    """Liest die Rohdaten ein und zeigt eine Kurzübersicht."""
    con = _connect()
    try:
        qc = store.import_file(con, datei)
    except ParseError as e:
        typer.echo(f"Fehler: {e}", err=True)
        raise typer.Exit(1) from e
    typer.echo(f"Eingelesen: {qc['snps']:,} SNPs".replace(",", ".")
               + f" (Format: {store.get_meta(con, 'source')['format']})")
    typer.echo(f"Call-Rate: {_pct(qc['call_rate'])}   Heterozygotie: {_pct(qc['heterozygosity'])}")
    typer.echo(f"Genetisches Geschlecht (geschätzt): {qc['sex']}")
    for w in qc["warnings"]:
        typer.echo(f"Hinweis: {w}")
    result = analysis.gated(con)
    ok = sum(f["status"] == "ok" for f in result["findings"])
    typer.echo(f"Befunde: {ok} bestimmt, {len(result['findings']) - ok} nicht bestimmbar")
    typer.echo("Weiter mit: dnareader serve")


@app.command()
def serve(
    port: int = typer.Option(config.PORT, help="Port auf localhost"),
    browser: bool = typer.Option(True, help="Browser automatisch öffnen"),
):
    """Startet das Dashboard unter http://127.0.0.1:<port>."""
    import uvicorn

    from .api.app import create_app

    _connect().close()  # früh und verständlich scheitern, falls die Datenbank belegt ist
    url = f"http://{config.HOST}:{port}"
    typer.echo(f"DNAREADER läuft unter {url}  (Strg+C beendet)")
    server = uvicorn.Server(uvicorn.Config(create_app(), host=config.HOST, port=port, log_level="warning"))
    if browser:
        # Den Browser erst öffnen, wenn uvicorn den Port gebunden hat – sonst zeigt der Tab
        # oft „Verbindung abgelehnt“.
        def open_when_ready():
            import time

            deadline = time.monotonic() + 15
            while time.monotonic() < deadline and not server.should_exit:
                if server.started:
                    webbrowser.open(url)
                    return
                time.sleep(0.1)

        import threading

        threading.Thread(target=open_when_ready, daemon=True).start()
    try:
        server.run()
    except KeyboardInterrupt:
        pass
    if not server.started:
        raise typer.Exit(1)


@app.command("fetch-data")
def fetch_data(
    neu: bool = typer.Option(False, "--neu", help="Vorhandene Downloads ersetzen"),
):
    """Lädt ClinVar und den GWAS Catalog (zusammen rund 0,5 GB) und importiert sie.

    Es werden nur öffentliche Referenzdaten heruntergeladen; DNA-Daten verlassen den Rechner nicht.
    Der Server (dnareader serve) muss währenddessen beendet sein."""
    from .refdata import clinvar, gwas, pgs

    con = _connect()
    for name, module in (("ClinVar", clinvar), ("GWAS Catalog", gwas)):
        typer.echo(f"{name}: Download")
        path = module.fetch(force=neu, log=typer.echo)
        typer.echo(f"{name}: Import")
        n = module.load(con, path)
        typer.echo(f"{name}: {n:,} Einträge importiert".replace(",", "."))
    typer.echo("PGS Catalog: Download")
    pgs.fetch(force=neu, log=typer.echo)
    typer.echo("PGS Catalog: Import")
    n = pgs.load(con, log=typer.echo)
    typer.echo(f"PGS Catalog: {n:,} Gewichte importiert".replace(",", "."))


@app.command("fetch-reference")
def fetch_reference():
    """Lädt plink2 und das 1000-Genomes-Panel (Download rund 3 GB, entpackt rund 8 GB).

    Voraussetzung für Abstammung und Risikoscores. Es werden nur öffentliche Referenzdaten
    heruntergeladen; DNA-Daten verlassen den Rechner nicht."""
    from .refdata import aadr, ebc, hla, imputation, kgp, pharmcat

    kgp.fetch(log=typer.echo)
    typer.echo("Werkzeuge für die Imputation (Beagle, Java-Laufzeit, genetische Karte)")
    imputation.fetch(log=typer.echo)
    typer.echo("PharmCAT für die Pharmakogenetik")
    pharmcat.fetch(log=typer.echo)
    typer.echo("HLA-Typen der Referenzpersonen")
    hla.fetch(log=typer.echo)
    typer.echo("Referenzen für die feinere, die tiefe und die historische Abstammung (Teilabrufe, zusammen rund 1 GB)")
    aadr.fetch(log=typer.echo)
    typer.echo("Weitere heutige Bevölkerungen Europas (Estonian Biocentre, rund 60 MB)")
    ebc.fetch(log=typer.echo)
    typer.echo("Referenzpanel bereit. Weiter mit: dnareader build-reference")


@app.command("build-reference")
def build_reference(
    ohne: list[str] = typer.Option([], "--ohne", help="Panel-Person(en) als Referenz ausschließen (nur für Tests)"),
):
    """Richtet das Referenzpanel auf die eingelesene Datei aus und berechnet die Abstammung.

    Nach jedem Einlesen einer neuen Datei einmal ausführen (einige Minuten)."""
    from . import panel
    from .modules import ancestry

    con = _connect()
    if not store.has_genotypes(con):
        typer.echo("Noch keine Rohdaten eingelesen – zuerst 'dnareader analyze <datei>'.", err=True)
        raise typer.Exit(1)
    # Die Schritte sind voneinander unabhängig: Scheitert einer, laufen die übrigen weiter,
    # und das bisher Berechnete bleibt erhalten. Am Ende endet der Befehl mit Code 1, falls
    # etwas misslungen ist.
    failed = []
    result = None
    try:
        if panel.built_for(con):
            typer.echo("Panel passt bereits zur eingelesenen Datei.")
        else:
            typer.echo("Panel aufbereiten")
            meta = panel.build(con, log=typer.echo)
            typer.echo(f"  {config.thousands(meta['snps'])} gemeinsame SNPs, "
                       f"{config.thousands(meta['pruned'])} für die Abstammung")
        typer.echo("Abstammung berechnen")
        result = ancestry.compute(con, exclude_samples=ohne, log=typer.echo)
    except Exception as e:  # noqa: BLE001 - die übrigen Schritte sollen trotzdem laufen
        typer.echo(f"Fehler: {e}" if isinstance(e, RuntimeError) else f"Fehler: {type(e).__name__}: {e}",
                   err=True)
        failed.append("Abstammung")
    if result is not None:
        store.set_meta(con, "ancestry", {"source": store.get_meta(con, "source"), "result": result})
        if not result["available"]:
            typer.echo(result["reason"])
            failed.append("Abstammung")
        else:
            for s in result["superpopulations"]:
                typer.echo(f"  {s['name']}: {_pct(s['share'])} ± {_pct(s['se'])}")
            typer.echo("  Nächste Referenzpopulationen: " + ", ".join(p["name"] for p in result["nearest"]))

    from . import impute
    from .modules import prs

    try:
        if impute.done_for(con):
            typer.echo("Imputation liegt für diese Datei bereits vor.")
        else:
            typer.echo("Imputation (je nach Rechner 15 bis 60 Minuten)")
            meta = impute.run(con, exclude_samples=ohne, log=typer.echo)
            typer.echo(f"  {config.thousands(meta['imputed'])} SNPs ergänzt, davon "
                       f"{config.thousands(meta['confident'])} mit mindestens 90 % Sicherheit")
        typer.echo("Polygene Risikoscores")
        findings = prs.compute(con, log=typer.echo)
        store.set_meta(con, "prs", {"source": store.get_meta(con, "source"), "findings": findings})
    except Exception as e:  # noqa: BLE001
        typer.echo(f"  übersprungen: {type(e).__name__}: {e}", err=True)
        failed.append("Imputation/Risikoscores")

    from .modules import ancestry_fine, clinvar, pharmcat
    from .refdata import aadr
    from .refdata import pharmcat as pharmcat_ref

    if pharmcat_ref.available():
        typer.echo("Pharmakogenetik mit PharmCAT")
        try:
            calls = pharmcat.run(con, log=typer.echo)
            store.set_meta(con, "pharmcat", {"source": store.get_meta(con, "source"), "findings": calls})
        except Exception as e:  # noqa: BLE001
            typer.echo(f"  übersprungen: {type(e).__name__}: {e}", err=True)
            failed.append("PharmCAT")

    from .modules import haplo_y, hla, roh
    from .refdata import hla as hla_ref

    if hla_ref.available():
        typer.echo("HLA-Typen aus den SNPs der Region vorhersagen (einige Minuten)")
        try:
            store.set_meta(con, "hla", {"source": store.get_meta(con, "source"),
                                        "findings": hla.compute(con, exclude_samples=ohne)})
        except Exception as e:  # noqa: BLE001
            typer.echo(f"  übersprungen: {type(e).__name__}: {e}", err=True)
            failed.append("HLA")

    from .modules import bloodgroup

    typer.echo("Blutgruppe")
    try:
        store.set_meta(con, "bloodgroup", {"source": store.get_meta(con, "source"),
                                           "finding": bloodgroup.compute(con, exclude_samples=ohne)})
    except Exception as e:  # noqa: BLE001
        typer.echo(f"  übersprungen: {type(e).__name__}: {e}", err=True)
        failed.append("Blutgruppe")

    typer.echo("Elternlinien und homozygote Abschnitte")
    try:
        store.set_meta(con, "lineage", {
            "source": store.get_meta(con, "source"),
            "y": haplo_y.compute(con), "mt": haplo_y.mitochondrial(con), "roh": roh.compute(con),
        })
    except Exception as e:  # noqa: BLE001
        typer.echo(f"  übersprungen: {type(e).__name__}: {e}", err=True)
        failed.append("Elternlinien")
    if clinvar.available(con):
        typer.echo("ClinVar-Treffer gegen Allelhäufigkeiten prüfen")
        try:
            clinvar.annotate_frequencies(con, log=typer.echo)
        except Exception as e:  # noqa: BLE001
            typer.echo(f"  übersprungen: {type(e).__name__}: {e}", err=True)
            failed.append("ClinVar-Häufigkeiten")

    if aadr.available():
        typer.echo("Feinere Abstammung (Human Origins)")
        try:
            fine = ancestry_fine.compute(con, exclude_samples=ohne, log=typer.echo)
        except Exception as e:  # noqa: BLE001
            typer.echo(f"  übersprungen: {type(e).__name__}: {e}", err=True)
            failed.append("Feinere Abstammung")
            fine = None
        if fine:
            store.set_meta(con, "ancestry_fine", {"source": store.get_meta(con, "source"), "result": fine})
            typer.echo("  Nächste Populationen: " + ", ".join(
                f"{p['group']} ({p['country']})" for p in fine["nearest"][:5])
                if fine["available"] else "  " + fine["reason"])
    else:
        typer.echo("Feinere Abstammung übersprungen: Die Human-Origins-Referenz fehlt "
                   "('dnareader fetch-reference' lädt sie nach).")

    from .modules import ancestry_deep

    if aadr.ancient_available():
        typer.echo("Tiefe Abstammung (Vergleich mit Erbgut aus Skelettfunden)")
        try:
            deep = ancestry_deep.compute(con, log=typer.echo)
            store.set_meta(con, "ancestry_deep", {"source": store.get_meta(con, "source"), "result": deep})
            typer.echo("  " + (", ".join(f"{c['name']} {_pct(c['share'])}" for c in deep["components"])
                               if deep["available"] else deep["reason"]))
        except Exception as e:  # noqa: BLE001
            typer.echo(f"  übersprungen: {type(e).__name__}: {e}", err=True)
            failed.append("Tiefe Abstammung")
    else:
        typer.echo("Tiefe Abstammung übersprungen: Die Referenz mit alten Genomen fehlt oder ist "
                   "veraltet ('dnareader fetch-reference' lädt sie nach, rund 0,3 GB).")

    from .modules import ancestry_historic

    # nach der tiefen Abstammung: deren Ergebnis entscheidet mit, ob das Modell gilt
    if aadr.historic_available():
        typer.echo("Historische Abstammung (Eisenzeit bis Mittelalter)")
        try:
            historic = ancestry_historic.compute(con, log=typer.echo)
            store.set_meta(con, "ancestry_historic",
                           {"source": store.get_meta(con, "source"), "result": historic})
            typer.echo("  " + (", ".join(f"{c['name']} {_pct(c['share'])}" for c in historic["components"])
                               if historic["available"] else historic["reason"]))
        except Exception as e:  # noqa: BLE001
            typer.echo(f"  übersprungen: {type(e).__name__}: {e}", err=True)
            failed.append("Historische Abstammung")
    else:
        typer.echo("Historische Abstammung übersprungen: Die Referenz mit Funden von der Eisenzeit "
                   "bis zum Mittelalter fehlt ('dnareader fetch-reference' lädt sie nach, rund 0,5 GB).")

    if failed:
        typer.echo("Nicht alle Schritte gelungen: " + ", ".join(failed), err=True)
        raise typer.Exit(1)


@app.command()
def demo(ziel: Path = typer.Argument(Path("data/demo_myheritage.csv"))):
    """Erzeugt eine synthetische Beispieldatei im MyHeritage-Format (keine echte Person)."""
    from . import demo as demo_module

    n = demo_module.write(ziel)
    typer.echo(f"{n:,} synthetische SNPs geschrieben nach {ziel}".replace(",", "."))


if __name__ == "__main__":
    app()
