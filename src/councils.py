"""Councils (Christopher, 25 October 2026: "Collect council data and local
elections now and insert that data into the constituencies section").

    map_data(conn) -> {ONS code: council facts for the map and side panel}
    seat_councillors(conn) -> {Westminster seat code: [(council code, ward, [[name, party], ...]), ...]}
    write(site_dir, conn, seat_names) -> council pages written (/councils/<slug>.html)

From tools/pull_councils.py's tables: council and council_history (Open
Council Data UK, public domain CSVs), councillors (the same), council_wards
(ONS lookups, OGL) and local_results (each council's latest election article
on Wikipedia, CC BY-SA). A council page: who runs it (its control, as Open
Council Data records it), its councillors as a chamber of dots, the make-up
since 2016 as our own chart, its councillors by ward, its latest results by
ward, and the Westminster seats it covers.
"""

from __future__ import annotations

import html
import json
import math
import os
import re

e = lambda t: html.escape(str(t if t is not None else ""), quote=True)       # noqa: E731

TYPES = {"E06": "Unitary authority", "E07": "District council", "E08": "Metropolitan borough council",
         "E09": "London borough council", "E10": "County council", "S12": "Scottish council",
         "W06": "Welsh council", "N09": "Northern Ireland council"}
# Open Council Data's control codes, and the party each stands for
CODES = {"LAB": "Labour", "CON": "Conservative", "LD": "Liberal Democrats", "REF": "Reform UK", "GRN": "Green Party",
         "SNP": "SNP", "PC": "Plaid Cymru", "IND": "Independent", "Aspire": "Aspire",
         "CIIP": "Canvey Island Independent Party", "PIP": "People's Independent Party"}
SHORT = {"Liberal Democrats": "Lib Dem", "Green Party": "Green", "Canvey Island Independent Party": "Canvey Island Independents",
         "People's Independent Party": "People's Independents"}
# Open Council Data's party names -> ours
PARTY_NAMES = (("conservative", "Conservative"), ("labour party", "Labour"), ("liberal democrat", "Liberal Democrats"),
               ("reform uk", "Reform UK"), ("green party", "Green Party"), ("scottish green", "Scottish Green Party"),
               ("scottish national", "SNP"), ("plaid cymru", "Plaid Cymru"), ("sinn f", "Sinn Féin"),
               ("democratic unionist", "DUP"), ("alliance - alliance party", "Alliance"), ("ulster unionist", "UUP"),
               ("sdlp", "SDLP"), ("independent / other", "Independent or other"), ("vacant", "Vacant"))
HISTORY_COLS = (("con", "Conservative"), ("lab", "Labour"), ("ld", "Lib Dem / Liberal"), ("green", "Green"),
                ("ukip", "Reform / UKIP"), ("ref", "Reform / UKIP"), ("pc", "Plaid Cymru"), ("snp", "SNP"), ("other", "Independent"))


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")


def party(name):
    low = (name or "").lower()
    for key, ours in PARTY_NAMES:
        if low.startswith(key) or key in low:
            return ours
    return name or "Unknown"


def colour(name):
    from src import constituencies as cs
    fixed = {"SNP": "Scottish National Party", "DUP": "Democratic Unionist Party", "UUP": "Ulster Unionist Party",
             "SDLP": "Social Democratic & Labour Party", "Liberal Democrats": "Liberal Democrat",
             "Independent or other": "Independent", "Scottish Green Party": "Green Party"}
    if name == "Vacant":
        return "#E3E7EC"
    if name in ("Independent", "Independent or other"):
        return "#9AA3B0"
    return cs.colour(fixed.get(name, name))


def type_of(code):
    return TYPES.get((code or "")[:3], "Council")


def control(code):
    """Open Council Data's control ('LAB', 'LAB min', 'LD/IND', 'LAB Mayor') ->
    {label, lead party, colour, firm}: firm is a one-party majority or a mayor."""
    raw = (code or "").strip()
    if not raw or raw.upper() in ("NOC", "NULL"):         # Northern Ireland's councils share power: none recorded
        return {"label": "No overall control", "lead": None, "colour": "#C9CED6", "firm": False}
    words = raw.split()
    groups = words[0].split("/")
    names = [CODES.get(g, g) for g in groups]
    lead = names[0]
    short = lambda n: SHORT.get(n, n)                                   # noqa: E731
    if len(words) > 1 and words[1].lower() == "mayor":
        label = "{0} mayor".format(short(lead))
    elif len(groups) > 1:
        label = "{0} coalition".format("–".join(short(n) for n in names)) + (" (minority)" if "min" in words[1:] else "")
    elif len(words) > 1 and words[1].lower() == "min":
        label = "{0} minority".format(short(lead))
    elif len(words) > 1 and words[1].lower() == "plurality":
        label = "No overall control ({0} largest)".format(short(lead))
        return {"label": label, "lead": lead, "colour": colour(lead), "firm": False}
    else:
        label = "{0} majority".format(short(lead))
    firm = len(groups) == 1 and (len(words) == 1 or words[1].lower() == "mayor")
    return {"label": label, "lead": lead, "colour": colour(lead), "firm": firm}


def _rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001
        return []


def load(conn):
    councils = {}
    for code, name, year, total, seats, ctl, nxt, last, url in _rows(
            conn, "SELECT code, name, year, total, seats, control, next_election, last_election, wiki_url FROM council"):
        councils[code] = {"code": code, "name": name, "year": year, "total": total, "seats": json.loads(seats or "{}"),
                          "control": ctl, "next": nxt, "last": last, "url": url, "slug": slug(name)}
    members = {}
    for code, ward, wcode, name, prt in _rows(conn, "SELECT council_code, ward, ward_code, name, party FROM councillors ORDER BY ward, name"):
        members.setdefault(code, []).append({"ward": ward, "wcode": wcode, "name": name, "party": party(prt)})
    return councils, members


def composition(people):
    out = {}
    for p in people:
        out[p["party"]] = out.get(p["party"], 0) + 1
    return sorted(out.items(), key=lambda kv: (-kv[1], kv[0] == "Vacant", kv[0]))


def county_of(conn):
    """{district code: county code} in two-tier England."""
    return {lad: cty for lad, cty in _rows(conn, "SELECT DISTINCT lad_code, ctyua_code FROM council_wards "
                                                 "WHERE lad_code LIKE 'E07%' AND ctyua_code LIKE 'E10%'")}


def map_data(conn):
    councils, members = load(conn)
    cty = county_of(conn)
    out = {}
    for code, c in councils.items():
        ctl = control(c["control"])
        comp = composition(members.get(code, []))
        out[code] = {"n": c["name"], "s": c["slug"], "t": type_of(code), "ctl": ctl["label"], "lead": ctl["lead"],
                     "c": ctl["colour"], "firm": ctl["firm"], "total": c["total"] or sum(n for _, n in comp),
                     "comp": [[p, colour(p), n] for p, n in comp], "next": c["next"], "last": c["last"],
                     "cty": cty.get(code)}
    return out


def seat_councillors(conn):
    """{seat code: [(council code, ward or division, [[name, party], ...])]} from the ONS ward lookup:
    district and unitary councillors by ward, county councillors by division."""
    _councils, members = load(conn)
    by_ward = {}
    for code, people in members.items():
        for p in people:
            if p["wcode"]:
                by_ward.setdefault(p["wcode"], (code, p["ward"], []))[2].append([p["name"], p["party"]])
    out = {}
    for wcode, pcon, ced in _rows(conn, "SELECT ward_code, pcon_code, ced_code FROM council_wards WHERE pcon_code IS NOT NULL"):
        for key in (wcode, ced):
            if key and key in by_ward:
                entry = by_ward[key]
                lst = out.setdefault(pcon, [])
                if entry not in lst:
                    lst.append(entry)
    for lst in out.values():
        lst.sort(key=lambda t: (t[0][:3] == "E10", t[1]))
    return out


def hemicycle(rows, total=None, width=250):
    """A chamber of dots, largest party from the left: rows [(party, colour, seats)]."""
    total = total or sum(n for _p, _c, n in rows)
    if not total:
        return ""
    rings = max(3, round(math.sqrt(total / 3.2)))
    r0, r1 = 40, 118
    radii = [r0 + (r1 - r0) * k / (rings - 1) for k in range(rings)]
    circ = sum(radii)
    seats, placed = [], 0
    for k, rad in enumerate(radii):
        m = total - placed if k == rings - 1 else round(total * rad / circ)
        placed += m
        for i in range(m):
            seats.append((math.pi * (1 - (.5 if m == 1 else i / (m - 1))), rad))
    seats.sort(key=lambda s: -s[0])
    cols = [c for _p, c, n in rows for _ in range(n)]
    dot = max(1.6, min(5, 82 / math.sqrt(total)))
    dots = "".join('<circle cx="{0:.1f}" cy="{1:.1f}" r="{2:.1f}" fill="{3}"/>'.format(
        rad * math.cos(a), -rad * math.sin(a), dot, cols[i] if i < len(cols) else "#E3E7EC") for i, (a, rad) in enumerate(seats))
    return ('<svg viewBox="-125 -125 250 130" class="cs-hemi" role="img" aria-label="{0} councillors by party">{1}'
            '<text x="0" y="-6" text-anchor="middle" font-size="22" font-weight="900" fill="#20242a">{0}</text></svg>').format(total, dots)


def _chart(history):
    """Share of seats by party family since 2016, in the seat chart's shape (src/constituencies SEAT_JS)."""
    from src import constituencies as cs
    fc = cs.family_colours()
    years = sorted(history)
    sh, win, wname = {}, {}, {}
    for y in years:
        h = history[y]
        total = h["total"] or sum(h["seats"].values()) or 1
        fam = {}
        for key, f in HISTORY_COLS:
            fam[f] = round(fam.get(f, 0) + 100.0 * (h["seats"].get(key) or 0) / total, 1)
        sh[str(y)] = {k: v for k, v in fam.items() if v}
        ctl = control(h["control"])
        win[str(y)] = cs.family(ctl["lead"] or "") if ctl["lead"] else "Others"
        wname[str(y)] = ctl["label"]
    els = [str(y) for y in years]
    shown = [f for f in fc if any(sh[y].get(f, 0) >= 3 for y in els)]
    return {"el": els, "fam": shown, "col": {f: fc[f] for f in shown}, "sh": sh, "win": win, "wname": wname, "maj": {}}


def council_page(c, people, history, results, seats, county, districts):
    from src import brand, constituencies as cs
    ctl = control(c["control"])
    comp = composition(people)
    rows = [(p, colour(p), n) for p, n in comp]
    chips = "".join('<span><i style="background:{0}"></i>{1} <b>{2}</b></span>'.format(col, e(p), n) for p, col, n in rows)
    glance = [("Type", type_of(c["code"])), ("Run by", ctl["label"]), ("Councillors", str(c["total"] or len(people)))]
    if c.get("next"):
        glance.append(("Next election", c["next"]))
    if c.get("last"):
        glance.append(("Last election", '<a href="{0}">{1}</a>'.format(e(c["url"]), e(c["last"])) if c.get("url") else e(c["last"])))
    if county:
        glance.append(("County council", '<a href="/councils/{0}.html">{1}</a> · {2}'.format(county["slug"], e(county["name"]), e(control(county["control"])["label"]))))
    if districts:
        glance.append(("Districts", ", ".join('<a href="/councils/{0}.html">{1}</a>'.format(d["slug"], e(d["name"])) for d in districts)))
    if seats:
        glance.append(("Westminster seats", ", ".join('<a href="/constituencies/{0}.html">{1}</a>'.format(cs.slug(n), e(n)) for n in seats)))
    glance_html = '<table class="sp-kv">' + "".join(
        "<tr><td>{0}</td><td>{1}</td></tr>".format(e(k), v if k in ("Last election", "County council", "Districts", "Westminster seats") else e(v))
        for k, v in glance) + "</table>"
    by_ward = {}
    for p in people:
        by_ward.setdefault(p["ward"], []).append(p)
    ward_rows = "".join('<tr><td><b>{0}</b></td><td>{1}</td></tr>'.format(e(w), "<br>".join(
        '<i class="cs-sw" style="background:{0}"></i>{1} <small class="cs-mu">{2}</small>'.format(colour(p["party"]), e(p["name"]), e(p["party"]))
        for p in ps)) for w, ps in sorted(by_ward.items()))
    res_html = ""
    if results:
        year, url = results[0][0], results[0][-1]
        wards = {}
        for row in results:
            wards.setdefault(row[1], []).append(row)
        parts = []
        for w, rs in sorted(wards.items()):
            won = [r for r in rs if r[7]]
            t = ('<table class="cs"><tr><th></th><th>Candidate</th><th>Party</th><th class="n">Votes</th><th class="n">%</th></tr>' + "".join(
                '<tr{0}><td><i class="cs-sw" style="background:{1}"></i></td><td>{2}</td><td>{3}</td><td class="n">{4}</td><td class="n">{5}</td></tr>'.format(
                    ' class="won"' if r[7] else "", cs.colour(r[4]),
                    e(r[3].rstrip("*").strip()) + (' <small class="cs-mu">(sitting)</small>' if r[3].strip().endswith("*") else ""),
                    e(r[4].replace(" politician", "")), "{0:,}".format(r[5]) if r[5] is not None else "", "{0:.1f}".format(r[6]) if r[6] is not None else "")
                for r in rs) + "</table>")
            parts.append('<details class="sp-el"><summary><b>{0}</b> · {1}</summary><div class="sp-tw">{2}</div></details>'.format(
                e(w), e(", ".join(r[3].rstrip("*").strip() for r in won) or "no winner marked"), t))
        res_html = ('<div class="sp-card"><h3>{0} election, by ward</h3>{1}<span class="cs-note">From <a href="{2}">Wikipedia</a> (CC BY-SA).</span></div>').format(
            e(year), "".join(parts), e(url))
    chart = _chart(history) if len(history) > 1 else {"el": []}
    chart_card = ""
    if len(chart["el"]) > 1:
        chart_card = ('<div class="sp-card"><h3>Share of seats since {0} <span class="cs-seg" id="sp-pick"><button data-k="A" class="on">Lines</button>'
                      '<button data-k="T">Table</button></span></h3><div class="sp-chart" id="sp-chart"></div><div class="cs-leg" id="sp-leg"></div>'
                      '<span class="cs-note">Our chart of each May\'s make-up, from Open Council Data UK. The larger point marks the party leading the council. '
                      'Independent includes residents\' groups and local parties.</span></div>').format(e(chart["el"][0]))
    body = (brand.header("Council · " + e(type_of(c["code"])), e(c["name"])) +
            '<div class="sp-two"><div class="sp-card"><h3>Who runs it <span class="cs-badge" style="background:{0};color:#fff">{1}</span></h3>'
            '<div class="cs-hemiw">{2}<div class="cs-chips">{3}</div></div></div><div class="sp-card"><h3>At a glance</h3>{4}</div></div>'.format(
                e(ctl["colour"]), e(ctl["label"]), hemicycle(rows, len(people)), chips, glance_html) +
            (('<div style="margin-top:.85rem">' + chart_card + "</div>") if chart_card else "") +
            '<div class="sp-two" style="margin-top:.85rem"><div class="sp-card"><h3>Councillors by ward</h3><div class="sp-tw"><table class="cs">'
            '<tr><th>Ward</th><th>Councillors</th></tr>{0}</table></div></div>{1}</div>'.format(ward_rows, res_html or
                '<div class="sp-card"><h3>Latest election</h3><p class="cs-note">No ward results stored for this council yet.</p></div>') +
            '<p class="cs-foot"><a href="/constituencies.html">← Constituencies &amp; councils</a> · Councillors and make-up: Open Council Data UK '
            '(public domain). Wards: ONS (OGL). Results: Wikipedia (CC BY-SA).</p>')
    sp = {"chart": chart, "cd": None, "la": None, "colour": None}
    return (cs._head(e(c["name"]) + " · Councils") + body + "<script>" + cs.COMMON_JS + "window.SP = " + cs._data(sp) + ";" + cs.SEAT_JS + "</script></body></html>")


def write(site_dir, conn, seat_names=None):
    from src import brand, home_page
    councils, members = load(conn)
    history = {}
    for code, year, total, seats, ctl in _rows(conn, "SELECT code, year, total, seats, control FROM council_history"):
        history.setdefault(code, {})[year] = {"total": total, "seats": json.loads(seats or "{}"), "control": ctl}
    results = {}
    for row in _rows(conn, "SELECT council_code, election, ward, position, candidate, party, votes, share, elected, url FROM local_results "
                           "ORDER BY council_code, ward, position"):
        results.setdefault(row[0], []).append(row[1:])
    cty = county_of(conn)
    districts = {}
    for lad, county in cty.items():
        if lad in councils:
            districts.setdefault(county, []).append(councils[lad])
    seats = {}
    for lad, cty_code, pcon in _rows(conn, "SELECT DISTINCT lad_code, ctyua_code, pcon_code FROM council_wards WHERE pcon_code IS NOT NULL"):
        for code in (lad, cty_code):
            if code and pcon in (seat_names or {}):
                seats.setdefault(code, set()).add(seat_names[pcon])
    out_dir = os.path.join(site_dir, "councils")
    os.makedirs(out_dir, exist_ok=True)
    for code, c in councils.items():
        rel = "councils/{0}.html".format(c["slug"])
        page = council_page(c, members.get(code, []), history.get(code, {}), results.get(code, []),
                            sorted(seats.get(code, ())), councils.get(cty.get(code)), sorted(districts.get(code, []), key=lambda d: d["name"]))
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(brand.inject(page), rel))
    return len(councils)
