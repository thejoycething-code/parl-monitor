#!/usr/bin/env python3
"""Chile, the Senate's votes of 2009 to 2024 from the Internet Archive (Chris,
11 December 2026: close every gap; free routes, never a bot check).

    python3 tools/cl_senate_wayback.py                     # read what is not yet held
    python3 tools/cl_senate_wayback.py --max-pages 20 --db /tmp/cl.db

WHY. The Senate's own hosts answer us with a Cloudflare challenge (403), which
is never worked around, so the store held 62 Senate votes, all recent. The
Internet Archive holds the Senate's public page for some 2,600 votes
(index.php?mo=sesionessala&ac=detalleVotacion&votaid=N): the sitting, the
subject put and a tick against every senator under Si, No, Abstencion or
Pareo. Only web.archive.org is asked; no Senate host ever is. It is not every
vote: a vote nobody archived is not here, so a year's count is a floor.

KEYS. 'senado-v<votaid>', the Senate's own number for the vote. The live
service gives none, so a vote already held from it (the same day and sitting,
the same counts) is left alone, and tools/cl_rollcalls.py leaves alone a vote
held from here.

SENATORS. The page prints 'Aravena A., Carmen Gloria'. It is matched, never
guessed (resolve), among the senators whose mandate covers
the day of the vote, from the Library of Congress's open data (datos.bcn.cl);
a name that fits none is kept as printed under 'S-?', as the weekly does. A
former senator's row is dated to the vote, never to today, so nothing takes
them for a sitting one. The party is the BCN's spell covering the day, or none.

COUNTS are the ticks on the page. Areas: the subject's own words and the
bill's, joined by boletin. Writes cl_* tables and the shared gaps table only.
Exit 3 while pages are left to read or could not be read, 0 when done.
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import cl_rollcalls as clr  # noqa: E402
import cl_senate_parties as parties  # noqa: E402
from src import cl_store, db, drain, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import GuardedClient  # noqa: E402

FEED = "cl-senate-wayback"
CDX = "https://web.archive.org/cdx/search/cdx?"
RAW = "https://web.archive.org/web/{0}id_/{1}"
PREFIXES = ("tramitacion.senado.cl/appsenado/index.php?mo=sesionessala&ac=detalleVotacion",
            "senado.cl/appsenado/index.php?mo=sesionessala&ac=detalleVotacion")
THROTTLE_S = 4.0
MAX_CAPTURES = 3
MAX_PAGES = 4000
GAPS_EXIT = 3

MONTHS = {m: i + 1 for i, m in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre "
    "diciembre".split())}
COLUMNS = ("Si", "No", "Abstencion", "Pareo")        # the words the live service uses
_HEAD = re.compile(r"Sesi(?:ó|&oacute;)n:\s*</(?:strong|b)>(.*?)<br\s*/?>\s*"
                   r"<(?:strong|b)>\s*Tema:\s*</(?:strong|b)>(.*?)<table", re.S | re.I)
_WHEN = re.compile(r"(\d{1,2}) de (\w+) de (\d{4})", re.I)
_SITTING = re.compile(r"^\s*([\dA-Z]+)\s*/\s*(\d+)")
_ROW = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.S | re.I)
_CELL = re.compile(r"<td\b[^>]*>(.*?)</td>", re.S | re.I)

# Every senator with a mandate, with its dates (cl_rollcalls asks for one day's).
MANDATES = clr.BCN_SENATORS[:clr.BCN_SENATORS.index("  FILTER(")] + "} ORDER BY ?name"


def _text(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def decode(raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def parse_cdx(text, out=None):
    """{vote id: [(timestamp, url)] newest first} from a CDX listing."""
    out = {} if out is None else out
    for line in (text or "").splitlines():
        parts = line.split()
        hit = re.search(r"[?&]votaid=(\d{3,5})(?:&|$)", parts[1]) if len(parts) > 1 else None
        if hit and re.match(r"^\d{14}$", parts[0]):
            out[int(hit.group(1))] = sorted(set(out.get(int(hit.group(1)), []))
                                            | {(parts[0], parts[1])}, reverse=True)
    return out


def boletines(tema):
    """Every boletin the subject names, in order: '(Boletines Nos 14.015-25 y
    13.657-07, refundidos)' -> ['14015-25', '13657-07']. Only after the word:
    a law or a date never reads as one. 'S 1.892-12' is the Senate's own series
    (agreements, appointments), not a bill's number, and is left out."""
    m = re.search(r"Bolet[ií]n", tema or "", re.I)
    if not m:
        return []
    out = []
    for hit in re.finditer(r"(?<![\d.])(?<!\bS )(?<!\bS)(\d{1,2}\.?\d{3})\s*-\s*(\d{2})(?!\d)", tema[m.end():]):
        b = "{0}-{1}".format(hit.group(1).replace(".", ""), hit.group(2))
        if b not in out:
            out.append(b)
    return out


def parse_page(page):
    """{date, session, text, boletines, positions} of one page, or None when it
    carries no vote (an empty capture, a vote with no names)."""
    m = _HEAD.search(page or "")
    if not m:
        return None
    sitting, tema = _text(m.group(1)), _text(m.group(2))
    when = _WHEN.search(sitting)
    month = MONTHS.get(when.group(2).lower()) if when else None
    if not month:
        return None
    s = _SITTING.match(sitting)
    positions, seen = [], set()
    for row in _ROW.findall(page[m.end() - len("<table"):]):
        cells = _CELL.findall(row)
        if len(cells) != 5:
            continue
        ticks = [COLUMNS[i] for i, c in enumerate(cells[1:]) if "visto" in c.lower()]
        name = _text(cells[0])
        # Two ticks on one line is a page we cannot read; a line with none is
        # a senator who did not vote.
        if name and len(ticks) == 1 and name not in seen:
            seen.add(name)
            positions.append({"name": name, "position": ticks[0]})
    if not positions:
        return None
    return {"date": "{0}-{1:02d}-{2:02d}".format(when.group(3), month, int(when.group(1))),
            "session": "{0}/{1}".format(*s.groups()) if s else None,
            "text": tema or None, "boletines": boletines(tema), "positions": positions}


def parse_mandates(doc):
    """The BCN's SPARQL JSON -> [senator dict with start and end], one a mandate."""
    out = []
    for b in ((doc or {}).get("results") or {}).get("bindings") or []:
        def v(k):
            return clr.squash((b.get(k) or {}).get("value") or "")
        if not v("sen") or not v("start"):
            continue
        given, s1, s2 = v("given"), v("s1"), v("s2")
        sen = cl_store.senate_id(v("sen"))
        out.append({"member_key": "S-" + sen, "source_id": sen,
                    "name": " ".join(x for x in (given, s1, s2) if x) or v("name"),
                    "given": given, "surname1": s1, "surname2": s2,
                    "start": v("start")[:10], "end": v("end")[:10]})
    return out


def sitting_on(mandates, date):
    """One senator dict per person whose mandate covers the day."""
    return list({m["member_key"]: m for m in mandates
                 if m["start"] <= date and (not m["end"] or date <= m["end"])}.values())


def resolve(sitting, printed):
    """The senator a printed name names, or None. SenatorIndex wants the FIRST
    given name; 'Allende B., Isabel' is Maria Isabel, so when it finds none, the
    one sitting senator of that surname and second initial whose given names
    include the printed one."""
    m = clr.SenatorIndex(sitting).resolve(printed)
    if m:
        return m
    hit = re.match(r"^(.*?)(?:\s+(\S)\.)?\s*,\s*(\S+)", printed or "")
    if not hit:
        return None
    surname, initial, given = (clr._k(x or "") for x in hit.groups())
    fits = [s for s in sitting if clr._k(s["surname1"]) == surname
            and given in clr._k(s["given"]).split()
            and (not initial or not s["surname2"] or clr._k(s["surname2"])[:1] == initial)]
    return fits[0] if len(fits) == 1 else None


def counts(positions):
    n = {c: sum(p["position"] == c for p in positions) for c in COLUMNS}
    return n["Si"], n["No"], n["Abstencion"], n["Pareo"]


def held_live(conn, v, tally):
    """Is this vote already held from the Senate's live service?"""
    return conn.execute(
        "SELECT 1 FROM cl_divisions WHERE chamber='senado' AND division_key NOT LIKE 'senado-v%' "
        "AND date=? AND COALESCE(source_id, '')=? AND yes=? AND no=? AND abstain=? AND paired=?",
        (v["date"], v["session"] or "") + tally).fetchone() is not None


def add_member(conn, m, date):
    """A senator the store does not know, dated to the vote; a known one's row is
    never touched (it would date a sitting senator back)."""
    if not conn.execute("SELECT 1 FROM cl_members WHERE member_key=?",
                        (m["member_key"],)).fetchone():
        clr.store_member(conn, m, "senado", date, as_of=date)


def party_on(conn, spells, member, date):
    mine = spells.get(member.get("source_id") or "")
    if mine:
        return clr.party_on(mine, date)
    row = conn.execute(
        "SELECT party FROM cl_party_spells WHERE member_key=? AND start<=? AND "
        "(end IS NULL OR end>=?) ORDER BY start DESC LIMIT 1",
        (member["member_key"], date, date)).fetchone()
    return row[0] if row else None


def store_page(conn, vid, v, mandates, spells, tax, today):
    """Returns ('held' | 'ok', on our ground, unresolved names)."""
    tally = counts(v["positions"])
    if held_live(conn, v, tally):
        return "held", False, []
    sitting = sitting_on(mandates, v["date"])
    rows, lost = [], []
    for p in v["positions"]:
        m = resolve(sitting, p["name"])
        if m:
            party = party_on(conn, spells, m, v["date"])
        else:
            m, party = {"member_key": "S-?" + clr._k(p["name"]), "name": p["name"]}, None
            lost.append(p["name"])
        add_member(conn, m, v["date"])
        rows.append({"member_key": m["member_key"], "position": p["position"], "party": party})
    # A joined debate names several bills: the first the store has on our ground.
    ours = [b for b in v["boletines"] if clr.on_our_ground(clr.bill_areas(conn, b))]
    boletin = (ours or v["boletines"] or [None])[0]
    areas = clr.store_division(conn, tax, {
        "division_key": "senado-v{0}".format(vid), "chamber": "senado",
        "source_id": v["session"], "date": v["date"], "boletin": boletin, "text": v["text"],
        "yes": tally[0], "no": tally[1], "abstain": tally[2], "paired": tally[3],
        "positions": rows}, today)
    return "ok", clr.on_our_ground(areas), lost


def relink(conn, mandates, spells):
    """Votes kept under a printed name ('S-?longton h., andres'), given to the
    senator that name now matches among those sitting that day: until December
    2026 the weekly sometimes read a list without the 2026 intake. Where the
    vote already holds that senator the printed row is left as it is: a vote
    row is never deleted. Returns (moved, already held, names left)."""
    moved = held = 0
    left = set()
    rows = conn.execute(
        "SELECT v.division_key, v.member_key, d.date, m.name FROM cl_votes v "
        "JOIN cl_divisions d ON d.division_key=v.division_key "
        "JOIN cl_members m ON m.member_key=v.member_key "
        "WHERE d.chamber='senado' AND v.member_key LIKE 'S-?%'").fetchall()
    for key, old, date, name in rows:
        m = resolve(sitting_on(mandates, date), name)
        if not m:
            left.add(name)
            continue
        if conn.execute("SELECT 1 FROM cl_votes WHERE division_key=? AND member_key=?",
                        (key, m["member_key"])).fetchone():
            held += 1
            continue
        add_member(conn, m, date)
        conn.execute("UPDATE cl_votes SET member_key=?, party=? WHERE division_key=? "
                     "AND member_key=?",
                     (m["member_key"], party_on(conn, spells, m, date), key, old))
        moved += 1
    conn.commit()
    return moved, held, sorted(left)


def fetch(client, vid, captures):
    """The newest capture that carries a vote, parsed; None when none does."""
    last = None
    for ts, url in captures[:MAX_CAPTURES]:
        try:
            got = parse_page(decode(client.get_bytes(
                RAW.format(ts, url), FEED, "cl-senado-v{0}-{1}".format(vid, ts))))
        except FetchError as exc:
            last = exc
            continue
        if got:
            return got
    if last:
        raise last
    return None


def read_mandates(conn, client, today, log=print):
    """(mandates, party spells) from the BCN, or None: without them every name
    would be unmatched."""
    try:
        mandates = parse_mandates(json.loads(client.get_text(
            clr.BCN_SPARQL.format(urllib.parse.quote(MANDATES)), FEED, "bcn-mandates")))
        spells, _ = parties.parse(json.loads(client.get_text(
            parties.SPARQL.format(urllib.parse.quote(parties.QUERY)), FEED, "bcn-militancias")))
    except (FetchError, ValueError) as exc:
        clr._gap(conn, today, "BCN mandates: {0}".format(str(exc)[:120]))
        conn.commit()
        log("  [gap] the BCN's mandates: {0}".format(str(exc)[:120]))
        return None
    return mandates, spells


def run(conn, client, today, budget, max_pages=MAX_PAGES, log=print):
    listing = {}
    for prefix in PREFIXES:
        q = urllib.parse.urlencode({"url": prefix + "*", "filter": "statuscode:200",
                                    "fl": "timestamp,original"})
        try:
            parse_cdx(client.get_text(CDX + q, FEED, "cl-senado-cdx"), listing)
        except FetchError as exc:
            clr._gap(conn, today, "Wayback index of Senate votes: {0}".format(str(exc)[:120]))
            conn.commit()
            log("  [gap] the archive's index: {0}".format(str(exc)[:120]))
    if not listing:
        return None
    read = read_mandates(conn, client, today, log)
    if read is None:
        return None
    mandates, spells = read
    have = {int(k[len("senado-v"):]) for (k,) in conn.execute(
        "SELECT division_key FROM cl_divisions WHERE division_key LIKE 'senado-v%'")}
    todo = sorted(set(listing) - have, reverse=True)
    tax = filt.load_taxonomy(clr.taxonomy_path(), country=clr.TAXONOMY_COUNTRY)
    st = {"listed": len(listing), "todo": len(todo), "read": 0, "stored": 0, "held": 0,
          "empty": 0, "gaps": 0, "ours": 0, "lost": set()}
    for vid in todo[:max_pages]:
        if budget.exhausted():
            break
        try:
            v = fetch(client, vid, listing[vid])
        except FetchError as exc:
            clr._gap(conn, today, "Senate vote {0} (archive): {1}".format(vid, str(exc)[:100]))
            conn.commit()
            st["gaps"] += 1
            continue
        st["read"] += 1
        if v is None:
            st["empty"] += 1
            continue
        status, ours, lost = store_page(conn, vid, v, mandates, spells, tax, today)
        conn.commit()                   # never hold the write lock across a request
        st["stored"] += status == "ok"
        st["held"] += status == "held"
        st["ours"] += bool(ours)
        st["lost"] |= set(lost)
    st["left"] = st["todo"] - st["read"] - st["gaps"]
    return st


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--relink", action="store_true",
                    help="only give votes kept under a printed name to their senator")
    ap.add_argument("--max-pages", type=int, default=MAX_PAGES)
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    args = ap.parse_args(argv)
    client = HttpClient(raw_dir=args.raw_dir)
    client.set_host_throttle("web.archive.org", THROTTLE_S)
    client.set_host_throttle(parties.HOST, parties.CRAWL_DELAY_S)
    conn = cl_store.ensure_schema(db.init_db(db.connect(args.db)))
    if args.relink:
        read = read_mandates(conn, GuardedClient(client, FEED), datetime.date.today().isoformat())
        if read is not None:
            moved, held, left = relink(conn, *read)
            print("cl-senate-wayback: {0} vote(s) given a senator's one id".format(
                cl_store.one_senate_id(conn)))
            print("cl-senate-wayback: {0} vote(s) moved from a printed name to the senator; {1} "
                  "left, the vote holding that senator already; {2} name(s) matched to none{3}"
                  .format(moved, held, len(left), ": " + "; ".join(left) if left else ""))
        conn.close()
        return GAPS_EXIT if read is None else 0
    st = run(conn, GuardedClient(client, FEED), datetime.date.today().isoformat(),
             drain.Budget(args.budget_seconds), args.max_pages)
    conn.close()
    if st is None:
        return GAPS_EXIT
    if st["lost"]:
        print("  {0} printed name(s) matched to no senator, kept as printed: {1}".format(
            len(st["lost"]), "; ".join(sorted(st["lost"])[:20])))
    print("cl-senate-wayback: {listed} archived vote(s) listed, {todo} to read; {read} read, "
          "{stored} stored ({ours} on our ground), {held} already held, {empty} with no vote "
          "on the page; {gaps} gap(s); {left} left".format(**st))
    return GAPS_EXIT if st["left"] > 0 or st["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
