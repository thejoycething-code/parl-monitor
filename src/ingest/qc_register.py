"""The Assemblée nationale du Québec's own vote register (Registre des votes), read since Chris's decisions of
7 December 2026 to ignore robots.txt ("Ignore all robots.txt for this project"; "I said all so do all") and of
8 December 2026 ("Wire the UN and Quebec").

Each recorded vote has a plain page, /fr/travaux-parlementaires/registre-des-votes/<leg>-<sess>-<n>/index.html,
with the motion, "Résultat du vote nº <n>, <date>", the totals (hidden fields nbPour, nbContre, nbAbstentions)
and every member who voted in three panels (pnlPour, pnlContre, pnlAbstentions), each a <div id="<member id>"
class="depute"> holding the surname, the riding where two share it, and the party: the member ids are the
Assembly's own, the same as prov_members.member_key. The register starts with the 42nd legislature (a 39th's
vote answers 404).

It CHECKS the divisions the procès-verbal's annex could not be trusted for (prov_divisions.positions_ok = 0,
src/ingest/prov_qc.py): the register's record is stored beside the annex's (prov_register_votes, and a verdict
in prov_register_checks), and nothing read from the PV is deleted.

The register OUTRANKS the annex (Chris, 8 December 2026, "Use the register"): where the register names as many
members as its own totals (listed_ok), the division is trusted (positions_ok = 1). Where the annex agrees with
it member for member, the annex's positions stay; where it does not (votes 438 and 439 of 22 September 2020,
1229 of 29 September 2021), prov_votes takes the register's positions and the annex's own record is kept in
prov_annex_votes, so nothing is lost. apply() does it, after every check and after every re-read of the PV
(src/prov_store.store_division), so a re-read cannot put the annex back on top.
"""

from __future__ import annotations

import datetime
import html
import re

BASE = "https://www.assnat.qc.ca"
VOTE = BASE + "/fr/travaux-parlementaires/registre-des-votes/{0}-{1}-{2}/index.html"
PANELS = (("Yea", "Pour"), ("Nay", "Contre"), ("Abstain", "Abstentions"))
FIRST_LEGISLATURE = 42

_MONTHS = {"janvier": 1, "fevrier": 2, "février": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7,
           "aout": 8, "août": 8, "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12, "décembre": 12}


def vote_url(legislature, session, number):
    return VOTE.format(legislature, session, number)


def _text(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def parse(page):
    """A register page -> {"number", "date", "motion", "totals": {pos: n}, "members": {pos: [(id, surname,
    riding, party)]}}, or None when the page holds no vote."""
    head = re.search(r'id="titreVote"[^>]*>(.*?)</h2>', page or "", re.S)
    if not head:
        return None
    title = _text(head.group(1))
    m = re.search(r"vote\s+n\s*o?\s*(\d+),\s*(\d{1,2})(?:er)?\s+(\S+)\s+(\d{4})", title)
    number = int(m.group(1)) if m else None
    day = None
    if m and m.group(3).lower() in _MONTHS:
        day = datetime.date(int(m.group(4)), _MONTHS[m.group(3).lower()], int(m.group(2))).isoformat()
    motion = _text((re.search(r'id="titreMotion"[^>]*>(.*?)</h1>', page, re.S) or [None, ""])[1])
    totals, members = {}, {}
    for pos, fr in PANELS:
        n = re.search(r'id="nb%s" value="(\d+)"' % fr, page)
        totals[pos] = int(n.group(1)) if n else None
        start = page.find('pnl%s"' % fr)
        if start < 0:
            members[pos] = []
            continue
        ends = [page.find('pnl%s"' % other, start + 1) for _p, other in PANELS if other != fr]
        ends = [e for e in ends if e > start] + [page.find("</form>", start), len(page)]
        panel = page[start:min(e for e in ends if e > start)]
        rows = []
        for mid, inner in re.findall(r'<div id="(\d+)" class="depute">(.*?)</div>', panel, re.S):
            surname = _text((re.search(r'class="nom">(.*?)</span>', inner, re.S) or [None, ""])[1])
            riding = _text((re.search(r'class="circonscription">(.*?)</span>', inner, re.S) or [None, ""])[1])
            party = _text((re.search(r'class="parti">(.*?)</span>', inner, re.S) or [None, ""])[1])
            rows.append((mid, surname, riding.strip("()") or None, party.strip("()") or None))
        members[pos] = rows
    return {"number": number, "date": day, "motion": motion, "totals": totals, "members": members}


SCHEMA = (
    """CREATE TABLE IF NOT EXISTS prov_register_votes (
        division_key TEXT NOT NULL,
        position     TEXT NOT NULL,      -- 'Yea' / 'Nay' / 'Abstain'
        ordinal      INTEGER NOT NULL,   -- order in the register's panel
        member_key   TEXT NOT NULL,      -- the Assembly's own member id
        label        TEXT,               -- the surname as the register prints it
        riding       TEXT,               -- printed only where two members share a surname
        party        TEXT,               -- as printed
        PRIMARY KEY (division_key, position, ordinal)
    ) WITHOUT ROWID""",
    """CREATE TABLE IF NOT EXISTS prov_register_checks (
        division_key TEXT PRIMARY KEY,
        url          TEXT NOT NULL,
        yeas         INTEGER,            -- the register's totals
        nays         INTEGER,
        abstentions  INTEGER,
        listed_ok    INTEGER,            -- 1 when the register names as many members as its totals
        printed_ok   INTEGER,            -- 1 when its totals are the PV body's printed totals
        annex_ok     INTEGER,            -- 1 when its names and sides are the PV annex's, member for member
        note         TEXT,
        checked_at   TEXT
    )""",
    # The PV annex's own positions for a division whose prov_votes the register replaced (apply()).
    """CREATE TABLE IF NOT EXISTS prov_annex_votes (
        division_key TEXT NOT NULL,
        position     TEXT NOT NULL,
        ordinal      INTEGER NOT NULL,
        raw_label    TEXT NOT NULL,
        member_key   TEXT,
        how          TEXT,
        party_at_vote TEXT,
        PRIMARY KEY (division_key, position, ordinal)
    ) WITHOUT ROWID""",
)

REGISTER_HOW = "register (the Assembly's vote register outranks the PV annex)"


def ensure_schema(conn):
    for stmt in SCHEMA:
        conn.execute(stmt)


def compare(division, annex, record):
    """The verdict on one division: (listed_ok, printed_ok, annex_ok, note). `division` is the prov_divisions
    row (yeas, nays, abstentions as printed in the PV body), `annex` the stored prov_votes as
    {(position, member_key)}, `record` the parsed register page."""
    tot = record["totals"]
    listed_ok = all(tot[p] is not None and tot[p] == len(record["members"][p]) for p, _f in PANELS)
    printed = {"Yea": division["yeas"], "Nay": division["nays"], "Abstain": division["abstentions"]}
    printed_ok = all((printed[p] or 0) == (tot[p] or 0) for p, _f in PANELS)
    theirs = {(p, mid) for p, _f in PANELS for mid, _s, _r, _y in record["members"][p]}
    ours = {(p, k) for p, k in annex if k}
    annex_ok = theirs == ours
    notes = []
    if not listed_ok:
        notes.append("the register lists %s for totals %s" % (
            {p: len(record["members"][p]) for p, _f in PANELS}, tot))
    if not printed_ok:
        notes.append("the register's totals %s, the PV body's %s" % (tot, printed))
    if not annex_ok:
        notes.append("%d member-side(s) only in the register, %d only in the PV annex" % (
            len(theirs - ours), len(ours - theirs)))
    return int(listed_ok), int(printed_ok), int(annex_ok), "; ".join(notes) or "the register agrees"


def check(conn, division_key, get, today=None):
    """Reads the register's record of one stored Quebec division and stores it beside the annex's, with the
    verdict -> (verdict tuple, url), or None when the register has no page for it."""
    ensure_schema(conn)
    d = conn.execute("SELECT division_key, legislature, session, seq, yeas, nays, abstentions FROM prov_divisions "
                     "WHERE division_key = ?", (division_key,)).fetchone()
    if d is None or (d[1] or 0) < FIRST_LEGISLATURE or not str(d[3] or "").isdigit():
        return None
    division = {"yeas": d[4], "nays": d[5], "abstentions": d[6]}
    url = vote_url(d[1], d[2], int(d[3]))
    try:
        record = parse(get(url))
    except OSError:
        return None
    if record is None or record["number"] != int(d[3]):
        return None
    annex = {(p, k) for p, k in conn.execute("SELECT position, member_key FROM prov_votes WHERE division_key = ?",
                                              (division_key,))}
    verdict = compare(division, annex, record)
    for pos, _f in PANELS:
        for n, (mid, surname, riding, party) in enumerate(record["members"][pos], 1):
            conn.execute("INSERT INTO prov_register_votes (division_key, position, ordinal, member_key, label, riding, "
                         "party) VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(division_key, position, ordinal) DO UPDATE "
                         "SET member_key = excluded.member_key, label = excluded.label, riding = excluded.riding, "
                         "party = excluded.party", (division_key, pos, n, mid, surname, riding, party))
    tot = record["totals"]
    conn.execute("INSERT INTO prov_register_checks (division_key, url, yeas, nays, abstentions, listed_ok, printed_ok, "
                 "annex_ok, note, checked_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(division_key) DO UPDATE "
                 "SET url = excluded.url, yeas = excluded.yeas, nays = excluded.nays, abstentions = excluded.abstentions,"
                 " listed_ok = excluded.listed_ok, printed_ok = excluded.printed_ok, annex_ok = excluded.annex_ok, "
                 "note = excluded.note, checked_at = excluded.checked_at",
                 (division_key, url, tot["Yea"], tot["Nay"], tot["Abstain"]) + verdict[:3] + (verdict[3],
                 (today or datetime.date.today()).isoformat()))
    apply(conn, division_key)
    conn.commit()
    return verdict, url


def has_checks(conn):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'prov_register_checks'"
                        ).fetchone() is not None


def apply(conn, division_key):
    """The register's priority over the annex for one checked division -> 'confirmed' (the annex agrees and
    stands), 'replaced' (prov_votes now holds the register's positions, the annex's kept in prov_annex_votes),
    or None (no check, or the register is not complete enough to outrank anything). Does not commit."""
    if not has_checks(conn):
        return None
    ensure_schema(conn)
    c = conn.execute("SELECT listed_ok, printed_ok, yeas, nays, abstentions FROM prov_register_checks "
                     "WHERE division_key = ?", (division_key,)).fetchone()
    d = conn.execute("SELECT kind, tally_note FROM prov_divisions WHERE division_key = ?", (division_key,)).fetchone()
    if c is None or not c[0] or d is None or d[0] != "recorded":
        return None
    reg = conn.execute("SELECT position, ordinal, member_key, label, riding, party FROM prov_register_votes "
                       "WHERE division_key = ? ORDER BY position, ordinal", (division_key,)).fetchall()
    annex = conn.execute("SELECT position, ordinal, raw_label, member_key, how, party_at_vote FROM prov_votes "
                         "WHERE division_key = ?", (division_key,)).fetchall()
    if {(r[0], r[2]) for r in reg} == {(a[0], a[3]) for a in annex if a[3]}:
        outcome, note = "confirmed", "the Assembly's vote register agrees with the annex member for member"
    else:
        outcome, note = "replaced", "positions from the Assembly's vote register, which outranks the annex"
        conn.execute("DELETE FROM prov_annex_votes WHERE division_key = ?", (division_key,))
        conn.executemany("INSERT INTO prov_annex_votes (division_key, position, ordinal, raw_label, member_key, how, "
                         "party_at_vote) VALUES (?, ?, ?, ?, ?, ?, ?)", [(division_key,) + tuple(a) for a in annex])
        conn.execute("DELETE FROM prov_votes WHERE division_key = ?", (division_key,))
        conn.executemany("INSERT INTO prov_votes (division_key, position, ordinal, raw_label, member_key, how, "
                         "party_at_vote) VALUES (?, ?, ?, ?, ?, ?, ?)",
                         [(division_key, pos, n, "%s%s%s" % (label, " (%s)" % riding if riding else "",
                           " (%s)" % party if party else ""), mid, REGISTER_HOW, party or None)
                          for pos, n, mid, label, riding, party in reg])
    if not c[1]:
        note += " (its totals %s-%s-%s, not the PV body's printed ones)" % (c[2], c[3], c[4] or 0)
    old = d[1] or ""
    if old and not old.startswith("the Assembly's vote register") and not old.startswith("positions from"):
        note += "; the PV read: " + old
    elif old:
        note += old[old.index("; the PV read: "):] if "; the PV read: " in old else ""
    conn.execute("UPDATE prov_divisions SET positions_ok = 1, tally_note = ? WHERE division_key = ?",
                 (note, division_key))
    return outcome
