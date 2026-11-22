"""Who holds each government post in the European editions: parse, store and
read (29 October 2026, Chris: "fill all gaps we can"; the Ministers pages of
the EU and the European country editions).

    tools/pull_intl_ministers.py <cc> reads the sources; src/intl_ministers_page.py
    draws /<cc>/ministers.html through src/country_ministers_page.py. This
    module is the part between them, offline and tested on fixtures
    (tests/test_intl_ministers.py).

ONE TABLE FOR EVERY EDITION. gov_posts_intl holds one row per edition, kind,
person and post (`cc`, `kind` 'cabinet' or 'junior', `person` the source's
own id where it has one, else a slug of the name, `title` as the source
prints it). `started`/`ended` are the source's own dates; where a source gives
none they stay NULL and a change is dated by the weekly read (first_seen /
gone_seen), as the UK's gov_posts and Canada's parliamentary secretaries.
gov_posts_intl_reads keeps what a day-by-day source said (Spain's BOE).
A read that fails, or lists under MIN_SHARE of the open posts it last listed,
marks nobody gone; a refused source is a gap, never a workaround.

PEOPLE are matched to the edition's own members at draw time
(member_profiles.SPECS[cc].members, the store's ids): equal name words,
unique, else one name's words inside the other's (two words at least),
unique, else nothing. The EU's Commissioners are matched to MEPs on equal
name words only. No spouse or family detail is stored: profile pages are
read for a date (and the Netherlands' party line) and nothing else.

SOURCES (all through the project's HttpClient, robots_guard and User-Agent,
2.5 s apart or the host's Crawl-delay; probed from the Mini 29 October 2026):

  eu  the Publications Office's EU Whoiswho, SPARQL
      (publications.europa.eu/webapi/rdf/sparql; robots.txt allows it), the
      memberships of corporate-body COM_COLL: 27 Members of the College with
      the English portfolio, euvoc:order and start/end dates. CC BY 4.0.
  it  the Camera dei deputati's SPARQL (dati.camera.it, a documented API):
      ocd:membroGoverno of legislature 19, role, title, start and end dates
      (ministers, vice-ministers, under-secretaries). CC BY.
  es  La Moncloa's Composición del Gobierno (schema.org jobTitle, the
      Council of Ministers); dates from the BOE's open-data API, the day's
      sumario (boe.es/datosabiertos/api/boe/sumario/YYYYMMDD), section 2A,
      the Reales Decretos de nombramiento, read a bounded number of days a
      run back to 16 November 2023; a collective decree's text from
      /diario_boe/txt.php (xml.php is disallowed by robots.txt).
  pt  portugal.gov.pt: the Prime Minister's page, each area's ministro page
      and its secretários de estado pages (the composition page itself is
      drawn by a script); each page's officialInfo carries the start date.
  nl  rijksoverheid.nl: the bewindspersonen list and each person's page, whose
      Loopbaan opens with the date of appointment ("Benoeming ... tot").
  be  belgium.be: Samenstelling en bevoegdheidsverdeling van de federale
      regering (no dates; the Moniteur is not used, permission pending).
  at  bundeskanzleramt.gv.at: Bundesministerinnen und Bundesminister,
      Staatssekretärinnen und Staatssekretäre (one page; no dates).
  ch  admin.ch: the seven members of the Federal Council (party, canton,
      department, the year elected) and the Federal Chancellor.
  pl  gov.pl: Skład Rady Ministrów (no dates).
  hr  vlada.gov.hr: Članovi Vlade (no dates).
  hu  kormany.hu: A kormány tagjai (no dates; /publicapi is not used).
  de  bundesregierung.de: the Federal Cabinet and each member's Lebenslauf
      ("Seit dem 6. Mai 2025 Bundesminister ..."); no Parliamentary State
      Secretaries are listed there.

Not built: France (info.gouv.fr answers with a Cloudflare challenge), Slovakia
(vlada.gov.sk behind a WAF).
"""

from __future__ import annotations

import datetime
import html as _html
import json
import re
import urllib.parse

MIN_SHARE = 0.5
UA_PACE_S = 2.5

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS gov_posts_intl (
        cc           TEXT NOT NULL,      -- the edition: 'eu', 'it', 'es', ...
        kind         TEXT NOT NULL,      -- 'cabinet' / 'junior' (state secretaries, sottosegretari ...)
        person       TEXT NOT NULL,      -- the source's id ('p308838', 'COM_0000C6C02') or a slug of the name
        title        TEXT NOT NULL,      -- the post as the source prints it
        name         TEXT,
        portfolio    TEXT,               -- the department or member state, where the source names one
        party        TEXT,               -- where the source itself gives it
        rank         INTEGER,            -- the source's order
        started      TEXT,               -- the source's own date (NULL when it gives none)
        ended        TEXT,
        source       TEXT,               -- 'whoiswho', 'camera-sparql', 'moncloa+boe', ...
        url          TEXT,               -- the page or record read
        note         TEXT,               -- 'Federal Councillor since 2016', the BOE decrees ...
        first_seen   TEXT,
        last_seen    TEXT,
        gone_seen    TEXT,               -- the day a complete read no longer listed it
        PRIMARY KEY (cc, kind, person, title)
    )""",
    """CREATE TABLE IF NOT EXISTS gov_posts_intl_reads (
        cc           TEXT NOT NULL,
        source       TEXT NOT NULL,      -- 'boe'
        day          TEXT NOT NULL,      -- the issue read: '2023-11-21'
        items        TEXT,               -- JSON: what it said that matters here
        read_at      TEXT,
        PRIMARY KEY (cc, source, day)
    )""",
    "CREATE INDEX IF NOT EXISTS gov_posts_intl_cc ON gov_posts_intl (cc, gone_seen)",
)
TABLES = ("gov_posts_intl", "gov_posts_intl_reads")


def ensure_schema(conn):
    for statement in SCHEMA:
        conn.execute(statement)
    conn.commit()
    return conn


class Unreadable(ValueError):
    """The source answered with something that is not its list."""


def feed(cc):
    return "{0}-ministers".format(cc)


# -- text helpers ------------------------------------------------------------------

def _txt(fragment):
    s = re.sub(r"<[^>]+>", " ", fragment or "")
    return re.sub(r"\s+", " ", _html.unescape(s)).replace("\xa0", " ").strip()


def _clean_html(page):
    page = re.sub(r"<!--.*?-->", "", page or "", flags=re.S)
    return re.sub(r"<(script|style|noscript)\b.*?</\1>", "", page, flags=re.S | re.I)


def fold(text):
    from src.noise import fold as _fold
    return _fold(text or "")


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", fold(text)).strip("-")


PARTICLES = {"von", "der", "den", "van", "de", "di", "del", "della", "da", "du", "la", "le", "dos", "das", "e", "y"}


def nice_case(text):
    """'VON DER LEYEN' -> 'von der Leyen' (after the first word), 'MCGRATH' ->
    'McGrath', "DELL'UTRI" -> "Dell'Utri": for sources that print surnames
    in capitals."""
    out = []
    for i, word in enumerate((text or "").split()):
        low = word.lower()
        if i and low in PARTICLES:
            out.append(low)
            continue
        parts = re.split(r"([-'’])", low)
        word = "".join(p[:1].upper() + p[1:] if p not in "-'’" else p for p in parts)
        if re.match(r"^Mc[a-z]", word):
            word = "Mc" + word[2:3].upper() + word[3:]
        out.append(word)
    return " ".join(out)


TITLES_RE = re.compile(r"^(?:(?:Univ\.-)?Prof\.|Dr\.|Mag\.|MMag\.|DI|Dipl\.-Ing\.|Ing\.|Mr\.|mr\.|drs\.|ir\.|dr\.)"
                       r"(?:\s*\w{1,3}\.?)?$")


def clean_name(name):
    """'Mag. Dr. Wolfgang Hattmannsdorfer' -> 'Wolfgang Hattmannsdorfer';
    'Andreas Babler, MSc' -> 'Andreas Babler'; 'De heer Bart De Wever' ->
    'Bart De Wever'."""
    name = re.sub(r"\s+", " ", (name or "").replace("\xa0", " ")).strip()
    name = re.sub(r"^(De heer|Mevrouw|Dhr\.|Mevr\.)\s+", "", name)
    name = name.split(",")[0].strip()
    words = name.split()
    while words and (re.match(r"^[A-Za-z]{1,6}\.(?:[a-z]{1,3})?$", words[0]) or words[0] in ("DI", "MMag", "Mag", "Dr")):
        words.pop(0)
    return " ".join(words).strip()


MONTHS = {
    # Dutch, German, Spanish, Portuguese, Italian, French: month name -> number
    "januari": 1, "februari": 2, "maart": 3, "april": 4, "mei": 5, "juni": 6, "juli": 7, "augustus": 8,
    "september": 9, "oktober": 10, "november": 11, "december": 12,
    "januar": 1, "jänner": 1, "februar": 2, "märz": 3, "maerz": 3, "mai": 5,
    "dezember": 12,
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
    "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def day_from(d, month, y):
    m = MONTHS.get((month or "").lower())
    if not m:
        return None
    try:
        return datetime.date(int(y), m, int(d)).isoformat()
    except ValueError:
        return None


def _iso8(value):
    """'20221023' / '20250605T000000Z' / '2024-12-01' -> '2022-10-23'; None for
    nothing or Sitecore's year one."""
    v = (value or "").strip()
    hit = re.match(r"^(\d{4})-?(\d{2})-?(\d{2})", v)
    if not hit or hit.group(1) in ("0001", "9999"):
        return None
    return "{0}-{1}-{2}".format(*hit.groups())


def post(kind, person, name, title, rank, **kw):
    row = {"kind": kind, "person": person, "name": name, "title": (title or "").strip(), "rank": rank,
           "portfolio": None, "party": None, "started": None, "ended": None, "url": None, "note": None}
    row.update(kw)
    return row


# -- EU: Whoiswho SPARQL ---------------------------------------------------------------

EU_SPARQL = "https://publications.europa.eu/webapi/rdf/sparql"
EU_QUERY = """PREFIX org: <http://www.w3.org/ns/org#>
PREFIX euvoc: <http://publications.europa.eu/ontology/euvoc#>
PREFIX foaf: <http://xmlns.com/foaf/0.1/>
SELECT DISTINCT ?m ?person ?name ?given ?family ?start ?end ?order ?pos ?country ?status WHERE {
  ?m org:organization <http://publications.europa.eu/resource/authority/corporate-body/COM_COLL> ;
     org:member ?person .
  ?person foaf:name ?name .
  OPTIONAL { ?person foaf:givenName ?given }
  OPTIONAL { ?person foaf:familyName ?family }
  OPTIONAL { ?m euvoc:startDate ?start }
  OPTIONAL { ?m euvoc:endDate ?end }
  OPTIONAL { ?m euvoc:order ?order }
  OPTIONAL { ?m euvoc:status ?status }
  OPTIONAL { ?m euvoc:represents ?country }
  OPTIONAL { ?m euvoc:positionComplement ?pos FILTER(lang(?pos) = 'en') }
} ORDER BY ?order"""
EU_COUNTRIES = {
    "AUT": "Austria", "BEL": "Belgium", "BGR": "Bulgaria", "HRV": "Croatia", "CYP": "Cyprus", "CZE": "Czechia",
    "DNK": "Denmark", "EST": "Estonia", "FIN": "Finland", "FRA": "France", "DEU": "Germany", "GRC": "Greece",
    "HUN": "Hungary", "IRL": "Ireland", "ITA": "Italy", "LVA": "Latvia", "LTU": "Lithuania", "LUX": "Luxembourg",
    "MLT": "Malta", "NLD": "Netherlands", "POL": "Poland", "PRT": "Portugal", "ROU": "Romania", "SVK": "Slovakia",
    "SVN": "Slovenia", "ESP": "Spain", "SWE": "Sweden"}


def sparql_url(endpoint, query):
    return endpoint + "?" + urllib.parse.urlencode({"query": query, "format": "application/sparql-results+json"})


def _bindings(payload):
    rows = ((payload or {}).get("results") or {}).get("bindings") if isinstance(payload, dict) else None
    if not isinstance(rows, list) or not rows:
        raise Unreadable("no SPARQL bindings in the answer")
    return [{k: (v or {}).get("value") for k, v in b.items()} for b in rows]


def parse_eu(payload):
    """The College's current memberships, one post per membership (a person
    the Office spells two ways keeps the shorter spelling)."""
    by_m = {}
    for b in _bindings(payload):
        if "CURRENT" not in (b.get("status") or "CURRENT"):
            continue
        given = (b.get("given") or "").strip()
        name = nice_case((given + " " + b["family"]) if b.get("family") else (b.get("name") or ""))
        got = by_m.get(b["m"])
        if got and len(got["name"]) <= len(name):
            continue
        iso3 = (b.get("country") or "").rsplit("/", 1)[-1]
        by_m[b["m"]] = post("cabinet", (b.get("person") or b["m"]).rsplit("/", 1)[-1], name,
                            b.get("pos") or "Member of the Commission", int(b.get("order") or 999),
                            portfolio=EU_COUNTRIES.get(iso3, iso3 or None), started=_iso8(b.get("start")),
                            ended=_iso8(b.get("end")), url="https://commission.europa.eu/about/organisation/college-commissioners_en")
    if not by_m:
        raise Unreadable("no current College memberships")
    return sorted(by_m.values(), key=lambda r: (r["rank"], r["name"]))


# -- Italy: the Camera's SPARQL -------------------------------------------------------

IT_SPARQL = "https://dati.camera.it/sparql"
IT_LEGISLATURE = 19
IT_QUERY = """PREFIX ocd: <http://dati.camera.it/ocd/>
PREFIX foaf: <http://xmlns.com/foaf/0.1/>
PREFIX dc: <http://purl.org/dc/elements/1.1/>
SELECT DISTINCT ?m ?persona ?first ?surname ?role ?title ?start ?end ?organo WHERE {
  ?m a ocd:membroGoverno ; ocd:rif_leg <http://dati.camera.it/ocd/legislatura.rdf/repubblica_%d> ;
     ocd:membroGoverno ?role ; ocd:rif_persona ?persona ; ocd:startDate ?start .
  OPTIONAL { ?m ocd:endDate ?end }
  OPTIONAL { ?m dc:title ?title }
  OPTIONAL { ?m ocd:rif_organoGoverno ?organo }
  OPTIONAL { ?m foaf:firstName ?first }
  OPTIONAL { ?m foaf:surname ?surname }
} ORDER BY ?organo ?start""" % IT_LEGISLATURE
IT_ROLES = (("PRESIDENTE DEL CONSIGLIO", "cabinet", 0), ("VICEPRESIDENTE DEL CONSIGLIO", "cabinet", 1),
            ("MINISTRO SENZA PORTAFOGLIO", "cabinet", 3), ("MINISTRO", "cabinet", 2),
            ("VICE MINISTRO", "junior", 4), ("SOTTOSEGRETARIO DI STATO", "junior", 5))


def parse_it(payload):
    """Every government post of the legislature, ended ones with their end
    date (so a departure carries the Camera's date)."""
    out = {}
    for b in _bindings(payload):
        role = (b.get("role") or "").strip().upper()
        kind, order = next(((k, o) for r, k, o in IT_ROLES if role == r), ("junior", 6))
        title = re.sub(r"\s*\(\d{2}\.\d{2}\.\d{4}(?:-\d{2}\.\d{2}\.\d{4})?\)\s*$", "",
                       b.get("title") or role.capitalize())
        title = re.sub(r"\s+", " ", title).strip()
        person = (b.get("persona") or "").rsplit("/", 1)[-1]
        if not person:
            continue
        started = _iso8(b.get("start"))
        key = (kind, person, title)
        organo = (b.get("organo") or "").rsplit("_", 1)[-1]
        row = post(kind, person, nice_case("{0} {1}".format(b.get("first") or "", b.get("surname") or "")), title,
                   order * 1000 + (int(organo) if organo.isdigit() else 999), started=started,
                   ended=_iso8(b.get("end")), url="https://dati.camera.it/ocd/" + (b.get("m") or "").rsplit("/ocd/", 1)[-1])
        got = out.get(key)
        if got and (got["started"] or "") >= (started or ""):
            continue                                        # the latest spell of the same post
        out[key] = row
    if not out:
        raise Unreadable("no government members")
    return sorted(out.values(), key=lambda r: (r["rank"], r["started"] or "", r["name"]))


# -- Spain: La Moncloa and the BOE -----------------------------------------------------

ES_URL = "https://www.lamoncloa.gob.es/gobierno/composiciondelgobierno/Paginas/index.aspx"
BOE_SUMARIO = "https://www.boe.es/datosabiertos/api/boe/sumario/{0}"
BOE_TXT = "https://www.boe.es/diario_boe/txt.php?id={0}"
BOE_FROM = datetime.date(2023, 11, 16)          # the day before Sánchez's investiture decree
BOE_RECENT_DAYS = 21                            # new issues are read first


def parse_es(page):
    out = []
    for m in re.finditer(r'<meta content="([^"]*)" property="jobTitle" />\s*<meta content="([^"]*)" property="name" />'
                         r'(?:\s*<meta content="[^"]*" property="image" />)?\s*<meta content="([^"]*)" property="url" />',
                         page or ""):
        title, name, url = (_html.unescape(m.group(i)).strip() for i in (1, 2, 3))
        if name == "Gobierno" or not title:
            continue
        out.append(post("cabinet", slug(name), name, title, len(out), url=url))
    if len(out) < 5:
        raise Unreadable("La Moncloa's page lists {0} member(s)".format(len(out)))
    return out


def _as_list(x):
    return x if isinstance(x, list) else ([x] if x else [])


NOMBRA = re.compile(r"por el que se nombra (?P<post>.+?) a (?:don|doña) (?P<name>[^.;]+?)\.?$")
COLLECTIVE = re.compile(r"por el que se nombran Ministr[oa]s del Gobierno")
DECREE = re.compile(r"Real Decreto \d+/(?P<y>\d{4}), de (?P<d>\d{1,2}) de (?P<m>\w+)")


def _items(node, out):
    """Every item (a dict with a 'titulo') under `node`, in order."""
    if isinstance(node, list):
        for x in node:
            _items(x, out)
    elif isinstance(node, dict):
        if "titulo" in node and "identificador" in node:
            out.append(node)
            return
        for v in node.values():
            _items(v, out)


def parse_boe_sumario(payload):
    """The day's appointments to the Government in section 2A (any
    department: the President's own decree is the Head of State's):
    [{id, date, post, name, collective, url}]. date is the decree's own."""
    data = (payload or {}).get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict) or "sumario" not in data:
        raise Unreadable("no sumario in the answer")
    out = []
    for diario in _as_list(data["sumario"].get("diario")):
        for sec in _as_list(diario.get("seccion")):
            if sec.get("codigo") != "2A":
                continue
            items = []
            _items(sec, items)                          # 'item' sits under epigrafe, departamento or its 'texto'
            for it in items:
                title = (it.get("titulo") or "").strip()
                dec = DECREE.search(title)
                when = day_from(dec.group("d"), dec.group("m"), dec.group("y")) if dec else None
                url = it.get("url_html")
                url = url.get("texto") if isinstance(url, dict) else url
                if COLLECTIVE.search(title):
                    out.append({"id": it.get("identificador"), "date": when, "post": None, "name": None,
                                "collective": True, "url": url or BOE_TXT.format(it.get("identificador"))})
                    continue
                hit = NOMBRA.search(title)
                if hit and re.search(r"Ministr|Vicepresident|Presidente del Gobierno", hit.group("post")):
                    out.append({"id": it.get("identificador"), "date": when, "post": hit.group("post").strip(),
                                "name": hit.group("name").strip(), "collective": False, "url": url})
    return out


def parse_boe_collective(page):
    """The posts and names of a collective decree's text: 'Ministro de
    Defensa, a doña Margarita Robles Fernández.'"""
    out = []
    for para in re.findall(r"<p[^>]*>(.*?)</p>", page or "", re.S):
        t = _txt(para)
        hit = re.match(r"^(?P<post>(?:Vicepresident|Ministr)[^,]*(?:,[^,]*?)*?),? a (?:don|doña) (?P<name>[^.]+)\.?$", t)
        if hit:
            out.append((hit.group("post").strip(), hit.group("name").strip()))
    return out


def _es_norm(text):
    t = " " + fold(text).lower() + " "
    for a, b in (("ministra", "ministro"), ("vicepresidenta", "vicepresidente"), ("primera", "primero"),
                 ("segunda", "segundo"), ("tercera", "tercero"), ("cuarta", "cuarto"), (" del gobierno", "")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9 ]+", " ", re.sub(r"\s+", " ", t)).strip()


def es_post_in(post_text, title):
    """True when a BOE post is one the Moncloa title holds."""
    p, t = _es_norm(post_text), " " + _es_norm(title) + " "
    hit = re.match(r"^ministro (.+)$", p)
    if hit:
        return (" " + hit.group(1) + " ") in t
    hit = re.match(r"^(vicepresidente \w+)$", p)
    if hit:
        return (" " + hit.group(1) + " ") in t
    if p == "presidente":
        return bool(re.search(r"(?<!vice)presidente", t)) and not t.strip().startswith("vicepresidente")
    return p in t


def es_dates(conn, rows):
    """Each Moncloa row's start: the earliest BOE appointment to a post its
    title holds, with every such decree in the note. Rows not yet found keep
    started None."""
    from src.member_profiles import name_tokens
    found = []
    for (items,) in _q(conn, "SELECT items FROM gov_posts_intl_reads WHERE cc = 'es' AND source = 'boe'"):
        for a in json.loads(items or "[]"):
            if a.get("name") and a.get("post") and a.get("date"):
                found.append((name_tokens(a["name"]), a))
    for r in rows:
        # The BOE prints the full name ('María Margarita Robles Fernández'),
        # La Moncloa the usual one: every word of La Moncloa's in the BOE's.
        mine = name_tokens(r["name"])
        names = {frozenset(t) for t, _a in found if len(mine) >= 2 and mine <= t}
        if len(names) != 1:
            continue
        hits = [a for t, a in found if t in names and es_post_in(a["post"], r["title"])]
        latest = {}
        for a in hits:                                       # the latest decree for each post
            k = _es_norm(a["post"])
            if k not in latest or a["date"] > latest[k]["date"]:
                latest[k] = a
        if latest:
            r["started"] = min(a["date"] for a in latest.values())
            r["note"] = "BOE: " + "; ".join("{0}, {1} ({2})".format(a["post"], a["date"], a["id"])
                                            for a in sorted(latest.values(), key=lambda a: a["date"]))
    return rows


def boe_days_to_read(conn, today, limit):
    """The issues to ask for this run, newest unread first (the last
    BOE_RECENT_DAYS), then the oldest unread from BOE_FROM forward."""
    have = {d for (d,) in _q(conn, "SELECT day FROM gov_posts_intl_reads WHERE cc = 'es' AND source = 'boe'")}
    days = []
    for i in range(BOE_RECENT_DAYS):
        d = (today - datetime.timedelta(days=i)).isoformat()
        if d not in have:
            days.append(d)
    d = BOE_FROM
    while d <= today and len(days) < limit:
        if d.isoformat() not in have and d.isoformat() not in days:
            days.append(d.isoformat())
        d += datetime.timedelta(days=1)
    return days[:limit]


def boe_reach(conn):
    """The last day up to which every issue from BOE_FROM has been read."""
    have = {d for (d,) in _q(conn, "SELECT day FROM gov_posts_intl_reads WHERE cc = 'es' AND source = 'boe'")}
    d, last = BOE_FROM, None
    while d.isoformat() in have:
        last, d = d.isoformat(), d + datetime.timedelta(days=1)
    return last


# -- Portugal: portugal.gov.pt ----------------------------------------------------------

PT_BASE = "https://www.portugal.gov.pt"
PT_INDEX = PT_BASE + "/pt/gc25/governo/composicao"
PT_PM = PT_BASE + "/pt/gc25/primeiro-ministro"


def pt_ministro_links(page):
    return sorted(set(re.findall(r'/pt/gc\d+/area-de-governo/[a-z0-9-]+/ministro(?=["/\\])', page or "")))


def pt_se_links(page, area):
    return sorted(set(re.findall(r'/pt/gc\d+/area-de-governo/' + re.escape(area) +
                                 r'/secretarios-de-estado/[a-z0-9-]+(?=["/\\])', page or "")))


def parse_pt(page, url, kind, rank):
    """One official's page: the name, the post and the start date its
    officialInfo carries (the Prime Minister's: the profile heading and the
    government's start)."""
    t = (page or "").replace('\\"', '"')
    off = None
    every = re.search(r'"allOfficials":\[(.*?)\]', t)
    for o in re.finditer(r'"startDate":"([^"]*)","endDate":"([^"]*)","officialName":"([^"]*)","governmentRole":"([^"]*)"',
                         every.group(1) if every else ""):
        if _iso8(o.group(2)) is None and (off is None or (_iso8(o.group(1)) or "") > (_iso8(off.group(1)) or "")):
            off = o                                         # the open spell; the latest when several are open
    title_tag = re.search(r"<title[^>]*>([^<]*)</title>", t)
    parts = [p.strip() for p in _html.unescape(title_tag.group(1)).split(" - ")] if title_tag else []
    if off:
        started, ended, name, role = _iso8(off.group(1)), _iso8(off.group(2)), off.group(3), off.group(4)
    else:
        prof = re.search(r'class="official-profile".*?<h3>([^<]+)</h3>\s*<h4>([^<]+)</h4>', t, re.S)
        ctx = re.search(r'"governmentContext":\{"startDate":"([^"]*)"', t)
        if not prof:
            raise Unreadable("no official on " + url)
        name, role = _html.unescape(prof.group(1)).strip(), _html.unescape(prof.group(2)).strip()
        # The government's own start dates the Prime Minister; a page whose
        # every listed spell is closed gives no date for its holder.
        started, ended = (_iso8(ctx.group(1)) if ctx and not every else None), None
    full = re.search(r'"governmentTitle":\{"jsonValue":\{"value":"([^"]+)"\}\},"governmentPreposition":\{"jsonValue":'
                     r'\{"value":"([^"]*)"\}\}', t)
    if kind == "junior" and full:
        title = " ".join(x for x in (role, full.group(2), full.group(1)) if x)
    elif len(parts) >= 3 and parts[0] == name:
        title = parts[1]
    else:
        title = role
    area = parts[2] if len(parts) >= 4 else None
    return post(kind, slug(name), name, title, rank, portfolio=area, started=started, ended=ended, url=url)


# -- Netherlands: rijksoverheid.nl ---------------------------------------------------------

NL_URL = "https://www.rijksoverheid.nl/regering/bewindspersonen"


def parse_nl(page):
    out = []
    for m in re.finditer(r'<a href="(/regering/bewindspersonen/[a-z0-9-]+)"[^>]*>(.*?)</a>', page or "", re.S):
        name = re.search(r'link-plus__title">(.*?)</span>', m.group(2), re.S)
        role = re.search(r'card__subtitle">(.*?)</p>', m.group(2), re.S)
        if not name or not role:
            continue
        title = _txt(role.group(1))
        kind = "junior" if title.lower().startswith("staatssecretaris") else "cabinet"
        out.append(post(kind, m.group(1).rsplit("/", 1)[-1], _txt(name.group(1)), title, len(out),
                        url="https://www.rijksoverheid.nl" + m.group(1)))
    if len(out) < 5:
        raise Unreadable("the bewindspersonen page lists {0} person(s)".format(len(out)))
    return out


def parse_nl_profile(page):
    """(date of appointment, party) from a person's page: the first Loopbaan
    entry when it is the appointment ('23 februari 2026 Benoeming ... tot');
    the 'Partij:' line. Nothing else is read."""
    text = _txt(_clean_html(page))
    party = re.search(r"\bPartij: ([^\s,;]+?)\.?(?=\s|$)", text)
    i = text.find("Loopbaan")
    started = None
    if i >= 0:
        hit = re.match(r"Loopbaan (\d{1,2}) (\w+) (\d{4}) (?:–|-)?\s*(?:heden\s+)?Benoeming", text[i:i + 200])
        if hit:
            started = day_from(*hit.groups()[:3])
    return started, (party.group(1).strip() if party else None)


# -- Belgium: belgium.be ----------------------------------------------------------------

BE_URL = "https://www.belgium.be/nl/over_belgie/overheid/federale_overheid/federale_regering/samenstelling_regering"


def parse_be(page):
    out = []
    for m in re.finditer(r'<a href="(/nl/[a-z_]+)">((?:De heer|Mevrouw) [^<]+)</a>', _clean_html(page)):
        text = _html.unescape(m.group(2)).strip()
        name, _sep, title = text.partition(", ")
        if not title:
            continue
        kind = "junior" if title.lower().startswith("staatssecretaris") else "cabinet"
        out.append(post(kind, m.group(1).rsplit("/", 1)[-1], clean_name(name), title, len(out),
                        url="https://www.belgium.be" + m.group(1)))
    if len(out) < 5:
        raise Unreadable("the composition page lists {0} member(s)".format(len(out)))
    return out


# -- Austria: bundeskanzleramt.gv.at -------------------------------------------------------

AT_URL = ("https://www.bundeskanzleramt.gv.at/bundeskanzleramt/die-bundesregierung/"
          "bundesministerinnen-und-bundesminister.html")


def parse_at(page):
    out = []
    t = _clean_html(page)
    for m in re.finditer(r'<div class="richtext_output"><h2>(.*?)</h2>\s*</div>(.*?)<div class="richtext_output">'
                         r'<p>(.*?)</p>', t, re.S):
        raw = re.sub(r"<abbr\b.*?</abbr>|<sup>.*?</sup>", " ", m.group(1), flags=re.S)
        name = clean_name(_txt(raw))
        name = re.sub(r"\s*\(vormals [^)]*\)", "", name).strip()
        title = _txt(m.group(3))
        if not name or not re.search(r"Bundeskanzler|Vizekanzler|Bundesminister|Staatssekret", title):
            continue
        kind = "junior" if title.startswith("Staatssekret") else "cabinet"
        out.append(post(kind, slug(name), name, title, len(out), url=AT_URL))
    if len(out) < 5:
        raise Unreadable("the Federal Government page lists {0} member(s)".format(len(out)))
    return out


# -- Switzerland: admin.ch ---------------------------------------------------------------

CH_URL = "https://www.admin.ch/de/bundesrat-mitglieder"


def parse_ch(page):
    """The seven Federal Councillors, their department the portfolio, party
    and canton as the card prints them ('(SVP/VD)'), the year elected in the
    note; then the Federal Chancellor."""
    out = []
    t = _clean_html(page)
    for m in re.finditer(r'<h3 class="">([^<]+)</h3>.*?<div class="card__description">(.*?)</div>'
                         r'.*?href="(/de/[a-z0-9-]+)"', t, re.S):
        head = _html.unescape(m.group(1)).strip()
        president = re.search(r"\s+(Bundespräsident(?:in)?)\s+(\d{4})$", head)
        name = head[:president.start()].strip() if president else head
        desc = _txt(m.group(2))
        party = re.search(r"\(([^/()]+)/([A-Z]{2})\)", desc)
        she = " Sie " in " " + desc + " "
        since = re.search(r"ist seit (\d{4}) Bundesr(?:at|ätin)\b", desc)
        dept = re.search(r"(?:Sie|Er) steht (?:seit \d{4} )?dem (.+?) vor\b", desc)
        dept = dept.group(1) if dept else None
        if dept:
            dept = re.sub(r"^Eidgenössischen ", "Eidgenössisches ", dept)
        title = ((president.group(1) + " " + president.group(2) + "; ") if president else "") + (
            "Vorsteher{0} des {1}".format("in" if she else "", _dept_gen(dept)) if dept else
            ("Bundesrätin" if she else "Bundesrat"))
        out.append(post("cabinet", m.group(3).rsplit("/", 1)[-1], name, title, len(out), portfolio=dept,
                        party=party.group(1) if party else None,
                        note=("{0} seit {1}".format("Bundesrätin" if she else "Bundesrat", since.group(1)) if since else None),
                        url="https://www.admin.ch" + m.group(3)))
    chancellor = re.search(r"Bundeskanzler(?:in)? seit dem (\d{1,2})\. (\w+) (\d{4})", _txt(t))
    who = re.search(r'href="(https://www\.bk\.admin\.ch/[^"]+)">Bundeskanzler(in)? ([^<]+)</a>', t)
    if who:
        out.append(post("cabinet", who.group(1).rstrip("/").rsplit("/", 1)[-1], _html.unescape(who.group(3)).strip(),
                        "Bundeskanzler{0} (Stabschef des Bundesrates; nicht Mitglied des Bundesrates)".format(who.group(2) or ""),
                        len(out), portfolio="Bundeskanzlei",
                        started=day_from(*chancellor.groups()) if chancellor else None, url=who.group(1)))
    if len(out) < 7:
        raise Unreadable("the Federal Council page lists {0} member(s)".format(len(out)))
    return out


def _dept_gen(dept):
    """'Eidgenössisches Departement für auswärtige Angelegenheiten (EDA)' in
    the genitive, after 'Vorsteher des': 'Eidgenössischen Departements ...'."""
    if not dept:
        return ""
    d = re.sub(r"^Eidgenössisches ", "Eidgenössischen ", dept)
    return re.sub(r"([Dd]epartement)\b", r"\1s", d, count=1)


# -- Poland, Croatia, Hungary --------------------------------------------------------------

PL_URL = "https://www.gov.pl/web/premier/sklad-rady-ministrow"
HR_URL = "https://vlada.gov.hr/clanovi-vlade/128"
HU_URL = "https://kormany.hu/kormanyzat"


def parse_pl(page):
    out = []
    for m in re.finditer(r'<div class="title">\s*<a href="([^"]+)">\s*([^<]+?)\s*</a>\s*</div>\s*'
                         r'<div class="position">([^<]*)</div>', page or ""):
        name, title = _html.unescape(m.group(2)).strip(), _html.unescape(m.group(3)).strip()
        out.append(post("cabinet", m.group(1).rstrip("/").rsplit("/", 1)[-1], name, title, len(out),
                        url="https://www.gov.pl" + m.group(1) if m.group(1).startswith("/") else m.group(1)))
    if len(out) < 5:
        raise Unreadable("the Council of Ministers page lists {0} member(s)".format(len(out)))
    return out


def parse_hr(page):
    out = []
    block = re.search(r'<div class="minister-list">(.*?)</div>\s*</div>\s*</div>', page or "", re.S)
    for m in re.finditer(r'<a href="(https://vlada\.gov\.hr/[^"]+)">.*?<h2>([^<]+)</h2>\s*<h3>([^<]+)</h3>',
                         block.group(1) if block else (page or ""), re.S):
        out.append(post("cabinet", m.group(1).rstrip("/").rsplit("/", 1)[-1], _html.unescape(m.group(2)).strip(),
                        _html.unescape(m.group(3)).strip(), len(out), url=m.group(1)))
    if len(out) < 5:
        raise Unreadable("the Government members page lists {0} member(s)".format(len(out)))
    return out


def parse_hu(page):
    """'A kormány tagjai': the Prime Minister and the ministers, each once with
    the fullest description the page gives (the deputies' section repeats
    some); the government spokespeople are not members and are left out."""
    t = re.sub(r'\s_ng[a-z]+-[\w-]+(?:="[^"]*")?', "", page or "")
    found = {}
    for m in re.finditer(r'class="content-container-name">([^<]+)</h3>\s*<p[^>]*class="content-container-description">'
                         r'([^<]+)</p>', t):
        name, title = _html.unescape(m.group(1)).strip(), _html.unescape(m.group(2)).strip()
        if "szóvivő" in title:
            continue
        if name not in found or len(title) > len(found[name]):
            found[name] = title
    order = sorted(found.items(), key=lambda kv: (0 if kv[1] == "miniszterelnök" else
                                                   1 if "miniszterelnök-helyettes" in kv[1] else 2))
    out = [post("cabinet", slug(n), n, title, i, url=HU_URL) for i, (n, title) in enumerate(order)]
    if len(out) < 5:
        raise Unreadable("the government page lists {0} member(s)".format(len(out)))
    return out


# -- Germany: bundesregierung.de ------------------------------------------------------------

DE_URL = "https://www.bundesregierung.de/breg-de/bundesregierung/bundeskabinett"


def parse_de(page):
    out = []
    for block in (page or "").split('<li class="bpa-teaser-wrapper">')[1:]:
        block = block.split("</ul>")[0]
        link = re.search(r'<a href="(?:https://www\.bundesregierung\.de)?(/breg-de/bundesregierung/bundeskabinett/[a-z0-9-]+)"',
                         block)
        name = re.search(r'bpa-teaser-title-text-inner">(.*?)</span>\s*</span>\s*</h3>', block, re.S)
        if not link or not name:
            continue
        items = [_txt(x) for x in re.findall(r'class="bpa-link-large[^"]*"[^>]*>(.*?)</a>', block, re.S)]
        roles = [x for x in items if x and x != "Lebenslauf"]
        if not roles:
            continue
        out.append(post("cabinet", link.group(1).rsplit("/", 1)[-1], clean_name(_txt(name.group(1))), "; ".join(roles),
                        len(out), url="https://www.bundesregierung.de" + link.group(1)))
    if len(out) < 5:
        raise Unreadable("the Federal Cabinet page lists {0} member(s)".format(len(out)))
    return out


def parse_de_profile(page, title):
    """The date the Lebenslauf gives for the post ('Seit dem 6. Mai 2025
    Bundesminister der Finanzen'), the entry naming the post first."""
    text = _txt(_clean_html(page))
    hits = re.findall(r"Seit (?:dem )?(\d{1,2})\. (\w+) (\d{4}) (?:[Ee]rneut )?((?:Bundes|Staats|Chef)[^.]{0,120})", text)
    want = fold(title.split(";")[0]).lower()
    for d, mo, y, what in hits:
        if fold(what).lower().startswith(want[:25]):
            return day_from(d, mo, y)
    for d, mo, y, what in hits:
        if re.match(r"Bundes(?:kanzler|minister)", what):
            return day_from(d, mo, y)
    return None


# -- storing --------------------------------------------------------------------------------

def _q(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the table
        return []


def store(conn, cc, rows, stamp, source, complete=True):
    """Upsert one read of an edition's posts; when `complete`, mark gone the
    open posts it no longer lists. Returns (stored, gone); gone is None when
    the read was incomplete or listed under MIN_SHARE of the open posts it
    last listed (rows are stored all the same)."""
    ensure_schema(conn)
    where = "cc = ? AND gone_seen IS NULL AND (ended IS NULL OR ended > ?)"
    before = conn.execute("SELECT COUNT(*) FROM gov_posts_intl WHERE " + where, (cc, stamp[:10])).fetchone()[0]
    seen = set()
    for r in rows:
        key = (r["kind"], r["person"], r["title"])
        if key in seen:
            continue
        seen.add(key)
        conn.execute(
            "INSERT INTO gov_posts_intl (cc, kind, person, title, name, portfolio, party, rank, started, ended, source, "
            "url, note, first_seen, last_seen, gone_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,NULL) "
            "ON CONFLICT(cc, kind, person, title) DO UPDATE SET name = excluded.name, portfolio = excluded.portfolio, "
            "party = COALESCE(excluded.party, gov_posts_intl.party), rank = excluded.rank, "
            "started = COALESCE(excluded.started, gov_posts_intl.started), ended = excluded.ended, "
            "source = excluded.source, url = excluded.url, note = COALESCE(excluded.note, gov_posts_intl.note), "
            "last_seen = excluded.last_seen, gone_seen = NULL",
            (cc, r["kind"], r["person"], r["title"], r["name"], r.get("portfolio"), r.get("party"), r.get("rank"),
             r.get("started"), r.get("ended"), source, r.get("url"), r.get("note"), stamp, stamp))
    gone = None
    open_now = sum(1 for r in rows if not r.get("ended") or r["ended"] > stamp[:10])
    if complete and (not before or open_now >= before * MIN_SHARE):
        gone = conn.execute("UPDATE gov_posts_intl SET gone_seen = ? WHERE " + where + " AND last_seen < ?",
                            (stamp[:10], cc, stamp[:10], stamp)).rowcount
    conn.commit()
    return len(seen), gone


def store_read(conn, cc, source, day, items, stamp):
    ensure_schema(conn)
    conn.execute("INSERT OR REPLACE INTO gov_posts_intl_reads (cc, source, day, items, read_at) VALUES (?,?,?,?,?)",
                 (cc, source, day, json.dumps(items, ensure_ascii=False, sort_keys=True), stamp))


# -- reading the sources (tools/pull_intl_ministers.py) ---------------------------------------

def _not_found(exc):
    return re.search(r"HTTP(?: Error)? 404\b", str(getattr(exc, "cause", exc)) or "") is not None


def read(cc, client, conn, today, budget=None, boe_limit=120, log=print):
    """Read edition `cc`'s sources through `client` (a guarded HttpClient):
    returns (rows, complete, gaps, source). Raises nothing for a refused page:
    a refused list page is a gap and rows=None; a refused detail page is a gap
    and leaves that row's date as last stored."""
    from src.http import FetchError
    f = feed(cc)
    gaps = []

    def text(url, slug_):
        return client.get_text(url, f, slug_)

    try:
        if cc == "eu":
            return parse_eu(client.get_json(sparql_url(EU_SPARQL, EU_QUERY), f, "college")), True, gaps, "whoiswho"
        if cc == "it":
            return parse_it(client.get_json(sparql_url(IT_SPARQL, IT_QUERY), f, "governo")), True, gaps, "camera-sparql"
        if cc == "es":
            rows = parse_es(text(ES_URL, "moncloa"))
            stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
            n = 0
            for day in boe_days_to_read(conn, today, boe_limit):
                if budget and budget():
                    break
                n += 1
                try:
                    payload = client.get_json(BOE_SUMARIO.format(day.replace("-", "")), f, "boe-" + day)
                except FetchError as exc:
                    if _not_found(exc):
                        store_read(conn, "es", "boe", day, [], stamp)       # no issue that day
                        continue
                    gaps.append("BOE sumario {0} unreadable: {1}; read again next run".format(day, str(exc)[:160]))
                    break
                try:
                    items = parse_boe_sumario(payload)
                except Unreadable as exc:
                    if (payload or {}).get("status", {}).get("code") == "404":
                        store_read(conn, "es", "boe", day, [], stamp)
                        continue
                    gaps.append("BOE sumario {0}: {1}".format(day, exc))
                    continue
                expanded = []
                for it in items:
                    if not it["collective"]:
                        expanded.append(it)
                        continue
                    try:
                        page = client.get_text(it["url"], f, "boe-" + (it["id"] or day))
                    except FetchError as exc:
                        gaps.append("BOE {0} text unreadable: {1}".format(it["id"], str(exc)[:160]))
                        expanded = None
                        break
                    expanded += [dict(it, post=p, name=nm, collective=False) for p, nm in parse_boe_collective(page)]
                if expanded is None:
                    continue                                   # the day is asked again next run
                store_read(conn, "es", "boe", day, expanded, stamp)
            conn.commit()
            log("{0}: BOE {1} issue(s) read this run; read without a break to {2}".format(f, n, boe_reach(conn)))
            return es_dates(conn, rows), True, gaps, "moncloa+boe"
        if cc == "pt":
            index = text(PT_INDEX, "composicao")
            links = pt_ministro_links(index)
            if len(links) < 5:
                raise Unreadable("the composition page links {0} ministro page(s)".format(len(links)))
            rows, complete = [], True
            try:
                rows.append(parse_pt(text(PT_PM, "primeiro-ministro"), PT_BASE + "/pt/gc25/primeiro-ministro", "cabinet", 0))
            except (FetchError, Unreadable) as exc:
                gaps.append("the Prime Minister's page unreadable: {0}".format(str(exc)[:160]))
                complete = False
            for path in links:
                if budget and budget():
                    gaps.append("time budget spent before every page was read; nobody marked gone")
                    complete = False
                    break
                area = path.split("/area-de-governo/")[1].split("/")[0]
                try:
                    page = text(PT_BASE + path, "ministro-" + area)
                    rows.append(parse_pt(page, PT_BASE + path, "cabinet", len(rows)))
                except (FetchError, Unreadable) as exc:
                    gaps.append("{0} unreadable: {1}".format(path, str(exc)[:160]))
                    complete = False
                    continue
                for se in pt_se_links(page, area):
                    if budget and budget():
                        complete = False
                        break
                    try:
                        rows.append(parse_pt(text(PT_BASE + se, "se-" + se.rsplit("/", 1)[-1]), PT_BASE + se,
                                             "junior", 1000 + len(rows)))
                    except (FetchError, Unreadable) as exc:
                        gaps.append("{0} unreadable: {1}".format(se, str(exc)[:160]))
                        complete = False
            return rows, complete, gaps, "portugal.gov.pt"
        if cc == "nl":
            rows = parse_nl(text(NL_URL, "bewindspersonen"))
            stored = {p: (s, party) for p, s, party in _q(
                conn, "SELECT person, started, party FROM gov_posts_intl WHERE cc = 'nl' AND gone_seen IS NULL")}
            for r in rows:
                got = stored.get(r["person"])
                if got and got[0] and got[1]:
                    continue                                   # dated already: not asked again
                if budget and budget():
                    break
                try:
                    r["started"], r["party"] = parse_nl_profile(text(r["url"], "p-" + r["person"]))
                except FetchError as exc:
                    gaps.append("{0} unreadable: {1}".format(r["url"], str(exc)[:160]))
            return rows, True, gaps, "rijksoverheid.nl"
        if cc == "de":
            rows = parse_de(text(DE_URL, "bundeskabinett"))
            stored = {(p, t): s for p, t, s in _q(
                conn, "SELECT person, title, started FROM gov_posts_intl WHERE cc = 'de' AND gone_seen IS NULL")}
            for r in rows:
                if stored.get((r["person"], r["title"])):
                    continue
                if budget and budget():
                    break
                try:
                    r["started"] = parse_de_profile(text(r["url"], "p-" + r["person"]), r["title"])
                except FetchError as exc:
                    gaps.append("{0} unreadable: {1}".format(r["url"], str(exc)[:160]))
            return rows, True, gaps, "bundesregierung.de"
        one = {"be": (BE_URL, parse_be, "belgium.be"), "at": (AT_URL, parse_at, "bundeskanzleramt.gv.at"),
               "ch": (CH_URL, parse_ch, "admin.ch"), "pl": (PL_URL, parse_pl, "gov.pl"),
               "hr": (HR_URL, parse_hr, "vlada.gov.hr"), "hu": (HU_URL, parse_hu, "kormany.hu")}
        if cc in one:
            url, parse, source = one[cc]
            return parse(text(url, "list")), True, gaps, source
    except (FetchError, Unreadable, ValueError) as exc:
        gaps.append("the list could not be read: {0}; the rows stored stand, nobody marked gone".format(str(exc)[:200]))
        return None, False, gaps, None
    raise KeyError(cc)


EDITIONS = ("eu", "it", "es", "pt", "nl", "be", "at", "ch", "pl", "hr", "hu", "de")
HOSTS = ("publications.europa.eu", "dati.camera.it", "www.lamoncloa.gob.es", "www.boe.es", "www.portugal.gov.pt",
         "www.rijksoverheid.nl", "www.belgium.be", "www.bundeskanzleramt.gv.at", "www.admin.ch", "www.gov.pl",
         "vlada.gov.hr", "kormany.hu", "www.bundesregierung.de")
