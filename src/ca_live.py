"""Canada's same-day debate read, for the debate-today feed (22 October 2026).

src/country_live.py reads a country's day through its chamber collector.
Canada's speeches are tools/ca_hansard.py's (the House) and
tools/ca_senate_debates.py's (the Senate), weekly readers with their own
tables. This module is the adapter, as src/ie_live.py is Ireland's: it reads
ONE day of the Senate's record and hands each item on our ground to the live
read's Capture run (run.speech). Nothing is stored; the classification is the
Senate collector's own (the English taxonomy plus config/watchlist-ca.yaml,
the bill's long title from ca_bills joined on parliament, session and number,
never the number alone), so the feed and the weekly agree on what is on our
ground.

WHAT IS PUBLISHED THE SAME DAY. Measured on Wednesday 21 October 2026, a
sitting day for both Houses, between 00:00 and 01:30 London time (20:00 to
21:30 in Ottawa), every route asked through src/robots_guard:

  * THE SENATE'S JOURNALS: YES. The unrevised Journals of the Senate for the
    day, issue 94, /en/content/sen/chamber/451/journals/094jr_2026-10-21-e,
    were linked from the session's journals index by 20:06 Ottawa time; the
    sitting rose at 15:25. They are the minutes, not the words: every item
    of business taken (a bill and its stage, a motion, a committee report,
    an inquiry), whether it was debated ("After debate," / "Debate."), each
    senator who MOVED something in it (the motion, an amendment, the
    adjournment of the debate), the result of every question put, and each
    recorded division with how every senator voted. They do not name the
    other speakers. sencanada.ca's robots.txt is empty: everything allowed.
  * THE SENATE'S DEBATES (Hansard): NOT THE SAME DAY. The 21 October
    Debates were not in the index by 21:30 Ottawa time, while the 20
    October Debates were. When the Debates for the day are out, this module
    reads them instead of the Journals: every senator's speech, attributed
    and matched exactly as the weekly does.
  * THE HOUSE OF COMMONS: NOTHING. The Hansard XML the weekly reads is the
    edited Debates of the next day; the unedited same-day "blues" are not
    published on any public route. And since 21 October 2026 www.ourcommons.ca,
    www.noscommunes.ca and www.parl.ca answer 403 from the Azure Application
    Gateway ("System error") to the laptop and to the Mac Mini alike, for
    every path including robots.txt: the House's Journals, its Status of
    House Business, the Projected Order of Business and the written-questions
    site cannot be read at all until that lifts. Never worked around.
  * ParlVu (parlvu.parl.gc.ca), the House's video and closed captions:
    robots.txt "Disallow: /" for every agent. Not read.
  * openparliament.ca: a volunteer's mirror of the edited Hansard (next day
    at best); its API host's robots.txt disallows us. Not a same-day source.

So Canada qualifies on the SENATE, after its sitting, the same evening in
Ottawa: live False. A House debate never reaches this feed.

WHICH DAY. The 16:45 London task (ops/scheduled-tasks/debate-day-net.md)
runs at 11:45 in Ottawa, before the Senate sits (14:00 Tuesday and
Wednesday, 13:30 Thursday). Read for the London date it would always find
nothing. So --all reads Canada for the PREVIOUS weekday
(country_live.read_date, QUALIFYING['ca']['day'] = 'previous'): yesterday's
Journals, published the evening before, and its Debates if they are out by
then. A Monday read is of Friday, when the Senate seldom sits; STEP 1C then
keeps the last committed file. --date reads any day by hand.

WHAT A DEBATE IS HERE. From the Debates: one subject (h2, h3 and the bill)
of the sitting, every senator's speech in it. From the Journals: one item
of business (a bill, a motion, an inquiry) that was debated or moved that
day, with the senators the Journals name as moving in it, each as one row
('moved'); a bill's items of the day are one debate. Seconders are not
counted (a seconder does not speak), nor the original mover of a motion
whose debate is merely resumed, nor a purely procedural motion's mover
(placing a bill on the Orders, adjourning the debate, referring it:
PROCEDURAL).
The speaker count is therefore a floor ("senators named moving"), and the
feed's key-debate rule (five speakers) will seldom fire from the Journals
alone: a watched agenda point with two named movers still does.

WHO. The Journals print surnames only ("the Honourable Senator Wells
(Alberta)"). A name resolves to ca_senators (read-only, from the attached
store) only on a UNIQUE surname, or surname and province; otherwise the
label is kept with person_id None. Never guessed.
"""

from __future__ import annotations

import html as htmlmod
import importlib.util
import os
import re
import sys
from collections import namedtuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src import ca_store  # noqa: E402
from src import filter as filt  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "ca"
FEED = "ca-live"
SESSION = "45-1"
BASE = "https://sencanada.ca"
JOURNALS_INDEX = BASE + "/en/in-the-chamber/journals/{0}"
DEBATES_INDEX = BASE + "/en/in-the-chamber/debates/{0}"
JOURNAL_PATH = re.compile(
    r"^/en/content/sen/chamber/(\d{3,4})/journals/(\d{3})jr_(\d{4}-\d{2}-\d{2})-e$", re.I)
HREF = re.compile(r'href="([^"]*)"', re.I)
TOKEN = re.compile(r"<(h[1-4]|p|center|hr)\b([^>]*)>(?:(.*?)</\1\s*>)?", re.S | re.I)
TAG = re.compile(r"<[^>]+>")
CONTENT_START = re.compile(r"<h[23]\b[^>]*>\s*PRAYERS\s*</h[23]\s*>", re.I)
CONTENT_END = re.compile(
    r"<h2\b[^>]*>\s*DOCUMENTS DEPOSITED|<h2\b[^>]*>\s*Changes in Membership|id=\"backtotop\"|"
    r"<footer\b", re.I)
# An item of business begins with one of these (else a heading, or "o o o").
ITEM_START = re.compile(
    r"^(?:Resuming debate|The Senate resumed debate|(?:Second|Third) reading of|"
    r"Consideration of|Order No\.|Resuming the|The Senate proceeded to the consideration)", re.I)
DEBATED = re.compile(r"\bAfter debate\b|^Debate\.$|\bfurther debate on the motion be adjourned\b",
                     re.I | re.M)
POSTPONED = re.compile(r"\bwas called and postponed\b", re.I)
# "The Honourable Senator Wells (Alberta) moved", "In amendment, the Honourable
# Senator Bernard moved", "The Honourable Senator Moreau, P.C., moved".
MOVER = re.compile(
    r"Honourable Senator ([A-ZÀ-Ý][\w'’\-]+(?:[ \-][A-ZÀ-Ý][\w'’\-]+)?)"
    r"(?:\s*\(([^)]{2,40})\))?(?:,\s*P\.C\.,?)?\s+moved\b([^.]{0,400})")
# A motion that is procedure, not a speech: placing a bill on the Orders,
# adjourning a debate or the Senate, referring or printing. Its mover is not
# counted as having taken part in the debate.
PROCEDURAL = re.compile(
    r"placed on the Orders of the Day|be adjourned|do now adjourn|be referred to|"
    r"be printed|leave be granted|be authorized to (?:meet|sit)", re.I)
VERSION_JOURNALS = "Journals of the Senate (unrevised, same evening)"
VERSION_DEBATES = "Debates of the Senate"

Match = namedtuple("Match", "areas terms tier excerpt")


def _clean(fragment):
    return " ".join(htmlmod.unescape(TAG.sub(" ", fragment or "")).split())


def _load(name):
    spec = importlib.util.spec_from_file_location(
        "{0}_for_live".format(name), os.path.join(ROOT, "tools", "{0}.py".format(name)))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_SD = None


def senate_debates():
    """tools/ca_senate_debates.py (which loads tools/ca_hansard.py), once."""
    global _SD
    if _SD is None:
        _SD = _load("ca_senate_debates")
    return _SD


# ------------------------------------------------------------------- the indexes

def journal_links(page, session=SESSION):
    """{date: url} for every sitting the journals index links. Backslash and
    forward-slash hrefs alike (the "latest" box is forward-slash), this
    session's folder only. URLs come only from the index, never built."""
    parl, sess = session.split("-")
    want = "{0}{1}".format(parl, sess)
    out = {}
    for href in HREF.findall(page or ""):
        path = htmlmod.unescape(href).replace("\\", "/")
        hit = JOURNAL_PATH.match(path)
        if hit and hit.group(1) == want:
            out[hit.group(3)] = BASE + path
    return out


def debate_links(page, session=SESSION):
    """{date: sitting dict} from the debates index (ca_senate_debates.parse_index)."""
    return {s["date"]: s for s in senate_debates().parse_index(page, session)}


# ------------------------------------------------------------------- the Journals

def parse_journal(page):
    """[{heading, subject, bill, text, debated, movers: [(surname, province)]}]
    for each item of business in a day's Journals, in order. Raises
    ValueError when the page is not a day's Journals (a soft-404 or a
    redesign): that is a gap, never an empty day."""
    page = page or ""
    start = CONTENT_START.search(page)
    if not start or "Journals of the Senate" not in page:
        raise ValueError("no PRAYERS heading: not a day's Journals (markup changed?)")
    end = CONTENT_END.search(page, start.end())
    region = page[start.end():end.start() if end else len(page)]
    items, cur = [], None
    h2 = h3 = None

    def close():
        if cur and cur["paras"]:
            items.append(cur)

    for m in TOKEN.finditer(region):
        tag, attrs, body = m.group(1).lower(), m.group(2) or "", m.group(3) or ""
        text = _clean(body)
        if tag == "h2":
            close()
            cur, h2, h3 = None, text or None, None
            continue
        if tag in ("h3", "h4"):
            close()
            cur, h3 = None, text or None
            continue
        if tag == "hr" or (tag == "center" and "o o o" in text):
            close()
            cur = None
            continue
        if tag != "p" or not text:
            continue
        if cur is None or ITEM_START.match(text):
            close()
            cur = {"h2": h2, "h3": h3, "paras": []}
        cur["paras"].append(text)
    close()
    out = []
    for it in items:
        text = "\n".join(it.pop("paras"))
        bill = senate_debates().han.BILL.search(text)
        movers = []
        for hit in MOVER.finditer(text):
            if PROCEDURAL.search(hit.group(3) or ""):
                continue
            who = (hit.group(1), (hit.group(2) or "").strip() or None)
            if who not in movers:
                movers.append(who)
        out.append({"heading": it["h3"] or it["h2"], "rubric": it["h2"],
                    "subject": " — ".join(x for x in (it["h2"], it["h3"]) if x) or None,
                    "bill": "{0}-{1}".format(bill.group(1), bill.group(2)) if bill else None,
                    "text": text, "debated": bool(DEBATED.search(text)),
                    "postponed": bool(POSTPONED.search(text)), "movers": movers})
    return out


def taken(item):
    """An item counts as a debate that ran when it was debated, or a senator
    moved in it (moving a reading is a speech); a postponed order does not."""
    return (item["debated"] or bool(item["movers"])) and not (
        item["postponed"] and not item["debated"])


class Surnames:
    """ca_senators by folded surname (and province): a UNIQUE hit only."""

    def __init__(self, conn):
        self.by = {}
        try:
            rows = conn.execute("SELECT person_id, name, province FROM ca_senators").fetchall()
        except Exception:                                   # noqa: BLE001 - no store to hand
            rows = []
        for pid, name, prov in rows:
            last = (name or "").partition(",")[0]
            key = senate_debates().namefold(last)
            if key:
                self.by.setdefault(key, []).append((pid, senate_debates().namefold(prov or "")))

    def resolve(self, surname, province=None):
        cands = self.by.get(senate_debates().namefold(surname), [])
        if province:
            cands = [c for c in cands if c[1] == senate_debates().namefold(province)]
        return cands[0][0] if len(cands) == 1 else None


# ------------------------------------------------------------------- matching

def _bill_title(conn, bill):
    if not bill:
        return None
    parl, sess = SESSION.split("-")
    try:
        return senate_debates().long_title(conn, int(parl), int(sess), bill)
    except Exception:                                       # noqa: BLE001 - no ca_bills to hand
        return None


def classify(tax, wl, text, subject, bill, long_title):
    """Match one item or speech exactly as the Senate collector does."""
    title = ca_store.speech_title(subject, bill, long_title)
    matches = filt.match_passages(tax, wl, text or "", title=title)
    areas, terms, excerpt = filt.aggregate_passages(matches)
    tier = min((m.result.tier for m in matches if m.result.tier), default=None)
    return areas, terms, tier, excerpt


def _taxonomies():
    sd = senate_debates()
    return filt.load_taxonomy(sd.TAXONOMY), filt.load_watchlist(sd.WATCHLIST)


# ------------------------------------------------------------------- the read

def _roster(cls, conn):
    """sd.Senators / sd.Members, or an empty one when no store is attached
    (every name then stays unresolved: never guessed)."""
    try:
        return cls(conn)
    except Exception:                                       # noqa: BLE001 - no table to hand
        empty = cls.__new__(cls)
        empty.by = {}
        return empty


def from_debates(run, sitting, page, tax, wl):
    """Hand each speech on our ground in a day's Senate Debates to run.speech.
    Returns (interventions, matched)."""
    sd = senate_debates()
    problem, ivs = sd.parse_sitting(page)
    if problem:
        raise ValueError(problem)
    sd.attribute(ivs, _roster(sd.Senators, run.conn), _roster(sd.Members, run.conn))
    titles, matched = {}, 0
    for iv in ivs:
        if iv["kind"] in ("chair", "collective"):
            continue
        bill = iv["bill"]
        if bill not in titles:
            titles[bill] = _bill_title(run.conn, bill)
        areas, terms, tier, excerpt = classify(tax, wl, iv["text"], iv["subject"], bill, titles[bill])
        if not sd.han.on_our_ground(areas):
            continue
        matched += 1
        run.speech({"chamber": "Senate",
                    "debate_id": "senate/{0}/{1}".format(sitting["date"], bill or sd.han.fold(
                        iv["subject"] or "untitled")[:60]),
                    "debate": iv["subject"] or "(untitled)", "speaker": iv["label"],
                    "person_id": iv["person_id"], "role": "senator", "date": sitting["date"],
                    "time": iv["time"], "url": sitting["url"], "source": "debates"},
                   Match(list(areas), list(terms), tier, excerpt))
    return len(ivs), matched


def from_journal(run, date, url, page, tax, wl):
    """Hand each item of business on our ground in a day's Journals to
    run.speech, one row per senator named moving in it (one unnamed row when
    the Journals name nobody, so a debated item still shows). Returns
    (items, matched)."""
    items = parse_journal(page)
    names = Surnames(run.conn)
    titles, matched = {}, 0
    for n, it in enumerate(items, 1):
        if not taken(it):
            continue
        bill = it["bill"]
        if bill not in titles:
            titles[bill] = _bill_title(run.conn, bill)
        areas, terms, tier, excerpt = classify(tax, wl, it["text"], it["subject"], bill, titles[bill])
        if not senate_debates().han.on_our_ground(areas):
            continue
        matched += 1
        title = "Bill {0}: {1}".format(bill, it["heading"]) if bill else (it["heading"] or "(untitled)")
        movers = it["movers"] or [(None, None)]
        for surname, prov in movers:
            label = None
            if surname:
                label = "Senator {0}{1}".format(surname, " ({0})".format(prov) if prov else "")
            run.speech({"chamber": "Senate",
                        "debate_id": "senate-journals/{0}/{1}".format(date, bill or n),
                        "debate": title, "speaker": label,
                        "person_id": names.resolve(surname, prov) if surname else None,
                        "role": "moved" if surname else None, "date": date, "url": url,
                        "debated": it["debated"], "source": "journals"},
                       Match(list(areas), list(terms), tier, excerpt))
    return len(items), matched


def speeches(run):
    """The Senate's record for run.today, to run.speech(): the Debates when
    they are out, else the same-day Journals."""
    date = run.today
    tax, wl = _taxonomies()
    try:
        dindex = run.client.get_text(DEBATES_INDEX.format(SESSION), FEED, "debates-index-" + SESSION,
                                     archive=False)
        sitting = debate_links(dindex).get(date)
    except FetchError as exc:
        run.gap("Senate debates index unreadable: {0}".format(str(exc)[:120]))
        sitting = None
    if sitting:
        try:
            page = run.client.get_text(sitting["url"], FEED, "debates-" + date)
            n, matched = from_debates(run, sitting, page, tax, wl)
            run.read("senate-debates/" + date, "speeches", date, VERSION_DEBATES, n, matched, len(page))
            return
        except (FetchError, ValueError) as exc:
            run.gap("Senate Debates for {0} unreadable, falling back to the Journals: {1}".format(
                date, str(exc)[:120]))
    if run.out_of_time("Senate Journals", run.docs):
        return
    try:
        jindex = run.client.get_text(JOURNALS_INDEX.format(SESSION), FEED, "journals-index-" + SESSION,
                                     archive=False)
    except FetchError as exc:
        run.gap("Senate journals index unreadable: {0}".format(str(exc)[:120]))
        return
    url = journal_links(jindex).get(date)
    if not url:
        run.log("  [senate] no Journals for {0} (the Senate did not sit, or not out yet)".format(date))
        return
    try:
        page = run.client.get_text(url, FEED, "journals-" + date)
        n, matched = from_journal(run, date, url, page, tax, wl)
    except (FetchError, ValueError) as exc:
        run.gap("Senate Journals for {0} unreadable: {1}".format(date, str(exc)[:120]))
        return
    run.read("senate-journals/" + date, "speeches", date, VERSION_JOURNALS, n, matched, len(page))
