#!/usr/bin/env python3
"""Peru: written requests for information (pedidos de información) of both
chambers to the executive and public bodies (20 October 2026, branch gaps-latam).

    python3 tools/pe_questions.py               # the weekly read: the current period, every page
    python3 tools/pe_questions.py --period 2021 # history: the 2021-2026 Congress's register, once
    python3 tools/pe_questions.py --reclassify  # offline
    python3 tools/pe_questions.py --db /tmp/pe.db

The Constitution's art. 96 lets every member ask any minister or public body
for information in writing; the Congreso's Sistema de gestión de pedidos de
información records each request, its reminders and the sector's answer,
and publishes them in a public viewer
(wb2server.congreso.gob.pe/visor-pedidos-informacion/#/publico/consulta/pedidos-diputado,
linked from diputados.congreso.gob.pe). This reads the JSON service that
viewer calls, keyless (robots.txt: api.congreso.gob.pe answers 404, no rules;
asked through the guard on every run):

  POST <API>/pedidos-diputado and <API>/pedidos-senador, JSON body
       {"periodoParlamentarioId": 2026, "size": 200, "page": N, "paginar": 1}
       (pages from 0, newest first): each request's number
       ("00058/2026"), pedidoId, sumilla (what was asked), entidad (the
       body asked) and autor;
  GET  <API>/pedidos-<diputado|senador>-web-detail/<pedidoId>: the date, the
       due date, the main author, the parliamentary group, whether a member
       ('Despacho') or a committee ('Comisión') asked, and the oficio number.

The detail is read only for requests on our ground (once): the listing has no
date. The answer itself (its documents and PDF) is pq_answers' business
(src/pq_answers_pe.py, run after this in the weekly job).

Measured on 20 October 2026: 398 Diputados' and 104 Senators' requests since
the bicameral Congress was installed (27 July 2026), three listing pages a
week. The 2021-2026 Congress's requests (`/pedidos`, 11,876, chamber 'congreso')
are read once with --period 2021 by the history backfill (9 December 2026):
the number's year is the LEGISLATIVE year (July to July), so '/2025' runs from
July 2025 to mid-2026 and the register covers the whole period; the answers migrated from
the old system sit on a host that no longer resolves (pq_answers_pe says so
per request); 2025's own answers are readable.

CLASSIFIED: the sumilla and the body asked, with taxonomy-es for `pe` (as
Bolivia's written questions, tools/bo_questions.py). A request records what a
member asked about, never a position. `tipoAtencion` ('ATENDIDO') is not an
answered flag: it is set on requests with no answer document.

PERSONAL DATA: names as the Congreso prints them and the chamber's member
keys only.

ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3: stored what it could
and recorded gaps.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db, pe_store  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

CC = "pe"
FEED = "pe-questions"
API = "https://api.congreso.gob.pe/visor-pedidos-informacion-service/reporte-web"
VIEWER = "https://wb2server.congreso.gob.pe/visor-pedidos-informacion/#/publico/consulta/{0}"   # endpoint(kind)
PERIOD = 2026
SIZE = 200
MAX_PAGES = 30
THROTTLE_S = 1.0
KINDS = (("diputado", "diputados"), ("senador", "senado"))
# The 2021-2026 single chamber's register: one listing (`/pedidos`) and its
# own detail (`/pedidos-web-detail/<id>`); keys 'congreso/PI 02924/2025'.
# Read once by the history backfill (--period 2021): 11,876 requests, 60
# pages of 200. The label's year is the legislative year's start, not the
# calendar's: '00169/2025' is of 16 July 2025 and '/2025' requests run to May
# 2026. Checked 13 December 2026 against Congress's own 'reiterativos' reports
# (www2 SICR DesParla, July 2021 to 30 June 2026): 1,524 of their 1,535
# requests are here, 569 of the 572 of April 2025 on. No gap to fill.
# NO OLDER PERIOD TO ADD (asked live 13 December 2026): the service ignores
# periodoParlamentarioId. 2001, 2006, 2011, 2016 and 2020 each answer the same
# 2021-2026 register (2,376 pages of 5, '02924/2025' first, '00001/2021' the
# oldest), so a period added here would store it again under a wrong label.
PERIOD_KINDS = {2026: KINDS, 2021: (("", "congreso"),)}


def endpoint(kind):
    """'pedidos-diputado' for a 2026 chamber, 'pedidos' for the 2021 Congress."""
    return "pedidos-" + kind if kind else "pedidos"


def fold(text):
    return " ".join("".join(c for c in unicodedata.normalize("NFKD", text or "")
                            if not unicodedata.combining(c)).lower().replace(",", " ").split())


def iso(dmy):
    m = re.match(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})", dmy or "")
    if not m:
        return None
    try:
        return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
    except ValueError:
        return None


def clean(s):
    return " ".join(str(s or "").split()) or None


def key_of(chamber, seq):
    return "{0}/PI {1}".format(chamber, (seq or "").strip())


def parse_list(reply, kind, chamber=None):
    """(total pages, [request dicts]) from a listing reply."""
    data = (reply or {}).get("data") or {}
    chamber = chamber or dict(KINDS)[kind]
    out = []
    for r in data.get("content") or []:
        seq = (r.get("secuenciaNumeroPedido") or "").strip()
        if not seq or not r.get("pedidoId"):
            continue
        num, _, year = seq.partition("/")
        out.append({"question_key": key_of(chamber, seq), "chamber": chamber,
                    "number": int(num) if num.strip().isdigit() else None,
                    "year": int(year) if year.strip().isdigit() else None,
                    "source_id": int(r["pedidoId"]), "summary": clean(r.get("sumilla")),
                    "addressee": clean(r.get("entidad")),
                    "askers": [clean(r.get("autor"))] if clean(r.get("autor")) else [],
                    "attention": clean(r.get("tipoAtencion")),
                    "url": VIEWER.format(endpoint(kind))})
    return int(data.get("totalPages") or 0), out


def parse_detail(reply):
    r = (reply or {}).get("result") or {}
    return {"date": iso(r.get("fecDocumento")), "due": iso(r.get("fecVencimiento")),
            "asker": clean(r.get("autorPrincipal")), "origin": clean(r.get("origenAutor")),
            "committee": clean(r.get("comision")), "oficio": clean(r.get("documento")),
            "summary": clean(r.get("sumilla")), "addressee": clean(r.get("entidad"))}


def members(conn):
    """{(chamber, folded name): member_key}."""
    out = {}
    for key, chamber, name in conn.execute("SELECT member_key, chamber, name FROM pe_members"):
        if name:
            out.setdefault((chamber, fold(name)), key)
    return out


def upsert(conn, q, tax, today, by_name):
    areas, terms, tier = courts.classify(tax, q["summary"] or "", q["addressee"] or "")
    keys = [by_name.get((q["chamber"], fold(a))) for a in q["askers"]]
    before = conn.execute("SELECT 1 FROM pe_questions WHERE question_key=?", (q["question_key"],)).fetchone()
    conn.execute(
        "INSERT INTO pe_questions (question_key, chamber, number, year, source_id, addressee, summary, "
        "askers, asker_keys, attention, url, areas, matched_terms, tier, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(question_key) DO UPDATE SET "
        "source_id=excluded.source_id, addressee=excluded.addressee, summary=excluded.summary, "
        "askers=excluded.askers, asker_keys=excluded.asker_keys, attention=excluded.attention, "
        "url=excluded.url, areas=excluded.areas, matched_terms=excluded.matched_terms, "
        "tier=excluded.tier, last_seen=excluded.last_seen",
        (q["question_key"], q["chamber"], q["number"], q["year"], q["source_id"], q["addressee"],
         q["summary"], json.dumps(q["askers"], ensure_ascii=False), json.dumps(keys),
         q["attention"], q["url"], json.dumps(areas), json.dumps(terms, ensure_ascii=False), tier,
         today, today))
    return not before, areas


def store_detail(conn, key, d, today):
    conn.execute("UPDATE pe_questions SET date=COALESCE(?, date), due=COALESCE(?, due), "
                 "origin=COALESCE(?, origin), committee=COALESCE(?, committee), "
                 "oficio=COALESCE(?, oficio), detail_read=? WHERE question_key=?",
                 (d["date"], d["due"], d["origin"], d["committee"], d["oficio"], today, key))


def pull(conn, client, today, tax, log=print, period=PERIOD, max_pages=MAX_PAGES):
    """{chamber: (read, new, ours, details)}, gaps."""
    by_name = members(conn)
    out, gaps = {}, 0
    for kind, chamber in PERIOD_KINDS[period]:
        read = new = ours = details = 0
        ground = []
        page, last = 0, 1
        while page < min(last, max_pages):
            body = json.dumps({"periodoParlamentarioId": period, "size": SIZE, "page": page, "paginar": 1})
            try:
                reply = client.post_json("{0}/{1}".format(API, endpoint(kind)), body, FEED,
                                         "{0}-p{1}".format(kind or "congreso-{0}".format(period), page),
                                         headers={"Content-Type": "application/json"})
            except (FetchError, ValueError) as exc:
                db.record_gap(conn, FEED, "{0} listing page {1} unreadable: {2}".format(
                    chamber, page, str(exc)[:110]), today)
                conn.commit()
                gaps += 1
                break
            last, rows = parse_list(reply, kind, chamber)
            if page == 0 and not rows:
                db.record_gap(conn, FEED, "{0} listing answered with no request".format(chamber), today)
                gaps += 1
            for q in rows:
                read += 1
                is_new, areas = upsert(conn, q, tax, today, by_name)
                new += is_new
                if courts.on_ground(areas):
                    ours += 1
                    ground.append(q)
            conn.commit()
            page += 1
        for q in ground:
            held = conn.execute("SELECT detail_read FROM pe_questions WHERE question_key=?",
                                (q["question_key"],)).fetchone()
            if held and held[0]:
                continue
            try:
                d = parse_detail(client.get_json("{0}/{1}-web-detail/{2}".format(
                    API, endpoint(kind), q["source_id"]), FEED,
                    "{0}-detail-{1}".format(kind or "congreso", q["source_id"])))
            except (FetchError, ValueError) as exc:
                db.record_gap(conn, FEED, "{0} detail unreadable: {1}".format(
                    q["question_key"], str(exc)[:110]), today)
                conn.commit()
                gaps += 1
                continue
            store_detail(conn, q["question_key"], d, today)
            conn.commit()          # each item before the next request (a history run is long)
            details += 1
            log("  [question] {0} {1}: {2}".format(q["question_key"], d["date"], (q["summary"] or "")[:70]))
        conn.commit()
        out[chamber] = (read, new, ours, details)
    return out, gaps


def reclassify(conn, tax):
    n = 0
    for key, summary, addressee in conn.execute(
            "SELECT question_key, summary, addressee FROM pe_questions").fetchall():
        areas, terms, tier = courts.classify(tax, summary or "", addressee or "")
        conn.execute("UPDATE pe_questions SET areas=?, matched_terms=?, tier=? WHERE question_key=?",
                     (json.dumps(areas), json.dumps(terms, ensure_ascii=False), tier, key))
        n += 1
    conn.commit()
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--reclassify", action="store_true")
    ap.add_argument("--period", type=int, default=PERIOD, choices=sorted(PERIOD_KINDS),
                    help="2021: the 2021-2026 single chamber's register, every page (history)")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    tax = courts.load_taxonomy(CC)
    conn = db.init_db(db.connect(args.db))
    pe_store.ensure_schema(conn)
    if args.reclassify:
        print("pe-questions: {0} request(s) reclassified".format(reclassify(conn, tax)))
        return 0
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=THROTTLE_S), FEED)
    got, gaps = pull(conn, client, today, tax, period=args.period,
                     max_pages=MAX_PAGES if args.period == PERIOD else 10 ** 6)
    print("pe-questions: " + "; ".join(
        "{0} {1} read, {2} new, {3} on our ground, {4} detail(s) read".format(ch, *v)
        for ch, v in got.items()) + ".")
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
