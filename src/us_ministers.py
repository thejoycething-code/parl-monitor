"""The United States' Cabinet and congressional party leadership: parse,
store and draw (29 October 2026, the US "Ministers and departments" page,
/us/ministers.html, in the UK's layout as Canada's is).

    tools/pull_us_ministers.py reads the sources; this module parses, stores
    and builds the page's tabs (src/country_ministers_page.BUILDERS['us']).
    Offline and tested on fixtures (tests/test_us_ministers.py).

THE SOURCES.

  * The White House's Cabinet page, www.whitehouse.gov/administration/cabinet/
    (robots.txt disallows only the ?s= search): the Cabinet and the
    Cabinet-level officials, each a name heading (h2) and a title heading (h3),
    21 on 29 October 2026. No dates, no identifier: a change is dated by the
    snapshot (first_seen / gone_seen), as the UK's gov_posts. Each card also
    carries a biography, which mentions spouses and children: ONLY the name
    and the title are read, never the biography.
  * congress-legislators (unitedstates.github.io, public domain; a documented
    source in src/robots_guard.py): executive.json for the President and the
    Vice President in office (their term's dates), and legislators-current.json
    for the party leadership of the House and the Senate (each member's
    `leadership_roles`: Speaker, President pro tempore, the majority and
    minority leaders and whips, the conference and caucus officers, each with
    its start date).

THERE IS NO SHADOW CABINET in the United States. The minority party's
leaders in each chamber are the nearest thing, and the page shows them as
what they are, each party's leadership in its chamber, never as a shadow
cabinet.

SENATE CONFIRMATION DATES (the hook; Chris, 29 October 2026). Congress.gov's
API, api.congress.gov/v3/nomination/{congress}, lists every nomination with
its description ("Marco Rubio, of Florida, to be Secretary of State") and its
latest action ("Confirmed by the Senate by Yea-Nay Vote. 99 - 0."). With
CONGRESS_API_KEY (config/secrets.yaml congress_api_key, or the environment,
as tools/us_rollcalls.congress_key reads it; sent as an X-Api-Key header,
never in a URL, a log or a gap row) tools/pull_us_ministers.py reads the
civilian nominations of the current Congress and the one before and
match_confirmations() writes each Cabinet holder's confirmation date and
nomination citation where exactly one confirmed nomination names the
holder's surname and title. No key: the step says so, the column stays
empty and the page says the dates are to come. The Mini has no key yet
(29 October 2026); the hook was built against the API's documented reply
shape and is tested on a hand-made reply, not a recorded one.

A refusal, a challenge page or a list that does not parse is a gap: the rows
stored stand, nobody is marked gone, and the next run asks again.
"""

from __future__ import annotations

import datetime
import html
import json
import re
import unicodedata

FEED = "us-ministers"
CABINET_URL = "https://www.whitehouse.gov/administration/cabinet/"
LEGISLATORS_URL = "https://unitedstates.github.io/congress-legislators/legislators-current.json"
EXECUTIVE_URL = "https://unitedstates.github.io/congress-legislators/executive.json"
NOMINATIONS_URL = "https://api.congress.gov/v3/nomination/{0}?format=json&limit=250&offset={1}"
NOMINATION_PAGE = "https://www.congress.gov/nomination/{0}th-congress/{1}"
CHALLENGE = ("Just a moment...", "challenge-platform", "cf-chl", "Attention Required! | Cloudflare")
# A complete read marks the missing gone only when it lists at least this
# share of the holders it last listed: a page cut short is not a reshuffle.
MIN_SHARE = 0.5
KINDS = ("executive", "cabinet", "leadership")
PARTY = {"Republican": "R", "Democrat": "D", "Independent": "I"}

_HONORIFIC = re.compile(r"^(the\s+)?(honorable|hon\.?)\s+", re.I)


class Unreadable(ValueError):
    """A source answered with something that is not its list."""


def is_challenge(text):
    return any(mark in (text or "") for mark in CHALLENGE)


def fold(text):
    s = unicodedata.normalize("NFKD", html.unescape(text or ""))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def _plain(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def person_key(name):
    """'wh:marco-rubio': the Cabinet page gives no identifier, so a holder is
    keyed on the folded name (a new holder of a post is a new row)."""
    return "wh:" + "-".join(fold(name).split())


# -- parsing -----------------------------------------------------------------------

_HEADING = re.compile(r'<h([23])\s+class="wp-block-heading[^"]*"[^>]*>(.*?)</h\1>', re.S)


def parse_cabinet(text):
    """[{name, title, position}] in the page's order: each name heading (h2)
    with the title heading (h3) that follows it, inside <main>. Nothing else
    on the card (the biography) is read."""
    if is_challenge(text):
        raise Unreadable("a challenge page, not the Cabinet")
    main = re.search(r"<main\b.*?</main>", text or "", re.S)
    out, name = [], None
    for level, inner in _HEADING.findall(main.group(0) if main else ""):
        value = _HONORIFIC.sub("", _plain(inner)).strip()
        if level == "2":
            name = value or None
        elif name and value:
            out.append({"name": name, "title": value, "position": len(out) + 1})
            name = None
    if not out:
        raise Unreadable("no Cabinet member on the page")
    return out


def _full(nm):
    return nm.get("official_full") or " ".join(x for x in (nm.get("nickname") or nm.get("first"), nm.get("last")) if x)


def _on(term, day):
    return (term.get("start") or "9") <= day and (not term.get("end") or term["end"] > day)


def parse_executive(rows, today):
    """[{person_key, name, title, party, started, ended}] for the President and
    the Vice President whose term covers `today` (executive.json)."""
    if not isinstance(rows, list):
        raise Unreadable("executive.json is not a list")
    day = today.isoformat() if hasattr(today, "isoformat") else str(today)[:10]
    out = []
    for p in rows:
        for t in p.get("terms") or []:
            title = {"prez": "President", "viceprez": "Vice President"}.get(t.get("type"))
            if title and _on(t, day):
                bio = (p.get("id") or {}).get("bioguide")
                name = _full(p.get("name") or {})
                out.append({"person_key": bio or "ex:" + "-".join(fold(name).split()), "name": name, "title": title,
                            "party": PARTY.get(t.get("party"), t.get("party")), "chamber": None, "state": None,
                            "position": 1 if title == "President" else 2, "started": t.get("start"),
                            "ended": t.get("end")})
    if not any(r["title"] == "President" for r in out):
        raise Unreadable("no President in office in executive.json")
    return sorted(out, key=lambda r: r["position"])


def parse_leadership(rows, today):
    """[{person_key (bioguide), name, title, party, chamber, state, started,
    ended}] for every leadership role current on `today` in
    legislators-current.json."""
    if not isinstance(rows, list) or not rows:
        raise Unreadable("legislators-current.json is empty or not a list")
    day = today.isoformat() if hasattr(today, "isoformat") else str(today)[:10]
    out = []
    for m in rows:
        bio = (m.get("id") or {}).get("bioguide")
        last = (m.get("terms") or [{}])[-1]
        for r in m.get("leadership_roles") or []:
            if bio and r.get("title") and _on(r, day):
                out.append({"person_key": bio, "name": _full(m.get("name") or {}), "title": " ".join(r["title"].split()),
                            "party": PARTY.get(last.get("party"), last.get("party")),
                            "chamber": r.get("chamber") or {"rep": "house", "sen": "senate"}.get(last.get("type")),
                            "state": last.get("state"), "position": None, "started": r.get("start"),
                            "ended": r.get("end")})
    if not out:
        raise Unreadable("no current leadership role in legislators-current.json")
    return out


# -- storing -----------------------------------------------------------------------

def _mark_gone(conn, kind, stamp, listed):
    current = conn.execute("SELECT COUNT(*) FROM us_gov_posts WHERE kind = ? AND gone_seen IS NULL",
                           (kind,)).fetchone()[0]
    if current and listed < current * MIN_SHARE:
        return None
    return conn.execute("UPDATE us_gov_posts SET gone_seen = ? WHERE kind = ? AND gone_seen IS NULL AND last_seen < ?",
                        (stamp[:10], kind, stamp)).rowcount


def store_posts(conn, kind, rows, stamp):
    """Upsert one complete list (kind) and mark gone whoever it no longer
    lists. Returns (stored, gone); gone is None when the list was too short
    to trust for departures (its rows are stored all the same). The
    confirmation columns are never touched here: only match_confirmations
    writes them."""
    current = conn.execute("SELECT COUNT(*) FROM us_gov_posts WHERE kind = ? AND gone_seen IS NULL",
                           (kind,)).fetchone()[0]
    trusted = not current or len(rows) >= current * MIN_SHARE
    for r in rows:
        pk = r.get("person_key") or person_key(r["name"])
        conn.execute(
            "INSERT INTO us_gov_posts (kind, person_key, title, name, party, chamber, state, position, started, ended, "
            "first_seen, last_seen, gone_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,NULL) "
            "ON CONFLICT(kind, person_key, title) DO UPDATE SET name = excluded.name, party = excluded.party, "
            "chamber = excluded.chamber, state = excluded.state, position = excluded.position, "
            "started = COALESCE(excluded.started, us_gov_posts.started), ended = excluded.ended, "
            "last_seen = excluded.last_seen, gone_seen = NULL",
            (kind, pk, r["title"], r["name"], r.get("party"), r.get("chamber"), r.get("state"), r.get("position"),
             r.get("started"), r.get("ended"), stamp, stamp))
    gone = _mark_gone(conn, kind, stamp, len(rows)) if trusted else None
    conn.commit()
    return len(rows), gone


# -- the confirmation hook (Congress.gov, keyed) ------------------------------------

_NOMINEE = re.compile(r"^(?P<name>.+?),\s+of\s+(?P<of>.+?),\s+to\s+be\s+(?P<post>.+?)\.?\s*$", re.S)


def parse_nominations(reply):
    """[{citation, congress, number, name, post, confirmed, url}] of the
    confirmed civilian nominations in one /v3/nomination page; `confirmed`
    is the latest action's date when its text says the Senate confirmed."""
    out = []
    for n in (reply or {}).get("nominations") or []:
        if (n.get("nominationType") or {}).get("isMilitary") or (n.get("nominationType") or {}).get("isCivilian") is False:
            continue
        act = n.get("latestAction") or {}
        if not (act.get("text") or "").lower().startswith("confirmed by the senate"):
            continue
        m = _NOMINEE.match(" ".join((n.get("description") or "").split()))
        if not m:
            continue
        out.append({"citation": n.get("citation"), "congress": n.get("congress"), "number": n.get("number"),
                    "name": m.group("name"), "post": m.group("post"), "confirmed": (act.get("actionDate") or "")[:10] or None,
                    "url": NOMINATION_PAGE.format(n.get("congress"), n.get("number")) if n.get("congress") and n.get("number") else None})
    return out


def _surname(name):
    toks = [t for t in fold(name).split() if t not in ("jr", "sr", "ii", "iii", "iv")]
    return toks[-1] if toks else ""


def _post_fits(title, post):
    t, p = fold(title), fold(post)
    p = p[4:] if p.startswith("the ") else p
    return bool(t) and (p == t or p.startswith(t + " "))


def match_confirmations(conn, nominations):
    """Write each current Cabinet holder's confirmation date and citation
    where exactly one confirmed nomination names the holder's surname and the
    holder's title. Returns (matched, unmatched holders [name])."""
    matched, unmatched = 0, []
    for pk, title, name in conn.execute("SELECT person_key, title, name FROM us_gov_posts WHERE kind = 'cabinet' "
                                        "AND gone_seen IS NULL").fetchall():
        hits = [n for n in nominations if _surname(n["name"]) == _surname(name) and _post_fits(title, n["post"])]
        hits = sorted(hits, key=lambda n: n["confirmed"] or "")
        # One person: every hit names the same nominee (a holder confirmed to the
        # post twice keeps the latest); two nominees of one surname is no match.
        if hits and len({fold(h["name"]) for h in hits}) == 1:
            h = hits[-1]
            conn.execute("UPDATE us_gov_posts SET confirmed = ?, nomination = ?, nomination_url = ? "
                         "WHERE kind = 'cabinet' AND person_key = ? AND title = ?",
                         (h["confirmed"], h["citation"], h["url"], pk, title))
            matched += 1
        else:
            unmatched.append(name)
    conn.commit()
    return matched, unmatched


def fill_confirmations(conn, client, key, congresses, log=print, max_pages=40):
    """Read the nominations of each Congress in `congresses` (250 a page) and
    match them. Returns (pages read, matched, unmatched). The key travels as
    a header only."""
    found, pages = [], 0
    for congress in congresses:
        offset = 0
        while pages < max_pages:
            raw = client.get_bytes(NOMINATIONS_URL.format(congress, offset), FEED, "nominations-{0}-{1}".format(congress, offset),
                                   archive=False, headers={"X-Api-Key": key})
            reply = json.loads(raw.decode("utf-8"))
            pages += 1
            found += parse_nominations(reply)
            listed = len(reply.get("nominations") or [])
            if listed < 250 or not (reply.get("pagination") or {}).get("next"):
                break
            offset += 250
    matched, unmatched = match_confirmations(conn, found)
    log("us-ministers: {0} confirmed civilian nomination(s) in {1} page(s); {2} Cabinet holder(s) dated".format(
        len(found), pages, matched))
    return pages, matched, unmatched


# -- the page (src/country_ministers_page.BUILDERS['us']) ---------------------------

LEADERS = ("Speaker of the House", "President Pro Tempore of the Senate", "House Majority Leader", "House Minority Leader",
           "Senate Majority Leader", "Senate Minority Leader", "House Majority Whip", "House Minority Whip",
           "Senate Majority Whip", "Senate Minority Whip", "Assistant House Minority Leader")


ADJECTIVE = {"R": "Republican", "D": "Democratic", "I": "Independent"}


def side(row, majority, minority):
    """The party leadership a role belongs to: the party its title names
    ('Senate Democratic Outreach Chair' is the Democrats', whoever holds it:
    Bernie Sanders sits as an Independent), else the majority's or the
    minority's for a Majority or Minority post, else the holder's own party
    (the Speaker, the President pro tempore)."""
    title = row[2] or ""
    if "Democratic" in title:
        return "D"
    if "Republican" in title:
        return "R"
    if "Majority" in title and majority:
        return majority
    if "Minority" in title and minority:
        return minority
    return row[4]


def _rank(title):
    t = title or ""
    return (LEADERS.index(t) if t in LEADERS else len(LEADERS)), t


def _rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001 - a table this store lacks
        return []


def recent(conn, today, days):
    """[(date, verb, kind, name, party, title, dated)] newest first: the
    leadership's and the executive's own start and end dates (dated True),
    and the Cabinet page's arrivals and departures as our weekly read
    noticed them (dated False), the first read being the baseline."""
    cut = (today - datetime.timedelta(days=days)).isoformat()
    t = today.isoformat()
    out, seen = [], set()

    def add(when, verb, kind, name, party, title, dated):
        day = str(when or "")[:10]
        k = (verb, kind, name, title)
        if day and cut <= day <= t and k not in seen:
            seen.add(k)
            out.append((day, verb, kind, name, party, title, dated))
    base = dict(_rows(conn, "SELECT kind, MIN(substr(first_seen, 1, 10)) FROM us_gov_posts GROUP BY kind"))
    for kind, name, party, title, started, ended, first, gone in _rows(
            conn, "SELECT kind, name, party, title, started, ended, first_seen, gone_seen FROM us_gov_posts"):
        if kind == "cabinet":
            if first and first[:10] > (base.get(kind) or ""):
                add(first, "First listed", kind, name, party, title, False)
            if gone:
                add(gone, "No longer listed", kind, name, party, title, False)
        else:
            add(started, "Took office", kind, name, party, title, True)
            add(ended, "Left office", kind, name, party, title, True)
            if gone and not (ended and ended[:10] <= gone[:10]):
                add(gone, "No longer listed", kind, name, party, title, False)
    return sorted(out, key=lambda r: (r[0], r[1] != "No longer listed"), reverse=True)


def sections(conn, code, today):
    """(sections, seen, foot) for src/country_ministers_page.write."""
    from src import ministers_page as mp
    from src import us_parties

    def tag(party):
        if not party:
            return ""
        return '<span class="ptag" style="background:{0};color:#FFFFFF" title="{1}">{2}</span>'.format(
            mp.e(us_parties.colour(party)), mp.e(us_parties.name(party) or party), mp.e(party))

    def person(name, party, bio, sub, q):
        src = mp._dev_photo(code, bio) if bio and not bio.startswith(("wh:", "ex:")) else None
        return '<div class="mn-p" data-q="{0}">{1}<span><b>{2}</b> {3}<br><small>{4}</small></span></div>'.format(
            mp.e(q.lower()), mp._face(src, name, us_parties.colour(party) if party else "#5B6770"), mp.e(name), tag(party), sub)

    posts = {k: [] for k in KINDS}
    for row in _rows(conn, "SELECT kind, person_key, title, name, party, chamber, state, position, started, ended, "
                           "confirmed, nomination, nomination_url FROM us_gov_posts WHERE gone_seen IS NULL "
                           "AND (ended IS NULL OR ended > ?) ORDER BY position, name", (today.isoformat(),)):
        posts.setdefault(row[0], []).append(row)
    seen = (_rows(conn, "SELECT MAX(last_seen) FROM us_gov_posts") or [(None,)])[0][0]

    def since(d):
        return " · since " + mp.e(mp._day(d)) if d else ""

    exe = "".join(person(n, p, pk, mp.e(title) + since(st), n + " " + title)
                  for _k, pk, title, n, p, _c, _s, _pos, st, _e, _cf, _nm, _nu in posts["executive"])

    def minister(r):
        _k, pk, title, n, p, _c, _s, _pos, _st, _e, confirmed, nom, nom_url = r
        sub = mp.e(title)
        if confirmed:
            cite = '<a href="{0}" target="_blank" rel="noopener">{1}</a>'.format(mp.e(nom_url), mp.e(nom)) if nom_url else mp.e(nom or "")
            sub += " · confirmed by the Senate " + mp.e(mp._day(confirmed)) + (" ({0})".format(cite) if cite else "")
        return person(n, p, pk, sub, n + " " + title)
    cab = posts["cabinet"]
    dated = sum(1 for r in cab if r[10])
    when = ("Senate confirmation dates from Congress.gov's nominations ({0} of {1} matched)".format(dated, len(cab))
            if dated else "The White House gives no dates; Senate confirmation dates will be added from Congress.gov")
    cab_html = ('<article class="mn-c mn-wide"><h3>The President, the Vice President and the Cabinet <a class="mn-ext" '
                'href="{0}" target="_blank" rel="noopener">whitehouse.gov ↗</a></h3><p class="mn-s">The President and the '
                'Vice President with their term (congress-legislators), then the {1} Cabinet members and Cabinet-level '
                'officials in the White House\'s order. {2}. Changes to the White House list are dated by our weekly '
                'read.</p><div class="mn-team">{3}{4}</div></article>').format(
        mp.e(CABINET_URL), len(cab), mp.e(when), exe, "".join(minister(r) for r in cab)) if (cab or exe) else \
        '<p class="mn-empty">No Cabinet collected yet (tools/pull_us_ministers.py).</p>'

    def chamber(ch, label):
        rows = sorted((r for r in posts["leadership"] if r[5] == ch), key=lambda r: _rank(r[2]))
        if not rows:
            return '<p class="mn-empty">No {0} leadership collected yet (tools/pull_us_ministers.py).</p>'.format(label)
        majority = next((r[4] for r in rows if "Majority Leader" in r[2]), None)
        minority = next((r[4] for r in rows if "Minority Leader" in r[2]), None)
        parts = []
        for party in sorted({side(r, majority, minority) for r in rows}, key=lambda p: (p != majority, p or "")):
            mine = [r for r in rows if side(r, majority, minority) == party]
            role = "majority" if party == majority else "minority" if party == minority else ""
            head = "{0} leadership{1}".format(ADJECTIVE.get(party) or us_parties.name(party) or "Party",
                                              " (the {0} party in the {1})".format(role, label) if role else "")
            parts.append('<h4 class="mn-s" style="margin:.6rem 0 .2rem;font-weight:700">{0}</h4><div class="mn-team">{1}</div>'.format(
                mp.e(head), "".join(person(r[3], r[4], r[1], mp.e(r[2]) + (" · " + mp.e(r[6]) if r[6] else "") + since(r[8]),
                                           r[3] + " " + r[2]) for r in mine)))
        return ('<article class="mn-c mn-wide"><h3>{0} leadership</h3><p class="mn-s">The {1}\'s presiding officer and '
                'each party\'s elected leaders, with the day each took the post, from congress-legislators '
                '(<code>leadership_roles</code>). The United States has no shadow cabinet: the minority party\'s '
                'leaders are its nearest equivalent and are shown as party leadership.</p>{2}</article>').format(
            mp.e(label.capitalize()), mp.e(label), "".join(parts))
    rec = "".join(
        '<div class="mn-ch" data-q="{0}"><span class="mn-d">{1}</span><span class="mn-k {2}">{3}</span><span>{4}</span></div>'.format(
            mp.e(((name or "") + " " + (title or "")).lower()), mp.e(mp._day(when)),
            "out" if verb in ("Left office", "No longer listed") else "in", mp.e(verb),
            mp.e(name or "") + " " + tag(party) + " · " + mp.e(title or "") +
            ("" if dated else ' <small>(the day our weekly read noticed; the White House gives no date)</small>'))
        for when, verb, _kind, name, party, title, dated in recent(conn, today, mp.RECENT_DAYS)) or \
        '<p class="mn-empty">No appointment or departure in the last {0} days.</p>'.format(mp.RECENT_DAYS)
    out = (("cabinet", "Cabinet", "", cab_html), ("house", "House leadership", "", chamber("house", "House")),
           ("senate", "Senate leadership", "", chamber("senate", "Senate")),
           ("recent", "Recent changes", "", '<div class="mn-c mn-wide">' + rec + '</div>'))
    foot = ("The Cabinet: the White House's Cabinet page (whitehouse.gov), names and titles only, as last read; it gives no "
            "dates, so its changes are dated by the weekly read. The President, the Vice President and the party "
            "leadership of the House and the Senate: congress-legislators (public domain), with its dates. "
            + ("Senate confirmation dates: Congress.gov's nominations, matched by surname and title. " if dated else "") +
            "The United States has no shadow cabinet. Photos: the member photos of Congress (public domain, GPO) or initials.")
    return out, seen, foot
