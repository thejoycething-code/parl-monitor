"""Elections for the Canada edition: /ca/elections.html, in the UK page's layout.

28 October 2026: the UK's Elections page (src/elections_page.py) shows what
is coming up, what has just happened and next May at a glance. Canada has no
council layer, so its three sections are:

  1. Coming up: every election with a date to come or a seat waiting for
     one. Federal by-elections called (polling day) and vacant seats not yet
     called (the window Elections Canada says the call must fall in, and the
     earliest polling day), the federal general election and each province's
     and territory's next general election (fixed dates, shown "on or
     before": a dissolution can bring any of them forward), and provincial
     by-elections where config/ca_elections.yaml lists one. A federal seat's
     defending party is its last result (the 45th general election, or a
     by-election since), with the member who won it.
  2. Recent results: federal by-elections since the 28 April 2025 general
     election from Elections Canada's official results (hold or gain against
     the seat's previous result), by-elections held whose official results
     are not out yet, and provincial and territorial general elections of the
     last twelve months (dates only: their results are not collected).
  3. Provinces and territories at a glance: each one's last and next general
     election, the fixed-date rule and statute, and whether the date was
     found on the agency's own page this week.

Everything comes from ca_elections and ca_election_results
(tools/ca_elections.py). Nothing is guessed: a seat with no stored result says
its defending party is not recorded.

AUSTRALIA (29 October 2026, Chris: "Yes, build ... Australia's pages";
src/au_elections.py, tools/pull_au_elections.py, config/au_elections.yaml):

  1. Coming up: the next federal general election, which has no fixed date,
     shown as the LATEST polling day the law allows, step by step from the
     current House's first meeting (au_parliaments, the Handbook's): expiry
     (Constitution s. 28), writs (s. 32), nominations and polling day
     (Commonwealth Electoral Act ss. 156-158); from the dissolution once
     there is one. The half-Senate election's window (s. 13) is a window,
     never a day.
  2. Recent results: House by-elections since the last general election,
     from the AEC's division pages (two-candidate-preferred votes and
     shares), each a hold or gain against the division's winner at that
     general election, matched by division name.
  3. Federal elections at a glance: every general election since 2001, the
     House seats each party won (2004 on: the AEC's members-elected
     downloads; 2001 publishes none), and every by-election since 2005.

Polling days are the Handbook's; an event it does not date shows its year.
Results are the AEC's, CC BY 4.0, credited on the page.

BRAZIL (29 October 2026, Chris: "fill all gaps we can"; src/br_elections.py,
tools/pull_br_elections.py, config/br_elections.yaml): the general elections
of 2018, 2022 and 2026 from the TSE's open-data results files.

  1. Coming up: the 2026 cycle's milestones still ahead (the diplomação, the
     President's and governors' inaugurations under EC 111/2021, the new
     legislature on 1 February), then the 2028 municipal and 2030 general
     elections, their two polling days worked out from the constitutional
     rule (br_tse.polling_days). Congress has no by-elections: the page says so.
  2. Recent results: the latest general election: the President's two rounds
     nationally and by state, the Chamber's 513 seats and the Senate's seats
     filled by party, each state's governor (the run-offs marked).
  3. General elections at a glance: 2018, 2022 and 2026 side by side.

A milestone not read in its text this week (config `checked: false`) says
"check by hand". Results are the TSE's (br_tse.CREDIT), credited on the page.

    write(site_dir, code, name, conn, today) -> [paths]
"""

from __future__ import annotations

import datetime
import os
import re
import unicodedata

from src import elections_page as ep

e = ep.e
GE45 = "2025-04-28"
TERRITORIES = ("yt", "nt", "nu")
OGL = "Contains information licensed under the Open Government Licence – Canada"
# Elections Canada's labels -> the page's ('NDP-New Democratic Party' -> 'NDP')
SHORT = {"NDP-New Democratic Party": "NDP", "People's Party - PPC": "People's Party", "Green Party": "Green Party",
         "Parti Rhinocéros Party": "Rhinoceros Party"}
PARTY_KEY = {"NDP": "NDP", "Green Party": "Green Party", "Liberal": "Liberal", "Conservative": "Conservative",
             "Bloc Québécois": "Bloc Québécois", "Independent": "Independent"}


def _rows(conn, sql, args=()):
    try:
        cur = conn.execute(sql, args)
    except Exception:                                       # noqa: BLE001 - table absent
        return []
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def party(label):
    return SHORT.get(label, label) if label else None


def colour(label):
    from src import ca_5ca_issues
    key = PARTY_KEY.get(party(label) or "")
    got = ca_5ca_issues.PARTY_NAMES["commons"].get(key) if key else None
    return got[2] if got else "#9AA0A6"


def _fold(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def _dash(name):
    """Riding names with the en dash Elections Canada's pages use (its older releases print an em dash)."""
    return (name or "").replace("—", "–")


def _when(iso, year=True):
    return ep._day(iso, year) if iso else ""


# -- data ---------------------------------------------------------------------------

def last_result(conn, number, before):
    """The seat's last winner before `before`: {candidate, party, poll_date, election} or None."""
    if not number:
        return None
    got = _rows(conn, "SELECT candidate, party, poll_date, election, district FROM ca_election_results WHERE district_number = ? "
                      "AND elected = 1 AND poll_date < ? ORDER BY poll_date DESC LIMIT 1", (number, before or "9999"))
    return got[0] if got else None


def _sat_as(conn, winner, district):
    """The caucus the seat's last winner sat in at the end (ca_members), when it is
    not the party they won under: a floor-crosser defends nothing for their old party."""
    if not winner:
        return None
    surname = _fold(winner["candidate"]).split(" ")[-1:]
    for m in _rows(conn, "SELECT name, party, constituency, as_of FROM ca_members"):
        if _fold(m["constituency"]) == _fold(district) and surname and surname[0] in _fold(m["name"]).split():
            if m["party"] and party(m["party"]) != party(winner["party"]) and _fold(m["party"]) != _fold(party(winner["party"])):
                return m["party"] + (" in the House's last record of them ({0})".format(_when((m["as_of"] or "")[:10])) if m.get("as_of") else "")
    return None


def _label(r):
    if r["election"] == "ge45":
        return "the 2025 general election"
    return "the {0} by-election".format(_when(r["poll_date"]))


def coming_up(conn, today):
    """Cards: [{d, sort, kind, slug, area, sub, line, defending, colour, note, src, url, verified}]."""
    t = today.isoformat()
    out = []
    for r in _rows(conn, "SELECT * FROM ca_elections"):
        k = r["kind"]
        if k == "fed-by" and r["status"] in ("vacant", "called"):
            if r["status"] == "called" and (r["poll_date"] or "") < t:
                continue
            last = last_result(conn, r["district_number"], r["vacancy_date"] or r["poll_date"])
            sat = _sat_as(conn, last, last["district"]) if last else None
            note = "{0}, {1}".format(last["candidate"], _label(last)) if last else None
            if sat:
                note += "; sat as {0}".format(sat)
            if r["status"] == "vacant":
                line = "Vacant since {0}.".format(_when(r["vacancy_date"]))
                if r["call_from"] and r["call_by"]:
                    line += " The by-election must be called between {0} and {1}".format(_when(r["call_from"]), _when(r["call_by"]))
                    line += "; the earliest polling day is {0}.".format(_when(r["earliest_poll"])) if r["earliest_poll"] else "."
            else:
                line = "Polling day {0}.".format(_when(r["poll_date"])) + (
                    " Vacant since {0}.".format(_when(r["vacancy_date"])) if r["vacancy_date"] else "")
            out.append({"d": r["poll_date"] if r["status"] == "called" else None,
                        "sort": r["poll_date"] or r["earliest_poll"] or r["call_by"] or "9999",
                        "kind": "Federal by-election", "slug": "fedby", "area": _dash(r["district"]),
                        "sub": r["province"], "line": line, "defending": party(last["party"]) if last else None,
                        "colour": colour(last["party"]) if last else None, "note": note, "src": "Elections Canada",
                        "url": r["url"], "status": r["status"]})
        elif k in ("fed-ge", "prov-ge") and r["poll_date"] and r["poll_date"] >= t:
            fed = k == "fed-ge"
            kind = "Federal general election" if fed else ("Territorial" if r["jurisdiction"] in TERRITORIES else "Provincial") + " general election"
            out.append({"d": r["poll_date"], "sort": r["poll_date"], "kind": kind, "slug": "general" if fed else "prov",
                        "area": "House of Commons, 343 seats" if fed else r["district"], "sub": None,
                        "line": "On or before {0}, fixed by the {1}; an early dissolution can bring it forward.{2}".format(
                            _when(r["poll_date"]), re.sub(r"^The ", "", r["statute"] or "statute"),
                            " The date moves under {0}".format(r["shift"]) if r.get("shift") else ""),
                        "defending": None, "colour": None, "note": None, "src": r["verified"], "url": r["url"], "status": "scheduled",
                        "on_or_before": True})
        elif k == "prov-by" and (r["poll_date"] or "9999") >= t:
            kind = ("Territorial" if r["jurisdiction"] in TERRITORIES else "Provincial") + " by-election"
            out.append({"d": r["poll_date"], "sort": r["poll_date"] or "9999", "kind": kind, "slug": "prov",
                        "area": r["district"], "sub": r["province"], "line": "", "defending": None, "colour": None,
                        "note": None, "src": r["source"] or "", "url": r["url"], "status": r["status"]})
    return sorted(out, key=lambda i: (i["sort"], i["kind"] != "Federal by-election", i["area"]))


def byelection_results(conn, since=GE45):
    """[{d, seat, province, winner, party, colour, share, majority, second, prev, result, url}] newest first."""
    groups = {}
    for r in _rows(conn, "SELECT * FROM ca_election_results WHERE election LIKE 'by-%' AND poll_date > ? "
                         "ORDER BY poll_date, district_number, votes DESC", (since,)):
        groups.setdefault((r["district_number"], r["poll_date"]), []).append(r)
    out = []
    for (num, d), rows in groups.items():
        win = next((r for r in rows if r["elected"]), None)
        if not win:
            continue
        second = rows[1] if len(rows) > 1 else None
        prev = last_result(conn, num, d)
        result = None
        if prev:
            result = "hold" if party(prev["party"]) == party(win["party"]) else "gain"
        out.append({"d": d, "seat": win["district"], "province": win["province"], "winner": win["candidate"],
                    "party": party(win["party"]), "colour": colour(win["party"]), "share": win["share"], "majority": win["majority"],
                    "second": {"party": party(second["party"]), "share": second["share"]} if second else None,
                    "prev": party(prev["party"]) if prev else None, "result": result, "url": win["url"], "official": True})
    have = set(groups)
    for r in _rows(conn, "SELECT * FROM ca_elections WHERE kind = 'fed-by' AND status = 'held' AND poll_date > ?", (since,)):
        if (r["district_number"], r["poll_date"]) in have:
            continue
        prev = last_result(conn, r["district_number"], r["poll_date"])
        out.append({"d": r["poll_date"], "seat": _dash(r["district"]), "province": r["province"], "winner": None, "party": None,
                    "colour": None, "share": None, "majority": None, "second": None,
                    "prev": party(prev["party"]) if prev else None, "result": None, "url": r["url"], "official": False})
    return sorted(out, key=lambda x: (x["d"], x["seat"]), reverse=True)


def generals(conn):
    return sorted(_rows(conn, "SELECT * FROM ca_elections WHERE kind IN ('fed-ge', 'prov-ge')"),
                  key=lambda r: (r["kind"] != "fed-ge", r["district"]))


# -- page ---------------------------------------------------------------------------

def _card(i):
    d = i["d"]
    if d:
        when = '<div class="el-d">{0}<b>{1}</b>{2}</div>'.format(e(_when(d)[-8:-5]), e(d[8:10].lstrip("0")), e(d[:4]))
        cd = '<span class="el-cd" data-cd="{0}">{1}</span>'.format(e(d), e(_when(d)))
        if i.get("on_or_before"):
            cd = '<span class="el-mu">on or before</span> ' + cd
    else:
        when = '<div class="el-d">Date<b>?</b>to set</div>'
        cd = '<span class="el-cd past">not yet called</span>'
    meta = ""
    if i["slug"] == "fedby":
        meta = '<span>Defending: {0}{1}</span>'.format(ep._party_chip(i["defending"], i["colour"]),
                                                      ' <span class="el-mu">({0})</span>'.format(e(i["note"])) if i["note"] else "")
    link = ' · <a href="{0}" target="_blank" rel="noopener">source ↗</a>'.format(e(i["url"])) if i.get("url") else ""
    return ('<div class="el-c" data-k="{0}" style="border-left-color:{1}">{2}<div><div class="k">{3}</div><div class="t">{4}</div>'
            '{5}{6}<div class="m">{7}{8}<span class="el-mu">{9}{10}</span></div></div></div>').format(
        i["slug"], e(i["colour"] or "transparent"), when, e(i["kind"]), e(i["area"]),
        '<div class="w">{0}</div>'.format(e(i["sub"])) if i.get("sub") else "",
        '<div class="w">{0}</div>'.format(e(i["line"])) if i.get("line") else "", cd, meta, e(i["src"]), link)


def page_html(conn, name, today):
    from src import brand
    t = today.isoformat()
    cards = coming_up(conn, today)
    results = byelection_results(conn)
    gens = generals(conn)
    vacant = [i for i in cards if i["slug"] == "fedby" and i["status"] == "vacant"]
    dated = [i for i in cards if i["d"]]
    nxt = dated[0] if dated else None
    year_on = (today + datetime.timedelta(days=365)).isoformat()
    soon = [g for g in gens if g["kind"] == "prov-ge" and t <= (g["poll_date"] or "") <= year_on]
    recent_ge = [g for g in gens if g["last_date"] and (today - datetime.timedelta(days=365)).isoformat() <= g["last_date"] <= t]
    seen = max([r.get("last_seen") or "" for r in _rows(conn, "SELECT last_seen FROM ca_elections")] or [""])

    kpis = ('<div class="el-kpis">'
            '<div><b>{0}</b><span>{1}</span></div><div><b>{2}</b><span>Commons seats vacant, by-election not yet called</span></div>'
            '<div><b>{3}</b><span>federal by-elections since the April 2025 general election</span></div>'
            '<div><b>{4}</b><span>provincial and territorial general elections due in the next 12 months</span></div></div>').format(
        e(_when(nxt["d"], False)) if nxt else "None", ("next poll: " + e(nxt["area"])) if nxt else "no poll in the store",
        len(vacant), len(results), len(soon))

    kinds = [("", "All"), ("fedby", "Federal by-elections"), ("general", "Federal general election"), ("prov", "Provinces and territories")]
    present = {i["slug"] for i in cards}
    sec1 = ('<section class="el-sec" id="coming-up"><h2>Coming up</h2><p class="el-lede">Every election with a date to come, and every '
            'Commons seat waiting for one, soonest first (a vacant seat by its earliest possible polling day). The countdown is worked out '
            'in your browser. A seat\'s defending party is its last result. Fixed dates are "on or before": every Canadian '
            'fixed-date law leaves an early dissolution open.</p>'
            '<div class="el-bar"><div class="el-seg" id="el-upseg">' + "".join(
                '<button data-v="{0}" class="{1}">{2}</button>'.format(k, "on" if not k else "", e(lab)) for k, lab in kinds if not k or k in present) +
            '</div><span class="el-mu" style="font-size:.8rem">{0} listed</span></div>'.format(len(cards)) +
            ('<div class="el-list" id="el-up">' + "".join(_card(i) for i in cards) + '</div>' if cards else
             '<p class="el-empty">No election with a date to come is in the store yet: tools/ca_elections.py fills it.</p>') + '</section>')

    if results:
        rows = "".join(
            '<tr><td>{0}</td><td><b>{1}</b><br><span class="el-mu">{2}</span></td><td>{3}</td><td class="n">{4}</td><td class="n">{5}</td>'
            '<td>{6}</td><td>{7}</td><td><a href="{8}" target="_blank" rel="noopener">{9} ↗</a></td></tr>'.format(
                e(_when(r["d"])), e(r["seat"]), e(r["province"] or ""),
                '<span class="el-chip"><i style="background:{0}"></i>{1}</span><br><span class="el-mu">{2}</span>'.format(
                    e(r["colour"]), e(r["party"]), e(r["winner"])) if r["official"] else
                '<span class="el-mu">official results not yet published</span>',
                "{0:.1f}%".format(r["share"]) if r["share"] is not None else "", "{0:,}".format(r["majority"]) if r["majority"] else "",
                ('<span class="el-tag {0}">{0}</span>'.format(r["result"]) + (' <span class="el-mu">from {0}</span>'.format(e(r["prev"]))
                                                                              if r["result"] == "gain" else "")) if r["result"] else
                ('<span class="el-mu">held by {0}</span>'.format(e(r["prev"])) if r["prev"] and not r["official"] else ""),
                '{0} <span class="el-mu">{1}</span>'.format(e(r["second"]["party"]), "{0:.1f}%".format(r["second"]["share"])
                                                           if r["second"]["share"] is not None else "") if r["second"] else "",
                e(r["url"]), "results" if r["official"] else "by-election") for r in results)
        fed = ('<div class="el-wrap"><table class="el"><tr><th>Polling day</th><th>Seat</th><th>Winner</th><th class="n">Share</th>'
               '<th class="n">Majority</th><th>Result</th><th>Runner-up</th><th></th></tr>' + rows + '</table></div>')
    else:
        fed = '<p class="el-empty">No federal by-election since the 2025 general election is in the store.</p>'
    if recent_ge:
        prov = ('<div class="el-wrap"><table class="el" style="min-width:0"><tr><th>Polling day</th><th>Province or territory</th><th>Agency</th></tr>' +
                "".join('<tr><td>{0}</td><td>{1}</td><td>{2}</td></tr>'.format(
                    e(_when(g["last_date"])), e(g["district"]),
                    '<a href="{0}" target="_blank" rel="noopener">{1} ↗</a>'.format(e(g["url"]), e(g["source"])) if g["url"] else e(g["source"] or ""))
                        for g in sorted(recent_ge, key=lambda g: g["last_date"], reverse=True)) +
                '</table></div><p class="el-mu" style="font-size:.78rem;margin:.4rem 0 0">Dates from config/ca_elections.yaml; the '
                'provinces\' results are not collected.</p>')
    else:
        prov = '<p class="el-empty">No provincial or territorial general election in the last twelve months.</p>'
    sec2 = ('<section class="el-sec" id="results"><h2>Recent results</h2><p class="el-lede">Federal by-elections since the 28 April 2025 '
            'general election, from Elections Canada\'s official results; hold or gain is against the seat\'s previous result. '
            'Provincial and territorial general elections of the last twelve months.</p>'
            '<h3>Federal by-elections</h3>' + fed + '<h3>Provincial and territorial general elections</h3>' + prov + '</section>')

    if gens:
        rows = "".join(
            '<tr><td><b>{0}</b></td><td>{1}</td><td>{2}</td><td>{3}</td><td>{4}</td><td class="el-mu">{5}</td></tr>'.format(
                e("Canada (federal)" if g["kind"] == "fed-ge" else g["district"]), e(_when(g["last_date"])),
                ('<span class="el-mu">on or before</span> ' + e(_when(g["poll_date"])) if g["poll_date"] else "") +
                ('<br><span class="el-mu" style="font-size:.76rem">Moves under {0}</span>'.format(e(g["shift"])) if g.get("shift") else ""),
                e(g["statute"] or ""), e(g["source"] or ""), e(g["verified"] or "")) for g in gens)
        sec3 = ('<section class="el-sec" id="glance"><h2>Provinces and territories at a glance</h2><p class="el-lede">Each general '
                'election\'s fixed date, from its statute (kept by hand in config/ca_elections.yaml), and whether the date was found on '
                'the agency\'s own page when it was last read. Each rule was read in the official consolidated statute on 28 October 2026 '
                'where the statute site could be read; "check by hand" marks a date neither the statute nor the agency could confirm, and why.</p><div class="el-wrap"><table class="el"><tr><th>Jurisdiction</th><th>Last general election</th>'
                '<th>Next</th><th>Statute</th><th>Agency</th><th>Checked</th></tr>' + rows + '</table></div></section>')
    else:
        sec3 = ""

    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Elections · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + ep.CSS +
            "</style></head><body>" +
            brand.header("Elections · " + e(name) + " · as of " + e(_when(t)), "Elections") + kpis +
            '<nav class="el-nav"><a href="#coming-up">Coming up</a><a href="#results">Recent results</a>'
            '<a href="#glance">Provinces and territories at a glance</a></nav>' + sec1 + sec2 + sec3 +
            '<p class="el-foot">Sources: federal vacancies and by-elections from Elections Canada\'s '
            '<a href="https://www.elections.ca/content.aspx?section=med&amp;dir=pre&amp;document=index&amp;lang=e" target="_blank" rel="noopener">news '
            'releases</a> and <a href="https://www.elections.ca/content.aspx?section=ele&amp;document=index&amp;lang=e" target="_blank" rel="noopener">'
            'elections index</a>{0}; results from Elections Canada\'s <a href="https://www.elections.ca/content.aspx?section=res&amp;dir=rep/off&amp;'
            'document=index&amp;lang=e" target="_blank" rel="noopener">official voting results</a>. {1}. General election dates are each '
            'statute\'s fixed date, checked against the agency\'s page where its robots.txt allows. Party colours are the site\'s own.</p>'.format(
                ", read " + e(_when(seen[:10])) if seen else "", e(OGL)) +
            "<script>" + ep.JS + "</script></body></html>")


# -- Australia ------------------------------------------------------------------------

def au_party(label):
    """(colour, short, full) for an AEC party label (src/au_parties.py)."""
    from src import au_parties
    return au_parties.info(label)


def _au_chip(label):
    if not label:
        return '<span class="el-mu">not recorded</span>'
    colour, short, full = au_party(label)
    return '<span class="el-chip" title="{0}"><i style="background:{1}"></i>{2}</span>'.format(e(full), e(colour), e(short))


def au_general_results(conn):
    """[{event_id, year, poll_date, url, seats: [(full party, n)], total, read}] newest first."""
    out = []
    for g in _rows(conn, "SELECT * FROM au_elections WHERE kind = 'ge' ORDER BY year DESC"):
        seats = {}
        for r in _rows(conn, "SELECT party FROM au_election_results WHERE event_id = ? AND elected = 1", (g["event_id"],)):
            full = au_party(r["party"])[2] or "not recorded"
            seats[full] = seats.get(full, 0) + 1
        out.append({"event_id": g["event_id"], "year": g["year"], "poll_date": g["poll_date"], "url": g["url"],
                    "seats": sorted(seats.items(), key=lambda kv: (-kv[1], kv[0])), "total": sum(seats.values()),
                    "read": g["results_read"], "source": g["results_source"]})
    return out


def au_previous(conn, division, before):
    """The division's winner at the last general election before `before`: {candidate, party, year} or None."""
    got = _rows(conn, "SELECT r.candidate, r.party, g.year, g.poll_date FROM au_election_results r JOIN au_elections g "
                      "ON g.event_id = r.event_id WHERE g.kind = 'ge' AND r.elected = 1 AND lower(r.division) = lower(?) "
                      "AND COALESCE(g.poll_date, g.year || '-12-31') < ? ORDER BY g.year DESC LIMIT 1",
                (division or "", before or "9999"))
    return got[0] if got else None


def _hold_or_gain(prev, win):
    if not (prev and win and prev["party"] and win["party"]):
        return None
    a, b = au_party(prev["party"])[2], au_party(win["party"])[2]
    if a != b:
        return "gain"
    if a == "Independent":                                   # two independents are two people
        return "hold" if _fold(prev["candidate"]).split()[-1:] == _fold(win["candidate"]).split()[-1:] else "gain"
    return "hold"


def au_byelections(conn):
    """[{event_id, d, year, seat, state, winner, party, share, second, prev, result, url, source}] newest first."""
    out = []
    for b in _rows(conn, "SELECT * FROM au_elections WHERE kind = 'by'"):
        rows = sorted(_rows(conn, "SELECT * FROM au_election_results WHERE event_id = ?", (b["event_id"],)),
                      key=lambda r: (-(r["elected"] or 0), -(r["votes"] or 0)))
        win = rows[0] if rows and rows[0]["elected"] else None
        second = rows[1] if win and len(rows) > 1 else None
        prev = au_previous(conn, b["division"], b["poll_date"] or "{0}-12-31".format(b["year"]))
        out.append({"event_id": b["event_id"], "d": b["poll_date"], "year": b["year"], "seat": b["division"],
                    "state": (win or {}).get("state"), "winner": win["candidate"] if win else _handbook_name(b["winner"]),
                    "party": win["party"] if win else None, "share": win["share"] if win else None,
                    "second": second, "prev": prev, "result": _hold_or_gain(prev, win), "url": b["url"],
                    "source": b["results_source"]})
    return sorted(out, key=lambda x: (x["d"] or str(x["year"]), x["seat"] or ""), reverse=True)


def _handbook_name(display):
    """'FARLEY, David' -> 'David Farley' (the Handbook's name, when the AEC's is not read)."""
    if not display:
        return None
    surname, _, rest = display.partition(",")
    rest = re.sub(r"\b(the\s+)?(Hon\.?|Dr|AM|OAM|AO)\b\.?", " ", rest)
    known = re.search(r"\(([^)]+)\)", rest)
    first = known.group(1) if known else (rest.split() or [""])[0]
    last = re.sub(r"[A-Z]{2,}", lambda m: m.group(0)[0] + m.group(0)[1:].lower(), surname.strip())
    return " ".join(x for x in (first, last) if x)


def au_page_html(conn, name, today):
    from src import au_elections as ae, brand
    rules = ae.load_rules()
    t = today.isoformat()
    parl = (_rows(conn, "SELECT * FROM au_parliaments WHERE ended IS NULL OR ended = '' ORDER BY parliament DESC LIMIT 1")
            or [None])[0]
    latest = ae.latest_general(parl["opening"], parl["dissolution"], rules) if parl else None
    s_from, s_to = ae.half_senate_window(rules)
    gens = au_general_results(conn)
    byes = au_byelections(conn)
    last_ge = next((g for g in gens if g["poll_date"] and g["poll_date"] <= t), None)
    since = [b for b in byes if last_ge and b["d"] and b["d"] > last_ge["poll_date"]]
    seen = max([r.get("last_seen") or "" for r in _rows(conn, "SELECT last_seen FROM au_elections")] or [""])
    h = rules["house"]

    kpis = ('<div class="el-kpis"><div><b>{0}</b><span>latest possible House polling day</span></div>'
            '<div><b>{1}</b><span>House by-elections since the {2} general election</span></div>'
            '<div><b>{3}</b><span>House seats at the {2} general election</span></div>'
            '<div><b>{4}</b><span>half-Senate election window opens</span></div></div>').format(
        e(_when(latest["poll"].isoformat(), False) + " " + str(latest["poll"].year)) if latest else "Not known",
        len(since), e(str(last_ge["year"]) if last_ge else ""), last_ge["total"] if last_ge and last_ge["total"] else "–",
        e(_when(s_from.isoformat())))

    if latest:
        p = latest["poll"].isoformat()
        steps = ([("The House first met", parl["opening"], ""),
                  ("It expires", latest["expiry"].isoformat(), h["term_basis"])] if latest["start_kind"] == "expiry" else
                 [("The House was dissolved", parl["dissolution"], "")]) + [
            ("Writs issued by", latest["writs_by"].isoformat(), h["writs_basis"]),
            ("Nominations close by", latest["nominations_by"].isoformat(), h["nomination_basis"]),
            ("Polling day no later than", latest["polling_by"].isoformat(), h["polling_basis"])]
        line = ('No date is fixed: the Governor-General may dissolve the House early. The latest polling day the law '
                'allows is <b>Saturday {0}</b>, worked out as follows.').format(e(_when(p)))
        house = ('<div class="el-c" data-k="general" style="border-left-color:transparent"><div class="el-d">{0}<b>{1}</b>{2}</div>'
                 '<div><div class="k">Federal general election</div><div class="t">House of Representatives{3}</div>'
                 '<div class="w">{4}</div><ol class="el-mu" style="font-size:.8rem;margin:.3rem 0 .2rem 1.1rem;padding:0">{5}</ol>'
                 '<div class="m"><span class="el-mu">on or before</span> <span class="el-cd" data-cd="{6}">{7}</span>'
                 '<span class="el-mu">the {8}\'s first meeting: the Parliamentary Handbook · rules: '
                 '<a href="{9}" target="_blank" rel="noopener">Constitution ↗</a>, <a href="{10}" target="_blank" rel="noopener">'
                 'Commonwealth Electoral Act 1918 ↗</a></span></div></div></div>').format(
            e(_when(p)[-8:-5]), e(p[8:10].lstrip("0")), e(p[:4]),
            ", {0} seats".format(last_ge["total"]) if last_ge and last_ge["total"] else "", line,
            "".join('<li>{0} {1}{2}</li>'.format(e(lab), e(_when(d)), " <span>({0})</span>".format(e(why)) if why else "")
                    for lab, d, why in steps),
            e(p), e(_when(p)), e(parl["name"] or "current Parliament"), e(h["constitution_url"]), e(h["statute_url"]))
    else:
        house = '<p class="el-empty">The current Parliament\'s first meeting is not in the store (tools/au_schedule.py reads it).</p>'
    senate = ('<div class="el-c" data-k="general" style="border-left-color:transparent"><div class="el-d">Window<b>·</b>{0}</div>'
              '<div><div class="k">Half-Senate election</div><div class="t">The state senators whose places fall vacant on {1}</div>'
              '<div class="w">Between {2} and {3}. {4}. A window the law fixes, not a day; it can be held with the House election '
              'or apart from it.</div></div></div>').format(
        e(str(s_to.year)), e(_when(rules["senate"]["places_vacant"])), e(_when(s_from.isoformat())), e(_when(s_to.isoformat())),
        e(rules["senate"]["basis"]))
    sec1 = ('<section class="el-sec" id="coming-up"><h2>Coming up</h2><p class="el-lede">Australia has no fixed election date. '
            'The House election is shown on or before the latest day the law allows, worked out from the current House\'s first '
            'meeting; the half-Senate election by its window. A House by-election appears here once the AEC\'s Tally Room lists '
            'it; vacancies are announced on aph.gov.au, which refuses our collectors, so a vacancy not yet called is not shown.</p>'
            '<div class="el-list" id="el-up">' + house + senate + '</div></section>')

    def by_rows(items):
        return "".join(
            '<tr><td>{0}</td><td><b>{1}</b><br><span class="el-mu">{2}</span></td><td>{3}<br><span class="el-mu">{4}</span></td>'
            '<td class="n">{5}</td><td>{6}</td><td>{7}</td><td><a href="{8}" target="_blank" rel="noopener">AEC ↗</a></td></tr>'.format(
                e(_when(b["d"])) if b["d"] else e(str(b["year"])) + ' <span class="el-mu">(no date in the Handbook)</span>',
                e(b["seat"]), e(b["state"] or ""), _au_chip(b["party"]) if b["party"] else
                '<span class="el-mu">party not read</span>', e(b["winner"] or ""),
                "{0:.1f}%".format(b["share"]) if b["share"] is not None else "",
                ('<span class="el-tag {0}">{0}</span>'.format(b["result"]) + (
                    ' <span class="el-mu">from {0}</span>'.format(e(au_party(b["prev"]["party"])[1]))
                    if b["result"] == "gain" else "")) if b["result"] else "",
                '{0} {1}'.format(_au_chip(b["second"]["party"]), '<span class="el-mu">{0:.1f}%</span>'.format(b["second"]["share"])
                                 if b["second"]["share"] is not None else "") if b["second"] else "", e(b["url"]))
            for b in items)
    head = ('<div class="el-wrap"><table class="el"><tr><th>Polling day</th><th>Division</th><th>Winner</th><th class="n">TCP</th>'
            '<th>Result</th><th>Runner-up</th><th></th></tr>')
    rec = (head + by_rows(since) + '</table></div>') if since else \
        '<p class="el-empty">No House by-election since the {0} general election is in the store.</p>'.format(
            e(str(last_ge["year"])) if last_ge else "last")
    ge_line = ""
    if last_ge and last_ge["seats"]:
        ge_line = ('<h3>The {0} general election ({1})</h3><p class="el-lede">House seats won, {2} in all, from the AEC\'s '
                   'members elected: {3}.</p>').format(
            e(str(last_ge["year"])), e(_when(last_ge["poll_date"])), last_ge["total"],
            ", ".join("{0} {1}".format(_au_chip(p), n) for p, n in last_ge["seats"]))
    sec2 = ('<section class="el-sec" id="results"><h2>Recent results</h2><p class="el-lede">House by-elections since the last '
            'general election, from the AEC\'s division pages: the two-candidate-preferred count (TCP), and a hold or gain '
            'against the division\'s winner at that general election, matched by division name.</p>'
            '<h3>By-elections</h3>' + rec + ge_line + '</section>')

    if gens:
        grow = "".join(
            '<tr><td><b>{0}</b></td><td>{1}</td><td>{2}</td><td><a href="{3}" target="_blank" rel="noopener">AEC ↗</a></td></tr>'.format(
                e(str(g["year"])), e(_when(g["poll_date"])) if g["poll_date"] else '<span class="el-mu">no date in the Handbook</span>',
                (", ".join("{0} {1}".format(_au_chip(p), n) for p, n in g["seats"]) + ' <span class="el-mu">({0} seats)</span>'.format(
                    g["total"])) if g["seats"] else '<span class="el-mu">{0}</span>'.format(
                    "no CSV downloads for this election" if g["year"] < ae.FIRST_CSV_YEAR else "results not read yet"),
                e(g["url"])) for g in gens)
        older = [b for b in byes if b not in since]
        sec3 = ('<section class="el-sec" id="glance"><h2>Federal elections at a glance</h2><p class="el-lede">Every federal general '
                'election in the AEC\'s Tally Room, with the House seats each party won (the AEC\'s members elected; the Liberal '
                'National Party of Queensland is counted as itself), and every House by-election since 2005. Before 2017 the AEC\'s '
                'by-election downloads give the winner and party but not the full count, so no share is shown.</p>'
                '<h3>General elections</h3><div class="el-wrap"><table class="el"><tr><th>Election</th><th>Polling day</th>'
                '<th>House seats won</th><th></th></tr>' + grow + '</table></div>'
                '<h3>By-elections</h3>' + ((head + by_rows(older) + '</table></div>') if older else
                                           '<p class="el-empty">No earlier by-election in the store.</p>') + '</section>')
    else:
        sec3 = ""
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Elections · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + ep.CSS +
            "</style></head><body>" +
            brand.header("Elections · " + e(name) + " · as of " + e(_when(t)), "Elections") + kpis +
            '<nav class="el-nav"><a href="#coming-up">Coming up</a><a href="#results">Recent results</a>'
            '<a href="#glance">Federal elections at a glance</a></nav>' + sec1 + sec2 + sec3 +
            '<p class="el-foot">Results: the Australian Electoral Commission\'s <a href="{0}" target="_blank" rel="noopener">Tally '
            'Room</a>{1}, {2}, under the {3}. Polling days and the House\'s first meeting: the Parliamentary Handbook '
            '(handbookapi.aph.gov.au). The latest possible polling day is the law\'s rules applied to those dates '
            '(config/au_elections.yaml), not a forecast. Party colours are the site\'s own.</p>'.format(
                e(rules["results_url"]), ", read " + e(_when(seen[:10])) if seen else "", e(rules["credit"]), e(rules["licence"])) +
            "<script>" + ep.JS + "</script></body></html>")


# -- Brazil -----------------------------------------------------------------------------

_LOWER = {"de", "da", "do", "das", "dos", "e", "d"}


def br_name(name):
    """'FLAVIO BOLSONARO' -> 'Flavio Bolsonaro' (the TSE prints ballot names in
    capitals); a three-letter initialism stays as it is ('JHC', 'ACM Neto')."""
    out = []
    for i, w in enumerate((name or "").split()):
        low = w.lower()
        if len(w) == 3 and w.isalpha() and sum(c in "aeiouáéíóúâêôãõ" for c in low) <= 1:
            out.append(w)
        else:
            out.append(low if (low in _LOWER and i) else low[:1].upper() + low[1:])
    return " ".join(out)


def _br_chip(sigla, n=None):
    from src import br_parties
    colour, short, full = br_parties.info(sigla)
    return '<span class="el-chip" title="{0}"><i style="background:{1}"></i>{2}{3}</span>'.format(
        e(full), e(colour), e(short or "?"), " <b>{0}</b>".format(n) if n is not None else "")


def _pct(v, of):
    return "{0:.1f}%".format(100.0 * v / of) if v is not None and of else ""


def br_coming_up(rules, today):
    """Cards: [{d, d2, title, what, basis, checked, kind}] soonest first, past milestones dropped."""
    from src import br_tse
    t = today.isoformat()
    out = []
    for m in rules.get("milestones_2026") or []:
        d = str(m["date"]) if m.get("date") else None
        if (d and d < t) or (not d and today.year > int(rules.get("current") or today.year)):
            continue                                         # past (an undated one, once its year is out)
        out.append({"d": d, "when": m.get("when"), "title": m["title"], "what": "", "basis": m.get("basis") or "",
                    "checked": m.get("checked"), "kind": "The 2026 cycle"})
    for n in rules.get("next") or []:
        first, second = br_tse.polling_days(int(n["year"]))
        if first.isoformat() < t:
            continue
        out.append({"d": first.isoformat(), "d2": second.isoformat(), "title": "{0} {1}".format(n["title"], n["year"]),
                    "what": n.get("what") or "", "basis": rules["basis"]["general"], "checked": True,
                    "kind": "Municipal" if n["kind"] == "municipal" else "General"})
    return sorted(out, key=lambda c: (c["d"] or "{0}-12-15".format(rules.get("current") or today.year), c["title"]))


def _br_card(c):
    d = c["d"]
    if d:
        when = '<div class="el-d">{0}<b>{1}</b>{2}</div>'.format(e(_when(d)[-8:-5]), e(d[8:10].lstrip("0")), e(d[:4]))
        cd = '<span class="el-cd" data-cd="{0}">{1}</span>'.format(e(d), e(_when(d)))
    else:
        when = '<div class="el-d">Date<b>?</b>to confirm</div>'
        cd = '<span class="el-cd past">{0}</span>'.format(e(c.get("when") or "date not confirmed"))
    second = ('<span class="el-mu">second round, where needed: {0}</span>'.format(e(_when(c["d2"])))
              if c.get("d2") else "")
    check = '' if c.get("checked") else ' <span class="el-tag">check by hand</span>'
    return ('<div class="el-c" data-k="{0}" style="border-left-color:transparent">{1}<div><div class="k">{2}</div>'
            '<div class="t">{3}{4}</div>{5}<div class="m">{6}{7}<span class="el-mu">{8}</span></div></div></div>').format(
        "general", when, e(c["kind"]), e(c["title"]), check,
        '<div class="w">{0}</div>'.format(e(c["what"])) if c["what"] else "", cd, second, e(c["basis"]))


def br_page_html(conn, name, today):
    from src import br_elections as be, br_tse, brand
    rules = be.load_config()
    t = today.isoformat()
    years = be.years(conn)
    latest = max(years) if years else None
    cards = br_coming_up(rules, today)
    seen = max([r.get("last_seen") or "" for r in _rows(conn, "SELECT last_seen FROM br_elections")] or [""])

    def pres(year, rnd):
        cands = be.candidates(conn, year, rnd, "president", "BR")
        tot = be.total(conn, year, rnd, "president")
        return cands, sum(c["votes"] or 0 for c in cands), tot

    # -- KPIs
    k_pres = k_ch = k_turn = "–"
    sub_pres = "President elected"
    if latest:
        c2, v2, tot2 = pres(latest, 2)
        c1, v1, tot1 = pres(latest, 1)
        win = next((c for c in c2 + c1 if c["elected"] == 1), None)
        if win:
            k_pres = br_name(win["candidate"])
            sub_pres = "President elected {0} ({1}, {2} of the valid votes{3})".format(
                latest, win["party"], _pct(win["votes"], v2 if win in c2 else v1), " in the second round" if win in c2 else "")
        ch = be.seats_by_party(conn, latest, "federal_deputy")
        if ch:
            k_ch = "{0} {1}".format(ch[0][0], ch[0][1])
        tot = tot2 or tot1
        if tot and tot.get("electorate"):
            k_turn = _pct(tot["turnout"], tot["electorate"])
    nxt = next((c for c in cards if c["kind"] in ("Municipal", "General")), None)
    kpis = ('<div class="el-kpis"><div><b>{0}</b><span>{1}</span></div><div><b>{2}</b><span>largest party in the Chamber of '
            'Deputies elected in {3}</span></div><div><b>{4}</b><span>turnout, the {3} presidential {5}</span></div>'
            '<div><b>{6}</b><span>{7}</span></div></div>').format(
        e(k_pres), e(sub_pres), e(k_ch), e(str(latest or "")), e(k_turn),
        "second round" if latest and be.total(conn, latest, 2, "president") else "first round",
        e(_when(nxt["d"])) if nxt else "–", e("next polling day: " + nxt["title"]) if nxt else "no election in the rules")

    sec1 = ('<section class="el-sec" id="coming-up"><h2>Coming up</h2><p class="el-lede">What is left of the {0} cycle, then the '
            'next elections. Brazil\'s polling days are fixed by the Constitution: the first Sunday of October, and a second '
            'round on the last Sunday of October where no candidate for President, governor or mayor of a large city has a '
            'majority of the valid votes. {1}. A date marked "check by hand" is the rule as we know it: its text could not '
            'be read from our collectors this week (the Planalto\'s and the TSE\'s sites refuse them).</p>'
            '<div class="el-list" id="el-up">{2}</div></section>').format(
        e(str(latest or "")), e(rules["basis"]["vacancies"]),
        "".join(_br_card(c) for c in cards) or '<p class="el-empty">Nothing ahead in config/br_elections.yaml.</p>')

    if latest:
        y = latest
        parts = []
        for rnd in (1, 2):
            cands, valid, tot = pres(y, rnd)
            if not cands:
                continue
            rows = "".join('<tr><td><b>{0}</b>{1}</td><td>{2}</td><td class="n">{3:,}</td><td class="n">{4}</td></tr>'.format(
                e(br_name(c["candidate"])), ' <span class="el-tag hold">elected</span>' if c["elected"] == 1 else
                (' <span class="el-tag">to the second round</span>' if c["elected"] == 2 else ""),
                _br_chip(c["party"]), c["votes"] or 0, _pct(c["votes"], valid)) for c in cands)
            turn = (" Turnout {0} of {1:,} voters; {2:,} blank and {3:,} null votes.".format(
                _pct(tot["turnout"], tot["electorate"]), tot["electorate"], tot["blank"] or 0, tot["null_votes"] or 0)
                if tot and tot.get("electorate") else "")
            day = (years.get(y, {}).get(rnd) or {}).get("poll_date")
            parts.append('<h3>President, {0} round ({1})</h3><p class="el-lede">Share of the valid votes, in Brazil and '
                         'abroad.{2}</p><div class="el-wrap"><table class="el" style="min-width:0"><tr><th>Candidate</th>'
                         '<th>Party</th><th class="n">Votes</th><th class="n">Share</th></tr>{3}</table></div>'.format(
                             "first" if rnd == 1 else "second", e(_when(day)), e(turn), rows))
        last_rnd = 2 if be.candidates(conn, y, 2, "president", "BR") else 1
        by_uf = []
        for uf, uname in br_tse.UFS + (("ZZ", "Abroad"),):
            cs = be.candidates(conn, y, last_rnd, "president", uf)
            if not cs:
                continue
            tot = be.total(conn, y, last_rnd, "president", uf) or {}
            valid = sum(c["votes"] or 0 for c in cs)
            by_uf.append('<tr><td><b>{0}</b> <span class="el-mu">{1}</span></td><td>{2} {3}</td><td class="n">{4}</td>'
                         '<td>{5} {6}</td><td class="n">{7}</td></tr>'.format(
                             e(uf), e(uname), e(br_name(cs[0]["candidate"])), _br_chip(cs[0]["party"]),
                             _pct(cs[0]["votes"], valid), e(br_name(cs[1]["candidate"])) if len(cs) > 1 else "",
                             _br_chip(cs[1]["party"]) if len(cs) > 1 else "",
                             _pct(tot.get("turnout"), tot.get("electorate"))))
        if by_uf:
            parts.append('<h3>The President by state, {0} round</h3><div class="el-wrap"><table class="el"><tr><th>State</th>'
                         '<th>First</th><th class="n">Share</th><th>Second</th><th class="n">Turnout</th></tr>{1}</table></div>'.format(
                             "second" if last_rnd == 2 else "first", "".join(by_uf)))
        ch = be.seats_by_party(conn, y, "federal_deputy")
        if ch:
            ch_valid = sum(v for _p, _s, v in ch)
            parts.append('<h3>Chamber of Deputies: {0} seats</h3><p class="el-lede">Seats won by party, each state electing its '
                         'deputies by open-list proportional representation (a party or federation\'s list; the seats go to its '
                         'most-voted candidates). Votes are nominal plus list votes; a party in a federation is counted as '
                         'itself.</p><div class="el-fams" style="display:flex;flex-wrap:wrap;gap:.35rem .8rem">{1}</div>'
                         '<p class="el-mu" style="font-size:.78rem">Share of the valid votes: {2}.</p>'.format(
                             sum(s for _p, s, _v in ch), " ".join(_br_chip(p, s) for p, s, _v in ch if s),
                             ", ".join("{0} {1}".format(e(p), _pct(v, ch_valid)) for p, s, v in ch[:8])))
        se = be.seats_by_party(conn, y, "senator")
        if se:
            parts.append('<h3>Federal Senate: {0} seats filled</h3><p class="el-lede">Seats won by party, {1}, {0} of the '
                         '81 (the Senate renews a third and two thirds of its seats in turn, every four years, by plurality in '
                         'each state).</p><div style="display:flex;flex-wrap:wrap;gap:.35rem .8rem">{2}</div>'.format(
                             sum(s for _p, s, _v in se), "two per state" if sum(s for _p, s, _v in se) > 27 else "one per state",
                             " ".join(_br_chip(p, s) for p, s, _v in se if s)))
        gov = be.governors(conn, y)
        if gov:
            grow = []
            for uf, g in gov.items():
                w = g["winner"]
                rows = g["second"] if g["round"] == 2 else g["first"]
                valid = sum(r["votes"] or 0 for r in rows)
                second = next((r for r in rows if w and r is not w), None)
                grow.append('<tr><td><b>{0}</b> <span class="el-mu">{1}</span></td><td>{2} {3}</td><td class="n">{4}</td>'
                            '<td>{5}</td><td>{6}</td></tr>'.format(
                                e(uf), e(br_tse.UF_NAMES.get(uf, uf)), e(br_name(w["candidate"])) if w else
                                '<span class="el-mu">no one elected in the file</span>', _br_chip(w["party"]) if w else "",
                                _pct(w["votes"], valid) if w else "",
                                '<span class="el-tag">second round</span>' if g["round"] == 2 else "first round",
                                (e(br_name(second["candidate"])) + " " + _br_chip(second["party"]) + ' <span class="el-mu">' +
                                 _pct(second["votes"], valid) + '</span>') if second else ""))
            n2 = sum(1 for g in gov.values() if g["round"] == 2)
            tally = {}
            for g in gov.values():
                if g["winner"]:
                    tally[g["winner"]["party"]] = tally.get(g["winner"]["party"], 0) + 1
            parts.append('<h3>Governors</h3><p class="el-lede">{0} states and the Federal District; {1} decided in a second '
                         'round. Governors elected by party: {2}</p><div class="el-wrap"><table class="el"><tr><th>State</th>'
                         '<th>Elected</th><th class="n">Share</th><th>Decided in</th><th>Runner-up</th></tr>{3}</table></div>'.format(
                             len(gov) - (1 if "DF" in gov else 0), n2,
                             " ".join(_br_chip(p, n) for p, n in sorted(tally.items(), key=lambda kv: (-kv[1], kv[0]))),
                             "".join(grow)))
        sec2 = ('<section class="el-sec" id="results"><h2>Recent results: the {0} general election</h2><p class="el-lede">From '
                'the TSE\'s results files, generated {1}. The totals are public; the elected are certified at the diplomação '
                '(see Coming up).</p>{2}</section>').format(
            y, e(_when((years[y].get(1) or {}).get("generated"))), "".join(parts))
    else:
        sec2 = ('<section class="el-sec" id="results"><h2>Recent results</h2><p class="el-empty">No results in the store yet '
                '(tools/pull_br_elections.py).</p></section>')

    glance = []
    for y in sorted(years, reverse=True):
        c2 = be.candidates(conn, y, 2, "president", "BR")
        c1 = be.candidates(conn, y, 1, "president", "BR")
        win = next((c for c in c2 + c1 if c["elected"] == 1), None)
        valid = sum(c["votes"] or 0 for c in (c2 or c1))
        tot1 = be.total(conn, y, 1, "president") or {}
        ch = be.seats_by_party(conn, y, "federal_deputy")
        se = be.seats_by_party(conn, y, "senator")
        days = years[y]
        glance.append('<tr><td><b>{0}</b></td><td>{1}</td><td>{2}</td><td>{3}</td><td>{4}</td><td class="n">{5}</td></tr>'.format(
            y, e(_when((days.get(1) or {}).get("poll_date"))) + (
                '<br><span class="el-mu">second round {0}</span>'.format(e(_when(days[2]["poll_date"]))) if days.get(2) else ""),
            (e(br_name(win["candidate"])) + " " + _br_chip(win["party"]) + ' <span class="el-mu">' +
             _pct(win["votes"], valid) + '</span>') if win else '<span class="el-mu">not read</span>',
            " ".join(_br_chip(p, s) for p, s, _v in ch[:5]) + (' <span class="el-mu">… {0} parties</span>'.format(
                sum(1 for _p, s, _v in ch if s)) if ch else ""),
            " ".join(_br_chip(p, s) for p, s, _v in se[:4]) + (' <span class="el-mu">({0} seats)</span>'.format(
                sum(s for _p, s, _v in se)) if se else ""),
            _pct(tot1.get("turnout"), tot1.get("electorate"))))
    sec3 = ('<section class="el-sec" id="glance"><h2>General elections at a glance</h2><p class="el-lede">The general elections '
            'we hold, newest first: the President elected (share of the valid votes in the deciding round), the five largest '
            'parties in the Chamber of Deputies by seats won, the Senate seats filled, and the first round\'s turnout. Parties '
            'merged or renamed since keep their name of the day (PSL and DEM in 2018, before União Brasil).</p>'
            '<div class="el-wrap"><table class="el"><tr><th>Election</th><th>Polling days</th><th>President elected</th>'
            '<th>Chamber: largest parties</th><th>Senate: seats won</th><th class="n">Turnout</th></tr>' +
            "".join(glance) + '</table></div></section>') if glance else ""

    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Elections · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + ep.CSS +
            "</style></head><body>" +
            brand.header("Elections · " + e(name) + " · as of " + e(_when(t)), "Elections") + kpis +
            '<nav class="el-nav"><a href="#coming-up">Coming up</a><a href="#results">Recent results</a>'
            '<a href="#glance">General elections at a glance</a></nav>' + sec1 + sec2 + sec3 +
            '<p class="el-foot">Results: the {0}{1}: its candidacies (consulta_cand), votes by party (votacao_partido_munzona) '
            'and turnout (detalhe_votacao_munzona) files, summed over municipalities and zones; the President\'s and governors\' '
            'votes are their party\'s, whose number they carry. Polling days: the files\' own. Rules and milestones: '
            'config/br_elections.yaml, from the Constitution and Lei 9.504/1997; not a forecast. Party colours are the '
            'site\'s own.</p>'.format(e(br_tse.CREDIT), ", read " + e(_when(seen[:10])) if seen else "") +
            "<script>" + ep.JS + "</script></body></html>")


def write(site_dir, code, name, conn, today):
    if code == "ie":                             # 29 October 2026: Ireland's own (src/ie_elections_page.py)
        from src import ie_elections_page
        return ie_elections_page.write(site_dir, code, name, conn, today)
    if code == "latam":                          # 29 October 2026: the Latam edition (src/latam_elections.py)
        from src import latam_elections
        return latam_elections.write(site_dir, code, name, conn, today)
    from src import brand, home_page
    path = os.path.join(site_dir, code, "elections.html")
    if os.path.exists(path):
        os.remove(path)
    if conn is not None and code == "us":          # 29 October 2026: src/us_elections_page.py
        from src import us_elections_page
        return us_elections_page.write(site_dir, code, name, conn, today)
    if conn is None or code not in ("ca", "au", "br"):
        return []
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    if not _rows(conn, "SELECT 1 FROM {0}_elections LIMIT 1".format(code)):
        return []
    page = {"au": au_page_html, "br": br_page_html}.get(code, page_html)(conn, name, today)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "{0}/elections.html".format(code)))
    return [path]
