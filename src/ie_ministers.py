"""Ireland's Government, Ministers of State and the opposition's spokespeople:
parse, match and store (29 October 2026, the Ireland "Ministers and
departments" page).

    tools/pull_ie_ministers.py reads the sources; src/country_ministers_page.py
    draws the page (ie_sections). This module is the part between them,
    offline and tested on fixtures (tests/test_ie_ministers.py).

THE SOURCES.

  * The Oireachtas members API (api.oireachtas.ie/v1/members?chamber=dail&
    house_no=34, and the Seanad's; a documented open API,
    robots_guard.DOCUMENTED_APIS): each membership's `offices`, dated, with
    their history in this House (Taoiseach, the Ministers, the Ministers of
    State, Ceann Comhairle). On 29 October 2026 the Dáil listed 77 offices,
    43 open: the Taoiseach, 18 Minister offices held by 15 people, 22
    Ministers of State, and the Ceann Comhairle and her deputy. Keyed on the
    memberCode, so no matching. The API's dates are the appointment's.
  * THE TÁNAISTE IS NOT AN OFFICE IN THE API (it lists Simon Harris as
    Minister for Finance only). It is read from English Wikipedia's
    "Tánaiste" article, the infobox's `incumbent` and `incumbent_since`,
    and matched to a sitting member by name, unique or nothing. www.gov.ie
    answers the Mini 403 from CloudFront (robots.txt included, 29 October
    2026), so the Government's own page is not used.
  * The opposition's front benches, English Wikipedia (Chris approved it on
    29 October 2026): "Sinn Féin Front Bench", "Labour Party Front Bench
    (Ireland)" and "Social Democrats Front Bench (Ireland)", the three
    "Opposition Front Bench (Ireland)" lists for the 34th Dáil. Each
    article's tables of Portfolio | Name | Elected office (Sinn Féin's front
    bench, Chief Whip and junior spokespersons). Each entry is matched to a
    sitting member by name AND constituency ("TD for [[Donegal ...]]"), or
    by name among the sitting Senators ("Senator"), unique or nothing: an
    entry nobody fits is a gap, never stored on a guess. MEPs on a front
    bench are not Oireachtas members and are left out (counted). No dates
    in the tables: changes are dated by the weekly read (first_seen /
    gone_seen), as Canada's shadow cabinet.

Wikipedia is read through the MediaWiki Action API only (en.wikipedia.org/w/
api.php, prop=revisions: wikitext and the revision id), as
tools/pull_ca_wiki_history.py does; each row keeps the article and its
revision, and the page credits Wikipedia, CC BY-SA 4.0, with a link to each
article. Facts only (names, portfolios), never prose.
"""

from __future__ import annotations

import html
import re
import unicodedata
from urllib.parse import quote

FEED = "ie-ministers"
MEMBERS_URL = "https://api.oireachtas.ie/v1/members?chamber={0}&house_no={1}&limit=500"
HOUSES = (("dail", 34), ("seanad", 27))
WIKI_API = ("https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&maxlag=5"
            "&prop=revisions&rvprop=ids%7Ccontent%7Ctimestamp&rvslots=main&redirects=1&titles={0}")
WIKI_PAGE = "https://en.wikipedia.org/w/index.php?title={0}&oldid={1}"
TANAISTE_ARTICLE = "Tánaiste"
# The opposition's front benches, as "Opposition Front Bench (Ireland)" lists
# them for the 34th Dáil (read 29 October 2026): (article, party).
FRONT_BENCHES = (("Sinn Féin Front Bench", "Sinn Féin"),
                 ("Labour Party Front Bench (Ireland)", "Labour Party"),
                 ("Social Democrats Front Bench (Ireland)", "Social Democrats"))
WIKI_CREDIT = "Wikipedia, CC BY-SA 4.0"
# A complete read marks the missing gone only when it lists at least this
# share of what it last listed (src/ca_ministers.MIN_SHARE).
MIN_SHARE = 0.5
MONTHS = ("january february march april may june july august september october november december").split()


class Unreadable(ValueError):
    """A source answered with something that is not its list."""


def fold(text):
    s = unicodedata.normalize("NFKD", html.unescape(text or "")).replace("’", "'")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def kind_of(office):
    """'Taoiseach' | 'minister' | 'minister_of_state' | 'chair' (Ceann Comhairle,
    Cathaoirleach and their deputies) | 'other'."""
    o = (office or "").strip()
    if o == "Taoiseach":
        return "taoiseach"
    if o == "Tánaiste":
        return "tanaiste"
    if o.startswith("Minister of State"):
        return "minister_of_state"
    if o.startswith("Minister for") or o.startswith("Minister of"):
        return "minister"
    if "Comhairle" in o or "Cathaoirleach" in o:
        return "chair"
    return "other"


# -- the Oireachtas members API ---------------------------------------------------

def parse_offices(reply, chamber, house_no):
    """[{member_code, name, office, kind, house_key, started, ended}] for every
    office of every membership of this House in one /v1/members reply."""
    results = (reply or {}).get("results")
    if not isinstance(results, list) or not results:
        raise Unreadable("no members in the answer")
    hk = "{0}/{1}".format(chamber, house_no)
    out = []
    for r in results:
        m = r.get("member") or {}
        code = m.get("memberCode")
        for ms in m.get("memberships") or []:
            x = ms.get("membership") or {}
            house = x.get("house") or {}
            if house.get("houseCode") != chamber or str(house.get("houseNo")) != str(house_no):
                continue
            for o in x.get("offices") or []:
                o = o.get("office") or {}
                name = " ".join(((o.get("officeName") or {}).get("showAs") or "").split())
                rng = o.get("dateRange") or {}
                if code and name and rng.get("start"):
                    out.append({"member_code": code, "name": m.get("fullName"), "office": name,
                                "kind": kind_of(name), "house_key": hk, "started": rng["start"][:10],
                                "ended": (rng.get("end") or "")[:10] or None})
    return out


# -- wikitext -------------------------------------------------------------------------

def wiki_page(reply):
    """(title, revid, timestamp, wikitext) from one prop=revisions reply."""
    try:
        page = reply["query"]["pages"][0]
        rev = page["revisions"][0]
        return page["title"], str(rev["revid"]), rev.get("timestamp"), rev["slots"]["main"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise Unreadable("no article in the answer ({0})".format(exc)) from exc


def link_text(value):
    """The display text of the first wiki link, else the plain text:
    '[[Mairéad Farrell (politician)|Mairéad Farrell]]' -> 'Mairéad Farrell'."""
    m = re.search(r"\[\[([^\]|]*)(?:\|([^\]]*))?\]\]", value or "")
    if m:
        return " ".join((m.group(2) or re.sub(r"\s*\([^)]*\)$", "", m.group(1))).split())
    return plain(value)


def plain(value):
    s = re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", value or "", flags=re.S)
    s = re.sub(r"\{\{\s*small\s*\|[^{}]*\}\}", "", s, flags=re.I)
    s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"<[^>]+>|'''?|&nbsp;", " ", s)
    return " ".join(html.unescape(s).split())


def parse_date(text):
    """'23 January 2025' -> '2025-01-23'; None when it is not that."""
    m = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", plain(text))
    if not m or m.group(2).lower() not in MONTHS:
        return None
    return "{0}-{1:02d}-{2:02d}".format(m.group(3), MONTHS.index(m.group(2).lower()) + 1, int(m.group(1)))


def parse_tanaiste(text):
    """{name, since} from the Tánaiste article's infobox."""
    inc = re.search(r"\|\s*incumbent\s*=\s*(.+)", text or "")
    since = re.search(r"\|\s*incumbent_?since\s*=\s*(.+)", text or "")
    name = link_text(inc.group(1)) if inc else None
    if not name:
        raise Unreadable("no incumbent in the infobox")
    return {"name": name, "since": parse_date(since.group(1)) if since else None}


def _cells(row):
    """The cells of one wikitable row: '|a||b' and one cell a line; a line
    that starts with neither '|' nor '!' continues the cell before it."""
    cells = []
    for line in row.split("\n"):
        if line.startswith(("|", "!")):
            for c in re.split(r"\|\||!!", line[1:]):
                # a cell's attributes: 'style="..." | text'
                if re.match(r'^\s*[a-z-]+="[^"]*"\s*\|(?!\|)', c):
                    c = c.split("|", 1)[1]
                cells.append(c.strip())
        elif cells and line.strip():
            cells[-1] += "\n" + line.strip()
    return cells


def parse_front_bench(text):
    """[{section, roles, name, link, elected, chamber, constituency, position}]
    for every row of every Portfolio | Name | Elected office table, in order.
    chamber 'dail' (a TD, with constituency), 'seanad' (a Senator), or None
    (an MEP or anything else: not an Oireachtas member)."""
    out, pos = [], 0
    for m in re.finditer(r"\{\|(.*?)\n\|\}", text or "", re.S):
        body = m.group(1)
        head = (text[:m.start()].rsplit("\n==", 1)[-1].split("\n", 1)[0]).strip("= ")
        rows = re.split(r"\n\|-+[^\n]*", "\n" + body.split("\n", 1)[1] if "\n" in body else "")
        header = None
        for row in rows:
            row = row.strip("\n")
            if not row:
                continue
            if row.lstrip().startswith("!"):
                header = [fold(plain(c)) for c in _cells(row)]
                continue
            if not header or "portfolio" not in header or "name" not in header:
                continue
            cells = _cells(row)
            if len(cells) < len(header):
                continue
            got = dict(zip(header, cells))
            roles = [plain(x) for x in re.split(r"<br\s*/?>|\n", got.get("portfolio", ""), flags=re.I)]
            roles = [r for r in roles if r]
            name = link_text(got.get("name", ""))
            elected = got.get("elected office", "")
            el = plain(elected)
            chamber, seat = None, None
            if re.match(r"(?i)TD\b", el):
                chamber = "dail"
                seat = link_text(re.sub(r"(?i)^\s*TD for\s*", "", elected))
            elif re.match(r"(?i)senator\b", el):
                chamber = "seanad"
            if name and roles:
                pos += 1
                out.append({"section": head, "roles": roles, "name": name, "elected": el, "chamber": chamber,
                            "constituency": seat, "position": pos})
    if not out:
        raise Unreadable("no Portfolio | Name | Elected office table in the article")
    return out


# -- matching ------------------------------------------------------------------------

def _tokens(name):
    return fold(name).split()


def match(conn, name, chamber, constituency=None):
    """The memberCode of the one sitting member of `chamber` with this name
    (and, for a TD, in this constituency), or None. The full name, then the
    surname with the forename's initial; two candidates are no match."""
    toks = _tokens(name)
    if not toks or chamber not in ("dail", "seanad"):
        return None
    rows = conn.execute("SELECT member_code, name, represents FROM ie_members WHERE house = ? AND end_date IS NULL",
                        (chamber,)).fetchall()
    if chamber == "dail":
        want = fold(constituency)
        if not want:
            return None
        rows = [r for r in rows if fold(r[2]) == want]
    for test in (lambda t: t == toks, lambda t: t and t[-1] == toks[-1] and t[0][:1] == toks[0][:1]):
        hit = {code for code, n, _r in rows if test(_tokens(n))}
        if len(hit) == 1:
            return hit.pop()
        if hit:
            return None
    return None


# -- storing -------------------------------------------------------------------------

def store_offices(conn, rows, stamp, source="oireachtas", url=None, rev=None):
    """Upsert the API's offices (each House's whole list, history included).
    Returns the number stored."""
    for r in rows:
        conn.execute(
            "INSERT INTO ie_gov_posts (member_code, office, started, name, kind, house_key, ended, source, url, rev, "
            "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(member_code, office, started) DO UPDATE "
            "SET name = excluded.name, kind = excluded.kind, house_key = excluded.house_key, ended = excluded.ended, "
            "source = excluded.source, url = excluded.url, rev = excluded.rev, last_seen = excluded.last_seen",
            (r["member_code"], r["office"], r["started"] or "", r["name"], r["kind"], r.get("house_key"), r["ended"],
             source, url, rev, stamp, stamp))
    conn.commit()
    return len(rows)


def store_tanaiste(conn, got, title, revid, stamp):
    """Store Wikipedia's incumbent Tánaiste, matched by name among the sitting
    TDs (unique or nothing). An earlier incumbent still open is ended on the
    new one's start (or the read's day). Returns the memberCode, or None
    (a gap: nothing stored)."""
    code = match_by_name(conn, got["name"])
    if not code:
        return None
    url = WIKI_PAGE.format(quote(title.replace(" ", "_")), revid)
    conn.execute("UPDATE ie_gov_posts SET ended = ? WHERE office = 'Tánaiste' AND ended IS NULL AND member_code != ?",
                 (got["since"] or stamp[:10], code))
    started = got["since"] or ""
    conn.execute("DELETE FROM ie_gov_posts WHERE office = 'Tánaiste' AND member_code = ? AND ended IS NULL "
                 "AND started != ?", (code, started))
    store_offices(conn, [{"member_code": code, "name": got["name"], "office": "Tánaiste", "kind": "tanaiste",
                          "house_key": None, "started": started, "ended": None}], stamp, "wikipedia", url, revid)
    return code


def match_by_name(conn, name):
    """A sitting TD by name alone (the Tánaiste: Wikipedia gives no constituency)."""
    toks = _tokens(name)
    rows = conn.execute("SELECT member_code, name FROM ie_members WHERE house = 'dail' AND end_date IS NULL").fetchall()
    hit = {c for c, n in rows if _tokens(n) == toks}
    return hit.pop() if len(hit) == 1 else None


def _mark_gone(conn, where, args, stamp, listed):
    current = conn.execute("SELECT COUNT(*) FROM ie_spokespeople WHERE gone_seen IS NULL AND " + where, args).fetchone()[0]
    if current and listed < current * MIN_SHARE:
        return None
    return conn.execute("UPDATE ie_spokespeople SET gone_seen = ? WHERE gone_seen IS NULL AND last_seen < ? AND " + where,
                        (stamp[:10], stamp) + tuple(args)).rowcount


def store_front_bench(conn, article, party, revid, entries, stamp):
    """Upsert one article's matched entries, one row per role, and mark gone
    what this complete read no longer lists. Returns (stored, unmatched
    [entry], skipped (not Oireachtas members), gone or None)."""
    url = WIKI_PAGE.format(quote(article.replace(" ", "_")), revid)
    stored, unmatched, skipped = 0, [], 0
    for en in entries:
        if en["chamber"] is None:
            skipped += 1
            continue
        code = match(conn, en["name"], en["chamber"], en["constituency"])
        if not code:
            unmatched.append(en)
            continue
        for i, role in enumerate(en["roles"]):
            stored += 1
            conn.execute(
                "INSERT INTO ie_spokespeople (article, member_code, role, party, name, section, elected, position, "
                "url, rev, first_seen, last_seen, gone_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,NULL) "
                "ON CONFLICT(article, member_code, role) DO UPDATE SET party = excluded.party, name = excluded.name, "
                "section = excluded.section, elected = excluded.elected, position = excluded.position, "
                "url = excluded.url, rev = excluded.rev, last_seen = excluded.last_seen, gone_seen = NULL",
                (article, code, role, party, en["name"], en["section"], en["elected"], en["position"] * 10 + i,
                 url, revid, stamp, stamp))
    gone = _mark_gone(conn, "article = ?", (article,), stamp, stored)
    conn.commit()
    return stored, unmatched, skipped, gone
