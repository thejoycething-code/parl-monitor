#!/usr/bin/env python3
"""Slovakia: the Národná rada's plenary speeches of 2001 to 2024 from SloPal,
a published corpus (23 October 2026: Chris, 'Try everything here now').

    python3 tools/sk_slopal.py --since 2010-01-01 --budget-seconds 3000
    python3 tools/sk_slopal.py --dry-run --pages 5        # count, store nothing
    python3 tools/sk_slopal.py --status                   # pages read, offline
    python3 tools/sk_slopal.py --full                     # read every page again

WHY A CORPUS. The NR SR's own debate record (tools/sk_chamber.py) is under
www.nrsr.sk/web/, which the Kancelária NR SR does not let programs read
since 21 October 2026 (src/robots_guard.OWNER_SCOPES: /opendata/ only). The
transcripts' archive, the "Spoločná česko-slovenská digitálna parlamentná
knižnica", is ALSO on that host: www.psp.cz/eknih/ (the Czech Chamber's
side of the joint library) holds the NR SR's stenoprotocols of terms 2 to 4
(1998-2010) only, and links every later term, the current 9th included, to
www.nrsr.sk/dl/ (asked 23 October 2026, docs/slovakia-scope.md). So there is
no current-term reader: the 9th term's speeches stay a gap.

SloPal (huggingface.co/datasets/NaiveNeuron/SloPal; arXiv 2509.19270) is a
corpus its authors built from that library's .docx transcripts before our
scope began: 330,183 speaker-segmented speeches of 2001 to 2024, licensed
CC BY 4.0. It is read from Hugging Face, never from nrsr.sk, and every row
carries the credit "SloPal / NaiveNeuron, CC BY 4.0".

THE SOURCE. Hugging Face's documented dataset-viewer API (robots.txt: none on
datasets-server.huggingface.co; Allow: / on huggingface.co):

    https://datasets-server.huggingface.co/rows?dataset=NaiveNeuron/SloPal
        &config=default&split=train&offset=<n>&length=100

100 rows a request (about 170 KB of JSON), the corpus in its stored order,
which is not by date. So a run reads pages in offset order, keeps the
speeches dated in --since..--until, and resumes from the pages already read
(sk_record_reads, feed 'slopal', one row a page: 'slopal/<offset>'). The
whole corpus is 3,302 pages: about four hours at the 3-second pace, so the
history backfill drains it over several runs. The parquet files (2 x 144 MB)
are not read: the repo is stdlib-first and has no parquet reader. The pages
are not archived to data/raw (575 MB); the provenance is the offset and the
dataset revision, kept in each read's version ('<sha12>').

WHAT IS STORED: only speeches on our ground (taxonomy-sk over the speech),
in sk_speeches, the table the stance pass and the edition read, beside the
debate record's own rows (speech_id 'slopal/<id>', so the two never clash;
SloPal ends in 2024 and the debate record began in September 2026). The
chair's procedural lines ((pod)predseda NR SR, under PROCEDURAL_CHARS) are
not stored, as tools/sk_chamber.py leaves out "Vstup predsedajúceho". The
speaker is matched to the Slovak roster (sk_members, PoslanecID) on
surname and first name, and their club in that term comes from the
length-of-service rows (ms_periods, 'sk-terms'); a minister or guest who
never sat keeps no id.

ONLY NEW PAGES (27 October 2026: Chris approved the follow-up to #486). The
corpus has no date order and the dataset-viewer's /rows cannot sort, so
the reader keeps a cursor instead: the pages already read (one
sk_record_reads row each, as before) and an END MARK, doc_id 'slopal/end',
version the dataset revision read to its end, segments its row count. A
run first asks the dataset card for the revision (and the licence); when
the end mark has that revision and every page below it is read, the run
asks for no page at all ("nothing new"). A new revision is read on from the
first page not read (rows a revision adds come at the end); an empty page
past the end is never recorded as read, so the end of one revision is not
mistaken for a read page of the next. To read every page again (a revision
that reorders the corpus, a taxonomy change best taken from the source):
--full, or SK_SLOPAL_FULL=1 in the environment (the history backfill's
period passes the environment through); stored speeches are refreshed in
place (same speech_id) and pages re-marked.

PERMANENT GAPS (27 October 2026, the same follow-up). A speech whose
transcript the dataset-viewer API sends truncated is the source's own gap
(the same revision sends it truncated again): permanent. A page that could
not be fetched is transient. A run that reached the corpus's end with only
permanent gaps ends on src/history_backfill.permanent_line(), so the
backfill marks the period done with the gaps on record.

ONE SPEECH, TWO CORPORA (27 October 2026). SVKCorp (tools/sk_svkcorp.py,
Zenodo, CC BY 4.0) holds most of the same speeches of 2010 to 2023; a
speech whose SVKCorp copy is already stored (src/sk_store.stored_copy: same
day, same words) is not stored again, and SVKCorp asks the same of SloPal.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from urllib.parse import urlencode

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402
from src import history_backfill as hb  # noqa: E402
from src import sk_store  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "sk"
FEED = "sk-slopal"
DATASET = "NaiveNeuron/SloPal"
HOST = "datasets-server.huggingface.co"
ROWS = "https://datasets-server.huggingface.co/rows?"
INFO = "https://huggingface.co/api/datasets/NaiveNeuron/SloPal"
PAGE = 100
PACE_S = 3.0
CREDIT = "SloPal / NaiveNeuron, CC BY 4.0"
DATASET_URL = "https://huggingface.co/datasets/NaiveNeuron/SloPal"
PROCEDURAL_CHARS = 600
# The NR SR's electoral terms (www.nrsr.sk open data General/ParliamentaryTerms,
# as tools/sk_rollcalls.py and src/history_plans.py date them).
TERMS = ((9, "2023-10-25"), (8, "2020-03-20"), (7, "2016-03-23"), (6, "2012-04-04"),
         (5, "2010-07-08"), (4, "2006-07-04"), (3, "2002-10-15"), (2, "1998-10-29"),
         (1, "1994-11-23"))
END = "slopal/end"
FULL_ENV = "SK_SLOPAL_FULL"
CHAIR = re.compile(r"^(pod)?predsed(a|níčka)\s+(NR|N|Národnej rady)\s*S", re.I)


def term_of(date):
    for term, start in TERMS:
        if date >= start:
            return term
    return None


def rows_url(offset, length=PAGE):
    return ROWS + urlencode({"dataset": DATASET, "config": "default", "split": "train",
                             "offset": offset, "length": length})


def parse_rows(payload):
    """The page's speeches as dicts, and the corpus's total row count."""
    out = []
    for item in (payload or {}).get("rows") or []:
        r = item.get("row") or {}
        date = str(r.get("snapshot") or "")[:10]
        if not re.match(r"\d{4}-\d{2}-\d{2}$", date):
            continue
        out.append({"id": r.get("id"), "date": date, "session": r.get("session_num"),
                    "session_name": (r.get("session_name") or "").strip(),
                    "segment": r.get("segment_num"),
                    "speaker": (r.get("speaker") or "").strip(),
                    "first": (r.get("first_name") or "").strip(),
                    "last": (r.get("last_name") or "").strip(),
                    "role": (r.get("role") or "").strip(),
                    "text": (r.get("transcript") or "").strip(),
                    "truncated": "transcript" in (item.get("truncated_cells") or [])})
    return out, (payload or {}).get("num_rows_total")


def is_chair(row):
    """The presiding officer's procedural line: a (vice-)president of the NR SR
    with a short contribution. A vice-president who speaks at length in the
    debate is kept, as tools/sk_chamber.py keeps them."""
    return bool(CHAIR.match(row["role"] or "")) and len(row["text"]) < PROCEDURAL_CHARS


def display_name(row):
    if row["last"] and row["first"]:
        return "{0}, {1}".format(row["last"], row["first"])
    return row["speaker"].split(",")[0].strip() if row["speaker"] else None


def role_of(role):
    r = (role or "").lower()
    if not r or ("poslan" in r and "európsk" not in r) or CHAIR.match(r):
        return "member"
    return role


def _key(name):
    from src.noise import fold
    return " ".join(fold(name or "").lower().replace(",", " ").split())


def roster(conn):
    """({folded 'surname first': PoslanecID or None when shared}, {(mp_id, term): club})."""
    names = {}
    try:
        for mp_id, name, first, last in conn.execute(
                "SELECT mp_id, name, first_name, last_name FROM sk_members"):
            k = _key("{0} {1}".format(last, first) if last and first else name)
            if not k:
                continue
            names[k] = None if k in names and names[k] != str(mp_id) else str(mp_id)
    except Exception:                               # noqa: BLE001 - no roster yet
        pass
    clubs = {}
    try:
        for key, term, grp in conn.execute(
                "SELECT member_key, term, grp FROM ms_periods WHERE cc='sk' AND grp IS NOT NULL"):
            if key and term and grp not in ("", "-"):
                clubs[(str(key), str(term))] = grp
    except Exception:                               # noqa: BLE001 - no service rows yet
        pass
    return names, clubs


def record(row, names, clubs, title_areas):
    term = term_of(row["date"])
    mp = names.get(_key("{0} {1}".format(row["last"], row["first"])))
    label = "{0}. schôdza NR SR ({1} volebné obdobie), {2}".format(
        row["session"] or "?", term or "?", row["session_name"] or "rozprava")
    return {"speech_id": "slopal/{0}".format(row["id"]),
            "doc_id": "slopal/{0}/{1}/{2}".format(term, row["session"], row["date"]),
            "date": row["date"], "chamber": None,
            "debate_id": cs.short_id("slopal", term, row["session"], row["date"]),
            "debate": "{0} [{1}]".format(label, CREDIT),
            "speaker": display_name(row), "party": clubs.get((mp, str(term))) if mp else None,
            "role": role_of(row["role"]), "person_id": mp, "text": row["text"],
            "url": DATASET_URL, "title_areas": title_areas}


def done_offsets(conn):
    """The offsets of the pages read: rows with speeches in them (an empty
    page past the corpus's end, as runs before 27 October 2026 recorded it,
    does not count: a later revision may fill it)."""
    out = set()
    try:
        rows = conn.execute("SELECT doc_id FROM sk_record_reads WHERE feed = 'slopal' AND "
                            "status = 'read' AND segments > 0").fetchall()
    except Exception:                               # noqa: BLE001
        return out
    for (doc_id,) in rows:
        tail = doc_id.split("/", 1)[1]
        if tail.isdigit():
            out.add(int(tail))
    return out


def end_mark(conn):
    """(revision, rows) the corpus was last read to its end at, or None."""
    try:
        row = conn.execute("SELECT version, segments FROM sk_record_reads WHERE doc_id = ?",
                           (END,)).fetchone()
    except Exception:                               # noqa: BLE001
        return None
    return (row[0], row[1]) if row else None


def full_reread(flag=False, env=None):
    """--full, or SK_SLOPAL_FULL=1: read every page again."""
    env = os.environ if env is None else env
    return bool(flag) or env.get(FULL_ENV, "").strip().lower() in ("1", "true", "yes")


def nothing_new(conn, sha, done=None):
    """True when the corpus was read to its end at revision `sha` and every
    page below that end is read: no page needs asking."""
    mark = end_mark(conn)
    if not sha or not mark or mark[0] != sha or mark[1] is None:
        return False
    done = done_offsets(conn) if done is None else done
    return all(o in done for o in range(0, mark[1], PAGE))


def revision(client):
    try:
        info = client.get_json(INFO, FEED, "slopal-info", archive=False)
        return (info.get("sha") or "")[:12] or None, \
            "cc-by-4.0" in (info.get("tags") or []) or \
            "license:cc-by-4.0" in (info.get("tags") or [])
    except (FetchError, ValueError, AttributeError) as exc:
        raise FetchError(INFO, FEED, "slopal-info", 1,
                         "dataset card unreadable: {0}".format(str(exc)[:100]))


def run_pages(run, since, until, max_pages=None, total=None, sha=None, full=False):
    """Read the pages not read yet (every page with full=True), in offset
    order, until the budget, the page cap or the corpus's end. Returns
    (pages read, rows kept in window, the corpus's rows, at_end): at_end
    when the corpus was read to its end (recorded as the END mark), or had
    been at this revision already (nothing asked)."""
    done = set() if full else done_offsets(run.conn)
    if not full and nothing_new(run.conn, sha, done):
        return 0, 0, end_mark(run.conn)[1], True
    names, clubs = roster(run.conn)
    title = cs.classify_title(run.taxes, "")
    offset, pages, kept, at_end = 0, 0, 0, False
    while True:
        if total is not None and offset >= total:
            at_end = True
            break
        if offset in done:
            offset += PAGE
            continue
        if max_pages is not None and pages >= max_pages:
            break
        if run.out_of_time("SloPal pages", pages):
            break
        try:
            payload = run.client.get_json(rows_url(offset), FEED, "slopal-{0}".format(offset),
                                          timeout=90, archive=False)
        except FetchError as exc:
            run.gap("SloPal page at offset {0} unreadable: {1}".format(offset, str(exc)[:100]))
            break
        rows, n_total = parse_rows(payload)
        total = total or n_total
        if not rows:
            at_end = True                           # past the end: not a page read
            break
        pages += 1
        matched = chars = 0
        for row in rows:
            if row["truncated"]:
                # The API sends this cell truncated every time: the source's own.
                run.gap("SloPal speech {0} came truncated; not classified".format(row["id"]),
                        permanent=True)
                continue
            if not (since <= row["date"] <= until) or is_chair(row) or not row["text"]:
                continue
            kept += 1
            chars += len(row["text"])
            m = cs.classify_speech(run.taxes, row["text"], title)
            if not m:
                continue
            matched += 1
            if sk_store.stored_copy(run.conn, row["date"], row["text"], "svkcorp/"):
                # The same speech from SVKCorp (tools/sk_svkcorp.py) is stored.
                continue
            run.speech(record(row, names, clubs, title.areas), m)
        run.read("slopal/{0}".format(offset), "slopal", None, sha, len(rows), matched, chars)
        offset += PAGE
    if at_end and not run.dry_run:
        cs.mark_read(run.conn, CC, END, "slopal", None, sha, total if total is not None
                     else offset, 0, 0, run.today, status="end")
        run.conn.commit()
    return pages, kept, total, at_end


def status(conn, log=print):
    n, rows, matched = conn.execute(
        "SELECT COUNT(*), COALESCE(SUM(segments), 0), COALESCE(SUM(matched), 0) "
        "FROM sk_record_reads WHERE feed = 'slopal' AND doc_id != ?", (END,)).fetchone()
    stored = conn.execute("SELECT COUNT(*), MIN(date), MAX(date) FROM sk_speeches "
                          "WHERE speech_id LIKE 'slopal/%'").fetchone()
    log("sk-slopal: {0} page(s) read ({1} speeches in them, {2} on our ground when read); "
        "{3} stored, {4} to {5}".format(n, rows, matched, stored[0], stored[1] or "-",
                                        stored[2] or "-"))
    mark = end_mark(conn)
    log("sk-slopal: " + ("read to its end ({1} rows) at revision {0}".format(*mark) if mark
                         else "not yet read to its end"))


def main(argv=None):
    from src import db, drain
    from src.http import HttpClient
    from src.robots_guard import guard
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--since", default="2010-01-01")
    ap.add_argument("--until", default="2024-12-31")
    ap.add_argument("--pages", type=int, help="at most this many pages this run")
    ap.add_argument("--budget-seconds", type=float, default=1800.0)
    ap.add_argument("--dry-run", action="store_true", help="fetch and count; store nothing")
    ap.add_argument("--status", action="store_true", help="what has been read, offline")
    ap.add_argument("--full", action="store_true",
                    help="read every page again, not only the new ones (or {0}=1)".format(FULL_ENV))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    cs.ensure_schema(conn, ("sk",))
    if args.status:
        status(conn)
        return 0
    today = datetime.date.today().isoformat()
    client = guard(HttpClient(raw_dir=args.raw_dir), FEED)
    client.set_host_throttle(HOST, PACE_S)
    client.set_host_throttle("huggingface.co", PACE_S)
    run = cs.Run(CC, conn, client, today, args.since, drain.Budget(args.budget_seconds),
                 cs.load_taxonomies(CC), dry_run=args.dry_run)
    try:
        sha, licensed = revision(client)
    except FetchError as exc:
        run.gap("SloPal's dataset card unreadable: {0}".format(str(exc)[:120]))
        print("sk-slopal: nothing read; 1 gap.")
        return 1
    if not licensed:
        # The licence is the reason this source may be used at all.
        run.gap("SloPal's card no longer says CC BY 4.0; not read")
        print("sk-slopal: the dataset's licence changed; nothing read.")
        return 1
    full = full_reread(args.full)
    pages, kept, total, at_end = run_pages(run, args.since, args.until, args.pages, sha=sha,
                                           full=full)
    if not args.dry_run:
        conn.commit()
    if not pages and at_end and not run.gaps:
        print("sk-slopal: read to its end at revision {0} ({1} rows); no new page. --full or "
              "{2}=1 reads every page again.".format(sha, total, FULL_ENV))
        conn.close()
        return 0
    left = None
    if total and not at_end:
        left = max(0, (total + PAGE - 1) // PAGE - len(done_offsets(conn))) \
            if not args.dry_run else None
    print("sk-slopal: {0} page(s) read (revision {1}), {2} speech(es) dated {3} to {4}, {5} on "
          "our ground{6}; {7} gap(s){8}{9}.".format(
              pages, sha, kept, args.since, args.until, run.speeches,
              " (dry run, nothing stored)" if args.dry_run else "", run.gaps,
              "; {0} page(s) left: the rest next run".format(left) if left else "",
              "; stopped by the time budget, the rest next run" if run.stopped else ""))
    if at_end and run.only_permanent_gaps():
        print(hb.permanent_line(run.gaps, "speeches the dataset-viewer API sends truncated"))
    conn.close()
    if run.gaps:
        return 3 if pages else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
