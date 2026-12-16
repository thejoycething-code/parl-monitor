"""Westminster speeches the Hansard term search never asked for (2010 on).

    python3 tools/backfill_debates_twfy.py 2016-06-01 2016-06-30
    python3 tools/backfill_debates_twfy.py 2016-06-01 2016-06-30 --dry-run
    python3 tools/backfill_debates_twfy.py --days 21     # the Sunday pull: the last three weeks

The ledger's speeches (mp_events kind='debate', ref 'hansard:<id>') come from
the Hansard API's contributions search, one search per sweep term
(tools/backfill_hansard.py, src/daysweep.py). The taxonomy holds many more
terms than the sweep list, so a speech on our ground that uses none of the
sweep terms is never seen: checked 15 December 2026 on June 2016, 25 of the 89
member-days on our ground in mySociety's full scrape of Hansard were missing
('foreign national offender*', 'freedom of expression', 'blasphemy', ...).

This reads the whole of each sitting day from parlparse's scrape
(www.theyworkforyou.com/pwdata/scrapedxml/: debates/ for the Commons chamber,
westminhall/ for Westminster Hall, lordspages/ for the Lords, standing/ for
Public Bill Committees; the newest version of each day or sitting), and gates every speech the ledger's way
(filter.match_passages on its text; a heading is not enough, because the
scrape's headings run on past their debate). A speech by a member who already
has a speech on our ground that day is left out: the two sources share no id,
so a member-day the ledger already holds is never doubled. The ref is
'twfy:<parlparse id>' (e.g. 'twfy:debate/2016-06-06b.817.4'); the speaker is
mapped to a Parliament member id through parlparse's people.json, as for the
written answers (tools/backfill_wrans_twfy.py), and an unmapped speaker is a
gap, never a guess.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt, intel, members  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from backfill_wrans_twfy import BASE, PEOPLE_URL, fill_from_wikidata, people_map, text_of  # noqa: E402

FOLDERS = (("Commons", "debates", "debates"), ("Westminster Hall", "westminhall", "westminster"),
           ("Lords", "lordspages", "daylord"), ("Public Bill Committee", "standing", "standing"))
_BLOCK = re.compile(r"<(major-heading|minor-heading|speech)\b([^>]*)>(.*?)</\1>", re.S)
_ATTR = re.compile(r'([\w-]+)="([^"]*)"')


def latest_files(index_html, prefix, start, end):
    """{date: filename}, the highest version letter per sitting day."""
    out = {}
    for name, day, ver in re.findall(r'href="({0}(\d{{4}}-\d\d-\d\d)([a-z]?)\.xml)"'.format(prefix), index_html):
        if start <= day <= end and (day not in out or ver > out[day][1]):
            out[day] = (name, ver)
    return {d: v[0] for d, v in sorted(out.items())}


def sitting_files(index_html, prefix, start, end):
    """[(date, filename)] to read, oldest first.

    Chamber folders hold one file per day (latest_files). standing/ (Public
    Bill Committees, 16 December 2026) holds one file per committee sitting,
    several a day, named standing<id>_<BILL>_<sitting>-<part>_<date><version>.xml:
    the newest version of each sitting part is read."""
    if prefix != "standing":
        return list(latest_files(index_html, prefix, start, end).items())
    out = {}
    for name, stem, day, ver in re.findall(r'href="((standing[^"/]*?_)(\d{4}-\d\d-\d\d)([a-z]?)\.xml)"',
                                           index_html):
        if start <= day <= end and ((stem, day) not in out or ver > out[(stem, day)][1]):
            out[(stem, day)] = (name, ver)
    return sorted((day, v[0]) for (_stem, day), v in out.items())


def parse_day(xml_text):
    """[dict(id, heading, speaker, text)] of a day's speeches, in order."""
    major = minor = ""
    out = []
    for tag, attrs, body in _BLOCK.findall(xml_text):
        if tag == "major-heading":
            major, minor = text_of(body), ""
            continue
        if tag == "minor-heading":
            minor = text_of(body)
            continue
        a = dict(_ATTR.findall(attrs))
        out.append({"id": a.get("id", "").replace("uk.org.publicwhip/", ""),
                    "heading": ": ".join(x for x in (major.title(), minor) if x),
                    "speaker": a.get("person_id") or a.get("speakerid") or "",
                    "text": text_of(body)})
    return out


def held_member_days(conn, start, end):
    """(member id, date) of every speech on our ground the ledger holds."""
    return {(int(m), d) for m, d in conn.execute(
        "SELECT member_id, date FROM mp_events WHERE kind = 'debate' AND date BETWEEN ? AND ?", (start, end))}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("start", nargs="?")
    ap.add_argument("end", nargs="?")
    ap.add_argument("--days", type=int, default=0,
                    help="the last N days instead of START END (the Sunday pull: 21)")
    ap.add_argument("--folders", default="",
                    help="comma list of parlparse folders to read (debates, westminhall, lordspages, "
                         "standing); default all")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    if args.days:
        today = datetime.date.today()
        args.start, args.end = (today - datetime.timedelta(days=args.days)).isoformat(), today.isoformat()
    if not (args.start and args.end):
        ap.error("give START END or --days N")
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    try:
        people = client.get_json(PEOPLE_URL, "twfy", "people", archive=False, timeout=180)
        ids = people_map(people)
    except FetchError as exc:
        print("  [gap] parlparse people.json: {0}".format(exc.cause))
        return 1
    held = held_member_days(conn, args.start, args.end)
    gaps, days, speeches, ours, already, resolved = [], 0, 0, 0, 0, {}
    gaps += fill_from_wikidata(client, people, ids, args.start, args.end)
    only = {f for f in args.folders.split(",") if f}
    for house, folder, prefix in FOLDERS:
        if only and folder not in only:
            continue
        try:
            index = client.get_text(BASE.format(folder), "twfy", "index-" + folder, archive=False, timeout=120)
        except FetchError as exc:
            gaps.append("{0} index: {1}".format(house, exc.cause))
            continue
        files = sitting_files(index, prefix, args.start, args.end)
        print("{0}: {1} sitting file(s) {2}..{3}".format(house, len(files), args.start, args.end), flush=True)
        for day, name in files:
            try:
                xml_text = client.get_text(BASE.format(folder) + name, "twfy", name[:-4], archive=False,
                                           timeout=120, fallback_encoding="iso-8859-1")
            except FetchError as exc:
                gaps.append("{0} {1}: {2}".format(house, name, exc.cause))
                continue
            days += 1
            added = set()
            for s in parse_day(xml_text):
                speeches += 1
                if not s["speaker"]:
                    continue
                matches = filt.match_passages(tax, wl, s["text"], title="")
                if not matches:
                    continue
                areas, terms, excerpt = filt.aggregate_passages(matches)
                if not areas:
                    continue
                mnis = ids.get(s["speaker"])
                if mnis is None:
                    gaps.append("{0} {1}: speaker {2} not mapped".format(house, s["id"], s["speaker"]))
                    continue
                if (mnis, day) in held and (mnis, day) not in added:
                    already += 1
                    continue
                ours += 1
                if args.dry_run:
                    continue
                if mnis not in resolved:
                    try:
                        resolved[mnis] = members.resolve(conn, client, mnis) is not None
                    except FetchError:
                        resolved[mnis] = False
                if not resolved[mnis]:
                    gaps.append("{0} {1}: member {2} not resolved".format(house, s["id"], mnis))
                    continue
                intel.record_event(conn, mnis, day, "debate", "twfy:{0}".format(s["id"]),
                                   intel.annotated_line("Spoke: {0}".format(s["heading"] or house), terms),
                                   areas=areas, excerpt=excerpt)
                added.add((mnis, day))
            conn.commit()
            if days % 50 == 0:
                print("  ...{0} day(s), {1} speech(es), {2} added (at {3} {4})".format(
                    days, speeches, ours, house, day), flush=True)
    for g in gaps[:200]:
        print("  [gap] " + g)
    if gaps and not args.dry_run:
        db.record_gaps(conn, "uk-debates-twfy", gaps)
    print("done: {0} day(s), {1} speech(es) read, {2} added on our ground{3}; {4} left out (member-day "
          "already held); {5} gap(s)".format(days, speeches, ours, " (dry run, nothing stored)" if args.dry_run
                                            else "", already, len(gaps)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
