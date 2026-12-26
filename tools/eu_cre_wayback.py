#!/usr/bin/env python3
"""EU: the words of plenary speeches on our ground, 2010 to June 2021,
from archived copies of the Parliament's verbatim reports (18 December 2026).

    python3 tools/eu_cre_wayback.py
    python3 tools/eu_cre_wayback.py --since 2020-01-01 --until 2020-02-01 --dry-run

WHY. eu_speeches starts in July 2021: the open data holds no speech before
then, and the verbatim reports on doceo answer programs with a bot challenge
(never got round). eu_debate_turns (tools/eu_parltrack_speeches.py) knows WHO
spoke in which debate on our ground, with the verbatim's own anchor in
Parltrack's reference ('P9_CRE-REV(2020)06-18(2-071-0000)'), but no words.

THE SOURCE. The Internet Archive holds most sitting days' whole verbatim
report, CRE-9-<date>_EN.html (checked 18 December 2026: 50 days of 2020, the
autumn of 2019, January to July 2021). Each contribution sits under
<a name="2-071-0000"> with its paragraphs as <p class="contents">; the
speaker's name opens the first one. Speeches are printed in the language
spoken (the EN file is the English edition of a multilingual record).

WHAT IS STORED. One eu_speeches row a contribution in eu_debate_turns of the
8th and 9th terms before July 2021 whose sitting day the Archive holds: speech_id
'CRE-<term>-<date>-<anchor>', the person and debate from the turn, the words
(trimmed for the card as tools/eu_speeches.py trims) and the taxonomy's areas
on the debate title and the words. The chair's procedural lines are skipped.
A day with no archived copy, or an anchor missing from it, is a gap.
Re-running is safe (upserts). ONE WRITER AT A TIME.

--from-report (26 December 2026): Parltrack's contributions are thin for
2018 (64 turns stored, against hundreds in the years either side), so the
turns come from the verbatim report itself instead: the sitting days of the
term and year the Archive's index lists (CRE-8-2018-MM-DD_EN.html), each
debate item's title (its doc_title heading), and each contribution's speaker
(the bold name before the comma or the group), matched to eu_meps by name
(accents and case ignored; one MEP to a name, else skipped). The title and
words go through the same taxonomy; only turns on our ground are stored,
under the same speech_id ('CRE-<term>-<date>-<anchor>'), so a turn the
Parltrack route already stored is updated, never duplicated. A speaker who
is not an MEP (the chair, a Commissioner, a minister) is skipped.

    python3 tools/eu_cre_wayback.py --from-report --since 2018-01-01 --until 2019-01-01
    python3 tools/eu_cre_wayback.py --from-report --since 2012-01-01 --until 2013-01-01   # 7th term
"""

from __future__ import annotations

import argparse
import collections
import datetime
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "eu-cre-wayback"
DAY = ("https://web.archive.org/web/2022id_/https://www.europarl.europa.eu/doceo/document/"
       "CRE-{0}-{1}_EN.html")
# The 8th and 9th terms: their Parltrack references carry the verbatim's
# anchor. The 7th term's carry an agenda item number only ('(9.9)'), and the
# anchor sits in the link Parltrack gives ('...&detail=3-303-000').
SINCE, UNTIL = "2010-01-01", "2021-07-01"     # eu_speeches reads July 2021 on
# 18 December 2026: the 8th term's first months end their anchors in three
# digits ('(4-079-000)', 2014-15: 368 turns were skipped), and 2010's links
# give two parts only ('detail=2-097': 175 turns).
ANCHOR_REF = re.compile(r"^P(\d)_CRE.*\((\d{1,2}-\d{3}-\d{3,4})\)\s*$")
TERM_REF = re.compile(r"^P(\d)_CRE")
DETAIL = re.compile(r"detail=(\d{1,2}-\d{3}(?:-\d{3,4})?)\b")
# Before doceo (to 2019) the report lived at sides/getDoc.do; the Archive's
# copies of those pages are whole (12 March 2014: 4.2 MB), so they serve the
# 7th term and fill an 8th-term day whose doceo copy was cut short.
SIDES = ("https://web.archive.org/web/2015id_/www.europarl.europa.eu/sides/getDoc.do?"
         "pubRef=-//EP//TEXT+CRE+{0}+ITEMS+DOC+XML+V0//EN")
ANCHOR = re.compile(r'<a name="(\d{1,2}-\d{3}(?:-\d{3,4})?)"></a>')
# 18 December 2026: the Archive keeps at most 1 MB of a page, so a long day's
# report stops part-way (2016-03-08: anchors to 2-3xx only). Its debate items
# (CRE-<term>-<date>-ITM-<n>_EN.html, tens of KB each) were archived too:
# listed by the Archive's index, read until every missing anchor is found.
ITEMS = ("https://web.archive.org/cdx/search/cdx?url=europarl.europa.eu/doceo/document/"
         "CRE-{0}-{1}-ITM*&output=json&fl=original&filter=statuscode:200"
         "&filter=original:.*_EN%5C.html$&collapse=urlkey&limit=400")
ARCHIVED = "https://web.archive.org/web/2022id_/{0}"
PARA = re.compile(r'<p class="contents">(.*?)</p>', re.S)
PROCEDURAL = re.compile(r"^(The next (vote|item)|The sitting|I declare|The debate is closed|"
                        r"Voting time)")
EXCERPT = 700                                  # as tools/eu_speeches.py


def _clean(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def contributions(page):
    """{anchor: words} from one day's verbatim report."""
    out = {}
    marks = list(ANCHOR.finditer(page))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(page)
        paras = [_clean(p) for p in PARA.findall(page[m.end():end])]
        paras = [p for p in paras if p]
        if not paras:
            continue
        # 'Nikolina Brnjac, President-in-Office of the Council. – Mr President, ...'
        # the dash after the speaker: an en dash, a hyphen, or (written explanations,
        # 'X (S&D), in writing. \u2212 (LT) ...') the minus sign U+2212
        paras[0] = re.sub(r"^.{0,200}?\s[\u2013\u2212-]\s", "", paras[0], count=1)
        out[m.group(1)] = " ".join(paras)
    return out


# --from-report (26 December 2026)
DAYS = ("https://web.archive.org/cdx/search/cdx?url=europarl.europa.eu/doceo/document/"
        "CRE-{0}-{1}-*&output=json&fl=original&filter=statuscode:200"
        # 26 December 2026: the day files only. Unfiltered, the year's items in
        # every language filled the 2,000 rows by mid-January (1 day of 54 listed).
        "&filter=original:.*CRE-{0}-{1}-[0-9][0-9]-[0-9][0-9]_EN%5C.html$"
        "&collapse=urlkey&limit=2000")
INDEX_RETRY_WAIT = 60
DAY_FILE = re.compile(r"CRE-\d-(\d{4}-\d{2}-\d{2})_EN\.html$")
TITLE = re.compile(r'class="doc_title">(?:\s*<img[^>]*>)?\s*(.*?)</td>', re.S)
SPEAKER = re.compile(r'<span class="bold">\s*([^<]{2,120}?)\s*(?:,\s*)?</span>')
GROUP_TAIL = re.compile(r"\s*(\([^)]*\))?\s*[.,]?\s*$")


def sitting_days(client, term, year, log=print):
    """Sitting days of one term and year whose whole report the Archive lists.
    The index answers 502 or 503 now and then (26 December 2026: twice in an
    hour, each time ending a run with nothing read), so it is asked up to
    four times, a minute apart, before the year counts as a gap."""
    import time
    for attempt in range(4):
        try:
            rows = json.loads(client.get_bytes(DAYS.format(term, year), FEED,
                                               "cre-days-{0}-{1}".format(term, year), timeout=180,
                                               archive=False) or b"[]")
            break
        except (FetchError, ValueError) as exc:
            if attempt == 3:
                log("  [gap] sitting days of {0}: {1}".format(
                    year, str(getattr(exc, "cause", exc))[:80]))
                return []
            log("  sitting days of {0}: {1}; asking again in a minute".format(
                year, str(getattr(exc, "cause", exc))[:60]))
            time.sleep(INDEX_RETRY_WAIT)
    return sorted({m.group(1) for r in rows[1:] for m in [DAY_FILE.search(r[0])] if m})


def fold(name):
    """'Gunnar HÖKMARK' and 'Gunnar Hökmark' fold alike."""
    import unicodedata
    n = unicodedata.normalize("NFKD", name or "")
    n = "".join(ch for ch in n if not unicodedata.combining(ch))
    return " ".join(re.sub(r"[^\w\s'-]", " ", n.casefold()).split())


def mep_index(conn):
    """{folded name: person_id}, names two MEPs share left out."""
    seen = collections.defaultdict(set)
    for pid, name in conn.execute("SELECT person_id, name FROM eu_meps"):
        if name:
            seen[fold(name)].add(pid)
    return {k: next(iter(v)) for k, v in seen.items() if len(v) == 1}


def report_turns(page):
    """[(anchor, debate title, speaker name, words)] from one verbatim report,
    in order: each contribution under the item heading above it."""
    heads = [(m.start(), _clean(m.group(1))) for m in TITLE.finditer(page)]
    marks = list(ANCHOR.finditer(page))
    words = contributions(page)
    out, h = [], 0
    for i, m in enumerate(marks):
        while h + 1 < len(heads) and heads[h + 1][0] < m.start():
            h += 1
        title = heads[h][1] if heads and heads[h][0] < m.start() else ""
        title = re.sub(r"^\d+(\.\d+)*\.\s*", "", title)
        end = marks[i + 1].start() if i + 1 < len(marks) else len(page)
        first = PARA.search(page[m.end():end])
        sm = SPEAKER.search(first.group(1)) if first else None
        speaker = GROUP_TAIL.sub("", html.unescape(sm.group(1))).strip(" ,.") if sm else ""
        text = words.get(m.group(1))
        if text:
            out.append((m.group(1), title, speaker, text))
    return out


def term_of(date):
    """The Parliament's term on a sitting day: the 8th from July 2014, the 9th from July 2019."""
    return "9" if date >= "2019-07-01" else "8" if date >= "2014-07-01" else "7"


# 26 December 2026 (spot check of 2011-12): a written explanation of vote or a
# one-minute speech sits under a title that says nothing, so one word in it
# carried the turn (61-78% of the rows matched on one term only).
WEAK_TERMS = {"citizenship", "freedom of expression", "freedom of speech"}


def on_our_ground(tax, wl, title, terms):
    """The --from-report gate: a turn whose title the filter does not match on
    its own ('Explanations of vote', 'One-minute speeches', ...) needs two or
    more distinct matched terms; a turn whose only term is a weak one needs its
    title to match."""
    terms = {t for t in (terms or []) if t}
    if not terms:
        return False
    title_on = bool(title) and bool(filt.filter_item(tax, wl, title).issue_areas)
    if title_on:
        return True
    if terms <= WEAK_TERMS and len(terms) == 1:
        return False
    return len(terms) >= 2


def regate(conn, today, first_seen="2026-12-26", years=("2011", "2012", "2018"),
           dry_run=False, tax=None, wl=None, log=print):
    """Apply on_our_ground to the rows --from-report stored: a row that fails
    keeps its words and matched terms, with areas '[]' and tier 0 (eu_speeches
    has no notes column; its areas come back from the terms). Never deletes."""
    tax = tax if tax is not None else filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = wl if wl is not None else filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    counts = {}
    for year in years:
        rows = conn.execute(
            "SELECT speech_id, debate, matched_terms FROM eu_speeches WHERE speech_id LIKE 'CRE-%' "
            "AND first_seen = ? AND date LIKE ? AND areas NOT IN ('[]', '')",
            (first_seen, year + "-%")).fetchall()
        failed = [sid for sid, debate, terms in rows
                  if not on_our_ground(tax, wl, debate, json.loads(terms or "[]"))]
        for sid in failed:
            conn.execute("UPDATE eu_speeches SET areas = '[]', tier = 0, last_seen = ? "
                         "WHERE speech_id = ?", (today, sid))
        counts[year] = (len(rows), len(rows) - len(failed))
        log("  regate {0}: {1} on our ground before, {2} after".format(year, *counts[year]))
    if dry_run:
        conn.rollback()
    else:
        conn.commit()
    return counts


def run_from_report(conn, client, today, since="2018-01-01", until="2019-01-01", term=None,
                    dry_run=False, tax=None, wl=None, log=print):
    """Turns on our ground read from the reports themselves (see --from-report).
    The term is the one the range starts in (26 December 2026: 2011-12 are
    the 7th term's, on doceo as CRE-7-<date>_EN.html for the days archived)."""
    term = term or term_of(since)
    tax = tax if tax is not None else filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = wl if wl is not None else filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    meps = mep_index(conn)
    last = (datetime.date.fromisoformat(until) - datetime.timedelta(days=1)).year
    days = sorted({d for year in range(int(since[:4]), last + 1)
                   for d in sitting_days(client, term, year, log=log) if since <= d < until})
    gaps, turns, stored, unmatched = [], 0, 0, collections.Counter()
    for date in days:
        try:
            page = client.get_bytes(DAY.format(term, date), FEED, "cre-{0}-{1}".format(term, date),
                                    timeout=120).decode("utf-8", "replace")
        except FetchError as exc:
            gaps.append("verbatim report of {0}: no archived copy ({1})".format(
                date, str(getattr(exc, "cause", exc))[:80]))
            continue
        rows = report_turns(page)
        if "</html>" not in page[-2000:]:
            # cut short by the Archive: its items carry the rest, each with its heading
            have = {a for a, _t, _s, _w in rows}
            try:
                items = json.loads(client.get_bytes(ITEMS.format(term, date), FEED,
                                                    "cre-items-{0}-{1}".format(term, date),
                                                    timeout=120, archive=False) or b"[]")
            except (FetchError, ValueError):
                items = []
            for row in items[1:]:
                if "?" in row[0]:
                    continue
                try:
                    ip = client.get_bytes(ARCHIVED.format(row[0]), FEED, "cre-item-" +
                                          row[0].rsplit("/", 1)[-1], timeout=120).decode("utf-8", "replace")
                except FetchError:
                    continue
                rows += [r for r in report_turns(ip) if r[0] not in have]
                have |= {r[0] for r in rows}
        if not rows:
            gaps.append("verbatim report of {0}: archived copy holds no speeches".format(date))
            continue
        day_stored = 0
        for anchor, title, speaker, text in rows:
            if PROCEDURAL.match(text):
                continue
            pid = meps.get(fold(speaker))
            if not pid:
                unmatched[speaker] += 1
                continue
            turns += 1
            res = filt.filter_item(tax, wl, title, text)
            areas = res.issue_areas or []
            if not areas or not on_our_ground(tax, wl, title, res.matched_terms):
                continue
            conn.execute(
                "INSERT INTO eu_speeches (speech_id, person_id, date, debate, excerpt, areas, "
                "matched_terms, tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(speech_id) DO UPDATE SET excerpt=excluded.excerpt, "
                "areas=excluded.areas, matched_terms=excluded.matched_terms, "
                "tier=excluded.tier, last_seen=excluded.last_seen",
                ("CRE-{0}-{1}-{2}".format(term, date, anchor), pid, date, title, text[:EXCERPT],
                 json.dumps(areas), json.dumps(res.matched_terms or []), res.tier, today, today))
            stored += 1
            day_stored += 1
        log("  {0}: {1} of {2} MEP contribution(s) on our ground".format(
            date, day_stored, sum(1 for r in rows if meps.get(fold(r[2])))))
        if not dry_run:
            conn.commit()
    if not days:
        gaps.append("no sitting days of {0} to {1} in the Archive's index".format(since, until))
    if unmatched:
        log("  speakers not matched to an MEP (chair, Commission, Council, or a name "
            "two MEPs share): {0} distinct, {1} turns".format(len(unmatched), sum(unmatched.values())))
    if dry_run:
        conn.rollback()
    else:
        for g in gaps:
            db.record_gap(conn, FEED, g, today)
        conn.commit()
    return turns, stored, gaps


def item_words(client, term, date, wanted, log=print):
    """{anchor: words} for the wanted anchors, from the day's archived items."""
    try:
        rows = json.loads(client.get_bytes(ITEMS.format(term, date), FEED,
                                           "cre-items-{0}-{1}".format(term, date), timeout=120,
                                           archive=False) or b"[]")
    except (FetchError, ValueError) as exc:
        log("  [gap] items of {0}: {1}".format(date, str(getattr(exc, "cause", exc))[:80]))
        return {}
    found = {}
    for row in rows[1:]:
        url = row[0]
        if "?" in url:
            continue
        try:
            page = client.get_bytes(ARCHIVED.format(url), FEED, "cre-item-" + url.rsplit("/", 1)[-1],
                                    timeout=120).decode("utf-8", "replace")
        except FetchError:
            continue
        for anchor, text in contributions(page).items():
            if anchor in wanted:
                found[anchor] = text
        if wanted <= set(found):
            break
    return found


def run(conn, client, today, since=SINCE, until=UNTIL, dry_run=False, tax=None, wl=None,
        log=print):
    tax = tax if tax is not None else filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = wl if wl is not None else filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    by_day = collections.defaultdict(list)
    for ref, pid, date, debate, url in conn.execute(
            "SELECT reference, person_id, date, debate, url FROM eu_debate_turns "
            "WHERE (reference LIKE 'P7_CRE%' OR reference LIKE 'P8_CRE%' OR reference LIKE 'P9_CRE%') "
            "AND date >= ? AND date < ? ORDER BY date", (since, until)):
        m = ANCHOR_REF.search(ref or "")
        if m:
            by_day[(m.group(1), date)].append((m.group(2), pid, debate))
            continue
        t, d = TERM_REF.match(ref or ""), DETAIL.search(url or "")
        if t and d:
            by_day[(t.group(1), date)].append((d.group(1), pid, debate))
    stored = missing = 0
    gaps = []
    for term, date in sorted(by_day, key=lambda k: (k[1], k[0])):
        key = (term, date)
        day_url = (SIDES.format(date.replace("-", "")) if term == "7"
                   else DAY.format(term, date))
        try:
            page = client.get_bytes(day_url, FEED, "cre-{0}-{1}".format(term, date),
                                    timeout=120).decode("utf-8", "replace")
        except FetchError as exc:
            gaps.append("verbatim report of {0}: no archived copy ({1})".format(
                date, str(getattr(exc, "cause", exc))[:80]))
            continue
        words = contributions(page)
        lost = {a for a, _p, _d in by_day[key] if a not in words}
        if lost and term == "8":
            try:
                words.update(contributions(client.get_bytes(
                    SIDES.format(date.replace("-", "")), FEED, "cre-sides-" + date,
                    timeout=120).decode("utf-8", "replace")))
            except FetchError:
                pass
            lost = {a for a, _p, _d in by_day[key] if a not in words}
        if lost:
            words.update(item_words(client, term, date, lost, log=log))
        if not words:
            gaps.append("verbatim report of {0}: archived copy holds no speeches".format(date))
            continue
        day_stored = 0
        for anchor, pid, debate in by_day[key]:
            text = words.get(anchor)
            if not text:
                missing += 1
                continue
            if PROCEDURAL.match(text):
                continue
            res = filt.filter_item(tax, wl, "{0} {1}".format(debate or "", text))
            areas = res.issue_areas or []
            if not areas:
                continue
            conn.execute(
                "INSERT INTO eu_speeches (speech_id, person_id, date, debate, excerpt, areas, "
                "matched_terms, tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(speech_id) DO UPDATE SET excerpt=excluded.excerpt, "
                "areas=excluded.areas, matched_terms=excluded.matched_terms, "
                "tier=excluded.tier, last_seen=excluded.last_seen",
                ("CRE-{0}-{1}-{2}".format(term, date, anchor), pid, date, debate, text[:EXCERPT],
                 json.dumps(areas), json.dumps(res.matched_terms or []), res.tier, today, today))
            stored += 1
            day_stored += 1
        log("  {0}: {1} of {2} contribution(s) stored".format(date, day_stored, len(by_day[key])))
        if not dry_run:
            conn.commit()
    if missing:
        gaps.append("{0} contribution(s) not found under their anchor in the archived "
                    "reports".format(missing))
    if dry_run:
        conn.rollback()
    else:
        for g in gaps:
            db.record_gap(conn, FEED, g, today)
        conn.commit()
    return sum(len(v) for v in by_day.values()), stored, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--since", default=SINCE)
    ap.add_argument("--until", default=UNTIL)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--regate", action="store_true",
                    help="apply the --from-report gate to the rows it stored on --first-seen")
    ap.add_argument("--first-seen", default="2026-12-26")
    ap.add_argument("--years", default="2011,2012,2018")
    ap.add_argument("--from-report", action="store_true",
                    help="list the turns from the reports themselves, not Parltrack (8th term)")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=3.0, max_retries=2)
    today = datetime.date.today().isoformat()
    if args.regate:
        counts = regate(conn, today, args.first_seen, tuple(args.years.split(",")),
                        dry_run=args.dry_run)
        for y, (before, after) in counts.items():
            print("eu-cre-wayback regate {0}: {1} on our ground before, {2} after{3}".format(
                y, before, after, " (dry run)" if args.dry_run else ""))
        conn.close()
        return 0
    if args.from_report:
        turns, stored, gaps = run_from_report(conn, client, today, args.since, args.until,
                                              dry_run=args.dry_run)
    else:
        turns, stored, gaps = run(conn, client, today, args.since, args.until, dry_run=args.dry_run)
    print("eu-cre-wayback: {0} contribution(s) on our ground {1} to {2}, {3} with words {4}; "
          "{5} gap(s).".format(turns, args.since, args.until, stored,
                               "found (dry run)" if args.dry_run else "stored", len(gaps)))
    for g in gaps:
        print("  [gap] " + g)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
