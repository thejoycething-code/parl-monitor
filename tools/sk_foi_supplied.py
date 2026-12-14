#!/usr/bin/env python3
"""Slovakia: members' positions the Kancelária NR SR sends us under the
Freedom of Information Act (zákon 211/2000), loaded as official supplied
votes (14 December 2026).

WHY. Since 20 October 2026 programs may read www.nrsr.sk/opendata/ only
(src/robots_guard.OWNER_SCOPES), and the open data carries each vote's
totals but not who voted how. On 14 December 2026 the Kancelária answered
request KNR-REINF-5875/2026 (our FOI-F-2026-001) with the member-by-member
results of seven November votes, as PDFs saved from its own vote pages, and
refused any automated reading of the website, even slow; expanded open
data with individual votes is planned for Q1 2027. So positions after
20 October come from these answers until then. Nothing is fetched here.

THE FILES. data/sk/foi-supplied/<request>/<voting_id>_<anything>.pdf, one
PDF per vote, the page "Hlasovanie podľa klubov" printed to PDF: meeting,
date and time, vote number, the five counts, then every member as
"[code] Surname, Given" under "Klub <name>" headings, and "Poslanci, ktorí
nie sú členmi poslaneckých klubov" for members of no club. <request> is
the Kancelária's reference with "/" as "-" (KNR-REINF-5875-2026); each
folder's received.txt says which email brought which file. A new answer is
a new folder: commit its PDFs and the weekly loads them.

NEVER GUESSED. A vote is stored only when ALL hold:
  * the file name's voting_id is an open vote in sk_divisions, and the
    PDF's meeting, vote number, date and minute equal the open data's;
  * every printed name is exactly one stored member of that term (accents
    and case folded, nothing looser); a name two members share is settled
    by the club only if that leaves one;
  * no member twice, and every code is one of the page's five;
  * the rows' counts equal the PDF's own five counts, and the for, against,
    abstained and not-voting counts equal the open data's
    (sk_rollcalls.check_totals; the open data's absent count is unreliable).
A file that fails any of these stores nothing and is one gap line naming
the failure. A vote whose positions are already stored is left as it is.

WHAT IT WRITES. sk_votes rows, then sk_divisions.positions_at (today) and
positions_src ('foi:<request as the Kancelária writes it>'), the credit
member_profiles shows. The shared gaps table for failures. ONE WRITER.

    python3 tools/sk_foi_supplied.py [--db PATH] [--dir DIR] [--dry-run]

Exit 0 when every file was stored or already held, 3 when any recorded a
gap (the collector convention).
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, sk_store  # noqa: E402

FEED = "sk-foi-supplied"
DIR = os.path.join(ROOT, "data", "sk", "foi-supplied")
GAPS_EXIT = 3
CODES = tuple(sk_store.POSITIONS)          # Z P ? N 0
NO_CLUB_HEADING = "Poslanci, ktorí nie sú členmi poslaneckých klubov"
_CELL = re.compile(r"\[([ZP?N0])\]\s*([^\[\n]+?)\s*(?=\[[ZP?N0]\]|\n|$)")
_COUNT = {"Z": r"\[Z\]\s*Za hlasovalo\s+(\d+)", "P": r"\[P\]\s*Proti hlasovalo\s+(\d+)",
          "?": r"\[\?\]\s*Zdržalo sa hlasovania\s+(\d+)", "N": r"\[N\]\s*Nehlasovalo\s+(\d+)",
          "0": r"\[0\]\s*Neprítomní\s+(\d+)"}
_FILE = re.compile(r"^(\d+)\D.*\.pdf$|^(\d+)\.pdf$", re.I)


def pdf_text(path):
    import logging
    import pypdf  # the Mac Mini has it (src/amendtext_*.py)
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    reader = pypdf.PdfReader(path)
    return "\n".join((p.extract_text() or "") for p in reader.pages)


def fold(name):
    s = unicodedata.normalize("NFKD", name or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.replace(",", " , ").lower().split())


def parse(text):
    """The page's header and its rows: ({meeting, number, date, minute,
    counts}, [{name, position, club}]). Raises ValueError on a page that
    is not the vote page."""
    head = {}
    m = re.search(r"Schôdza\s+Schôdza č\.\s*(\d+)", text)
    n = re.search(r"Číslo hlasovania\s+(\d+)", text)
    d = re.search(r"Dátum a čas\s+(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})\s+(\d{1,2}):(\d{2})", text)
    if not (m and n and d):
        raise ValueError("not a 'Hlasovanie podľa klubov' page (no meeting, number or date)")
    head["meeting"], head["number"] = int(m.group(1)), int(n.group(1))
    head["date"] = "{0}-{1:02d}-{2:02d}".format(int(d.group(3)), int(d.group(2)), int(d.group(1)))
    head["minute"] = "{0:02d}:{1}".format(int(d.group(4)), d.group(5))
    counts = {}
    for code, pat in _COUNT.items():
        c = re.search(pat, text)
        if not c:
            raise ValueError("count {0} missing".format(code))
        counts[code] = int(c.group(1))
    head["counts"] = counts
    rows, club, started = [], None, False
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("Klub "):
            club, started = line[5:].strip(), True
            continue
        if line.startswith(NO_CLUB_HEADING):
            club, started = None, True
            continue
        if not started:
            continue
        for code, name in _CELL.findall(line):
            rows.append({"name": name.strip(), "position": code, "club": club})
    if not rows:
        raise ValueError("no member rows")
    return head, rows


def member_index(conn, term):
    by_name = {}
    for mp_id, name, club in conn.execute(
            "SELECT mp_id, name, club FROM sk_members WHERE term=?", (term,)):
        by_name.setdefault(fold(name), []).append((mp_id, club))
    return by_name


def positions_for(head, rows, division, members):
    """(positions, None) or (None, reason)."""
    vid = division["voting_id"]
    if head["meeting"] != division["meeting"] or head["number"] != division["number"]:
        return None, "PDF says meeting {0} vote {1}, open data {2} vote {3}".format(
            head["meeting"], head["number"], division["meeting"], division["number"])
    when = division["date"] or ""
    if head["date"] != when[:10] or head["minute"] != when[11:16]:
        return None, "PDF dated {0} {1}, open data {2}".format(head["date"], head["minute"], when)
    out, seen = [], set()
    for r in rows:
        cands = members.get(fold(r["name"]), [])
        if len(cands) > 1:
            cands = [c for c in cands if c[1] == r["club"]]
        if len(cands) != 1:
            return None, "{0!r} is {1} stored members of term {2}".format(
                r["name"], len(cands) or "none of the", division["term"])
        mp_id = cands[0][0]
        if mp_id in seen:
            return None, "member {0} ({1}) listed twice".format(mp_id, r["name"])
        seen.add(mp_id)
        out.append({"mp_id": mp_id, "position": r["position"], "club": r["club"]})
    tally = {c: 0 for c in CODES}
    for p in out:
        tally[p["position"]] += 1
    if tally != head["counts"]:
        return None, "rows {0} != the PDF's own counts {1}".format(tally, head["counts"])
    import sk_rollcalls as skr
    diff = skr.check_totals(out, division)
    if diff:
        return None, "positions disagree with the open data ({0})".format("; ".join(diff))
    return out, None


def source_tag(folder):
    """'KNR-REINF-5875-2026' -> 'foi:KNR-REINF-5875/2026'."""
    ref = re.sub(r"-(\d{4})$", r"/\1", folder)
    return "foi:" + ref


def files(base):
    out = []
    if not os.path.isdir(base):
        return out
    for folder in sorted(os.listdir(base)):
        path = os.path.join(base, folder)
        if not os.path.isdir(path):
            continue
        for name in sorted(os.listdir(path)):
            m = _FILE.match(name)
            if m:
                out.append((folder, int(m.group(1) or m.group(2)), os.path.join(path, name)))
    return out


def run(conn, base, today, dry_run=False, log=print, text_of=pdf_text):
    cols = ("voting_id", "term", "meeting", "number", "date", "agreed", "disagreed",
            "abstained", "not_voting", "absent", "positions_at", "is_secret")
    stats = {"files": 0, "stored": 0, "held": 0, "positions": 0, "gaps": 0}
    indexes = {}

    def gap(detail):
        stats["gaps"] += 1
        log("  [gap] " + detail)
        if not dry_run:
            conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                         (today, FEED, detail))

    for folder, vid, path in files(base):
        stats["files"] += 1
        row = conn.execute("SELECT {0} FROM sk_divisions WHERE voting_id=?".format(", ".join(cols)),
                           (vid,)).fetchone()
        name = os.path.relpath(path, base)
        if row is None:
            gap("{0}: vote {1} is not in the open data yet".format(name, vid))
            continue
        division = dict(zip(cols, row))
        if division["positions_at"]:
            stats["held"] += 1
            continue
        if division["is_secret"]:
            gap("{0}: vote {1} is a secret ballot in the open data".format(name, vid))
            continue
        try:
            head, rows = parse(text_of(path))
        except Exception as exc:  # an unreadable file is a gap, never the run's
            gap("{0}: not read ({1})".format(name, str(exc)[:120]))
            continue
        term = division["term"]
        if term not in indexes:
            indexes[term] = member_index(conn, term)
        positions, why = positions_for(head, rows, division, indexes[term])
        if positions is None:
            gap("{0}: not stored, {1}".format(name, why))
            continue
        stats["stored"] += 1
        stats["positions"] += len(positions)
        if dry_run:
            continue
        for p in positions:
            conn.execute("INSERT OR REPLACE INTO sk_votes (voting_id, mp_id, position, club) "
                         "VALUES (?,?,?,?)", (vid, p["mp_id"], p["position"], p["club"]))
        conn.execute("UPDATE sk_divisions SET positions_at=?, positions_src=? "
                     "WHERE voting_id=? AND positions_at IS NULL", (today, source_tag(folder), vid))
    if not dry_run:
        conn.commit()
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dir", default=DIR)
    ap.add_argument("--date")
    ap.add_argument("--dry-run", action="store_true", help="check and report; write nothing")
    args = ap.parse_args(argv)
    today = args.date or datetime.date.today().isoformat()
    conn = sk_store.ensure_schema(db.init_db(db.connect(args.db)))
    stats = run(conn, args.dir, today, dry_run=args.dry_run)
    conn.close()
    print("sk-foi-supplied: {files} file(s), {stored} vote(s) stored ({positions} positions), "
          "{held} already held; {gaps} gap(s)".format(**stats))
    return GAPS_EXIT if stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
