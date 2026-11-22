#!/usr/bin/env python3
"""Slovakia: the Národná rada's plenary speeches of 2010 to 2023 from SVKCorp,
Mochtak's corpus of its debates on Zenodo (27 October 2026: Chris, "build
the Zenodo readers").

    python3 tools/sk_svkcorp.py --term 6 [--since 2010-01-01] [--until 2023-12-31]
    python3 tools/sk_svkcorp.py --term 6 --dry-run     # read and classify, store nothing
    python3 tools/sk_svkcorp.py --status               # what has been read, offline

WHY A CORPUS. The NR SR's debate record and transcript library are on
www.nrsr.sk/web/ and /dl/, which programs may not read since 20 October
2026 (src/robots_guard.OWNER_SCOPES: /opendata/ only); see tools/sk_slopal.py.

THE CORPUS. "SVKCorp: Corpus of Debates in the National Council of the
Slovak Republic", Michal Mochtak, Zenodo concept record 7020474
(doi:10.5281/zenodo.7020474; version 2.0.1 of 9 February 2026 is record
18543598, doi:10.5281/zenodo.18543598), CC BY 4.0: 437,624 speeches of
terms 1 to 8 (1994 to 2023), one TSV a term (SK_term_<t>.tsv, 67 to 256 MB;
the .RDS copies are not read). Its codebook (CODEBOOK_SVK_corpus_v2.pdf)
gives 27 columns: term_id (a row id, unique within the term), term,
meeting, date (yyyymmdd), time, type (the website's kind of speech:
"Vystúpenie v rozprave", "Vstup predsedajúceho" ...), mp_id (the member's
PoslanecID, "extracted from the link to her/his official website"),
moderator (1 = in the chair), fullname ('Surname, First'), firstname,
lastname, title, party, party_short, dob, gender, nationality, residence,
district, email, personal_web, mp_web, difterm (member data taken from
another term), transcript_link (tv.nrsr.sk), speech (the transcript), lem
(lemmatised, not read) and agenda. Terms 5 to 8 "are fully scraped from the
official website ... with all the accompanying meta information"; term 4
(to 7 July 2010) was text-mined from the transcripts. Read through
src/zenodo.py: robots.txt asked, its 10 s Crawl-delay kept, the licence
checked every run, each file downloaded once (md5) and archived under
data/raw/zenodo/.

MEMBERS: the PoslanecID, exactly. A speech's mp_id is the person_id when
that id is a member of the store's roster (sk_members); the term's roster is
read from the open data first (MP/MembersOfParliament?termNr=<t>, as
tools/sk_rollcalls.py reads it) and stored, so the members of past terms are
there (if the open data does not answer, a gap, and the ids are matched
against the members already stored). An id the roster does not have is counted, kept off the row
(person_id NULL) and reported as a gap: never matched by name. A speaker
with no mp_id (a minister, a guest) keeps the name the corpus prints.

WHAT IS STORED, as tools/sk_slopal.py: only speeches on our ground
(taxonomy-sk over the speech, src/chamber_store.classify_speech, the
agenda as the debate's title where the corpus gives one), in sk_speeches,
speech_id 'svkcorp/<term>/<term_id>'. The chair's lines (moderator 1, or
"Vstup predsedajúceho") are left out. Every row's debate label carries the
credit, "[SVKCorp / Mochtak, Zenodo doi:10.5281/zenodo.7020474, CC BY 4.0]".
A speech whose SloPal copy is already stored (src/sk_store.stored_copy: same
day, same words) is not stored twice; sk_slopal asks the same of SVKCorp's.

RESUMABLE. One sk_record_reads row a term file (feed 'svkcorp', doc_id
'svkcorp/<record>/term-<t>', version '<md5 12> <since>..<until>', segments
= the rows gone through): a run cut by --budget-seconds marks it 'partial'
and the next carries on from that row; a file read whole with the same md5
and window is not read again.

PERMANENT GAPS (27 October 2026: Chris approved the follow-up to #486). A
speaker id that the term's roster, read from the open data, does not hold
is the corpus's own (term 7 has two): rereading the same file records it
again, so that gap is permanent, and a read whose every gap is permanent
ends on src/history_backfill.permanent_line(): the history backfill marks
the term done with its gaps on record. The roster not read is transient
(and so are the unknown ids it leaves): the file's read is then kept
'partial' at row 0, so the next run reads the term again whole, ids and
all, instead of "already read whole".

Exit 0 when the term's window was read whole, 3 when it was cut short or
recorded gaps, 1 when nothing could be read.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs  # noqa: E402
from src import history_backfill as hb  # noqa: E402
from src import sk_store, zenodo  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "sk"
FEED = "sk-svkcorp"
READ_FEED = "svkcorp"
RECORD = "7020474"                      # the concept record: its latest version is read
CONCEPT_DOI = "10.5281/zenodo.7020474"
CREDIT = "SVKCorp / Mochtak, Zenodo doi:10.5281/zenodo.7020474, CC BY 4.0"
DOI_URL = "https://doi.org/10.5281/zenodo.7020474"
FILE = "SK_term_{0}.tsv"
TERMS = (1, 2, 3, 4, 5, 6, 7, 8)
CHAIR_TYPE = "Vstup predsedajúceho"
NA = ("", "NA")
SHOW = 8

csv.field_size_limit(1 << 30)


def iso(yyyymmdd):
    d = (yyyymmdd or "").strip()
    return "{0}-{1}-{2}".format(d[:4], d[4:6], d[6:8]) if len(d) == 8 and d.isdigit() else None


def value(row, key):
    v = (row.get(key) or "").strip()
    return None if v in NA else v


def is_chair(row):
    return (row.get("moderator") or "").strip() == "1" or (row.get("type") or "").strip() == CHAIR_TYPE


def rows(fh):
    """The term file's rows as dicts (the TSV's own header)."""
    return csv.DictReader(fh, delimiter="\t")


def roster_ids(conn):
    try:
        return {int(r[0]) for r in conn.execute("SELECT mp_id FROM sk_members")}
    except Exception:                                   # noqa: BLE001
        return set()


def record(row, date, person_id, title_areas):
    term, meeting = value(row, "term"), value(row, "meeting")
    agenda = value(row, "agenda")
    label = "{0}. schôdza NR SR ({1}. volebné obdobie), {2}".format(
        meeting or "?", term or "?", agenda or value(row, "type") or "rozprava")
    return {"speech_id": "svkcorp/{0}/{1}".format(term, value(row, "term_id")),
            "doc_id": "svkcorp/{0}/{1}/{2}".format(term, meeting, date),
            "date": date, "chamber": None,
            "debate_id": cs.short_id("svkcorp", term, meeting, date),
            "debate": "{0} [{1}]".format(label[:400], CREDIT),
            "speaker": value(row, "fullname"), "party": value(row, "party_short"),
            "role": "member" if person_id else None, "person_id": person_id,
            "text": (row.get("speech") or "").strip(),
            "url": value(row, "transcript_link") or DOI_URL, "title_areas": title_areas}


def read_term(run, fh, term, since, until, skip=0, ids=None, log=print):
    """Go through one term file from row `skip`. Returns a summary dict."""
    ids = ids if ids is not None else roster_ids(run.conn)
    s = {"rows": 0, "kept": 0, "matched": 0, "stored": 0, "dupes": 0, "chair": 0,
         "unknown_ids": {}, "no_id": 0, "by_year": {}, "cut": False, "chars": 0}
    s["rows"] = skip
    titles = {}
    for i, row in enumerate(rows(fh)):
        if i < skip:
            continue
        if i % 200 == 0 and run.out_of_time("SVKCorp term {0} rows".format(term), i):
            s["cut"] = True
            break
        s["rows"] = i + 1
        date = iso(row.get("date"))
        if not date or not (since <= date <= until):
            continue
        if is_chair(row):
            s["chair"] += 1
            continue
        text = (row.get("speech") or "").strip()
        if not text:
            continue
        s["kept"] += 1
        s["chars"] += len(text)
        mp = value(row, "mp_id")
        person_id = None
        if mp is None:
            s["no_id"] += 1
        elif mp.isdigit() and int(mp) in ids:
            person_id = str(int(mp))
        else:
            s["unknown_ids"].setdefault(mp, value(row, "fullname"))
        agenda = value(row, "agenda") or ""
        if agenda not in titles:
            titles[agenda] = cs.classify_title(run.taxes, agenda)
        title = titles[agenda]
        m = cs.classify_speech(run.taxes, text, title)
        if not m:
            continue
        s["matched"] += 1
        if sk_store.stored_copy(run.conn, date, text, "slopal/"):
            s["dupes"] += 1
            continue
        run.speech(record(row, date, person_id, title.areas), m)
        s["stored"] += 1
        s["by_year"][date[:4]] = s["by_year"].get(date[:4], 0) + 1
    return s


def read_state(conn, doc_id):
    try:
        row = conn.execute("SELECT version, status, segments FROM sk_record_reads WHERE "
                           "doc_id = ?", (doc_id,)).fetchone()
    except Exception:                                   # noqa: BLE001
        return None
    return row


def status(conn, log=print):
    for doc_id, version, st, segs, matched in conn.execute(
            "SELECT doc_id, version, status, segments, matched FROM sk_record_reads "
            "WHERE feed = ? ORDER BY doc_id", (READ_FEED,)):
        log("sk-svkcorp: {0} {1} ({2}): {3} row(s) gone through, {4} on our ground".format(
            doc_id, st, version, segs, matched))
    n = conn.execute("SELECT COUNT(*), MIN(date), MAX(date) FROM sk_speeches "
                     "WHERE speech_id LIKE 'svkcorp/%'").fetchone()
    log("sk-svkcorp: {0} stored, {1} to {2}".format(n[0], n[1] or "-", n[2] or "-"))


def main(argv=None):
    from src import db, drain
    from src.http import HttpClient
    from src.robots_guard import guard
    import sk_rollcalls as skr
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--term", type=int, choices=TERMS)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--since", default="2010-01-01")
    ap.add_argument("--until", default="2023-12-31")
    ap.add_argument("--budget-seconds", type=float, default=1800.0)
    ap.add_argument("--dry-run", action="store_true", help="read and classify; store nothing")
    ap.add_argument("--status", action="store_true", help="what has been read, offline")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    cs.ensure_schema(conn, (CC,))
    sk_store.ensure_schema(conn)
    if args.status:
        status(conn)
        return 0
    if args.term is None:
        ap.error("--term is required")
    today = datetime.date.today().isoformat()
    client = guard(HttpClient(raw_dir=args.raw_dir), FEED)
    client.set_host_throttle(zenodo.HOST, zenodo.PACE_S)
    client.set_host_throttle("www.nrsr.sk", 5.0)
    run = cs.Run(CC, conn, client, today, args.since, drain.Budget(args.budget_seconds),
                 cs.load_taxonomies(CC), dry_run=args.dry_run)
    key = FILE.format(args.term)
    try:
        rec = zenodo.record(client, RECORD, FEED)
        if not rec.cc_by:
            # The licence is the reason this source may be used at all.
            run.gap("SVKCorp's Zenodo record no longer says CC BY 4.0 ({0}); not read".format(
                rec.licences))
            print("sk-svkcorp: the corpus's licence changed; nothing read.")
            return 1
        listing = zenodo.files(client, rec.record_id, FEED)
        if key not in listing:
            raise FetchError(zenodo.FILES.format(rec.record_id), FEED, key, 1,
                             "{0} is not in record {1}".format(key, rec.record_id))
        md5 = listing[key]["md5"]
        doc_id = "svkcorp/{0}/term-{1}".format(rec.record_id, args.term)
        version = "{0} {1}..{2}".format(md5[:12], args.since, args.until)
        state = read_state(conn, doc_id)
        if state and state[0] == version and state[1] == "read":
            print("sk-svkcorp: term {0} ({1}) already read whole for {2}..{3}; nothing to do."
                  .format(args.term, key, args.since, args.until))
            return 0
        skip = state[2] if state and state[0] == version and state[1] == "partial" else 0
        path, _ = zenodo.fetch(client, args.raw_dir, FEED, rec.record_id, key, md5)
    except FetchError as exc:
        run.gap("SVKCorp term {0}: not read: {1}".format(args.term, str(exc)[:160]))
        conn.commit()
        print("sk-svkcorp: term {0}: nothing read; 1 gap.".format(args.term))
        return 1
    roster_read = True
    try:
        roster = skr.parse_members(skr._od(client, "MP/MembersOfParliament?termNr={0}".format(
            args.term), "members-{0}".format(args.term)))
    except FetchError as exc:
        # The ids are still matched, against the members already stored.
        roster, roster_read = [], False
        run.gap("SVKCorp term {0}: the open data's roster not read ({1}); speaker ids matched "
                "against sk_members as stored".format(args.term, str(exc)[:120]))
    if not args.dry_run:
        for m in roster:
            skr.store_member(conn, m, today)
        conn.commit()
    ids = roster_ids(conn) | {int(m["mp_id"]) for m in roster}
    with zenodo.open_text(path) as fh:
        s = read_term(run, fh, args.term, args.since, args.until, skip=skip, ids=ids)
    if s["unknown_ids"]:
        shown = sorted(s["unknown_ids"].items())[:SHOW]
        # Permanent when the term's roster was read: the corpus's own ids.
        run.gap("SVKCorp term {0}: {1} speaker id(s) not in the NR SR roster, kept without a "
                "member id: {2}".format(args.term, len(s["unknown_ids"]), "; ".join(
                    "{0} ({1})".format(k, v) for k, v in shown)), permanent=roster_read)
    transient = run.gaps > run.permanent_gaps
    # A read with a transient gap is read again whole next run (row 0).
    run.read(doc_id, READ_FEED, None, version,
             0 if transient and not s["cut"] else s["rows"], s["matched"], s["chars"],
             status="partial" if s["cut"] or transient else "read")
    if not args.dry_run:
        conn.commit()
    print("sk-svkcorp: term {0} ({1} {2}, record {3} v{4}, {5}): {6} speech(es) dated {7} to "
          "{8} outside the chair ({9} chair line(s) left out, {10} with no member id), {11} on "
          "our ground, {12} {13} (by year {14}), {15} already stored from SloPal; {16} gap(s){17}."
          .format(args.term, key, md5[:12], rec.record_id, rec.version or "-", rec.doi,
                  s["kept"], args.since, args.until, s["chair"], s["no_id"], s["matched"],
                  s["stored"], "would be stored (dry run)" if args.dry_run else "stored",
                  json.dumps(dict(sorted(s["by_year"].items()))), s["dupes"], run.gaps,
                  "; stopped by the time budget, the rest next run" if s["cut"] else ""))
    if not s["cut"] and run.only_permanent_gaps():
        print(hb.permanent_line(run.gaps, "speaker ids no NR SR roster holds"))
    conn.close()
    if s["cut"] or run.gaps:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
