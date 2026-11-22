"""Ireland's same-day debate read, for the 16:45 debate-today feed (21 October 2026).

src/country_live.py reads a country's day through its chamber collector
(tools/<cc>_chamber.py, src/chamber_store.py). Ireland has no such
collector: its speeches are tools/ie_debates.py's, a weekly reader of the
Oireachtas Open Data API with its own table (ie_speeches) and its own rule
for what a speech on our ground is (classify_speech). This module is the
adapter: it reads ONE day's Dáil and Seanad records and hands each speech on
our ground to the live read's Capture run (run.speech), exactly as a chamber
collector would. Nothing is stored; the classification is ie_debates'
own, unchanged, so the feed and the weekly can never disagree about what a
speech on our ground is.

WHY IRELAND QUALIFIES. Measured on 21 October 2026 (a Wednesday sitting):
the Dáil's debate record for the day, data.oireachtas.ie
/akn/ie/debateRecord/dail/2026-10-21/debate/mul@/main.xml, was already
online with 320 speeches, Last-Modified 19:56 Irish time and its last
recordedTime 16:50: an unrevised record about three hours behind the
chamber, re-issued through the day. The previous day's record (20 October)
was last re-issued at 14:30 the next day, the revision the weekly reads
again (ie_debates.REREAD_DAYS). So a read at 16:45 sees the morning's and
early afternoon's business, and a read in the evening most of the day.

WHY THE XML AND NOT THE API. The weekly reads /v1/debates on
api.oireachtas.ie, whose records carry the same sections and utterances
inline. On the evening of 21 October 2026 the API answered 503 to every
request (and www.oireachtas.ie 405), while the record files on
data.oireachtas.ie answered normally. The record file is the API's own
source (each API record lists it under formats.xml), one fetch per House
per day, and is read here, turned into the API's shape (record_from_akn) so
ie_debates.speeches_in reads it unchanged. data.oireachtas.ie is an S3
bucket: a day with no record (the House did not sit, or nothing is out
yet) answers 403 AccessDenied, not 404, so a 403 or 404 there is "nothing
published", not a gap. Any other failure is a [gap].

WHAT A DEBATE IS HERE. One debate section of one House's day
('dail/2026-10-21/dbsect_5'): every member's speech in it, as
ie_debates.speeches_in groups them. Oral PQ sections are skipped there and
so here. A speech's areas follow classify_speech: the member's own words,
or (for a long speech whose words matched nothing) the section's bill on
the watchlist or by its short title, or a section heading on our ground.

NO LIVE READ. tools/country_live_debate.py sets members' words against
their recorded votes through src/country5ca.py, which has no Irish spec
(Ireland's readings are src/ie_5ca, a different shape). So Ireland gets the
debate-today read and the feed, not the live read: country_live.LIVE_READ.
"""

from __future__ import annotations

import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import namedtuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.join(ROOT, "tools") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import filter as filt  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "ie"
FEED = "ie-live"
HOUSES = (("dail", "Dáil"), ("seanad", "Seanad"))
DATA = "https://data.oireachtas.ie"
RECORD = DATA + "/akn/ie/debateRecord/{0}/{1}/debate/mul@/main.xml"
VERSION = "unrevised (same-day record)"

Match = namedtuple("Match", "areas terms tier excerpt")


def _local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _text(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def _child(el, name):
    for c in el:
        if _local(c.tag) == name:
            return c
    return None


def record_from_akn(xml_text, house, date):
    """One House's day, from its Akoma Ntoso record, in the API's shape
    ({'debateRecord': {uri, date, house, debateSections}}) so that
    tools/ie_debates.speeches_in reads it. Each debate section (nested ones
    too) keeps only its own speeches, as the API's sections do."""
    root = ET.fromstring(xml_text.encode("utf-8") if isinstance(xml_text, str) else xml_text)
    people = {}
    house_no = None
    for el in root.iter():
        name = _local(el.tag)
        if name == "TLCPerson":
            href = el.get("href") or ""
            people[el.get("eId")] = {"memberCode": href.rsplit("/", 1)[-1] if "/member/id/" in href else None,
                                     "showAs": el.get("showAs")}
        elif name == "FRBRauthor" and house_no is None:
            hit = re.search(r"/house/{0}/(\d+)$".format(house), el.get("href") or "")
            if hit:
                house_no = hit.group(1)
    sections = []
    for el in root.iter():
        if _local(el.tag) != "debateSection":
            continue
        texts = []
        for sp in el:
            if _local(sp.tag) != "speech":
                continue
            who = people.get((sp.get("by") or "").lstrip("#"), {})
            label = _text(_child(sp, "from"))
            paras = [_text(p) for p in sp if _local(p.tag) == "p"]
            body = "\n".join(p for p in paras if p)
            texts.append({"textType": "speech",
                          "speaker": {"memberCode": who.get("memberCode"), "showAs": who.get("showAs")},
                          "text": (label + " " + body).strip() if label else body})
        sections.append({"debateSection": {
            "debateSectionId": el.get("eId"), "debateType": el.get("name"),
            "showAs": _text(_child(el, "heading")) or None, "bill": {}, "text": texts}})
    return {"debateRecord": {
        "uri": "{0}/akn/ie/debateRecord/{1}/{2}/debate/main".format(DATA, house, date),
        "date": date,
        "house": {"houseCode": house, "houseNo": house_no, "chamberType": "house",
                  "showAs": dict(HOUSES).get(house)},
        "debateSections": sections}}


def _collector():
    import ie_debates  # noqa: E402  (tools/ie_debates.py)
    return ie_debates


def speeches(run):
    """The day's Dáil and Seanad speeches on our ground, to run.speech()."""
    deb = _collector()
    roll = deb.roll
    tax = filt.load_taxonomy(deb.TAXONOMY)
    wl = roll.empty_watchlist()
    try:
        parties = roll.PartyBook(run.conn)
    except Exception:                                   # noqa: BLE001 - a store without the table
        parties = None
    bills = deb.Bills(run.conn, tax, wl, watch=_watch())
    date = run.today
    for house, label in HOUSES:
        if run.out_of_time("Oireachtas records", run.docs):
            return
        url = RECORD.format(house, date)
        try:
            raw = run.client.get_text(url, FEED, "{0}-{1}".format(house, date))
        except FetchError as exc:
            if getattr(exc, "host_skipped", None) is None and re.search(r"HTTP Error (403|404)", str(exc)):
                run.log("  [{0}] no record for {1} yet".format(house, date))
                continue
            run.gap("{0} record for {1} unreadable: {2}".format(
                label, date, str(getattr(exc, "cause", None) or exc)[:120]))
            continue
        try:
            rec = record_from_akn(raw, house, date)
            got = list(deb.speeches_in(rec))
        except (ET.ParseError, KeyError, TypeError, ValueError, AttributeError) as exc:
            run.gap("{0} record for {1} unparseable: {2}".format(label, date, str(exc)[:120]))
            continue
        matched = 0
        for sp in got:
            try:
                sp["bill_key"] = bills.key(sp["record_uri"], sp["section"], sp["section_bill"])
            except Exception:                           # noqa: BLE001 - no ie_bill_debates to hand
                sp["bill_key"] = sp["section_bill"]
            own, areas, _src, terms, tier, excerpt = deb.classify_speech(tax, wl, sp, bills)
            if not roll.on_our_ground(areas):
                continue
            matched += 1
            party = parties.at(sp["member_code"], date, sp["house_key"]) if parties else None
            run.speech({"chamber": label, "debate_id": "{0}/{1}/{2}".format(house, date, sp["section"]),
                        "debate": sp["title"] or "(untitled)", "speaker": sp["speaker"],
                        "party": party, "role": sp["role"] or "member", "person_id": sp["member_code"],
                        "date": date, "url": sp["url"]},
                       Match(list(areas), list(terms or []), tier, excerpt))
        run.read("{0}/{1}".format(house, date), "speeches", date, VERSION, len(got), matched, len(raw))


def _watch():
    """The Irish watchlist by bill key, or {} when it cannot be read."""
    try:
        from src import ie_store
        return ie_store.watchlist()
    except Exception:                                   # noqa: BLE001
        return {}
