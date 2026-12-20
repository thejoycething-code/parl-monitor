#!/usr/bin/env python3
"""Mexico's Supreme Court press releases, every year the list holds (20
December 2026, thread "Close and merge more data gaps").

mx_rulings held only releases first seen since October 2026: the weekly read
(src/court_sources/mx.py) walks the current year's list two pages deep. The
same list with the year filter at "All",

    https://www.scjn.gob.mx/multimedia/comunicados?field_c9s_fecha_de_publicacion_value=All&page=<n>

runs about 426 pages of ten back to 2013, newest first. Releases before about
2017 are printed in capitals ("COMUNICADO 131", "INVALIDA SCJN ARTÍCULO 373
DEL CÓDIGO PENAL DEL ESTADO DE VERACRUZ"), and their headlines put the verb
first; later ones often end with the holding's source (": SCJN").

NO DATE, as in the weekly read: the release pages are walled (see mx.py), so
every row is stored with no date and never reaches an edition. The YEAR is
known: release numbers start again at 1 each January, so walking newest
first, a number that jumps up from a low one starts the year before. It goes
into the case number ("Comunicado 131/2013") and the title. The year filter
offers only 2024-2026, which checks the walk (it prints each year's count:
2024 436, 2025 285, 2026 174 on 20 December 2026, matching the filter).
BEFORE 2014 THE WALK IS NOT TRUSTED: the oldest forty-odd pages hold runs
whose numbers and contents disagree (a run the walk puts in 2011 cites
"Facultad de atracción 160/2013"), so releases the walk places before
TRUSTED_FROM keep no year ("Comunicado 072").

Held releases are left as they are. Kinds and classification as the weekly
read: a release reporting the Court deciding is a ruling, anything else a
'press' row, stored and never shown; areas come from the headline.

    python3 tools/mx_scjn_backfill.py [--first-page 0] [--last-page 430] [--dry-run]
"""

from __future__ import annotations

import argparse
import datetime
import html as htmllib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db  # noqa: E402
from src.court_sources import mx  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

CC = "mx"
ALL = ("https://www.scjn.gob.mx/multimedia/comunicados?"
       "field_c9s_fecha_de_publicacion_value=All&page={0}")
ROW = re.compile(r'views-field-title">\s*(Comunicado\s+\d+)\s*</td>\s*<td[^>]*>\s*'
                 r'<a href="([^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
VERB = (r"(?:valida|invalida|inv[aá]lida|resuelve|ampara|confirma|declara|niega|concede|ordena|"
        r"reasume|atrae|ejerce|avala|determina|protege|reconoce|establece|otorga|desecha|"
        r"sobresee|revoca|modifica|garantiza|elimina|precisa|reafirma|define|fija|analiza)")
VERB_FIRST = re.compile(r"^(?:se\s+)?" + VERB + r"\b", re.I)
COURT_VERB = re.compile(r"^(?:la\s+corte|la\s+scjn|scjn|primera\s+sala|segunda\s+sala|el\s+pleno"
                        r"(?:\s+de\s+la\s+(?:corte|scjn))?)(?:\s+de\s+la\s+scjn)?\s+" + VERB + r"\b",
                        re.I)
HOLDING = re.compile(r":\s*(?:SCJN|Primera Sala|Segunda Sala|La Corte|Suprema Corte)\.?\s*$", re.I)
JUMP = 50
TRUSTED_FROM = 2014


def headline_of(raw):
    text = htmllib.unescape(re.sub(r"<[^>]+>", " ", raw)).replace("\u200b", "")
    return re.sub(r"\s+", " ", text).strip()


def kind_of(headline):
    if (mx.RULING.search(headline) or VERB_FIRST.search(headline) or COURT_VERB.search(headline)
            or HOLDING.search(headline)):
        return "ruling"
    return "press"


def parse(page_html):
    """[(number, release id, url, headline)] in list order."""
    out = []
    for num, href, raw in ROW.findall(page_html or ""):
        rid = re.search(r"id=(\d+)", href)
        if not rid:
            continue
        out.append((int(num.split()[-1]), rid.group(1), htmllib.unescape(href), headline_of(raw)))
    return out


class YearWalk:
    """Gives each release its year: numbers fall through a year, newest
    first, and jump up when the walk crosses into the year before."""

    def __init__(self, year):
        self.year, self.last = year, None

    def year_of(self, number):
        if self.last is not None and number > self.last + JUMP:
            self.year -= 1
        self.last = number
        return self.year


def row_of(number, rid, url, headline, year):
    num = ("Comunicado {0:03d}/{1}".format(number, year) if year >= TRUSTED_FROM
           else "Comunicado {0:03d}".format(number))
    return {"ruling_key": "mx:" + rid, "court": mx.COURT, "kind": kind_of(headline),
            "case_no": num, "date": None, "title": "{0}: {1}".format(num, headline),
            "summary": headline, "decision": None, "formation": None, "url": url,
            "source": mx.SOURCE}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--first-page", type=int, default=0)
    ap.add_argument("--last-page", type=int, default=430)
    ap.add_argument("--pause", type=float, default=2.0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    tax = courts.load_taxonomy(CC)
    conn = db.init_db(db.connect(":memory:" if args.dry_run else args.db))
    client = HttpClient(raw_dir=args.raw_dir, throttle=args.pause, max_retries=2)
    walk = YearWalk(int(today[:4]))
    per_year, new, ours, gaps, pages = {}, 0, 0, [], 0
    for page in range(args.first_page, args.last_page + 1):
        try:
            text = client.get_text(ALL.format(page), "mx-courts", "comunicados-all-{0}".format(page),
                                   archive=False)
        except FetchError as exc:
            gaps.append("page {0}: {1}".format(page, str(exc)[:140]))
            if len(gaps) >= 3:
                break
            continue
        got = parse(text)
        if not got:
            break
        pages += 1
        for number, rid, url, headline in got:
            year = walk.year_of(number)
            per_year[year] = per_year.get(year, 0) + 1
            key = "mx:" + rid
            if conn.execute("SELECT 1 FROM mx_rulings WHERE ruling_key=?", (key,)).fetchone():
                continue
            fresh, areas = courts.upsert(conn, CC, row_of(number, rid, url, headline, year), tax,
                                         today)
            new += fresh
            ours += bool(courts.on_ground(json.dumps(areas)))
        conn.commit()
        if page % 25 == 0:
            print("  page {0}: year {1}, {2} new so far".format(page, walk.year, new), flush=True)
    for g in gaps:
        conn.execute("INSERT INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                     (today, "mx-courts", "comunicados backfill " + g))
    conn.commit()
    print("mx-scjn backfill: {0} page(s), {1} new release(s), {2} on our ground; per year {3}{4}"
          .format(pages, new, ours, dict(sorted(per_year.items())),
                  " (dry run, nothing stored)" if args.dry_run else ""))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
