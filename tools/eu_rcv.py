"""EU roll calls of the 9th term, from the plenary minutes' roll-call annexes.

    python3 tools/eu_rcv.py --year 2022
    python3 tools/eu_rcv.py --since 2019-07-02 --until 2019-12-31

Why (Chris, 10 December 2026: "Build it"). The EP open data API's
vote-results carry no tallies and no per-MEP positions before 2024
(docs/api-notes.md, 8 December 2026), so tools/eu_rollcalls.py --year 2019
to 2023 stored nothing. The roll calls are in the minutes' annex "Result of
roll-call votes" (PV-9-<date>-RCV), which the open data host publishes as
XML: data.europarl.europa.eu/distribution/reds_iPlPv_Rcv/... The doceo copy
on www.europarl.europa.eu answers a bot challenge to programs and is never
asked.

Per sitting (the API's meetings list for the year): the annex's record
(api/v2/plenary-session-documents/PV-9-<date>-RCV, to find the English XML),
then the XML. A sitting with no annex (404) had no roll call. Each
<RollCallVote.Result> is one roll call: its description (the vote label),
and the members under Result.For / Result.Against / Result.Abstention by
PersId, the API's person id (eu_meps).

Stored as tools/eu_rollcalls.py stores: only roll calls on our ground (the
label through the taxonomy, or the adopted text's areas by
inherit_from_text), eu_divisions plus eu_votes. vote_id
'RCV-9-<date>-<Identifier>', sitting_id 'MTG-PL-<date>'. The outcome is left
NULL: the annex gives tallies, not the Parliament's outcome, and an outcome
is never derived from tallies (src/db.py eu_divisions). A sitting that
already holds divisions (the API's, from 2024) is skipped.

RAW ARCHIVE. The annex records are archived; the XML (about 2 MB a sitting,
500 MB for the term, every byte re-fetchable from the same URL) is not, as
for tools/ie_debates.py.

Separation guarantee: writes eu_meps, eu_divisions, eu_votes and gaps only.
ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, drain, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

import eu_rollcalls as eur  # noqa: E402

FEED = "eu-rcv"
HOST = "https://data.europarl.europa.eu/"
RECORD = HOST + ("api/v2/plenary-session-documents/PV-{term}-{date}-RCV"
                 "?format=application%2Fld%2Bjson")
TERM = 9
TERM_START, TERM_END = "2019-07-02", "2024-07-15"
POSITIONS = (("Result.For", "favor"), ("Result.Against", "against"),
             ("Result.Abstention", "abstention"))


def _local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _text(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def english_xml(record):
    """The English XML's URL from the annex's record, or None."""
    for work in record.get("data") or []:
        for expr in work.get("is_realized_by") or []:
            if not str(expr.get("id", "")).endswith("/en"):
                continue
            for man in expr.get("is_embodied_by") or []:
                path = man.get("is_exemplified_by") or ""
                if path.endswith(".xml"):
                    return HOST + path.lstrip("/")
    return None


def parse_rcv(raw):
    """[{identifier, time, label, counts{pos: n}, members{pos: [person ids]}}]."""
    root = ET.fromstring(raw)
    out = []
    for res in root.iter():
        if _local(res.tag) != "RollCallVote.Result":
            continue
        label, counts, members = "", {}, {}
        for part in res:
            name = _local(part.tag)
            if name == "RollCallVote.Description.Text":
                label = _text(part)
            for tag, pos in POSITIONS:
                if name == tag:
                    try:
                        counts[pos] = int(part.get("Number"))
                    except (TypeError, ValueError):
                        counts[pos] = None
                    members[pos] = [m.get("PersId") for m in part.iter()
                                    if _local(m.tag) == "PoliticalGroup.Member.Name"
                                    and m.get("PersId")]
        out.append({"identifier": res.get("Identifier"), "time": res.get("Date"),
                    "label": label, "counts": counts, "members": members})
    return out


def classify(conn, tax, wl, label, date):
    """(areas, terms, tier, inherited_from) or None when off our ground."""
    res = filt.filter_item(tax, wl, label)
    areas = res.issue_areas or []
    if areas:
        return areas, res.matched_terms or [], res.tier, None
    text = eur.inherit_from_text(conn, label, date)
    if text is None:
        return None
    return json.loads(text[2] or "[]"), json.loads(text[3] or "[]"), text[4], text[0]


def store(conn, date, vote, cls, today):
    areas, terms, tier, inherited = cls
    vid = "RCV-{0}-{1}-{2}".format(TERM, date, vote["identifier"])
    c = vote["counts"]
    conn.execute(
        "INSERT INTO eu_divisions (vote_id, sitting_id, date, label, favor, against, "
        "abstention, outcome, areas, matched_terms, tier, inherited_from, first_seen, "
        "last_seen) VALUES (?,?,?,?,?,?,?,NULL,?,?,?,?,?,?) ON CONFLICT(vote_id) DO UPDATE SET "
        "label=excluded.label, favor=excluded.favor, against=excluded.against, "
        "abstention=excluded.abstention, areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, "
        "inherited_from=COALESCE(excluded.inherited_from, eu_divisions.inherited_from), "
        "last_seen=excluded.last_seen",
        (vid, "MTG-PL-" + date, date, vote["label"], c.get("favor"), c.get("against"),
         c.get("abstention"), json.dumps(areas), json.dumps(terms), tier, inherited,
         today, today))
    n = 0
    for pos, ids in vote["members"].items():
        for p in ids:
            conn.execute("INSERT OR REPLACE INTO eu_votes (vote_id, person_id, position) "
                         "VALUES (?,?,?)", (vid, p, pos))
            n += 1
    return n


def pull(conn, client, sittings, today, tax=None, wl=None, budget=None, log=print):
    """Returns (sittings read, roll calls seen, stored, positions, gaps, finished)."""
    tax = tax if tax is not None else filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = wl if wl is not None else filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    read = seen = stored = positions = gaps = 0
    for n, date in enumerate(sittings):
        if budget is not None and budget.exhausted():
            log("  " + budget.disclose("sittings ({0} still due, rest next run)".format(
                len(sittings) - n), n))
            return read, seen, stored, positions, gaps, False
        if conn.execute("SELECT 1 FROM eu_divisions WHERE sitting_id=? LIMIT 1",
                        ("MTG-PL-" + date,)).fetchone():
            continue
        failure = None
        try:
            record = client.get_json(RECORD.format(term=TERM, date=date), FEED,
                                     "rcv-record-" + date)
            url = english_xml(record)
            if not url:
                raise ValueError("no English XML in the annex record")
            raw = client.get_bytes(url, FEED, "rcv-" + date, archive=False)
            votes = parse_rcv(raw)
        except FetchError as exc:
            if "404" in str(getattr(exc, "cause", exc)):
                continue                      # no roll call that day
            failure = exc
        except (ValueError, ET.ParseError) as exc:
            failure = exc
        if failure is not None:
            gaps += 1
            detail = "RCV {0}: {1}".format(date, str(failure)[:200])
            conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                         (today, FEED, detail))
            conn.commit()
            log("  [gap] " + detail)
            if getattr(failure, "host_skipped", False):
                return read, seen, stored, positions, gaps, False
            continue
        read += 1
        mine = 0
        for v in votes:
            seen += 1
            cls = classify(conn, tax, wl, v["label"], date)
            if cls is None:
                continue
            positions += store(conn, date, v, cls, today)
            stored += 1
            mine += 1
        conn.commit()
        log("  {0}: {1} roll call(s), {2} on our ground".format(date, len(votes), mine))
    return read, seen, stored, positions, gaps, True


def sittings_between(client, since, until, today):
    out = []
    for y in range(int(since[:4]), int(until[:4]) + 1):
        out += [d for _sid, d in eur.year_sittings(client, y, today) if since <= d <= until]
    return sorted(set(out))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--year", type=int)
    ap.add_argument("--since", default=TERM_START)
    ap.add_argument("--until", default=TERM_END)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    args = ap.parse_args(argv)
    since, until = args.since, args.until
    if args.year:
        since = max(TERM_START, "{0}-01-01".format(args.year))
        until = min(TERM_END, "{0}-12-31".format(args.year))
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=args.raw_dir)
    roster = eur.refresh_roster(conn, client, today, term=TERM)
    try:
        sittings = sittings_between(client, since, until, today)
    except (FetchError, ValueError) as exc:
        print("  [gap] eu-rcv meetings {0} to {1}: {2}".format(since, until, exc))
        conn.close()
        return 3
    read, seen, stored, positions, gaps, finished = pull(
        conn, client, sittings, today, budget=drain.Budget(args.budget_seconds))
    print("eu-rcv: {0} 9th-term MEPs on the roster; {1} of {2} sitting(s) read {3} to {4}; "
          "{5} roll call(s), {6} on our ground, {7} position(s); {8} gap(s).".format(
              roster, read, len(sittings), since, until, seen, stored, positions, gaps))
    conn.close()
    return 3 if gaps or not finished else 0


if __name__ == "__main__":
    sys.exit(main())
