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

THE PARSER (10 November 2026). The web API answered the Mac Mini with each
profile's JSON (Dominique Vien, parlinfo 10060: 117 KB, {"Person": ...,
"FederalExperience": [...], "ProvincialExperience": [...],
"CommitteeMembership": [...]}); it answers HTTP 500 for one record
(25446, a NullReferenceException in the Library's own code), which is that
MP's [gap], not everyone's. So once the profile page has answered (the
gate), up to MAX_PER_RUN due MPs are asked of the web API directly, three
seconds apart, within BUDGET_S, and each answer goes to mi_groups (source
'parlinfo', the member's own rows replaced):
  * the offices and roles of FederalExperience (critic, parliamentary
    secretary, minister, Speaker, House leader ...; never the seat or party
    membership rows, which the House's own roles give), kind 'other';
  * ProvincialExperience: provincial offices and seats, kind 'other';
  * CommitteeMembership: each committee seat with its Parliament and
    session ("Member, 45-1"), kind 'committee', keyed 'parlinfo-<org id>' so
    it never reads as an attendance body's membership.
Never stored: date or place of birth, gender, religion, addresses,
pictures, family, the internal notes.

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
MAX_PER_RUN = 100            # profiles a run: 343 MPs over a four-week month
BUDGET_S = 420               # and at most seven minutes of them
SOURCE = "parlinfo"
# FederalExperience rows that are the seat and the party, which the House's
# own member roles (src/member_service.py, ca-commons-roles) already give.
SEAT_ROLES = {"constituency member", "party member", "elected representative",
              "provincial constituency member"}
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


def _day(text):
    return (text or "")[:10] or None


def parse_profile(text):
    """[member_intel group dict] from one GetPersonWebProfile answer. Raises
    ValueError when the answer is not a profile."""
    import json
    from src import member_intel as mi
    data = json.loads(text)
    person = data.get("Person") if isinstance(data, dict) else None
    if not isinstance(person, dict) or not person.get("PersonId"):
        raise ValueError("not a ParlInfo profile")
    ref = person.get("PersonId")
    name = person.get("StraightDisplayName")
    out, seen = [], set()

    def add(**kw):
        g = mi.group(member_ref=ref, name=name, **kw)
        k = (g["kind"], g["group_name"], g["role"], g["start"], g["end"])
        if k not in seen:
            seen.add(k)
            out.append(g)
    for r in data.get("FederalExperience") or ():
        role = (r.get("NameEn") or "").strip()
        if not role or role.lower() in SEAT_ROLES:
            continue
        org = r.get("OrganizationLongEn") or r.get("PortFolioEn")
        add(kind="other", group_type="Federal office (ParlInfo)",
            group_key="parlinfo-{0}-{1}".format(r.get("RoleId"), r.get("OrganizationId")),
            group_name=org or role, role=role, start=_day(r.get("StartDate")), end=_day(r.get("EndDate")))
    federal_from = min((_day(r.get("StartDate")) for r in data.get("FederalExperience") or ()
                        if (r.get("NameEn") or "").lower() == "constituency member" and r.get("StartDate")),
                       default=None)
    prov = [r for r in data.get("ProvincialExperience") or ()
            if (r.get("NameEn") or "").strip() and (r.get("StartDate") or r.get("EndDate"))
            and (r.get("NameEn") or "").strip().lower() != "party member"]
    # The legislature a provincial seat was held in: the "Elected
    # Representative" row that starts the same day names it.
    houses = {}
    for r in prov:
        if (r.get("NameEn") or "").strip().lower() == "elected representative" and \
                r.get("OrganizationTypeEn") == "Chamber Of Parliament (Prov)":
            houses.setdefault(_day(r.get("StartDate")), r.get("OrganizationLongEn"))
    for r in prov:
        role = r["NameEn"].strip()
        org = r.get("OrganizationLongEn")
        if role.lower() == "elected representative" or not org:
            continue                               # said by the seat row below
        if role.lower() == "provincial constituency member":
            role, org = "Member for {0}".format(org), houses.get(_day(r.get("StartDate"))) or \
                "Provincial or territorial legislature"
        if not r.get("EndDate") and federal_from and _day(r.get("StartDate")) and \
                _day(r.get("StartDate")) < federal_from:
            # ParlInfo leaves some provincial offices open after the member
            # went federal (a Quebec minister of 2016, an MP since 2021):
            # said as printed, never as current.
            role += " (no end date in ParlInfo)"
        add(kind="other", group_type="Provincial or territorial office (ParlInfo)",
            group_key="parlinfo-{0}-{1}".format(r.get("RoleId"), r.get("OrganizationId")),
            group_name=org, role=role, start=_day(r.get("StartDate")), end=_day(r.get("EndDate")))
    for r in data.get("CommitteeMembership") or ():
        org = r.get("OrganizationLongEn")
        if not org:
            continue
        term = "{0}-{1}".format(r.get("ParliamentNumber"), r.get("SessionNumber"))
        add(kind="committee", group_type="Committee (ParlInfo)",
            group_key="parlinfo-{0}".format(r.get("OrganizationId")), group_name=org,
            role="{0}, {1}".format(r.get("NameEn") or "Member", term))
    return out


def store_profile(conn, person_id, groups, today):
    """Replace one MP's ParlInfo rows in mi_groups."""
    from src import member_intel as mi
    mi.ensure(conn)
    with conn:
        conn.execute("DELETE FROM mi_groups WHERE cc='ca' AND source=? AND member_key=?",
                     (SOURCE, person_id))
        conn.executemany(
            "INSERT INTO mi_groups (cc, source, member_key, member_ref, name, kind, group_type, "
            "group_key, group_name, role, start, end, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [("ca", SOURCE, person_id, g["member_ref"], g["name"], g["kind"], g["group_type"],
              g["group_key"], g["group_name"], g["role"], g["start"], g["end"], today) for g in groups])
        n = conn.execute("SELECT COUNT(*), COUNT(DISTINCT member_key) FROM mi_groups WHERE cc='ca' "
                         "AND source=?", (SOURCE,)).fetchone()
        conn.execute("INSERT OR REPLACE INTO mi_runs (cc, source, last_seen, full_ran, groups, "
                     "interests, note) VALUES ('ca', ?, ?, NULL, ?, 0, ?)",
                     (SOURCE, today, n[0], "{0} MP(s) read from ParlInfo".format(n[1])))


def is_challenge(text):
    return any(mark in (text or "") for mark in CHALLENGE)


def read_profiles(conn, client, todo, today, log=print, budget=BUDGET_S, cap=MAX_PER_RUN):
    """Ask the web API for each (person_id, parlinfo_id), paced by the
    client, until `cap`, `budget` or a refusal of the host. One record that
    fails (HTTP 500, not JSON) is that MP's gap and the next is asked; a
    challenge or three failures in a row stop the run. Returns (read,
    failed, gap detail or None)."""
    import time
    started = time.monotonic()
    read, failed, in_row = 0, [], 0
    for pid, lop in todo[:cap]:
        if time.monotonic() - started > budget:
            break
        api = WEB_API.format(lop)
        answer, problem = None, None
        try:
            body = client.get_text(api, FEED, "webapi-{0}".format(lop))
        except FetchError as exc:
            if refusal_status(exc) in (403, 429) or isinstance(exc, robots_guard.RobotsRefused):
                return read, failed, ("ParlInfo (lop.parl.ca) refused its web API ({0}): {1}; never "
                                      "worked around".format(api, str(exc)[:160]))
            answer, problem = "error", str(exc)[:160]
        else:
            if is_challenge(body):
                return read, failed, ("ParlInfo (lop.parl.ca) answered its web API ({0}) with "
                                      "Cloudflare's challenge; never worked around".format(api))
            try:
                groups = parse_profile(body)
            except ValueError as exc:
                answer, problem = "error", "not a profile: {0}".format(str(exc)[:120])
            else:
                store_profile(conn, pid, groups, today)
                answer = "read ({0} row(s))".format(len(groups))
                read += 1
        conn.execute("UPDATE ca_parlinfo_ids SET asked_at=?, answer=? WHERE person_id=?",
                     (today, answer, pid))
        if problem:
            failed.append("{0} (ParlInfo {1}): {2}".format(pid, lop, problem))
            in_row += 1
            if in_row >= 3:
                return read, failed, ("ParlInfo (lop.parl.ca) failed three profiles in a row; "
                                      "stopped: " + "; ".join(failed[-3:]))
        else:
            in_row = 0
    conn.commit()
    return read, failed, None


def gate(conn, client, today, log=print):
    """The profile PAGE of the MP longest unasked: while it answers a bot
    check, that is the week's one request and its [gap]. Once it answers,
    the due MPs' profiles are read from the web API (read_profiles). Returns
    the gap detail recorded, or None."""
    todo = due(conn, today)
    if not todo:
        log("ca-parlinfo: every matched MP was asked in the last {0} days".format(REFRESH_DAYS))
        return None
    pid, lop = todo[0]
    url = PROFILE.format(lop)
    detail = None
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
    if detail:
        conn.execute("UPDATE ca_parlinfo_ids SET asked_at=?, answer=? WHERE person_id=?",
                     (today, answer, pid))
        db.record_gaps(conn, FEED, [detail], edition=today)
        log("  [gap] ca-parlinfo: " + detail)
        return detail
    read, failed, stop = read_profiles(conn, client, todo, today, log)
    log("ca-parlinfo: {0} profile(s) read from the web API, {1} failed, {2} still due".format(
        read, len(failed), max(0, len(todo) - read - len(failed))))
    details = ["ParlInfo profile not read: " + f for f in failed]
    if stop:
        details.append(stop)
    if details:
        db.record_gaps(conn, FEED, details, edition=today)
        for d in details:
            log("  [gap] ca-parlinfo: " + d)
        return "; ".join(details)
    return None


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
