"""Lokale Web-API. Bindet nur an 127.0.0.1 und macht selbst keine externen Aufrufe."""

import re
import tempfile
import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from .. import analysis, config, explain, panel, report, store
from ..findings import CONFIDENCE
from ..io import rawdata
from ..io.rawdata import ParseError
from ..modules import (ancestry, ancestry_method, ancestry_origin, clinvar, explorer, gwas, kinship,
                       measurements, pharmcat, rules)
from ..refdata import kgp


# Der Browser darf für diese Seiten nichts von fremden Servern laden und nichts dorthin
# senden – auch dann nicht, wenn eine Seite versehentlich einen solchen Verweis enthielte.
APP_CSP = ("default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
           "connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
REPORT_CSP = ("default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
              "img-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'")


LOCAL_HOSTS = {"127.0.0.1", "localhost"}


def _host_name(value: str) -> str:
    """Rechnername ohne Port aus einem Host- oder Origin-Wert."""
    value = value.split("://", 1)[-1].split("/", 1)[0]
    return value.rsplit(":", 1)[0] if value.count(":") == 1 else value


def create_app(db_path: Path | None = None) -> FastAPI:
    app = FastAPI(title="DNAREADER", docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        """Nur Anfragen an diesen Rechner unter seinem eigenen Namen. Schützt davor, dass eine
        fremde Webseite im selben Browser den Server über einen umgeleiteten Namen (DNS-
        Rebinding) ausliest oder ihm Anfragen unterschiebt."""
        host = _host_name(request.headers.get("host", ""))
        origin = request.headers.get("origin")
        if host not in LOCAL_HOSTS:
            return PlainTextResponse("Nur unter 127.0.0.1 erreichbar.", status_code=403)
        if request.method not in ("GET", "HEAD") and origin is not None and (
                origin == "null" or _host_name(origin) not in LOCAL_HOSTS):
            return PlainTextResponse("Anfrage von einer fremden Seite abgelehnt.", status_code=403)
        response = await call_next(request)
        response.headers.setdefault("Content-Security-Policy", APP_CSP)
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        return response
    con = store.connect(db_path)
    lock = threading.Lock()  # eine DuckDB-Verbindung, Zugriffe nacheinander
    topic_ids = {t["id"] for t in analysis.topics()}
    # Ergebnisse je eingelesener Datei; Referenzdaten ändern sich nur bei beendetem Server.
    cache: dict = {}

    def cached(key, compute):
        if key not in cache:
            cache[key] = compute()
        return cache[key]

    def require_data():
        if not store.has_genotypes(con):
            raise HTTPException(409, "Noch keine Rohdaten eingelesen")

    @app.get("/api/status")
    def status():
        with lock:
            loaded = store.has_genotypes(con)
            return {
                "loaded": loaded,
                "source": store.get_meta(con, "source") if loaded else None,
                "qc": store.get_meta(con, "qc") if loaded else None,
                "reference_check": cached("refcheck", lambda: clinvar.reference_check(con)),
                "refdata": analysis.refdata_status(con),
                "derived": analysis.derived_status(con) if loaded else [],
                "confidence": CONFIDENCE,
                "glossary": [{"term": term, "text": text} for term, text in explain.GLOSSARY],
                "pgx_disclaimer": rules.load_yaml("pgx.yaml")["disclaimer"],
            }

    @app.post("/api/import")
    async def import_file(request: Request, filename: str = "upload.csv"):
        body = await request.body()
        if not body:
            raise HTTPException(400, "Leere Datei")
        safe = re.sub(r"[^A-Za-z0-9._-]", "_", Path(filename).name).strip(".") or "upload.csv"
        raw_dir = config.data_dir() / "raw"
        raw_dir.mkdir(exist_ok=True)
        # Erst nach gelungenem Einlesen unter raw\ ablegen: Ein misslungener Versuch mit
        # gleichem Namen soll die Datei der vorigen Person nicht überschreiben.
        with tempfile.TemporaryDirectory(dir=rawdata.temp_dir()) as tmp:
            upload = Path(tmp) / safe
            upload.write_bytes(body)
            with lock:
                if ancestry_job["running"]:
                    raise HTTPException(409, "Die Abstammung wird gerade berechnet – bitte warten.")
                try:
                    qc = store.import_file(con, upload, display_name=Path(filename).name)
                except ParseError as e:
                    raise HTTPException(400, str(e)) from e
                finally:
                    cache.clear()
                upload.replace(raw_dir / safe)
        return {"ok": True, "qc": qc}

    @app.get("/api/findings")
    def findings():
        with lock:
            require_data()
            return analysis.gated(con, cached("findings", lambda: analysis.run_all(con)))

    @app.post("/api/reveal/{topic}")
    def reveal(topic: str):
        if topic not in topic_ids:
            raise HTTPException(404, "Unbekanntes Thema")
        with lock:
            store.reveal(con, topic)
        return {"ok": True}

    @app.post("/api/hide/{topic}")
    def hide(topic: str):
        if topic not in topic_ids:
            raise HTTPException(404, "Unbekanntes Thema")
        with lock:
            store.hide(con, topic)
        return {"ok": True}

    @app.get("/api/search")
    def search(q: str, limit: int = 50):
        with lock:
            return explorer.search(con, q, max(1, min(limit, 500)))

    @app.get("/api/snp/{rsid}")
    def snp(rsid: str):
        with lock:
            require_data()
            return explorer.snp(con, rsid, store.revealed_topics(con))

    @app.get("/api/gwas")
    def gwas_query(q: str = "", carried: bool = True, kind: str = "or",
                   sort: str = "effekt", limit: int = 100, offset: int = 0):
        with lock:
            require_data()
            return gwas.query(
                con, store.revealed_topics(con), q=q, carried_only=carried, kind=kind,
                sort=sort, limit=max(1, min(limit, 500)), offset=max(0, offset),
            )

    ancestry_job = {"running": False, "error": None}

    def ancestry_worker():
        # eigener Cursor: die Berechnung dauert Minuten und soll die Seite nicht blockieren
        cur = con.cursor()
        try:
            # Das Ergebnis gehört zu der Datei, die beim Start eingelesen war.
            source = store.get_meta(cur, "source")
            if not panel.built_for(cur):
                panel.build(cur, log=lambda *_: None)
            result = ancestry.compute(cur, log=lambda *_: None)
            with lock:
                if store.get_meta(cur, "source") == source:
                    store.set_meta(cur, "ancestry", {"source": source, "result": result})
        except Exception as e:  # der Fehler wird der Oberfläche gemeldet
            ancestry_job["error"] = str(e)
        finally:
            cur.close()
            ancestry_job["running"] = False

    @app.get("/api/ancestry")
    def ancestry_status():
        with lock:
            require_data()
            source = store.get_meta(con, "source")
            stored = store.get_meta(con, "ancestry")
            fine = store.get_meta(con, "ancestry_fine")
            deep = store.get_meta(con, "ancestry_deep")
            historic = store.get_meta(con, "ancestry_historic")
            method = ancestry_method.facts(con)
            fine_result = fine["result"] if fine and fine["source"] == source else None
            historic_result = historic["result"] if historic and historic["source"] == source else None
            lineage = store.get_meta(con, "lineage")
        return {
            "deep": deep["result"] if deep and deep["source"] == source else None,
            "historic": historic_result,
            "method": method,
            "origin": ancestry_origin.summary(fine_result, historic_result),
            "lineage": lineage if lineage and lineage["source"] == source else None,
            "panel_available": kgp.available(),
            "running": ancestry_job["running"],
            "error": ancestry_job["error"],
            "result": stored["result"] if stored and stored["source"] == source else None,
            "fine": fine_result,
        }

    @app.post("/api/ancestry/compute")
    def ancestry_compute():
        with lock:
            require_data()
        if not kgp.available():
            raise HTTPException(409, "Referenzpanel fehlt – zuerst 'dnareader fetch-reference' ausführen")
        if not ancestry_job["running"]:
            ancestry_job.update(running=True, error=None)
            threading.Thread(target=ancestry_worker, daemon=True).start()
        return {"ok": True}

    @app.post("/api/kinship")
    async def kinship_compare(request: Request):
        body = await request.body()
        if not body:
            raise HTTPException(400, "Leere Datei")
        # Die Datei der zweiten Person wird nur für den Vergleich abgelegt und sofort gelöscht.
        with tempfile.TemporaryDirectory(dir=rawdata.temp_dir()) as tmp:
            other = Path(tmp) / "andere.csv"
            other.write_bytes(body)
            with lock:
                require_data()
                try:
                    return kinship.compare(con, other)
                except ParseError as e:
                    raise HTTPException(400, str(e)) from e

    @app.get("/api/measurements")
    def measurements_get():
        with lock:
            require_data()
            visible = analysis.gated(con, cached("findings", lambda: analysis.run_all(con)))["findings"]
            return {"measurements": measurements.overview(con, visible)}

    @app.post("/api/measurements")
    async def measurements_post(request: Request):
        updates = await request.json()
        with lock:
            require_data()
            try:
                measurements.save(con, updates)
            except (ValueError, TypeError) as e:
                raise HTTPException(400, str(e)) from e
        return {"ok": True}

    @app.get("/api/report")
    def full_report():
        with lock:
            require_data()
            html = report.build(con)
        return HTMLResponse(html, headers={
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'"})

    @app.get("/api/pharmcat/report")
    def pharmcat_report():
        with lock:
            require_data()
            stored = store.get_meta(con, "pharmcat")
            current = stored and stored["source"] == store.get_meta(con, "source")
        if not current or not pharmcat.report_html().exists():
            raise HTTPException(404, "Für diese Datei liegt kein PharmCAT-Bericht vor")
        # Der Bericht enthält eigene eingebettete Skripte, darf aber nichts von außen laden.
        return HTMLResponse(pharmcat.offline_report(), headers={"Content-Security-Policy": REPORT_CSP})

    @app.get("/")
    def index():
        return FileResponse(config.WEB_DIR / "index.html")

    app.mount("/", StaticFiles(directory=config.WEB_DIR), name="web")
    return app
