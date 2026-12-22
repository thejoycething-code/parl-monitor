#!/usr/bin/env python3
"""The Senado's plenary speakers on our ground, from its own open-data servlet (11 December 2026).

www.senado.es refuses us its pages and vote files (Akamai 403), but its open-data servlet
(/web/ficopendataservlet) answers our own user agent. Two of its files, scoped 11 December 2026
(tests/fixtures/es_regions_q2/sen-*.xml):

    tipoFich=14&legis=N   the plenary sittings of a legislature, each with its timeline's address
    tipoFich=11&...       one sitting's timeline: every item of business (its title, its expediente)
                          and every speech in it: speaker, group or office, phase, time, video path

List 14 gives each sitting's FIRST day only, and for the XV stops at sitting 60 (7 October 2025).
The timeline answers only for the right date (an empty file otherwise; and just after a good request
a wrong date may return the previous sitting, so the <fecha> in the reply is always checked). So each
sitting's next two days are tried too, the XV's later sittings found on 11 December 2026 are listed
below (XV_LATER), and a number still missing between two known sittings is looked for on each day
between them (FIND_MISSING).

No words are given, so a speech is kept when its ITEM'S TITLE is on our ground (as the Congreso's
interventions are, tools/es_history.py), in es_hist_interventions under the key
'senado/<legislature>/<date>/<speech id>', with the video path in `diario`. Speeches from the chair
(the Presidency and the Mesa) are left out. Each sitting day is read once (es_hist_reads kind
'senado-speakers', key '<legislature>/<number>/<date>'); a day that has no file is noted too.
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
DETAIL = HOST + "/web/ficopendataservlet?tipoFich=11&legis={leg}&org=S000040&numSes={num:03d}&numConv=01&fecha={dmy}"
# The XV's sittings after list 14's last (60), each found by its date and confirmed by the reply's
# <fecha> (11 December 2026). 68 and 80 were not found on a Tuesday; FIND_MISSING looks for them.
XV_LATER = {61: "2025-10-21", 62: "2025-11-04", 63: "2025-11-18", 64: "2025-11-25", 65: "2025-12-02",
            66: "2025-12-16", 67: "2026-01-15", 69: "2026-02-03", 70: "2026-02-17", 71: "2026-03-03",
            72: "2026-03-17", 73: "2026-04-07", 74: "2026-04-21", 75: "2026-04-28", 76: "2026-05-12",
            77: "2026-05-26", 78: "2026-06-09", 79: "2026-06-23", 81: "2026-09-08", 82: "2026-09-15",
            83: "2026-09-29"}
XV_END = "2026-10-06"                   # the Cortes dissolved
EXTRA_DAYS = 2                          # a sitting's later days tried after its first
FIND_MISSING = True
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


def reply_date(raw):
    """The <fecha> a timeline answers for, as ISO, or None (an empty file)."""
    try:
        f = _t(ET.fromstring(raw), "fecha")
    except ET.ParseError:
        return None
    return "{0}-{1}-{2}".format(f[4:8], f[2:4], f[0:2]) if f and len(f) == 8 else None


def detail_url(leg, num, iso):
    return DETAIL.format(leg=leg, num=int(num), dmy=iso[8:10] + iso[5:7] + iso[0:4])


def plan_days(sittings, leg, find_missing=FIND_MISSING):
    """Every (number, date, page, maybe) to try: each listed sitting's day and the next EXTRA_DAYS,
    the XV's later sittings, and each day between two known sittings for a number not yet found.
    `maybe` marks a guessed day, whose empty answer is no gap: "day" for a known sitting's later day,
    "scan" for a day looked at for a missing number (skipped once that number is found)."""
    days = {}
    page = {}
    for s in sittings:
        days[int(s["number"])] = s["date"]
        page[int(s["number"])] = s["page"]
    if str(leg) == "15":
        for n, d in XV_LATER.items():
            days.setdefault(n, d)
    out = []
    for n in sorted(days):
        d0 = datetime.date.fromisoformat(days[n])
        out.append((n, days[n], page.get(n), False))
        for k in range(1, EXTRA_DAYS + 1):
            out.append((n, (d0 + datetime.timedelta(days=k)).isoformat(), page.get(n), "day"))
    if find_missing and days:
        known = sorted(days)
        end = XV_END if str(leg) == "15" else None
        for n in range(known[0] + 1, known[-1] + (2 if end else 1)):
            if n in days:
                continue
            before = max(k for k in known if k < n)
            after = [k for k in known if k > n]
            lo = datetime.date.fromisoformat(days[before]) + datetime.timedelta(days=EXTRA_DAYS + 1)
            hi = datetime.date.fromisoformat(days[after[0]] if after else end)
            d = lo
            while d < hi:
                if d.weekday() < 5:
                    out.append((n, d.isoformat(), None, "scan"))
                d += datetime.timedelta(days=1)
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
        found = set()
        for num, iso, page, maybe in plan_days(sittings, leg):
            key = "{0}/{1}/{2}".format(leg, num, iso)
            if key in read:
                if conn.execute("SELECT items FROM es_hist_reads WHERE kind=? AND read_key=?",
                                (KIND, key)).fetchone()[0]:
                    found.add(num)
                continue
            if maybe == "scan" and num in found:
                continue                        # a missing number already found on an earlier day
            if stats["sittings"] >= max_sittings or budget.exhausted():
                stats["left"] += 1
                continue
            stats["sittings"] += 1
            try:
                raw = client.get_bytes(detail_url(leg, num, iso), FEED, "sitting-{0}-{1}-{2}".format(leg, num, iso))
            except FetchError as e:
                stats["gaps"] += 1
                log("  [gap] {0}: sitting {1}: {2}".format(FEED, key, str(e)[:120]))
                continue
            if reply_date(raw) != iso:
                if not maybe:
                    stats["gaps"] += 1
                    log("  [gap] {0}: sitting {1}: the servlet answered for another day or none".format(FEED, key))
                else:
                    conn.execute("INSERT OR REPLACE INTO es_hist_reads (kind, read_key, items, ours, read_on) "
                                 "VALUES (?,?,?,?,?)", (KIND, key, 0, 0, today))
                    conn.commit()
                continue
            found.add(num)
            sitting = {"legislature": str(leg), "number": str(num), "date": iso,
                       "page": page or HOST + "/web/actividadparlamentaria/sesionesplenarias/index.html"}
            n, kept = store_sitting(conn, tax, sitting, parse_sitting(raw), today)
            conn.execute("INSERT OR REPLACE INTO es_hist_reads (kind, read_key, items, ours, read_on) "
                         "VALUES (?,?,?,?,?)", (KIND, key, n, kept, today))
            conn.commit()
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
    print("es-senado-speakers: {sittings} sitting day(s) asked, {speeches} speeches, {kept} on our ground; "
          "{gaps} gap(s); {left} left".format(**stats))
    return 3 if stats["gaps"] or stats["left"] else 0


if __name__ == "__main__":
    sys.exit(main())
