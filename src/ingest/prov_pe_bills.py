"""Prince Edward Island's bills of 2010 to 2019, from the archived pages of
the Assembly's old website (15 December 2026).

www.assembly.pe.ca/bills/onebill.php?session=1&generalassembly=65&number=10
gave one bill's title, promoter, every reading and the day it was assented
to. The old site is gone and the new one's records sit behind a Radware
challenge we never work round; the Wayback Machine kept 247 of these pages
(Chris OK'd its copies for gap filling, 5 December 2026), nearly all of the
65th General Assembly. The pages are read from a folder of our own copies,
each listed in its captures.json as [Assembly, session, number, timestamp,
original url]; this module asks no site for anything.

A page is stored only when the bill, session and Assembly it NAMES are the
ones it was listed as.
"""

from __future__ import annotations

import json
import os
import re

from src import prov_classify as pc, prov_store as ps
from src.ingest import prov_pe as pe
from src.prov_fetch import Unreadable, html_text, pdf_text

CAPTURE = "https://web.archive.org/web/{0}id_/{1}"
_HEAD = re.compile(r"information about <B>\s*Bill No\.\s*(\d+),\s*(.*?)</B>.*?<B>\s*(\w+) Session\s*</B>\s*of the\s*"
                   r"<B>\s*(\d+)\w\w General Assembly", re.S | re.I)
_ROW = re.compile(r"class=\"?onebillleft\"?[^>]*>(.*?)</TD>\s*<TD class=\"?onebillright\"?[^>]*>(.*?)</TD>", re.S | re.I)
_DATE = re.compile(r"[A-Z][a-z]+\s+\d{1,2},\s+\d{4}")
STAGES = {"first reading": "First Reading", "second reading": "Second Reading", "in committee": "Committee of the Whole",
          "committee report": "Committee Report", "third reading": "Third Reading", "royal assent": "Royal Assent"}


def parse_bill_page(html):
    """{number, title, legislature, session, sponsor, stages} or None."""
    m = _HEAD.search(html or "")
    if not m or m.group(3).lower() not in pe.ORDINALS:
        return None
    out = {"number": m.group(1), "title": html_text(m.group(2)), "legislature": int(m.group(4)),
           "session": pe.ORDINALS[m.group(3).lower()], "sponsor": None, "stages": []}
    for left, right in _ROW.findall(html):
        name = html_text(left).strip().rstrip(":").lower()
        if name == "promoted by":
            out["sponsor"] = html_text(re.split(r"<BR", right, flags=re.I)[0]) or None
        elif name in STAGES:
            # several days in committee: the last is the day it was finished
            dates = [d for d in (pe.day_date(x) for x in _DATE.findall(html_text(right))) if d]
            if dates:
                out["stages"].append({"stage": STAGES[name], "date": max(dates), "status": "passed"})
    return out


def store_kept(ctx, wl, folder):
    """Store every kept page. Returns (stored, with text)."""
    with open(os.path.join(folder, "captures.json"), encoding="utf-8") as fh:
        captures = json.load(fh)
    stored = texts = missing = 0
    for leg, sess, number, stamp, url in captures:
        name = "{0}-{1}-{2}".format(leg, sess, number)
        path = os.path.join(folder, name + ".html")
        if not os.path.exists(path):
            missing += 1
            continue
        with open(path, encoding="cp1252", errors="replace") as fh:
            bill = parse_bill_page(fh.read())
        key = ps.bill_key(pe.PROV, leg, sess, number)
        if not bill or (bill["legislature"], bill["session"], bill["number"]) != (leg, sess, str(number)):
            ctx.gap("{0}: the kept page does not name this bill".format(key))
            continue
        body, pdf = None, os.path.join(folder, name + ".pdf")
        if os.path.exists(pdf):
            try:
                with open(pdf, "rb") as fh:
                    body = pdf_text(fh.read())
            except Unreadable as exc:
                ctx.gap("{0}: bill text: {1}".format(key, exc))
        # the PDF must be this bill, not another page served under its name
        if body and not re.search(r"\bBILL\s+N[Oo]\.?\s*{0}\b".format(number), body[:3000], re.I):
            ctx.gap("{0}: the kept text does not print Bill No. {1}; title only".format(key, number))
            body = None
        texts += bool(body)
        res = pc.classify(ctx.tax, wl, pe.PROV, title=bill["title"], texts=[body] if body else [], bill_key=key)
        stages = bill["stages"]
        ps.store_bill(ctx.conn, {
            "bill_key": key, "prov": pe.PROV, "legislature": leg, "session": sess, "number": str(number),
            "title_en": bill["title"], "sponsor": bill["sponsor"], "stages": stages,
            "latest_stage": stages[-1]["stage"] if stages else None,
            "royal_assent": next((s["date"] for s in stages if s["stage"] == "Royal Assent"), None),
            "page_url": CAPTURE.format(stamp, url), "text_read": 1 if body else 0,
            "areas": res.areas, "matched_terms": res.terms, "tier": res.tier, "excerpt": res.excerpt})
        stored += 1
    ctx.conn.commit()
    if missing:
        ctx.log("  pe bills: {0} of {1} captures not in {2} yet".format(missing, len(captures), folder))
    ctx.log("  pe bills: {0} archived page(s) stored, {1} with the text".format(stored, texts))
    return stored, texts
