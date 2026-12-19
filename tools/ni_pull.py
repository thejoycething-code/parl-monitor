"""Harvest the Northern Ireland Assembly into its own table.

    python3 tools/ni_pull.py                  # questions since 2024, motions, diary
    python3 tools/ni_pull.py --since 2008-01-01   # the full eighteen-year history
    python3 tools/ni_pull.py --days 120       # a longer forward diary

Writes to `ni_items`, NEVER to `items`. The published edition is built by
"SELECT ... FROM items", so keeping NI in a separate table is what guarantees
it cannot appear in the Slack digest -- see the schema comment in src/db.py.

Classification reuses the WESTMINSTER taxonomy plus the v0.5 NI vocabulary,
and sweeps `pq_sweep_terms` plus the NI-only `ni_sweep_terms`. What differs is the ground: an
NI question about abortion is asking about a law imposed from outside, so the
same term carries different weight. That judgement belongs to a human reading
the monitor, not to a score computed here.

Gaps are recorded rather than raised. A sweep of forty terms must not lose
thirty-nine because one timed out, and the run prints what it failed to fetch.

DO NOT RUN THIS ALONGSIDE tools/ni_divisions.py. Both write the same SQLite
file, and running them concurrently on 2026-08-18 cost the roster with
"database is locked" -- reported as a gap, which is how it was noticed, but
the roster is the join table everything else depends on. They are quick; run
them one after the other.
"""

from __future__ import annotations

import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt, ni_answers, ni_store
from src.http import HttpClient
from src.ingest import hansard, niassembly

# Questions run to 2008. Two years is enough to read the current Assembly
# without making every run re-classify eighteen years of history; --since
# opens it up when you actually want the long view.
DEFAULT_SINCE_YEARS = 2
DEFAULT_DIARY_DAYS = 60


def load_filter():
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    return tax, wl


def sweep_terms():
    """pq_sweep_terms plus the NI-only ni_sweep_terms, ready for the search.

    THE HYPHEN BUG, measured 2026-08-18: the NI question search is a literal
    substring match, so a hyphenated term returns ZERO where its spoken form
    returns everything -- "puberty-blockers" 0 against "puberty blockers" 32,
    "assisted-dying" 0 against "assisted dying" 4. Every multi-word sweep term
    silently found nothing until this run; the 20 questions stored to that
    point had all come from single-word terms. hansard.spoken_form exists for
    exactly this shape (the same hyphens cost hits in Westminster Hansard),
    so it is reused rather than re-derived.
    """
    import yaml
    with open(os.path.join(ROOT, "config", "settings.yaml"), encoding="utf-8") as fh:
        settings = yaml.safe_load(fh) or {}
    terms = list(settings.get("pq_sweep_terms") or [])
    terms += [t for t in (settings.get("ni_sweep_terms") or [])
              if t not in terms]
    # The endpoint rejects anything shorter than three characters, so filter
    # here rather than burning a request to be told.
    return [hansard.spoken_form(t) for t in terms
            if len(t) >= niassembly.MIN_SEARCH]


def store(conn, row, today):
    """Upsert one row, preserving first_seen. Same contract as un_store."""
    existing = conn.execute("SELECT first_seen FROM ni_items WHERE id = ?",
                            (row["id"],)).fetchone()
    first_seen = existing["first_seen"] if existing else today
    conn.execute(
        "INSERT OR REPLACE INTO ni_items (id, kind, reference, title, dated, "
        "tablers, parties, category, areas, matched_terms, url, "
        "tabler_person_id, tabler, tabler_seat, minister, department, "
        "answered, answer, body, answer_areas, answer_terms, answer_shape, "
        "first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (row["id"], row["kind"], row.get("reference"), row.get("title"),
         row.get("dated"), row.get("tablers"),
         json.dumps(row.get("parties") or []), row.get("category"),
         json.dumps(row.get("areas") or []),
         json.dumps(row.get("matched_terms") or []),
         row.get("url"), row.get("tabler_person_id"), row.get("tabler"),
         row.get("tabler_seat"), row.get("minister"), row.get("department"),
         row.get("answered"), row.get("answer"), row.get("body"),
         json.dumps(row.get("answer_areas") or []),
         json.dumps(row.get("answer_terms") or []),
         row.get("answer_shape"), first_seen, today))
    return existing is None


def store_members(conn, members, today):
    for m in members:
        existing = conn.execute(
            "SELECT first_seen FROM ni_members WHERE person_id = ?",
            (m.person_id,)).fetchone()
        conn.execute(
            "INSERT OR REPLACE INTO ni_members (person_id, name, display_name, "
            "party, constituency, first_seen, last_seen) VALUES (?,?,?,?,?,?,?)",
            (m.person_id, m.name, m.display_name, m.party, m.constituency,
             existing["first_seen"] if existing else today, today))


def main():
    today = datetime.date.today()
    since = today.replace(year=today.year - DEFAULT_SINCE_YEARS)
    if "--since" in sys.argv:
        since = datetime.date.fromisoformat(sys.argv[sys.argv.index("--since") + 1])
    days = DEFAULT_DIARY_DAYS
    if "--days" in sys.argv:
        days = int(sys.argv[sys.argv.index("--days") + 1])

    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    conn = db.init_db(db.connect(os.path.join(ROOT, "data", "parl-monitor.db")))
    if "--since" not in sys.argv:
        # A daily sweep (src/sweep.py): back to the last good run, not two years.
        from src import sweep
        since = max(since, today - datetime.timedelta(
            days=sweep.days((today - since).days, conn, today=today)))
    tax, wl = load_filter()
    terms = sweep_terms()
    print("NI Assembly harvest: questions since {0}, diary {1} days, {2} terms"
          .format(since.isoformat(), days, len(terms)))

    gaps, new, seen = [], 0, 0

    # -- roster -------------------------------------------------------------
    # Fetched first: no question or division payload carries a party, only a
    # PersonId, so attribution is worthless without this join table.
    try:
        members, source = niassembly.fetch_members(client, today=today)
        store_members(conn, members, today.isoformat())
        # Commit per item: never hold the write lock across a request (24 October 2026: Chris, 'fix the Ecuador lock issue now').
        conn.commit()
        print("{0} sitting MLAs stored ({1}).".format(len(members), source))
        if not members:
            # AN EMPTY ROSTER IS A GAP, not a zero. It answered HTTP 200 with
            # null content, so nothing raised and the run would otherwise
            # report "no gaps" while the join table everything else depends on
            # went unrefreshed. resolve_dates already applies this rule to the
            # by-date roster; the current roster was the inconsistent one.
            gaps.append("member roster: both GetAllCurrentMembers and the "
                        "by-date fallback returned no members ({0})".format(
                            source))
        elif source != "current":
            gaps.append("member roster: primary endpoint empty, used {0}"
                        .format(source))
    except Exception as exc:                        # noqa: BLE001
        gaps.append("member roster: {0}: {1}".format(type(exc).__name__, exc))

    # -- questions ----------------------------------------------------------
    stored_q = {}
    for term in terms:
        found, err = niassembly.fetch_questions(client, term, since=since)
        if err:
            gaps.append("question term {0!r}: {1}".format(term, err))
            continue
        for q in found:
            # One question can match several sweep terms; classify once and
            # let the taxonomy decide the areas rather than the search term.
            stored_q[q.doc_id] = q
    matched = []
    for q in stored_q.values():
        res = filt.filter_item(tax, wl, q.text)
        if res.matched():
            matched.append((q, res))
    # ENRICH ONLY THE MATCHES. The search endpoint returns no member name, so
    # attribution costs one GetQuestionDetails call per question. Classifying
    # first keeps that bill proportional to what we actually care about --
    # measured 2026-08-18: 20 detail calls, versus 90 calls and ~36MB to pull
    # every MLA's full question history via GetQuestionsByMember.
    #
    # AN ANSWERED QUESTION IS FINAL, so its detail is fetched ONCE. Without
    # this the weekly run re-fetched all 213 details every Saturday to learn
    # nothing: measured 2026-08-19, 203 of 217 stored questions (94%) already
    # held an answer, and the enrichment loop was 8 of the run's 10.5 minutes.
    # A question with no answer yet is deliberately re-fetched -- the answer
    # arrives later and that is the one case where the row can still change.
    held = {r["id"]: r for r in conn.execute(
        "SELECT id, tabler_person_id, tabler, tabler_seat, minister, "
        "department, answered, answer FROM ni_items WHERE kind = 'question'")}
    fresh = [(q, res) for q, res in matched
             if not (held.get(q.id) and held[q.id]["answer"])]
    print("enriching {0} of {1} matched question(s); {2} already answered and "
          "final.".format(len(fresh), len(matched), len(matched) - len(fresh)))
    for q, res in matched:
        prior = held.get(q.id)
        if prior is not None and prior["answer"]:
            detail, err = None, None          # final: keep what is stored
        else:
            detail, err = niassembly.fetch_question_detail(client, q.doc_id)
            if err:
                gaps.append("question detail {0}: {1}".format(q.reference, err))
        seen += 1

        def carry(field, value):
            """The fetched value, or what is already stored. A skipped fetch
            must not blank a column that a previous run filled."""
            if value:
                return value
            return prior[field] if prior is not None else None

        # The Minister's answer, classified SEPARATELY from the question. This
        # backfills without a fetch: every matched question is re-stored each
        # run, so the 203 already-answered rows pick it up on the next pass.
        answer_text = carry("answer", detail.answer if detail else None)
        a_areas, a_terms, a_shape = ni_answers.classify(
            tax, wl, answer_text, filt.filter_item)
        new += store(conn, {
            "id": q.id, "kind": "question", "reference": q.reference,
            "title": q.text, "dated": q.tabled.isoformat() if q.tabled else None,
            "category": q.series,
            "areas": res.issue_areas, "matched_terms": res.matched_terms,
            "url": q.url,
            "tabler_person_id": carry(
                "tabler_person_id", detail.tabler_person_id if detail else None),
            "tabler": carry("tabler", detail.tabler if detail else None),
            "tabler_seat": carry(
                "tabler_seat", detail.constituency if detail else None),
            "minister": carry("minister", detail.minister if detail else None),
            "department": carry(
                "department", detail.department if detail else None),
            "answered": carry("answered", detail.answered.isoformat()
                              if detail and detail.answered else None),
            "answer": answer_text,
            # The MINISTER'S areas, kept apart from the question's. Costs no
            # fetch: the answer is already in hand.
            "answer_areas": a_areas, "answer_terms": a_terms,
            "answer_shape": a_shape},
            today.isoformat())
        conn.commit()

    # -- motions ------------------------------------------------------------
    try:
        motions = niassembly.fetch_motions(client, since=since)
    except Exception as exc:                        # noqa: BLE001
        motions = []
        gaps.append("no-day-named motions: {0}: {1}".format(type(exc).__name__, exc))
    # CLASSIFY ON THE MOTION TEXT, not the title. A no-day-named motion's title
    # runs three to six words ("Rural Transport Needs", "Women's Health") and
    # 0 of 33 ever matched -- too little text to classify on, and loosening the
    # taxonomy to catch them would misfire everywhere else. GetPlenaryDetails
    # carries the operative wording, several hundred characters of exactly the
    # language the taxonomy is built for, so the text is fetched FIRST and the
    # classification is done on it.
    #
    # Unlike questions, the fetch cannot be gated on a prior match: the title
    # is what fails to classify, so there is nothing to gate on. It is 33
    # requests, and a motion already holding its body is skipped -- a tabled
    # text does not change, and a scheduled motion leaves this list rather than
    # being rewritten in place.
    held_bodies = {r["id"]: r["body"] for r in conn.execute(
        "SELECT id, body FROM ni_items WHERE kind = 'motion'")}
    fetched = matched_motions = with_body = 0
    for m in motions:
        body = held_bodies.get(m.id) or ""
        if not body:
            body, err = niassembly.fetch_plenary_text(client, m.doc_id)
            fetched += 1
            if err:
                gaps.append("motion text {0} ({1}): {2}".format(
                    m.doc_id, m.title[:40], err))
            elif not body:
                gaps.append("motion text {0} ({1}): no Text field".format(
                    m.doc_id, m.title[:40]))
        # Title AS the title, body as the field that decides. A motion is a
        # whole short document, so filter_item is right here for the same
        # reason it is right for an amendment in ni_classify.
        if body:
            with_body += 1
        res = filt.filter_item(tax, wl, m.title, body, title=m.title)
        if res.matched():
            matched_motions += 1
        # STORED WHETHER OR NOT IT MATCHES, like the diary above and for two
        # reasons. Storing only matches meant `held_bodies` held only matches,
        # so the 30 non-matching motions were re-fetched every single week --
        # measured "30 newly fetched" on the second run. And it made
        # re-classification impossible offline: a taxonomy regeneration could
        # not re-test a motion whose wording had been thrown away. The monitor
        # filters on `areas` at display time.
        seen += 1
        new += store(conn, {
            "id": m.id, "kind": "motion", "title": m.title, "body": body,
            "dated": m.tabled.isoformat() if m.tabled else None,
            "tablers": m.tablers_raw, "parties": m.parties,
            "category": m.category, "areas": res.issue_areas,
            "matched_terms": res.matched_terms, "url": None}, today.isoformat())
        conn.commit()
    print("{0} motion(s): {1} with text ({2} newly fetched), {3} matched on "
          "their wording.".format(len(motions), with_body, fetched,
                                  matched_motions))

    # -- who tabled them ------------------------------------------------------
    # Sponsorship is the 5CA's missing middle for NI: votes need a human
    # meaning line, questions are activity and never direction, and nothing sat
    # between. Fetched only for motions ON OUR GROUND -- the same
    # classify-first discipline as question enrichment, and here it is genuinely
    # gateable because the motion is already classified by this point.
    ours = [m for m in motions
            if json.loads((conn.execute(
                "SELECT areas FROM ni_items WHERE id = ?", (m.id,)).fetchone()
                or {"areas": "[]"})["areas"] or "[]")]
    held_sponsors = {r[0] for r in conn.execute(
        "SELECT DISTINCT doc_id FROM ni_sponsors")}
    sponsor_rows = proposers = 0
    for m in ours:
        if m.doc_id in held_sponsors:
            continue
        tablers, err = niassembly.fetch_tablers(client, m.doc_id)
        if err:
            gaps.append("motion tablers {0} ({1}): {2}".format(
                m.doc_id, m.title[:34], err))
            continue
        if not tablers:
            gaps.append("motion tablers {0} ({1}): none returned".format(
                m.doc_id, m.title[:34]))
            continue
        for t in tablers:
            if not t.person_id:
                continue
            existing = conn.execute(
                "SELECT first_seen FROM ni_sponsors WHERE doc_id = ? AND "
                "person_id = ?", (m.doc_id, t.person_id)).fetchone()
            conn.execute(
                "INSERT OR REPLACE INTO ni_sponsors (doc_id, person_id, "
                "sequence, name, seat, first_seen, last_seen) "
                "VALUES (?,?,?,?,?,?,?)",
                (m.doc_id, t.person_id, t.sequence, t.name, t.constituency,
                 existing["first_seen"] if existing else today.isoformat(),
                 today.isoformat()))
            sponsor_rows += 1
            if t.proposer:
                proposers += 1
        conn.commit()
    conn.commit()
    total_sponsors = conn.execute(
        "SELECT COUNT(*) FROM ni_sponsors").fetchone()[0]
    print("sponsorship: {0} new row(s) ({1} proposer(s)) across {2} motion(s) "
          "on our ground; {3} held in total.".format(
              sponsor_rows, proposers, len(ours), total_sponsors))

    # -- forward diary ------------------------------------------------------
    try:
        diary = niassembly.fetch_diary(client, today,
                                       today + datetime.timedelta(days=days))
    except Exception as exc:                        # noqa: BLE001
        diary = []
        gaps.append("business diary: {0}: {1}".format(type(exc).__name__, exc))
    for d in diary:
        # The diary carries no subject text -- only a committee name -- so it
        # is stored UNFILTERED and shown as context. Classifying a committee
        # name would flag "Committee for Health" on every health term and
        # bury the rows that matter.
        res = filt.filter_item(tax, wl, d.organisation)
        seen += 1
        new += store(conn, {
            "id": d.id, "kind": "diary", "title": d.organisation,
            "dated": d.starts.isoformat() if d.starts else None,
            "category": d.event_type, "areas": res.issue_areas,
            "matched_terms": res.matched_terms, "url": None}, today.isoformat())
    conn.commit()

    # -- committee agendas ----------------------------------------------------
    # The diary above gives a committee NAME, so an OURS mark on it means the
    # committee is ours and never the agenda. This gives the subjects actually
    # being taken. One request per diary event (~10 in a 60-day window), and an
    # EMPTY agenda is not a gap: a meeting weeks out often has none published.
    agenda_rows = agenda_ours = agenda_empty = 0
    for d in diary:
        event_id = d.event_id
        items, err = niassembly.fetch_agenda_items(client, event_id)
        if err:
            gaps.append("committee agenda {0} ({1}): {2}".format(
                event_id, (d.organisation or "")[:34], err))
            continue
        if not items:
            agenda_empty += 1
            continue
        for a in items:
            res = filt.filter_item(tax, wl, a.business)
            if res.matched():
                agenda_ours += 1
            existing = conn.execute(
                "SELECT first_seen FROM ni_agenda WHERE event_id = ? AND "
                "item_order = ?", (a.event_id, a.order)).fetchone()
            conn.execute(
                "INSERT OR REPLACE INTO ni_agenda (event_id, item_order, "
                "item_id, committee, business, item_type, session, dated, "
                "areas, matched_terms, first_seen, last_seen) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (a.event_id, a.order, a.item_id, a.committee, a.business,
                 a.item_type, a.session,
                 a.when.isoformat() if a.when else None,
                 json.dumps(res.issue_areas), json.dumps(res.matched_terms),
                 existing["first_seen"] if existing else today.isoformat(),
                 today.isoformat()))
            agenda_rows += 1
        conn.commit()
    conn.commit()
    print("{0} agenda item(s) across {1} meeting(s); {2} match our areas, "
          "{3} meeting(s) have no agenda published yet.".format(
              agenda_rows, len(diary) - agenda_empty, agenda_ours,
              agenda_empty))

    # -- forward Order Paper --------------------------------------------------
    # The diary above names committees and rooms; this names the BUSINESS. All
    # items in the window are stored (an Order Paper is small and "what is the
    # Assembly doing next week" wants the whole answer), with areas where the
    # title matches so the monitor can mark OURS.
    try:
        plenary = niassembly.fetch_plenary_forward(
            client, today, today + datetime.timedelta(days=days))
    except Exception as exc:                        # noqa: BLE001
        plenary = []
        gaps.append("forward order paper: {0}: {1}".format(
            type(exc).__name__, exc))
    for p in plenary:
        res = filt.filter_item(tax, wl, p.title)
        seen += 1
        new += store(conn, {
            "id": p.id, "kind": "plenary", "title": p.title,
            "dated": p.when.isoformat() if p.when else None,
            "category": p.kind, "areas": res.issue_areas,
            "matched_terms": res.matched_terms, "url": None}, today.isoformat())
    conn.commit()

    # -- party as at the tabling date ---------------------------------------
    # Done AFTER the questions are stored, because the set of dates to resolve
    # is exactly the set of dates we ended up keeping. Fetching the current
    # roster alone would attribute a 2025 question to the party the member
    # sits in today, which is how Doug Beattie's UUP questions read
    # "Independent" before this was wired in.
    qdates = {r[0] for r in conn.execute(
        "SELECT DISTINCT dated FROM ni_items WHERE kind = 'question' "
        "AND dated IS NOT NULL")}
    fetched, aff_gaps = ni_store.resolve_dates(
        conn, client, qdates, today.isoformat(), niassembly.fetch_members_at)
    gaps.extend(aff_gaps)
    conn.commit()
    print("party resolved for {0} new date(s); {1} date(s) held in total."
          .format(fetched, len(ni_store.dates_present(conn))))

    conn.commit()
    print("{0} classified row(s) stored, {1} of them new.".format(seen, new))
    if gaps:
        print("\n{0} gap(s) -- printed, never swallowed:".format(len(gaps)))
        for g in gaps:
            print("  * {0}".format(g))
        # AND persisted, since 2026-08-29: printing alone left them
        # readable in a run log and nowhere else.
        db.record_gaps(conn, "ni-pull", gaps)
    else:
        print("no gaps.")
    print("\nStored in ni_items, not items: this cannot reach the Slack digest.")
    print("Read it with: python3 tools/ni_monitor.py")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
