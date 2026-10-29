"""Elections for the US edition: /us/elections.html, in the UK page's layout
(29 October 2026; Canada's is src/country_elections_page.py, #513).

Congress has no by-elections in the Westminster sense and cannot be
dissolved: every seat of the House and a third of the Senate are elected on
one statutory day, and a House seat that falls vacant waits for a special
election its state's governor calls. So the page's sections are:

  1. Coming up: the next general election (its exact date, the Congress it
     elects, the House's 435 seats and the Senate seats up), and every House
     seat vacant now, with its special election's day or the Clerk's "Date
     TBD", and the party that last held it (the member who left, from the
     store's us_members).
  2. The Senate seats up at the next general election: each seat's class,
     its senator and how they hold it (an appointee's seat is a special
     election for the rest of the term).
  3. Recent results: the special elections of this Congress, successor
     against predecessor (hold or gain by party), sworn-in day; and a
     general election whose polling day has passed: "held; results not yet
     certified", never a winner. The winners reach the store only through the
     members' own records once the new Congress meets.
  4. The House and the Senate at a glance: each chamber's term, the next
     election of each Senate class and the seats each party holds now.

Everything comes from us_elections (tools/us_elections.py) and us_members.
Nothing is guessed: a seat whose last member is not in the store says its
party is not recorded.

    write(site_dir, code, name, conn, today) -> [paths]
"""

from __future__ import annotations

import datetime
import os

from src import elections_page as ep
from src import us_parties

e = ep.e
HOUSE_SEATS = 435
STATE_NAMES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
    "CT": "Connecticut", "DE": "Delaware", "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho",
    "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine",
    "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri",
    "MT": "Montana", "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico",
    "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon",
    "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee",
    "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
    "WI": "Wisconsin", "WY": "Wyoming", "AS": "American Samoa", "DC": "District of Columbia", "GU": "Guam",
    "MP": "Northern Mariana Islands", "PR": "Puerto Rico", "VI": "Virgin Islands"}


def _rows(conn, sql, args=()):
    try:
        cur = conn.execute(sql, args)
    except Exception:                                       # noqa: BLE001 - table absent
        return []
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _when(iso, year=True):
    return ep._day(iso, year) if iso else ""


def _ordinal(n):
    n = int(n)
    return "{0}{1}".format(n, "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def seat_name(state, district):
    st = STATE_NAMES.get(state, state or "")
    if not district or district in ("AL", "00", "0"):
        return st + ", at large"
    return "{0}'s {1} district".format(st, _ordinal(district))


def _party(conn, bioguide):
    if not bioguide:
        return None
    got = _rows(conn, "SELECT party FROM us_members WHERE bioguide = ?", (bioguide,))
    return got[0]["party"] if got and got[0]["party"] else None


def _label(party):
    return us_parties.name(party) if party else None


# -- data ------------------------------------------------------------------------

def generals(conn):
    return sorted(_rows(conn, "SELECT * FROM us_elections WHERE kind = 'general'"), key=lambda r: r["poll_date"] or "")


def next_general(conn, today):
    t = today.isoformat()
    return next((g for g in generals(conn) if (g["poll_date"] or "") >= t), None)


def held_general(conn, today):
    """The general election whose polling day has passed and whose Congress
    has not met yet: held, results not yet certified."""
    t = today.isoformat()
    return next((g for g in reversed(generals(conn)) if (g["poll_date"] or "9") < t and (g["convenes"] or "") > t), None)


def senate_up(conn, year):
    rows = _rows(conn, "SELECT * FROM us_elections WHERE kind = 'senate-seat' AND up_in = ? ORDER BY state, senate_class",
                 (year,))
    return rows


def vacancies(conn, congress=None):
    rows = _rows(conn, "SELECT * FROM us_elections WHERE kind = 'house-vacancy'" + (" AND congress = ?" if congress else ""),
                 (congress,) if congress else ())
    for r in rows:
        r["was"] = _party(conn, r["predecessor_id"])
        r["now"] = _party(conn, r["successor_id"])
    return rows


def coming_up(conn, today):
    """Cards: [{d, sort, kind, slug, area, sub, line, defending, colour, note, src, url, status}]."""
    t = today.isoformat()
    out = []
    g = next_general(conn, today)
    if g:
        year = int(g["poll_date"][:4])
        up = senate_up(conn, year)
        specials = sum(1 for s in up if s["note"])
        out.append({"d": g["poll_date"], "sort": g["poll_date"], "kind": "General election", "slug": "general",
                    "area": "The {0} Congress: all {1} House seats{2}".format(
                        _ordinal(g["congress"]) if g["congress"] else "next", HOUSE_SEATS,
                        " and {0} Senate seats".format(len(up)) if up else ""),
                    "sub": (g["note"][:1].upper() + g["note"][1:]) if g["note"] else None,
                    "line": "Polling day, fixed by {0}: {1}.{2}{3}".format(
                        g["statute"] or "statute", g["rule"] or "", " Senate class {0}{1}.".format(
                            g["senate_class"], " and {0} special election{1} for the rest of a term".format(
                                specials, "" if specials == 1 else "s") if specials else "") if g["senate_class"] else "",
                        " The new Congress meets on {0}.".format(_when(g["convenes"])) if g["convenes"] else ""),
                    "defending": None, "colour": None, "note": None, "src": "config/us_elections.yaml",
                    "url": None, "status": "scheduled"})
    for v in vacancies(conn):
        if v["status"] == "filled" or (v["status"] == "called" and (v["poll_date"] or "") < t):
            continue
        if v["status"] == "called":
            line = "Special election {0}. Vacant since {1} ({2}).".format(_when(v["poll_date"]), _when(v["vacancy_date"]),
                                                                          (v["reason"] or "").lower())
        else:
            line = "Vacant since {0} ({1}). Special election: {2}, as the Clerk lists it.".format(
                _when(v["vacancy_date"]), (v["reason"] or "").lower(), v["poll_note"] or "date not yet set")
        out.append({"d": v["poll_date"] if v["status"] == "called" else None,
                    "sort": v["poll_date"] or "9999", "kind": "House special election", "slug": "special",
                    "area": seat_name(v["state"], v["district"]), "sub": None, "line": line,
                    "defending": _label(v["was"]), "colour": us_parties.colour(v["was"]) if v["was"] else None,
                    "note": v["predecessor"], "src": "Clerk of the House", "url": v["url"], "status": v["status"]})
    return sorted(out, key=lambda i: (i["sort"], i["kind"] != "General election", i["area"]))


def specials_held(conn, congress=None):
    """Filled vacancies newest first, with hold or gain where both parties are known."""
    out = []
    for v in vacancies(conn, congress):
        if v["status"] != "filled":
            continue
        v["result"] = ("hold" if v["was"] == v["now"] else "gain") if v["was"] and v["now"] else None
        out.append(v)
    return sorted(out, key=lambda v: (v["poll_date"] or v["sworn_date"] or "", v["state"]), reverse=True)


def glance(conn):
    """[(label, seats, next election, by party {letter: n})] for the House and each Senate class."""
    out = []
    house = _rows(conn, "SELECT party, COUNT(*) AS n FROM us_elections WHERE kind = 'house-seat' AND note IS NULL "
                        "GROUP BY party")
    seats = _rows(conn, "SELECT * FROM us_elections WHERE kind = 'senate-seat'")
    for cls in (1, 2, 3):
        mine = [s for s in seats if s["senate_class"] == cls]
        years = sorted({s["up_in"] for s in mine if s["up_in"] and not s["note"]})
        by = {}
        for s in mine:
            by[s["party"]] = by.get(s["party"], 0) + 1
        out.append(("Senate class {0}".format(cls), len(mine), years[0] if years else None, by))
    return out, house


# -- page -------------------------------------------------------------------------

def _card(i):
    d = i["d"]
    if d:
        when = '<div class="el-d">{0}<b>{1}</b>{2}</div>'.format(e(_when(d)[-8:-5]), e(d[8:10].lstrip("0")), e(d[:4]))
        cd = '<span class="el-cd" data-cd="{0}">{1}</span>'.format(e(d), e(_when(d)))
    else:
        when = '<div class="el-d">Date<b>?</b>to set</div>'
        cd = '<span class="el-cd past">not yet set</span>'
    meta = ""
    if i["slug"] == "special":
        meta = '<span>Last held by: {0}{1}</span>'.format(ep._party_chip(i["defending"], i["colour"]),
                                                          ' <span class="el-mu">({0})</span>'.format(e(i["note"])) if i["note"] else "")
    link = ' · <a href="{0}" target="_blank" rel="noopener">source ↗</a>'.format(e(i["url"])) if i.get("url") else ""
    return ('<div class="el-c" data-k="{0}" style="border-left-color:{1}">{2}<div><div class="k">{3}</div><div class="t">{4}</div>'
            '{5}{6}<div class="m">{7}{8}<span class="el-mu">{9}{10}</span></div></div></div>').format(
        i["slug"], e(i["colour"] or "transparent"), when, e(i["kind"]), e(i["area"]),
        '<div class="w">{0}</div>'.format(e(i["sub"])) if i.get("sub") else "",
        '<div class="w">{0}</div>'.format(e(i["line"])) if i.get("line") else "", cd, meta, e(i["src"]), link)


def _chip(party):
    return '<span class="el-chip"><i style="background:{0}"></i>{1}</span>'.format(
        e(us_parties.colour(party)), e(_label(party) or party)) if party else '<span class="el-mu">not recorded</span>'


def page_html(conn, name, today):
    from src import brand
    t = today.isoformat()
    cards = coming_up(conn, today)
    g = next_general(conn, today)
    held = held_general(conn, today)
    up = senate_up(conn, int(g["poll_date"][:4])) if g else []
    vacant = [i for i in cards if i["slug"] == "special"]
    congress = max([r["congress"] for r in _rows(conn, "SELECT congress FROM us_elections WHERE kind = 'house-vacancy'")
                    if r["congress"]] or [None])
    results = specials_held(conn, congress)
    seen = max([r.get("last_seen") or "" for r in _rows(conn, "SELECT last_seen FROM us_elections")] or [""])

    kpis = ('<div class="el-kpis">'
            '<div><b>{0}</b><span>{1}</span></div><div><b>{2}</b><span>House seats vacant now</span></div>'
            '<div><b>{3}</b><span>Senate seats up at the next general election</span></div>'
            '<div><b>{4}</b><span>special elections held in the {5} Congress</span></div></div>').format(
        e(_when(g["poll_date"], False)) if g else "None",
        ('next general election: <span data-cd="{0}">{1}</span>'.format(e(g["poll_date"]), e(_when(g["poll_date"]))))
        if g else "no general election in the store", len(vacant), len(up), len(results),
        e(_ordinal(congress)) if congress else "current")

    kinds = [("", "All"), ("general", "General election"), ("special", "House special elections")]
    present = {i["slug"] for i in cards}
    sec1 = ('<section class="el-sec" id="coming-up"><h2>Coming up</h2><p class="el-lede">The next general election and every '
            'House seat vacant now, soonest first (a seat whose special election is not yet set last). The countdown is worked '
            'out in your browser. Congress cannot be dissolved: the general election\'s day is fixed by statute. A House '
            'vacancy is filled by a special election its state calls; the Senate\'s by an appointment until one.</p>'
            '<div class="el-bar"><div class="el-seg" id="el-upseg">' + "".join(
                '<button data-v="{0}" class="{1}">{2}</button>'.format(k, "on" if not k else "", e(lab)) for k, lab in kinds if not k or k in present) +
            '</div><span class="el-mu" style="font-size:.8rem">{0} listed</span></div>'.format(len(cards)) +
            ('<div class="el-list" id="el-up">' + "".join(_card(i) for i in cards) + '</div>' if cards else
             '<p class="el-empty">No election with a date to come is in the store yet: tools/us_elections.py fills it.</p>') + '</section>')

    if up:
        rows = "".join(
            '<tr><td><b>{0}</b></td><td>{1}</td><td>{2}<br><span class="el-mu">{3}</span></td><td>{4}</td><td class="el-mu">{5}</td></tr>'.format(
                e(STATE_NAMES.get(s["state"], s["state"])), e(s["senate_class"]), _chip(s["party"]), e(s["holder"] or ""),
                "appointed" if s["how"] == "appointment" else "elected" if s["how"] else "",
                e(s["note"] or "a full six-year term")) for s in up)
        sec2 = ('<section class="el-sec" id="senate"><h2>The Senate seats up on {0}</h2><p class="el-lede">{1} seats: class {2}\'s, '
                'whose terms end on 3 January, and any seat an appointee holds until a special election that day, from '
                'congress-legislators. The party is the sitting senator\'s; it says nothing about who is standing.</p>'
                '<div class="el-wrap"><table class="el" style="min-width:0"><tr><th>State</th><th>Class</th><th>Senator now</th>'
                '<th>Holds it by</th><th>Election</th></tr>{3}</table></div></section>').format(
            e(_when(g["poll_date"])), len(up), e(g["senate_class"] or ""), rows)
    else:
        sec2 = ""

    gen_html = ""
    if held:
        gen_html = ('<div class="el-c" data-k="general" style="border-left-color:transparent"><div class="el-d">{0}<b>{1}</b>{2}</div>'
                    '<div><div class="k">General election held</div><div class="t">The {3} Congress</div><div class="w">Polling '
                    'day was {4}. Results are not yet certified: each state counts and certifies its own over the following '
                    'weeks, so this page reports no winner. The members elected reach it from the House Clerk\'s roll and '
                    'congress-legislators once the {3} Congress meets on {5}.</div></div></div>').format(
            e(_when(held["poll_date"])[-8:-5]), e(held["poll_date"][8:10].lstrip("0")), e(held["poll_date"][:4]),
            e(_ordinal(held["congress"])), e(_when(held["poll_date"])), e(_when(held["convenes"])))
    if results:
        rows = "".join(
            '<tr><td>{0}</td><td><b>{1}</b></td><td>{2}<br><span class="el-mu">{3}</span></td><td>{4}<br><span class="el-mu">{5}</span></td>'
            '<td>{6}</td><td class="el-mu">{7}</td></tr>'.format(
                e(_when(r["poll_date"])), e(seat_name(r["state"], r["district"])), _chip(r["now"]), e(r["successor"] or ""),
                _chip(r["was"]), e("{0} ({1}, {2})".format(r["predecessor"] or "", (r["reason"] or "").lower(), _when(r["vacancy_date"]))),
                '<span class="el-tag {0}">{0}</span>'.format(r["result"]) if r["result"] else "",
                "sworn in " + e(_when(r["sworn_date"])) if r["sworn_date"] else "") for r in results)
        spec = ('<div class="el-wrap"><table class="el"><tr><th>Special election</th><th>Seat</th><th>Won by</th><th>Vacated by</th>'
                '<th>Result</th><th></th></tr>' + rows + '</table></div>')
    else:
        spec = '<p class="el-empty">No House special election held in this Congress is in the store.</p>'
    sec3 = ('<section class="el-sec" id="results"><h2>Recent results</h2><p class="el-lede">House special elections of the '
            '{0} Congress, from the House Clerk\'s vacancies page: the winner and the day they were sworn in, against the '
            'member who left (hold or gain by party, where the store records both). {1}</p>{2}<h3>House special elections</h3>{3}'
            '</section>').format(e(_ordinal(congress)) if congress else "current",
                                 "A general election just held is shown as held, with no winner, until its results are "
                                 "certified and the new Congress meets." if held else "", gen_html, spec)

    gl, house = glance(conn)
    by_house = {r["party"]: r["n"] for r in house}
    party_line = lambda by: " · ".join("{0} {1}".format(_label(p) or p or "?", n) for p, n in sorted(  # noqa: E731
        by.items(), key=lambda x: -x[1]) if p)
    rows = '<tr><td><b>House of Representatives</b></td><td>{0}</td><td>2 years</td><td>{1}</td><td class="el-mu">{2}</td></tr>'.format(
        HOUSE_SEATS, e(_when(g["poll_date"])) if g else "", e(party_line(by_house) + "; {0} vacant".format(HOUSE_SEATS - sum(by_house.values())) if by_house else ""))
    rows += "".join('<tr><td><b>{0}</b></td><td>{1}</td><td>6 years</td><td>{2}</td><td class="el-mu">{3}</td></tr>'.format(
        e(label), n, e(year or ""), e(party_line(by))) for label, n, year, by in gl if n)
    sec4 = ('<section class="el-sec" id="glance"><h2>The House and the Senate at a glance</h2><p class="el-lede">Every House seat '
            'is elected every two years; a senator serves six, a third of the Senate (one class) elected at each general '
            'election. The rule: {0} ({1}, in config/us_elections.yaml). Seats by party are the sitting members\' (congress-legislators).</p>'
            '<div class="el-wrap"><table class="el" style="min-width:0"><tr><th>Chamber</th><th>Seats</th><th>Term</th>'
            '<th>Next elected</th><th>Held now</th></tr>{2}</table></div></section>').format(
        e((g or held or {}).get("rule") or "the Tuesday after the first Monday in November of even years"),
        e((g or held or {}).get("statute") or "2 U.S.C. 7"), rows)

    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Elections · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + ep.CSS +
            "</style></head><body>" +
            brand.header("Elections · " + e(name) + " · as of " + e(_when(t)), "Elections") + kpis +
            '<nav class="el-nav"><a href="#coming-up">Coming up</a>' + ('<a href="#senate">Senate seats up</a>' if sec2 else "") +
            '<a href="#results">Recent results</a><a href="#glance">The House and the Senate</a></nav>' + sec1 + sec2 + sec3 + sec4 +
            '<p class="el-foot">Sources: House vacancies and special elections from the House Clerk\'s '
            '<a href="https://clerk.house.gov/Members/ViewVacancies" target="_blank" rel="noopener">vacancies page</a>{0}; '
            'Senate seats, classes and appointments from <a href="https://github.com/unitedstates/congress-legislators" '
            'target="_blank" rel="noopener">congress-legislators</a> (public domain); parties from the store\'s roll of '
            'members. The general election\'s day is the statute\'s. Party colours are the site\'s own.</p>'.format(
                ", read " + e(_when(seen[:10])) if seen else "") +
            "<script>" + ep.JS + "</script></body></html>")


def write(site_dir, code, name, conn, today):
    from src import brand, home_page
    path = os.path.join(site_dir, code, "elections.html")
    if os.path.exists(path):
        os.remove(path)
    if conn is None or code != "us":
        return []
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    if not _rows(conn, "SELECT 1 FROM us_elections LIMIT 1"):
        return []
    page = page_html(conn, name, today)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "{0}/elections.html".format(code)))
    return [path]
