"""Read the Assembly's Marshalled Lists of Amendments into ni_marshalled.

    python3 tools/ni_marshalled.py              # crawl every mandate, read lists not yet held
    python3 tools/ni_marshalled.py --mandate 2022-2027
    python3 tools/ni_marshalled.py --budget-seconds 3000

Why and how: src/ingest/ni_marshalled.py. tools/ni_classify.py reads the table
offline for a division whose Hansard gave no wording, so run this before it.
A list page already held is never fetched again (a Marshalled List does not
change once its sitting has passed). Exit 3 when a page could not be read.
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

from src import db, prov_fetch  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import ni_marshalled as nm  # noqa: E402

FEED = "ni-marshalled"
MAX_DEPTH = 3
MAX_PAGES = 1500
# A Bill's own documents (notices of amendments, grouping lists, reports): never
# a page that lists Bills or Marshalled Lists, so never fetched.
DOCUMENT = re.compile(r"notice|grouping|withdraw|amendments-tabled|explanatory|report|consultation|"
                      r"as-introduced|as-amended|letter|briefing|minutes|evidence|stage|annotated", re.I)


def crawl(client, root, held, deadline, log=print):
    """BFS under one mandate's legislation pages -> list-page paths not yet held."""
    queue, seen, found, unread = [(root, 0)], {root}, [], 0
    pdfs = {}
    while queue and time.time() < deadline and len(seen) < MAX_PAGES:
        path, depth = queue.pop(0)
        try:
            page = client.get_text(nm.BASE + path, FEED, "page", archive=False)
        except FetchError as exc:
            log("  [gap] {0}: {1}".format(path, exc.cause))
            unread += 1
            continue
        bill = nm.bill_name(page)
        for url, stage, sitting in nm.pdf_lists(page):
            if url not in held and url not in pdfs and bill:
                pdfs[url] = (bill, stage, sitting)
        for p in nm.links(page, root):
            if p in seen:
                continue
            seen.add(p)
            if nm.is_list(p):
                if p not in held:
                    found.append(p)
            elif depth + 1 <= MAX_DEPTH and not p.endswith((".pdf/", ".doc/", ".docx/")) \
                    and not DOCUMENT.search(p.rstrip("/").rsplit("/", 1)[-1]):
                queue.append((p, depth + 1))
    return found, pdfs, unread


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mandate")
    ap.add_argument("--budget-seconds", type=int, default=3000)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    deadline = time.time() + args.budget_seconds
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    now = datetime.datetime.now().isoformat(timespec="seconds")
    held = {r[0] for r in conn.execute("SELECT DISTINCT url FROM ni_marshalled")}
    held = held | {u.replace(nm.BASE, "") for u in held}
    roots = [r for r in nm.ROOTS if not args.mandate or args.mandate in r]
    unread = stored = 0
    for root in roots:
        found, pdfs, bad = crawl(client, root, held, deadline)
        unread += bad
        print("{0}: {1} new list page(s), {2} PDF list(s)".format(root, len(found), len(pdfs)))
        for url, (bill, stage, sitting) in pdfs.items():
            if time.time() > deadline:
                break
            try:
                text = prov_fetch.pdf_text(client.get_bytes(url, FEED, "pdf"), joiner="\n")
            except (FetchError, prov_fetch.Unreadable) as exc:
                db.record_gaps(conn, FEED, ["{0}: {1}".format(url, getattr(exc, "cause", None) or exc)])
                unread += 1
                continue
            amds = nm.parse_pdf_text(text)
            if not amds:
                db.record_gaps(conn, FEED, ["{0}: no amendments read".format(url)])
                unread += 1
                continue
            for n, wording in amds.items():
                conn.execute(
                    "INSERT OR REPLACE INTO ni_marshalled (url, amendment_no, bill, stage, sitting, text, "
                    "captured_at) VALUES (?,?,?,?,?,?,?)",
                    (url, n, bill, stage, sitting.isoformat() if sitting else None, wording, now))
            stored += 1
            conn.commit()
        for path in found:
            if time.time() > deadline:
                print("  [gap] out of time; the rest next run")
                unread += 1
                break
            try:
                page = client.get_text(nm.BASE + path, FEED, "list")
            except FetchError as exc:
                db.record_gaps(conn, FEED, ["{0}: {1}".format(path, exc.cause)])
                unread += 1
                continue
            ml = nm.parse_list(page)
            if ml is None or not ml.amendments:
                print("  [gap] {0}: no amendments read".format(path))
                db.record_gaps(conn, FEED, ["{0}: no amendments read".format(path)])
                unread += 1
                continue
            for n, text in ml.amendments.items():
                conn.execute(
                    "INSERT OR REPLACE INTO ni_marshalled (url, amendment_no, bill, stage, sitting, text, "
                    "captured_at) VALUES (?,?,?,?,?,?,?)",
                    (nm.BASE + path, n, ml.bill, ml.stage,
                     ml.sitting.isoformat() if ml.sitting else None, text, now))
            stored += 1
            conn.commit()
    print("{0} Marshalled List(s) stored; {1} unread".format(stored, unread))
    return 3 if unread else 0


if __name__ == "__main__":
    sys.exit(main())
