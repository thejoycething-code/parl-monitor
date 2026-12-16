#!/usr/bin/env python3
"""The Camera dei Deputati's roll calls of 2008 to 2018, from its printed
sitting records (11 December 2026; parsing in src/it_stenografici.py), and
the 18th's from June 2021 to September 2022, which no other source holds
(15 December 2026).

    python3 tools/it_stenografici.py --legislature 17 --budget-seconds 7200
    python3 tools/it_stenografici.py --legislature 16 --sittings 300,450

Walks the sittings of legislature 16, 17 or 18 newest first on documenti.camera.it
(open, no key; robots.txt allows the records), one request every
INTERVAL seconds, and stores each electronic vote in it_divisions under the
key every other source uses ('camera-vs17_750_001'), so nothing is re-keyed
the day dati.camera.it answers again.

  * A sitting read before is not asked for again (it_steno_sittings), unless
    a vote of it has since come onto our ground without its positions.
  * POSITIONS are stored for the votes on our ground (--positions all for
    every vote: some 25 million rows). A grid that does not add up to the
    printed totals keeps the totals and no positions (positions_source
    UNTRUSTED), and is a gap. Where the record only left a few names out,
    the rows it prints are stored (CUT).
  * A deputy already in the store under that Camera ID keeps that key; the
    rest are 'CD:<Camera ID>', last_seen their mandate's last day. The vote's
    group is not printed, so it stays empty.
  * The bill's title comes from the sitting's own index, when the store has
    no such bill: the vote's own label ('em. 6.53') says nothing.
  * A refusal (401, 403, 429) or a page that is not a PDF ends the run.

Exit 0: every sitting read. 3: some left, or gaps. The archive keeps what is
read from a record (its index and its annex's word positions); the PDF's URL
is the provenance (0.3 to 1.1 MB each, 1,500 of them).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, drain, filter as filt, it_stenografici as st  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from tools import it_rollcalls as rc  # noqa: E402

FEED = "it-stenografici"
HOST = "documenti.camera.it"
INTERVAL = 2.5
SOURCE = "stenografico"
CUT = "stenografico: {0} name(s) not printed"
UNTRUSTED = "stenografico: totals differ"
TOP = dict(st.LAST)
FAILURES_TO_STOP = 5


class Refused(Exception):
    pass


def _pdftotext(path, *args):
    exe = shutil.which("pdftotext") or next(
        (p for p in ("/opt/homebrew/bin/pdftotext", "/usr/local/bin/pdftotext") if os.path.exists(p)), None)
    if not exe:
        raise RuntimeError("pdftotext (poppler) not installed")
    return subprocess.run([exe, *args, path, "-"], capture_output=True, check=True,
                          timeout=180).stdout.decode("utf-8", "replace")


def read_pdf(raw):
    """{'index': the first pages' text, 'header': (date, sitting), 'bbox':
    the annex's word positions or ''} of one record."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "sitting.pdf")
        with open(path, "wb") as fh:
            fh.write(raw)
        text = _pdftotext(path)
        pages = text.split("\f")
        annex = [i + 1 for i, p in enumerate(pages)
                 if "ELENCO N." in p and "VOTAZIONI DAL" in p]
        bbox = _pdftotext(path, "-bbox", "-f", str(annex[0]), "-l", str(annex[-1])) if annex else ""
    return {"index": "\f".join(pages[:10]), "header": st.sitting_header(text), "bbox": bbox}


def fetch(client, leg, sitting):
    """The record's parts (with the 'url' it came from), or None when no
    address has one (404 at each). Raises Refused, FetchError."""
    raw = None
    for url in st.urls(leg, sitting):
        try:
            raw = client.get_bytes(url, FEED, "leg{0}-{1}".format(leg, sitting), archive=False)
            break
        except FetchError as exc:
            status = rc._status(exc)
            if status == 404:
                continue
            if status in rc.REFUSAL_STATUS or getattr(exc, "host_skipped", False):
                raise Refused(str(exc))
            raise
    if raw is None:
        return None
    if raw.startswith(b"{"):
        # A 404 at the first address with today's archive under the same name:
        # the client serves what we archived from this record earlier today
        # (16/674, 13 December 2026). It holds the parts read, so use them.
        try:
            held = json.loads(raw.decode("utf-8"))
        except ValueError:
            held = None
        if isinstance(held, dict) and "bbox" in held and held.get("url"):
            header = held.get("header") or (None, None)
            return {"index": held.get("index") or "", "header": tuple(header),
                    "bbox": held["bbox"], "url": held["url"]}
    if not raw.startswith(b"%PDF"):
        raise Refused("{0} answered a page, not a PDF".format(url))
    parts = read_pdf(raw)
    parts["url"] = url
    client.archive(json.dumps({"url": url, "sha256": hashlib.sha256(raw).hexdigest(),
                               **parts}, ensure_ascii=False).encode("utf-8"),
                   FEED, "leg{0}-{1}".format(leg, sitting))
    return parts


def _gap(conn, today, detail):
    print("  [gap] " + detail)
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                 (today, FEED, detail))


class Members:
    """Camera IDs -> it_members keys; a former deputy is added once."""

    def __init__(self, conn, leg, today):
        self.conn, self.leg, self.today = conn, leg, today
        self.deputies = st.Deputies(leg)
        self.by_id, names = {}, {}
        for key, name, cid in conn.execute(
                "SELECT member_key, name, camera_id FROM it_members WHERE chamber='camera'"):
            if cid and (key.startswith("C:") or cid not in self.by_id):
                self.by_id[cid] = key
            elif not cid and key.startswith("C:") and name:
                names.setdefault(rc.name_tokens(name), []).append(key)
        self.by_name = {k: v[0] for k, v in names.items() if len(v) == 1}
        # One person, two Openpolis memberships (the 18th's, loaded 12 December
        # 2026, beside the 19th's): a name with several keys keeps the one that
        # already holds this legislature's votes, so a re-read never moves them.
        # With none, or more than one, it stays ambiguous ('CD:').
        shared = {key: toks for toks, keys in names.items() if len(keys) > 1 for key in keys}
        if shared:
            held = {}
            for (key,) in conn.execute(
                    "SELECT DISTINCT v.member_key FROM it_votes v JOIN it_divisions d "
                    "ON d.division_key = v.division_key WHERE d.chamber='camera' AND d.legislature=? "
                    "AND v.member_key LIKE 'C:%'", (leg,)):
                if key in shared:
                    held.setdefault(shared[key], []).append(key)
            self.by_name.update({toks: keys[0] for toks, keys in held.items() if len(keys) == 1})

    def key(self, cid):
        if cid not in self.by_id:
            name = self.deputies.name(cid)
            key = self.by_name.get(rc.name_tokens(name))
            if not key:
                key = "CD:" + cid
                self.conn.execute(
                    "INSERT OR IGNORE INTO it_members (member_key, chamber, name, first_seen, "
                    "last_seen, camera_id) VALUES (?,?,?,?,?,?)",
                    (key, "camera", name, self.today, self.deputies.last_day(cid, self.leg), cid))
            self.by_id[cid] = key
        return self.by_id[cid]

    def matches(self, names, date):
        """({printed name: member key}, [unmatched names]). Two printed names
        that fit one deputy are both unmatched."""
        ids = {n: self.deputies.resolve(n, date) for n in names}
        held = list(ids.values())
        out = {n: self.key(c) for n, c in ids.items() if c and held.count(c) == 1}
        return out, sorted(n for n in ids if n not in out)


def store_bills(conn, leg, numbers, titles, tax, wl, today):
    for number in numbers:
        title = titles.get(number) or titles.get(number.split("-")[0])
        key = rc.bill_key(leg, "C." + number)
        if not title or conn.execute("SELECT 1 FROM it_bills WHERE bill_key=?", (key,)).fetchone():
            continue
        b = {"key": key, "legislature": leg, "chamber": "C", "number": number, "title": title}
        rc.store_bill(conn, b, rc.classify_bill(tax, wl, b), today)


def store_sitting(conn, leg, sitting, parts, members, tax, wl, today, positions="ground"):
    """{'votes', 'untrusted', 'positions', 'ground', 'gaps'} of one record."""
    n = {"votes": 0, "untrusted": 0, "positions": 0, "ground": 0, "gaps": 0}
    url = parts.get("url") or st.urls(leg, sitting)[0]
    date, printed = parts["header"]
    votes, notes = st.parse_annex(parts["bbox"]) if parts["bbox"] else ({}, [])
    if votes and (not date or printed != sitting):
        _gap(conn, today, "sitting {0}/{1}: the record's heading reads {2}, N. {3}; its {4} vote(s) "
             "not stored".format(leg, sitting, date, printed, len(votes)))
        n["gaps"] += 1
        return n
    if votes and not st.in_term(leg, date):
        _gap(conn, today, "sitting {0}/{1}: the record served is dated {2}, outside the {0}th "
             "legislature (another legislature's record at this address); its {3} vote(s) not "
             "stored".format(leg, sitting, date, len(votes)))
        n["gaps"] += 1
        conn.execute("INSERT OR REPLACE INTO it_steno_sittings (legislature, sitting, date, votes, "
                     "untrusted, status, url, read_at) VALUES (?,?,?,?,?,?,?,?)",
                     (leg, sitting, None, 0, 0, WRONG, url, today))
        return n
    for note in notes:
        _gap(conn, today, "sitting {0}/{1}: {2}".format(leg, sitting, note))
        n["gaps"] += 1
    if parts["bbox"] and not votes:
        _gap(conn, today, "sitting {0}/{1}: vote annex unreadable".format(leg, sitting))
        n["gaps"] += 1
    titles, motions = st.index_titles(parts["index"])
    matters = st.subjects(votes)
    numbers = set()
    for number, _inferred, _title in matters.values():
        if number:
            numbers |= {number, number.split("-")[0]}
    store_bills(conn, leg, sorted(numbers), titles, tax, wl, today)
    names = {name for rec in votes.values() for name in rec["cells"]}
    matched, unmatched = members.matches(names, date)
    stored_any, untrusted, cut = False, [], 0
    for num, rec in sorted(votes.items()):
        number, inferred, title = matters[num]
        subject = st.motion_subject(rec["label"], motions) if not number else None
        keys = []
        if number:
            keys = [rc.bill_key(leg, "C." + number)]
            base = rc.bill_key(leg, "C." + number.split("-")[0])
            if base not in keys:
                keys.append(base)
        d = {"key": "camera-vs{0}_{1:03d}_{2:03d}".format(leg, sitting, num), "chamber": "camera",
             "legislature": leg, "sitting": sitting, "number": num, "date": date,
             "title": "{0}: {1}".format(title, subject) if subject else title,
             "bill_key": keys[0] if keys else None, "bill_keys": keys, "bill_inferred": inferred,
             "is_final": int("voto fin" in rec["label"].lower()), "outcome": rec["outcome"],
             "ayes": rec["Fav"] or (None if rec["secret"] and rec["Contr"] is None else 0),
             "noes": rec["Contr"] or 0, "abstentions": rec["Ast"] or 0}
        areas = rc.store_division(conn, d, tax, wl, today)
        ours = rc.on_our_ground(areas)
        n["votes"] += 1
        n["ground"] += ours
        if rec["outcome"] == "Annullata":
            continue
        missing = 0 if st.adds_up(rec) else st.cut_short(rec)
        if not missing and not st.adds_up(rec):
            n["untrusted"] += 1
            untrusted.append(num)
            conn.execute("UPDATE it_divisions SET positions_source=? WHERE division_key=? "
                         "AND positions_fetched=0", (UNTRUSTED, d["key"]))
            continue
        # Read again and adds up now: no longer marked, so owed() can find it.
        conn.execute("UPDATE it_divisions SET positions_source=NULL WHERE division_key=? "
                     "AND positions_fetched=0 AND positions_source=?", (d["key"], UNTRUSTED))
        if not (ours or positions == "all"):
            continue
        rows = []
        for name, letter in rec["cells"].items():
            if name in matched and letter != "X":
                rows.append((matched[name], st.LETTERS.get(letter, "absent"), None))
        rc.store_positions(conn, d["key"], rows)
        conn.execute("UPDATE it_divisions SET positions_source=? WHERE division_key=?",
                     (CUT.format(missing) if missing else SOURCE, d["key"]))
        cut = max(cut, missing)
        n["positions"] += len(rows)
        stored_any = True
    if cut:
        _gap(conn, today, "sitting {0}/{1}: the record leaves out up to {2} deputies' rows; the rest "
             "stored".format(leg, sitting, cut))
        n["gaps"] += 1
    if untrusted:
        _gap(conn, today, "sitting {0}/{1}: {2} vote(s) whose grid does not add up to the printed totals; "
             "their positions not stored: {3}".format(leg, sitting, len(untrusted),
                                                      ", ".join(map(str, untrusted[:20]))))
        n["gaps"] += 1
    if unmatched and stored_any:
        _gap(conn, today, "sitting {0}/{1}: {2} printed name(s) fit no one deputy: {3}".format(
            leg, sitting, len(unmatched), ", ".join(unmatched[:8])))
        n["gaps"] += 1
    conn.execute("INSERT OR REPLACE INTO it_steno_sittings (legislature, sitting, date, votes, "
                 "untrusted, status, url, read_at) VALUES (?,?,?,?,?,?,?,?)",
                 (leg, sitting, date, n["votes"], n["untrusted"], "read", url, today))
    return n


def reclassify(conn, leg, tax, wl):
    """Areas again for this legislature's Camera votes: a bill's title may
    have come from a later-read sitting than its votes."""
    for key, title, keys, areas in conn.execute(
            "SELECT division_key, title, bill_keys, areas FROM it_divisions WHERE chamber='camera' "
            "AND legislature=? AND COALESCE(positions_source,'') != ?", (leg, WRONG)).fetchall():
        _own, combined = rc.classify_division(conn, tax, wl, title, json.loads(keys or "[]"))
        new = rc.it_store.dumps(combined)
        if new != (areas or "[]"):
            conn.execute("UPDATE it_divisions SET areas=? WHERE division_key=?", (new, key))
    conn.commit()


def owed(conn, leg):
    """Sittings read before with a vote on our ground that has no positions yet."""
    return sorted({s for s, areas in conn.execute(
        "SELECT sitting, areas FROM it_divisions WHERE chamber='camera' AND legislature=? AND "
        "positions_fetched=0 AND positions_source IS NULL AND COALESCE(outcome,'') <> 'Annullata'",
        (leg,)) if rc.on_our_ground(json.loads(areas or "[]"))}, reverse=True)


AHEAD = 40      # sittings past the newest held, at most, one run of the sitting legislature asks


def newest(conn, leg, held):
    """The sitting legislature's sittings after the newest one another source
    holds, oldest first; the walk stops at the first with no record yet."""
    top = conn.execute("SELECT MAX(sitting) FROM it_divisions WHERE chamber='camera' AND legislature=? "
                       "AND COALESCE(positions_source,'') NOT LIKE 'stenografico%'", (leg,)).fetchone()[0]
    if not top:
        return []
    return [s for s in range(top + 1, top + 1 + AHEAD) if s not in held]


WRONG = "wrong legislature"


def mark_wrong(conn, leg):
    """Sittings already read from another legislature's record (18/9, read
    15 December 2026 from the 19th's sitting 9): their votes are marked and
    taken off our ground, so no score reads them. Nothing is deleted; names
    were matched to the wrong legislature's deputies, so the rows are not
    trusted. Returns the sittings marked."""
    marked = []
    for sitting, date in conn.execute(
            "SELECT sitting, date FROM it_steno_sittings WHERE legislature=? AND status='read' "
            "AND date IS NOT NULL", (leg,)).fetchall():
        if st.in_term(leg, date):
            continue
        conn.execute("UPDATE it_divisions SET positions_source=?, areas='[]', own_areas='[]', tier=NULL "
                     "WHERE chamber='camera' AND legislature=? AND sitting=? "
                     "AND positions_source LIKE 'stenografico%'", (WRONG, leg, sitting))
        conn.execute("UPDATE it_steno_sittings SET status=? WHERE legislature=? AND sitting=?",
                     (WRONG, leg, sitting))
        marked.append(sitting)
    conn.commit()
    return marked


def run(conn, client, leg, tax, wl, today, budget=None, sittings=None, positions="ground"):
    """(totals, finished)."""
    total = {"sittings": 0, "votes": 0, "untrusted": 0, "positions": 0, "ground": 0, "gaps": 0}
    for sitting in mark_wrong(conn, leg):
        _gap(conn, today, "sitting {0}/{1}: read earlier from another legislature's record; its votes "
             "marked '{2}' and taken off our ground (kept, not trusted)".format(leg, sitting, WRONG))
        total["gaps"] += 1
    members = Members(conn, leg, today)
    # Numbers past the last sitting, asked before 13 December 2026, are no gap.
    conn.execute("DELETE FROM it_steno_sittings WHERE legislature=? AND sitting>? AND status='missing'",
                 (leg, TOP[leg]))
    # A sitting found missing is asked again only once an address is added
    # after the one it was last tried at (the 16th's later sittings).
    last = st.urls(leg, 0)[-1].rsplit("/sed", 1)[0]
    held = {s for (s, status, url) in conn.execute(
        "SELECT sitting, status, url FROM it_steno_sittings WHERE legislature=?", (leg,))
        if status != "missing" or (url or "").startswith(last)}
    # A sitting whose votes another source already holds is not walked (the
    # 18th to May 2021 came from dati.camera.it and Openpolis; 15 December
    # 2026): its record would only repeat them. The owed round still reads
    # one again for a vote on our ground with no positions.
    held |= {s for (s,) in conn.execute(
        "SELECT DISTINCT sitting FROM it_divisions WHERE chamber='camera' AND legislature=? "
        "AND sitting IS NOT NULL AND COALESCE(positions_source,'') NOT LIKE 'stenografico%'", (leg,))}
    if sittings:
        rounds = [list(sittings)]
    elif leg == st.CURRENT:
        rounds = [newest(conn, leg, held)]
    else:
        rounds = [[s for s in range(TOP[leg], 0, -1) if s not in held], None]
    failures, tried, finished = 0, set(), True
    for todo in rounds:
        if todo is None:
            reclassify(conn, leg, tax, wl)
            todo = owed(conn, leg)
            if todo:
                print("it-stenografici: {0} sitting(s) with a vote now on our ground read again".format(len(todo)))
        for sitting in todo:
            conn.commit()
            if budget is not None and budget.exhausted():
                print(budget.disclose("sittings", total["sittings"]))
                return total, False
            try:
                parts = fetch(client, leg, sitting)
            except Refused as exc:
                _gap(conn, today, "{0} refused at sitting {1}/{2}; stopped: {3}".format(
                    HOST, leg, sitting, str(exc)[:200]))
                conn.commit()
                total["gaps"] += 1
                return total, False
            except (FetchError, subprocess.SubprocessError) as exc:
                failures += 1
                finished = False
                total["gaps"] += 1
                _gap(conn, today, "sitting {0}/{1}: {2}".format(leg, sitting, str(exc)[:200]))
                conn.commit()
                if failures >= FAILURES_TO_STOP:
                    print("it-stenografici: stopped after {0} failures in a row".format(failures))
                    return total, False
                continue
            failures = 0
            if parts is None:
                if leg == st.CURRENT and not sittings:
                    break                   # the newest record published; the rest come later
                if sitting not in held:
                    conn.execute("INSERT OR REPLACE INTO it_steno_sittings (legislature, sitting, votes, "
                                 "status, url, read_at) VALUES (?,?,0,'missing',?,?)",
                                 (leg, sitting, st.urls(leg, sitting)[-1], today))
                continue
            n = store_sitting(conn, leg, sitting, parts, members, tax, wl, today, positions)
            conn.commit()
            total["sittings"] += 1
            for k in n:
                total[k] += n[k]
            if n["votes"]:
                print("  {0}/{1} {2}: {3} vote(s), {4} on our ground, {5} position(s)".format(
                    leg, sitting, parts["header"][0], n["votes"], n["ground"], n["positions"]))
    conn.commit()
    return total, finished


def missing_inside(conn, leg):
    """Sittings whose record answers 404, below the last one read."""
    return [s for (s,) in conn.execute(
        "SELECT sitting FROM it_steno_sittings WHERE legislature=? AND status='missing' AND sitting < "
        "(SELECT MAX(sitting) FROM it_steno_sittings WHERE legislature=? AND status='read') "
        "ORDER BY sitting", (leg, leg))]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--legislature", type=int, choices=(16, 17, 18, 19), required=True)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--sittings", help="only these, comma-separated (read again if held)")
    ap.add_argument("--positions", choices=("ground", "all"), default="ground")
    ap.add_argument("--budget-seconds", type=float, default=rc.BUDGET_S)
    args = ap.parse_args()
    leg = args.legislature
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), default_timeout=90)
    client.set_host_throttle(HOST, INTERVAL)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    tax = filt.load_taxonomy(rc.taxonomy_path(), country=rc.TAXONOMY_COUNTRY)
    sittings = [int(s) for s in args.sittings.split(",")] if args.sittings else None
    total, finished = run(conn, client, leg, tax, rc.empty_watchlist(), today,
                          drain.Budget(args.budget_seconds), sittings, args.positions)
    from src import it_people
    it_people.link(conn)
    absent = missing_inside(conn, leg)
    if absent and finished:
        print("  {0} sitting(s) of the {1}th have no record at their address: {2}".format(
            len(absent), leg, ", ".join(map(str, absent[:30]))))
    untitled = [k for (k,) in conn.execute(
        "SELECT DISTINCT bill_key FROM it_divisions d WHERE chamber='camera' AND legislature=? AND bill_key IS NOT "
        "NULL AND NOT EXISTS (SELECT 1 FROM it_bills b WHERE b.bill_key=d.bill_key)", (leg,))]
    if untitled:
        print("  {0} bill(s) voted on have no title yet: {1}".format(len(untitled), ", ".join(sorted(untitled)[:30])))
    held = conn.execute("SELECT COUNT(*), MIN(date), MAX(date) FROM it_divisions WHERE chamber='camera' "
                        "AND legislature=?", (leg,)).fetchone()
    print("it-stenografici {0}th: {sittings} sitting(s) read, {votes} vote(s) stored, {ground} on our "
          "ground, {positions} position(s), {untrusted} vote(s) that do not add up, {gaps} gap(s).{1}".format(
              leg, "" if finished else " Some left; the next run resumes.", **total))
    print("  store: {0} Camera vote(s) of the {1}th, {2} to {3}".format(held[0], leg, held[1], held[2]))
    conn.close()
    return 0 if finished and not total["gaps"] else 3


if __name__ == "__main__":
    sys.exit(main())
