"""The US House's same-day debate read, for the debate-today feed
(23 October 2026: Chris, 'source the data where we are short').

src/country_live.py reads a country's day through its chamber collector.
The US speeches are tools/us_record.py's (the Congressional Record, from
GovInfo, the NEXT day at the earliest). This module is the adapter, as
src/ca_live.py is Canada's: it reads ONE legislative day of the House's
floor proceedings and hands each item of business on our ground to the
live read's Capture run (run.speech). Nothing is stored.

THE SOURCE. The Clerk of the House's House Floor Proceedings
(clerk.house.gov/FloorSummary), kept by the Clerk's floor staff DURING the
sitting: every floor action, timestamped to the second, each bill's actions
under its number (<action_item>H.R. 5334</action_item>), with the member who
moved, called up or offered it. The page's own "Download this Day" link is
an XML file per legislative day, https://clerk.house.gov/floor/<YYYYMMDD>.xml
(public domain, 17 U.S.C. 105, as the file says). Measured 23 October 2026:
the 22 October file (a pro forma day) carried every action to 3:04 pm with
pubDate 01:45 the next morning, each action's own update-date-time minutes
after it happened; 16 September's (170 actions, 22 bills) ran from 9:00 am
to the evening. clerk.house.gov's robots.txt is asked at run time
(src/robots_guard). One request a day read. The Senate's floor record
(www.senate.gov) is read only from GitHub's network for the division watch
and is not read here.

WHAT A DEBATE IS HERE. One bill or resolution taken on the floor that day:
its actions under one <action_item>, kept when it was DEBATED ("DEBATE - The
House proceeded with forty minutes of debate on H.R. 9497.") or a member
moved, called up or offered something in it, with the member the Clerk names
doing so as one row ('moved'); one unnamed row when nobody is named. Purely
procedural motions (to adjourn, to table, to reconsider) are not counted, nor
a demand for the yeas and nays. The Clerk does not name the other speakers:
the speaker count is a floor ("members named moving"), as Canada's Journals.

ON OUR GROUND. The item's actions and the bill's printed title, matched
with the shared taxonomy (src/filter.match_passages), joined with the areas
the store already gives the bill (us_bills.areas: taxonomy and
config/watchlist-us.yaml BY KEY, '119/hr/5334'), read-only from the attached
store; area 11 alone is not our ground (tools/us_record.HIDDEN_AREAS).

WHO. The Clerk prints 'Mr. Comer', 'Ms. Lee (FL)', 'Mr. Green of Texas'. A
name resolves to us_members (House, read-only) only on a UNIQUE surname, or
surname and state; otherwise the label is kept with person_id None. Never
guessed.

WHICH DAY. The 16:45 London read is late morning in Washington, often
before the House has done its main business; like Canada, --all reads the
PREVIOUS weekday (QUALIFYING['us']['day']), complete by then. --date reads
any day, and a read during the sitting is possible (live True).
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
from src import us_store  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "us"
FEED = "us-live"
DAY_XML = "https://clerk.house.gov/floor/{0}.xml"
PAGE = "https://clerk.house.gov/FloorSummary"
TAXONOMY = os.path.join(ROOT, "config", "taxonomy.yaml")
HIDDEN_AREAS = (11,)
VERSION = "House Floor Proceedings (Clerk of the House, during the sitting)"

Match = namedtuple("Match", "areas terms tier excerpt")

ACTION = re.compile(r"<floor_action\b([^>]*)>(.*?)</floor_action>", re.S)
ITEM = re.compile(r"<action_item>(.*?)</action_item>", re.S)
DESC = re.compile(r"<action_description>(.*?)</action_description>", re.S)
TIME = re.compile(r'<action_time[^>]*for-search="(\d{8}T[\d:]+)"')
CONGRESS = re.compile(r'<legislative_congress congress="(\d+)"')
DAY = re.compile(r'<legislative_day date="(\d{8})"')
TAG = re.compile(r"<[^>]+>")
DEBATED = re.compile(r"^DEBATE\b|\bproceeded with .{0,40}\bdebate\b", re.I)
# 'Mr. Comer moved', 'Ms. Lee (FL) moved', 'Mr. Green of Texas called up',
# 'Mr. McCaul called up', 'Mrs. Miller-Meeks offered an amendment'.
MOVER = re.compile(
    r"\b(?:Mr|Ms|Mrs|Miss|Dr)\.\s+((?:Mc|Mac|O'|Van |De |La |Del )?[A-Z][A-Za-z'\-]+"
    r"(?:\s(?:[A-Z][a-z]+|[A-Z]\.))?)(?:\s\(([A-Z]{2})\)|\sof\s([A-Z][a-z]+(?:\s[A-Z][a-z]+)?))?"
    r",?\s(moved|called up|offered)\b(.{0,60})")
PROCEDURAL = re.compile(r"^\s*(?:that the House do now adjourn|to adjourn|to table|to reconsider|"
                        r"that the Committee rise)", re.I)
BILL_TYPES = (("H. Con. Res.", "hconres"), ("S. Con. Res.", "sconres"), ("H.J. Res.", "hjres"),
              ("H. J. Res.", "hjres"), ("S.J. Res.", "sjres"), ("S. J. Res.", "sjres"),
              ("H. Res.", "hres"), ("S. Res.", "sres"), ("H.R.", "hr"), ("S.", "s"))
STATES = {"Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA",
          "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE", "Florida": "FL", "Georgia": "GA",
          "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS",
          "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA",
          "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS", "Missouri": "MO", "Montana": "MT",
          "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ",
          "New Mexico": "NM", "New York": "NY", "North Carolina": "NC", "North Dakota": "ND",
          "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR", "Pennsylvania": "PA", "Rhode Island": "RI",
          "South Carolina": "SC", "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT",
          "Vermont": "VT", "Virginia": "VA", "Washington": "WA", "West Virginia": "WV",
          "Wisconsin": "WI", "Wyoming": "WY"}
SUFFIX = re.compile(r",?\s+(?:Jr\.?|Sr\.?|II|III|IV)$")


def _clean(fragment):
    return " ".join(htmlmod.unescape(TAG.sub(" ", fragment or "")).split())


def fold(text):
    return re.sub(r"[^a-z]", "", (text or "").lower())


def bill_key(congress, item):
    """'H.R. 5334' -> '119/hr/5334'; None for anything else."""
    item = " ".join((item or "").split())
    for prefix, kind in BILL_TYPES:
        if item.startswith(prefix):
            num = item[len(prefix):].strip()
            if num.isdigit():
                return "{0}/{1}/{2}".format(int(congress), kind, int(num))
    return None


def parse_day(xml):
    """(date ISO, congress, [item dict]) from one day's floor XML. An item is
    {item, actions: [(time, text)], debated, movers: [(label, surname, state)]},
    in the order first seen on the floor (the file runs newest first)."""
    if "<floor_actions" not in (xml or "") and "<legislative_activity" not in (xml or ""):
        raise ValueError("not a House floor proceedings file")
    m = DAY.search(xml)
    date = None
    if m:
        d = m.group(1)
        date = "{0}-{1}-{2}".format(d[:4], d[4:6], d[6:])
    congress = int(CONGRESS.search(xml).group(1)) if CONGRESS.search(xml) else None
    acts = []
    for attrs, body in ACTION.findall(xml):
        item = ITEM.search(body)
        desc = DESC.search(body)
        t = TIME.search(body)
        acts.append((t.group(1) if t else "", _clean(item.group(1)) if item else None,
                     _clean(desc.group(1)) if desc else ""))
    acts.sort(key=lambda a: a[0])
    items = {}
    for when, item, text in acts:
        if not item:
            continue
        it = items.setdefault(item, {"item": item, "actions": [], "debated": False, "movers": [],
                                     "first": when})
        it["actions"].append((when, text))
        if DEBATED.search(text):
            it["debated"] = True
        for mv in MOVER.finditer(text):
            surname, state, of_state, verb, rest = mv.groups()
            if verb == "moved" and PROCEDURAL.search(rest or ""):
                continue
            surname = SUFFIX.sub("", surname)
            state = state or STATES.get(of_state or "")
            label = "Rep. {0}{1}".format(surname, " ({0})".format(state) if state else "")
            if all(x[0] != label for x in it["movers"]):
                it["movers"].append((label, surname, state))
    return date, congress, sorted(items.values(), key=lambda i: i["first"])


def printed_title(item):
    """The bill's title as the Clerk quotes it ('H.R. 9497 — "To provide ..."')."""
    for _w, text in item["actions"]:
        m = re.search(r'[—-]\s*[“"](.+?)[”"]', text)
        if m:
            return m.group(1)
    return None


class Members:
    """us_members (House) by folded surname: a UNIQUE hit only, or surname and state."""

    def __init__(self, conn):
        self.by = {}
        try:
            rows = conn.execute("SELECT bioguide, name, state FROM us_members WHERE chamber='house'").fetchall()
        except Exception:                                   # noqa: BLE001 - no store to hand
            rows = []
        for bio, name, state in rows:
            parts = SUFFIX.sub("", name or "").split()
            if not parts:
                continue
            keys = {fold(parts[-1])}
            if len(parts) >= 3 and parts[-2][:1].isupper() and not parts[-2].endswith("."):
                keys.add(fold(" ".join(parts[-2:])))       # 'Van Epps', 'Miller-Meeks' stays one word
            for k in keys:
                self.by.setdefault(k, []).append((bio, state))

    def resolve(self, surname, state=None):
        cands = self.by.get(fold(surname), [])
        if state:
            cands = [c for c in cands if c[1] == state]
        return cands[0][0] if len(cands) == 1 else None


def stored_bill(conn, key):
    """(title, areas) of a bill in the attached store, or (None, [])."""
    if not key:
        return None, []
    try:
        row = conn.execute("SELECT title, areas FROM us_bills WHERE bill_key=?", (key,)).fetchone()
    except Exception:                                       # noqa: BLE001 - no store to hand
        row = None
    if not row:
        return None, []
    try:
        return row[0], list(json.loads(row[1] or "[]"))
    except ValueError:
        return row[0], []


def classify(tax, wl, item, key, title, stored_areas):
    text = "\n".join(t for _w, t in item["actions"])
    heading = title or printed_title(item) or item["item"]
    matches = filt.match_passages(tax, wl, text, title=heading)
    areas, terms, excerpt = filt.aggregate_passages(matches)
    tier = min((m.result.tier for m in matches if m.result.tier), default=None)
    areas = set(areas) | set(stored_areas or [])
    watched = us_store.watchlist().get(key) if key else None
    if watched:
        areas |= set(watched[0])
        terms = list(terms) + ["watch:" + key]
    if stored_areas and not tier:
        tier = 2
    return sorted(areas), list(terms), tier, excerpt or (heading if areas else None)


def on_our_ground(areas):
    return any(a not in HIDDEN_AREAS for a in (areas or []))


def from_day(run, date, url, xml, tax, wl):
    """Hand each item on our ground to run.speech. Returns (items, matched)."""
    day, congress, items = parse_day(xml)
    if day and day != date:
        raise ValueError("the file is the legislative day of {0}, not {1}".format(day, date))
    names = Members(run.conn)
    matched = 0
    for it in items:
        if not (it["debated"] or it["movers"]):
            continue
        key = bill_key(congress or 0, it["item"])
        title, stored = stored_bill(run.conn, key)
        areas, terms, tier, excerpt = classify(tax, wl, it, key, title, stored)
        if not on_our_ground(areas):
            continue
        matched += 1
        heading = "{0}: {1}".format(it["item"], title or printed_title(it) or "(untitled)")
        for label, surname, state in it["movers"] or [(None, None, None)]:
            run.speech({"chamber": "House", "debate_id": "house-floor/{0}/{1}".format(date, key or fold(it["item"])),
                        "debate": heading, "speaker": label,
                        "person_id": names.resolve(surname, state) if surname else None,
                        "role": "moved" if surname else None, "date": date,
                        "time": it["first"][9:14] if it["first"] else None, "url": PAGE,
                        "debated": it["debated"], "source": "floor"},
                       Match(list(areas), list(terms), tier, excerpt))
    return len(items), matched


def _taxonomies():
    return filt.load_taxonomy(TAXONOMY), filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])


def speeches(run):
    """The House's floor proceedings for run.today, to run.speech()."""
    date = run.today
    url = DAY_XML.format(date.replace("-", ""))
    try:
        xml = run.client.get_text(url, FEED, "floor-" + date)
    except FetchError as exc:
        if "404" in str(exc):
            run.log("  [house] no floor proceedings for {0} (the House did not sit)".format(date))
            return
        run.gap("House floor proceedings for {0} unreadable: {1}".format(date, str(exc)[:120]))
        return
    tax, wl = _taxonomies()
    try:
        n, matched = from_day(run, date, url, xml, tax, wl)
    except ValueError as exc:
        run.gap("House floor proceedings for {0}: {1}".format(date, str(exc)[:120]))
        return
    run.read("house-floor/" + date, "speeches", date, VERSION, n, matched, len(xml))
