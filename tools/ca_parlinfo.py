#!/usr/bin/env python3
"""The Library of Parliament's ParlInfo for sitting MPs, while the House refuses us.

    python3 tools/ca_parlinfo.py                     # the weekly step (jobs/ca-weekly.sh)
    python3 tools/ca_parlinfo.py --db /tmp/ca.db     # anywhere but the store
    python3 tools/ca_parlinfo.py --ids-only          # Wikidata's ParlInfo ids, no ParlInfo request

WHAT CHRIS ASKED (22 October 2026: 'Build all 4', item 1): read sitting MPs'
ParlInfo profiles (lop.parl.ca) for their official service history (elections,
terms, roles and offices) and their parliamentary associations, into the
tables the member card reads (ms_periods / mi_groups, source 'parlinfo',
credit "Library of Parliament, ParlInfo"), paced at least 3 s apart,
sequential, each MP at most monthly, resumable, within a time budget; the
portraits never.

WHAT ParlInfo ANSWERS (22 October 2026, measured from the laptop's address
with the project's User-Agent). lop.parl.ca/robots.txt answers 200 and allows
/sites/ParlInfo/default/en_CA/People/Profile?* (it disallows the bare path,
and /ParlinfoWebAPI/ is not named). But the profile page
(/sites/ParlInfo/default/en_CA/People/Profile?personId=3917) and the web API
behind it (/ParlinfoWebAPI/Person/GetPersonWebProfile/3917) both answer HTTP
403 with Cloudflare's "Just a moment..." JavaScript challenge
(cf-mitigated: challenge), as on 21 October (src/ca_member_derived.py). A bot
check is NEVER worked around: no browser automation, no other address, no
archive copy. So nothing is parsed or stored from ParlInfo, and NO PARSER IS
BUILT: its page shape has never been seen by us, and a parser written blind
would guess. This step therefore does two things:

  1. THE PARLINFO IDS (no ParlInfo request). Wikidata records each MP's
     ParlInfo person ID (P6616). The 45th Parliament's MPs on Wikidata
     (src/ca_wikidata.py, one SPARQL request) are matched to the sitting
     members (riding and name, never guessed) -> ca_parlinfo_ids, so the
     day ParlInfo answers each MP's profile URL is known without searching.
  2. THE GATE: ONE profile request a run, through src/robots_guard (its
     robots.txt read at run time) and paced PACE_S on the host: the MP
     longest unasked (ca_parlinfo_ids.asked_at; each at most every
     REFRESH_DAYS). A 403 or a challenge page is a [gap] ("ParlInfo answered
     a bot check; never worked around") and the run stops: one request a
     week while it lasts. A real page is archived to data/raw/ and is
     followed by ONE request to its web API (WEB_API: the page is only a
     script shell, seen 3 November 2026), archived too, and a [gap]
     ("ParlInfo answered; the parser is not built"): the archived web API
     response is what the parser will be built from, with Chris.

Exit 3 = a gap was recorded (the house pattern); 0 = nothing to say.
Nothing here posts or DMs. The ParlInfo portraits are never requested.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_store, ca_wikidata as cw, db, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient, refusal_status  # noqa: E402

FEED = "ca-parlinfo"
HOST = "lop.parl.ca"
PROFILE = "https://lop.parl.ca/sites/ParlInfo/default/en_CA/People/Profile?personId={0}"
# The page is a JavaScript shell (seen 3 November 2026, the first time it
# answered since 21 October: its sections are empty headings, filled by the
# site's own script from this web API), so the profile's data is THIS
# response, asked once right after a page that answered.
WEB_API = "https://lop.parl.ca/ParlinfoWebAPI/Person/GetPersonWebProfile/{0}"
PACE_S = 3.0                 # at least three seconds apart on lop.parl.ca (Chris)
REFRESH_DAYS = 28            # each MP's profile at most monthly
CREDIT = "Library of Parliament, ParlInfo"
CHALLENGE = ("Just a moment...", "challenge-platform", "cf-chl", "Attention Required! | Cloudflare")

def ensure(conn):
    """ca_parlinfo_ids is declared in src/ca_store.SCHEMA."""
    return ca_store.ensure_schema(conn)


def store_ids(conn, matched, today):
    """matched: {person_id: wikidata row}. Rows of members no longer matched
    keep their ParlInfo id (a person's ParlInfo id does not change)."""
    n = 0
    for pid, row in sorted(matched.items()):
        if not row.get("parlinfo_id"):
            continue
        conn.execute(
            "INSERT INTO ca_parlinfo_ids (person_id, parlinfo_id, qid, matched_at) VALUES (?,?,?,?) "
            "ON CONFLICT(person_id) DO UPDATE SET parlinfo_id=excluded.parlinfo_id, "
            "qid=excluded.qid, matched_at=excluded.matched_at", (pid, row["parlinfo_id"],
                                                                 row["qid"], today))
        n += 1
    conn.commit()
    return n


def due(conn, today, days=REFRESH_DAYS):
    """[(person_id, parlinfo_id)] of sitting MPs to ask, longest unasked first."""
    stale = (datetime.date.fromisoformat(today) - datetime.timedelta(days=days)).isoformat()
    return [(r[0], r[1]) for r in conn.execute(
        "SELECT p.person_id, p.parlinfo_id FROM ca_parlinfo_ids p JOIN ca_members m "
        "ON m.person_id = p.person_id WHERE COALESCE(m.sitting, 1) = 1 AND p.parlinfo_id IS NOT NULL "
        "AND (p.asked_at IS NULL OR p.asked_at <= ?) ORDER BY COALESCE(p.asked_at, ''), p.person_id",
        (stale,))]


def is_challenge(text):
    return any(mark in (text or "") for mark in CHALLENGE)


def web_api(client, lop, page_url):
    """(answer, gap detail) after the profile PAGE answered: the page is a
    script shell, so ask its web API once (the same host, paced) and archive
    the answer; the parser is built from that archived response."""
    api = WEB_API.format(lop)
    try:
        body = client.get_text(api, FEED, "webapi-{0}".format(lop))
    except FetchError as exc:
        return "page (shell); web API refused", (
            "ParlInfo (lop.parl.ca) answered a profile page ({0}), a script shell with no data; "
            "its web API ({1}) did not answer: {2}".format(page_url, api, str(exc)[:160]))
    if is_challenge(body):
        return "page (shell); web API challenge", (
            "ParlInfo (lop.parl.ca) answered a profile page ({0}), a script shell with no data; "
            "its web API ({1}) answered Cloudflare's challenge; never worked around".format(page_url, api))
    return "web API (not parsed)", (
        "ParlInfo (lop.parl.ca) answered its web API ({0}) after the profile page ({1}), a script "
        "shell with no data; the response is archived in data/raw/ and the parser is not built: "
        "build it from that archived response".format(api, page_url))


def gate(conn, client, today, log=print):
    """One ParlInfo profile request (the MP longest unasked). Returns the gap
    detail recorded, or None when nobody is due."""
    todo = due(conn, today)
    if not todo:
        log("ca-parlinfo: every matched MP was asked in the last {0} days".format(REFRESH_DAYS))
        return None
    pid, lop = todo[0]
    url = PROFILE.format(lop)
    try:
        page = client.get_text(url, FEED, "profile-{0}".format(lop))
    except FetchError as exc:
        status = refusal_status(exc)
        answer = "refused" if isinstance(exc, robots_guard.RobotsRefused) else "challenge"
        detail = ("ParlInfo (lop.parl.ca) {0}: {1}; never worked around, no ParlInfo service "
                  "history or associations read".format(
                      "refused by its robots.txt" if answer == "refused" else
                      "answered a bot check (HTTP {0}, Cloudflare's challenge since 21 October "
                      "2026)".format(status or "error"), str(exc)[:160]))
    else:
        if is_challenge(page):
            answer = "challenge"
            detail = ("ParlInfo (lop.parl.ca) answered Cloudflare's challenge page; never worked "
                      "around, no ParlInfo service history or associations read")
        else:
            answer, detail = web_api(client, lop, url)
    conn.execute("UPDATE ca_parlinfo_ids SET asked_at=?, answer=? WHERE person_id=?",
                 (today, answer, pid))
    db.record_gaps(conn, FEED, [detail], edition=today)
    log("  [gap] ca-parlinfo: " + detail)
    return detail


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle(HOST, PACE_S)
    client.set_host_throttle("query.wikidata.org", 1.0)
    return robots_guard.guard(client, FEED)


def run(conn, client, today, ids_only=False, log=print):
    """Returns the number of gaps recorded."""
    ensure(conn)
    gaps = 0
    try:
        rows = cw.house_members(client)
        matched = cw.match(conn, rows)
        n = store_ids(conn, matched, today)
        log("ca-parlinfo: {0} Wikidata item(s) for the 45th Parliament, {1} matched to a sitting "
            "MP, {2} with a ParlInfo id (Wikidata P6616)".format(len(rows), len(matched), n))
    except (FetchError, ValueError) as exc:
        db.record_gaps(conn, FEED, ["Wikidata's ParlInfo ids unreadable: {0}".format(exc)],
                       edition=today)
        log("  [gap] ca-parlinfo: Wikidata unreadable: {0}".format(str(exc)[:160]))
        gaps += 1
    if not ids_only and gate(conn, client, today, log):
        gaps += 1
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--ids-only", action="store_true", help="Wikidata's ids only; ask ParlInfo nothing")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = ca_store.ensure_schema(db.init_db(db.connect(args.db)))
    gaps = run(conn, make_client(), today, ids_only=args.ids_only)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
