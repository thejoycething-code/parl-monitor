"""A second reading of the judge's stored YES/NO vote verdicts (22 December 2026).

WHY. The Opus 5.6 pilot (branch claude/project-thread-r529d1, pilot-opus56/)
re-judged 80 stored YES/NO verdicts that Haiku made in October to December
2026: claude-opus-5-6 agreed on 58, called 19 UNCLEAR (a procedural step,
an amendment read as if it were the bill) and reversed 3. A fresh
claude-haiku-5-5 pass dropped 21 of the 80 to UNCLEAR but missed all three
reversals. So the re-check runs in two passes, both on the plan allowance
through tools/session_judge.sh:

  1. FIRST READING (cheap model, CLAUDE_MODEL=haiku). Every stored judge
     YES/NO is offered again. An answer that matches the stored side marks
     the verdict CONFIRMED; any other answer marks it DISPUTED. The stored
     verdict is not changed in this pass.
  2. REFEREE (CLAUDE_MODEL=claude-opus-5-6). Only the DISPUTED votes are
     offered. Its answer replaces the stored verdict through
     vote_verdicts.queue_in, the same strict reader as the daily judge.
     The old verdict stays in this table, so `undo` puts it back.

Nothing here touches a rule verdict, a signed reading or an UNCLEAR: only
basis='judge' rows with a side. A vote whose verdict changes later (text
arrives, the daily judge answers again) keeps its recheck row as history;
the referee pass only offers votes still disputed.
"""

from __future__ import annotations

import sqlite3

from src import vote_verdicts as vv

TABLE = "vote_verdicts_recheck"
SCHEMA_SQL = """CREATE TABLE IF NOT EXISTS vote_verdicts_recheck (
  cc TEXT NOT NULL,
  division_key TEXT NOT NULL,
  old_side TEXT, old_confidence TEXT, old_area INTEGER, old_reason TEXT,
  old_rule TEXT, old_positions_version TEXT, old_made_on TEXT, old_inputs_hash TEXT,
  first_model TEXT, first_side TEXT, first_why TEXT, first_on TEXT,
  status TEXT NOT NULL,              -- 'confirmed' | 'disputed' | 'refereed' | 'undone'
  referee_model TEXT, final_side TEXT, refereed_on TEXT,
  PRIMARY KEY (cc, division_key)
)"""
OLD = ("with_us_side", "confidence", "position_area", "reason", "rule", "positions_version",
       "made_on", "inputs_hash")


def ensure_table(conn):
    vv.ensure_table(conn)
    conn.execute(SCHEMA_SQL)


def candidates(conn, ccs=None):
    """{(cc, key)} of stored judge YES/NO verdicts with no recheck row yet."""
    ensure_table(conn)
    sql = ("SELECT v.cc, v.division_key FROM vote_verdicts v LEFT JOIN {0} r "
           "ON r.cc=v.cc AND r.division_key=v.division_key "
           "WHERE v.basis='judge' AND v.with_us_side IS NOT NULL AND r.cc IS NULL").format(TABLE)
    return {(cc, str(k)) for cc, k in conn.execute(sql) if not ccs or cc in ccs}


def disputed(conn, ccs=None):
    ensure_table(conn)
    return {(cc, str(k)) for cc, k in conn.execute(
        "SELECT cc, division_key FROM {0} WHERE status='disputed'".format(TABLE))
        if not ccs or cc in ccs}


def _verdict(conn, cc, key):
    r = conn.execute("SELECT {0} FROM vote_verdicts WHERE cc=? AND division_key=?".format(
        ", ".join(OLD + ("basis",))), (cc, key)).fetchone()
    return dict(zip(OLD + ("basis",), tuple(r))) if r else None


def record_first(conn, path, model, today, log=print):
    """Pass 1: store a filled queue's answers as first readings. Returns
    (confirmed, disputed, skipped) counts, or None for a file that is not a
    vote-verdict queue."""
    ensure_table(conn)
    members = {}
    got = vv.read_queue(path, members)
    if got is None:
        log("  [gap] recheck: {0} is not a vote-verdict queue or answers file".format(path))
        return None
    answers, refused, blank = got
    want = candidates(conn)
    ok = bad = skip = 0
    for iid, (side, _conf, _area, why) in answers.items():
        cc, lead, _others, _h = vv.parse_id(iid) or (None, None, None, None)
        if cc is None:
            skip += 1
            continue
        for key in members.get(iid) or [lead]:
            if (cc, key) not in want:
                skip += 1
                continue
            old = _verdict(conn, cc, key)
            status = "confirmed" if side == old["with_us_side"] else "disputed"
            conn.execute(
                "INSERT INTO {0} (cc, division_key, old_side, old_confidence, old_area, old_reason, "
                "old_rule, old_positions_version, old_made_on, old_inputs_hash, first_model, "
                "first_side, first_why, first_on, status) VALUES ({1})".format(TABLE, ",".join("?" * 15)),
                (cc, key) + tuple(old[c] for c in OLD) +
                (model, side or "unclear", vv.clip(why, vv.MAX_REASON), today, status))
            if status == "confirmed":
                ok += 1
            else:
                bad += 1
    conn.commit()
    for iid, why in refused:
        log("  [gap] recheck item refused: {0}: {1}".format(iid, why))
    log("vote-verdicts recheck (first reading, {0}): {1} confirmed, {2} disputed, {3} skipped, "
        "{4} refused, {5} blank.".format(model, ok, bad, skip, len(refused), len(blank)))
    return ok, bad, skip


def referee_in(conn, path, model, today, log=print):
    """Pass 2: apply the referee's filled queue to the disputed votes through
    vote_verdicts.queue_in; mark each vote whose verdict it wrote."""
    ensure_table(conn)
    todo = disputed(conn)
    before = {k: _verdict(conn, *k) for k in todo}
    got = vv.queue_in(conn, path, today, log=log, only=todo)
    if got is None:
        return None
    n = 0
    for (cc, key), old in before.items():
        now = _verdict(conn, cc, key)
        if now and old and (now["reason"], now["made_on"]) != (old["reason"], old["made_on"]):
            conn.execute("UPDATE {0} SET status='refereed', referee_model=?, final_side=?, refereed_on=? "
                         "WHERE cc=? AND division_key=?".format(TABLE),
                         (model, now["with_us_side"] or "unclear", today, cc, key))
            n += 1
    conn.commit()
    log("vote-verdicts recheck (referee, {0}): {1} verdict(s) replaced.".format(model, n))
    return n


def undo(conn, ccs=None, log=print):
    """Put back every verdict the referee replaced (status 'refereed')."""
    ensure_table(conn)
    rows = conn.execute("SELECT cc, division_key, {0} FROM {1} WHERE status='refereed'".format(
        ", ".join("old_" + c for c in ("side", "confidence", "area", "reason", "rule",
                                       "positions_version", "made_on", "inputs_hash")), TABLE)).fetchall()
    n = 0
    for r in rows:
        cc, key = r[0], r[1]
        if ccs and cc not in ccs:
            continue
        side, conf, area, reason, rule, version, made, h = tuple(r[2:])
        conn.execute("INSERT OR REPLACE INTO vote_verdicts (cc, division_key, with_us_side, basis, "
                     "confidence, position_area, reason, rule, positions_version, status, made_on, "
                     "inputs_hash) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                     (cc, key, side, "judge", conf, area, reason, rule, version, vv.AUTOMATIC, made, h))
        conn.execute("UPDATE {0} SET status='undone' WHERE cc=? AND division_key=?".format(TABLE), (cc, key))
        n += 1
    conn.commit()
    log("vote-verdicts recheck: {0} verdict(s) put back.".format(n))
    return n


def counts(conn):
    ensure_table(conn)
    out = {s: n for s, n in conn.execute("SELECT status, count(*) FROM {0} GROUP BY status".format(TABLE))}
    out["waiting"] = len(candidates(conn))
    return out
