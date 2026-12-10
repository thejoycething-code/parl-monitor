"""The single-chamber Congress's members for a past period, from the Congress's
own bill register (10 December 2026), so the SICR vote records
(tools/pe_sicr_votes.py) can name their voters.

    python3 tools/pe_congress_roster.py --period 2021          # the 2021-2026 Congress
    python3 tools/pe_congress_roster.py --period 2021 --relink # and link stored votes

SOURCE. SPLey (`api.congreso.gob.pe/spley-portal-service/proyecto-ley/
lista-con-filtro`, the request tools/pe_rollcalls.py sends) lists every
proposal of a period with its authors, "Surname Surname, Given Names" as the
Congress spells them. A member of the period is a name that authors a
congressional proposal ('NNNN/YYYY-CR'); the executive's, the courts' and the
citizens' proposals are left out. A member who authored nothing in five years
is not on it, and their printed votes stay gaps. SPLey holds 2021 onward
only: 2016-2021 needs another official list.

STORE. pe_members, chamber 'congreso', member_key 'congreso/<period>/<slug>',
period '2021-2026'. Never deleted; a name seen again is stamped last_seen.

LINKING (--relink). A printed vote name is linked to a member only when it
matches exactly one member of the period, accent-folded, surnames and given
names as prefixes (the record cuts long names to its column); anything else
stays unlinked (member_key NULL, the name as printed) and is a gap, never a
guess. Only votes still unlinked are touched.
"""
from __future__ import annotations

import argparse
import datetime
import functools
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, pe_store  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

import pe_rollcalls as rc  # noqa: E402
from pe_rollcalls import fold  # noqa: E402

FEED = "pe-congress-roster"
PERIODS = {2021: ("2021-2026", "2021-07-26", "2026-07-26")}
THROTTLE_S = 2.0


def authors_of(rows):
    """Congress members named as authors in SPLey rows: {name: count}."""
    out = {}
    for rec in rows:
        if not re.search(r"-CR\s*$", rec.get("proyectoLey") or ""):
            continue
        for name in (rec.get("autores") or "").split(";"):
            name = re.sub(r"\s+", " ", name).strip()
            if "," in name:
                out[name] = out.get(name, 0) + 1
    return out


def member_key(period_label, name):
    return "congreso/{0}/{1}".format(period_label, re.sub(r"[^a-z0-9]+", "-", fold(name).lower()).strip("-"))


def store_roster(conn, period, names, today):
    label = PERIODS[period][0]
    for name in sorted(names):
        conn.execute(
            "INSERT INTO pe_members (member_key, chamber, name, period, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?) ON CONFLICT(member_key) DO UPDATE SET last_seen=excluded.last_seen",
            (member_key(label, name), "congreso", name, label, today, today))
    conn.commit()
    return len(names)


@functools.lru_cache(maxsize=None)
def _key(text):
    """Folded, upper, punctuation out, and the two letters Tesseract confuses on
    these records read as one: V and W ('SILWANA', 'WARGAS'), I and T ('MAMANT',
    'NOELTA'). Both sides are read the same way, so this never joins two names
    that differ otherwise, and a name that then fits two members fits none."""
    t = fold(text or "").upper().replace("W", "V").replace("T", "I")
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z ]", " ", t)).strip()


def resolve(members, name_raw):
    """resolve_once on the name as printed, then without a leading token the
    reader may have taken from the bancada column ('sP', 'AP-PIS', 'APPIS')."""
    hit = resolve_once(members, name_raw)
    toks = (name_raw or "").split()
    if hit is None and len(toks) > 2 and "," not in toks[0]:
        hit = resolve_once(members, " ".join(toks[1:]))
    return hit


def resolve_once(members, name_raw):
    """The one member a printed name names, or None. Surnames must be the
    member's (the record may cut the last one short); every printed given name
    must be one of the member's, in order, the last possibly cut short or an
    initial ('ERNESTO' for 'Carlos Ernesto', 'JUAN C' for 'Juan Carlos'). A name
    with no comma must be the member's whole name. Two or more candidates: None."""
    name = (name_raw or "").strip()
    if "," in name:
        s_raw, g_raw = name.split(",", 1)
    else:
        s_raw, g_raw = name, None
    s, g = _key(s_raw), _key(g_raw or "").split()
    if not s:
        return None
    hits = []
    for m in members:
        ms, mg = _key(m[1]), _key(m[2]).split()
        if g_raw is None:
            if _key(m[1] + " " + m[2]) == s:
                hits.append(m[0])
            continue
        if not (ms == s or (len(s) >= 6 and ms.startswith(s))):
            continue
        i, ok = 0, bool(g)
        for j, tok in enumerate(g):
            last = j == len(g) - 1
            while i < len(mg) and not (mg[i] == tok or (last and (len(tok) >= 3 or len(tok) == 1) and mg[i].startswith(tok))):
                i += 1
            if i == len(mg):
                ok = False
                break
            i += 1
        if ok:
            hits.append(m[0])
    return hits[0] if len(hits) == 1 else None


def roster_index(conn, period):
    """[(key, surname, given, bancada)] of the period's Congress members."""
    out = []
    for key, name, bancada in conn.execute(
            "SELECT member_key, name, bancada FROM pe_members WHERE chamber='congreso' AND period=?",
            (PERIODS[period][0],)):
        s, g = rc._surname_given(name or "")
        out.append((key, s, g, bancada))
    return out


def relink(conn, period):
    """Link the period's unlinked SICR votes; (linked, still unlinked names)."""
    _, start, end = PERIODS[period]
    members = roster_index(conn, period)
    linked, left = 0, set()
    rows = conn.execute(
        "SELECT v.division_key, v.name_raw FROM pe_votes v JOIN pe_divisions d USING (division_key) "
        "WHERE v.member_key IS NULL AND d.chamber='congreso' AND d.date >= ? AND d.date < ?",
        (start, end)).fetchall()
    for key, name in rows:
        mkey = resolve(members, name or "")
        if mkey:
            conn.execute("UPDATE pe_votes SET member_key=? WHERE division_key=? AND name_raw=? "
                         "AND member_key IS NULL", (mkey, key, name))
            linked += 1
        else:
            left.add(name)
    conn.commit()
    return linked, left


def pull(conn, client, period, today, log=print):
    """(authors stored, gaps)."""
    names, row_start, total = {}, 0, None
    while total is None or row_start < total:
        try:
            reply = client.post_json(rc.SPLEY, rc.bill_request(period, "C", row_start), FEED,
                                     "spley-{0}-C-{1}".format(period, row_start),
                                     headers={"Content-Type": "application/json"})
        except (FetchError, ValueError) as exc:
            db.record_gap(conn, FEED, "SPLey {0} row {1} unreadable: {2}".format(
                period, row_start, str(exc)[:110]), today)
            return 0, 1
        data = (reply or {}).get("data") or {}
        rows = data.get("proyectos") or []
        total = int(data.get("rowsTotal") or 0)
        if not rows:
            break
        for n, c in authors_of(rows).items():
            names[n] = names.get(n, 0) + c
        row_start += len(rows)
    if not names:
        db.record_gap(conn, FEED, "SPLey lists no congressional author for {0}".format(period), today)
        return 0, 1
    n = store_roster(conn, period, names, today)
    log("pe-congress-roster {0}: {1} proposal(s) read, {2} member(s) named as authors".format(
        period, total or row_start, n))
    return n, 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--period", type=int, choices=sorted(PERIODS), default=2021)
    ap.add_argument("--relink", action="store_true", help="link the period's stored, unlinked votes")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    pe_store.ensure_schema(conn)
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=THROTTLE_S), FEED)
    n, gaps = pull(conn, client, args.period, today)
    if args.relink:
        linked, left = relink(conn, args.period)
        print("pe-congress-roster {0}: {1} vote(s) linked; {2} printed name(s) still unlinked".format(
            args.period, linked, len(left)))
        if left:
            db.record_gap(conn, FEED, "{0} Congress: {1} printed name(s) match no member or more than one, "
                          "kept as printed: {2}".format(args.period, len(left),
                                                         "; ".join(sorted(left)[:40])), today)
            gaps += 1
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
