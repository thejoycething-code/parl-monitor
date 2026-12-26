"""Voting records from Human Rights Council session reports.

The last gap, and it closed from a direction I had already dismissed. HRC
session reports (`A/HRC/{session}/2`) record every recorded vote in a fixed
form, they are reachable by symbol through docs.un.org with `?direct=true`,
and pypdf reads them. Session 58's report is 219 pages and carries 17 votes.

    In favour: Albania, Belgium, Bulgaria, Chile, ...
    Against: Bolivia (Plurinational State of), Burundi, China, Cuba, ...
    Abstaining: Algeria, Bangladesh, Benin, Brazil, ...

This is the UN analogue of a division list: named states, named positions, on
a specific text. Unlike the UPR tracker it is CURRENT -- a session's report is
published within weeks of it closing, not nine months later.

Two things the implementation turns on:

  * each vote is anchored to the NEAREST PRECEDING draft symbol
    (`A/HRC/58/L.30/Rev.1`), because the prose immediately around a vote block
    says only "a recorded vote was taken on the draft resolution". The symbol
    is what lets the vote be joined to the draft whose subject we already
    know from un_docs.
  * tallies are COUNTED from the name lists rather than read from the prose.
    The prose form varies ("by a recorded vote of 24 to 6, with 17
    abstentions" appears in some sections and not others), while the lists are
    always there and are the actual evidence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

REPORT_SYMBOL = "A/HRC/{session}/2"
# Sessions 13 to 15 (2010) numbered their reports after the session's
# documents, not /2 (17 December 2026).
EARLY_REPORTS = {13: "A/HRC/13/56", 14: "A/HRC/14/37", 15: "A/HRC/15/60",
                 # 17 December 2026: A/HRC/23/2 is not on docs.un.org (an
                 # error page); the session's report survives only inside the
                 # General Assembly's record A/68/53, which also holds the
                 # 22nd session, so its votes are kept by their session number.
                 23: "A/68/53"}
SHARED_REPORTS = {23}
# 26 December 2026: the session reports A/HRC/60/2 to 63/2 are not out yet
# (docs.un.org answers an HTML page), but the General Assembly's record of
# the Council (A/80/53/Add.1 for the 60th, A/81/53 for the 61st and 62nd,
# A/81/53/Add.1 for the 63rd) prints every resolution with its recorded vote.
# Read from there while the session's own report is missing; its votes are
# keyed on the resolution (A/HRC/RES/61/7), as the early reports' are.
GA_RECORDS = {60: "A/80/53/Add.1", 61: "A/81/53", 62: "A/81/53", 63: "A/81/53/Add.1"}


def of_session(votes, session):
    """Votes whose draft or resolution symbol belongs to this session."""
    mark = "/{0}/".format(int(session))
    return [v for v in votes if v.draft and mark in v.draft]

# 17 December 2026: reports before about 2018 print "In favour :" with a
# space, and a vote with no one against (or no one abstaining) prints no such
# list at all; both groups after "In favour" are optional, and the block ends
# at the next numbered paragraph.
_BLOCK = re.compile(
    r"In favour\s*:(?P<favour>.*?)"
    r"(?:Against\s*:(?P<against>.*?))?"
    r"(?:Abstaining\s*:(?P<abstaining>.*?))?(?=\n\s*\d+\.\s|\]|\Z)", re.S)

# Reports to about 2015 print each resolution in full, headed by its number
# alone on a line ("22/2."), with the vote in brackets after its text
# ("[Adopted by a recorded vote of 25 to 13 ... Malaysia]") and no L. symbol
# near it. Such a vote is keyed on the resolution: A/HRC/RES/22/2.
_RES_HEAD = re.compile(r"\n[ \t]*(\d{1,2})/(\d{1,3})\.?[ \t]*\n")
# The General Assembly's records head each resolution with its number and
# title on one line ("61/7. Sixtieth anniversary of the adoption of ...").
_RES_HEAD_INLINE = re.compile(r"\n[ \t]*(\d{1,2})/(\d{1,3})\.[ \t]+(?=[A-Z\u201c\"])")
# Symbols look like A/HRC/58/L.30/Rev.1 or A/HRC/58/L.6; a trailing full stop
# is sentence punctuation, not part of the symbol.
_SYMBOL = re.compile(r"A/HRC/\d+/L\.\d+(?:/Rev\.\d+)?")


@dataclass
class Vote:
    draft: str                        # 'A/HRC/58/L.30/Rev.1' or None
    favour: list = field(default_factory=list)
    against: list = field(default_factory=list)
    abstaining: list = field(default_factory=list)

    @property
    def tally(self):
        return (len(self.favour), len(self.against), len(self.abstaining))

    def position(self, state):
        """How one state voted, or None if it did not (absent, or not a member)."""
        for name, group in (("for", self.favour), ("against", self.against),
                            ("abstain", self.abstaining)):
            if state in group:
                return name
        return None


# Lowercase words that legitimately appear INSIDE a state name. Anything else
# in lower case means the PDF has glued the following sentence onto the last
# name in the list, which is where a naive split goes wrong: an early version
# truncated "Bolivia (Plurinational State of)" to "Bolivia (Plurinational".
_CONNECTORS = frozenset(
    "of the and de del la republic people's d'ivoire former".split())


def _states(blob):
    """Split a UN country list on commas.

    Names carry parentheses -- "Bolivia (Plurinational State of)", "Netherlands
    (Kingdom of the)" -- but never internal commas, so the split itself is
    safe. The work is deciding where the LAST name ends, because the PDF runs
    it into the next sentence with no punctuation. Tokens are kept while they
    are capitalised or a known connector, and the first other lower-case word
    ends the name.
    """
    out = []
    for part in (blob or "").split(","):
        text = re.sub(r"\s+", " ", part).strip(" .;")
        # "the former Yugoslav Republic of Macedonia" (to 2019) is the one
        # member name that starts in lower case.
        text = re.sub(r"^the former ", "The former ", text)
        if not text or not re.match(r"^[A-ZÀ-Þ(]", text):
            continue
        # A digit in the FIRST token means the whole entry is page furniture.
        # A digit later means the footer has been glued onto a real name, so
        # the name is kept and the furniture trimmed -- rejecting the whole
        # entry silently lost "Kenya" from a list, which a test caught.
        if re.search(r"\d", text.split(" ")[0]):
            continue
        kept = []
        for token in text.split(" "):
            bare = token.strip("().,").lower()
            if any(c.isdigit() for c in token):
                break                      # page footer starts here
            if token[:1].isupper() or token[:1] in "(" or bare in _CONNECTORS:
                kept.append(token)
                continue
            break
        name = " ".join(kept).strip(" .;")
        if name and len(name) <= 60:
            out.append(name)
    return out


def base_symbol(symbol):
    """'A/HRC/58/L.30/Rev.1' -> 'A/HRC/58/L.30'.

    Votes are taken on the REVISED text, so a vote cites L.30/Rev.1 while the
    draft harvest walks L.1, L.2, ... and only ever holds L.30. A revision is
    the same draft on the same agenda item, so the base symbol is the right
    key for looking up a subject -- without this, every revised draft joins to
    nothing, and revised drafts are the contested ones.
    """
    return re.sub(r"/Rev\.\d+$", "", symbol or "")


def parse_votes(text, symbol_pattern=_SYMBOL, inline_heads=False):
    """Every recorded vote in a session report, anchored to its draft.
    `inline_heads`: a General Assembly record, whose resolution heads carry
    their title on the same line."""
    votes = []
    head_re = _RES_HEAD_INLINE if inline_heads else _RES_HEAD
    for m in _BLOCK.finditer(text or ""):
        before = text[:m.start()]
        symbols = list(symbol_pattern.finditer(before))
        heads = list(head_re.finditer(before))
        draft = symbols[-1].group(0) if symbols else None
        if heads and (not symbols or heads[-1].start() > symbols[-1].start()):
            draft = "A/HRC/RES/{0}/{1}".format(*heads[-1].groups())
        votes.append(Vote(
            draft=draft,
            favour=_states(m.group("favour")),
            against=_states(m.group("against")),
            abstaining=_states(m.group("abstaining"))))
    return votes


def fetch_session_votes(client, session, un_docs):
    """Votes from one HRC session report. un_docs is passed in to avoid a
    circular import and to keep the fetch/parse split testable."""
    symbol = EARLY_REPORTS.get(int(session)) or REPORT_SYMBOL.format(session=session)
    text = un_docs.document_text(client, symbol, layout=True)
    if not text and int(session) in GA_RECORDS:
        symbol = GA_RECORDS[int(session)]
        text = un_docs.document_text(client, symbol, layout=True)
        return of_session(parse_votes(text, inline_heads=True), session), symbol
    votes = parse_votes(text)
    if int(session) in SHARED_REPORTS:
        votes = of_session(votes, session)
    return votes, symbol
