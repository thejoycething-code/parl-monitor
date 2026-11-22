"""Ministers for the Latin America edition's member countries: parse, store
and read (29 October 2026, Chris: "fill all gaps we can"; the Latam
"Ministers and departments" page, /latam/ministers.html).

    tools/pull_latam_ministers.py reads the sources; src/country_ministers_page.py
    draws the page (a tab per member country, as the edition's other pages).
    This module is the part between them, offline and tested on fixtures
    (tests/test_latam_ministers.py).

WHAT IS COLLECTED, AND ONLY THIS: each minister's name, portfolio, start date
and the instrument that appointed them where the source gives them, and the
official page's link. Never an e-mail address, a telephone number, a photo
or a biography: the parsers do not return them and the table has no column
for them.

PERU (www.gob.pe, robots.txt allows /pcm/ and /institucion/): the Presidency
of the Council of Ministers' list (/pcm/ministros: the President of the
Council and the 18 ministers, each a card with name and post), then each
minister's own page (/institucion/<ministry>/funcionarios/<id>-<name>), which
prints "Fecha de inicio" and links the "Norma de nombramiento" (the
Resolución Suprema, e.g. rs-n-223-2026-pcm.pdf). 20 requests a run, PACE_S
apart.

URUGUAY (www.gub.uy, robots.txt allows /<ministry>/institucional/): each of
the 14 ministries' "Estructura del Organismo" page, whose first level names
the minister and the undersecretary (Subsecretario/a). No start date and no
instrument are published there: the page says so. 14 requests a run.

THE OTHER NINE (NOT_COLLECTED): no clean official list our collectors may
read, each for the reason given (probed from the Mac Mini on 29 October
2026). Wikidata is not used (not approved). Presidential systems: no shadow
cabinets.

A refused or unreadable answer is a gap: the rows stored stand, nobody is
marked gone, and the next run asks again. A post a complete read no longer
lists is marked gone (gone_seen, the read's date), as the UK's gov_posts.
"""

from __future__ import annotations

import datetime
import html
import re

FEED = "latam-ministers"
PACE_S = 3.0
MIN_SHARE = 0.5              # a read under half the posts last listed marks nobody gone

PE_LIST = "https://www.gob.pe/pcm/ministros"
PE_BASE = "https://www.gob.pe"
UY_BASE = "https://www.gub.uy"
UY_MINISTRIES = (            # the 14 ministries, in the order of the Ley de Ministerios
    "ministerio-interior", "ministerio-relaciones-exteriores", "ministerio-economia-finanzas",
    "ministerio-defensa-nacional", "ministerio-educacion-cultura", "ministerio-transporte-obras-publicas",
    "ministerio-industria-energia-mineria", "ministerio-trabajo-seguridad-social", "ministerio-salud-publica",
    "ministerio-ganaderia-agricultura-pesca", "ministerio-turismo", "ministerio-vivienda-ordenamiento-territorial",
    "ministerio-desarrollo-social", "ministerio-ambiente")
UY_PAGE = UY_BASE + "/{0}/institucional/estructura-del-organismo"

COLLECTED = ("pe", "uy")
SOURCES = {
    "pe": ("gob.pe, Presidencia del Consejo de Ministros", PE_LIST),
    "uy": ("gub.uy, each ministry's Estructura del Organismo", UY_BASE + "/ministerios"),
}
# Why each other member has no list (the Mac Mini's probes, 29 October 2026).
NOT_COLLECTED = {
    "cl": "gob.cl, the Government's cabinet page, answers our collectors with a Cloudflare 403.",
    "co": "The Presidency's cabinet page (presidencia.gov.co) returns an empty list without a browser.",
    "ec": "The Presidency's and the ministries' sites are behind an Incapsula challenge.",
    "gt": "The Government's sites are behind a Cloudflare challenge.",
    "hn": "The Government's sites are behind a Cloudflare challenge.",
    "pa": "The Presidency's site is behind an Incapsula challenge.",
    "do": "The Presidency's site does not list the ministers by name.",
    "sv": "The Presidency's site publishes no list of ministers our collectors can read.",
    "bo": "The Ministry of the Presidency publishes the cabinet only as an image (PNG).",
}

_MONTHS = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8, "set": 9, "sep": 9,
           "oct": 10, "nov": 11, "dic": 12}
_HONORIFIC = re.compile(r"^(?:(?:Dra?|Cra?|Ing|Lic|Mag|Ec|Prof|Arq|Esc|Gral|Sr|Sra|Mtro|Mtra|MBA|PhD|Psic|Embajador|Embajadora)\.?\s+)+",
                        re.I)

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS latam_gov_posts (
        cc             TEXT NOT NULL,      -- 'pe', 'uy'
        post_key       TEXT NOT NULL,      -- pe: the official's gob.pe id '261411'; uy: '<ministry>/minister'
        role           TEXT NOT NULL,      -- 'minister' (incl. Peru's President of the Council) / 'undersecretary'
        title          TEXT,               -- the post as the source prints it: 'Ministro de Educación'
        body           TEXT,               -- the ministry: 'Ministerio de Educación'
        name           TEXT,               -- as printed, honorifics dropped: 'José Antonio Chang Escobedo'
        started        TEXT,               -- ISO date, where the source gives one (Peru's 'Fecha de inicio')
        instrument     TEXT,               -- the appointing norm: 'R.S. N.° 229-2026-PCM'
        instrument_url TEXT,
        url            TEXT,               -- the official page read
        position       INTEGER,            -- the source's order
        first_seen     TEXT,
        last_seen      TEXT,
        gone_seen      TEXT,               -- the read that no longer listed it
        PRIMARY KEY (cc, post_key)
    )""",
)
TABLES = ("latam_gov_posts",)


def ensure_schema(conn):
    for statement in SCHEMA:
        conn.execute(statement)
    conn.commit()
    return conn


class Unreadable(ValueError):
    """A page that answered but is not the page we know."""


def _text(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def plain_name(name):
    return _HONORIFIC.sub("", " ".join((name or "").split())).strip()


def es_date(text):
    """'28 jul 2026' / '3 de setiembre de 2025' -> '2026-07-28', else None."""
    m = re.search(r"(\d{1,2})\s+(?:de\s+)?([a-záéíóú]{3,})\.?\s+(?:de\s+|del\s+)?(\d{4})", (text or "").lower())
    if not m or m.group(2)[:3] not in _MONTHS:
        return None
    try:
        return datetime.date(int(m.group(3)), _MONTHS[m.group(2)[:3]], int(m.group(1))).isoformat()
    except ValueError:
        return None


# -- Peru ----------------------------------------------------------------------------

def parse_pe_list(page):
    """[{post_key, name, title, path}] from /pcm/ministros, in the page's order."""
    out = []
    for m in re.finditer(r'href="(/institucion/([a-z0-9-]+)/funcionarios/(\d+)-[^"]*)"[^>]*>\s*<h3[^>]*>(.*?)</h3>\s*</a>'
                         r'\s*<p[^>]*>(.*?)</p>', page or "", re.S):
        path, _inst, oid, name, title = m.groups()
        if any(r["post_key"] == oid for r in out):
            continue
        out.append({"post_key": oid, "name": plain_name(_text(name)), "title": _text(title), "path": path})
    if len(out) < 10 or "Ministros del Per" not in (page or ""):
        raise Unreadable("gob.pe's ministers page listed {0} minister(s); the page we know lists 19".format(len(out)))
    return out


def _instrument(filename):
    """'8424650-1-rs-n-223-2026-pcm%282%29.pdf' -> 'R.S. N.° 223-2026-PCM'."""
    m = re.search(r"(rs|rm|ds)-n-?(\d+)-(\d{4})-([a-z]+)", (filename or "").lower())
    if not m:
        return None
    kind = {"rs": "R.S.", "rm": "R.M.", "ds": "D.S."}[m.group(1)]
    return "{0} N.° {1}-{2}-{3}".format(kind, m.group(2), m.group(3), m.group(4).upper())


def parse_pe_official(page):
    """{started, instrument, instrument_url, body} from a minister's gob.pe page.
    Nothing else on the page (its e-mail, telephone, photo and summary) is read."""
    page = page or ""
    m = re.search(r"Fecha de inicio:\s*</span>\s*<span[^>]*>([^<]+)</span>", page)
    if not m:
        raise Unreadable("no 'Fecha de inicio' on the official's page")
    norm = re.search(r'<a download="([^"]*)"[^>]*aria-label="Norma de nombramiento[^"]*"[^>]*href="([^"]+)"', page) or \
        re.search(r'<a[^>]*download="([^"]*)"[^>]*href="([^"]+)"[^>]*>(?:(?!</a>).)*Norma de nombramiento', page, re.S)
    body = re.search(r'<h2[^>]*>\s*<a[^>]*aria_label="Ir a la p[^"]*"[^>]*>([^<]+)</a>\s*</h2>', page)
    return {"started": es_date(m.group(1)),
            "instrument": _instrument(norm.group(1)) if norm else None,
            "instrument_url": html.unescape(norm.group(2)) if norm else None,
            "body": _text(body.group(1)) if body else None}


# -- Uruguay -------------------------------------------------------------------------

def parse_uy_structure(page, slug):
    """[{post_key, role, title, body, name}] from a ministry's Estructura del
    Organismo: the minister and the undersecretary, the tree's first level."""
    page = page or ""
    top = re.search(r'<li class="lvlOne">(.*?)<ul>', page, re.S)
    if top:
        block = top.group(1)
        body = re.search(r"<h3>(.*?)</h3>", block, re.S)
        pairs = re.findall(r"<h4>(.*?)</h4>.*?<h5>(.*?)</h5>", block, re.S)
    else:
        # The Ministry of Economy redirects to an "Autoridades" list instead
        # (29 October 2026): a card per authority, name then post.
        pairs = [(t, n) for n, t in re.findall(r'<span class="Box-title">(.*?)</span>\s*<span class="Box-info">(.*?)</span>',
                                               page, re.S)]
        logo = re.search(r'<span class="Logo-role">(.*?)</span>\s*<span>(.*?)</span>', page, re.S)
        body = None
        if not pairs:
            raise Unreadable("no organisation tree on {0}'s Estructura del Organismo".format(slug))
    out = []
    if body is None and not top:
        body_text = (_text(logo.group(1)) + " " + _text(logo.group(2))) if logo else None
    else:
        body_text = _text(body.group(1)) if body else None
    for title, name in pairs:
        title, name = _text(title), plain_name(_text(name))
        low = title.lower()
        role = "minister" if low.startswith("ministr") else "undersecretary" if low.startswith("subsecretari") else None
        if role and name and not any(r["role"] == role for r in out):
            out.append({"post_key": "{0}/{1}".format(slug, role), "role": role, "title": title,
                        "body": body_text, "name": name})
    if not any(r["role"] == "minister" for r in out):
        raise Unreadable("{0}'s Estructura del Organismo names no minister".format(slug))
    return out


# -- storing -------------------------------------------------------------------------

def store(conn, cc, rows, stamp, complete=True):
    """Upsert one read of a country's posts and, when the read is complete and
    not under MIN_SHARE of the last, mark gone the posts it no longer lists.
    Returns (stored, gone); gone is None when nobody could be marked."""
    ensure_schema(conn)
    before = conn.execute("SELECT COUNT(*) FROM latam_gov_posts WHERE cc = ? AND gone_seen IS NULL", (cc,)).fetchone()[0]
    for n, r in enumerate(rows):
        conn.execute(
            "INSERT INTO latam_gov_posts (cc, post_key, role, title, body, name, started, instrument, instrument_url, url, "
            "position, first_seen, last_seen, gone_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,NULL) "
            "ON CONFLICT(cc, post_key) DO UPDATE SET role = excluded.role, title = excluded.title, body = excluded.body, "
            "name = excluded.name, started = COALESCE(excluded.started, latam_gov_posts.started), "
            "instrument = COALESCE(excluded.instrument, latam_gov_posts.instrument), "
            "instrument_url = COALESCE(excluded.instrument_url, latam_gov_posts.instrument_url), url = excluded.url, "
            "position = excluded.position, last_seen = excluded.last_seen, gone_seen = NULL",
            (cc, r["post_key"], r.get("role") or "minister", r.get("title"), r.get("body"), r.get("name"), r.get("started"),
             r.get("instrument"), r.get("instrument_url"), r.get("url"), r.get("position", n), stamp, stamp))
    gone = None
    if complete and (not before or len(rows) >= before * MIN_SHARE):
        gone = conn.execute("UPDATE latam_gov_posts SET gone_seen = ? WHERE cc = ? AND gone_seen IS NULL AND last_seen < ?",
                            (stamp[:10], cc, stamp)).rowcount
    conn.commit()
    return len(rows), gone


# -- reading (the page) ----------------------------------------------------------------

def _rows(conn, sql, args=()):
    try:
        cur = conn.execute(sql, args)
    except Exception:                                       # noqa: BLE001 - a store without the table
        return []
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def current(conn, cc):
    """The country's posts listed at its last read, in the source's order."""
    return _rows(conn, "SELECT * FROM latam_gov_posts WHERE cc = ? AND gone_seen IS NULL ORDER BY position, post_key", (cc,))


def recent(conn, cc, today, days):
    """[(date, verb, row, dated)] newest first: 'in' (a start date in the
    window, the source's), 'listed' (first listed after the first read, the
    read's date), 'gone' (no longer listed). The first read is the baseline."""
    cut = (today - datetime.timedelta(days=days)).isoformat()
    t = today.isoformat()
    rows = _rows(conn, "SELECT * FROM latam_gov_posts WHERE cc = ?", (cc,))
    base = min([(r["first_seen"] or "")[:10] for r in rows] or [""])
    out = []
    for r in rows:
        if r["started"] and cut <= r["started"] <= t:
            out.append((r["started"], "in", r, True))
        elif (r["first_seen"] or "")[:10] > base and cut <= r["first_seen"][:10] <= t:
            out.append((r["first_seen"][:10], "listed", r, False))
        if r["gone_seen"] and cut <= r["gone_seen"] <= t:
            out.append((r["gone_seen"], "gone", r, False))
    return sorted(out, key=lambda x: (x[0], x[2]["position"] or 0), reverse=True)


def last_read(conn):
    got = _rows(conn, "SELECT MAX(last_seen) AS s FROM latam_gov_posts")
    return got[0]["s"] if got else None


# -- the page (src/country_ministers_page.py, BUILDERS['latam']) ---------------------

GREY = "#5B6770"
ROLE_LABEL = {"minister": "Ministers", "undersecretary": "Undersecretaries"}


def _country(cc):
    from src import country_site
    return country_site._cc_name(cc)


def _person(mp, r, extra=""):
    bits = [mp.e(r["title"] or "")]
    if r["body"] and r["body"].lower() not in (r["title"] or "").lower():
        bits.append(mp.e(r["body"]))
    if r["started"]:
        bits.append("since " + mp.e(mp._day(r["started"])))
    links = []
    if r["instrument"]:
        links.append('<a href="{0}" target="_blank" rel="noopener">{1} ↗</a>'.format(mp.e(r["instrument_url"] or r["url"]),
                                                                                      mp.e(r["instrument"])))
    if r["url"]:
        links.append('<a href="{0}" target="_blank" rel="noopener">official page ↗</a>'.format(mp.e(r["url"])))
    sub = " · ".join(b for b in bits if b) + ("<br>" + " · ".join(links) if links else "") + extra
    return '<div class="mn-p" data-q="{0}">{1}<span><b>{2}</b><br><small>{3}</small></span></div>'.format(
        mp.e(" ".join([r["name"] or "", r["title"] or "", r["body"] or ""]).lower()), mp._face(None, r["name"], GREY),
        mp.e(r["name"] or ""), sub)


def _card(mp, heading, note, people):
    return ('<article class="mn-c mn-wide"><h3>{0}</h3><p class="mn-s">{1}</p><div class="mn-team">{2}</div>'
            '</article>').format(mp.e(heading), note, "".join(_person(mp, r) for r in people))


def _recent_html(mp, conn, cc, today, days):
    verbs = {"in": ("Appointed", "in"), "listed": ("First listed", "in"), "gone": ("No longer listed", "out")}
    rows = "".join(
        '<div class="mn-ch" data-q="{0}"><span class="mn-d">{1}</span><span class="mn-k {2}">{3}</span><span>{4} · {5}{6}</span></div>'.format(
            mp.e(((r["name"] or "") + " " + (r["title"] or "")).lower()), mp.e(mp._day(when)), verbs[verb][1], verbs[verb][0],
            mp.e(r["name"] or ""), mp.e(r["title"] or ""),
            "" if dated else ' <small>(the day our weekly read noticed; the source gives no date)</small>')
        for when, verb, r, dated in recent(conn, cc, today, days))
    return rows or '<p class="mn-empty">No appointment or departure in the last {0} days, as the source shows them.</p>'.format(days)


def _pe_html(mp, conn, today, days):
    rows = current(conn, "pe")
    if not rows:
        return '<p class="mn-empty">No ministers collected yet (tools/pull_latam_ministers.py).</p>'
    dated = sum(1 for r in rows if r["started"])
    note = ("The President of the Council of Ministers and the {0} ministers, in the order of gob.pe's list, each with the "
            "start date and the appointing resolution (Resolución Suprema) their official page gives ({1} of {2} dated). "
            "Read {3}.").format(len(rows) - 1, dated, len(rows), mp.e(mp._day((last_read(conn) or "")[:10])))
    return (_card(mp, "The Council of Ministers", note, rows) +
            '<div class="mn-c mn-wide"><h3>Recent changes</h3><p class="mn-s">The last {0} days: start dates are '
            'gob.pe\'s; a minister first listed or no longer listed is dated by our weekly read.</p>{1}</div>'.format(
                days, _recent_html(mp, conn, "pe", today, days)))


def _uy_html(mp, conn, today, days):
    rows = current(conn, "uy")
    if not rows:
        return '<p class="mn-empty">No ministers collected yet (tools/pull_latam_ministers.py).</p>'
    mins = [r for r in rows if r["role"] == "minister"]
    subs = [r for r in rows if r["role"] == "undersecretary"]
    return (_card(mp, "Ministers", "The {0} ministers, one per ministry, as each ministry's Estructura del Organismo on "
                  "gub.uy names them. gub.uy gives no start date or appointing resolution, so none is shown.".format(len(mins)),
                  mins) +
            (_card(mp, "Undersecretaries", "The {0} undersecretaries (subsecretarios), each ministry's second, from the "
                   "same pages.".format(len(subs)), subs) if subs else "") +
            '<div class="mn-c mn-wide"><h3>Recent changes</h3><p class="mn-s">The last {0} days, dated by our weekly read '
            '(gub.uy gives no dates).</p>{1}</div>'.format(days, _recent_html(mp, conn, "uy", today, days)))


def sections(conn, code, today, days=120):
    """(sections, seen, foot) for country_ministers_page: a tab per member
    country, the collected ones first."""
    from src import country_site, ministers_page as mp
    members = country_site.members(code)
    order = [cc for cc in COLLECTED if cc in members] + [cc for cc in members if cc not in COLLECTED]
    out = []
    for cc in order:
        if cc == "pe":
            inner = _pe_html(mp, conn, today, days)
        elif cc == "uy":
            inner = _uy_html(mp, conn, today, days)
        else:
            inner = ('<div class="mn-c mn-wide"><h3>Not collected</h3><p class="mn-s">{0} {1}</p></div>'.format(
                mp.e(NOT_COLLECTED.get(cc, "No official list our collectors can read.")),
                "Wikidata is not used. The country has a presidential system, so there is no shadow cabinet."))
        out.append((cc, _country(cc), "", inner))
    foot = ("Peru: gob.pe (Presidencia del Consejo de Ministros' list and each minister's page: start date and appointing "
            "resolution). Uruguay: each ministry's Estructura del Organismo on gub.uy. Only names, posts, dates, the "
            "appointing instrument and links are kept: no contact details. Read weekly with each country's job; the other "
            "members are not collected, each for the reason its tab gives.")
    return tuple(out), last_read(conn), foot
