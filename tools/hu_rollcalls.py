#!/usr/bin/env python3
"""Hungary, phase 1: the Országgyűlés's own record through its W-API
(20 October 2026): members, sitting days, recorded votes with every member's
position, and the term's papers with their events.

    python3 tools/hu_rollcalls.py                        # the weekly step
    python3 tools/hu_rollcalls.py --budget-seconds 900   # within a clock budget
    python3 tools/hu_rollcalls.py --since 2026-05-09     # re-read every sitting day from then
    python3 tools/hu_rollcalls.py --reclassify           # offline, after a taxonomy-hu change
    python3 tools/hu_rollcalls.py --summary              # counts, offline

HU1 (docs/hungary-scope.md, "Phase 1"): the Office of the National Assembly
registered this project, exempted the Mac Mini's IP from the CAPTCHA (14
October 2026) and issued the access code on 20 October 2026. The client, the
token handling and the parsers are src/hu_wapi.py; the token is read from
HU_WAPI_TOKEN (~/runner/env on the Mini, the Actions secret on GitHub) and is
never printed, logged, archived or stored. Without it the step records a gap
and stores nothing (exit 3): the weekly still publishes the gazette.

A RUN, in order, one request at least every second (src/hu_wapi.THROTTLE_S):

  1. kepviselok: the sitting members, upserted on p_azon; a member the list no
     longer names is marked not current.
  1b. kepviselo, per member (20 October 2026, the earlier-terms fill): every
     mandate the member has held in every term since 1990 (term, dates, the
     election day, the seat's name and how it was won: constituency, county,
     national or nationality list) into hu_mandates, and the parliamentary
     group for each dated stretch into hu_group_spells. Sitting members and
     every former member we hold (karzat's included). A record changes only
     when a mandate starts or ends, so a member is read once, then once a
     term, or when they take or leave a seat (mandates_queue); at most
     MANDATES_S seconds of a run, the rest next run. The first run reads
     about 220 records (four minutes); a later week, a handful. From these
     src/member_service.from_hu_store gives the profiles and vote pages first
     elected, terms served and years of service.
  2. ulesnap (term 43): the sitting days, into hu_sittings (and from there the
     shared agenda, src/agendas/hu.py).
  3. szavazasok, DAY BY DAY (karzat met a 400-row cap on long ranges): every
     sitting day not yet read, and the last RECHECK_DAYS days again; each vote
     upserted on its timestamp with its tally, majority rule (from the record's
     Szavazási mód, src/hu_store.MODES), motion and outcome. The first run
     backfills the term from 9 May 2026.
  4. iromanyok: every paper of the term (one request), upserted on its number
     and classified by its Hungarian title.
  5. szavazas, per vote: the split by group and every member's position BY
     NAME, joined to p_azon through the members' list and the stored members
     (former members included); a name that joins nothing is a gap, never a
     guess. Votes on our ground first, then the rest, newest first (X15: every
     position is stored). Secret ballots and quorum calls have none.
  4b. bizottsagok, then bizottsag per committee and sub-committee (21 October
     2026, UK-parity package 7; about 40 requests, every run): each body's
     kind, parent and seats (chair, vice-chairs, members by p_azon) into
     hu_committees and the shared mi_groups table (src/member_intel.py,
     source 'hu-bizottsagok': the profiles' committee lines), replaced whole
     only when every body was read; and the next meeting's invitation, when
     the record names one, into hu_committee_meetings (kept after the API
     moves on), from which src/agendas/hu.py dates committee points.
  6. iromany, per paper: properties, events (hu_paper_events), promulgation.
     Papers named by a vote and bills, resolutions, reports and
     interpellations first; a paper still in progress is read again when its
     record is older than REFRESH_DAYS.

Steps 5 and 6 drain within --budget-seconds (the job passes what its limit
leaves, tools/collector_budget.sh); what is left waits for the next run, and
the log says how much.

KEYS AND PROVENANCE: src/hu_store.py. Every row this writes has source
'wapi'. It overwrites karzat's rows (HU7): the House's record wins, keeping
only what the API does not carry (a member's mandate dates and kind until
their kepviselo record is read, a
paper's Act number, a vote's positions until szavazas is read). karzat's
loader never overwrites a 'wapi' row.

CLASSIFICATION: as the karzat loader (src/hu_store.classify_*): taxonomy-hu
on the paper's title, HU4 for an amendment to the Fundamental Law, HU5 for a
vote on an interpellation answer, the watchlist by paper number; a vote takes
its paper's classification (the motion's own title when the paper is not yet
known). The amendment TEXT a vote names is read by tools/amendment_text.py
--cc hu (src/amendtext_hu.py), after this step.

A CAPTCHA, an HTML page or a refused request is a gap ([gap] line, gaps row
'hu-wapi'); after a CAPTCHA nothing more is asked this run. Exit 0, or 3 when
it stored what it could and recorded gaps.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, drain, hu_store, hu_wapi  # noqa: E402

FEED = hu_wapi.FEED
TERM_START = "2026-05-09"
RECHECK_DAYS = 14         # sitting days re-read every run (late corrections)
REFRESH_DAYS = 6          # a paper in progress is read again after this many days
CURRENT_TERM = int(hu_wapi.TERM)   # 43; with TERM_START, moved when a new term begins
# Earlier terms for the history backfill (23 October 2026: Chris, "backfill
# everyone back to 2010"): --term N reads that term's sitting days (ulesnap
# p_ckl=N) and their votes, day by day, between its first sitting and the
# next term's. The W-API's szavazasok is asked by date, as for the current
# term; the karzat mirror (tools/hu_karzat_backfill.py) stays the 43rd's.
TERM_STARTS = hu_store.TERM_STARTS


def term_span(term):
    """(first day, last day or None) of a term."""
    start = TERM_STARTS[term]
    nxt = TERM_STARTS.get(term + 1)
    end = (datetime.date.fromisoformat(nxt) - datetime.timedelta(days=1)).isoformat() if nxt else None
    return start, end
MANDATES_S = 420          # at most this much of a run on members' records (step 1b)
EMPTY_RETRY_DAYS = 7      # see mandates_queue
BUDGET_S = 1200
SOURCE = hu_store.WAPI
FELICITAS = "felicitas"      # tools/hu_felicitas.py (13 November 2026)
DETAIL_FIRST = ("T", "H", "B", "I")
LICENCE = ("Registered use of the Országgyűlés's W-API (access code issued by the Office of the "
           "National Assembly, 20 October 2026); the record is the House's own")
ATTRIBUTION = "From the Országgyűlés's own record, through its W-API (www.parlament.hu)"


# --- names ------------------------------------------------------------------------

def name_key(name):
    """A member's name folded for the join: case, spacing and a leading
    'Dr.' do not matter; accents do (they are letters in Hungarian)."""
    n = " ".join((name or "").replace("\xa0", " ").split()).lower()
    n = re.sub(r"^(?:dr\.\s*)+", "", n)
    return n.replace("dr. ", "")


def member_index(conn, listed=()):
    """{name_key: member_id}: the sitting members first, then every stored
    member (karzat's former members included). A name two members share
    maps to None (a gap, never a guess). `.names` maps each id to its stored
    name, which hu_votes carries so the 5CA and profiles join by it."""
    out, seen = MemberIndex(), {}
    rows = [(m["member_id"], m["name"]) for m in listed]
    rows += [(r[0], r[1]) for r in conn.execute(
        "SELECT member_id, name FROM hu_members ORDER BY (source = 'wapi') DESC, member_id")]
    for mid, name in rows:
        k = name_key(name)
        if not k:
            continue
        if k in seen and seen[k] != mid:
            out[k] = None
            out.shared.setdefault(k, [seen[k]])
            if mid not in out.shared[k]:
                out.shared[k].append(mid)
            out.names.setdefault(mid, name)
            continue
        seen[k] = mid
        out.setdefault(k, mid)
        out.names.setdefault(mid, name)
    return out


class MemberIndex(dict):
    def __init__(self):
        super().__init__()
        self.names = {}
        self.shared = {}    # name_key -> [member_id, ...] when two members share a name

    def resolve(self, conn, name, group, ts):
        """The member a shared name means on one vote (9 December 2026: since
        felicitas added former members, Bencsik János, Ferenczi Gábor, Kiss
        János and Németh Zsolt each named two people and 65 votes a name
        were stored as 'hu-name:'). The one whose group spell covers the
        vote's day in the vote's group; failing that, the one whose spell
        covers the day. Never a guess: two or none -> None."""
        k = name_key(name)
        mid = self.get(k)
        if mid or k not in self.shared:
            return mid
        day = (ts or "")[:10].replace(".", "-")
        if not day:
            return None
        covering = []
        for cand in self.shared[k]:
            for grp, start, end in conn.execute(
                    "SELECT grp, start, end FROM hu_group_spells WHERE member_id = ?", (cand,)):
                if (start or "") <= day and (not end or day <= end):
                    covering.append((cand, grp))
        for pool in ([c for c, g in covering if group and g == group], [c for c, g in covering]):
            pool = list(dict.fromkeys(pool))
            if len(pool) == 1:
                return pool[0]
        return None


def relink_shared_names(conn, index):
    """Rows kept as 'hu-name:<name>' whose name the index can now resolve
    (MemberIndex.resolve) take the member's id and stored name. Nothing is
    deleted. Returns the number of rows changed."""
    if not index.shared:
        return 0
    changed = 0
    rows = conn.execute("SELECT vote_ts, member_id, faction FROM hu_votes "
                        "WHERE member_id LIKE 'hu-name:%'").fetchall()
    for ts, mid, faction in rows:
        name = mid[len("hu-name:"):]
        got = index.resolve(conn, name, faction, ts)
        if not got or conn.execute("SELECT 1 FROM hu_votes WHERE vote_ts = ? AND member_id = ?",
                                   (ts, got)).fetchone():
            continue
        conn.execute("UPDATE hu_votes SET member_id = ?, name = ? WHERE vote_ts = ? AND member_id = ?",
                     (got, index.names.get(got) or name, ts, mid))
        changed += 1
    return changed


# --- storing ----------------------------------------------------------------------

def _gap(conn, today, detail, log=print):
    db.record_gap(conn, FEED, hu_wapi.redact(detail), today)


def store_members(conn, members, today):
    for m in members:
        conn.execute(
            "INSERT INTO hu_members (member_id, name, faction, current, county, constituency_no, "
            "image_url, source, as_of, first_seen, last_seen) VALUES (?,?,?,1,?,?,?,?,?,?,?) "
            "ON CONFLICT(member_id) DO UPDATE SET name=excluded.name, faction=excluded.faction, "
            "current=1, county=COALESCE(excluded.county, hu_members.county), "
            "constituency_no=COALESCE(excluded.constituency_no, hu_members.constituency_no), "
            "image_url=excluded.image_url, source=excluded.source, as_of=excluded.as_of, "
            "last_seen=excluded.last_seen",
            (m["member_id"], m["name"], m["faction"], m["county"], m["constituency_no"],
             m.get("image_url"), SOURCE, today, today, today))
    ids = [m["member_id"] for m in members]
    if ids:
        conn.execute("UPDATE hu_members SET current = 0 WHERE current = 1 AND member_id NOT IN "
                     "({0})".format(",".join("?" * len(ids))), ids)
    conn.commit()
    return len(members)


def store_mandate(conn, member_id, m):
    conn.execute("UPDATE hu_members SET mandate_from = COALESCE(?, mandate_from), mandate_to = "
                 "COALESCE(?, mandate_to), mandate_kind = COALESCE(?, mandate_kind) WHERE member_id = ?",
                 (m["mandate_from"], m["mandate_to"], m["mandate_kind"], member_id))


def store_mandates(conn, member_id, rec, today, source=SOURCE):
    """Replace one member's mandates and group spells with their kepviselo
    record's (every term), stamp the read, and set the current term's
    mandate on hu_members. Returns how many mandates the record gave."""
    conn.execute("DELETE FROM hu_mandates WHERE member_id = ?", (member_id,))
    conn.execute("DELETE FROM hu_group_spells WHERE member_id = ?", (member_id,))
    conn.executemany(
        "INSERT OR REPLACE INTO hu_mandates (member_id, ciklus, start, term, end, elected_on, "
        "district, kind, source, as_of) VALUES (?,?,?,?,?,?,?,?,?,?)",
        [(member_id, m["ciklus"] or "", m["start"] or "", m["term"], m["end"], m["elected_on"],
          m["district"], m["kind"], source, today) for m in rec["mandates"]])
    conn.executemany(
        "INSERT OR REPLACE INTO hu_group_spells (member_id, ciklus, grp, start, term, end, source, "
        "as_of) VALUES (?,?,?,?,?,?,?,?)",
        [(member_id, g["ciklus"] or "", g["group"], g["start"] or "", g["term"], g["end"], source,
          today) for g in rec["groups"]])
    conn.execute("UPDATE hu_members SET mandates_read = ?, mandates_found = ? WHERE member_id = ?",
                 (today, len(rec["mandates"]), member_id))
    current = [m for m in rec["mandates"] if m["term"] == CURRENT_TERM]
    if current:
        m = current[-1]
        store_mandate(conn, member_id, {
            "mandate_from": m["start"], "mandate_to": m["end"],
            "mandate_kind": "egyeni" if m["kind"] == "egyeni" else (
                "lista" if (m["kind"] or "").endswith("lista") else None)})
    return len(rec["mandates"])


def mandates_queue(conn, today):
    """The members whose kepviselo record to read, sitting members first.
    A record changes only when a mandate starts or ends, so a member is read:

      * never read (a new member, or a former member we hold and have not
        read: karzat's, or one who left before the W-API);
      * read before this term began (TERM_START): once a term;
      * sitting, but the record we hold has no mandate of this term (they
        took a seat since: a list replacement, a by-election);
      * no longer sitting, but the record we hold has this term's mandate
        open (they left: the end date is read once it is recorded).

    The last two are asked at most once a week (EMPTY_RETRY_DAYS) while the
    record still says the same, and an empty record (no mandate at all) is
    asked again only after EMPTY_RETRY_DAYS * 4."""
    t = datetime.date.fromisoformat(today)
    week = (t - datetime.timedelta(days=EMPTY_RETRY_DAYS)).isoformat()
    month = (t - datetime.timedelta(days=EMPTY_RETRY_DAYS * 4)).isoformat()
    out = []
    for mid, current, read, found, has_cur, open_cur in conn.execute(
            "SELECT m.member_id, COALESCE(m.current, 0), m.mandates_read, m.mandates_found, "
            "EXISTS (SELECT 1 FROM hu_mandates x WHERE x.member_id = m.member_id AND x.term = ?), "
            "EXISTS (SELECT 1 FROM hu_mandates x WHERE x.member_id = m.member_id AND x.term = ? "
            "AND x.end IS NULL) FROM hu_members m WHERE m.member_id NOT LIKE 'hu-name:%'",
            (CURRENT_TERM, CURRENT_TERM)).fetchall():
        if read is None or read < TERM_START:
            due = True
        elif found == 0:
            due = read <= month
        elif current and not has_cur:
            due = read <= week
        elif not current and open_cur:
            due = read <= week
        else:
            due = False
        if due:
            out.append((0 if current else 1, 0 if read is None else 1, mid))
    return [mid for _, _, mid in sorted(out)]


def store_sittings(conn, sittings, today):
    for s in sittings:
        conn.execute(
            "INSERT INTO hu_sittings (date, day_no, weekday, session, kind, note, source, "
            "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(date) DO UPDATE SET "
            "day_no=excluded.day_no, weekday=excluded.weekday, session=excluded.session, "
            "kind=excluded.kind, note=excluded.note, source=excluded.source, "
            "last_seen=excluded.last_seen",
            (s["date"], s["day_no"], s["weekday"], s["session"], s["kind"], s["note"], SOURCE,
             today, today))
    conn.commit()
    return len(sittings)


def _paper_title(conn, key):
    if not key:
        return None
    got = conn.execute("SELECT title FROM hu_papers WHERE paper_key = ?", (key,)).fetchone()
    return got[0] if got else None


def by_izon(conn):
    return {str(r[0]): r[1] for r in conn.execute("SELECT izon, paper_key FROM hu_papers "
                                                  "WHERE izon IS NOT NULL")}


def store_division(conn, v, tax, wl, today, izon=None, source=SOURCE):
    """Upsert one vote from szavazasok (or szavazas). Returns its paper key."""
    past = hu_store.past_term(v["date"])
    izon = izon if izon is not None else ({} if past else by_izon(conn))
    motion = (v.get("motions") or [None])[0] or {}
    paper_key = hu_store.paper_of(motion.get("iromany") or "", izon) if motion else None
    # An earlier term's vote takes nothing from hu_papers, which holds the
    # current term's papers under the same numbers (hu_store.term_key).
    paper_key = hu_store.term_key(paper_key, v["date"])
    title = (None if past else _paper_title(conn, paper_key)) or motion.get("title") or v.get("note")
    kind_m = hu_store.motion_kind(motion.get("iromany") or "")
    areas, terms, tier, rule, watched = hu_store.classify_division(
        tax, wl, paper_key, title, kind_m, motion.get("outcome"))
    majority, secret, kind = hu_store.mode_of(v.get("mode"))
    conn.execute(
        "INSERT INTO hu_divisions (vote_ts, date, time, mode, secret, kind, majority, yes, no, "
        "abstain, total, passed, result, motion, motion_kind, outcome, paper_key, title, "
        "group_tallies, areas, matched_terms, tier, rule, watched, source, as_of, first_seen, "
        "last_seen, note, motion_by) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(vote_ts) DO UPDATE SET date=excluded.date, time=excluded.time, "
        "mode=excluded.mode, secret=excluded.secret, kind=excluded.kind, "
        "majority=excluded.majority, yes=excluded.yes, no=excluded.no, abstain=excluded.abstain, "
        "total=excluded.total, passed=excluded.passed, result=excluded.result, "
        "motion=excluded.motion, motion_kind=excluded.motion_kind, outcome=excluded.outcome, "
        "paper_key=excluded.paper_key, title=excluded.title, "
        "group_tallies=COALESCE(excluded.group_tallies, hu_divisions.group_tallies), "
        # A vote first read from the public site (tools/hu_felicitas.py, while
        # the W-API refused us) has yes, no and abstain only: when the W-API
        # takes it over, its positions are read again from the W-API.
        "positions_read=CASE WHEN hu_divisions.source = 'felicitas' AND excluded.source != "
        "'felicitas' THEN 0 ELSE hu_divisions.positions_read END, "
        "areas=excluded.areas, matched_terms=excluded.matched_terms, tier=excluded.tier, "
        "rule=excluded.rule, watched=excluded.watched, source=excluded.source, "
        "as_of=excluded.as_of, last_seen=excluded.last_seen, note=excluded.note, "
        "motion_by=excluded.motion_by",
        (v["ts"], v["date"], v["time"], v["mode"], secret, kind, majority, v["yes"], v["no"],
         v["abstain"], v["total"], hu_store.passed_of(v["result"]), v["result"],
         motion.get("iromany") or None, kind_m, motion.get("outcome"), paper_key, title,
         json.dumps(v["groups"], ensure_ascii=False) if v.get("groups") else None,
         hu_store.dumps(areas), hu_store.dumps(terms), tier, rule, int(watched), source, today,
         today, today, v.get("note"),
         json.dumps(motion.get("by") or [], ensure_ascii=False) if motion else None))
    return paper_key


def store_positions(conn, v, index, today):
    """Replace a vote's positions with the record's. Returns (stored, unplaced
    names, unknown words)."""
    rows, unplaced, unknown = [], [], []
    for name, group, word in v["positions"]:
        mid = (index.resolve(conn, name, group, v["ts"]) if hasattr(index, "resolve")
               else index.get(name_key(name)))
        if not mid:
            mid = "hu-name:" + name
            unplaced.append(name)
        pos = hu_store.wapi_position(word)
        if pos not in hu_store.POSITIONS.values():
            unknown.append(word)
        stored = getattr(index, "names", {}).get(mid) or name
        rows.append((v["ts"], mid, stored, group, pos, SOURCE, today))
    conn.execute("DELETE FROM hu_votes WHERE vote_ts = ?", (v["ts"],))
    conn.executemany("INSERT OR REPLACE INTO hu_votes (vote_ts, member_id, name, faction, position, "
                     "source, as_of) VALUES (?,?,?,?,?,?,?)", rows)
    conn.execute("UPDATE hu_divisions SET positions_read = 1, group_tallies = ? WHERE vote_ts = ?",
                 (json.dumps(v["groups"], ensure_ascii=False), v["ts"]))
    return len(rows), unplaced, unknown


def store_paper_row(conn, p, tax, wl, today):
    """Upsert one paper from iromanyok (title, list status, submitters)."""
    key = p["paper_key"]
    areas, terms, tier, rule, watched = hu_store.classify_paper(tax, wl, key, p["title"])
    conn.execute(
        "INSERT INTO hu_papers (paper_key, izon, kind, title, submitters, status_kind, page_url, "
        "areas, matched_terms, tier, rule, watched, source, as_of, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(paper_key) DO UPDATE SET "
        "izon=excluded.izon, kind=excluded.kind, title=excluded.title, "
        "submitters=CASE WHEN hu_papers.details_at IS NULL THEN excluded.submitters "
        "ELSE hu_papers.submitters END, status_kind=excluded.status_kind, "
        "page_url=excluded.page_url, areas=excluded.areas, matched_terms=excluded.matched_terms, "
        "tier=excluded.tier, rule=excluded.rule, watched=excluded.watched, "
        "source=excluded.source, as_of=excluded.as_of, last_seen=excluded.last_seen",
        (key, p["izon"], key.split("/")[0], p["title"], hu_store.dumps(p["submitters"]),
         p["status_kind"], p["page_url"], hu_store.dumps(areas), hu_store.dumps(terms), tier, rule,
         int(watched), SOURCE, today, today, today))


def store_paper_detail(conn, d, tax, wl, today, source=SOURCE):
    """A paper's iromany record: properties, promulgation and events."""
    key = d["paper_key"]
    areas, terms, tier, rule, watched = hu_store.classify_paper(tax, wl, key, d["title"])
    issue = (hu_store.issue_key(d["promulgated_on"][:4], d["mk_issue"])
             if d["mk_issue"] and d["promulgated_on"] else None)
    conn.execute(
        "INSERT INTO hu_papers (paper_key, izon, kind, type, main_type, title, status, submitted_on, "
        "submitters, addressee, procedure, promulgated_issue, promulgated_on, law_ref, url, "
        "page_url, areas, matched_terms, tier, rule, watched, source, as_of, first_seen, last_seen, "
        "details_at, last_sub) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(paper_key) DO UPDATE SET izon=excluded.izon, kind=excluded.kind, "
        "type=excluded.type, main_type=excluded.main_type, title=excluded.title, "
        "status=excluded.status, submitted_on=COALESCE(excluded.submitted_on, hu_papers.submitted_on), "
        "submitters=excluded.submitters, addressee=COALESCE(excluded.addressee, hu_papers.addressee), "
        "procedure=excluded.procedure, "
        "promulgated_issue=COALESCE(excluded.promulgated_issue, hu_papers.promulgated_issue), "
        "promulgated_on=COALESCE(excluded.promulgated_on, hu_papers.promulgated_on), "
        "law_ref=COALESCE(excluded.law_ref, hu_papers.law_ref), "
        "url=COALESCE(excluded.url, hu_papers.url), "
        "page_url=COALESCE(excluded.page_url, hu_papers.page_url), areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, rule=excluded.rule, "
        "watched=excluded.watched, source=excluded.source, as_of=excluded.as_of, "
        "last_seen=excluded.last_seen, details_at=excluded.details_at, last_sub=excluded.last_sub",
        (key, d["izon"], key.split("/")[0], d["type"], d["main_type"], d["title"], d["status"],
         d["submitted_on"], hu_store.dumps(d["submitters"]), d["addressee"], d["procedure"], issue,
         d["promulgated_on"], d["promulgation_no"], d["text_url"], d["page_url"],
         hu_store.dumps(areas), hu_store.dumps(terms), tier, rule, int(watched), source, today,
         today, today, today, d["last_sub"]))
    conn.execute("DELETE FROM hu_paper_events WHERE paper_key = ?", (key,))
    conn.executemany(
        "INSERT INTO hu_paper_events (paper_key, seq, date, description, related, note, speech, "
        "source, as_of) VALUES (?,?,?,?,?,?,?,?,?)",
        [(key, e["seq"], e["date"], e["description"], e["related"], e["note"], e["speech"], source,
          today) for e in d["events"]])


def past_terms(conn, tax, wl):
    """The votes of earlier terms: their papers' keys with the term, and the
    classification from the title each vote itself carries. A title that is
    the current term's paper of the same number was written by the join this
    replaces: it is cleared (tools/hu_felicitas.py --term N --since reads the
    record's own again), and so is a letter that join gave a bare number.
    Returns how many votes changed. No vote or position is removed."""
    n = 0
    current = dict(conn.execute("SELECT paper_key, title FROM hu_papers"))
    for ts, date, motion, paper, title, kind, outcome, old in conn.execute(
            "SELECT vote_ts, date, motion, paper_key, title, motion_kind, outcome, "
            "areas || '|' || COALESCE(rule, '') || '|' || COALESCE(watched, 0) FROM hu_divisions "
            "WHERE source IN (?, ?) AND date < ?",
            (SOURCE, FELICITAS, hu_store.CURRENT_FROM)).fetchall():
        key, t = paper, title
        if paper in current and t == current[paper]:
            t = None
            if not (motion or "")[:1].isalpha():
                key = None
        key = hu_store.term_key(key, date)
        areas, terms, tier, rule, watched = hu_store.classify_division(tax, wl, key, t, kind, outcome)
        new = "{0}|{1}|{2}".format(hu_store.dumps(areas), rule or "", int(watched))
        if key != paper or t != title or new != old:
            conn.execute("UPDATE hu_divisions SET paper_key=?, title=?, areas=?, matched_terms=?, "
                         "tier=?, rule=?, watched=? WHERE vote_ts=?",
                         (key, t, hu_store.dumps(areas), hu_store.dumps(terms), tier, rule,
                          int(watched), ts))
            n += 1
    return n


def link_divisions(conn, tax, wl):
    """Join every vote whose paper is unknown to the papers now stored (by the
    paper's number in the term, never by title), and re-derive each vote's
    classification from its paper. Returns how many votes changed."""
    izon = by_izon(conn)
    n = past_terms(conn, tax, wl)
    for ts, motion, paper, title, kind, outcome, src, old in conn.execute(
            "SELECT vote_ts, motion, paper_key, title, motion_kind, outcome, source, "
            "areas || '|' || COALESCE(rule, '') || '|' || COALESCE(watched, 0) FROM hu_divisions "
            "WHERE source IN (?, ?) AND date >= ?",
            (SOURCE, FELICITAS, hu_store.CURRENT_FROM)).fetchall():
        key = paper or (hu_store.paper_of(motion or "", izon) if motion else None)
        t = _paper_title(conn, key) or title
        areas, terms, tier, rule, watched = hu_store.classify_division(tax, wl, key, t, kind, outcome)
        new = "{0}|{1}|{2}".format(hu_store.dumps(areas), rule or "", int(watched))
        if key != paper or t != title or new != old:
            conn.execute("UPDATE hu_divisions SET paper_key=?, title=?, areas=?, matched_terms=?, "
                         "tier=?, rule=?, watched=? WHERE vote_ts=?",
                         (key, t, hu_store.dumps(areas), hu_store.dumps(terms), tier, rule,
                          int(watched), ts))
            n += 1
    # A bill's final vote: the latest vote on it whose outcome is the paper
    # itself ("önálló indítvány ... elfogadva"), where the record names none.
    conn.execute(
        "UPDATE hu_papers SET final_vote_ts = (SELECT MAX(d.vote_ts) FROM hu_divisions d WHERE "
        "d.paper_key = hu_papers.paper_key AND d.outcome LIKE 'önálló indítvány%') WHERE "
        "source = ? AND EXISTS (SELECT 1 FROM hu_divisions d WHERE d.paper_key = "
        "hu_papers.paper_key AND d.outcome LIKE 'önálló indítvány%')", (SOURCE,))
    conn.commit()
    return n


COMMITTEE_SOURCE = "hu-bizottsagok"     # mi_groups.source


def committee_kind(kind):
    """mi_groups.kind for the record's tipus: an inquiry committee
    (vizsgálóbizottság) is 'inquiry', every other body a 'committee'."""
    k = (kind or "").lower()
    return "inquiry" if any(k.startswith(i) for i in hu_wapi.INQUIRY_KINDS) else "committee"


def store_committees(conn, bodies, today, complete=True, source=SOURCE):
    """Each committee read (hu_wapi.parse_committee dicts) into hu_committees
    and its invitation into hu_committee_meetings; the seats into mi_groups
    (source COMMITTEE_SOURCE), replaced only when `complete` (every listed
    body read: a partial read leaves last run's seats standing). Returns
    (bodies, seats, meetings)."""
    from src import member_intel as mi
    mi.ensure(conn)
    # The store's key only for a member we hold (step 1 ran first this run);
    # the nationality advocates (nemzetiségi szószólók), who sit on the
    # Nationalities Committee without being members, keep their p_azon as the
    # source's id and their printed name only.
    known = {r[0] for r in conn.execute("SELECT member_id FROM hu_members")}
    meetings = 0
    groups = []
    for b in bodies:
        conn.execute(
            "INSERT INTO hu_committees (committee_id, name, kind, parent_id, created, seats, "
            "next_meeting, source, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(committee_id) DO UPDATE SET name=excluded.name, kind=excluded.kind, "
            "parent_id=excluded.parent_id, created=excluded.created, seats=excluded.seats, "
            "next_meeting=excluded.next_meeting, source=excluded.source, last_seen=excluded.last_seen",
            (b["committee_id"], b["name"], b["kind"], b["parent_id"], b["created"], len(b["seats"]),
             b["meeting_date"], source, today, today))
        if b["meeting_date"]:
            conn.execute(
                "INSERT INTO hu_committee_meetings (committee_id, date, time, name, url, source, "
                "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(committee_id, date, time) "
                "DO UPDATE SET name=excluded.name, url=excluded.url, last_seen=excluded.last_seen",
                (b["committee_id"], b["meeting_date"], b["meeting_time"] or "", b["name"],
                 b["invitation_url"], source, today, today))
            meetings += 1
        for seat in b["seats"]:
            groups.append(mi.group(member_key=seat["member_id"] if seat["member_id"] in known
                                   else None, member_ref=seat["member_id"],
                                   name=seat["name"], kind=committee_kind(b["kind"]),
                                   group_type=b["kind"], group_key=b["committee_id"],
                                   group_name=b["name"], role=seat["role"]))
    if complete:
        mi.replace(conn, "hu", COMMITTEE_SOURCE, today, groups, (), full=True,
                   note="{0} committee(s) and sub-committee(s) read".format(len(bodies)))
    conn.commit()
    return len(bodies), len(groups), meetings


def record_source(conn, today):
    one = lambda sql: conn.execute(sql, (SOURCE,)).fetchone()[0]  # noqa: E731
    counts = {"members": one("SELECT COUNT(*) FROM hu_members WHERE source = ?"),
              "papers": one("SELECT COUNT(*) FROM hu_papers WHERE source = ?"),
              "divisions": one("SELECT COUNT(*) FROM hu_divisions WHERE source = ?"),
              "positions": one("SELECT COUNT(*) FROM hu_votes WHERE source = ?")}
    conn.execute(
        "INSERT INTO hu_sources (source, name, url, licence, attribution, data_from, data_to, "
        "loaded_at, counts) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(source) DO UPDATE SET "
        "data_from=excluded.data_from, data_to=excluded.data_to, loaded_at=excluded.loaded_at, "
        "counts=excluded.counts, licence=excluded.licence, attribution=excluded.attribution",
        (SOURCE, hu_store.WAPI_NAME, hu_wapi.BASE, LICENCE, ATTRIBUTION,
         one("SELECT MIN(date) FROM hu_divisions WHERE source = ?"),
         one("SELECT MAX(date) FROM hu_divisions WHERE source = ?"), today,
         json.dumps(counts)))
    conn.commit()
    return counts


# --- what to read -------------------------------------------------------------------

def days_to_read(conn, today, since=None, sittings=None, floor=TERM_START, until=None):
    """The sitting days whose votes to (re)read: every day never read, the
    last RECHECK_DAYS days, and every day from `since`. Without the sitting
    days (ulesnap failed) every weekday since the last vote read is asked."""
    recheck = (datetime.date.fromisoformat(today) - datetime.timedelta(days=RECHECK_DAYS)).isoformat()
    read = {r[0] for r in conn.execute("SELECT DISTINCT date FROM hu_divisions WHERE source = ?",
                                       (SOURCE,))}
    read |= {r[0] for r in conn.execute("SELECT date FROM hu_sittings WHERE votes_read IS NOT NULL")}
    if sittings:
        days = sorted(s["date"] for s in sittings if s["date"] <= today)
    else:
        last = max(read, default=floor)
        d, days = datetime.date.fromisoformat(min(last, recheck)), []
        while d.isoformat() <= today:
            if d.weekday() < 5:
                days.append(d.isoformat())
            d += datetime.timedelta(days=1)
    return [d for d in days if d >= floor and (until is None or d <= until) and (
        (since and d >= since) or d >= recheck or d not in read)]


def positions_queue(conn):
    """Votes whose positions the record has and we have not read from it:
    on our ground first, then the rest, newest first."""
    return [r[0] for r in conn.execute(
        "SELECT vote_ts FROM hu_divisions WHERE source = ? AND COALESCE(positions_read, 0) = 0 "
        "AND secret = 0 AND kind = 'dontes' ORDER BY (areas != '[]' OR rule = 'HU4' OR "
        "watched = 1) DESC, vote_ts DESC", (SOURCE,))]


def details_queue(conn, today):
    """Papers whose iromany record to read: never read, or still in progress
    and read more than REFRESH_DAYS ago. Papers a vote names, then bills,
    resolutions, reports and interpellations, then papers on our ground,
    then the rest; newest first within each."""
    stale = (datetime.date.fromisoformat(today) - datetime.timedelta(days=REFRESH_DAYS)).isoformat()
    rows = conn.execute(
        "SELECT p.paper_key, p.kind, p.izon, p.details_at, COALESCE(p.status_kind, ''), "
        "(p.areas != '[]' OR p.rule = 'HU4' OR p.watched = 1), "
        "EXISTS (SELECT 1 FROM hu_divisions d WHERE d.paper_key = p.paper_key AND "
        "d.source = ? AND (p.details_at IS NULL OR d.last_seen > p.details_at)) "
        "FROM hu_papers p WHERE p.source = ?", (SOURCE, SOURCE)).fetchall()
    out = []
    for key, kind, izon, at, status, ours, voted in rows:
        due = at is None or voted or (status not in ("lezárt",) and at < stale)
        if not due:
            continue
        rank = 0 if voted else (1 if kind in DETAIL_FIRST else (2 if ours else 3))
        out.append((rank, -int(izon or 0), key))
    return [k for _, _, k in sorted(out)]


# --- the run ----------------------------------------------------------------------

def run(conn, api, today, budget, tax, wl, since=None, log=print, limit=None, term=None):
    """One collection. Returns a summary dict; never raises on a source failure."""
    s = {"members": 0, "mandates": 0, "mandate_rows": 0, "mandates_empty": [],
         "unknown_seats": set(), "unnumbered_terms": set(), "left_mandates": 0,
         "sittings": 0, "days": 0, "votes": 0, "positions_read": 0,
         "positions": 0, "papers": 0, "details": 0, "gaps": 0, "unplaced": set(),
         "unknown_words": set(), "left_positions": 0, "left_details": 0, "blocked": None,
         "committees": 0, "committee_seats": 0, "meetings": 0}

    def gap(detail):
        s["gaps"] += 1
        _gap(conn, today, detail)

    def ask(service, **params):
        try:
            return api.get(service, **params)
        except hu_wapi.Blocked as exc:
            s["blocked"] = str(exc)
            gap("W-API blocked: {0}; nothing more asked this run".format(exc))
        except hu_wapi.WapiError as exc:
            gap("W-API {0} failed: {1}".format(service, exc))
        return None

    listed = []
    root = ask("kepviselok")
    if root is not None:
        listed = hu_wapi.parse_members(root)
        s["members"] = store_members(conn, listed, today)
    # 1b. Each member's kepviselo record: every mandate of every term since
    # 1990 and the dated groups (hu_mandates, hu_group_spells), read once a
    # term or when a mandate starts or ends (mandates_queue), within
    # MANDATES_S of the run. A member not reached is read next run.
    began = time.monotonic()
    queue = [] if s["blocked"] else mandates_queue(conn, today)
    for mid in queue:
        if s["blocked"] or budget.exhausted() or time.monotonic() - began > MANDATES_S:
            break
        root = ask("kepviselo", p_azon=mid)
        if root is None:
            continue
        rec = hu_wapi.parse_mandates(root)
        n = store_mandates(conn, mid, rec, today)
        s["mandates"] += 1
        s["mandate_rows"] += n
        if not n:
            s["mandates_empty"].append(mid)
        s["unknown_seats"].update(m["district"] or "(none)" for m in rec["mandates"]
                                  if m["kind"] is None)
        s["unnumbered_terms"].update(m["ciklus"] or "(none)" for m in rec["mandates"]
                                     if m["term"] is None)
        if s["mandates"] % 25 == 0:
            conn.commit()
    conn.commit()
    s["left_mandates"] = len(mandates_queue(conn, today)) if queue else 0
    if s["left_mandates"]:
        log("  {0} member record(s) left for the next run (kepviselo)".format(s["left_mandates"]))
    if s["mandates_empty"]:
        gap("kepviselo: {0} member record(s) carry no mandate: {1}".format(
            len(s["mandates_empty"]), ", ".join(s["mandates_empty"][:10])))
    if s["unknown_seats"]:
        gap("kepviselo: seat name(s) not in src/hu_wapi.MANDATE_KINDS, kind left empty: "
            "{0}".format(", ".join(sorted(s["unknown_seats"])[:10])))
    if s["unnumbered_terms"]:
        gap("kepviselo: term(s) not in src/hu_wapi.TERM_NUMBERS, kept verbatim: {0}".format(
            ", ".join(sorted(s["unnumbered_terms"]))))
    sittings = None
    if not s["blocked"]:
        root = ask("ulesnap", p_ckl=str(term) if term else hu_wapi.TERM)
        if root is not None:
            sittings = hu_wapi.parse_sittings(root)
            s["sittings"] = store_sittings(conn, sittings, today)
    if not s["blocked"]:
        root = ask("iromanyok")
        if root is not None:
            for p in hu_wapi.parse_papers(root):
                store_paper_row(conn, p, tax, wl, today)
                s["papers"] += 1
            conn.commit()
    izon = {} if term and term != CURRENT_TERM else by_izon(conn)
    floor, until = term_span(term) if term else (TERM_START, None)
    for day in ([] if s["blocked"] else days_to_read(conn, today, since, sittings, floor, until)):
        root = ask("szavazasok", p_datum_tol=hu_wapi.api_date(day), p_datum_ig=hu_wapi.api_date(day))
        if root is None:
            if s["blocked"]:
                break
            continue
        got = hu_wapi.parse_vote_list(root)
        if len(got) >= 400:
            gap("szavazasok {0}: {1} rows, at the API's cap; some votes may be missing".format(
                day, len(got)))
        for v in got:
            store_division(conn, v, tax, wl, today, izon)
        conn.execute("UPDATE hu_sittings SET votes_read = ? WHERE date = ?", (today, day))
        s["days"] += 1
        s["votes"] += len(got)
        conn.commit()
    link_divisions(conn, tax, wl)
    index = member_index(conn, listed)

    def drain_positions(only_ours):
        for ts in positions_queue(conn):
            if s["blocked"] or budget.exhausted() or (limit is not None and s["positions_read"] >= limit):
                return False
            if only_ours and not conn.execute(
                    "SELECT 1 FROM hu_divisions WHERE vote_ts = ? AND (areas != '[]' OR rule = 'HU4' "
                    "OR watched = 1)", (ts,)).fetchone():
                return True
            root = ask("szavazas", p_szavdatum=ts)
            if root is None:
                continue
            v = hu_wapi.parse_vote(root)
            if not v or v["ts"] != ts:
                gap("szavazas {0}: the reply carries no such vote".format(ts))
                continue
            n, unplaced, unknown = store_positions(conn, v, index, today)
            s["positions_read"] += 1
            s["positions"] += n
            s["unplaced"].update(unplaced)
            s["unknown_words"].update(unknown)
            if s["positions_read"] % 25 == 0:
                conn.commit()
        return True

    def drain_details(ranks_first):
        for key in details_queue(conn, today):
            if s["blocked"] or budget.exhausted():
                return False
            kind = key.split("/")[0]
            if ranks_first and kind not in DETAIL_FIRST and not conn.execute(
                    "SELECT 1 FROM hu_divisions WHERE paper_key = ?", (key,)).fetchone():
                return True
            izon_ = conn.execute("SELECT izon FROM hu_papers WHERE paper_key = ?", (key,)).fetchone()[0]
            root = ask("iromany", p_izon=izon_)
            if root is None:
                continue
            d = hu_wapi.parse_paper(root)
            if not d or d["paper_key"] != key:
                gap("iromany {0}: the reply is for {1}".format(key, d and d["paper_key"]))
                continue
            store_paper_detail(conn, d, tax, wl, today)
            s["details"] += 1
            if s["details"] % 25 == 0:
                conn.commit()
        return True

    # 4b. The committees, their seats and their next meetings (every run),
    # read after the positions on our ground and the first papers: on 18
    # November 2026 the budget ran out in this step (36 of 40 read), before
    # any of 16 November's ten votes had their positions read.
    def read_committees():
        if not s["blocked"]:
            root = ask("bizottsagok")
            if root is not None:
                listed_bodies, bodies = hu_wapi.parse_committees(root), []
                for c in listed_bodies:
                    if s["blocked"] or budget.exhausted():
                        break
                    got = ask("bizottsag", p_biz=c["committee_id"])
                    b = hu_wapi.parse_committee(got, c["committee_id"]) if got is not None else None
                    if b is None:
                        if got is not None:
                            gap("bizottsag {0}: the reply holds no committee".format(c["committee_id"]))
                        continue
                    b["parent_id"] = b["parent_id"] or c["parent_id"]
                    bodies.append(b)
                complete = bool(listed_bodies) and len(bodies) == len(listed_bodies)
                n, seats, meetings = store_committees(conn, bodies, today, complete=complete)
                s["committees"], s["committee_seats"], s["meetings"] = n, seats, meetings
                if not complete:
                    gap("bizottsag: {0} of {1} committee(s) read; last run's seats kept".format(
                        n, len(listed_bodies)))

    drain_positions(only_ours=True)
    drain_details(ranks_first=True)
    drain_positions(only_ours=False)
    read_committees()
    drain_details(ranks_first=False)
    conn.commit()
    s["relinked"] = relink_shared_names(conn, index)
    if s["relinked"]:
        log("  {0} position(s) kept under a shared name joined to their member".format(s["relinked"]))
    conn.commit()
    link_divisions(conn, tax, wl)
    s["left_positions"] = len(positions_queue(conn))
    s["left_details"] = len(details_queue(conn, today))
    if s["left_positions"] or s["left_details"]:
        log(budget.disclose("W-API requests", api.requests) if budget.exhausted() else
            "  {0} vote(s) and {1} paper(s) left for the next run".format(
                s["left_positions"], s["left_details"]))
    if s["unplaced"]:
        gap("{0} name(s) in the vote record joined to no member: {1}".format(
            len(s["unplaced"]), ", ".join(sorted(s["unplaced"])[:10])))
    if s["unknown_words"]:
        gap("position word(s) not in src/hu_store.WAPI_POSITIONS, kept verbatim: {0}".format(
            ", ".join(sorted(s["unknown_words"]))))
    s["counts"] = record_source(conn, today)
    return s


def measure(conn):
    one = lambda sql, *a: conn.execute(sql, a).fetchone()[0]  # noqa: E731
    ours = "(areas != '[]' OR rule = 'HU4' OR watched = 1)"
    return {
        "members": one("SELECT COUNT(*) FROM hu_members WHERE source = ?", SOURCE),
        "current": one("SELECT COUNT(*) FROM hu_members WHERE current = 1"),
        "sittings": one("SELECT COUNT(*) FROM hu_sittings"),
        "papers": one("SELECT COUNT(*) FROM hu_papers WHERE source = ?", SOURCE),
        "papers_detailed": one("SELECT COUNT(*) FROM hu_papers WHERE details_at IS NOT NULL"),
        "papers_ours": one("SELECT COUNT(*) FROM hu_papers WHERE source = ? AND " + ours, SOURCE),
        "events": one("SELECT COUNT(*) FROM hu_paper_events"),
        "divisions": one("SELECT COUNT(*) FROM hu_divisions WHERE source = ?", SOURCE),
        "divisions_karzat": one("SELECT COUNT(*) FROM hu_divisions WHERE source LIKE 'karzat@%'"),
        "divisions_ours": one("SELECT COUNT(*) FROM hu_divisions WHERE " + ours),
        "amendment_votes": one("SELECT COUNT(*) FROM hu_divisions WHERE outcome LIKE '%módosító%' "
                               "AND motion_kind = 'amendment'"),
        "positions_read": one("SELECT COUNT(*) FROM hu_divisions WHERE positions_read = 1"),
        "positions": one("SELECT COUNT(*) FROM hu_votes WHERE source = ?", SOURCE),
        "unplaced": one("SELECT COUNT(DISTINCT member_id) FROM hu_votes WHERE member_id LIKE "
                        "'hu-name:%'"),
        "with_mandates": one("SELECT COUNT(DISTINCT member_id) FROM hu_mandates"),
        "mandate_rows": one("SELECT COUNT(*) FROM hu_mandates"),
        "first_term": one("SELECT MIN(term) FROM hu_mandates"),
        "committees": one("SELECT COUNT(*) FROM hu_committees"),
        "committee_seats": one("SELECT COUNT(*) FROM mi_groups WHERE cc = 'hu' AND source = ?",
                               COMMITTEE_SOURCE) if one(
            "SELECT COUNT(*) FROM sqlite_master WHERE name = 'mi_groups'") else 0,
        "meetings": one("SELECT COUNT(*) FROM hu_committee_meetings"),
        "from": one("SELECT MIN(date) FROM hu_divisions WHERE source = ?", SOURCE),
        "to": one("SELECT MAX(date) FROM hu_divisions WHERE source = ?", SOURCE),
    }


def summary_line(m):
    return ("hu-rollcalls: store: {members} member(s) from the W-API ({current} sitting), "
            "{with_mandates} with every term's mandates ({mandate_rows} mandate(s), from term "
            "{first_term}), {sittings} sitting day(s); {divisions} vote(s) {from} to {to} ({divisions_ours} on our "
            "ground of all sources, {amendment_votes} amendment votes; {divisions_karzat} still "
            "karzat's), positions read for {positions_read} ({positions} positions, {unplaced} "
            "unplaced name(s)); {papers} paper(s), {papers_detailed} with their record, "
            "{papers_ours} on our ground, {events} event(s); {committees} committee(s) with "
            "{committee_seats} seat(s), {meetings} meeting invitation(s)").format(**m)


def reclassify(conn, tax, wl):
    n = 0
    for key, title in conn.execute("SELECT paper_key, title FROM hu_papers WHERE source = ?",
                                   (SOURCE,)).fetchall():
        areas, terms, tier, rule, watched = hu_store.classify_paper(tax, wl, key, title)
        conn.execute("UPDATE hu_papers SET areas=?, matched_terms=?, tier=?, rule=?, watched=? "
                     "WHERE paper_key=?", (hu_store.dumps(areas), hu_store.dumps(terms), tier,
                                           rule, int(watched), key))
        n += 1
    conn.commit()
    return n + link_divisions(conn, tax, wl)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--since", help="re-read every sitting day's votes from this ISO date")
    ap.add_argument("--limit", type=int, help="read at most this many votes' positions")
    ap.add_argument("--term", type=int, choices=sorted(TERM_STARTS),
                    help="an earlier term's sitting days and votes (the history backfill)")
    ap.add_argument("--reclassify", action="store_true")
    ap.add_argument("--summary", action="store_true", help="print the store's counts, offline")
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    hu_store.ensure_schema(conn)
    today = datetime.date.today().isoformat()
    tax, wl = hu_store.load_taxonomy(), hu_store.watchlist()
    if args.summary:
        print(summary_line(measure(conn)))
        return 0
    if args.reclassify:
        print("hu-rollcalls: reclassified {0} row(s)".format(reclassify(conn, tax, wl)))
        return 0
    from src.http import HttpClient
    from src.robots_guard import guard
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=hu_wapi.THROTTLE_S), FEED)
    api = hu_wapi.Wapi(client)
    if not api.token:
        _gap(conn, today, "no W-API token ({0} is not set): nothing read from the "
                          "Országgyűlés this run".format(hu_wapi.TOKEN_ENV))
        conn.commit()
        return 3
    started = time.monotonic()
    s = run(conn, api, today, drain.Budget(args.budget_seconds), tax, wl, since=args.since,
            limit=args.limit, term=args.term)
    print("hu-rollcalls: {members} member(s), {mandates} member record(s) read ({mandate_rows} "
          "mandate(s)), {sittings} sitting day(s), {days} day(s) of votes "
          "read ({votes} vote(s)), {papers} paper(s) listed, {committees} committee(s) "
          "({committee_seats} seat(s), {meetings} invitation(s)); positions of {positions_read} vote(s) "
          "({positions} positions), {details} paper record(s); {gaps} gap(s); {req} request(s) "
          "in {secs:.0f}s".format(req=api.requests, secs=time.monotonic() - started, **s))
    print(summary_line(measure(conn)))
    conn.close()
    return 3 if s["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
