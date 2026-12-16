"""Written questions before the Written Questions API (2010 to May 2014).

    python3 tools/backfill_wrans_twfy.py 2012-01-01 2012-12-31
    python3 tools/backfill_wrans_twfy.py 2012-01-01 2012-12-31 --dry-run

The Written Questions API starts in May 2014 (src/history_plans.py), and the
Hansard API's "Written" search holds ministerial statements, not answers
(asked 13 December 2026: "abortion" in 2012 found 2, both statements). The
written answers of 2010 to 2014 are in mySociety's parlparse scrape of
Hansard, published as one XML file per sitting day and version at
www.theyworkforyou.com/pwdata/scrapedxml/wrans/ (Commons) and .../lordswrans/
(Lords): each <ques> carries the asker's parlparse member id, the question
text and the Hansard URL, and its <reply> follows.

Same gate and ledger shape as tools/backfill_mp_ledger.py: a question on our
ground by tier 1 or the watchlist (heading, question and answer text) is a
kind='pq' mp_events row for its asker, dated the day answered. The ref is
'wrans:<id>' (the parlparse id, e.g. 'wrans:wrans/2012-03-23a.97102.q0'):
not 'pq:', which every API reader (backfill_pq_text, backfill_pq_links,
retag_passages) takes for a Written Questions API id and would ask for. The asker is mapped to a Parliament
member id through parlparse's own people.json (scheme datadotparl_id); a
member it does not map is printed as a gap, never guessed.

Day files are fetched without the raw archive (archive=False): ~160 KB each,
about 4,500 in the range, and the source serves them canonically by name;
the store keeps the question's line and excerpt. The newest version of a
day (answers2012-03-23b over ...a) is the one read.
"""

from __future__ import annotations

import argparse
import datetime
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt, intel, members
from src.http import FetchError, HttpClient

BASE = "https://www.theyworkforyou.com/pwdata/scrapedxml/{0}/"
HOUSES = (("Commons", "wrans", "answers"), ("Lords", "lordswrans", "lordswrans"))
PEOPLE_URL = "https://raw.githubusercontent.com/mysociety/parlparse/master/members/people.json"
API_START = "2014-05-12"     # first day the Written Questions API covers fully

_FILE = re.compile(r'href="((?:answers|lordswrans)(\d{4}-\d\d-\d\d)([a-z]?)\.xml)"')
_BLOCK = re.compile(r"<(major-heading|minor-heading|ques|reply)\b([^>]*)>(.*?)</\1>", re.S)
_ATTR = re.compile(r'(\w+)="([^"]*)"')


def text_of(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def latest_files(index_html, start, end):
    """Index page -> {date: filename}, the highest version letter per date."""
    out = {}
    for name, day, ver in _FILE.findall(index_html):
        if not (start <= day <= end):
            continue
        if day not in out or ver > out[day][1]:
            out[day] = (name, ver)
    return {d: v[0] for d, v in sorted(out.items())}


def parse_day(xml_text):
    """One day's XML -> [dict(id, heading, asker, question, answer, url)].

    Blocks come in document order: headings, then each question and the
    reply that answers it. A reply answers every question since the previous
    reply (several askers can share one answer). Pairing by id stem does not
    work for the Lords, whose ids are column numbers ('2012-03-20a.153.1',
    '...153.4': two questions in one column)."""
    major = minor = ""
    out, pending = [], []
    for tag, attrs, body in _BLOCK.findall(xml_text):
        a = dict(_ATTR.findall(attrs))
        if tag == "major-heading":
            major, minor = text_of(body), ""
            continue
        if tag == "minor-heading":
            minor = text_of(body)
            continue
        if tag == "ques":
            q = {"id": a.get("id", "").replace("uk.org.publicwhip/", ""),
                 "heading": ": ".join(x for x in (major.title(), minor) if x),
                 # speakerid to 2014; person_id from the API era on (14 Dec 2026).
                 "asker": a.get("speakerid") or a.get("person_id", ""), "question": text_of(body),
                 "answer": "", "url": a.get("url", "")}
            out.append(q)
            pending.append(q)
        else:
            for q in pending:
                q["answer"] = (q["answer"] + " " + text_of(body)).strip()
            pending = []
    return out


_QURL = re.compile(r"/written-question/(?:Commons|Lords)/(\d{4}-\d\d-\d\d)/([A-Za-z]*\d+)/?")


def question_key(q):
    """(tabled, UIN) from the question's parliament.uk address, the key the
    API-era ledger holds in pq_link; None before the API era."""
    m = _QURL.search(q.get("url") or "")
    return (m.group(1), m.group(2).upper()) if m else None


def held_questions(conn):
    """(tabled, UIN) of every API question the ledger holds (pq_link)."""
    return {(t, (u or "").upper()) for u, t in conn.execute("SELECT uin, tabled FROM pq_link")}


def people_map(payload):
    """parlparse member/lord/person id -> Parliament (datadotparl) member id."""
    person_to_mnis = {}
    for p in payload.get("persons") or []:
        for ident in p.get("identifiers") or []:
            if ident.get("scheme") == "datadotparl_id":
                person_to_mnis[p["id"]] = int(ident["identifier"])
    # A merged person stays in people.json as {"id": old, "redirect": new}
    # (14 December 2026: six 2020 questions were asked under such ids).
    for p in payload.get("persons") or []:
        target, seen = p.get("redirect"), set()
        while target and target not in person_to_mnis and target not in seen:
            seen.add(target)
            target = next((q.get("redirect") for q in payload["persons"] if q["id"] == target), None)
        if target in person_to_mnis:
            person_to_mnis[p["id"]] = person_to_mnis[target]
    out = dict(person_to_mnis)
    for m in payload.get("memberships") or []:
        mnis = person_to_mnis.get(m.get("person_id"))
        if mnis and m.get("id"):
            out[m["id"]] = mnis
    return out


WIKIDATA_URL = ("https://www.wikidata.org/w/api.php?action=wbgetentities&props=claims&format=json"
                "&ids={0}")


def missing_wikidata(payload, ids, start, end):
    """Wikidata ids of people who sat between start and end but carry no datadotparl id.

    16 December 2026: parlparse leaves the Parliament id off many MPs who left
    in 2010 (Tom Harris, Anthony Steen, Denis MacShane), so their speeches and
    questions came out as gaps. Wikidata's P10428 holds the same id."""
    out, persons = {}, {q["id"]: q for q in payload.get("persons") or []}
    for m in payload.get("memberships") or []:
        pid = m.get("person_id")
        if not pid or pid in ids or (m.get("start_date") or "") > end or (m.get("end_date") or "9999") < start:
            continue
        for ident in persons.get(pid, {}).get("identifiers") or []:
            if ident.get("scheme") == "wikidata":
                out[pid] = ident["identifier"]
    return out


def fill_from_wikidata(client, payload, ids, start, end):
    """Add Parliament ids from Wikidata (P10428) for people parlparse leaves without one.

    Returns the gaps (a failed batch is a gap, never a guess)."""
    wanted = missing_wikidata(payload, ids, start, end)
    by_q, gaps = {}, []
    qids = sorted(set(wanted.values()))
    for i in range(0, len(qids), 50):
        batch = qids[i:i + 50]
        try:
            data = client.get_json(WIKIDATA_URL.format("|".join(batch)), "twfy", "wikidata-{0}".format(i // 50),
                                   archive=False, timeout=60)
        except FetchError as exc:
            gaps.append("wikidata batch {0}: {1}".format(i // 50, exc.cause))
            continue
        for q, entity in (data.get("entities") or {}).items():
            vals = {c["mainsnak"].get("datavalue", {}).get("value")
                    for c in (entity.get("claims") or {}).get("P10428") or []}
            vals.discard(None)
            if len(vals) == 1:
                by_q[q] = int(vals.pop())
    added = {pid: by_q[q] for pid, q in wanted.items() if q in by_q}
    ids.update(added)
    for m in payload.get("memberships") or []:
        if m.get("person_id") in added and m.get("id"):
            ids[m["id"]] = added[m["person_id"]]
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("start")
    ap.add_argument("end")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--after-api", action="store_true",
                    help="also read days the Written Questions API covers (14 December 2026: the "
                         "API's term search found about a third of the questions on our ground "
                         "in early 2016); a question the ledger already holds is skipped")
    args = ap.parse_args(argv)
    end = args.end if args.after_api else min(args.end, (datetime.date.fromisoformat(API_START)
                                                         - datetime.timedelta(days=1)).isoformat())
    if args.start > end:
        print("nothing to read: the Written Questions API covers {0} on.".format(API_START))
        return 0
    conn = db.init_db(db.connect(os.path.join(ROOT, "data", "parl-monitor.db")))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    try:
        people = client.get_json(PEOPLE_URL, "twfy", "people", archive=False, timeout=180)
        ids = people_map(people)
    except FetchError as exc:
        print("  [gap] parlparse people.json: {0}".format(exc.cause))
        return 1
    gaps, days, questions, ours, unmapped = [], 0, 0, 0, set()
    gaps += fill_from_wikidata(client, people, ids, args.start, end)
    held = held_questions(conn) if args.after_api else set()
    dupes = 0
    resolved = {}
    for house, folder, _prefix in HOUSES:
        try:
            index = client.get_text(BASE.format(folder), "twfy", "index-" + folder,
                                    archive=False, timeout=120)
        except FetchError as exc:
            gaps.append("{0} index: {1}".format(house, exc.cause))
            continue
        files = latest_files(index, args.start, end)
        print("{0}: {1} sitting day(s) {2}..{3}".format(house, len(files), args.start, end))
        for day, name in files.items():
            try:
                xml_text = client.get_text(BASE.format(folder) + name, "twfy",
                                           name[:-4], archive=False, timeout=90,
                                           fallback_encoding="iso-8859-1")
            except FetchError as exc:
                gaps.append("{0} {1}: {2}".format(house, name, exc.cause))
                continue
            days += 1
            for q in parse_day(xml_text):
                questions += 1
                r = filt.filter_item(tax, wl, q["heading"], q["question"], q["answer"])
                if not (r.tier == 1 or r.watchlist_hits):
                    continue
                mnis = ids.get(q["asker"])
                if mnis is None:
                    unmapped.add(q["asker"] or "(no speaker)")
                    gaps.append("{0} {1}: asker {2} not mapped".format(
                        house, q["id"], q["asker"] or "(none)"))
                    continue
                if question_key(q) in held:
                    dupes += 1
                    continue
                ours += 1
                if args.dry_run:
                    continue
                # The ledger's readers join the members cache, as for the
                # API backfill (tools/backfill_mp_ledger.resolve).
                if mnis not in resolved:
                    try:
                        resolved[mnis] = members.resolve(conn, client, mnis) is not None
                    except FetchError:
                        resolved[mnis] = False
                if not resolved[mnis]:
                    gaps.append("{0} {1}: member {2} not resolved".format(house, q["id"], mnis))
                    continue
                intel.record_event(
                    conn, mnis, day, "pq", "wrans:{0}".format(q["id"]),
                    intel.annotated_line(q["heading"], r.matched_terms + r.watchlist_hits),
                    areas=r.issue_areas, excerpt=q["question"][:500])
            if days % 50 == 0:
                print("  ...{0} day(s), {1} question(s), {2} on our ground (at {3} {4})".format(
                    days, questions, ours, house, day))
    for g in gaps:
        print("  [gap] " + g)
    if gaps and not args.dry_run:
        db.record_gaps(conn, "uk-wrans-twfy", gaps)
    print("done: {0} day(s), {1} question(s) read, {2} on our ground{3}; {4} gap(s){5}".format(
        days, questions, ours, " (dry run, nothing stored)" if args.dry_run else "",
        len(gaps), "; {0} already held from the API".format(dupes) if args.after_api else ""))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
