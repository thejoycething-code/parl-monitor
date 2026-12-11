#!/usr/bin/env python3
"""Spain, Congreso de los Diputados: written questions and debate
interventions of earlier legislatures, on our ground (the history backfill,
23 October 2026: Chris, "backfill everyone back to 2010"; the coordinator
that day: "yes, build both ... robots-checked, paced >= 3 s").

    python3 tools/es_history.py --questions --legislature 10 --budget-seconds 3600
    python3 tools/es_history.py --interventions --since 2012-01-01 --until 2012-12-31
    python3 tools/es_history.py --questions --legislature 15 --recent 35   # the weekly step

NOT OPEN DATA. The Congreso's open data holds votes, deputies and
legislative initiatives only; these come from the website's own searches,
whose robots.txt (asked 23 October 2026) disallows only some BOCG and
recruitment PDFs. Both are the JSON the search pages themselves POST to:

  * QUESTIONS: busqueda-de-iniciativas, resource 'filtrarListado', with
    _iniciativas_legislatura=<N> and _iniciativas_tipo=184 (Pregunta al
    Gobierno con respuesta escrita): 25 a page (_iniciativas_paginaActual).
    Asked live: 82,299 in the X legislature. Each row: id_iniciativa
    ('184/000001'), titulo, autor, fecha_presentado (DD/MM/YYYY),
    resultado_tram. Classified on the title (taxonomy-es); stored on our
    ground in es_hist_questions, keyed '<legislature>/<expediente>'.
  * INTERVENTIONS: busqueda-de-intervenciones, resource 'filtrarListado',
    by day (_intervenciones_fechaDesde = fechaHasta = DD/MM/YYYY): 162 on 17
    February 2015. Each row names the speaker (orador, cargo_orador), the
    sitting, the initiative debated (objeto_iniciativa) and the Diario de
    Sesiones page ('pdia': CONG/DS/PL/DSCD-10-PL-259.PDF#page=22). The
    speech's words are in that PDF, not in the row: an intervention is kept
    when the INITIATIVE's object is on our ground (title-level, as the
    weekly's division titles are), with the Diario link, in
    es_hist_interventions. Reading the Diario's words is a later step.

THE WEEKLY STEP (23 October 2026: Chris, "source the data where we are
short"). The Spanish weekly kept no written questions at all. --recent DAYS
reads the CURRENT legislature's newest pages (the search lists the newest
first: page 1 of the XV legislature began 184/044855, presented 5 October
2026, of 44,849) until a whole page was presented before the cut, so the weekly reads
some fifteen pages a week (some 1,300 questions a month), upserting what is on
our ground and refreshing the status of what it sees. It marks no page as
read (the newest pages shift every week). The whole legislature stays the
backfill's (--questions without --recent, by hand on the Mini). The
government's answers are BOCG Serie D PDFs reached only through each
question's own record page; src/pq_answers_es.py reads them (tools/pq_answers.py
--cc es, the weekly's next step; 23 October 2026: Chris, "Do whatever else is
possible for parity").

Paced at ES_PACE_S (3 s) between requests here, whatever the client's
throttle; resumable by es_hist_reads (a legislature's pages read, a day
read); says when the budget stops it. Exit 0, 3 (gaps), 1 (nothing read).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs, db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "es-history"
HOST = "https://www.congreso.es"
QUESTIONS = (HOST + "/es/busqueda-de-iniciativas?p_p_id=iniciativas&p_p_lifecycle=2&p_p_state=normal"
             "&p_p_mode=view&p_p_resource_id=filtrarListado&p_p_cacheability=cacheLevelPage")
INTERVENTIONS = (HOST + "/es/busqueda-de-intervenciones?p_p_id=intervenciones&p_p_lifecycle=2"
                 "&p_p_state=normal&p_p_mode=view&p_p_resource_id=filtrarListado"
                 "&p_p_cacheability=cacheLevelPage")
DIARIO = HOST + "/public_oficiales/L{0}/{1}"
WRITTEN_QUESTION = "184"
PAGE = 25
ES_PACE_S = 3.0
TAXONOMY_ES = os.path.join(ROOT, "config", "taxonomy-es.yaml")
ROMAN = {9: "IX", 10: "X", 11: "XI", 12: "XII", 13: "XIII", 14: "XIV", 15: "XV", 16: "XVI"}


def iso(dmy):
    """'14/12/2011' -> '2011-12-14'; '20150217' -> '2015-02-17'."""
    v = (dmy or "").strip()
    if len(v) >= 10 and v[2] == "/" and v[5] == "/":
        return "{0}-{1}-{2}".format(v[6:10], v[3:5], v[0:2])
    if len(v) == 8 and v.isdigit():
        return "{0}-{1}-{2}".format(v[:4], v[4:6], v[6:])
    return None


def dmy(day):
    return "{0}/{1}/{2}".format(day[8:10], day[5:7], day[:4])


def rows_of(payload, key):
    got = (payload or {}).get(key) or {}
    return list(got.values()) if isinstance(got, dict) else list(got)


class Search:
    """POSTs to the Congreso's search JSON, paced at ES_PACE_S."""

    def __init__(self, client, sleep=time.sleep, clock=time.monotonic):
        self.client, self.sleep, self.clock, self.last = client, sleep, clock, None

    def post(self, url, fields, slug):
        if self.last is not None:
            wait = ES_PACE_S - (self.clock() - self.last)
            if wait > 0:
                self.sleep(wait)
        self.last = self.clock()
        raw = self.client.post_form(url, fields, FEED, slug)
        return json.loads(raw)


def classify(tax, text):
    r = filt.filter_item(tax, cs.empty_watchlist(), text or "")
    return r, bool(r.issue_areas and r.tier in (1, 2))


def read_mark(conn, kind, key, n, ours, today):
    conn.execute("INSERT OR REPLACE INTO es_hist_reads (kind, read_key, items, ours, read_on) "
                 "VALUES (?,?,?,?,?)", (kind, key, n, ours, today))


def is_read(conn, kind, key):
    return conn.execute("SELECT 1 FROM es_hist_reads WHERE kind=? AND read_key=?",
                        (kind, key)).fetchone() is not None


def questions(conn, search, tax, legislature, today, budget_s, log=print):
    """(pages read, kept, gaps, finished)."""
    leg = ROMAN.get(legislature, str(legislature))
    started, pages, kept, page, total = time.monotonic(), 0, 0, 1, None
    while True:
        key = "{0}:p{1}".format(legislature, page)
        if total is not None and (page - 1) * PAGE >= total:
            return pages, kept, 0, True
        if is_read(conn, "questions", key) and total is not None:
            page += 1
            continue
        if time.monotonic() - started > budget_s:
            log("  time budget ({0:.0f}s) reached after {1} page(s); the rest drains on later "
                "runs -- disclosed, not silent".format(budget_s, pages))
            return pages, kept, 0, False
        try:
            got = post_retrying(search, QUESTIONS, {"_iniciativas_legislatura": str(legislature),
                                                    "_iniciativas_tipo": WRITTEN_QUESTION,
                                                    "_iniciativas_paginaActual": str(page)},
                                "preguntas-{0}-p{1}".format(legislature, page), log)
        except (FetchError, ValueError) as exc:
            log("  [gap] {0}: questions {1} page {2}: {3}".format(FEED, leg, page, describe(exc)))
            return pages, kept, 1, False
        total = int(got.get("iniciativas_encontradas") or 0)
        rows = rows_of(got, "lista_iniciativas")
        ours = 0
        for r in rows:
            if not r.get("id_iniciativa"):
                continue
            res, ok = classify(tax, r.get("titulo"))
            if not ok:
                continue
            ours += 1
            conn.execute(
                "INSERT INTO es_hist_questions (question_key, legislature, expediente, date, title, "
                "asker, status, areas, matched_terms, tier, first_seen, last_seen) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(question_key) DO UPDATE SET "
                "title=excluded.title, status=excluded.status, areas=excluded.areas, "
                "matched_terms=excluded.matched_terms, tier=excluded.tier, last_seen=excluded.last_seen",
                ("{0}/{1}".format(leg, r["id_iniciativa"]), leg, r["id_iniciativa"],
                 iso(r.get("fecha_presentado")), r.get("titulo"), r.get("autor"),
                 r.get("resultado_tram"), json.dumps(sorted(res.issue_areas)),
                 json.dumps(res.matched_terms), res.tier, today, today))
        kept += ours
        read_mark(conn, "questions", key, len(rows), ours, today)
        conn.commit()
        pages += 1
        if not rows:
            return pages, kept, 0, True
        page += 1


def recent_questions(conn, search, tax, legislature, since, today, budget_s, log=print):
    """(pages read, kept, gaps, finished): the newest pages of a legislature
    until a whole page was presented before `since` (ISO; the list is in
    number order, and a question is numbered when the Mesa qualifies it, so
    presentation dates interleave), no read marks (THE WEEKLY STEP)."""
    leg = ROMAN.get(legislature, str(legislature))
    started, pages, kept, page = time.monotonic(), 0, 0, 1
    while True:
        if time.monotonic() - started > budget_s:
            log("  time budget ({0:.0f}s) reached after {1} page(s); the rest next run".format(budget_s, pages))
            return pages, kept, 0, False
        try:
            got = post_retrying(search, QUESTIONS, {"_iniciativas_legislatura": str(legislature),
                                                    "_iniciativas_tipo": WRITTEN_QUESTION,
                                                    "_iniciativas_paginaActual": str(page)},
                                "preguntas-{0}-recent-p{1}".format(legislature, page), log)
        except (FetchError, ValueError) as exc:
            log("  [gap] {0}: questions {1} page {2}: {3}".format(FEED, leg, page, describe(exc)))
            return pages, kept, 1, False
        rows = rows_of(got, "lista_iniciativas")
        pages += 1
        newest = None
        for r in rows:
            day = iso(r.get("fecha_presentado"))
            if day and (newest is None or day > newest):
                newest = day
            if not r.get("id_iniciativa") or (day and day < since):
                continue
            res, ok = classify(tax, r.get("titulo"))
            if not ok:
                continue
            kept += 1
            upsert_question(conn, leg, r, res, today)
        conn.commit()
        if not rows or (newest and newest < since):          # a whole page before the cut
            return pages, kept, 0, True
        page += 1


def upsert_question(conn, leg, r, res, today):
    conn.execute(
        "INSERT INTO es_hist_questions (question_key, legislature, expediente, date, title, "
        "asker, status, areas, matched_terms, tier, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(question_key) DO UPDATE SET "
        "title=excluded.title, status=COALESCE(excluded.status, es_hist_questions.status), "
        "areas=excluded.areas, matched_terms=excluded.matched_terms, tier=excluded.tier, "
        "last_seen=excluded.last_seen",
        ("{0}/{1}".format(leg, r["id_iniciativa"]), leg, r["id_iniciativa"],
         iso(r.get("fecha_presentado")), r.get("titulo"), r.get("autor"),
         r.get("resultado_tram"), json.dumps(sorted(res.issue_areas)),
         json.dumps(res.matched_terms), res.tier, today, today))


RETRY_PAUSES = (20, 60)          # a failed page is asked again after these pauses (seconds)
FAILED_DAYS_STOP = 3             # this many days failing in a row end the run


def describe(exc):
    """A failed request in one line, its cause first: the message's start is only the URL."""
    cause = getattr(exc, "cause", None)
    if cause is not None:
        return "{0} (after {1} attempt(s), {2})".format(str(cause)[:200], getattr(exc, "attempts", "?"),
                                                       getattr(exc, "slug", ""))
    text = str(exc)
    return text if len(text) <= 200 else "..." + text[-200:]


def post_retrying(search, url, fields, slug, log, sleep=time.sleep, pauses=RETRY_PAUSES):
    """One page, asked again after each pause in `pauses` (11 December 2026: one bad reply in 1,197
    ended a whole year, and a year failing on its first page ended the plan)."""
    for i in range(len(pauses) + 1):
        try:
            return search.post(url, fields, slug)
        except (FetchError, ValueError) as exc:
            if i == len(pauses):
                raise
            log("  {0}: {1} failed ({2}); again in {3}s".format(FEED, slug, describe(exc)[:160], pauses[i]))
            sleep(pauses[i])


def interventions(conn, search, tax, since, until, today, budget_s, log=print, sleep=time.sleep):
    """(days read, kept, gaps, finished). One day at a time, newest first. A page that still fails
    after its retries leaves that day unread (a gap, read next run) and the run goes on to the next
    day; FAILED_DAYS_STOP days failing in a row end it."""
    started, days, kept, gaps, failing = time.monotonic(), 0, 0, 0, 0
    d = datetime.date.fromisoformat(until)
    lo = datetime.date.fromisoformat(since)
    while d >= lo:
        day = d.isoformat()
        d -= datetime.timedelta(days=1)
        if datetime.date.fromisoformat(day).weekday() >= 5 or is_read(conn, "interventions", day):
            continue
        if time.monotonic() - started > budget_s:
            log("  time budget ({0:.0f}s) reached after {1} day(s); the rest drains on later "
                "runs -- disclosed, not silent".format(budget_s, days))
            return days, kept, gaps, False
        page, n, ours, failed = 1, 0, 0, False
        while True:
            try:
                got = post_retrying(search, INTERVENTIONS, {"_intervenciones_fechaDesde": dmy(day),
                                                            "_intervenciones_fechaHasta": dmy(day),
                                                            "_intervenciones_paginaActual": str(page),
                                                            "_intervenciones_modoListado": "0"},
                                    "intervenciones-{0}-p{1}".format(day, page), log, sleep)
            except (FetchError, ValueError) as exc:
                log("  [gap] {0}: interventions {1} page {2}: {3}".format(FEED, day, page, describe(exc)))
                failed = True
                break
            rows = rows_of(got, "lista_intervenciones")
            total = int(got.get("intervenciones_encontradas") or 0)
            for r in rows:
                n += 1
                ini = r.get("iniciativa") or {}
                res, ok = classify(tax, ini.get("objeto_iniciativa"))
                if not ok:
                    continue
                ours += 1
                leg = r.get("legislatura")
                key = "{0}/{1}/{2}".format(leg, r.get("fecha"), r.get("doc"))
                pdia = (r.get("pdia") or "").strip()
                legnum = {v: k for k, v in ROMAN.items()}.get(leg)
                url = DIARIO.format(legnum, pdia) if pdia and legnum else None
                conn.execute(
                    "INSERT INTO es_hist_interventions (intervention_key, legislature, date, speaker, "
                    "role, sitting, initiative, initiative_title, diario, url, areas, matched_terms, "
                    "tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                    "ON CONFLICT(intervention_key) DO UPDATE SET areas=excluded.areas, "
                    "matched_terms=excluded.matched_terms, tier=excluded.tier, last_seen=excluded.last_seen",
                    (key, leg, iso(r.get("fecha")), r.get("orador"), r.get("cargo_orador"),
                     (r.get("sesion") or {}).get("nombre_sesion"),
                     ((ini.get("enlace_expediente") or {}).get("id_iniciativa")),
                     ini.get("objeto_iniciativa"), r.get("edia"), url,
                     json.dumps(sorted(res.issue_areas)), json.dumps(res.matched_terms), res.tier,
                     today, today))
            # Commit each page: a busy day runs to several paced pages, and
            # never hold the write lock across a request (24 October 2026: Chris, 'fix the Ecuador lock issue now').
            conn.commit()
            if not rows or page * PAGE >= total:
                break
            page += 1
        kept += ours
        if failed:
            gaps += 1
            failing += 1
            if failing >= FAILED_DAYS_STOP:
                log("  {0}: {1} days failed in a row; stopping, the rest next run".format(FEED, failing))
                return days, kept, gaps, False
            continue
        failing = 0
        read_mark(conn, "interventions", day, n, ours, today)
        conn.commit()
        days += 1
    return days, kept, gaps, gaps == 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--questions", action="store_true")
    ap.add_argument("--interventions", action="store_true")
    ap.add_argument("--legislature", type=int)
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--recent", type=int, metavar="DAYS",
                    help="with --questions: the weekly step, the newest pages back DAYS days")
    ap.add_argument("--budget-seconds", type=float, default=3600)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    from src.robots_guard import guard
    client = guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    tax = filt.load_taxonomy(TAXONOMY_ES, country="es")
    today = datetime.date.today().isoformat()
    search = Search(client)
    if args.questions:
        if not args.legislature:
            ap.error("--questions needs --legislature")
        if args.recent:
            since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=args.recent)).isoformat()
            n, kept, gaps, done = recent_questions(conn, search, tax, args.legislature, since, today,
                                                   args.budget_seconds)
            what = "newest page(s) of the {0} legislature's written questions, since {1}".format(
                args.legislature, since)
        else:
            n, kept, gaps, done = questions(conn, search, tax, args.legislature, today,
                                            args.budget_seconds)
            what = "page(s) of the {0} legislature's written questions".format(args.legislature)
    elif args.interventions:
        if not (args.since and args.until):
            ap.error("--interventions needs --since and --until")
        n, kept, gaps, done = interventions(conn, search, tax, args.since, args.until, today,
                                            args.budget_seconds)
        what = "day(s) of interventions {0} to {1}".format(args.since, args.until)
    else:
        ap.error("--questions or --interventions")
    print("es-history: {0} {1}, {2} on our ground{3}; {4} gap(s)".format(
        n, what, kept, "" if done else "; the rest next run", gaps))
    conn.close()
    if gaps:
        return 3 if n else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
