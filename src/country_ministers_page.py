"""Ministers and departments for the country editions: /<code>/ministers.html.

Christopher, 28 October 2026: a Ministers page for the Canada federal
edition, matching the UK's (src/ministers_page.py). The UK page's shell
(ministers_page.page_html: the tab bar, the search box, its CSS and script)
draws it; the UK page is byte for byte unchanged. Canada and Australia:
BUILDERS names the editions that have one.

CANADA (src/ca_ministers.py, tools/pull_ca_ministers.py, the Canada weekly):

  * Cabinet: the Ministry in the order of precedence, each with the House's
    title and the Prime Minister's Office's fuller one where it says more,
    the province, the House's date of appointment, and the parliamentary
    secretaries whose title names the minister. Who sits in Cabinet is the
    PMO's Cabinet page where it was read, else every Ministry member whose
    House title is not a Secretary of State's.
  * Secretaries of State: the rest of the Ministry, the same way.
  * Parliamentary secretaries: the House's list, with constituency and
    whom each supports, as the House titles them.
  * Recent changes: appointments and departures in the last RECENT_DAYS
    days. The Ministry's carry the House's dates; the parliamentary
    secretaries' list has none, so theirs are the day the weekly read first
    or last listed them (the UK's gov_posts do the same), the first read
    being the baseline, not a change.
  * Official Opposition: the Conservative shadow cabinet from the party's
    own page (conservative.ca; Chris approved the source on 28 October
    2026), in the page's order, each critic matched to a sitting member by
    riding and name (ca_shadow_posts), credited to the party. Its changes
    join Recent changes, dated by the weekly read.

AUSTRALIA (src/au_ministers.py, tools/pull_au_ministers.py, the Australia
weekly; 29 October 2026, Chris: "Yes, build ... Australia's pages"):

  * Cabinet: the current Ministry's members with a 'Cabinet Minister' record
    in the Parliamentary Handbook, the Prime Minister and the Deputy first,
    then by surname, each with every post the Handbook lists for them, the
    chamber and electorate (au_members, by PHID) and the earliest start date.
  * Outer ministry: the Ministry's other ministers.
  * Assistant ministers: those whose every post is an assistant minister's.
  * Recent changes: posts started, ended or no longer listed in the last
    RECENT_DAYS days, the Handbook's dates where it gives them, else the
    weekly read's (the first read is the baseline, not a change). Every post
    of the second Albanese Ministry starts on or before 13 May 2025 in the
    Handbook, so a mid-term change shows only as the Handbook records it:
    the page says so.
  * Opposition: the current shadow ministry (the Taylor Shadow Ministry on
    29 October 2026), shadow Cabinet, shadow ministers and shadow assistant
    ministers, the same way; its records do carry mid-term dates.

BRAZIL (src/br_ministers.py, tools/pull_br_ministers.py, the Brazil weekly;
29 October 2026, Chris: "fill all gaps we can"):

  * Presidency: the five ministers of the Presidency of the Republic, as
    the Planalto lists them.
  * Ministries: the ministers of the ministries, then the Advocacia-Geral
    and the Controladoria-Geral da União (heads with a minister's status),
    in the Planalto's order, each with the post as printed.
  * Recent changes: holders first listed or no longer listed in the last
    RECENT_DAYS days, dated by the weekly read (the page gives no dates; the
    first read is the baseline, not a change).
  A minister who holds a seat in Congress is joined to br_members by name
  (br_ministers.match, only where unambiguous) and shown with that member's
  party, state and profile. Brazil has no shadow cabinet: none is shown.

People are linked to au_members by the Handbook's PHID (au_members.phid,
kept only where unambiguous); a PHID no member carries is shown with the
Handbook's own name, unlinked. Party tags: src/au_parties.py.

A holder the PMO lists and the House does not (yet) is shown "listed by the
Prime Minister's Office", as the UK page shows a GOV.UK role it cannot match.
The single mandate letter (21 May 2025) and the Cabinet committees are
linked. Photos: the member photos the profiles use (src/member_photos.py,
Wikimedia Commons), else initials. Names link to the member's profile page
where the edition has one.

LATIN AMERICA (src/latam_ministers.py, tools/pull_latam_ministers.py, the
Peru and Uruguay weeklies; 29 October 2026, Chris: "fill all gaps we can"):
a tab per member country, Peru's Council of Ministers (gob.pe: start date
and appointing resolution) and Uruguay's ministers and undersecretaries
(gub.uy) first; each other member says why it is not collected.

    write(site_dir, code, name, conn, labels, today) -> [paths]
"""

from __future__ import annotations

import datetime
import glob
import os
import re

from src import ministers_page as mp

RECENT_DAYS = mp.RECENT_DAYS



def _rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001 - a table this store lacks
        return []


def _party(party):
    from src import ca_5ca_issues
    got = ca_5ca_issues.PARTY_NAMES["commons"].get(party or "")
    return (got[2], got[1], got[0]) if got else ("#5B6770", party or "", party or "")


def _tag(party):
    colour, short, full = _party(party)
    if not short:
        return ""
    return '<span class="ptag" style="background:{0};color:#FFFFFF" title="{1}">{2}</span>'.format(
        mp.e(colour), mp.e(full), mp.e(short))


def _person(name, party, src, link, sub, extra="", q=""):
    who = '<a href="{0}">{1}</a>'.format(mp.e(link), mp.e(name)) if link else mp.e(name)
    return '<div class="mn-p" data-q="{0}">{1}<span><b>{2}</b> {3}<br><small>{4}</small>{5}</span></div>'.format(
        mp.e(q.lower()), mp._face(src, name, _party(party)[0]), who, _tag(party), sub, extra)


def profile_links(code, profiles_dir=None):
    """{person_id: '/<code>/members/<file>.html'} for every profile the
    edition draws (profiles/<code>/<name>-<id>.md)."""
    from src import country_pages
    if not country_pages.profiles_on(code):
        return {}
    out = {}
    for path in glob.glob(os.path.join(profiles_dir or country_pages.PROFILES_DIR, code, "*.md")):
        stem = os.path.basename(path)[:-3]
        hit = re.search(r"-(\d+)$", stem)
        if hit:
            out[hit.group(1)] = "/{0}/members/{1}.html".format(code, stem)
    return out


# -- Canada ----------------------------------------------------------------------

def ca_data(conn, today):
    """{ministry: [person], secretaries: [ps], pm_only: [(page, name, role)],
    has_pm_cabinet: bool, seen: last read}."""
    t = today.isoformat()
    members = {str(p): (n, party, con, prov) for p, n, party, con, prov in _rows(
        conn, "SELECT person_id, name, party, constituency, province FROM ca_members")}
    pm = {}
    for page, name, role, pid in _rows(conn, "SELECT page, name, role, person_id FROM ca_gov_pm_roles "
                                             "WHERE gone_seen IS NULL ORDER BY page, position"):
        pm.setdefault(page, []).append((name, role, pid))
    pm_role = {}
    for page in ("cabinet", "secretaries-state", "parliamentary-secretaries"):
        for _n, role, pid in pm.get(page, []):
            if pid and pid not in pm_role:
                pm_role[pid] = role
    cabinet_ids = {pid for _n, _r, pid in pm.get("cabinet", []) if pid}
    ministry = {}
    for pid, title, name, hon, prec, prov, started in _rows(
            conn, "SELECT person_id, title, name, honorific, precedence, province, started FROM ca_gov_posts "
                  "WHERE kind = 'ministry' AND gone_seen IS NULL AND (ended IS NULL OR ended > ?) "
                  "ORDER BY precedence, name", (t,)):
        m = ministry.setdefault(pid, {"id": pid, "name": name, "honorific": hon, "precedence": prec, "titles": [],
                                      "province": prov, "since": started})
        m["titles"].append(title)
        if started and (not m["since"] or started < m["since"]):
            m["since"] = started
    for m in ministry.values():
        facts = members.get(m["id"])
        m["party"] = facts[1] if facts else None
        m["constituency"] = facts[2] if facts else None
        m["pm_role"] = pm_role.get(m["id"])
        m["cabinet"] = (m["id"] in cabinet_ids) if cabinet_ids else not all(
            t.startswith("Secretary of State") for t in m["titles"])
    secretaries = []
    for pid, title, name, con, prov, caucus, first in _rows(
            conn, "SELECT person_id, title, name, constituency, province, caucus, first_seen FROM ca_gov_posts "
                  "WHERE kind = 'parliamentary_secretary' AND gone_seen IS NULL ORDER BY name"):
        secretaries.append({"id": pid, "name": name, "title": title, "constituency": con, "province": prov,
                            "party": caucus or (members.get(pid) or (None, None))[1], "pm_role": pm_role.get(pid)})
    secretaries.sort(key=lambda s: (_cm().fold((s["name"] or "").split()[-1] if s["name"] else ""), s["name"] or ""))
    house_ids = set(ministry) | {s["id"] for s in secretaries}
    pm_only = [(page, name, role, pid) for page, rows in sorted(pm.items()) for name, role, pid in rows
               if not pid or pid not in house_ids]
    seen = _rows(conn, "SELECT MAX(last_seen) FROM ca_gov_posts")
    return {"ministry": sorted(ministry.values(), key=lambda m: (m["precedence"] or 999, m["name"] or "")),
            "secretaries": secretaries, "pm_only": pm_only, "has_pm_cabinet": bool(cabinet_ids),
            "seen": seen[0][0] if seen else None, "members": members}


def ca_recent(conn, today):
    """[(date, kind, person_id, name, party, title, dated)] newest first; kind
    'in' (appointed), 'out' (left), 'gone' (no longer listed), 'listed'
    (first listed); dated False when the date is the read's, not the House's."""
    cut = (today - datetime.timedelta(days=RECENT_DAYS)).isoformat()
    t = today.isoformat()
    party = {str(p): party for p, party in _rows(conn, "SELECT person_id, party FROM ca_members")}
    out, seen = [], set()

    def add(when, kind, pid, name, title, dated):
        day = str(when or "")[:10]
        key = (kind, pid, (title or "").lower())
        if day and cut <= day <= t and key not in seen:
            seen.add(key)
            out.append((day, kind, pid, name, party.get(str(pid)), title, dated))

    base = dict(_rows(conn, "SELECT kind, MIN(substr(first_seen, 1, 10)) FROM ca_gov_posts GROUP BY kind"))
    for kind, pid, name, title, started, ended, first, gone in _rows(
            conn, "SELECT kind, person_id, name, title, started, ended, first_seen, gone_seen FROM ca_gov_posts"):
        if kind == "ministry":
            add(started, "in", pid, name, title, True)
            add(ended, "out", pid, name, title, True)
        elif first and first[:10] > (base.get(kind) or ""):
            add(first, "listed", pid, name, title, False)
        if gone and not (ended and ended[:10] <= gone[:10]):
            add(gone, "gone", pid, name, title, False)
    shadow_base = (_rows(conn, "SELECT MIN(substr(first_seen, 1, 10)) FROM ca_shadow_posts") or [(None,)])[0][0] or ""
    for pid, name, role, first, gone in _rows(
            conn, "SELECT person_id, name, role, first_seen, gone_seen FROM ca_shadow_posts"):
        if first and first[:10] > shadow_base:
            add(first, "listed", pid, name, "Shadow cabinet: " + role, False)
        if gone:
            add(gone, "gone", pid, name, "Shadow cabinet: " + role, False)
    return sorted(out, key=lambda r: (r[0], r[1] in ("in", "listed")), reverse=True)


def _since(m):
    return " · since " + mp.e(mp._day(m["since"])) if m.get("since") else ""


def ca_sections(conn, code, today):
    data = ca_data(conn, today)
    links = profile_links(code)
    photo = lambda pid: mp._dev_photo(code, pid)            # noqa: E731
    ps_by_minister = {}
    for s in data["secretaries"]:
        for m in data["ministry"]:
            if _cm().supports(s["title"], m["titles"] + [m["pm_role"]]):
                ps_by_minister.setdefault(m["id"], []).append(s)

    def minister(m):
        house = "; ".join(m["titles"])
        sub = mp.e(m["pm_role"]) if m["pm_role"] and m["pm_role"].lower() != house.lower() else mp.e(house)
        if m["pm_role"] and m["pm_role"].lower() != house.lower():
            sub += ' <em class="mn-lead" title="The House of Commons\' title">House: {0}</em>'.format(mp.e(house))
        sub += (" · " + mp.e(m["province"]) if m["province"] else "") + _since(m)
        ps = ps_by_minister.get(m["id"], [])
        extra = ""
        if ps:
            extra = '<br><small>Parliamentary secretar{0}: {1}</small>'.format(
                "y" if len(ps) == 1 else "ies", ", ".join(
                    '<a href="{0}">{1}</a>'.format(mp.e(links[s["id"]]), mp.e(s["name"])) if s["id"] in links
                    else mp.e(s["name"]) for s in ps))
        return _person(m["name"], m["party"], photo(m["id"]), links.get(m["id"]), sub, extra,
                       " ".join([m["name"] or "", house, m["pm_role"] or ""] + [s["name"] or "" for s in ps]))

    def pm_only(pages):
        rows = [r for r in data["pm_only"] if r[0] in pages]
        return "".join(_person(name, (data["members"].get(pid) or (None, None))[1] if pid else None, photo(pid) if pid else None,
                               links.get(pid), mp.e(role) + " · listed by the Prime Minister's Office; not in the House's "
                               "list as last read", "", name + " " + role) for _p, name, role, pid in rows)

    cab = [m for m in data["ministry"] if m["cabinet"]]
    sos = [m for m in data["ministry"] if not m["cabinet"]]
    how = ("Cabinet as the Prime Minister's Office lists it" if data["has_pm_cabinet"] else
           "Cabinet: the Ministry's members whose House title is not a Secretary of State's (the PMO's Cabinet page "
           "was not read)")
    cab_html = ('<article class="mn-c mn-wide"><h3>The Cabinet <a class="mn-ext" href="https://www.pm.gc.ca/en/cabinet" '
                'target="_blank" rel="noopener">pm.gc.ca ↗</a></h3><p class="mn-s">{0}: {1} ministers in the order of '
                'precedence, from the House of Commons\' Ministry list. All were given one mandate letter, '
                '<a href="{2}" target="_blank" rel="noopener">21 May 2025 ↗</a>; Cabinet\'s committees and their members: '
                '<a href="{3}" target="_blank" rel="noopener">pm.gc.ca ↗</a>.</p><div class="mn-team">{4}{5}</div></article>').format(
        mp.e(how), len(cab), mp.e(_cm().MANDATE_LETTER), mp.e(_cm().COMMITTEES_URL),
        "".join(minister(m) for m in cab), pm_only(("cabinet",))) if (cab or pm_only(("cabinet",))) else \
        '<p class="mn-empty">No Ministry posts collected yet (tools/pull_ca_ministers.py).</p>'
    sos_html = ('<article class="mn-c mn-wide"><h3>Secretaries of State <a class="mn-ext" href="https://www.pm.gc.ca/en/'
                'secretaries-state" target="_blank" rel="noopener">pm.gc.ca ↗</a></h3><p class="mn-s">Members of the Ministry '
                'outside Cabinet, each supporting a Cabinet minister in a part of a portfolio.</p><div class="mn-team">{0}{1}'
                '</div></article>').format("".join(minister(m) for m in sos), pm_only(("secretaries-state",))) if (
        sos or pm_only(("secretaries-state",))) else '<p class="mn-empty">No Secretaries of State collected yet.</p>'

    def ps_row(s):
        sub = mp.e(s["title"]) + (" · " + mp.e(s["constituency"]) if s["constituency"] else "") + (
            ", " + mp.e(s["province"]) if s["province"] else "")
        return _person(s["name"], s["party"], photo(s["id"]), links.get(s["id"]), sub, "",
                       " ".join(x or "" for x in (s["name"], s["title"], s["constituency"])))
    ps_html = ('<article class="mn-c mn-wide"><h3>Parliamentary secretaries <a class="mn-ext" href="https://www.pm.gc.ca/en/'
               'parliamentary-secretaries" target="_blank" rel="noopener">pm.gc.ca ↗</a></h3><p class="mn-s">{0} members '
               'who assist a minister or Secretary of State, as the House of Commons lists them. Not members of the '
               'Ministry.</p><div class="mn-team">{1}{2}</div></article>').format(
        len(data["secretaries"]), "".join(ps_row(s) for s in data["secretaries"]),
        pm_only(("parliamentary-secretaries",))) if data["secretaries"] else \
        '<p class="mn-empty">No parliamentary secretaries collected yet.</p>'

    verbs = {"in": ("Appointed", "in"), "out": ("Left", "out"), "gone": ("No longer listed", "out"),
             "listed": ("First listed", "in")}
    rec = "".join(
        '<div class="mn-ch" data-q="{0}"><span class="mn-d">{1}</span><span class="mn-k {2}">{3}</span><span>{4}</span></div>'.format(
            mp.e(((name or "") + " " + (title or "")).lower()), mp.e(mp._day(when)), verbs[kind][1], verbs[kind][0],
            ('<a href="{0}">{1}</a>'.format(mp.e(links[pid]), mp.e(name)) if pid in links else mp.e(name or pid)) + " " +
            _tag(party) + " · " + mp.e(title) + ("" if dated else ' <small>(the day our weekly read noticed; the House '
                                                              'gives no date)</small>'))
        for when, kind, pid, name, party, title, dated in ca_recent(conn, today)) or \
        '<p class="mn-empty">No appointment or departure in the last {0} days.</p>'.format(RECENT_DAYS)

    shadow = {}
    for pid, role, name, pos in _rows(conn, "SELECT person_id, role, name, position FROM ca_shadow_posts "
                                            "WHERE gone_seen IS NULL ORDER BY position, role"):
        shadow.setdefault(pid, {"id": pid, "name": name, "roles": [], "pos": pos})["roles"].append(role)

    def critic(c):
        facts = data["members"].get(c["id"]) or (c["name"], "Conservative", None, None)
        sub = mp.e("; ".join(c["roles"])) + (" · " + mp.e(facts[2]) if facts[2] else "") + (
            ", " + mp.e(facts[3]) if facts[3] else "")
        return _person(facts[0] or c["name"], facts[1], photo(c["id"]), links.get(c["id"]), sub, "",
                       " ".join([facts[0] or c["name"] or "", facts[2] or ""] + c["roles"]))
    critics = sorted(shadow.values(), key=lambda c: (c["pos"] or 999, c["name"] or ""))
    opp_html = ('<article class="mn-c mn-wide"><h3>The Official Opposition\'s shadow cabinet <a class="mn-ext" '
                'href="{0}" target="_blank" rel="noopener">conservative.ca ↗</a></h3><p class="mn-s">{1} Conservative '
                'members and their critic roles, in the party\'s order, as the Conservative Party of Canada publishes '
                'them; each matched to a sitting member by riding and name. The party gives no dates: changes are '
                'the day our weekly read noticed them.</p><div class="mn-team">{2}</div></article>').format(
        mp.e(_cm().SHADOW_URL), len(critics), "".join(critic(c) for c in critics)) if critics else \
        '<p class="mn-empty">No shadow cabinet collected yet (tools/pull_ca_ministers.py).</p>'
    sections = (("cabinet", "Cabinet", "", cab_html), ("sos", "Secretaries of State", "", sos_html),
                ("ps", "Parliamentary secretaries", "", ps_html),
                ("recent", "Recent changes", "", '<div class="mn-c mn-wide">' + rec + '</div>'),
                ("opposition", "Official Opposition", "", opp_html))
    foot = ("The Ministry and the parliamentary secretaries: the House of Commons' lists (ourcommons.ca), as last read; "
            "dates of appointment are the House's. Fuller titles and Cabinet membership: the Prime Minister's Office "
            "(pm.gc.ca, Crown copyright, reproduced for non-commercial use), matched to the House's members by name. "
            "The Official Opposition's shadow cabinet: the Conservative Party of Canada (conservative.ca), matched to the "
            "House's members by riding and name. Parliamentary secretaries' and the shadow cabinet's changes are dated "
            "by the weekly read. Photos: Wikimedia Commons (each photo's "
            "own licence, on the member's profile) or initials.")
    return sections, data["seen"], foot


# -- Ireland (29 October 2026; src/ie_ministers.py, tools/pull_ie_ministers.py) ---------
#
# Chris approved the build on 29 October 2026. Four tabs: the Government (the
# Taoiseach, the Tánaiste and the Ministers, each with the Ministers of State
# whose department they share), the Ministers of State, Recent changes (the
# Oireachtas record's own dates; the spokespeople's by the weekly read) and the
# opposition's spokespeople from each party's Wikipedia front-bench article.

def _ie_tag(party):
    from src import ie_parties
    return ie_parties.tag(party, mp.e)


def _ie_person(name, party, src, sub, extra="", q=""):
    from src import ie_parties
    return '<div class="mn-p" data-q="{0}">{1}<span><b>{2}</b> {3}<br><small>{4}</small>{5}</span></div>'.format(
        mp.e(q.lower()), mp._face(src, name, ie_parties.colour(party)), mp.e(name), _ie_tag(party), sub, extra)


def _ie_dept(office):
    """'Minister for Health' -> 'health'; 'Minister of State at the Department of
    Health and at the Department of Housing, ...' -> ['health', 'housing, ...']."""
    o = re.sub(r"\s+with (special )?responsibility.*$", "", office or "", flags=re.I)
    if o.startswith("Minister of State"):
        parts = re.split(r"(?:,| and)? (?:at )?the Department of (?:the )?", o)
        return [p.strip(" ,;").lower() for p in parts[1:] if p.strip(" ,;")]
    m = re.match(r"Minister for (.+)$", o)
    return [m.group(1).strip().lower()] if m else []


def ie_data(conn, today):
    """{government: [person], ministers_of_state: [person], seen}."""
    members = {c: (n, party, rep) for c, n, party, rep in _rows(
        conn, "SELECT member_code, name, party, represents FROM ie_members")}
    people = {}
    for code, office, kind, started, name, src in _rows(
            conn, "SELECT member_code, office, kind, started, name, source FROM ie_gov_posts WHERE ended IS NULL "
                  "AND kind IN ('taoiseach', 'tanaiste', 'minister', 'minister_of_state') ORDER BY started, office"):
        facts = members.get(code) or (name, None, None)
        p = people.setdefault(code, {"id": code, "name": facts[0] or name, "party": facts[1], "seat": facts[2],
                                     "offices": [], "kinds": set(), "since": None, "wiki": False})
        p["offices"].append((office, started, src))
        p["kinds"].add(kind)
        if kind != "tanaiste" and started and (not p["since"] or started < p["since"]):
            p["since"] = started
    rank = {"taoiseach": 0, "tanaiste": 1, "minister": 2}
    gov = sorted((p for p in people.values() if p["kinds"] & set(rank)),
                 key=lambda p: (min(rank[k] for k in p["kinds"] if k in rank), p["since"] or "", p["name"]))
    mos = sorted((p for p in people.values() if not p["kinds"] & set(rank)),
                 key=lambda p: (_cm_fold(p["name"].split()[-1]), p["name"]))
    seen = _rows(conn, "SELECT MAX(last_seen) FROM ie_gov_posts WHERE source = 'oireachtas'")
    return {"government": gov, "ministers_of_state": mos, "seen": seen[0][0] if seen else None}


def _cm_fold(s):
    from src import ie_ministers
    return ie_ministers.fold(s)


def ie_recent(conn, today):
    """[(date, kind, code, name, party, title, dated)] newest first, as ca_recent."""
    cut = (today - datetime.timedelta(days=RECENT_DAYS)).isoformat()
    t = today.isoformat()
    party = {c: p for c, p in _rows(conn, "SELECT member_code, party FROM ie_members")}
    out, seen = [], set()

    def add(when, kind, code, name, title, dated):
        day = str(when or "")[:10]
        key = (kind, code, (title or "").lower())
        if day and cut <= day <= t and key not in seen:
            seen.add(key)
            out.append((day, kind, code, name, party.get(code), title, dated))

    for code, name, office, started, ended in _rows(
            conn, "SELECT member_code, name, office, started, ended FROM ie_gov_posts "
                  "WHERE kind IN ('taoiseach', 'tanaiste', 'minister', 'minister_of_state')"):
        add(started, "in", code, name, office, True)
        add(ended, "out", code, name, office, True)
    base = (_rows(conn, "SELECT MIN(substr(first_seen, 1, 10)) FROM ie_spokespeople") or [(None,)])[0][0] or ""
    for code, name, role, party_, first, gone in _rows(
            conn, "SELECT member_code, name, role, party, first_seen, gone_seen FROM ie_spokespeople"):
        if first and first[:10] > base:
            add(first, "listed", code, name, party_ + " spokesperson: " + role, False)
        if gone:
            add(gone, "gone", code, name, party_ + " spokesperson: " + role, False)
    return sorted(out, key=lambda r: (r[0], r[1] in ("in", "listed")), reverse=True)


def ie_sections(conn, code, today):
    from src import ie_ministers
    data = ie_data(conn, today)
    photo = lambda c: mp._dev_photo(code, c)                # noqa: E731
    mos_of = {}
    for s in data["ministers_of_state"]:
        depts = [d for o, _st, _src in s["offices"] for d in _ie_dept(o)]
        for m in data["government"]:
            mine = [d for o, _st, _src in m["offices"] for d in _ie_dept(o)]
            if any(d in mine for d in depts) or ("taoiseach" in depts and "taoiseach" in m["kinds"]):
                mos_of.setdefault(m["id"], []).append(s)

    def offices(p):
        parts = []
        for o, started, src in p["offices"]:
            line = mp.e(o) + (" · since " + mp.e(mp._day(started)) if started else "")
            if src == "wikipedia":
                line += ' <em class="mn-lead" title="Not an office in the Oireachtas record">Wikipedia</em>'
            parts.append(line)
        return "<br>".join(parts)

    def minister(m):
        sub = offices(m) + (" · TD for " + mp.e(m["seat"]) if m["seat"] else "")
        ms = mos_of.get(m["id"], [])
        extra = '<br><small>Minister{0} of State: {1}</small>'.format(
            "" if len(ms) == 1 else "s", ", ".join(mp.e(s["name"]) for s in ms)) if ms else ""
        return _ie_person(m["name"], m["party"], photo(m["id"]), sub, extra,
                          " ".join([m["name"], m["seat"] or ""] + [o for o, _s, _r in m["offices"]] + [s["name"] for s in ms]))

    gov, mos = data["government"], data["ministers_of_state"]
    gov_html = ('<article class="mn-c mn-wide"><h3>The Government <a class="mn-ext" href="https://www.oireachtas.ie/en/members/" '
                'target="_blank" rel="noopener">oireachtas.ie ↗</a></h3><p class="mn-s">The Taoiseach, the Tánaiste and the {0} '
                'members holding a Minister\'s office, from the Oireachtas members record (dates of appointment are its own). '
                'The Tánaiste is not an office in that record: it is English Wikipedia\'s "Tánaiste" article ({1}).</p>'
                '<div class="mn-team">{2}</div></article>').format(
        sum(1 for m in gov if "minister" in m["kinds"]), mp.e(ie_ministers.WIKI_CREDIT), "".join(minister(m) for m in gov)) \
        if gov else '<p class="mn-empty">No Government offices collected yet (tools/pull_ie_ministers.py).</p>'
    mos_html = ('<article class="mn-c mn-wide"><h3>Ministers of State</h3><p class="mn-s">{0} junior ministers, each at one or '
                'more departments, from the Oireachtas members record. Not members of the Government.</p><div class="mn-team">{1}'
                '</div></article>').format(len(mos), "".join(
                    _ie_person(s["name"], s["party"], photo(s["id"]), offices(s) + (" · TD for " + mp.e(s["seat"]) if s["seat"] else ""),
                               "", " ".join([s["name"], s["seat"] or ""] + [o for o, _s, _r in s["offices"]])) for s in mos)) \
        if mos else '<p class="mn-empty">No Ministers of State collected yet.</p>'

    verbs = {"in": ("Appointed", "in"), "out": ("Left", "out"), "gone": ("No longer listed", "out"),
             "listed": ("First listed", "in")}
    rec = "".join(
        '<div class="mn-ch" data-q="{0}"><span class="mn-d">{1}</span><span class="mn-k {2}">{3}</span><span>{4}</span></div>'.format(
            mp.e(((name or "") + " " + (title or "")).lower()), mp.e(mp._day(when)), verbs[kind][1], verbs[kind][0],
            mp.e(name or pid) + " " + _ie_tag(party) + " · " + mp.e(title) + (
                "" if dated else ' <small>(the day our weekly read noticed; the article gives no date)</small>'))
        for when, kind, pid, name, party, title, dated in ie_recent(conn, today)) or \
        '<p class="mn-empty">No appointment or departure in the last {0} days.</p>'.format(RECENT_DAYS)

    members = {c: (n, party, rep) for c, n, party, rep in _rows(
        conn, "SELECT member_code, name, party, represents FROM ie_members")}
    benches = {}
    for article, party, c, role, name, section, elected, pos, url in _rows(
            conn, "SELECT article, party, member_code, role, name, section, elected, position, url FROM ie_spokespeople "
                  "WHERE gone_seen IS NULL ORDER BY position"):
        b = benches.setdefault(article, {"party": party, "url": url, "people": {}})
        person = b["people"].setdefault(c, {"id": c, "name": name, "elected": elected, "section": section,
                                            "roles": [], "pos": pos})
        person["roles"].append(role)
    opp = []
    for article, _p in ie_ministers.FRONT_BENCHES:
        b = benches.get(article)
        if not b:
            continue
        sections = {}
        for p in sorted(b["people"].values(), key=lambda p: p["pos"] or 0):
            sections.setdefault(p["section"], []).append(p)
        inner = "".join('<p class="mn-s"><b>{0}</b></p><div class="mn-team">{1}</div>'.format(
            mp.e(sec), "".join(_ie_person((members.get(p["id"]) or (p["name"],))[0], b["party"], photo(p["id"]),
                                          mp.e("; ".join(p["roles"])) + " · " + mp.e(p["elected"] or ""), "",
                                          " ".join([p["name"], p["elected"] or ""] + p["roles"])) for p in ps))
            for sec, ps in sections.items())
        opp.append('<article class="mn-c mn-wide"><h3>{0} <a class="mn-ext" href="{1}" target="_blank" rel="noopener">'
                   'Wikipedia ↗</a></h3><p class="mn-s">{2} members, from the article "{3}" on English Wikipedia ({4}), '
                   'each matched to a sitting member by name and constituency.</p>{5}</article>'.format(
                       mp.e(b["party"]), mp.e(b["url"] or "#"), len(b["people"]), mp.e(article),
                       mp.e(ie_ministers.WIKI_CREDIT), inner))
    opp_html = "".join(opp) + ('<p class="mn-s">Other opposition parties and groups (People Before Profit-Solidarity, Aontú, '
                               'Independent Ireland, the Green Party and the independents) have no front-bench article on '
                               'Wikipedia; their spokespeople are not shown.</p>' if opp else "") or \
        '<p class="mn-empty">No spokespeople collected yet (tools/pull_ie_ministers.py).</p>'
    sections = (("government", "Government", "", gov_html), ("mos", "Ministers of State", "", mos_html),
                ("recent", "Recent changes", "", '<div class="mn-c mn-wide">' + rec + '</div>'),
                ("opposition", "Opposition spokespeople", "", opp_html))
    foot = ("The Government and the Ministers of State: the Houses of the Oireachtas members record (api.oireachtas.ie), "
            "as last read; dates of appointment are its own. The Tánaiste and the opposition's spokespeople: English "
            "Wikipedia (CC BY-SA 4.0), the \"Tánaiste\" article and each party's front-bench article, linked above at "
            "the revision read; spokespeople are matched to the Oireachtas's members by name and constituency, and "
            "their changes are dated by the weekly read. Photos: the Houses of the Oireachtas, or initials.")
    return sections, data["seen"], foot


def _cm():
    from src import ca_ministers
    return ca_ministers


# -- Australia ---------------------------------------------------------------------

def _au_tag(party):
    from src import au_parties
    colour, short, full = au_parties.info(party)
    if not short:
        return ""
    return '<span class="ptag" style="background:{0};color:#FFFFFF" title="{1}">{2}</span>'.format(
        mp.e(colour), mp.e(full), mp.e(short))


def _au_person(name, party, src, link, sub, q=""):
    from src import au_parties
    who = '<a href="{0}">{1}</a>'.format(mp.e(link), mp.e(name)) if link else mp.e(name)
    return '<div class="mn-p" data-q="{0}">{1}<span><b>{2}</b> {3}<br><small>{4}</small></span></div>'.format(
        mp.e(q.lower()), mp._face(src, name, au_parties.info(party)[0] if party else au_parties.GREY), who,
        _au_tag(party) if party else "", sub)


def au_sections(conn, code, today):
    from src import au_ministers as am
    members = {}
    for pid, name, party, house, electorate, phid in _rows(
            conn, "SELECT person_id, name, party, house, electorate, phid FROM au_members WHERE phid IS NOT NULL"):
        members[phid] = (str(pid), name, party, house, electorate)
    links = profile_links(code)
    photo = lambda pid: mp._dev_photo(code, pid) if pid else None  # noqa: E731

    def facts(p):
        """(person_id, name, party, where) for a Handbook person."""
        got = members.get(p["phid"])
        chamber = "Senator" if p["chamber"] == "Senator" else "Member" if p["chamber"] == "Member" else ""
        if not got:
            return None, p["name"], None, chamber
        pid, name, party, house, electorate = got
        where = ("Senator for " + electorate if house == "senate" else "Member for " + electorate) if electorate else chamber
        return pid, name or p["name"], party, where

    def person(p):
        pid, name, party, where = facts(p)
        sub = mp.e("; ".join(p["titles"]) or ("Cabinet" if p["cabinet"] else "")) + (
            " · " + mp.e(where) if where else "") + (" · since " + mp.e(mp._day(p["since"])) if p["since"] else "")
        return _au_person(name, party, photo(pid), links.get(pid), sub, " ".join([name or "", where or ""] + p["titles"]))

    def card(heading, note, people, empty):
        if not people:
            return '<p class="mn-empty">{0}</p>'.format(mp.e(empty))
        return ('<article class="mn-c mn-wide"><h3>{0}</h3><p class="mn-s">{1}</p><div class="mn-team">{2}</div>'
                '</article>').format(mp.e(heading), note, "".join(person(p) for p in sorted(people, key=am.lead_rank)))

    cur, gov = am.team(conn, "ministry", today)
    scur, shadow = am.team(conn, "shadow", today)
    as_recorded = ("Dates are the Handbook's, as it records them: every post of this Ministry starts on or before "
                   "its swearing-in, so a change made since may not be dated there.")
    if cur:
        cab = [p for p in gov if p["cabinet"]]
        asst = [p for p in gov if not p["cabinet"] and p["assistant_only"]]
        outer = [p for p in gov if not p["cabinet"] and not p["assistant_only"]]
        gname = "{0}, from {1}".format(cur[1], mp._day(cur[2]))
        cab_html = card("The Cabinet", "{0}: {1} ministers with a Cabinet record in the Parliamentary Handbook, the Prime "
                        "Minister and the Deputy first, then by surname, each with every post the Handbook lists. "
                        "{2}".format(mp.e(gname), len(cab), mp.e(as_recorded)), cab, "No Cabinet records collected yet.")
        outer_html = card("The outer ministry", "{0} ministers outside Cabinet.".format(len(outer)), outer,
                          "No outer ministers collected yet.")
        asst_html = card("Assistant ministers", "{0} assistant ministers, each assisting a minister in part of a "
                         "portfolio. Not members of Cabinet.".format(len(asst)), asst, "No assistant ministers collected yet.")
    else:
        cab_html = outer_html = asst_html = ('<p class="mn-empty">No Ministry collected yet '
                                             '(tools/pull_au_ministers.py).</p>')
    if scur:
        scab = [p for p in shadow if p["cabinet"]]
        sasst = [p for p in shadow if not p["cabinet"] and p["assistant_only"]]
        souter = [p for p in shadow if not p["cabinet"] and not p["assistant_only"]]
        sname = "{0}, from {1}".format(scur[1], mp._day(scur[2]))
        opp_html = (card("The shadow Cabinet", "{0}: {1} members of the shadow Cabinet, the Leader of the Opposition and "
                         "the Deputy first, as the Parliamentary Handbook lists them.".format(mp.e(sname), len(scab)),
                         scab, "No shadow Cabinet collected yet.") +
                    card("Shadow ministers", "{0} shadow ministers outside the shadow Cabinet.".format(len(souter)),
                         souter, "No shadow ministers outside the shadow Cabinet.") +
                    card("Shadow assistant ministers", "{0} shadow assistant ministers.".format(len(sasst)), sasst,
                         "No shadow assistant ministers."))
    else:
        opp_html = '<p class="mn-empty">No shadow ministry collected yet (tools/pull_au_ministers.py).</p>'

    names = {phid: (n, party) for phid, (_pid, n, party, _h, _e) in members.items()}
    pids = {phid: got[0] for phid, got in members.items()}
    verbs = {"in": ("Appointed", "in"), "out": ("Left", "out"), "gone": ("No longer listed", "out"),
             "listed": ("First listed", "in")}
    rec = "".join(
        '<div class="mn-ch" data-q="{0}"><span class="mn-d">{1}</span><span class="mn-k {2}">{3}</span><span>{4}</span></div>'.format(
            mp.e(((names.get(phid, (am.plain_name(display),))[0] or "") + " " + ttl).lower()), mp.e(mp._day(when)),
            verbs[verb][1], verbs[verb][0],
            ('<a href="{0}">{1}</a>'.format(mp.e(links[pids[phid]]), mp.e(names[phid][0]))
             if phid in pids and pids[phid] in links else mp.e(names.get(phid, (am.plain_name(display),))[0])) + " " +
            (_au_tag(names[phid][1]) if phid in names and names[phid][1] else "") + " · " +
            mp.e(("Shadow ministry: " if kind == "shadow" else "") + ttl) +
            ("" if dated else ' <small>(the day our weekly read noticed; the Handbook gives no date)</small>'))
        for when, verb, kind, phid, display, ttl, dated in am.recent(conn, today, RECENT_DAYS)) or \
        '<p class="mn-empty">No appointment or departure in the last {0} days, as the Handbook records them.</p>'.format(
            RECENT_DAYS)
    rec = ('<p class="mn-s">The last {0} days, as the Parliamentary Handbook records them. {1}</p>'.format(
        RECENT_DAYS, mp.e(as_recorded)) + rec)
    sections = (("cabinet", "Cabinet", "", cab_html), ("outer", "Outer ministry", "", outer_html),
                ("assistant", "Assistant ministers", "", asst_html),
                ("recent", "Recent changes", "", '<div class="mn-c mn-wide">' + rec + '</div>'),
                ("opposition", "Opposition", "", opp_html))
    seen = _rows(conn, "SELECT MAX(last_seen) FROM au_gov_posts")
    foot = ("The Ministry and the shadow ministry: " + am.CREDIT + ", as last read; posts, Cabinet membership and "
            "dates are the Handbook's, as it records them, and a change the Handbook does not date is the day our "
            "weekly read noticed it. Members, parties and electorates: OpenAustralia's data, matched by the Handbook's "
            "ID. Photos: the member photos the edition holds (src/member_photos.py; each photo's own licence on "
            "the photo credits page) or initials.")
    return sections, seen[0][0] if seen else None, foot


def us_sections(conn, code, today):
    """The United States (29 October 2026): src/us_ministers.sections."""
    from src import us_ministers
    return us_ministers.sections(conn, code, today)


# -- Brazil ----------------------------------------------------------------------

def _br_tag(party):
    from src import br_parties
    colour, short, full = br_parties.info(party)
    if not short:
        return ""
    return '<span class="ptag" style="background:{0};color:#FFFFFF" title="{1}">{2}</span>'.format(
        mp.e(colour), mp.e(full), mp.e(short))


def br_profile_links(profiles_dir=None):
    """{member_key: '/br/members/<file>.html'} for every Brazil profile
    (profiles/br/<name>-camara-<id>.md / -senado-<id>.md)."""
    from src import country_pages
    if not country_pages.profiles_on("br"):
        return {}
    out = {}
    for path in glob.glob(os.path.join(profiles_dir or country_pages.PROFILES_DIR, "br", "*.md")):
        stem = os.path.basename(path)[:-3]
        hit = re.search(r"-((camara|senado)-\d+)$", stem)
        if hit:
            out[hit.group(1)] = "/br/members/{0}.html".format(stem)
    return out


def br_sections(conn, code, today):
    from src import br_ministers as bm, br_parties
    members = {k: (n, party, uf, chamber) for k, n, party, uf, chamber in _rows(
        conn, "SELECT member_key, name, party, uf, chamber FROM br_members")}
    links = br_profile_links()
    posts = bm.current(conn) if _rows(conn, "SELECT 1 FROM br_gov_posts LIMIT 1") else []
    updated = next((p["updated"] for p in posts if p["updated"]), None)

    def person(p):
        m = members.get(p["member_key"]) if p["member_key"] else None
        party = m[1] if m else None
        sub = mp.e(p["title"])
        if m:
            sub += " · {0} {1}{2}".format("Senator" if m[3] == "senado" else "Federal deputy",
                                          "for " + mp.e(m[2]) if m[2] else "", " (" + mp.e(m[0]) + ")" if m[0] else "")
        who = '<a href="{0}">{1}</a>'.format(mp.e(links[p["member_key"]]), mp.e(p["name"])) \
            if p["member_key"] in links else mp.e(p["name"])
        colour = br_parties.info(party)[0] if party else br_parties.GREY
        return '<div class="mn-p" data-q="{0}">{1}<span><b>{2}</b> {3}<br><small>{4}</small></span></div>'.format(
            mp.e(" ".join([p["name"], p["title"], m[0] if m else ""]).lower()),
            mp._face(mp._dev_photo(code, p["member_key"]) if p["member_key"] else None, p["name"], colour), who,
            _br_tag(party) if party else "", sub)

    def card(heading, note, people, empty):
        if not people:
            return '<p class="mn-empty">{0}</p>'.format(mp.e(empty))
        return ('<article class="mn-c mn-wide"><h3>{0} <a class="mn-ext" href="{1}" target="_blank" rel="noopener">'
                'gov.br/planalto ↗</a></h3><p class="mn-s">{2}</p><div class="mn-team">{3}</div></article>').format(
            mp.e(heading), mp.e(bm.URL), note, "".join(person(p) for p in people))

    as_listed = ("As listed by the Planalto{0}; the page gives no dates of appointment.".format(
        ", its page last updated " + mp._day(updated) if updated else ""))
    joined = sum(1 for p in posts if p["member_key"])
    pres = [p for p in posts if p["group"] == bm.PRESIDENCY]
    mins = [p for p in posts if p["group"] != bm.PRESIDENCY]
    pres_html = card("Ministers of the Presidency", mp.e("{0} ministers of the Presidency of the Republic: the Casa Civil, "
                     "the Secretariats and the Institutional Security Cabinet. {1}".format(len(pres), as_listed)), pres,
                     "No ministers collected yet (tools/pull_br_ministers.py).")
    min_html = card("Ministries", mp.e("{0} Ministers of State in the Planalto's order: the Advocacia-Geral and the "
                    "Controladoria-Geral da União, whose heads have a minister's status, then the ministries. {1} {2} of "
                    "the {3} ministers hold a seat in Congress as far as the members we keep show (matched by name; "
                    "the party and state are the Câmara's or the Senate's).".format(
                        len(mins), as_listed, joined, len(posts))), mins, "No ministers collected yet.")
    verbs = {"listed": ("First listed", "in"), "gone": ("No longer listed", "out")}
    rec = "".join(
        '<div class="mn-ch" data-q="{0}"><span class="mn-d">{1}</span><span class="mn-k {2}">{3}</span><span>{4}</span></div>'.format(
            mp.e((name + " " + title).lower()), mp.e(mp._day(when)), verbs[kind][1], verbs[kind][0],
            ('<a href="{0}">{1}</a>'.format(mp.e(links[key]), mp.e(name)) if key in links else mp.e(name)) + " " +
            (_br_tag(members[key][1]) if key in members and members[key][1] else "") + " · " + mp.e(title) +
            ' <small>(the day our weekly read noticed; the Planalto gives no date)</small>')
        for when, kind, title, name, key in bm.recent(conn, today, RECENT_DAYS)) or \
        '<p class="mn-empty">No minister first listed or no longer listed in the last {0} days.</p>'.format(RECENT_DAYS)
    rec = ('<p class="mn-s">The last {0} days, as our weekly read of the Planalto\'s list noticed them. The first read '
           'is the baseline, not a change. Brazil has no shadow cabinet.</p>'.format(RECENT_DAYS) + rec)
    sections = (("presidency", "Presidency", "", pres_html), ("ministries", "Ministries", "", min_html),
                ("recent", "Recent changes", "", '<div class="mn-c mn-wide">' + rec + '</div>'))
    seen = _rows(conn, "SELECT MAX(last_seen) FROM br_gov_posts")
    foot = ("The Ministers of State: " + bm.CREDIT + ", as last read; posts as printed, holders by their full civil "
            "names, in the Planalto's order. The page gives no dates of appointment, so a change is the day our weekly "
            "read noticed it. Members of Congress: the Câmara's and the Senate's lists we keep, matched by name only "
            "where one member fits. Photos: the member photos the edition holds (src/member_photos.py; each photo's own "
            "licence on the photo credits page) or initials.")
    return sections, seen[0][0] if seen else None, foot


BUILDERS = {"ca": ca_sections, "au": au_sections}
BUILDERS["ie"] = ie_sections         # 29 October 2026
BUILDERS["us"] = us_sections         # 29 October 2026 (src/us_ministers.py)
BUILDERS["br"] = br_sections         # 29 October 2026


def latam_sections(conn, code, today):
    from src import latam_ministers                  # Peru and Uruguay, a tab per member
    return latam_ministers.sections(conn, code, today, RECENT_DAYS)


BUILDERS["latam"] = latam_sections   # 29 October 2026 (src/latam_ministers.py)


def _intl_sections(conn, code, today):
    from src import intl_ministers_page
    return intl_ministers_page.sections(conn, code, today)


# The EU and the European editions (29 October 2026): one shared table,
# gov_posts_intl (src/intl_ministers.py), drawn by src/intl_ministers_page.py.
BUILDERS.update(dict.fromkeys(("eu", "it", "es", "pt", "nl", "be", "at", "ch", "pl", "hr", "hu", "de"), _intl_sections))


def write(site_dir, code, name, conn, labels, today):
    from src import brand, home_page
    path = os.path.join(site_dir, code, "ministers.html")
    if os.path.exists(path):
        os.remove(path)
    build = BUILDERS.get(code)
    if conn is None or build is None:
        return []
    today = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    sections, seen, foot = build(conn, code, today)
    if not seen:
        return []
    eyebrow = "Government of " + mp.e("the " + name if code == "us" else name) + " · as of " + mp.e(mp._day(seen))
    page = mp.page_html(sections, eyebrow, mp.e(foot), "Find a minister, portfolio or member")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "{0}/ministers.html".format(code)))
    return [path]
