"""Weekly orchestrator (handoff section 8): pull -> filter -> triage -> store,
then render the Monday edition as a byproduct of the store.

Two-phase, per the handoff cron design (Sunday pull, Monday render):

  python3 run_weekly.py --pull 2026-07-06     # ingest + triage + emit review file
  python3 run_weekly.py --render 2026-07-06   # apply review edits, render edition
  python3 run_weekly.py --draft 2026-07-06    # pull + render immediately, no human step

Mode is detected from What's On for the edition week: zero Commons/Lords chamber
events => recess. Feeds are pulled live through src/http.py.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys
from concurrent import futures

import yaml

from src import (actionable, board, clausetext, daysweep, db, digest, filter as filt, intel, members, publish, review,
                 spend, stance, triage)
from src.http import FetchError, HttpClient
from src.ingest import (amendments, bills, caselaw, committee_pubs, committees, consultations, divisions,
                        edms, hansard, oral, petitions, regulators,
                        legislation, pqs, scotland, sis, whatson, wms)

ROOT = os.path.dirname(os.path.abspath(__file__))


def board_bill_specs(wl):
    """(live, closure_candidates) as {bill_id: spec} from watchlist.yaml.

    Live bills come from `bills:`; closure candidates are `fallen_bills:` plus
    any `acts_watch:` entry carrying a bill_id. `why` renders on the board.
    """
    live = {int(k): dict(v) for k, v in (wl.bills_raw or {}).items()}
    candidates = {int(k): dict(v) for k, v in (wl.fallen_raw or {}).items()}
    for act in (wl.acts_raw or []):
        if act.get("bill_id"):
            candidates[int(act["bill_id"])] = {
                "areas": act.get("areas") or [], "why": act.get("why")}
    return live, candidates


def build_board_rows(client, run_date, closed_bill_ids=None, wl=None):
    """Live board rows plus any newly-discovered closures.

    closed_bill_ids are the bills already closed in a prior edition; they are
    excluded so a closing entry renders in exactly one edition (handoff 8).
    """
    if wl is None:
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    live_specs, candidate_specs = board_bill_specs(wl)

    def decorate(row, spec):
        row.areas = ",".join(str(a) for a in (spec.get("areas") or []))
        row.why = spec.get("why")
        return row

    live_bills = [bills.load_bill(client, bid) for bid in live_specs]
    candidates = [bills.load_bill(client, bid) for bid in candidate_specs]
    session = board.current_session_id(live_bills + candidates)

    def lost(b):
        # A lost second or third reading closes the bill even while the Bills
        # API's isDefeated lags (27 October 2026); a failed lookup changes nothing.
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("pull_bill_stages", os.path.join(ROOT, "tools", "pull_bill_stages.py"))
            pbs = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(pbs)
            first = b.all_sittings()[0] if b.all_sittings() else None
            return board.lost_reading(pbs.bill_divisions(client, b.short_title), first)
        except Exception:                                   # noqa: BLE001
            return None

    rows = [decorate(board.build_row(b, session, run_date, prior_snapshot=None, lost=lost(b)),
                     live_specs[b.bill_id]) for b in live_bills]
    closures = board.discover_closures(candidates, session, run_date,
                                       closed_bill_ids=closed_bill_ids or set())
    closures = [decorate(row, candidate_specs.get(row.bill_id, {})) for row in closures]
    # Closed live bills are recorded too (24 November 2026, board.split_board_rows).
    return board.split_board_rows(rows, closures, closed_bill_ids)


def holyrood_rows(client, watchlist):
    """Board rows for watched Holyrood bills (handoff 4.11, acceptance 9.2).

    bills_board.bill_id is a shared integer PK, so Holyrood bills are namespaced
    with a negative id derived from their data.parliament.scot ID to guarantee no
    collision with Westminster billIds.
    """
    rows, closures = [], []
    for bill in scotland.load_watched(client, watchlist.holyrood):
        entry = next((h for h in watchlist.holyrood if h.get("slug") == bill.slug), {})
        board_id = -abs(int(entry.get("scot_id") or abs(hash(bill.slug)) % 10 ** 6))
        row = board.BoardRow(
            bill_id=board_id, title=bill.title, sponsor=None, house="Holyrood",
            stage=bill.stage or "", next_key_date=board.TBA,
            status="closed" if bill.is_terminal else "live",
            transition=board.FALLEN if bill.status == scotland.FELL else (
                board.ROYAL_ASSENT if bill.status == scotland.ASSENT else board.NEW),
            closed_note=bill.closed_note(),
            areas=",".join(str(a) for a in bill.areas),
            why=entry.get("why"),
            url=bill.url,
        )
        rows.append(row)
        if row.status == "closed":
            closures.append(row)
    return rows, closures


def load_settings():
    path = os.path.join(ROOT, "config", "settings.yaml")
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def store_item(conn, item_id, feed, item_type, title, url, result, event_date=None, deadline=None,
               date_tabled=None, extra=None, mp_refs=None):
    """Store a matched item with triage_score NULL (= pending triage).

    Scoring is a separate pass (stub, session, or live) over pending items;
    baking a score in at ingest would let the crude keyword tier make the
    editorial call the section 7 triage pass is supposed to make.
    """
    # Upsert: feed-sourced fields refresh on re-pull; editorial fields
    # (triage_score, priority_tag, owner, why_it_matters) are never touched,
    # so re-running a pull cannot wipe scoring or review decisions.
    conn.execute(
        "INSERT INTO items (id, captured_at, source_feed, item_type, title, url, "
        "event_date, deadline, date_tabled, issue_areas, matched_terms, tier, triage_score, extra, mp_refs) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET captured_at=excluded.captured_at, title=excluded.title, "
        "url=excluded.url, event_date=excluded.event_date, deadline=excluded.deadline, "
        "date_tabled=excluded.date_tabled, issue_areas=excluded.issue_areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, extra=excluded.extra, "
        "mp_refs=excluded.mp_refs",
        (item_id, datetime.date.today().isoformat(), feed, item_type, title, url, event_date, deadline,
         date_tabled,
         json.dumps(result.issue_areas), json.dumps(result.matched_terms + result.watchlist_hits),
         result.tier, json.dumps(extra) if extra else None,
         str(mp_refs) if mp_refs else None),
    )
    conn.commit()


def record_gap(conn, edition, feed, detail):
    conn.execute("INSERT INTO gaps (edition, feed, detail) VALUES (?, ?, ?)",
                 (edition, feed, detail))
    conn.commit()


def _pq_gap_detail(term, attempts):
    """The gaps row for a failed PQ term. One place, so resweep can match it."""
    return ("sweep term '{0}' failed after {1} attempts; results missing this "
            "week".format(term, attempts))


# Terms fetched at once in the PQ sweep. Written questions dominate the pull
# -- 39 terms at 30-50s each, one at a time, is most of it -- and until
# 2026-08-17 nothing in the pipeline fetched in parallel at all, so the
# HttpClient's per-host semaphore had never once been contended.
# Only the FETCH is parallel. Storing stays on the calling thread: the sqlite
# connection is not shared across threads, and member resolution writes to it.
# THREE, but do NOT read a speed claim into it. Full measurements, forced
# pulls on 2026-08-17, every one clean (zero gaps, the same 21 items):
#     sequential      17m54s
#     concurrency 3   12m13s   then 17m45s on a repeat
#     concurrency 6   16m47s
# The spread WITHIN one setting (12m13s to 17m45s) is larger than any gap
# between settings, so this run-to-run noise swamps the effect and none of
# these differences is real on this evidence. An earlier commit here claimed
# "32% off" from the 12m13s figure alone; that was one sample and it did not
# reproduce. Parallel fetching is kept because three clean runs show it costs
# nothing and the mechanism is sound on a slow I/O-bound API -- not because it
# has been shown to help. The cold Sunday run is the first honest test.
# HttpClient's per-host semaphore is wired to this number below; leaving it at
# its own default of 4 silently capped a 6-worker pool at 4.
PQ_SWEEP_CONCURRENCY = 3


def _fetch_terms(client, terms, workers=PQ_SWEEP_CONCURRENCY):
    """{term: questions | FetchError}, fetched `workers` at a time.

    Exceptions are returned rather than raised so the caller decides, in
    deterministic term order, what is a gap -- otherwise which term failed
    would depend on which thread finished first.
    """
    out = {}
    if workers <= 1 or len(terms) <= 1:
        for term in terms:
            try:
                out[term] = pqs.fetch_questions(client, term)
            except FetchError as exc:
                out[term] = exc
        return out
    with futures.ThreadPoolExecutor(max_workers=workers) as pool:
        submitted = {pool.submit(pqs.fetch_questions, client, term): term
                     for term in terms}
        for future in futures.as_completed(submitted):
            term = submitted[future]
            try:
                out[term] = future.result()
            except FetchError as exc:
                out[term] = exc
    return out


def sweep_pqs(client, conn, tax, wl, week_start, edition, terms):
    """Weekly written-questions sweep (handoff 4.2, 3).

    The API is slow and flaky; a term that fails after retries is logged to
    gaps and disclosed in the footer, never silently dropped. Results are
    filtered client-side on dateAnswered (never answeredWhenFrom) and then
    through the taxonomy: Parliament's search relevance is loose.

    Returns the terms that failed, for resweep_pq_gaps to try again later.
    """
    since = week_start - datetime.timedelta(days=7)
    failed = []
    fetched = _fetch_terms(client, terms)
    for term in terms:                     # deterministic, whatever finished first
        outcome = fetched.get(term)
        if isinstance(outcome, FetchError):
            record_gap(conn, edition, "pq", _pq_gap_detail(term, outcome.attempts))
            failed.append(term)
            continue
        _store_pq_questions(client, conn, tax, wl, since, edition, outcome or [])
    return failed


def resweep_pq_gaps(client, conn, tax, wl, week_start, edition, terms):
    """One more attempt at the terms that gapped, at the END of the pull.

    Written Questions failures cluster on a term for a window of minutes
    rather than for good: "border-security" failed four times in ten minutes
    and answered three times in the next ten (2026-08-17). Retrying inside
    the sweep cannot exploit that -- the attempts are seconds apart -- so this
    runs after every other feed, which puts twenty-odd minutes between the
    two tries without adding a single second of waiting.

    Costs nothing on a clean week: no gaps, no calls. On a bad one it costs
    one call per gapped term. A rescued term has its gaps row deleted, so the
    edition footer stops disclosing a gap that no longer exists.
    """
    if not terms:
        return 0
    since = week_start - datetime.timedelta(days=7)
    rescued = 0
    for term in terms:
        try:
            questions = pqs.fetch_questions(client, term)
        except FetchError:
            continue          # the gaps row stands; the footer discloses it
        _store_pq_questions(client, conn, tax, wl, since, edition, questions)
        conn.execute("DELETE FROM gaps WHERE edition = ? AND feed = 'pq' "
                     "AND detail LIKE ?", (edition, "sweep term '%s' failed%%" % term))
        conn.commit()
        rescued += 1
    return rescued


def _store_pq_questions(client, conn, tax, wl, since, edition, questions):
    """Filter a term's questions through the taxonomy and store what survives."""
    for q in pqs.since(questions, since):
        # EVERY result in the window is fetched in full BEFORE the filter
        # runs (Christopher, 2026-09-06: "Make the change"). The search
        # payload carries ~255 characters of the question and no answer,
        # so filtering on it first meant a question whose only matching
        # phrase sat past the cut -- or in the minister's answer -- was
        # never seen at all. About 240 calls a week at 0.2s each, under a
        # minute, free; and every reader of a stored row (5CA quotes, the
        # roll, the stance judge, a retag) now reads the text the filter
        # actually matched. A failed detail fetch falls back to the stub,
        # so a flaky API narrows recall for a week rather than losing rows.
        q = pqs.complete(client, q, log=print)
        r = filt.filter_item(tax, wl, q.heading or "", q.question_text or "", q.answer_text or "")
        if not r.matched():
            continue
        title = "PQ {0} ({1}): {2}, answered {3}".format(
            q.uin, q.house, q.heading, q.date_answered)
        # The asker and the department are what make a question readable:
        # resolve the member now so the edition can name them (the store
        # kept neither, which is why lines used to be anonymous).
        asker = None
        if q.asking_member_id:
            try:
                asker = members.resolve(conn, client, q.asking_member_id)
            except Exception:
                asker = None
        extra = {
            "heading": q.heading,
            "uin": q.uin,
            "house": q.house,
            "department": q.answering_body,
            "member": asker.name if asker else None,
            "party": asker.party if asker else None,
            "seat": asker.seat if asker else None,
            "question_text": (q.question_text or "")[:600],
            # Stored from 2026-09-25. Until then the answer lived ONLY in
            # data/raw, so the triage judge never saw it and neither did the
            # edition. Capped like the question: triage.evidence_text trims
            # the lot to 1800 characters anyway, and the untrimmed text is
            # in the detail archive.
            "answer_text": (q.answer_text or "")[:900],
        }
        store_item(conn, "pq:{0}".format(q.id), "pq", "question", title, q.url, r,
                   event_date=q.date_answered.isoformat() if q.date_answered else None,
                   date_tabled=q.date_tabled.isoformat() if q.date_tabled else None,
                   extra=extra, mp_refs=q.asking_member_id)
        # The permalink's two halves, stored AS WE GO (18 Sept 2026). The
        # comment in make_vote_tracker said ingest already did this; it did
        # not, so every question ledged after the July backfill rendered
        # linkless and the deploy's test gate went red on 53 of them.
        if q.uin and q.date_tabled:
            conn.execute("INSERT OR REPLACE INTO pq_link (pq_id, uin, tabled) VALUES (?,?,?)",
                         (str(q.id), q.uin, q.date_tabled.isoformat()))
        if q.asking_member_id and (r.tier == 1 or r.watchlist_hits):
            try:
                members.resolve(conn, client, q.asking_member_id)
            except Exception:
                pass  # resolution is best-effort; ledger row still lands
            intel.record_event(conn, q.asking_member_id,
                               q.date_answered.isoformat() if q.date_answered else edition,
                               "pq", "pq:{0}".format(q.id),
                               intel.annotated_line(q.heading, r.matched_terms + r.watchlist_hits),
                               areas=r.issue_areas)


def sweep_petitions(client, conn, tax, wl, today, edition, log=print):
    """E-petitions on our ground -> the petitions table + a signature
    snapshot per Sunday. COLLATED ONLY (Christopher, 2026-09-07: "I'd like
    petitions not to be included in the weekly report"): nothing here
    reaches items, so the judge never scores a petition and the edition
    never shows one. The record is kept for the early warning to be read
    from -- a page or an alert -- when that is wanted.

    Every open petition is fetched (no server-side text search) and the
    filter runs over action + background + details. Precision gate: tier 1
    or a watchlist name, or tier 2 once the petition has 10,000 signatures
    (tier-2 vocabulary alone admitted 168 of 269 on the first sweep; the
    misogyny hate-crime petition, 114,927 and debated the same day, matched
    nothing but tier-2 "hate crime").
    """
    try:
        rows = petitions.fetch_all(client)
    except FetchError as exc:
        record_gap(conn, edition, "petition", "listing failed after {0} attempts".format(exc.attempts))
        return 0
    today_iso = today.isoformat()
    excluded = petitions.exclusions(load_settings())
    matched = 0
    for p in rows:
        if p.id in excluded:
            continue                     # named in settings.petition_exclusions, with a reason
        r = filt.filter_item(tax, wl, p.action, p.text)
        if not r.matched():
            continue
        if not (r.tier == 1 or r.watchlist_hits) and p.signatures < petitions.RESPONSE_THRESHOLD:
            continue
        matched += 1
        conn.execute("INSERT OR REPLACE INTO petition_snapshots (petition_id, captured_at, signatures) "
                     "VALUES (?, ?, ?)", (p.id, today_iso, p.signatures))
        conn.execute(
            "INSERT INTO petitions (id, action, url, state, signatures, areas, matched, tier, "
            "opened_at, closing_date, response_reached, government_response_at, debate_reached, "
            "debate_scheduled_on, scheduled_debate_date, debate_outcome_at, milestone, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET action=excluded.action, state=excluded.state, "
            "signatures=excluded.signatures, areas=excluded.areas, matched=excluded.matched, "
            "tier=excluded.tier, closing_date=excluded.closing_date, "
            "response_reached=excluded.response_reached, government_response_at=excluded.government_response_at, "
            "debate_reached=excluded.debate_reached, debate_scheduled_on=excluded.debate_scheduled_on, "
            "scheduled_debate_date=excluded.scheduled_debate_date, debate_outcome_at=excluded.debate_outcome_at, "
            "milestone=excluded.milestone, last_seen=excluded.last_seen",
            (p.id, p.action, p.url, p.state, p.signatures, json.dumps(r.issue_areas),
             json.dumps(r.matched_terms + r.watchlist_hits), r.tier, p.opened_at, p.closing_date,
             p.response_reached, p.government_response_at, p.debate_reached, p.debate_scheduled_on,
             p.scheduled_debate_date, p.debate_outcome_at, petitions.milestone(p, today), today_iso, today_iso))
    conn.commit()
    log("petitions: {0} fetched, {1} on our ground (collated, not judged)".format(len(rows), matched))
    return matched


def sweep_amendments(client, conn, tax, wl, week_start, edition, log=print):
    """Every amendment to every watched Bill -> bill_amendments; those on our
    ground -> items (feed 'amendment'). Christopher, 2026-09-07: "the
    largest blind spot left". Relevance is the amendment's OWN text (tier 1
    or a watchlist name), or the Bill carries `all_amendments: true` in the
    watchlist (a single-issue Bill: every amendment is the fight). An
    amendment is news when NEW this week or when it was DECIDED this week;
    event_date is whichever happened, so the 7-day window shows each once."""
    today = datetime.date.today().isoformat()
    bills_raw = wl.bills_raw or {}
    total = matched = detail_calls = 0
    for bill_id, spec in sorted(bills_raw.items()):
        try:
            stages = amendments.fetch_stages(client, bill_id)
        except FetchError as exc:
            record_gap(conn, edition, "amendment", "bill {0}: stages unavailable ({1})".format(bill_id, exc.cause))
            continue
        title = (spec or {}).get("title") or "Bill {0}".format(bill_id)
        everything = bool((spec or {}).get("all_amendments"))
        # The FIRST read of a newly watched Bill (the Health Bill, added at
        # its Lords stages on 2026-10-15) is a baseline: every amendment is
        # recorded, but one already decided is history, not this week's
        # news, and would otherwise fill the section with months-old
        # Commons votes. Undecided ones are live and are shown.
        baseline = conn.execute("SELECT COUNT(*) FROM bill_amendments WHERE bill_id = ?",
                                (bill_id,)).fetchone()[0] == 0
        for stage in stages:
            try:
                rows = amendments.fetch_amendments(client, bill_id, stage)
            except FetchError as exc:
                record_gap(conn, edition, "amendment", "bill {0} stage {1}: amendments unavailable ({2})".format(
                    bill_id, stage.get("id"), exc.cause))
                continue
            for a in rows:
                total += 1
                prev = conn.execute("SELECT decision, first_seen, decided_seen, on_ground FROM bill_amendments "
                                    "WHERE amendment_id = ?", (a.amendment_id,)).fetchone()
                is_new = prev is None
                decided_now = bool(a.decision and a.decision != "NoDecision")
                decided_seen = prev["decided_seen"] if prev else None
                if decided_now and not decided_seen:
                    decided_seen = today
                r = filt.filter_item(tax, wl, a.text)
                on_ground = everything or (r.matched() and (r.tier == 1 or bool(r.watchlist_hits)))
                if on_ground and is_new and detail_calls < 300:
                    try:
                        amendments.fetch_detail(client, a)
                        detail_calls += 1
                        if not everything:
                            r = filt.filter_item(tax, wl, a.text)
                    except FetchError:
                        pass
                conn.execute(
                    "INSERT INTO bill_amendments (amendment_id, bill_id, stage_id, stage, house, marshalled, kind, "
                    "summary, explanatory, lines, lead, sponsors, decision, areas, matched, tier, on_ground, "
                    "first_seen, last_seen, decided_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                    "ON CONFLICT(amendment_id) DO UPDATE SET decision=excluded.decision, last_seen=excluded.last_seen, "
                    "decided_seen=COALESCE(bill_amendments.decided_seen, excluded.decided_seen), "
                    "summary=excluded.summary, explanatory=CASE WHEN excluded.explanatory != '' THEN excluded.explanatory "
                    "ELSE bill_amendments.explanatory END, lines=CASE WHEN excluded.lines != '' THEN excluded.lines "
                    "ELSE bill_amendments.lines END, on_ground=excluded.on_ground",
                    (a.amendment_id, bill_id, a.stage_id, a.stage, a.house, a.marshalled, a.kind, a.summary,
                     a.explanatory, a.lines, a.lead, json.dumps(a.sponsors), a.decision,
                     json.dumps(r.issue_areas if r.matched() else (spec or {}).get("areas") or []),
                     json.dumps(r.matched_terms + r.watchlist_hits), r.tier, int(bool(on_ground)),
                     prev["first_seen"] if prev else today, today, decided_seen))
                if not on_ground:
                    continue
                if baseline and decided_now:
                    continue
                matched += 1
                newly_decided = decided_now and (prev is None or (prev["decision"] in (None, "NoDecision")))
                event_date = today if (is_new or newly_decided) else (prev["first_seen"] if prev else today)
                if not r.matched():
                    r = filt.filter_item(tax, wl, title)        # the Bill's own areas carry the row
                store_item(conn, "amendment:{0}".format(a.amendment_id), "amendment", "amendment",
                           "{0}: {1} ({2})".format(title, a.label, amendments.decision_word(a.decision)),
                           a.url, r, event_date=event_date,
                           extra={"bill_id": bill_id, "bill": title, "stage": a.stage, "house": a.house,
                                  "label": a.label, "kind": a.kind, "lead": a.lead, "sponsors": a.sponsors,
                                  "decision": a.decision, "decision_word": amendments.decision_word(a.decision),
                                  "summary": a.summary[:400], "explanatory": a.explanatory[:600],
                                  "new": is_new, "newly_decided": bool(newly_decided)})
    conn.commit()
    log("amendments: {0} across {1} watched Bill(s), {2} on our ground, {3} detail fetch(es)".format(
        total, len(bills_raw), matched, detail_calls))
    return matched


def sweep_reports(client, conn, tax, wl, report_start, report_end, edition, log=print):
    """Select committee reports, special reports and Government responses
    published in the week just ended -> items (feed 'report')."""
    try:
        pubs = committee_pubs.fetch_publications(client, report_start.isoformat(), report_end.isoformat())
    except FetchError as exc:
        record_gap(conn, edition, "report", "publications unavailable ({0})".format(exc.cause))
        return 0
    n = 0
    for pb in pubs:
        if not pb.published or not (report_start <= pb.published <= report_end):
            continue
        r = filt.filter_item(tax, wl, pb.description, pb.text)
        if not r.matched():
            continue
        n += 1
        store_item(conn, "report:{0}".format(pb.id), "report", "publication",
                   "{0}: {1} ({2})".format(pb.committee, pb.description, pb.type_name), pb.url, r,
                   event_date=pb.published.isoformat(),
                   extra={"committee": pb.committee, "house": pb.house, "type": pb.type_name,
                          "is_response": pb.is_response, "responding_department": pb.responding_department,
                          "hc_number": pb.hc_number, "business": pb.business})
    log("committee publications: {0} in the week, {1} on our ground".format(len(pubs), n))
    return n


def sweep_judgments(client, conn, tax, wl, report_start, report_end, edition, log=print):
    """UK judgments handed down in the week just ended -> items (feed
    'judgment'). Titles are party names, so the text is fetched and
    passage-matched with the ledger's precision gate."""
    n = seen = fetched = 0
    for court in caselaw.COURTS:
        try:
            judgments = caselaw.fetch_recent(client, court)
        except FetchError as exc:
            record_gap(conn, edition, "judgment", "{0} feed unavailable ({1})".format(court, exc.cause))
            continue
        for j in judgments:
            if not j.published or not (report_start <= j.published <= report_end):
                continue
            seen += 1
            head = filt.filter_item(tax, wl, j.title, j.summary)
            text = ""
            try:
                text = caselaw.fetch_text(client, j)
                fetched += 1
            except FetchError:
                pass
            matches = filt.match_passages(tax, wl, text, title=j.title) if text else []
            # A judgment runs to a hundred pages; one tier-1 phrase somewhere
            # in it is not a judgment on our ground ("religious education"
            # once, in a clinical-negligence case, 2026-09-07). Two qualifying
            # passages, or a match in the case name itself.
            if len(matches) < 2 and not (head.matched() and (head.tier == 1 or head.watchlist_hits)):
                continue
            if matches:
                areas, terms, excerpt = filt.aggregate_passages(matches)
                r = filt.filter_item(tax, wl, " ".join(m.passage for m in matches[:6]))
            else:
                terms, excerpt, r = head.matched_terms, None, head
            if not r.matched():
                continue
            n += 1
            store_item(conn, "judgment:{0}".format(j.key or j.url), "judgment", "judgment",
                       "{0}: {1}{2}".format(j.court_name, j.title, " " + j.ncn if j.ncn else ""), j.url, r,
                       event_date=j.published.isoformat(),
                       extra={"court": j.court_name, "ncn": j.ncn, "excerpt": (excerpt or "")[:400], "terms": terms[:8]})
    log("judgments: {0} handed down in the week across {1} courts, {2} texts read, {3} on our ground".format(
        seen, len(caselaw.COURTS), fetched, n))
    return n


def sweep_oral(client, conn, tax, wl, report_start, report_end, edition, log=print):
    """Oral statements and Urgent Questions in the week just ended, both
    Houses -> items (feed 'oral', rendered with the written statements)."""
    n = seen = 0
    day = report_start
    while day <= report_end:
        if day.weekday() < 5:
            for house in ("Commons", "Lords"):
                try:
                    items = oral.fetch_day(client, house, day)
                except FetchError as exc:
                    record_gap(conn, edition, "oral", "{0} {1}: Hansard sections unavailable ({2})".format(house, day, exc.cause))
                    continue
                for it in items:
                    seen += 1
                    r = filt.filter_item(tax, wl, it.title, it.text)
                    if not r.matched():
                        continue
                    n += 1
                    store_item(conn, "oral:{0}".format(it.ext_id), "oral", "statement",
                               "{0} ({1}): {2}".format(it.kind, it.house, it.title), it.url, r,
                               event_date=it.date.isoformat(),
                               extra={"kind": it.kind, "house": it.house, "opener": it.opener_name,
                                      "minister": it.minister_name, "minister_line": it.minister_text[:500]})
        day += datetime.timedelta(days=1)
    log("oral statements and UQs: {0} in the week, {1} on our ground".format(seen, n))
    return n


def sweep_hansard_sections(client, conn, report_start, report_end, log=print):
    """Every Hansard section of every sitting day in the week just ended,
    both Houses -> hansard_sections. Cheap (one call per House per section
    per day) and the basis for linking a diary row to its Hansard page."""
    today = datetime.date.today().isoformat()
    n = 0
    day = report_start
    while day <= report_end:
        if day.weekday() < 5:
            for house in ("Commons", "Lords"):
                for section, title, tag, ext in oral.day_sections(client, house, day):
                    conn.execute("INSERT OR REPLACE INTO hansard_sections (ext_id, date, house, section, title, tag, "
                                 "captured_at) VALUES (?,?,?,?,?,?,?)",
                                 (ext, day.isoformat(), house, section, " ".join(title.split()), tag, today))
                    n += 1
        day += datetime.timedelta(days=1)
    conn.commit()
    log("hansard sections: {0} recorded for {1} to {2}".format(n, report_start, report_end))
    return n


_WORD = re.compile(r"[a-z0-9]+")
_STOP = {"the", "and", "of", "to", "a", "in", "on", "for", "bill", "debate", "relating", "second", "reading",
         "motion", "commons", "lords", "hall", "westminster", "petition", "e", "stage", "committee", "report"}


def _tokens(text):
    return {w for w in _WORD.findall((text or "").lower()) if len(w) > 2 and w not in _STOP}


def match_hansard_section(description, sections):
    """The Hansard section a What's On event became: same petition number,
    or the best title overlap when it is strong enough. None when unsure --
    a wrong Hansard link under a diary row is worse than no link."""
    desc = description or ""
    pet = re.search(r"e-petition (\d{5,7})", desc)
    if pet:
        for s in sections:
            if pet.group(1) in (s["title"] or ""):
                return s
    want = _tokens(desc)
    if not want:
        return None
    best, score = None, 0.0
    for s in sections:
        have = _tokens(s["title"])
        if not have:
            continue
        overlap = len(want & have) / float(len(want | have))
        if overlap > score:
            best, score = s, overlap
    return best if score >= 0.5 else None


def link_whatson_to_hansard(conn, today, log=print):
    """Give every past What's On item its Hansard page, where one matches."""
    rows = conn.execute("SELECT id, title, event_date, extra FROM items WHERE source_feed = 'whatson' "
                        "AND event_date IS NOT NULL AND event_date <= ?", (today.isoformat(),)).fetchall()
    linked = 0
    cache = {}
    for r in rows:
        extra = json.loads(r["extra"]) if r["extra"] else {}
        if extra.get("hansard_url"):
            continue
        key = (r["event_date"], (extra.get("house") or "Commons"))
        if key not in cache:
            cache[key] = conn.execute("SELECT ext_id, date, house, title FROM hansard_sections WHERE date = ? AND house = ?",
                                      key).fetchall()
        hit = match_hansard_section(extra.get("description") or r["title"], cache[key])
        if not hit:
            continue
        extra["hansard_url"] = "https://hansard.parliament.uk/{0}/{1}/debates/{2}/".format(hit["house"], hit["date"], hit["ext_id"])
        extra["hansard_title"] = hit["title"]
        conn.execute("UPDATE items SET extra = ? WHERE id = ?", (json.dumps(extra), r["id"]))
        linked += 1
    conn.commit()
    log("hansard links: {0} diary row(s) now link to their Hansard page".format(linked))
    return linked


def sweep_regulators(client, conn, tax, wl, edition, log=print):
    """Regulators' open consultations -> the consultations path (feed
    'consultation'), so they land in the deadlines table like gov.uk's.
    Sources that refuse robots are recorded as gaps every week."""
    found, gaps = regulators.fetch_all(client, log=log)
    for name, why in gaps:
        record_gap(conn, edition, "regulator", "{0}: {1}".format(name, why))
    n = 0
    for c in found:
        r = filt.filter_item(tax, wl, c.title, c.text)
        if not r.matched():
            continue
        n += 1
        store_item(conn, "consultation:{0}:{1}".format(c.regulator.lower().replace(" ", "-"), c.url), "consultation",
                   "consultation", "Consultation: {0} ({1})".format(c.title, c.regulator), c.url, r,
                   deadline=c.closes.isoformat() if c.closes else None,
                   extra={"regulator": c.regulator, "kind": c.kind})
    log("regulator consultations: {0} listed, {1} on our ground, {2} source(s) unreadable".format(len(found), n, len(gaps)))
    return n


def sweep_edms(client, conn, tax, wl, week_start, edition, terms):
    """Weekly EDM sweep (handoff 4.4): store new tagged motions and record
    signature counts per edition for week-on-week deltas."""
    since = week_start - datetime.timedelta(days=7)
    seen = set()
    for term in terms:
        try:
            motions = edms.fetch_edms(client, term)
        except FetchError as exc:
            record_gap(conn, edition, "edm",
                       "sweep term '{0}' failed after {1} attempts".format(term, exc.attempts))
            continue
        for e in motions:
            if e.id in seen:
                continue
            seen.add(e.id)
            r = filt.filter_item(tax, wl, e.title or "", e.motion_text or "")
            if not r.matched():
                continue
            edms.record_signatures(conn, e, edition)  # delta tracking, any age
            if e.date_tabled and (r.tier == 1 or r.watchlist_hits):
                if e.member_id:
                    try:
                        members.resolve(conn, client, e.member_id)
                    except Exception:
                        pass  # resolution is best-effort
                    intel.record_event(conn, e.member_id, e.date_tabled.isoformat(),
                                       "edm", "edm:{0}".format(e.id),
                                       intel.annotated_line("Sponsored EDM: {0}".format(e.title),
                                                            r.matched_terms + r.watchlist_hits),
                                       areas=r.issue_areas)
                # Every live co-signature is a cheap, unambiguous endorsement --
                # exactly the stance signal 5CA placement needs. Ledgered for
                # profiles; never listed in the weekly section (same rule as votes).
                try:
                    sponsors = edms.fetch_sponsors(client, e.id)
                except Exception:
                    sponsors = []  # best-effort enrichment; sponsor event already landed
                for s in sponsors:
                    if s.withdrawn or not s.member_id or (s.order or 0) <= 1:
                        continue
                    if s.name and not members.cache_get(conn, s.member_id):
                        members.cache_put(conn, members.Member(
                            id=s.member_id, name=s.name, party=s.party,
                            seat=s.seat, house="Commons"))
                    intel.record_event(conn, s.member_id, e.date_tabled.isoformat(),
                                       "edm-signed", "edm:{0}".format(e.id),
                                       intel.annotated_line("Signed EDM: {0}".format(e.title),
                                                            r.matched_terms + r.watchlist_hits),
                                       areas=r.issue_areas)
            if e.date_tabled and e.date_tabled >= since:
                title = "EDM {0}: {1} ({2}, {3} signatures)".format(
                    e.uin, e.title, e.sponsor_name, e.signature_count)
                store_item(conn, "edm:{0}".format(e.id), "edm", "edm", title, e.url, r,
                           event_date=e.date_tabled.isoformat())


def _tag(result):
    return "WATCH" if (result.tier == 1 or result.watchlist_hits) else "NOTE"


def ingest_whatson(client, conn, tax, wl, week_start, week_end):
    """What's On for the edition week and the eight weeks after it -> items.

    Run by the Sunday pull AND again by the Monday render (2026-10-15), so
    the countdown reads the diary as it stands on publication morning, not
    as it stood at 02:00 on Sunday: the Health Bill's Lords committee day
    and the Church Appointments Bill were both announced after a Saturday
    read. Returns the What's On event ids the read saw (matched or not), so
    the render can drop a stored event the diary no longer carries.
    """
    seen = set()
    # Watched Bills are admitted by What's On's BillId as well as by words
    # (handoff: key on bill IDs, never titles). A Bill whose title is not a
    # matching entity (watchlist match_title: false, the Health Bill) has
    # its sittings come in this way only.
    watched = {}
    for bid, spec in (getattr(wl, "bills_raw", None) or {}).items():
        try:
            watched[int(bid)] = spec or {}
        except (TypeError, ValueError):
            continue
    # Two horizons: the edition week (Week ahead) and the EIGHT weeks
    # after it (Further afield). Three weeks (Christopher, 2026-08-24)
    # became eight on 2026-09-01: Caroline asked for a one-to-two-month
    # forward look so a campaign can be built in time, and the EU
    # monitor already sees 60 days -- both monitors now look as far as
    # their sources publish. What's On simply returns nothing for weeks
    # Parliament has not yet scheduled, so the far end costs only a few
    # extra chunked calls.
    for horizon, (h_start, h_end) in (
            ("week", (week_start, week_end)),
            ("further", (week_end + datetime.timedelta(days=1),
                         week_end + datetime.timedelta(days=56)))):
        for e in whatson.fetch_events(client, h_start, h_end):
            if e.id:
                seen.add(e.id)
            text = whatson.event_text(e)
            r = filt.filter_item(tax, wl, text)
            if not r.matched():
                try:
                    spec = watched.get(int(e.bill_id)) if e.bill_id else None
                except (TypeError, ValueError):
                    spec = None
                if spec is None:
                    continue
                r = filt.FilterResult(matched_terms=[], issue_areas=sorted(spec.get("areas") or []),
                                      tier=None, watchlist_hits=[spec.get("title") or str(e.bill_id)],
                                      min_score=2)
            label = whatson.event_label(e)
            event_date = e.start_date.isoformat() if e.start_date else None
            # Parliament's event Id is the key. It used to be a Python
            # string hash, which is seeded per process -- so two Sunday
            # pulls stored the same debate twice, and the judge scored it
            # twice (found 2026-09-07 in the Week ahead: every event
            # printed two why-lines).
            key = e.id if e.id else abs(hash(label)) % 10 ** 8
            store_item(conn,
                       "whatson:{0}:{1}".format(event_date, key),
                       "whatson", "event", label, whatson.event_url(e), r,
                       event_date=event_date,
                       extra={"horizon": horizon, "event_id": e.id,
                              "start_time": e.start_time or None,
                              "end_time": e.end_time or None,
                              "house": whatson._text(e.house) or None,
                              "type": whatson._text(e.type) or None,
                              "category": whatson._text(e.category) or None,
                              "description": whatson._collapse(whatson._text(e.description)) or None,
                              "bill_id": e.bill_id, "bill_name": e.bill_name or None,
                              "members": e.members or []})
    return seen


def refresh_sitting_days(conn, edition, log=print, base=None):
    """Who sits when (src/sitting_days.py, round 3, 16 October 2026): the
    Westminster, Holyrood, Senedd and NI Assembly published calendars into
    sitting_calendar, each source's failure a gap that keeps its last good
    rows. Its own robots-guarded client (the Senedd's web service wants our
    UA, not the browser UA the shared client keeps for that host)."""
    from src import sitting_days
    # A test double passed as `base` is used as it is (no network in tests).
    client = sitting_days.make_client(os.path.join(ROOT, "data", "raw"), log=log) \
        if base is None or isinstance(base, HttpClient) else base
    return sitting_days.collect(client, conn, datetime.date.today(), log=log,
                                gap=lambda detail: record_gap(conn, edition, sitting_days.FEED, detail))


def refresh_whatson(client, conn, tax, wl, week_start, week_end, log=print):
    """The Monday re-read (2026-10-15): What's On again for the whole window.

    NO MODEL HERE, ever (round 2, 16 October 2026; the standing rule is no
    paid AI API). The re-read only stores what it finds, unscored. The free
    session judge scores the new items on the Mac Mini's plan allowance
    (run_monday.py -> tools/session_judge.sh tools/uk_whatson_judge.py);
    whatever it has not reached renders on rules alone (sections_from_store:
    a pending What's On item matched at tier 1 or by the watchlist shows,
    never as a big date, and its score is not written). A failed read is a
    gap and the edition renders from Sunday's read. Returns the event ids
    seen, or None when the read failed."""
    edition = week_start.isoformat()
    try:
        seen = ingest_whatson(client, conn, tax, wl, week_start, week_end)
    except Exception as exc:                                # noqa: BLE001
        record_gap(conn, edition, "whatson",
                   "Monday re-read failed ({0}); the diary is as read on Sunday".format(str(exc)[:160]))
        log("whatson: Monday re-read failed ({0}); Sunday's read stands".format(exc))
        return None
    pending = conn.execute("SELECT COUNT(*) FROM items WHERE id LIKE 'whatson:%' AND triage_score IS NULL "
                           "AND event_date >= ?", (edition,)).fetchone()[0]
    log("whatson: Monday re-read, {0} event(s) in the window, {1} unscored item(s) for the "
        "session judge".format(len(seen), pending))
    return seen


def ingest_all(client, conn, tax, wl, week_start, week_end):
    """Fetch every Phase 1 feed, filter, and store surviving items."""
    edition = week_start.isoformat()
    settings = load_settings()

    # Sweeps are already per-term resilient (a failed term -> gaps row).
    pq_failed = sweep_pqs(client, conn, tax, wl, week_start, edition,
                          settings.get("pq_sweep_terms") or [])
    sweep_edms(client, conn, tax, wl, week_start, edition, settings.get("edm_sweep_terms") or [])
    try:
        sweep_petitions(client, conn, tax, wl, datetime.date.today(), edition)
    except Exception as exc:                                # noqa: BLE001
        record_gap(conn, edition, "petition", "sweep failed: {0}".format(exc)[:200])
    # The six sources added 2026-09-07. Each is its own try: one failing
    # source degrades to a disclosed gap, never a lost week for the rest.
    _rs, _re = week_start - datetime.timedelta(days=7), week_start - datetime.timedelta(days=1)
    for label, call in (
            ("amendment", lambda: sweep_amendments(client, conn, tax, wl, week_start, edition)),
            ("report", lambda: sweep_reports(client, conn, tax, wl, _rs, _re, edition)),
            ("judgment", lambda: sweep_judgments(client, conn, tax, wl, _rs, _re, edition)),
            ("oral", lambda: sweep_oral(client, conn, tax, wl, _rs, _re, edition)),
            ("regulator", lambda: sweep_regulators(client, conn, tax, wl, edition)),
            ("hansard-sections", lambda: sweep_hansard_sections(client, conn, _rs, _re)),
            ("hansard-links", lambda: link_whatson_to_hansard(conn, datetime.date.today())),
            ("sitting-days", lambda: refresh_sitting_days(conn, edition, base=client))):
        try:
            call()
        except Exception as exc:                            # noqa: BLE001
            record_gap(conn, edition, label, "sweep failed: {0}".format(exc)[:200])

    def _consultations():
        for c in consultations.fetch_open_consultations(client):
            r = filt.filter_item(tax, wl, c.title)
            if r.matched():
                store_item(conn, "consultation:" + c.link, "consultation", "consultation",
                           "Consultation: " + c.title, c.url, r,
                           deadline=c.end_date.isoformat() if c.end_date else None)

    def _sis():
        div51 = next((d for d in divisions.fetch_commons_divisions(client, "2026-07-08") if d.number == 51), None)
        for si in sis.fetch_sis(client, "Children's Wellbeing"):
            r = filt.filter_item(tax, wl, si.name)
            if not r.matched():
                continue
            detail = sis.fetch_si_detail(client, si.id)  # text link + enabling Act
            approved = None
            division = None
            if div51 and divisions.matches_watchlist(div51.title, [e[0] for e in wl.act_shorts]):
                approved = div51.date.isoformat() if div51.date else None
                division = {"result": "{0} to {1}".format(div51.aye_count, div51.no_count),
                            "date": approved, "url": div51.url}
            extra = {
                "procedure": si.procedure,
                "act": ", ".join(detail.enabling_acts or []),
                "laid": si.laid_date.isoformat() if si.laid_date else None,
                "made": si.paper_made_date.isoformat() if si.paper_made_date else None,
                "division": division,
                "text_link": detail.text_link,
                "status": sis.status_line(si.procedure,
                                          si.laid_date.isoformat() if si.laid_date else None,
                                          approved,
                                          si.paper_made_date.isoformat() if si.paper_made_date else None),
            }
            try:                    # the procedure record; the detail's dates can lag by months
                extra, _ = sis.apply_steps(extra, si.procedure, sis.fetch_business_items(client, si.id),
                                           datetime.date.today().isoformat())
            except Exception as exc:                        # noqa: BLE001
                record_gap(conn, edition, "si-steps", "{0}: {1}".format(si.id, exc)[:200])
            store_item(conn, "si:" + str(si.id), "si", "si", si.name, detail.tracker_url, r,
                       event_date=si.laid_date.isoformat() if si.laid_date else None,
                       deadline=(extra.get("deadline") or {}).get("date"),
                       extra=extra)

    def _whatson():
        ingest_whatson(client, conn, tax, wl, week_start, week_end)

    def _divisions():
        # A Monday 06:30 edition REPORTS the week just ended and PREVIEWS the
        # week starting. Divisions were fetched for the edition week itself,
        # which on publication morning has not happened -- so the Votes
        # section could never populate in a sitting week. Found by the
        # 2026-08-24 rehearsal, one week before the first sitting edition.
        report_start = week_start - datetime.timedelta(days=7)
        report_end = week_start - datetime.timedelta(days=1)
        found = []
        day = report_start
        while day <= report_end:
            found.extend(("Commons", "c", divisions.fetch_commons_breakdown, dv)
                         for dv in divisions.fetch_commons_divisions(client, day.isoformat()))
            day += datetime.timedelta(days=1)
        found.extend(("Lords", "l", divisions.fetch_lords_breakdown, dv) for dv in
                     divisions.fetch_lords_divisions(client, report_start.isoformat(),
                                                     report_end.isoformat()))
        # A title that only NUMBERS a clause ("Health Bill: Report Stage: New
        # Clause 142") carries no term: the puberty blockers and single-sex
        # NHS facilities votes of 8 Sept 2026 passed this sweep unseen. Such
        # titles have the clause itself read from the Bills API and matched
        # instead (src/clausetext.py), and the item says so. A clause that
        # cannot be read is a gap, never a silent no-match; one gap line per
        # Bill and reason, or a ping-pong day would print a dozen.
        reader = clausetext.ClauseReader(client, conn)
        clause_gaps = {}
        for house, prefix, breakdown, dv in found:
            r = filt.filter_item(tax, wl, dv.title or "")
            extra = None
            # A Lords title is the bare Bill: an omnibus one (broad on the
            # watchlist) says nothing of the amendment, so it is read through
            # the motion notes like an unmatched title (filter.broad_only).
            if not r.matched() or (house == "Lords" and filt.broad_only(r, wl)):
                lk = reader.lookup(dv.title, dv.date, house, getattr(dv, "notes", None), dv.id)
                if lk.gap:
                    clause_gaps.setdefault((lk.bill, lk.reason), []).append(str(dv.id))
                r, labels = clausetext.match(lk, tax, wl)
                if not labels:
                    continue
                gate = clausetext.gated(lk, labels, tax, wl, r)
                extra = {"match_source": clausetext.SOURCE, "clauses": labels,
                         "why": clausetext.describe(lk, labels),
                         "ledger": gate is not None,
                         "ledger_areas": gate.issue_areas if gate else []}
            title = " ".join((dv.title or "").split())  # source carries double spaces
            if extra:
                title += " (matched on clause text)"     # a reviewer must see why a bare title is here
            store_item(conn, "division:{0}".format(dv.id), "division", "division",
                       "Division #{0} ({1}-{2}): {3}".format(dv.number, dv.aye_count, dv.no_count, title),
                       dv.url, r, event_date=dv.date.isoformat() if dv.date else None, extra=extra)
            # Member-level breakdown -> ledger (profiles, timelines, 5CA).
            # Precision-gated like every other ledger path; never listed in
            # the weekly section, only counted (Christopher's flooding rule).
            if not (r.tier == 1 or r.watchlist_hits) or not dv.date:
                continue
            if extra and not extra["ledger"]:
                continue        # clause body only, not its stated purpose: triage decides (clausetext.ledger_ok)
            try:
                division, voters = breakdown(client, dv.id)
            except Exception as exc:
                record_gap(conn, edition, "division",
                           "division {0} breakdown unavailable: {1}".format(dv.id, exc))
                continue
            division.house = house
            # A clause-text vote enters the ledger only on the areas its purpose
            # names as tier 1 (clausetext.gated); the rest stays on the item.
            intel.record_votes(conn, division, voters, prefix,
                               extra["ledger_areas"] if extra else r.issue_areas)
        for (bill, reason), ids in sorted(clause_gaps.items(), key=lambda kv: str(kv[0])):
            record_gap(conn, edition, "division", "division(s) {0} ({1}): could not read clause text ({2})".format(
                ", ".join(ids), bill, reason))

    def _hansard():
        """Spoken contributions -> ledger. The MP section's standing subtitle
        promises debates, so this is what makes good on it each week.

        The window is the week just ENDED, as for divisions. It was the
        edition week itself -- which on a Sunday night has not happened --
        so from the July recess to 2026-09-07 the sweep returned nothing
        for every sitting day, the newest speech in the ledger was dated
        23 July, and the raw archive filled with 39 empty searches a week
        labelled for days still to come. Found while building "Who spoke,
        and which way" (Christopher, 2026-09-07)."""
        report_start = week_start - datetime.timedelta(days=7)
        report_end = week_start - datetime.timedelta(days=1)
        # REPAIR PASS since 2026-09-09. The primary sweep is now per sitting day
        # (tools/day_sweep.py + src/daysweep.py), which records each day in
        # `sweep_log` and never re-searches one. This weekly pass stays because a
        # day the daily job missed -- the runner was down, the API refused a term,
        # Hansard revised the text later -- would otherwise be lost for ever, and
        # record_event upserts so repeating a day costs nothing but the search.
        # Every day of this window that the daily sweep already covered is skipped.
        already = set()
        try:
            for row in conn.execute(
                    "SELECT day FROM sweep_log WHERE source=? AND sat=1 AND day BETWEEN ? AND ?",
                    (daysweep.SOURCE, report_start.isoformat(), report_end.isoformat())):
                already.add(row[0])
        except Exception:                                   # noqa: BLE001 - table may predate this
            already = set()
        if already:
            print("hansard: {0} of the week's days already swept daily; repairing the rest".format(len(already)))
        for term in hansard.sweep_terms(settings):
            try:
                # PQ terms in spoken form plus the Hansard-only broad words
                # (settings.hansard_extra_terms); see hansard.sweep_terms.
                speeches = hansard.search_contributions(
                    client, term,
                    report_start.isoformat(), report_end.isoformat())
            except FetchError as exc:
                record_gap(conn, edition, "hansard",
                           "term '{0}' failed after {1} attempts".format(term, exc.attempts))
                continue
            for s in speeches:
                if not (s.member_id and s.date):
                    continue
                if s.date.isoformat() in already:
                    continue                    # the daily sweep has this day
                # Passage-level: a long speech is tagged with the areas its
                # passages actually support, and the strongest passage becomes
                # the excerpt the 5CA Comments column quotes.
                matches = filt.match_passages(tax, wl, s.text or "",
                                              title=s.debate_title or "")
                if not matches:
                    continue
                areas, terms, excerpt = filt.aggregate_passages(matches)
                try:
                    members.resolve(conn, client, s.member_id)
                except Exception:
                    pass  # resolution is best-effort; the ledger row still lands
                intel.record_event(
                    conn, s.member_id, s.date.isoformat(), "debate",
                    "hansard:{0}".format(s.ext_id),
                    intel.annotated_line("Spoke: {0}".format(s.debate_title), terms),
                    areas=areas, excerpt=excerpt)

    def _wms():
        report_start = week_start - datetime.timedelta(days=7)
        report_end = week_start - datetime.timedelta(days=1)
        for st in wms.fetch_statements(client, report_start.isoformat(), take=80):
            # made_when is a date, not a string -- compare dates.
            if not (st.made_when and report_start <= st.made_when <= report_end):
                continue
            r = filt.filter_item(tax, wl, st.title or "", st.text or "")
            if r.matched():
                store_item(conn, "wms:{0}".format(st.id), "wms", "statement",
                           "WMS ({0}): {1}".format(st.house, st.title), None, r,
                           event_date=st.made_when.isoformat())

    def _committees():
        for call in committees.fetch_open_calls(client):
            r = filt.filter_item(tax, wl, call.title or "")
            if not r.matched():
                continue
            names = committees.resolve_committees(client, call.id)
            label = "{0}: {1} ({2}), evidence closes {3}".format(
                ", ".join(names) or "Committee", call.title, call.type_name,
                call.deadline.isoformat() if call.deadline else "rolling")
            store_item(conn, "committee:{0}".format(call.id), "committee", "inquiry",
                       label, call.url, r,
                       deadline=call.deadline.isoformat() if call.deadline else None)

    # One failing feed degrades to a disclosed gap; the pull continues.
    for feed_name, fetch in [("consultation", _consultations), ("si", _sis),
                             ("whatson", _whatson), ("division", _divisions), ("wms", _wms),
                             ("committee", _committees), ("hansard", _hansard)]:
        try:
            fetch()
        except FetchError as exc:
            record_gap(conn, edition, feed_name,
                       "feed unavailable after {0} attempts; items missing this week ({1})".format(
                           exc.attempts, exc.cause))

    # Last thing in the pull, deliberately: every feed above has now put
    # twenty-odd minutes between the failed attempt and this one, which is
    # the only separation observed to rescue a windowed Written Questions
    # failure. No gaps -> no calls.
    if pq_failed:
        rescued = resweep_pq_gaps(client, conn, tax, wl, week_start, edition, pq_failed)
        print("pq resweep: {0} of {1} gapped term(s) recovered ({2})".format(
            rescued, len(pq_failed), ", ".join(pq_failed)))


ASSENT_FRESH_DAYS = 14
CLOSURE_FRESH_DAYS = 28  # settings.yaml closure_fresh_days overrides


def split_stale_closures(closures, week_start, fresh_days=CLOSURE_FRESH_DAYS):
    """(fresh, stale) closing rows by terminal-event date.

    A closing entry is news when the bill fell or gained assent recently; a
    cold-start or backfill catch-up months later is not -- it is recorded in
    bills_board (the once-ever guard) but never rendered. Rows with no
    parseable terminal date count as fresh: better an odd obituary than a
    silent disappearance.
    """
    cutoff = (week_start - datetime.timedelta(days=fresh_days)).isoformat()
    fresh, stale = [], []
    for row in closures:
        closed = row.closed_date
        if not closed:
            m = re.search(r"(\d{4}-\d{2}-\d{2})", row.closed_note or "")
            closed = m.group(1) if m else None
        (stale if (closed and closed < cutoff) else fresh).append(row)
    return fresh, stale


def assent_topline(client, wl, closure_row, week_start=None):
    """Royal Assent trigger (handoff section 8): when a watched Act closes,
    verify its tracked sections on legislation.gov.uk and report in-force
    status in that closing edition. Runs once ever, because closures do.

    Suppressed when the assent is stale (older than ASSENT_FRESH_DAYS before
    the edition): cold-start catch-up closures are not news to readers who
    lived through them. Ongoing implementation surfaces via the SI sweeps.
    """
    act = next((a for a in (wl.acts_raw or [])
                if int(a.get("bill_id") or 0) == closure_row.bill_id), None)
    if not act or not act.get("chapter") or not act.get("sections"):
        return None
    if week_start is not None:
        import re as _re
        m = _re.search(r"(\d{4}-\d{2}-\d{2})", closure_row.closed_note or "")
        if m:
            assent = datetime.date.fromisoformat(m.group(1))
            if (week_start - assent).days > ASSENT_FRESH_DAYS:
                return None  # catch-up closure; assent is old news
    statuses = []
    for n in act["sections"]:
        status = legislation.fetch_section_status(client, act["chapter"], n)
        statuses.append("s.{0} {1}".format(n, status.note))
    return digest.Line(
        "{0} Act: {1} (verified on legislation.gov.uk at Royal Assent).".format(
            act.get("short"), "; ".join(statuses)), "NOTE")


SECTION_FOR_FEED = {
    "whatson": "week_ahead", "division": "votes", "wms": "statements",
    "oral": "statements",
    "edm": "edms",
}



def devolved_from_store(conn, week_commencing, days=30, hidden=(11,), cap=6):
    """The Devolved section's payload, READ from the watching-brief tables.

    Nothing here writes: sp_*/sd_*/ni_*/dg_* remain unable to reach items or
    mp_events, which is the separation guarantee. Only three things earn a
    place -- an open consultation (actionable), a bill at a live stage, and a
    vote in the recent window. Everything else stays in the monitors.
    """
    def shown(raw):
        return [a for a in json.loads(raw or "[]") if a not in hidden]

    since = (datetime.date.fromisoformat(week_commencing)
             - datetime.timedelta(days=days)).isoformat()
    live_since = (datetime.date.fromisoformat(week_commencing)
                  - datetime.timedelta(days=365)).isoformat()
    nation_label = {"scotland": "Scotland", "wales": "Wales", "ni": "N. Ireland"}
    out = {"consultations": [], "bills": [], "divisions": []}

    # Which of these rows the action-window rule promotes (spec
    # docs/parl-monitor-devolved-fix.md): those are briefed and appear in
    # Top lines; the remainder stay a watching brief. The table says which
    # is which, and flags late detection -- first seen under 21 days from
    # the deadline -- so that failure mode is visible, not silent.
    try:
        promoted = {c["key"]: c for c in
                    actionable.devolved_actionable(conn, week_commencing)}
    except Exception:                                   # noqa: BLE001
        promoted = {}
    try:
        rows = conn.execute(
            "SELECT key, nation, title, url, closes, areas, first_seen "
            "FROM dg_consultations "
            "WHERE (closes IS NULL OR closes >= ?) ORDER BY "
            "COALESCE(closes, '9999')", (week_commencing,)).fetchall()
    except Exception:                                   # noqa: BLE001
        rows = []
    for r in rows:
        if not shown(r["areas"]):
            continue
        closes = r["closes"] or "no date published"
        if r["closes"]:
            left = (datetime.date.fromisoformat(r["closes"])
                    - datetime.date.fromisoformat(week_commencing)).days
            closes = "{0} ({1} days)".format(r["closes"], left)
        out["consultations"].append({
            "title": r["title"], "url": r["url"], "closes": closes,
            "nation": nation_label.get(r["nation"], r["nation"]),
            "actionable": r["key"] in promoted,
            "late": actionable.late_detection(r["first_seen"], r["closes"])})

    for table, where, sql in (
            ("sp_bills", "Holyrood",
             "SELECT name AS title, latest_stage AS stage, "
             "latest_stage_date AS dated, areas FROM sp_bills"),
            ("sd_bills", "Senedd",
             "SELECT title, latest_stage AS stage, stage_date AS dated, "
             "areas FROM sd_bills")):
        try:
            rows = conn.execute(sql).fetchall()
        except Exception:                               # noqa: BLE001
            continue
        for r in rows:
            # A stage NAME is not liveness: sp_bills still carries "Stage 3"
            # for bills that passed in 2011 and 2014. Only a bill whose
            # latest stage MOVED inside the last year is current business.
            if not shown(r["areas"]) or not (r["stage"] or "").startswith(
                    ("Stage", "Introduced")):
                continue
            if not r["dated"] or r["dated"] < live_since:
                continue
            out["bills"].append({"title": r["title"], "where": where,
                                 "stage": r["stage"], "date": r["dated"],
                                 "areas": shown(r["areas"])})

    for sql, where in (
            ("SELECT dated, title, result, areas, tier FROM sp_divisions "
             "WHERE source='votesmotion' AND dated >= ?", "Holyrood"),
            ("SELECT dated, title, result, areas, 1 AS tier FROM sd_divisions "
             "WHERE dated >= ?", "Senedd")):
        try:
            rows = conn.execute(sql, (since,)).fetchall()
        except Exception:                               # noqa: BLE001
            continue
        for r in rows:
            if not shown(r["areas"]) or r["tier"] != 1:
                continue
            out["divisions"].append({
                "dated": r["dated"],
                "title": "{0}: {1}".format(where, (r["title"] or "")[:70]),
                "result": (r["result"] or "?")[:40]})
    out["divisions"].sort(key=lambda v: v["dated"], reverse=True)
    out["divisions"] = out["divisions"][:cap]

    # Secondary legislation (23 October 2026: Chris, "source the data where
    # we are short"): the SSIs, WSIs and NI Statutory Rules on our ground in
    # sec_leg (src/secondary_leg_sources/sp.py, sd.py, ni.py, legislation.gov.uk),
    # those that moved in the last week first, then those still live, each
    # with its procedure (the instrument's own words) and its status read
    # from its recorded steps, as Westminster's SIs sit in the edition.
    out["secleg"] = []
    try:
        from src import secondary_leg
        until = week_commencing
        week_ago = (datetime.date.fromisoformat(week_commencing)
                    - datetime.timedelta(days=7)).isoformat()
        for cc, where in (("sp", "Holyrood"), ("sd", "Senedd"), ("ni", "NI Assembly")):
            # a year, not secondary_leg.LIVE_DAYS: the devolved
            # instruments are few (ten in the year to 23 October 2026)
            for r in secondary_leg.board_rows(conn, cc, week_ago, until, limit=cap, live_days=365):
                out["secleg"].append({"title": secondary_leg.no_dash(r["title"]), "url": r.get("url"),
                                      "where": where, "procedure": secondary_leg.no_dash(r.get("procedure")),
                                      "status": r.get("status"), "moved": bool(r.get("in_window"))})
    except Exception:                                   # noqa: BLE001 - never costs the edition
        out["secleg"] = []
    out["secleg"] = out["secleg"][:cap * 2]
    return out


def sections_from_store(conn, edition):
    """Build edition sections by querying reviewed items (digest as byproduct)."""
    rows = conn.execute(
        "SELECT id, source_feed, title, url, event_date, deadline, triage_score, "
        "why_it_matters, extra, issue_areas, answer_kind, tier "
        "FROM items WHERE triage_score >= 2 OR (triage_score IS NULL AND "
        "(source_feed != 'whatson' OR event_date >= ?)) ORDER BY source_feed, event_date, id",
        (edition.week_commencing,)
    ).fetchall()
    # A What's On item the session judge has not reached (the Monday
    # re-read stores, never scores) renders on rules alone: tier 1 or a
    # watchlist hit (tier None) shows at 2, tier 2 waits. Nothing is written,
    # so a judge still scores it later; 2 is never a big date.
    rows = [r for r in rows if r["triage_score"] is not None or r["tier"] != 2]
    # Round 3 (16 October 2026): the same for every feed, now that the
    # Sunday pull leaves its items to the free session judge. An item it has
    # not reached (its cap spreads a backlog over weeks) shows at 2 when
    # matched at tier 1 or by the watchlist, with no why-line; the store is
    # not written, so the judge still scores it. What's On rows keep their
    # NULL (the countdown reads that as "not judged": never a big date).
    rows = [dict(r, triage_score=2) if r["triage_score"] is None and r["source_feed"] != "whatson"
            else r for r in rows]
    # Background-scored questions (triage 1) never reach the review file and so
    # carry no tag. They are real captures all the same, so the companion page
    # lists them: with questions dropped from the MP section, this is the only
    # place they would otherwise be invisible.
    background = conn.execute(
        "SELECT id, title, url, event_date, extra, issue_areas FROM items "
        "WHERE source_feed = 'pq' AND priority_tag IS NULL AND triage_score = 1 "
        "ORDER BY event_date, id").fetchall()
    area_labels = intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))
    edition.companion_url = (load_settings().get("partner_site_url") or "").rstrip("/")
    edition.companion_url = (edition.companion_url + "/questions.html"
                             if edition.companion_url else None)
    # Dated sections render ONLY within a window before this edition's
    # Monday (Christopher, 2026-08-23): without one, every scored item
    # re-rendered in every edition forever -- the 17 Aug edition showed PQ
    # answers from 28 July. Windows are [Monday-N, Monday), so a
    # Monday-morning event rolls to the next edition instead of showing
    # twice, and a dateless row cannot prove it is fresh so it never
    # renders. Questions and statements get the week; EDMs get 60 days
    # (they gather signatures over weeks, so they stay on the monitor
    # longer -- Christopher, same day). Everything stays in the store and
    # the ledger regardless.
    week_start = datetime.date.fromisoformat(edition.week_commencing)
    week_end_iso = (week_start + datetime.timedelta(days=6)).isoformat()
    window_days = {"pq": 7, "wms": 7, "edm": 60, "oral": 7, "amendment": 7, "report": 7, "judgment": 7}

    def in_window(feed, event_date):
        days = window_days.get(feed)
        if days is None:
            return True
        floor = (week_start - datetime.timedelta(days=days)).isoformat()
        return bool(event_date) and floor <= event_date < week_start.isoformat()

    live_ids = getattr(edition, "whatson_live", None)
    for r in rows:
        feed = r["source_feed"]
        if not in_window(feed, r["event_date"]):
            continue
        if feed == "whatson" and live_ids is not None and (r["event_date"] or "") >= edition.week_commencing:
            # The Monday re-read did not see this event: moved (its id
            # carries the old date) or withdrawn. It stays in the store.
            ev_id = (json.loads(r["extra"]) if r["extra"] else {}).get("event_id")
            if ev_id and ev_id not in live_ids:
                continue
        if feed == "pq":
            extra = json.loads(r["extra"]) if r["extra"] else {}
            areas = json.loads(r["issue_areas"] or "[]")
            edition.pq_rows.append({
                "member": extra.get("member"), "party": extra.get("party"),
                "seat": extra.get("seat"), "house": extra.get("house"),
                "heading": extra.get("heading") or r["title"],
                "department": extra.get("department"), "url": r["url"],
                "date": r["event_date"], "tag": r["triage_score"],
                "why": r["why_it_matters"] or "",
                "area": areas[0] if areas else None,
                "area_label": area_labels.get(areas[0]) if areas else "Other",
                # Filled from the detail archive below, in one pass.
                "qid": str(r["id"]).split(":")[-1],
                "answer_kind": r["answer_kind"] if "answer_kind" in r.keys() else None,
                "question_text": extra.get("question_text") or "",
                "answer_text": "", "holding": False,
            })
            continue
        if feed in ("consultation", "committee"):
            title = r["title"]
            if feed == "consultation" and title.startswith("Consultation: "):
                title = title[len("Consultation: "):]
            why = r["why_it_matters"] or ""
            if feed == "committee":
                # Stored label: "{committees}: {title} ({type}), evidence closes {date}"
                m = re.match(r"^(?P<cmte>[^:]+): (?P<rest>.+) \((?P<kind>[^)]+)\), evidence closes .+$", title)
                if m:
                    title = m.group("rest")
                    why = (m.group("cmte") + ("; " + why if why else "")).strip()
            edition.deadlines.append({
                "type": "Consultation" if feed == "consultation" else "Evidence",
                "title": title, "url": r["url"], "why": why, "deadline": r["deadline"],
                # For the countdown's DEADLINE rows (2026-10-15).
                "areas": json.loads(r["issue_areas"] or "[]"), "score": r["triage_score"],
                "committee": m.group("cmte") if feed == "committee" and m else None,
                # A regulator's consultation (sweep_regulators) is tagged with
                # the regulator's name in the countdown, not UK GOVT (round 5).
                "regulator": ((json.loads(r["extra"]) if r["extra"] else {}).get("regulator")
                              if feed == "consultation" else None),
            })
            # The deadline table carries no tag or owner, so an ACT decided at
            # review was rendering as an ordinary row: urgency the edition (and
            # the Slack summary, which reads the [ACT] bullets) never showed.
            # ACT deadline items therefore also emit a top line.
            if r["triage_score"] == 3 and not (r["deadline"] and r["deadline"] < edition.week_commencing):
                edition.top_lines.append(digest.Line(
                    text="{0} - {1}".format(title, r["why_it_matters"] or why),
                    tag=3, owner=None, url=r["url"],
                    deadline=r["deadline"], date=r["event_date"]))
            continue
        if feed in ("amendment", "report", "judgment"):
            if feed == "judgment" and not [a for a in json.loads(r["issue_areas"] or "[]") if a != 11]:
                continue                     # migration: collated, never campaigned, shown nowhere
            extra = json.loads(r["extra"]) if r["extra"] else {}
            row = {"id": r["id"], "title": r["title"], "url": r["url"], "date": r["event_date"],
                   "why": r["why_it_matters"] or "", "tag": r["triage_score"]}
            row.update(extra)
            getattr(edition, {"amendment": "amendment_rows", "report": "report_rows",
                              "judgment": "judgment_rows"}[feed]).append(row)
            continue
        if feed == "si":
            extra = json.loads(r["extra"]) if r["extra"] else {}
            edition.si_rows.append({
                "name": r["title"], "url": r["url"], "why": r["why_it_matters"] or "",
                "procedure": extra.get("procedure"), "act": extra.get("act"),
                "status": extra.get("status"), "division": extra.get("division"),
                "text_link": extra.get("text_link"),
            })
            continue
        target = SECTION_FOR_FEED.get(feed)
        if not target:
            continue
        if feed == "whatson" and (r["event_date"] or "") > week_end_iso:
            target = "further_ahead"
        text = r["why_it_matters"] or r["title"]
        if feed == "oral":
            ex = json.loads(r["extra"]) if r["extra"] else {}
            who = ex.get("minister") or ex.get("opener")
            text = "{0}{1}{2}".format(r["title"], " \u2014 " + who if who else "",
                                      ". " + r["why_it_matters"] if r["why_it_matters"] else "")
        line = digest.Line(
            text=text,
            tag=r["triage_score"] if r["triage_score"] is not None else 2, owner=None, url=r["url"],
            deadline=r["deadline"], date=r["event_date"],
        )
        if feed == "whatson":
            ev = json.loads(r["extra"]) if r["extra"] else {}
            ev["title"] = r["title"]
            line.event = ev
            line.areas = json.loads(r["issue_areas"] or "[]")
        getattr(edition, target).append(line)

    # Decisions needed: pair config/decisions.yaml with every rendered item's
    # why-line, so an unlogged "open decision" is shown as such.
    from src import decisions as _decisions
    mentions = [(r["title"], r["why_it_matters"]) for r in rows
                if in_window(r["source_feed"], r["event_date"]) and r["why_it_matters"]]
    mentions += [(d["title"], d["why"]) for d in edition.deadlines if d.get("why")]
    edition.decisions = _decisions.collect(_decisions.load(), mentions, edition.week_commencing)

    edition.devolved = devolved_from_store(
        conn, edition.week_commencing)

    # Actionable devolved items reach Top lines, not only the canvas table
    # below the fold (docs/parl-monitor-devolved-fix.md: the RE consultation
    # WAS in Edition 5's canvas, in a section whose subheading told the
    # reader it asked nothing of them). Score-3 Westminster deadline items
    # already emit top lines above; these are their devolved equals.
    for c in actionable.devolved_actionable(conn, edition.week_commencing):
        edition.top_lines.append(digest.Line(
            text="{0} ({1}) - open consultation on our ground{2}".format(
                c["title"], c["nation_label"],
                "; surfaced late, deadline close" if c["late_detection"] else ""),
            tag=3, owner=None, url=c["url"],
            deadline=c["closes"], date=None))
    # The late-detection counter for the footer: every consultation the
    # Devolved table shows this week that was first seen under 21 days
    # before its deadline, actionable or just-closed alike.
    edition.late_detections = sum(
        1 for c in (edition.devolved or {}).get("consultations", [])
        if c.get("late"))

    for r in background:
        extra = json.loads(r["extra"]) if r["extra"] else {}
        areas = json.loads(r["issue_areas"] or "[]")
        if not areas:
            continue
        edition.pq_background.append({
            "member": extra.get("member"), "party": extra.get("party"),
            "seat": extra.get("seat"), "house": extra.get("house"),
            "heading": extra.get("heading") or r["title"],
            "department": extra.get("department"), "url": r["url"],
            "date": r["event_date"], "tag": None, "why": "",
            "question_text": extra.get("question_text") or "",
            "qid": str(r["id"]).split(":")[-1],
            "answer_text": "", "holding": False,
            "area": areas[0], "area_label": area_labels.get(areas[0]) or "Other",
        })

    # The minister's ANSWER, read back from the detail archive in one pass.
    # It is the only part of a written question that is not in the store:
    # ingest saves questionText into extra but has never saved answerText,
    # so for a year the edition could say a question had been answered and
    # not what the answer was (Christopher, 2026-09-24). Rows whose detail
    # was never archived keep an empty answer and the section says so,
    # rather than the row vanishing.
    from src.ingest import pqs as _pqs
    targets = [r for r in (edition.pq_rows + edition.pq_background) if r.get("url") is not None]
    ids = [str(r.get("qid") or "") for r in targets]
    archive = _pqs.archive_map(os.path.join(ROOT, "data", "raw"), [i for i in ids if i])
    for row in targets:
        got = archive.get(str(row.get("qid") or ""))
        if not got:
            continue
        row["answer_text"] = got["answer"]
        row["holding"] = got["holding"]
        # The archived question is the WHOLE question; extra's copy is cut at
        # 600 characters by ingest. Prefer the longer of the two.
        if len(got["question"]) > len(row.get("question_text") or ""):
            row["question_text"] = got["question"]
    return edition


def countdown_from_store(conn, edition, wl=None):
    """The countdown's timeline, big dates, devolved board rows and latest
    votes (Christopher, 15 October 2026). READS only: What's On items and
    deadlines already gathered into the edition, plus the NI Assembly, the
    devolved consultations and (when collected) Holyrood and Senedd forward
    business. Nothing here writes to the store."""
    from src import countdown as cd
    ws, we, fs, he = cd.windows(edition.week_commencing)
    board_titles = cd.board_titles(edition)
    rows = cd.rows_from_edition(edition, board_titles)
    rows += cd.devolved_consultations(conn, ws, he)
    rows += cd.ni_rows(conn, ws, he)
    forward, edition.forward_note = cd.forward_business(conn, ws, he)
    rows += forward

    # Round 3 (16 October 2026): petitions and gov.uk documents, read when
    # another collector has filled uk_petitions / govuk_docs; else a
    # coverage line. Petition debates the diary lacks join the timeline;
    # gov.uk consultations are UK GOVT deadline rows.
    edition.source_notes = []
    edition.petitions, note = cd.petitions_from_store(conn, edition.week_commencing)
    if note:
        edition.source_notes.append(note)
    rows += cd.petition_rows(edition.petitions, rows, edition.week_commencing)
    gov_rows, edition.gov_publications, note = cd.govuk_from_store(conn, edition.week_commencing)
    if note:
        edition.source_notes.append(note)
    rows = cd.merge_consultations(rows, gov_rows)
    # Official statistics on our ground (tools/stats_watch.py, 22 October 2026).
    edition.stats_released, edition.stats_upcoming, note = cd.stats_from_store(conn, edition.week_commencing)
    if note:
        edition.source_notes.append(note)
    from src import sitting_days
    edition.sitting_line, edition.sitting_missing = sitting_days.sitting_line(conn, edition.week_commencing)

    # Running bills: "All week" rows for bills in committee.
    amend = {}
    for a in edition.amendment_rows or []:
        if a.get("bill_id") and a.get("label") and a.get("new"):
            amend.setdefault(a["bill_id"], []).append(a["label"])
    for house, tag in (("Commons", cd.COMMONS), ("Lords", cd.LORDS)):
        sitting = [r for r in edition.board_rows or [] if r.status == "live" and r.house == house
                   and "ommittee" in (r.stage or "") and r.next_key_date not in (board.TBA, None, "")
                   and r.next_key_date <= we.isoformat()]
        if not sitting:
            continue
        cells, areas = [], []
        for r in sitting:
            cell = "[{0}]({1})".format(r.title, r.link)
            labels = amend.get(r.bill_id) or []
            if labels:
                cell += " ({0} tabled)".format(" and ".join(labels[:4]) if len(labels) <= 4
                                               else "{0} amendments".format(len(labels)))
            cells.append(cell)
            areas += [int(a) for a in (r.areas or "").split(",") if a.strip().isdigit()]
        what = (" and ".join(cells) if len(cells) <= 2 else ", ".join(cells[:-1]) + " and " + cells[-1])
        what += ", {0}in committee".format("both " if len(cells) == 2 else "all " if len(cells) > 2 else "")
        rows.append(cd.Row(where=tag, title=", ".join(r.title for r in sitting), running=True,
                           areas=areas, kind="running", extra_md=what))
    for name, committee, areas in cd.ni_running(conn, ws, he):
        rows.append(cd.Row(where=cd.NI_ASSEMBLY, title=name, running=True, areas=areas, kind="running",
                           extra_md="{0}, {1}".format(name, committee or "in committee")))
    for tag, title, stage, areas in cd.devolved_running(conn, ws):
        rows.append(cd.Row(where=tag, title=title, running=True, areas=areas, kind="running",
                           extra_md="{0}, {1}".format(title, stage)))

    board_areas = {r.bill_id: [int(a) for a in (r.areas or "").split(",") if a.strip().isdigit()]
                   for r in edition.board_rows or []}
    for r in rows:
        if r.bill_id and not r.areas:
            r.areas = list(board_areas.get(r.bill_id) or [])
    rows = cd.fold_sittings(cd.dedupe(rows), edition.week_commencing)
    tracker = cd.load_tracker(conn, os.path.join(ROOT, "config", "vote_tracker.yaml"))

    # The devolved bills on our ground join the board (Where column).
    devolved = edition.devolved or {}
    edition.devolved_board = [dict(b, areas=b.get("areas") or [], next="none set")
                              for b in devolved.get("bills") or []]
    for name, committee, areas in cd.ni_running(conn, ws, he):
        nxt = next((r for r in sorted(rows, key=cd.Row.sort_key)
                    if r.where == cd.NI_ASSEMBLY and not r.running and name.lower() in r.title.lower()), None)
        edition.devolved_board.append({"title": name, "where": "NI Assembly", "stage": "Committee",
                                       "next": cd.day_label(nxt.date) if nxt else "none set",
                                       "areas": areas, "why": committee})

    # The latest votes across legislatures: read for the big dates' Context
    # lines only (the Latest votes section left in round 5).
    votes = [{"date": v["date"], "where": "Commons", "title": v["title"], "url": v["url"],
              "result": cd._result(v)} for v in tracker]
    # Votes look back 120 days, not the old section's 30: a debate a month
    # old is still the latest vote on its issue.
    for v in devolved_from_store(conn, edition.week_commencing, days=120, cap=40).get("divisions") or []:
        where, _, title = (v.get("title") or "").partition(": ")
        votes.append({"date": v.get("dated"), "where": where, "title": title, "url": None,
                      "result": v.get("result")})
    try:
        since = (ws - datetime.timedelta(days=120)).isoformat()
        for r in conn.execute("SELECT dated, subject, areas FROM ni_divisions WHERE dated >= ? "
                              "ORDER BY dated DESC", (since,)):
            if cd._areas(r["areas"]):
                votes.append({"date": r["dated"], "where": "NI Assembly",
                              "title": re.sub(r"\s*\[.*$", "", r["subject"] or ""), "url": None,
                              "result": None})
    except Exception:                                       # noqa: BLE001 - table may be absent
        pass
    for r in cd.mark_big(rows, edition.week_commencing):
        r.context = cd.context_for(r, tracker, board_titles, ws.year,
                                   devolved_votes=[v for v in votes if v["where"] != "Commons"])
    edition.timeline = rows

    # edition.latest_votes is no longer filled: "Latest votes on our issues"
    # left the edition in round 5 (Chris, 16 October 2026: it goes stale).
    # The votes above still feed the big dates' Context lines.
    # Round 6 (Chris, 16 October 2026): "Recorded votes" is back, holding
    # ONLY last week's divisions (Mon-Sun before the edition), Westminster
    # and devolved, grouped by debate (src/countdown.recorded_votes).
    edition.recorded_votes = cd.recorded_votes(conn, edition.week_commencing, tracker)
    edition.tracker = tracker
    edition.key_questions = cd.key_questions(conn, edition.week_commencing)
    return edition


def _settings_flag(name, default=None):
    """One key of config/settings.yaml, or the default."""
    try:
        import yaml
        with open(os.path.join(ROOT, "config", "settings.yaml"), encoding="utf-8") as handle:
            got = (yaml.safe_load(handle) or {}).get(name)
    except (OSError, ValueError):
        return default
    return default if got is None else got


def queue_path(week_commencing):
    return os.path.join(ROOT, "reviews", "triage-queue-{0}.md".format(week_commencing))


PAID_JUDGE_FLAG = "UK_PAID_JUDGE"


def paid_judge_opted_in():
    """The paid Anthropic API judge runs for the UK weekly ONLY when
    UK_PAID_JUDGE=1 is set explicitly (round 3, 16 October 2026). A key
    being present is not consent to spend."""
    return os.environ.get(PAID_JUDGE_FLAG, "").strip() == "1"


def run_triage_pass(conn, wl, week_commencing, mode=None):
    """Score pending items per the TRIAGE mode. Returns a status string.

    auto    -- the default: defer (below); live only with UK_PAID_JUDGE=1
    defer   -- leave items unscored for the free session judge on the Mac Mini
               (jobs/uk-session-judge.sh); nothing is written
    stub    -- deterministic scores immediately (tier-1/watchlist 2, tier-2 1)
    session -- emit a queue file for a Claude Code session (or human) to score;
               scores are applied at render time
    live    -- Claude API scoring: needs UK_PAID_JUDGE=1 AND a key
    """
    mode = mode or os.environ.get("TRIAGE", "auto")
    if mode in ("auto", "live"):
        # PAID AI OFF BY DEFAULT (round 3, Chris, 16 October 2026): the UK
        # weekly is scored by the free session judge on the Mac Mini
        # (jobs/uk-session-judge.sh, Sundays 12:30, Claude Code on the plan
        # allowance), like the other editions. A key in secrets.yaml or the
        # environment no longer turns this into API spend; only
        # UK_PAID_JUDGE=1 does. Without it the pending items stay unscored
        # for the session judge, and whatever it has not reached by Monday
        # renders on rules alone (sections_from_store).
        key = None
        if paid_judge_opted_in():
            from src import publish
            key = publish.load_secrets().get("anthropic_api_key") or os.environ.get("ANTHROPIC_API_KEY")
        if key:
            os.environ.setdefault("ANTHROPIC_API_KEY", key)
            mode = "live"
        else:
            if mode == "live" and not paid_judge_opted_in():
                print("triage: TRIAGE=live needs {0}=1 (the paid judge is opt-in); "
                      "left for the free session judge".format(PAID_JUDGE_FLAG))
            mode = "defer"
    items = triage.pending_items(conn, wl)
    if not items:
        return "no pending items"
    if mode == "defer":
        return ("{0} items left unscored for the free session judge (jobs/uk-session-judge.sh); "
                "paid judge off".format(len(items)))
    if mode == "session":
        path, count = triage.generate_queue_file(conn, wl, week_commencing, queue_path(week_commencing))
        return "queue file for session scoring: {0} ({1} items)".format(path, count)
    if mode == "live":
        # A capped or exhausted API must not cost us the whole pull: fall back
        # to the deterministic stub and disclose it. Everything downstream is
        # built to work on stub scores (CLAUDE.md).
        def _spend(usage, model):
            spend.record(conn, "triage", model, usage)

        try:
            results = triage.triage(items, mode="live", usage_sink=_spend)
        except Exception as exc:
            record_gap(conn, week_commencing, "triage",
                       "live scoring failed ({0}); deterministic stub scores "
                       "used instead, so this edition needs a human review "
                       "pass".format(str(exc)[:160]))
            print("triage: live failed ({0}); falling back to stub".format(exc))
            mode = "stub"
            results = triage.score_stub(items)
    else:
        results = triage.triage(items, mode=mode)
    scored, discards = triage.apply_scores(conn, items, results)
    review.log_discards(conn, week_commencing,
                        [(i, t, None) for i, t in discards])
    # The evaluation bank (Christopher, 2026-09-07): what the judge saw and
    # said, every week, exported to data/eval/<week>.jsonl for git to keep.
    try:
        from src import evalbank
        evalbank.bank(conn, week_commencing, items, results, triage.TRIAGE_MODEL if mode == "live" else "stub",
                      mode, triage.SYSTEM_PROMPT)
        evalbank.export(conn, week_commencing)
    except Exception as exc:                                # noqa: BLE001
        record_gap(conn, week_commencing, "judge-eval", "banking failed: {0}".format(exc)[:160])
    return "{0} items scored ({1}), {2} discarded".format(scored, mode, len(discards))


def apply_queue_if_scored(conn, wl, week_commencing):
    """Render-time: apply a session-scored queue file if one exists."""
    path = queue_path(week_commencing)
    if not os.path.exists(path):
        return None
    results = triage.parse_queue_file(path)
    if not results:
        return None
    items = triage.pending_items(conn, wl)
    scored, discards = triage.apply_scores(conn, items, results)
    review.log_discards(conn, week_commencing, [(i, t, None) for i, t in discards])
    return "{0} queue scores applied, {1} discarded".format(scored, len(discards))


def run_stance_pass(conn, week_commencing):
    """Place this week's new ledger evidence on the 5CA gradient.

    Unattended by necessity (Christopher, 2026-08-05: session scoring needs a
    human, so the API it is). Cost tracks refs, not volume: a 600-voter
    division is two refs, one per direction. A sitting week is typically
    3-5 batches, pennies; settings.stance_weekly_max_refs caps a freak week
    and the remainder is disclosed, never dropped, then scored next run.
    """
    if os.environ.get("NO_STANCE") == "1":
        return "skipped: NO_STANCE=1 (rehearsal -- scoring spends money)"
    # Round 3 (16 October 2026): the paid stance pass is opt-in too. The
    # free session judge places the week's evidence instead
    # (tools/uk_stance_judge.py in jobs/uk-session-judge.sh).
    if not paid_judge_opted_in():
        return ("skipped: the paid judge is off ({0}=1 opts in); the free session judge "
                "places stances (tools/uk_stance_judge.py)".format(PAID_JUDGE_FLAG))
    key = (publish.load_secrets().get("anthropic_api_key")
           or os.environ.get("ANTHROPIC_API_KEY"))
    if not key:
        return "skipped: no anthropic_api_key (5CA sheets keep their existing scores)"
    settings = load_settings()
    cfg = stance.load_overrides(os.path.join(ROOT, "config", "stance_overrides.yaml"))
    messages = []
    stats = stance.score_pending(
        conn, os.path.join(ROOT, "data", "raw"), key,
        datetime.date.today().isoformat(),
        max_refs=settings.get("stance_weekly_max_refs") or 400,
        overrides_cfg=cfg, since_days=14,
        log=messages.append)
    for msg in messages:
        record_gap(conn, week_commencing, "stance", msg)
    if stats["deferred"]:
        record_gap(conn, week_commencing, "stance",
                   "{0} refs over the weekly cap; they score on the next run".format(
                       stats["deferred"]))
    return ("{scored} evidence refs placed, {failed_batches} batch(es) failed, "
            "{deferred} deferred, overrides on {overridden}".format(**stats))


def pull(week_commencing, db_name, force=False):
    """Phase 1: ingest, filter, triage pass, store; emit the review checklist.

    Idempotent per week, like the Monday publish: a completed pull writes a
    pull_log row (committed with the run's state), and a later run for the
    same week skips. This is what makes retry cron slots safe -- extras find
    the marker and exit, only a genuinely failed week gets re-pulled.
    """
    week_start = datetime.date.fromisoformat(week_commencing)
    week_end = week_start + datetime.timedelta(days=6)
    conn = db.init_db(db.connect(os.path.join(ROOT, "data", db_name)))
    conn.execute("CREATE TABLE IF NOT EXISTS pull_log ("
                 "week TEXT PRIMARY KEY, completed_at TEXT)")
    done = conn.execute("SELECT completed_at FROM pull_log WHERE week = ?",
                        (week_commencing,)).fetchone()
    if done and not force:
        conn.close()
        return ("(already pulled for w/c {0} at {1}; use --force to re-pull)"
                .format(week_commencing, done["completed_at"]), 0,
                "skipped: already pulled")
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"),  # archives under today's date
                        host_concurrency=PQ_SWEEP_CONCURRENCY)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))

    # Re-pull idempotency: this edition's gap rows are rewritten by this run.
    conn.execute("DELETE FROM gaps WHERE edition = ?", (week_commencing,))
    conn.commit()

    ingest_all(client, conn, tax, wl, week_start, week_end)
    triage_status = run_triage_pass(conn, wl, week_commencing)
    try:
        print("stance: " + run_stance_pass(conn, week_commencing))
    except Exception as exc:
        # The edition never depends on stance scores; a failure here is a
        # disclosed gap, not a lost pull.
        record_gap(conn, week_commencing, "stance", "pass failed: {0}".format(exc))
        print("stance: failed ({0}); recorded as a gap".format(exc))

    # The editorial loop is retired (Christopher, 2026-08-21): no review file
    # is written and nothing waits for one. Rendering is score-driven.
    path = "(editorial loop retired: no review file)"
    count = conn.execute("SELECT COUNT(*) FROM items WHERE triage_score >= 2 "
                         "AND first_seen_edition = ?", (week_commencing,)
                         ).fetchone()[0] if _has_col(conn, "items",
                                                     "first_seen_edition") \
        else conn.execute("SELECT COUNT(*) FROM items WHERE triage_score >= 2"
                          ).fetchone()[0]
    conn.execute("INSERT OR REPLACE INTO pull_log (week, completed_at) VALUES (?, ?)",
                 (week_commencing, datetime.datetime.now().isoformat(timespec="seconds")))
    conn.commit()
    conn.close()
    return path, count, triage_status


def _has_col(conn, table, col):
    return col in [c[1] for c in conn.execute(
        "PRAGMA table_info({0})".format(table))]


def announced_row(e):
    """An announced What's On event as the dict digest.render_announced reads."""
    where = whatson._text(e.house)
    venue = whatson._text(e.type)
    if venue == "Westminster Hall":
        where = "Westminster Hall"
    elif venue == "Grand Committee":
        where = "Lords Grand Committee"
    return {"date": e.start_date.isoformat() if e.start_date else None,
            "start_time": e.start_time or None, "where": where,
            "what": whatson._collapse(whatson._text(e.description) or whatson._text(e.bill_name)),
            "members": e.members or [], "url": whatson.event_url(e)}


def render_edition(week_commencing, db_name, draft=False, with_edition=False, whatson_live=None):
    """Phase 2: render from the store, score-driven (editorial loop retired).

    with_edition=True returns (path, edition): the Monday post is built from
    the edition's countdown rows, not re-parsed from the markdown."""
    week_start = datetime.date.fromisoformat(week_commencing)
    week_end = week_start + datetime.timedelta(days=6)
    conn = db.init_db(db.connect(os.path.join(ROOT, "data", db_name)))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"),  # archives under today's date
                        host_concurrency=PQ_SWEEP_CONCURRENCY)

    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    apply_queue_if_scored(conn, wl, week_commencing)  # session-scored triage, if present

    # Editorial loop retired: no review edits to apply; scores decide.

    week_events = whatson.fetch_events(client, week_start, week_end)
    mode = "recess" if whatson.is_recess(week_events) else "normal"
    number = 1 + conn.execute("SELECT COUNT(*) FROM editions WHERE "
                              "week_commencing < ?",
                              (week_commencing,)).fetchone()[0]
    edition = digest.Edition(week_commencing=week_commencing, number=number,
                             mode=mode)
    # B5 (22 November 2026): a recess edition renders short unless
    # config/settings.yaml says short_recess_editions: false.
    edition.short_recess = bool(_settings_flag("short_recess_editions", True))
    edition.taxonomy_version = filt.load_taxonomy(
        os.path.join(ROOT, "config", "taxonomy.yaml")).version

    # Bills closed in OTHER editions are suppressed; bills closed in THIS
    # edition still render here (re-rendering must not lose closing entries).
    already_closed = board.load_closed_bill_ids(conn, exclude_edition=week_commencing)
    edition.board_rows, closures = build_board_rows(client, week_start, already_closed, wl)
    hr_rows, hr_closures = holyrood_rows(client, wl)
    edition.board_rows.extend(r for r in hr_rows if r.bill_id not in already_closed)
    closures = closures + [r for r in hr_closures if r.bill_id not in already_closed]

    # Stale closures (terminal event older than the freshness window) are
    # recorded for the once-ever guard but never rendered.
    fresh_days = load_settings().get("closure_fresh_days") or CLOSURE_FRESH_DAYS
    fresh_closures, stale_closures = split_stale_closures(closures, week_start, fresh_days)
    for row in closures:
        board.record_closure(conn, row, week_commencing)
    if stale_closures:
        stale_ids = {r.bill_id for r in stale_closures}
        edition.board_rows = [r for r in edition.board_rows if r.bill_id not in stale_ids]

    # Movement markers: diff live rows against last edition's stored snapshots
    # and persist this edition's (idempotent within an edition).
    board.apply_snapshots(conn, edition.board_rows, week_commencing)

    # Read What's On close to publication (2026-10-15): the Sunday pull's
    # read is a day and a half old by Monday morning, and the countdown is
    # only as good as the diary it reads. RENDER_WHATSON_REFRESH=0 skips it
    # (a re-render of a past week must not rewrite its diary).
    # run_monday.py re-reads before the session judge and passes the ids in.
    if whatson_live is not None:
        edition.whatson_live = whatson_live
    elif os.environ.get("RENDER_WHATSON_REFRESH", "1") != "0":
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        edition.whatson_live = refresh_whatson(client, conn, tax, wl, week_start, week_end)

    sections_from_store(conn, edition)
    countdown_from_store(conn, edition, wl)

    window_start = (week_start - datetime.timedelta(days=7)).isoformat()
    # Who spoke, and which way: the debates of the week just ended, each
    # speaker with the direction the stance pass read. Debates then leave
    # the one-line list below, which would otherwise print them twice.
    from src import spoke as _spoke
    edition.spoke = _spoke.collect(conn, window_start, week_end.isoformat(), ROOT)
    edition.mp_notes = digest.mp_lines_from_events(
        intel.events_for_week(conn, window_start, week_end.isoformat()),
        skip_kinds=({"debate"} if edition.spoke else ()))

    # Royal Assent trigger: in-force verification renders only in the edition
    # that carries the Act's closing entry, never again.
    for row in closures:
        if "legislation_check" in (row.triggers or []):
            line = assent_topline(client, wl, row, week_start)
            if line:
                edition.top_lines.append(line)

    # Footer reports what actually happened: gap rows written during the pull
    # (a sweep term that failed after retries, etc.), nothing hardcoded.
    edition.gaps = [(r["feed"], r["detail"]) for r in conn.execute(
        "SELECT feed, detail FROM gaps WHERE edition = ? ORDER BY feed, detail",
        (week_commencing,)).fetchall()]
    if mode == "recess":
        # Return dates from What's On over the following six weeks (handoff 4.7).
        lookahead = whatson.fetch_events(client, week_end + datetime.timedelta(days=1),
                                         week_end + datetime.timedelta(days=42))
        edition.return_dates = {h: d.isoformat() for h, d in whatson.return_dates(lookahead).items()}
        # Held as its own field, not inserted at the head of Top lines: it
        # renders last and outside the cap, so an actionable deadline always
        # leads (Christopher, 2026-09-24).
        edition.recess_note = digest.recess_line(edition.return_dates)

    # Everything else announced, whatever its title says (2026-10-12): the
    # sitting week's headline business, or in recess the return week's, less
    # the events already in the What's on tables.
    shown = set()
    for line in list(edition.week_ahead) + list(edition.further_ahead):
        ev = getattr(line, "event", None) or {}
        if ev.get("event_id"):
            shown.add(ev["event_id"])
    if mode == "recess":
        ret = whatson.first_sitting_week(lookahead)
        pool = [e for e in lookahead if ret and e.start_date
                and ret <= e.start_date <= ret + datetime.timedelta(days=6)]
        edition.announced_week = ret.isoformat() if ret else None
    else:
        pool = week_events
        edition.announced_week = week_commencing
    rows, edition.announced_held = whatson.announced(pool, exclude_ids=shown)
    edition.announced = [announced_row(e) for e in rows]

    path = digest.write_edition(conn, edition, os.path.join(ROOT, "editions"),
                                generated_at=datetime.datetime.now().isoformat(timespec="seconds"))
    conn.close()
    return (path, edition) if with_edition else path


def _db_name(week):
    """One continuous store across all editions (handoff section 5).

    Week-on-week features (movement snapshots, the one-closing-entry guard,
    EDM signature deltas) all diff this edition against the last, which only
    works if every edition writes to the same database.
    """
    return os.environ.get("PARL_DB") or "parl-monitor.db"


def main(argv=None):
    argv = list(argv if argv is not None else sys.argv[1:])
    phase = "--draft"
    if argv and argv[0].startswith("--"):
        phase = argv.pop(0)
    week = argv[0] if argv else "2026-08-03"
    db_name = _db_name(week)

    if phase == "--pull":
        path, count, triage_status = pull(week, db_name, force="--force" in argv)
        return "triage: {0}\nreview file: {1} ({2} items awaiting review)".format(triage_status, path, count)
    if phase == "--render":
        return "edition: {0}".format(render_edition(week, db_name, draft=False))
    if phase == "--draft":
        os.environ["TRIAGE"] = os.environ.get("TRIAGE") or "stub"
        if os.environ["TRIAGE"] == "session":
            os.environ["TRIAGE"] = "stub"  # a draft cannot wait on a session
        pull(week, db_name)
        return "edition (draft): {0}".format(render_edition(week, db_name, draft=True))
    raise SystemExit("usage: run_weekly.py [--pull|--render|--draft] <YYYY-MM-DD>")


if __name__ == "__main__":
    print(main())
