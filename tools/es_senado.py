#!/usr/bin/env python3
"""Spain, Senado: plenary votes with every senator's vote, from the Wayback
Machine's copies of the Senado's own vote files (11 December 2026; Chris,
10 December: "Bring Spain and its regions up to date ... keep looking for
alternative methods").

www.senado.es answers its vote files (/legisN/votaciones/ses_*.xml) with an
Akamai 403 to us, from the UK, from UK Tor and from GitHub's runners
(docs/spain-scope.md). Its open-data servlet answers, but lists votes without
names. The Internet Archive holds captures of some of the vote files (77
captures of 71 files of the XV, May 2024 to April 2026, counted 10 December
2026). Only web.archive.org is asked here; no Senado host ever is.

Two kinds of file, both the Senado's own XML (ISO-8859-1):

  * ses_<S>.xml: a plenary sitting, each <votacion> with its totals and, in
    most, a <Resultado> with one <VotoSenador> per senator;
  * ses_<S>_<n>.xml: a single vote, the same shape.

Each vote is stored as an es_divisions row with chamber 'senado' (key
'senado-<leg>-<sitting>-<vote>'), its positions in es_votes under the name as
printed ('OLEAGA ZALVIDEA, JOSÉ MARÍA') with the group's initials at the
vote, and the senator in es_senators. A vote with totals but no names keeps
positions NULL. Each file is read once, from its newest capture that serves
(an older one when that fails), and noted in es_hist_reads as
kind 'senado-wayback'.

    python3 tools/es_senado.py [--legislatures 15,14] [--max-files N] [--budget-seconds S]

Exit 3 when files remain or a gap was met (the Mini's backfill runs it
again), 0 when every listed file is read. The Mac Mini only: the cloud
proxy refuses archive.org.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, drain, es_store  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "es-senado"
KIND = "senado-wayback"
CDX = "https://web.archive.org/cdx/search/cdx"
RAW = "https://web.archive.org/web/{ts}id_/{url}"
THROTTLE_S = 5.0
MAX_FILES = 200
MAX_CAPTURES = 3
LEGISLATURES = (15, 14, 13, 12, 11, 10)
FILE_NAME = re.compile(r"/legis(\d+)/votaciones/(ses_\d+(?:_\d+)?\.xml)$", re.I)
MONTHS = {"ENE": 1, "FEB": 2, "MAR": 3, "ABR": 4, "MAY": 5, "JUN": 6, "JUL": 7, "AGO": 8,
          "SEP": 9, "SET": 9, "OCT": 10, "NOV": 11, "DIC": 12}


def parse_cdx(text):
    """[(timestamp, original url)] of a CDX listing (timestamp then original)."""
    out = []
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and re.match(r"^\d{14}$", parts[0]):
            out.append((parts[0], parts[1]))
    return out


def candidates(rows):
    """{'<leg>/<file>': {leg, name, captures: [(ts, url)] newest first}}."""
    out = {}
    for ts, url in rows:
        m = FILE_NAME.search(urllib.parse.urlsplit(url).path)
        if not m:
            continue
        key = "{0}/{1}".format(int(m.group(1)), m.group(2).lower())
        item = out.setdefault(key, {"leg": int(m.group(1)), "name": m.group(2).lower(), "captures": []})
        item["captures"].append((ts, url))
    for item in out.values():
        item["captures"] = sorted(set(item["captures"]), reverse=True)
    return out


def _t(el, tag):
    got = el.find(tag)
    return " ".join((got.text or "").split()) if got is not None and got.text else None


def _n(el, tag):
    v = _t(el, tag)
    try:
        return int(v) if v is not None else None
    except ValueError:
        return None


def iso_vote_day(text):
    """'22-ABR-2026' or '21/04/2026' -> '2026-04-22'; else None."""
    text = (text or "").strip().upper()
    m = re.match(r"(\d{1,2})-([A-Z]{3})-(\d{4})", text)
    if m and m.group(2) in MONTHS:
        return "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if m:
        return "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    return None


def position(voto):
    v = (voto or "").strip().upper()
    if v in ("SI", "SÍ"):
        return "Sí"
    if v == "NO":
        return "No"
    if v.startswith("ABST"):
        return "Abstención"
    return "No vota"


def senator_id(url):
    m = re.search(r"[?&]id1=(\d+)", url or "")
    return m.group(1) if m else None


def parse_votes(raw):
    """A vote file's bytes -> [division dict], each with 'positions' (a list,
    or None when the file names no one) and 'senators'."""
    root = ET.fromstring(raw)
    out = []
    for ses in root.iter("sesion"):
        leg, sitting = _n(ses, "legislatura"), _n(ses, "num_sesion")
        ses_day = iso_vote_day(_t(ses, "fecha_sesion"))
        for v in ses.iter("votacion"):
            res = v.find("Resultado")
            voters = list(res.iter("VotoSenador")) if res is not None else []
            d = {
                "legislature": leg, "session": sitting, "vote_number": _n(v, "num_vot"),
                "date": iso_vote_day(_t(v, "fecha_v")) or ses_day,
                "session_title": "Sesión plenaria número {0}".format(sitting) if sitting else None,
                "section": _t(v, "TipoVotacion"), "title": _t(v, "tit_vot"), "subgroup": _t(v, "tit_sec"),
                "expediente": _t(v, "num_exp"), "url": _t(v, "url_votacion_xml"),
                "present": _n(v, "tot_presentes"), "yes": _n(v, "tot_afirmativos"),
                "no": _n(v, "tot_negativos"), "abstain": _n(v, "tot_abstenciones"),
                "not_voting": _n(v, "tot_novotan"),
                "result": _t(res, "texto_resultado") if res is not None else None,
                "positions": None, "senators": [],
            }
            if voters:
                d["positions"], seen = [], set()
                for s in voters:
                    name = "{0}, {1}".format(_t(s, "apellidos") or "", _t(s, "nombre") or "").strip(", ")
                    if not name or name in seen:
                        continue
                    seen.add(name)
                    d["positions"].append((name, _t(s, "siglas_grupo"), position(_t(s, "voto")),
                                           _t(s, "escano")))
                    d["senators"].append({
                        "name": name, "senator_id": senator_id(_t(s, "url_ficha_senador")),
                        "grupo": _t(s, "siglas_grupo"), "grupo_name": _t(s, "grupo"),
                        "procedencia": _t(s, "procedencia"), "tipo": _t(s, "tipo_procedencia"),
                        "comunidad": _t(s, "comunidad")})
            if leg and sitting and d["vote_number"] is not None:
                out.append(d)
    return out


def division_key(d):
    return "senado-{0}-{1}-{2}".format(d["legislature"], d["session"], d["vote_number"])


def store(conn, tax, d, today):
    """One vote: the division (classified as the Congreso's are), its
    positions when the file names senators, and the senators. Returns
    (key, on our ground)."""
    import es_rollcalls as rc
    key = division_key(d)
    exp = rc.expediente(d.get("expediente"))
    init_key = rc.initiative_key(d["legislature"], exp) if exp else None
    own, terms, tier = rc.classify(tax, init_key, d.get("title"), d.get("subgroup"))
    areas = None if own is None else es_store.dumps(own)
    conn.execute(
        "INSERT INTO es_divisions (division_key, chamber, legislature, session, vote_number, date, "
        "session_title, section, title, subgroup, expediente, initiative_key, assent, present, yes, no, "
        "abstain, not_voting, json_url, positions, own_areas, areas, matched_terms, tier, first_seen, "
        "last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(division_key) DO UPDATE SET date=excluded.date, title=excluded.title, "
        "subgroup=excluded.subgroup, section=excluded.section, present=excluded.present, "
        "yes=excluded.yes, no=excluded.no, abstain=excluded.abstain, not_voting=excluded.not_voting, "
        "json_url=excluded.json_url, positions=COALESCE(excluded.positions, es_divisions.positions), "
        "own_areas=excluded.own_areas, areas=excluded.areas, matched_terms=excluded.matched_terms, "
        "tier=excluded.tier, last_seen=excluded.last_seen",
        (key, "senado", d["legislature"], d["session"], d["vote_number"], d["date"], d["session_title"],
         d.get("section"), d.get("title"), d.get("subgroup"), exp, init_key, 0, d.get("present"),
         d.get("yes"), d.get("no"), d.get("abstain"), d.get("not_voting"), d.get("url"),
         None if d["positions"] is None else len(d["positions"]), areas, areas,
         es_store.dumps(terms), tier, today, today))
    if d["positions"]:
        # A fuller copy of the same vote replaces the names; a file with none never empties them.
        conn.execute("DELETE FROM es_votes WHERE division_key=?", (key,))
        conn.executemany("INSERT OR REPLACE INTO es_votes (division_key, name, grupo, position, seat) "
                         "VALUES (?,?,?,?,?)", [(key,) + p for p in d["positions"]])
    for s in d["senators"]:
        conn.execute(
            "INSERT INTO es_senators (legislature, name, senator_id, grupo, grupo_name, procedencia, tipo, "
            "comunidad, first_vote, last_vote, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(legislature, name) DO UPDATE SET "
            "senator_id=COALESCE(excluded.senator_id, es_senators.senator_id), "
            "grupo=CASE WHEN excluded.last_vote >= COALESCE(es_senators.last_vote, '') THEN excluded.grupo "
            "ELSE es_senators.grupo END, "
            "grupo_name=CASE WHEN excluded.last_vote >= COALESCE(es_senators.last_vote, '') "
            "THEN excluded.grupo_name ELSE es_senators.grupo_name END, "
            "procedencia=excluded.procedencia, tipo=excluded.tipo, comunidad=excluded.comunidad, "
            "first_vote=MIN(COALESCE(es_senators.first_vote, excluded.first_vote), excluded.first_vote), "
            "last_vote=MAX(COALESCE(es_senators.last_vote, excluded.last_vote), excluded.last_vote), "
            "last_seen=excluded.last_seen",
            (d["legislature"], s["name"], s["senator_id"], s["grupo"], s["grupo_name"], s["procedencia"],
             s["tipo"], s["comunidad"], d["date"], d["date"], today, today))
    return key, bool(own and rc.on_our_ground(own))


def read_keys(conn):
    return {r[0] for r in conn.execute("SELECT read_key FROM es_hist_reads WHERE kind=?", (KIND,))}


def note(conn, key, n, ours, today):
    conn.execute("INSERT INTO es_hist_reads (kind, read_key, items, ours, read_on) VALUES (?,?,?,?,?) "
                 "ON CONFLICT(kind, read_key) DO UPDATE SET items=excluded.items, ours=excluded.ours, "
                 "read_on=excluded.read_on", (KIND, key, n, ours, today))


def gap(conn, today, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)", (today, FEED, detail))


def fetch(client, item):
    err = None
    caps = item["captures"]
    for ts, url in caps[:MAX_CAPTURES]:
        try:
            return client.get_bytes(RAW.format(ts=ts, url=url), FEED,
                                    "senado-wayback-{0}-{1}".format(item["leg"], item["name"]))
        except FetchError as e:
            err = e
    raise err


def run(conn, client, tax, today, budget, max_files, legislatures=LEGISLATURES, log=print):
    rows = []
    for leg in legislatures:
        q = urllib.parse.urlencode([("url", "senado.es/legis{0}/votaciones/".format(leg)),
                                    ("matchType", "prefix"), ("filter", "statuscode:200"),
                                    ("fl", "timestamp,original")])
        try:
            rows += parse_cdx(client.get_text(CDX + "?" + q, FEED, "senado-wayback-cdx-{0}".format(leg),
                                              timeout=180))
        except FetchError as e:
            gap(conn, today, "Senado Wayback index, legislature {0}: {1}".format(leg, str(e)[:120]))
            conn.commit()
            log("  [gap] Wayback index for the Senado's legislature {0}: {1}".format(leg, str(e)[:120]))
    todo = candidates(rows)
    done = read_keys(conn)
    # Sitting files first (they carry most votes), newest legislature first.
    left = sorted((k for k in todo if k not in done),
                  key=lambda k: (-todo[k]["leg"], todo[k]["name"].count("_"), todo[k]["name"]))
    stats = {"files": len(todo), "read": 0, "votes": 0, "named": 0, "ours": 0, "gaps": 0}
    for key in left[:max_files]:
        if budget.exhausted():
            break
        item = todo[key]
        try:
            divs = parse_votes(fetch(client, item))
        except FetchError as e:
            gap(conn, today, "Senado Wayback {0}: {1}".format(key, str(e)[:120]))
            conn.commit()
            stats["gaps"] += 1
            continue
        except ET.ParseError as e:
            gap(conn, today, "Senado Wayback {0}: not XML ({1})".format(key, str(e)[:80]))
            note(conn, key, 0, 0, today)
            conn.commit()
            stats["gaps"] += 1
            continue
        ours = 0
        for d in divs:
            _, on = store(conn, tax, d, today)
            ours += on
            stats["named"] += bool(d["positions"])
        note(conn, key, len(divs), ours, today)
        conn.commit()
        stats["read"] += 1
        stats["votes"] += len(divs)
        stats["ours"] += ours
    stats["left"] = len(left) - stats["read"] - stats["gaps"]
    return stats


def make_client(raw_dir=None):
    client = HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"), throttle=THROTTLE_S)
    client.set_host_throttle("web.archive.org", THROTTLE_S)
    return client


def main(argv=None):
    import es_rollcalls as rc
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--legislatures", default=",".join(str(n) for n in LEGISLATURES))
    ap.add_argument("--max-files", type=int, default=MAX_FILES)
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--raw-dir")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    es_store.ensure_schema(conn)
    legs = [int(x) for x in args.legislatures.split(",") if x.strip()]
    stats = run(conn, make_client(args.raw_dir), rc.load_taxonomy(), today, drain.Budget(args.budget_seconds),
                args.max_files, legs)
    conn.commit()
    conn.close()
    print("es-senado: {files} archived vote files listed; {read} read this run, {votes} votes stored "
          "({named} with every senator named), {ours} on our ground; {gaps} gap(s); {left} left".format(**stats))
    return 3 if stats["left"] > 0 or stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
