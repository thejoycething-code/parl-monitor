#!/usr/bin/env python3
"""Portugal: bills, and their votes, that the open-data files leave out.

    python3 tools/pt_bill_pages.py --legislature XIV --budget-seconds 3600
    python3 tools/pt_bill_pages.py --legislature XIII --list   # candidates only

Measured 11 December 2026: the Iniciativas files (JSON and XML) of the XIII
and XIV legislatures hold nothing tabled in their first session (the XIV's
Projetos de Lei begin at 506, the XIII's at 298), so no vote of November
2015 to July 2016 or October 2019 to September 2020 was stored: the repeal
of the 2015 abortion laws, same-sex adoption, surrogacy, euthanasia in
February 2020. The Intervencoes file of the same legislature is whole, and
names each debated bill (ActividadesRelacionadas, tipo 'INI': its id and
title); the bill's own page (DetalheIniciativa.aspx?BID=<id>) holds every
phase and vote, with the positions written as the open data writes them.

A page takes the Assembleia's server some 40 seconds, so only bills on our
ground by title are read: those debated, and those a page read lists as
discussed jointly with it. A bill whose page was read is not asked again.

A vote on the page has no id. Its key is derived from what it says
('XIV/-<checksum>', negative, so never an open-data id): the same vote
described on two bills' pages is stored once.
"""

from __future__ import annotations

import argparse
import datetime
import html
import os
import re
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs, db, drain, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402
import pt_chamber  # noqa: E402
import pt_rollcalls as pt  # noqa: E402

PAGE = pt.SITE + "/ActividadeParlamentar/Paginas/DetalheIniciativa.aspx?BID={0}"
TYPES = {"Projeto de Lei": "J", "Proposta de Lei": "P", "Projeto de Resolução": "R",
         "Proposta de Resolução": "S", "Apreciação Parlamentar": "A",
         "Projeto de Deliberação": "D", "Projeto de Revisão Constitucional": "C",
         "Inquérito Parlamentar": "I", "Projeto de Regimento": "G"}
_HEAD = re.compile(r"^(.+?)\s+(\d+)/([IVX]+)(?:/\d+)?$")
_SPAN = re.compile(r'(?is)<span id="([^"]*_(lblTitulo|lblDocumentoTitulo|lblData|lblEvento|'
                   r'lblReuniao|lblResultado|lblDetalhes))"[^>]*>(.*?)</span>')
_PHASE = re.compile(r"_rptFases_ctl(\d+)_")
_VOTE = re.compile(r"_rptVotacoes_ctl(\d+)_")
_AUTHOR = re.compile(r'(?is)_hplAutor"[^>]*href="[^"]*Biografia\.aspx\?BID=(\d+)"[^>]*>([^<]*)</a>')
_JOINT = re.compile(r'(?is)rptDiscussoesConjuntas_ctl\d+_hplTitulo"[^>]*'
                    r'href="[^"]*DetalheIniciativa\.aspx\?BID=(\d+)"[^>]*>([^<]*)</a>')
_PLENARY = re.compile(r"Votação em (\d{4}-\d\d-\d\d) na Reunião Plenária n\.º\s*(\d+)\s*,?\s*(.*)$", re.S)
_COMMITTEE = re.compile(r"Votação na reunião da Comissão n\.º\s*(\d+) em (\d{4}-\d\d-\d\d)\s*,?\s*(.*)$", re.S)


def _plain(markup):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup or "")).replace("\xa0", " ").split())


def joint(page):
    """{bid: title} of the bills the page says were discussed with this one."""
    return {int(b): _plain(t) for b, t in _JOINT.findall(page or "")}


def vote_id(date, meeting, phase, description, result, detail, bid, where):
    """A negative number from the vote's own content. Without a description
    two bills' votes of one day can read alike, so the bill and the place on
    its page are added."""
    said = [date, meeting, phase, result, detail] + ([description] if description else [bid, where])
    return -(zlib.crc32("|".join(str(x or "") for x in said).encode("utf-8")) + 1)


def parse_page(page, bid):
    """The bill as pt_rollcalls.parse_initiative gives one, or None for a page
    that is not a bill's."""
    head = title = None
    phases, votes = {}, {}
    for where, name, markup in _SPAN.findall(page or ""):
        at, kth = _PHASE.search(where), _VOTE.search(where)
        phase, k = at and at.group(1), kth and kth.group(1)
        text = _plain(markup)
        if name == "lblTitulo" and not phase:
            head = head or _HEAD.match(text)
        elif name == "lblDocumentoTitulo" and not phase:
            title = title or text
        elif phase and name in ("lblData", "lblEvento"):
            phases.setdefault(phase, {}).setdefault(name, text)
        elif phase and k:
            votes.setdefault((phase, k), {})[name] = markup if name == "lblDetalhes" else text
    if not head or head.group(1) not in TYPES or not title:
        return None
    desc, number, leg = head.groups()
    events = [phases[p] for p in sorted(phases, key=int)]
    authors = [(int(b), _plain(n)) for b, n in _AUTHOR.findall(page)]
    parties = [(b, (re.search(r"\(([^()]+)\)\s*$", n) or [None, None])[1]) for b, n in authors]
    last = events[-1] if events else {}
    out = {"key": pt.ini_key(leg, TYPES[desc], number), "ini_id": bid, "legislature": leg,
           "type": TYPES[desc], "type_desc": desc, "number": int(number), "title": title,
           "epigraph": None, "authors_gp": sorted({p for _, p in parties if p}),
           "author_other": None, "authors": parties,
           "entered": events[0].get("lblData") if events else None,
           "latest_phase": last.get("lblEvento"), "latest_phase_at": last.get("lblData"),
           "law_published": next((e.get("lblData") for e in events
                                  if e.get("lblEvento") == pt.LAW_PHASE), None),
           "vetoes": sum(e.get("lblEvento") == pt.VETO_PHASE for e in events),
           "text_url": PAGE.format(bid), "divisions": []}
    for (phase, k), v in sorted(votes.items(), key=lambda x: (int(x[0][0]), int(x[0][1]))):
        where = v.get("lblReuniao") or ""
        m, c = _PLENARY.search(where), _COMMITTEE.search(where)
        if m:
            date, meeting, said, kind = m.group(1), m.group(2), m.group(3), "RP"
        elif c:
            date, meeting, said, kind = c.group(2), c.group(1), c.group(3), "CP"
        else:
            continue
        result = v.get("lblResultado") or ""
        detail = re.sub(r"(?i)^(\s*<br\s*/?>)+", "", v.get("lblDetalhes") or "").strip()
        groups, people = pt.parse_detail(html.unescape(detail))
        if kind == "CP" and not detail:
            continue                        # a committee's opinion adopted, no position given
        event = (phases.get(phase) or {}).get("lblEvento")
        n = vote_id(date, meeting, event, said.strip(), result, detail, bid,
                    "{0}.{1}".format(phase, k))
        out["divisions"].append({
            "key": pt.division_key(leg, n), "vote_id": n, "legislature": leg, "date": date,
            "phase": event,
            "description": said.strip() or None, "result": result.split(" por ")[0] or None,
            "unanimous": 1 if "unanimidade" in result else 0, "meeting": meeting,
            "meeting_type": kind, "detail": html.unescape(detail) or None, "absent": [],
            "groups": groups, "people": people})
    return out


def candidates(recs):
    """{bid: title} of every bill the interventions were about."""
    out = {}
    for rec in recs or []:
        for a in rec.get("ActividadesRelacionadas") or []:
            if a.get("tipo") == "INI" and str(a.get("id") or "").isdigit() and a.get("titulo"):
                out.setdefault(int(a["id"]), a["titulo"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--legislature", required=True)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--budget-seconds", type=float, default=3600.0)
    ap.add_argument("--list", action="store_true", help="name the bills that would be read")
    args = ap.parse_args(argv)
    leg, today = args.legislature.upper(), datetime.date.today().isoformat()
    budget = drain.Budget(args.budget_seconds)
    conn = db.init_db(db.connect(args.db))
    client = guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), pt.FEED)
    tax, wl = filt.load_taxonomy(pt.taxonomy_path(), country=pt.TAXONOMY_COUNTRY), pt.empty_watchlist()
    pt.DATASETS.setdefault("interventions", pt_chamber.INTERVENTIONS)
    try:
        found = candidates(pt.fetch_dataset(client, "interventions", leg))
    except (FetchError, ValueError) as exc:
        pt._gap(conn, today, "interventions {0}: {1}".format(leg, str(exc)[:200]))
        conn.commit()
        print("  [gap] interventions {0}: {1}".format(leg, str(exc)[:100]))
        return 1
    held = {i for (i,) in conn.execute("SELECT ini_id FROM pt_initiatives WHERE ini_id IS NOT NULL")}

    def wanted(bid, title):
        return bid not in held and bool(filt.filter_item(tax, wl, title, "", title=title).issue_areas)

    queue = sorted(b for b, t in found.items() if wanted(b, t))
    print("pt-bill-pages: {0}: {1} debated bill(s), {2} on our ground and not held".format(
        leg, len(found), len(queue)))
    if args.list:
        for b in queue:
            print("  {0} {1}".format(b, found[b][:110]))
        return 0
    resolver = pt.Resolver(conn)
    asked, read, votes, gaps, stopped = set(), 0, 0, 0, False
    while queue:
        if budget.exhausted():
            stopped = True
            print("  " + budget.disclose("bill pages", read))
            break
        bid = queue.pop(0)
        asked.add(bid)
        try:
            page = client.get_text(PAGE.format(bid), pt.FEED, "bill-{0}".format(bid), timeout=180)
        except FetchError as exc:
            gaps += 1
            pt._gap(conn, today, "bill page {0}: {1}".format(bid, str(exc)[:160]))
            conn.commit()
            print("  [gap] bill page {0}: {1}".format(bid, str(exc)[:100]))
            if getattr(exc, "host_skipped", False):
                break
            continue
        ini = parse_page(page, bid)
        if not ini:
            gaps += 1
            pt._gap(conn, today, "bill page {0}: no bill on the page".format(bid))
            conn.commit()
            print("  [gap] bill page {0}: no bill on the page".format(bid))
            continue
        for b, t in joint(page).items():
            if b not in asked and b not in queue and wanted(b, t):
                queue.append(b)
        # A bill of another legislature can be discussed jointly; the open
        # data's own row, when there is one, is never replaced.
        if conn.execute("SELECT 1 FROM pt_initiatives WHERE ini_key=?", (ini["key"],)).fetchone():
            continue
        res = pt.classify_initiative(tax, wl, ini)
        pt.store_initiative(conn, ini, res, today)
        for d in ini["divisions"]:
            pt.store_division(conn, d, ini["key"], res.issue_areas, tax, wl, resolver, today)
        conn.commit()
        read += 1
        votes += len(ini["divisions"])
        print("  {0} {1}: {2} vote(s)  {3}".format(bid, ini["key"], len(ini["divisions"]),
                                                  ini["title"][:80]))
    print("pt-bill-pages: {0}: {1} bill page(s) read, {2} vote(s); {3} gap(s){4}".format(
        leg, read, votes, gaps, "; the rest next run" if stopped else ""))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
