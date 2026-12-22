#!/usr/bin/env python3
"""Montana roll calls held as totals only, named from the Legislature's own vote sheets (22 December 2026).

Open States gives Montana's 2023 roll calls as tallies with no names, so 159 votes on our ground can't say
who voted which way. The Legislature's LAWS system (bills.legmt.gov) publishes every vote sheet, keylessly:

    GET  bearbeta.legmt.gov/archive/v1/bills/{sessionId}/{LC}           -> billActions [{date, voteSeq, yesVotes, noVotes}]
    POST bearbeta.legmt.gov/archive/v1/legislativeCalendars/byDate      -> the legislative day of a date
    GET  bearbeta.legmt.gov/docs/v1/folders/findByPath?path=68/20231/Bills/FloorVotes/House
    GET  bearbeta.legmt.gov/docs/v1/documents/listByFolderFileName?folderId=..&fileName=073.2145.pdf
    GET  bearbeta.legmt.gov/docs/v1/documents/getBillVoteSheets?...     -> the bill's committee vote sheets
    GET  bearbeta.legmt.gov/archive/v1/legislators/findBySession        -> the session's roster

A floor vote is the bill action of the same chamber, day and Yes/No tally (one only); its sheet is the PDF
"{legislative day}.{sequence}.pdf", whose columns read "Y Surname" ("Knudsen C", "Mr. Speaker"). A committee
vote is a block of the committee sheet of that day ("YEAS - 12 NAYS - 7", then "Y Ler, Brandon"), the one
block with the vote's tally. Every name must be one roster member of the chamber, and the names must give
the tally's Yes and No exactly, or the vote is left as it was (a gap). Names are stored as the roster gives
them ("Casey Knudsen") and linked by tools/us_states.link_named_voters, as every state's are. Nothing is
deleted: a held vote has no names to replace.

    python3 tools/us_states_mt_votes.py [--dry-run]       # exit 3: some not matched (gaps, not failures)
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, us_states_store as uss  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
import us_states  # noqa: E402

FEED = "us-states-mt-votes"
API = "https://bearbeta.legmt.gov"
HOUSE = {"lower": "H", "upper": "S"}
FOLDER = {"H": "House", "S": "Senate"}
CHAIR = {"H": "Speaker", "S": "President"}
FLOOR_OPTION = {"Y": "yes", "N": "no", "E": "excused", "A": "absent"}
FLOOR_ENTRY = re.compile(r"(?:^|(?<=\s))([YNEA])\s+((?:M[rs]\.|Madam)\s+[A-Z][a-z]+|[A-Z][\w'.\-]*(?: [A-Z][\w'.\-]*)*)")
TALLY = re.compile(r"YEAS\s*[\u2013\u2014-]\s*(\d+)\s+NAYS\s*[\u2013\u2014-]\s*(\d+)")
CMTE_ENTRY = re.compile(r"^\s*([YN]?)\s{2,}([A-Z][^,;]*),\s*([^;]+?)\s*(?:;.*)?$")
LC = re.compile(r"#/bill/(\d+)/(LC\w+)")


def fold(s):
    return " ".join(re.sub(r"[^a-z ]", " ", (s or "").lower().replace("-", " ").replace("'", "")).split())


def legislature(session_id):
    """20231 -> 68 (the 68th Legislature sat in 2023)."""
    return (int(str(session_id)[:4]) - 1889) // 2 + 1


def roster_rows(data):
    """[{house, first, last, name, position}] from legislators/findBySession."""
    out = []
    for r in (data.get("content") if isinstance(data, dict) else data) or []:
        ent = r.get("lawEntity") or {}
        first, last = (ent.get("firstName") or "").strip(), (ent.get("lastName") or "").strip()
        if not last:
            continue
        out.append({"house": ((r.get("chamber") or {}).get("houseCode") or "").strip(), "first": first,
                    "last": last, "name": " ".join("{0} {1}".format(first, last).split()),
                    "position": ((r.get("position") or {}).get("description") or "").strip()})
    return out


def floor_member(label, roster, house):
    """The roster name a floor sheet's label stands for ("Knudsen C", "Stewart Peregoy", "Mr. Speaker"), or
    None when it names no member of the chamber, or two."""
    members = [r for r in roster if r["house"] == house]
    if re.match(r"^(?:M[rs]\.|Madam)\s", label):
        hits = [r for r in members if r["position"] == CHAIR[house]]
        return hits[0]["name"] if len(hits) == 1 else None
    hits = [r for r in members if fold(r["last"]) == fold(label)]
    sur, _, initial = label.rpartition(" ")
    if not hits and sur and len(initial) <= 2:
        hits = [r for r in members if fold(r["last"]) == fold(sur) and fold(r["first"]).startswith(fold(initial))]
        if not hits and not [r for r in members if fold(r["last"]) == fold(sur)]:
            return label           # a member the session's roster no longer lists: kept, never linked
    if not hits and not (sur and len(initial) <= 2):
        return label
    return hits[0]["name"] if len(hits) == 1 else None


def committee_member(last, first, roster, house):
    """The roster name for "Ler, Brandon" on a committee sheet: the chamber's members of that surname, then
    of that first name when there are two; None unless one is left."""
    for pool in ([r for r in roster if r["house"] == house], roster):
        hits = [r for r in pool if fold(r["last"]) == fold(last)]
        if len(hits) > 1:
            hits = [r for r in hits if fold(r["first"]).startswith(fold(first)) or fold(first).startswith(fold(r["first"]))]
        if len(hits) == 1:
            return hits[0]["name"]
        if hits:
            return None
    return " ".join("{0} {1}".format(first, last).split())     # not on the roster: kept, linked only by name


def parse_floor(text):
    """[(label, option)] from a floor vote sheet's text (pdftotext -layout), and its (ayes, noes)."""
    m = re.search(r"(?:AYES|YEAS)\s+NOES[^\n]*\n\s*(\d+)\s+(\d+)", text)
    tally = (int(m.group(1)), int(m.group(2))) if m else None
    body = text[m.end():] if m else text
    body = body.split("IN THE CHAIR")[0]
    rows = []
    for line in body.splitlines():
        if re.search(r"\b(?:PASSED|FAILED|ADOPTED|CARRIED)\b", line) and not FLOOR_ENTRY.search(line.replace("PASSED", "")):
            continue
        for mm in FLOOR_ENTRY.finditer(line):
            rows.append((mm.group(2).strip(), FLOOR_OPTION[mm.group(1)]))
    return rows, tally


def parse_committee(text):
    """[((yeas, nays), [(last, first, option)])], one per motion on a committee vote sheet."""
    blocks = []
    for line in text.splitlines():
        t = TALLY.search(line)
        if t:
            blocks.append(((int(t.group(1)), int(t.group(2))), []))
            continue
        m = CMTE_ENTRY.match(line)
        if m and blocks:
            option = {"Y": "yes", "N": "no"}.get(m.group(1), "other")
            blocks[-1][1].append((m.group(2).strip(), m.group(3).strip(), option))
    return blocks


def _pdftotext(raw):
    import shutil
    import subprocess
    exe = shutil.which("pdftotext") or next(
        (p for p in ("/opt/homebrew/bin/pdftotext", "/usr/local/bin/pdftotext") if os.path.exists(p)), None)
    if not exe:
        raise RuntimeError("pdftotext (poppler) not installed")
    out = subprocess.run([exe, "-layout", "-enc", "UTF-8", "-", "-"], input=raw, capture_output=True,
                         timeout=120, check=True)
    return out.stdout.decode("utf-8", "replace")


def held(conn):
    """{(sessionId, LC): [vote]} for Montana roll calls with a tally and no names."""
    out = {}
    for vid, date, chamber, yes, no, other, motion, url in conn.execute(
            "SELECT vote_id, date, chamber, yes, no, other, motion, url FROM uss_votes "
            "WHERE state = 'mt' AND COALESCE(positions, 0) = 0 AND COALESCE(yes, 0) + COALESCE(no, 0) > 0 "
            "ORDER BY date"):
        m = LC.search(url or "")
        key = (m.group(1), m.group(2)) if m else (None, None)
        out.setdefault(key, []).append({"vote_id": vid, "date": (date or "")[:10], "chamber": chamber,
                                        "yes": yes or 0, "no": no or 0, "other": other or 0, "motion": motion or ""})
    return out


class Reader:
    def __init__(self, client, log=print):
        self.client, self.log = client, log
        self.rosters, self.days, self.folders, self.texts = {}, {}, {}, {}

    def json(self, url, slug):
        return self.client.get_json(url, FEED, slug)

    def roster(self, session):
        if session not in self.rosters:
            self.rosters[session] = roster_rows(self.json(
                "{0}/archive/v1/legislators/findBySession?sessionId={1}&limit=9999".format(API, session),
                "mt-legislators-{0}".format(session)))
        return self.rosters[session]

    def leg_day(self, session, stamp):
        day = stamp[:10]
        if day not in self.days:
            y, m, d = day.split("-")
            got = self.client.post_json("{0}/archive/v1/legislativeCalendars/byDate".format(API),
                                        '{{"date":"{0}/{1}/{2}"}}'.format(m, d, y), FEED, "mt-legday-{0}".format(day))
            hits = [g for g in got or [] if str((g.get("id") or {}).get("sessionId")) == str(session)]
            self.days[day] = (hits[0]["id"]["legDD"] if len(hits) == 1 else None)
        return self.days[day]

    def folder(self, session, house):
        key = (session, house)
        if key not in self.folders:
            path = "{0}/{1}/Bills/FloorVotes/{2}".format(legislature(session), session, FOLDER[house])
            got = self.json("{0}/docs/v1/folders/findByPath?path={1}".format(API, quote(path, safe="")),
                            "mt-folder-{0}-{1}".format(session, house))
            self.folders[key] = got.get("id") if isinstance(got, dict) else None
        return self.folders[key]

    def pdf_text(self, doc, slug):
        link = next((a.get("stringValue") for a in doc.get("attributes") or [] if a.get("name") == "DocumentLink"),
                    None)
        if not link:
            return None
        if link not in self.texts:
            self.texts[link] = _pdftotext(self.client.get_bytes(link, FEED, slug))
        return self.texts[link]

    def floor_sheet(self, session, house, action):
        seq = re.sub(r"\D", "", action.get("voteSeq") or "")
        day = self.leg_day(session, action["date"])
        folder = self.folder(session, house)
        if not (seq and day and folder):
            return None
        name = "{0:03d}.{1:04d}.pdf".format(int(day), int(seq))
        docs = self.json("{0}/docs/v1/documents/listByFolderFileName?folderId={1}&fileName={2}".format(
            API, folder, name), "mt-floor-{0}-{1}-{2}".format(session, house, name))
        if not docs or len(docs) != 1:
            return None
        return self.pdf_text(docs[0], "mt-floor-pdf-{0}-{1}-{2}".format(session, house, name))

    def committee_sheets(self, session, bill):
        btype, _, num = (bill.get("billType") or "").strip(), None, bill.get("billNumber")
        url = ("{0}/docs/v1/documents/getBillVoteSheets?legislatureOrdinal={1}&sessionOrdinal={2}&billType={3}"
               "&billNumber={4}").format(API, legislature(session), session, quote(btype), num)
        return self.json(url, "mt-sheets-{0}-{1}{2}".format(session, btype, num)) or []


def people_floor(text, vote, roster, house):
    rows, tally = parse_floor(text)
    if tally != (vote["yes"], vote["no"]):
        return None
    out = []
    for label, option in rows:
        name = floor_member(label, roster, house)
        if not name:
            return None
        out.append((name, option))
    return out


def people_committee(blocks, vote, roster, house):
    same = [b for b in blocks if b[0] == (vote["yes"], vote["no"])]
    if len(same) != 1:
        return None
    out = []
    for last, first, option in same[0][1]:
        name = committee_member(last, first, roster, house)
        if not name:
            return None
        out.append((name, option))
    return out


def near_days(day):
    """The days either side of an ISO date (Open States dates a late sitting's vote a day apart)."""
    import datetime
    try:
        d = datetime.date.fromisoformat(day)
    except ValueError:
        return ()
    return ((d - datetime.timedelta(days=1)).isoformat(), (d + datetime.timedelta(days=1)).isoformat())


def store(conn, vote, people):
    counts = {"yes": vote["yes"], "no": vote["no"], "other": vote["other"]}
    ok = uss.positions_state(counts, [p[1] for p in people])
    conn.execute("UPDATE uss_votes SET positions = ?, positions_ok = ? WHERE vote_id = ?",
                 (len(people), ok, vote["vote_id"]))
    conn.execute("DELETE FROM uss_vote_people WHERE vote_id = ?", (vote["vote_id"],))
    for i, (name, option) in enumerate(people):
        conn.execute("INSERT INTO uss_vote_people (vote_id, seq, voter_name, person_id, option) "
                     "VALUES (?,?,?,?,?)", (vote["vote_id"], i, name, None, option))
    return ok


def match(reader, session, bill, vote):
    """[(name, option)] for one held vote, or a reason it isn't read."""
    house = HOUSE.get(vote["chamber"])
    if not house:
        return "no chamber"
    roster = reader.roster(session)
    if re.search(r"Committee Executive Action|Tabled in Committee", vote["motion"]):
        stamp = vote["date"][2:].replace("-", "")
        sheets = [s for s in reader.committee_sheets(session, bill)
                  if re.search(r"[A-Z]{2,4}" + house + stamp + r"\.pdf$", s.get("fileName") or "")]
        blocks = []
        for s in sheets:
            text = reader.pdf_text(s, "mt-cmte-pdf-{0}-{1}".format(session, s.get("fileName")))
            blocks += parse_committee(text or "")
        if not sheets:
            return "no committee sheet that day"
        return people_committee(blocks, vote, roster, house) or "no one block of the tally, or a name off the roster"
    def acts_on(days):
        return [a for a in bill.get("billActions") or []
                if a.get("voteSeq") and (a.get("date") or "")[:10] in days
                and ((a.get("actionType") or {}).get("description") or "").startswith("({0})".format(house))
                and (str(a.get("yesVotes")), str(a.get("noVotes"))) == (str(vote["yes"]), str(vote["no"]))]
    acts = acts_on((vote["date"],)) or acts_on(near_days(vote["date"]))
    if len(acts) > 1:
        acts = [a for a in acts if (a["actionType"].get("description") or "") == vote["motion"]]
    if len(acts) != 1:
        return "{0} floor action(s) match".format(len(acts))
    text = reader.floor_sheet(session, house, acts[0])
    if not text:
        return "floor sheet not found"
    return people_floor(text, vote, roster, house) or "sheet's tally or names don't match"


def run(conn, client, dry_run=False, log=print):
    stats = {"held": 0, "matched": 0, "stored": 0, "trusted": 0, "gaps": 0}
    reader = Reader(client, log)
    for (session, lc), votes in held(conn).items():
        stats["held"] += len(votes)
        if not lc:
            stats["gaps"] += len(votes)
            continue
        try:
            bill = reader.json("{0}/archive/v1/bills/{1}/{2}".format(API, session, lc),
                               "mt-bill-{0}-{1}".format(session, lc))
        except (FetchError, ValueError) as exc:
            log("  [gap] MT {0} {1}: bill not read ({2})".format(session, lc, exc))
            stats["gaps"] += len(votes)
            continue
        for v in votes:
            try:
                got = match(reader, session, bill, v)
            except (FetchError, ValueError, RuntimeError, OSError) as exc:
                got = "not read ({0})".format(exc)
            if isinstance(got, str):
                log("  [gap] MT {0} {1} {2} {3}-{4}: {5}".format(
                    lc, v["date"], v["chamber"], v["yes"], v["no"], got))
                stats["gaps"] += 1
                continue
            counts = {"yes": v["yes"], "no": v["no"], "other": v["other"]}
            if not uss.positions_state(counts, [p[1] for p in got]):
                log("  [gap] MT {0} {1}: names don't add up to the tally".format(lc, v["date"]))
                stats["gaps"] += 1
                continue
            stats["matched"] += 1
            if dry_run:
                continue
            ok = store(conn, v, got)
            stats["stored"] += 1
            stats["trusted"] += 1 if ok else 0
        conn.commit()
    if not dry_run:
        stats["linked"] = us_states.link_named_voters(conn)
        conn.commit()
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    stats = run(conn, HttpClient(raw_dir=args.raw_dir), args.dry_run)
    print("us-states MT votes: {0}".format(stats))
    if stats["gaps"]:
        db.record_gap(conn, FEED, "{0} Montana roll call(s) not named from the Legislature".format(stats["gaps"]))
        conn.commit()
    conn.close()
    return 3 if stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
