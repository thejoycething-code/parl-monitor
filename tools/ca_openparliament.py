#!/usr/bin/env python3
"""The House of Commons from openparliament.ca, while the House refuses us.

    python3 tools/ca_openparliament.py --if-refused     # the weekly: only when the House refused
    python3 tools/ca_openparliament.py                  # by hand: read all three now
    python3 tools/ca_openparliament.py --only roster    # roster | divisions | speeches | bills
                                                        # | contacts | committees
    python3 tools/ca_openparliament.py --db /tmp/ca.db  # anywhere but the store
    python3 tools/ca_openparliament.py --backfill-questions --since 2010-01-01 --minutes 300
                                                        # earlier sessions' written questions (8)

A FALLBACK, NOTHING MORE (22 October 2026: Chris, openparliament.ca fallback
while the House refuses us). From 21 to 27 October 2026 www.ourcommons.ca,
www.noscommunes.ca and www.parl.ca answered 403 to our address (an Azure
Application Gateway block; see src/http.py's breaker, #354); they answer
again since (checked 17 November 2026), and on a day the House answers this
reader stands down ("the House answered today; not read here"). This reader
NEVER asks those hosts: it reads the same House records as republished by
openparliament.ca's JSON API (https://openparliament.ca/api/) and writes them
into the tables the House's own collectors write, so the 5CA, the judge and
the vote pages work unchanged:

  1. THE ROSTER (/politicians/, the current MPs) -> ca_members. Each MP is
     matched to a stored House member by name and riding together, or a
     unique name; one that does not match is read in detail
     (/politicians/<slug>/) for the House's own PersonId
     (other_info.parl_mp_id), so a by-election winner is keyed exactly as
     the House would key them. Stored members who sit (sitting=1) and are no
     longer on the list are marked departed (sitting=0), only when the list
     looks whole (at least MIN_ROSTER MPs).
  2. DIVISIONS (/votes/?session=&number__gt=) -> ca_divisions, numbered as
     the House numbers them, after the last stored; each member's ballot
     (/votes/ballots/?vote=) -> ca_votes, ON OUR GROUND ONLY, exactly as
     tools/ca_rollcalls.py does (positions_fetched is the flag).
  3. SPEECHES (/debates/?session=&date__gt=, /speeches/?document=) ->
     ca_speeches and ca_sittings through tools/ca_hansard.store_sitting, the
     House collector's own classification and storage. A speech's id is the
     House's Intervention id (openparliament's source_id), so it is the same
     row the House's Hansard would have written.

MORE OF THE HOUSE (22 October 2026: Chris, more of the House from
openparliament.ca while the House refuses us), each read only when the House
refused it today (--if-refused, TRIGGERS):

  4. BILLS (/bills/?session=, /bills/<session>/<number>/) -> ca_bills, while
     www.parl.ca (LEGISinfo) refuses us. The list adds a bill LEGISinfo has
     not given us (classified on its titles, read in detail first); the
     detail record is read for every bill on our ground: status (LEGISinfo's
     own words where its code is one we have seen beside them, STATUSES),
     short title, sponsor (the MP, by openparliament.ca's politician link,
     never by name) and the divisions it lists (a stored division with no
     bill gains this one). It gives no stage dates, so last_stage and
     last_stage_at stay LEGISinfo's.
  5. WRITTEN QUESTIONS from the Hansard sittings read in 3: "Questions on the
     Order Paper" and "Questions Passed as Orders for Returns". A question
     printed with its answer (the Hansard did until the 45th Parliament) goes
     to ca_questions and pq_answers when on our ground; a number the
     government says it answers today, or tables as a return, marks a stored
     question of ours answered on that day (the 45th Parliament's Hansard
     prints numbers only: "For text of questions and responses, see Written
     Questions website").
  6. MP CONTACTS (/politicians/<slug>/: email, voice, the House page link)
     -> mi_contacts (source CONTACTS) for sitting MPs, one a second, each at
     most weekly (ca_openparl_politicians.contacts_read_at). Never credited
     to openparliament.ca on any page, DM or mi_runs note (22 October 2026:
     Chris, freely available official information); the source key
     CONTACTS is internal provenance only.
  7. HOUSE COMMITTEES (/committees/, /committees/<slug>/ once for its
     acronym, /committees/meetings/?date__gte=) -> ca_openparl_committees and
     ca_openparl_meetings, the last fortnight and everything noticed ahead.
     src/agendas/ca.py puts the meetings ahead in the week ahead when the
     House's own notices refuse us. No study titles: the API gives none
     (22 October 2026: Chris asked for the meetings' subjects; checked in
     openparliament's source, michaelmulley/openparliament
     parliament/committees/models.py, and live: CommitteeMeeting.to_api_dict
     and Committee.to_api_dict never serialise `activities`, and the
     activity pages (/committees/activities/<id>/) are HTML views of the
     main site. A meeting's detail record gives times and the House's
     notice link, nothing of its subject.) Since 22 October 2026 the titles
     come from the main site's meeting pages instead: part 9.
  8. THE WRITTEN-QUESTION BACKFILL (--backfill-questions --since 2010-01-01
     --minutes 300; 22 October 2026: Chris, backfill written questions and
     answers from earlier Parliaments). Every sitting of the sessions before
     45-1 (BACKFILL_SESSIONS) from --since, newest first: its statements
     (/speeches/?document=, 500 a page, in the Hansard's order; the API has
     no heading filter) are read only until the Routine Proceedings that
     hold the written questions are over, then parted by written_questions()
     and stored by store_written() exactly as in 5. Each finished sitting
     is a row of ca_openparl_qbackfill, so a rerun skips it; the clock
     (--minutes) stops the run cleanly between sittings.

  9. COMMITTEE STUDY TITLES (22 October 2026: Chris, 'Build all 4'), part
     'studies', with the committees' trigger. For each House committee
     meeting ahead (ca_openparl_meetings, today to STUDIES_AHEAD_DAYS on)
     its page on the MAIN SITE, https://openparliament.ca/committees/
     <committee>/<session>/<n>/ ("On the agenda": each study or activity
     linked to /committees/activities/<id>/ with its name, and "scheduled
     for 11 a.m."), each at most once a day, two seconds apart, robots.txt
     asked at run time (it disallows only /search, never requested) ->
     ca_openparl_meeting_studies. src/agendas/ca.py titles each meeting
     ahead with its studies, so the taxonomy can put one on our ground.
     A committee page ("Recent studies") is not read: the meeting page
     names that meeting's own. Credit: OPENPARLIAMENT_CREDIT.
 10. BUSINESS OF THE HOUSE (22 October 2026: Chris, 'Build all 4'), part
     'business'. Every sitting Thursday the Opposition House Leader asks
     the Government House Leader for the coming business; the exchange is
     the Hansard's h2 "Business of the House". The speeches read in 3 are
     scanned for it as they are stored (no extra request); part 'business'
     reads /speeches/?document= once for a Thursday sitting of the last
     BUSINESS_DAYS stored before that (ca_house_business_read is the
     ledger). Every statement under the heading -> ca_house_business, the
     Government House Leader's (or their parliamentary secretary's) marked
     answer=1, with the bill links it carries (session and number). The
     week ahead (src/agendas/ca.py) parses the answer while the Projected
     Order of Business refuses us. Credit: the Hansard, via
     OPENPARLIAMENT_CREDIT.

Every row written here carries source='openparliament' (ca_divisions,
ca_members, ca_sittings, ca_speeches, ca_bills, ca_questions; mi_contacts
under its own source name); NULL means the House's own. Pages that show a
source credit src/ca_store.OPENPARLIAMENT_CREDIT, except MPs' contact
details, which are never credited (see 6).

THE TERMS WE KEEP (openparliament.ca/api/, read 22 October 2026):
  * the shared HttpClient and its User-Agent as-is (CitizenGO-ParlMonitor/1.0
    with the project's contact address, src/http.DEFAULT_CONTACT: Chris,
    22 October 2026); ?version=v1 on every request (the documented
    alternative to the API-Version header) and Accept preferring JSON;
  * one request at a time, at least THROTTLE_S apart on the API host; a 429
    is a refusal to src/http's breaker, which closes the host for the run;
  * never /search (openparliament.ca/robots.txt: "Disallow: /search");
  * through src/robots_guard.guard, the API host a documented API (below).

A DOCUMENTED API (Chris, 22 October 2026: "Treat it as a documented API").
api.openparliament.ca/robots.txt reads "User-agent: * / Disallow: /" (checked
22 October 2026; the main site's disallows only /search), but the API's own
page invites programs on the terms above, so the API host is listed in
src/robots_guard.DOCUMENTED_APIS and fetched without a robots.txt read. The
main site is requested only for the House committee meetings' pages (part
9, Chris's approval of 22 October 2026), with its robots.txt read at run time
through the same guard (it disallows only /search, never requested). Nobody
contacts openparliament.ca without
Chris's approval, and its breaking-changes mailing list has NOT been joined
pending his OK.

ONE WRITER AT A TIME on the store. Exit 3 = stored what it could, with gaps.
"""

from __future__ import annotations

import argparse
import datetime
import html as htmlmod
import importlib.util
import json
import os
import re
import sys
from urllib.parse import urlencode, urlsplit, parse_qsl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_store, db, drain, filter as filt  # noqa: E402
from src import chamber_store as cs, pq_answers, pq_answers_ca as pqa  # noqa: E402
from src import robots_guard  # noqa: E402
from src.http import FetchError, HttpClient, refusal_status, BREAKER_ENV, _shared_closed  # noqa: E402

FEED = "ca-openparliament"
SOURCE = ca_store.OPENPARLIAMENT
CURRENT_SESSION = "45-1"
API_HOST = "api.openparliament.ca"
API = "https://" + API_HOST
THROTTLE_S = 1.0            # sequential, a second apart: the API rate-limits concurrency
MAX_PAGES = 40              # per listing; a runaway next_url never loops for ever
MIN_ROSTER = 300            # a current list shorter than this never marks anyone departed
DEFAULT_SITTINGS = 10       # as tools/ca_hansard.DEFAULT_LIMIT
HOUSE_HOSTS = ("www.ourcommons.ca", "www.noscommunes.ca", "www.parl.ca")
COMMONS_HOSTS = ("www.ourcommons.ca", "www.noscommunes.ca")
LEGISINFO_HOSTS = ("www.parl.ca",)
# The House's feeds whose refusal today triggers each part (--if-refused), and
# the hosts whose refusal counts. Bills follow LEGISinfo's host alone: on a
# day ourcommons.ca refuses us and parl.ca answers, ca_rollcalls read the bills.
TRIGGERS = {"roster": (("ca-rollcalls", "ca-hansard"), HOUSE_HOSTS),
            "divisions": (("ca-rollcalls",), HOUSE_HOSTS),
            "speeches": (("ca-hansard",), HOUSE_HOSTS),
            "bills": (("ca-rollcalls",), LEGISINFO_HOSTS),
            "contacts": (("ca-rollcalls", "ca-hansard"), COMMONS_HOSTS),
            "committees": (("ca-rollcalls", "ca-hansard"), COMMONS_HOSTS),
            # 22 October 2026 (Chris, 'Build all 4'): the meetings' study
            # titles with the committees; the Business of the House while
            # ourcommons.ca (the Projected Order of Business) refuses us.
            "studies": (("ca-rollcalls", "ca-hansard"), COMMONS_HOSTS),
            "business": (("ca-rollcalls", "ca-hansard"), COMMONS_HOSTS)}
PARTS = ("roster", "divisions", "speeches", "bills", "contacts", "committees", "studies",
         "business")
CONTACTS = "ca-openparliament-contacts"     # mi_contacts / mi_runs source
CONTACT_DAYS = 7            # an MP's contact details are read at most weekly
COMMITTEE_BACK_DAYS = 14    # meetings listed from a fortnight back, and everything ahead
ACRONYM_DAYS = 28           # a committee's detail record (its acronyms) at most monthly
SITE_HOST = "openparliament.ca"     # the main site: committee meeting pages only (9)
SITE = "https://" + SITE_HOST
SITE_THROTTLE_S = 2.0       # two seconds apart on the main site (Chris, 22 October 2026)
STUDIES_AHEAD_DAYS = 14     # meeting pages read for the meetings this far ahead
MAX_MEETING_PAGES = 40      # a run reads at most this many meeting pages
BUSINESS_DAYS = 14          # Thursdays this far back read for the Business of the House

PROVINCES = {"AB": "Alberta", "BC": "British Columbia", "MB": "Manitoba", "NB": "New Brunswick",
             "NL": "Newfoundland and Labrador", "NS": "Nova Scotia", "NT": "Northwest Territories",
             "NU": "Nunavut", "ON": "Ontario", "PE": "Prince Edward Island", "QC": "Quebec",
             "SK": "Saskatchewan", "YT": "Yukon"}
# openparliament's short party names -> the House's CaucusShortName, as stored.
PARTIES = {"Bloc": "Bloc Québécois", "BQ": "Bloc Québécois", "Green": "Green Party",
           "Ind.": "Independent", "Independent": "Independent"}
# openparliament's result is a one-to-one relabel of the House's own
# (its importer maps 'Agreed To' -> Passed, 'Negatived' -> Failed): mapped
# back, never derived from the tallies.
RESULTS = {"Passed": "Agreed To", "Failed": "Negatived", "Tie": "Tie"}
BALLOTS = {"Yes": "Yea", "No": "Nay", "Paired": "Paired"}   # "Didn't vote" is not a participant


def _load(name):
    spec = importlib.util.spec_from_file_location(
        "{0}_for_openparl".format(name), os.path.join(ROOT, "tools", "{0}.py".format(name)))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rc = _load("ca_rollcalls")
han = _load("ca_hansard")


# ------------------------------------------------------------------- the client

def make_client(raw_dir=None, log=print):
    """The shared HttpClient (its own User-Agent), paced on the API host and
    wrapped in the robots.txt guard."""
    client = HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle(API_HOST, THROTTLE_S)
    client.set_host_throttle(SITE_HOST, SITE_THROTTLE_S)
    return robots_guard.guard(client, FEED, log=log)


def api_url(path, params=None):
    """https://api.openparliament.ca<path>?<params>&version=v1. Refuses /search
    and any other host."""
    parts = urlsplit(path)
    if parts.netloc and parts.netloc != API_HOST:
        raise ValueError("not the openparliament.ca API: {0}".format(path))
    if parts.path.startswith("/search"):
        raise ValueError("/search is disallowed by openparliament.ca's robots.txt")
    query = dict(parse_qsl(parts.query))
    query.update({k: v for k, v in (params or {}).items() if v is not None})
    query["version"] = "v1"
    return "{0}{1}?{2}".format(API, parts.path, urlencode(sorted(query.items())))


def paged(client, path, params, slug, archive=False):
    """Every object of a listing, following pagination.next_url."""
    url, out, n = api_url(path, params), [], 0
    while url and n < MAX_PAGES:
        n += 1
        got = client.get_json(url, FEED, "{0}-p{1}".format(slug, n), archive=archive) or {}
        out.extend(got.get("objects") or [])
        nxt = (got.get("pagination") or {}).get("next_url")
        url = api_url(nxt) if nxt else None
    return out


def en(value):
    """{'en': x, 'fr': y} -> x; a plain string as it is."""
    if isinstance(value, dict):
        return value.get("en")
    return value


def slug_of(url):
    """'/politicians/ziad-aboultaif/' -> 'ziad-aboultaif'."""
    bits = [b for b in (url or "").split("/") if b]
    return bits[-1] if len(bits) >= 2 and bits[0] == "politicians" else None


def party_name(short):
    short = (short or "").strip() or None
    return PARTIES.get(short, short) if short else None


# ------------------------------------------------------------------- the trigger

REFUSED = re.compile(r"HTTP(?: Error)? (?:401|403|429)\b|not asked|closed for this run|refused", re.I)


def house_refused(conn, today, feeds, hosts=HOUSE_HOSTS):
    """True when the House refused us today: one of `hosts` closed in this
    job's shared breaker file (PM_HOST_BREAKER), or a gap recorded today by one
    of `feeds` naming one of `hosts` that is a refusal (401/403/429, a closed
    host). Never asks the House itself."""
    path = os.environ.get(BREAKER_ENV)
    if path and any(h in _shared_closed(path) for h in hosts):
        return True
    marks = ",".join("?" * len(feeds))
    for (detail,) in conn.execute("SELECT detail FROM gaps WHERE edition=? AND feed IN ({0})".format(marks),
                                  (today,) + tuple(feeds)):
        if any(h in (detail or "") for h in hosts) and REFUSED.search(detail or ""):
            return True
    return False


def one_gap(conn, today, what, exc, log=print):
    """One record that could not be read: a gap, and the run goes on. True
    when the API refuses us (robots, 429, the breaker): stop asking."""
    db.record_gaps(conn, FEED, ["openparliament.ca {0}: {1}".format(what, exc)], edition=today)
    log("  [gap] ca-openparliament: {0}: {1}".format(what, str(exc)[:120]))
    return bool(getattr(exc, "host_skipped", False) or isinstance(exc, robots_guard.RobotsRefused)
                or refusal_status(exc))


# ------------------------------------------------------------------- 1. the roster

def known_politicians(conn):
    return {r[0]: {"person_id": r[1], "memberships": json.loads(r[2] or "{}"), "party": r[3]}
            for r in conn.execute("SELECT slug, person_id, memberships, party FROM ca_openparl_politicians")}


def remember(conn, slug, pid, today, name=None, riding=None, province=None, party=None,
             parl_mp_id=None, memberships=None, how=None):
    conn.execute(
        "INSERT INTO ca_openparl_politicians (slug, person_id, parl_mp_id, name, riding, province, "
        "party, memberships, how, read_at) VALUES (?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(slug) DO UPDATE SET person_id=excluded.person_id, "
        "parl_mp_id=COALESCE(excluded.parl_mp_id, ca_openparl_politicians.parl_mp_id), "
        "name=COALESCE(excluded.name, ca_openparl_politicians.name), "
        "riding=COALESCE(excluded.riding, ca_openparl_politicians.riding), "
        "province=COALESCE(excluded.province, ca_openparl_politicians.province), "
        "party=COALESCE(excluded.party, ca_openparl_politicians.party), "
        "memberships=COALESCE(excluded.memberships, ca_openparl_politicians.memberships), "
        "how=COALESCE(excluded.how, ca_openparl_politicians.how), read_at=excluded.read_at",
        (slug, pid, parl_mp_id, name, riding, province, party,
         json.dumps(memberships) if memberships is not None else None, how, today))


def detail(client, slug):
    """(parl_mp_id or None, {membership url: party}) from /politicians/<slug>/."""
    got = client.get_json(api_url("/politicians/{0}/".format(slug)), FEED, "politician-" + slug,
                          archive=False) or {}
    ids = (got.get("other_info") or {}).get("parl_mp_id") or []
    if not isinstance(ids, list):
        ids = [ids]
    pid = str(ids[0]).strip() if ids and str(ids[0]).strip().isdigit() else None
    ships = {}
    for m in got.get("memberships") or []:
        if m.get("url"):
            ships[m["url"]] = party_name(en((m.get("party") or {}).get("short_name")))
    return pid, ships, got


class Members:
    """ca_members by folded name and by folded (name, riding)."""

    def __init__(self, conn):
        self.ids, self.by_name, self.by_both = set(), {}, {}
        for pid, name, riding in conn.execute("SELECT person_id, name, constituency FROM ca_members"):
            self.ids.add(pid)
            if name:
                self.by_name.setdefault(han.fold(name), set()).add(pid)
                if riding:
                    self.by_both.setdefault((han.fold(name), han.fold(riding)), set()).add(pid)

    def match(self, name, riding):
        """(person_id, how): name AND riding, else a UNIQUE name. A riding
        alone never matches: a by-election winner sits in a departed
        member's riding."""
        hits = self.by_both.get((han.fold(name), han.fold(riding))) or set()
        if len(hits) == 1:
            return next(iter(hits)), "name+riding"
        hits = self.by_name.get(han.fold(name)) or set()
        if len(hits) == 1:
            return next(iter(hits)), "name"
        return None, None


def resolve_new(conn, client, slug, today, log=print):
    """A politician we have not matched: the House's PersonId from their detail
    record, else an 'openparliament:<slug>' key (a key, never a House id)."""
    pid, ships, got = detail(client, slug)
    how = "parl_mp_id" if pid else "slug"
    return (pid or "openparliament:" + slug), how, ships, got


def store_member(conn, pid, name, party, riding, province, today):
    """A member new to ca_members is inserted with source='openparliament'; an
    existing one keeps the House's own name and riding (as_of NULL never
    outranks a House row: ca_store.MEMBER_UPSERT)."""
    new = conn.execute("SELECT 1 FROM ca_members WHERE person_id=?", (pid,)).fetchone() is None
    conn.execute(ca_store.MEMBER_UPSERT, (pid, name, party, riding, province, today, today, None))
    if new:
        conn.execute("UPDATE ca_members SET source=? WHERE person_id=?", (SOURCE, pid))
    return new


def pull_roster(conn, client, today, log=print, budget=None):
    """Reconcile the current MPs with ca_members. Returns a report dict:
    listed, matched, added [(name, riding, person_id)], departed [(name,
    riding, person_id)], unresolved (detail reads not made: budget)."""
    current = paged(client, "/politicians/", {"limit": 500}, "politicians")
    members, known = Members(conn), known_politicians(conn)
    report = {"listed": len(current), "matched": 0, "added": [], "departed": [], "unresolved": 0}
    seen = set()
    for mp in current:
        slug = slug_of(mp.get("url"))
        if not slug:
            continue
        name = mp.get("name")
        riding = en((mp.get("current_riding") or {}).get("name"))
        prov_code = (mp.get("current_riding") or {}).get("province")
        province = PROVINCES.get(prov_code, prov_code)
        party = party_name(en((mp.get("current_party") or {}).get("short_name")))
        pid, how, ships = (known.get(slug) or {}).get("person_id"), None, None
        if not pid:
            pid, how = members.match(name, riding)
        if not pid:
            if budget is not None and budget.exhausted():
                report["unresolved"] += 1
                continue
            pid, how, ships, _ = resolve_new(conn, client, slug, today, log)
        remember(conn, slug, pid, today, name=name, riding=riding, province=province, party=party,
                 parl_mp_id=pid if how == "parl_mp_id" else None, memberships=ships, how=how)
        if store_member(conn, pid, name, party, riding, province, today):
            report["added"].append((name, riding, pid))
            members.ids.add(pid)
        else:
            report["matched"] += 1
        seen.add(pid)
        # Commit per item: never hold the write lock across a request (24 October 2026: Chris, 'fix the Ecuador lock issue now').
        conn.commit()
    if len(seen) >= MIN_ROSTER and not report["unresolved"]:
        for pid, name, riding in conn.execute(
                "SELECT person_id, name, constituency FROM ca_members WHERE sitting=1").fetchall():
            if pid not in seen:
                report["departed"].append((name, riding, pid))
        conn.execute("UPDATE ca_members SET sitting=0 WHERE sitting=1")
        conn.executemany("UPDATE ca_members SET sitting=1 WHERE person_id=?", [(p,) for p in seen])
    else:
        log("  roster: {0} resolved of {1} listed; sitting flags left as they were".format(
            len(seen), len(current)))
    conn.commit()
    return report


# ------------------------------------------------------------------- 2. divisions

def division_from_api(v):
    """A /votes/ object in tools/ca_rollcalls.parse_divisions' shape."""
    session = str(v.get("session") or "")
    parl, sess = rc.parse_session(session)
    bill = None
    bits = [b for b in (v.get("bill_url") or "").split("/") if b]
    if len(bits) == 3 and bits[0] == "bills":
        bill = bits[2].upper()
    result = v.get("result")
    return {"parliament": parl, "session": sess, "number": int(v["number"]),
            "date": v.get("date"), "subject": en(v.get("description")),
            "result": RESULTS.get(result, result), "yeas": v.get("yea_total"),
            "nays": v.get("nay_total"), "paired": v.get("paired_total"),
            "doc_type": None, "bill_number": bill}


def person_for(conn, client, slug, today, cache, budget=None):
    """(person_id, memberships, party) for a ballot's politician, learned once."""
    if slug in cache:
        return cache[slug]
    row = known_politicians(conn).get(slug)
    if row and row["person_id"]:
        cache[slug] = (row["person_id"], row["memberships"] or {}, row["party"])
        return cache[slug]
    if budget is not None and budget.exhausted():
        return None, {}, None
    pid, how, ships, got = resolve_new(conn, client, slug, today)
    ships = ships or {}
    latest = (got.get("memberships") or [{}])[0] if got.get("memberships") else {}
    riding = en((latest.get("riding") or {}).get("name"))
    prov = (latest.get("riding") or {}).get("province")
    party = party_name(en(((latest.get("party") or {}).get("short_name"))))
    remember(conn, slug, pid, today, name=got.get("name"), riding=riding,
             province=PROVINCES.get(prov, prov), party=party,
             parl_mp_id=pid if how == "parl_mp_id" else None, memberships=ships, how=how)
    store_member(conn, pid, got.get("name"), party, riding, PROVINCES.get(prov, prov), today)
    conn.commit()
    cache[slug] = (pid, ships, party)
    return cache[slug]


def participants(conn, client, ballots, today, budget=None):
    """/votes/ballots/ objects -> tools/ca_rollcalls participants. The party is
    the caucus of the membership the ballot was cast in (party AT THE VOTE)
    when we hold it, else the politician's current party. Name and riding go
    in only for a member new to ca_members."""
    out, cache = [], {}
    for b in ballots:
        position = BALLOTS.get(b.get("ballot"))
        slug = slug_of(b.get("politician_url"))
        if not position or not slug:
            continue
        pid, ships, party = person_for(conn, client, slug, today, cache, budget)
        conn.commit()
        if not pid:
            continue
        party = ships.get(b.get("politician_membership_url")) or party
        out.append({"person_id": pid, "name": None, "party": party, "constituency": None,
                    "province": None, "position": position})
    return out


def pull_divisions(conn, client, today, session=CURRENT_SESSION, tax=None, wl=None,
                   log=print, budget=None):
    """New divisions after the last stored, then positions on our ground.
    Returns (listed, ours, fetched, gaps)."""
    tax = tax if tax is not None else filt.load_taxonomy(rc.TAXONOMY)
    wl = wl if wl is not None else filt.load_watchlist(rc.WATCHLIST)
    parl, sess = rc.parse_session(session)
    last = conn.execute("SELECT MAX(number) FROM ca_divisions WHERE chamber='commons' AND "
                        "parliament=? AND session=?", (parl, sess)).fetchone()[0] or 0
    rows = paged(client, "/votes/", {"session": session, "number__gt": last, "limit": 500},
                 "votes-" + session)
    ours = 0
    for v in sorted(rows, key=lambda x: int(x.get("number") or 0)):
        d = division_from_api(v)
        if (d["parliament"], d["session"]) != (parl, sess) or d["number"] <= last:
            continue
        res = rc.classify_division(tax, wl, d["subject"], parl, sess, d["bill_number"])
        key = rc.store_division(conn, d, res, today)
        conn.execute("UPDATE ca_divisions SET source=? WHERE division_key=?", (SOURCE, key))
        if rc.on_our_ground(res.issue_areas):
            ours += 1
        conn.commit()
    conn.commit()
    want = conn.execute("SELECT division_key, parliament, session, number, areas FROM ca_divisions "
                        "WHERE chamber='commons' AND parliament=? AND session=? AND positions_fetched=0 "
                        "AND source=? ORDER BY number", (parl, sess, SOURCE)).fetchall()
    fetched, gaps = fetch_ballots(conn, client, today, want, log=log, budget=budget)
    return len(rows), ours, fetched, gaps


def fetch_ballots(conn, client, today, want, log=print, budget=None):
    """Each member's ballot for the given (key, parliament, session, number,
    areas) rows on our ground -> ca_votes, positions_fetched=1. Returns
    (fetched, gaps)."""
    fetched = gaps = 0
    for key, parl, sess, number, areas in want:
        if not rc.on_our_ground(json.loads(areas or "[]")):
            continue
        if budget is not None and budget.exhausted():
            log(budget.disclose("openparliament ballots", fetched))
            break
        try:
            ballots = paged(client, "/votes/ballots/",
                            {"vote": "/votes/{0}-{1}/{2}/".format(parl, sess, number), "limit": 500},
                            "ballots-" + key)
            people = participants(conn, client, ballots, today, budget)
        except FetchError as exc:
            rc._gap(conn, today, "{0} (openparliament.ca): {1}".format(key, exc))
            conn.commit()
            log("  [gap] {0}: {1}".format(key, str(exc)[:80]))
            gaps += 1
            if getattr(exc, "host_skipped", False):
                break
            continue
        if not people:
            rc._gap(conn, today, "{0} (openparliament.ca): no ballots returned".format(key))
            conn.commit()
            gaps += 1
            continue
        short = tally_short(conn, key, people)
        if short:
            # A ballot whose member could not be resolved (a budget that ran
            # out, an unknown politician) is dropped by participants(); storing
            # the rest would mark the division read with half its members
            # (23 October 2026: 80-84 stored of 159-170). Left pending instead.
            rc._gap(conn, today, "{0} (openparliament.ca): ballots short of the tally ({1})".format(key, short))
            conn.commit()
            log("  [gap] {0}: ballots short of the tally ({1}); left for the next run".format(key, short))
            gaps += 1
            continue
        rc.store_positions(conn, key, people, today)
        conn.commit()
        fetched += 1
    return fetched, gaps


def tally_short(conn, key, people):
    """'' when the resolved ballots match the stored Yea and Nay totals, else
    what is missing ('Yea 80 of 159, Nay 84 of 170')."""
    row = conn.execute("SELECT yeas, nays FROM ca_divisions WHERE division_key=?", (key,)).fetchone()
    if not row:
        return ""
    got = {"Yea": 0, "Nay": 0}
    for p in people:
        if p["position"] in got:
            got[p["position"]] += 1
    out = ["{0} {1} of {2}".format(side, got[side], want) for side, want in (("Yea", row[0]), ("Nay", row[1]))
           if want is not None and got[side] < int(want)]
    return ", ".join(out)


def backfill_ballots(conn, client, today, log=print, budget=None):
    """The ballots of every STORED House division on our ground that has none
    (23 October 2026). A division that gained an area by reclassification
    after its session ended keeps positions_fetched=0 for ever: the House's
    collector fetches only the current session's, and the House refuses us
    since 21 October. 149 such divisions on 22 October, 2010 onwards, so a
    reading on any of them placed nobody. Any session, any source; the
    Senate's are not on openparliament.ca and are left alone. Returns
    (wanted, fetched, gaps)."""
    want = conn.execute(
        "SELECT division_key, parliament, session, number, areas FROM ca_divisions "
        "WHERE chamber='commons' AND positions_fetched=0 AND areas IS NOT NULL "
        "AND areas NOT IN ('', '[]') ORDER BY parliament, session, number").fetchall()
    want = [w for w in want if rc.on_our_ground(json.loads(w[4] or "[]"))]
    log("ca-openparliament: {0} stored House division(s) on our ground without ballots".format(len(want)))
    fetched, gaps = fetch_ballots(conn, client, today, want, log=log, budget=budget)
    return len(want), fetched, gaps


# ------------------------------------------------------------------- 3. speeches

PARA = re.compile(r"</p\s*>|<br\s*/?>", re.I)
TAG = re.compile(r"<[^>]+>")


def text_of(content):
    paras = [" ".join(htmlmod.unescape(TAG.sub(" ", p)).split()) for p in PARA.split(content or "")]
    return "\n".join(p for p in paras if p)


def intervention(s, person_id=None):
    """A /speeches/ object in tools/ca_hansard.parse_sitting's shape."""
    h2, h3 = en(s.get("h2")), en(s.get("h3"))
    subject = " — ".join(x for x in (h2, h3) if x) or None
    hit = han.BILL.search(" ".join(x for x in (h2, h3) if x))
    when = (s.get("time") or "")[11:16] or None
    sid = str(s.get("source_id") or "").strip()
    return {"id": sid or "openparliament:" + (s.get("url") or ""), "kind": None, "db_id": None,
            "aff_type": None, "label": en(s.get("attribution")), "text": text_of(en(s.get("content"))),
            "rubric": en(s.get("h1")), "subject": subject,
            "bill": "{0}-{1}".format(hit.group(1), hit.group(2)) if hit else None,
            "time": when, "person_id": person_id}


def pull_speeches(conn, client, today, session=CURRENT_SESSION, limit=DEFAULT_SITTINGS,
                  tax=None, wl=None, log=print, budget=None):
    """The sittings after the last read, oldest first, through
    tools/ca_hansard.store_sitting. Returns (read, stored, gaps)."""
    tax = tax if tax is not None else filt.load_taxonomy(han.TAXONOMY)
    wl = wl if wl is not None else filt.load_watchlist(han.WATCHLIST)
    parl, sess = han.parse_session(session)
    last = conn.execute("SELECT MAX(date) FROM ca_sittings WHERE parliament=? AND session=?",
                        (parl, sess)).fetchone()[0]
    top = conn.execute("SELECT MAX(number) FROM ca_sittings WHERE parliament=? AND session=?",
                       (parl, sess)).fetchone()[0] or 0
    debates = paged(client, "/debates/", {"session": session, "date__gt": last, "limit": 100},
                    "debates-" + session)
    debates = sorted((d for d in debates if str(d.get("number") or "").isdigit()
                      and int(d["number"]) > top), key=lambda d: int(d["number"]))
    roster, slugs = han.Roster(conn), {s: v["person_id"] for s, v in known_politicians(conn).items()}
    read = stored = gaps = 0
    for deb in debates[:limit]:
        if budget is not None and budget.exhausted():
            log(budget.disclose("openparliament sittings", read))
            break
        number = int(deb["number"])
        key = "{0}-{1}-{2}".format(parl, sess, number)
        try:
            speeches = paged(client, "/speeches/", {"document": deb.get("url"), "limit": 500},
                             "speeches-" + key)
        except FetchError as exc:
            conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                         (today, FEED, "{0}: {1}".format(key, exc)))
            conn.commit()
            log("  [gap] sitting {0}: {1}".format(key, str(exc)[:80]))
            gaps += 1
            break               # sittings are read in order; never skip one
        if not speeches:
            conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                         (today, FEED, "{0}: no speeches published yet".format(key)))
            conn.commit()
            gaps += 1
            break
        ivs = [intervention(s, slugs.get(slug_of(s.get("politician_url")))) for s in speeches]
        t = han.store_sitting(conn, key, parl, sess, number, deb.get("date"), ivs, tax, wl, today, roster)
        conn.execute("UPDATE ca_sittings SET source=? WHERE sitting_key=?", (SOURCE, key))
        conn.executemany("UPDATE ca_speeches SET source=? WHERE speech_id=?",
                         [(SOURCE, iv["id"]) for iv in ivs])
        # The written questions in the same sitting, from every statement read
        # (not only those on our ground): no further request.
        q = store_written(conn, written_questions([statement(s) for s in speeches]), session,
                          deb.get("date"), today, slugs)
        # The Business of the House exchange, if the sitting has one (10).
        store_business(conn, business_statements(speeches, slugs), deb.get("date"), key,
                       deb.get("url"), today)
        conn.commit()
        log("  {0} {1}: {2} speeches, {3} chair, {4} on our ground (openparliament.ca){5}".format(
            key, deb.get("date"), t["interventions"], t["chair"], t["stored"],
            "; written questions: {0}".format(q) if any(q.values()) else ""))
        read += 1
        stored += t["stored"]
    return read, stored, gaps


# ------------------------------------------------------------------- 4. bills

# LEGISinfo's own words for openparliament.ca's status_code (LEGISinfo's
# code, republished). Each pair was SEEN on 22 October 2026: the code on a
# bill's openparliament.ca record beside the words LEGISinfo had given the
# same bill in ca_bills (C-9 RoyalAssentGiven, 'Royal assent received'; C-34
# HouseAt2ndReading; S-231 SenateAt2ndReading; S-235 SenateInCommittee; C-212
# OutsideOrderPrecedence; C-218 BillDefeated). A code not here keeps
# openparliament.ca's own words (status.en), never a guess at LEGISinfo's.
STATUSES = {"RoyalAssentGiven": "Royal assent received",
            "HouseAt2ndReading": "At second reading in the House of Commons",
            "SenateAt2ndReading": "At second reading in the Senate",
            "SenateInCommittee": "At consideration in committee in the Senate",
            "OutsideOrderPrecedence": "Outside the Order of Precedence",
            "BillDefeated": "Bill defeated"}
# C-1 and S-1 are each session's pro forma bills (LEGISinfo's IsProForma,
# which tools/ca_rollcalls.pull_bills skips): never debated, never stored.
PRO_FORMA = ("C-1", "S-1")


def status_words(d):
    code = d.get("status_code")
    return STATUSES.get(code) or en(d.get("status")) or None


def bill_type(d):
    """LEGISinfo's document type where openparliament.ca's flags decide it: a
    House bill is a government or a private member's bill; a Senate bill that
    is not the government's may be public or private, so it gets none."""
    home, pmb = d.get("home_chamber"), d.get("private_member_bill")
    if pmb is None or home not in ("House", "Senate"):
        return None, None
    if not pmb:
        return "{0} Government Bill".format(home), 1
    return ("Private Member’s Bill", 0) if home == "House" else (None, 0)


def bill_detail(client, session, number):
    return client.get_json(api_url("/bills/{0}/{1}/".format(session, number)), FEED,
                           "bill-{0}-{1}".format(session, number), archive=False) or {}


def sponsor_of(conn, client, d, today, cache, budget=None):
    """(name, person_id) of the MP openparliament.ca links as the sponsor:
    the politician's House PersonId (ca_openparl_politicians, else their
    detail record), never a name match. A Senate bill links none."""
    slug = slug_of(d.get("sponsor_politician_url"))
    if not slug:
        return None, None
    pid, _, _ = person_for(conn, client, slug, today, cache, budget)
    if not pid:
        return None, None
    row = conn.execute("SELECT name FROM ca_members WHERE person_id=?", (pid,)).fetchone()
    return (row[0] if row else None), pid


def _parl_sess(code):
    """(parliament, session) of a '45-1' code. A named helper so the write-hold
    scan (src/write_hold_scan.py) does not take a session string for an HTTP
    session (24 October 2026)."""
    return rc.parse_session(code)


def link_votes(conn, d, session):
    """A stored division with no bill gains the bill whose record lists it.
    Returns how many."""
    parl, sess = _parl_sess(session)
    n = 0
    for url in d.get("vote_urls") or []:
        bits = [b for b in url.split("/") if b]
        if len(bits) == 3 and bits[0] == "votes" and bits[1] == session and bits[2].isdigit():
            n += conn.execute("UPDATE ca_divisions SET bill_number=? WHERE division_key=? AND "
                              "bill_number IS NULL", (d.get("number"),
                                                      rc.division_key(parl, sess, int(bits[2])))
                              ).rowcount
    return n


def pull_bills(conn, client, today, session=CURRENT_SESSION, tax=None, wl=None, log=print,
               budget=None):
    """The session's bills from openparliament.ca. Returns a report dict:
    listed, added [numbers], ours, read (detail records), changed [(number,
    old status, new status)], sponsors, votes."""
    tax = tax if tax is not None else filt.load_taxonomy(rc.TAXONOMY)
    wl = wl if wl is not None else filt.load_watchlist(rc.WATCHLIST)
    parl, sess = rc.parse_session(session)
    listed = paged(client, "/bills/", {"session": session, "limit": 500}, "bills-" + session)
    have = {r[0] for r in conn.execute("SELECT number FROM ca_bills WHERE parliament=? AND session=?",
                                       (parl, sess))}
    report = {"listed": len(listed), "added": [], "ours": 0, "read": 0, "changed": [],
              "sponsors": 0, "votes": 0, "gaps": 0}
    cache, numbers = {}, []
    for b in listed:
        number = (b.get("number") or "").upper()
        if not number or number in PRO_FORMA:
            continue
        numbers.append(number)
        key = "{0}-{1}/{2}".format(parl, sess, number)
        if number in have:
            conn.execute("UPDATE ca_bills SET last_seen=? WHERE bill_key=?", (today, key))
            continue
        # A bill LEGISinfo has not given us: its detail record first, so it
        # is classified on both its titles, as LEGISinfo's are.
        if budget is not None and budget.exhausted():
            log(budget.disclose("openparliament new bills", len(report["added"])))
            break
        conn.commit()
        try:
            d = bill_detail(client, session, number)
        except FetchError as exc:
            report["gaps"] += 1
            if one_gap(conn, today, "bill {0}".format(number), exc, log):
                conn.commit()
                return report   # the API refuses us: ask it nothing more this run
            continue            # never stored half-read: asked again next run
        report["read"] += 1
        long_title, short = en(b.get("name")), en(d.get("short_title")) or None
        res = ca_store.correct_areas(rc.classify(tax, wl, long_title or "", short or ""),
                                     parl, sess, number)
        kind, gov = bill_type(d)
        name, pid = sponsor_of(conn, client, d, today, cache, budget)
        conn.execute(
            "INSERT INTO ca_bills (bill_key, parliament, session, number, legisinfo_id, long_title, "
            "short_title, status, is_government, sponsor, sponsor_person_id, bill_type, "
            "introduced_at, areas, matched_terms, tier, first_seen, last_seen, source) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (key, parl, sess, number, str(b.get("legisinfo_id") or "") or None, long_title, short,
             status_words(d), gov, name, pid, kind, b.get("introduced"),
             json.dumps(res.issue_areas or []),
             json.dumps((res.matched_terms or []) + (res.watchlist_hits or [])), res.tier,
             today, today, SOURCE))
        report["added"].append(number)
        report["votes"] += link_votes(conn, d, session)
        report["sponsors"] += 1 if pid else 0
        have.add(number)
    conn.commit()
    # Every stored bill of the session on our ground, in detail: its status,
    # and what LEGISinfo had not given (short title, type, sponsor).
    rows = conn.execute("SELECT bill_key, number, areas, status, short_title, is_government, bill_type, "
                        "sponsor_person_id, source FROM ca_bills WHERE parliament=? AND session=? "
                        "ORDER BY number", (parl, sess)).fetchall()
    for key, number, areas, status, short, gov, kind, pid, source in rows:
        if not rc.on_our_ground(json.loads(areas or "[]")):
            continue
        report["ours"] += 1
        if number in report["added"] or number not in numbers:
            continue
        if budget is not None and budget.exhausted():
            log(budget.disclose("openparliament bill records", report["read"]))
            break
        conn.commit()
        try:
            d = bill_detail(client, session, number)
        except FetchError as exc:
            report["gaps"] += 1
            if one_gap(conn, today, "bill {0}".format(number), exc, log):
                break
            continue
        report["read"] += 1
        new = status_words(d)
        sets, args = [], []
        if new and new != status:
            sets.append("status=?")
            args.append(new)
            report["changed"].append((number, status, new))
        if not short and en(d.get("short_title")):
            sets.append("short_title=?")
            args.append(en(d.get("short_title")))
        k, g = bill_type(d)
        if kind is None and k:
            sets.append("bill_type=?")
            args.append(k)
        if gov is None and g is not None:
            sets.append("is_government=?")
            args.append(g)
        if not pid:
            name, spid = sponsor_of(conn, client, d, today, cache, budget)
            if spid:
                sets += ["sponsor=?", "sponsor_person_id=?"]
                args += [name, spid]
                report["sponsors"] += 1
        if sets:
            conn.execute("UPDATE ca_bills SET {0}, source=? WHERE bill_key=?".format(", ".join(sets)),
                         args + [SOURCE, key])
        report["votes"] += link_votes(conn, d, session)
        conn.commit()
    return report


# ------------------------------------------------------------------- 5. written questions

ORDER_PAPER = "questions on the order paper"
RETURNS = "questions passed as orders for returns"


def qa_section(h2):
    """The written-question rubric an h2 names, or None. The Hansard prints
    the returns heading both ways: "Questions Passed as Orders for Returns"
    and, in the 45th Parliament, "... Orders for Return" (4 November 2026),
    which was skipped whole until 12 November 2026."""
    h = " ".join((h2 or "").split()).casefold()
    if h == ORDER_PAPER:
        return ORDER_PAPER
    if re.fullmatch(r"questions passed as orders? for returns?", h):
        return RETURNS
    return None
QNUM = re.compile(r"Question\s+No\.?\s*(\d+)", re.I)
# "the following questions will be answered today: Nos. 1525 to 1528, 1531
# ... and 1691." / "if the government's responses to Questions Nos. 1529,
# 1544 ... could be made orders for returns" (the Parliamentary Secretary's
# words, as printed).
ANSWERED_TODAY = re.compile(r"answered today:?\s*(Nos?\.\s*[\d,;\s]+(?:(?:to|and)\s*[\d,;\s]+)*)",
                            re.I)
AS_RETURNS = re.compile(r"Questions?\s+(Nos?\.\s*[\d,;\s]+(?:(?:to|and)\s*[\d,;\s]+)*)"
                        r".{0,80}?orders? for returns?", re.I | re.S)
NUM_RANGE = re.compile(r"(\d+)(?:\s+to\s+(\d+))?")
RETURN_TABLED = re.compile(r"^\(?\s*Return tabled\s*\)?\.?$", re.I)


def numbers_in(text):
    """'Nos. 1525 to 1528, 1531 and 1691' -> [1525, 1526, 1527, 1528, 1531, 1691]."""
    out = []
    for a, b in NUM_RANGE.findall(text or ""):
        lo, hi = int(a), int(b) if b else int(a)
        if hi < lo or hi - lo > 500:
            hi = lo             # never a runaway range from a misread
        out += [n for n in range(lo, hi + 1) if n not in out]
    return out


def statement(s):
    """A /speeches/ object as the written-question reader takes it."""
    return {"h1": en(s.get("h1")), "h2": en(s.get("h2")), "h3": en(s.get("h3")),
            "label": en(s.get("attribution")), "text": text_of(en(s.get("content"))),
            "slug": slug_of(s.get("politician_url")), "procedural": bool(s.get("procedural")),
            "url": s.get("url")}


def written_questions(statements):
    """[question dict] from one sitting's statements, in order. A question
    printed with its answer: {number, section, asker, slug, text, answerer,
    answer, returned}; a number only (the government's list of those answered
    today, or tabled as returns): {number, section, listed: True}."""
    out, by_num = [], {}

    def entry(num, section):
        if (num, section) not in by_num:
            by_num[(num, section)] = {"number": num, "section": section, "asker": None, "slug": None,
                                      "text": None, "answerer": None, "answer": None,
                                      "returned": False, "listed": False, "url": None}
            out.append(by_num[(num, section)])
        return by_num[(num, section)]

    for st in statements:
        section = qa_section(st.get("h2"))
        if section is None:
            continue
        kind = "return" if section == RETURNS else "answer"
        text = (st.get("text") or "").strip()
        hit = QNUM.search(st.get("h3") or "")
        if not hit:
            for rx, k in ((ANSWERED_TODAY, "answer"), (AS_RETURNS, "return")):
                for m in rx.finditer(text):
                    for n in numbers_in(m.group(1)):
                        e = entry(n, k)
                        e["listed"] = True
            continue
        e = entry(int(hit.group(1)), kind)
        if RETURN_TABLED.match(text):
            e["returned"] = True
        elif e["text"] is None and not st.get("procedural"):
            e.update(asker=st.get("label") or None, slug=st.get("slug"), text=text or None,
                     url=st.get("url"))
        elif not st.get("procedural"):
            e["answerer"] = e["answerer"] or st.get("label") or None
            e["answer"] = "\n".join(x for x in (e["answer"], text) if x) or None
    return out


class OpenparliamentAnswers(pqa.CanadaReader):
    """pq_answers for a written question read from the Hansard openparliament.ca
    republishes: reader_version says so."""
    version = "openparliament-1"


def _house_answer(conn, key):
    """The House's own answer row for `key` (pq_answers from
    tools/ca_chamber.py, status answered) as (answer_text, refs, ministry),
    or None. Never overwritten from here, except that the 45th Parliament's
    House pages hold no answer text (it is not on ourcommons.ca), so a text
    the Hansard prints fills that one gap (12 November 2026: Chris, find
    another way to the answers)."""
    row = conn.execute("SELECT reader_version, status, answer_text, refs, ministry FROM pq_answers "
                       "WHERE cc='ca' AND question_key=?", (key,)).fetchone()
    if not row or str(row[0]) == OpenparliamentAnswers.version or row[1] != "answered":
        return None
    return row[2], row[3], row[4]


def store_written(conn, found, session, date, today, slugs=None, taxes=None):
    """Store what written_questions() found in one sitting of `session`, dated
    `date`. Returns counts {printed, ours, marked}.

    A question printed with its text is classified on its own words, as
    tools/ca_chamber.py classifies the House's pages, and kept only on our
    ground: ca_questions (source openparliament; a row the House's own pages
    wrote keeps its words, dates and source and gains only the answer date)
    and pq_answers (the answer as printed, or "Return tabled"). A number
    alone marks the stored question of ours with that number answered that
    day, never anything else. A question the House's own pages stored, with
    an answer the House's reader holds, keeps that answer (22 October 2026:
    Chris, the backfill never overwrites House-sourced rows); it gains only
    the answer date it lacked."""
    slugs = slugs or {}
    parl, sess = _parl_sess(session)
    counts = {"printed": 0, "ours": 0, "marked": 0}
    if not found:
        return counts
    reader = OpenparliamentAnswers(None)
    taxes = taxes if taxes is not None else cs.load_taxonomies("ca")
    for q in found:
        key = "{0}-{1}/q-{2}".format(parl, sess, q["number"])
        house = None
        stored = conn.execute("SELECT answered, source FROM ca_questions WHERE question_id=?",
                              (key,)).fetchone()
        if q["text"]:
            counts["printed"] += 1
            title = pqa.title_of(q["text"])
            m = cs.classify_question(taxes, title, q["text"][:cs.QUESTION_TEXT_CAP])
            if not m and stored is None:
                continue
            pid = slugs.get(q["slug"]) if q["slug"] else None
            url = pqa.PAGE.format(key) if (parl, sess) >= (45, 1) else (
                "https://openparliament.ca" + q["url"] if q.get("url") else None)
            if stored is None:
                conn.execute(
                    "INSERT INTO ca_questions (question_id, kind, date, title, text, asker, party, "
                    "addressee, answered, url, areas, matched_terms, tier, first_seen, last_seen, "
                    "source) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (key, "written", date, title, q["text"][:cs.QUESTION_TEXT_CAP],
                     han.parse_label(q["asker"] or "")[0] or q["asker"], None, None, date, url,
                     cs.dumps(m.areas), json.dumps(m.terms, ensure_ascii=False), m.tier, today,
                     today, SOURCE))
                row = {"key": key, "date": date, "title": title, "areas": cs.dumps(m.areas)}
            else:
                conn.execute("UPDATE ca_questions SET answered=COALESCE(answered, ?), last_seen=? "
                             "WHERE question_id=?", (date, today, key))
                r = conn.execute("SELECT date, title, areas FROM ca_questions WHERE question_id=?",
                                 (key,)).fetchone()
                row = {"key": key, "date": r[0], "title": r[1], "areas": r[2]}
                house = _house_answer(conn, key) if stored[1] != SOURCE else None
                if house is not None and (house[0] or not q["answer"]):
                    counts["ours"] += 1
                    continue
                if house is not None:
                    keep_refs, keep_ministry = json.loads(house[1] or "[]"), house[2]
            counts["ours"] += 1
            a = pq_answers.Answer(
                "answered", question_text=q["text"],
                answer_text=q["answer"] or ("Return tabled." if q["returned"] else None),
                answered=date, answered_by=q["answerer"], asker=q["asker"], asker_id=pid, url=url,
                refs=["Q-{0}".format(q["number"])] + (["Order for Return"] if q["section"] == "return"
                                                       else []), language="en")
            if house is not None:
                # The House's sessional paper number and institution stay.
                a.refs = list(dict.fromkeys(list(keep_refs) + a.refs))
                a.ministry = keep_ministry
            pq_answers.process(conn, reader, row, a, taxes, cs.empty_watchlist(), None, apply=True,
                               today=today)
        elif stored is not None and stored[0] is None:
            # A number alone: our stored question, answered (or tabled as a
            # return) that day. Its words stay the House's.
            conn.execute("UPDATE ca_questions SET answered=?, last_seen=? WHERE question_id=?",
                         (date, today, key))
            conn.execute("UPDATE pq_answers SET status='answered', answered=?, checked_at=?, "
                         "reader_version=? WHERE cc='ca' AND question_key=? AND status<>'answered'",
                         (date, today, reader.version, key))
            counts["marked"] += 1
    return counts


# ------------------------------------------------------------------- 6. MP contacts

def ourcommons_page(d):
    """The member's page on ourcommons.ca, as openparliament.ca links it (a
    link we print, never a request)."""
    for link in d.get("links") or []:
        url = (link or {}).get("url") or ""
        if urlsplit(url).netloc in COMMONS_HOSTS and "/members/" in url.lower():
            return url
    return None


def contact_row(d, pid, slug):
    """mi_contacts' fields from a politician's detail record: the office
    e-mail and Hill telephone openparliament.ca republishes for the member's
    public role, and the member's House page. Constituency offices, social
    accounts and the photograph are not read."""
    return {"member_key": pid, "member_ref": slug, "name": d.get("name"),
            "email": (d.get("email") or "").strip() or None,
            "phone": (d.get("voice") or "").strip() or None, "fax": None,
            "web": ourcommons_page(d)}


def pull_contacts(conn, client, today, log=print, budget=None, days=CONTACT_DAYS):
    """Sitting MPs' contact details, each read at most every `days`. Returns
    (read, stored, due, gaps)."""
    from src import member_intel as mi
    mi.ensure(conn)
    cutoff = (datetime.date.fromisoformat(today) - datetime.timedelta(days=days)).isoformat()
    due = conn.execute(
        "SELECT p.slug, p.person_id FROM ca_openparl_politicians p JOIN ca_members m "
        "ON m.person_id=p.person_id WHERE m.sitting=1 AND (p.contacts_read_at IS NULL OR "
        "p.contacts_read_at <= ?) ORDER BY p.contacts_read_at IS NOT NULL, p.contacts_read_at, p.slug",
        (cutoff,)).fetchall()
    read = stored = gaps = 0
    for slug, pid in due:
        if budget is not None and budget.exhausted():
            log(budget.disclose("openparliament MP contacts", read))
            break
        try:
            d = client.get_json(api_url("/politicians/{0}/".format(slug)), FEED, "politician-" + slug,
                                archive=False) or {}
        except FetchError as exc:
            gaps += 1
            if one_gap(conn, today, "contacts of {0}".format(slug), exc, log):
                break
            continue            # still due: asked again next run
        read += 1
        stored += mi.put_contact(conn, "ca", CONTACTS, contact_row(d, pid, slug), today)
        conn.execute("UPDATE ca_openparl_politicians SET contacts_read_at=? WHERE slug=?", (today, slug))
        conn.commit()
    if read:
        n = conn.execute("SELECT COUNT(*) FROM mi_contacts WHERE cc='ca' AND source=?",
                         (CONTACTS,)).fetchone()[0]
        # No credit in the note (22 October 2026: Chris, MPs' contact details
        # are freely available official information, never credited to
        # openparliament.ca); the source key above is internal provenance.
        mi.stamp_contacts(conn, "ca", CONTACTS, today, read == len(due),
                          "{0} MPs' office contact details (e-mail, Hill telephone, "
                          "House page)".format(n))
        conn.commit()
    return read, stored, len(due), gaps


# ------------------------------------------------------------------- 7. House committees

class _Spent:
    """A budget already spent: the API refused us, ask it nothing more."""

    @staticmethod
    def exhausted():
        return True


def path_bits(url):
    return [b for b in (url or "").split("/") if b]


def pull_committees(conn, client, today, session=CURRENT_SESSION, log=print, budget=None,
                    back=COMMITTEE_BACK_DAYS):
    """The House's committees and their meetings from a fortnight back on.
    Returns a report dict: committees, meetings, ahead, acronyms (detail
    records read), unkeyed (meetings with no acronym)."""
    report = {"committees": 0, "meetings": 0, "ahead": 0, "acronyms": 0, "unkeyed": 0, "gaps": 0}
    for c in paged(client, "/committees/", {"limit": 100}, "committees"):
        slug = c.get("slug") or (path_bits(c.get("url")) or [None])[-1]
        if not slug:
            continue
        parent = path_bits(c.get("parent_url"))
        conn.execute(
            "INSERT INTO ca_openparl_committees (slug, name, short_name, parent_slug, read_at) "
            "VALUES (?,?,?,?,?) ON CONFLICT(slug) DO UPDATE SET name=excluded.name, "
            "short_name=excluded.short_name, parent_slug=excluded.parent_slug, read_at=excluded.read_at",
            (slug, en(c.get("name")), en(c.get("short_name")), parent[-1] if parent else None, today))
        report["committees"] += 1
    conn.commit()
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=back)).isoformat()
    meetings = paged(client, "/committees/meetings/", {"date__gte": since, "limit": 500},
                     "meetings-" + since)
    known = {r[0]: (json.loads(r[1] or "{}"), r[2]) for r in conn.execute(
        "SELECT slug, acronyms, detail_read_at FROM ca_openparl_committees")}
    stale = (datetime.date.fromisoformat(today) - datetime.timedelta(days=ACRONYM_DAYS)).isoformat()
    for m in meetings:
        bits = path_bits(m.get("url"))         # ['committees', 'health', '45-1', '12']
        if len(bits) != 4 or not bits[3].isdigit():
            continue
        slug, sess_code, number = bits[1], bits[2], int(bits[3])
        acr, read_on = known.get(slug, ({}, None))
        if sess_code not in acr and (read_on is None or read_on <= stale) and not (
                budget is not None and budget.exhausted()):
            try:
                d = client.get_json(api_url("/committees/{0}/".format(slug)), FEED,
                                    "committee-" + slug, archive=False) or {}
            except FetchError as exc:
                report["gaps"] += 1
                if one_gap(conn, today, "committee {0}".format(slug), exc, log):
                    budget = _Spent()
                d = None
                known[slug] = (acr, today)      # once a run; asked again next run
            if d is not None:
                acr = {s.get("session"): s.get("acronym") for s in d.get("sessions") or []
                       if s.get("session") and s.get("acronym")}
                conn.execute("UPDATE ca_openparl_committees SET acronyms=?, detail_read_at=? "
                             "WHERE slug=?", (json.dumps(acr, sort_keys=True), today, slug))
                known[slug] = (acr, today)
                report["acronyms"] += 1
        acronym = acr.get(sess_code)
        key = "{0}-{1}-{2}".format(sess_code, acronym, number) if acronym else None
        report["unkeyed"] += 0 if key else 1
        conn.execute(
            "INSERT INTO ca_openparl_meetings (url, committee, acronym, session, number, date, in_camera, "
            "has_evidence, meeting_key, first_seen, read_at) VALUES (?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(url) DO UPDATE SET acronym=COALESCE(excluded.acronym, ca_openparl_meetings.acronym), "
            "date=excluded.date, in_camera=excluded.in_camera, has_evidence=excluded.has_evidence, "
            "meeting_key=COALESCE(excluded.meeting_key, ca_openparl_meetings.meeting_key), "
            "read_at=excluded.read_at",
            (m["url"], slug, acronym, sess_code, number, m.get("date"), int(bool(m.get("in_camera"))),
             int(bool(m.get("has_evidence"))), key, today, today))
        report["meetings"] += 1
        report["ahead"] += 1 if (m.get("date") or "") >= today else 0
        conn.commit()
    conn.commit()
    return report


# ------------------------------------------------------------------- 9. committee study titles

AGENDA_HEAD = re.compile(r"<h2>\s*On the agenda\s*</h2>", re.I)
ACTIVITY = re.compile(r'<a href="/committees/activities/(\d+)/">(.*?)</a>', re.S)
SCHEDULED = re.compile(r"scheduled for (\d{1,2})(?::(\d{2}))?\s*([ap])\.m\.", re.I)
MEETING_PATH = re.compile(r"/committees/[a-z0-9-]+/\d{2}-\d/\d+/")


def site_url(path):
    """https://openparliament.ca<path> for a committee meeting page, and
    nothing else: never /search, never another host."""
    parts = urlsplit(path)
    if parts.netloc and parts.netloc != SITE_HOST:
        raise ValueError("not openparliament.ca: {0}".format(path))
    if parts.path.startswith("/search"):
        raise ValueError("/search is disallowed by openparliament.ca's robots.txt")
    if not MEETING_PATH.fullmatch(parts.path):
        raise ValueError("not a committee meeting page: {0}".format(path))
    return SITE + parts.path


def parse_meeting_page(page):
    """([(activity id, title)], 'HH:MM' or None) from a meeting's page: the
    "On the agenda" links in the page's order, and the time it is
    "scheduled for" (a meeting ahead)."""
    page = page or ""
    studies = []
    m = AGENDA_HEAD.search(page)
    if m:
        stop = re.search(r"<h2|<footer", page[m.end():])
        chunk = page[m.end(): m.end() + stop.start() if stop else len(page)]
        for aid, title in ACTIVITY.findall(chunk):
            t = " ".join(htmlmod.unescape(TAG.sub(" ", title)).split())
            if t and aid not in [a for a, _t in studies]:
                studies.append((aid, t))
    tm = SCHEDULED.search(page)
    when = None
    if tm:
        h = int(tm.group(1)) % 12 + (12 if tm.group(3).lower() == "p" else 0)
        when = "{0:02d}:{1}".format(h, tm.group(2) or "00")
    return studies, when


def pull_studies(conn, client, today, log=print, budget=None, days=STUDIES_AHEAD_DAYS,
                 limit=MAX_MEETING_PAGES):
    """Each meeting ahead's study titles from its page on the main site, at
    most once a day. Returns a report dict: due, read, titled, studies, gaps."""
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    due = [r[0] for r in conn.execute(
        "SELECT url FROM ca_openparl_meetings WHERE date >= ? AND date <= ? AND "
        "(studies_read_at IS NULL OR studies_read_at < ?) ORDER BY date, url", (today, end, today))]
    report = {"due": len(due), "read": 0, "titled": 0, "studies": 0, "gaps": 0}
    for url in due[:limit]:
        if budget is not None and budget.exhausted():
            log(budget.disclose("openparliament.ca meeting pages", report["read"]))
            break
        try:
            page = client.get_text(site_url(url), FEED, "meeting-page-" + "-".join(path_bits(url)[1:]))
        except ValueError:
            continue
        except FetchError as exc:
            report["gaps"] += 1
            if one_gap(conn, today, "meeting page {0}".format(url), exc, log):
                break           # the site refuses us (robots.txt, 429, the breaker)
            continue
        studies, when = parse_meeting_page(page)
        conn.execute("DELETE FROM ca_openparl_meeting_studies WHERE meeting_url=?", (url,))
        conn.executemany(
            "INSERT INTO ca_openparl_meeting_studies (meeting_url, activity_id, title, seq, read_at) "
            "VALUES (?,?,?,?,?)", [(url, aid, t, i, today) for i, (aid, t) in enumerate(studies)])
        conn.execute("UPDATE ca_openparl_meetings SET studies_read_at=?, time=COALESCE(?, time) "
                     "WHERE url=?", (today, when, url))
        conn.commit()
        report["read"] += 1
        report["titled"] += 1 if studies else 0
        report["studies"] += len(studies)
    if len(due) > limit:
        log("  studies: {0} meeting page(s) due, {1} read this run; the rest next run".format(
            len(due), min(limit, report["read"])))
    return report


# ------------------------------------------------------------------- 10. the Business of the House

BUSINESS_HEADING = "business of the house"
HOUSE_LEADER = re.compile(r"Leader of the Government in the House", re.I)
BILL_LINK = re.compile(r'href="/bills/(\d{2}-\d)/([CS]-\d{1,4}[A-Z]?)/"')


def debate_url(date):
    """'2026-10-08' -> '/debates/2026/10/8/' (openparliament.ca's own form)."""
    d = datetime.date.fromisoformat(date)
    return "/debates/{0}/{1}/{2}/".format(d.year, d.month, d.day)


def business_statements(speeches, slugs=None):
    """Every statement under a "Business of the House" heading, in order:
    {speech_id, seq, speaker, person_id, answer, text, bills}. answer is 1
    for the Government House Leader's (or their parliamentary secretary's)."""
    out = []
    for i, s in enumerate(speeches or []):
        heads = [" ".join((en(s.get(k)) or "").split()).casefold() for k in ("h1", "h2", "h3")]
        if BUSINESS_HEADING not in heads:
            continue
        content = en(s.get("content")) or ""
        label = en(s.get("attribution")) or ""
        sid = str(s.get("source_id") or "").strip()
        out.append({"speech_id": sid or "openparliament:{0}#{1}".format(s.get("url") or "", i),
                    "seq": i, "speaker": label,
                    "person_id": (slugs or {}).get(slug_of(s.get("politician_url"))),
                    "answer": int(bool(HOUSE_LEADER.search(label))), "text": text_of(content),
                    "bills": [list(b) for b in dict.fromkeys(BILL_LINK.findall(content))]})
    return out


def store_business(conn, statements, date, key, url, today):
    """The sitting's Business of the House statements, and the ledger row."""
    for st in statements:
        conn.execute(
            "INSERT OR REPLACE INTO ca_house_business (speech_id, sitting_date, sitting_key, seq, "
            "speaker, person_id, answer, text, bills, url, read_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (st["speech_id"], date, key, st["seq"], st["speaker"], st["person_id"], st["answer"],
             st["text"], json.dumps(st["bills"]), url, today))
    if date:
        conn.execute("INSERT OR REPLACE INTO ca_house_business_read (sitting_date, url, read_at, "
                     "found) VALUES (?,?,?,?)", (date, url, today, len(statements)))
    return len(statements)


def pull_business(conn, client, today, log=print, budget=None, days=BUSINESS_DAYS):
    """The Business of the House of each Thursday sitting of the last `days`
    stored before part 3 scanned for it: one /speeches/ read each. Returns a
    report dict: due, read, found, answers, gaps."""
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=days)).isoformat()
    due = [r[0] for r in conn.execute(
        "SELECT DISTINCT s.date FROM ca_sittings s LEFT JOIN ca_house_business_read b "
        "ON b.sitting_date = s.date WHERE s.date >= ? AND s.date <= ? AND b.sitting_date IS NULL "
        "AND strftime('%w', s.date) = '4' ORDER BY s.date", (since, today))]
    report = {"due": len(due), "read": 0, "found": 0, "answers": 0, "gaps": 0}
    slugs = {s: v["person_id"] for s, v in known_politicians(conn).items()}
    for date in due:
        if budget is not None and budget.exhausted():
            log(budget.disclose("Business of the House sittings", report["read"]))
            break
        url = debate_url(date)
        try:
            speeches = paged(client, "/speeches/", {"document": url, "limit": SPEECH_PAGE},
                             "business-" + date)
        except FetchError as exc:
            report["gaps"] += 1
            if one_gap(conn, today, "Business of the House {0}".format(date), exc, log):
                break
            continue
        if not speeches:
            continue            # not published yet: asked again next run
        got = business_statements(speeches, slugs)
        store_business(conn, got, date, None, url, today)
        conn.commit()
        report["read"] += 1
        report["found"] += len(got)
        report["answers"] += sum(1 for g in got if g["answer"])
    return report


# ------------------------------------------------------------------- 8. the written-question backfill

# The sessions before the 45th Parliament since 2010 (our stored House
# Hansard starts with 40-3 on 3 March 2010), newest first. The weekly reads
# the 45th Parliament's sittings as they come; its Hansard prints the answers
# given in the House in full (88 on 15 September 2025) and the returns as
# numbers. To re-read 45-1's written questions after a reader fix:
# --backfill-sessions 45-1 (CA_QB_SESSIONS=45-1 in the job).
BACKFILL_SESSIONS = ("44-1", "43-2", "43-1", "42-1", "41-2", "41-1", "40-3")
BACKFILL_SINCE = "2010-01-01"
BACKFILL_MINUTES = 300
SPEECH_PAGE = 500           # the API's largest page
QA_SECTIONS = (ORDER_PAPER, RETURNS)


def qa_statements(client, url, slug):
    """(statements, pages): the written-question statements of one sitting
    (/speeches/?document=<url>, in the Hansard's order), read a page at a
    time and no further than the end of the rubric (h1, Routine Proceedings)
    that holds them. A sitting that prints none is read to its end."""
    out, pages, qa_h1, over = [], 0, None, False
    next_url = api_url("/speeches/", {"document": url, "limit": SPEECH_PAGE})
    while next_url and pages < MAX_PAGES and not over:
        pages += 1
        got = client.get_json(next_url, FEED, "{0}-p{1}".format(slug, pages), archive=False) or {}
        for s in got.get("objects") or []:
            h1 = (en(s.get("h1")) or "").strip()
            if qa_section(en(s.get("h2"))):
                out.append(statement(s))
                qa_h1 = qa_h1 or h1 or None
            elif out and qa_h1 and h1 and h1 != qa_h1:
                over = True     # past the rubric that held them: nothing more to read
                break
        nxt = (got.get("pagination") or {}).get("next_url")
        next_url = api_url(nxt) if nxt else None
    return out, pages


def backfill_sittings(conn, client, session, since, today, log=print):
    """[(date, url)] of the session's sittings from `since`, newest first;
    listed once per session (ca_openparl_qsessions) until every one is done."""
    row = conn.execute("SELECT since, sittings FROM ca_openparl_qsessions WHERE session=?",
                       (session,)).fetchone()
    done = conn.execute("SELECT COUNT(*) FROM ca_openparl_qbackfill WHERE session=? AND sitting_date>=?",
                        (session, since)).fetchone()[0]
    if row and row[0] <= since and row[1] is not None and done >= row[1]:
        return []
    debates = paged(client, "/debates/", {"session": session, "date__gte": since, "limit": 500},
                    "debates-" + session)
    got = sorted({(d["date"], d["url"]) for d in debates if d.get("date") and d.get("url")
                  and d["date"] >= since}, reverse=True)
    conn.execute("INSERT INTO ca_openparl_qsessions (session, since, sittings, listed_at) VALUES (?,?,?,?) "
                 "ON CONFLICT(session) DO UPDATE SET since=excluded.since, sittings=excluded.sittings, "
                 "listed_at=excluded.listed_at", (session, since, len(got), today))
    conn.commit()
    return got


def forget_done(conn, sessions, today):
    """--refresh: forget the done-marks of `sessions` set before `today`, so
    their sittings are read again under the current reader (12 November 2026:
    #623's fixes never reached 45-1, every sitting already marked done). Marks
    set today stay, so a refresh stopped by its clock carries on the same
    day. Returns the number forgotten."""
    n = 0
    for s in sessions:
        n += conn.execute("DELETE FROM ca_openparl_qbackfill WHERE session=? AND done_at<?",
                          (s, today)).rowcount
        conn.execute("DELETE FROM ca_openparl_qsessions WHERE session=?", (s,))
    conn.commit()
    return n


def backfill_questions(conn, client, today, since=BACKFILL_SINCE, sessions=BACKFILL_SESSIONS,
                       budget=None, log=print):
    """Read the written questions of every sitting not yet done, newest
    session first, until done or the budget is spent (checked between
    sittings). Returns a report dict: sittings (read this run), pages,
    printed, ours, marked, gaps, left (sittings known and not done),
    stopped (the clock stopped it)."""
    report = {"sittings": 0, "pages": 0, "printed": 0, "ours": 0, "marked": 0, "gaps": 0,
              "left": 0, "stopped": False}
    taxes = cs.load_taxonomies("ca")
    slugs = {s: v["person_id"] for s, v in known_politicians(conn).items()}
    refused = False
    for session in sessions:
        if refused or report["stopped"]:
            break
        if budget is not None and budget.exhausted():
            report["stopped"] = True
            break
        try:
            sittings = backfill_sittings(conn, client, session, since, today, log)
        except FetchError as exc:
            report["gaps"] += 1
            refused = one_gap(conn, today, "the {0} sittings list".format(session), exc, log)
            continue
        done = {r[0] for r in conn.execute("SELECT sitting_date FROM ca_openparl_qbackfill WHERE session=?",
                                           (session,))}
        todo = [(d, u) for d, u in sittings if d not in done]
        if todo:
            log("ca-openparliament: written questions {0}: {1} sitting(s) to read of {2}".format(
                session, len(todo), len(sittings)))
        for i, (date, url) in enumerate(todo):
            if budget is not None and budget.exhausted():
                report["stopped"] = True
                report["left"] += len(todo) - i
                log(budget.disclose("sittings' written questions", report["sittings"]))
                break
            try:
                statements, pages = qa_statements(client, url, "qbackfill-" + date)
            except FetchError as exc:
                report["gaps"] += 1
                report["left"] += 1
                if one_gap(conn, today, "written questions of {0}".format(date), exc, log):
                    refused = True
                    report["left"] += len(todo) - i - 1
                    break
                continue        # not marked done: read again next run
            found = written_questions(statements)
            q = store_written(conn, found, session, date, today, slugs, taxes=taxes)
            conn.execute("INSERT OR REPLACE INTO ca_openparl_qbackfill (sitting_date, session, url, done_at, "
                         "found, ours, pages) VALUES (?,?,?,?,?,?,?)",
                         (date, session, url, today, len(found), q["ours"], pages))
            conn.commit()
            report["sittings"] += 1
            report["pages"] += pages
            for k in ("printed", "ours", "marked"):
                report[k] += q[k]
            if q["printed"] or q["marked"]:
                log("  {0} {1}: {2} printed, {3} on our ground, {4} marked ({5} page(s))".format(
                    session, date, q["printed"], q["ours"], q["marked"], pages))
    if report["stopped"] or refused:
        # What is still to do, from the sessions listed (an unlisted one
        # counts nothing: the next run lists it).
        report["left"] = sum(max(0, (n or 0) - conn.execute(
            "SELECT COUNT(*) FROM ca_openparl_qbackfill WHERE session=?", (s,)).fetchone()[0])
            for s, n in conn.execute("SELECT session, sittings FROM ca_openparl_qsessions"))
    return report


# ------------------------------------------------------------------- the run

def run(conn, client, today, parts=PARTS, session=CURRENT_SESSION, if_refused=False,
        budget=None, limit=DEFAULT_SITTINGS, log=print):
    """Read each part asked for (only those the House refused today, with
    if_refused). Returns the gap count. A refusal of the API host itself
    (robots.txt, 429, the breaker) is ONE gap and stops the run."""
    gaps = 0
    for part in parts:
        if if_refused and not house_refused(conn, today, *TRIGGERS[part]):
            log("ca-openparliament: {0}: the House answered today; not read here".format(part))
            continue
        try:
            if part == "roster":
                r = pull_roster(conn, client, today, log=log, budget=budget)
                log("ca-openparliament: roster: {0} listed, {1} matched, {2} added, {3} departed".format(
                    r["listed"], r["matched"], len(r["added"]), len(r["departed"])))
                for name, riding, pid in r["added"]:
                    log("  added: {0} ({1}) as {2}".format(name, riding, pid))
                for name, riding, pid in r["departed"]:
                    log("  departed: {0} ({1}) {2}".format(name, riding, pid))
            elif part == "divisions":
                listed, ours, fetched, g = pull_divisions(conn, client, today, session=session,
                                                          log=log, budget=budget)
                gaps += g
                log("ca-openparliament: divisions: {0} new, {1} on our ground, {2} with "
                    "ballots".format(listed, ours, fetched))
            elif part == "speeches":
                read, stored, g = pull_speeches(conn, client, today, session=session, limit=limit,
                                                log=log, budget=budget)
                gaps += g
                log("ca-openparliament: speeches: {0} sitting(s), {1} on our ground".format(read, stored))
            elif part == "bills":
                r = pull_bills(conn, client, today, session=session, log=log, budget=budget)
                gaps += r["gaps"]
                log("ca-openparliament: bills: {0} listed, {1} added, {2} on our ground, {3} record(s) "
                    "read, {4} status change(s), {5} sponsor(s) filled, {6} division(s) linked".format(
                        r["listed"], len(r["added"]), r["ours"], r["read"], len(r["changed"]),
                        r["sponsors"], r["votes"]))
                for number, old, new in r["changed"]:
                    log("  {0}: {1} -> {2}".format(number, old, new))
            elif part == "contacts":
                read, stored, due, g = pull_contacts(conn, client, today, log=log, budget=budget)
                gaps += g
                log("ca-openparliament: MP contacts: {0} of {1} due read, {2} with details".format(
                    read, due, stored))
            elif part == "studies":
                r = pull_studies(conn, client, today, log=log, budget=budget)
                gaps += r["gaps"]
                log("ca-openparliament: committee study titles: {0} meeting page(s) due, {1} read "
                    "(openparliament.ca), {2} with titles, {3} title(s)".format(
                        r["due"], r["read"], r["titled"], r["studies"]))
            elif part == "business":
                r = pull_business(conn, client, today, log=log, budget=budget)
                gaps += r["gaps"]
                log("ca-openparliament: Business of the House: {0} Thursday sitting(s) due, {1} "
                    "read, {2} statement(s), {3} answer(s)".format(
                        r["due"], r["read"], r["found"], r["answers"]))
            else:
                r = pull_committees(conn, client, today, session=session, log=log, budget=budget)
                gaps += r["gaps"]
                log("ca-openparliament: committees: {0} listed; {1} meeting(s) from {2} days back, {3} "
                    "ahead; {4} acronym record(s) read{5}".format(
                        r["committees"], r["meetings"], COMMITTEE_BACK_DAYS, r["ahead"], r["acronyms"],
                        ", {0} meeting(s) with no acronym".format(r["unkeyed"]) if r["unkeyed"] else ""))
        except FetchError as exc:
            db.record_gaps(conn, FEED, ["openparliament.ca {0} unreadable: {1}".format(part, exc)],
                           edition=today)
            conn.commit()
            log("  [gap] ca-openparliament: {0}: {1}".format(part, str(exc)[:160]))
            gaps += 1
            if getattr(exc, "host_skipped", False) or isinstance(exc, robots_guard.RobotsRefused) \
                    or refusal_status(exc):
                break           # the API refuses us this run: the other parts would too
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--session", default=CURRENT_SESSION)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--only", choices=PARTS, action="append", help="read only this part")
    ap.add_argument("--if-refused", action="store_true",
                    help="read a part only if the House refused its collector today (the weekly)")
    ap.add_argument("--limit", type=int, default=DEFAULT_SITTINGS, help="sittings per run")
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--backfill-questions", action="store_true",
                    help="read earlier sessions' written questions and answers (8), nothing else")
    ap.add_argument("--since", default=BACKFILL_SINCE, help="backfill sittings from this date")
    ap.add_argument("--minutes", type=float, default=BACKFILL_MINUTES,
                    help="the backfill's clock, checked between sittings")
    ap.add_argument("--backfill-sessions", nargs="+", default=list(BACKFILL_SESSIONS),
                    help="sessions to backfill, in this order")
    ap.add_argument("--refresh", action="store_true",
                    help="with --backfill-questions: read again the listed sessions' sittings "
                         "marked done before today")
    ap.add_argument("--backfill-ballots", action="store_true",
                    help="fetch ballots for stored House divisions on our ground that have none")
    args = ap.parse_args(argv)
    han.parse_session(args.session)
    today = datetime.date.today().isoformat()
    conn = ca_store.ensure_schema(db.init_db(db.connect(args.db)))
    if args.backfill_ballots:
        wanted, fetched, gaps = backfill_ballots(conn, make_client(), today,
                                                 budget=drain.Budget(args.minutes * 60))
        conn.close()
        print("ca-openparliament: ballot backfill: {0} wanted, {1} fetched, {2} gap(s)".format(
            wanted, fetched, gaps))
        return 3 if gaps else 0
    if args.backfill_questions:
        datetime.date.fromisoformat(args.since)
        for s in args.backfill_sessions:
            han.parse_session(s)
        if args.refresh:
            print("ca-openparliament: refresh: {0} done sitting(s) of {1} to read again".format(
                forget_done(conn, args.backfill_sessions, today), " ".join(args.backfill_sessions)))
        r = backfill_questions(conn, make_client(), today, since=args.since,
                               sessions=tuple(args.backfill_sessions),
                               budget=drain.Budget(args.minutes * 60))
        conn.close()
        print("ca-openparliament: written-question backfill: {0} sitting(s) read ({1} page(s)), "
              "{2} question(s) printed, {3} on our ground, {4} marked answered, {5} gap(s); {6}".format(
                  r["sittings"], r["pages"], r["printed"], r["ours"], r["marked"], r["gaps"],
                  "{0} sitting(s) left for the next run".format(r["left"]) if r["left"] or r["stopped"]
                  else "every sitting listed is done"))
        return 3 if r["gaps"] else 0
    gaps = run(conn, make_client(), today, parts=tuple(args.only or PARTS), session=args.session,
               if_refused=args.if_refused, budget=drain.Budget(args.budget_seconds),
               limit=args.limit)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
