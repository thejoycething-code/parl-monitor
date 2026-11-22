"""Australia: the amendment or motion a House or Senate division is on (19 October 2026).

src/amendtext.py is the design; this is the Federal Parliament's source and
identifiers, as far as we can reach them.

THE GAP. tools/au_rollcalls.py stores, beside each division, the Chair's
question (`question`, its first 600 characters) and the nearest "I move ..."
before it (`motion`, 2,500), and matches the taxonomy over them with no
ledger gate. Both are cut short: a Senate committee of the whole puts
several sheets of amendments in one question, printed in full ("The question
is that the amendments on sheets 4150 and 4151 be agreed to. Senator Thorpe's
circulated amendments-SHEET 4150 (1) Schedule 1, item 15 ..."), and a
second reading amendment's operative words ("..., but the Senate calls on the
Government to ...") often come after the cut. Of 4,055 stored divisions, 1,075
carry no motion at all (store sha 6875186d5594, 19 October 2026).

THE SOURCE. The OpenAustralia Foundation's parse of the official Hansard
(data.openaustralia.org.au/scrapedxml/<chamber>_debates/<date>.xml, in
robots_guard.DOCUMENTED_APIS as the collector reads it; one request a second,
the mirror is a volunteer service), the same day file the collector read.

WHAT WE CANNOT READ. A Senate amendment moved "on sheet 4176" without being
incorporated is printed only on its sheet, and the sheets, the Journals of the
Senate, the Votes and Proceedings and every bill's amendment list are on
www.aph.gov.au and parlinfo.aph.gov.au, which refuse us (an Azure WAF 403 to
robots.txt itself, from the laptop, the Mini and GitHub's runners; the APH
Web Manager was emailed on 9 October 2026 and has not answered). Such a vote
is a gap naming its sheet, never worked around and never guessed.

THE LINK, by the Parliament's own numbers: the sitting day's file for the
division's chamber and date, and in it the division whose `divnumber` is the
stored `number` (the key is 'senate-2026-09-17-8'). The texts are:
  * the Chair's question, IN FULL, from "The question is" to the end of that
    speech: when amendments are incorporated, they are here;
  * the motion or amendment moved: the "I move ..." speech of the same
    section, in full. When the question names a sheet, the mover is the
    speech that names the same sheet, or none; otherwise the last mover
    before the division (the collector's rule).

MOVED ON ANOTHER DAY (20 October 2026). 385 of the 555 gaps of 19 October
were divisions whose section holds the Chair's question and no "I move": the
amendment or motion was moved on an earlier sitting day (a second reading
debate runs over several days; the division comes when it ends). Where the
division's section names its BILLS (<bills><bill id="r7512">) the debate is
followed by the Parliament's own bill IDs: the earlier sections of the same
chamber, on this day and on the sitting days before it (au_hansard_files,
at most LOOKBACK_DAYS sitting days), whose bill IDs are the same set and
whose stage is the same (the minor heading's last part: "Second Reading",
"Consideration in Detail") hold the movers. One is the amendment the
question names only when it is the ONLY one left after:
  * the mover the question names, by the Parliament's own speaker ID: "moved
    by Senator Pratt" (the speech's speaker name ends with that surname),
    "the honourable member for Curtin" (the speaker's office in au_offices
    has that electorate);
  * the kind it names: a "second reading amendment" is a moved text that
    amends the motion ("At the end of the motion, add ...", "That all words
    after 'That' be omitted ..."), never the motion "That this bill be now
    read a second time" itself.
A mover the question names who moved nothing at that stage is looked for at
any stage of the same bills (a motion put under "Limitation of Debate" that
was moved during the second reading), still that mover and one text only.
The Federation Chamber's proceedings are not in the mirror's House files, so
an amendment moved there and reported to the House stays a gap.
Anything else (two movers left, a mover the question does not name and two
amendments, a motion with no bill: an order for the production of
documents, a reference to a committee, a notice of motion "No. 791 standing
in the name of ...", whose text is on the Senate's Notice Paper on
aph.gov.au) stays a gap, said precisely. Nothing is joined on a heading's
words.

THE PURPOSE for the ledger gate:
  * a second reading amendment ("At the end of the motion, add ', but the
    Senate ...'", "omit all words after 'That', substitute ..."), or a
    motion: its operative words, from the first "calls on", "urges",
    "condemns", "resolves", "agrees", "supports", "opposes", "declines" ...
    to the end; what it "notes" or "recognises" before them is considerans.
    One with no operative verb at all is its own purpose, from its opening
    (amendtext.PURPOSE_CHARS): "..., but the Senate notes that aged care
    providers should have the right to refuse to provide voluntary assisted
    dying" (13 October 2026), an order for the production of documents;
  * an amendment to a bill's text ("(1) Schedule 1, item 3, page 4 (line 5),
    omit ..., substitute ...") or a request for amendments: its opening
    (amendtext.PURPOSE_CHARS), the change it makes.

Applied to au_divisions: areas, matched_terms, tier AND own_areas (union):
src/au_profiles.py places a member on an area of a division only through its
own_areas.
"""

from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET

from src import amendtext, filter as filt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAXONOMY = os.path.join(ROOT, "config", "taxonomy.yaml")
FEED = "au-amendment-text"
DAY = "https://data.openaustralia.org.au/scrapedxml/{0}_debates/{1}.xml"
LISTING = "https://data.openaustralia.org.au/scrapedxml/{0}_debates/"
CHAMBER_FILES = {"house": "representatives", "senate": "senate"}

_CANDIDATE = re.compile(r"\b(?:amendments?|motion|sheets?|request|stand as printed|be opposed|"
                        r"disallow|notices? of motion)\b", re.I)
_PROCEDURAL = re.compile(r"\b(?:the question be now put|debate be (?:now )?adjourned|be not further heard|"
                         r"no further heard|the (?:senate|house) do now adjourn|the motion be (?:now )?put|"
                         r"leave be (?:granted|not granted)|that the (?:business|time) for)\b", re.I)
_SHEET = re.compile(r"\bsheets?\s+(?:No\.?\s*)?([A-Z]{0,3}\d{2,5})", re.I)
_SECOND_READING = re.compile(r"at the end of the motion,? add|omit all words after|second reading amendment", re.I)
_BILL_CHANGE = re.compile(r"\(\d+\)\s*(?:Schedule|Clause|Page|Title|Heading)\b|\bitems?\s+\d+\b.{0,40}\bstand as printed",
                          re.I | re.S)
_OPERATIVE = re.compile(r"\b(calls? (?:on|upon)|urges|requests|demands|resolves|agrees|approves|condemns|instructs|"
                        r"commits|directs|endorses|rejects|declines|supports|opposes|affirms|orders|refers|"
                        r"is of the opinion)\b", re.I)
_MOVER = re.compile(r"\bI move\b", re.I)
LOOKBACK_DAYS = 30        # earlier sitting days of the chamber searched for a debate's movers
_BILL_MOTION = re.compile(r"I move:?\s*(?:That )?(?:this|these|the) bills? (?:now )?(?:be )?(?:now )?read", re.I)
_STAND = re.compile(r"stand as printed", re.I)
# A speech that MOVES something ("I move:", "I move that", "I move the
# amendment ..."), not one that mentions a motion ("the motion I move today").
_MOVES = re.compile(r"\bI move(?:\s*:|\s+(?:that|the|amendments?|my|as|on|to|in|a|an|government|opposition|"
                    r"request|sheet|schedule|item)\b)", re.I)
_NAMED_SENATOR = re.compile(r"moved by (?:Senator|the Minister,? Senator)\s+([A-Z][\w'’-]+(?:[ -][A-Z][\w'’-]+)?)")
_NAMED_MEMBER = re.compile(r"(?:moved by )?the (?:honourable |hon\.? )?member for ([A-Z][\w'’ -]+?)(?=\s+be\b|,|\.|$)")
_NAMED_TITLE = re.compile(r"moved by (?:Mr|Ms|Mrs|Dr|Miss)\.?\s+([A-Z][\w'’-]+)")
_QUESTION = re.compile(r"\bthe question is\b", re.I)
# "In accordance with the resolution agreed to on 27 October 2026, the House
# will now consider the bill in detail as a whole. The question now is that
# the amendments circulated by the member for Ryan be agreed to." followed by
# the amendments in full: the House's consideration in detail of 29 October
# 2026, where nobody says "I move" and the question put before the division
# names the mover only.
_CIRCULATED = re.compile(r"\bthe question (?:now )?is (?:that )?the amendments? circulated by\b", re.I)


def operative(text):
    m = _OPERATIVE.search(text or "")
    return (text or "")[m.start():].strip() if m else ""


def _speech(el):
    parts = [" ".join("".join(p.itertext()).split()) for p in el.iter("p")]
    text = " ".join(p for p in parts if p)
    return text or " ".join("".join(el.itertext()).split())


def sections(raw):
    """[(stage, frozenset(bill ids), [(speaker id, speaker name, text)], division numbers)]
    for each section of a day file (a minor heading to the next), in order."""
    root = ET.fromstring(raw)
    out, cur = [], None
    for el in root:
        if el.tag == "minor-heading":
            heading = " ".join("".join(el.itertext()).split())
            cur = {"stage": heading.split(";")[-1].strip().lower(), "bills": set(), "movers": [],
                   "divisions": []}
            out.append(cur)
        elif cur is None:
            continue
        elif el.tag == "bills":
            cur["bills"] |= {b.get("id") for b in el.iter("bill") if b.get("id")}
        elif el.tag == "speech":
            text = _speech(el)
            m = _MOVES.search(text)
            if m:
                cur["movers"].append((el.get("speakerid") or "", el.get("speakername") or "", text[m.start():]))
        elif el.tag == "division":
            cur["divisions"].append(int(el.get("divnumber") or 0))
    return [(c["stage"], frozenset(c["bills"]), c["movers"], c["divisions"]) for c in out]


def _names_items(question, text):
    """True when `text` names the schedule and every item the question puts
    ("items 4 and 20 on schedule 5 stand as printed"); False when the
    question names none (the whole bill: never joined)."""
    head = (question or "").split("stand as printed")[0]
    scheds = re.findall(r"schedules?\s+(\d+)", head, re.I)
    items = re.findall(r"\d+", (re.search(r"items?\s+([\d,\sand to-]+)", head, re.I) or [None, ""])[1] or "")
    if not scheds and not items:
        return False
    low = (text or "").lower()
    return all(re.search(r"schedule\s+{0}\b".format(n), low) for n in scheds) and \
        all(re.search(r"items?\s+{0}\b".format(n), low) for n in items)


def named_mover(question):
    """('senator', 'Pratt') / ('member', 'Curtin') / ('title', 'Joyce') the
    question names as mover, or None."""
    for kind, rx in (("senator", _NAMED_SENATOR), ("member", _NAMED_MEMBER), ("title", _NAMED_TITLE)):
        m = rx.search(question or "")
        if m:
            return kind, m.group(1).strip()
    return None


def division_texts(raw, number):
    """(question, [movers]) for division `number` of a day file: the last
    question speech before it, from "The question is", and every "I move"
    speech of its section, from "I move", oldest first. None when the day has
    no such division."""
    root = ET.fromstring(raw)
    speeches = []
    for el in root:
        if el.tag in ("major-heading", "minor-heading"):
            speeches = []
        elif el.tag == "speech":
            speeches.append(_speech(el))
        elif el.tag == "division":
            if int(el.get("divnumber") or 0) != int(number):
                continue
            question = None
            for text in reversed(speeches):
                m = _QUESTION.search(text)
                if m:
                    question = text[m.start():]
                    break
            movers = []
            for text in speeches:
                m = _MOVER.search(text)
                if m:
                    movers.append(text[m.start():])
            return question, movers
    return None


def circulated_text(raw, number):
    """The Chair's "question now is that the amendments circulated by the
    member for X be agreed to" speech, from that sentence, put since the
    previous division of division `number`'s section; None when there is
    none. The amendments it puts are printed after it."""
    root = ET.fromstring(raw)
    found = None
    for el in root:
        if el.tag in ("major-heading", "minor-heading"):
            found = None
        elif el.tag == "speech":
            text = _speech(el)
            m = _CIRCULATED.search(text)
            if m:
                found = text[m.start():]
        elif el.tag == "division":
            if int(el.get("divnumber") or 0) == int(number):
                return found
            found = None
    return None


def purpose_of(text):
    """What a moved text is for (module docstring)."""
    if _BILL_CHANGE.search(text or "") and not _SECOND_READING.search(text or ""):
        return text, amendtext.PURPOSE_CHARS
    op = operative(text)
    if op:
        return op, amendtext.OPERATIVE_CHARS
    # No operative verb: the Senate "notes that aged care providers should
    # have the right to refuse ...", an order for the production of
    # documents. What it says first is what it is for.
    return text, amendtext.PURPOSE_CHARS


class AustraliaReader(amendtext.Reader):
    cc, table, key_col = "au", "au_divisions", "division_key"
    version = "1"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._days = {}
        self._listings = {}
        self._conn = None
        # The mirror is a volunteer service: one request a second, as the
        # collector reads it (tools/au_rollcalls.OA_THROTTLE_S).
        setter = getattr(client, "set_host_throttle", None)
        if setter:
            setter("data.openaustralia.org.au", 1.0)

    def taxonomy(self):
        if self._tax is None:
            self._tax = (filt.load_taxonomy(TAXONOMY),
                         filt.Watchlist(entities=[], bill_titles=[], act_shorts=[]), None)
        return self._tax

    def candidates(self, conn):
        self._conn = conn
        rows = conn.execute(
            "SELECT division_key, chamber, date, number, minor_heading, question, motion, areas "
            "FROM au_divisions ORDER BY date DESC, division_key").fetchall()
        out = []
        for r in rows:
            row = {"key": r[0], "chamber": r[1], "date": r[2], "number": r[3], "minor": r[4],
                   "question": r[5], "motion": r[6], "areas": r[7],
                   "title": "{0}: {1}".format(r[4] or "", (r[5] or "")[:160])}
            if self.refs(row):
                out.append(row)
        return out

    def refs(self, row):
        q = row.get("question") or ""
        if not q or not _CANDIDATE.search(q) or _PROCEDURAL.search(q[:300]):
            return []
        return ["{0}/{1}".format(row["chamber"], row["date"]), str(row["number"])]

    def fetch(self, row, refs):
        url = DAY.format(CHAMBER_FILES[row["chamber"]], row["date"])
        try:
            if url not in self._days:
                self._days[url] = self.client.get_bytes(url, FEED, "day-{0}-{1}".format(row["chamber"], row["date"]),
                                                        archive=False)
            found = division_texts(self._days[url], row["number"])
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return amendtext.unreadable(refs, "Hansard {0} {1}: {2}".format(row["chamber"], row["date"],
                                                                            str(exc)[:120]))
        if found is None:
            return amendtext.unreadable(refs, "{0}: no division {1} in the day file".format(row["key"], row["number"]))
        question, movers = found
        if not question:
            return amendtext.unreadable(refs, "{0}: no question put before the division".format(row["key"]))
        head = re.split(r"(?<=be agreed to\.)|(?<=stand as printed\.)", question, maxsplit=1)
        incorporated = len(head) > 1 and len(head[1].strip()) > 80
        if not incorporated and not movers:
            # Put once with the amendments printed in full, then again before
            # the division naming the mover only (CIRCULATED): the earlier
            # one, when it names the same member.
            try:
                circ = circulated_text(self._days[url], row["number"])
            except ET.ParseError:
                circ = None
            who = named_mover(question)
            if circ and who and named_mover(circ) == who:
                split = re.split(r"(?<=be agreed to\.)", circ, maxsplit=1)
                if len(split) > 1 and len(split[1].strip()) > 80:
                    question, head, incorporated = circ, split, True
        sheets = _SHEET.findall(head[0])
        mover = None
        if sheets:
            named = [m for m in movers if set(_SHEET.findall(m[:400])) & set(sheets)]
            mover = named[-1] if named else None
        elif movers:
            mover = movers[-1]
        texts = []
        if incorporated:
            p, lim = purpose_of(head[1].strip())
            texts.append(amendtext.entry("question put (amendments incorporated)", "amendment", row["key"], url,
                                         p, question, purpose_chars=lim))
        if mover and not (incorporated and mover[:200] in question):
            body = re.sub(r"^I move\b[^:]*:\s*", "", mover, count=1)
            p, lim = purpose_of(body)
            kind = "amendment" if re.search(r"amendment|request", mover[:200], re.I) else "motion"
            texts.append(amendtext.entry("{0} moved".format(kind), kind, row["key"], url, p, mover,
                                         purpose_chars=lim))
        if not texts and not sheets and not movers:
            found = self._moved_earlier(row, url, question)
            if isinstance(found, amendtext.Lookup):
                return found if found.status == "ok" else amendtext.Lookup(
                    "unreadable", refs=refs, reason=found.reason)
        if not texts:
            if sheets:
                return amendtext.unreadable(refs, "{0}: sheet {1} is not incorporated in Hansard; the sheets are on "
                                                  "aph.gov.au, which refuses us (APH emailed 9 October 2026)".format(
                                                      row["key"], ", ".join(sheets)))
            return amendtext.unreadable(refs, "{0}: no motion or amendment moved in its section".format(row["key"]))
        return amendtext.Lookup("ok", refs=refs, texts=texts)

    def _day(self, chamber, date):
        url = DAY.format(CHAMBER_FILES[chamber], date)
        if url not in self._days:
            self._days[url] = self.client.get_bytes(url, FEED, "day-{0}-{1}".format(chamber, date),
                                                    archive=False)
        return url, self._days[url]

    def _moved_earlier(self, row, url, question):
        """The amendment or motion the division's question puts, moved in an
        earlier section of the same debate, by bill IDs (module docstring).
        A Lookup ('ok' with the text, or 'unreadable' with why)."""
        try:
            here = sections(self._days[url])
        except Exception:                               # noqa: BLE001
            return None
        mine = next((sec for sec in here if int(row["number"]) in sec[3]), None)
        if mine is None or not mine[1]:
            return amendtext.unreadable([], "{0}: no motion or amendment moved in its section, and the "
                                            "section names no bill to follow the debate by".format(row["key"]))
        stage, bills = mine[0], mine[1]
        # The stage the amendment was moved at: the House takes a bill's
        # Federation Chamber report on amendments moved there at second
        # reading or in detail; any other stage is its own.
        stages = (({"report from federation chamber", "second reading", "consideration in detail"})
                  if stage == "report from federation chamber" else {stage})
        try:
            listed = self._listing(row["chamber"])
        except Exception as exc:                        # noqa: BLE001
            return amendtext.unreadable([], "{0}: the Hansard listing: {1}".format(row["key"], str(exc)[:80]))
        days = [row["date"]] + [d for d in sorted(listed, reverse=True) if d < row["date"]][:LOOKBACK_DAYS]
        cands, wide = [], []
        for d in days:
            try:
                day_url, raw = self._day(row["chamber"], d)
                secs = sections(raw)
            except Exception as exc:                    # noqa: BLE001
                return amendtext.unreadable([], "{0}: Hansard {1} {2}: {3}".format(
                    row["key"], row["chamber"], d, str(exc)[:80]))
            if d == row["date"]:
                secs = secs[:secs.index(mine)] if mine in secs else []
            for sec in secs:
                if sec[1] == bills:
                    got = [(d, day_url) + m for m in sec[2]]
                    wide += got
                    if sec[0] in stages:
                        cands += got
        who = named_mover(question)
        if who and not any(self._is_mover(c[2], c[3], who, c[0]) for c in cands):
            # A mover the question names who moved nothing at this stage (a
            # motion put at "Limitation of Debate" or "First Reading" that was
            # moved during the second reading): any stage of the same bills,
            # still that mover only, still exactly one text.
            cands = wide
        cands = [c for c in cands if not _BILL_MOTION.search(c[4][:200])]
        if re.search(r"second reading amendment", question or "", re.I):
            cands = [c for c in cands if _SECOND_READING.search(c[4]) or
                     re.search(r"\bamendment", c[4][:120], re.I)]
        elif re.search(r"\bamendments?\b", (question or "")[:200], re.I) and \
                not re.search(r"\bmotion\b", (question or "")[:120], re.I):
            # "the amendment moved by ...": only a moved text that amends.
            cands = [c for c in cands if _SECOND_READING.search(c[4]) or _BILL_CHANGE.search(c[4]) or
                     re.search(r"\bamendments?\b|be omitted|omit all words", c[4][:300], re.I)]
        if who:
            cands = [c for c in cands if self._is_mover(c[2], c[3], who, c[0])]
        elif len(mine[3]) > 1:
            # Several divisions in the section and no mover named: which
            # text each was on is not said.
            return amendtext.unreadable([], "{0}: moved on another day; the question names no mover and its "
                                            "section holds {1} divisions".format(row["key"], len(mine[3])))
        if _STAND.search(question or ""):
            # "items 4 and 20 of schedule 5 stand as printed": only a request
            # that names that schedule and every one of those items.
            cands = [c for c in cands if _names_items(question, c[4])]
        distinct = {" ".join(c[4].split())[:300]: c for c in cands}
        if len(distinct) != 1:
            return amendtext.unreadable([], "{0}: moved on another day; {1} candidate(s) in the earlier "
                                            "sections of the debate on {2} ({3}){4}".format(
                                                row["key"], len(distinct), ",".join(sorted(bills)), stage,
                                                ", mover named: {0}".format(who[1]) if who else ""))
        d, day_url, _sid, _name, text = next(iter(distinct.values()))
        body = re.sub(r"^I move\b[^:]*:\s*", "", text, count=1)
        p, lim = purpose_of(body)
        kind = "amendment" if re.search(r"amendment|request", text[:200], re.I) or _SECOND_READING.search(text) \
            else "motion"
        return amendtext.Lookup("ok", texts=[amendtext.entry("{0} moved on {1}".format(kind, d), kind, row["key"],
                                                             day_url, p, text, purpose_chars=lim)])

    def _listing(self, chamber):
        """Every sitting day the mirror holds for a chamber (its directory
        listing, read once a run): au_hansard_files holds only the days the
        collector read."""
        if chamber not in self._listings:
            page = self.client.get_text(LISTING.format(CHAMBER_FILES[chamber]), FEED,
                                        "listing-{0}".format(chamber), archive=False)
            self._listings[chamber] = sorted(set(re.findall(r'href="(\d{4}-\d{2}-\d{2})\.xml"', page)))
        return self._listings[chamber]

    def _is_mover(self, speaker_id, speaker_name, who, date):
        kind, name = who
        if kind in ("senator", "title"):
            return " ".join(speaker_name.split()).lower().endswith(name.lower())
        if self._conn is None:
            return False
        office = (speaker_id or "").replace("uk.org.publicwhip/", "")
        got = self._conn.execute("SELECT electorate FROM au_offices WHERE office_id=?", (office,)).fetchone()
        return bool(got and (got[0] or "").strip().lower() == name.strip().lower())

    def apply(self, conn, row, result):
        changed = amendtext.apply_columns(conn, "au_divisions", "division_key", row["key"], result)
        return amendtext.apply_columns(conn, "au_divisions", "division_key", row["key"], result,
                                       areas_col="own_areas", terms_col=None, tier_col=None) or changed


def make_reader(client):
    return AustraliaReader(client)
