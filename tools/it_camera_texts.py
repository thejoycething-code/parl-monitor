#!/usr/bin/env python3
"""Link the Camera's 16th-legislature votes to the committee's article text
(26 December 2026).

A Camera vote on an amendment to "Pdl 2350 e abb.-A" names an article of the
committee's text, which no Senate print we read carries (it_article_votes
status 'not_in_print'). The Camera prints it on documenti.camera.it
(docs/api-notes.md, "Camera, 16th legislature"): the bill's page, tab 2,
names each print's codice; the "-A" print is the committee's text in two
columns (src/it_camera_texts.parse_committee). Its articles are stored as
it_bill_articles print kind 'camera_comm' under the bill's key, and each vote
whose article is there is linked, so the judge reads that article
(src/it_article_texts.texts_for). Every request goes through the guarded
client.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, it_store                                  # noqa: E402
from src import it_article_texts as iat                       # noqa: E402
from src import it_camera_texts as ict                        # noqa: E402
from src.http import FetchError, HttpClient                   # noqa: E402
from src.robots_guard import guard                            # noqa: E402

FEED = "it-camera-texts"
KIND = "camera_comm"
BILL_PAGE = "https://leg16.camera.it/126?tab=2&leg=16&idDocumento={num}"
TEXT = ("https://documenti.camera.it/apps/commonServices/getDocumento.ashx?sezione=lavori&tipoDoc=testo_pdl"
        "&idlegislatura=16&codice={codice}")
HTML = {"Accept": "text/html"}     # the bill's page answers JSON-only clients "format json not implemented yet"


def committee_codice(page, num):
    """The codice of the bill's committee print ("C. 2350-...-A"), or None."""
    t = page.decode("utf-8", "replace") if isinstance(page, (bytes, bytearray)) else str(page or "")
    for m in re.finditer(r"tipoDoc=testo_pdl&(?:amp;)?idlegislatura=16&(?:amp;)?codice=(16PDL\d{7})\"\s+"
                         r"title=\"[^\"]*dell'atto C\.\s*([^\"]+)\"", t):
        name = m.group(2).strip()
        if name.split("-")[0] == str(num) and name.endswith("-A"):
            return m.group(1)
    return None


def pending(conn):
    """{bill_key: [(division_key, article)]} of Camera 16th-legislature votes not in a print."""
    out = {}
    for dk, art, bk in conn.execute(
            "SELECT v.division_key, v.article, d.bill_key FROM it_article_votes v JOIN it_divisions d "
            "USING(division_key) WHERE v.status='not_in_print' AND d.bill_key LIKE '16/C.%' "
            "AND v.division_key LIKE 'camera-%'"):
        out.setdefault(bk, []).append((dk, art))
    return out


def link_bill(conn, client, bill_key, votes, today):
    num = bill_key.split(".", 1)[1]
    page = client.get_bytes(BILL_PAGE.format(num=num), FEED, "bill", archive=False, headers=HTML)
    codice = committee_codice(page, num)
    if not codice:
        return 0, "no committee print"
    url = TEXT.format(codice=codice)
    raw = client.get_bytes(url, FEED, "text", archive=False, headers=HTML)
    _senate, comm = ict.parse_committee(raw)
    for art, heading, text in comm:
        conn.execute(
            "INSERT INTO it_bill_articles (act, print_kind, file_path, article, heading, text, url, first_seen, "
            "last_seen) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(act, print_kind, article) DO UPDATE SET "
            "heading=excluded.heading, text=excluded.text, url=excluded.url, last_seen=excluded.last_seen",
            (bill_key, KIND, codice, art, heading, text, url, today, today))
    have = {a: h for a, h, _ in comm}
    linked = 0
    for dk, art in votes:
        if art not in have:
            continue
        lab = iat.label("camera", KIND, bill_key, art, have[art], "amendment")
        conn.execute("UPDATE it_article_votes SET status='linked', act=?, print_kind=?, label=?, linked_on=? "
                     "WHERE division_key=?", (bill_key, KIND, lab, today, dk))
        linked += 1
    conn.commit()
    return linked, "{0} article(s) from {1}".format(len(comm), codice)


def main(argv=None, client=None, today=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    it_store.ensure_schema(conn)
    today = today or datetime.date.today().isoformat()
    client = client or guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    todo = pending(conn)
    total = 0
    for bk, votes in sorted(todo.items(), key=lambda kv: -len(kv[1])):
        try:
            n, how = link_bill(conn, client, bk, votes, today)
        except FetchError as exc:
            n, how = 0, "not read ({0})".format(str(exc)[-80:])
        total += n
        print("it-camera-texts: {0}: {1} of {2} vote(s) linked; {3}".format(bk, n, len(votes), how))
    print("it-camera-texts: {0} vote(s) linked in {1} bill(s)".format(total, len(todo)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
