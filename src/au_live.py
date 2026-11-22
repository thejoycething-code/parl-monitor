"""Australia's same-day debate read, for the debate-today feed
(23 October 2026: Chris, 'source the data where we are short').

src/country_live.py reads a country's day through its chamber collector.
Australia's speeches are tools/au_debates.py's (the Hansard XML, through
OpenAustralia, days behind). This module is the adapter, as src/ca_live.py
is Canada's: it reads ONE sitting day's Votes and Proceedings of the House
of Representatives and hands each item of business on our ground to the
live read's Capture run (run.speech). Nothing is stored.

THE SOURCE. HouseLive, live.reps.gov.au, the House's own live site (the
Department of the House's domain; src/au_houselive.py, which already reads
its Daily Program and Notice Paper for the agenda). Its /docs/vp/<date>
re-renders the day's Votes and Proceedings, "first as a proof" and then
final, from ParlInfo, linking the official PDF on aph.gov.au (which answers
us 403 and is never asked). www.aph.gov.au's own Live Minutes are not read
(the same refused host). Measured 23 October 2026 on the proof of Thursday
15 October (no. 90): 29 items for the House and the Federation Chamber, each
with its heading, the record's own text and its divisions, as the page's
data (the Next.js payload, self.__next_f.push strings; long texts are
referenced as '$1d' and given once further on). The proof's publication
time could not be measured on 23 October (the House next sits on 26
October): it is the evening of the sitting day in Canberra, which the 16:45
London read (02:45 or 03:45 the next morning in Canberra) comes after, so
the read is of the London date, which is the Canberra sitting date. One
request a day read; robots.txt (a 404, no rules) is asked at run time.

WHAT A DEBATE IS HERE. One item of the record (a bill, a motion, a matter of
public importance) that was debated ("Debate ensued.", "Debate resumed.",
"Debate continued.", a member "addressing the House") or in which a member
moved or presented something, with each member the record names moving,
presenting or speaking as one row; one unnamed row when nobody is named. The
record does not name every speaker: the count is a floor, as Canada's
Journals. Purely procedural items (the meeting, the adjournment, documents,
messages with no debate) count only when debated.

ON OUR GROUND. The item's text and heading, matched with the shared
taxonomy, joined with the areas the store gives any bill the item links
(ParlInfo 'BillId:r7553', au_bills.areas), read-only.

WHO. The record prints 'Mr Butler', 'Dr M Ryan', 'Mrs McIntosh'. A name
resolves to au_members (the House, current) only on a UNIQUE surname, or
surname and initial; otherwise the label is kept with person_id None.
"""

from __future__ import annotations

import html as htmlmod
import json
import os
import re
import sys
from collections import namedtuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src import filter as filt  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "au"
FEED = "au-live"
SITE = "https://live.reps.gov.au"
VP = SITE + "/docs/vp/{0}"
TAXONOMY = os.path.join(ROOT, "config", "taxonomy.yaml")
HIDDEN_AREAS = (11,)
VERSION = "Votes and Proceedings (House of Representatives, proof or final, via HouseLive)"
CHAMBERS = {"house": "House", "federation": "Federation Chamber"}

Match = namedtuple("Match", "areas terms tier excerpt")

PUSH = re.compile(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', re.S)
TAG = re.compile(r"<[^>]+>")
BILL = re.compile(r"BillId(?:%3A|:)(r\d+)")
DEBATED = re.compile(r"\b(?:Debate|Discussion) (?:ensued|resumed|continued)\b|\baddressing the House\b", re.I)
TITLE = r"(Mr|Ms|Mrs|Miss|Dr)"
NAME = r"((?:[A-Z]\s)?(?:Mc|Mac|O’|O')?[A-Z][A-Za-z’'\-]+)"
MOVER = re.compile(
    r"\b" + TITLE + r"\s+" + NAME + r"(?:\s*\([^)]{0,80}\))?,?\s*(?:pursuant to notice,\s*)?"
    r"(moved|presented a Bill|addressing the House)|\bOn the motion of " + TITLE + r"\s+" + NAME)
PROCEDURAL_HEADINGS = re.compile(r"^(?:Meeting of the|ADJOURNMENT|DOCUMENTS|ATTENDANCE|QUESTIONS|"
                                 r"MEMBERS’ (?:CONSTITUENCY )?STATEMENTS|MINISTERIAL ARRANGEMENTS)", re.I)


def _clean(fragment):
    return " ".join(htmlmod.unescape(TAG.sub(" ", fragment or "")).split())


def payload(page):
    """The page's Next.js payload, its pushed strings joined and decoded."""
    return "".join(json.loads('"' + c + '"') for c in PUSH.findall(page or ""))


def text_ref(data, rid):
    """A '$1d' reference: the text given once as '1d:T<hex byte length>,...'."""
    m = re.search(r"(?<![0-9a-f])" + re.escape(rid) + r":T([0-9a-f]+),", data)
    if not m:
        return None
    return data[m.end():].encode("utf-8")[:int(m.group(1), 16)].decode("utf-8", "replace")


def parse_vp(page):
    """(sitting date, proof?, [item]) from a /docs/vp/<date> page. An item is
    {chamber, number, heading, text, bills, debated, movers: [(label, surname, initial)],
    divisions}."""
    data = payload(page)
    at = data.find('"items":[{"id"')
    if at < 0 or '"sittingDate"' not in data:
        raise ValueError("not a Votes and Proceedings page")
    items, _ = json.JSONDecoder().raw_decode(data[at + len('"items":'):])
    m = re.search(r'"sittingDate":"(\d{4}-\d{2}-\d{2})"', data)
    proof = bool(re.search(r'"proof":true', data))
    out = []
    for it in items:
        raw = []
        for seg in it.get("htmlSegments") or []:
            if isinstance(seg, str) and re.fullmatch(r"\$[0-9a-f]+", seg):
                seg = text_ref(data, seg[1:]) or ""
            raw.append(seg or "")
        html_text = " ".join(raw)
        text = _clean(html_text) or (it.get("fallback") or "")
        movers = []
        for mv in MOVER.finditer(text):
            title, name = (mv.group(1), mv.group(2)) if mv.group(2) else (mv.group(4), mv.group(5))
            initial, _sp, surname = name.rpartition(" ")
            label = "{0} {1}".format(title, name)
            if all(x[0] != label for x in movers):
                movers.append((label, surname, initial or None))
        heading = it.get("navTitle") or ""
        out.append({"chamber": it.get("chamber") or "house", "number": it.get("itemNumber"),
                    "id": it.get("id"), "heading": heading, "text": text,
                    "bills": sorted(set(BILL.findall(html_text))),
                    "debated": bool(DEBATED.search(text)), "movers": movers,
                    "divisions": len(it.get("divisions") or [])})
    return (m.group(1) if m else None), proof, out


def taken(item):
    """An item that is a debate here: debated, or a member moved in it, and
    not a procedural heading unless it was debated."""
    if PROCEDURAL_HEADINGS.search(item["heading"] or ""):
        return item["debated"]
    return item["debated"] or bool(item["movers"]) or bool(item["divisions"])


def fold(text):
    return re.sub(r"[^a-z]", "", (text or "").lower())


class Members:
    """au_members (the House, current) by folded surname: a UNIQUE hit only,
    or surname and first initial."""

    def __init__(self, conn):
        self.by = {}
        try:
            rows = conn.execute("SELECT person_id, name FROM au_members WHERE house='house' AND current=1").fetchall()
        except Exception:                                   # noqa: BLE001 - no store to hand
            rows = []
        for pid, name in rows:
            parts = (name or "").split()
            if parts:
                self.by.setdefault(fold(parts[-1]), []).append((pid, parts[0][:1].upper()))

    def resolve(self, surname, initial=None):
        cands = self.by.get(fold(surname), [])
        if initial:
            cands = [c for c in cands if c[1] == initial[:1].upper()]
        return cands[0][0] if len(cands) == 1 else None


def stored_areas(conn, bills):
    areas, titles = set(), []
    for b in bills:
        try:
            row = conn.execute("SELECT title, areas FROM au_bills WHERE bill_id=?", (b,)).fetchone()
        except Exception:                                   # noqa: BLE001 - no store to hand
            row = None
        if row:
            titles.append(row[0])
            try:
                areas |= set(json.loads(row[1] or "[]"))
            except ValueError:
                pass
    return areas, titles


def classify(tax, wl, item, extra_areas):
    matches = filt.match_passages(tax, wl, item["text"], title=item["heading"])
    areas, terms, excerpt = filt.aggregate_passages(matches)
    tier = min((m.result.tier for m in matches if m.result.tier), default=None)
    areas = set(areas) | set(extra_areas or [])
    if extra_areas and not tier:
        tier = 2
    return sorted(areas), list(terms), tier, excerpt or (item["heading"] if areas else None)


def on_our_ground(areas):
    return any(a not in HIDDEN_AREAS for a in (areas or []))


def from_vp(run, date, url, page, tax, wl):
    """Hand each item on our ground to run.speech. Returns (items, matched)."""
    day, _proof, items = parse_vp(page)
    if day and day != date:
        raise ValueError("the page is the record of {0}, not {1}".format(day, date))
    names = Members(run.conn)
    matched = 0
    for it in items:
        if not taken(it):
            continue
        extra, _titles = stored_areas(run.conn, it["bills"])
        areas, terms, tier, excerpt = classify(tax, wl, it, extra)
        if not on_our_ground(areas):
            continue
        matched += 1
        did = "{0}-vp/{1}/{2}".format(it["chamber"], date, it["bills"][0] if it["bills"] else it["number"] or it["id"])
        for label, surname, initial in it["movers"] or [(None, None, None)]:
            run.speech({"chamber": CHAMBERS.get(it["chamber"], it["chamber"]), "debate_id": did,
                        "debate": it["heading"] or "(untitled)", "speaker": label,
                        "person_id": names.resolve(surname, initial) if surname else None,
                        "role": "moved" if surname else None, "date": date, "url": url,
                        "debated": it["debated"], "source": "votes-and-proceedings"},
                       Match(list(areas), list(terms), tier, excerpt))
    return len(items), matched


def _taxonomies():
    return filt.load_taxonomy(TAXONOMY), filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])


def speeches(run):
    """The House's Votes and Proceedings for run.today, to run.speech()."""
    date = run.today
    url = VP.format(date)
    try:
        page = run.client.get_text(url, FEED, "vp-" + date)
    except FetchError as exc:
        if "404" in str(exc):
            run.log("  [house] no Votes and Proceedings for {0} (no sitting, or not out yet)".format(date))
            return
        run.gap("Votes and Proceedings for {0} unreadable: {1}".format(date, str(exc)[:120]))
        return
    tax, wl = _taxonomies()
    try:
        n, matched = from_vp(run, date, url, page, tax, wl)
    except ValueError as exc:
        if "not a Votes and Proceedings page" in str(exc):
            run.log("  [house] no Votes and Proceedings for {0} (no sitting, or not out yet)".format(date))
            return
        run.gap("Votes and Proceedings for {0}: {1}".format(date, str(exc)[:120]))
        return
    run.read("house-vp/" + date, "speeches", date, VERSION, n, matched, len(page))
