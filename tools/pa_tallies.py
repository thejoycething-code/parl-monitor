#!/usr/bin/env python3
"""Panama: the plenary's vote tallies, from its actas on Legispan (20 October
2026, branch gaps-latam).

    python3 tools/pa_tallies.py                     # the weekly read: actas newer than the store's
    python3 tools/pa_tallies.py --days 400          # a deeper first read
    python3 tools/pa_tallies.py --db /tmp/pa.db

THE GAP. Panama stored no votes: the Asamblea votes electronically and
publishes no member positions (docs/panama-scope.md), and segLegis
(sistemas.asamblea.gob.pa) now answers its robots.txt with HTTP 500, read as
"Disallow: /".

THE SOURCE. Legispan, the Asamblea's legislative search
(legispan.asamblea.gob.pa), whose own pages call
/api/search/record?page=N&limit=L&sortKey=publishedAt&sortOrder=desc&type=PLENARY:
one record per plenary acta, newest first, with the acta's FULL TEXT in
`content` (and its PDF on s3-legispan.asamblea.gob.pa, not read). robots.txt
answers the app's page (no rules) and is asked through the guard every run.
The Secretario General reads each electronic tally aloud and the acta prints
it: "Treinta y siete (37) votos a favor, cero (0) en contra, cero (0)
abstención. Ha sido aprobado el tercer debate." The tally is tied to the
Proyecto de Ley the acta names last before it (and the debate named), then
to pa_bills (term 2024-2029) by that number: a tally the acta names no
proyecto for is stored without one, never guessed.

Measured on 20 October 2026: 7,119 plenary actas on Legispan; 2025: 144
actas, 282 tallies; 2026: 76 actas to 31 August, 232 tallies; actas appear
about seven weeks after the sitting. Member names are printed only for the
1 July elections of officers (votación nominal), not stored here.

COST. Records of 20 a page (about 3 MB a page: each carries its whole
transcript), read newest first until an acta a month older than the newest stored (or
the --days window on a first read). Not archived: the acta's text is the
record and its id the provenance.

COMMITTEES (13 November 2026). The same search with type=COMMISSION
returns the committees' actas (6,307 on 13 November 2026; the newest, of 21
October, three weeks after the sitting), full text in `content` and the
committee in `Commission.commission`. A committee votes by show of hands and
the Secretaria reads the count without the plenary's parentheses: "Con 7
votos a favor, 0 en contra, 0 abstenciones, ha sido aprobado" (the OCR
sometimes prints the 0 as a letter O). Only the bill-level motions are kept:
the question the chair puts just before the count ("¿Quieren los
comisionados que el Anteproyecto de Ley 189 sea prohijado?") must speak of
prohijamiento or of a debate; the article-by-article votes of a first debate
("¿Artículo 1, modificado?") and procedural votes (a subcommittee, the order
of the day) are left out. While segLegis was out of reach (12 October to 13
November 2026) these were the only record of bills moving in committee, and
they carry the committee's own count, which segLegis never had.

ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3: stored what it could
and recorded gaps.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pa_store  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "pa-tallies"
API = ("https://legispan.asamblea.gob.pa/api/search/record?page={0}&limit={1}"
       "&sortKey=publishedAt&sortOrder=desc&type={2}")
KINDS = ("PLENARY", "COMMISSION")
LIMIT = 20
MAX_PAGES = 15
DAYS = 120
OVERLAP = 30
TERM = "2024-2029"
TIMEOUT = 150

WS = re.compile(r"\s+")
FAVOR = re.compile(r"\((\d{1,2})\)\s*votos?\s+a\s+favor", re.I)
CONTRA = re.compile(r"\((\d{1,2})\)\s*(?:votos?\s+)?en\s+contra", re.I)
ABST = re.compile(r"\((\d{1,2})\)\s*(?:votos?\s+(?:de\s+)?)?abstenci", re.I)
BILL = re.compile(r"Proyecto\s+de\s+Ley\s+(?:N\.?\s*[oº°]\.?\s*)?(\d{1,4})", re.I)
STAGE = re.compile(r"(primer|segundo|tercer)\s+debate", re.I)
# Committee counts: "Con 7 votos a favor, 0 en contra y 1 abstención", "Son 7
# votos a favor"; the OCR reads a 0 as O now and then.
# Until 14 December 2026 only "Con|Son 7 votos a favor" was read; the actas also
# print "Tenemos 12 votos a favor, cero en contra" and "Cinco votos a favor, uno
# en contra".
WORDS = {w: i for i, w in enumerate("cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece "
                                    "catorce quince".split())}
WORDS["un"] = 1
C_NUM = r"(\d{1,2}|[Oo]|" + "|".join(sorted(WORDS, key=len, reverse=True)) + ")"
C_FAVOR = re.compile(r"\b" + C_NUM + r"\s+votos?\s+a\s+favor", re.I)
C_CONTRA = re.compile(r"\b" + C_NUM + r"\s+(?:votos?\s+)?en\s+contra", re.I)
C_ABST = re.compile(r"\b" + C_NUM + r"\s+(?:votos?\s+(?:de\s+)?)?abstenci", re.I)
C_BILL = re.compile(r"\b(Anteproyecto|Proyecto)\s+(?:de\s+Ley\s+)?(?:N\.?\s*[oº°]\.?\s*)?(\d{1,4})", re.I)
QUESTION = re.compile(r"¿([^?¿]{3,600})\?")


def tallies(content):
    """[{favor, contra, abstencion, proyecto, stage, snippet}] in the acta's order."""
    t = WS.sub(" ", content or "")
    out = []
    for m in FAVOR.finditer(t):
        after = t[m.end():m.end() + 160]
        nxt = FAVOR.search(after)
        if nxt:
            after = after[:nxt.start()]
        con, abst = CONTRA.search(after), ABST.search(after)
        before = t[max(0, m.start() - 3000):m.start()]
        bills = BILL.findall(before)
        stages = STAGE.findall(before[-1500:])
        out.append({"favor": int(m.group(1)), "contra": int(con.group(1)) if con else None,
                    "abstencion": int(abst.group(1)) if abst else None,
                    "proyecto": int(bills[-1]) if bills else None,
                    "stage": stages[-1].lower() if stages else None,
                    "snippet": t[max(0, m.start() - 160):m.end() + 120]})
    return out


def _c_int(value):
    value = value.lower()
    return 0 if value == "o" else WORDS[value] if value in WORDS else int(value)


def motion_of(question):
    """'prohijamiento', 'primer debate', 'segundo debate' or None (an
    article, a subcommittee, the order of the day: not a bill-level vote)."""
    # The bill's title, between « », may itself speak of articles or debates.
    q = re.sub(r"«[^»]*»?", " ", question or "").lower()
    if re.search(r"\bart[ií]culo", q):
        return None
    if "prohij" in q:
        return "prohijamiento"
    m = STAGE.search(q)
    return "{0} debate".format(m.group(1).lower()) if m else None


def committee_tallies(content):
    """A committee acta's bill-level tallies, in order:
    [{favor, contra, abstencion, proyecto, anteproyecto, motion, stage, bill_title, snippet}]."""
    t = WS.sub(" ", content or "")
    out = []
    for m in C_FAVOR.finditer(t):
        before = t[max(0, m.start() - 700):m.start()]
        qs = list(QUESTION.finditer(before))
        # The question is this count's only while no other count stands between.
        if not qs or C_FAVOR.search(before[qs[-1].end():]):
            continue
        question = qs[-1].group(1)
        motion = motion_of(question)
        if not motion:
            continue
        bills = C_BILL.findall(question) or C_BILL.findall(t[max(0, m.start() - 3000):m.start()])
        if not bills:
            continue
        kind, number = bills[-1][0].lower(), int(bills[-1][1])
        after = t[m.end():m.end() + 120]
        nxt = C_FAVOR.search(after)
        if nxt:
            after = after[:nxt.start()]
        con, abst = C_CONTRA.search(after), C_ABST.search(after)
        # The bill's title, the first «...» after a mention of its number.
        title = None
        tm = re.search(r"{0}\s+(?:de\s+Ley\s+)?(?:N\.?\s*[oº°]\.?\s*)?{1}\b[^«]{{0,40}}«([^»]{{5,600}})»".format(
            "Anteproyecto" if kind == "anteproyecto" else "Proyecto", number), t, re.I)
        if tm:
            title = tm.group(1).strip()
        out.append({"favor": _c_int(m.group(1)),
                    "contra": _c_int(con.group(1)) if con else None,
                    "abstencion": _c_int(abst.group(1)) if abst else None,
                    "proyecto": number if kind == "proyecto" else None,
                    "anteproyecto": number if kind == "anteproyecto" else None,
                    "motion": motion,
                    "stage": motion.split()[0] if motion.endswith("debate") else None,
                    "bill_title": title,
                    "snippet": t[max(0, m.start() - 200):m.end() + 100]})
    return out


def records(reply, kind="PLENARY"):
    """[(id, title, date, pdf, content, body)] from a search reply; body is
    None for the plenary, the committee's name for a committee acta."""
    out = []
    for row in (reply or {}).get("data") or []:
        o = row.get("original") or {}
        if o.get("id") and o.get("type") == kind:
            body = None
            if kind == "COMMISSION":
                body = ((o.get("Commission") or {}).get("commission") or "").strip() or "COMISION"
            out.append((o["id"], o.get("title"), (o.get("publishedAt") or "")[:10] or None,
                        o.get("recordUrl"), o.get("content") or "", body))
    return out


def term_of(date):
    """The Asamblea's five-year term an acta of this date sits in ("2024-2029"):
    each term opens on 1 July of 2004, 2009, 2014, 2019, 2024 ... A bill's
    number restarts each term, so a tally joins only a bill of its own term."""
    if not date:
        return TERM
    y, md = int(date[:4]), date[5:10]
    start = y - ((y - 2004) % 5)
    if start == y and md < "07-01":
        start -= 5
    return "{0}-{1}".format(start, start + 5)


def _ficha(conn, column, number, term=TERM):
    if not number:
        return None
    hit = conn.execute("SELECT ficha FROM pa_bills WHERE term=? AND {0}=?".format(column),
                       (term, number)).fetchall()
    return hit[0][0] if len(hit) == 1 else None


def store(conn, rec, today):
    acta_id, title, date, pdf, content, body = rec
    got = committee_tallies(content) if body else tallies(content)
    for i, t in enumerate(got, 1):
        term = term_of(date)
        ficha = (_ficha(conn, "proyecto", t["proyecto"], term)
                 or _ficha(conn, "anteproyecto", t.get("anteproyecto"), term))
        conn.execute(
            "INSERT INTO pa_tallies (acta_id, seq, acta, date, favor, contra, abstencion, proyecto, stage, "
            "ficha, snippet, url, first_seen, last_seen, body, anteproyecto, motion, bill_title) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(acta_id, seq) DO UPDATE SET favor=excluded.favor, contra=excluded.contra, "
            "abstencion=excluded.abstencion, proyecto=excluded.proyecto, stage=excluded.stage, "
            "ficha=excluded.ficha, snippet=excluded.snippet, last_seen=excluded.last_seen, "
            "body=excluded.body, anteproyecto=excluded.anteproyecto, motion=excluded.motion, "
            "bill_title=excluded.bill_title",
            (acta_id, i, title, date, t["favor"], t["contra"], t["abstencion"], t["proyecto"], t["stage"],
             ficha, t["snippet"], pdf, today, today, body, t.get("anteproyecto"), t.get("motion"),
             t.get("bill_title")))
    conn.commit()
    return got


def pull(conn, client, today, days=DAYS, log=print, kinds=KINDS, back_to=None,
         max_pages=MAX_PAGES, deadline=None):
    """(actas read, tallies stored, gaps), over the plenary's actas and then
    the committees'. back_to: a history read down to that date instead of
    the month under the newest stored acta (11 December 2026)."""
    read = stored = gaps = 0
    for kind in kinds:
        r, s, g = pull_kind(conn, client, today, kind, days, log, back_to, max_pages, deadline)
        read, stored, gaps = read + r, stored + s, gaps + g
    return read, stored, gaps


def history_start(conn, kind):
    """The search page a history read resumes on: one under the last page an
    earlier history run read (pa_tallies_read; one page of overlap, as new
    actas push the list down; the upsert is idempotent). With none recorded,
    a page under the count of stored actas of this kind, which are the newest."""
    row = conn.execute("SELECT page FROM pa_tallies_read WHERE kind=?", (kind,)).fetchone()
    if row:
        return max(1, row[0] - 1)
    n = conn.execute("SELECT COUNT(DISTINCT acta_id) FROM pa_tallies WHERE body IS {0} NULL".format(
        "" if kind == "PLENARY" else "NOT")).fetchone()[0]
    return max(1, n // LIMIT)


def mark_read(conn, kind, page, oldest, today, ended=False):
    conn.execute("INSERT INTO pa_tallies_read (kind, page, oldest, ended, read_at) VALUES (?,?,?,?,?) "
                 "ON CONFLICT(kind) DO UPDATE SET page=excluded.page, oldest=excluded.oldest, "
                 "ended=excluded.ended, read_at=excluded.read_at",
                 (kind, page, oldest, 1 if ended else 0, today))
    conn.commit()


def pull_kind(conn, client, today, kind="PLENARY", days=DAYS, log=print, back_to=None,
              max_pages=MAX_PAGES, deadline=None):
    label = "plenary" if kind == "PLENARY" else "committee"
    # Re-read a month under the newest stored acta of this kind: an acta
    # published late for an earlier sitting is still met (the upsert is
    # idempotent). Committee actas are tracked apart: the plenary's newest
    # date says nothing of the committees' (13 November 2026).
    newest = conn.execute("SELECT MAX(date) FROM pa_tallies WHERE body IS {0} NULL".format(
        "" if kind == "PLENARY" else "NOT")).fetchone()[0]
    stop = ((datetime.date.fromisoformat(newest) - datetime.timedelta(days=OVERLAP)).isoformat() if newest
            else (datetime.date.fromisoformat(today) - datetime.timedelta(days=days)).isoformat())
    first = 1
    if back_to:
        stop, first = back_to, history_start(conn, kind)
    read = stored = gaps = 0
    for page in range(first, first + max_pages):
        if deadline and time.time() > deadline:
            log("  [tallies] {0}: clock ran out before page {1}; the next run resumes".format(label, page))
            db.record_gap(conn, FEED, "Legispan {0} history: clock ran out at page {1}".format(label, page), today)
            return read, stored, gaps + 1
        try:
            reply = client.get_json(API.format(page, LIMIT, kind), FEED, "{0}-p{1}".format(label, page),
                                    archive=False, timeout=TIMEOUT)
        except (FetchError, ValueError) as exc:
            db.record_gap(conn, FEED, "Legispan {0} actas page {1} unreadable: {2}".format(
                label, page, str(exc)[:120]), today)
            return read, stored, gaps + 1
        recs = records(reply, kind)
        if not recs:
            if back_to and page > 1:
                mark_read(conn, kind, page, None, today, ended=True)
            if page == 1:
                db.record_gap(conn, FEED, "Legispan answered with no {0} acta".format(label), today)
                gaps += 1
            break
        for rec in recs:
            if rec[2] and rec[2] < stop:
                continue
            got = store(conn, rec, today)
            read += 1
            stored += len(got)
            if got:
                log("  [tallies] {0} {1}: {2} tally(ies)".format(rec[1], rec[2], len(got)))
        oldest = min((r[2] or "") for r in recs)
        if back_to:
            mark_read(conn, kind, page, oldest or None, today, ended=oldest < stop)
        if oldest < stop:
            break
    else:
        if back_to:
            log("  [tallies] {0}: {1} pages read, older actas remain; the next run resumes".format(
                label, max_pages))
            db.record_gap(conn, FEED, "Legispan {0} history: page cap reached".format(label), today)
            gaps += 1
    return read, stored, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--days", type=int, default=DAYS, help="first read: actas this many days back")
    ap.add_argument("--back-to", help="history: read the actas down to this date (YYYY-MM-DD), "
                    "resuming under those already stored")
    ap.add_argument("--restart", action="store_true", help="with --back-to: the committees' actas again "
                    "from the first page (after a change to how their counts are read)")
    ap.add_argument("--max-pages", type=int, default=MAX_PAGES, help="search pages per kind (default %(default)s)")
    ap.add_argument("--budget-seconds", type=int, default=0, help="stop asking after this long (0: no clock)")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    pa_store.ensure_schema(conn)
    client = guard(HttpClient(raw_dir=args.raw_dir), FEED)
    deadline = time.time() + args.budget_seconds if args.budget_seconds else None
    kinds = KINDS
    if args.restart and args.back_to:
        kinds = ("COMMISSION",)
        mark_read(conn, "COMMISSION", 1, None, today)
    read, stored, gaps = pull(conn, client, today, args.days, back_to=args.back_to, kinds=kinds,
                              max_pages=args.max_pages, deadline=deadline)
    print("pa-tallies: {0} acta(s) read, {1} tally(ies) stored, {2} gap(s).".format(read, stored, gaps))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
