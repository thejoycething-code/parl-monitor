"""Prince Edward Island speeches (tools/prov_speeches.py --prov pe).

Built 13 November 2026 from the Hansard of 8 April 2026 and the Question
Period transcripts of 16 April 2025 and 10 November 2026 (src/ingest/prov_pe.py
says what is open and why).

TWO RECORDS OF A DAY:
  * THE HANSARD (docs.assembly.pe.ca, the days in config/prov_pe_hansard.yaml):
    the whole sitting, with the day's members on page 2.
  * THE QUESTION PERIOD TRANSCRIPT ("Responses to Questions and Oral Question
    Period (Preliminary Proceedings)"), www.assembly.pe.ca/sites/test.
    assembly.pe.ca/files/OQP Transcripts/QP-<D Month YYYY>.pdf: the first part
    of a sitting only, published the same day. A sitting day's file is asked
    for by its date (Tuesday to Friday, the days the House sits), because the
    site's own listing is behind the challenge; a 404 is a day the House did
    not sit, never a gap.
Both carry the key 'pe-<date>'. A day read from the Question Period file is
read again from the Hansard once the Hansard is listed, which replaces it.

THE TEXT: "Hon. R. Lantz: ..." or "C. Simpson: ..." opens a turn (an initial
and the surname); "Speaker:", "Chair:", "Clerk:", "An Hon. Member:" are the
chair or the House, counted and not stored. The rubrics are the Hansard's
own ("Statements by Members", "Oral Questions", "Questions by Members",
"Orders Other Than Government", ...); a debate's subject is a heading the
Hansard's table of contents lists ("Gas prices (further)").
"""

from __future__ import annotations

import datetime
import re
from urllib.parse import quote

import yaml

from src import prov_names as pn, prov_speeches as sp
from src.http import FetchError
from src.ingest import prov_pe as base, prov_pe_journal as pj
from src.prov_fetch import Unreadable, _status, pdf_text

PROV = "pe"
LANGUAGE = "en"
CURRENT_SESSION = base.CURRENT_SESSION
DATE_DRIVEN = True
QP = base.FILES + "OQP%20Transcripts/QP-{0}.pdf"
SITTING_WEEKDAYS = (1, 2, 3, 4)          # Tuesday to Friday
# The first date a Question Period file is asked for. The earliest one read is
# of 9 April 2025; 18 sitting days of 2016 to 2024, asked for on 13 December
# 2026, all answered 404. Without a floor, the backfill from 2010 asked for
# some 3,000 weekdays, one request each, before it read its first Hansard.
QP_SINCE = "2025-01-01"

RUBRICS = ("Matters of Privilege and Recognition of Guests", "Statements by Members",
           "Responses to Questions Taken as Notice", "Oral Questions", "Questions by Members",
           "Statements by Ministers", "Tabling of Documents", "Reports by Committees",
           "Presenting and Receiving Petitions", "Introduction of Government Bills",
           "Government Motions", "Orders of the Day (Government)", "Orders of the Day",
           "Orders Other Than Government", "Motions Other Than Government", "Government Bills",
           "Committee of the Whole House", "Throne Speech Debate", "Budget Address",
           "Point of Order", "Ministerial Statements")
_RUBRIC = {r.casefold(): r for r in RUBRICS}
_NAME = r"[A-Z][A-Za-z'’\-]+"
# "Hon. R. Lantz:" / "C. Simpson:" (2024 on); "Mr. Gallant:", "Ms. Altass:",
# "Premier King:" (2022).
_LABEL = re.compile(r"^((?:Hon\.\s+)?[A-Z]\.\s*" + _NAME + r"(?:\s+" + _NAME + r")?|"
                    r"(?:Mr|Ms|Mrs|Miss|Dr)\.\s+(?:[A-Z]\.\s*)?" + _NAME + r"|Leader\s+of\s+the\s+(?:Opposition|Third\s+Party)|Premier\s+" + _NAME + r"|(?:Deputy\s+)?Speaker|"
                    r"(?:Deputy\s+)?Chair|Clerk|An\s+Hon\.\s+Member|Some\s+Hon\.\s+Members)\s*:\s*(.*)$")
# A witness or an officer of the House by full name ("Gordon MacFadyen:",
# "Denise Lewis Fleming Director:", "Clerk Assistant (E. Doiron):"). Their
# words are theirs, never the member's who spoke before them. Read only where
# a turn can open (after a blank line or a finished sentence), so a wrapped
# line is not one, and never before a figure, which is an estimates heading
# ("Total Corporate Services: 1,000").
_WITNESS = re.compile(r"^([A-Z][\w'’.\-]*(?:\s+(?:\([A-Z][\w. ]+\)|[A-Z][\w'’.,\-]*)){1,5}|"
                      r"Clerk\s+Assistant\s+and\s+Clerk\s+of\s+Committees)\s*:\s*(?![\d$(])(.*)$")
_NOT_WITNESS = re.compile(r"^(?:Total|Grand|Question|To|Again|The|In|My|Now|Dear|Professional|General|Corporate)\s|"
                          r"\b(?:Services?|Operations|Programs?|Grants?|Administration|Management|Improvements?\S*|"
                          r"Training|Equipment|Affairs|Development|Agriculture|Secretariat|Beverages|Contribution|"
                          r"College|Record|Launch|Role|Teams|Replacement|Women|Forward|Sovereign|Christmas)\b", re.I)
_SENTENCE_END = re.compile(r"[.?!–—)\]][\"”’]?$")
_CHAIR = re.compile(r"^(?:(?:Deputy\s+)?Speaker|(?:Deputy\s+)?Chair|Clerk|An\s+Hon|Some\s+Hon)", re.I)
_FURNITURE = re.compile(r"^(?:=====PAGE|HANSARD\s+PEI\s+LEGISLATIVE\s+ASSEMBLY.*|Question\s+Period\s+"
                        r"Preliminary\s+Proceedings.*|\d{1,4})\s*$")
_PROC = re.compile(r"^\[.*\]$")
# "[The Legislature met at 1:04 p.m.]"; 2022: "The Legislature sat at 1:00 p.m."
_START = re.compile(r"^\[?The\s+Legislature\s+(?:met|sat)\b|^\[\d{1,2}:\d{2}\s*[ap]\.m\.\]$")
_PAGE_HEAD = re.compile(r"^HANSARD\s+PEI\s+LEGISLATIVE\s+ASSEMBLY\b")
_END = re.compile(r"^\[?The\s+Legislature\s+adjourned\b")


def toc_subjects(text):
    """The debate headings the Hansard's table of contents lists: the words in
    brackets after a member or department ("Leader of the Opposition (Gas
    prices) (further)" -> "Gas prices (further)") and the bills and motions."""
    t = text or ""
    start, end = t.find("TABLE OF CONTENTS"), t.find("Member and Party")
    out = set()
    for line in t[start:end].splitlines() if start >= 0 and end > start else []:
        line = re.sub(r"\s*\.{3,}\s*\d+\s*$", "", line).strip()
        m = re.match(r"^[^()]+\((.+?)\)\s*(\(further\))?$", line)
        if m:
            out.add((m.group(1) + (" (further)" if m.group(2) else "")).strip())
        elif re.match(r"^(?:Bill|Motion)\s+\d+\s*[–-]", line):
            out.add(line)
    return out


def parse_day(text):
    lines = [l.strip() for l in (text or "").splitlines()]
    start = next((i for i, l in enumerate(lines) if _START.match(l)), None)
    if start is None:
        # 21 June 2019 prints no "The Legislature sat at": the sitting opens
        # at the Speaker's first words under the running page header (the
        # title page's "Speaker: Hon. Colin LaVie" stands above any).
        head = next((i for i, l in enumerate(lines) if _PAGE_HEAD.match(l)), len(lines))
        start = next((i for i, l in enumerate(lines) if i > head and l.startswith("Speaker:")), None)
    if start is None:
        return []
    subjects = toc_subjects(text)
    blocks, buf = [], []

    def flush():
        if buf:
            blocks.append(("para", re.sub(r"\s+", " ", " ".join(buf)).strip()))
            buf.clear()

    before = ""                      # the line above: blank, or the text it ends
    for line in lines[start:]:
        above, before = before, line
        if not line or _FURNITURE.match(line):
            continue
        if _END.match(line):
            flush()
            break
        label = _LABEL.match(line)
        if not label and (not above or _SENTENCE_END.search(above)):
            label = _WITNESS.match(line)
            if label and _NOT_WITNESS.search(label.group(1)):
                label = None
        if label:
            flush()
            blocks.append(("label", re.sub(r"\s+", " ", label.group(1)).strip(), ""))
            if label.group(2).strip():
                buf.append(label.group(2).strip())
            continue
        if line.casefold().rstrip(" .") in _RUBRIC:
            flush()
            blocks.append(("rubric", _RUBRIC[line.casefold().rstrip(" .")]))
            continue
        if line in subjects:
            flush()
            blocks.append(("subject", line, sp.bill_number(line)))
            continue
        if line in ("YEAS", "NAYS"):
            flush()
            blocks.append(("break",))
            continue
        if _PROC.match(line):
            flush()
            blocks.append(("proc", line))
            continue
        buf.append(line)
    flush()
    return sp.turns_from_blocks(blocks)


def qp_url(date):
    d = datetime.date.fromisoformat(date)
    return QP.format(quote("{0} {1} {2}".format(d.day, base.MONTHS[d.month - 1].title(), d.year)))


def list_days(ctx, session=None):
    """The window's Hansard days from the index, and, for the sitting days
    with no Hansard listed, the Question Period file of that date."""
    until = ctx.until or datetime.date.today().isoformat()
    since = ctx.since or (datetime.date.fromisoformat(until)
                          - datetime.timedelta(days=base.DEFAULT_WINDOW_DAYS)).isoformat()
    days = [{"key": "pe-{0}".format(d["date"]), "date": d["date"], "url": d["url"], "document": d["url"],
             "legislature": None, "session": None, "kind": "hansard",
             # A Common Crawl entry is read from its WARC record (prov_pe.get_pdf).
             **({"cc": d["cc"]} if d.get("cc") else {})} for d in base.listed_days(since, until)]
    have = {d["date"] for d in days}
    if not ctx.dry_run:
        for d in days:
            ctx.conn.execute("UPDATE prov_speech_sittings SET status='owed', note=? WHERE sitting_key=? "
                             "AND status='ok' AND record_url IS NOT NULL AND record_url<>?",
                             ("read from the Question Period transcript; the Hansard is now listed",
                              d["key"], d["url"]))
        ctx.conn.commit()
    day = datetime.date.fromisoformat(max(since, QP_SINCE))
    last = datetime.date.fromisoformat(until)
    while day <= last:
        iso = day.isoformat()
        if day.weekday() in SITTING_WEEKDAYS and iso not in have:
            url = qp_url(iso)
            done = ctx.conn.execute("SELECT 1 FROM prov_speech_sittings WHERE sitting_key=? AND status='ok'",
                                    ("pe-" + iso,)).fetchone()
            if (not done or ctx.refresh) and not ctx.dry_run and not ctx.stop():
                # Asked for here, so a day the House did not sit (404) is
                # never listed, never stored, and is asked again next run
                # (the file of a day still sitting is not yet published).
                row = {"key": "pe-" + iso, "date": iso, "url": url, "document": url,
                       "legislature": None, "session": None, "kind": "qp"}
                row["raw"] = _qp_bytes(ctx, row)
                if row["raw"] is not None:
                    days.append(row)
        day += datetime.timedelta(days=1)
    return sorted(days, key=lambda d: d["date"])


def _qp_bytes(ctx, day):
    """The Question Period file, or None when the House did not sit (404)."""
    if not ctx.allowed(day["url"]):
        ctx.gap("robots.txt disallows {0}; not fetched".format(day["url"]))
        return None
    try:
        return ctx.client.get_bytes(day["url"], ctx.raw_feed, "qp-pe-{0}".format(day["date"]), archive=True)
    except FetchError as exc:
        if _status(exc) == 404:
            return None
        ctx.gap("{0}: {1}".format(day["url"], exc.cause))
        return None


def read_day(ctx, day):
    if day.get("kind") == "qp":
        text = pdf_text(day.pop("raw"))
        leg, sess = base.session_of(text)
        if leg is None:
            raise Unreadable("no General Assembly and session on the Question Period cover")
        if base.day_date(text[:1500]) != day["date"]:
            raise Unreadable("the Question Period file is dated {0}".format(base.day_date(text[:1500])))
    else:
        got = base.fetch_day(ctx, day)     # Unreadable propagates: read again next run
        if got is None:
            return None, ["the sitting's Hansard PDF was not fetched"]
        text, cover, leg, sess = got
        if cover["members"]:
            base.store_cover(ctx, cover, leg, current=False, date=day["date"])
            ctx.conn.commit()
    day["legislature"], day["session"] = leg, sess
    turns = parse_day(text)
    if not turns:
        raise Unreadable("no speaker turn read")
    return turns, []


def load_sat(path=pj.ROLES):
    """{member_key: (from, to, title class)} from config/prov_pe_roles.yaml."""
    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    return {base.slug(s["name"]): (str(s.get("from") or ""), str(s.get("to") or "9999"),
                                   pn.title_class(s.get("title"))) for s in data.get("sat") or []}


class _Initialled:
    """'Hon. R. Lantz' / 'C. Simpson': the one PEI member with that surname
    whose given name starts with that initial, else the province resolver.
    An office ("Leader of the Opposition") is whoever held it that day. Two
    members of one surname are told apart by who sat that day and by the
    printed title (`sat`, config/prov_pe_roles.yaml); a member that file does
    not name is never ruled out."""

    def __init__(self, inner, conn):
        self.inner = inner
        self.people = conn.execute("SELECT member_key, given, surname FROM prov_members WHERE prov=?",
                                   (PROV,)).fetchall()
        self.names = {base.slug("{0} {1}".format(g or "", s or "")): k for k, g, s in self.people}
        self.roles, self.sat = pj.load_roles(), load_sat()

    def _one(self, hits, raw, date, how):
        if len(hits) > 1:
            cls = pn.title_class(raw)
            left = set()
            for k in hits:
                start, end, title = self.sat.get(k, ("", "9999", None))
                if start <= date < end and not (cls and title and cls != title):
                    left.add(k)
            if len(left) == 1:
                return next(iter(left)), how + " (sat that day)"
            hits = left or hits
        if len(hits) == 1:
            return next(iter(hits)), how
        return (None, "ambiguous: {0}".format(", ".join(sorted(hits)))) if hits else None

    def party_at(self, member_key, date, legislature=None):
        return self.inner.party_at(member_key, date, legislature)

    def resolve(self, raw, date, legislature=None, document=None):
        raw = (raw or "").strip()
        holder = pj.role_holder(self.roles, raw, date)
        if holder and self.names.get(base.slug(holder)):
            return self.names[base.slug(holder)], "office held that day (config/prov_pe_roles.yaml)"
        m = re.match(r"^(?:(?:Hon|Mr|Ms|Mrs|Miss|Dr)\.\s+)?([A-Z])\.\s*(.+)$", raw)
        if m:
            surname = pn.fold(m.group(2))
            got = self._one({k for k, given, sur in self.people if pn.fold(sur or "") == surname
                             and pn.fold(given or "")[:1] == m.group(1).lower()}, raw, date, "initial and surname")
            if got:
                return got
        m = re.match(r"^(?:(?:Mr|Ms|Mrs|Miss|Dr)\.|Premier)\s+(.+)$", raw)
        if m:
            surname = pn.fold(m.group(1))
            got = self._one({k for k, _given, sur in self.people if pn.fold(sur or "") == surname},
                            raw, date, "title and surname")
            if got:
                return got
        return self.inner.resolve(raw, date, legislature)


def resolver(ctx):
    res = pn.Resolver.from_conn(ctx.conn, PROV)
    return pn.Aliased(_Initialled(res, ctx.conn), pn.load_aliases(PROV), base=res)
