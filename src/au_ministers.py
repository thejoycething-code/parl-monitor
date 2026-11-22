"""Australia's Ministry and the Opposition's shadow ministry: parse, store and
read (29 October 2026, the Australia "Ministers and departments" page).

    tools/pull_au_ministers.py reads the sources; src/country_ministers_page.py
    draws the page. This module is the part between them, offline and tested
    on fixtures (tests/test_au_ministers.py).

THE SOURCE. One documented API, the Parliamentary Library's Parliamentary
Handbook (handbookapi.aph.gov.au/api/, OData; in src/robots_guard's
DOCUMENTED_APIS; its robots.txt is a 404, so no rules). Four requests a run:

  * `ministries`: every Ministry since 1901 (75 on 29 October 2026; the 75th,
    the second Albanese Ministry, from 13 May 2025, no end date).
  * `ministryrecords?$filter=MID eq <current>`: one row per person and post,
    with the person's PHID (the Handbook's own ID, which au_members.phid
    carries where it is unambiguous), Role ('Minister', 'Cabinet Minister',
    'Assistant Minister', 'Treasurer' ...), Prep ('for', 'for the') and
    Entity (the portfolio), and the post's own start and end dates. 101 rows
    for the 75th: 23 Cabinet, 45 minister's posts, 25 assistant minister's.
  * `shadowministries` (48; the 48th, the Taylor Shadow Ministry, from 13
    February 2026) and `shadowministryrecords?$filter=SMID eq <current>`
    (167 rows, 108 of them open).

Who sits in Cabinet is the 'Cabinet Minister' row (and 'Shadow Cabinet
Minister' for the Opposition), never inferred from a title.

THE HANDBOOK'S DATES, AS IT RECORDS THEM. Every post of the 75th Ministry
starts on or before 13 May 2025 and none has an end date: the Handbook may not
date a change made mid-term, so the page says "as the Handbook records it".
The shadow ministry's records do carry mid-term dates (16 March 2026). A post
the Handbook drops without an end date is dated by the weekly read
(first_seen / gone_seen), as the UK's gov_posts.

A refused or unreadable answer is a gap: the rows stored stand, nobody is
marked gone, and the next run asks again. www.aph.gov.au (403 to us),
pmc.gov.au (an Incapsula challenge) and data.gov.au (robots.txt Disallow: /)
are not used.
"""

from __future__ import annotations

import re

FEED = "au-ministers"
API = "https://handbookapi.aph.gov.au/api/"
MINISTRIES_URL = API + "ministries"
SHADOW_MINISTRIES_URL = API + "shadowministries"
RECORDS_URL = API + "ministryrecords?$filter=MID%20eq%20{0}"
SHADOW_RECORDS_URL = API + "shadowministryrecords?$filter=SMID%20eq%20{0}"
CREDIT = "the Parliamentary Library's Parliamentary Handbook (handbookapi.aph.gov.au)"
# kind -> (the list's URL, its key, the records' URL)
KINDS = (("ministry", MINISTRIES_URL, "MID", RECORDS_URL),
         ("shadow", SHADOW_MINISTRIES_URL, "SMID", SHADOW_RECORDS_URL))
# A complete read marks the missing gone only when it lists at least this
# share of the open posts it last listed: an answer cut short is not a
# reshuffle (as src/ca_ministers.MIN_SHARE).
MIN_SHARE = 0.5
CABINET_ROLES = {"ministry": ("Cabinet Minister",), "shadow": ("Shadow Cabinet Minister",)}
# Posts that sit in Cabinet whatever else the Handbook lists for the person:
# the Prime Minister and Deputy, the Leader of the Opposition and Deputy.
LEADS = ("Prime Minister", "Deputy Prime Minister", "Leader of the Opposition",
         "Deputy Leader of the Opposition")
ASSISTANT = re.compile(r"^(Shadow )?Assistant (Minister|Treasurer)\b")


class Unreadable(ValueError):
    """The Handbook answered with something that is not its list."""


def _value(payload, what):
    rows = payload.get("value") if isinstance(payload, dict) else None
    if not isinstance(rows, list) or not rows:
        raise Unreadable("no {0} in the answer".format(what))
    return rows


def _day(value):
    return (value or "").strip()[:10] or ""


# -- parsing ---------------------------------------------------------------------

def parse_ministries(payload, key="MID"):
    """[{mid, ordinal, name, started, ended}] in the Handbook's order."""
    out = []
    for r in _value(payload, "ministries"):
        if r.get(key) is None:
            continue
        out.append({"mid": int(r[key]), "ordinal": r.get(key + "Ordinal") or "", "name": (r.get("Name") or "").strip(),
                    "started": _day(r.get("DateStart")), "ended": _day(r.get("DateEnd"))})
    if not out:
        raise Unreadable("no ministry with an ID")
    return out


def current(ministries):
    """The ministry with no end date and the latest start (the highest ID on a tie), or None."""
    open_ = [m for m in ministries if not m["ended"]]
    return max(open_, key=lambda m: (m["started"], m["mid"])) if open_ else None


def title(role, prep, entity):
    """'Minister' 'for the' 'Arts' -> 'Minister for the Arts'."""
    return " ".join(" ".join(x for x in (role, prep, entity) if x).split())


def parse_records(payload):
    """[{phid, role, prep, entity, title, display_name, chamber, started, ended}]."""
    out = []
    for r in _value(payload, "ministry records"):
        phid, role = (r.get("PHID") or "").strip(), (r.get("Role") or "").strip()
        if not phid or not role:
            continue
        prep, entity = (r.get("Prep") or "").strip(), (r.get("Entity") or "").strip()
        out.append({"phid": phid, "role": role, "prep": prep, "entity": entity,
                    "title": title(role, prep, entity), "display_name": " ".join((r.get("DisplayName") or "").split()),
                    "chamber": (r.get("MPorSenator") or "").strip(),
                    "started": _day(r.get("RDateStart")), "ended": _day(r.get("RDateEnd"))})
    if not out:
        raise Unreadable("no record with a PHID and a role")
    return out


_STYLE = re.compile(r"\b(the\s+)?(Rt\s+)?(Hon\.?|Dr|Prof\.?|AO|AC|AM|OAM|CSC|MP|QC|KC|SC)\b\.?", re.I)


def plain_name(display):
    """'BOWEN, the Hon. Christopher (Chris) Eyles' -> 'Chris Bowen';
    'McGRATH, the Hon. James' -> 'James McGrath': the name the person goes
    by (the bracketed one, else the first forename) and the surname out of
    capitals. Used only where au_members has no one with the PHID."""
    surname, _, rest = (display or "").partition(",")
    rest = " ".join(_STYLE.sub(" ", rest).split())
    known = re.search(r"\(([^)]+)\)", rest)
    first = known.group(1) if known else (rest.split() or [""])[0]
    last = re.sub(r"[A-Z]{2,}", lambda m: m.group(0)[0] + m.group(0)[1:].lower(), surname.strip())
    return " ".join(x for x in (first.strip(), last) if x)


# -- storing ---------------------------------------------------------------------

def store_ministries(conn, kind, rows, stamp):
    for m in rows:
        conn.execute(
            "INSERT INTO au_ministries (kind, mid, ordinal, name, started, ended, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(kind, mid) DO UPDATE SET ordinal = excluded.ordinal, "
            "name = excluded.name, started = excluded.started, ended = excluded.ended, last_seen = excluded.last_seen",
            (kind, m["mid"], m["ordinal"], m["name"], m["started"], m["ended"] or None, stamp, stamp))
    conn.commit()
    return len(rows)


def store_records(conn, kind, mid, rows, stamp):
    """Upsert one complete read of a ministry's records and mark gone the
    posts it no longer lists. Returns (stored, gone); gone is None when the
    read was too short to trust for departures (rows are stored all the same)."""
    where = "kind = ? AND mid = ? AND gone_seen IS NULL"
    before = conn.execute("SELECT COUNT(*) FROM au_gov_posts WHERE " + where, (kind, mid)).fetchone()[0]
    for r in rows:
        conn.execute(
            "INSERT INTO au_gov_posts (kind, mid, phid, title, started, role, prep, entity, display_name, chamber, "
            "ended, first_seen, last_seen, gone_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,NULL) "
            "ON CONFLICT(kind, mid, phid, title, started) DO UPDATE SET role = excluded.role, prep = excluded.prep, "
            "entity = excluded.entity, display_name = excluded.display_name, chamber = excluded.chamber, "
            "ended = excluded.ended, last_seen = excluded.last_seen, gone_seen = NULL",
            (kind, mid, r["phid"], r["title"], r["started"], r["role"], r["prep"], r["entity"], r["display_name"],
             r["chamber"], r["ended"] or None, stamp, stamp))
    gone = None
    if not before or len(rows) >= before * MIN_SHARE:
        gone = conn.execute("UPDATE au_gov_posts SET gone_seen = ? WHERE " + where + " AND last_seen < ?",
                            (stamp[:10], kind, mid, stamp)).rowcount
    conn.commit()
    return len(rows), gone


# -- reading (the page) ------------------------------------------------------------

def _rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the tables
        return []


def current_ministry(conn, kind):
    """(mid, name, started) of the kind's current ministry as last read, or None."""
    got = _rows(conn, "SELECT mid, name, started FROM au_ministries WHERE kind = ? AND ended IS NULL "
                      "ORDER BY started DESC, mid DESC LIMIT 1", (kind,))
    return got[0] if got else None


def team(conn, kind, today):
    """The kind's current ministry as people: [{phid, name, titles, cabinet,
    assistant_only, since, chamber, roles}], each person's posts open on
    `today`, in the Handbook's own wording."""
    cur = current_ministry(conn, kind)
    if not cur:
        return None, []
    t = today.isoformat()
    people = {}
    for phid, ttl, role, display, chamber, started in _rows(
            conn, "SELECT phid, title, role, display_name, chamber, started FROM au_gov_posts WHERE kind = ? AND mid = ? "
                  "AND gone_seen IS NULL AND (ended IS NULL OR ended > ?) ORDER BY started, title", (kind, cur[0], t)):
        p = people.setdefault(phid, {"phid": phid, "display": display, "chamber": chamber, "roles": [],
                                     "titles": [], "since": None})
        p["roles"].append(role)
        if role not in CABINET_ROLES[kind]:
            p["titles"].append(ttl)
        if started and (not p["since"] or started < p["since"]):
            p["since"] = started
    for p in people.values():
        p["cabinet"] = any(r in CABINET_ROLES[kind] for r in p["roles"]) or any(x in LEADS for x in p["titles"])
        p["assistant_only"] = bool(p["titles"]) and all(ASSISTANT.match(x) for x in p["titles"])
        p["name"] = plain_name(p["display"])
    return cur, list(people.values())


def lead_rank(p):
    """The Prime Minister (or the Leader of the Opposition) first, the
    Deputy next, then the rest by surname."""
    titles = " ; ".join(p["titles"])
    if re.search(r"(^| ; )(Prime Minister|Leader of the Opposition)( ; |$)", titles):
        rank = 0
    elif re.search(r"(^| ; )(Deputy Prime Minister|Deputy Leader of the Opposition)( ; |$)", titles):
        rank = 1
    else:
        rank = 2
    return (rank, (p["display"] or "").split(",")[0].lower(), p["name"])


def recent(conn, today, days):
    """[(date, verb, kind, phid, display, title, dated)] newest first, the
    current ministries' posts only. verb 'in' (started), 'out' (ended), 'gone'
    (no longer listed), 'listed' (first listed after the first read, which
    is the baseline); dated False when the date is the read's, not the
    Handbook's."""
    import datetime
    cut = (today - datetime.timedelta(days=days)).isoformat()
    t = today.isoformat()
    out, seen = [], set()

    def add(when, verb, kind, phid, display, ttl, dated):
        day = str(when or "")[:10]
        key = (verb, kind, phid, ttl.lower())
        if day and cut <= day <= t and key not in seen:
            seen.add(key)
            out.append((day, verb, kind, phid, display, ttl, dated))

    for kind, _url, _key, _rec in KINDS:
        cur = current_ministry(conn, kind)
        if not cur:
            continue
        base = (_rows(conn, "SELECT MIN(substr(first_seen, 1, 10)) FROM au_gov_posts WHERE kind = ? AND mid = ?",
                      (kind, cur[0])) or [(None,)])[0][0] or ""
        for phid, display, ttl, role, started, ended, first, gone in _rows(
                conn, "SELECT phid, display_name, title, role, started, ended, first_seen, gone_seen FROM au_gov_posts "
                      "WHERE kind = ? AND mid = ?", (kind, cur[0])):
            if role in CABINET_ROLES[kind]:
                ttl = "Cabinet" if kind == "ministry" else "Shadow Cabinet"
            add(started, "in", kind, phid, display, ttl, True)
            add(ended, "out", kind, phid, display, ttl, True)
            if first and first[:10] > base and not (started and started[:10] >= cut):
                add(first, "listed", kind, phid, display, ttl, False)
            if gone and not ended:
                add(gone, "gone", kind, phid, display, ttl, False)
    return sorted(out, key=lambda r: (r[0], r[1] in ("in", "listed")), reverse=True)
