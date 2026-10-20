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

ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3: stored what it could
and recorded gaps.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pa_store  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "pa-tallies"
API = ("https://legispan.asamblea.gob.pa/api/search/record?page={0}&limit={1}"
       "&sortKey=publishedAt&sortOrder=desc&type=PLENARY")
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


def records(reply):
    """[(id, title, date, pdf, content)] from a search reply."""
    out = []
    for row in (reply or {}).get("data") or []:
        o = row.get("original") or {}
        if o.get("id") and o.get("type") == "PLENARY":
            out.append((o["id"], o.get("title"), (o.get("publishedAt") or "")[:10] or None,
                        o.get("recordUrl"), o.get("content") or ""))
    return out


def store(conn, rec, today):
    acta_id, title, date, pdf, content = rec
    got = tallies(content)
    for i, t in enumerate(got, 1):
        ficha = None
        if t["proyecto"]:
            hit = conn.execute("SELECT ficha FROM pa_bills WHERE term=? AND proyecto=?",
                               (TERM, t["proyecto"])).fetchall()
            ficha = hit[0][0] if len(hit) == 1 else None
        conn.execute(
            "INSERT INTO pa_tallies (acta_id, seq, acta, date, favor, contra, abstencion, proyecto, stage, "
            "ficha, snippet, url, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(acta_id, seq) DO UPDATE SET favor=excluded.favor, contra=excluded.contra, "
            "abstencion=excluded.abstencion, proyecto=excluded.proyecto, stage=excluded.stage, "
            "ficha=excluded.ficha, snippet=excluded.snippet, last_seen=excluded.last_seen",
            (acta_id, i, title, date, t["favor"], t["contra"], t["abstencion"], t["proyecto"], t["stage"],
             ficha, t["snippet"], pdf, today, today))
    conn.commit()
    return got


def pull(conn, client, today, days=DAYS, log=print):
    """(actas read, tallies stored, gaps)."""
    # Re-read a month under the newest stored acta: an acta published late for
    # an earlier sitting is still met (the upsert is idempotent).
    newest = conn.execute("SELECT MAX(date) FROM pa_tallies").fetchone()[0]
    stop = ((datetime.date.fromisoformat(newest) - datetime.timedelta(days=OVERLAP)).isoformat() if newest
            else (datetime.date.fromisoformat(today) - datetime.timedelta(days=days)).isoformat())
    read = stored = gaps = 0
    for page in range(1, MAX_PAGES + 1):
        try:
            reply = client.get_json(API.format(page, LIMIT), FEED, "plenary-p{0}".format(page),
                                    archive=False, timeout=TIMEOUT)
        except (FetchError, ValueError) as exc:
            db.record_gap(conn, FEED, "Legispan plenary actas page {0} unreadable: {1}".format(
                page, str(exc)[:120]), today)
            return read, stored, gaps + 1
        recs = records(reply)
        if not recs:
            if page == 1:
                db.record_gap(conn, FEED, "Legispan answered with no plenary acta", today)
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
        if min((r[2] or "") for r in recs) < stop:
            break
    return read, stored, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--days", type=int, default=DAYS, help="first read: actas this many days back")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    pa_store.ensure_schema(conn)
    client = guard(HttpClient(raw_dir=args.raw_dir), FEED)
    read, stored, gaps = pull(conn, client, today, args.days)
    print("pa-tallies: {0} acta(s) read, {1} tally(ies) stored, {2} gap(s).".format(read, stored, gaps))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
