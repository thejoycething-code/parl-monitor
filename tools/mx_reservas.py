#!/usr/bin/env python3
"""Mexico, Chamber of Deputies: the reservas decided before a vote on the
reserved articles, from the Gaceta Parlamentaria (20 October 2026, branch
gaps-latam). RUNS ON GITHUB'S RUNNERS (jobs/mx-collect.sh): the Chamber's
hosts do not answer UK addresses.

    python3 tools/mx_reservas.py                    # the step: votes without reservas, newest first
    python3 tools/mx_reservas.py --budget-seconds 600 --db /tmp/mx.db

THE GAP. A vote "EN LO PARTICULAR LOS ARTÍCULOS RESERVADOS" (mx_divisions,
tools/mx_rollcalls.py) names no reserva: which articles were reserved, who
proposed what, and what the plenary did with each are nowhere in SITL's
record.

THE SOURCE. Every day issue of the Gaceta Parlamentaria
(gaceta.diputados.gob.mx/Gaceta/66/<yyyy>/<mon>/<yyyymmdd>.html, static HTML,
ISO-8859-1) prints the "Proyecto de Acta" of the previous sitting, which
narrates, per dictamen discussed in particular: "se han reservado para su
discusión en lo particular los artículos ...", then each reserva ("• <deputy>,
de <group>, ... se desecha / se acepta y se incorpora / retira ..."), then the
nominal votes WITH THEIR COUNTS ("En votación nominal, por 351 votos a favor y
124 votos en contra, se aprueban ... los artículos reservados ..."). The
reservas' own DICE / DEBE DECIR texts are the day's Anexos R<L> PDFs, one per
group; they are not read here.

THE LINK. The acta of the sitting of day D is printed in the next issue: the
reader asks for the issues of D+1 to D+LOOKAHEAD days (a 404 is a day with no
issue) and takes the first that narrates D. A block is tied to a stored vote
ONLY when the acta's nominal vote on the reserved articles has the same date
and the same favor and contra counts as exactly one stored vote; anything
else is a gap ("no acta block matches"), never a guess.

UNMEASURED FROM HERE: the hosts time out from the UK (TCP connect, 20
October 2026), so robots.txt is asked on the runner, through the guard, and
the counts are not known yet. Built and tested on Wayback copies of the
issue of 25 June 2025 (the Guardia Nacional law of 24 June 2025: 45
reservas, 30 desechadas, 12 retiradas, 3 aceptadas; votes 349-132 and
351-124, stored as dip-66-118 and dip-66-119).

CLASSIFIED: taxonomy-es for mx over the acta's words on each reserva,
stored for review only; a division's areas are not changed here.

ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3: stored what it could
and recorded gaps.
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db, mx_store  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "mx-reservas"
BASE = "https://gaceta.diputados.gob.mx"
MONTHS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
LOOKAHEAD = 7
RESERVED = "%ARTÍCULOS RESERVADOS%"

RESERVA = re.compile(
    r"• ([A-ZÁÉÍÓÚÑ][^•;]{3,80}?), (?:de |del )(Morena|Partido [A-Za-zÁÉÍÓÚáéíóúñ ]+?|Movimiento Ciudadano)"
    r"(?=[,.;]| misma| quien| que)(.{0,4000}?)(?=• |La Presidencia, de conformidad|$)")
NOMINAL = re.compile(r"En votación nominal, por (\d+) votos a favor(?:,| y) (\d+)(?: votos)? en contra"
                     r"(?:(?:,| y) (\d+) abstenci\w+)?, se aprueba[n]?, ([^.]{0,400})")


def day_url(iso):
    y, m, d = iso.split("-")
    return "{0}/Gaceta/66/{1}/{2}/{1}{3}{4}.html".format(BASE, y, MONTHS[int(m) - 1], m, d)


def text_of(page):
    t = html.unescape(re.sub(r"<[^>]+>", " ", page or ""))
    return re.sub(r"\s+", " ", t).strip()


def fate_of(s):
    s = s.lower()
    if "se acepta y se incorpora" in s or ("se admite a discusión" in s and "se acepta" in s):
        return "aceptada"
    if "no se admite" in s or "se desecha" in s:
        return "desechada"
    if "retira" in s:
        return "retirada"
    if "se admite a discusión" in s:
        return "admitida"
    return None


def parse_acta(page):
    """Per dictamen discussed in particular: the reserved articles, the
    reservas (presenter, group, fate, words) and the nominal votes."""
    t = text_of(page)
    out = []
    for blk in re.split(r"(?=se han reservado para su discusión en lo particular)", t)[1:]:
        end = blk.find("El siguiente punto del orden del día")
        blk = blk if end < 0 else blk[:end]
        votes = [{"favor": int(a), "contra": int(b), "abstencion": int(c) if c else 0, "what": w.strip()}
                 for a, b, c, w in NOMINAL.findall(blk)]
        reservas = [{"presenter": m.group(1).strip(), "party": m.group(2).strip(),
                     "fate": fate_of(m.group(3)), "text": m.group(3).strip()[:600]}
                    for m in RESERVA.finditer(blk)]
        out.append({"reserved": blk[:blk.find("La Presidencia, de conformidad")][:1500],
                    "votes": votes, "reservas": reservas})
    return out


def match(block, divisions):
    """The one stored vote whose (favor, contra) equal the block's nominal vote
    on the reserved articles (never the 'lo no reservado' vote), else None."""
    keys = set()
    for v in block["votes"]:
        if "no reservado" in v["what"]:
            continue
        for d in divisions:
            if (d["favor"], d["contra"]) == (v["favor"], v["contra"]):
                keys.add(d["division_key"])
    return keys.pop() if len(keys) == 1 else None


def candidates(conn):
    """Reserved-articles votes with a tally and no reservas stored, newest first."""
    return [dict(zip(("division_key", "date", "favor", "contra"), r)) for r in conn.execute(
        "SELECT d.division_key, d.date, d.favor, d.contra FROM mx_divisions d WHERE d.chamber='diputados' "
        "AND d.title LIKE ? AND d.favor IS NOT NULL AND NOT EXISTS (SELECT 1 FROM mx_reservas r "
        "WHERE r.division_key = d.division_key) ORDER BY d.date DESC, d.division_key DESC", (RESERVED,))]


def store(conn, key, block, url, tax, today):
    for i, r in enumerate(block["reservas"], 1):
        areas, terms, tier = courts.classify(tax, r["text"] or "")
        conn.execute("INSERT OR REPLACE INTO mx_reservas (division_key, seq, presenter, party, fate, text, "
                     "acta_url, areas, matched_terms, tier, first_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     (key, i, r["presenter"], r["party"], r["fate"], r["text"], url, json.dumps(areas),
                      json.dumps(terms, ensure_ascii=False), tier, today))
    conn.commit()


def run(conn, client, today, tax, budget=None, log=print):
    """(votes read, reservas stored, gaps)."""
    started = time.monotonic()
    todo = candidates(conn)
    by_date = {}
    for c in todo:
        by_date.setdefault(c["date"], []).append(c)
    read = stored = gaps = 0
    for date in sorted(by_date, reverse=True):
        if budget and time.monotonic() - started > budget:
            log("  mx-reservas: budget spent; {0} vote day(s) wait for next run".format(len(by_date)))
            break
        divs = [dict(zip(("division_key", "favor", "contra"), r)) for r in conn.execute(
            "SELECT division_key, favor, contra FROM mx_divisions WHERE chamber='diputados' AND date=?",
            (date,))]
        found = None
        d = datetime.date.fromisoformat(date)
        for k in range(1, LOOKAHEAD + 1):
            day = (d + datetime.timedelta(days=k)).isoformat()
            if day > today:
                break
            try:
                page = client.get_text(day_url(day), FEED, "gaceta-{0}".format(day), fallback_encoding="cp1252")
            except FetchError as exc:
                if "404" in str(exc):
                    continue
                db.record_gap(conn, FEED, "Gaceta of {0} unreadable: {1}".format(day, str(exc)[:110]), today)
                gaps += 1
                break
            blocks = parse_acta(page)
            if blocks:
                found = (day, blocks)
                break
        if not found:
            continue                    # no acta yet (or none narrated): asked again next run
        day, blocks = found
        for c in by_date[date]:
            read += 1
            hits = [b for b in blocks if match(b, divs) == c["division_key"]]
            if len(hits) != 1:
                db.record_gap(conn, FEED, "{0} ({1}): no acta block of {2} matches its tally {3}-{4}".format(
                    c["division_key"], date, day, c["favor"], c["contra"]), today)
                gaps += 1
                continue
            store(conn, c["division_key"], hits[0], day_url(day), tax, today)
            stored += len(hits[0]["reservas"])
            log("  [reservas] {0} {1}: {2} reserva(s)".format(c["division_key"], date, len(hits[0]["reservas"])))
    return read, stored, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=600)
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    mx_store.ensure_schema(conn)
    client = guard(HttpClient(raw_dir=args.raw_dir), FEED)
    read, stored, gaps = run(conn, client, today, courts.load_taxonomy("mx"), args.budget_seconds)
    print("mx-reservas: {0} reserved-articles vote(s) read, {1} reserva(s) stored, {2} gap(s).".format(
        read, stored, gaps))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
