#!/usr/bin/env python3
"""The country editions' why-lines, written by the FREE session judge.

    tools/session_judge.sh tools/country_whylines.py 60 20     # on the Mac Mini (the editions job)
    python3 tools/country_whylines.py --queue-out /tmp/q.md --limit 20
    python3 tools/country_whylines.py --queue-in /tmp/q.md
    python3 tools/country_whylines.py --pending
    python3 tools/country_whylines.py --show --cc es

Chris, 19 October 2026: the short judge-written lines the UK home and
edition carry, for every country (src/country_whylines.py says what they
are, where they show and the rules a line must pass). This tool finds the
items the country editions show today that have no line yet (or whose text
changed since theirs was written), writes them to a queue a Claude Code
session on the Mini fills in (`--queue-out`; tools/session_judge.sh with
src/country_whylines.PROMPT as SESSION_JUDGE_PROMPT), and reads the file
back STRICTLY, item by item (`--queue-in`): a refused line is logged with
its reason and stays pending, the rest are stored in country_whylines.
There is NO paid path here: no API call, no key read, nothing that could
spend (src/paid_ai.py is not consulted because nothing here could call it).

WHAT IS OFFERED, in this order (the order the edition reads them), across
the fifteen countdown editions (src/edition_judge.EDITION_CCS), Germany and
Canada:
  1. the big dates (src/country_countdown.mark_big);
  2. This week's rows;
  3. the key questions (src/country_countdown.key_questions, Germany's
     Kleine and Große Anfragen), a pq_answers answer where the store holds
     one (the table is read only when present);
  4. Further afield's rows;
  5. the 5CA cards: speeches on our ground from the last SPEECH_DAYS days,
     the ones each edition names (src/chamber_store.MAX_SPEAKERS per debate,
     Germany's first 20, Canada's first 3 per debate).
Within a group, the nearest date (rows) or the newest (questions, speeches)
first. A backlog spreads over weeks; what is not reached shows as before.

The editions read the store as the Mini's runner clone holds it, so this
tool reads the rows the same renderers produce (country_countdown.timeline,
tools/de_monitor.countdown, tools/ca_monitor.agenda_points): an item is
offered exactly when an edition would show it. Writes only country_whylines.
"""

import argparse
import dataclasses
import datetime
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

from src import chamber_store, db, edition_judge  # noqa: E402
from src import countdown as cd  # noqa: E402
from src import country_countdown as ccd  # noqa: E402
from src import country_edition as ce  # noqa: E402
from src import country_whylines as cw  # noqa: E402

LABEL = "country-whylines"
SPEECH_DAYS = 14
MAX_TEXT = 1200
DE_SPEECHES = 20               # the German edition's table shows its first 20
CA_SPEECHES_PER_DEBATE = 3     # tools/ca_monitor.SPEECH_WHYLINES
COUNTRIES = tuple(edition_judge.EDITION_CCS) + ("de", "ca")
ORDER = {"big": 0, "week": 1, "question": 2, "further": 3, "speech": 4}


@dataclasses.dataclass
class Candidate:
    id: str
    cc: str
    kind: str          # row | question | pq | speech
    section: str       # big | week | question | further | speech
    date: str
    facts: list        # [(label, text)], what the queue shows
    sha: str


def _db_path(arg):
    if arg:
        return arg
    name = os.environ.get("PARL_DB") or "parl-monitor.db"
    return name if os.path.isabs(name) else os.path.join(ROOT, "data", name)


def _clip(text, n=MAX_TEXT):
    return ce.clip(ce.clean(text), n) if text else ""


def _areas(areas):
    return ", ".join(ce.AREA_LABELS.get(a, str(a)) for a in areas or [])


def _when(date):
    return "{0} ({1})".format(cd.day_label(date), date) if date else ""


def _table(conn, name):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                             (name,)).fetchone())


def _cols(conn, table):
    return {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}


# --- rows ---------------------------------------------------------------------

def _row_candidate(cc, name, r, section, wl):
    it = r.item or {}
    facts = [("country", "{0}, {1}".format(name, ccd._title(r.where or "") or "where not given")),
             ("when", _when(r.date) or r.when),
             ("title (verbatim, in the source's language)", it.get("title") or r.title),
             ("detail", r.detail),
             ("text", _clip(it.get("body"))),
             ("also", _clip(it.get("extra") or r.extra_md, 300)),
             ("issue", _areas(r.areas))]
    if r.watched:
        facts.append(("watched, because", ce.why_watched(it, wl) or "on the watchlist"))
    if r.context and r.context != r.note:
        facts.append(("last recorded vote", r.context))
    return Candidate(id=edition_judge.item_id(it), cc=cc, kind="row", section=section, date=r.date or "",
                     facts=facts, sha=cw.sha(it.get("title") or r.title, it.get("body"), r.date))


def _sections(rows, today):
    this_week, further = ccd.split(rows, today)
    out = []
    for r in this_week:
        out.append((r, "big" if r.big else "week"))
    for r in further:
        out.append((r, "big" if r.big else "further"))
    return out


def country_rows(conn, cc, today, gaps):
    """The countdown rows an edition shows, as candidates."""
    country = ce.adapter(cc)
    wl = ce.watchlist_of(country)
    if cc == "de":
        import de_monitor
        rows = de_monitor.countdown(conn, today)["rows"]
    else:
        rows = ccd.timeline(conn, country, today, wl)
    conn.row_factory = sqlite3.Row
    # A row the judge scored 0 or 1 shows no line (src/countdown._note, the
    # UK's rule): it is not offered.
    return [_row_candidate(cc, country.name, r, sec, wl) for r, sec in _sections(rows, today)
            if r.item and (r.score is None or r.score >= 2)]


def canada_rows(conn, today):
    import ca_monitor
    week_end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=7)).isoformat()
    out = []
    for row, rec in ca_monitor.agenda_points(conn, today):
        facts = [("country", "Canada, {0}".format(ccd._title(row.where))),
                 ("when", _when(row.date)),
                 ("title (verbatim)", rec["title"]),
                 ("body", rec["body"]),
                 ("detail", row.detail),
                 ("text", _clip(rec["detail"])),
                 ("issue", _areas(row.areas))]
        out.append(Candidate(id=cw.item_key("ca", "agenda", rec["item_id"]), cc="ca", kind="row",
                             section="week" if (row.date or "") <= week_end else "further",
                             date=row.date or "", facts=facts,
                             sha=cw.sha(rec["title"], rec["body"], rec["detail"], row.date)))
    return out


# --- questions ------------------------------------------------------------------

_PQ_ID = ("question_id", "ref", "question_ref", "item_id", "key", "uin")
_PQ_ANSWER = ("answer", "answer_text", "reply", "answer_body")
_PQ_QUESTION = ("question", "question_text", "title", "text", "heading")
_PQ_DATE = ("answered", "answer_date", "answered_on", "date")
_PQ_BY = ("minister", "answered_by", "addressee", "department")


def pq_answer(conn, cc, refs):
    """(ref, {question, answer, answered, by}) for the first of `refs` whose
    answer text the pq_answers table holds (another collector's table,
    branch country-pq-answers; its column names are read, not assumed), or
    None while the table is absent or has no answer for them."""
    if not _table(conn, "pq_answers"):
        return None
    have = _cols(conn, "pq_answers")
    pick = lambda names: next((n for n in names if n in have), None)  # noqa: E731
    idc, ans = pick(_PQ_ID), pick(_PQ_ANSWER)
    if not idc or not ans:
        return None
    q, d, by = pick(_PQ_QUESTION), pick(_PQ_DATE), pick(_PQ_BY)
    sel = ", ".join(c or "NULL" for c in (q, ans, d, by))
    for ref in refs:
        sql = "SELECT {0} FROM pq_answers WHERE {1} = ?".format(sel, idc)
        params = [str(ref)]
        if "cc" in have:
            sql += " AND cc = ?"
            params.append(cc)
        row = conn.execute(sql, params).fetchone()
        if row and ce.clean(row[1]):
            return str(ref), {"question": row[0], "answer": row[1], "answered": row[2], "by": row[3]}
    return None


def _question_texts(conn, cc, refs):
    table = "{0}_questions".format(cc)
    if not _table(conn, table) or "question_id" not in _cols(conn, table):
        return []
    out = []
    for ref in refs:
        r = conn.execute("SELECT * FROM {0} WHERE question_id = ?".format(table), (ref,)).fetchone()
        if r is not None:
            keys = r.keys()
            for col in ("text", "summary"):
                if col in keys and ce.clean(r[col]) and ce.clean(r[col]) not in out:
                    out.append(ce.clean(r[col]))
    return out


def _question_candidate(conn, cc, name, c):
    refs = [str(r) for r in c["refs"]]
    texts = list(c.get("texts") or []) + _question_texts(conn, cc, refs)
    facts = [("country", "{0}, {1}".format(name, ccd._title(c.get("where") or "") or "parliament")),
             ("date", _when(c["date"])),
             ("asked by", ", ".join(x for x in (c.get("asker"), c.get("party")) if x)),
             ("asked of", c.get("addressee")),
             ("answered", c.get("answered") if c.get("answered") not in (None, "", "untracked")
              else "no answer recorded in the store"),
             ("question title(s) (verbatim, in the source's language)", "; ".join(c["titles"])),
             ("text", _clip(" / ".join(texts))),
             ("issue", _areas(c.get("areas")))]
    pq = pq_answer(conn, cc, refs)
    if pq:
        ref, a = pq
        facts += [("the question (verbatim)", _clip(a["question"], 800)),
                  ("the answer (verbatim)", _clip(a["answer"], 1500)),
                  ("answered by", a["by"]), ("answered on", a["answered"])]
        return Candidate(id=cw.item_key(cc, "pq", ref), cc=cc, kind="pq", section="question",
                         date=c["date"] or "", facts=facts,
                         sha=cw.sha(a["question"], a["answer"], a["answered"]))
    return Candidate(id=cw.item_key(cc, "question", refs[0]), cc=cc, kind="question", section="question",
                     date=c["date"] or "", facts=facts,
                     sha=cw.sha("; ".join(c["titles"]), c.get("answered"), " / ".join(texts)))


def country_questions(conn, cc, today):
    country = ce.adapter(cc)
    if cc == "de":
        import de_monitor
        vgs, _ = de_monitor.split_hidden(de_monitor.ours(conn, "de_vorgaenge", "datum"))
        clusters = de_monitor.key_questions(vgs, today)
    elif cc == "ca":
        return []                      # Canada's edition has no key questions block
    else:
        clusters = ccd.key_questions(conn, country, today)
    conn.row_factory = sqlite3.Row
    return [_question_candidate(conn, cc, country.name, c) for c in clusters if c["refs"]]


# --- speeches (the 5CA cards) ------------------------------------------------------

def _speech_candidate(cc, name, sid, date, speaker, party, role, chamber, debate, excerpt, text):
    facts = [("country", "{0}{1}".format(name, ", " + chamber if chamber else "")),
             ("date", _when(date)),
             ("member", ", ".join(x for x in (speaker, party, role) if x)),
             ("debate (verbatim)", debate),
             ("excerpt (verbatim, in the source's language)", _clip(excerpt, 600)),
             ("speech (verbatim, in the source's language)", _clip(text, 1500))]
    return Candidate(id=cw.item_key(cc, "speech", sid), cc=cc, kind="speech", section="speech",
                     date=date or "", facts=facts, sha=cw.sha(sid, excerpt, (text or "")[:4000]))


def country_speeches(conn, cc, today):
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=SPEECH_DAYS)).isoformat()
    name = ce.adapter(cc).name
    out = []
    if cc == "de":
        import de_monitor
        sp, _ = de_monitor.speeches(conn, today)
        for r in sp[:DE_SPEECHES]:
            if (r["date"] or "") < since:
                continue
            out.append(_speech_candidate("de", name, r["speech_id"], r["date"], r["speaker"], r["party"],
                                         r["role"], "Bundestag", None, r["excerpt"], None))
        return out
    if cc == "ca":
        import ca_monitor
        groups = {}
        for r in ca_monitor.speeches_week(conn, since, today):
            k = (r["chamber"] or "commons", r["date"], r["bill_number"] or ce.clean(r["subject"])[:80])
            groups.setdefault(k, []).append(r)
        for (chamber, _d, _s), rs in groups.items():
            for r in rs[:CA_SPEECHES_PER_DEBATE]:
                subject = ce.clean(r["subject"]) + (" ({0})".format(r["bill_number"]) if r["bill_number"] else "")
                out.append(_speech_candidate("ca", "Canada", r["speech_id"], r["date"], r["speaker"], r["party"],
                                             None, "Senate" if chamber == "senate" else "House of Commons",
                                             subject, None, r["text"]))
        return out
    if "speeches" not in chamber_store.COUNTRIES.get(cc, ()) or not _table(conn, cc + "_speeches"):
        return []
    groups = {}
    for r in conn.execute("SELECT * FROM {0}_speeches WHERE date >= ? AND date <= ? "
                          "ORDER BY date, speech_id".format(cc), (since, today)):
        if not ce.areas_of(r["areas"]):
            continue
        groups.setdefault((r["chamber"] or "", r["debate_id"] or r["debate"] or r["doc_id"]), []).append(r)
    for (chamber, _d), rs in groups.items():
        for r in rs[:chamber_store.MAX_SPEAKERS]:
            out.append(_speech_candidate(cc, name, r["speech_id"], r["date"], r["speaker"], r["party"],
                                         r["role"], chamber, r["debate"], r["excerpt"], r["text"]))
    return out


# --- the queue ------------------------------------------------------------------

def candidates(conn, today, ccs=None, log=print):
    """Every item the editions show today, in queue order. A country whose
    rows cannot be read is a [gap] line; the others stand."""
    out = []
    for cc in ccs or COUNTRIES:
        for what, fn in (("rows", lambda: canada_rows(conn, today) if cc == "ca"
                          else country_rows(conn, cc, today, None)),
                         ("key questions", lambda: country_questions(conn, cc, today)),
                         ("speeches", lambda: country_speeches(conn, cc, today))):
            try:
                out += fn()
            except Exception as exc:                       # noqa: BLE001 - one country never stops the rest
                log("  [gap] {0}: {1}: {2} not read ({3}: {4})".format(LABEL, cc, what, type(exc).__name__, exc))
            finally:
                conn.row_factory = sqlite3.Row
    seen, uniq = set(), []
    for c in out:
        if c.id in seen:
            continue
        seen.add(c.id)
        uniq.append(c)

    def key(c):
        newest_first = c.section in ("question", "speech")
        d = c.date or "9999"
        return (ORDER[c.section], "" if newest_first else d,
                "".join(chr(0x10FFFF - ord(ch)) for ch in d) if newest_first else "", c.cc, c.id)
    return sorted(uniq, key=key)


def pending(conn, today, ccs=None, log=print):
    """The candidates with no line, or whose text changed since their line."""
    done = cw.stored(conn)
    return [c for c in candidates(conn, today, ccs, log) if done.get(c.id, "\0") != c.sha]


def queue_out(conn, path, today, limit, ccs=None, log=print):
    todo = pending(conn, today, ccs, log)
    chosen = todo[:max(0, limit)]
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(cw.queue_text(today, chosen))
    kinds = {}
    for c in chosen:
        kinds[c.kind] = kinds.get(c.kind, 0) + 1
    log("{0}: session queue: {1} item(s) written to {2} ({3}); {4} pending in all.".format(
        LABEL, len(chosen), path, ", ".join("{0} {1}".format(v, k) for k, v in sorted(kinds.items())) or "none",
        len(todo)))
    return len(chosen)


def queue_in(conn, path, today, ccs=None, log=print):
    got = cw.read_queue(path)
    if got is None:
        log("  [gap] session queue {0} refused: not this judge's queue: marker {1!r} missing".format(
            path, cw.QUEUE_MARKER))
        return None
    answers, refused, blank = got
    todo = {c.id: c for c in pending(conn, today, ccs, log)}
    good, more = cw.vet(answers, todo)
    refused = refused + more
    cw.save(conn, good, today)
    for iid, why in refused:
        log("  [gap] queue item refused: {0}: {1}".format(iid, why))
    unclear = sum(1 for g in good if not g[3])
    log("{0}: session queue: {1} item(s) scored, {2} refused, {3} left blank (they stay pending "
        "for the next run); {4} UNCLEAR.".format(LABEL, len(good), len(refused), len(blank), unclear))
    return len(good), len(refused), len(blank)


def show(conn, ccs=None, limit=None):
    if not cw._exists(conn):
        print("{0}: no lines yet (the {1} table is absent)".format(LABEL, cw.TABLE))
        return
    sql = "SELECT item, cc, kind, line, written_at FROM {0}".format(cw.TABLE)
    params = []
    if ccs:
        sql += " WHERE cc IN ({0})".format(",".join("?" * len(ccs)))
        params = list(ccs)
    sql += " ORDER BY cc, kind, item"
    if limit:
        sql += " LIMIT {0}".format(int(limit))
    for r in conn.execute(sql, params):
        print("{0} [{1}] {2}\n    {3}".format(r[1], r[2], r[0], r[3] or "(UNCLEAR)"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--cc", action="append", help="only this country (repeatable)")
    q = ap.add_mutually_exclusive_group(required=True)
    q.add_argument("--queue-out", metavar="PATH")
    q.add_argument("--queue-in", metavar="PATH")
    q.add_argument("--pending", action="store_true")
    q.add_argument("--show", action="store_true", help="print the stored lines")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(_db_path(args.db)))
    ccs = tuple(args.cc) if args.cc else None
    try:
        if args.show:
            show(conn, ccs)
            return 0
        if args.pending:
            todo = pending(conn, args.date, ccs)
            counts = {}
            for c in todo:
                counts.setdefault(c.cc, {}).setdefault(c.kind, 0)
                counts[c.cc][c.kind] += 1
            print("{0}: {1} item(s) pending on {2}".format(LABEL, len(todo), args.date))
            for cc in sorted(counts):
                print("  {0}: {1}".format(cc, ", ".join("{0} {1}".format(v, k)
                                                         for k, v in sorted(counts[cc].items()))))
            return 0
        if args.queue_out:
            queue_out(conn, args.queue_out, args.date, args.limit, ccs)
            return 0
        return 1 if queue_in(conn, args.queue_in, args.date, ccs) is None else 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
