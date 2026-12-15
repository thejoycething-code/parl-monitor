#!/usr/bin/env python3
"""Switzerland: the Federal Supreme Court's leading decisions (BGE) since 2010,
from entscheidsuche.ch, into ch_rulings (15 December 2026).

    python3 tools/ch_bge_backfill.py                          # 2010 to the daily lists' start
    python3 tools/ch_bge_backfill.py --since 2019-01-01 --until 2019-12-31 --dry-run
    python3 tools/ch_bge_backfill.py --budget-seconds 3000

WHY. ch_rulings is fed by the Court's daily "neu aufgenommene Entscheide" lists
(src/court_sources/ch.py), which began on 26 May 2025: the store held no Swiss
ruling before that. The full run of judgments (about 13,000 a year) carries no
subject in machine-readable form, but the leading decisions do: each BGE comes
with its Regeste (headnote) in German, French and Italian, about 170 to 290 a
year, and these are the rulings that set the law.

THE SOURCE. entscheidsuche.ch, the Swiss court-decision archive run by an
association of Swiss lawyers, mirrors every BGE as a small JSON record
(docs/CH_BGE/<name>.json, about 2 KB) beside its HTML. robots.txt allows /docs/
(it disallows /hidden and /archiv, never fetched). One request for the folder's
index (about 9 MB), then one per decision in the window, 1 s apart.

WHAT IS STORED. One row per decision under the Court's docket number
('ch:1B_146/2019', the daily lists' key, so a decision both sources hold is one
row), title "BGE 145 I 318: <the Regeste's first sentence>", summary the
Regeste (German, else French, else Italian), formation "BGE (Leitentscheid)",
url the archive's HTML copy. Classification is src/courts.upsert's, over the
German and French lists of the Swiss edition. A record that cannot be read is
a gap line, never a silent skip.

ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3 when something was stored
with gaps.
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

from src import courts, db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

CC = "ch"
FEED = "ch-bge"
COURT = "Bundesgericht"
SOURCE = "entscheidsuche.ch (BGE)"
BASE = "https://entscheidsuche.ch/docs/CH_BGE/"
FILE = re.compile(r'href="(CH_BGE_[^"/]+_(\d{4}-\d{2}-\d{2})\.json)"')
DOCKET = re.compile(r"^\d+[A-Z]_\d+/\d{4}$")
# The daily lists start here; later decisions are theirs.
DAILY_FROM = "2025-05-26"


def listing(page, since, until):
    """[(file, date)] of the index's records dated in [since, until], newest first."""
    seen = {}
    for name, date in FILE.findall(page or ""):
        # CH_BGE_012 is the European Court of Human Rights' judgments on
        # Switzerland, not the Federal Court's: not read here.
        if name.startswith("CH_BGE_012_"):
            continue
        if since <= date <= until:
            seen[name] = date
    return sorted(seen.items(), key=lambda x: (x[1], x[0]), reverse=True)


def _text(parts, lang):
    for p in parts or []:
        if lang in (p.get("Sprachen") or []) and p.get("Text"):
            return p["Text"]
    return None


def regeste(record):
    """(text, language) of the headnote, German first."""
    for lang in ("de", "fr", "it"):
        t = _text(record.get("Abstract"), lang)
        if t:
            t = re.sub(r"<[^>]+>", " ", t)
            t = re.sub(r"^\s*(Regeste|Regesto)\b\s*", "", t)
            return re.sub(r"\s+", " ", t).strip(), lang
    return None, None


def row_of(record, name):
    """The ch_rulings row for one BGE record, or None when it has no date."""
    nums = [str(n) for n in record.get("Num") or []]
    bge = next((n for n in nums if n.startswith("BGE ")), None)
    docket = next((n for n in nums if DOCKET.match(n)), None)
    date = record.get("Datum")
    if not date or not (bge or docket):
        return None
    text, _lang = regeste(record)
    # The Regeste opens with the articles applied ("Art. 10 Abs. 2 BV ..."), so
    # it is cut by length at a word, not at its first full stop.
    first = (text[:200].rsplit(" ", 1)[0] + " ...") if text and len(text) > 200 else (text or "")
    label = bge or docket
    return {
        "ruling_key": "ch:" + (docket or label),
        "court": COURT,
        "kind": "ruling",
        "case_no": docket or label,
        "date": date[:10],
        "title": "{0}: {1}".format(label, first) if first else label,
        "summary": text,
        "decision": None,
        "formation": "BGE (Leitentscheid)" + (" " + bge if bge and docket else ""),
        "url": BASE + name.replace(".json", ".html"),
        "source": SOURCE,
    }


def run(conn, client, since, until, today, budget=None, dry_run=False, log=print, sleep=time.sleep):
    started = time.time()
    gaps = []
    try:
        page = client.get_bytes(BASE, FEED, "index", archive=False).decode("utf-8", "replace")
    except FetchError as exc:
        gaps.append("the BGE index was unreadable: {0}".format(str(exc)[:120]))
        return 0, 0, 0, gaps
    files = listing(page, since, until)
    tax = courts.load_taxonomy(CC)
    read = stored = ours = 0
    for name, _date in files:
        if budget and time.time() - started > budget:
            gaps.append("budget spent with {0} of {1} decisions read; a re-run resumes "
                        "(held decisions are skipped)".format(read, len(files)))
            break
        url = BASE + name
        held = conn.execute("SELECT 1 FROM ch_rulings WHERE url = ? AND source = ?",
                            (url.replace(".json", ".html"), SOURCE)).fetchone()
        if held:
            continue
        try:
            record = json.loads(client.get_bytes(url, FEED, name, archive=False).decode("utf-8"))
        except (FetchError, ValueError) as exc:
            gaps.append("{0} unreadable: {1}".format(name, str(exc)[:100]))
            continue
        read += 1
        row = row_of(record, name)
        if not row:
            gaps.append("{0}: no date or number".format(name))
            continue
        if dry_run:
            areas = courts.classify(tax, row["title"], row["summary"])[0]
        else:
            _new, areas = courts.upsert(conn, CC, row, tax, today)
            stored += 1
            if stored % 50 == 0:
                conn.commit()
        if areas:
            ours += 1
            log("  [{0}] {1} {2}".format(",".join(map(str, areas)), row["date"], row["title"][:90]))
        sleep(1.0)
    if not dry_run:
        for g in gaps:
            conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                         (today, "ch-courts", g))
        conn.commit()
    log("ch-bge: {0} leading decision(s) listed {1} to {2}, {3} read, {4} stored, "
        "{5} on our ground, {6} gap(s).".format(len(files), since, until, read, stored, ours, len(gaps)))
    return read, stored, ours, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--since", default="2010-01-01")
    ap.add_argument("--until", default=(datetime.date.fromisoformat(DAILY_FROM)
                                        - datetime.timedelta(days=1)).isoformat())
    ap.add_argument("--budget-seconds", type=int, default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=1.0, max_retries=1)
    _read, _stored, _ours, gaps = run(conn, client, args.since, args.until,
                                      datetime.date.today().isoformat(),
                                      budget=args.budget_seconds, dry_run=args.dry_run)
    for g in gaps[:20]:
        print("  [gap] " + g)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
