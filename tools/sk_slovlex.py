#!/usr/bin/env python3
"""Slovakia's bills at the Národná rada, from Slov-Lex (21 October 2026).

    python3 tools/sk_slovlex.py                     # the weekly step
    python3 tools/sk_slovlex.py --db /tmp/sk.db     # a scratch store
    python3 tools/sk_slovlex.py --budget-seconds 120

WHY. Since 20 October 2026 www.nrsr.sk, open data included, answers every
program with a BunkerWeb bot check, and its robots.txt disallows everything
(docs/slovakia-scope.md). It is never worked around. Parity package 17 asked
for any official route that is not nrsr.sk. The national catalogue
(data.slovensko.sk, formerly data.gov.sk) lists the Kancelária NR SR's 14
datasets, but every file is a link back to www.nrsr.sk/opendata, so it is
blocked too. The one partial route is Slov-Lex, the Ministry of Justice's
legislative portal (www.slov-lex.sk; robots.txt allows everything; the API
host api-gateway.slov-lex.sk has no robots.txt, so no rules), which follows
every government bill through the government stages INTO the Národná rada
and out to the Collection of Laws, and lists each MP's bill on which the
government gives its opinion (§ 70(2) of the Rules of Procedure), with the
print number (tlač) in its title.

WHAT IT GIVES, AND WHAT IT DOES NOT. A bill's stage (Rokovanie Národnej rady
SR, its evaluation, the amendments' comment round, promulgated, process
ended), the date the stage began, the Národná rada's result as the ministry
records it (vysledokNrSr: schválený, neschválený, vzatý späť) and the
Collection of Laws number. NOT readings, committees, votes or members: those
were only on nrsr.sk and stay gaps until the Kancelária answers our request
(scratchpad email draft, not sent).

THE SOURCE is the JSON backend Slov-Lex's own pages load (found in the
page's JavaScript; the path says "internal" and is undocumented, so it may
change without notice):

  * POST .../internal/elegislativa/legislativne-materialy/filter
        ?page=N&size=200&sortBy=MPK&sortDirection=DESC
    body {"stadium": "<code>"}: every material in one stage (the Národná
    rada's stages are small: 37 materials in ROKOVANIE_NRSR on 21 October);
    with body {} the whole list, newest first (12,147), of which the first
    NEWEST_PAGES pages are read for MP bills;
  * GET .../internal/elegislativa/legislativne-materialy/LP/<year>/<n>: one
    material's detail, with vysledokNrSr and vyhlasenyPodCislomList, read
    for each stored material whose process is not finished.

One request every THROTTLE_S seconds, a time budget, and the first failure
ends the run as one gap ([gap] line, exit 3). Writes sk_slovlex and the gaps
table only. ONE WRITER AT A TIME on the store.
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

from src import db  # noqa: E402
from src import filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "sk-slovlex"
API = "https://api-gateway.slov-lex.sk/internal/elegislativa/legislativne-materialy"
LIST = API + "/filter?page={0}&size=200&sortBy=MPK&sortDirection=DESC"
DETAIL = API + "/{0}"
PAGE = "https://www.slov-lex.sk/elegislativa/legislativne-procesy/SK/{0}"
THROTTLE_S = 2.0
BUDGET_S = 300
NEWEST_PAGES = 2
GAPS_EXIT = 3
CURRENT_TERM = 9
# The stages at and after the Národná rada (Slov-Lex's own codes).
NRSR_STAGES = ("ROKOVANIE_NRSR", "VYHODNOTENIE_ROKOVANIA_NRSR", "PRIPOMIENKOVANIE_POZMEN_NAVRHOV_NRSR")
FINAL_STAGES = ("VYHLASENE_V_ZBIERKE", "PROCES_UKONCENY")
MP_BILL = "Poslanecký návrh zákona"
TLAC = re.compile(r"\(tla[čc]\s*(\d+)\)", re.I)


def tlac_of(title):
    m = TLAC.search(title or "")
    return m.group(1) if m else None


def record(m):
    """A list or detail item -> a sk_slovlex record (no areas yet)."""
    stage = m.get("stadium") or {}
    lp = m.get("cisloLegislativnehoMaterialu")
    title = " ".join((m.get("nazov") or "").split())
    tlac = tlac_of(title)
    typ = m.get("typNazov") or (m.get("typ") or {}).get("nazov")
    since = (m.get("zaciatokStadia") or m.get("zaciatokStadiaTime") or "")[:10] or None
    inst = (m.get("zodpovednaInstitucia") or {}).get("skratenyNazov")
    rec = {"lp": lp, "type_name": typ, "title": title, "stage": stage.get("hodnota"),
           "stage_name": stage.get("nazov"), "stage_since": since, "tlac": tlac,
           "bill_key": "{0}/{1}".format(CURRENT_TERM, tlac) if tlac else None,
           "url": PAGE.format(lp) if lp else None, "ministry": inst}
    if "vysledokNrSr" in m:
        res = m.get("vysledokNrSr")
        rec["nrsr_result"] = (res.get("nazov") or res.get("hodnota")) if isinstance(res, dict) else res
        rec["promulgated"] = json.dumps([x.get("cislo") or x.get("nazov") or x if isinstance(x, dict) else x
                                         for x in m.get("vyhlasenyPodCislomList") or []], ensure_ascii=False)
    return rec


def wanted(rec):
    """Ours: at or past the Národná rada, or an MP's bill."""
    return bool(rec["lp"]) and (rec["stage"] in NRSR_STAGES or rec["type_name"] == MP_BILL)


def store(conn, rec, tax, today):
    res = filt.filter_item(tax, filt.Watchlist(entities=[], bill_titles=[], act_shorts=[]), rec["title"])
    old = conn.execute("SELECT first_seen, nrsr_result, promulgated FROM sk_slovlex WHERE lp=?",
                       (rec["lp"],)).fetchone()
    conn.execute(
        "INSERT OR REPLACE INTO sk_slovlex (lp, type_name, title, stage, stage_name, stage_since, tlac, "
        "bill_key, nrsr_result, promulgated, ministry, url, areas, matched_terms, tier, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (rec["lp"], rec["type_name"], rec["title"], rec["stage"], rec["stage_name"], rec["stage_since"],
         rec["tlac"], rec["bill_key"], rec.get("nrsr_result", old[1] if old else None),
         rec.get("promulgated", old[2] if old else None), rec["ministry"], rec["url"],
         json.dumps(sorted(res.issue_areas or [])), json.dumps(res.matched_terms or [], ensure_ascii=False),
         res.tier, old[0] if old else today, today))


def unfinished(conn):
    return [r[0] for r in conn.execute(
        "SELECT lp FROM sk_slovlex WHERE stage IS NULL OR stage NOT IN ({0}) ORDER BY last_seen, lp".format(
            ",".join("?" * len(FINAL_STAGES))), FINAL_STAGES)]


def run(conn, client, today, tax, budget=BUDGET_S, log=print):
    """Returns (listed, details read, gaps)."""
    started = time.monotonic()
    seen = {}
    try:
        for stage in NRSR_STAGES:
            page = 1
            while True:
                got = client.post_json(LIST.format(page), json.dumps({"stadium": stage}), FEED,
                                       "slovlex-{0}-p{1}".format(stage.lower(), page))
                items = got.get("legMaterialList") or []
                for m in items:
                    rec = record(m)
                    if rec["lp"]:
                        seen[rec["lp"]] = rec
                if len(items) < 200:
                    break
                page += 1
        for page in range(1, NEWEST_PAGES + 1):
            got = client.post_json(LIST.format(page), "{}", FEED, "slovlex-newest-p{0}".format(page))
            for m in got.get("legMaterialList") or []:
                rec = record(m)
                if wanted(rec):
                    seen.setdefault(rec["lp"], rec)
    except (FetchError, ValueError, KeyError, TypeError, AttributeError) as exc:
        _gap(conn, today, "slov-lex list: {0}".format(exc))
        log("  [gap] slov-lex list: {0}".format(str(exc)[:120]))
        return len(seen), 0, 1
    for rec in seen.values():
        store(conn, rec, tax, today)
    conn.commit()
    details, gaps = 0, 0
    for lp in unfinished(conn):
        if time.monotonic() - started > budget:
            log("  slov-lex: budget spent; the rest of the details next run")
            break
        try:
            d = client.get_json(DETAIL.format(lp), FEED, "slovlex-{0}".format(lp.replace("/", "-")))
        except (FetchError, ValueError) as exc:
            _gap(conn, today, "slov-lex {0}: {1}".format(lp, exc))
            log("  [gap] slov-lex {0}: {1}".format(lp, str(exc)[:120]))
            gaps = 1
            break
        store(conn, record(d), tax, today)
        details += 1
    conn.commit()
    return len(seen), details, gaps


def _gap(conn, today, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                 (today, FEED, detail[:500]))
    conn.commit()


def summary(conn, log=print):
    for stage, n in conn.execute("SELECT stage_name, COUNT(*) FROM sk_slovlex GROUP BY 1 ORDER BY 2 DESC"):
        log("  {0}: {1}".format(stage, n))
    n_mp = conn.execute("SELECT COUNT(*) FROM sk_slovlex WHERE bill_key IS NOT NULL").fetchone()[0]
    n_res = conn.execute("SELECT COUNT(*) FROM sk_slovlex WHERE nrsr_result IS NOT NULL").fetchone()[0]
    ours = conn.execute("SELECT COUNT(*) FROM sk_slovlex WHERE areas NOT IN ('[]', '')").fetchone()[0]
    log("sk-slovlex: {0} with a print number, {1} with the Národná rada's result, {2} on our ground".format(
        n_mp, n_res, ours))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    args = ap.parse_args(argv)
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import sk_rollcalls
    conn = db.init_db(db.connect(args.db))
    client = guard(HttpClient(raw_dir=args.raw_dir, max_retries=1), FEED)
    client.set_host_throttle("api-gateway.slov-lex.sk", THROTTLE_S)
    today = datetime.date.today().isoformat()
    listed, details, gaps = run(conn, client, today, sk_rollcalls.load_taxonomy(), args.budget_seconds)
    print("sk-slovlex: {0} material(s) at the Národná rada or MP bills listed, {1} detail(s) read, "
          "{2} gap(s)".format(listed, details, gaps))
    summary(conn)
    conn.close()
    return GAPS_EXIT if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
