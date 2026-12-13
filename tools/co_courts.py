#!/usr/bin/env python3
"""Colombia's Corte Constitucional: its exhortations to Congress (X8, CO4).

    python3 tools/co_courts.py                    # the weekly read, one request
    python3 tools/co_courts.py --dry-run          # read and report, store nothing
    python3 tools/co_courts.py --reclassify       # offline, after a taxonomy change
    python3 tools/co_courts.py --db /tmp/co.db    # anywhere but the store

Chris, 10 October 2026: "Colombia: no votes for now (CO3); Court section yes
(CO4)", and constitutional courts as a later phase (X8). In Colombia the
Court is the channel that moves our issues: abortion (C-355 of 2006, C-055
of 2022), euthanasia (C-239 of 1997 to C-164 of 2022), surrogacy (T-968 of
2009, T-127 of 2024) and gender identity (T-033 of 2022) were decided by it,
and each time it then EXHORTED Congress to legislate. docs/colombia-scope.md,
"The Constitutional Court".

THE SOURCE. datos.gov.co `fbtr-7k2r` (attribution: Corte Constitucional),
Socrata, keyless: every judgment carrying an exhortation, one row each, with
the order's text and a link to the judgment's HTML in /relatoria/ (which
robots.txt allows). 203 rows on 10 October 2026, newest SU-313/26 of 23
September 2026. The whole file is one request, read whole every week;
SoQL orders it newest first.

CLASSIFIED ON THE EXHORTATION'S OWN TEXT, the Court's order to the
legislature: never the judgment, which cites every precedent it leans on.
Key: the judgment's number ('C-055/22'). Kind 'exhortation'.

THE PRESS RELEASES (comunicados) ARE NOT READ, AND WHY. The Court's site is
an Angular application: its communiqué list comes from an API that wants a
key embedded in the site's own code (`X-APIWEB-KEY`; /API/ is also
disallowed in robots.txt). Using a key found in a site's code is against
our rules, so that list is out. The PDFs themselves sit under /comunicados/
(allowed), but their names carry the sitting dates in prose
("comunicado-28-septiembre-9-y-10-de-2026.pdf"), so they cannot be found
without the list, and guessing addresses is not reading a source. Recorded
as a gap in docs/colombia-scope.md; the route is to ask the Court for the
list as open data (a request from Chris, not from Claude).

RULINGS BY THE LAW CHALLENGED (13 December 2026). The Court's site answers our client with its Azure gateway's
403, so its rulings' texts can't be read. datos.gov.co carries two more of its files: every judgment
(`v2k4-2t8s`: number, date, case number, no subject) and every constitutional challenge filed (`4akn-42rj`: the
case number and its `asunto`, the law challenged, "LEY 133 DE 1994"). Joined on the case number (D-), each
constitutional ruling (C-, SU-) is named with the law it ruled on, and classified on that name with the same
list (laws tagged [CO] in the taxonomy). Kind 'ruling'; an exhortation row already stored is left as it is.
Three requests a week.

ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3: stored what it could
and recorded gaps.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

CC = "co"
FEED = "co-courts"
COURT = "Corte Constitucional"
SOURCE = "datos.gov.co fbtr-7k2r"
URL = ("https://www.datos.gov.co/resource/fbtr-7k2r.json"
       "?$limit=5000&$order=fecha_sentencia%20DESC")


RULINGS_SOURCE = "datos.gov.co v2k4-2t8s + 4akn-42rj"
RULINGS_SINCE = "2024-01-01"
RULINGS_URL = ("https://www.datos.gov.co/resource/v2k4-2t8s.json?$limit=20000&$order=fecha_sentencia%20DESC"
               "&$where=fecha_sentencia%3E%3D%27{0}%27%20AND%20expediente_tipo%3D%27D%27")
CHALLENGES_URL = ("https://www.datos.gov.co/resource/4akn-42rj.json?$limit=50000"
                  "&$where=fecha%3E%3D%27{0}%27%20AND%20expediente_tipo%3D%27D%27")
CHALLENGES_SINCE = "2018-01-01"


def relatoria_url(key):
    """The judgment's public page ('C-353/26' -> .../relatoria/2026/C-353-26.htm)."""
    import re
    m = re.match(r"^([A-Z]+)-(\d+)/(\d{2})$", key or "")
    if not m:
        return None
    return "https://www.corteconstitucional.gov.co/relatoria/20{0}/{1}-{2}-{0}.htm".format(m.group(3), m.group(1),
                                                                                       m.group(2))


def parse_rulings(rulings, challenges):
    """Judgments joined to the challenge they decided -> ruling rows; a judgment whose case number the
    challenges file lacks is left out (nothing to classify it on)."""
    law = {}
    for c in challenges or []:
        n = (c.get("expediente_numero") or "").strip()
        a = courts.flat(c.get("asunto"))
        if n and a:
            law.setdefault(n, a)
    out, seen = [], set()
    for r in rulings or []:
        key = (r.get("sentencia") or "").strip()
        n = (r.get("expediente_numero") or "").strip()
        if not key or key in seen or n not in law:
            continue
        seen.add(key)
        out.append({
            "ruling_key": key, "court": COURT, "kind": "ruling", "case_no": "D-" + n,
            "date": (r.get("fecha_sentencia") or "")[:10] or None,
            # Not the judgment's number in the title: 'C-055/25' would match the taxonomy's 'C-055' (2022).
            "title": courts.clip("Ruling on a challenge to {0}".format(law[n].title()), 300),
            "summary": law[n],
            "decision": None,
            "formation": courts.flat(r.get("sala")) or None,
            "url": relatoria_url(key),
            "source": RULINGS_SOURCE,
        })
    return out


def parse_challenges(challenges, decided):
    """Challenges filed and not yet decided (no judgment on their case number) -> 'challenge' rows, keyed
    'D-<n>'. Classified on the law challenged like the rulings."""
    out = []
    for c in challenges or []:
        n = (c.get("expediente_numero") or "").strip()
        a = courts.flat(c.get("asunto"))
        if not n or not a or n in decided:
            continue
        out.append({"ruling_key": "D-" + n, "court": COURT, "kind": "challenge", "case_no": "D-" + n,
                    "date": (c.get("fecha") or "")[:10] or None,
                    "title": courts.clip("Constitutional challenge to {0}".format(a.title()), 300),
                    "summary": a, "decision": None, "formation": None, "url": None,
                    "source": "datos.gov.co 4akn-42rj"})
    return out


def pull_rulings(conn, client, today, tax, log=print):
    """Returns (read, new, ours, gaps)."""
    try:
        rulings = client.get_json(RULINGS_URL.format(RULINGS_SINCE), FEED, "sentencias")
        challenges = client.get_json(CHALLENGES_URL.format(CHALLENGES_SINCE), FEED, "demandas")
    except (FetchError, ValueError) as exc:
        db.record_gap(conn, FEED, "judgments or challenges file unreadable: {0}".format(str(exc)[:120]), today)
        return 0, 0, 0, 1
    rows = parse_rulings(rulings, challenges)
    decided = {(r.get("expediente_numero") or "").strip() for r in rulings or []}
    # Older judgments are not asked for (RULINGS_SINCE): a challenge filed before then counts as decided.
    rows += [c for c in parse_challenges(challenges, decided) if (c["date"] or "") >= RULINGS_SINCE]
    t = courts.table(CC)
    new = ours = 0
    for row in rows:
        kept = conn.execute("SELECT kind FROM {0} WHERE ruling_key=?".format(t), (row["ruling_key"],)).fetchone()
        if kept and kept[0] == "exhortation":
            continue
        is_new, areas = courts.upsert(conn, CC, row, tax, today)
        new += is_new
        if courts.on_ground(areas):
            ours += 1
            if is_new:
                log("  [court] {0} {1}: {2}".format(row["ruling_key"], areas, row["title"][:90]))
    conn.commit()
    return len(rows), new, ours, 0


def parse(records):
    """Socrata rows -> ruling rows (src/courts.py's shape)."""
    out, seen = [], set()
    for r in records or []:
        key = (r.get("sentencia") or "").strip()
        if not key or key in seen:
            continue
        seen.add(key)
        link = r.get("enlace") or {}
        exhorto = courts.flat(r.get("exhorto"))
        out.append({
            "ruling_key": key, "court": COURT, "kind": "exhortation", "case_no": key,
            "date": (r.get("fecha_sentencia") or "")[:10] or None,
            "title": courts.clip(exhorto, 300),
            "summary": exhorto,
            "decision": None,
            "formation": "Addressed to: {0}".format(courts.flat(r.get("entidad")).title())
            if r.get("entidad") else None,
            "url": link.get("url") if isinstance(link, dict) else None,
            "source": SOURCE,
        })
    return out


def pull(conn, client, today, tax, log=print):
    """Returns (read, new, ours, gaps)."""
    try:
        records = client.get_json(URL, FEED, "exhortos")
    except (FetchError, ValueError) as exc:
        db.record_gap(conn, FEED, "exhortations file unreadable: {0}".format(str(exc)[:120]), today)
        return 0, 0, 0, 1
    rows = parse(records)
    if not rows:
        db.record_gap(conn, FEED, "exhortations file parsed to zero rows; its columns may "
                                  "have changed", today)
        return 0, 0, 0, 1
    new = ours = 0
    for row in rows:
        is_new, areas = courts.upsert(conn, CC, row, tax, today)
        new += is_new
        if courts.on_ground(areas):
            ours += 1
            if is_new:
                log("  [court] {0} {1}: {2}".format(row["ruling_key"], areas, row["title"][:70]))
    conn.commit()
    return len(rows), new, ours, 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--reclassify", action="store_true")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    tax = courts.load_taxonomy(CC)
    conn = db.init_db(db.connect(":memory:" if args.dry_run else args.db))
    if args.reclassify:
        print("co-courts: {0} ruling(s) reclassified".format(courts.reclassify(conn, CC, tax)))
        return 0
    client = HttpClient(raw_dir=args.raw_dir, throttle=1.0)
    read, new, ours, gaps = pull(conn, client, today, tax)
    print("co-courts: {0} exhortation(s) read, {1} new, {2} on our ground{3}.".format(
        read, new, ours, " (dry run, nothing stored)" if args.dry_run else ""))
    read, new, ours, more = pull_rulings(conn, client, today, tax)
    gaps += more
    print("co-courts: {0} constitutional ruling(s) and pending challenge(s) since {1}, named by the law "
          "challenged: {2} new, {3} on our ground.".format(read, RULINGS_SINCE, new, ours))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
