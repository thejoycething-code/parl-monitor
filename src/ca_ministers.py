"""Canada's Ministry and parliamentary secretaries: parse, match and store
(28 October 2026, the Canada "Ministers and departments" page).

    tools/pull_ca_ministers.py reads the sources; src/country_ministers_page.py
    draws the page. This module is the part between them, offline and tested
    on fixtures (tests/test_ca_ministers.py).

THE SOURCES.

  * The House of Commons' Ministry list, www.ourcommons.ca/Members/en/
    ministry/xml (the XML link on its /members/en/ministries page): every
    member of the Ministry (Cabinet and the Secretaries of State, 38 on 28
    October 2026) with the House's PersonId,
    order of precedence, title, province and the House's FromDateTime /
    ToDateTime.
  * The House's parliamentary secretaries, /Members/en/parliamentary-
    secretaries/xml (39): PersonId, title, constituency, province, caucus.
    No dates: a change is dated by the snapshot (first_seen / gone_seen), as
    the UK's gov_posts.
  * The Prime Minister's Office, www.pm.gc.ca/en/cabinet, /en/secretaries-
    state and /en/parliamentary-secretaries (Crown copyright; non-commercial
    reproduction allowed): the fuller titles the House shortens, and who sits
    in Cabinet (Rechie Valdez is a Secretary of State in the House's list and
    Minister of Women and Gender Equality in Cabinet on the PMO's). No
    PersonId: matched by name.

Robots: ourcommons.ca allows /Members/; pm.gc.ca allows these pages. A 403,
a challenge page or a list that does not parse is a gap: the rows stored
stand, nobody is marked gone, and the next run asks again. Never worked
around. parl.ca and lop.parl.ca refuse us and are not used.

  * The Official Opposition's shadow cabinet, the Conservative Party's own
    page www.conservative.ca/team/shadow-cabinet/ (Chris approved the source
    on 28 October 2026; robots.txt allows it): 86 cards on 28 October, each
    a name (forename and surname in two headings), the critic role and the
    riding, which sits in commented-out markup and is read from the raw
    HTML. The page's text is UTF-8 encoded twice ('Regina\u00e2\u20ac\u201d
    Qu'Appelle'), undone here. No dates and no PersonId: each card is
    matched to a sitting member by riding and name with
    src/ca_wikidata.match (unique or nothing), and an entry nobody fits is a
    gap, never stored on a guess; changes are dated by the snapshot.
"""

from __future__ import annotations

import html
import re
import unicodedata
import xml.etree.ElementTree as ET

FEED = "ca-ministers"
MINISTRY_URL = "https://www.ourcommons.ca/Members/en/ministry/xml"   # the Ministry page's own XML link
PS_URL = "https://www.ourcommons.ca/Members/en/parliamentary-secretaries/xml"
PM_BASE = "https://www.pm.gc.ca"
PM_PAGES = (("cabinet", PM_BASE + "/en/cabinet"),
            ("secretaries-state", PM_BASE + "/en/secretaries-state"),
            ("parliamentary-secretaries", PM_BASE + "/en/parliamentary-secretaries"))
MANDATE_LETTER = PM_BASE + "/en/mandate-letters/2025/05/21/mandate-letter"      # one letter for all, 21 May 2025
SHADOW_URL = "https://www.conservative.ca/team/shadow-cabinet/"     # the page's canonical address
SHADOW_CREDIT = "Conservative Party of Canada (conservative.ca)"
COMMITTEES_URL = PM_BASE + "/en/cabinet-committee-mandate-and-membership"
CHALLENGE = ("Just a moment...", "challenge-platform", "cf-chl", "Attention Required! | Cloudflare")
# A complete read marks the missing gone only when it lists at least this
# share of the holders it last listed: a list cut short by the server is not
# a reshuffle.
MIN_SHARE = 0.5

_HONORIFIC = re.compile(r"^(the\s+)?(right\s+honourable|honourable|right\s+hon\.?|hon\.?)\s+", re.I)


class Unreadable(ValueError):
    """A source answered with something that is not its list (a challenge
    page, an error page, malformed XML)."""


def is_challenge(text):
    return any(mark in (text or "") for mark in CHALLENGE)


def fold(text):
    s = unicodedata.normalize("NFKD", html.unescape(text or ""))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def _day(value):
    return (value or "")[:10] or None


def _xml_rows(text, tag):
    if is_challenge(text):
        raise Unreadable("a challenge page, not the list")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise Unreadable("not XML ({0})".format(exc)) from exc
    out = []
    for el in root:
        if el.tag.split("}")[-1] != tag:
            continue
        row = {}
        for c in el:
            nil = any(k.endswith("}nil") and v == "true" for k, v in c.attrib.items())
            row[c.tag.split("}")[-1]] = None if nil else (c.text or "").strip() or None
        out.append(row)
    if not out:
        raise Unreadable("no {0} in the list".format(tag))
    return out


def _name(row):
    return " ".join(x for x in (row.get("PersonOfficialFirstName"), row.get("PersonOfficialLastName")) if x)


def parse_ministry(text):
    """[{kind, person_id, title, name, honorific, precedence, province, started, ended}]."""
    out = []
    for r in _xml_rows(text, "Minister"):
        if not r.get("PersonId") or not r.get("Title"):
            continue
        prec = r.get("OrderOfPrecedence")
        out.append({"kind": "ministry", "person_id": r["PersonId"], "title": " ".join(r["Title"].split()),
                    "name": _name(r), "honorific": r.get("PersonShortHonorific"),
                    "precedence": int(prec) if prec and prec.isdigit() else None,
                    "province": r.get("ProvinceTerritoryName"), "constituency": None, "caucus": None,
                    "started": _day(r.get("FromDateTime")), "ended": _day(r.get("ToDateTime"))})
    return out


def parse_secretaries(text):
    """[{kind, person_id, title, name, honorific, province, constituency, caucus}]."""
    out = []
    for r in _xml_rows(text, "ParliamentarySecretary"):
        if not r.get("PersonId") or not r.get("Title"):
            continue
        out.append({"kind": "parliamentary_secretary", "person_id": r["PersonId"],
                    "title": " ".join(r["Title"].split()), "name": _name(r), "honorific": r.get("PersonShortHonorific"),
                    "precedence": None, "province": r.get("ProvinceTerritoryName"),
                    "constituency": r.get("ConstituencyName"), "caucus": r.get("CaucusShortName"),
                    "started": None, "ended": None})
    return out


_PM_ROW = re.compile(r'<div class="name">(.*?)</div>\s*<div class="role">(.*?)</div>', re.S)


def _plain(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def parse_pm_page(text):
    """[(name, role)] in the page's order, honorifics dropped ('The
    Honourable Mélanie Joly' -> 'Mélanie Joly')."""
    if is_challenge(text):
        raise Unreadable("a challenge page, not the list")
    out = []
    for name, role in _PM_ROW.findall(text or ""):
        name = _HONORIFIC.sub("", _plain(name)).strip()
        if name:
            out.append((name, _plain(role)))
    if not out:
        raise Unreadable("no minister rows on the page")
    return out


_CARD = re.compile(r'<div class="cabinet-flex-content">(.*?)</div>', re.S)
_HEAD = re.compile(r'<h3 class="name-header"[^>]*>(.*?)</h3>', re.S)
_RIDING = re.compile(r'<!--\s*<p class="riding-title"[^>]*>(.*?)</p>\s*-->', re.S)
_ROLE = re.compile(r'<p class="riding-title"[^>]*>(.*?)</p>', re.S)


def demojibake(text):
    """'Regina\u00e2\u20ac\u201dQu'Appelle' -> 'Regina\u2014Qu'Appelle': UTF-8 read
    as Windows-1252 and encoded again. Left alone when it is not that."""
    if not re.search("[\u00c2\u00c3\u00e2][\u0080-\u00bf\u0152-\u2122]", text or ""):
        return text
    try:
        return text.encode("cp1252").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


def parse_shadow(text):
    """[{name, riding, roles, position}] for each card of the shadow cabinet
    page, in its order. The riding is the commented-out paragraph; the
    roles the paragraphs left visible."""
    if is_challenge(text):
        raise Unreadable("a challenge page, not the list")
    out = []
    for i, card in enumerate(_CARD.findall(text or ""), 1):
        name = demojibake(" ".join(_plain(h) for h in _HEAD.findall(card))).replace("\ufeff", "")
        name = _HONORIFIC.sub("", " ".join(name.split())).strip()
        riding = _RIDING.search(card)
        visible = re.sub(r"<!--.*?-->", "", card, flags=re.S)
        roles = [demojibake(_plain(r)) for r in _ROLE.findall(visible) if _plain(r)]
        if name and roles:
            out.append({"name": name, "riding": demojibake(_plain(riding.group(1))) if riding else None,
                        "roles": roles, "position": i})
    if not out:
        raise Unreadable("no shadow cabinet cards on the page")
    return out


# -- matching ------------------------------------------------------------------

def _tokens(name):
    return [w for w in fold(name).split() if len(w) > 1 or w.isdigit()]


def match(conn, name, kind=None):
    """The House PersonId for a name printed by the PMO, or None.

    In order: the same full name among the House's current post holders (of
    `kind`, when given); then a unique holder with the same surname and
    forename initial ('Rob Oliphant' = Robert Oliphant, 'David J. McGuinty');
    then the same full name, or forename and surname, among the sitting
    members (ca_members.sitting = 1). Two candidates are no match."""
    toks = _tokens(name)
    if not toks:
        return None
    full, first, last = " ".join(toks), toks[0], toks[-1]
    sql = "SELECT DISTINCT person_id, name FROM ca_gov_posts WHERE gone_seen IS NULL"
    holders = conn.execute(sql + (" AND kind = ?" if kind else ""), (kind,) if kind else ()).fetchall()
    if kind and not holders:
        holders = conn.execute(sql).fetchall()
    for pool in (holders,):
        hit = {pid for pid, n in pool if " ".join(_tokens(n)) == full}
        if len(hit) == 1:
            return hit.pop()
        hit = {pid for pid, n in pool if _tokens(n) and _tokens(n)[-1] == last and _tokens(n)[0][:1] == first[:1]}
        if len(hit) == 1:
            return hit.pop()
    try:
        members = conn.execute("SELECT person_id, name FROM ca_members WHERE sitting = 1").fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the column
        members = []
    for test in (lambda t: " ".join(t) == full, lambda t: t and t[0] == first and t[-1] == last):
        hit = {pid for pid, n in members if test(_tokens(n))}
        if len(hit) == 1:
            return hit.pop()
    return None


# -- storing -------------------------------------------------------------------

def _mark_gone(conn, table, where, args, stamp, listed):
    """Mark gone the current rows of one list a complete read no longer has.
    Refused (returns None) when the read lists under MIN_SHARE of them."""
    current = conn.execute("SELECT COUNT(*) FROM {0} WHERE gone_seen IS NULL AND {1}".format(table, where),
                           args).fetchone()[0]
    if current and listed < current * MIN_SHARE:
        return None
    return conn.execute("UPDATE {0} SET gone_seen = ? WHERE gone_seen IS NULL AND last_seen < ? AND {1}".format(
        table, where), (stamp[:10], stamp) + tuple(args)).rowcount


def store_posts(conn, kind, rows, stamp):
    """Upsert one complete House list (kind) and mark gone whoever it no
    longer lists. Returns (stored, gone); gone is None when the list was too
    short to trust for departures (rows are stored all the same)."""
    current = conn.execute("SELECT COUNT(*) FROM ca_gov_posts WHERE kind = ? AND gone_seen IS NULL",
                           (kind,)).fetchone()[0]
    trusted = not current or len(rows) >= current * MIN_SHARE
    for r in rows:
        conn.execute(
            "INSERT INTO ca_gov_posts (kind, person_id, title, name, honorific, precedence, province, constituency, "
            "caucus, started, ended, first_seen, last_seen, gone_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,NULL) "
            "ON CONFLICT(kind, person_id, title) DO UPDATE SET name = excluded.name, honorific = excluded.honorific, "
            "precedence = excluded.precedence, province = excluded.province, constituency = excluded.constituency, "
            "caucus = excluded.caucus, started = COALESCE(excluded.started, ca_gov_posts.started), "
            "ended = excluded.ended, last_seen = excluded.last_seen, gone_seen = NULL",
            (kind, r["person_id"], r["title"], r["name"], r["honorific"], r["precedence"], r["province"],
             r["constituency"], r["caucus"], r["started"], r["ended"], stamp, stamp))
    gone = _mark_gone(conn, "ca_gov_posts", "kind = ?", (kind,), stamp, len(rows)) if trusted else None
    conn.commit()
    return len(rows), gone


def store_pm_page(conn, page, rows, stamp):
    """Upsert one PMO page [(name, role)], matching each name to a PersonId,
    and mark gone the names it no longer lists. Returns (stored, matched, gone)."""
    kind = "parliamentary_secretary" if page == "parliamentary-secretaries" else "ministry"
    current = conn.execute("SELECT COUNT(*) FROM ca_gov_pm_roles WHERE page = ? AND gone_seen IS NULL",
                           (page,)).fetchone()[0]
    trusted = not current or len(rows) >= current * MIN_SHARE
    matched = 0
    for i, (name, role) in enumerate(rows, 1):
        pid = match(conn, name, kind)
        matched += pid is not None
        conn.execute(
            "INSERT INTO ca_gov_pm_roles (page, name, role, position, person_id, first_seen, last_seen, gone_seen) "
            "VALUES (?,?,?,?,?,?,?,NULL) ON CONFLICT(page, name) DO UPDATE SET role = excluded.role, "
            "position = excluded.position, person_id = COALESCE(excluded.person_id, ca_gov_pm_roles.person_id), "
            "last_seen = excluded.last_seen, gone_seen = NULL",
            (page, name, role, i, pid, stamp, stamp))
    gone = _mark_gone(conn, "ca_gov_pm_roles", "page = ?", (page,), stamp, len(rows)) if trusted else None
    conn.commit()
    return len(rows), matched, gone


def store_shadow(conn, cards, stamp):
    """Upsert the shadow cabinet's matched cards, one row per role, and mark
    gone what a complete read no longer lists. Returns (stored, unmatched
    [card], gone); gone is None when the read was too short to trust."""
    from src import ca_wikidata
    rows = [{"name": c["name"], "districts": [c["riding"]] if c["riding"] else [], "card": c} for c in cards]
    fits = ca_wikidata.match(conn, rows)
    got = {id(r["card"]): pid for pid, r in fits.items()}
    unmatched = [c for c in cards if id(c) not in got]
    current = conn.execute("SELECT COUNT(*) FROM ca_shadow_posts WHERE gone_seen IS NULL").fetchone()[0]
    stored = 0
    for c in cards:
        pid = got.get(id(c))
        if pid is None:
            continue
        for role in c["roles"]:
            stored += 1
            conn.execute(
                "INSERT INTO ca_shadow_posts (person_id, role, name, riding, position, first_seen, last_seen, gone_seen) "
                "VALUES (?,?,?,?,?,?,?,NULL) ON CONFLICT(person_id, role) DO UPDATE SET name = excluded.name, "
                "riding = excluded.riding, position = excluded.position, last_seen = excluded.last_seen, gone_seen = NULL",
                (pid, role, c["name"], c["riding"], c["position"], stamp, stamp))
    trusted = not current or stored >= current * MIN_SHARE
    gone = _mark_gone(conn, "ca_shadow_posts", "1 = 1", (), stamp, stored) if trusted else None
    conn.commit()
    return stored, unmatched, gone


# -- reading (the page) ----------------------------------------------------------

def _targets(title):
    """'Parliamentary Secretary to the Minister of X and to the Secretary of
    State (Y)' -> ['minister of x', 'secretary of state (y)'], folded."""
    t = re.sub(r"^parliamentary secretary to (the )?", "", (title or "").strip(), flags=re.I)
    parts = re.split(r",? and (?:parliamentary secretary )?to (?:the )?", t, flags=re.I)
    return [p.strip().lower() for p in parts if p.strip()]


def supports(ps_title, minister_titles):
    """True when a parliamentary secretary's title names one of a
    minister's titles (the House's or the PMO's): the PS's target starts
    with it ('the Minister of Industry' and 'Minister of Industry and
    Minister responsible for ...')."""
    titles = [t.lower() for t in minister_titles if t]
    for target in _targets(ps_title):
        target = re.sub(r"\s*\([^)]*\)$", "", target) if not target.startswith("secretary of state") else target
        for t in titles:
            if target == t or t.startswith(target) or target.startswith(t):
                return True
    return False
