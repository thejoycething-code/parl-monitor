"""The Cámara de Diputadas y Diputados' proyectos de resolución, from its Open
Data (23 October 2026: RIS-IT Support / Cámara Unidad de Informática replies).

    python3 tools/cl_resolutions.py                     # this year and last (and up to two older
                                                        # years votes still need), details due
    python3 tools/cl_resolutions.py --year 2024         # one year (the backfill)
    python3 tools/cl_resolutions.py --max-details 0     # lists only

WHY. A Cámara vote on a resolution is recorded in the open data as
"Proyecto de Resolución N° 72" and nothing more (src/amendtext_cl.py), so the
vote-verdict judge read it as UNCLEAR. The Cámara's Unidad de Informática
(ofciudad@congreso.cl) answered our request on 23 October 2026: the website
is not for automated use (www.camara.cl is now an owner scope that admits
nothing: src/robots_guard.OWNER_SCOPES); use the Open Data instead:

    WSProyectosResolucion.asmx/retornarProyectosResolucionXAnno?prmAnno=YYYY
        every resolution entered that year: Id, Numero, FechaIngreso, Estado,
        Materia, Periodo (Id, Nombre)
    WSProyectosResolucion.asmx/retornarProyectoResolucion?prmProyectoResolucionId=N
        one resolution: the same, plus Autores (deputies with the Cámara's Id
        and their order) and RespuestasRecibidas (the oficios answered)

(opendata.camara.cl/camaradiputados/WServices/ is in DOCUMENTED_APIS.)

WHAT IS STORED (cl_resolutions, src/cl_store.py): every resolution listed,
keyed '<period>:<number>' because numbers are unique only within a
legislative period; its areas from taxonomy-es (cl) on the materia, with
the collector's accent folding. Details (authors) are read for the
resolutions stored votes name first, then the newest, at most --max-details
a run; a detail is read again only when the resolution's status changed.

THE LINK. src/vote_context.py finds the resolution of a Cámara vote by the
vote's date (its period, cl_store.period_for) and the number in its
description, and gives the judge the materia, the status and the authors.

POLITENESS: the honest UA, at least PACE_S (2 s) between requests to the
host, lists archived to data/raw.

Exit codes: 0 clean, 3 stored with gaps, 1 nothing read.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import cl_store, db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "cl-resolutions"
HOST = "opendata.camara.cl"
WS = "https://opendata.camara.cl/camaradiputados/WServices/WSProyectosResolucion.asmx/"
YEAR = WS + "retornarProyectosResolucionXAnno?prmAnno={0}"
DETAIL = WS + "retornarProyectoResolucion?prmProyectoResolucionId={0}"
NS = "{http://opendata.camara.cl/camaradiputados/v1}"
PACE_S = 2.0
MAX_DETAILS = 40


def _c(el, name):
    hit = el.find(NS + name) if el is not None else None
    return " ".join(hit.text.split()) if hit is not None and hit.text else None


def _int(v):
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return None


def _parse(raw):
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", "replace")
    try:
        return ET.fromstring(raw)
    except ET.ParseError:
        return None


def _one(el):
    """The fields every ProyectoResolucion element carries."""
    per = el.find(NS + "Periodo")
    est = el.find(NS + "Estado")
    number, sid = _int(_c(el, "Numero")), _int(_c(el, "Id"))
    period = _c(per, "Nombre")
    if number is None or sid is None or not period:
        return None
    return {"res_key": "{0}:{1}".format(period, number), "source_id": sid, "number": number,
            "period": period, "period_id": _int(_c(per, "Id")),
            "date": (_c(el, "FechaIngreso") or "")[:10] or None,
            "status": " ".join(est.text.split()) if est is not None and est.text else None,
            "materia": _c(el, "Materia")}


def parse_year(raw):
    """[row] from retornarProyectosResolucionXAnno; None when the reply is not XML."""
    root = _parse(raw)
    if root is None:
        return None
    return [r for r in (_one(el) for el in root.iter(NS + "ProyectoResolucion")) if r]


def parse_detail(raw):
    """The row with 'authors' ([{key, name, order}], by order) and 'replies'."""
    root = _parse(raw)
    if root is None:
        return None
    el = root if root.tag == NS + "ProyectoResolucion" else root.find(".//" + NS + "ProyectoResolucion")
    row = _one(el) if el is not None else None
    if row is None:
        return None
    authors = []
    for a in el.iter(NS + "ParlamentarioAutor"):
        d = a.find(NS + "Diputado")
        did = _c(d, "Id")
        name = " ".join(x for x in (_c(d, "Nombre"), _c(d, "ApellidoPaterno"), _c(d, "ApellidoMaterno")) if x)
        authors.append({"key": "D-{0}".format(did) if did else None, "name": name or None,
                        "order": _int(_c(a, "Orden"))})
    authors.sort(key=lambda a: (a["order"] is None, a["order"] or 0))
    replies = [{"number": _c(r, "Numero"), "date": (_c(r, "Fecha") or "")[:10] or None,
                "from": _c(r, "Remitente")} for r in el.iter(NS + "Respuesta")]
    row.update(authors=authors, replies=replies)
    return row


def classify(tax, materia):
    from tools.cl_rollcalls import fold, empty_watchlist
    return filt.filter_item(tax, empty_watchlist(), fold(materia or ""))


def load_tax():
    from tools.cl_rollcalls import taxonomy_path, TAXONOMY_COUNTRY
    return filt.load_taxonomy(taxonomy_path(), country=TAXONOMY_COUNTRY)


def store_list(conn, rows, tax, today):
    """Upsert listed resolutions; returns the keys whose status changed (their
    detail is read again) and the count of new ones."""
    changed, new = [], 0
    for r in rows:
        res = classify(tax, r["materia"])
        old = conn.execute("SELECT status FROM cl_resolutions WHERE res_key=?", (r["res_key"],)).fetchone()
        if old is None:
            new += 1
        elif (old[0] or "") != (r["status"] or ""):
            changed.append(r["res_key"])
        conn.execute(
            "INSERT INTO cl_resolutions (res_key, source_id, number, period, period_id, date, status, "
            "materia, areas, matched_terms, tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(res_key) DO UPDATE SET source_id=excluded.source_id, date=excluded.date, "
            "status=excluded.status, materia=excluded.materia, areas=excluded.areas, "
            "matched_terms=excluded.matched_terms, tier=excluded.tier, last_seen=excluded.last_seen",
            (r["res_key"], r["source_id"], r["number"], r["period"], r["period_id"], r["date"], r["status"],
             r["materia"], cl_store.dumps(res.issue_areas), cl_store.dumps(res.matched_terms), res.tier,
             today, today))
    if changed:
        conn.executemany("UPDATE cl_resolutions SET detail_read=NULL WHERE res_key=?", [(k,) for k in changed])
    conn.commit()
    return changed, new


def store_detail(conn, d, today):
    conn.execute("UPDATE cl_resolutions SET authors=?, replies=?, status=COALESCE(?, status), "
                 "detail_read=? WHERE res_key=?",
                 (json.dumps(d["authors"], ensure_ascii=False), json.dumps(d["replies"], ensure_ascii=False),
                  d["status"], today, d["res_key"]))
    conn.commit()


def voted_keys(conn):
    """{res_key: newest vote date} for the Cámara votes that name a resolution."""
    out = {}
    try:
        rows = conn.execute("SELECT date, description FROM cl_divisions WHERE chamber='camara' AND "
                            "description LIKE 'Proyecto de Resoluci%'").fetchall()
    except Exception:                                   # noqa: BLE001
        return out
    for date, desc in rows:
        k = cl_store.resolution_key(date, desc)
        if k and (date or "") > out.get(k, ""):
            out[k] = date or ""
    return out


def due_details(conn, limit):
    """[(res_key, source id)] whose detail is due: those a vote names first
    (newest vote first), then the newest entered."""
    voted = voted_keys(conn)
    rows = conn.execute("SELECT res_key, source_id, date FROM cl_resolutions WHERE detail_read IS NULL").fetchall()
    named = sorted((r for r in rows if r[0] in voted), key=lambda r: voted[r[0]], reverse=True)
    rest = sorted((r for r in rows if r[0] not in voted), key=lambda r: r[2] or "", reverse=True)
    return [(r[0], r[1]) for r in (named + rest)[:max(0, limit)]]


def backlog_years(conn, have=(), cap=2):
    """Older years to list for votes whose resolution is not stored yet: the
    vote's year and the year before (a resolution is listed by the year it was
    entered, often the year before its vote), newest first, at most `cap`.
    Measured 23 October 2026: the 2024 to 2026 lists find 520 of the 547
    stored resolution votes; the other 27 (votes of 2024) were entered in 2023."""
    stored = {r[0] for r in conn.execute("SELECT res_key FROM cl_resolutions")}
    want = set()
    for key, date in voted_keys(conn).items():
        if key not in stored and date:
            want |= {int(date[:4]), int(date[:4]) - 1}
    return sorted(want - set(have), reverse=True)[:cap]


def run(conn, client, years, today, max_details=MAX_DETAILS, log=print, budget=None, clock=None):
    """Read the years' lists and the due details (no new detail once `budget`
    seconds have passed). Returns (listed, details, gaps)."""
    import time
    clock = clock or time.monotonic
    started = clock()
    tax = load_tax()
    listed = details = 0
    gaps = []
    for y in years:
        try:
            raw = client.get_text(YEAR.format(y), FEED, "resoluciones-{0}".format(y))
        except FetchError as exc:
            gaps.append("resolutions of {0} unreadable: {1}".format(y, str(exc)[:160]))
            continue
        rows = parse_year(raw)
        if rows is None:
            gaps.append("resolutions of {0}: the reply was not XML".format(y))
            continue
        changed, new = store_list(conn, rows, tax, today)
        listed += len(rows)
        log("cl-resolutions {0}: {1} listed, {2} new, {3} changed status".format(y, len(rows), new, len(changed)))
    due = due_details(conn, max_details)
    for n, (key, sid) in enumerate(due):
        if budget is not None and clock() - started > budget:
            log("cl-resolutions: budget spent; {0} details wait for the next run".format(len(due) - n))
            break
        try:
            raw = client.get_text(DETAIL.format(sid), FEED, "resolucion-{0}".format(sid), archive=False)
        except FetchError as exc:
            gaps.append("resolution {0} (Id {1}) unreadable: {2}".format(key, sid, str(exc)[:120]))
            continue
        d = parse_detail(raw)
        if d is None or d["res_key"] != key:
            gaps.append("resolution {0} (Id {1}): the detail did not parse or named another".format(key, sid))
            continue
        store_detail(conn, d, today)
        details += 1
    for g in gaps:
        db.record_gap(conn, FEED, g, today)
    return listed, details, gaps


def make_client(raw_dir=None):
    http = HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"), throttle=PACE_S)
    http.set_host_throttle(HOST, PACE_S)
    return guard(http, FEED)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--year", type=int, action="append", help="read this year (repeatable)")
    ap.add_argument("--max-details", type=int, default=MAX_DETAILS)
    ap.add_argument("--budget-seconds", type=float, default=None,
                    help="start no new detail read after this many seconds")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    years = args.year or [int(today[:4]), int(today[:4]) - 1]
    if not args.year:
        years += backlog_years(conn, years)
    listed, details, gaps = run(conn, make_client(), years, today, args.max_details,
                                budget=args.budget_seconds)
    print("cl-resolutions: {0} listed, {1} details read, {2} gap(s)".format(listed, details, len(gaps)))
    conn.close()
    if not listed and gaps:
        return 1
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
