#!/usr/bin/env python3
"""The House of Commons from openparliament.ca, while the House refuses us.

    python3 tools/ca_openparliament.py --if-refused     # the weekly: only when the House refused
    python3 tools/ca_openparliament.py                  # by hand: read all three now
    python3 tools/ca_openparliament.py --only roster    # roster | divisions | speeches
    python3 tools/ca_openparliament.py --db /tmp/ca.db  # anywhere but the store

A FALLBACK, NOTHING MORE (22 October 2026: Chris, openparliament.ca fallback
while the House refuses us). Since 21 October 2026 www.ourcommons.ca,
www.noscommunes.ca and www.parl.ca answer 403 to our address (an Azure
Application Gateway block; see src/http.py's breaker, #354). This reader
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

Every row written here carries source='openparliament' (ca_divisions,
ca_members, ca_sittings, ca_speeches); NULL means the House's own. Pages that
show a source credit src/ca_store.OPENPARLIAMENT_CREDIT.

THE TERMS WE KEEP (openparliament.ca/api/, read 22 October 2026):
  * the shared HttpClient and its User-Agent as-is (CitizenGO-ParlMonitor/1.0
    with the project's contact address, src/http.DEFAULT_CONTACT: Chris,
    22 October 2026); ?version=v1 on every request (the documented
    alternative to the API-Version header) and Accept preferring JSON;
  * one request at a time, at least THROTTLE_S apart on the API host; a 429
    is a refusal to src/http's breaker, which closes the host for the run;
  * never /search (openparliament.ca/robots.txt: "Disallow: /search");
  * robots.txt asked at run time through src/robots_guard.guard.

ROBOTS.TXT REFUSES THE API HOST TODAY. api.openparliament.ca/robots.txt reads
"User-agent: * / Disallow: /" (checked 22 October 2026; the main site's
robots.txt disallows only /search). The guard therefore refuses every API
request and this reader stores nothing, with ONE [gap] line, until Chris
decides: a written permission from openparliament.ca recorded in
src/robots_guard.PERMISSIONS, or listing the API under DOCUMENTED_APIS. Not
worked around (no request to the API on the main host, no other agent).
Nobody contacts openparliament.ca without Chris's approval, and its
breaking-changes mailing list has NOT been joined pending his OK.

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
# The House's feeds whose refusal today triggers each part (--if-refused).
TRIGGERS = {"roster": ("ca-rollcalls", "ca-hansard"), "divisions": ("ca-rollcalls",),
            "speeches": ("ca-hansard",)}
PARTS = ("roster", "divisions", "speeches")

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


def house_refused(conn, today, feeds):
    """True when the House refused us today: a host of the House closed in this
    job's shared breaker file (PM_HOST_BREAKER), or a gap recorded today by one
    of `feeds` that is a refusal (401/403/429, a closed host). Never asks the
    House itself."""
    path = os.environ.get(BREAKER_ENV)
    if path and any(h in _shared_closed(path) for h in HOUSE_HOSTS):
        return True
    marks = ",".join("?" * len(feeds))
    for (detail,) in conn.execute("SELECT detail FROM gaps WHERE edition=? AND feed IN ({0})".format(marks),
                                  (today,) + tuple(feeds)):
        if any(h in (detail or "") for h in HOUSE_HOSTS) and REFUSED.search(detail or ""):
            return True
    return False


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
    want = conn.execute("SELECT division_key, number, areas FROM ca_divisions WHERE chamber='commons' "
                        "AND parliament=? AND session=? AND positions_fetched=0 AND source=? "
                        "ORDER BY number", (parl, sess, SOURCE)).fetchall()
    fetched = gaps = 0
    for key, number, areas in want:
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
            log("  [gap] {0}: {1}".format(key, str(exc)[:80]))
            gaps += 1
            if getattr(exc, "host_skipped", False):
                break
            continue
        if not people:
            rc._gap(conn, today, "{0} (openparliament.ca): no ballots returned".format(key))
            gaps += 1
            continue
        rc.store_positions(conn, key, people, today)
        conn.commit()
        fetched += 1
    return len(rows), ours, fetched, gaps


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
            log("  [gap] sitting {0}: {1}".format(key, str(exc)[:80]))
            gaps += 1
            break               # sittings are read in order; never skip one
        if not speeches:
            conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                         (today, FEED, "{0}: no speeches published yet".format(key)))
            gaps += 1
            break
        ivs = [intervention(s, slugs.get(slug_of(s.get("politician_url")))) for s in speeches]
        t = han.store_sitting(conn, key, parl, sess, number, deb.get("date"), ivs, tax, wl, today, roster)
        conn.execute("UPDATE ca_sittings SET source=? WHERE sitting_key=?", (SOURCE, key))
        conn.executemany("UPDATE ca_speeches SET source=? WHERE speech_id=?",
                         [(SOURCE, iv["id"]) for iv in ivs])
        conn.commit()
        log("  {0} {1}: {2} speeches, {3} chair, {4} on our ground (openparliament.ca)".format(
            key, deb.get("date"), t["interventions"], t["chair"], t["stored"]))
        read += 1
        stored += t["stored"]
    return read, stored, gaps


# ------------------------------------------------------------------- the run

def run(conn, client, today, parts=PARTS, session=CURRENT_SESSION, if_refused=False,
        budget=None, limit=DEFAULT_SITTINGS, log=print):
    """Read each part asked for (only those the House refused today, with
    if_refused). Returns the gap count. A refusal of the API host itself
    (robots.txt, 429, the breaker) is ONE gap and stops the run."""
    gaps = 0
    for part in parts:
        if if_refused and not house_refused(conn, today, TRIGGERS[part]):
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
            else:
                read, stored, g = pull_speeches(conn, client, today, session=session, limit=limit,
                                                log=log, budget=budget)
                gaps += g
                log("ca-openparliament: speeches: {0} sitting(s), {1} on our ground".format(read, stored))
        except FetchError as exc:
            db.record_gaps(conn, FEED, ["openparliament.ca {0} unreadable: {1}".format(part, exc)],
                           edition=today)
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
    args = ap.parse_args(argv)
    han.parse_session(args.session)
    today = datetime.date.today().isoformat()
    conn = ca_store.ensure_schema(db.init_db(db.connect(args.db)))
    gaps = run(conn, make_client(), today, parts=tuple(args.only or PARTS), session=args.session,
               if_refused=args.if_refused, budget=drain.Budget(args.budget_seconds),
               limit=args.limit)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
