"""Öffentliche Referenzdatenbanken: einmaliger Download und Import nach DuckDB.

Hier fließen nur Daten vom Server zum Rechner; DNA-Daten werden nie gesendet.
"""

import http.client
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from .. import config
from ..modules.rules import load_yaml

USER_AGENT = "dnareader/0.1 (lokales Auswertungstool)"


def ref_dir() -> Path:
    d = config.data_dir() / "ref"
    d.mkdir(parents=True, exist_ok=True)
    return d


# Fehler, nach denen ein neuer Versuch lohnt: Verbindungsabbrüche auch mitten in der
# Übertragung (http.client.IncompleteRead, SSL-Fehler und andere OSError).
RETRYABLE = (urllib.error.URLError, http.client.HTTPException, OSError)


def retryable(error: Exception) -> bool:
    if isinstance(error, urllib.error.HTTPError):
        return error.code in (408, 429) or error.code >= 500
    return isinstance(error, RETRYABLE)


def download(url: str, target: Path, force: bool = False, log=print, attempts: int = 6) -> Path:
    """Lädt url nach target; bei Verbindungsabbrüchen wird der Download fortgesetzt."""
    if target.exists() and not force:
        log(f"  vorhanden: {target.name}")
        return target
    if force:   # ein neuer Download beginnt von vorn, nicht mit dem Rest eines alten
        for leftover in (_part(target), _validator(target)):
            leftover.unlink(missing_ok=True)
    for attempt in range(1, attempts + 1):
        try:
            return _download(url, target, log)
        except Exception as e:
            if not retryable(e) or attempt == attempts:
                raise
            log(f"  Verbindung unterbrochen, neuer Versuch ({attempt + 1} von {attempts}) …")
            # Manche Server drosseln nach vielen Abrufen; deshalb mit wachsender Pause.
            time.sleep(20 * attempt)
    raise AssertionError("unerreichbar")


def _part(target: Path) -> Path:
    return target.with_name(target.name + ".part")


def _validator(target: Path) -> Path:
    """Merkt sich ETag oder Datum der Datei, deren Anfang in der .part-Datei liegt."""
    return target.with_name(target.name + ".part.id")


def _download(url: str, target: Path, log) -> Path:
    """Ein Versuch; schreibt in eine .part-Datei, damit Abbrüche nichts Halbes hinterlassen.
    Fortgesetzt wird nur, wenn sich die Datei auf dem Server seitdem nicht geändert hat
    (If-Range); sonst beginnt der Download von vorn."""
    part, validator = _part(target), _validator(target)
    have = part.stat().st_size if part.exists() else 0
    known = validator.read_text(encoding="utf-8") if validator.exists() else ""
    headers = {"User-Agent": USER_AGENT}
    if have and known:
        headers |= {"Range": f"bytes={have}-", "If-Range": known}
    else:
        have = 0
    req = urllib.request.Request(url, headers=headers)
    try:
        r = urllib.request.urlopen(req, timeout=120)
    except urllib.error.HTTPError as e:
        if e.code != 416:
            raise
        # 416: Die Anfrage beginnt hinter dem Ende der Datei. Ob der Rest wirklich vollständig
        # ist, lässt sich so nicht sicher sagen – also von vorn.
        part.unlink(missing_ok=True)
        validator.unlink(missing_ok=True)
        raise ConnectionError("Teildownload passt nicht zur Datei auf dem Server") from e
    resumed = bool(have) and r.status == 206
    if not resumed:
        have = 0
        tag = r.headers.get("ETag") or r.headers.get("Last-Modified") or ""
        if tag and not tag.startswith("W/"):   # schwache ETags taugen nicht für If-Range
            validator.write_text(tag, encoding="utf-8")
        else:
            validator.unlink(missing_ok=True)
    total = int(r.headers.get("Content-Length") or 0) + have
    done, next_report = have, have
    with r, open(part, "ab" if resumed else "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
            done += len(chunk)
            if done >= next_report:
                size = f"{done >> 20} MB" + (f" von {total >> 20} MB" if total else "")
                log(f"  {target.name}: {size}")
                next_report += 50 << 20
    part.replace(target)
    validator.unlink(missing_ok=True)   # gehört nur zu einer unvollständigen .part-Datei
    return target


def topic_case_sql(gene_expr: str, text_expr: str, keyword_field: str = "keywords") -> str:
    """SQL-Ausdruck, der einer Zeile die Themen-ID der Schranke zuordnet (oder NULL).

    Die Zuordnung wird beim Import festgeschrieben; nach Änderungen an sensitive.yaml
    müssen die Referenzdaten neu importiert werden."""
    whens = []
    for t in load_yaml("sensitive.yaml")["topics"]:
        genes = "|".join(re.escape(g) for g in t["genes"])
        cond = f"regexp_matches({gene_expr}, '\\b({genes})\\b')"
        keywords = t.get(keyword_field) or t.get("keywords")
        if keywords:
            words = "|".join(re.escape(k.lower()) for k in keywords)
            cond += f" OR regexp_matches(lower({text_expr}), '{words}')"
        whens.append(f"WHEN {cond} THEN '{t['id']}'")
    return "CASE " + " ".join(whens) + " END"
