#!/usr/bin/env python3
"""Peru: the single-chamber Congress's plenary votes, 2006-2026, from the
Relatoría's scanned 'Asistencias y votaciones' records on SICR, read with
Tesseract on the Mac Mini (9 December 2026). A history backfill: run by
jobs/pe-votes-backfill.sh through tools/mini_run.sh, never on a schedule.

    python3 tools/pe_sicr_votes.py --period 2021           # the 2021-2026 Congress
    python3 tools/pe_sicr_votes.py --period 2016 --workers 4 --budget-seconds 18000
    python3 tools/pe_sicr_votes.py --list                  # count the files, read none

THE SOURCE. One Lotus Notes view lists every session's record since 2006,
by Congress (https://www2.congreso.gob.pe/Sicr/RelatAgenda/PlenoComiPerm2011
2016.nsf/new_asistenciavotacion?OpenForm&ExpandView&Seq=1, 507 KB, asked
live 9 December 2026: 341 files for 2021-2026, 23 July 2021 to 24 June 2026;
296 for 2016-2021). Each file is a Lexmark scan, 3.7 to 20 MB, a page a
record. Read once, NOT archived (the URL is the provenance; 5 to 8 GB in
all); pe_vote_files remembers it.

THE READING (src/pe_sicr.py): Tesseract's word boxes cut each line into its
three cells. THE GUARD: a vote's positions are stored only when every cell
was read and they add up to the printed totals; otherwise the record keeps
its totals and subject with counts_match = 0 and no positions, and a gap
says so. Attendance records are read for the guard's statistics only.

KEYS: 'congreso/<record id>' as printed at the foot ('26133-38300-06664'),
else 'congreso/sicr-<date>-<HHMM>-p<page>' when the id is not legible. The
2026 chambers' votes (tools/pe_rollcalls.py) are 'senado/...' and
'diputados/...'; nothing here touches them.

MEMBERS: a name is linked only when it matches exactly one stored member
(pe_members: the 2026 chambers, so re-elected congresistas link); every
other name is stored as printed with no member_key, and listed once per run
as a gap. Never guessed.

Exit codes: 0 clean; 3 stored what it could and recorded gaps; else nothing
worth publishing.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import html
import os
import re
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, ocr, pe_nominal, pe_shapes, pe_sicr, pe_store, pe_under  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402
import pe_rollcalls as rc  # noqa: E402
import pe_congress_roster as roster  # noqa: E402

FEED = "pe-sicr-votes"
CHAMBER = "congreso"
LANG = "spa"
ROTATIONS = (270, 90)   # a page read as nothing is tried turned, 270 first (the 2022 scans)
PASSES = ((0, 6), (4900, 6), (3300, 4))   # (min_width, psm) of the readings after the first
ROW_TIMES = (3, 4)       # and a line by itself, when the crops do not settle it either
CROP_TIMES = (2, 3)      # the crops read when the page's readings do not add up
MIN_WIDTH = 3300   # 1653 px scans read best upscaled 2x (sips); 4960 px ones as they are
BASE = "https://www2.congreso.gob.pe/Sicr/RelatAgenda/PlenoComiPerm20112016.nsf/"
LIST_URL = BASE + "new_asistenciavotacion?OpenForm&ExpandView&Seq=1"
PERIODS = (2021, 2016, 2011, 2006)
THROTTLE_S = 2.0
FILE_TIMEOUT_S = 300
# When the reader last learned something (UTC). A redo reads again only files
# last read before it, so it comes to an end: what this reader could not read
# it will not read the second time. Move it on with every reader fix. (read_at
# was a bare date to 13 December 2026, which sorts before any time of that day.)
# (15 December 2026: once more for the marks told by shape and under the stamp,
# and for the seal's ink read as a 131st member.)
READER_SINCE = "2026-12-15T20:50"
EMPTY_SINCE = "2026-12-13T08:08"        # and a file no vote was read from: attendance alone, nearly always
# The virtual sessions' files are read again once whatever they hold: until then
# a sheet scanned crooked was passed over with nothing said (four of the eleven
# votes of 2 December 2020).
VIRTUAL = ("2020-04-01", "2021-03-01")
VIRTUAL_SINCE = "2026-12-13T10:30"
# The same sessions' files with a vote still untrusted, once more: the sheets of
# May 2020 (group before number, a wider results' box, a pen across the marks;
# on the 7th, each vote over two pages).
VIRTUAL_READER = "2026-12-15T20:20"
# And the typewriter forms' files with one, for the lines read alone (read_rows).
TYPED = ("2011-01-01", "2020-04-01")
TYPED_READER = "2026-12-15T20:25"
# 2011 from July: marks told by shape (src/pe_shapes.py); 2018 again: 26 September's form prints 'CO' and 'FA' (15 December 2026).
SHORT = ("2018-01-01", "2019-01-01")
SHORT_READER = "2026-12-15T20:25"
SHAPED = ("2011-08-01", "2012-01-01")
SHAPED_READER = "2026-12-15T06:30"
# The ruled sheets' words and totals (src/pe_nominal.py), 17 February 2026 the first.
RULED = ("2026-01-01", "2026-07-27")
RULED_READER = "2026-12-15T20:20"
# Two or more marks under the stamp (src/pe_under.py).
STAMPED = ("2025-01-01", "2026-01-01")
STAMPED_READER = "2026-12-15T20:15"


def list_files(page):
    """[{period, date, title, url}] from the expanded view, in page order
    (newest first within each Congress)."""
    out, period = [], None
    pos = 0
    marks = [(m.start(), "p", m) for m in re.finditer(r"Periodo Parlamentario (\d{4}) - (\d{4})", page)]
    marks += [(m.start(), "f", m) for m in re.finditer(
        r">(\d{2})/(\d{2})/(\d{4})<.{0,400}?openWindow\('([^']+)'\)[^>]*>(?:<[^>]+>)*([^<]*)", page, re.S)]
    for pos, kind, m in sorted(marks, key=lambda x: x[0]):
        if kind == "p":
            period = int(m.group(1))
            continue
        if period is None:
            continue
        mm, dd, yy, path, title = m.groups()
        out.append({"period": period, "date": "{0}-{1}-{2}".format(yy, mm, dd),
                    "title": html.unescape(title).strip(),
                    # 'Asistencia_y_votación_sesión_24_6_2026.pdf': the path as UTF-8 %-escapes
                    "url": BASE + urllib.parse.quote(html.unescape(path), safe="/$")})
    return out


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M")


def file_done(conn, url, redo_untrusted=False):
    """True for a file read before; with redo_untrusted, not when any of its
    votes is still untrusted, or none was read from it (a reader that has
    learned to read more) and the reader has changed since (READER_SINCE)."""
    row = conn.execute("SELECT read_at, divisions, uploaded FROM pe_vote_files WHERE url=?", (url,)).fetchone()
    if not (row and row[0]):
        return False
    if redo_untrusted:
        if VIRTUAL[0] <= (row[2] or "") < VIRTUAL[1] and row[0] < VIRTUAL_SINCE:
            return False
        since = next((when for (a, b), when in (
            (VIRTUAL, VIRTUAL_READER), (SHORT, SHORT_READER),
            (SHAPED, SHAPED_READER), (RULED, RULED_READER), (STAMPED, STAMPED_READER),
            (TYPED, TYPED_READER))
                      if a <= (row[2] or "") < b), READER_SINCE)
        if row[0] >= (since if row[1] else max(EMPTY_SINCE, VIRTUAL_READER if since == VIRTUAL_READER else "")):
            return True         # this reader has had its turn
        if not row[1]:
            return False        # no vote read from it at all: the sideways scans (10 December 2026)
        return not conn.execute("SELECT 1 FROM pe_divisions WHERE source_url=? AND counts_match=0 "
                                "LIMIT 1", (url,)).fetchone()
    return True


def read_page(data, name):
    """One page image's record, or None. A vote that does not add up is read
    again at other sizes and the readings put together (pe_sicr.combine): the
    same guard decides (11 December 2026)."""
    tsv = ocr.image_tsv(data, name, LANG, min_width=MIN_WIDTH) or ""
    rec = pe_sicr.parse_page(tsv)
    if rec is None:
        return (pe_nominal.parse(data, name) or {"kind": "lost"}) if pe_nominal.is_nominal(tsv) else None
    if rec["kind"] != "vote" or pe_sicr.adds_up(rec):
        return rec
    reads, seen = [rec], {tsv}
    for width, psm in PASSES:
        tsv = ocr.image_tsv(data, name, LANG, psm=psm, min_width=width) or ""
        again = None if tsv in seen else pe_sicr.parse_page(tsv)
        seen.add(tsv)
        if again is None or again["kind"] != "vote":
            continue
        reads.append(again)
        for got in (again, pe_sicr.combine(reads)):
            if pe_sicr.adds_up(got):
                return got
    for got in [pe_sicr.combine(reads)] + reads:
        if pe_sicr.infer_one(got):
            return got
    whole = pe_sicr.combine(reads)
    for got in [whole] + reads:
        got = pe_under.settle(data, name, got)          # two or more marks under the stamp
        if got:
            return got
    totals, marks = read_crops(data, name, whole)
    got = pe_sicr.settle(reads, totals, marks)
    if got is None:
        full, more = read_rows(data, name, whole, totals)
        if more:
            # A line read alone outweighs the same line in the whole page's
            # passes, so those count once, put together (full); their totals
            # still count as readings.
            got = pe_sicr.settle([full], totals + [r["totals"] for r in reads], marks + more)
        if got is None:
            got = pe_shapes.settle(data, name, full, totals + [r["totals"] for r in reads], marks + more) or pe_under.settle(data, name, full)
    return got or rec


FEW = 20                # a category read line by line when it has too many
ROWS_AT_MOST = 45       # more than a third of a page unread is no page to mend


def read_rows(data, name, rec, totals=()):
    """(the record with the rows it lacked, marks) for pe_sicr.settle: every
    member's line without a mark, every one in a category that has more members
    than its printed number (a mark misread: 'sus' for 'aus'), and every line missing between two of a
    column, cut out and read alone at two sizes (14 December 2026: the rough
    typewriter scans of late 2011, where a mark goes unread even in its
    column's crop). A line below a column's last is never looked for: that is
    where the seal stands."""
    have = pe_sicr.tally(rec)
    printed = [rec["totals"]] + list(totals)
    over = {k for k, n in have.items() if n <= FEW and not any((t.get(k) or 0) >= n for t in printed)}
    want = [(c["at"][0], c["at"][1], i) for i, c in enumerate(rec["cells"])
            if c.get("at") and (not c["position"] or not c["name_raw"] or c["position"] in over)]
    want += [(k, y, None) for k, y in pe_sicr.missing_rows(rec["cells"])]
    want = [w for w in want if rec["marks_x"][w[0]] is not None]
    if not want or len(want) > ROWS_AT_MOST:
        return rec, []
    # each line whole, for its name and its mark, then its mark alone
    ways = [(0.275, 0.335, times) for times in ROW_TIMES] + [(0.006, 0.05, times) for times in ROW_TIMES]
    boxes = [(max(0.0, rec["marks_x"][k] - back), y - 0.006, wide, 0.02, times)
             for back, wide, times in ways for k, y, _ in want]
    cells, marks, at = list(rec["cells"]), [{} for _ in ways], {}
    for n, (box, (image, scale)) in enumerate(zip(boxes, ocr.cropped(data, boxes, name))):
        way, (k, y, i) = n // len(want), want[n % len(want)]
        tsv = ocr.image_tsv(image, "row.png", LANG, psm=7) if image else None
        cell = pe_sicr.row_cell(tsv, scale, box[0], rec["marks_x"][k]) if tsv else None
        if cell and i is None and way < len(ROW_TIMES) and (k, y) not in at and "," in (cell["name_raw"] or ""):
            at[(k, y)] = len(cells)
            cells.append(dict(cell, position=None, at=(k, y)))
        i = at.get((k, y)) if i is None else i
        if cell and cell["position"] and i is not None:
            marks[way][i] = cell["position"]
    return dict(rec, cells=cells), [m for m in marks if m]


def read_crops(data, name, rec):
    """(totals, marks) for pe_sicr.settle: the results table and each column of
    marks cut out and read on their own, at two sizes."""
    ys = sorted(c["at"][1] for c in rec["cells"] if c.get("at"))
    if rec.get("totals_y") is None or len(ys) < 60:
        return [], []
    boxes, what = [], []
    for times in CROP_TIMES:
        boxes.append((0.0, rec["totals_y"] - 0.01, pe_sicr.TOTAL_X[1] + 0.015, 0.36, times))
        what.append(None)
        for k, x in enumerate(rec["marks_x"]):
            if x is not None:
                boxes.append((x - 0.008, ys[0] - 0.012, 0.056, ys[-1] - ys[0] + 0.036, times))
                what.append(k)
    totals, marks = [], []
    for box, k, (image, scale) in zip(boxes, what, ocr.cropped(data, boxes, name)):
        tsv = ocr.image_tsv(image, "crop.png", LANG) if image else None
        if not tsv:
            continue
        if k is None:
            totals.append(pe_sicr.read_totals(pe_sicr.read_tsv(tsv)[1], scale, pe_sicr.TOTALS))
        else:
            marks.append(pe_sicr.crop_marks(tsv, scale, box[0], box[1], k, rec["cells"]))
    return totals, marks


def read_pdf(raw, workers=4):
    """[(page, record dict or None)] for one scan, pages OCR'd in parallel."""
    pages = ocr.page_images(raw, max_pages=200)

    def one(item):
        n, imgs = item
        if not imgs:
            return n, None
        name, data = max(imgs, key=lambda x: len(x[1]))
        rec = read_page(data, name)
        if rec is None:
            # A page scanned on its side (2022-2023): turned and read again.
            for deg in ROTATIONS:
                turned = ocr.rotated(data, name, deg)
                if turned:
                    rec = read_page(turned, "turned.png")
                if rec is not None:
                    break
        return n, rec
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        return join_halves(sorted(pool.map(one, pages), key=lambda x: x[0]))


def join_halves(pages):
    """The pages with each vote printed over two (7 May 2020) as one record at
    the first; a half without its other is a sheet lost."""
    out, i = [], 0
    while i < len(pages):
        n, rec = pages[i]
        if rec and rec["kind"] == "half":
            after = pages[i + 1][1] if i + 1 < len(pages) else None
            whole = pe_nominal.joined(rec, after) if after and after["kind"] == "half" else None
            out.append((n, whole or {"kind": "lost"}))
            if whole:
                out.append((pages[i + 1][0], None))
                i += 1
        else:
            out.append((n, rec))
        i += 1
    return out


def member_index(conn, period=None):
    """The period's Congress members (tools/pe_congress_roster.py) when it has a
    roster; otherwise every stored member, either chamber. [(key, surname, given, bancada)].
    A file period that holds two Congresses (2016: the 2016 and 2020 ones) gets
    a function of the vote's date: the roster of the Congress then sitting,
    empty (nothing linked; --relink later) before its roster is stored."""
    if period in roster.SICR_SPLIT:
        rosters = {p: roster.roster_index(conn, p) for p in roster.SICR_SPLIT[period]}
        return lambda date: rosters.get(roster.period_of(date, roster.SICR_SPLIT[period])) or []
    if period in roster.PERIODS:
        got = roster.roster_index(conn, period)
        if got:
            return got
    out = []
    for key, name, bancada in conn.execute("SELECT member_key, name, bancada FROM pe_members"):
        s, g = rc._surname_given(name or "")
        out.append((key, s, g, bancada))
    return out


def division_key(rec, page):
    if rec.get("record"):
        return "{0}/{1}".format(CHAMBER, rec["record"])
    return "{0}/sicr-{1}-{2}-p{3}".format(CHAMBER, rec.get("date") or "nodate",
                                          (rec.get("time") or "0000").replace(":", ""), page)


def settle_dates(day, sheets):
    """The dates of one file's sheets [(date, time)], a misread one put right.
    A sitting prints its own day, or the next once it runs past midnight; 22
    sheets to 14 December 2026 had a digit of it misread ('2076-02-17' in the
    sitting of 17 February 2026, '2011-19-13'). Such a date is off the sitting's
    by one digit and by more than two days, and the sitting's own day takes its
    place only when another sheet prints that day, or when the date printed is
    none at all or of another year. A sheet timed before the day's first one is
    of the next day, where another sheet prints that."""
    def parsed(text):
        try:
            return datetime.date(*map(int, text.split("-")))
        except (AttributeError, TypeError, ValueError):
            return None

    def one_off(a, b):
        return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1
    first = parsed(day)
    if first is None:
        return [d for d, _ in sheets]
    after = (first + datetime.timedelta(days=1)).isoformat()
    printed = {d for d, _ in sheets}
    starts = [t for d, t in sheets if d == day and t]
    out = []
    for d, t in sheets:
        got = parsed(d)
        if not d or (got and 0 <= (got - first).days <= 2):
            out.append(d)
            continue
        want = after if after in printed and t and starts and t < min(starts) else day
        sure = want in printed or got is None or got.year != first.year
        out.append(want if sure and one_off(d, want) else d)
    return out


def mend_dates(conn):
    """settle_dates for what was stored before 14 December 2026. The key keeps
    the date as first read: it is only a name. How many."""
    mended = 0
    for url, day in conn.execute("SELECT url, uploaded FROM pe_vote_files WHERE chamber=? AND uploaded "
                                 "IS NOT NULL", (CHAMBER,)).fetchall():
        rows = conn.execute("SELECT division_key, date, time FROM pe_divisions WHERE source_url=? "
                            "AND chamber=? ORDER BY division_key", (url, CHAMBER)).fetchall()
        for (key, date, _), want in zip(rows, settle_dates(day, [(r[1], r[2]) for r in rows])):
            if want != date:
                conn.execute("UPDATE pe_divisions SET date=? WHERE division_key=?", (want, key))
                mended += 1
    return mended


COLUMN_OF = {"yes": "SI", "no": "NO", "abstain": "ABST", "no_answer": "SR", "absent": "AUS"}
MOST = 140      # no Congress of 2006-2026 counted more members


def settled_totals(rec):
    """A trusted record's totals, the one misread ('882' for 88) as its cells
    count it; one a single member out is left as printed."""
    n = pe_sicr.tally(rec)
    return {k: (n.get(k, 0) if v is not None and abs(v - n.get(k, 0)) > 1 else v)
            for k, v in rec["totals"].items()}


def mend_totals(conn):
    """Impossible totals stored for trusted votes before 11 December 2026, as
    their members' positions count them. How many."""
    mended = 0
    for col, code in COLUMN_OF.items():
        for (key,) in conn.execute(
                "SELECT division_key FROM pe_divisions WHERE counts_match=1 AND source_url LIKE ? "
                "AND {0} > ?".format(col), (BASE + "%", MOST)).fetchall():
            n = conn.execute("SELECT COUNT(DISTINCT COALESCE(member_key, name_raw)) FROM pe_votes "
                             "WHERE division_key=? AND (position=? OR (?='SR' AND position='PRES'))",
                             (key, code, code)).fetchone()[0]
            conn.execute("UPDATE pe_divisions SET {0}=? WHERE division_key=?".format(col), (n, key))
            mended += 1
    return mended


def stored_key(conn, rec, key, url, others=(), page=None):
    """The key this vote is already stored under, or its own. The record number
    is read off the scan, so a better reading may print another ('01114-09760'
    then '07114-09760'): 23 votes of 2017 stood twice after the re-read of 13
    December 2026, the old row with totals only. The same sheet, date and minute
    is the same vote, unless that row belongs to another page of this reading
    (others) or both its YES and its NO are different numbers."""
    if conn.execute("SELECT 1 FROM pe_divisions WHERE division_key=?", (key,)).fetchone():
        return key
    if page:                # a key made of the page says which sheet it was, whatever date or hour it read
        same = [k for (k,) in conn.execute(
                    "SELECT division_key FROM pe_divisions WHERE chamber=? AND source_url=? AND division_key "
                    "LIKE ?", (CHAMBER, url, CHAMBER + "/sicr-%-p{0}".format(page))) if k not in others]
        if len(same) == 1:
            return same[0]
    if not (rec.get("date") and rec.get("time")):
        return key
    t = rec["totals"]
    rows = [k for k, yes, no in conn.execute(
                "SELECT division_key, yes, no FROM pe_divisions WHERE chamber=? AND source_url=? AND date=? "
                "AND time=?", (CHAMBER, url, rec["date"], rec["time"]))
            if k not in others and not (None not in (yes, no, t.get("SI"), t.get("NO"))
                                        and yes != t["SI"] and no != t["NO"])]
    return rows[0] if len(rows) == 1 else key


def store_vote(conn, rec, page, url, period, tax, wl, members, today, unmatched, others=()):
    """Store one vote record; (key, trusted)."""
    key = stored_key(conn, rec, division_key(rec, page), url, others, page)
    t = rec["totals"]
    trusted = pe_sicr.adds_up(rec)
    inferred = None
    if not trusted:
        got = pe_sicr.infer_one(rec)
        if got:
            inferred = got[0]
            rec["cells"][got[0]]["position"] = got[1]
            rec["inferred"] = rec["cells"][got[0]]["name_raw"]
            trusted = True
    held = conn.execute("SELECT counts_match FROM pe_divisions WHERE division_key=?", (key,)).fetchone()
    if held and held[0] and not trusted:
        return key, True        # a re-read never undoes a record that added up before
    if trusted:
        t = rec["totals"] = settled_totals(rec)
    if rec.get("three"):
        t = dict(t, AUS=None)       # the sheet prints no count of the absent
    refs = rc.resolve_bills(conn, CHAMBER, rec.get("subject"), period=period)
    own, areas = rc.classify_division(tax, wl, rec, rc._bill_areas(conn, refs))
    on_leave = sum(t.get(k) or 0 for k in ("LO", "LE", "LP")) if t and not rec.get("three") else None
    conn.execute(
        "INSERT INTO pe_divisions (division_key, chamber, date, time, subject, bill_refs, "
        "source_url, provisional, yes, no, abstain, no_answer, absent, on_leave, counts_match, "
        "own_areas, areas, matched_terms, tier, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(division_key) DO UPDATE SET date=COALESCE(pe_divisions.date, excluded.date), "
        "subject=excluded.subject, "
        "bill_refs=excluded.bill_refs, source_url=excluded.source_url, yes=excluded.yes, "
        "no=excluded.no, abstain=excluded.abstain, no_answer=excluded.no_answer, "
        "absent=excluded.absent, on_leave=excluded.on_leave, counts_match=excluded.counts_match, "
        "own_areas=excluded.own_areas, areas=excluded.areas, matched_terms=excluded.matched_terms, "
        "tier=excluded.tier, last_seen=excluded.last_seen",
        (key, CHAMBER, rec.get("date"), rec.get("time"), rec.get("subject"), pe_store.dumps(refs),
         url, 0, t.get("SI"), t.get("NO"), t.get("ABST"), t.get("SR"), t.get("AUS"), on_leave,
         int(trusted), pe_store.dumps(own.issue_areas), pe_store.dumps(areas),
         pe_store.dumps(own.matched_terms), own.tier, today, today))
    if not trusted:
        return key, False
    if held and held[0] and conn.execute("SELECT 1 FROM pe_votes WHERE division_key=? LIMIT 1",
                                         (key,)).fetchone():
        # Its positions are in: a re-read that spells a name another way ('sP
        # AZURÍN LOAYZA') would add that member a second time, as 1,015 votes
        # re-read on 10 December 2026 did.
        return key, True
    if callable(members):
        members = members(rec.get("date"))
    for c in rec["cells"]:
        mkey = roster.resolve(members, c["name_raw"])
        if not mkey:
            unmatched[c["name_raw"]] = unmatched.get(c["name_raw"], 0) + 1
        conn.execute("INSERT OR REPLACE INTO pe_votes (division_key, name_raw, member_key, bancada, "
                     "position, inferred) VALUES (?,?,?,?,?,?)",
                     (key, c["name_raw"], mkey, c["bancada"], c["position"],
                      1 if inferred is not None and c is rec["cells"][inferred] else None))
    return key, True


def run(conn, client, period, today, workers=4, budget_s=None, max_files=None, log=print,
        redo_untrusted=False, oldest_first=False, year=None):
    """{'files', 'votes', 'trusted', 'untrusted', 'attendance', 'attendance_ok'}, gaps, finished."""
    t0 = time.monotonic()
    page = client.get_text(LIST_URL, FEED, "sicr-list", archive=False, timeout=120)
    files = [f for f in list_files(page) if f["period"] == period]
    if not files:
        db.record_gap(conn, FEED, "SICR lists no record for the {0} Congress".format(period), today)
        return {}, 1, True
    tax, wl = rc.load_taxonomy(), rc.empty_watchlist()
    members = member_index(conn, period)
    # Votes stored before 10 December 2026 with their header unread have no
    # date; the file they came from carries the session's.
    dated = conn.execute(
        "UPDATE pe_divisions SET date = (SELECT f.uploaded FROM pe_vote_files f WHERE f.url = "
        "pe_divisions.source_url) WHERE date IS NULL AND source_url IN (SELECT url FROM pe_vote_files "
        "WHERE uploaded IS NOT NULL)").rowcount
    if dated:
        log("  {0} vote(s) with an unread header dated from their file".format(dated))
    mended = mend_totals(conn)
    if mended:
        log("  {0} impossible total(s) set to what the members' positions count".format(mended))
    mended = mend_dates(conn)
    if mended:
        log("  {0} misread date(s) set to the sitting's".format(mended))
    stats = dict(files=0, votes=0, trusted=0, untrusted=0, attendance=0, attendance_ok=0, pages=0)
    gaps, unmatched = 0, {}
    todo = [f for f in files if not file_done(conn, f["url"], redo_untrusted)]
    if year:
        todo = [f for f in todo if f["date"].startswith("{0}-".format(year))]
    if oldest_first:
        todo.reverse()
    log("pe-sicr-votes {0}: {1} file(s) listed, {2} to read".format(period, len(files), len(todo)))
    finished = True
    for f in todo:
        if max_files is not None and stats["files"] >= max_files:
            finished = False
            break
        if budget_s and time.monotonic() - t0 > budget_s:
            log("  time budget ({0:.0f} s) reached; the rest drains on later runs".format(budget_s))
            finished = False
            break
        try:
            raw = client.get_bytes(f["url"], FEED, "sicr-" + f["date"], archive=False,
                                   timeout=FILE_TIMEOUT_S)
        except FetchError as exc:
            gaps += 1
            db.record_gap(conn, FEED, "{0} record unreadable: {1} ({2})".format(
                f["date"], f["url"], str(exc)[:80]), today)
            continue
        if not raw[:5].startswith(b"%PDF"):
            gaps += 1
            db.record_gap(conn, FEED, "{0}: not a PDF: {1}".format(f["date"], f["url"]), today)
            continue
        pages = read_pdf(raw, workers)
        lost = [n for n, rec in pages if rec and rec["kind"] == "lost"]
        pages = [(n, None if n in lost else rec) for n, rec in pages]
        if lost:
            gaps += 1
            db.record_gap(conn, FEED, "{0}: {1} vote sheet(s) whose table could not be found, not stored: "
                          "page {2} ({3})".format(f["date"], len(lost), ", ".join(map(str, lost)), f["url"]),
                          today)
        n_div = untrusted = 0
        inferred = []
        dated = [rec for _, rec in pages if rec]
        for rec, date in zip(dated, settle_dates(f["date"], [(r.get("date"), r.get("time")) for r in dated])):
            rec["date"] = date
        keys = {}           # every page's own, before any is stored
        for n, rec in pages:
            if rec and rec["kind"] != "attendance":
                if not rec.get("date"):
                    rec["date"] = f["date"]     # the header went unread: the session's own date
                keys[n] = division_key(rec, n)
        for n, rec in pages:
            stats["pages"] += 1
            if not rec:
                continue
            if rec["kind"] == "attendance":
                stats["attendance"] += 1
                stats["attendance_ok"] += int(pe_sicr.adds_up(rec))
                continue
            key, ok = store_vote(conn, rec, n, f["url"], period, tax, wl, members, today, unmatched,
                                 others=set(keys.values()) - {keys[n]})
            keys[n] = key
            n_div += 1
            stats["votes"] += 1
            stats["trusted" if ok else "untrusted"] += 1
            if not ok:
                untrusted += 1
            elif rec.get("inferred"):
                inferred.append("{0} ({1})".format(rec["inferred"], rec.get("time") or "p{0}".format(n)))
        if untrusted:
            gaps += 1
            db.record_gap(conn, FEED, "{0}: {1} of {2} vote record(s) do not add up when read; their "
                          "totals are stored (counts_match 0), their positions are not ({3})".format(
                              f["date"], untrusted, n_div, f["url"]), today)
        if inferred:
            gaps += 1
            stats["inferred"] = stats.get("inferred", 0) + len(inferred)
            db.record_gap(conn, FEED, "{0}: {1} vote(s) trusted with one position not read but proven "
                          "from the printed totals, stored flagged (pe_votes.inferred 1): {2} ({3})".format(
                              f["date"], len(inferred), "; ".join(inferred[:20]), f["url"]), today)
        conn.execute("INSERT INTO pe_vote_files (url, chamber, uploaded, text_layer, divisions, read_at) "
                     "VALUES (?,?,?,?,?,?) ON CONFLICT(url) DO UPDATE SET divisions=excluded.divisions, "
                     "read_at=excluded.read_at", (f["url"], CHAMBER, f["date"], 0, n_div, now()))
        conn.commit()
        stats["files"] += 1
        log("  [sicr] {0}: {1} page(s), {2} vote(s), {3} trusted{4}".format(
            f["date"], len(pages), n_div, n_div - untrusted,
            " ({0} with one position inferred)".format(len(inferred)) if inferred else ""))
    if unmatched:
        gaps += 1
        names = sorted(unmatched, key=lambda k: -unmatched[k])
        db.record_gap(conn, FEED, "{0} Congress: {1} printed name(s) match no stored member and are "
                      "kept as printed with no member_key: {2}".format(
                          period, len(names), "; ".join(names[:40]) + (" ..." if len(names) > 40 else "")),
                      today)
    conn.commit()
    return stats, gaps, finished


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--period", type=int, choices=PERIODS, default=2021)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--budget-seconds", type=float, default=None)
    ap.add_argument("--max-files", type=int, default=None)
    ap.add_argument("--list", action="store_true", help="count the listed files and stop")
    ap.add_argument("--redo-untrusted", action="store_true",
                    help="read again the files with a vote that did not add up (after a reader fix)")
    ap.add_argument("--year", type=int, default=None, help="only the files of this year's sessions")
    ap.add_argument("--oldest-first", action="store_true",
                    help="read the oldest files first (a redo's tail)")
    args = ap.parse_args(argv)
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=THROTTLE_S), FEED)
    if args.list:
        files = list_files(client.get_text(LIST_URL, FEED, "sicr-list", archive=False, timeout=120))
        for p in PERIODS:
            got = [f for f in files if f["period"] == p]
            print("{0}: {1} file(s){2}".format(p, len(got), ", {0} to {1}".format(
                got[-1]["date"], got[0]["date"]) if got else ""))
        return 0
    if not ocr.available(LANG):
        print("[skip] pe-sicr-votes: {0}".format(ocr.why_not(LANG)))
        return 0
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    pe_store.ensure_schema(conn)
    stats, gaps, finished = run(conn, client, args.period, today, args.workers,
                                args.budget_seconds, args.max_files, redo_untrusted=args.redo_untrusted,
                                oldest_first=args.oldest_first, year=args.year)
    conn.close()
    print("pe-sicr-votes {0}: {1} file(s) read, {2} page(s); {3} vote(s): {4} trusted ({9} with one "
          "position inferred), {5} flagged (totals only); attendance {6}, {7} adding up{8}.".format(
              args.period, stats.get("files", 0), stats.get("pages", 0), stats.get("votes", 0),
              stats.get("trusted", 0), stats.get("untrusted", 0), stats.get("attendance", 0),
              stats.get("attendance_ok", 0), "" if finished else "; the rest drains on later runs",
              stats.get("inferred", 0)))
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
