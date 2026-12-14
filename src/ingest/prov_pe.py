"""Legislative Assembly of Prince Edward Island: members, recorded votes and bills.

Driven by tools/prov_collect.py --prov pe (13 November 2026: Chris, "Yes
build a PEI reader ... Suggest ways of getting votes as they are key").
Scope: docs/canada-provinces-scope.md (Prince Edward Island).

WHAT IS OPEN. www.assembly.pe.ca puts its House Records pages behind a
Radware challenge, from every address we have (we never solve or work round
one). Two other places answer our honest User-Agent with no challenge:

  * THE ORDERS OF THE DAY, /sites/test.assembly.pe.ca/files/<Weekday>-Order-
    Paper.pdf (Tuesday to Friday, each overwritten every sitting week):
    the session ("67/3 [2026]"), the date, and every bill on the paper with
    its promoter and what it is ordered for ("3rd Reading", "In committee").
    That is PEI's bills and their stages, a week at a time.
  * THE HANSARD, docs.assembly.pe.ca/download/dms?objectId=<uuid>&fileName=
    Hansard-<D Month YYYY>.pdf: the day's members on page 2 ("Bell, Hon. Zack
    (PC) Charlottetown-Winsloe (10)"), the debates, and every recorded
    division as the Clerk calls the roll ("[The Clerk calls the roll] YEAS
    Bell Bernard ..."). The document server lists nothing and answers only a
    file's exact objectId, which only the challenged pages carry, so the days
    we can read are those in config/prov_pe_hansard.yaml (found by web search
    or given by the Assembly), never a URL built or guessed.

  * DIVISIONS. "Recorded division has been requested", the Speaker calls
    each side, and the Clerk prints the names of each side that stood under
    YEAS or NAYS, surnames only. PEI PRINTS NO TOTALS: the Clerk's roll call
    is the count (a side the Speaker calls and nobody stands for is "zero"
    and has no list). So the tally check here is that every surname resolves
    to exactly one of the day's members and nobody is on the list twice; the
    note says the count is the roll call's own (13 November 2026, flagged to
    Chris).
"""

from __future__ import annotations

import datetime
import gzip
import hashlib
import os
import re
from urllib.parse import quote

import yaml

from src import prov_classify as pc, prov_names as pn, prov_store as ps
from src.ingest import prov_pe_journal as pj
from src.ingest import prov_pe_spoken as spoken
from src.votes_set_aside import LEFTOVER
from src.http import FetchError
from src.prov_fetch import Unreadable, pdf_text

PROV = "pe"
CURRENT_SESSION = "67-3"
DATE_DRIVEN = True
DEFAULT_WINDOW_DAYS = 60
BASE = "https://www.assembly.pe.ca"
FILES = BASE + "/sites/test.assembly.pe.ca/files/"
ORDER_PAPERS = [FILES + "{0}-Order-Paper.pdf".format(d) for d in ("Tuesday", "Wednesday", "Thursday", "Friday")]
INDEX = os.path.join(os.path.dirname(__file__), "..", "..", "config", "prov_pe_hansard.yaml")
ROLL_NOTE = "PEI prints no totals: the count is the Clerk's roll call"

MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december")
ORDINALS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6}


def parse_session(code):
    a, b = str(code).split("-")
    return int(a), int(b)


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", pn.fold(name)).strip("-")


def day_date(text):
    """'8 April 2026', 'November 10, 2026' -> ISO; None otherwise."""
    m = re.search(r"\b(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})\b", text or "")
    if m and m.group(2).lower() in MONTHS:
        return datetime.date(int(m.group(3)), MONTHS.index(m.group(2).lower()) + 1, int(m.group(1))).isoformat()
    m = re.search(r"\b([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})\b", text or "")
    if m and m.group(1).lower() in MONTHS:
        return datetime.date(int(m.group(3)), MONTHS.index(m.group(1).lower()) + 1, int(m.group(2))).isoformat()
    return None


# -- the Hansard index ---------------------------------------------------------

# The Assembly's old website (www.assembly.pe.ca/sittings/<year><season>/
# hansard|journal/<date>-hansard.pdf, up to 2019) is gone; the Wayback
# Machine kept 155 Hansard days since 2010 (10 December 2026: Chris OK'd its
# copies for gap filling, 5 December). Only its id_ (unaltered) captures of
# Assembly files are accepted, never a link built from a pattern.
ARCHIVED = re.compile(r"^https://web\.archive\.org/web/\d{14}id_/https?://"
                      r"(?:www\.assembly\.pe\.ca/sittings/\d{4}[a-z]+/(?:hansard|journal)/[^/?#]+\.pdf"
                      r"|docs\.assembly\.pe\.ca/download/dms\?objectId=[0-9a-f-]{36}&\S+)$")


# Common Crawl (11 December 2026; Chris OK'd its index for gap filling, 5
# December) kept 32 old-site files that Wayback lacks: 13 Hansards (2013-16)
# and 19 Journals (autumn 2016). They are read from the crawl's own WARC file
# by byte range: the entry names the Assembly's original link (url), the WARC
# (warc), its offset and length, and the PDF's sha256. The record must be
# that url's 200 response and its body must hash to the listed sha256.
OLD_SITE = re.compile(r"^https?://www\.assembly\.pe\.ca/sittings/\d{4}[a-z]+/(?:hansard|journal)/[^/?#]+\.pdf$")
CC_WARC = re.compile(r"^https://data\.commoncrawl\.org/crawl-data/CC-MAIN-\d{4}-\d{2}/segments/[\d.]+/warc/"
                     r"[A-Za-z0-9.-]+\.warc\.gz$")


def _crawled(row):
    """The Common Crawl fields of an index row, checked, or None."""
    if not row.get("warc"):
        return None
    url, warc = str(row.get("url") or ""), str(row["warc"])
    if not (OLD_SITE.match(url) and CC_WARC.match(warc)
            and re.match(r"^[0-9a-f]{64}$", str(row.get("sha256") or ""))):
        raise ValueError("config/prov_pe_hansard.yaml: not a Common Crawl entry of an Assembly file: {0!r}".format(url))
    return {"warc": warc, "offset": int(row["offset"]), "length": int(row["length"]), "sha256": str(row["sha256"])}


def warc_body(record, url):
    """The HTTP body of one gzipped WARC response record for `url`."""
    data = gzip.decompress(record)
    head, _, rest = data.partition(b"\r\n\r\n")
    fields = {}
    for line in head.split(b"\r\n")[1:]:
        k, _, v = line.partition(b":")
        fields[k.strip().lower()] = v.strip().decode("latin-1")
    if fields.get(b"warc-type") != "response" or fields.get(b"warc-target-uri") != url:
        raise Unreadable("Common Crawl record is not the response for {0}".format(url))
    block = rest[:int(fields.get(b"content-length") or len(rest))]
    http_head, _, body = block.partition(b"\r\n\r\n")
    status = http_head.split(b"\r\n", 1)[0].split()
    if len(status) < 2 or status[1] != b"200":
        raise Unreadable("Common Crawl kept a {0} for {1}".format(status[1:2], url))
    if re.search(rb"(?im)^transfer-encoding:\s*chunked", http_head):
        out, pos = b"", 0
        while True:
            size_line, _, after = body[pos:].partition(b"\r\n")
            size = int(size_line.split(b";")[0] or b"0", 16)
            if size == 0:
                break
            start = pos + len(size_line) + 2
            out += body[start:start + size]
            pos = start + size + 2
        body = out
    return body


def get_pdf(ctx, entry, slug):
    """A listed file's bytes: fetched by its link, or for a Common Crawl entry
    the WARC record by byte range, checked and archived under `slug`."""
    cc = entry.get("cc")
    if not cc:
        return ctx.bytes(entry["url"], slug, archive=True)
    end = cc["offset"] + cc["length"] - 1
    try:
        record = ctx.client._ranged(cc["warc"], ctx.raw_feed, slug, "bytes={0}-{1}".format(cc["offset"], end))
    except FetchError as exc:
        ctx.gap("{0} (Common Crawl): {1}".format(entry["url"], exc.cause))
        return None
    try:
        body = warc_body(record, entry["url"])
    except (Unreadable, OSError, ValueError) as exc:
        ctx.gap("{0} (Common Crawl): {1}".format(entry["url"], exc))
        return None
    # The listed sums were taken of the files without the line end after %%EOF
    # (11 December 2026: 24 of the 32 were refused for that alone).
    if cc["sha256"] not in (hashlib.sha256(body).hexdigest(), hashlib.sha256(body.rstrip(b"\r\n")).hexdigest()):
        ctx.gap("{0} (Common Crawl): body does not match the listed sha256".format(entry["url"]))
        return None
    ctx.client.archive(body, ctx.raw_feed, slug)
    return body


def load_index(path=INDEX, key="hansard"):
    """[{date, url}] from config/prov_pe_hansard.yaml, oldest first. Each url
    must be a docs.assembly.pe.ca download link with its objectId, or the
    Wayback Machine's unaltered capture of an Assembly file. key="journals"
    gives the Journals (src/ingest/prov_pe_journal.py)."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
    except FileNotFoundError:
        return []
    out = []
    for row in data.get(key) or []:
        url, date = str(row.get("url") or ""), str(row.get("date") or "")
        cc = _crawled(row)
        if not (cc or re.match(r"^https://docs\.assembly\.pe\.ca/download/dms\?objectId=[0-9a-f-]{36}&", url)
                or ARCHIVED.match(url)):
            raise ValueError("config/prov_pe_hansard.yaml: not a dms or archived link: {0!r}".format(url))
        datetime.date.fromisoformat(date)
        entry = {"date": date, "url": url}
        if cc:
            entry["cc"] = cc
        if row.get("session"):
            entry["session"] = parse_session(row["session"])
        out.append(entry)
    return sorted(out, key=lambda r: r["date"])


def listed_days(since, until, path=INDEX):
    return [d for d in load_index(path) if since <= d["date"] <= until]


# -- one day's Hansard ---------------------------------------------------------

# "Third Session of the 67th General Assembly" (2025 on); "Second Session of
# the Sixty-sixth General Assembly" (2022 and 2024 covers spell it out).
_COVER = re.compile(r"(First|Second|Third|Fourth|Fifth|Sixth)\s+Session\s+of\s+the\s+"
                    r"(\d+(?:st|nd|rd|th)|[A-Za-z]+(?:-[A-Za-z]+)?)\s+General\s+Assembly", re.I)
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
         "ninety": 90}
_TENTHS = {"twentieth": 20, "thirtieth": 30, "fortieth": 40, "fiftieth": 50, "sixtieth": 60,
           "seventieth": 70, "eightieth": 80, "ninetieth": 90}
_UNITS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7,
          "eighth": 8, "ninth": 9}


def ordinal_number(word):
    """'67th' -> 67; 'Sixty-sixth' -> 66; 'Seventieth' -> 70; None otherwise."""
    w = (word or "").strip().lower()
    m = re.match(r"^(\d+)(?:st|nd|rd|th)$", w)
    if m:
        return int(m.group(1))
    if w in _TENTHS:
        return _TENTHS[w]
    tens, _, unit = w.partition("-")
    if tens in _TENS and unit in _UNITS:
        return _TENS[tens] + _UNITS[unit]
    return None
# "Bell, Hon. Zack (PC) Charlottetown-Winsloe (10) Minister of ..."; the
# Speaker prints no party: "Trivers, Hon. Brad Rustico-Emerald (18) Speaker".
_ROSTER = re.compile(r"^[ \t]*([A-Z][A-Za-z'’\-]+(?:[ \t]+[A-Z][A-Za-z'’\-]+)?),[ \t]+(Hon\.[ \t]+)?"
                     r"([A-Z][A-Za-z'’.\-]+(?:[ \t]+[A-Z][A-Za-z'’.\-]+)?)[ \t]+(?:\(([A-Z]{1,4})\)[ \t]+)?"
                     r"(\S[^()\n]*?)[ \t]+\((\d{1,2})\)(.*)$", re.M)
PARTIES = {"PC": "PC", "L": "Liberal", "G": "Green", "IND": "Independent", "NDP": "NDP"}


def session_of(text):
    m = _COVER.search((text or "")[:3000])
    leg = ordinal_number(m.group(2)) if m else None
    return (leg, ORDINALS[m.group(1).lower()]) if leg else (None, None)


def parse_cover(text):
    """{'speaker': member or None, 'members': [member]} from the members table
    ('Member and Party / Constituency (District) / Other Responsibilities')."""
    t = text or ""
    start = t.find("Member and Party")
    if start < 0:
        return {"speaker": None, "members": []}
    end = t.find("=====PAGE", t.find("Vacant", start) if t.find("Vacant", start) > 0 else start)
    region = t[start:]
    stop = re.search(r"\[The Legislature met", region)
    region = region[:stop.start()] if stop else region[:8000]
    members, speaker = [], None
    for m in _ROSTER.finditer(region):
        surname, given = m.group(1).strip(), m.group(3).strip()
        # "Bevan-Baker, Dr. Peter (G)" on some covers: the title is not a name.
        given = re.sub(r"^(?:Dr|Mr|Mrs|Ms)\.?[ \t]+", "", given)
        full = "{0} {1}".format(given, surname)
        member = {"key": slug(full), "name": full, "given": given, "surname": surname,
                  "riding": m.group(5).strip(), "party": PARTIES.get(m.group(4) or "", m.group(4)),
                  "role": m.group(7).strip()}
        if re.match(r"^Speaker\b", member["role"]):
            speaker = member
        else:
            members.append(member)
    return {"speaker": speaker, "members": members}


_TRIGGER = re.compile(r"Recorded\s+(?:division|vote)\s+(?:has\s+been\s+|is\s+|was\s+)?(?:requested|called)", re.I)
# [ \t] only: "\s" would start the match on a blank line above the head.
_LIST_HEAD = re.compile(r"^[ \t]*(YEAS|NAYS)[ \t]*$", re.M)
_SURNAME_LINE = re.compile(r"^\s*([A-Z][A-Za-z'’\-]+(?:\s+[A-Z][A-Za-z'’\-]+)?)\s*$")


# A division is also one where the bells were rung and the Clerk then called a
# roll, however it was asked for ("There's been a request for a recorded
# division", "The member has requested a standing division": 8 divisions of
# 2023-25 were missed on the wording alone, 13 December 2026).
_BELLS = re.compile(r"\[\s*(?:The\s+)?bells?\s+(?:were|was)\s+rung\s*\]", re.I)
_ROLL = re.compile(r"\[\s*The\s+(?:Deputy\s+)?Clerk\s+(?:calls|(?P<more>continues\s+to\s+call))\s+the\s+roll\s*\]", re.I)
_AGAINST = re.compile(r"\b(?:against|oppos\w*|not\s+(?:support\w*|wishing|in\s+favou?r))\b", re.I)


def _asked(text):
    """[(start, end)] of what opens each division: the bells, or a request
    with no bells before the next request."""
    marks = [(m.start(), m.end(), "bells") for m in _BELLS.finditer(text)]
    marks += [(m.start(), m.end(), "asked") for m in _TRIGGER.finditer(text)]
    marks.sort()
    out = []
    for i, (start, end, kind) in enumerate(marks):
        later = next(((s, k) for s, _e, k in marks[i + 1:] if k == "bells"), None)
        if kind == "asked" and later and later[0] - end < 4000 and not (
                _LIST_HEAD.search(text, end, later[0]) or _ROLL.search(text, end, later[0])):
            continue                                   # its bells follow: one division
        out.append((start, end))
    return out


def _rolls(window):
    """[(side, names, position)] of the Clerk's lists in one division: under
    a YEAS or NAYS head, or, where the list has none (15 November 2023, 3
    April 2025), the side the Speaker had just called to stand. "[The Deputy
    Clerk continues to call the roll]" goes on with the same side."""
    marks = [(m.start(), m.group(1), False) for m in _LIST_HEAD.finditer(window)]
    out, side, last = [], None, 0
    for m in _ROLL.finditer(window):
        if not re.match(r"[ \t]*\n\s*(?:YEAS|NAYS)[ \t]*\n", window[m.end():m.end() + 200]):
            marks.append((m.end(), None, bool(m.group("more"))))
    for pos, head, more in sorted(marks):
        if head:
            side = head
        elif not more:
            calls = re.findall(r"([^.?!\]]*\bplease\s+(?:stand|rise)\b)", window[last:pos], re.I)
            if not calls:
                continue
            side = "NAYS" if _AGAINST.search(calls[-1]) else "YEAS"
        if side is None:
            continue
        names = _list_after(window, pos)
        if head or names:
            out.append((side, names, pos))
            last = pos
    return out


def _list_after(text, pos):
    """The surnames on the lines after a YEAS/NAYS head, to the first line
    that is not one (a speaker's label, a bracket, prose)."""
    names = []
    for line in text[pos:pos + 3000].splitlines()[1:]:
        s = line.strip()
        if not s:
            continue
        if s.startswith("=====PAGE") or s.startswith("HANSARD") or re.fullmatch(r"\d{1,4}", s):
            continue
        m = _SURNAME_LINE.match(s)
        if not m or m.group(1) in ("YEAS", "NAYS"):
            break
        names.append(m.group(1))
    return names


def parse_votes(text):
    """[division]: {seq, yeas, nays, yea_labels, nay_labels, question,
    motion_text, result, stage, bill_number, vote_on, problem}."""
    text = text or ""
    trigs = _asked(text)
    out = []
    for i, trig in enumerate(trigs):
        end = trigs[i + 1][0] if i + 1 < len(trigs) else len(text)
        window = text[trig[1]:min(end, trig[1] + 12000)]
        rolls = _rolls(window)
        if not rolls:
            continue                                   # requested, then withdrawn or not taken
        lists = {"YEAS": [], "NAYS": []}
        for side, names, _pos in rolls:
            lists[side] += names
        last = rolls[-1][2]
        after = window[last:last + 4000]
        said = re.search(r"Speaker:\s*(.{0,400})", after, re.S)
        tail = said.group(1) if said else ""
        # The first word that says which way it went: the Speaker's ruling,
        # not a "Shall it carry? Carried." on the next item.
        word = re.search(r"\b(not\s+)?(carried|passed|carries|adopted|defeated|lost|fails|negatived)\b", tail, re.I)
        result = None if not word else (
            "defeated" if word.group(1) or word.group(2).lower() in ("defeated", "lost", "fails", "negatived")
            else "carried")
        before = text[max(0, trig[0] - 6000):trig[0]]
        moved = list(re.finditer(r"I\s+move[^.]{0,40}?that\s[^.]{5,500}\.", before, re.S))
        question = " ".join(moved[-1].group(0).split()) if moved else None
        # The bill is named where its order was called, often long before
        # the division (a committee's whole debate between).
        # A private member's motion called later than the last bill named is
        # what is being voted on ("Committee Clerk: Motion 102: Demanding ..."),
        # so no bill (10 April 2024 voted Motion 102, after Bill 110's report).
        look = text[max(0, trig[0] - 60000):trig[0]]
        bills = list(re.finditer(r"\bBill\s+(?:No\.\s*)?(\d{1,3})\b", look))
        motions = list(re.finditer(r"\bMotion\s+(?:No\.\s*)?(\d{1,3})\b", look))
        bill = bills[-1].group(1) if bills else None
        # "those voting in favour of the motion" with no bill, report or
        # reading spoken of just before is a motion's own vote: a bill named
        # in its debate is not what was decided (16 April 2025, Motion 7).
        # So is an amendment to the reply to the throne speech (3 April 2025).
        near = " ".join(text[max(0, trig[0] - 1500):trig[0]].split())
        on = re.search(r"\bplease\s+(?:stand|rise)\b", window, re.I)
        on = re.search(r"\bvoting\s[^.]{0,30}?\bthe\s+(motion|amendment)\b", window[:on.start()] if on else "", re.I)
        own = bool(on) and not re.search(r"\b(?:bill|report\s+of\s+the\s+committee|(?:first|second|third)\s+(?:time|"
                                         r"reading))\b", near, re.I)
        if own and bills:
            bill, bills = None, []
        if motions and (not bills or motions[-1].start() > bills[-1].start()):
            bill = None
            if not question:
                # Its title from the table of contents: "Motion 77 – Island-wide ... (further) .... 2139"
                n = motions[-1].group(1)
                toc = re.search(r"^Motion\s+{0}\s+[–-]\s+(.+?)(?:\s*\(further\))?\s*\.{{3,}}".format(n), text[:20000], re.M)
                question = "Motion {0}{1}".format(n, ": " + " ".join(toc.group(1).split()) if toc else "")
        q = (question or "") + " " + " ".join(before[-1500:].split())
        stage = None
        if re.search(r"report\s+of\s+the\s+committee\s+be\s+adopted", q, re.I):
            stage = "Report of the Committee"
        elif re.search(r"read\s+a\s+third\s+time|third\s+reading", q, re.I):
            stage = "Third Reading"
        elif re.search(r"read\s+a\s+second\s+time|second\s+reading", q, re.I):
            stage = "Second Reading"
        out.append({
            "seq": len(out) + 1, "yeas": len(lists["YEAS"]), "nays": len(lists["NAYS"]),
            "yea_labels": lists["YEAS"], "nay_labels": lists["NAYS"], "abs_labels": [],
            "question": question, "motion_text": " ".join(before[-2500:].split()),
            "result": result, "stage": stage, "bill_number": bill,
            "vote_on": "amendment" if re.search(r"\bamendment\b", question or "", re.I)
                       or (own and on.group(1).lower() == "amendment") else "motion",
            "problem": None if lists["YEAS"] or lists["NAYS"] else "no names under YEAS or NAYS"})
    return out


class SurnameResolver:
    """A roll-call surname ('MacKay') -> the one member of the day's list with
    that surname; two -> 'ambiguous: k1, k2' (settled at store time by
    exclusion when the other is identified)."""

    def __init__(self, cover):
        self.people = ([cover["speaker"]] if cover["speaker"] else []) + cover["members"]

    def resolve(self, label):
        want = pn.fold(label or "")
        hits = [m["key"] for m in self.people if pn.fold(m["surname"]) == want]
        if len(hits) == 1:
            return hits[0], "surname (the day's members)"
        return None, ("unknown: {0!r} not among the day's members".format(label) if not hits
                      else "ambiguous: {0}".format(", ".join(hits)))


def resolve_division(raw, resolver):
    votes = []
    for position, labels in (("Yea", raw["yea_labels"]), ("Nay", raw["nay_labels"])):
        for k, label in enumerate(labels, 1):
            key, how = resolver.resolve(label)
            votes.append({"position": position, "ordinal": k, "raw_label": label, "member_key": key,
                          "how": how, "party_at_vote": None})
    ok, note = ps.tally({"Yea": raw["yeas"], "Nay": raw["nays"], "Abstain": None}, votes)
    if raw.get("problem"):
        ok, note = False, "; ".join(x for x in (raw["problem"], note) if x)
    return votes, ok, (note if not ok else ROLL_NOTE)


def fetch_day(ctx, day):
    raw = get_pdf(ctx, day, "hansard-pe-{0}".format(day["date"]))
    if raw is None:
        return None
    text = pdf_text(raw)
    if not re.search(r"Legislature\s+adjourned|House\s+adjourned|stands?\s+adjourned", text, re.I):
        raise Unreadable("the Hansard PDF ends before the House adjourned")
    leg, sess = session_of(text)
    if leg is None:
        raise Unreadable("no General Assembly and session on the cover")
    # The Hansards before the 67th General Assembly's second session print no
    # members table: the day is read against the members stored for its
    # General Assembly (stored_cover), and names not among them stay unknown.
    return text, parse_cover(text), leg, sess


_TITLED = ("dr-", "mr-", "mrs-", "ms-")


def merge_titled(conn):
    """Members once stored under a key with a title ('dr-peter-bevan-baker',
    from a cover printing "Dr. Peter") folded into the plain key, everywhere
    a member key is kept. Returns the keys merged."""
    merged = []
    for (key,) in conn.execute("SELECT member_key FROM prov_members WHERE prov=?", (PROV,)).fetchall():
        prefix = next((p for p in _TITLED if key.startswith(p)), None)
        if not prefix:
            continue
        plain = key[len(prefix):]
        for table, col in (("prov_member_terms", "member_key"), ("prov_votes", "member_key"),
                           ("prov_speeches", "member_key"), ("prov_bills", "sponsor_key")):
            where = "{0}=?".format(col) + ("" if table == "prov_votes" else " AND prov=?")
            args = (plain, key) if table == "prov_votes" else (plain, key, PROV)
            conn.execute("UPDATE {0} SET {1}=? WHERE {2}".format(table, col, where), args)
        if conn.execute("SELECT 1 FROM prov_members WHERE prov=? AND member_key=?", (PROV, plain)).fetchone():
            conn.execute("DELETE FROM prov_members WHERE prov=? AND member_key=?", (PROV, key))
        else:
            conn.execute("UPDATE prov_members SET member_key=?, given=REPLACE(REPLACE(given, 'Dr. ', ''), 'Dr ', ''), "
                         "name=REPLACE(name, 'Dr. ', '') WHERE prov=? AND member_key=?", (plain, PROV, key))
        merged.append(key)
    # Two terms of one source for one legislature after the merge: keep one.
    conn.execute("DELETE FROM prov_member_terms WHERE prov=? AND rowid NOT IN (SELECT MIN(rowid) FROM "
                 "prov_member_terms WHERE prov=? GROUP BY member_key, legislature, source)", (PROV, PROV))
    return merged


def stored_cover(conn, legislature, date):
    """The members of this General Assembly on the stored cover nearest
    `date`, as a cover (prov_store.cover_members_on). Before covers were
    dated (22 November 2026) it was every member ever stored for the
    Assembly, so a day after Steven Myers left still counted him in
    Georgetown-Pownal beside Brendan Curran."""
    rows = ps.cover_members_on(conn, PROV, legislature, date)
    return {"speaker": None, "members": [
        {"key": r[0], "name": r[1], "given": r[2], "surname": r[3], "riding": r[4], "party": r[5], "role": ""}
        for r in rows]}


FORMER = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                      "config", "prov_pe_former.yaml")


def load_former(path=FORMER):
    """Hand-listed members (config/prov_pe_former.yaml) who left before any
    stored cover named them."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return (yaml.safe_load(fh) or {}).get("members") or []


def with_former(cover, legislature, date, former=None):
    """The stored cover with each hand-listed member sitting on `date` in
    place of the stored holder of the same riding."""
    sitting = [f for f in (former if former is not None else load_former())
               if int(f["legislature"]) == legislature and str(f["from"]) <= date < str(f["to"])]
    if not sitting:
        return cover
    ridings = {pn.fold(f["riding"]) for f in sitting}
    keys = {f["key"] for f in sitting}
    members = [m for m in cover["members"]
               if pn.fold(m.get("riding") or "") not in ridings and m["key"] not in keys]
    members += [{"key": f["key"], "name": f["name"], "given": f["given"], "surname": f["surname"],
                 "riding": f["riding"], "party": f["party"], "role": ""} for f in sitting]
    return {"speaker": cover["speaker"], "members": members}


ROSTERS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                       "config", "prov_pe_rosters.yaml")


def load_rosters(path=ROSTERS):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return (yaml.safe_load(fh) or {}).get("members") or []


def with_roster(cover, legislature, date, roster=None):
    """The stored cover with the hand-listed General Assembly's members
    (config/prov_pe_rosters.yaml) sitting on `date` whose seat the cover
    does not fill: the 63rd to 66th Assemblies' Hansards print no
    members table and their divisions name members by riding."""
    listed = [r for r in (roster if roster is not None else load_rosters()) if int(r["legislature"]) == legislature]
    sitting = {r["key"]: r for r in listed
               if str(r.get("from") or "") <= date < str(r.get("to") or "9")}
    # A stored member the list shows had left (or not yet come) holds no seat:
    # the nearest stored cover of a 2022 day is of 2019, and its Heath
    # MacDonald kept Mark McLane out of Cornwall-Meadowbank.
    away = {r["key"] for r in listed} - set(sitting)
    cover = dict(cover, members=[m for m in cover["members"] if m["key"] not in away])
    # The listed district stands over a stored one: a Journal's misprint
    # ("Rustico-Emeraly") can be the one the store holds.
    # So does its party where the stored cover has none: a Journal's members
    # print none, and the stored blank hid the listed party on 855 votes of
    # 2015 to 2022 (14 December 2026).
    members = [dict(m, riding=sitting[m["key"]]["riding"], party=m.get("party") or sitting[m["key"]]["party"])
               if m["key"] in sitting else m for m in cover["members"]]
    held = {pn.fold(m.get("riding") or "") for m in members}
    keys = {m["key"] for m in members}
    add = [{"key": r["key"], "name": r["name"], "given": r["given"], "surname": r["surname"],
            "riding": r["riding"], "party": r["party"], "role": ""}
           for r in sitting.values() if pn.fold(r["riding"]) not in held and r["key"] not in keys]
    return {"speaker": cover["speaker"], "members": members + add}


def fill_listed_parties(conn, roster=None):
    """Give the stored votes that name a member and no party the party the
    hand-listed roster dates to that day. A party already stored is never
    touched. Returns the votes filled."""
    n = 0
    for r in roster if roster is not None else load_rosters():
        if r.get("party"):
            n += conn.execute(
                "UPDATE prov_votes SET party_at_vote=? WHERE member_key=? AND party_at_vote IS NULL AND division_key IN "
                "(SELECT division_key FROM prov_divisions WHERE prov=? AND legislature=? AND date>=? AND date<?)",
                (r["party"], r["key"], PROV, int(r["legislature"]), str(r.get("from") or ""),
                 str(r.get("to") or "9"))).rowcount
    return n


def session_texts(ctx, legislature, session, date, text):
    """[(date, text)] of every listed Hansard of the same session (fetched once a
    run), for prov_pe_spoken.learn_offices: who answers to which office."""
    cache = getattr(ctx, "_pe_session_texts", None)
    if cache is None:
        cache = ctx._pe_session_texts = {}
    if (legislature, session) not in cache:
        texts = []
        lo = (datetime.date.fromisoformat(date) - datetime.timedelta(days=400)).isoformat()
        hi = (datetime.date.fromisoformat(date) + datetime.timedelta(days=400)).isoformat()
        for d in listed_days(lo, hi):
            if d["date"] == date:
                continue
            try:
                got = fetch_day(ctx, d)
            except Unreadable:
                continue
            if got and (got[2], got[3]) == (legislature, session):
                texts.append((d["date"], got[0]))
        cache[(legislature, session)] = texts
    # The day's own Hansard once: the list is made from the first day read, so
    # for any other day it holds that day's too, and one answer by an acting
    # minister counted as the two that learn_offices asks for (Matthew MacKay
    # for Fisheries, 16 November 2021).
    return [(d, t) for d, t in cache[(legislature, session)] if d != date] + [(date, text)]


def spoken_division(raw, resolver):
    """(votes, ok, note) for a roll call read by office and riding."""
    votes = []
    for position, labels in (("Yea", raw["yea_labels"]), ("Nay", raw["nay_labels"])):
        for k, (label, (key, how)) in enumerate(zip(labels, resolver.resolve_all(labels)), 1):
            votes.append({"position": position, "ordinal": k, "raw_label": label, "member_key": key,
                          "how": how, "party_at_vote": None})
    # one member named on both sides is never trusted
    sides = {}
    for v in votes:
        if v["member_key"]:
            sides.setdefault(v["member_key"], set()).add(v["position"])
    for v in votes:
        if v["member_key"] and len(sides[v["member_key"]]) > 1:
            v["member_key"], v["how"] = None, "unknown: named on both sides"
    ok, note = ps.tally({"Yea": raw["yeas"], "Nay": raw["nays"], "Abstain": None}, votes)
    return votes, ok, (note if not ok else ROLL_NOTE + "; members named by office and riding")


def store_cover(ctx, cover, legislature, current, date):
    """The day's members with the cover's party, under the keys holding
    their seats, dated to the covers they were seen on
    (prov_store.store_cover_members)."""
    people = ([cover["speaker"]] if cover["speaker"] else []) + cover["members"]
    return ps.store_cover_members(ctx.conn, PROV, people, legislature, date, current, party=True)


def journals_by_date(path=INDEX):
    return {d["date"]: d for d in load_index(path, "journals")}


def journal_day(ctx, day, legislature, index=None):
    """The day's Journal, read (src/ingest/prov_pe_journal.py): {url,
    divisions, resolver}, or None when no Journal is listed or it cannot be
    read (the Hansard's roll calls are then used). Members it names that the
    store does not hold are stored, and those printed with their district
    are seen on that day as a cover would show them, so the older Hansard
    days have members to read against."""
    jd = (index if index is not None else journals_by_date()).get(day["date"])
    if not jd:
        return None
    raw = get_pdf(ctx, jd, "journal-pe-{0}".format(day["date"]))
    if raw is None:
        return None
    try:
        text = pdf_text(raw)
    except Unreadable as exc:
        ctx.gap("pe journal {0}: {1}".format(jd["url"], exc))
        return None
    if pj.parse_date(text) not in (None, day["date"]):
        ctx.gap("pe journal {0}: dated {1}, listed for {2}".format(jd["url"], pj.parse_date(text), day["date"]))
        return None
    stored = ctx.conn.execute("SELECT member_key, COALESCE(given, ''), COALESCE(surname, '') FROM prov_members "
                              "WHERE prov=?", (PROV,)).fetchall()
    resolver = pj.JournalResolver(stored, pj.load_roles(), day["date"], slug)
    divisions = pj.parse(text)
    for d in divisions:
        for label in d["yea_labels"] + d["nay_labels"]:
            key, _how = resolver.resolve(label)
            if key and key not in resolver.new:
                district = pj.split_entry(label)[1] if not pj.split_entry(label)[2] else None
                if district and not pj.role_holder({}, label, day["date"]):
                    ps.see_on_cover(ctx.conn, PROV, key, legislature, None, district, day["date"])
    for m in resolver.new.values():
        ps.upsert_member(ctx.conn, PROV, m["key"], name=m["name"], surname=m["surname"], given=m["given"],
                         riding=m["riding"])
        if m["riding"]:
            ps.see_on_cover(ctx.conn, PROV, m["key"], legislature, None, m["riding"], day["date"])
    return {"url": jd["url"], "divisions": divisions, "resolver": resolver}


def journal_division(raw, journal):
    """(votes, ok, note) for one Journal division: the names against the
    Journal's PRINTED totals."""
    votes = []
    for position, labels in (("Yea", raw["yea_labels"]), ("Nay", raw["nay_labels"])):
        for k, label in enumerate(labels, 1):
            key, how = journal["resolver"].resolve(label)
            votes.append({"position": position, "ordinal": k, "raw_label": label, "member_key": key,
                          "how": how, "party_at_vote": None})
    ok, note = ps.tally({"Yea": raw["yeas"], "Nay": raw["nays"], "Abstain": None}, votes)
    if raw.get("problem"):
        ok, note = False, "; ".join(x for x in (raw["problem"], note) if x)
    return votes, ok, (note if not ok or (note or "").startswith("*") else
                       "names and printed totals from the Journal")


def journal_only_days(since, until, path=INDEX):
    """Journals listed for a day with no listed Hansard (autumn 2016, from
    Common Crawl): read for their divisions alone. Each names its General
    Assembly and session (`session: 65-2`), which a Journal does not print."""
    hansard = {d["date"] for d in load_index(path)}
    out = []
    for j in load_index(path, "journals"):
        if since <= j["date"] <= until and j["date"] not in hansard:
            if not j.get("session"):
                raise ValueError("config/prov_pe_hansard.yaml: Journal {0} has no Hansard and no session".format(j["date"]))
            out.append(dict(j, journal_only=True))
    return out


def read_day(ctx, day, wl, newest):
    if day.get("journal_only"):
        text, cover, (leg, sess) = "", {"speaker": None, "members": []}, day["session"]
        got = True
    else:
        try:
            got = fetch_day(ctx, day)
        except Unreadable as exc:
            ctx.gap("pe {0}: {1}".format(day["url"], exc))
            return 0, 1
    if got is None:
        return 0, 1
    if not day.get("journal_only"):
        text, cover, leg, sess = got
    if cover["members"]:
        store_cover(ctx, cover, leg, current=(day["date"] == newest and (leg, sess) == parse_session(CURRENT_SESSION)),
                    date=day["date"])
    else:
        cover = stored_cover(ctx.conn, leg, day["date"])
        before = {m["key"] for m in cover["members"]}
        cover = with_roster(with_former(cover, leg, day["date"]), leg, day["date"])
        for m in cover["members"]:
            if m["key"] not in before:
                ps.upsert_member(ctx.conn, PROV, m["key"], name=m["name"], surname=m["surname"],
                                 given=m["given"], riding=m["riding"], party=m["party"])
    party = {m["key"]: m["party"] for m in ([cover["speaker"]] if cover["speaker"] else []) + cover["members"]}
    resolver = SurnameResolver(cover)
    gaps = 0
    journal = journal_day(ctx, day, leg)
    if day.get("journal_only") and not journal:
        return 0, 1
    divisions = journal["divisions"] if journal else parse_votes(text)
    said = None
    if not journal and not divisions:
        # 2010-14 and 2020-22: the Clerk names members by office and riding
        # (src/ingest/prov_pe_spoken.py).
        divisions = spoken.parse(text)
        if divisions:
            said = spoken.SpokenResolver(cover["members"], session_texts(ctx, leg, sess, day["date"], text),
                                         day["date"])
    for d in divisions:
        dkey = ps.division_key(PROV, leg, sess, day["date"], d["seq"])
        if journal:
            votes, ok, note = journal_division(d, journal)
        elif said:
            votes, ok, note = spoken_division(d, said)
        else:
            votes, ok, note = resolve_division(d, resolver)
        for v in votes:
            v["party_at_vote"] = party.get(v["member_key"])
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
            "yeas": d["yeas"], "nays": d["nays"], "abstentions": None,
            "source_url": journal["url"] if journal else day["url"], "areas": res.areas,
            "matched_terms": res.terms, "tier": res.tier,
            "excerpt": res.excerpt, "positions_ok": 1 if ok else 0, "tally_note": note, "votes": votes})
    ps.store_sitting(ctx.conn, PROV, ps.sitting_key(PROV, leg, sess, day["date"]), day["date"], day["url"],
                     divisions=len(divisions), status="gap" if gaps else "ok")
    ctx.conn.commit()
    return len(divisions), gaps


def mark_leftovers(conn):
    """Divisions an earlier read split in two at a page break, and the re-read
    no longer makes, marked untrusted: [(division_key, the full vote's key)].

    Until 11 December 2026 a Journal's list of names ended at the page, so one
    division was stored as two; read whole, the day has fewer, and the old
    second half stays behind under its own number. No row is deleted. A row is
    a leftover when its number is past what the day's last read found, and a
    division that read did find, from the same Journal, holds every name it
    does on the same side, with the same printed total (or none) a side. Not
    the names alone: two real votes of one day often divide the same way
    (2 May 2018, 18 to 7 twice)."""
    out = []
    rows = conn.execute(
        "SELECT d.division_key, d.legislature, d.session, d.date, CAST(d.seq AS INTEGER), d.yeas, d.nays, "
        "d.source_url, s.divisions, d.tally_note FROM prov_divisions d JOIN prov_sittings s ON s.sitting_key = "
        "d.prov || '-' || d.legislature || '-' || d.session || '-' || d.date "
        "WHERE d.prov=? AND d.kind='recorded' ORDER BY d.date, CAST(d.seq AS INTEGER)", (PROV,)).fetchall()

    def names(key):
        return {(p, " ".join(l.split())) for p, l in conn.execute(
            "SELECT position, raw_label FROM prov_votes WHERE division_key=?", (key,))}
    for key, leg, sess, date, seq, yeas, nays, url, count, note in rows:
        if seq <= (count or 0) or "journal" not in (url or ""):
            continue
        mine = names(key)
        for full in reversed(rows):
            if (full[1:4] != (leg, sess, date) or full[4] > full[8] or full[7] != url
                    or yeas not in (0, full[5]) or nays not in (0, full[6])):
                continue
            if mine and mine <= names(full[0]):
                want = LEFTOVER + full[0]
                if note != want:
                    conn.execute("UPDATE prov_divisions SET positions_ok=0, tally_note=? WHERE division_key=?",
                                 (want, key))
                    out.append((key, full[0]))
                break
    return out


# -- the Orders of the Day: bills and their stages ------------------------------

_OP_SESSION = re.compile(r"(\d{2})/(\d)\s*\[(\d{4})\]")
_ITEM = re.compile(r"(?m)^\s*(\d{1,3})\.\s")
_BILL = re.compile(r"\(Bill\s+No\.\s*(\d{1,3})\)")
_STAGE = re.compile(r"\b(1st\s+Reading|2nd\s+Reading|3rd\s+Reading|In\s+[Cc]ommittee)\b")
_PROMOTER = re.compile(r"\b((?:Hon\.\s+)?[A-Z][a-z]+(?:\s+[A-Z]\.)?\s+(?:Mac|Mc|De)?[A-Z][A-Za-z'’\-]+)\s*(?=\n|$|\s+(?:1st|2nd|3rd|In\s+[Cc]ommittee))")


def parse_order_paper(text):
    """{'legislature', 'session', 'date', 'bills': [{number, title, promoter,
    stage, government}]} from one Orders of the Day; bills only (the motions
    are not stored)."""
    t = text or ""
    m = _OP_SESSION.search(t[:600])
    date = day_date(t[:600])
    if not m or not date:
        raise Unreadable("no session or date on the Orders of the Day")
    out = {"legislature": int(m.group(1)), "session": int(m.group(2)), "date": date, "bills": []}
    gov_end = re.search(r"Orders\s+other\s+than\s+Government", t, re.I)
    motions = re.search(r"Notice\s+of\s+Motion|Motions?\s+other\s+than\s+Government", t, re.I)
    body = t[:motions.start()] if motions else t
    starts = [x for x in _ITEM.finditer(body)]
    for i, it in enumerate(starts):
        chunk = body[it.start():starts[i + 1].start() if i + 1 < len(starts) else len(body)]
        chunk = re.sub(r"=====PAGE.*?Ordered\s+for", " ", chunk, flags=re.S)
        chunk = re.sub(r"Order\s*\n?\s*Number\s+Item\s+Promoter\s+Ordered\s+for", " ", chunk)
        nums = _BILL.findall(chunk)
        if not nums:
            continue
        stages = _STAGE.findall(chunk)
        pieces = _BILL.split(chunk)
        titles = []
        for k in range(len(nums)):
            pre = pieces[2 * k]
            pre = re.sub(r"^\s*\d{1,3}\.\s*", "", pre.strip())
            pre = _PROMOTER.sub("", pre) if k else pre
            pre = _STAGE.sub("", pre)
            titles.append(" ".join(re.sub(r"^\s*\d{1,3}\.\s*", "", pre).split()).strip(" .") or None)
        after = " ".join(pieces[2 * len(nums):])
        promoters = _PROMOTER.findall(after) or _PROMOTER.findall(chunk)
        for k, num in enumerate(nums):
            out["bills"].append({
                "number": num, "title": titles[k],
                "promoter": " ".join(promoters[k].split()) if k < len(promoters) else None,
                "stage": " ".join(stages[k].split()).replace("In committee", "In Committee") if k < len(stages) else None,
                "government": not (gov_end and it.start() > gov_end.start())})
    return out


def collect_bills(ctx, wl):
    """Every bill on this week's Orders of the Day, newest paper last, so the
    stage stored is the latest."""
    papers = []
    for url in ORDER_PAPERS:
        raw = ctx.bytes(url, "order-paper-" + url.rsplit("/", 1)[-1][:-4].lower(), archive=True)
        if raw is None:
            continue
        try:
            papers.append((parse_order_paper(pdf_text(raw)), url))
        except Unreadable as exc:
            ctx.gap("pe {0}: {1}".format(url, exc))
    stored = 0
    for op, url in sorted(papers, key=lambda p: p[0]["date"]):
        for b in op["bills"]:
            key = ps.bill_key(PROV, op["legislature"], op["session"], b["number"])
            res = pc.classify(ctx.tax, wl, PROV, title=b["title"] or "", texts=[], bill_key=key)
            stage = "Ordered for {0}".format(b["stage"]) if b["stage"] else None
            ps.store_bill(ctx.conn, {
                "bill_key": key, "prov": PROV, "legislature": op["legislature"], "session": op["session"],
                "number": b["number"], "title_en": b["title"], "sponsor": b["promoter"],
                "is_government": 1 if b["government"] else 0,
                "stages": [{"stage": stage, "date": op["date"]}] if stage else None,
                "latest_stage": stage, "page_url": url, "text_read": 0,
                "areas": res.areas, "matched_terms": res.terms, "tier": res.tier, "excerpt": res.excerpt})
            stored += 1
    ctx.conn.commit()
    return {"order_papers": len(papers), "bills": stored}


def collect(ctx, session=None, roster=True, bills=True):
    ctx.tax = pc.load_taxonomy()
    wl = pc.load_watchlist(PROV)
    until = ctx.until or datetime.date.today().isoformat()
    since = ctx.since or (datetime.date.fromisoformat(until)
                          - datetime.timedelta(days=DEFAULT_WINDOW_DAYS)).isoformat()
    days = listed_days(since, until) + journal_only_days(since, until)
    stats = {"days_listed": len(days)}
    if ctx.dry_run:
        return stats
    merged = merge_titled(ctx.conn)
    if merged:
        ctx.log("  pe: folded titled member keys into their plain keys: {0}".format(", ".join(merged)))
        ctx.conn.commit()
    if bills:
        stats.update(collect_bills(ctx, wl))
    newest = load_index()[-1]["date"] if load_index() else None
    read = divs = gaps = 0
    # Newest first: the days with a members table (the 67th General
    # Assembly's second session on) store the members that the older days,
    # which print none, are then read against (10 April 2024 failed oldest
    # first on the Mini, 13 November 2026, with no members stored yet).
    for day in sorted(days, key=lambda d: d["date"], reverse=True):
        if not ctx.refresh and ps.sitting_done(ctx.conn, day["url"]):
            continue
        if ctx.stop():
            break
        ctx.records_read += 1
        n, g = read_day(ctx, day, wl, newest)
        read += 1
        divs += n
        gaps += g
    stats.update({"days_read": read, "divisions": divs, "tally_gaps": gaps})
    left = mark_leftovers(ctx.conn)
    if left:
        ctx.log("  pe: leftover halves of page-split divisions marked untrusted: {0}".format(
            ", ".join("{0} (full vote {1})".format(*x) for x in left)))
        stats["leftovers_marked"] = len(left)
    ctx.conn.commit()
    stats["merged_keys"] = len(ps.merge_split_members(ctx.conn, PROV, log=ctx.log))
    stats["parties_filled"] = fill_listed_parties(ctx.conn)
    ctx.conn.commit()
    return stats
