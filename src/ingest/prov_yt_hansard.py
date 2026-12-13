"""Yukon Hansard speeches (tools/prov_speeches.py --prov yt).

Built 10 November 2026 from a sitting the Mac Mini fetched (29 October 2026,
36-1, No. 52). Like the vote collector, this runs from the Mini only: the
Assembly allowlisted its address and everyone else meets a challenge.

THE SOURCE. /house-business/hansard/recent-hansard-date lists every sitting
from the 23rd Legislature on, newest first, one row each: the date (a
<time datetime>) and the sitting's PDF, /sites/default/files/hansard/
<leg>-<sess>-<n>.pdf. The PDF is the printed Hansard, two columns that
prov_fetch.pdf_text reads in order, one line per printed line:

  Thursday, October 29, 2026 - 1:00 p.m.        the masthead (page 1), then
  ... the cabinet, members and staff lists ...  the front matter (page 2),
  Published under the authority of the Speaker  which ends here
  1427                                          a page number, or the running
  1430 HANSARD Thursday, October 29, 2026       header: furniture
  ORAL QUESTION PERIOD                          a rubric (all capitals)
  Question - Yukon First Nation representation  a subject: "Question -",
  in                                            "Statement -", "Bill No. 205,
  public service                                ... -", "Motion No. 2 -",
                                                over several lines
  Hon. Brad Cathers: Again, the approach ...    a turn: a label and a colon at
                                                the start of a line that
                                                follows a finished sentence
  Hon. Currie Dixon: Agree.                     a polled division: not speech

WHO SPOKE: the label is the Member's printed name ("Hon. Brad Cathers",
"Debra-Leigh Reti"), resolved by the vote collector's resolver (unique or
nothing). Speaker, Chair, Deputy Chair, Clerk and "Some Hon. Members" are
the chair or the House: counted, not stored. Until the 36th Legislature
the label is "Hon. Mr. Clarke" or "Ms. White" and a question is headed
"Question re: ..."; a titled label carries the full name the day's front
matter prints (its hint), which settles the 35th's two Clarkes. Paragraph breaks are not in the
text layer, so a turn is one paragraph.
"""

from __future__ import annotations

import re

from src import prov_names as pn, prov_speeches as sp
from src.ingest import prov_yt as base
from src.prov_fetch import Unreadable, pdf_text

PROV = "yt"
LANGUAGE = "en"
CURRENT_SESSION = base.CURRENT_SESSION
LISTING = base.BASE + "/house-business/hansard/recent-hansard-date"

_ROW = re.compile(r'<time datetime="(\d{4}-\d{2}-\d{2})T[^"]*"[^>]*>.*?</time>.*?'
                  r'href="([^"]*/hansard/(\d+)-(\d+)-(\d+)[^"/]*\.pdf)"', re.S | re.I)
_FURNITURE = re.compile(r"^\s*(?:=====PAGE|\d{1,5}|\d{1,5}\s+HANSARD\s+.*\d{4}|.*\d{4}\s+HANSARD\s+\d{1,5})\s*$")
_CHAIRS = r"(?:Speaker|Deputy Speaker|Chair|Deputy Chair|Clerk|Some Hon\. Members?|All Hon\. Members|Hon\. Members)"
_LABEL = re.compile(r"^((?:Hon\.\s+)?[A-Z][A-Za-z'’.\-]+(?:\s+[A-Z][A-Za-z'’.\-]+){1,3}|"
                    + _CHAIRS + r"):\s*(.*)$")
_SUBJECT = re.compile(r"^Question re:\s*\S.*$|^(?:Question|Statement|Tribute|Motion No\.\s*\d+|Bill No\.\s*\d+|"
                      r"Committee of the Whole Motion No\.\s*\d+|Motion|Point of order|Speaker’s ruling)"
                      r"\b.*—\s*.*$|^In (?:recognition|remembrance) of\b.*$")
_PROC = re.compile(r"^(?:Prayers|Bells|Division|Applause|Visitors introduced|Motion agreed to|"
                   r"Motion negatived|Motion (?:No\. \d+ )?(?:agreed to|negatived)( as amended)?|"
                   r"Speaker leaves the Chair|Speaker resumes the Chair|Chair’s report|"
                   r"Recess|Notices? of motions? accepted|Bill No\. \d+ agreed to|"
                   r"Amendment (?:agreed to|negatived)|Amendment negatived|Clause \d+ agreed to)\s*\.?\s*$", re.I)
_POLL = re.compile(r"^(?:Agree|Disagree|Désaccord|D’accord|D'accord)\.?\s*$", re.I)
_TERMINAL = re.compile(r"[.?!:”\"')\]—]\s*$")
_FUNCTION_END = re.compile(r"\b(?:of|the|and|in|on|for|to|a|an|with|re)\s*$", re.I)
_FRONT_END = re.compile(r"^Published under the authority of the Speaker", re.I)
# "The House adjourned 5:29 p.m." (8 December 2011), "The Housed adjourned at"
# (13 December 2012), "The house adjourned at" (27 March 2014): complete PDFs.
_ADJOURNED = re.compile(r"^The Housed? adjourned (?:at\b|\d)", re.I)
_TITLED = re.compile(r"^(Hon\.\s+)?(?:Mr|Ms|Mrs|Miss|Dr)\.\s+(.+)$")
_NAME = r"[A-Z][A-Za-z'’\-]+"


def _hint(label, front):
    """Until the 36th Legislature a Member is printed "Hon. Mr. Clarke" or
    "Ms. Clarke", and the 35th had two Clarkes. The sitting's own front
    matter names the cabinet "Hon. Nils Clarke" and the other Members bare
    ("Yvonne Clarke"), so a titled label takes the one full name the front
    matter prints with the same surname and the same "Hon." or none."""
    m = _TITLED.match(label)
    if not m or not front:
        return None
    hon, surname = bool(m.group(1)), re.escape(m.group(2).strip())
    found = set()
    for g in re.finditer(r"(Hon\.[ \t]+)?\b(" + _NAME + r")[ \t]+" + surname + r"\b", front):
        if bool(g.group(1)) == hon and g.group(2) != "Hon":
            found.add(g.group(2))
    if len(found) != 1:
        return None
    return "{0} {1}".format(found.pop(), m.group(2).strip())


def _is_rubric(line):
    letters = [c for c in line if c.isalpha()]
    return len(letters) >= 4 and all(c.isupper() for c in letters)


def _clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def parse_day(text):
    """[turn] from one sitting's PDF text."""
    lines = [l.rstrip() for l in (text or "").splitlines()]
    start = next((i + 1 for i, l in enumerate(lines) if _FRONT_END.match(l.strip())), 0)
    blocks, buf, prev, in_subject = [], [], "", False

    def flush():
        if buf:
            blocks.append(("para", _clean(" ".join(buf))))
            buf.clear()

    for raw in lines[start:]:
        line = raw.strip()
        if not line or _FURNITURE.match(line):
            continue
        if _ADJOURNED.match(line):
            flush()
            break
        if in_subject and blocks and blocks[-1][0] == "subject":
            last = blocks[-1][1]
            if not _LABEL.match(line) and (last.endswith("—") or _FUNCTION_END.search(last)
                                           or line[:1].islower()):
                joined = _clean(last + " " + line)
                blocks[-1] = ("subject", joined, sp.bill_number(joined))
                prev = line
                continue
            in_subject = None                      # the heading is complete: a turn may follow
        # A label, heading or procedural line starts after a finished
        # sentence or a heading; anything else continues the text.
        after_sentence = not prev or bool(_TERMINAL.search(prev)) or in_subject is None
        label = _LABEL.match(line)
        if label and after_sentence:
            flush()
            rest = label.group(2).strip()
            if _POLL.match(rest):
                blocks.append(("break",))  # a polled division: the House, not speech
                prev, in_subject = line, None
                continue
            blocks.append(("label", label.group(1).strip(), rest))
            if rest:
                buf.append(rest)
                blocks[-1] = ("label", label.group(1).strip(), "")
            prev, in_subject = line, False
            continue
        if after_sentence and _is_rubric(line):
            flush()
            blocks.append(("rubric", line.title()))
            prev, in_subject = line, None
            continue
        if after_sentence and _SUBJECT.match(line):
            flush()
            blocks.append(("subject", _clean(line), sp.bill_number(line)))
            prev, in_subject = line, True
            continue
        if after_sentence and _PROC.match(line):
            flush()
            blocks.append(("proc", line))
            prev, in_subject = line, None
            continue
        buf.append(line)
        prev, in_subject = line, False
    flush()
    turns = sp.turns_from_blocks(blocks)
    front = "\n".join(lines[:start])
    for t in turns:
        hint = _hint(t["label"], front)
        if hint:
            t["hint"] = hint
    return turns


def list_days(ctx, session):
    leg, sess = base.parse_session(session)
    html = ctx.text(LISTING, "hansard-listing")
    if html is None:
        return []
    rows = [(d, u) for d, u, l, s, _n in _ROW.findall(html) if (int(l), int(s)) == (leg, sess)]
    if not _ROW.findall(html):
        ctx.gap("yt Hansard: no sitting parsed from {0}".format(LISTING))
    out, seen, per_date = [], set(), {}
    for date, href in sorted(rows):
        url = href if href.startswith("http") else base.BASE + href
        if url in seen:
            continue
        seen.add(url)
        per_date[date] = per_date.get(date, 0) + 1
        part = "-{0}".format(per_date[date]) if per_date[date] > 1 else ""
        out.append({"key": "yt-{0}-{1}-{2}{3}".format(leg, sess, date, part), "date": date,
                    "legislature": leg, "session": sess, "url": url, "document": url})
    return out


def read_day(ctx, day):
    raw = ctx.bytes(day["url"], "hansard-yt-{0}".format(day["key"]), archive=True)
    if raw is None:
        return None, ["the sitting's Hansard PDF was not fetched"]
    text = pdf_text(raw)                           # Unreadable propagates: read again next run
    # "The House adjourned at 5:30 p.m." on a line of its own; in the 2010
    # layout "House adjourned at 5:28 p.m." after the Speaker's words, mid-line
    # (32-1-252, 8 November 2010).
    if not re.search(r"(?mi)^\s*The Housed? adjourned (?:at\b|\d)|\bHouse adjourned at\s+\d", text):
        raise Unreadable("the Hansard PDF ends before the House adjourned")
    return parse_day(text), []


def resolver(ctx):
    res = base.make_resolver(ctx.conn)
    return pn.Aliased(res, pn.load_aliases(PROV), base=res)
