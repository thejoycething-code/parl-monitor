"""Northwest Territories Hansard speeches (tools/prov_speeches.py --prov nt).

Built 10 November 2026 from the unedited Hansard of 6 November 2026 (20th
Assembly, 1st Session, Day 109), the same PDF the vote collector reads
(src/ingest/prov_nt.py, which lists the days and stores each day's members
from its cover).

THE TEXT, as prov_fetch.pdf_text reads the two columns, one printed line a
line:

  YELLOWKNIFE, NORTHWEST TERRITORIES         the body starts here
  Page 2  NORTHWEST TERRITORIES HANSARD ...  the running header: furniture
   Ministers' Statements                     a rubric (Title Case, from a list)
  MINISTER'S STATEMENT 245-20(1):            a subject: a numbered item and
  MARINE TRANSPORTATION SERVICES             its title, in capitals, to the
                                             next label
  HON. VINCE McKAY: Mr. Speaker, I am ...    a turn: a label in capitals and
                                             a colon at the start of a line
  CLERK OF THE HOUSE (Mr. Glen Rutland):     the Clerk: a recorded vote's
                                             list, never speech
  ---Carried                                 procedure
  The House adjourned at 7:48 p.m.           the end

WHO SPOKE: "HON. VINCE McKAY" carries the full name; "MR. HAWKINS" the
surname, given its full name from the day's cover (the hint) when exactly one
member on the cover has that surname. The Speaker, the Chairperson, the
Clerks and "Some Hon. Members" are the chair or the House: counted, not
stored. A witness in Committee of the Whole is printed like a member and is
left unresolved.
"""

from __future__ import annotations

import datetime
import re

from src import prov_names as pn, prov_speeches as sp
from src.ingest import prov_nt as base
from src.prov_fetch import Unreadable

PROV = "nt"
LANGUAGE = "en"
CURRENT_SESSION = base.CURRENT_SESSION
DATE_DRIVEN = True

# "YELLOWKNIFE, NORTHWEST TERRITORIES", or another town's ("INUVIK, ...",
# 28 August 2023).
_START = re.compile(r"^[A-Z][A-Z .'’\-]{2,30},\s+NORTHWEST TERRITORIES\s*$")
_END = re.compile(r"^The House (?:adjourned|prorogued) at\b")   # prorogued: 26 February 2010
_FURNITURE = re.compile(r"^(?:=====PAGE|Page\s+\d+\s+NORTHWEST TERRITORIES HANSARD.*|"
                        r".*NORTHWEST TERRITORIES HANSARD\s+Page\s+\d+|\d{1,4})$")
_TOKEN = r"(?:Mc|Mac)?[A-Z][A-Z'’.\-]*"
_LABEL = re.compile(r"^((?:MR|MS|MRS|MISS|DR|HON)\.\s+" + _TOKEN + r"(?:\s+" + _TOKEN + r"){0,3}"
                    r"|(?:MR\.\s+|MADAM\s+)?(?:DEPUTY\s+)?SPEAKER(?:\s*\([^)]*\))?"
                    r"|(?:DEPUTY\s+)?CHAIR(?:PERSON|MAN)\s*(?:\([^)]*\))?"
                    r"|SOME\s+HON\.\s+MEMBERS?|AN\s+HON\.\s+MEMBER)\s*:\s*(.*)$")
_CLERK = re.compile(r"^(?:DEPUTY\s+|LAW\s+)?C\s?L\s?E\s?R\s?K\b")   # pypdf: "DEPUTY CL ERK"
_SUBJECT = re.compile(r"^(?:MINISTER['’]S STATEMENT|MEMBER['’]S STATEMENT|QUESTION|MOTIONS?|COMMITTEE MOTION|"
                      r"BILL|TABLED DOCUMENT|FOLLOW-UP TO ORAL QUESTION|RETURN TO (?:ORAL|WRITTEN) QUESTION|"
                      r"WRITTEN QUESTION|COMMITTEE REPORT|PETITION)\s*\d")
_CAPS = re.compile(r"^[A-Z0-9 ,.'’()\-:&/\"“”]+$")
_RUBRICS = ("Prayer or Reflection", "Prayer", "Ministers' Statements", "Members' Statements",
            "Recognition of Visitors in the Gallery", "Acknowledgements", "Oral Questions", "Written Questions",
            "Returns to Oral Questions", "Returns to Written Questions", "Follow-up to Oral Questions",
            "Replies to the Commissioner's Address", "Petitions", "Reports of Standing and Special Committees",
            "Reports of Committees on the Review of Bills", "Tabling of Documents", "Notices of Motion",
            "Motions", "Notices of Motion for First Reading of Bills", "First Reading of Bills",
            "Second Reading of Bills", "Consideration in Committee of the Whole of Bills and Other Matters",
            "Report of Committee of the Whole", "Third Reading of Bills", "Orders of the Day",
            "Point of Privilege", "Point of Order", "Assent to Bills", "Speaker's Ruling",
            "Opening Address", "Commissioner's Address", "Budget Address")
_RUBRIC = {pn.fold(r).replace("'", ""): r for r in _RUBRICS}
_PROC = re.compile(r"^---|^\[|^Members Present\b|^The House met at\b")


def _rubric(line):
    return _RUBRIC.get(pn.fold(line).replace("'", "").replace("’", "").strip())


# pypdf 6.14 (the Mini's) reads some 2018-2020 PDFs a page to a line, with
# two spaces where a line ended: speakers, rubrics and the sitting's start
# and end then sit mid-line.
_RUN_BREAKS = re.compile(
    r"(?<!SOME)(?<!\bAN)\s(?=(?:MR|MS|MRS|MISS|DR|HON)\.\s+" + _TOKEN + r"(?:\s+" + _TOKEN + r"){0,3}\s*:)"
    r"|(?<!MR\.)(?<!MADAM)(?<!DEPUTY)\s(?=(?:MR\.\s+|MADAM\s+)?(?:DEPUTY\s+)?SPEAKER\s*(?:\([^)]*\))?\s*:)"
    r"|(?<!DEPUTY)\s(?=(?:DEPUTY\s+)?CHAIR(?:PERSON|MAN)\s*(?:\([^)]*\))?\s*:)"
    r"|(?<!DEPUTY)(?<!LAW)\s(?=(?:DEPUTY\s+|LAW\s+)?CLERK\b[^:]{0,60}:)"
    r"|\s(?=SOME\s+HON\.\s+MEMBERS?\s*:|AN\s+HON\.\s+MEMBER\s*:)"
    r"|\s(?=The House (?:adjourned|prorogued) at\b)|\s(?=---)"
    r"|(?<=NORTHWEST TERRITORIES)\s(?=[A-Z][a-z]+day,)")


def _unrun(text):
    """The text with its lines back when pypdf ran them together; as it is
    otherwise."""
    lines = (text or "").splitlines()
    if not lines or max(len(l) for l in lines) < 2000:
        return text or ""
    text = re.sub(r"[ \t]{2,}", "\n", text)
    return _RUN_BREAKS.sub("\n", text)


def parse_day(text):
    """[turn] from one sitting's text."""
    lines = [l.strip() for l in _unrun(text).splitlines()]
    start = next((i + 1 for i, l in enumerate(lines) if _START.match(l)), None)
    if start is None:
        return []
    blocks, buf, in_subject, in_clerk = [], [], False, False

    def flush():
        if buf:
            blocks.append(("para", re.sub(r"\s+", " ", " ".join(buf)).strip()))
            buf.clear()

    for line in lines[start:]:
        if not line or _FURNITURE.match(line):
            continue
        if _END.match(line):
            flush()
            break
        label = _LABEL.match(line)
        if label:
            flush()
            in_subject = in_clerk = False
            blocks.append(("label", re.sub(r"\s+", " ", label.group(1)).strip(), ""))
            if label.group(2).strip():
                buf.append(label.group(2).strip())
            continue
        if _CLERK.match(line):
            flush()
            blocks.append(("break",))
            in_subject, in_clerk = False, True
            continue
        if in_clerk:
            continue                                   # the Clerk's list, to the next label
        rubric = _rubric(line)
        if rubric:
            flush()
            blocks.append(("rubric", rubric))
            in_subject = False
            continue
        if _SUBJECT.match(line):
            flush()
            blocks.append(("subject", line, sp.bill_number(line.title())))
            in_subject = True
            continue
        if in_subject and _CAPS.match(line):
            kind, head, bill = blocks[-1]
            head = re.sub(r"\s+", " ", head + " " + line).strip()
            blocks[-1] = (kind, head, bill or sp.bill_number(head.title()))
            continue
        in_subject = False
        if _PROC.match(line):
            flush()
            blocks.append(("proc", line))
            continue
        buf.append(line)
    flush()
    turns = sp.turns_from_blocks(blocks)
    cover = base.parse_cover(text)
    by_surname = {}
    for m in cover["members"] + ([cover["speaker"]] if cover["speaker"] else []):
        by_surname.setdefault(pn.fold(m["surname"]), []).append(m["name"])
    for t in turns:
        bare = re.sub(r"^(?:MR|MS|MRS|MISS|DR|HON)\.\s+", "", t["label"])
        names = by_surname.get(pn.fold(bare), [])
        if len(names) == 1:
            t["hint"] = names[0]
    return turns


def list_days(ctx, session=None):
    until = ctx.until or datetime.date.today().isoformat()
    since = ctx.since or (datetime.date.fromisoformat(until)
                          - datetime.timedelta(days=base.DEFAULT_WINDOW_DAYS)).isoformat()
    out = []
    for d in base.listed_days(ctx, since, until):
        out.append({"key": "nt-{0}".format(d["date"]), "date": d["date"], "url": d["url"],
                    "document": d["url"], "legislature": None, "session": None})
    return out


def read_day(ctx, day):
    got = base.fetch_day(ctx, day)                 # Unreadable propagates: read again next run
    if got is None:
        return None, ["the sitting's Hansard PDF was not fetched"]
    text, cover, leg, sess = got
    # The key stays 'nt-<date>' (the listing gives no session): only the
    # Assembly and session read from the cover are filled in.
    day["legislature"], day["session"] = leg, sess
    base.store_cover(ctx, cover, leg, current=False, date=day["date"])
    ctx.conn.commit()
    turns = parse_day(text)
    if not turns:
        raise Unreadable("no speaker turn read from the Hansard")
    return turns, []


def resolver(ctx):
    res = pn.Resolver.from_conn(ctx.conn, PROV)
    return pn.Aliased(res, pn.load_aliases(PROV), base=res)
