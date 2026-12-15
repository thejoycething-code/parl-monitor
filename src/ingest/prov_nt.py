"""Northwest Territories Legislative Assembly: members and recorded votes.

Driven by tools/prov_collect.py --prov nt (10 November 2026). Scope:
docs/canada-provinces-scope.md (Northwest Territories). Christopher skipped
NWT and Nunavut on 2 October 2026 and asked on 10 November 2026 to "build
the current gaps", which named them.

A CONSENSUS LEGISLATURE. There are no parties: every member is elected as an
independent and Cabinet is chosen by the whole House. Party is stored empty,
never guessed; recorded votes are called by CONSTITUENCY, never by name.

THE SOURCE. /documents-proceedings/hansard lists every sitting day, newest
first, 50 a page (?page=N), each with its Hansard PDF linked as "Download the
PDF document for Friday, November 6, 2026" (2023 on: /sites/default/files/
hansard/<yyyy-mm>/<day>HN<yymmdd>.pdf; earlier: /sites/default/files/legacy/
hn<yymmdd>.pdf). File names are taken from the listing, never built. The
Votes and Proceedings are scans with no text layer, so the Hansard is the
record of a vote.

  * THE DAY'S MEMBERS. Page 2 of every Hansard prints the members of the
    Assembly that day, a name over its constituency: "Hon. Caitlin
    Cleveland / (Kam Lake)", "Mrs. Jane Weyallon / Armstrong / (Monfwi)".
    That list is the day's roster: the member_key is the slug of the name,
    the term the Assembly the cover names ("1st Session Day 109 20th
    Assembly"). The Speaker is printed above the line and does not vote.
  * DIVISIONS. "RECORDED VOTE", then the Clerk reading "The Member for
    Range Lake. The Member for Monfwi. ..." for those in favour, then the
    Speaker calling those opposed and those abstaining, each answered by
    the Clerk's list, and the result: "Results of the vote: 17 in favour,
    zero opposed, zero abstentions" (worded several ways). When the Speaker
    calls the opposed and the abstaining together and the Clerk reads ONE
    list, it belongs to the side the result gives members; with members on
    both sides and one list, the division is a gap. A constituency resolves
    against the same day's cover (spaces, dashes and case ignored: the
    Clerk's "Deh Cho" is the cover's "Dehcho"); the printed result is the
    tally check.
  * BILLS. src/ingest/prov_ter_bills.py (15 December 2026); a division names
    its bill from the Hansard ("BILL 59: ...", "Bill 66 has been read a
    second time").
"""

from __future__ import annotations

import datetime
import re
from urllib.parse import urljoin

from src import prov_classify as pc, prov_names as pn, prov_store as ps
from src.prov_fetch import Unreadable, pdf_text
from src.ingest import prov_nt_vp as nt_vp

PROV = "nt"
CURRENT_SESSION = "20-1"
DATE_DRIVEN = True
DEFAULT_WINDOW_DAYS = 60
BASE = "https://www.ntlegislativeassembly.ca"
LISTING = BASE + "/documents-proceedings/hansard"
MAX_LISTING_PAGES = 60

MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december")
ORDINAL = re.compile(r"(\d+)(?:st|nd|rd|th)")


def parse_session(code):
    leg, sess = str(code).split("-")
    return int(leg), int(sess)


def long_date(text):
    m = re.search(r"([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})", text or "")
    if not m or m.group(1).lower() not in MONTHS:
        return None
    return datetime.date(int(m.group(3)), MONTHS.index(m.group(1).lower()) + 1, int(m.group(2))).isoformat()


# -- the listing --------------------------------------------------------------

_DAY_LINK = re.compile(r'href="([^"]+\.pdf)"[^>]*aria-label="Download the PDF document for ([^"]+)"', re.I)


def list_days(html):
    """[{date, url}] from one listing page, in page order (newest first)."""
    out, seen = [], set()
    for href, label in _DAY_LINK.findall(html or ""):
        date = long_date(label)
        url = urljoin(BASE, href)
        if date and url not in seen:
            seen.add(url)
            out.append({"date": date, "url": url})
    return out


def listed_days(ctx, since, until):
    """Every listed day in [since, until], oldest first: pages are read
    until one ends before `since`."""
    found = []
    for page in range(MAX_LISTING_PAGES):
        url = LISTING + ("?page={0}".format(page) if page else "")
        html = ctx.text(url, "hansard-listing-{0}".format(page))
        if html is None:
            break
        rows = list_days(html)
        if not rows:
            if page == 0:
                ctx.gap("nt Hansard: no sitting day parsed from {0}".format(url))
            break
        found += [r for r in rows if since <= r["date"] <= until]
        if min(r["date"] for r in rows) < since:
            break
    return sorted(found, key=lambda r: (r["date"], r["url"]))


# -- one day's Hansard ------------------------------------------------------------

_SESSION = re.compile(r"(\d+)\s?(?:st|nd|rd|th)\s+Session\b.*?(\d+)\s?(?:st|nd|rd|th)\s+Assembly", re.I | re.S)
_TITLE = re.compile(r"^(Hon\.|Mr\.|Ms\.|Mrs\.|Miss|Dr\.)\s+(.*)$")
_FRONT_END = re.compile(r"^(?:_{5,}|Officers\b)")


# The Members' own records in the same listing: a Territorial Leadership
# Committee, a round table, the Mid-Term Review Committee of 5 October 2017.
# Before 2023 their covers name the Assembly and no session; stored as session
# 0, as the three of 2023 are.
_COMMITTEE_COVER = re.compile(r"\b(\d+)\s?(?:st|nd|rd|th)\s+Assembly\s+(?:TERRITORIAL\s+LEADERSHIP\s+COMMITTEE|"
                              r"ROUND\s+TABLE|MID-TERM\s+REVIEW\s+COMMITTEE)\b", re.I)


def session_of(text):
    front = (text or "")[:600]
    m = _SESSION.search(front)
    if m:
        return int(m.group(2)), int(m.group(1))
    m = _COMMITTEE_COVER.search(front)
    return (int(m.group(1)), 0) if m else (None, None)


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", pn.fold(name)).strip("-")


def riding_key(riding):
    """'Deh Cho', 'Dehcho', 'Tu Nedhe -Wiilideh', 'Yellowkni fe South' all
    folded to letters only."""
    return re.sub(r"[^a-z]", "", pn.fold(riding or ""))


_RUN_ENTRY = re.compile(r"\b(?:Hon\.|Mr\.|Ms\.|Mrs\.|Miss|Dr\.)\s+([A-Z][A-Za-z'’.\-]+(?:\s+[A-Z][A-Za-z'’.\-]+){0,3})"
                        r"\s*\(([A-Z][^()\n_]{1,60}?)\s*(?:\)|(?=\n|_))")   # "(Dehcho" unclosed, 28 Oct 2026


def _member(full, riding):
    full = re.sub(r"\s+", " ", full).strip()
    words = full.split()
    return {"key": slug(full), "name": full, "given": words[0],
            "surname": " ".join(words[1:]) or words[0], "riding": re.sub(r"\s+", " ", riding).strip()}


def _run_together_cover(text):
    """The members page as pypdf 6.14 reads some 2018-2020 PDFs: the whole
    page on a few lines, "Speaker Hon. Jackson Lafferty (Monfwi)  ____
    Hon. Glen Abernethy (Great Slave) Government House Leader ...  Mr. Tom
    Beaulieu (Tu Nedhe-Wiilideh)  ...  ____ Officers ...". The Speaker
    before the first rule, the Members between it and the Officers."""
    t = text or ""
    at = t.find("Members of the Legislative Assembly")
    if at < 0:
        return {"speaker": None, "members": []}
    end = t.find("Officers", at)
    page = t[at:end if end > 0 else at + 8000]
    rule = re.search(r"_{5,}", page)
    if not rule:
        return {"speaker": None, "members": []}
    sp = _RUN_ENTRY.search(page[:rule.start()])
    out = [_member(m.group(1), m.group(2)) for m in _RUN_ENTRY.finditer(page, rule.end())]
    return {"speaker": _member(sp.group(1), sp.group(2)) if sp else None, "members": out}


def parse_cover(text):
    """{'speaker': member or None, 'members': [member]} from the members page
    of a day's Hansard: member = {key, name, given, surname, riding}."""
    cover = _line_cover(text)
    return cover if cover["members"] else _run_together_cover(text)


def _line_cover(text):
    lines = [l.strip() for l in (text or "").splitlines()]
    try:
        start = next(i for i, l in enumerate(lines) if l.startswith("Members of the Legislative Assembly"))
    except StopIteration:
        return {"speaker": None, "members": []}
    out, speaker, rule_seen = [], None, False
    i = start + 1
    while i < len(lines):
        line = lines[i]
        if _FRONT_END.match(line):
            if rule_seen or line.startswith("Officers"):
                if line.startswith("Officers") or out:
                    break
            rule_seen = True
            i += 1
            continue
        m = _TITLE.match(line)
        if not m:
            i += 1
            continue
        name = [m.group(2).strip()]
        j = i + 1
        while j < len(lines) and lines[j] and not lines[j].startswith("(") and not _TITLE.match(lines[j]) \
                and len(name) < 3 and re.fullmatch(r"[A-Z][A-Za-z'’.\-]+(?:\s+[A-Z][A-Za-z'’.\-]+)*", lines[j]):
            name.append(lines[j])
            j += 1
        if j >= len(lines) or not lines[j].startswith("("):
            i += 1
            continue
        riding = lines[j].strip("() ")
        full = re.sub(r"\s+", " ", " ".join(name)).strip()
        words = full.split()
        member = {"key": slug(full), "name": full, "given": words[0],
                  "surname": " ".join(words[1:]) or words[0], "riding": riding}
        if not rule_seen and speaker is None:
            speaker = member
        else:
            out.append(member)
        i = j + 1
    return {"speaker": speaker, "members": out}


_WORDS = {"zero": 0, "nil": 0, "none": 0, "no": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
          "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
          "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
          "eighteen": 18, "nineteen": 19}


def count_value(word):
    w = (word or "").strip().lower()
    return int(w) if w.isdigit() else _WORDS.get(w)


_N = r"(\d{1,2}|[a-z]+)"
# pypdf splits a word: "abste ntions" (7 October 2015).
_ABS = r"(?:for\s+)?(?:a\s?b\s?s\s?t\s?e\s?n\s?t\s?i\s?o\s?n\s?s?|abstain\w*)"
# "The results of the recorded vote are: 15 in favour, zero opposed, and zero
# abstentions", and the Speaker's shorter "Thank you. 16 in favour. Zero
# opposed. Zero abstentions." (24 October 2024): the three counts in order.
_RESULT = re.compile(r"(?:results?\s+of\s+the\s+(?:recorded\s+)?vote\s*(?:are|is)?\s*[:,]?\s*)?\b" + _N +
                     r"\s+(?:in\s+favou?r|for|yeas?)\s*[,.;]?\s*" + _N +
                     r"\s+(?:o\s?p\s?p\s?o\s?s\s?e\s?d|against|nays?)\s*[,.;]?\s*(?:and\s+)?" + _N +
                     r"\s+" + _ABS, re.I)
# "Colleagues, all those in favour, nine. Zero opposed. Six abstentions."
# (30 October 2025): the count after "in favour".
_RESULT_AFTER = re.compile(r"\bin\s+favou?r\s*[,:]\s*" + _N + r"\s*[.,;]\s*" + _N +
                           r"\s+(?:opposed|against)\s*[.,;]?\s*(?:and\s+)?" + _N +
                           r"\s+" + _ABS, re.I)
# "Votes are six for, nine against." (27 February 2014, in committee, no
# abstentions called).
_RESULT_NOABS = re.compile(r"\bVotes?\s+(?:are|were)\s*:?\s*" + _N + r"\s+for\s*[,;]?\s*(?:and\s+)?" + _N +
                           r"\s+against\b(?:\s*[,;]?\s*(?:and\s+)?" + _N + r"\s+" + _ABS + r")?", re.I)
# "Those in favour, nine. Opposed, zero. Abstentions, seven." (6 March
# 2025): each count after its side.
_RESULT_NAMED = re.compile(r"\bin\s+favou?r\s*[,:]\s*" + _N + r"\s*[.,;]\s*(?:and\s+)?(?:opposed|against)\s*[,:]?\s*" +
                           _N + r"\s*[.,;]\s*(?:and\s+)?" + _ABS + r"\s*[,:]?\s*" + _N + r"\b", re.I)
# "Colleagues, the results are 11 in favour, three opposed. Motion has been
# moved. Bill 32 has had third reading. Oh, and zero abstentions." (3 June
# 2026): the abstentions a few sentences on, with no other count between.
_RESULT_LATE = re.compile(r"\bresults?\s+(?:are|is)\s*[:,]?\s*" + _N + r"\s+(?:in\s+favou?r|for)\s*[,.;]?\s*" + _N +
                          r"\s+(?:opposed|against)\b(?:(?!\bin\s+favou?r\b|RECORDED\s+VOTE)[^:]){0,200}?\b" + _N +
                          r"\s+" + _ABS, re.I)


_PAGE_BREAK = re.compile(r"\n[ \t]*=====PAGE[ \t]*\n(?:[ \t]*\n|[^\n]*NORTHWEST TERRITORIES HANSARD[^\n]*\n|"
                         r"[ \t]*(?:[ivx]{1,4}|\d{1,4})[ \t]*\n)*")


_SPLIT_WORDS = [(re.compile(r"\b" + r"[ \t]?".join(w) + r"\b"), w) for w in (
    "favour", "opposed", "abstention", "abstentions", "abstaining", "recorded", "results")]


def _unpaged(text):
    """The text without page breaks and running heads: a result or a list
    the page breaks in two ("16 in favour, / Page 3116 ... / zero opposed",
    30 October 2025) reads as one."""
    text = _PAGE_BREAK.sub("\n", text or "")
    # "16 in favour, no abstentions, no one opposing" (26 February 2019)
    text = re.sub(r"\bno\s+one\s+oppos(?:ing|ed)\b", "zero opposed", text)
    # A side's word the PDF split: "one in fav our, 14 opposed" (29 October
    # 2018), "10 in favo ur" (30 May 2018). Unread, the vote was lost, and the
    # next one took its names.
    for pattern, word in _SPLIT_WORDS:
        text = pattern.sub(word, text)
    text = re.sub(r"\bi n(?=\s+favour\b)", "in", text)      # 22 September 2017, 20 August 2019
    # "four in favour of the motion; 12 opposed to the motion; and no
    # abstentions" (3 November 2020)
    text = re.sub(r"\b(in\s+favou?r)\s+of\s+the\s+motion(?=\s*[;,])", r"\1", text)
    text = re.sub(r"\b(opposed)\s+to\s+the\s+motion(?=\s*[;,.])", r"\1", text)
    # A total split in two: "1 5 in favour" (16 October 2018).
    return re.sub(r"\b(\d) (\d)(?=\s+in\s+favou?r)", r"\1\2", text)


# "The results of the recorded vote are yes, 3. No, 11. Abstention, zero."
# and "... are 3 yes. No, 11. Zero abstentions." (29 October 2026): each
# count before or after its side, in any order.
_RESULT_HEAD = re.compile(r"\bresults?\s+of\s+the\s+(?:recorded\s+)?vote\s*(?:are|is|were)?\s*[:,]?\s*", re.I)
_SIDE_WORD = r"(yes|yeas?|no|nays?|(?:in\s+)?favou?r|opposed|" + _ABS + r")"   # "11 in favour. Opposed, zero" (5 March 2026)
_COUNT_PART = re.compile(r"\s*(?:and\s+)?(?:" + _N + r"\s+" + _SIDE_WORD + r"|" + _SIDE_WORD + r"\s*[,:]?\s*" + _N +
                         r")\s*[.,;]?", re.I)


class _Spoken:
    """A result read part by part, with a match's group/start/end."""

    def __init__(self, text, start, end, counts):
        self.string, self._start, self._end, self.counts, self.re = text, start, end, counts, None

    def start(self):
        return self._start

    def end(self):
        return self._end

    def group(self, i=0):
        return self.string[self._start:self._end] if i == 0 else self.counts[i - 1]


def _side_of(word):
    w = re.sub(r"\s", "", word.lower())
    return 0 if w.startswith(("y", "infav", "fav")) else 1 if w.startswith(("n", "opp")) else 2


def _spoken_results(text, pos):
    out = []
    for h in _RESULT_HEAD.finditer(text, pos):
        counts, at = [None, None, None], h.end()
        for _ in range(3):
            m = _COUNT_PART.match(text, at)
            if not m:
                break
            n, side = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
            if count_value(n) is None or counts[_side_of(side)] is not None:
                break
            counts[_side_of(side)] = n
            at = m.end()
        if counts[0] is not None and counts[1] is not None and counts[2] is None:
            counts[2] = "0"        # "11 in favour. 5 opposed." none abstaining (31 October 2024)
        if None not in counts:
            out.append(_Spoken(text, h.start(), at, counts))
    return out


# The Speaker's result with no "results of the vote" before it: "18 for
# those in favour, zero opposed, zero abstentions." (28 February 2024).
_RESULT_BARE = re.compile(r"(?m)(?:^|(?<=[.?!])\s)\s*" + _N + r"\s+for\s+those\s+in\s+favou?r\s*,\s*" + _N +
                          r"\s+opposed\s*,\s*" + _N + r"\s+" + _ABS + r"\b")


def _bare_results(text, pos):
    out = []
    for m in _RESULT_BARE.finditer(text, pos):
        counts = [m.group(1), m.group(2), m.group(3)]
        if all(count_value(c) is not None for c in counts):
            out.append(_Spoken(text, m.start(), m.end(), counts))
    return out


# Any other wording, read under a RECORDED VOTE heading only (13 December
# 2026: 66 votes of 2010 to 2026 had been called and not read): "All those in
# favour, 11; all those opposed, zero; abstentions, six.", "Results: yes,
# seven; no, two", "Eighteen yes, zero no", "seven for, seven opposed; a tie",
# "there is 6 in favour, 10 voted no, and zero for abstention". Each count is
# paired with the side beside it, from the last call to stand up to the
# outcome.
_OUTCOME = re.compile(r"---\s*(?:carried|defeated)|\b(?:carried|defeated|passed)\b|\ba\s+tie\b|\bthe\s+chairman\s+has\s+to\s+vote", re.I)
_STAND = re.compile(r"\bp\s?l\s?e\s?a\s?s\s?e,?\s+(?:stand|rise)\b|\?|\ball\s+(?:of\s+)?those\s+(?:opposed|abstain\w*)\s*\.", re.I)
_SPOKEN_SIDE = re.compile(
    r"(?P<nay>\b(?:for|voted)\s+no\b|\bo\s?p\s?p\s?o\s?s\s?e\s?d\b|\bagainst\b|\bnays?\b|\bnos\b)"
    r"|(?P<abs>\b" + _ABS + r")"
    r"|(?P<yea>\bin\s+(?:favou?r|support)\b|\bsupporting\b|\byes(?:es)?\b|\byeas?\b|\bfor(?=\s*[,:;]|\s*$))"
    r"|(?P<no>\bno\b)"
    r"|(?P<n>\b\d{1,2}\b|\b(?:" + "|".join(r"\s?".join(w) for w in _WORDS if w != "no") + r")\b)", re.I)
# "For the record, Member for Deh Cho is also in support of the motion."
# (2 November 2016): the Speaker adding a member the Clerk's list left out.
_ALSO = re.compile(r"\bFor\s+the\s+record,\s+(?:the\s+)?(Member\s+for\s+[A-Z][^.,]{1,40}?)\s+is\s+also\s+in\s+"
                   r"(?:support|favou?r)\b[^.]*\.")
_SEVEN_TO_EIGHT = re.compile(r"\b(?:carried|defeated)\s+" + _N + r"\s+to\s+" + _N + r"\b", re.I)   # 24 February 2014


def _paired_counts(words):
    """[yeas, nays, abstentions] as printed words, or None. A side with no
    count stays None (the caller settles it); a side counted twice, or a
    count with no side beside it, reads as nothing."""
    words = re.split(r"\bsorry\b", words, flags=re.I)[-1]          # "two no -- sorry, there are 2 in favour"
    words = re.sub(r"\bNo\s*--\s*(?=zero\b)", "", words, flags=re.I)   # "No -- zero opposed" (2 December 2021)
    words = re.sub(r"\bBill\s+\d+", "", words)                         # "Bill 15 has passed" (31 October 2024)
    words = re.sub(r"\bNo\s+problem\b", "", words)                     # 17 February 2012
    words = _ALSO.sub("", words)
    tokens = []
    for m in _SPOKEN_SIDE.finditer(words):
        kind = m.lastgroup
        tokens.append((kind, re.sub(r"\s", "", m.group(0))))
    # "no" is a side ("no, two") unless a side follows it ("no abstentions").
    tokens = [("n" if k == "no" and i + 1 < len(tokens) and tokens[i + 1][0] in ("nay", "abs") else
               "nay" if k == "no" else k, w) for i, (k, w) in enumerate(tokens)]
    counts, i = [None, None, None], 0
    while i < len(tokens):
        pair = tokens[i:i + 2]
        if len(pair) < 2 or sum(k == "n" for k, _ in pair) != 1:
            return None
        side = next(k for k, _ in pair if k != "n")
        at = ("yea", "nay", "abs").index(side)
        if side == "abs" and [k for k, _ in tokens if k != "n"] == ["yea", "abs", "abs"] and i == 2:
            at = 1          # "in favour, 11; all those abstaining, zero; abstentions, seven" (5 November 2012)
        if counts[at] is not None:
            return None
        counts[at] = next(w for k, w in pair if k == "n")
        i += 2
    return counts


def _headed_results(text, pos, found):
    """The results in any other wording, one for each RECORDED VOTE heading
    that none of `found` follows."""
    out = []
    heads = [m.start() for m in _HEAD.finditer(text, pos)]
    for i, h in enumerate(heads):
        limit = min(h + 9000, len(text))
        end = next((m for m in _OUTCOME.finditer(text, h, limit) if _CLERK.search(text, h, m.start())), None)
        if not end or any(h < r.start() < end.end() for r in found + out):
            continue
        if any(end.start() > x > h for x in heads[i + 1:i + 2]) and not _CLERK.search(text, h, heads[i + 1]):
            continue
        list_ends = [m.end() for m in _CLERK.finditer(text, h, end.start())][-1]
        chair = list(re.finditer(r"(?:SPEAKER|CHAIRMAN|CHAIRPERSON)\s*(?:\([^)]*\))?\s*:", text[list_ends:end.start()]))
        start = list_ends + chair[0].end() if chair else list_ends
        calls = list(_STAND.finditer(text, start, end.start()))
        start = calls[-1].end() if calls else start
        to = _SEVEN_TO_EIGHT.match(text, end.start())
        if to:
            counts, stop = [to.group(1), to.group(2), "0"], to.end()
        else:
            counts, stop = _paired_counts(text[start:end.start()]), end.start()
            if not counts or counts[0] is None:
                continue
            # "11 against, six in favour. The motion is defeated. Zero
            # abstaining, for the record." (27 May 2019)
            late = re.match(r"[^\n]{0,40}?\b" + _N + r"\s+" + _ABS, text[end.end():end.end() + 80], re.I)
            if counts[2] is None and late and count_value(late.group(1)) is not None:
                counts[2] = late.group(1)
            # A side the Speaker does not mention had nobody: the names read
            # must still agree (resolve_division).
            counts = [c or "0" for c in counts]
        if all(count_value(c) is not None for c in counts):
            out.append(_Spoken(text, start, stop, counts))
    return out


def _results(text, pos=0):
    """The spoken results from pos on, in order, in any form."""
    found = sorted(list(_RESULT.finditer(text, pos)) + list(_RESULT_AFTER.finditer(text, pos)) +
                   list(_RESULT_LATE.finditer(text, pos)) + list(_RESULT_NAMED.finditer(text, pos)) +
                   list(_RESULT_NOABS.finditer(text, pos)) + _spoken_results(text, pos) +
                   _bare_results(text, pos),
                   key=lambda m: m.start())
    out = []
    for m in found:
        if not out or m.start() >= out[-1].end():
            out.append(m)
    # A count the patterns above cannot read ("th ree in favour") gives way
    # to the same words read by _headed_results, and stays where it reads none.
    read = [m for m in out if count_value(m.group(1)) is not None and count_value(m.group(2)) is not None]
    headed = _headed_results(text, pos, read)
    return sorted(headed + [m for m in out if m in read or not any(h.start() <= m.end() and m.start() <= h.end()
                                                                  for h in headed)], key=lambda m: m.start())


_HEAD = re.compile(r"RECORDED\s+VOTE(?!\s*\.{4})")   # never the table of contents' line
_CLERK = re.compile(r"(?:DEPUTY\s+|LAW\s+|COMMITTEE\s+|PRINCIPAL\s+)?C\s?L\s?E\s?R\s?K(?:\s+TRAINEE)?(?:\s+(?i:o\s?f\s+t\s?he)\s+(?:(?i:h\s?o\s?u\s?s\s?e)|COMMITTEE)|\s+OF\s+(?:COMMITTEES|OPERATIONS)|,\s+[A-Z][A-Z\s]{3,60}?)?(?:\s+TRAINEE)?\s*(?:\([^)]*\))?\s*:"
                    r"|H\s?O\s?N\s?O\s?U\s?R\s?A\s?R\s?Y\s+T\s?A\s?B\s?L\s?E\s+O\s?F\s?F\s?I\s?C\s?E\s?R\s*(?:\([^)]*\))?\s*:"   # Mr. Whitford, 2012
                    r"|\b(?:Deputy\s+)?Clerk\s+of\s+the\s+(?:House|Committee)\s*\([^)]*\)\s*:")   # 3 March 2016
# "The Member for Sahtu." each in its own sentence (2023 on), or "the Member
# for Sahtu, the Member for ..." one list (2019, 2022); pypdf may split a word
# ("Member f or", "Member fo r"). "the Member of Inuvik Twin Lakes" (27 May 2019).
_MEMBER = re.compile(r"(?:[Tt]he\s+)?[Mm]\s?e\s?m\s?b\s?e\s?r\s+(?:(?:f\s?o\s?r|f\s?rom|of)\s+)?(?:the\s+)?([A-Z][^.,]{1,40}?)"
                     r"\s*(?:[.,;]|--|(?=\s(?:has|is|indicat\w*|confirm\w*)\b)|(?=\s+(?:and\s+)?the\s+[Mm]ember\s+f)|\s*$)")   # or the list's end, no full stop (30 May 2018); "Nahendeh and the Member for Sahtu" (30 October 2018)
_LABEL = re.compile(r"(?:\b(?:MR|MS|MRS|HON)\.\s+[A-Z][A-Za-z'’.\-]*(?:\s+[A-Z][A-Za-z'’.\-]*){0,3}|"
                    r"\b(?:DEPUTY\s+)?(?:SPEAKER|CHAIRPERSON|CHAIRMAN)\s*(?:\([^)]*\))?|\bSOME\s+HON\.\s+MEMBERS)\s*:")   # "DEPUTY SPEAKER:" (4 November 2020)
_HEADING = re.compile(r"(?m)^\s*((?:COMMITTEE\s+)?MOTION\S*\s+\d+-\d+\(\d\)|BILL\s+\d+)\s*:")
_RUBRIC_STAGE = re.compile(r"(SECOND|THIRD)\s+READING\s+OF\s+BILLS")
_TAIL_STAGE = re.compile(r"Bill\s+(\d+)\s+has\s+(?:been\s+read\s+a|had|received\s+its)\s+(second|third)\s+"
                         r"(?:time|reading)", re.I)


# Before about 2015 the Clerk read surnames: "Mr. Ramsay, Mrs. Groenewegen,
# ... Mr. McLeod, Deh Cho; Mr. McLeod, Inuvik Twin Lakes" (24 March 2010),
# the constituency only where a surname is shared. Stored as "Mr. McLeod
# (Deh Cho)" and resolved by surname against the day's cover.
# The riding after a comma ("Mr. McLeod, Deh Cho") or a dash ("Mr. McLeod
# – Yellowknife South", 22 February 2016); "O‟Reilly" in the 2016 PDFs.
_SURNAME = re.compile(r"\b(Mr|Mrs|Ms|Miss|Dr|Hon)\.\s+((?:Mc|Mac)?[A-Z][A-Za-z'’‟\-]+(?:\s+[A-Z][A-Za-z'’‟\-]+)?)"
                      r"(?:\s*(?:,|\s[–—-]|\s+of\b)\s*(?!(?:Mr|Mrs|Ms|Miss|Dr|Hon)\.)([A-Z][A-Za-z'’‟\- ]{2,40}?))?"
                      r"\s*(?=[;,.]|\s+and\s+(?:Mr|Mrs|Ms|Miss|Dr|Hon)\.|$)")


def _by_surname(body):
    # pypdf splits a word ("Ms. Coch rane,"): join a lower-case tail.
    body = re.sub(r"(?<=[A-Za-z])\s(?=[a-z]+(?:\s*[,;.]|\s+[–—-]\s))", "", body)
    # ... and a split title or Mc ("M s . Bisaro", "Mr. M cLeod", 2011-2012).
    body = re.sub(r"\bM\s?(r\s?s|r|s)\s?\.", lambda m: "M" + m.group(1).replace(" ", "") + ".", body)
    body = re.sub(r"\bM\s(?=c[A-Z])", "M", body)
    body = re.sub(r"\b(Mr|Mrs|Ms)\s+(?=[A-Z])", r"\1. ", body)   # "Mr Ramsay, Mr. Beaulieu" (4 November 2010)
    body = re.sub(r"(?<=\bO)\s+(?=['’])", "", body)          # "Mr. O 'Reilly" (31 May 2017)
    return ["{0}. {1}{2}".format(h, n, " ({0})".format(_flat(r)) if r else "") for h, n, r in _SURNAME.findall(body)]


def _flat(text):
    return re.sub(r"\s+", " ", text or "").strip()


def _side(call):
    """The side(s) a Speaker's call asks to stand: a set of positions."""
    c = call.lower()
    out = set()
    if "favour" in c or "favor" in c or "flavour" in c:    # "All those in flavour" (9 March 2018)
        out.add("Yea")
    if "opposed" in c or "against" in c:
        out.add("Nay")
    if "abstain" in c or "abstention" in c:          # "Abstentions to the motion?" (12 June 2024)
        out.add("Abstain")
    return out


# Where the sitting starts: "YELLOWKNIFE, NORTHWEST TERRITORIES", or the
# town of a sitting held outside the capital ("INUVIK, ...", 28 August 2023).
_BODY_START = re.compile(r"\b[A-Z][A-Z .'’\-]{2,30},\s+NORTHWEST TERRITORIES\b")


def _body_start(text, missing=0):
    m = _BODY_START.search(text or "")
    return m.start() if m else missing


def recorded_votes_called(text):
    """How many RECORDED VOTE headings the body prints: more than parse_votes
    reads makes the sitting a gap, never a day read in full."""
    text = _unpaged(text)
    start = _body_start(text)
    heads = [m.start() for m in _HEAD.finditer(text, start)]
    results = [m.start() for m in _results(text, start)]
    # ... or an outcome printed: three votes in a row whose results were not
    # read counted as one (24 February 2014).
    results += [m.start() for m in re.compile(r"---\s*(?:Carried|Defeated)").finditer(text, start)]
    # The heading is printed again over the second side's list: a heading
    # starts a new vote only when a result was read since the one before.
    return sum(1 for i, h in enumerate(heads)
               if i == 0 or any(heads[i - 1] < r < h for r in results))


_REPLY_YEA = re.compile(r"\b(?:in\s+favou?r|yes|yea|(?:I'm|I’m|is)\s+for)\b|^\W*(?:for|favou?r|agreed)\b(?!\s+(?:the|a|this)\b)", re.I)   # "For." (28 March 2022)
_REPLY_NAY = re.compile(r"\b(?:opposed|against|no|nay)\b", re.I)
_REPLY_ABS = re.compile(r"\babstain\w*", re.I)
_CALLED = re.compile(r"(?:[Mm]ember\s+|^\s*)(?:[Ff]\s?or|f\s?rom)\s+(?:the\s+)?([A-Z][A-Za-z'’\- ]{1,40}?)"
                     r"(?=\s*(?:[.,;]|--|\s(?:has|is|indicat\w*|confirm\w*)\b|$))([^.]{0,80})")


def _reply_side(text):
    t = text or ""
    sides = [s for s, rx in (("Abstain", _REPLY_ABS), ("Nay", _REPLY_NAY), ("Yea", _REPLY_YEA)) if rx.search(t)]
    return sides[0] if len(sides) == 1 else None


# pypdf splits the words a roll call turns on: "The Honourable M ember for
# Range Lake", "he is opp osed" (28 and 31 March 2022).
_SPLIT_WORDS = [(re.compile(r"\b" + r"\s?".join(w) + r"\b"), w) for w in
                ("Member", "favour", "opposed", "Opposed", "against", "Against", "indicated")]


# "The Member for Hay River South -- sorry, the Member for Hay River North."
_CORRECTED = re.compile(r"[Tt]he\s+Member\s+for\s+[A-Z][^.,:]{1,40}?\s*--\s*sorry,\s*(?=the\s+Member\s+for)")


def _rejoined(text):
    for rx, word in _SPLIT_WORDS:
        text = rx.sub(word, text)
    return text


def _roll_call(window):
    """{side: [constituency]} when the Clerk called each member in turn and
    each answered ("The Member for Frame Lake." / "MR. O'REILLY: Thank you.
    In favour."), as in the virtual sittings of 2020 to 2023 and some since;
    the Clerk may give the answer himself ("The Member for Nunakput has
    indicated he is in favour"). None when the window is not such a roll
    call (fewer than three members answering for themselves)."""
    window = _CORRECTED.sub("", _rejoined(window))
    marks = sorted([(m.start(), m.end(), "clerk") for m in _CLERK.finditer(window)] +
                   [(m.start(), m.end(), "member") for m in _LABEL.finditer(window)
                    if not re.match(r"(?:(?:MR|MS|MRS)\.\s+|DEPUTY\s+)?(?:SPEAKER|CHAIRPERSON)|SOME\s+HON",
                                    m.group(0))])
    got, pending, answers = [], None, 0              # got: [(riding, side, who answered)]
    for i, (a, b, kind) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(window)
        body = _flat(window[b:end])
        calls = list(_CALLED.finditer(body))
        if kind == "member":
            # The Clerk's next call printed in the member's own words ("In
            # favour The Member for Tu Nedhe-Wiilideh.", 31 March 2022).
            said = body[:calls[0].start()] if calls else body
            side = _reply_side(said) if pending and len(said) < 120 else None
            if side:
                got.append((pending, side, _flat(window[a:b]).rstrip(" :")))
                answers += 1
                pending = None
            if calls and calls[-1].end() >= len(body) - 2:
                pending = _flat(calls[-1].group(1))
            continue
        if not calls:
            bare = re.match(r"([A-Z][A-Za-z'’\-]*(?:\s[A-Z][A-Za-z'’\-]*){0,3})\.$", body)
            if bare:                                  # "Yellowknife North." (31 March 2022)
                pending = bare.group(1)
                continue
        if pending:
            # The answer not caught, the Clerk's confirmation of it read
            # ("The Member has indicated she votes in favour").
            side = _reply_side(body[:calls[0].start()] if calls else body)
            if side:
                got.append((pending, side, None))
                answers += 1
            elif not calls:
                continue
        pending = None
        for j, c in enumerate(calls):
            # "The Member for Kam Lake. She wishes to vote in favour of the
            # bill" (28 March 2022): to the next member called.
            stop = calls[j + 1].start() if j + 1 < len(calls) else len(body)
            riding = _flat(c.group(1))
            side = _reply_side(c.group(2)) or _reply_side(body[c.end(1):stop])
            if not side:
                pending = riding
            elif not (got and got[-1][:2] == (riding, side)):   # not the answer just read, confirmed
                got.append((riding, side, None))
    lists = {"Yea": [], "Nay": [], "Abstain": []}
    for riding, side, who in got:
        # One constituency called twice and two members answering ("The
        # Member for Yellowknife South. HON. JULIE GREEN: In favour.", 3 June
        # 2022): the members who answered, not the constituency.
        others = {w for r, _s, w in got if r == riding and w}
        lists[side].append("Hon. " + who.split()[-1].title() if who and len(others) > 1 else riding)
    return lists if answers >= 3 else None


_FAVOUR_CALL = re.compile(r"\ball\s+those\s+in\s+favou?r", re.I)


def parse_votes(text):
    """[division] from one day's Hansard text: {seq, yeas, nays, abstentions,
    yea_labels, nay_labels, abs_labels, question, result, stage, bill_number,
    vote_on, problem}. Labels are constituencies as the Clerk reads them."""
    text = _unpaged(text)
    out = []
    # The body starts at the day's dateline; the front matter's table of
    # contents lists every "RECORDED VOTE" too.
    body_start = _body_start(text, -1)
    pos = max(body_start, 0)
    for res in _results(text, pos):
        heads_here = list(_HEAD.finditer(text, pos, res.start()))
        if not heads_here:
            pos = res.end()
            continue
        # A vote whose result was never spoken ("Sorry, abstaining. ... The
        # motion is carried.", 31 May 2018) leaves its heading before the
        # next vote's: the result belongs to the last heading.
        head = heads_here[-1]
        # The call before the first list (it stands before RECORDED VOTE).
        start = max(text.rfind("SPEAKER", pos, head.start()), text.rfind("CHAIRPERSON", pos, head.start()),
                    head.start() - 400, pos)
        # The heading printed after the first list (29 October 2026): start
        # at the call to those in favour when the Clerk read a list since.
        favs = list(_FAVOUR_CALL.finditer(text, max(pos, head.start() - 2000), head.start()))
        if favs and _CLERK.search(text, favs[-1].end(), head.start()):
            f = favs[-1].start()
            start = min(start, max(text.rfind("SPEAKER", pos, f), text.rfind("CHAIRPERSON", pos, f), f - 200, pos))
        window = text[start:res.start()]
        # The Speaker printed as reading the list (4 October 2023).
        window = re.sub(r"(RECORDED\s+VOTE\s+)(?:MR\.\s+)?SPEAKER\s*:(?=\s*The\s+Member\s+f)"
                        r"(?!\s*The\s+Member\s+f\w+\s+[^.:]{1,40}?\s(?:has|is|requests?|asks?|asked)\b)",
                        r"\1CLERK OF THE HOUSE (as printed, Speaker):", window)
        # ... or a later list (31 October 2024): two "The Member for" in a row.
        window = re.sub(r"\b(?:MR\.\s+)?SPEAKER\s*:(?=\s*The\s+Member\s+f\w*\s+[A-Z][^.:]{1,40}\.\s*The\s+Member\s+f)",
                        "CLERK OF THE HOUSE (as printed, Speaker):", window)
        lists, problem = {"Yea": [], "Nay": [], "Abstain": []}, None
        also = [_flat(x) for m in _ALSO.finditer(text, head.start(), res.end()) for x in _MEMBER.findall(m.group(1))]
        cursor = 0
        pending = []
        while True:
            clerk = _CLERK.search(window, cursor)
            if not clerk:
                break
            call = window[cursor:clerk.start()]
            # Only the chair's own words since the last speaker: a Minister
            # who said "we will be abstaining" just before is no call
            # (9 March 2018).
            spoke = list(_LABEL.finditer(call))
            if spoke:
                call = call[spoke[-1].start():]
            # The first call names no side at times ("All those, please
            # stand.", 5 March 2026): the first list is always those in favour.
            # Those in favour are never called with another side: the last call
            # ("All those in favour? All those opposed? ... All those in
            # favour, please rise.", 30 March 2023).
            if len(_side(call)) > 1 and "Yea" in _side(call):
                call = [c for c in re.split(r"(?<=[.?!])\s+", call) if _side(c)][-1]
            sides = _side(call) or (pending[-1] if pending else {"Yea"})
            nxt = _LABEL.search(window, clerk.end())
            body = window[clerk.end():nxt.start() if nxt else len(window)]
            names = [_flat(m) for m in _MEMBER.findall(_flat(body))] or _by_surname(_flat(body))
            cursor = clerk.end() + len(body)
            pending.append(sides)
            if not names:
                continue
            lists.setdefault("_order", []).append((sides, names))
        printed = {"Yea": count_value(res.group(1)), "Nay": count_value(res.group(2)),
                   "Abstain": count_value(res.group(3)) if res.group(3) is not None
                   else 0 if res.re is _RESULT_NOABS else None}
        called = _roll_call(window)
        if called:
            lists = called                    # a member-by-member roll call: each answer is the side
        for sides, names in lists.pop("_order", []):
            if len(sides) == 1:
                lists[next(iter(sides))] += names
                continue
            live = [s for s in ("Nay", "Abstain") if s in sides and printed.get(s)]
            if len(live) == 1:
                lists[live[0]] += names
            elif not live:
                problem = "a list read for a call the result gives no members"
            else:
                problem = "one list read for those opposed and abstaining, and the result gives members both"
        lists["Yea"] += [n for n in also if n not in lists["Yea"]]
        for side in ("Yea", "Nay", "Abstain"):
            names = lists.get(side) or []
            # A name printed twice in one list ("Mr. O'Reilly" first and
            # last, 9 March 2017): once, when that leaves the printed count.
            if printed.get(side) is not None and len(names) > printed[side] == len(set(names)):
                lists[side] = list(dict.fromkeys(names))
        if None in printed.values():
            problem = problem or "the result {0!r} could not be read".format(_flat(res.group(0)))
        # Back to the previous division (a debate can run 20 pages), never
        # into the front matter's table of contents.
        before = text[max(pos, head.start() - 60000):head.start()]
        heads = list(_HEADING.finditer(before))
        heading = motion = None
        if heads:
            h = heads[-1]
            heading = _flat(before[h.start():h.start() + 260].split("\n\n")[0])
            heading = re.split(r"\s(?:MR|MS|MRS|HON)\.\s", heading)[0]
            cut = re.search(r",?\s*(?:CARRIED|DEFEATED|DEEMED READ)\b", heading)
            heading = (heading[:cut.start()] if cut else heading).strip(" ,")
            motion = _flat(before[h.start():h.start() + 3000])
        tail = text[res.end():res.end() + 400]
        bill = stage = None
        t = _TAIL_STAGE.search(tail)
        if t:
            bill, stage = t.group(1), t.group(2).title() + " Reading"
        elif heading and heading.upper().startswith("BILL"):
            bill = re.match(r"BILL\s+(\d+)", heading, re.I).group(1)
            rub = list(_RUBRIC_STAGE.finditer(before))
            stage = rub[-1].group(1).title() + " Reading" if rub else None
        result = re.search(r"\b(carried|defeated|lost|negatived)\b", tail[:200], re.I)
        out.append({
            "seq": len(out) + 1,
            "yeas": printed["Yea"], "nays": printed["Nay"], "abstentions": printed["Abstain"],
            "yea_labels": lists["Yea"], "nay_labels": lists["Nay"], "abs_labels": lists["Abstain"],
            "question": heading, "motion_text": motion, "result": result.group(1).lower() if result else None,
            "stage": stage, "bill_number": bill,
            "vote_on": "amendment" if re.search(r"\bamendment\b", before[-1500:], re.I) else "motion",
            "problem": problem})
        pos = res.end()
    return out


def _edits(a, b):
    """Levenshtein distance."""
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def _one_letter(a, b):
    """True when a and b differ by one substituted, added or dropped letter."""
    if a == b or abs(len(a) - len(b)) > 1 or min(len(a), len(b)) < 5:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long_ = sorted((a, b), key=len)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


class CoverResolver:
    """Constituency -> member on ONE day, from that day's cover."""

    def __init__(self, cover, assembly=None, date=None):
        self.by_riding, self.by_surname = {}, {}
        # The Assembly's members on its other covers ([(key, riding, start,
        # end)], assembly_terms()): a cover that leaves a member out (12
        # December 2019 prints neither Simpson, yet the Clerk calls "the
        # Member for Hay River North") is completed from them, for a
        # constituency the day's cover does not print at all.
        self.assembly, self.date = assembly or [], date
        for m in cover["members"]:
            self.by_riding.setdefault(riding_key(m["riding"]), []).append(m["key"])
            # the last word: the cover prints "Robert C. McLeod"
            last = (m.get("name") or "").split()[-1:] or [""]
            self.by_surname.setdefault(riding_key(last[0]), []).append((m["key"], riding_key(m["riding"])))

    def resolve(self, label):
        sur = re.match(r"^(?:Mr|Mrs|Ms|Miss|Dr|Hon)\.\s+(.+?)(?:\s+\((.+)\))?$", label or "")
        if sur:
            # A surname the Clerk read (before about 2015), with the
            # constituency where two members share it.
            hits = self.by_surname.get(riding_key(sur.group(1)), [])
            if not hits:                              # "Mr. Ramsey" for Ramsay (7 March 2014)
                near = [h for n, h in self.by_surname.items() if _one_letter(n, riding_key(sur.group(1)))]
                hits = near[0] if len(near) == 1 else []
            if sur.group(2):
                hits = [h for h in hits if h[1] == riding_key(sur.group(2))]
            if len(hits) == 1:
                return hits[0][0], "surname (the day's cover)"
            return None, ("ambiguous: {0}".format(", ".join(h[0] for h in hits)) if hits
                          else "unknown: no member {0!r} on the day's cover".format(label))
        want = riding_key(label)
        keys = self.by_riding.get(want, [])
        if len(keys) == 1:
            return keys[0], "constituency (the day's cover)"
        if not keys:
            # A cover misprint ("Nahendah", 2 November 2022): the one
            # constituency on the cover one letter away, never a guess
            # between two.
            near = [k for r, k in self.by_riding.items() if len(k) == 1 and _one_letter(r, want)]
            if len(near) == 1:
                return near[0][0], "constituency (the day's cover, one letter misprinted)"
            # A misheard constituency ("Nunavut" for Nunakput, 3 June 2026):
            # the ONE constituency on the cover with the same first four
            # letters, two edits away at most. "Hay River sore" matches both
            # Hay Rivers and stays unresolved.
            near = [k for r, k in self.by_riding.items()
                    if len(k) == 1 and len(want) >= 6 and r[:4] == want[:4]
                    and _edits(r, want) <= (3 if len(want) >= 12 else 2)]   # "Tu Nedhe-Weledeh" (3 November 2026)
            if len(near) == 1:
                return near[0][0], "constituency (the day's cover, misheard by the transcript)"
            # A word dropped ("Inuvik Lakes" for Inuvik Twin Lakes, 9 March
            # 2018): the ONE constituency whose name holds every word given.
            words = [riding_key(w) for w in label.split() if riding_key(w)]
            gap = re.compile("[a-z]*" + "[a-z]*".join(map(re.escape, words)))   # or the first ("Boot Lake", 16 March 2020)
            near = [k for r, k in self.by_riding.items()
                    if len(k) == 1 and r != want and (
                        gap.fullmatch(r) if len(words) >= 2
                        # ... or the last: "the Member for Great" (30 October 2018)
                        else len(want) >= 5 and r.startswith(want))]
            if len(near) == 1:
                return near[0][0], "constituency (the day's cover, a word dropped)"
        if not keys:
            held = {k for k, r, a, b in self.assembly if riding_key(r) == want}
            if len(held) > 1 and self.date:
                held = {k for k, r, a, b in self.assembly if riding_key(r) == want
                        and (a is None or a <= self.date) and (b is None or b >= self.date)}
            if len(held) == 1:
                return held.pop(), "constituency (the Assembly's other covers; not on this day's)"
        return None, "unknown: no member for {0!r} on the day's cover".format(label) if not keys \
            else "ambiguous: {0}".format(", ".join(keys))


def assembly_terms(conn, legislature):
    """[(member_key, riding, start, end)] of the stored cover terms of one
    Assembly (CoverResolver's fallback)."""
    return conn.execute(
        "SELECT member_key, riding, start, end FROM prov_member_terms WHERE prov=? AND legislature=? "
        "AND source='hansard-cover' AND riding IS NOT NULL", (PROV, legislature)).fetchall()


def resolve_division(raw, cover_resolver):
    votes = []
    for position, labels in (("Yea", raw["yea_labels"]), ("Nay", raw["nay_labels"]),
                             ("Abstain", raw["abs_labels"])):
        for k, label in enumerate(labels, 1):
            key, how = cover_resolver.resolve(label)
            votes.append({"position": position, "ordinal": k, "raw_label": label, "member_key": key,
                          "how": how, "party_at_vote": None})
    ok, note = ps.tally({"Yea": raw["yeas"], "Nay": raw["nays"], "Abstain": raw["abstentions"]}, votes)
    if raw.get("problem"):
        ok, note = False, "; ".join(x for x in (raw["problem"], note) if x)
    return votes, ok, note


def second_record(ctx, day, divisions, index, resolver, hansard_note):
    """(votes, True, note) from the day's Votes and Proceedings when the
    Hansard's own lists failed the tally check and the second record's pass
    it in full (src/ingest/prov_nt_vp.py); else None."""
    vp, url = nt_vp.day_votes(ctx, day["date"], long_date)
    if not vp:
        return None
    v = nt_vp.match(divisions, vp, index)
    if not v:
        return None
    raw = dict(divisions[index], yea_labels=v["yea_labels"], nay_labels=v["nay_labels"],
               abs_labels=v["abs_labels"], problem=None)
    votes, ok, _note = resolve_division(raw, resolver)
    if not ok:
        return None
    return votes, True, "names from the Votes and Proceedings ({0}, read by OCR); the Hansard's own: {1}".format(
        url, hansard_note)


def store_cover(ctx, cover, legislature, current, date):
    """The day's members as that Assembly's terms (source 'hansard-cover'),
    each under the key already holding the seat and dated to the covers it
    was seen on (prov_store.store_cover_members); on the newest day read of
    the current Assembly, they are the sitting members."""
    people = ([cover["speaker"]] if cover["speaker"] else []) + cover["members"]
    return ps.store_cover_members(ctx.conn, PROV, people, legislature, date, current)


def house_rose(text):
    """True when the PDF reaches the end of the day: "The House adjourned at
    ..." in the Hansard, and in the record of a Territorial Leadership
    Committee or a caucus round table (tlc231130, rt231127, which have no
    House to adjourn) the closing heading "---ADJOURNMENT" in the last pages."""
    text = text or ""
    if re.search(r"The House (?:adjourned|prorogued) at\b", text):
        return True
    return bool(re.search(r"-{2,}\s*ADJOURN(?:MENT|ED)\b", text[-6000:]))


def load_empty_files(path=None):
    """`empty_files:` (nt) -- a Hansard the site lists but serves with nothing
    in it (0 bytes), with a full copy of the same file kept elsewhere and read
    to confirm its date. The copy is used only while the site's is empty."""
    return {str(a["date"]): a for a in pn._reviewed(
        PROV, "empty_files", ("date", "listed", "document", "verified_against", "why"), path)}


def fetch_day(ctx, day):
    """(text, cover, legislature, session) or raises Unreadable; None if not fetched."""
    raw = ctx.bytes(day["url"], "hansard-nt-{0}".format(day["date"]), archive=True)
    copy = load_empty_files().get(str(day["date"])) if raw == b"" else None
    if copy and copy["listed"] == day["url"]:
        ctx.log("  nt {0}: the site serves an empty file; reading the copy at {1} (reviewed, "
                "config/prov_record.yaml)".format(day["date"], copy["document"]))
        raw = ctx.bytes(copy["document"], "hansard-nt-{0}-copy".format(day["date"]), archive=True)
    if raw is None:
        return None
    text = pdf_text(raw)
    if copy and long_date(text) != str(day["date"]):
        raise Unreadable("the copy {0} is another day's Hansard".format(copy["document"]))
    if not house_rose(text):
        raise Unreadable("the Hansard PDF ends before the House adjourned")
    leg, sess = session_of(text)
    if leg is None:
        raise Unreadable("no 'Nth Session ... Nth Assembly' on the cover")
    cover = parse_cover(text)
    if not cover["members"]:
        raise Unreadable("no members list on the Hansard's members page")
    return text, cover, leg, sess


def read_day(ctx, day, wl, newest, want=None):
    """Store one day's members and divisions. Returns (divisions, gaps);
    a day of another session than `want` is left alone."""
    try:
        got = fetch_day(ctx, day)
    except Unreadable as exc:
        ctx.gap("nt {0}: {1}".format(day["url"], exc))
        return 0, 1
    if got is None:
        return 0, 1
    text, cover, leg, sess = got
    if want and (leg, sess) != want:
        return 0, 0
    store_cover(ctx, cover, leg, current=(day["date"] == newest
                                          and (leg, sess)[0] == parse_session(CURRENT_SESSION)[0]),
                date=day["date"])
    resolver = CoverResolver(cover, assembly_terms(ctx.conn, leg), day["date"])
    gaps = 0
    divisions = parse_votes(text)
    called = recorded_votes_called(text)
    if called > len(divisions):
        gaps += 1
        ctx.gap("nt {0}: {1} recorded vote(s) called, {2} read".format(day["date"], called, len(divisions)))
    for i, d in enumerate(divisions):
        dkey = ps.division_key(PROV, leg, sess, day["date"], d["seq"])
        votes, ok, note = resolve_division(d, resolver)
        if not ok:
            second = second_record(ctx, day, divisions, i, resolver, note)
            if second:
                votes, ok, note = second
        bkey = ps.bill_key(PROV, leg, sess, d["bill_number"]) if d["bill_number"] else None
        # The heading and the motion as moved: a heading alone ("MEDICAL
        # TRAVEL COVERAGE FOR FERTILITY TREATMENTS") says too little.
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
    """The window is --since/--until (default: the last 60 days); --session
    keeps only the days whose cover names that Assembly and session."""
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
    # by seat (R.J. Simpson, 22 November 2026)
    stats["merged_keys"] = len(ps.merge_split_members(ctx.conn, PROV, log=ctx.log))
    if bills:
        from src.ingest import prov_ter_bills
        stats.update(prov_ter_bills.fetch_nt(ctx, wl))
    return stats
