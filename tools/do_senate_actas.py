"""Dominican Senate votes worked out from the plenary actas (19 November
2026; Chris: "try all routes", then "proven ones score, flagged").

    python3 tools/do_senate_actas.py                       # unread actas, 2022 on
    python3 tools/do_senate_actas.py --budget-seconds 600
    python3 tools/do_senate_actas.py --reresolve           # offline, re-derive from the stored parse

SOURCE. The Senate's DSpace archive, memoriahistorica.senadord.gob.do
(robots.txt disallows /search and admin paths only; /server/api is open).
Community "Actas Sesiones del Senado" holds one collection per legislatura;
each item is one acta, its ORIGINAL bundle the PDF. Actas go up two to eight
months after the sitting, so this is a slow source: each run reads the
actas it has not read yet, oldest first, within its budget.
www.senadord.gob.do itself is never asked (it blocks AI crawlers).

WHAT IS STORED. Every electronic vote's header into do_divisions under
'sen/<sitting date>/<acta>/<nnn>' (acta numbers restart each
legislative period, so the date is part of the key; yes = "votos a favor", present = "senadores presentes
para esta votación"; no/abstain stay NULL, the acta does not give them).
Per-senator rows into do_votes ONLY for votes whose voters are PROVEN
(src/do_senate_actas.py: present equals everyone who was in the chamber
that day) and whose positions are known: unanimous of those present, or
the dissenters named by config/do-senate-named-dissent.yaml. Each such row
carries the label "Sí (deducido del acta)" / "No (deducido del acta y
prensa)", which is the flag the profiles print. A `named_only` row in that
file stores just the senators the source names ("No (según la prensa)"),
on any vote, proven or not, and deduces nothing about the others. 'Probable' votes keep their
header only and are never scored (Chris, 19 November 2026).

Senators are keyed 'sen/<folded name>' in do_members (role 'Senador');
the actas give no party, so party stays NULL until a roster fills it.

Exit codes: 0 clean; 3 stored what it could and recorded gaps.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, do_store, do_senate_actas as sa  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "do-senate-actas"
HOST = "memoriahistorica.senadord.gob.do"
API = "https://memoriahistorica.senadord.gob.do/server/api/"
COMMUNITY = "3107e7f1-581e-4c21-b667-62458fa3d03a"   # Actas Sesiones del Senado
FIRST_YEAR = 2022            # the electronic voting system dates from April 2022
HOST_THROTTLE_S = 2.0
DISSENT = os.path.join(ROOT, "config", "do-senate-named-dissent.yaml")
SENATE_SEATS = 32
LABEL_YES = "Sí (deducido del acta)"
LABEL_NO = "No (deducido del acta y prensa)"
LABEL_NOT_YES = "No o abstención (deducido del acta y prensa)"
LABEL_PRESS_NO = "No (según la prensa)"
LABEL_PRESS_NOT_YES = "No o abstención (según la prensa)"
LABEL_PRESS_YES = "Sí (según la prensa)"


def make_client():
    client = guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    client.set_host_throttle(HOST, HOST_THROTTLE_S)
    return client


def _gap(conn, today, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)", (today, FEED, detail))
    print("[gap] " + detail)


def collections(client):
    """The legislatura collections from FIRST_YEAR on: [(uuid, name)]."""
    data = client.get_json(API + "core/communities/{0}/collections?size=100".format(COMMUNITY), FEED, "collections")
    out = []
    for c in (data.get("_embedded") or {}).get("collections", []):
        year = re.match(r"\s*(\d{4})", c.get("name") or "")
        if year and int(year.group(1)) >= FIRST_YEAR:
            out.append((c["uuid"], c["name"]))
    return out


def items(client, coll):
    out, page = [], 0
    while True:
        data = client.get_json(API + "discover/search/objects?scope={0}&dsoType=ITEM&size=100&page={1}"
                               .format(coll, page), FEED, "items-{0}-{1}".format(coll[:8], page))
        res = (data.get("_embedded") or {}).get("searchResult") or {}
        for o in (res.get("_embedded") or {}).get("objects", []):
            it = ((o.get("_embedded") or {}).get("indexableObject")) or {}
            meta = it.get("metadata") or {}
            date = ((meta.get("dc.date") or [{}])[0]).get("value")
            out.append({"uuid": it.get("uuid"), "name": it.get("name"), "date": date})
        pg = res.get("page") or {}
        page += 1
        if page >= (pg.get("totalPages") or 0):
            return out


def pdf_url(client, item_uuid):
    bundles = client.get_json(API + "core/items/{0}/bundles".format(item_uuid), FEED, "bundles-" + item_uuid[:8])
    for b in (bundles.get("_embedded") or {}).get("bundles", []):
        if b.get("name") == "ORIGINAL":
            bs = client.get_json(b["_links"]["bitstreams"]["href"], FEED, "bitstreams-" + item_uuid[:8])
            for s in (bs.get("_embedded") or {}).get("bitstreams", []):
                if (s.get("name") or "").lower().endswith(".pdf"):
                    return s["_links"]["content"]["href"]
    return None


def pdftotext(raw):
    """`pdftotext -q -layout` (poppler; the Mini's Homebrew copy when launchd's
    PATH lacks it). -layout keeps the roll-call columns the parser reads."""
    import shutil
    import subprocess
    exe = shutil.which("pdftotext") or next(
        (p for p in ("/opt/homebrew/bin/pdftotext", "/usr/local/bin/pdftotext") if os.path.exists(p)), None)
    if not exe:
        raise RuntimeError("pdftotext (poppler) not installed")
    out = subprocess.run([exe, "-q", "-layout", "-enc", "UTF-8", "-", "-"], input=raw, capture_output=True,
                         timeout=180, check=True)
    return out.stdout.decode("utf-8", "replace")


def load_dissent(path=DISSENT):
    """{(acta, vote number): {"names": [...], "position": "NO"|"NOT_YES", "source": url}}."""
    if not os.path.exists(path):
        return {}
    import yaml
    with open(path, encoding="utf-8") as fh:
        rows = yaml.safe_load(fh) or []
    return {(str(int(r["acta"])), "%03d" % int(r["vote"])): r for r in rows}


def division_key(date, num, n):
    """'sen/2026-07-22/127/002'. Acta numbers restart with each legislative
    period (acta 0110 is 4 May 2022 and 6 May 2026), so the sitting's date
    is part of the key. Two DSpace items carrying the same acta (a re-upload
    under another title) share one key, as they should."""
    return "sen/{0}/{1}/{2}".format(date or "undated", num, n)


OLD_KEY = re.compile(r"^sen/(\d+)/(\d{3})$")


def migrate_keys(conn, log=print):
    """Rename PR #781's 'sen/<acta>/<nnn>' keys to the dated form, in place
    (vote rows are moved, never deleted). The header's own date says which
    sitting it is; where two periods' actas shared a key, the header carries
    the last writer's date and the other sitting is rebuilt from its stored
    parse by reresolve(). Returns how many headers were renamed."""
    n = 0
    for key, date in conn.execute("SELECT division_key, date FROM do_divisions "
                                  "WHERE division_key LIKE 'sen/%'").fetchall():
        m = OLD_KEY.match(key)
        if not m:
            continue
        new = division_key(date, m.group(1), m.group(2))
        if conn.execute("SELECT 1 FROM do_divisions WHERE division_key=?", (new,)).fetchone():
            continue
        conn.execute("UPDATE do_divisions SET division_key=? WHERE division_key=?", (new, key))
        conn.execute("UPDATE do_votes SET division_key=? WHERE division_key=?", (new, key))
        n += 1
    if n:
        conn.commit()
        log("do-senate-actas: renamed {0} vote keys to the dated form".format(n))
    return n


def senator_key(name):
    return "sen/" + sa.member_key(name).replace(" ", "-")


def store_acta(conn, acta, item, today, dissent, tax=None, wl=None):
    """One parsed acta into do_sessions/do_divisions/do_votes. Returns
    (votes, proven, rows)."""
    from tools import do_rollcalls as dr
    tax = tax if tax is not None else dr.load_taxonomy()
    wl = wl if wl is not None else dr.empty_watchlist()
    num = str(int(acta["acta"])) if acta["acta"] else None
    if not num:
        _gap(conn, today, "acta number unreadable: " + (item.get("name") or item["uuid"]))
        return 0, 0, 0
    date = acta["date"] or item.get("date")
    proven = rows = 0
    resolved = sa.resolve(acta)
    for v in resolved:
        key = division_key(date, num, v["n"])
        ref = [v["iniciativa"] + "-SEN"] if v["iniciativa"] else []
        d = {"division_key": key, "session_id": None, "session_number": "Senado acta %04d" % int(num),
             "number": v["n"], "date": date,
             "title": "Senado, acta %04d del %s, votación %s" % (int(num), date, v["n"]),
             "motion": (v["motion"] + " " + v["result"]).strip(), "yes": v["yes"], "no": None, "abstain": None,
             "total_votes": v["yes"], "present": v["present"], "members": SENATE_SEATS}
        own, areas = dr.classify_division(tax, wl, d, [])
        dr.store_division(conn, d, ref, own, areas, today)
        named = dissent.get((num, v["n"]))
        if named and str(named.get("date") or date) != str(date):
            named = None        # the same acta number in another period
        if named and named.get("named_only"):
            proven += v["tier"] == "proven"
            rows += store_named_only(conn, acta, num, v, key, date, named, today)
            continue
        if v["tier"] != "proven":
            continue
        proven += 1
        positions = v["positions"]
        if not positions and named:
            positions = sa.apply_named_dissent(v, named["names"])
            if not positions:
                _gap(conn, today, "named dissent does not fit acta {0} vote {1}".format(num, v["n"]))
        if not positions:
            continue
        names = {sa.member_key(n): n for n in v["voters"]}
        for mk, pos in positions.items():
            name = names[mk]
            if pos == "SI":
                label = LABEL_YES
            else:
                pos, label = ("NO", LABEL_NO) if (named or {}).get("position") == "NO" else ("NOT_YES", LABEL_NOT_YES)
            conn.execute("INSERT OR REPLACE INTO do_votes (division_key, member_key, name, party, position, label) "
                         "VALUES (?,?,?,?,?,?)", (key, senator_key(name), name, None, pos, label))
            conn.execute("INSERT INTO do_members (member_key, legislador_id, name, role, party, province, "
                         "constituency, period, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
                         "ON CONFLICT(member_key) DO UPDATE SET last_seen=excluded.last_seen",
                         (senator_key(name), 0, name, "Senador", None, None, None,
                          "2024-2028" if (date or "") >= "2024-08-16" else "2020-2024", today, today))
            rows += 1
        conn.execute("UPDATE do_divisions SET positions_read=1, positions=? WHERE division_key=?",
                     (len(positions), key))
    conn.execute("INSERT OR REPLACE INTO do_senate_actas (item_uuid, acta, date, name, read_on, votes, proven, "
                 "complete, parsed) VALUES (?,?,?,?,?,?,?,?,?)",
                 (item["uuid"], num, date, item.get("name"), today, len(resolved), proven,
                  1 if sa.complete(acta) else 0, json.dumps(acta, ensure_ascii=False)))
    if not sa.complete(acta):
        _gap(conn, today, "acta {0}: a roll call did not parse to its printed count; no votes named".format(num))
    return len(resolved), proven, rows


def store_named_only(conn, acta, num, v, key, date, named, today):
    """A `named_only` row: the source names how these senators voted, and
    nothing is deduced about anyone else. position "NO", "NOT_YES" or "SI".
    Used where the acta cannot prove
    who was present for the vote (tier not 'proven'), so the yes voters stay
    unnamed. The names must be on that day's roll calls and must not
    outnumber the vote's not-yes count; otherwise nothing is stored and the
    row is a gap. Returns the rows written."""
    rolled = {sa.member_key(n) for n in acta["opening"] + acta["late"] + acta["final"]}
    keys = [sa.member_key(n) for n in named["names"]]
    # position "SI" (25 November 2026): the source names the few who voted
    # FOR a minority motion (an amendment adding the abortion causales, 7 of
    # 28); they must not outnumber the yes count.
    yes_row = named.get("position") == "SI"
    room = v["yes"] if yes_row else v["not_yes"]
    if len(set(keys)) > room or not set(keys) <= rolled:
        _gap(conn, today, "named dissent does not fit acta {0} vote {1}".format(num, v["n"]))
        return 0
    if yes_row:
        pos, label = "SI", LABEL_PRESS_YES
    else:
        pos, label = ("NO", LABEL_PRESS_NO) if named.get("position") == "NO" else ("NOT_YES", LABEL_PRESS_NOT_YES)
    for name in named["names"]:
        conn.execute("INSERT OR REPLACE INTO do_votes (division_key, member_key, name, party, position, label) "
                     "VALUES (?,?,?,?,?,?)", (key, senator_key(name), name, None, pos, label))
        conn.execute("INSERT INTO do_members (member_key, legislador_id, name, role, party, province, "
                     "constituency, period, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
                     "ON CONFLICT(member_key) DO UPDATE SET last_seen=excluded.last_seen",
                     (senator_key(name), 0, name, "Senador", None, None, None,
                      "2024-2028" if (date or "") >= "2024-08-16" else "2020-2024", today, today))
    # positions_read stays 0: only the named senators' positions are known
    conn.execute("UPDATE do_divisions SET positions=? WHERE division_key=?", (len(named["names"]), key))
    return len(named["names"])


def run(conn, client, today, budget_s, log=print):
    if migrate_keys(conn, log=log):
        reresolve(conn, today, log=log)
    start, gaps = time.monotonic(), False
    dissent = load_dissent()
    apply_config_rows(conn, today, dissent, log=log)
    # Read already: everything except an incomplete acta parsed by an older
    # parser (src/do_senate_actas.PARSER_VERSION), which is read again.
    seen = set()
    for uuid, complete, parsed in conn.execute("SELECT item_uuid, complete, parsed FROM do_senate_actas").fetchall():
        old = (json.loads(parsed or "{}").get("parser") or 1) < sa.PARSER_VERSION
        if complete or not old:
            seen.add(uuid)
    todo = []
    for coll, name in collections(client):
        for it in items(client, coll):
            if it["uuid"] and it["uuid"] not in seen:
                todo.append(it)
    todo.sort(key=lambda it: it.get("date") or "")
    log("do-senate-actas: {0} unread actas".format(len(todo)))
    totals = [0, 0, 0, 0]
    for it in todo:
        if time.monotonic() - start > budget_s:
            _gap(conn, today, "budget spent; {0} actas left for the next run".format(len(todo) - totals[0]))
            log("do-senate-actas: {0} actas, {1} votes, {2} proven, {3} senator positions".format(*totals))
            return 3
        try:
            url = pdf_url(client, it["uuid"])
            if not url:
                _gap(conn, today, "no PDF for " + (it.get("name") or it["uuid"]))
                gaps = True
                continue
            text = pdftotext(client.get_bytes(url, FEED, "acta-" + it["uuid"][:8], archive=False))
        except (FetchError, RuntimeError, OSError) as exc:
            _gap(conn, today, "acta {0}: {1}".format(it.get("name") or it["uuid"], exc))
            gaps = True
            continue
        votes, proven, rows = store_acta(conn, sa.parse(text), it, today, dissent)
        conn.commit()
        totals = [totals[0] + 1, totals[1] + votes, totals[2] + proven, totals[3] + rows]
    log("do-senate-actas: {0} actas, {1} votes, {2} proven, {3} senator positions".format(*totals))
    return 3 if gaps else 0


def apply_config_rows(conn, today, dissent, log=print):
    """Re-store each already-read acta that a named-dissent row points at, so
    a row added to config/do-senate-named-dissent.yaml takes effect on the
    next weekly, not only on a full --reresolve (25 November 2026: the
    press rows of #893 and #896 named actas the store had read before)."""
    n = 0
    for (num, _vote), row in dissent.items():
        for uuid, name, date, parsed in conn.execute(
                "SELECT item_uuid, name, date, parsed FROM do_senate_actas WHERE acta=? AND date=? "
                "AND parsed IS NOT NULL", (num, str(row.get("date") or ""))).fetchall():
            store_acta(conn, json.loads(parsed), {"uuid": uuid, "name": name, "date": date}, today, dissent)
            n += 1
    conn.commit()
    if n:
        log("do-senate-actas: applied named-dissent rows to {0} stored actas".format(n))
    return n


def reresolve(conn, today, log=print):
    """Offline: re-resolve every stored acta from its parsed JSON (after a
    resolver or named-dissent change). Rows for votes no longer proven are
    left alone: vote records are never deleted."""
    dissent, n = load_dissent(), 0
    for uuid, name, date, parsed in conn.execute(
            "SELECT item_uuid, name, date, parsed FROM do_senate_actas WHERE parsed IS NOT NULL").fetchall():
        store_acta(conn, json.loads(parsed), {"uuid": uuid, "name": name, "date": date}, today, dissent)
        n += 1
    conn.commit()
    log("do-senate-actas: re-resolved {0} stored actas".format(n))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--budget-seconds", type=float, default=600.0)
    ap.add_argument("--reresolve", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    do_store.ensure_schema(conn)
    if args.reresolve:
        migrate_keys(conn)
        reresolve(conn, today)
        return 0
    return run(conn, make_client(), today, args.budget_seconds)


if __name__ == "__main__":
    sys.exit(main())
