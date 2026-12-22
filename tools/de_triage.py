#!/usr/bin/env python3
"""Score the German monitor's matched rows, once ever.

    python3 tools/de_triage.py
    python3 tools/de_triage.py --rescore de_vorgaenge:12345

Same rubric, model and batching as Westminster and the EU, through
src/triage.py, but with the German frame (triage.SYSTEM_PROMPT_DE): the text
is German and untranslated, the sixteen Land parliaments are in scope, and the
why-line is written in English because the reader is the London team.

Scored once, ever: a row keeps its score, so the weekly cost is the week's NEW
matched rows and nothing else. A wrong score is corrected by a human asking,
with --rescore, never by a rerun.

EVERY de_ table that carries `areas` belongs in SOURCES. A structural test
fails if one is missing, because the EU monitor grew five collectors whose
rows sat unscored while the run cheerfully printed "nothing unscored".

THE FREE SESSION JUDGE IS THE DEFAULT (Chris, 16 October 2026: "ALL model
scoring moves off the paid Claude API"). --queue-out writes the newest --limit
pending rows, with the German frame and the text the API judge would read,
for a Claude Code session on the Mac Mini (jobs/europe-session-judge.sh
through tools/session_judge.sh, plan allowance); --queue-in applies its SCORE
and WHY lines strictly, through apply(), and banks them for the German judge
evaluation (mode 'session'). The paid API path below runs only with
DE_TRIAGE_PAID=1 (src/paid_ai.py); a key alone leaves the rows unscored for
the session judge, never stub-scored.

    python3 tools/de_triage.py --queue-out /tmp/q.md --limit 25
    python3 tools/de_triage.py --queue-in /tmp/q.md

ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, drain, evalbank, paid_ai, session_queue, spend, triage  # noqa: E402

QUEUE_MARKER = "<!-- de-session-queue v1 -->"
PASS = "de-triage"

# table -> (key column, text columns joined for the judge)
SOURCES = {
    # The excerpt travels with the title: a Vorgang title is administrative
    # ("Schriftliche Frage"), and the passage that earned the match is what
    # tells the judge what the item is actually about.
    "de_documents": ("doc_id", ("titel", "excerpt")),
    "de_vorgaenge": ("vorgang_id", ("titel", "sachgebiet")),
    "de_divisions": ("vote_id", ("label",)),
    # The agenda's TITLE is a committee and a sitting number; the excerpt is
    # the agenda point that earned the match, so it is what tells the judge
    # what is actually being sat on.
    "de_agenda": ("item_id", ("title", "excerpt")),
    # The speaker and the passage that matched. The protocol number would
    # tell the judge nothing about what was said.
    "de_speeches": ("speech_id", ("speaker", "excerpt")),
    # A petition's title is a subject line; the excerpt is the passage that
    # earned the match.
    "de_petitions": ("petition_id", ("title", "excerpt")),
    # The court's own description of the case is the substance.
    "de_judgments": ("case_no", ("subject",)),
    # A decision's title line and headnotes say what was decided (de_rulings,
    # tools/country_courts.py de, 22 December 2026).
    "de_rulings": ("ruling_key", ("title", "summary")),
    # An amendment's own title is procedure, so the BILL it amends is what
    # tells the judge what is at stake.
    "de_amendments": ("doc_id", ("vorgang_titel", "titel")),
    # The report's own title names the bill, so it is the substance; the
    # committee is carried too because who is recommending matters.
    "de_committee_reports": ("doc_id", ("titel", "committee")),
}

# A de_ table with `areas` that is deliberately NOT judged, with the reason.
EXEMPT = {
    # 30 October 2026 (#544): a decided petition's row is a subject heading
    # and the committee's recommendation, both verbatim; its areas only sort
    # the staff site's petitions page (src/country_pages.py). No passage to
    # judge, and the edition never shows it, so a score would be unused.
    "de_petition_decisions": "Verbatim subject heading and committee recommendation only, "
                             "shown on the staff site's petitions page; nothing to judge.",
}

SLICE = 4
# A CAP AND A CLOCK (26 September 2026). This tool scored EVERYTHING pending
# in one go, which was right while a week meant tens of rows. A backfill to
# 2020 queues ~5,500 speeches: ~1,400 calls, hours of wall time, inside a
# weekly job with a 45-minute wall -- and a job killed by its timeout never
# reaches "Publish the store", so the whole Sunday's work would be lost, every
# Sunday. Now at most LIMIT rows a run, newest first, inside BUDGET_S; the
# rest waits, disclosed, for the next run. 400 is several ordinary weeks.
LIMIT = 400
BUDGET_S = 900.0
# Each judged table's own date column, so the queue can put the NEWEST first:
# a 2020 backlog must never delay this week's items from being judged.
DATE_COL = {"de_documents": "datum", "de_vorgaenge": "datum", "de_divisions": "date",
            "de_agenda": "date", "de_speeches": "date", "de_petitions": "first_seen",
            "de_judgments": "first_seen", "de_rulings": "date", "de_amendments": "datum",
            "de_committee_reports": "datum"}


def ensure_columns(conn):
    for table in SOURCES:
        cols = [c[1] for c in conn.execute("PRAGMA table_info({0})".format(table))]
        for col, kind in (("triage_score", "INTEGER"), ("why_it_matters", "TEXT")):
            if col not in cols:
                conn.execute("ALTER TABLE {0} ADD COLUMN {1} {2}".format(table, col, kind))
    conn.commit()


def pending(conn):
    """Every unscored row on our ground, NEWEST FIRST across all tables."""
    dated = []
    for table, (key, textcols) in SOURCES.items():
        # An inherited division is judged through the document it took its
        # ground from, never on its own: one judgement per document, not one
        # per roll call.
        extra = " AND inherited_from IS NULL" if table == "de_divisions" else ""
        rows = conn.execute(
            "SELECT * FROM {0} WHERE areas != '[]' AND areas IS NOT NULL "
            "AND triage_score IS NULL{1}".format(table, extra)).fetchall()
        for r in rows:
            keys = r.keys()
            col = DATE_COL.get(table)
            when = str(r[col] or "") if col and col in keys else ""
            text = " ".join((r[c] or "") for c in textcols if c in keys).strip()[:300]
            # A TITLE THE JUDGE CAN READ. de_speeches has neither `titel`
            # nor `label`, so every speech reached the judge titled "?" --
            # it still got speaker and excerpt as `text`, but the field the
            # sample file shows a human reviewer was empty, which makes the
            # verdict harder to check than the judgement was to make.
            title = ((r["titel"] if "titel" in keys else None)
                     or (r["label"] if "label" in keys else None)
                     or (r["title"] if "title" in keys else None)
                     or (r["subject"] if "subject" in keys else None))
            if not title and "speaker" in keys:
                # Speaker AND the passage: a reviewer handed only a name
                # cannot check the verdict, and the sample file is the whole
                # point of banking.
                said = " ".join((r["excerpt"] or "").split())[:120] \
                    if "excerpt" in keys else ""
                title = "{0}{1}".format(r["speaker"] or "?",
                                        ": " + said if said else "")
            title = title or "?"
            dated.append((when[:10], triage.TriageItem(
                id="{0}:{1}".format(table, r[key]), title=title, text=text,
                tier=r["tier"] if "tier" in keys else 2,
                issue_areas=json.loads(r["areas"] or "[]"), watchlist_hit=False)))
    dated.sort(key=lambda x: x[0], reverse=True)
    return [item for _when, item in dated]


def propagate(conn):
    """A division that took its ground from a document takes the document's
    score and why-line too. One judgement per document."""
    n = conn.execute(
        "UPDATE de_divisions SET "
        "triage_score = (SELECT d.triage_score FROM de_documents d "
        "WHERE d.doc_id = de_divisions.inherited_from), "
        "why_it_matters = (SELECT d.why_it_matters FROM de_documents d "
        "WHERE d.doc_id = de_divisions.inherited_from) "
        "WHERE inherited_from IS NOT NULL AND triage_score IS NULL AND EXISTS ("
        "SELECT 1 FROM de_documents d WHERE d.doc_id = de_divisions.inherited_from "
        "AND d.triage_score IS NOT NULL)").rowcount
    conn.commit()
    return n


def rescore(conn, ref):
    """Put ONE row back in the queue, on a human's say-so."""
    table, key = ref.split(":", 1)
    if table not in SOURCES:
        raise SystemExit("unknown table {0}; one of {1}".format(table, ", ".join(SOURCES)))
    n = conn.execute("UPDATE {0} SET triage_score = NULL, why_it_matters = NULL "
                     "WHERE {1} = ?".format(table, SOURCES[table][0]), (key,)).rowcount
    conn.commit()
    print("de-triage: {0} row(s) re-queued for {1}".format(n, ref))
    return n


def apply(conn, results):
    for res in results:
        table, key = res.id.split(":", 1)
        conn.execute("UPDATE {0} SET triage_score = ?, why_it_matters = ? "
                     "WHERE {1} = ?".format(table, SOURCES[table][0]),
                     (res.score, res.why_it_matters or None, key))
    conn.commit()
    propagate(conn)


def queue_out(conn, path, today, limit, log=print):
    """The newest `limit` pending rows, for a Claude Code session. No spend."""
    propagate(conn)
    queued = pending(conn)
    items = queued[:max(0, limit)]
    return session_queue.queue_out_items(
        path, items, "German monitor judge queue, {0}".format(today), QUEUE_MARKER,
        triage.SYSTEM_PROMPT_DE, PASS, log=log, total=len(queued))


DEFAULT_DB = os.path.join(ROOT, "data", "parl-monitor.db")


def queue_in(conn, path, today, log=print, export=True):
    """Apply a filled-in queue strictly; bank the verdicts as a session's.
    export=False (any store but the real one, e.g. a --db dry run) banks in
    that store only and never rewrites the repo's data/eval/<week>.jsonl."""
    seen = {it.id: it for it in pending(conn)}
    got = session_queue.queue_in_rows(
        conn, path, QUEUE_MARKER, {t: v[0] for t, v in SOURCES.items()}, PASS, "de",
        apply, today, log=log)
    if got and got[0]:
        try:
            results = [r for r in session_queue.read_queue(path, QUEUE_MARKER)[0] if r.id in seen]
            week = (datetime.date.fromisoformat(today) - datetime.timedelta(
                days=datetime.date.fromisoformat(today).weekday())).isoformat()
            evalbank.bank(conn, week, list(seen.values()),
                          [triage.TriageResult(id=r.id, score=r.score, areas=[], why_it_matters=r.why)
                           for r in results],
                          session_queue.SESSION_MODEL, "session", triage.SYSTEM_PROMPT_DE)
            if export:
                evalbank.export(conn, week)
        except Exception as exc:                            # noqa: BLE001
            log("  [gap] de-triage: banking the session verdicts failed: {0}".format(str(exc)[:120]))
    return got


def _arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def main():
    db_path = _arg("--db", DEFAULT_DB)
    conn = db.init_db(db.connect(db_path))
    ensure_columns(conn)
    if "--queue-out" in sys.argv:
        queue_out(conn, _arg("--queue-out"), _arg("--date", datetime.date.today().isoformat()),
                  int(_arg("--limit", 25)))
        conn.close()
        return 0
    if "--queue-in" in sys.argv:
        got = queue_in(conn, _arg("--queue-in"), _arg("--date", datetime.date.today().isoformat()),
                       export=os.path.abspath(db_path) == os.path.abspath(DEFAULT_DB))
        conn.close()
        return 1 if got is None else 0
    if "--rescore" in sys.argv:
        for ref in sys.argv[sys.argv.index("--rescore") + 1:]:
            if ref.startswith("--"):
                break
            rescore(conn, ref)
    carried = propagate(conn)
    if carried:
        print("de-triage: {0} inherited division(s) took their document's score."
              .format(carried))
    limit = LIMIT
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])
    budget_s = BUDGET_S
    if "--budget-seconds" in sys.argv:
        budget_s = float(sys.argv[sys.argv.index("--budget-seconds") + 1])
    queued = pending(conn)
    items = queued[:limit]
    if len(queued) > len(items):
        print("de-triage: {0} row(s) unscored; judging the newest {1} this run, "
              "the rest wait -- disclosed, not silent.".format(len(queued), len(items)))
    if not items:
        print("de-triage: nothing unscored.")
        conn.close()
        return 0
    if not paid_ai.allowed(PASS):
        # PAID AI OFF (16 October 2026): left for the free session judge.
        print(paid_ai.off_line(PASS, len(queued), "row(s)"))
        conn.close()
        return 0
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        secrets_path = os.path.join(ROOT, "config", "secrets.yaml")
        if os.path.exists(secrets_path):
            import yaml
            api_key = (yaml.safe_load(open(secrets_path)) or {}).get("anthropic_api_key")
    today = datetime.date.today().isoformat()
    if not api_key:
        print("de-triage: {0} row(s) unscored and no ANTHROPIC_API_KEY; they "
              "stay unscored rather than stub-scored, because scores are "
              "written once ever.".format(len(items)))
        conn.close()
        return 0

    def score_chunk(chunk):
        for attempt in (1, 2):
            try:
                return triage.score_live(
                    chunk, api_key=api_key, system=triage.SYSTEM_PROMPT_DE,
                    usage_sink=lambda usage, model: spend.record(
                        conn, "de-triage", model, usage, dated=today))
            except Exception as exc:                        # noqa: BLE001
                print("  [gap] triage chunk of {0} attempt {1}: {2}"
                      .format(len(chunk), attempt, exc))
        if len(chunk) == 1:
            print("  [gap] one row still refuses; left for next run: {0}"
                  .format(chunk[0].id))
            return []
        half = len(chunk) // 2
        return score_chunk(chunk[:half]) + score_chunk(chunk[half:])

    results = []
    budget = drain.Budget(budget_s)
    for start in range(0, len(items), SLICE):
        if budget.exhausted():
            print("  " + budget.disclose("triage slices", start // SLICE))
            items = items[:start]      # bank only what was actually judged
            break
        results.extend(score_chunk(items[start:start + SLICE]))
    apply(conn, [r for r in results if r.score is not None])

    # BANK WHAT THE JUDGE SAW AND SAID, exactly as run_weekly.py does for
    # Westminster. Until 24 September 2026 a German verdict existed only as
    # a score on its row: nothing recorded the prompt that produced it, and
    # nothing could be shown to a human to check. The German frame is the
    # LEAST verified of the three -- an AI-drafted taxonomy, read by a
    # matcher built for English, judged by a model briefed in English -- so
    # it is the one that most needs a corpus, and it was the one without.
    #
    # Banking failure records a gap and never stops the run: the scores are
    # already applied above, and losing the edition to protect the corpus
    # would be the wrong way round.
    try:
        week = (datetime.date.fromisoformat(today)
                - datetime.timedelta(days=datetime.date.fromisoformat(
                    today).weekday())).isoformat()
        evalbank.bank(conn, week, items, results, triage.TRIAGE_MODEL,
                      "live", triage.SYSTEM_PROMPT_DE)
        evalbank.export(conn, week)
    except Exception as exc:                                # noqa: BLE001
        print("  [gap] de-triage: banking the verdicts failed: {0}"
              .format(str(exc)[:120]))
        db.record_gap(conn, "de-triage",
                      "judge verdicts not banked: {0}".format(str(exc)[:110]),
                      today)
    print("de-triage: {0} of {1} item(s) scored.".format(len(results), len(items)))
    for res in results[:6]:
        print("  [{0}] {1}".format(res.score, (res.why_it_matters or "")[:96]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
