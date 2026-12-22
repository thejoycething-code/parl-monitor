#!/usr/bin/env python3
"""Chile's Tribunal Constitucional: its judgments, from the Tribunal's own
public judgment search (22 December 2026, thread "Close and merge more data
gaps").

    python3 tools/cl_tc_rulings.py                 # the whole index (16 requests)
    python3 tools/cl_tc_rulings.py --pages 2       # cl-weekly: the newest 200
    python3 tools/cl_tc_rulings.py --dry-run

WHY: Chile had no court record at all.

THE SOURCE: tramitacion.tcchile.cl, the Tribunal's case system, whose
public "Buscador de sentencias" page (no sign-in; the login there is for
lawyers filing) calls

    POST https://tramitacion.tcchile.cl/tc/rest/tramite/buscadorBandeja
         {"page": n, "pageSize": 100, "queryFilters": null}

newest first: rol, caratulado (the Tribunal's own case title: the law and
article challenged, the court below), fechaSentencia (DD-MM-YYYY), and the
judgment's document id. The service answers only within a session, so the
public search page is opened first and its cookie kept (no credential).
Probed 22 December 2026: 1,557 judgments indexed, almost all 2023 on (the
index's earliest years hold a handful); earlier judgments are not in it.
The judgment PDF is /tc/download/<id>, served within the same session.

WHAT IS STORED: the case title with the requesting party's name taken out
(most are private people or companies: "presentado por X, respecto de ..."
becomes "respecto de ..."); classified on that title. Key 'cl-tc:<rol>'.
"""

from __future__ import annotations

import argparse
import datetime
import http.cookiejar
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db  # noqa: E402
from src.http import FetchError, HttpClient, tls_context  # noqa: E402

CC = "cl"
FEED = "cl-tc-rulings"
COURT = "Tribunal Constitucional de Chile"
BASE = "https://tramitacion.tcchile.cl/tc/"
PAGE = BASE + "buscador"
API = BASE + "rest/tramite/buscadorBandeja"
DOWNLOAD = BASE + "download/{0}?inlineifpossible=true"
SOURCE = "tramitacion.tcchile.cl (Buscador de sentencias)"
PAGE_SIZE = 100
MAX_PAGES = 40
WEEKLY_PAGES = 2
THROTTLE_S = 2.0

PARTY = re.compile(r"\s+(?:presentad[oa]s?|deducid[oa]s?|interpuest[oa]s?|formulad[oa]s?)\s+por\s+"
                   r".*?,\s+(?=respecto|en relaci[oó]n|en contra|que\s|para\s)", re.I | re.S)
PROC = {"INA": "inaplicabilidad", "CPR": "control preventivo", "CDS": "decreto supremo",
        "CPT": "proyecto de ley", "INC": "inconstitucionalidad"}


def client_for(raw_dir):
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=tls_context()),
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    return HttpClient(raw_dir=raw_dir, opener=opener, throttle=THROTTLE_S, max_retries=2)


def no_party(title):
    return PARTY.sub(" ", title or "").strip()


def iso(ddmmyyyy):
    try:
        d, m, y = (ddmmyyyy or "").strip().split("-")
        return datetime.date(int(y), int(m), int(d)).isoformat()
    except ValueError:
        return None


def row_from(hit):
    rol = (hit.get("rol") or "").strip()
    if not rol:
        return None
    title = no_party(courts.flat(hit.get("caratulado") or ""))
    kind = rol.rsplit("-", 1)[-1] if "-" in rol else ""
    doc = hit.get("idDocumentoIndexado")
    return {
        "ruling_key": "cl-tc:" + rol, "court": COURT, "kind": "ruling", "case_no": "Rol " + rol,
        "date": iso(hit.get("fechaSentencia")),
        "title": courts.clip("Rol {0}: {1}".format(rol, title), 400) if title else "Rol " + rol,
        "summary": courts.clip(title, 4000) or None, "decision": None,
        "formation": PROC.get(kind), "url": DOWNLOAD.format(doc) if doc else PAGE,
        "source": SOURCE,
    }


def pull(conn, client, today, tax, pages=MAX_PAGES, log=print):
    """(listed, new, ours, gaps)."""
    try:
        client.get_text(PAGE, FEED, "buscador", archive=False)        # the session cookie
    except FetchError as exc:
        db.record_gap(conn, FEED, "search page unreadable: {0}".format(str(exc)[:120]), today)
        conn.commit()
        return 0, 0, 0, 1
    listed, new, ours, total = 0, 0, 0, None
    for page in range(1, pages + 1):
        body = json.dumps({"page": page, "pageSize": PAGE_SIZE, "queryFilters": None})
        try:
            got = client.post_json(API, body, FEED, "bandeja-p{0}".format(page),
                                   headers={"Referer": PAGE})
        except (FetchError, ValueError) as exc:
            db.record_gap(conn, FEED, "judgment list page {0} unreadable: {1}".format(
                page, str(exc)[:120]), today)
            conn.commit()
            return listed, new, ours, 1
        total = (got or {}).get("resultsCount") or total
        hits = (got or {}).get("results") or []
        for hit in hits:
            row = row_from(hit)
            if row is None:
                continue
            listed += 1
            is_new, areas = courts.upsert(conn, CC, row, tax, today)
            new += is_new
            if courts.on_ground(areas):
                ours += 1
                if is_new:
                    log("  [court] {0} {1} {2}: {3}".format(row["date"], row["ruling_key"],
                                                         areas, row["title"][:80]))
        conn.commit()
        if len(hits) < PAGE_SIZE or (total and page * PAGE_SIZE >= total):
            break
    return listed, new, ours, 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--pages", type=int, default=MAX_PAGES)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    tax = courts.load_taxonomy(CC)
    conn = db.init_db(db.connect(":memory:" if args.dry_run else args.db))
    listed, new, ours, gaps = pull(conn, client_for(args.raw_dir), today, tax, pages=args.pages)
    print("cl-tc-rulings: {0} judgment(s) listed, {1} new, {2} on our ground{3}.".format(
        listed, new, ours, " (dry run, nothing stored)" if args.dry_run else ""))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
