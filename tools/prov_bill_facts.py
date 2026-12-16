#!/usr/bin/env python3
"""Stages and sponsors for the stored provincial bills that have none.

    python3 tools/prov_bill_facts.py --prov sk               # the earlier sessions' Progress of Bills
    python3 tools/prov_bill_facts.py --prov ns --budget-seconds 4800
    python3 tools/prov_bill_facts.py --prov sk ns --dry-run  # read and count, store nothing
    python3 tools/prov_bill_facts.py --texts --prov sk nl    # the texts of bills never read
    python3 tools/prov_bill_facts.py --prov nl               # sponsors, from the covers of the bills' texts
    python3 tools/prov_bill_facts.py --prov mb               # dates, from each session's Status of Bills
    python3 tools/prov_bill_facts.py --prov nb on yt         # no fetch: link printed sponsors to members

The weekly reads a bill's dates and sponsor for the current session
(Saskatchewan) or for bills on our ground (Nova Scotia), so the rest of the
store's bills named nobody (15 December 2026: 830 of 867 and 2,070 of 2,192).

SASKATCHEWAN: the bills page links one chart a session. The charts before 2014
print no session, so one is stored only when its first readings fall on that
session's stored sitting days (AGREE of them, at least MIN_CHECKED); no chart
is stored that disagrees with the readings the Minutes gave the store.
NOVA SCOTIA: each bill's own page, one request every two seconds, newest
first; a re-run carries on where the clock stopped.

Only empty fields are filled: a stored stage, sponsor, type, page or date is
never replaced, no bill is removed, and no area is touched. The only bills
added are those recorded votes name by number and title and the store does not
hold (prov_named_bill.add_named: nt, bc, on). The
sponsor is then linked to a member by prov_names.link_sponsors, unique or
nothing.

--texts reads the text of each bill the store holds by its title alone, and
classifies it on that text as the weekly would. Saskatchewan's come from the
Publications Centre by year and number, so the published title must be the
bill's own (same_title). Newfoundland's are the links its bill list gave.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, drain, prov_bill_dates, prov_classify as pc, prov_named_bill, prov_names as pn, prov_store as ps  # noqa: E402
from src.http import HttpClient  # noqa: E402
from src.ingest import prov_bc, prov_mb, prov_nl, prov_ns, prov_pe_bills, prov_qc, prov_sk, prov_ter_bills, prov_yt  # noqa: E402
from src.prov_fetch import Context, Unreadable, pdf_rows, pdf_text  # noqa: E402

SINCE = (26, 3)                 # Saskatchewan's first session in the store (2009-2010)
AGREE, MIN_CHECKED = 0.9, 10
THROTTLE = 2.0
LINK_ONLY = ("nb", "on", "yt")   # nothing fetched: printed sponsors asked of the roster again
READING_ORDER = ("First Reading", "Second Reading", "Third Reading", "Royal Assent")


def fill(conn, key, rec):
    """Fill the empty fields of one stored bill. True when anything changed."""
    cur = conn.execute("SELECT stages, sponsor, sponsor_key, bill_type, is_government, page_url, royal_assent, latest_stage "
                       "FROM prov_bills WHERE bill_key=?", (key,)).fetchone()
    if cur is None:
        return False
    new = {}
    if cur[0] in (None, "", "[]") and rec.get("stages"):
        new["stages"] = json.dumps(rec["stages"])
    for i, col in enumerate(("sponsor", "sponsor_key", "bill_type", "is_government", "page_url", "royal_assent",
                             "latest_stage"), 1):
        if cur[i] in (None, "") and rec.get(col) not in (None, ""):
            new[col] = rec[col]
    if not new:
        return False
    conn.execute("UPDATE prov_bills SET {0} WHERE bill_key=?".format(", ".join(c + "=?" for c in new)),
                 tuple(new.values()) + (key,))
    return True


def agreement(conn, records):
    """(agreeing, checked) of the records' readings against the Minutes'."""
    good = checked = 0
    for r in records:
        read = prov_sk.minutes_readings(conn, r["bill_key"])
        for s in r["stages"]:
            if s["stage"] in read:
                checked += 1
                good += s["date"] in read[s["stage"]]
    return good, checked


def on_sitting_days(conn, code, records):
    """(on a stored sitting day of the session, checked) of the first readings."""
    leg, sess = prov_sk.parse_session(code)
    days = {r[0] for r in conn.execute("SELECT date FROM prov_sittings WHERE prov='sk' AND sitting_key LIKE ?",
                                       ("sk-{0}-{1}-%".format(leg, sess),))}
    # The store's sittings start in 2010, inside the 2009-2010 session.
    first = [s["date"] for r in records for s in r["stages"] if s["stage"] == "First Reading"
             and days and s["date"] >= min(days)]
    return sum(d in days for d in first), len(first)


def sk_records(pages, code, url):
    """(store records, whether the chart prints its session) from either kind."""
    leg, sess = prov_sk.parse_session(code)
    printed, items, _problems = prov_sk.parse_progress(pages)
    if printed:
        if printed != code:
            raise ValueError("the chart prints session {0}".format(printed))
        return [prov_sk.bill_record(it, leg, sess, url)[0] for it in items], True
    out = []
    for b in prov_sk.parse_old_progress(pages):
        stages = [{"stage": s, "date": d, "status": "passed", "division": None} 
                  for s, d in sorted(b["stages"].items(), key=lambda x: (x[1], READING_ORDER.index(x[0])))]
        out.append({"bill_key": ps.bill_key("sk", leg, sess, b["number"]), "sponsor": b["member"] or None,
                    "stages": stages, "royal_assent": b["stages"].get("Royal Assent"),
                    "latest_stage": stages[-1]["stage"] if stages else None, "page_url": url})
    return out, False


def run_sk(ctx):
    charts = prov_sk.older_charts(ctx.text(prov_sk.BILLS_PAGE, "bills-page"))
    if not charts:
        ctx.gap("sk bills page: no earlier session's chart linked")
    filled = 0
    for code in sorted((c for c in charts if prov_sk.parse_session(c) >= SINCE), key=prov_sk.parse_session):
        if ctx.stop():
            break
        raw = ctx.bytes(charts[code], "progress-of-bills-" + code)
        if raw is None:
            continue
        try:
            records, printed = sk_records(pdf_rows(raw), code, charts[code])
        except (Unreadable, ValueError) as exc:
            ctx.gap("sk Progress of Bills {0} {1}: {2}".format(code, charts[code], exc))
            continue
        good, checked = agreement(ctx.conn, records)
        sat, first = on_sitting_days(ctx.conn, code, records)
        if good < AGREE * checked * (checked >= MIN_CHECKED) or (
                not printed and (first < MIN_CHECKED or sat < AGREE * first)):
            ctx.gap("sk Progress of Bills {0}: {1} of {2} readings agree with the Minutes, {3} of {4} first "
                    "readings on a sitting day; nothing stored".format(code, good, checked, sat, first))
            continue
        n = 0 if ctx.dry_run else sum(fill(ctx.conn, r["bill_key"], r) for r in records)
        ctx.conn.commit()
        filled += n
        ctx.log("  sk {0}: {1} bill(s) on the chart, {2} of {3} readings agree with the Minutes, {4} of {5} first "
                "readings on a sitting day, {6} filled".format(code, len(records), good, checked, sat, first, n))
    return filled


def run_ns(ctx):
    rows = ctx.conn.execute(
        "SELECT bill_key, legislature, session, number, page_url FROM prov_bills WHERE prov='ns' "
        "AND COALESCE(stages, '') IN ('', '[]') AND page_url IS NOT NULL "
        "ORDER BY legislature DESC, session DESC, CAST(number AS INTEGER)").fetchall()
    filled = read = 0
    for key, leg, sess, number, url in rows:
        if ctx.stop():
            break
        html = ctx.text(url, "bill-{0}-{1}-{2}".format(leg, sess, number))
        if html is None:
            continue
        read += 1
        page = prov_ns.parse_bill_page(html)
        if not page["stages"]:
            ctx.gap("{0}: no stages parsed from the bill page {1}".format(key, url))
        if not ctx.dry_run:
            page["royal_assent"] = next((s["date"] for s in page["stages"] if s["stage"] == "Royal Assent"), None)
            filled += fill(ctx.conn, key, page)
            if read % 50 == 0:
                ctx.conn.commit()
    ctx.conn.commit()
    ctx.log("  ns: {0} bill(s) lacked stages, {1} page(s) read, {2} filled".format(len(rows), read, filled))
    return filled


_PLAIN = frozenset("the an a act of and to respecting amend amendment for no in be introduced read first time".split())


def same_title(a, b):
    """Whether two printings of a bill's title name the same bill: every word
    that matters of the shorter is in the longer, years included. The Minutes
    cut some titles short; a different bill of the same number shares few."""
    x, y = ({w for w in re.findall(r"[a-z0-9]+", (t or "").lower()) if w not in _PLAIN} for t in (a, b))
    small, large = sorted((x, y), key=len)
    return bool(small) and small <= large


def sk_text(ctx, pubs, record):
    """(url, text) of a Saskatchewan bill, or (None, None)."""
    source = prov_sk.text_source(ctx, pubs, record)
    if source is None:
        return None, None
    if source[1] == "bill":
        first = next(s["date"] for s in record["stages"] if s["stage"] == "First Reading")
        titles = [p["title_en"] for p in pubs.bill(record["number"], first[:4]) if p["product_id"] == source[0]]
        if not any(same_title(record["title_en"], t) for t in titles):
            ctx.gap("{0} {1!r}: the published {2} is titled {3!r}; not read".format(
                record["bill_key"], record["title_en"], source[2], titles))
            return None, None
    return prov_sk.read_text(ctx, source[0], source[2])


def run_nl(ctx):
    """The dates of each Newfoundland bill without any, from its session's
    Progress of Bills; then each sponsor, from the cover of the bill's own text."""
    undated = ctx.conn.execute("SELECT page_url, bill_key, number, title_en FROM prov_bills WHERE prov='nl' AND "
                               "COALESCE(stages, '') IN ('', '[]') AND page_url IS NOT NULL").fetchall()
    dated = 0
    for url in sorted({r[0] for r in undated}):
        if ctx.stop():
            break
        html = ctx.text(url, "progress-of-bills-" + url.rstrip("/").rsplit("/", 1)[-1])
        listed = {(it["number"], it["title"]): it["stages"] for it in prov_nl.parse_bill_list(html, url)}
        for page, key, number, title in undated:
            stages = listed.get((number, title)) if page == url else None
            if stages and not ctx.dry_run:
                dated += fill(ctx.conn, key, {
                    "stages": stages, "latest_stage": stages[-1]["stage"],
                    "royal_assent": next((s["date"] for s in stages if s["stage"] == "Royal Assent"), None)})
    ctx.conn.commit()
    ctx.log("  nl: {0} bill(s) lacked dates, {1} dated from the Progress of Bills".format(len(undated), dated))
    rows = ctx.conn.execute(
        "SELECT bill_key, legislature, session, number, text_url FROM prov_bills WHERE prov='nl' "
        "AND COALESCE(sponsor, '')='' AND text_url IS NOT NULL AND COALESCE(text_read, 0)=1 "
        "ORDER BY legislature DESC, session DESC, CAST(number AS INTEGER)").fetchall()
    filled = read = 0
    for key, leg, sess, number, url in rows:
        if ctx.stop():
            break
        body = prov_nl.bill_text(ctx, url, "billtext-{0}-{1}-{2}".format(leg, sess, number))
        if not body:
            continue
        read += 1
        sponsor = prov_nl.cover_sponsor(body)
        if not sponsor:
            ctx.gap("{0}: no one sponsor on the cover of {1}".format(key, url))
        elif not ctx.dry_run:
            filled += fill(ctx.conn, key, {"sponsor": sponsor})
            if read % 50 == 0:
                ctx.conn.commit()
    ctx.conn.commit()
    ctx.log("  nl: {0} bill(s) lacked a sponsor, {1} text(s) read, {2} filled".format(len(rows), read, filled))
    return filled


def run_bc(ctx):
    """First readings LIMS prints only beside the bill's text (prov_bc.bill_stages)."""
    rows = ctx.conn.execute("SELECT page_url, bill_key, number, title_en FROM prov_bills WHERE prov='bc' AND "
                            "COALESCE(stages, '') IN ('', '[]') AND page_url IS NOT NULL").fetchall()
    filled = 0
    for url in sorted({r[0] for r in rows}):
        if ctx.stop():
            break
        raw = ctx.text(url, "progress-of-bills-" + url.rsplit("/", 1)[-1])
        try:
            bills = json.loads(raw) if raw else []
        except ValueError:
            ctx.gap("bc bills {0}: reply is not JSON".format(url))
            continue
        # The endpoint can answer another session: a bill is the stored one by number AND title.
        listed = {(("M" if b.get("billTypeId") == 2 else "") + str(b.get("billNumber")), (b.get("title") or "").strip()): b
                  for b in bills}
        for page, key, number, title in rows:
            stages = prov_bc.bill_stages(listed.get((number, (title or "").strip()), {})) if page == url else []
            if stages and not ctx.dry_run:
                filled += fill(ctx.conn, key, {"stages": stages, "latest_stage": stages[-1]["stage"]})
    ctx.conn.commit()
    ctx.log("  bc: {0} bill(s) lacked stages, {1} filled".format(len(rows), filled))
    return filled + bc_sponsors(ctx)


def bc_sponsors(ctx):
    """The sponsor each British Columbia bill prints on its own first page
    (prov_bc.first_page_sponsor), for the bills LIMS lists without one. The
    name and key are the member's of that Parliament when exactly one has the
    name. A page in UTF-16 was read as noise before 16 December 2026: its
    text is classified again."""
    rows = ctx.conn.execute("SELECT bill_key, legislature, title_en, text_url FROM prov_bills WHERE prov='bc' AND "
                            "COALESCE(sponsor, '')='' AND text_url IS NOT NULL ORDER BY bill_key").fetchall()
    people = {}
    for name, leg, key in ctx.conn.execute(
            "SELECT DISTINCT m.name, t.legislature, m.member_key FROM prov_members m JOIN prov_member_terms t "
            "ON t.prov=m.prov AND t.member_key=m.member_key WHERE m.prov='bc'"):
        people.setdefault((pn.squash(name), leg), set()).add((name, key))
    tax, wl, named, keyed, unread, again = pc.load_taxonomy(), pc.load_watchlist("bc"), 0, 0, 0, 0
    for n, (key, leg, title, url) in enumerate(rows):
        if ctx.stop():
            ctx.log("  bc: time up; {0} bill(s) wait for the next run".format(len(rows) - n))
            break
        raw = ctx.bytes(url, "billtext-" + key.replace("/", "-"))
        if not raw:
            continue
        wide = raw[:2] in (b"\xff\xfe", b"\xfe\xff")
        page = raw.decode("utf-16" if wide else "utf-8", errors="replace")
        who = prov_bc.first_page_sponsor(page)
        unread += not who
        bare = re.sub(r"\b[A-Z]\.\s*", "", who or "")           # "DAVID R. P. EBY"
        member = people.get((pn.squash(who or ""), leg)) or people.get((pn.squash(bare), leg), set())
        rec = {"sponsor": who.title() if who else None}
        if len(member) == 1:
            rec = dict(zip(("sponsor", "sponsor_key"), next(iter(member))))
            keyed += 1
        if ctx.dry_run:
            continue
        named += fill(ctx.conn, key, rec)
        if wide:
            res = pc.classify(tax, wl, "bc", title=title, texts=[prov_bc.html_text(page)], bill_key=key)
            ctx.conn.execute("UPDATE prov_bills SET areas=?, matched_terms=?, tier=?, excerpt=? WHERE bill_key=?",
                             (json.dumps(res.areas or []), json.dumps(res.terms or []), res.tier, res.excerpt, key))
            again += 1
        if n % 50 == 49:
            ctx.conn.commit()
    ctx.conn.commit()
    ctx.log("  bc: {0} bill(s) lacked a sponsor; {1} named from their first page, {2} of them a member of that Parliament; "
            "{3} print none we can read; {4} text(s) in UTF-16 classified again".format(len(rows), named, keyed, unread, again))
    return named


def run_qc(ctx):
    """Quebec's private bills with no sponsor: the bill itself in place of the
    legislation director's letter read as its text, re-tagged on that text,
    and the sponsor its cover names (prov_qc.cover_sponsor)."""
    rows = ctx.conn.execute(
        "SELECT bill_key, page_url, title_en, title_fr FROM prov_bills WHERE prov='qc' AND COALESCE(sponsor, '')='' "
        "AND page_url IS NOT NULL ORDER BY legislature DESC, session DESC, CAST(number AS INTEGER)").fetchall()
    tax, fr_tax, wl = pc.load_taxonomy(), pc.load_french_taxonomy("qc"), pc.load_watchlist("qc")
    filled = read = ours = 0
    for key, page_url, title_en, title_fr in rows:
        if ctx.stop():
            break
        slug = key.replace("/", "-")
        page = ctx.text(page_url, "bill-" + slug)
        url = prov_qc.parse_bill_page(page)["text_url"] if page else None
        if not url:
            if page:
                ctx.gap("{0}: no bill text linked from {1}".format(key, page_url))
            continue
        raw = ctx.bytes(url, "billtext-" + slug)
        try:
            body = pdf_text(raw) if raw else None
        except Unreadable as exc:
            ctx.gap("{0}: bill text {1}: {2}".format(key, url, exc))
            continue
        if not body:
            continue
        read += 1
        sponsor = prov_qc.cover_sponsor(body)
        if not sponsor:
            ctx.gap("{0}: no one sponsor on the cover of {1}".format(key, url))
        res = pc.classify(tax, wl, "qc", title=title_en, bill_key=key, fr_tax=fr_tax, fr_title=title_fr, fr_texts=[body])
        ours += res.on_our_ground()
        if ctx.dry_run:
            continue
        ctx.conn.execute("UPDATE prov_bills SET text_read=1, text_url=?, areas=?, matched_terms=?, tier=?, excerpt=? "
                         "WHERE bill_key=?", (url, json.dumps(res.areas or []), json.dumps(res.terms or []), res.tier,
                                              res.excerpt, key))
        filled += fill(ctx.conn, key, {"sponsor": sponsor})
        ctx.conn.commit()
    ctx.log("  qc: {0} bill(s) lacked a sponsor, {1} text(s) read, {2} filled, {3} on our ground".format(
        len(rows), read, filled, ours))
    return filled


def run_ter(ctx):
    """Every bill the Northwest Territories or Nunavut lists."""
    if ctx.dry_run:
        return 0
    ctx.tax, wl = pc.load_taxonomy(), pc.load_watchlist(ctx.prov)
    stats = prov_ter_bills.fetch_nt(ctx, wl, every=True) if ctx.prov == "nt" else prov_ter_bills.fetch_nu(ctx, wl)
    return stats["bills"]


def run_pe(ctx):
    """Prince Edward Island's archived bill pages, from our kept copies
    (PE_BILLS_DIR); no copies, nothing to do but link printed sponsors."""
    folder = os.environ.get("PE_BILLS_DIR") or os.path.expanduser("~/runner/ca-pe-bills-wayback")
    if ctx.dry_run or not os.path.exists(os.path.join(folder, "captures.json")):
        return 0
    ctx.tax = pc.load_taxonomy()
    return prov_pe_bills.store_kept(ctx, pc.load_watchlist("pe"), folder)[0]


def run_mb(ctx):
    """The dates of every Manitoba bill, from each session's Status of Bills."""
    listing = ctx.text(prov_mb.BILL_SESSIONS, "bill-sessions")
    pages = prov_mb.session_pages(listing, prov_mb.BILL_SESSIONS, "bills") if listing else {}
    filled = 0
    for leg, sess in ctx.conn.execute("SELECT DISTINCT legislature, session FROM prov_bills WHERE prov='mb' "
                                      "ORDER BY legislature DESC, session DESC").fetchall():
        if ctx.stop():
            break
        url = pages.get((leg, sess))
        if not url:
            ctx.gap("mb bills: session {0}-{1} not on the bills sessions page".format(leg, sess))
            continue
        html = ctx.text(url, "bills-{0}-{1}".format(leg, sess))
        if html and not ctx.dry_run:
            filled += prov_mb.store_status(ctx, leg, sess, html, url)
    return filled


def run_texts(ctx, prov):
    conn, tax, wl = ctx.conn, pc.load_taxonomy(), pc.load_watchlist(prov)
    cur = conn.execute("SELECT * FROM prov_bills WHERE prov=? AND COALESCE(text_read, 0)=0 "
                       "ORDER BY legislature DESC, session DESC, CAST(number AS INTEGER)", (prov,))
    names = [d[0] for d in cur.description]
    rows = [dict(zip(names, r)) for r in cur.fetchall()]
    pubs = prov_sk.Publications(ctx) if prov == "sk" else None
    asked = read = ours = 0
    for rec in rows:
        if ctx.stop():
            break
        rec["stages"] = json.loads(rec["stages"] or "[]")
        if prov == "sk":
            url, body = sk_text(ctx, pubs, rec) if rec["stages"] else (None, None)
            if not body:
                url, body = prov_sk.assembly_text(ctx, rec["legislature"], rec["session"], rec["number"])
        else:
            url = rec["text_url"]
            if not url:
                continue
            body = prov_nl.bill_text(ctx, url, "billtext-{legislature}-{session}-{number}".format(**rec))
        asked += 1
        if not body:
            continue
        read += 1
        res = pc.classify(tax, wl, prov, title=rec["title_en"], texts=[body], bill_key=rec["bill_key"])
        ours += res.on_our_ground()
        if not ctx.dry_run:
            conn.execute("UPDATE prov_bills SET text_read=1, text_url=?, areas=?, matched_terms=?, tier=?, excerpt=? "
                         "WHERE bill_key=?", (url, json.dumps(res.areas or []), json.dumps(res.terms or []), res.tier,
                                              res.excerpt, rec["bill_key"]))
            if read % 25 == 0:
                conn.commit()
    conn.commit()
    ctx.log("  {0} texts: {1} bill(s) unread, {2} asked for, {3} read, {4} on our ground".format(
        prov, len(rows), asked, read, ours))
    return read


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prov", nargs="+", choices=("sk", "ns", "nl", "mb", "bc", "qc", "nt", "nu", "pe") + LINK_ONLY, required=True)
    ap.add_argument("--texts", action="store_true", help="read the texts never read (sk, nl)")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    if args.texts and not set(args.prov) <= {"sk", "nl"}:
        ap.error("--texts reads sk and nl only")
    conn = db.connect(args.db)
    budget = drain.Budget(args.budget_seconds)
    for prov in args.prov:
        ctx = Context(conn, HttpClient(raw_dir=args.raw_dir, throttle=THROTTLE), prov, feed="prov-" + prov, raw_feed="prov-" + prov,
                      budget=budget, dry_run=args.dry_run, log=print)
        if args.texts:
            print("{0}: {1} bill text(s) read".format(prov, run_texts(ctx, prov)))
            continue
        n = {"sk": run_sk, "ns": run_ns, "nl": run_nl, "mb": run_mb, "bc": run_bc, "qc": run_qc, "nt": run_ter, "nu": run_ter, "pe": run_pe}.get(prov, lambda _ctx: 0)(ctx)
        if not args.dry_run:
            if pn.load_same_person(prov):
                ps.merge_reviewed(conn, prov)
            if prov == "yt":
                prov_yt.add_reviewed_members(conn)
            pn.link_sponsors(conn, prov)
            prov_named_bill.relink(conn, prov)
            prov_named_bill.add_named(conn, prov)
            if prov == "on":
                prov_bill_dates.from_decisions(conn)
            conn.commit()
        print("{0}: {1} bill(s) filled".format(prov, n))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
