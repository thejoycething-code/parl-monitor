#!/usr/bin/env python3
"""UK Government departments, ministers, their responsibilities and who
answered our written questions -> gov_departments, gov_posts,
gov_responsibilities, pq_answerer (26 October 2026: the "Ministers and
departments" page, src/ministers_page.py).

    python3 tools/pull_ministers.py                  # everything
    python3 tools/pull_ministers.py --if-empty       # the deploy: only if the store has no posts yet
    python3 tools/pull_ministers.py --no-govuk       # skip GOV.UK's responsibilities
    python3 tools/pull_ministers.py --answers 20     # ask for at most 20 answering ministers
    python3 tools/pull_ministers.py --db PATH        # another store (default data/parl-monitor.db)

Three free, keyless sources, each read through src/http.HttpClient (honest
User-Agent, throttled, robots.txt obeyed):

  * Parliament's Members API (members-api.parliament.uk): the government
    departments (/api/Posts/Departments/0) and, per department, every
    government post and its holders with their start dates
    (/api/Posts/GovernmentPosts?departmentId=). A holder no longer listed
    keeps their row with gone_seen set to the day the pull noticed; only a
    complete pull (every department answered) marks anyone gone, so a flaky
    API never empties a team.
  * GOV.UK's Content API (www.gov.uk/api/content/government/ministers; robots
    allow /api/content; Open Government Licence v3.0): each department's
    ministers, their current roles and each role page's published
    responsibilities. A GOV.UK name is matched to a Members API holder in
    the same department by name alone (titles and post-nominals dropped; a
    shortened forename such as Dan for Daniel counts when the surname and
    department agree and only one holder fits); an unmatched one keeps
    member_id NULL, never a guess.
  * The Written Questions API (questions-statements-api.parliament.uk): for
    each of our answered written questions (items, source_feed pq) in the
    last DAYS days, the answering minister and body. Only questions not yet
    asked are fetched, so a weekly run is a handful of requests. A minister
    not in the members table is named from /api/Members/<id>.

No AI and no paid API. Runs in the Sunday pull (jobs/sunday-pull.sh) and,
until the store has posts, in the deploy (--if-empty).
"""

from __future__ import annotations

import argparse
import datetime
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "ministers"
MEMBERS = "https://members-api.parliament.uk/api"
DEPARTMENTS = MEMBERS + "/Posts/Departments/0"
POSTS = MEMBERS + "/Posts/GovernmentPosts?departmentId={0}"
MEMBER = MEMBERS + "/Members/{0}"
GOVUK = "https://www.gov.uk/api/content/government/ministers"
GOVUK_WEB = "https://www.gov.uk"
PQ = "https://questions-statements-api.parliament.uk/api/writtenquestions/questions/{0}"
DAYS = 365
HOUSES = {1: "Commons", 2: "Lords"}
_TITLES = re.compile(r"^(the\s+)?(rt\.?\s+hon\.?\s+)?(the\s+)?(sir|dame|mr|mrs|ms|miss|dr)\s+|^(the\s+)?(rt\.?\s+hon\.?\s+)?(the\s+)?", re.I)
_POSTNOMINALS = {"mp", "pc", "kc", "qc", "mbe", "obe", "cbe", "kbe", "dbe", "kcb", "frs", "msp", "ms", "mla", "jp", "dl", "kcmg", "cmg"}


def norm_name(name):
    """'The Rt Hon Shabana Mahmood MP' and 'Shabana Mahmood' -> 'shabana mahmood';
    'Mr Douglas Alexander' -> 'douglas alexander'; peers keep Lord/Baroness."""
    s = html.unescape(name or "").strip()
    for _ in range(2):
        s = _TITLES.sub("", s, count=1).strip()
    words = [w for w in re.split(r"[^A-Za-zÀ-ɏ'-]+", s) if w]
    while words and words[-1].lower().strip(".") in _POSTNOMINALS:
        words.pop()
    return " ".join(w.lower() for w in words)


def dept_key(name):
    """Department names as the three sources spell them: '&' = 'and', 'HM
    Treasury' = 'Treasury', trailing spaces dropped."""
    s = html.unescape(name or "").lower().replace("&", " and ")
    s = re.sub(r"^(hm|his majesty's|her majesty's)\s+", "", s.strip())
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def plain(body):
    """A GOV.UK role body (HTML) as plain text, one line per paragraph or list
    item, list items marked '• '."""
    s = re.sub(r"(?is)<li[^>]*>", "\n• ", body or "")
    s = re.sub(r"(?is)</(p|li|ul|ol|h\d)>|<br\s*/?>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", "", s))
    lines = [" ".join(line.split()) for line in s.splitlines()]
    return "\n".join(line for line in lines if line and line != "•")


def _day(value):
    return (value or "")[:10] or None


# -- the Members API ---------------------------------------------------------

def parse_departments(payload):
    """[(id, name, url)] from /api/Posts/Departments/0."""
    return [(d["id"], (d.get("name") or "").strip(), d.get("url")) for d in payload or [] if d.get("id")]


def parse_posts(payload, department_id):
    """[row dict] from /api/Posts/GovernmentPosts?departmentId=: one per post holder."""
    out = []
    for p in payload or []:
        v = p.get("value") or p
        for h in v.get("postHolders") or []:
            m = (h.get("member") or {}).get("value") or {}
            if not m.get("id"):
                continue
            house = (m.get("latestHouseMembership") or {}).get("house")
            out.append({
                "post_id": v.get("id"), "department_id": department_id, "post": (v.get("name") or "").strip(),
                "hansard_name": v.get("hansardName"), "member_id": m["id"], "member": m.get("nameDisplayAs"),
                "party": (m.get("latestParty") or {}).get("name"), "house": HOUSES.get(house),
                "started": _day(h.get("startDate")), "ended": _day(h.get("endDate")),
                "paid": 1 if h.get("isPaid") else 0})
    return out


def store_posts(conn, departments, rows, complete, stamp):
    for did, name, url in departments:
        conn.execute("INSERT INTO gov_departments (id, name, url, first_seen, last_seen) VALUES (?,?,?,?,?) "
                     "ON CONFLICT(id) DO UPDATE SET name = excluded.name, url = excluded.url, last_seen = excluded.last_seen",
                     (did, name, url, stamp, stamp))
    for r in rows:
        conn.execute(
            "INSERT INTO gov_posts (post_id, department_id, post, hansard_name, member_id, member, party, house, started, ended, paid, "
            "first_seen, last_seen, gone_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,NULL) "
            "ON CONFLICT(post_id, department_id, member_id, started) DO UPDATE SET post = excluded.post, "
            "hansard_name = excluded.hansard_name, member = excluded.member, party = excluded.party, house = excluded.house, "
            "ended = excluded.ended, paid = excluded.paid, last_seen = excluded.last_seen, gone_seen = NULL",
            (r["post_id"], r["department_id"], r["post"], r["hansard_name"], r["member_id"], r["member"], r["party"],
             r["house"], r["started"], r["ended"], r["paid"], stamp, stamp))
    gone = 0
    if complete:
        gone = conn.execute("UPDATE gov_posts SET gone_seen = ? WHERE last_seen < ? AND gone_seen IS NULL",
                            (stamp[:10], stamp)).rowcount
    conn.commit()
    return gone


# -- GOV.UK ------------------------------------------------------------------

def parse_govuk(payload):
    """[row dict] for each department's ministers' CURRENT roles in that
    department (the role is one of the department's ordered_roles)."""
    out = []
    for dep in (payload.get("links") or {}).get("ordered_ministerial_departments") or []:
        roles = {r.get("content_id") for r in (dep.get("links") or {}).get("ordered_roles") or []}
        for person in (dep.get("links") or {}).get("ordered_ministers") or []:
            for ra in (person.get("links") or {}).get("role_appointments") or []:
                d = ra.get("details") or {}
                if not d.get("current"):
                    continue
                for role in (ra.get("links") or {}).get("role") or []:
                    if role.get("content_id") not in roles or role.get("document_type") != "ministerial_role":
                        continue
                    out.append({"department": (dep.get("title") or "").strip(), "person": person.get("title") or "",
                                "role": (role.get("title") or "").strip(),
                                "role_url": role.get("web_url") or GOVUK_WEB + (role.get("base_path") or ""),
                                "body": plain((role.get("details") or {}).get("body")),
                                "started": _day(d.get("started_on"))})
    return out


def match_members(conn, rows):
    """Fill member_id on GOV.UK rows by name: first among the current holders
    of the same department, then among all current holders when the name is
    unique there. Unmatched stays None."""
    holders = conn.execute("SELECT DISTINCT p.member_id, p.member, d.name FROM gov_posts p "
                           "JOIN gov_departments d ON d.id = p.department_id WHERE p.gone_seen IS NULL").fetchall()
    by_dept, anywhere = {}, {}
    for mid, member, dname in holders:
        key = norm_name(member)
        by_dept.setdefault((dept_key(dname), key), set()).add(mid)
        anywhere.setdefault(key, set()).add(mid)
    for r in rows:
        key, dk = norm_name(r["person"]), dept_key(r["department"])
        got = by_dept.get((dk, key)) or anywhere.get(key) or set()
        if not got:
            # 'Daniel Tomlinson' on GOV.UK, 'Dan Tomlinson' in Parliament: the
            # same department, the same surname, one forename the other's start.
            first, _, last = key.partition(" ")
            got = {mid for (d, k), mids in by_dept.items() if d == dk and k.split(" ")[-1] == key.split(" ")[-1]
                   and " " in k and first and (k.split(" ")[0].startswith(first) or first.startswith(k.split(" ")[0]))
                   for mid in mids} if last and not key.startswith(("lord ", "baroness ")) else set()
        r["member_id"] = next(iter(got)) if len(got) == 1 else None
    return rows


def store_responsibilities(conn, rows, stamp):
    conn.execute("DELETE FROM gov_responsibilities")
    for r in rows:
        conn.execute("INSERT OR REPLACE INTO gov_responsibilities (department, person, member_id, role, role_url, body, started, seen) "
                     "VALUES (?,?,?,?,?,?,?,?)", (r["department"], r["person"], r.get("member_id"), r["role"], r["role_url"],
                                                   r["body"], r["started"], stamp))
    conn.commit()


# -- who answered our written questions --------------------------------------

def parse_answer(payload):
    v = payload.get("value") or payload
    return {"answering_member_id": v.get("answeringMemberId"), "answering_body_id": v.get("answeringBodyId"),
            "answering_body": (v.get("answeringBodyName") or "").strip() or None, "date_answered": _day(v.get("dateAnswered"))}


def to_ask(conn, today, limit=0):
    since = (today - datetime.timedelta(days=DAYS)).isoformat()
    rows = [r[0] for r in conn.execute(
        "SELECT i.id FROM items i LEFT JOIN pq_answerer a ON a.item_id = i.id WHERE i.source_feed = 'pq' "
        "AND COALESCE(i.event_date, i.date_tabled) >= ? AND (a.item_id IS NULL OR a.answering_member_id IS NULL) "
        "ORDER BY i.event_date DESC", (since,))]
    rows = [r for r in rows if re.fullmatch(r"pq:\d+", r)]
    return rows[:limit] if limit else rows


def member_facts(conn, client, mid, cache):
    """(name, party, house) for a member id: the members table, else the Members API."""
    if mid in cache:
        return cache[mid]
    got = conn.execute("SELECT name, party, house FROM members WHERE id = ?", (mid,)).fetchone()
    if got and got[0]:
        cache[mid] = tuple(got)
        return cache[mid]
    try:
        v = (client.get_json(MEMBER.format(mid), FEED, "member-{0}".format(mid), archive=False) or {}).get("value") or {}
        house = (v.get("latestHouseMembership") or {}).get("house")
        cache[mid] = (v.get("nameDisplayAs"), (v.get("latestParty") or {}).get("name"), HOUSES.get(house))
    except FetchError as exc:
        print("  [gap] member {0}: {1}".format(mid, exc))
        cache[mid] = (None, None, None)
    return cache[mid]


def pull_answers(conn, client, today, limit=0):
    ids, cache, done, failed = to_ask(conn, today, limit), {}, 0, 0
    stamp = today.isoformat()
    for item_id in ids:
        qid = item_id.split(":", 1)[1]
        try:
            a = parse_answer(client.get_json(PQ.format(qid), FEED, "pq-{0}".format(qid), archive=False) or {})
        except FetchError as exc:
            print("  [gap] question {0}: {1}".format(qid, exc))
            failed += 1
            continue
        name, party, house = member_facts(conn, client, a["answering_member_id"], cache) if a["answering_member_id"] else (None, None, None)
        conn.execute("INSERT OR REPLACE INTO pq_answerer (item_id, answering_member_id, answering_member, answering_party, "
                     "answering_house, answering_body_id, answering_body, date_answered, seen) VALUES (?,?,?,?,?,?,?,?,?)",
                     (item_id, a["answering_member_id"], name, party, house, a["answering_body_id"], a["answering_body"],
                      a["date_answered"], stamp))
        done += 1
        if done % 25 == 0:
            conn.commit()
    conn.commit()
    return len(ids), done, failed


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--if-empty", action="store_true", help="do nothing when the store already has posts")
    ap.add_argument("--no-govuk", action="store_true", help="skip GOV.UK's responsibilities")
    ap.add_argument("--answers", type=int, default=0, help="answering ministers to ask for (0: every one missing)")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    if args.if_empty and conn.execute("SELECT 1 FROM gov_posts LIMIT 1").fetchone():
        print("ministers: the store has posts already; nothing to do")
        return 0
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    stamp, today, rc = now.isoformat(), now.date(), 0

    try:
        departments = parse_departments(client.get_json(DEPARTMENTS, FEED, "departments", archive=False))
    except FetchError as exc:
        print("  [gap] departments: {0}".format(exc))
        departments, rc = [], 1
    rows, failed = [], 0
    for did, name, _url in departments:
        try:
            rows += parse_posts(client.get_json(POSTS.format(did), FEED, "posts-{0}".format(did), archive=False), did)
        except FetchError as exc:
            print("  [gap] posts for {0}: {1}".format(name, exc))
            failed += 1
    gone = store_posts(conn, departments, rows, bool(departments) and not failed, stamp) if departments else 0
    print("ministers: {0} departments, {1} post holders, {2} no longer listed{3}".format(
        len(departments), len(rows), gone, " ({0} departments failed: nobody marked gone)".format(failed) if failed else ""))
    rc = rc or (1 if failed else 0)

    if not args.no_govuk:
        try:
            resp = match_members(conn, parse_govuk(client.get_json(GOVUK, FEED, "govuk-ministers", archive=False) or {}))
            if resp:
                store_responsibilities(conn, resp, stamp)
            print("responsibilities: {0} roles from GOV.UK, {1} matched to a member".format(
                len(resp), sum(1 for r in resp if r.get("member_id"))))
        except FetchError as exc:
            print("  [gap] GOV.UK ministers: {0} (the last pull's responsibilities stay)".format(exc))
            rc = 1

    asked, done, missed = pull_answers(conn, client, today, args.answers)
    print("answering ministers: {0} questions to ask, {1} stored, {2} failed".format(asked, done, missed))
    return rc or (1 if missed else 0)


if __name__ == "__main__":
    sys.exit(main())
