"""The bills of the Northwest Territories and Nunavut (15 December 2026).

Until now a division there named its bill by number only: no title, date or
text was stored. Both Assemblies publish them openly:

  * NORTHWEST TERRITORIES, /documents-proceedings/bills?page=N: every bill
    since the 19th Assembly (171 on 15 December 2026), newest first, as
    "58 - 20(1)" (number, Assembly, session) with the day each step was
    completed. The bill's own page links its full text (PDF, English and
    French side by side).
  * NUNAVUT, /bills-and-legislation: the current session's bills with every
    date and the text (PDF). The listing names no session, so it is taken
    from the bill's own cover ("SECOND SESSION / SEVENTH LEGISLATIVE
    ASSEMBLY"); a bill whose cover gives none is a gap, never guessed. The
    site's "Passed Bills section" answers 404.

Neither prints a sponsor on these pages. A date is stored as printed, only
for a step the site calls completed.
"""

from __future__ import annotations

import re
from urllib.parse import urljoin

from src import prov_classify as pc, prov_store as ps
from src.ingest import prov_nt as nt
from src.prov_fetch import Unreadable, html_text, pdf_text

NT_LIST = nt.BASE + "/documents-proceedings/bills?page={0}"
NT_MAX_PAGES = 40
NU_LIST = "https://assembly.nu.ca/bills-and-legislation"
ORDINALS = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth")
NU_COLUMNS = (("first-reading", "First Reading"), ("second-reading", "Second Reading"),
              ("reported", "Committee Report"), ("reported-whole", "Committee of the Whole"),
              ("third-reading", "Third Reading"), ("date-of-assent", "Royal Assent"))


def printed_date(text):
    """The ISO date, or None for a year no bill here can have: the Northwest
    Territories' list dates one step 'October 04, 0203'."""
    date = nt.long_date(text)
    return date if date and "1999" <= date[:4] <= "2099" else None


def consistent(stages):
    """(stages to keep, [the dates dropped]). The Northwest Territories' list
    puts some third readings before the first (Bill 63 of 19(2)): of two
    dates that contradict each other neither is stored. The committee's date
    is weighed last, for it is often the day the bill was referred."""
    def clash(group):
        return {s["stage"] for i, s in enumerate(group) for j, o in enumerate(group)
                if (i < j and s["date"] > o["date"]) or (i > j and s["date"] < o["date"])}
    good = [s for s in stages if s["date"]]
    bad = clash([s for s in good if not s["stage"].startswith("Committee")])
    good = [s for s in good if s["stage"] not in bad]
    if clash(good):
        good = [s for s in good if not s["stage"].startswith("Committee")]
    return good, ["{0} {1}".format(s["stage"], s["date"] or "(impossible date)") for s in stages if s not in good]


def parse_nt_list(html):
    """[{number, legislature, session, title, page_url, stages}]"""
    out = []
    for row in re.findall(r"<tr\b.*?</tr>", html or "", re.S):
        num = re.search(r'field-bill-number">\s*(\d+)\s*-\s*(\d+)\((\d+)\)\s*<', row)
        link = re.search(r'<em><a href="(/[^"]+)"[^>]*>(.*?)</a>', row, re.S)
        if not num or not link:
            continue
        done_stages = []
        for name, done in re.findall(r'title="([A-Z][A-Za-z ]+?) - Completed on ([A-Za-z]+ \d{1,2}, \d{4})"', row):
            done_stages.append({"stage": "Royal Assent" if name == "Assent" else name, "date": printed_date(done),
                                "status": "passed"})
        stages, dropped = consistent(done_stages)
        out.append({"number": num.group(1), "legislature": int(num.group(2)), "session": int(num.group(3)),
                    "title": html_text(link.group(2)), "page_url": urljoin(nt.BASE, link.group(1)), "stages": stages,
                    "latest": done_stages[-1]["stage"] if done_stages else None, "dropped": dropped})
    return out


def nt_text_url(html):
    m = re.search(r'field--name-field-bill-full-text.*?href="([^"]+\.pdf)"', html or "", re.S | re.I)
    return urljoin(nt.BASE, m.group(1)) if m else None


def parse_nu_list(html):
    """[{number, title, text_url, stages}]"""
    out = []
    for row in re.findall(r"<tr\b.*?</tr>", html or "", re.S):
        num = re.search(r"<strong>\s*BILL\s+(\d+)\s*<br", row, re.I)
        link = re.search(r'href="([^"]+\.pdf)"[^>]*>(.*?)</a>', row, re.S | re.I)
        if not num or not link:
            continue
        stages = []
        for field, name in NU_COLUMNS:
            cell = re.search(r'views-field-field-' + field + r'">(.*?)</td>', row, re.S)
            date = printed_date(html_text(cell.group(1))) if cell else None
            if date:
                stages.append({"stage": name, "date": date, "status": "passed"})
        out.append({"number": num.group(1), "title": html_text(link.group(2)),
                    "text_url": urljoin(NU_LIST, link.group(1)), "stages": stages})
    return out


def cover_session(text):
    """(7, 2) from a bill's cover, or None."""
    m = re.search(r"\b([A-Z]+)\s+SESSION,?\s+([A-Z]+)\s+LEGISLATIVE\s+ASSEMBLY", (text or "")[:6000])
    words = [w.lower() for w in m.groups()] if m else []
    if len(words) == 2 and all(w in ORDINALS for w in words):
        return ORDINALS.index(words[1]) + 1, ORDINALS.index(words[0]) + 1
    return None


def _text(ctx, url, slug, key):
    raw = ctx.bytes(url, slug)
    try:
        body = pdf_text(raw) if raw else None
    except Unreadable as exc:
        ctx.gap("{0}: bill text {1}: {2}".format(key, url, exc))
        return None
    if raw and len(re.findall(r"[A-Za-z]{3,}", body or "")) < 40:
        ctx.gap("{0}: bill text {1} has no readable text (a scan?)".format(key, url))
        return None
    return body


def _store(ctx, wl, prov, key, it, body):
    res = pc.classify(ctx.tax, wl, prov, title=it["title"], texts=[body] if body else [], bill_key=key)
    stages = it["stages"]
    ps.store_bill(ctx.conn, {
        "bill_key": key, "prov": prov, "legislature": it["legislature"], "session": it["session"],
        "number": it["number"], "title_en": it["title"], "stages": stages,
        "latest_stage": it.get("latest") or (stages[-1]["stage"] if stages else None),
        "royal_assent": next((s["date"] for s in stages if s["stage"] == "Royal Assent"), None),
        "page_url": it["page_url"], "text_url": it.get("text_url"), "text_read": 1 if body else 0,
        "areas": res.areas, "matched_terms": res.terms, "tier": res.tier, "excerpt": res.excerpt})
    return res.on_our_ground()


def _read_already(ctx, key):
    row = ctx.conn.execute("SELECT text_read, text_url FROM prov_bills WHERE bill_key=?", (key,)).fetchone()
    return bool(row and row[0]), (row[1] if row else None)


def fetch_nt(ctx, wl, every=False):
    """The newest Assembly's bills, or every Assembly's (every=True)."""
    items, newest = [], None
    for page in range(NT_MAX_PAGES):
        html = ctx.text(NT_LIST.format(page), "bills-page-{0}".format(page))
        found = parse_nt_list(html)
        if not found:
            if page == 0 and html:
                ctx.gap("nt bills: no bill parsed from {0}".format(NT_LIST.format(0)))
            break
        newest = newest or max(it["legislature"] for it in found)
        keep = [it for it in found if every or it["legislature"] == newest]
        items += keep
        if not keep:
            break
    odd = sum(bool(it["dropped"]) for it in items)
    if odd:
        ctx.log("  nt bills: {0} bill(s) whose printed dates contradict each other; those dates not stored".format(odd))
    texts = ours = 0
    for it in items:
        key = ps.bill_key("nt", it["legislature"], it["session"], it["number"])
        read, url = _read_already(ctx, key)
        body = None
        it["text_url"] = url
        if not read and not ctx.stop():
            it["text_url"] = nt_text_url(ctx.text(it["page_url"], "bill-" + key.replace("/", "-")))
            if it["text_url"]:
                body = _text(ctx, it["text_url"], "billtext-" + key.replace("/", "-"), key)
            else:
                ctx.gap("{0}: no text linked from {1}".format(key, it["page_url"]))
            texts += bool(body)
        ours += bool(_store(ctx, wl, "nt", key, it, body))
        ctx.conn.commit()
    ctx.log("  nt bills: {0} listed, {1} text(s) read".format(len(items), texts))
    return {"bills": len(items), "bill_texts": texts}


def fetch_nu(ctx, wl):
    html = ctx.text(NU_LIST, "bills")
    items = parse_nu_list(html)
    if html and not items:
        ctx.gap("nu bills: no bill parsed from {0}".format(NU_LIST))
    texts = stored = 0
    for it in items:
        known = ctx.conn.execute("SELECT legislature, session FROM prov_bills WHERE prov='nu' AND text_url=? AND text_read=1",
                                 (it["text_url"],)).fetchone()
        body = None
        if known:
            it["legislature"], it["session"] = known
        else:
            if ctx.stop():
                break
            name = "nu bill " + it["number"]
            body = _text(ctx, it["text_url"], "billtext-" + it["text_url"].rsplit("/", 1)[-1][:60], name)
            session = cover_session(body)
            if not session:
                if body:
                    ctx.gap("{0}: the cover of {1} names no session; not stored".format(name, it["text_url"]))
                continue
            it["legislature"], it["session"] = session
            texts += 1
        it["page_url"] = NU_LIST
        _store(ctx, wl, "nu", ps.bill_key("nu", it["legislature"], it["session"], it["number"]), it, body)
        stored += 1
        ctx.conn.commit()
    ctx.log("  nu bills: {0} listed, {1} stored, {2} text(s) read".format(len(items), stored, texts))
    return {"bills": stored, "bill_texts": texts}
