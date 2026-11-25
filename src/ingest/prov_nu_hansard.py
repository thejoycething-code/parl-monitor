"""Nunavut Hansard speeches (tools/prov_speeches.py --prov nu).

Built 10 November 2026 from the unedited Blues of 3, 4 and 5 November 2026
(7th Assembly, 2nd session) and the final Hansard of 4 November 2003; the
same PDFs the vote collector reads (src/ingest/prov_nu.py, which lists the
days and stores each day's members from page 2).

THE TEXT, one printed line a line:

  Members Present: ...                     the front matter ends with the
  >> House Commenced at 13:30              sitting's start
  Item 2: Ministers' Statements            a rubric ("Item N: ...")
  Minister's Statement 148-7(2): ...       a subject: a numbered item
  Oral Question 216-7(2): Police Act ...   ("Question", "Motion", "Bill
  Bill 12 – ... – Third Reading            N – ...", "Tabled Document")
  Hon. John Main (interpretation): ...     a turn: a label, "(interpretation)"
  Mr. Mike: ...                            when interpreted, and a colon
  >>Applause                               procedure
  >>House concluded at 17:14.              the end

WHO SPOKE: "Hon. John Main" carries the full name; "Mr. Mike" the surname,
given the full name from the day's members (the hint) when one member's name
ends with it. Speaker, Chairman/Chairperson, Deputy Chair, Clerk and "Some
Members" are the chair or the House: counted, not stored.
"""

from __future__ import annotations

import datetime
import re

from src import prov_names as pn, prov_speeches as sp
from src.ingest import prov_nu as base
from src.prov_fetch import Unreadable

PROV = "nu"
LANGUAGE = "en"
CURRENT_SESSION = base.CURRENT_SESSION
DATE_DRIVEN = True

_START = re.compile(r"^>>\s*House\s+Commenced\b|^Item\s+1\s*:", re.I)
_END = re.compile(r"^>>\s*House\s+(?:concluded|adjourned)\b", re.I)
_FURNITURE = re.compile(r"^(?:=====PAGE|.*Nunavut Hansard\s+\d+|\d{1,5})\s*$")
_NAME = r"[A-Z][A-Za-z'’\-]+"
_LABEL = re.compile(r"^((?:(?:Hon|Mr|Ms|Mrs|Miss|Dr)\.\s+" + _NAME + r"(?:\s+" + _NAME + r"){0,3})"
                    r"|(?:Deputy\s+)?Speaker(?:\s*\([^)]*\))?|(?:Deputy\s+)?Chair(?:man|person)?(?:\s*\([^)]*\))?"
                    r"|Clerk(?:\s*\([^)]*\))?|Some\s+Members|An\s+Hon\.\s+Member)"
                    r"(?:\s*\(interpretation\))?\s*:\s*(.*)$")
_RUBRIC = re.compile(r"^Item\s+\d+\s*:\s*(.+?)\s*$")
_SUBJECT = re.compile(r"^(?:(?:Minister|Member)['’]s\s+Statement|(?:Oral\s+|Written\s+)?Question|"
                      r"Return\s+to\s+(?:Oral|Written)\s+Question|Motion|Bill|Tabled\s+Document|"
                      r"Committee\s+Report|Petition)\s+\d+\b")
_PROC = re.compile(r"^>>")
_MR_CLERK = re.compile(r"^(?:Mr|Ms|Mrs|Madam)\.?\s+Clerk$")
_CHAIR = re.compile(r"^(?:(?:Deputy\s+)?Speaker|(?:Deputy\s+)?Chair|Clerk|Some\s+Members|An\s+Hon)", re.I)


def parse_day(text):
    lines = [l.strip() for l in (text or "").splitlines()]
    start = next((i for i, l in enumerate(lines) if _START.match(l)), None)
    if start is None:
        return []
    blocks, buf = [], []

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
            who = re.sub(r"\s+", " ", label.group(1)).strip()
            blocks.append(("label", "Clerk" if _MR_CLERK.match(who) else who, ""))
            if label.group(2).strip():
                buf.append(label.group(2).strip())
            continue
        rubric = _RUBRIC.match(line)
        if rubric:
            flush()
            blocks.append(("rubric", rubric.group(1)))
            continue
        if _SUBJECT.match(line):
            flush()
            blocks.append(("subject", line, sp.bill_number(line)))
            continue
        if _PROC.match(line):
            flush()
            blocks.append(("proc", line))
            continue
        buf.append(line)
    flush()
    turns = sp.turns_from_blocks(blocks)
    cover = base.parse_cover(text)
    people = cover["members"] + ([cover["speaker"]] if cover["speaker"] else [])
    for t in turns:
        if _CHAIR.match(t["label"]):
            continue
        names = [m["name"] for m in base.match_name(people, t["label"])]
        if len(names) == 1:
            t["hint"] = names[0]
    return turns


def list_days(ctx, session=None):
    until = ctx.until or datetime.date.today().isoformat()
    since = ctx.since or (datetime.date.fromisoformat(until)
                          - datetime.timedelta(days=base.DEFAULT_WINDOW_DAYS)).isoformat()
    days = [{"key": "nu-{0}".format(d["date"]), "date": d["date"], "url": d["url"], "document": d["url"],
             "legislature": None, "session": None, "final": d["final"]} for d in base.listed_days(ctx, since, until)]
    if not ctx.dry_run:
        for d in days:
            # The final Hansard replaces the Blues under the same key: a day
            # read from the Blues is read again once the final is listed.
            if d["final"]:
                ctx.conn.execute("UPDATE prov_speech_sittings SET status='owed', note=? "
                                 "WHERE sitting_key=? AND status='ok' AND record_url IS NOT NULL "
                                 "AND record_url<>?",
                                 ("read from the Blues; the final Hansard is now listed", d["key"], d["url"]))
        ctx.conn.commit()
    return days


def read_day(ctx, day):
    got = base.fetch_day(ctx, day)                 # Unreadable propagates: read again next run
    if got is None:
        return None, ["the sitting's Hansard PDF was not fetched"]
    text, cover, leg, sess = got
    # The key stays 'nu-<date>': the listing gives no session.
    day["legislature"], day["session"] = leg, sess
    base.store_cover(ctx, cover, leg, current=False, date=day["date"])
    ctx.conn.commit()
    turns = parse_day(text)
    if not turns:
        raise Unreadable("no speaker turn read from the Hansard")
    return turns, []


class _FullName:
    """The stored surname is the last word ("Hon. Cecile Lyall" for Cecile
    Nelvana Lyall), so a label printed in full with a two-word surname ("Hon.
    Gwen Healey Akearok") is matched, when the resolver found nobody, against
    the members' full names: exactly one, or nobody."""

    def __init__(self, inner, conn):
        self.inner = inner
        self.by_name = {}
        for key, name in conn.execute("SELECT member_key, name FROM prov_members WHERE prov=?", (PROV,)):
            self.by_name.setdefault(pn.fold(name or ""), set()).add(key)

    def party_at(self, member_key, date, legislature=None):
        return self.inner.party_at(member_key, date, legislature)

    def resolve(self, raw, date, legislature=None, document=None):
        key, how = self.inner.resolve(raw, date, legislature)
        if key or not str(how).startswith("unknown"):
            return key, how
        bare = re.sub(r"^(?:Hon|Mr|Ms|Mrs|Miss|Dr)\.\s+|\s*\(interpretation\)$", "", raw or "").strip()
        hits = self.by_name.get(pn.fold(bare), set()) if len(bare.split()) > 2 else set()
        if len(hits) == 1:
            return next(iter(hits)), "full-name (as printed)"
        return key, how


def resolver(ctx):
    res = pn.Resolver.from_conn(ctx.conn, PROV)
    return pn.Aliased(_FullName(res, ctx.conn), pn.load_aliases(PROV), base=res)
