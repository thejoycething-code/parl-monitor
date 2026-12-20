#!/usr/bin/env python3
"""Argentina's Supreme Court (CSJN): every ruling of every sitting day since
February 2015, from the Secretaría de Jurisprudencia's "Acuerdos" pages (20
December 2026, thread "Close and merge more data gaps").

ar_rulings held only what the weekly read (src/court_sources/ar.py) finds in
"Novedades", a list that keeps about a year (230 records). The Court's full
search and its summaries search sit behind a reCAPTCHA and are never asked.
The Acuerdos route answers without one:

    acuerdos/verFechasAcuerdos.html            every sitting day (JSON, 2015 on)
    fallos/consultaAcuerdo.html?fecha=D/M/Y    the day's page: sets the session
    fallos/paginarFallos.html?jtStartIndex=N   its rulings, ten a call (JSON)
    sumarios/getSumariosAnalisis.html?idAnalisis=I   a ruling's summaries

(all on https://sjconsulta.csjn.gov.ar/sjconsulta/; robots.txt: none, 404).
"Descargar Acuerdo" (verAcuerdo.html) is behind the reCAPTCHA: never asked.

A day lists 100 to 700 rulings, nearly all routine (pensions, fees,
jurisdiction). A listed ruling carries its case number, carátula (the
parties and the action) and the Secretaría's subject (materiaSecretaria),
no summary. Each is classified on those first; only a ruling they put on
our ground (a criminal appeal or a dispute over jurisdiction only on a
strong, tier 1 match: PROCEDURAL) has its summaries read (the voces and texto of each sumario) and
is classified again on them, so a sitting day costs its list calls plus a
handful. Stored: only rulings on our ground after that, in the weekly
read's row shape and key ('ar:' + codigo), so a ruling the weekly already
holds (with the Novedades summary) is left as it is.

Walks newest day first. Re-running is safe.

    python3 tools/ar_csjn_acuerdos.py [--since 2015-01-01] [--until 2026-12-31]
                                      [--budget-seconds N] [--dry-run]
"""

from __future__ import annotations

import argparse
import datetime
import http.cookiejar
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db  # noqa: E402
from src.court_sources import ar  # noqa: E402
from src.http import FetchError, HttpClient, tls_context  # noqa: E402

CC = "ar"
FEED = "ar-courts"
BASE = "https://sjconsulta.csjn.gov.ar/sjconsulta/"
DAYS = BASE + "acuerdos/verFechasAcuerdos.html"
DAY = BASE + "fallos/consultaAcuerdo.html?fecha={0}"
PAGE = BASE + "fallos/paginarFallos.html?jtStartIndex={0}"
SUMARIOS = BASE + "sumarios/getSumariosAnalisis.html?idAnalisis={0}"
SOURCE = "sjconsulta.csjn.gov.ar (Acuerdos)"


def client_for(raw_dir, pause):
    """A client with a cookie jar: the day's page sets the session its list
    calls are answered from."""
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=tls_context()),
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    return HttpClient(raw_dir=raw_dir, opener=opener, throttle=pause, max_retries=2)


def days_between(days, since, until):
    """The sitting days (D/M/Y as listed) inside [since, until], newest first."""
    out = [(ar.iso(d), d) for d in days or []]
    return [d for iso, d in sorted((x for x in out if x[0] and since <= x[0] <= until),
                                   reverse=True)]


def rows_of(doc):
    """The weekly read's rows from one list call, with the subject kept."""
    rows = ar.parse(doc)
    by_code = {str(r.get("codigo")): r for r in (doc or {}).get("Records") or []}
    for row in rows:
        rec = by_code.get(row["ruling_key"][3:], {})
        row["id_analisis"] = str(rec.get("idAnalisis") or "")
        row["court"] = ar.COURT
        row["source"] = SOURCE
    return rows


def summary_of(sumarios):
    """The sumarios' descriptors and text, flattened, in their order."""
    parts = []
    for s in sorted(sumarios or [], key=lambda x: x.get("orden") or 0):
        voces = courts.flat(s.get("voces") or "")
        texto = courts.flat(s.get("texto") or "")
        parts.append(" ".join(x for x in (voces and voces + ":", texto) if x))
    return " | ".join(p for p in parts if p) or None


# A party's name that is not a subject: the foreign ministry is "Ministerio
# de Relaciones Exteriores y Culto" in thousands of carátulas.
NAMES = re.compile(r"relaciones\s+exteriores,?\s+(comercio\s+internacional\s+)?y\s+culto", re.I)


# Subjects whose rulings are nearly all procedural for us: criminal appeals
# (a carátula naming the offence, "s/ABUSO SEXUAL") and disputes over which
# court hears a case ("s/VIOLENCIA DE GENERO - LEY 26485"). Kept only on a
# strong (tier 1) match, as the Brazilian Turmas are (tools/br_stf_backfill.py).
PROCEDURAL = {"penal", "competencia"}


def looks(tax, row, *texts):
    """(areas, tier) on the carátula, subject and any further text, party names masked."""
    areas, _terms, tier = courts.classify(tax, NAMES.sub(" ", row["title"] or ""),
                                          row.get("formation"),
                                          *[NAMES.sub(" ", t) for t in texts if t])
    return areas, tier


def keep(row, areas, tier):
    if not courts.on_ground(areas):
        return False
    return tier == 1 or (row.get("formation") or "").strip().lower() not in PROCEDURAL


def maybe_ours(tax, row):
    """The cheap first look: carátula, case and subject only."""
    return keep(row, *looks(tax, row))


class Budget:
    def __init__(self, seconds, clock=time.monotonic):
        self.end = clock() + seconds if seconds else None
        self.clock = clock

    def spent(self):
        return self.end is not None and self.clock() >= self.end


def read_day(client, day, log=print):
    """Every listed ruling of one sitting day."""
    client.get_text(DAY.format(day), FEED, "acuerdo-day", archive=False)
    rows, offset, total = [], 0, None
    while total is None or offset < total:
        doc = client.get_json(PAGE.format(offset), FEED, "acuerdo-page", archive=False)
        if (doc or {}).get("Result") != "OK":
            raise ValueError("list call answered {0}".format(str(doc)[:120]))
        total = int(doc.get("TotalRecordCount") or 0)
        got = (doc.get("Records") or [])
        if not got:
            break
        rows += rows_of(doc)
        offset += len(got)
    return rows, total or 0


# The site has slow spells (20 December 2026: five big days failed in a row at
# 15:35, and read cleanly at 22:35): a day that fails is tried once more after
# RETRY_PAUSE seconds, and the run stops only after STOP_AFTER days in a row fail.
RETRY_PAUSE = 60
STOP_AFTER = 5


def read_day_twice(client, day, sleep=time.sleep):
    try:
        return read_day(client, day)
    except (FetchError, ValueError):
        sleep(RETRY_PAUSE)
        return read_day(client, day)


def main(argv=None, sleep=time.sleep):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--since", default="2015-01-01")
    ap.add_argument("--until", default=datetime.date.today().isoformat())
    ap.add_argument("--pause", type=float, default=1.0)
    ap.add_argument("--budget-seconds", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    tax = courts.load_taxonomy(CC)
    conn = db.init_db(db.connect(":memory:" if args.dry_run else args.db))
    client = client_for(args.raw_dir, args.pause)
    budget = Budget(args.budget_seconds)
    try:
        days = days_between(client.get_json(DAYS, FEED, "acuerdo-days", archive=False),
                            args.since, args.until)
    except (FetchError, ValueError) as exc:
        db.record_gap(conn, FEED, "Acuerdos day list unreadable: " + str(exc)[:160], today)
        conn.commit()
        return 3
    listed = looked = new = 0
    per_year, gaps, done, failed_in_a_row = {}, [], 0, 0
    for day in days:
        if budget.spent():
            gaps.append("budget spent with {0} sitting day(s) left, the newest left {1}; "
                        "rerun with --until {2}".format(len(days) - done, day, ar.iso(day)))
            break
        try:
            rows, total = read_day_twice(client, day, sleep)
        except (FetchError, ValueError) as exc:
            # The cause, not the URL: the URL is the same on every list call.
            gaps.append("sitting day {0} unreadable: {1}".format(
                day, str(getattr(exc, "cause", exc))[:200]))
            failed_in_a_row += 1
            done += 1
            if failed_in_a_row >= STOP_AFTER:
                gaps.append("stopped after {0} sitting days in a row failed; rerun with --until {1}"
                            .format(STOP_AFTER, ar.iso(day)))
                break
            continue
        failed_in_a_row = 0
        listed += total
        for row in rows:
            if not maybe_ours(tax, row):
                continue
            if conn.execute("SELECT 1 FROM ar_rulings WHERE ruling_key=?",
                            (row["ruling_key"],)).fetchone():
                continue
            looked += 1
            try:
                row["summary"] = summary_of(client.get_json(
                    SUMARIOS.format(row["id_analisis"]), FEED, "acuerdo-sumarios", archive=False))
            except (FetchError, ValueError) as exc:
                gaps.append("summaries of {0} unreadable: {1}".format(row["case_no"], str(exc)[:100]))
            if not keep(row, *looks(tax, row, row.get("summary"))):
                continue
            fresh, _ = courts.upsert(conn, CC, row, tax, today)
            new += fresh
            per_year[row["date"][:4]] = per_year.get(row["date"][:4], 0) + fresh
        conn.commit()
        done += 1
        if done % 20 == 0:
            print("  {0} sitting day(s) read, back to {1}: {2} listed, {3} looked at, {4} stored"
                  .format(done, ar.iso(day), listed, looked, new), flush=True)
    for g in gaps:
        db.record_gap(conn, FEED, "Acuerdos backfill " + g, today)
    conn.commit()
    print("ar-csjn acuerdos: {0} of {1} sitting day(s) read, {2} ruling(s) listed, {3} looked at, "
          "{4} on our ground stored; per year {5}; {6} gap(s){7}".format(
              done, len(days), listed, looked, new, dict(sorted(per_year.items())), len(gaps),
              " (dry run, nothing stored)" if args.dry_run else ""))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
