#!/usr/bin/env python3
"""The Senado's plenary speakers on our ground, from its own open-data servlet (11 December 2026).

www.senado.es refuses us its pages and vote files (Akamai 403), but its open-data servlet
(/web/ficopendataservlet) answers our own user agent. Two of its files, scoped 11 December 2026
(tests/fixtures/es_regions_q2/sen-*.xml):

    tipoFich=14&legis=N   the plenary sittings of a legislature, each with its timeline's address
    tipoFich=11&...       one sitting's timeline: every item of business (its title, its expediente)
                          and every speech in it: speaker, group or office, phase, time, video path

No words are given, so a speech is kept when its ITEM'S TITLE is on our ground (as the Congreso's
interventions are, tools/es_history.py), in es_hist_interventions under the key
'senado/<legislature>/<date>/<speech id>', with the video path in `diario`. Speeches from the chair
(the Presidency and the Mesa) are left out. Each sitting is read once (es_hist_reads kind
'senado-speakers'). List 14 for the XV stops at 7 October 2025 (sitting 60); later sittings are not
listed by the servlet and wait for their address to be found.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, drain, es_store  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "es-senado-speakers"
KIND = "senado-speakers"
HOST = "https://www.senado.es"
SESSIONS = HOST + "/web/ficopendataservlet?tipoFich=14&legis={leg}"
LEGISLATURES = (15, 14)
MAX_SITTINGS = 40
CHAIR = re.compile(r"^(PRESIDENT|VICEPRESIDENT|SECRETARI)[OA]?\w*\s+(PRIMER|SEGUND|TERCER|CUART)?\w*\s*DEL SENADO",
                   re.I)
MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
          "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}


def _t(el, path):
    v = el.findtext(path)
    return v.strip() if v else None


def parse_sessions(raw):
    """[{legislature, number, date, page, detail}] from list 14."""
    out = []
    for s in ET.fromstring(raw).iter("sesionPlenaria"):
        m = re.match(r"(\d{1,2}) de (\w+) de (\d{4})", _t(s, "sesionFechaInicio") or "")
        date = "{0}-{1:02d}-{2:02d}".format(m.group(3), MONTHS.get(m.group(2).lower(), 0), int(m.group(1))) \
            if m else None
        detail = _t(s, "fichUrlDetalleSesion")
        if not detail:
            continue
        out.append({"legislature": _t(s, "sesionLegislatura"), "number": _t(s, "sesionNumero"), "date": date,
                    "page": HOST + (_t(s, "urlPagina") or ""), "detail": HOST + detail})
    return out


def parse_sitting(raw):
    """[(item_title, expediente, [speech])] from one sitting's timeline; a speech is a dict."""
    out = []
    for a in ET.fromstring(raw).iter("asunto"):
        title = _t(a, "descripcion") or _t(a, "expediente/desc") or ""
        exp = "/".join(x for x in (_t(a, "expediente/tipoex"), _t(a, "expediente/numex")) if x) or None
        speeches = []
        for i in a.findall("intervencion"):
            office = _t(i, "cargo/desc")
            speeches.append({"id": _t(i, "id"), "speaker": _t(i, "orador/desc"), "office": office,
                             "group": _t(i, "grupo/desc"), "phase": _t(i, "fase/desc"),
                             "start": _t(i, "hora_inicio"), "video": _t(i, "path0"),
                             "chair": bool(office and CHAIR.match(office))})
        out.append((title, exp, speeches))
    return out


def classify(tax, text):
    from src import chamber_store as cs, filter as filt
    r = filt.filter_item(tax, cs.empty_watchlist(), text or "")
    return r, bool(r.issue_areas and r.tier in (1, 2))


def store_sitting(conn, tax, sitting, items, today):
    """Keep the non-chair speeches on items on our ground. Returns (speeches, kept)."""
    n = kept = 0
    for title, exp, speeches in items:
        res, ok = classify(tax, title)
        for sp in speeches:
            n += 1
            if not ok or sp["chair"] or not sp["speaker"]:
                continue
            kept += 1
            role = sp["office"] or ("Senador/a" + (" ({0})".format(sp["group"]) if sp["group"] else ""))
            conn.execute(
                "INSERT INTO es_hist_interventions (intervention_key, legislature, date, speaker, role, sitting, "
                "initiative, initiative_title, diario, url, areas, matched_terms, tier, first_seen, last_seen) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(intervention_key) DO UPDATE SET "
                "areas=excluded.areas, matched_terms=excluded.matched_terms, tier=excluded.tier, "
                "last_seen=excluded.last_seen",
                ("senado/{0}/{1}/{2}".format(sitting["legislature"], sitting["date"], sp["id"]),
                 sitting["legislature"], sitting["date"], sp["speaker"], role,
                 "Senado, sesión plenaria {0}".format(sitting["number"]), exp, title, sp["video"], sitting["page"],
                 json.dumps(sorted(res.issue_areas)), json.dumps(res.matched_terms), res.tier, today, today))
    return n, kept


def run(conn, client, tax, today, budget, max_sittings, legislatures=LEGISLATURES, log=print):
    stats = {"sittings": 0, "speeches": 0, "kept": 0, "gaps": 0, "left": 0}
    read = {r[0] for r in conn.execute("SELECT read_key FROM es_hist_reads WHERE kind=?", (KIND,))}
    for leg in legislatures:
        try:
            sittings = parse_sessions(client.get_bytes(SESSIONS.format(leg=leg), FEED, "sessions-{0}".format(leg)))
        except (FetchError, ET.ParseError) as e:
            stats["gaps"] += 1
            log("  [gap] {0}: list of sittings {1}: {2}".format(FEED, leg, str(e)[:120]))
            continue
        for s in sittings:
            key = "{0}/{1}".format(s["legislature"], s["number"])
            if key in read:
                continue
            if stats["sittings"] >= max_sittings or budget.exhausted():
                stats["left"] += 1
                continue
            try:
                items = parse_sitting(client.get_bytes(s["detail"], FEED, "sitting-{0}-{1}".format(leg, s["number"])))
            except (FetchError, ET.ParseError) as e:
                stats["gaps"] += 1
                log("  [gap] {0}: sitting {1}: {2}".format(FEED, key, str(e)[:120]))
                continue
            n, kept = store_sitting(conn, tax, s, items, today)
            conn.execute("INSERT OR REPLACE INTO es_hist_reads (kind, read_key, items, ours, read_on) "
                         "VALUES (?,?,?,?,?)", (KIND, key, n, kept, today))
            conn.commit()
            stats["sittings"] += 1
            stats["speeches"] += n
            stats["kept"] += kept
    return stats


def main(argv=None):
    import es_rollcalls as rc
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--legislatures", default=",".join(str(n) for n in LEGISLATURES))
    ap.add_argument("--max-sittings", type=int, default=MAX_SITTINGS)
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--raw-dir")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    es_store.ensure_schema(conn)
    client = HttpClient(raw_dir=args.raw_dir or os.path.join(ROOT, "data", "raw"), throttle=3.0)
    # The servlet answers our own user agent (11 December 2026), so the browser one src/http.py keeps
    # for www.senado.es (Chris, 28 October 2026) is not used here.
    client.host_user_agents.pop("www.senado.es", None)
    stats = run(conn, client, rc.load_taxonomy(), datetime.date.today().isoformat(),
                drain.Budget(args.budget_seconds), args.max_sittings,
                [int(x) for x in args.legislatures.split(",") if x.strip()])
    conn.close()
    print("es-senado-speakers: {sittings} sitting(s) read, {speeches} speeches, {kept} on our ground; "
          "{gaps} gap(s); {left} left".format(**stats))
    return 3 if stats["gaps"] or stats["left"] else 0


if __name__ == "__main__":
    sys.exit(main())
