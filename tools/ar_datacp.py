#!/usr/bin/env python3
"""Diputados roll calls from Data CP's dataset of nominal votes (UBA), for the
votes no other route holds.

    python3 tools/ar_datacp.py [--db PATH] [--dir DIR] [--date YYYY-MM-DD] [--offline]

WHY (24 December 2026). Dr. Pablo Cerchia of Data CP (Carrera de Ciencia
Política, UBA) emailed us on 23 December the Chamber of Deputies' nominal
votes for 2021 to 2026 as one CSV, under CC BY 4.0, in answer to our request
of 28 November. Each row is one deputy's vote: legislador_id, apellido,
nombre, bloque, provincia, anio, numero_acta (the vote's id on
votaciones.hcdn.gob.ar), fecha, titulo, tipo_voto, resultado_acta, url_acta
(the Chamber's own vote page). Nothing is fetched here but the deputies list
the Wayback reader also reads (raw.githubusercontent.com); AR4 stands: no
hcdn.gob.ar host is ever asked.

THE FILES. data/ar/datacp/*.csv, in Data CP's own columns. Only the rows of
the votes the store lacked when the file arrived are committed (README.md),
not the whole 57 MB dataset. chamber-times.csv is not a vote file: it gives
the time and acta number the Chamber's own acta prints for a vote, where we
have it (Data CP gives none).

HELD. A vote is never stored twice. It is held when a stored Diputados
division's key ends in its id ('dip-vot-4119', 'dip-acta-4119',
'dip-acta-datacp-4119'), or when a division stored on the same date has the
same ayes, noes and abstentions: the Chamber lists most votes under two ids
(its twin, as tools/ar_wayback_votes.held_times explains), and a twin
carries the same totals. A vote the Wayback reader marked 'held' by its
time alone is not held here: on 27 October 2021 three distinct votes (ids
4140, 4141, 4146) were skipped that way. Stored votes are never deleted or
overwritten. The one exception is a vote stored from Data CP itself whose
note says some names went unmatched: it is read again under its own key, so
that names the matcher has learnt since (a roster name that lost its Ñ,
24 December 2026) get their positions; rows are upserted, never deleted.

STORED. As tools/ar_hcdn_supplied.py stores an emailed acta: key
'dip-acta-datacp-<id>', source_url the Chamber's own vote page (url_acta),
names matched with ar_argdatos.match_name and then
ar_hcdn_supplied.loose_match (one deputy or none, never a guess), totals
from every row of the vote (matched or not). ar_reads 'datacp/<id>' records
each vote read, its status and the source "Data CP (UBA), CC BY 4.0".

Exit 3 when a file cannot be read (named as a gap); 0 otherwise.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import ar_store, db  # noqa: E402

FEED = "ar-datacp"
SOURCE = "Data CP (UBA), CC BY 4.0"
DIR = os.path.join(ROOT, "data", "ar", "datacp")
GAPS_EXIT = 3
COUNTED = {"AFIRMATIVO": "ayes", "NEGATIVO": "noes", "ABSTENCION": "abstentions", "AUSENTE": "absent"}


def _S():
    import ar_hcdn_supplied
    return ar_hcdn_supplied


def _W():
    import ar_wayback_votes
    return ar_wayback_votes


def files_in(folder):
    if not os.path.isdir(folder):
        return []
    return sorted(os.path.join(folder, n) for n in os.listdir(folder)
                  if n.lower().endswith(".csv") and n != "chamber-times.csv")


def read_votes(path):
    """{id: {"date", "title", "result", "url", "rows": [{diputado, bloque, distrito, tipoVoto}],
    "counts": {ayes, noes, abstentions, absent}}} from one Data CP file. A row
    with no tipo_voto counts toward nothing and stores nothing."""
    out = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            vid = (r.get("numero_acta") or "").strip()
            if not vid.isdigit() or (r.get("camara") or "diputados").strip().lower() != "diputados":
                continue
            v = out.setdefault(vid, {"date": (r.get("fecha") or "").strip()[:10] or None,
                                     "title": " ".join((r.get("titulo") or "").split())[:400] or None,
                                     "result": (r.get("resultado_acta") or "").strip().upper() or None,
                                     "url": (r.get("url_acta") or "").strip()
                                     or "https://votaciones.hcdn.gob.ar/votacion/{0}".format(vid),
                                     "rows": [], "counts": {}, "blank": 0})
            vote = (r.get("tipo_voto") or "").strip().upper().replace("Ó", "O")
            if not vote:
                v["blank"] += 1
                continue
            word = COUNTED.get(vote)
            if word:
                v["counts"][word] = v["counts"].get(word, 0) + 1
            sur, given = (r.get("apellido") or "").strip(), (r.get("nombre") or "").strip()
            if not sur:
                continue
            v["rows"].append({"diputado": "{0}, {1}".format(sur, given) if given else sur,
                              "bloque": (r.get("bloque") or "").strip() or None,
                              "distrito": (r.get("provincia") or "").strip() or None,
                              "tipoVoto": vote})
    return out


def chamber_times(folder):
    """{id: (time, acta number)} from chamber-times.csv: what the Chamber's own
    acta prints for a vote Data CP gives without a time (27 October 2021's
    scanned actas, read by OCR)."""
    out = {}
    path = os.path.join(folder, "chamber-times.csv")
    if os.path.isfile(path):
        with open(path, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                vid, clock, num = (r.get("numero_acta") or "").strip(), (r.get("time") or "").strip(), \
                    (r.get("acta_number") or "").strip()
                if vid.isdigit() and re.match(r"^\d{2}:\d{2}$", clock):
                    out[vid] = (clock, int(num) if num.isdigit() else None)
    return out


def short_votes(conn):
    """{id} of the votes stored from Data CP (under 'dip-acta-datacp-<id>')
    whose note says some names were unmatched."""
    out = set()
    for key, payload in conn.execute("SELECT read_key, payload FROM ar_reads WHERE kind='datacp'"):
        try:
            p = json.loads(payload or "{}")
        except ValueError:
            continue
        vid = key.split("/", 1)[-1]
        if p.get("dropped") and conn.execute("SELECT 1 FROM ar_divisions WHERE division_key=?",
                                             ("dip-acta-datacp-" + vid,)).fetchone():
            out.add(vid)
    return out


def held_ids(conn):
    """{id} of every Diputados division stored under a key ending in its id."""
    out = set()
    for (key,) in conn.execute("SELECT division_key FROM ar_divisions WHERE chamber='diputados'"):
        tail = key.rsplit("-", 1)[-1]
        tail = tail[len("acta_online_"):] if tail.startswith("acta_online_") else tail
        if tail.isdigit():
            out.add(tail)
    return out


def held_totals(conn):
    """{date: {(ayes, noes, abstentions)}} of every Diputados division stored."""
    out = {}
    for date, a, n, ab in conn.execute("SELECT date, ayes, noes, abstentions FROM ar_divisions "
                                       "WHERE chamber='diputados' AND date IS NOT NULL"):
        out.setdefault(date, set()).add((a or 0, n or 0, ab or 0))
    return out


def totals(counts):
    return (counts.get("ayes", 0), counts.get("noes", 0), counts.get("abstentions", 0))


def note(conn, vid, today, payload):
    conn.execute("INSERT INTO ar_reads (read_key, kind, payload, read_on) VALUES (?,?,?,?) "
                 "ON CONFLICT(read_key) DO UPDATE SET payload=excluded.payload, read_on=excluded.read_on",
                 ("datacp/{0}".format(vid), "datacp", json.dumps(dict(payload, source=SOURCE)), today))


def run(conn, folder, today, log=print, deputies=None):
    S, W = _S(), _W()
    arr, A = W._ad()._rollcalls(), W._ad()._actas_tool()
    tax, wl = arr.load_terms(), arr.empty_watchlist()
    roster, terms, held = A.roster_index(conn), W._ad().terms_index(conn), W.held_times(conn)
    provinces = S.member_provinces(conn)
    ids, sums, clocks = held_ids(conn), held_totals(conn), chamber_times(folder)
    own_short = short_votes(conn)
    stats = {"files": 0, "votes_in": 0, "stored": 0, "held": 0, "refilled": 0, "positions": 0, "dropped": 0,
             "gaps": 0}
    unmatched = {}
    for path in files_in(folder):
        stats["files"] += 1
        try:
            votes = read_votes(path)
        except Exception as e:  # noqa: BLE001 - a damaged file is a gap, never a crash
            arr._gap(conn, today, "Data CP file {0}: {1}".format(os.path.basename(path), str(e)[:120]))  # noqa: SLF001
            stats["gaps"] += 1
            continue
        for vid in sorted(votes, key=int):
            v = votes[vid]
            stats["votes_in"] += 1
            if vid in own_short:
                # Stored from Data CP with names unmatched then: read it again
                # under its own key, so a name the matcher now knows gets its
                # position (rows upserted; nothing deleted).
                stats["refilled"] += 1
            elif vid in ids or (v["date"] and totals(v["counts"]) in sums.get(v["date"], set())):
                stats["held"] += 1
                continue
            clock, number = clocks.get(vid, (None, None))
            header = {"date": v["date"], "time": clock, "title": v["title"], "result": v["result"],
                      "majority": None, "counts": dict(v["counts"]),
                      "meeting": "acta/{0}".format(number) if number else None, "record": None}
            rows = S.with_roster_names(v["rows"], roster, v["date"], terms, provinces)
            status, n, lost = W.store_rows(conn, "dip-acta-datacp-{0}".format(vid), header, rows, roster,
                                           terms, held, today, tax, wl, deputies, again=True, url=v["url"])
            if status == "unreadable":
                arr._gap(conn, today, "Data CP vote {0}: no date or no deputies".format(vid))  # noqa: SLF001
                stats["gaps"] += 1
                continue
            if lost:
                _pos, names = W._ad().positions_for(rows, roster, v["date"], terms)
                for name in names:
                    unmatched[name] = unmatched.get(name, 0) + 1
            note(conn, vid, today, {"status": status, "votes": n, "dropped": lost, "date": v["date"],
                                    "file": os.path.basename(path)})
            ids.add(vid)
            sums.setdefault(v["date"], set()).add(totals(v["counts"]))
            if vid not in own_short:
                stats["stored"] += 1
            stats["positions"] += n
            stats["dropped"] += lost
            log("  stored Data CP vote {0}: {1}, {2} deputies ({3} unmatched): {4}".format(
                vid, v["date"], n, lost, (v["title"] or "")[:60]))
    for name, k in sorted(unmatched.items(), key=lambda x: -x[1])[:20]:
        log("  unmatched: {0} ({1} vote(s))".format(name, k))
    if stats["stored"] or stats["refilled"]:
        arr.reclassify(conn, tax)
    conn.commit()
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dir", default=DIR)
    ap.add_argument("--date")
    ap.add_argument("--offline", action="store_true", help="skip the deputies list (tests)")
    args = ap.parse_args(argv)
    today = args.date or datetime.date.today().isoformat()
    conn = ar_store.ensure_schema(db.init_db(db.connect(args.db)))
    stats = run(conn, args.dir, today, deputies=None if args.offline else _S().deputies_csv())
    conn.close()
    print("ar-datacp: {files} file(s), {votes_in} votes read ({stored} stored, {refilled} read again for "
          "unmatched names, {held} already held), "
          "{positions} deputy votes, {dropped} unmatched names; {gaps} gap(s)".format(**stats))
    return GAPS_EXIT if stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
