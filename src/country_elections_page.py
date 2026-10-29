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


def write(site_dir, code, name, conn, today):
    if code == "ie":                             # 29 October 2026: Ireland's own (src/ie_elections_page.py)
        from src import ie_elections_page
        return ie_elections_page.write(site_dir, code, name, conn, today)
    from src import brand, home_page
    path = os.path.join(site_dir, code, "elections.html")
    if os.path.exists(path):
        os.remove(path)
    if conn is None or code != "ca":
        return []
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    if not _rows(conn, "SELECT 1 FROM ca_elections LIMIT 1"):
        return []
    page = page_html(conn, name, today)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "{0}/elections.html".format(code)))
    return [path]
