"""The government's answer to a country's parliamentary question (19 October 2026).

The UK edition has always had the minister's answer beside a written
question: the question's full text and the answer from the Written Questions
API (tools/backfill_pq_text.py), the deep link (pq_link,
tools/backfill_pq_links.py), the member who asked, and in the edition one
short entry with the answer's key line (src/digest.py, docs/pq-mockups.html).
The country editions had titles only: src/chamber_store.py keeps a question's
title (sometimes the source's summary) and, at most, whether it was
answered; Austria, Switzerland, Slovakia and Germany keep their questions in
their own item tables, by title. A Dutch question titled "Het bericht dat
..." told the edition nothing of what was asked, and nothing of what the
minister said back.

This module is the country-neutral half, built the way src/amendtext.py is:
the store cache, the match, the gate, the apply step, the fail-loud gap and
the edition's line. Each country has a reader (src/pq_answers_<cc>.py) that
knows its own source and identifiers:

    reader.candidates(conn)   -> the country's questions ON OUR GROUND by the
                                 existing tagging (dicts with `key`, `date`,
                                 `title`, `areas` at least), any order (the
                                 run sorts them newest first)
    reader.fetch(row)         -> Answer (below): the question's text, the
                                 answer's text or 'unanswered' (with the due
                                 date where the source publishes one), the
                                 answering ministry, the answer date and the
                                 asker, linked to the country's member table
    reader.taxonomy()         -> ([Taxonomy], watchlist, mask function)
    reader.apply(conn, row, result)  (optional; default: the question row's
                                 areas / matched_terms / tier columns)

`key` is the key the country edition gives the question's item (the item's
`key`), so the edition finds the answer without a mapping of its own.

ONLY QUESTIONS ALREADY ON OUR GROUND are read: the collector's tagging (the
title, the subject index) decides which questions matter, as it did; this
module reads more of those. A question is linked to its answer ONLY by the
source's own identifiers (a zaaknummer, an interpellation number, a
Drucksache number); never by guessing from a title.

THE RE-TAG: QUESTION AND ANSWER, GATED AS AMENDMENT TEXT IS. The taxonomy runs
over the question's full text and the answer's, each on its own
(src/amendtext.match), and only src/amendtext.gated() places areas on the
question row: an area whose own TIER-1 term is in the question's PURPOSE (its
title and the opening of its text: what the member asked). The answer is a
text with no purpose of its own, so it can never open the ledger: a health
minister's reply listing "abortion, contraception and IVF" among the services
a clinic offers adds nothing to the question it answers. What the answer
matched beyond the question is kept in answer_areas, for review only, as
Northern Ireland keeps it (src/ni_answers.py: a minister's words are not the
asker's position). The apply is a union and never removes an area the
collector set; it is re-run every week from this cache with no network,
after the collector's upsert or --reclassify has recomputed the row from its
title (as src/amendtext.py's is).

FULL TEXT, READ WITHIN A TIME BUDGET, NEWEST FIRST. Answers can run to many
pages (a German Kleine Anfrage's Antwort is a Drucksache of twenty), so the
texts are stored whole (TEXT_CHARS is a guard against a runaway document,
not a summary), the run reads newest first, and a budget or a --limit
leaves the rest for next week, said in the log. An answered question is read
once (a reader version change reads it again); an unanswered one is looked
at again after RECHECK_DAYS, so its answer is picked up when it is given.

FAIL LOUD. A question whose answer cannot be read is "could not read the
answer (<reason>)" in the gaps table and the log, never "unanswered".
Failures are not cached; the last good read stands.

IN THE EDITION (src/country_edition.gather, kind "question"): the question
keeps its one entry; annotate() adds one line under it: who answered and
when, and the answer's KEY LINE, one sentence verbatim in the source's
language (the sentence carrying a decline where the language has the
patterns, else the sentence carrying one of the question's own matched
terms, else the first substantive sentence), at most KEY_LINE_CHARS. Never
the answer itself (CLAUDE.md: takeaway line and link only). An unanswered
question says so, with its due date where the source gives one.

Writes pq_answers, the question rows' areas/matched_terms/tier (union only)
and gaps. ONE WRITER AT A TIME on the store: tools/pq_answers.py runs from a
country's weekly after its collector, never beside a Mini job.
"""

from __future__ import annotations

import datetime
import json
import re
import time
from dataclasses import dataclass, field

from src import amendtext

SOURCE = "question and answer text"
TEXT_CHARS = 400000          # one stored text, at most: a runaway guard, not a summary
MATCH_CHARS = 60000          # what the taxonomy reads of one text (its opening)
PURPOSE_CHARS = 1500         # the question's purpose: its title and its text's opening
KEY_LINE_CHARS = 240
RECHECK_DAYS = 6             # an unanswered question is looked at again after this
MAX_GAP_ROWS = 25

STATUSES = ("answered", "unanswered", "partial", "withdrawn")


@dataclass
class Answer:
    """One question as read from its source. status: answered | unanswered |
    partial (several ministries asked, some have answered) | withdrawn |
    unreadable (with `reason`) | none (the source has nothing for it)."""
    status: str
    question_text: str = None
    answer_text: str = None
    answered: str = None          # ISO date of the (latest) answer
    due: str = None               # ISO date the answer is due, where published
    ministry: str = None          # the answering ministry or office, as printed
    answered_by: str = None       # the minister who signed, as printed
    asker: str = None             # as printed; several joined by '; '
    asker_id: str = None          # the country member table's own id
    url: str = None               # the answer's page or document (else the question's)
    refs: list = field(default_factory=list)   # the source's identifiers read
    language: str = None          # 'nl', 'de', 'fr', ... (the key line's language)
    reason: str = None
    cached: bool = False
    asker_linked: int = None
    key_line: str = None

    @property
    def gap(self):
        if self.status != "unreadable":
            return None
        return "could not read the answer ({0})".format(self.reason or "no reason given")


def unreadable(reason, refs=None):
    return Answer("unreadable", refs=list(refs or []), reason=amendtext.scrub(reason)[:300])


# The table, pq_answers, is declared in src/db.py (SCHEMA, TABLES), as every store's is.


def today_iso():
    return datetime.date.today().isoformat()


def _cap(text):
    text = (text or "").strip()
    return text[:TEXT_CHARS] or None


def _jl(raw):
    try:
        val = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return []
    return val if isinstance(val, list) else []


# -- store ----------------------------------------------------------------------------

def cached(conn, cc, key):
    """(Answer, checked_at, reader_version) as stored, or (None, None, None)."""
    try:
        r = conn.execute("SELECT * FROM pq_answers WHERE cc=? AND question_key=?",
                         (cc, str(key))).fetchone()
    except Exception:                                   # noqa: BLE001 - pre-migration store
        return None, None, None
    if not r:
        return None, None, None
    r = dict(r) if not isinstance(r, dict) else r
    a = Answer(r["status"], question_text=r["question_text"], answer_text=r["answer_text"],
               answered=r["answered"], due=r["due"], ministry=r["ministry"],
               answered_by=r["answered_by"], asker=r["asker"], asker_id=r["asker_id"],
               url=r["url"], refs=_jl(r["refs"]), language=r["language"], cached=True,
               asker_linked=r["asker_linked"], key_line=r["key_line"])
    return a, r["checked_at"] or r["fetched_at"], r["reader_version"]


def store(conn, cc, key, a, today=None, version=None):
    """Write one read. An unreadable read is never stored (the last good one stands)."""
    if a.status in ("unreadable", "none"):
        return
    today = today or today_iso()
    conn.execute(
        "INSERT INTO pq_answers (cc, question_key, status, question_text, answer_text, answered, "
        "due, ministry, answered_by, asker, asker_id, asker_linked, url, refs, language, "
        "fetched_at, checked_at, reader_version) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(cc, question_key) DO UPDATE SET status=excluded.status, "
        "question_text=COALESCE(excluded.question_text, pq_answers.question_text), "
        "answer_text=COALESCE(excluded.answer_text, pq_answers.answer_text), "
        "answered=COALESCE(excluded.answered, pq_answers.answered), due=excluded.due, "
        "ministry=COALESCE(excluded.ministry, pq_answers.ministry), "
        "answered_by=COALESCE(excluded.answered_by, pq_answers.answered_by), "
        "asker=COALESCE(excluded.asker, pq_answers.asker), "
        "asker_id=COALESCE(excluded.asker_id, pq_answers.asker_id), "
        "asker_linked=excluded.asker_linked, url=COALESCE(excluded.url, pq_answers.url), "
        "refs=excluded.refs, language=excluded.language, fetched_at=excluded.fetched_at, "
        "checked_at=excluded.checked_at, reader_version=excluded.reader_version",
        (cc, str(key), a.status, _cap(a.question_text), _cap(a.answer_text), a.answered, a.due,
         a.ministry, a.answered_by, a.asker, None if a.asker_id is None else str(a.asker_id),
         a.asker_linked, a.url, json.dumps(a.refs or [], ensure_ascii=False), a.language,
         today, today, None if version is None else str(version)))


def touch(conn, cc, key, today=None):
    """An unanswered question asked again and still unanswered."""
    conn.execute("UPDATE pq_answers SET checked_at=? WHERE cc=? AND question_key=?",
                 (today or today_iso(), cc, str(key)))


def save_match(conn, cc, key, gated_result, answer_only, key_line):
    areas, terms, tier = ([], [], None) if gated_result is None else (
        gated_result.issue_areas, gated_result.matched_terms, gated_result.tier)
    a_areas, a_terms = answer_only
    conn.execute(
        "UPDATE pq_answers SET areas=?, matched_terms=?, tier=?, answer_areas=?, answer_terms=?, "
        "key_line=? WHERE cc=? AND question_key=?",
        (json.dumps(sorted(areas)), json.dumps(terms, ensure_ascii=False), tier,
         json.dumps(sorted(a_areas)), json.dumps(a_terms, ensure_ascii=False), key_line,
         cc, str(key)))


def link_asker(conn, reader, a):
    """1 when the asker's id is in the country's member table, 0 when not, None
    when the reader keeps no member table or the source names no id."""
    table, col = getattr(reader, "member_table", None), getattr(reader, "member_key", None)
    if not table or not col or a.asker_id in (None, ""):
        return None
    try:
        hit = conn.execute("SELECT 1 FROM {0} WHERE {1}=? LIMIT 1".format(table, col),
                           (a.asker_id,)).fetchone()
        if hit is None and str(a.asker_id).isdigit():
            hit = conn.execute("SELECT 1 FROM {0} WHERE {1}=? LIMIT 1".format(table, col),
                               (int(a.asker_id),)).fetchone()
    except Exception:                                   # noqa: BLE001 - table not in this store
        return None
    return 1 if hit else 0


# -- match and gate -------------------------------------------------------------------

def lookup(row, a):
    """The amendtext Lookup the gate reads: the question (its purpose: the
    title and the opening of the text) and the answer (no purpose: it can
    never open the ledger)."""
    q = " \n ".join(x for x in ((row.get("title") or "").strip(), (a.question_text or "").strip())
                    if x)
    texts = [{"label": "question", "kind": "question", "source_id": str(row["key"]),
              "url": a.url, "purpose": q[:PURPOSE_CHARS], "text": q[:MATCH_CHARS]}]
    if a.answer_text:
        texts.append({"label": "answer", "kind": "answer", "source_id": str(row["key"]),
                      "url": a.url, "purpose": "", "text": a.answer_text[:MATCH_CHARS]})
    return amendtext.Lookup("ok", refs=list(a.refs or []), texts=texts)


def match(row, a, taxes, wl, mask=None):
    """(gated FilterResult or None, (answer-only areas, terms), question terms).

    Every taxonomy the country reads (Switzerland and Belgium have two) is run;
    the gated areas are the union."""
    from src import filter as filt
    lk = lookup(row, a)
    areas, terms = set(), []
    q_areas, q_terms, a_areas, a_terms = set(), [], set(), []
    for tax in taxes:
        result, labels = amendtext.match(lk, tax, wl, mask)
        if not labels:
            continue
        g = amendtext.gated(lk, labels, tax, wl, mask, result)
        if g is not None:
            areas.update(g.issue_areas)
            terms += [t for t in g.matched_terms if t not in terms]
        # What each text matched on its own: the answer's beyond the question's
        # is review only.
        for t in lk.texts:
            body = (mask or (lambda s: s))(t["text"])
            r = filt.filter_item(tax, wl, body, title="")
            if not r.matched():
                continue
            if t["label"] == "question":
                q_areas.update(r.issue_areas)
                q_terms += [x for x in r.matched_terms if x not in q_terms]
            else:
                a_areas.update(r.issue_areas)
                a_terms += [x for x in r.matched_terms if x not in a_terms]
    gated = filt.FilterResult(matched_terms=terms, issue_areas=sorted(areas), tier=1) if areas else None
    only = sorted(a_areas - q_areas - areas)
    return gated, (only, [t for t in a_terms if t not in q_terms]), q_terms


# -- the key line ---------------------------------------------------------------------

_SENTENCE = re.compile(r"(?<=[.!?;])(?<!\bNo\.)(?<!\bnr\.)(?<!\bNr\.)(?<!\bart\.)(?<!\bArt\.)"
                       r"(?<!\bok\.)(?<!\bww\.)(?<!\btj\.)(?<!\bpoz\.)(?<!\bzm\.)(?<!\br\.)"
                       r"(?<!\b\d\.)(?<!\b\d\d\.)"
                       r"\s+(?=[\"'„“‘«(]?[A-ZÀ-ÖØ-ÞĀ-Ž0-9])")
# Openers that carry nothing, in the languages the readers bring: a numbered
# question repeated, the formal "answer" heading, thanks, the letter's address.
OPENERS = re.compile(
    r"^(?:\(?\d{1,3}[.)]\s*$|antwoord\b|answer\b|reply\b|réponse\b|antwort\b|odpowied|resposta\b|"
    r"odgovor\b|odpoveď\b|"
    r"i (?:wish to )?thank|thank you|dank u|danke|je remercie|merci|"
    r"sehr geehrte|geachte|madame|monsieur|szanown|exm[oa]\b|"
    r"namens der bundesregierung|im namen der bundesregierung|"
    r"vorbemerkung der bundesregierung\s*$|"
    r"i propose to take|i am taking questions?|zu(?:r)? (?:den )?fragen? \d|"
    r"cumprimentando-o|apresento-lhe|na sequ[eê]ncia d|em resposta [àa]|encarrega-me|em aten[çc][ãa]o ao|"
    # The Polish reply's own opener, "Odpowiadając na interpelację nr 19650 Poseł
    # ... w sprawie ...", restates the question (22 October 2026).
    r"odpowiadaj[ąa]c na (?:interpelacj|zapytani))",
    re.I)
MIN_SENTENCE = 35


def _asked(s):
    """A question reprinted in the answer (German and Austrian answers repeat
    each question before replying; a bullet is a reprinted list item): never
    the key line."""
    return s.lstrip().startswith("•") or s.rstrip(" )\"'“”»").endswith("?")


def sentences(text):
    flat = " ".join((text or "").split())
    return [s.strip() for s in _SENTENCE.split(flat) if s.strip()] if flat else []


def _fold(text):
    from src import filter as filt
    return filt._fold(text or "").lower()


def key_line(answer_text, terms=(), language=None, limit=KEY_LINE_CHARS):
    """ONE sentence of the answer, verbatim, at most `limit` characters.

    English answers first try Northern Ireland's decline shapes (data not
    held, no plans, in due course: src/ni_answers.py), the sentence a
    campaigner would cite. Then the first sentence carrying one of the
    question's own matched terms; then the first substantive sentence (not
    a heading, an address or thanks). '' when there is no answer."""
    sents = sentences(answer_text)
    if not sents:
        return ""
    chosen = None
    if (language or "").startswith("en"):
        from src import ni_answers
        name = ni_answers.shape(" ".join(sents))
        if name:
            chosen = ni_answers.quote(" ".join(sents), name, limit=10 ** 6)
    if not chosen and terms:
        stems = [_fold(str(t)).replace("*", "").strip() for t in terms]
        stems = [s for s in stems if len(s) >= 3]
        for s in sents:
            f = _fold(s)
            if any(st in f for st in stems) and not OPENERS.match(s) and not _asked(s):
                chosen = s
                break
    if not chosen:
        for s in sents:
            if len(s) >= MIN_SENTENCE and not OPENERS.match(s) and not _asked(s):
                chosen = s
                break
    chosen = (chosen or sents[0]).strip()
    if len(chosen) > limit:
        chosen = chosen[:limit - 3].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    return chosen


# -- the run --------------------------------------------------------------------------

@dataclass
class Outcome:
    key: str
    date: str
    title: str
    status: str                 # answered | unanswered | partial | withdrawn | unreadable | skipped | none
    cached: bool = False
    fetched: bool = False
    asker: str = None
    asker_linked: int = None
    ministry: str = None
    answered: str = None
    due: str = None
    q_chars: int = 0
    a_chars: int = 0
    before: list = field(default_factory=list)
    applied: list = field(default_factory=list)
    applied_terms: list = field(default_factory=list)
    answer_only: list = field(default_factory=list)
    changed: bool = False
    key_line: str = None
    gap: str = None
    url: str = None


def _due_for_recheck(checked, today, days=RECHECK_DAYS):
    try:
        return (datetime.date.fromisoformat(today) -
                datetime.date.fromisoformat(str(checked)[:10])).days >= days
    except (TypeError, ValueError):
        return True


def process(conn, reader, row, a, taxes, wl, mask, apply=True, today=None, write=True):
    """Store one read and run the gate over it; returns the Outcome. Used by
    run() and by a collector that already holds the text (Ireland's weekly
    reads the answers with the questions)."""
    today = today or today_iso()
    key = str(row["key"])
    o = Outcome(key, row.get("date"), row.get("title"), a.status, cached=a.cached,
                before=amendtext._json_list(row.get("areas")))
    if a.status == "unreadable":
        o.gap = a.gap
        return o
    if a.status == "none":
        return o
    if not a.cached and write:
        a.asker_linked = link_asker(conn, reader, a)
        store(conn, reader.cc, key, a, today, reader.version)
    g, only, q_terms = match(row, a, taxes, wl, mask)
    line = key_line(a.answer_text, q_terms or ((g.matched_terms if g else None) or []),
                    a.language) if a.answer_text else ""
    if write:
        save_match(conn, reader.cc, key, g, only, line or None)
    o.asker, o.asker_linked, o.ministry = a.asker, a.asker_linked, a.ministry
    o.answered, o.due, o.url = a.answered, a.due, a.url
    o.q_chars, o.a_chars = len(a.question_text or ""), len(a.answer_text or "")
    o.answer_only, o.key_line = list(only[0]), line or None
    if g is not None:
        o.applied, o.applied_terms = list(g.issue_areas), list(g.matched_terms)
        if apply and write:
            o.changed = bool(reader.apply(conn, row, g))
    return o


def run(conn, reader, budget_seconds=None, limit=None, apply=True, record_gaps=True, log=print,
        clock=time.monotonic, today=None, offline=False):
    """Read, match, gate and apply every candidate question. Returns [Outcome].

    Newest first. Cached reads are re-matched and re-applied with no network;
    new questions, and unanswered ones due a re-check, are fetched while the
    budget lasts and `limit` allows. Never raises on a source failure."""
    from src import db
    today = today or today_iso()
    start = clock()
    taxes, wl, mask = reader.taxonomy()
    rows = sorted(reader.candidates(conn), key=lambda r: (r.get("date") or "", str(r["key"])),
                  reverse=True)
    out, gaps, fetched = [], [], 0
    # A DAILY SWEEP READS NEW QUESTIONS ONLY (21 December 2026): re-checks of
    # unanswered ones wait for the country's weekly. Each re-check is due every
    # RECHECK_DAYS anyway and the editions are weekly, while France's daily
    # re-checks pulled its 50 MB question dump every day (12 minutes). Stored
    # answers are still re-applied every run, after the collector's upsert.
    from src import sweep
    daily = sweep.daily()
    for row in rows:
        key = str(row["key"])
        a, checked, version = cached(conn, reader.cc, key)
        due = (a is not None and not daily and _due_for_recheck(checked, today)
               and reader.recheck(row))
        stale = a is not None and (str(version) != str(reader.version) or (
            a.status in ("unanswered", "partial") and due) or (
            a.status == "answered" and not a.answer_text and due))
        if a is None or stale:
            over = budget_seconds is not None and clock() - start > budget_seconds
            if offline or over or (limit is not None and fetched >= limit):
                if a is None:
                    out.append(Outcome(key, row.get("date"), row.get("title"), "skipped"))
                    continue
            else:
                fetched += 1
                try:
                    got = reader.fetch(row)
                except Exception as exc:                # noqa: BLE001 - fail loud, never fatal
                    got = unreadable("{0}: {1}".format(type(exc).__name__, str(exc)[:160]))
                if got.status == "unreadable" and a is not None:
                    o = process(conn, reader, row, a, taxes, wl, mask, apply and not offline, today, not offline)
                    o.gap = got.gap
                    gaps.append("{0} {1} ({2}): {3}".format(reader.cc.upper(), key,
                                                            row.get("date") or "?", got.gap))
                    out.append(o)
                    continue
                a = got
        o = process(conn, reader, row, a, taxes, wl, mask, apply and not offline, today, not offline)
        o.fetched = not a.cached
        if o.fetched:
            conn.commit()     # never hold the store's write lock across the next fetch
        if o.gap:
            gaps.append("{0} {1} ({2}): {3}".format(reader.cc.upper(), key, row.get("date") or "?",
                                                    o.gap))
        out.append(o)
    if not offline:
        conn.commit()
    if record_gaps and gaps:
        feed = "{0}-pq-answers".format(reader.cc)
        for g in gaps[:MAX_GAP_ROWS]:
            db.record_gap(conn, feed, g)
        if len(gaps) > MAX_GAP_ROWS:
            db.record_gap(conn, feed, "{0} more question(s) whose answer could not be read "
                                      "(tools/pq_answers.py --cc {1} --report lists them)".format(
                                          len(gaps) - MAX_GAP_ROWS, reader.cc))
    skipped = sum(1 for o in out if o.status == "skipped")
    if skipped:
        log("  {0}: {1} question(s) left for the next run (budget/limit), newest read first".format(
            reader.cc.upper(), skipped))
    return out


class Reader:
    """Base for a country reader; see the module docstring."""

    cc = None
    version = "1"         # bump when the link or the text rule changes: stored reads are redone
    table = None          # the question table
    key_col = None        # its key column (the edition item's key)
    areas_col, terms_col, tier_col = "areas", "matched_terms", "tier"
    member_table = None   # the country's member table, and the column asker_id joins
    member_key = None
    language = None

    def taxonomy(self):
        from src import chamber_store as cs
        return cs.load_taxonomies(self.cc), cs.empty_watchlist(), None

    def candidates(self, conn):
        raise NotImplementedError

    def recheck(self, row):
        """Whether an unanswered question may still change. False for a closed
        term whose source is frozen, so a run never re-downloads it to learn
        nothing (20 December 2026)."""
        return True

    def permanent(self, outcome):
        """Whether a gap is the source's own, for good (23 December 2026): a
        history run whose gaps are all permanent is done, its gaps still on
        record and still retried by the weeklies. Only the reader knows."""
        return False

    def fetch(self, row):
        raise NotImplementedError

    def apply(self, conn, row, result):
        return amendtext.apply_columns(conn, self.table, self.key_col, row["key"], result,
                                       self.areas_col, self.terms_col, self.tier_col)


def on_ground_rows(conn, sql, params=()):
    """Candidate rows from a question table, as dicts, kept when on our ground."""
    from src import latam
    out = []
    try:
        cur = conn.execute(sql, params)
    except Exception:                                   # noqa: BLE001 - table not in this store
        return out
    cols = [c[0] for c in cur.description]
    for r in cur.fetchall():
        d = dict(zip(cols, r))
        if latam.areas_of(d.get("areas")):
            out.append(d)
    return out


# -- the edition ----------------------------------------------------------------------

def _short(iso):
    from src import country_edition as ce
    try:
        return ce.short_date(iso[:10])
    except Exception:                                   # noqa: BLE001
        return iso


def edition_line(r):
    """The line under a question's entry: who answered, when, and the key line."""
    from src import country_edition as ce
    status = r["status"]
    if status == "withdrawn":
        return "Withdrawn before it was answered."
    if status == "unanswered" or (status == "partial" and not r["answer_text"]):
        due = " (due {0})".format(_short(r["due"])) if r["due"] else ""
        return "No answer yet{0}.".format(due)
    who = r["ministry"] or r["answered_by"] or "the government"
    when = " on {0}".format(_short(r["answered"])) if r["answered"] else ""
    head = "{0}nswered{1} by {2}".format("Partly a" if status == "partial" else "A", when,
                                         ce.clip(who, 120))
    if r["key_line"]:
        return "{0}: “{1}”".format(head, ce.clip(r["key_line"], KEY_LINE_CHARS + 4))
    return head + "."


def annotate(conn, cc, items):
    """Add the answer's line to each question item of the country that has
    one stored. Items of other kinds, and stores without the table, are left
    alone. Returns the items."""
    qs = [it for it in items if it.get("kind") == "question"]
    if not qs:
        return items
    for it in qs:
        try:
            r = conn.execute("SELECT * FROM pq_answers WHERE cc=? AND question_key=?",
                             (cc, str(it["key"]))).fetchone()
        except Exception:                               # noqa: BLE001 - pre-migration store
            return items
        if not r:
            continue
        r = dict(r)
        it["lines"] = list(it.get("lines") or []) + [edition_line(r)]
        # The collector's takeaway may predate the answer (src/chamber_store.py
        # says "no answer recorded yet" from the question row alone).
        if r["status"] in ("answered", "partial", "withdrawn") and it.get("takeaway"):
            it["takeaway"] = it["takeaway"].replace("; no answer recorded yet", "")
        it["answer"] = {"status": r["status"], "answered": r["answered"], "due": r["due"],
                        "ministry": r["ministry"], "key_line": r["key_line"],
                        "asker_id": r["asker_id"]}
        if r["url"] and not it.get("url"):
            it["url"] = r["url"]
    return items
