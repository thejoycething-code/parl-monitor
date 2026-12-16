"""New Brunswick Hansard 2009-2019, from the Legislative Library's PDFs.

THE SOURCE (16 November 2026): legnb.ca publishes Hansard from session 58-3
(November 2016) on; earlier transcripts are "available upon request through
the Legislative Library" (prov_nb_hansard.list_days). Chris asked; the
Library (Tom Stillwell, leglibbib@legnb.ca) emailed every House transcript
from November 2009 (56-4) to November 2016 as PDFs, about ten to an email,
named "<sitting> <date>c.pdf" ("54 2013-06-18c.pdf", "13 2009-12-08 c.pdf").
On 14 December 2026 it (Jessica Larocque) sent the 89 sitting days legnb.ca
lists no transcript for after that: 3 November 2016 to 16 March 2018, and
eight days between 14 December 2018 and 13 June 2019.
They are not online anywhere, so they are read from a folder
(tools/nb_library_hansard.py --dir), never fetched.

THE "c" EDITION, measured on 17 November 2009, 10 May 2011 and 18 June 2013:
ONE column, each speech as spoken -- English or French, never both -- with
the headings in the language of the floor at that moment ("Questions
orales", "Gaz de schiste"). So, unlike the bilingual "b" edition the weekly
reads, every turn is kept in its own language and tagged with it: English
turns go to the English taxonomy, French ones are stored as 'fr' (and go to
a French layer only when the run has one; see prov_speeches.store_day).

  page 1        the cover, in Corel's spaced type ("Third Sessio n 57th Assembly")
  pages 2-8     contents, the members by riding, the Cabinet: skipped
  then          "Daily Sitting 54 / Assembly Chamber, / Tuesday, June 18, 2013."
  turns         "Mr. Malloch: It was ...", "M. Gallant : La semaine ...",
                "Hon. Mr. Leonard: ...", "L'hon. S. Graham : Dispense."
  clock lines   "015 13:55" (tape number and time), dropped
  running head  "16 2013 June 18 juin" at y 709, dropped
  paragraphs    lines 13-14 pt apart; a paragraph break leaves 27-28
"""

from __future__ import annotations

import collections
import os
import re
import unicodedata

from src import prov_speeches as sp
from src.ingest import prov_nb_hansard as nbh
from src.prov_fetch import Unreadable

PROV = "nb"
LANGUAGE = "en"

TOP, BOTTOM = 700.0, 40.0
PARA_GAP = 20.0
COLUMN_CUT = 300.0
GUTTER = 8.0
REACH = 30.0
SUPER_RISE = 8

_ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6}
_SESSION = re.compile(r"(first|second|third|fourth|fifth|sixth)session(\d{2})(?:st|nd|rd|th)assembly", re.I)
# "54 2013-06-18c.pdf", "13 2009-12-08 c.pdf", "15 2016-02-04b.pdf", and from
# December 2015 "07 2015-12-10 BL.pdf" (one column, as spoken, like "c"),
# and once "02 2013-11-06c .pdf".
_FILE = re.compile(r"^(?P<n>\d{1,3})\s+(?P<d>\d{4}-\d{2}-\d{2})\s*(?P<ed>[a-z]{0,2})\s*\.pdf$", re.I)
_CLOCK = re.compile(r"^\d{3}\s+\d{1,2}:\d{2}$|^\d{1,2}:\d{2}$")
_HON = r"(?:Hon\.|L[’']hon\.)"
_TITLE = r"(?:Mr\.|Ms\.|Mrs\.|Miss|Dr\.|M\.|Mme|Mlle)"
_LABEL = re.compile(
    r"^(?P<l>(?:" + _HON + r"\s*(?:" + _TITLE + r"\s*)?[^:]{1,50}?"
    r"|" + _TITLE + r"\s*[^:]{1,50}?"
    r"|(?:Mr\.|Madam|Madame|M\.|Mme)\s+(?:Deputy\s+|Acting\s+)?(?:Speaker|Chair(?:man|person)?)"
    r"|(?:Le|La)\s+(?:vice-)?pr[ée]sident(?:e)?(?:\s+suppl[ée]ant(?:e)?)?"
    r"|(?:Some\s+|An\s+)?Hon\.\s+Members?|Des\s+voix|Une\s+voix|Plusieurs\s+voix"
    r"|(?:The\s+)?Clerk|(?:Le|La)\s+greffi[eè]re?)"
    r")\s*:\s*(?P<r>.*)$", re.S)
# A turn that opens in narration: "Mr. MacIntyre, as mover of the address in
# reply ..., spoke as follows: Mr. Speaker, ...", "Mr. Harrison, after
# requesting permission to speak from a seat other than his own: I would ...",
# "Hon. Mr. Higgs, after all items under the Department of Finance had been
# presented: ...", "M. Bernard LeBlanc, à l'appel du projet de loi 45, ... :".
# Only these openings: "Mr. Speaker, I would say this: ..." inside a speech
# is not a new turn, nor is "Mr. MacIntyre moved, seconded by ...".
_NARRATED = re.compile(
    r"^(?P<l>(?:" + _HON + r"\s*(?:" + _TITLE + r"\s*)?|" + _TITLE + r"\s*)[^,:]{1,50}),\s"
    r"(?:(?:after|as|having|rising|resuming|on behalf|with leave|à|après|au nom|reprenant)\b[^:]{0,300}?"
    r"|[^:]{0,300}?\b(?:spoke as follows|prononce le discours suivant))\s*:\s*(?P<r>.*)$", re.S)
# A French-led day: "M. Gallant reprend le débat ajourné sur la motion
# d'adresse en réponse au discours du trône, en ces termes : ..." (7 November
# 2013), with no comma after the name.
_NARRATED_FR = re.compile(
    r"^(?P<l>(?:" + _HON + r"\s*(?:" + _TITLE + r"\s*)?|" + _TITLE + r"\s*)[^,:]{1,50}?)\s+"
    r"(?:reprend|prend la parole|propose)\b[^:]{0,300}?\ben ces termes\s*:\s*(?P<r>.*)$", re.S)
_INITIAL_M = re.compile(r"^Hon\.\s*M\. [A-ZÀ-Þ][\w’'\-]+$")
# The record opens on "Daily Sitting 54 / Assembly Chamber," or, on a day
# whose first words were French, "Jour de séance 03 / Chambre de
# l'Assemblée législative le jeudi 7 novembre 2013".
_OPEN = re.compile(r"^(?:Daily Sitting \d+|Assembly Chamber,?|Jour de séance \d+"
                   r"|Chambre de l[’']Assemblée législative(?: \w+ \d{1,2}(?:er)? \w+ \d{4})?\.?)$")


def _narrated(p):
    return _NARRATED.match(p) or _NARRATED_FR.match(p)


def parse_name(filename):
    """(sitting number, ISO date, edition letter) from the Library's file
    name, or None."""
    m = _FILE.match(os.path.basename(filename).strip())
    return (int(m.group("n")), m.group("d"), m.group("ed").lower()) if m else None


def session_of(cover_text):
    """(legislature, session) from the cover, whose type Corel spaces
    ('Third Sessio n 57th Assembly'), or None."""
    m = _SESSION.search(re.sub(r"\s+", "", cover_text or ""))
    return (int(m.group(2)), _ORD[m.group(1).lower()]) if m else None


def cover(raw):
    import io

    import pypdf
    try:
        return pypdf.PdfReader(io.BytesIO(raw)).pages[0].extract_text() or ""
    except Exception as exc:  # noqa: BLE001
        raise Unreadable("PDF could not be read: {0}".format(exc))


def paragraphs(frags):
    """The page's single column, cut into paragraphs by the gaps between
    lines, in reading order; running heads and clock lines dropped."""
    frags = [f for f in frags if not ((f[1] <= 1 and f[2] <= 1) or f[2] > TOP or f[2] < BOTTOM)]
    # A few days came as the "b" edition, two columns of the same as-spoken
    # text (25 November 2010: lines start at x 72 and x 324). Such a page is
    # read left column, then right.
    two = two_column_pages(frags)
    lines = collections.defaultdict(list)
    for page, x, y, t, x_end in frags:
        col = 1 if page in two and x >= COLUMN_CUT else 0
        lines[(page, col, round(y))].append((x, t, x_end))
    # Corel raises the small letters of 'Mme', 'MacAlpine' and '1re' about
    # 5 pt above their line ('M' at y 529, 'me' at 534): a line of nothing
    # but such letters goes back into the line just below it, where its x
    # puts it in place ('Mme Harris'), instead of being lost ('M Harris').
    for key in [k for k in lines if _raised(lines[k])]:
        page, col, y = key
        below = [k for k in lines if k[:2] == (page, col) and 0 < y - k[2] <= SUPER_RISE
                 and not _raised(lines[k])]
        if below:
            lines[max(below, key=lambda k: k[2])].extend(lines.pop(key))
    out, last = [], None
    for (page, col, y) in sorted(lines, key=lambda k: (k[0], k[1], -k[2])):
        text = nbh._join(lines[(page, col, y)])
        if not text or _CLOCK.match(text):
            last = None if text and _CLOCK.match(text) else last
            continue
        if _raised(lines[(page, col, y)]):
            continue                     # a superscript with no line below it
        if last is None or last[:2] != (page, col) or last[2] - y > PARA_GAP:
            out.append(text)
        elif out[-1].endswith("-") and not out[-1].endswith(" -") and text[:1].islower():
            out[-1] = out[-1][:-1] + text   # a word hyphenated across the line
        else:
            out[-1] += " " + text
        last = (page, col, y)
    return out


def _raised(frags):
    text = nbh._join(frags)
    return bool(text) and len(text) <= 3 and text.isalpha() and text.islower()


def language_of(text):
    """'fr' or 'en', by function words (prov_nb_hansard.english_score)."""
    return "en" if nbh.english_score(text)[0] >= 0 else "fr"


def parse_paragraphs(paras):
    start = next((i for i, p in enumerate(paras) if _OPEN.match(p)), None)
    if start is None:
        start = next((i for i, p in enumerate(paras) if p.startswith("(The House met")
                      or p.startswith("(La séance est ouverte")), 0)
    paras = paras[start:]
    blocks = []
    for i, p in enumerate(paras):
        nxt = paras[i + 1] if i + 1 < len(paras) else ""
        if _OPEN.match(p) or re.match(r"^\w+day, \w+ \d{1,2}, \d{4}\.?$", p):
            continue
        if heading(p, nxt):
            if blocks and blocks[-1][0] == "subject":
                blocks[-1] = ("rubric", blocks[-1][1])
            blocks.append(("subject", p, sp.bill_number(p)))
            continue
        m = _narrated(p) or _LABEL.match(p)
        if m and len(m.group("l").split()) <= 7:
            label = m.group("l").strip()
            blocks.append(("label", label if _INITIAL_M.match(label) else fix_label(label), m.group("r").strip()))
        elif p.startswith("(") or p.startswith("["):
            blocks.append(("proc", p))
        else:
            blocks.append(("para", p))
    turns = sp.turns_from_blocks(blocks)
    for t in turns:
        t["language"] = language_of(" ".join(t["paras"])) if t["paras"] else "en"
    return turns


class InitialM:
    """'Hon. M. Wilson' in an English paragraph is Mary Wilson by her initial
    (2019, beside Sherry Wilson), not 'Hon. Mr. Wilson'. The label is asked
    as printed first, and as 'Mr.' only when no minister has that initial
    ('Hon. M. Williams', 2011). "L'hon. M. ..." is French for 'Hon. Mr.' and
    never comes here as 'M.' (fix_label)."""

    def __init__(self, inner):
        self.inner = inner

    def __getattr__(self, name):
        return getattr(self.__dict__["inner"], name)

    def resolve(self, raw, date, legislature=None, document=None):
        key, how = self.inner.resolve(raw, date, legislature, document=document)
        if key or not _INITIAL_M.match(raw or ""):
            return key, how
        return self.inner.resolve(fix_label(raw), date, legislature, document=document)


def fix_label(label):
    """The label in the English form the roster resolver knows.

    Corel prints the small letters of 'Mme', 'Mlle' and 'MacAlpine' raised.
    When they sit inside one drawn run with the rest of the name, paragraphs()
    can only put them at the run's end: "L'hon. M  Dubé me" is "Hon. Mme
    Dubé", "Mrs. M Alpine-Stiles ac" is "Mrs. MacAlpine-Stiles". Then the
    French title becomes the English one, which the resolver reads ("Hon. M.
    Haché" -> "Hon. Mr. Haché"; "M." alone would be taken for an initial).
    """
    s = re.sub(r"\s+", " ", label).strip()
    if sp.is_chair(s):
        return s
    # "Mr. Northrup read the following", "Hon. Mr. Higgs proposed the
    # following amendment", "M. Gallant donne les explications suivantes":
    # the name is what comes before the first lower-case word.
    s = re.sub(r"^((?:\S+ )*?[A-ZÀ-Þ][\w’'\-]+) [a-zà-ÿ]{3,}\b(?!['’]).*$", r"\1", s)
    s = re.sub(r"^L[’']hon\.\s*", "Hon. ", s)
    m = re.match(r"^(?P<pre>(?:Hon\. )?)M(?: |(?=[A-Z]))(?P<name>[^:]+?)(?: ?(?P<sup>me)| (?P<sup2>lle))$", s)
    if m:
        s = "{0}{1} {2}".format(m.group("pre"), "Mme" if m.group("sup") else "Mlle", m.group("name"))
    s = re.sub(r"\bM ?(?P<name>[A-Z][\w’'\-]+) ?ac$", r"Mac\g<name>", s)
    # A bare 'M' whose raised letters were lost: in the title's place it is
    # 'M.' or 'Mme', which is not known, so the title is dropped; after a
    # title it is 'Mac'.
    s = re.sub(r"^(Hon\. )?M (?=[A-Z])", r"\1", s)
    s = re.sub(r"\b(Mr\.|Mrs\.|Ms\.|Miss|Dr\.) M (?=[A-Z][a-z])", r"\1 Mac", s)
    s = re.sub(r"^(Hon\. )?M\. ", r"\1Mr. ", s)
    s = re.sub(r"^(Hon\. )?(Mme|Mlle) ", r"\1Ms. ", s)
    return s


def heading(p, nxt):
    if _LABEL.match(p) or _narrated(p):
        return False
    return nbh.is_heading(p, nxt) or (
        # 'Questions orales' then 'Gaz de schiste' then 'M. Gallant : ...'
        len(p) <= 90 and len(p.split()) <= 12 and p[:1].isupper()
        and not re.search(r"[.?!:;,”\"’)\]—–-]$", p) and not re.match(r"^\d", p)
        and bool(_LABEL.match(nxt) or _narrated(nxt)))


_CODE = re.compile(r"^\((PC|L|G|I|IND|NDP|PA)\)$")
PARTIES = {"PC": "Progressive Conservative Party of New Brunswick", "L": "Liberal Party of New Brunswick",
           "IND": "Independent", "I": "Independent", "NDP": "New Democratic Party of New Brunswick"}


def member_list(frags, pages=12):
    """The List of Members by Constituency at the front of a PDF, read by
    position: [(party code, name)], and the session its heading prints. Before
    2014 the page is drawn a column at a time (every riding, then every code,
    then every name), so its plain text pairs nothing up; on the page each
    member's code and name stand on one line. A vacant seat has no name."""
    lines = collections.defaultdict(list)
    for page, x, y, t, x_end in frags:
        if page < pages:
            lines[(page, round(y))].append((x, t, x_end))
    heads = {p: y for (p, y), row in lines.items()
             if "LISTOFMEMBERSBYCONSTITUENCY" in re.sub(r"\s+", "", nbh._join(row)).upper()}
    if not heads:
        return None, []
    page = min(heads)
    session, rows = None, []
    for (p, y) in sorted((k for k in lines if k[0] == page), key=lambda k: -k[1]):
        row = sorted(lines[(p, y)])
        m = re.search(r"(first|second|third|fourth|fifth|sixth)sessionofthe(\d{2})",
                      re.sub(r"\s+", "", nbh._join(row)), re.I)
        if m and session is None:
            session = (int(m.group(2)), _ORD[m.group(1).lower()])
        for i, (_x, t, _e) in enumerate(row):
            code = _CODE.match(re.sub(r"\s+", "", t))
            name = nbh._join(row[i + 1:]) if code else ""
            if name:
                rows.append((code.group(1), name))
    return session, rows


def match_members(rows, members):
    """({member_key: party}, problems). `members`: {key: full name} of those
    sitting that day. Corel scatters spaces through the names ('Hon. K elly
    Lam rock', 'L. Joan M Alpine- Stiles') and prints short forms, so a row is
    matched on letters only: the surname closes it and the given name's first
    letter opens it, for exactly one member -- unique or nothing."""
    def letters(s):
        s = unicodedata.normalize("NFKD", s or "")
        return "".join(c for c in s if c.isalpha() and not unicodedata.combining(c)).lower()
    out, problems = {}, []
    for code, name in rows:
        bare = re.sub(r"^H\s*o\s*n\s*\.\s*", "", name.strip())
        bare = re.sub(r"^D\s*r\s*\.\s*", "", bare)
        bare = letters(re.sub(r",\s*(?:Q\s*\.\s*C\s*\.|K\s*\.\s*C\s*\.)?\s*$", "", bare))
        hits = []
        for key, (given, surname) in members.items():
            sur = letters(surname)
            if not (bare.endswith(sur) or sur.startswith("mac") and bare.endswith("m" + sur[3:])):
                continue
            if letters(given) and bare[:-len(sur)] and bare.startswith(letters(given)):
                hits.append((2, key))
            elif letters(given)[:1] and bare[:-len(sur)][:1] == letters(given)[:1]:
                hits.append((1, key))
            else:
                hits.append((0, key))
        best = [k for s, k in hits if s == max(h[0] for h in hits)]
        if len(best) != 1 or PARTIES.get(code) is None:
            problems.append("{0!r} ({1}): {2}".format(name, code, ", ".join(sorted(best)) or "nobody sitting"))
        elif best[0] in out:
            problems.append("{0} matched more than one row; no party stored".format(best[0]))
            out[best[0]] = None
        else:
            out[best[0]] = PARTIES[code]
    return {k: p for k, p in out.items() if p}, problems


def two_column_pages(frags):
    """The pages set in two columns: those where most of the lines reaching
    the right half of the page BEGIN there, after a gutter (or with nothing
    to their left), instead of running on from the left half.

    Where a fragment starts is not enough (14 December 2026). Word draws a
    line in several pieces, and on 24 March, 1 and 17 November 2017 so many
    pieces started past the middle that the old test (a third of the
    fragments) took a one-column record for two and cut each line in half:
    "I sat a room. Now, I sit at the back"."""
    rows = collections.defaultdict(list)
    for page, x, y, t, x_end in frags:
        if BOTTOM <= y <= TOP and t.strip():
            rows[(page, round(y))].append((x, x_end))
    count = collections.defaultdict(lambda: [0, 0])
    for (page, _y), row in rows.items():
        if max(x_end for _x, x_end in row) < COLUMN_CUT + REACH:
            continue                     # a short line says nothing
        left = [x_end for x, x_end in row if x < COLUMN_CUT]
        right = [x for x, _x_end in row if x >= COLUMN_CUT]
        split = bool(right) and (not left or min(right) - max(left) >= GUTTER)
        count[page][split] += 1
    return {p for p, (whole, split) in count.items() if split >= 10 and split > whole}


def two_column(frags):
    """True for the "b" edition: most pages carry a second column."""
    pages = {f[0] for f in frags if BOTTOM <= f[2] <= TOP}
    return len(two_column_pages(frags)) * 2 > len(pages)


def parse_pdf(raw):
    frags = nbh.fragments(raw)
    if two_column(frags):
        # The "b" edition (25 November 2010, 29 March and 29 November 2012)
        # is the bilingual one the weekly reads: each paragraph beside its
        # translation. The English of each pair is kept, as the weekly does.
        turns = parse_paragraphs(nbh.english_stream(frags))
        for t in turns:
            t["language"] = "en"
        return turns
    return parse_paragraphs(paragraphs(frags))


def list_days(folder):
    """Every Library PDF in `folder`: [{key, date, legislature, session,
    sitting, path, url, document}]. A file whose name or cover cannot be read
    is returned with 'problem' set, so the run records it."""
    days, seen = [], {}
    names = [n for n in os.listdir(folder) if parse_name(n)]
    names = sorted(names, key=lambda n: parse_name(n)[1]) + sorted(n for n in os.listdir(folder) if not parse_name(n))
    for name in names:
        if not name.lower().endswith(".pdf"):
            continue
        path = os.path.join(folder, name)
        parsed = parse_name(name)
        if not parsed:
            days.append({"key": None, "path": path, "problem": "file name not '<sitting> <date>c.pdf'"})
            continue
        n, date, edition = parsed
        with open(path, "rb") as f:
            raw = f.read()
        try:
            ls = session_of(cover(raw))
        except Unreadable as exc:
            ls = None
            days.append({"key": None, "path": path, "date": date, "problem": str(exc)})
            continue
        if not ls:
            # The "b" edition has no cover: the session of the nearest day
            # before it that has one (sessions never interleave).
            prior = [d for d in seen.values() if d["date"] <= date]
            if not prior:
                days.append({"key": None, "path": path, "date": date, "problem": "no session on the cover"})
                continue
            ls = max(prior, key=lambda d: d["date"])
            ls = (ls["legislature"], ls["session"])
        leg, sess = ls
        key = "nb-{0}-{1}-{2}".format(leg, sess, date)
        if key in seen:
            # The same day sent twice (a resend): the larger file is kept.
            if os.path.getsize(path) > os.path.getsize(seen[key]["path"]):
                seen[key]["path"] = path
            continue
        day = {"key": key, "date": date, "legislature": leg, "session": sess, "sitting": n,
               "edition": edition, "path": path, "url": None,
               "document": "NB Legislative Library, Hansard {0} (Daily Sitting {1}, {2}-{3})".format(
                   date, n, leg, sess)}
        seen[key] = day
        days.append(day)
    return days


def read_day(day):
    with open(day["path"], "rb") as f:
        raw = f.read()
    return parse_pdf(raw), []


# -- recorded votes ----------------------------------------------------------
#
# Where legnb.ca serves no Journal for a day (58-1 skips 25 and 26 March and 7
# April 2015), the Library's Hansard prints the recorded votes in full:
#
#   (Mr. Speaker ... put the question on the motion for third reading of Bill
#   9, An Act to Amend the Oil and Natural Gas Act, and the motion was carried
#   on a vote of 26 Yeas to 21 Nays, recorded as follows:
#   Yeas—Hon. Mr. Boudreau, ... Mr. LePage Mr. Coon.
#   Nays—Mr. Holder, ... Mr. Urquhart.)
#
# Held against the Journals on the 62 days with both (16 December 2026), its
# counts agree on every vote; the Journal prints one list for the 15 bills of
# 29 June 2016 where Hansard repeats it, so a day with a Journal is never read
# from here.

_VOTE = re.compile(r"put\s+the\s+question\s+on\s+(?P<q>[^()]{3,600}?),?\s+and\s+(?:the|it)\s+(?:[a-z]+\s+)?was\s+"
                   r"(?P<r>[a-z]+)\s+on\s+a\s+vote\s+of\s+(?P<y>\d+)\s+Yeas?,?\s+(?:and|to)\s+(?P<n>\d+)\s+Nays?,?\s+"
                   r"recorded\s+as\s+follows\s*:\s*Yeas\s*[—–-]\s*(?P<yl>[^()]*?)"
                   r"(?:Nays\s*[—–-]\s*(?P<nl>[^()]*?))?\)", re.S)
_VOTE_HEAD = re.compile(r"^\s*(?:=====PAGE.*|\d+\s+\d{4}\s+\w+\s+\d+\s+\w+|\w+\s+\d+\s+\w+\s+\d{4}\s+\d+)\s*$", re.M)
_NEXT_NAME = re.compile(r",\s*|(?<!Hon\.)\s+(?=(?:Hon\.\s+)?(?:Mr|Mrs|Ms|Dr)\.\s)")


def _vote_labels(text):
    flat = re.sub(r"\s+", " ", text or "").strip().rstrip(".")
    return [x.strip() for x in _NEXT_NAME.split(flat) if x.strip()]


def parse_votes(text):
    """The recorded votes a day's Hansard prints, as prov_nb's divisions."""
    out = []
    for m in _VOTE.finditer(_VOTE_HEAD.sub("", text or "")):
        q = re.sub(r"\s+", " ", m.group("q")).strip()
        bill = re.search(r"\bBill\s+(\d+)\b", q)
        motion = None if bill else re.search(r"\bMotion\s+(\d+)\b", q)
        stage = re.search(r"\b(first|second|third)\s+reading\b", q, re.I)
        out.append({"seq": len(out) + 1, "yeas": int(m.group("y")), "nays": int(m.group("n")),
                    "yea_labels": _vote_labels(m.group("yl")), "nay_labels": _vote_labels(m.group("nl")),
                    "question": q, "result": m.group("r"),
                    "vote_on": "amendment" if re.search(r"\bamendment\b", q, re.I) and not stage else "motion",
                    "stage": stage.group(1).title() + " Reading" if bill and stage else "Motion",
                    "bill_number": bill.group(1) if bill else None,
                    "motion": motion.group(1) if motion else None, "problem": None})
    return out
