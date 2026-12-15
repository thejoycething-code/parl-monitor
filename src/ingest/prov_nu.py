"""Legislative Assembly of Nunavut: members and recorded votes.

Driven by tools/prov_collect.py --prov nu (10 November 2026). Scope:
docs/canada-provinces-scope.md (Nunavut). Christopher skipped Nunavut on 2
October 2026 and asked on 10 November 2026 to "build the current gaps".

A CONSENSUS LEGISLATURE with no parties (party stored empty, never guessed),
and recorded votes are rare (0-5 a year). Its Hansard is the only record of
a vote: there is no division list elsewhere.

THE SOURCE. /hansard (?page=N, newest first) links each day's PDF with the
date as its text ("NOVEMBER 5, 2026"): the unedited "Blues" (English and
Inuktitut files) until the final Hansard replaces them. Only English files
are read; where a date has a final Hansard and Blues, the final one is read.
File names are taken from the listing, never built.

  * THE DAY'S MEMBERS. Page 2 prints the Assembly's members, a name and its
    constituency ("Hon. John Main (Arviat North-Whale Cove)", or the
    constituency on the next line), the Speaker first. That list is the
    day's roster: key = slug of the name, term = the Assembly the record
    names ("Motion 6-7(2)" is the 7th Assembly's 2nd session; the 2003 cover
    prints "6th Session 1st Assembly").
  * DIVISIONS. The chair calls those in favour, those opposed and those
    abstaining to stand and reads their names ("Premier Okalik. Minister
    Kattuk. Mr. Anawak."), then gives the result in its own words ("The
    results are 10 for and 8 against"; "For the motion there were six.
    There were nine that opposed. One abstention."). A name is a surname,
    resolved against the day's members (unique or nothing); the spoken
    result is the tally check. A division whose result is not read is a gap.
"""

from __future__ import annotations

import datetime
import re
from urllib.parse import urljoin

from src import prov_classify as pc, prov_names as pn, prov_store as ps
from src.ingest import prov_nt as nt
from src.prov_fetch import Unreadable, pdf_text

PROV = "nu"
CURRENT_SESSION = "7-2"
DATE_DRIVEN = True
DEFAULT_WINDOW_DAYS = 60
BASE = "https://assembly.nu.ca"
LISTING = BASE + "/hansard"
MAX_LISTING_PAGES = 40

parse_session = nt.parse_session
slug = nt.slug

_ROW = re.compile(r'href="([^"]+\.pdf)"[^>]*>\s*([A-Z]+\s+\d{1,2},\s*\d{4})\s*<', re.I)


def list_days(html):
    """[{date, url, final}] from one listing page: English files only, one per
    date, the final Hansard over the Blues."""
    best = {}
    for href, label in _ROW.findall(html or ""):
        name = href.rsplit("/", 1)[-1]
        if re.search(r"inuktitut|inuinnaqtun|french", name, re.I):
            continue
        date = nt.long_date(label.title())
        if not date:
            continue
        final = not re.search(r"blues", name, re.I)
        row = {"date": date, "url": urljoin(BASE, href), "final": final}
        if date not in best or (final and not best[date]["final"]):
            best[date] = row
    return sorted(best.values(), key=lambda r: r["date"], reverse=True)


def listed_days(ctx, since, until):
    found = {}
    for page in range(MAX_LISTING_PAGES):
        url = LISTING + ("?page={0}".format(page) if page else "")
        html = ctx.text(url, "hansard-listing-{0}".format(page))
        if html is None:
            break
        rows = list_days(html)
        if not rows:
            if page == 0:
                ctx.gap("nu Hansard: no sitting day parsed from {0}".format(url))
            break
        for r in rows:
            if since <= r["date"] <= until and (r["date"] not in found or (r["final"] and not found[r["date"]]["final"])):
                found[r["date"]] = r
        if min(r["date"] for r in rows) < since:
            break
    return sorted(found.values(), key=lambda r: r["date"])


# -- one day's Hansard ----------------------------------------------------------

_COVER_SESSION = re.compile(r"(\d+)(?:st|nd|rd|th)\s+Session\s+(\d+)(?:st|nd|rd|th)\s+Assembly", re.I)
_ITEM_SESSION = re.compile(r"\b\d{1,4}\s*[–-]\s*(\d)\((\d)\)")
# A name starts a line, or follows the constituency before it on the same
# line ("Abraham Qammaniq (Amittuq)  Jason Iqaluq (Hudson Bay)").
_ENTRY = re.compile(r"(?:^|(?<=\)))[ \t]*(?:(?:Hon\.|Honourable)[ \t]+)?"
                    r"([A-Z][A-Za-z'’.\-]+(?:[ \t]+[A-Z][A-Za-z'’.\-]+){1,3})[ \t]*\n?[ \t]*"
                    r"\(([A-Z][^()]{1,60})\)", re.M)


def session_of(text):
    head = (text or "")[:3000]
    m = _COVER_SESSION.search(head)
    if m:
        return int(m.group(2)), int(m.group(1))
    m = _ITEM_SESSION.search(text or "")
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def session_between(conn, date):
    """(legislature, session) of the stored sittings either side of `date`
    when both agree, else (None, None). A Blues that prints neither the
    session on its cover nor an item number (28 February 2025: Committee of
    the Whole all day) sits inside the session around it."""
    q = ("SELECT legislature, session FROM prov_speech_sittings WHERE prov='nu' "
         "AND legislature IS NOT NULL AND date {0} ? ORDER BY date {1} LIMIT 1")
    before = conn.execute(q.format("<", "DESC"), (date,)).fetchone()
    after = conn.execute(q.format(">", "ASC"), (date,)).fetchone()
    if before and after and tuple(before) == tuple(after):
        return int(before[0]), int(before[1])
    return None, None


def parse_cover(text):
    """{'speaker': member or None, 'members': [member]} from the members page."""
    t = text or ""
    start = t.find("Legislative Assembly of Nunavut")
    if start < 0:
        return {"speaker": None, "members": []}
    end = t.find("Officers", start)
    region = t[start:end if end > 0 else start + 6000]
    # Until 2019 the page prints the Speaker, then the Officers and the
    # Assembly's address, and the Members AFTER them (5 March 2010 to 28
    # May 2019): read on past the address, to the table of contents.
    # The address ends with the website, or (2010, 2024) the phone line.
    site = re.search(r"(?:www\.assembly\.nu\.ca|Toll-Free)[^\n]*\n", t[end:end + 2000]) if end > 0 else None
    if site:
        toc = t.find("Table of Contents", end)
        tail = t[end + site.end(): toc if toc > 0 else end + site.end() + 8000]
        region += "\n" + tail
    out, speaker = [], None
    sp_at = re.search(r"\bSpeaker[ \t]*\n[ \t]*(?:Hon\.[ \t]+)?([A-Z][A-Za-z'’\-]+(?:[ \t]+[A-Z][A-Za-z'’\-]+){1,3})",
                      region)
    for m in _ENTRY.finditer(region):
        full = re.sub(r"\s+", " ", m.group(1)).strip()
        if full.lower().startswith(("minister", "deputy", "premier", "government")):
            continue
        words = full.split()
        # The surname is the last word: the House prints "Hon. Cecile Lyall"
        # for Cecile Nelvana Lyall.
        member = {"key": slug(full), "name": full, "given": words[0], "surname": words[-1],
                  "riding": re.sub(r"\s+", " ", m.group(2)).strip()}
        if sp_at and sp_at.group(1).strip() == full:
            speaker = member
        else:
            out.append(member)
    if speaker is None and sp_at:
        full = sp_at.group(1).strip()
        words = full.split()
        speaker = {"key": slug(full), "name": full, "given": words[0], "surname": words[-1],
                   "riding": None}
    return {"speaker": speaker, "members": out}


_WORDS = dict(nt._WORDS, **{"twenty": 20, "twenty-one": 21, "twenty-two": 22})


def count_value(word):
    w = (word or "").strip().lower().rstrip(".")
    return int(w) if w.isdigit() else _WORDS.get(w)


_N = r"(\d{1,2}|[A-Za-z]+(?:-[a-z]+)?)"
_TRIGGER = re.compile(r"record(?:ed)?\s+(?:of\s+)?(?:vote|division)", re.I)
# "all those that are in favour of clause 2, please stand", "Anyone
# standing up for abstentions?" (26 October 2023).
_CALL = re.compile(r"(?:All\s+)?those\s+(?:(?:who|that)\s+are\s+)?(in\s+favou?r|opposed|against|abstain\w*)[^.]*?"
                   r"(?:stand|rise|called|abstentions?)[^.]*\.|any\s+abstentions?\.?|"
                   r"All\s+those\s+(abstain\w*)[^.]*\.|Anyone\s+standing(?:\s+up)?\s+for\s+(abstentions?)\s*\??", re.I)
_NAME = re.compile(r"(?:Mr|Ms|Mrs|Miss|Dr|Hon)\.\s+([A-Z][A-Za-z'’\-]+(?:\s+[A-Z][A-Za-z'’\-]+)?)|"
                   r"(?:Premier|Minister)\s+([A-Z][A-Za-z'’\-]+)")
_RESULTS = (
    (re.compile(r"results?\s+(?:are|is|were)\s+" + _N + r"\s+for\s+and\s+" + _N + r"\s+against"
                r"(?:\s*(?:,|and)\s*" + _N + r"\s+abstention)?", re.I), ("Yea", "Nay", "Abstain")),
    (re.compile(r"For\s+the\s+motion\s+there\s+(?:were|was)\s+" + _N + r"\.?\s+There\s+(?:were|was)\s+" + _N +
                r"\s+(?:that\s+)?(?:opposed|against)\.?(?:\s+" + _N + r"\s+abstentions?)?", re.I),
     ("Yea", "Nay", "Abstain")),
    # "There are 11 against clause 2; 8 for clause 2, and 1 abstention."
    (re.compile(r"There\s+(?:are|were)\s+" + _N + r"\s+against\b[^;.]{0,40}[;,.]\s*" + _N +
                r"\s+for\b[^;.,]{0,40}(?:[;,]\s*(?:and\s+)?" + _N + r"\s+abstentions?)?", re.I),
     ("Nay", "Yea", "Abstain")),
    (re.compile(_N + r"\s+in\s+favou?r\s*,\s*" + _N + r"\s+(?:opposed|against)(?:\s*,?\s*(?:and\s+)?" + _N +
                r"\s+abstention)?", re.I), ("Yea", "Nay", "Abstain")),
)


def _side(word):
    w = (word or "").lower()
    if "favo" in w:
        return "Yea"
    if "abstain" in w or "abstention" in w:
        return "Abstain"
    return "Nay"


def parse_votes(text):
    """[division]: {seq, yeas, nays, abstentions, yea_labels, nay_labels,
    abs_labels, question, result, stage, bill_number, vote_on, problem}.
    Labels are surnames as the chair reads them."""
    text = text or ""
    out, pos = [], 0
    for trig in _TRIGGER.finditer(text):
        if trig.start() < pos:
            continue
        window = text[trig.start():trig.start() + 4000]
        found = None
        for rx, sides in _RESULTS:
            m = rx.search(window)
            if m and (found is None or m.start() < found[0].start()):
                found = (m, sides)
        if not found:
            continue
        res, sides = found
        calls = [c for c in _CALL.finditer(window, 0, res.start())]
        if not calls:
            continue                                   # a request, not a division read here
        lists = {"Yea": [], "Nay": [], "Abstain": []}
        for k, c in enumerate(calls):
            side = _side(c.group(1) or c.group(2) or c.group(3) or c.group(0))
            body = window[c.end():calls[k + 1].start() if k + 1 < len(calls) else res.start()]
            body = re.split(r"\b(?:Thank you|The motion|Item\s+\d|We[’']re\s+just\s+tallying|Sorry\b)", body)[0]
            lists[side] += [(a or b).strip() for a, b in _NAME.findall(body)]
        printed = {"Yea": None, "Nay": None, "Abstain": 0}
        for side, value in zip(sides, res.groups()):
            if value is not None:
                printed[side] = count_value(value)
        problem = None
        if printed["Yea"] is None or printed["Nay"] is None:
            problem = "the spoken result {0!r} could not be read".format(nt._flat(res.group(0)))
        # The heading before the chair's first call: a member may ask for a
        # recorded vote in committee, long before the vote is held.
        anchor = trig.start() + calls[0].start()
        before = text[max(pos, anchor - 8000):anchor]
        heads = list(re.finditer(r"(?m)^\s*((?:Bill\s+\d+|Motion\s+\d+\s*[–-]\s*\d\(\d\))\b[^\n]{0,200})", before))
        heading = nt._flat(heads[-1].group(1)) if heads else None
        if heading is None:
            # In committee the chair reads the motion out: "The motion
            # reads, I move that subsection 7 (1) be amended by ..."
            moved = list(re.finditer(r"I\s+move\s+that\s[^.]{10,400}\.", before + window[:calls[0].start()]))
            heading = nt._flat(moved[-1].group(0)) if moved else None
        bill = re.match(r"Bill\s+(\d+)", heading or "") or \
            (list(re.finditer(r"\bBill\s+(\d+)\b", before)) or [None])[-1]
        stage = re.search(r"(Second|Third)\s+Reading", heading or "", re.I)
        tail = window[res.start():res.start() + 300]
        result = re.search(r"\b(carried|defeated)\b", tail, re.I)
        out.append({
            "seq": len(out) + 1, "yeas": printed["Yea"], "nays": printed["Nay"],
            "abstentions": printed["Abstain"], "yea_labels": lists["Yea"], "nay_labels": lists["Nay"],
            "abs_labels": lists["Abstain"], "question": heading, "motion_text": nt._flat(before[-2500:]),
            "result": result.group(1).lower() if result else None,
            "stage": stage.group(1).title() + " Reading" if stage else None,
            "bill_number": bill.group(1) if bill else None,
            "vote_on": "amendment" if re.search(r"\bamended\b|\bamendment\b", heading or "", re.I) else "motion",
            "problem": problem})
        pos = trig.start() + res.end()
    return out


def match_name(people, label):
    """The members a printed name can be: the same last word, and, when the
    label carries a given name too ("Hon. Cecile Lyall" for Cecile Nelvana
    Lyall), the same first word."""
    want = pn.fold(re.sub(r"^(?:Hon|Mr|Ms|Mrs|Miss|Dr)\.\s+", "", label or "")).split()
    if not want:
        return []
    hits = [m for m in people if pn.fold(m["name"]).split()[-1:] == want[-1:]]
    if len(want) > 1:
        hits = [m for m in hits if pn.fold(m["name"]).split()[0] == want[0]] or \
            [m for m in hits if pn.fold(m["name"]).split()[-len(want):] == want] or \
            [m for m in hits if _initials_fit(pn.fold(m["name"]).split()[0], want[0])]
    return hits


def _initials_fit(given, said):
    """The cover's "P.J. Akeeagok" for the chair's "Pauloosie Akeeagok"
    (26 October 2023): initials whose first letter is the given name's."""
    return bool(re.fullmatch(r"(?:[a-z]\.){1,3}", given)) and said[:1] == given[:1]


class SurnameResolver:
    """A chair's 'Mr. Anawak' or 'Minister Kattuk' -> the one member on the
    day's list whose name ends with that surname."""

    def __init__(self, cover):
        self.people = ([cover["speaker"]] if cover["speaker"] else []) + cover["members"]

    def resolve(self, label):
        hits = [m["key"] for m in match_name(self.people, label)]
        if len(hits) == 1:
            return hits[0], "surname (the day's members)"
        return None, ("unknown: {0!r} not among the day's members".format(label) if not hits
                      else "ambiguous: {0}".format(", ".join(hits)))


def house_rose(text):
    """True when the Hansard reaches the House's rising: ">> House concludes
    at 15:54", "House stands adjourned", and on the Blues of 28 October 2026
    ">>House adjourns 17:15"."""
    return bool(re.search(r"stands?\s+adjourned|House\s+(?:conclude[sd]|adjourns)|adjourned\s+at",
                          text or "", re.I))


# A Blues printed as page images (5 March 2026: 315 KB, 4,950 characters of
# text) is read by OCR on the Mac Mini (src/ocr.py, Tesseract + Poppler).
# Elsewhere it stays unreadable, as before, and is asked for again.
SCANNED_CHARS_PER_KB = 40
OCR_MAX_PAGES = 150


def scanned_text(raw, text, ocr_pages=None):
    """The PDF's text, or its OCR when the text layer is near empty."""
    if len(text or "") >= SCANNED_CHARS_PER_KB * len(raw or b"") / 1024:
        return text
    if ocr_pages is None:
        from src import ocr
        if ocr.why_not("eng") or not ocr.render_command():
            return text
        ocr_pages = ocr.rendered_pdf_text(raw, "eng", max_pages=OCR_MAX_PAGES) or []
    read = "\n=====PAGE\n".join(t for _n, t in ocr_pages)
    return read if len(read) > len(text or "") else text


def fetch_day(ctx, day):
    raw = ctx.bytes(day["url"], "hansard-nu-{0}".format(day["date"]), archive=True)
    if raw is None:
        return None
    text = scanned_text(raw, pdf_text(raw))
    if not house_rose(text):
        raise Unreadable("the Hansard PDF ends before the House adjourned")
    leg, sess = session_of(text)
    if leg is None:
        leg, sess = session_between(ctx.conn, day["date"])
    if leg is None:
        raise Unreadable("no Assembly and session read (cover or item numbers)")
    cover = parse_cover(text)
    if not cover["members"]:
        raise Unreadable("no members list on the Hansard's members page")
    return text, cover, leg, sess


def store_cover(ctx, cover, legislature, current, date):
    """The day's members, under the keys holding their seats, dated to the
    covers they were seen on (prov_store.store_cover_members)."""
    people = ([cover["speaker"]] if cover["speaker"] else []) + cover["members"]
    return ps.store_cover_members(ctx.conn, PROV, people, legislature, date, current)


def read_day(ctx, day, wl, newest, want=None):
    try:
        got = fetch_day(ctx, day)
    except Unreadable as exc:
        ctx.gap("nu {0}: {1}".format(day["url"], exc))
        return 0, 1
    if got is None:
        return 0, 1
    text, cover, leg, sess = got
    if want and (leg, sess) != want:
        return 0, 0
    store_cover(ctx, cover, leg, current=(day["date"] == newest and leg == parse_session(CURRENT_SESSION)[0]),
                date=day["date"])
    resolver = SurnameResolver(cover)
    gaps = 0
    divisions = parse_votes(text)
    for d in divisions:
        dkey = ps.division_key(PROV, leg, sess, day["date"], d["seq"])
        votes, ok, note = nt.resolve_division(d, resolver)
        bkey = ps.bill_key(PROV, leg, sess, d["bill_number"]) if d["bill_number"] else None
        res = pc.classify(ctx.tax, wl, PROV, texts=[d["question"] or "", d.get("motion_text") or ""],
                          bill_key=bkey)
        if not ok:
            gaps += 1
            ctx.gap("{0}: tally check failed ({1}); positions not trusted".format(dkey, note))
        ps.store_division(ctx.conn, {
            "division_key": dkey, "prov": PROV, "legislature": leg, "session": sess,
            "date": day["date"], "seq": d["seq"], "kind": "recorded", "question": d["question"],
            "vote_on": d["vote_on"], "bill_key": bkey, "also_bill_keys": [],
            "stage": d["stage"], "result": d["result"],
            "yeas": d["yeas"], "nays": d["nays"], "abstentions": d["abstentions"],
            "source_url": day["url"], "areas": res.areas, "matched_terms": res.terms, "tier": res.tier,
            "excerpt": res.excerpt, "positions_ok": 1 if ok else 0, "tally_note": note, "votes": votes})
    ps.store_sitting(ctx.conn, PROV, ps.sitting_key(PROV, leg, sess, day["date"]), day["date"], day["url"],
                     divisions=len(divisions), status="gap" if gaps else "ok")
    ctx.conn.commit()
    return len(divisions), gaps


def collect(ctx, session=None, roster=True, bills=True):
    ctx.tax = pc.load_taxonomy()
    wl = pc.load_watchlist(PROV)
    until = ctx.until or datetime.date.today().isoformat()
    since = ctx.since or (datetime.date.fromisoformat(until)
                          - datetime.timedelta(days=DEFAULT_WINDOW_DAYS)).isoformat()
    want = parse_session(session) if session else None
    days = listed_days(ctx, since, until)
    stats = {"days_listed": len(days)}
    if ctx.dry_run:
        return stats
    newest = days[-1]["date"] if days else None
    read = divs = gaps = 0
    for day in days:
        if not ctx.refresh and ps.sitting_done(ctx.conn, day["url"]):
            continue
        if ctx.stop():
            break
        ctx.records_read += 1
        n, g = read_day(ctx, day, wl, newest, want)
        read += 1
        divs += n
        gaps += g
    stats.update({"days_read": read, "divisions": divs, "tally_gaps": gaps})
    # second keys for one seat, from covers read before keys were settled
    # by seat (Janet Brewster, 22 November 2026)
    stats["merged_keys"] = len(ps.merge_split_members(ctx.conn, PROV, log=ctx.log))
    if bills:
        from src.ingest import prov_ter_bills
        stats.update(prov_ter_bills.fetch_nu(ctx, wl))
    return stats
