"""Elections for the Ireland edition: /ie/elections.html, in the UK page's layout
(29 October 2026; Canada's is src/country_elections_page.py).

Ireland has no fixed election date and no council layer on the page, so its
three sections are:

  1. Coming up: the next Dáil general election, shown "at the latest" (the
     latest possible polling day by Electoral Act 1992 s. 33 and Bunreacht
     na hÉireann Art. 16.3.2, with the latest dissolution: the Taoiseach may
     ask for one at any time), and every Dáil seat vacant now, with the six
     months its by-election writ must issue in. A vacant seat's defending
     party is its departing TD's.
  2. Recent results: the by-elections of this Dáil (vacated by, won by, hold
     or gain against the departing TD's party), from the Oireachtas members
     record; the polling day is the Electoral Commission's where its page
     names the constituency, else "not recorded", never a guess.
  3. The rules at a glance: each rule with its basis (config/ie_elections.yaml,
     each read in the Irish Statute Book or on the Commission's page).

Everything comes from ie_elections (tools/ie_elections.py) and the config.

    write(site_dir, code, name, conn, today) -> [paths]
"""

from __future__ import annotations

import datetime
import os

from src import elections_page as ep

e = ep.e


def _rows(conn, sql, args=()):
    try:
        cur = conn.execute(sql, args)
    except Exception:                                       # noqa: BLE001 - table absent
        return []
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _when(iso, year=True):
    return ep._day(iso, year) if iso else ""


def _colour(party):
    from src import ie_parties
    return ie_parties.colour(party) if party else None


def _family(party):
    from src import ie_parties
    return ie_parties.family(party)


def coming_up(conn, today):
    t = today.isoformat()
    out = []
    for r in _rows(conn, "SELECT * FROM ie_elections"):
        if r["kind"] == "dail-ge" and (r["poll_date"] or "") >= t:
            out.append({"d": r["poll_date"], "sort": r["poll_date"], "kind": "Dáil general election", "slug": "general",
                        "area": r["constituency"], "sub": None,
                        "line": ("At the latest {0}: the Dáil, which first met on {1}, must be dissolved by {2} ({3}), and "
                                 "polling follows within thirty days. The Taoiseach may ask the President to dissolve it at "
                                 "any time.").format(_when(r["poll_date"]), _when(r["first_meeting"]),
                                                     _when(r["latest_dissolution"]), r["statute"]),
                        "defending": None, "colour": None, "note": None, "src": r["verified"] or "", "url": r["url"],
                        "status": "scheduled", "at_latest": True})
        elif r["kind"] == "dail-by" and r["status"] == "vacant":
            out.append({"d": None, "sort": r["call_by"] or "9999", "kind": "Dáil by-election", "slug": "by",
                        "area": r["constituency"], "sub": None,
                        "line": "Vacant since {0} ({1}). The writ must issue by {2}, unless a general election is called "
                                "first.".format(_when(r["vacancy_date"]), r["vacated_by"], _when(r["call_by"])),
                        "defending": r["vacated_party"], "colour": _colour(r["vacated_party"]),
                        "note": r["vacated_by"], "src": "Oireachtas members record", "url": r["url"], "status": "vacant"})
    return sorted(out, key=lambda i: (i["sort"], i["area"] or ""))


def results(conn):
    out = []
    for r in _rows(conn, "SELECT * FROM ie_elections WHERE kind = 'dail-by' AND status = 'held'"):
        hold = _family(r["winner_party"]) == _family(r["vacated_party"])
        out.append(dict(r, result="hold" if hold else "gain"))
    return sorted(out, key=lambda r: (r["poll_date"] or r["sworn"] or "", r["constituency"] or ""), reverse=True)


def _card(i):
    d = i["d"]
    if d:
        when = '<div class="el-d">{0}<b>{1}</b>{2}</div>'.format(e(_when(d)[-8:-5]), e(d[8:10].lstrip("0")), e(d[:4]))
        cd = '<span class="el-cd" data-cd="{0}">{1}</span>'.format(e(d), e(_when(d)))
        if i.get("at_latest"):
            cd = '<span class="el-mu">at the latest</span> ' + cd
    else:
        when = '<div class="el-d">Date<b>?</b>to set</div>'
        cd = '<span class="el-cd past">writ not yet issued</span>'
    meta = ""
    if i["slug"] == "by":
        meta = '<span>Defending: {0}{1}</span>'.format(ep._party_chip(i["defending"], i["colour"]),
                                                      ' <span class="el-mu">({0})</span>'.format(e(i["note"])) if i["note"] else "")
    link = ' · <a href="{0}" target="_blank" rel="noopener">source ↗</a>'.format(e(i["url"])) if i.get("url") else ""
    return ('<div class="el-c" data-k="{0}" style="border-left-color:{1}">{2}<div><div class="k">{3}</div><div class="t">{4}</div>'
            '{5}<div class="m">{6}{7}<span class="el-mu">{8}{9}</span></div></div></div>').format(
        i["slug"], e(i["colour"] or "transparent"), when, e(i["kind"]), e(i["area"]),
        '<div class="w">{0}</div>'.format(e(i["line"])) if i.get("line") else "", cd, meta, e(i["src"]), link)


def page_html(conn, name, today, config=None):
    from src import brand
    cfg = config or _config()
    cards = coming_up(conn, today)
    held = results(conn)
    vacant = [i for i in cards if i["slug"] == "by"]
    ge = next((i for i in cards if i["slug"] == "general"), None)
    seen = max([r.get("last_seen") or "" for r in _rows(conn, "SELECT last_seen FROM ie_elections")] or [""])
    last = (_rows(conn, "SELECT last_date FROM ie_elections WHERE kind = 'dail-ge'") or [{"last_date": None}])[0]["last_date"]

    kpis = ('<div class="el-kpis"><div><b>{0}</b><span>latest possible general election</span></div>'
            '<div><b>{1}</b><span>Dáil seats vacant, by-election writ not yet issued</span></div>'
            '<div><b>{2}</b><span>by-elections since the {3} general election</span></div>'
            '<div><b>{4}</b><span>the last general election</span></div></div>').format(
        e(_when(ge["d"])) if ge else "None", len(vacant), len(held), e(_when(last)[-4:]) if last else "last", e(_when(last)))

    kinds = [("", "All"), ("general", "General election"), ("by", "By-elections")]
    present = {i["slug"] for i in cards}
    sec1 = ('<section class="el-sec" id="coming-up"><h2>Coming up</h2><p class="el-lede">The next Dáil general election, by the '
            'latest date the law allows (Ireland has no fixed date: an election can come any time the Dáil is dissolved), and '
            'every Dáil seat waiting for a by-election. The countdown is worked out in your browser. A vacant seat\'s defending '
            'party is its departing TD\'s.</p>'
            '<div class="el-bar"><div class="el-seg" id="el-upseg">' + "".join(
                '<button data-v="{0}" class="{1}">{2}</button>'.format(k, "on" if not k else "", e(lab))
                for k, lab in kinds if not k or k in present) +
            '</div><span class="el-mu" style="font-size:.8rem">{0} listed</span></div>'.format(len(cards)) +
            ('<div class="el-list" id="el-up">' + "".join(_card(i) for i in cards) + '</div>' if cards else
             '<p class="el-empty">No election to come is in the store yet: tools/ie_elections.py fills it.</p>') + '</section>')

    if held:
        rows = "".join(
            '<tr><td>{0}</td><td><b>{1}</b></td><td><span class="el-chip"><i style="background:{2}"></i>{3}</span><br>'
            '<span class="el-mu">{4}</span></td><td>{5}<br><span class="el-mu">{6}, left {7}</span></td><td>{8}</td>'
            '<td>{9}</td></tr>'.format(
                e(_when(r["poll_date"])) if r["poll_date"] else '<span class="el-mu">not recorded</span>',
                e(r["constituency"]), e(_colour(r["winner_party"])), e(r["winner_party"] or ""), e(r["winner"]),
                e(r["vacated_party"] or ""), e(r["vacated_by"]), e(_when(r["vacancy_date"])),
                '<span class="el-tag {0}">{0}</span>'.format(r["result"]) + (
                    ' <span class="el-mu">from {0}</span>'.format(e(r["vacated_party"])) if r["result"] == "gain" else ""),
                e(_when(r["sworn"]))) for r in held)
        sec2_body = ('<div class="el-wrap"><table class="el"><tr><th>Polling day</th><th>Constituency</th><th>Won by</th>'
                     '<th>Seat vacated by</th><th>Result</th><th>Took the seat</th></tr>' + rows + '</table></div>')
    else:
        sec2_body = '<p class="el-empty">No by-election of this Dáil is in the store.</p>'
    sec2 = ('<section class="el-sec" id="results"><h2>Recent results</h2><p class="el-lede">The by-elections of the 34th Dáil: '
            'who left the seat, who won it, and hold or gain against the departing TD\'s party, from the Oireachtas members '
            'record. The polling day is the Electoral Commission\'s, where its page names the constituency.</p>' + sec2_body +
            '</section>')

    glance = "".join('<tr><td><b>{0}</b></td><td>{1}</td><td><a href="{2}" target="_blank" rel="noopener">{3} ↗</a></td></tr>'.format(
        e(g["rule"]), e(g["value"]), e(g["url"]), e(g["basis"])) for g in cfg.get("glance") or [])
    sec3 = ('<section class="el-sec" id="glance"><h2>The rules at a glance</h2><p class="el-lede">Each rule as read on 29 October '
            '2026 in the Irish Statute Book (the Electoral Act 1992 and the Constitution) or on the Electoral Commission\'s '
            'pages, kept by hand in config/ie_elections.yaml.</p><div class="el-wrap"><table class="el" style="min-width:0">'
            '<tr><th>Rule</th><th>What it says</th><th>Basis</th></tr>' + glance + '</table></div></section>') if glance else ""

    return ("<!doctype html><html lang=\"en-IE\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Elections · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + ep.CSS +
            "</style></head><body>" +
            brand.header("Elections · " + e(name) + " · as of " + e(_when(today.isoformat())), "Elections") + kpis +
            '<nav class="el-nav"><a href="#coming-up">Coming up</a><a href="#results">Recent results</a>'
            '<a href="#glance">The rules at a glance</a></nav>' + sec1 + sec2 + sec3 +
            '<p class="el-foot">Sources: vacancies, by-election winners and their parties from the Houses of the Oireachtas '
            'members record (api.oireachtas.ie){0}; the last general election and by-election polling days from the '
            '<a href="https://www.electoralcommission.ie/general-elections/" target="_blank" rel="noopener">Electoral '
            'Commission</a>; the rules from the <a href="https://www.irishstatutebook.ie/" target="_blank" rel="noopener">Irish '
            'Statute Book</a>. The latest dates are the rules applied to the Dáil\'s first meeting, not a forecast. Party colours '
            'are the site\'s own.</p>'.format(", read " + e(_when(seen[:10])) if seen else "") +
            "<script>" + ep.JS + "</script></body></html>")


def _config():
    import yaml
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "ie_elections.yaml")
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def write(site_dir, code, name, conn, today):
    from src import brand, home_page
    path = os.path.join(site_dir, code, "elections.html")
    if os.path.exists(path):
        os.remove(path)
    if conn is None or code != "ie":
        return []
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    if not _rows(conn, "SELECT 1 FROM ie_elections LIMIT 1"):
        return []
    page = page_html(conn, name, today)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "{0}/elections.html".format(code)))
    return [path]
