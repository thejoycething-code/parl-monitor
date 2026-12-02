#!/usr/bin/env python3
"""Diputados roll calls 2010 to May 2019 from nahuelhds/votaciones-ar-datasets.

    python3 tools/ar_votaciones_ds.py                  # every year not yet read
    python3 tools/ar_votaciones_ds.py --since-year 2016

WHY (28 November 2026). ArgentinaDatos (tools/ar_argdatos.py) holds no
Diputados actas for 2016 to 2019 (404) and few for 2010 to 2015, and every
hcdn.gob.ar host answers with a bot challenge (src/hcdn_hold.py).
github.com/nahuelhds/votaciones-ar-datasets (MIT licence, (c) 2019 Nahuel
Sotelo) is a copy, made in 2019, of the Chamber's own votaciones site: every
nominal vote from 1993 to 15 May 2019, each deputy's vote, bloc and province.
It is read from raw.githubusercontent.com (robots.txt 404), never from
hcdn.gob.ar, and is no longer updated, so each year is read once.

Read:
  data/diputados/csv/votaciones.csv              the votes (id, date, title, totals, the acta PDF)
  data/diputados/csv/votaciones_votos-<y>.csv    every deputy's vote (votingId = votaciones id)

votaciones.csv lists each vote twice (the same time and title, two ids); only
the id the deputies' votes carry is stored. Stored as tools/ar_hcdn_actas.py
stores an acta (ar_divisions/ar_votes, chamber 'diputados'), key
'dip-vot-<votaciones id>', source_url the Chamber's own acta PDF. A vote
ArgentinaDatos already holds (the same date and a time within three minutes,
or three hours out, a UTC reading) is left to ArgentinaDatos: never doubled.
Names are matched as ArgentinaDatos' are (tools/ar_argdatos.match_name): one
deputy or none; the rest are dropped and counted. ar_reads 'vds-year/<y>'
records each year read, with the dataset's licence and citation.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import io
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import ar_store, db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "ar-votaciones-ds"
SOURCE = "votaciones-ar-datasets"
CITE = "Nahuel Sotelo, votaciones-ar-datasets (MIT) https://github.com/nahuelhds/votaciones-ar-datasets"
BASE = "https://raw.githubusercontent.com/nahuelhds/votaciones-ar-datasets/master/data/diputados/csv/"
VOTACIONES = BASE + "votaciones.csv"
VOTOS = BASE + "votaciones_votos-{0}.csv"
LEGISLADORES = BASE + "legisladores.csv"
PLACEHOLDER = ("DESIGNAR", "INCORPORADO", "BORRAR", "PENDIENTE")
FIRST_YEAR = 2010
LAST_YEAR = 2019
THROTTLE_S = 5.0
GAPS_EXIT = 3
SAME_MINUTES = 3
MATCHER = 4                  # ar_argdatos.MATCHER: a better matcher reads every year again


def _argdatos():
    import ar_argdatos
    return ar_argdatos


def _minutes(date, clock):
    try:
        t = datetime.datetime.fromisoformat("{0} {1}".format(date, (clock or "")[:5]))
    except ValueError:
        return None
    return t


def parse_votaciones(text):
    """{votaciones id: row} of the dataset's vote list."""
    return {r["id"].strip(): r for r in csv.DictReader(io.StringIO(text or "")) if (r.get("id") or "").strip()}


def parse_votos(text):
    """{votingId: [vote rows]} of one year's file."""
    out = {}
    for r in csv.DictReader(io.StringIO(text or "")):
        vid = (r.get("votingId") or "").strip()
        if vid:
            out.setdefault(vid, []).append(r)
    return out


def held_times(conn):
    """{date: [datetime]} of every Diputados vote already stored by another route."""
    out = {}
    for date, clock in conn.execute("SELECT date, time FROM ar_divisions WHERE chamber='diputados' "
                                    "AND division_key NOT LIKE 'dip-vot-%' AND date IS NOT NULL"):
        t = _minutes(date, clock)
        if t:
            out.setdefault(date, []).append(t)
    return out


def already_held(held, stamp):
    """True when another route holds this vote: the same date, a time within
    SAME_MINUTES, as printed or three hours out (a UTC reading)."""
    try:
        t = datetime.datetime.fromisoformat(stamp[:16])
    except ValueError:
        return False
    for shift in (0, 3, -3):
        u = t + datetime.timedelta(hours=shift)
        for h in held.get(u.date().isoformat(), []):
            if abs((u - h).total_seconds()) <= SAME_MINUTES * 60:
                return True
    return False


def division_record(head, stamp):
    """(doc, header) for ar_hcdn_actas.store_division."""
    arr = _argdatos()._rollcalls()
    from ar_argdatos import EXPEDIENTE
    title = " ".join((head.get("title") or "").split())[:400] or None
    exps = []
    for num, origin, year in EXPEDIENTE.findall((title or "").upper()):
        key = arr.dip_key("{0}-{1}-{2}".format(num, origin, year))
        if key and key not in exps:
            exps.append(key)
    record = (head.get("record") or "").strip()
    header = {"date": stamp[:10], "time": stamp[11:16] or None,
              "number": int(record) if record.isdigit() else None, "title": title, "exp_keys": exps,
              "result": ((head.get("result") or "").upper() or None), "majority": None, "counts": {}}
    return {"url": (head.get("recordUrl") or "").strip() or None, "date": stamp[:10]}, header


def positions_for(rows, roster, dated=None, terms=None):
    AD = _argdatos()
    votos = [{"diputado": r.get("legislator"), "tipoVoto": r.get("vote"), "bloque": r.get("party"),
              "distrito": r.get("region")} for r in rows]
    return AD.positions_for(votos, roster, dated, terms)


def store_year(conn, year, votaciones, votos, roster, held, today, tax, wl):
    """Stores a year's votes not held elsewhere. Returns (stored, skipped, votes, dropped)."""
    A = _argdatos()._actas_tool()
    terms = _argdatos().terms_index(conn)
    stored = skipped = votes = dropped = 0
    for vid, rows in sorted(votos.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0):
        stamp = (rows[0].get("date") or "").strip()
        if not stamp.startswith(str(year)):
            continue
        if already_held(held, stamp):
            skipped += 1
            continue
        head = votaciones.get(vid, {})
        doc, header = division_record(head, stamp)
        if not doc["url"]:
            doc["url"] = "https://votaciones.hcdn.gob.ar/votacion/{0}".format(vid)
        pos, lost = positions_for(rows, roster, stamp[:10], terms)
        A.store_division(conn, doc, header, pos, today, tax, wl, key="dip-vot-{0}".format(vid))
        stored += 1
        votes += len(pos)
        dropped += len(lost)
    conn.execute("INSERT INTO ar_reads (read_key, kind, payload, read_on) VALUES (?,?,?,?) "
                 "ON CONFLICT(read_key) DO UPDATE SET payload=excluded.payload, read_on=excluded.read_on",
                 ("vds-year/{0}".format(year), "vds-year",
                  json.dumps({"source": SOURCE, "cite": CITE, "licence": "MIT", "matcher": MATCHER,
                              "stored": stored, "held_elsewhere": skipped, "votes": votes,
                              "dropped": dropped}), today))
    conn.commit()
    return stored, skipped, votes, dropped


def years_to_read(conn, since_year=FIRST_YEAR):
    out = []
    for y in range(max(since_year, 1993), LAST_YEAR + 1):
        row = conn.execute("SELECT payload FROM ar_reads WHERE read_key=?", ("vds-year/{0}".format(y),)).fetchone()
        try:
            matcher = json.loads(row[0] or "{}").get("matcher", 1) if row else 0
        except ValueError:
            matcher = 1
        if matcher < MATCHER:
            out.append(y)
    return out


def add_former(conn, text, roster, today, wanted=None):
    """Former deputies our roster lacks, from the dataset's own list
    (legisladores.csv: id_hcdn, the votaciones site's deputy number), stored as
    'dip/VOT<id>' so their votes are kept. Only a name no stored deputy can
    stand for and whose first surname word no stored deputy carries (so
    'AGUIRRE DE SORIA, Hilda' is never a second Hilda Aguirre); placeholders
    ('LEGISLADOR, A DESIGNAR', 'xx BORRAR') never; with `wanted` (name keys),
    only deputies who vote in the year being read. Returns the names added."""
    AD = _argdatos()
    A, arr = AD._actas_tool(), AD._rollcalls()
    firsts = {k.split(",", 1)[0].split()[0] for k in roster if "," in k and k.split(",", 1)[0].split()}
    added = []
    for r in csv.DictReader(io.StringIO(text or "")):
        name, ident = (r.get("legislador") or "").strip(), (r.get("id_hcdn") or "").strip()
        key = A._name_key(name)
        if wanted is not None and key not in wanted:
            continue
        if not ident.isdigit() or "," not in key or name.lower().startswith(("xx", ".")) \
                or any(p in key for p in PLACEHOLDER):
            continue
        surname, given = [p.strip() for p in key.split(",", 1)]
        if not surname or not given or surname.split()[0] in firsts:
            continue
        lost = A._name_key(re.sub(r"[ñÑüÜ]", "", name))        # stored names that lost an Ñ or Ü
        if AD._match_key(key, roster) or AD._match_key(lost, roster) or \
                (lost.split(",", 1)[0].split() or [""])[0] in firsts:
            continue
        member = "dip/VOT{0}".format(ident)
        arr.store_member(conn, member, "diputados", today, name=key, as_of="0000")
        roster.setdefault(key, []).append(member)
        added.append(name)
    conn.commit()
    return added


def make_client(raw_dir=None):
    return guard(HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"), max_retries=1), FEED)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir")
    ap.add_argument("--since-year", type=int, default=FIRST_YEAR)
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = ar_store.ensure_schema(db.init_db(db.connect(args.db)))
    years = years_to_read(conn, args.since_year)
    if not years:
        print("ar-votaciones-ds: every year {0}-{1} already read ({2})".format(args.since_year, LAST_YEAR, CITE))
        conn.close()
        return 0
    AD = _argdatos()
    arr, A = AD._rollcalls(), AD._actas_tool()
    tax, wl = arr.load_terms(), arr.empty_watchlist()
    client = make_client(args.raw_dir)
    try:
        votaciones = parse_votaciones(client.get_text(VOTACIONES, FEED, "vds-votaciones"))
    except FetchError as exc:
        arr._gap(conn, today, "votaciones-ar-datasets list: {0}".format(str(exc)[:160]))  # noqa: SLF001
        print("  [gap] votaciones-ar-datasets list: {0}".format(str(exc)[:120]))
        conn.close()
        return GAPS_EXIT
    roster = A.roster_index(conn)
    try:
        deputies = client.get_text(LEGISLADORES, FEED, "vds-legisladores")
    except FetchError as exc:
        deputies = ""
        print("  [gap] votaciones-ar-datasets deputies: {0}".format(str(exc)[:120]))
    held = held_times(conn)
    gaps = 0
    for year in years:
        time.sleep(THROTTLE_S)
        try:
            votos = parse_votos(client.get_text(VOTOS.format(year), FEED, "vds-votos-{0}".format(year)))
        except FetchError as exc:
            arr._gap(conn, today, "votaciones-ar-datasets {0}: {1}".format(year, str(exc)[:160]))  # noqa: SLF001
            print("  [gap] votaciones-ar-datasets {0}: {1}".format(year, str(exc)[:120]))
            gaps += 1
            continue
        added = add_former(conn, deputies, roster, today,
                           {A._name_key(r.get("legislator")) for rows in votos.values() for r in rows})
        if added:
            print("ar-votaciones-ds: {0}: {1} former deputies added from the dataset's list: {2}".format(
                year, len(added), ", ".join(added[:12])))
        stored, skipped, votes, dropped = store_year(conn, year, votaciones, votos, roster, held, today, tax, wl)
        print("ar-votaciones-ds: {0}: {1} vote(s) stored, {2} already held, {3} deputy vote(s), "
              "{4} unmatched name(s) dropped".format(year, stored, skipped, votes, dropped))
        if votes and dropped > votes * 0.05:
            arr._gap(conn, today, "votaciones-ar-datasets {0}: {1} of {2} names unmatched".format(  # noqa: SLF001
                year, dropped, votes + dropped))
            gaps += 1
    arr.reclassify(conn, tax)
    conn.close()
    return GAPS_EXIT if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
