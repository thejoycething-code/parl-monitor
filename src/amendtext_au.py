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
_QUESTION = re.compile(r"\bthe question is\b", re.I)


def operative(text):
    m = _OPERATIVE.search(text or "")
    return (text or "")[m.start():].strip() if m else ""


def _speech(el):
    parts = [" ".join("".join(p.itertext()).split()) for p in el.iter("p")]
    text = " ".join(p for p in parts if p)
    return text or " ".join("".join(el.itertext()).split())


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
        if not texts:
            if sheets:
                return amendtext.unreadable(refs, "{0}: sheet {1} is not incorporated in Hansard; the sheets are on "
                                                  "aph.gov.au, which refuses us (APH emailed 9 October 2026)".format(
                                                      row["key"], ", ".join(sheets)))
            return amendtext.unreadable(refs, "{0}: no motion or amendment moved in its section".format(row["key"]))
        return amendtext.Lookup("ok", refs=refs, texts=texts)

    def apply(self, conn, row, result):
        changed = amendtext.apply_columns(conn, "au_divisions", "division_key", row["key"], result)
        return amendtext.apply_columns(conn, "au_divisions", "division_key", row["key"], result,
                                       areas_col="own_areas", terms_col=None, tier_col=None) or changed


def make_reader(client):
    return AustraliaReader(client)
