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
        paras[0] = re.sub(r"^.{0,200}?\s[\u2013-]\s", "", paras[0], count=1)
        out[m.group(1)] = " ".join(paras)
    return out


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
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=3.0, max_retries=2)
    today = datetime.date.today().isoformat()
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
