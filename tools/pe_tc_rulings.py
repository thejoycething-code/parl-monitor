#!/usr/bin/env python3
"""Peru's Tribunal Constitucional: its judgments, from its own jurisprudence
search (22 December 2026, thread "Close and merge more data gaps").

    python3 tools/pe_tc_rulings.py                    # every term (Mini, a few hours)
    python3 tools/pe_tc_rulings.py --terms aborto --max-pages 2 --dry-run
    python3 tools/pe_tc_rulings.py --weekly --budget-seconds 600   # pe-weekly: newest page a term

WHY: pe_rulings held only the Tribunal's press notes (tools/pe_courts.py),
never its judgments, so a ruling the press office did not write up was
missing (the 2009 emergency-contraception judgment 02005-2009-AA, the 1997
sterilisation ruling 00014-1996-AI).

THE SOURCE: jurisprudencia.sedetc.gob.pe, the Tribunal's public search page
(no sign-in, no challenge; the login on that site is for staff only). Its
page calls a JSON service:

    GET https://jurisbackend.sedetc.gob.pe/api/visitor/sentencia/busqueda
        ?search=<words>&page=<n>

a full-text search over the judgments (1996 on), 10 a page, newest first,
each with its file number, judgment number, publication date, chamber,
district, the Tribunal's own 'fundamentos' (the grounds it states, in its
words) and the PDF on www.tc.gob.pe. Probed 22 December 2026 with our
User-Agent (curl's default one is answered 406).

WHAT IS ASKED: every tier-1 term the Spanish taxonomy keeps for Peru (no
'with'/'without' guard), at most MAX_PAGES pages a term. A judgment that
mentions a term in passing (most criminal habeas corpus cases that mention
'aborto' do) is stored but classified on its title and grounds only, never
the full text, so it stays off our ground unless the grounds are ours.

KEY: 'pe-tc:<slug>' (the search's own slug, one per decision). Parties'
names are not stored (private individuals in most cases).

Collect in a lane on the Mini (jobs/pe-tc-rulings-backfill.sh). Re-running
is safe (rows are refreshed). Exit 3: stored what it could, with gaps.
"""

from __future__ import annotations

import argparse
import datetime
import os
import time
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

CC = "pe"
FEED = "pe-tc-rulings"
COURT = "Tribunal Constitucional del Perú"
API = "https://jurisbackend.sedetc.gob.pe/api/visitor/sentencia/busqueda"
SOURCE = "jurisprudencia.sedetc.gob.pe"
TAXONOMY = os.path.join(ROOT, "config", "taxonomy-es.yaml")
MAX_PAGES = 30
WEEKLY_PAGES = 1
THROTTLE_S = 2.0
MIN_TERM = 4


def search_terms(path=TAXONOMY, cc=CC):
    """Tier-1 terms of every area that apply to `cc`, wildcards dropped,
    guarded terms ('with'/'without') left out, sorted."""
    import yaml
    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    out = set()
    for area in (data.get("areas") or {}).values():
        for t in area.get("tier1") or []:
            if isinstance(t, dict):
                if t.get("only") and cc not in t["only"]:
                    continue
                if t.get("with") or t.get("without"):
                    continue
                t = t.get("term")
            t = str(t or "").replace("*", "").strip()
            if len(t) >= MIN_TERM:
                out.add(t)
    return sorted(out)


def url_for(term, page):
    return "{0}?search={1}&page={2}".format(API, urllib.parse.quote(term), page)


def row_from(hit):
    src = (hit or {}).get("_source") or {}
    slug = (src.get("slug") or "").strip()
    exp = (src.get("numero_expediente") or "").strip()
    if not slug and not exp:
        return None
    num = (src.get("numero_sentencia") or "").strip()
    grounds = " ".join(courts.flat(g) for g in src.get("fundamentos") or [] if g)
    head = "Expediente {0}".format(exp) if exp else slug
    if num:
        head += " ({0})".format(num)
    lead = grounds if len(grounds) <= 160 else grounds[:160].rsplit(" ", 1)[0] + "\u2026"
    sala = (src.get("sentencia_sala") or {}).get("nombre")
    return {
        "ruling_key": "pe-tc:" + (slug or exp),
        "court": COURT, "kind": "ruling", "case_no": exp or None,
        "date": (src.get("fecha_publicacion") or "")[:10] or None,
        "title": "{0}: {1}".format(head, lead) if lead else head,
        "summary": grounds or None, "decision": None,
        "formation": sala or None,
        "url": src.get("url_archivo") or None,
        "source": SOURCE,
    }


def pull(conn, client, today, tax, terms, max_pages=MAX_PAGES, log=print, budget=None,
         clock=time.monotonic):
    """Returns (seen, new, ours, gaps). `budget` seconds: stop before the
    next term once spent, recording the terms not asked as a gap."""
    seen, new, ours, gaps = set(), 0, 0, 0
    start = clock()
    for i, term in enumerate(terms):
        if budget is not None and clock() - start >= budget:
            db.record_gap(conn, FEED, "budget spent: {0} of {1} term(s) not asked this run".format(
                len(terms) - i, len(terms)), today)
            conn.commit()
            gaps += 1
            break
        for page in range(1, max_pages + 1):
            try:
                got = client.get_json(url_for(term, page), FEED,
                                      "{0}-p{1}".format(term[:40], page))
            except (FetchError, ValueError) as exc:
                db.record_gap(conn, FEED, "search '{0}' page {1} unreadable: {2}".format(
                    term, page, str(exc)[:120]), today)
                conn.commit()
                gaps += 1
                break
            hits = (got or {}).get("data") or []
            for hit in hits:
                row = row_from(hit)
                if row is None or row["ruling_key"] in seen:
                    continue
                seen.add(row["ruling_key"])
                is_new, areas = courts.upsert(conn, CC, row, tax, today)
                new += is_new
                if courts.on_ground(areas):
                    ours += 1
                    if is_new:
                        log("  [court] {0} {1} {2}: {3}".format(
                            row["date"], row["ruling_key"], areas, row["title"][:70]))
            conn.commit()
            pages = ((got or {}).get("pagination") or {}).get("num_pages") or 0
            if len(hits) < 10 or page >= pages:
                break
    return len(seen), new, ours, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--terms", help="comma-separated terms instead of the taxonomy's")
    ap.add_argument("--max-pages", type=int, default=MAX_PAGES)
    ap.add_argument("--weekly", action="store_true", help="only the newest pages of each term")
    ap.add_argument("--budget-seconds", type=float)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    tax = courts.load_taxonomy(CC)
    terms = [t.strip() for t in args.terms.split(",")] if args.terms else search_terms()
    pages = WEEKLY_PAGES if args.weekly else args.max_pages
    conn = db.init_db(db.connect(":memory:" if args.dry_run else args.db))
    client = HttpClient(raw_dir=args.raw_dir, throttle=THROTTLE_S)
    seen, new, ours, gaps = pull(conn, client, today, tax, terms, max_pages=pages,
                                   budget=args.budget_seconds)
    print("pe-tc-rulings: {0} term(s), {1} judgment(s) listed, {2} new, {3} on our ground{4}.".format(
        len(terms), seen, new, ours, " (dry run, nothing stored)" if args.dry_run else ""))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
