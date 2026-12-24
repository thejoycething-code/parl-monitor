"""Read what a country vote is ON, not just its title (16 October 2026).

The UK reads the clause a division title only numbers (src/clausetext.py,
#194, #200). The same blindness hits every parliament whose recorded votes
carry generic titles: a French scrutin "l'amendement n° 516 de Mme Rousseau
a l'article 44 ...", an Italian Camera vote "Emendamento 7-bis.1 ORRICO ...",
a Dutch "Amendement van het lid X ter vervanging van nr. 12", a German
"(Änderungsantrag)" poll. Their areas came from the bill they amend, if that
bill was on our ground at all; an amendment putting abortion or gender into an
unrelated bill was invisible.

This module is the country-neutral half: the store cache, the match, the
ledger gate, the apply step and the fail-loud gap. Each country has a reader
(src/amendtext_<cc>.py) that knows its own source and identifiers:

    reader.candidates(conn)   -> votes whose titles only name an amendment,
                                 motion or resolution (dicts, `key` and
                                 `title` at least)
    reader.refs(row)          -> the source's own identifiers the vote names
                                 ([] = not a vote this reader reads)
    reader.fetch(row, refs)   -> Lookup with texts [{label, kind, source_id,
                                 url, purpose, text}]
    reader.taxonomy()         -> (taxonomy, watchlist, mask function)
    reader.apply(conn, row, result)  (optional; default: the division row's
                                 areas / matched_terms / tier columns)

A vote is linked to its text ONLY by the source's own identifiers (an
amendment number within a named text, a document id, a Kamerstuk number);
never by guessing from a title, and a link that is not unique is a gap.

MATCH SOURCE "amendment text". The taxonomy (the country's language master,
with its [only: cc] filter and the collector's own false-friend masks) runs
over each text on its own, so the record names the text that carried the
term (src/clausetext.match, the same convention).

THE LEDGER GATE (src/clausetext.ledger_ok, the same rule). A match in the body
of an amendment is not what the amendment is FOR: a French amendment to a
social-security article citing "l'article L. 2212-1 du code de la sante
publique" (abortion) in a list of exemptions, a Dutch motion's considerans
("overwegende dat ...") naming euthanasia in passing. Only a TIER-1 term in
the text's PURPOSE -- the reader sets it: the expose sommaire's opening, the
operative "verzoekt de regering" clause, the Antrag's heading, the ODG's
"impegna il Governo" -- opens the ledger, and only FOR ITS OWN AREA: the
division takes the areas whose tier-1 term is in the purpose (union), those
terms and tier 1, so the 5CA drafting, member profiles and editions see it
like any tier-1 vote. Every other area the text matched (a tier-2 term, a
term only in the body) is stored here and listed for review
(tools/amendment_text.py --report), but places no member: an aide a mourir
amendment whose purpose says "IVG" as a precedent and whose body mentions
contraception and stem cells (an-17-5663) may carry abortion, never
contraception or embryo research (16 October 2026, Chris). When no purpose
carries a tier-1 term the whole match is review only.

THE APPLY IS RE-RUN EVERY WEEK from this cache, with no network: a
collector's upsert or --reclassify recomputes a division's areas from its
own title and its bill, which would drop the amendment's areas, so the
weekly's amendment-text step runs AFTER the collector and re-applies every
gated match. It is a union: it never removes an area the collector set.

Cached in the store (`amendment_text`, one row per division read
successfully, the texts kept so a taxonomy change re-matches offline);
failures are not cached and are tried again next run. Fail loud: a vote that
names a text we cannot read is reported "could not read amendment text
(<reason>)" in the gaps table and the run log, never "no match".
"""

from __future__ import annotations

import datetime
import json
import re
import time
from dataclasses import dataclass, field

SOURCE = "amendment text"
PURPOSE_CHARS = 600      # a purpose longer than this is clipped before the gate reads it
OPERATIVE_CHARS = 3000   # ... unless it is a whole operative part (entry(purpose_chars=...))
COMMIT_EVERY = 50        # new reads between commits
MAX_GAP_ROWS = 25        # individual gap rows per run; the rest are summed in one line
TEXT_CHARS = 20000       # one stored text, at most


@dataclass
class Lookup:
    status: str                                   # none | ok | unreadable
    refs: list = field(default_factory=list)      # the source's identifiers, as strings
    texts: list = field(default_factory=list)     # [{label, kind, source_id, url, purpose, text}]
    reason: str = None
    cached: bool = False
    version: str = None                           # the reader version a cached read was stored by

    @property
    def gap(self):
        """The fail-loud line: unreadable, or read only in part."""
        if self.status == "none" or not self.reason:
            return None
        return "could not read amendment text ({0})".format(self.reason)


_SECRET = re.compile(r"((?:api_?key|apikey|token|key)=)[^&\s'\"]+", re.I)


def scrub(text):
    """A reason as it may be stored and logged: no key from a URL in it."""
    return _SECRET.sub(r"\1<key>", str(text or ""))


def unreadable(refs, reason):
    return Lookup("unreadable", refs=list(refs or []), reason=scrub(reason))


# A source that REFUSED us, not a text that could not be read (24 December
# 2026: nrsr.sk began answering the Mini 403 Forbidden, and 836 Slovak votes
# were marked missed, put behind the never-asked and recorded as gaps). A
# refusal is left for a later run, as the budget leaves a vote: no miss noted,
# no gap recorded.
REFUSED = re.compile(r"HTTP Error (?:401|403|407|429|503)\b|\b(?:Forbidden|Too Many Requests|Service Unavailable)\b"
                     r"|skipped this run after \d+ failed|\bnot asked: ", re.I)     # src/http.HostClosed


def refused(lk):
    """True when an unreadable lookup is the source refusing us (try again later)."""
    return lk is not None and lk.status == "unreadable" and bool(REFUSED.search(lk.reason or ""))


def clip(text, n=TEXT_CHARS):
    text = " ".join((text or "").split()) if n <= OPERATIVE_CHARS else (text or "").strip()
    return text[:n]


def entry(label, kind, source_id, url, purpose, text, purpose_chars=PURPOSE_CHARS):
    """One text as stored: the purpose clipped for the gate, the body capped.
    A reader whose purpose is a whole operative part (a motion's "impegna il
    Governo" items, a Dutch "verzoekt de regering") passes a larger limit."""
    return {"label": label, "kind": kind, "source_id": source_id, "url": url,
            "purpose": clip(purpose, purpose_chars), "text": clip(text)}


# -- store cache ----------------------------------------------------------------

def cached(conn, cc, key, version=None):
    """The stored read of a vote, or None. A row read by another version of
    the reader (its link or purpose rule changed) is read again; "1.<tag>"
    is version 1 too (a row a reader asked to read again, Reader.stale)."""
    try:
        row = conn.execute("SELECT refs, texts, reader_version FROM amendment_text WHERE cc=? AND division_key=?",
                           (cc, str(key))).fetchone()
    except Exception:                                   # noqa: BLE001 - pre-migration store
        return None
    if not row or (version is not None and row[2] != str(version)
                   and not str(row[2] or "").startswith(str(version) + ".")):
        return None
    return Lookup("ok", refs=json.loads(row[0] or "[]"), texts=json.loads(row[1] or "[]"), cached=True,
                  version=row[2])


def store(conn, cc, key, lk, today=None, version=None):
    if lk.status != "ok":
        return
    conn.execute(
        "INSERT INTO amendment_text (cc, division_key, refs, texts, fetched_at, reader_version) "
        "VALUES (?,?,?,?,?,?) ON CONFLICT(cc, division_key) DO UPDATE SET refs=excluded.refs, "
        "texts=excluded.texts, fetched_at=excluded.fetched_at, reader_version=excluded.reader_version",
        (cc, str(key), json.dumps(lk.refs, ensure_ascii=False), json.dumps(lk.texts, ensure_ascii=False),
         today or datetime.date.today().isoformat(), None if version is None else str(version)))


def on_ground(row):
    """True when the candidate vote already carries an area (its `areas`, a
    JSON list or a list): the votes the judge is shown."""
    raw = row.get("areas")
    if isinstance(raw, (list, tuple)):
        return bool(raw)
    try:
        return bool(json.loads(raw or "[]"))
    except (TypeError, ValueError):
        return False


RETRY_DAYS = 6       # a daily sweep asks a missed vote again after this many days


def _recent_cutoff(today=None, days=RETRY_DAYS):
    """The tried_at at or after which a miss counts as recent."""
    base = (datetime.datetime.fromisoformat(today + "T00:00:00+00:00") if today
            else datetime.datetime.now(datetime.timezone.utc))
    return (base - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


def tries(conn, cc):
    """{division key: when its text was last asked for and could not be read}."""
    try:
        return dict(conn.execute("SELECT division_key, tried_at FROM amendment_text_tries WHERE cc=?", (cc,)))
    except Exception:                                   # noqa: BLE001 - pre-migration store
        return {}


def note_try(conn, cc, key, read, when=None):
    """Remember a vote whose text could not be read; forget it once it is."""
    try:
        if read:
            conn.execute("DELETE FROM amendment_text_tries WHERE cc=? AND division_key=?", (cc, str(key)))
            return
        when = when or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        conn.execute("INSERT INTO amendment_text_tries (cc, division_key, tried_at) VALUES (?,?,?) "
                     "ON CONFLICT(cc, division_key) DO UPDATE SET tried_at=excluded.tried_at",
                     (cc, str(key), when))
    except Exception:                                   # noqa: BLE001 - pre-migration store
        pass


def save_match(conn, cc, key, result, labels, ledger, today=None):
    conn.execute(
        "UPDATE amendment_text SET areas=?, matched_terms=?, tier=?, labels=?, ledger=?, "
        "match_source=?, matched_at=? WHERE cc=? AND division_key=?",
        (json.dumps(result.issue_areas if result else []),
         json.dumps((result.matched_terms + result.watchlist_hits) if result else [], ensure_ascii=False),
         result.tier if result else None, json.dumps(labels or [], ensure_ascii=False),
         1 if ledger else 0, SOURCE if labels else None,
         today or datetime.date.today().isoformat(), cc, str(key)))


# -- match and gate -------------------------------------------------------------

def match(lookup, tax, wl, mask=None):
    """(FilterResult, [labels that matched]) over the texts; (None, []) if none read.

    Each text is matched on its own so the record names the text that carried
    the term; title="" because an amendment body has no heading of its own (a
    broad watchlist name cited inside it is a citation, not the subject)."""
    from src import filter as filt
    if lookup.status != "ok":
        return None, []
    mask = mask or (lambda s: s)
    bodies = [(t, mask(" \n ".join(x for x in (t.get("purpose"), t.get("text")) if x)))
              for t in lookup.texts]
    hits = [(t, b) for t, b in bodies if filt.filter_item(tax, wl, b, title="").matched()]
    if not hits:
        return filt.FilterResult(), []
    result = filt.filter_item(tax, wl, *[b for _, b in hits], title="")
    return result, [t["label"] for t, _ in hits]


def gated(lookup, labels, tax, wl, mask=None, result=None):
    """The part of a match that may place the vote's members, or None.

    Only the areas whose own TIER-1 term is in what a matched text is FOR (its
    `purpose`, set by the reader), with only those terms, tier 1. Every other
    area of the match (tier 2, or only in the body) is review only. Never
    wider than the whole match (`result`, recomputed when not given): a term
    the full text vetoes does not come back through its purpose. A text with
    no purpose of its own never opens the ledger."""
    from src import filter as filt
    mask = mask or (lambda s: s)
    if result is None:
        result, _ = match(lookup, tax, wl, mask)
    if not result:
        return None
    allowed = set(result.issue_areas or [])
    terms_ok = set(result.matched_terms or [])
    areas, terms = set(), []
    for t in lookup.texts:
        if t.get("label") not in labels or not t.get("purpose"):
            continue
        text = filt._fold(mask(t["purpose"]))
        for area, tier, term in filt._scan_taxonomy(text.lower(), text, tax):
            if tier != 1 or area not in allowed or term not in terms_ok:
                continue
            areas.add(area)
            if term not in terms:
                terms.append(term)
    if not areas:
        return None
    return filt.FilterResult(matched_terms=terms, issue_areas=sorted(areas), tier=1)


def ledger_ok(lookup, labels, tax, wl, mask=None, result=None):
    """May an amendment-text match place the vote's members? (gated() is what it places.)"""
    return gated(lookup, labels, tax, wl, mask, result) is not None


def describe(lookup, labels):
    """The 'why' line a reviewer sees: which text, from where."""
    hit = [t for t in lookup.texts if t.get("label") in labels]
    urls = [t["url"] for t in hit if t.get("url")]
    return "{0}: {1}".format(SOURCE, ", ".join(labels)) + (" " + urls[0] if urls else "")


# -- apply ----------------------------------------------------------------------

def _json_list(raw):
    try:
        val = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return []
    return val if isinstance(val, list) else []


def apply_columns(conn, table, key_col, key, result, areas_col="areas", terms_col="matched_terms",
                  tier_col="tier"):
    """Union a gated match into a division row. Returns True when it changed.

    Never removes: an area or term the collector set stays. tier becomes 1."""
    cols = [areas_col] + [c for c in (terms_col, tier_col) if c]
    row = conn.execute("SELECT {0} FROM {1} WHERE {2}=?".format(", ".join(cols), table, key_col),
                       (key,)).fetchone()
    if row is None:
        return False
    areas = sorted(set(_json_list(row[0])) | set(result.issue_areas or []), key=lambda a: (str(type(a)), a))
    sets, vals = ["{0}=?".format(areas_col)], [json.dumps(areas)]
    changed = areas != _json_list(row[0])
    if terms_col:
        old = _json_list(row[1])
        terms = old + [t for t in (result.matched_terms or []) if t not in old]
        sets.append("{0}=?".format(terms_col))
        vals.append(json.dumps(terms, ensure_ascii=False))
        changed = changed or terms != old
    if tier_col:
        old_tier = row[len(cols) - 1]
        sets.append("{0}=?".format(tier_col))
        vals.append(1)
        changed = changed or old_tier != 1
    if changed:
        conn.execute("UPDATE {0} SET {1} WHERE {2}=?".format(table, ", ".join(sets), key_col), vals + [key])
    return changed


# -- the run --------------------------------------------------------------------

@dataclass
class Outcome:
    key: str
    date: str
    title: str
    status: str                 # ok | unreadable | skipped (budget)
    cached: bool = False
    areas: list = field(default_factory=list)
    terms: list = field(default_factory=list)
    labels: list = field(default_factory=list)
    ledger: bool = False
    changed: bool = False
    gap: str = None
    why: str = None
    before: list = field(default_factory=list)   # the division's areas before
    applied: list = field(default_factory=list)  # the areas the gate lets it place (gated())
    applied_terms: list = field(default_factory=list)


def run(conn, reader, budget_seconds=None, limit=None, apply=True, record_gaps=True, log=print,
        clock=time.monotonic, today=None, ground_first=False):
    """Read, match, gate and apply for every candidate vote. Returns [Outcome].

    Cached votes are re-matched and re-applied with no network (the weekly
    re-apply); new ones are fetched while the budget lasts and `limit`
    allows. Never raises on a source failure: that is a gap."""
    from src import db
    start = clock()
    tax, wl, mask = reader.taxonomy()
    out, gaps, fetched = [], [], 0
    # The votes asked before and not read go last, the longest untried first: a
    # country with thousands of scanned papers spent every run's whole budget
    # asking them again and never reached the votes behind (11 December 2026).
    # The rest keep the reader's own order (newest first); the sort is stable.
    # Within each, the votes already on our ground go first (20 December 2026):
    # the judge holds them UNCLEAR for want of exactly this text, and Hungary's
    # 17,900 amendment votes, newest first, kept 700 of them from the budget.
    tried = tries(conn, reader.cc)
    # A DAILY SWEEP LEAVES A RECENT MISS ALONE (20 December 2026). A vote whose
    # text could not be read, or whose source had none, was asked again every
    # day: Ireland's 347 debate records (223 MB, all the same bytes as the day
    # before), Hungary's 163 MB, Spain's 98 MB. The daily sweep now skips a vote
    # missed within RETRY_DAYS; the weekly still asks every one.
    from src import sweep
    recent = _recent_cutoff(today) if sweep.daily() else None
    waited = refusals = 0
    # ground_first (a backfill after a reader fix, 22 December 2026): every vote
    # on our ground comes before any other, the ones missed before included, so
    # a fix reaches the held votes without waiting behind thousands never asked.
    def order(r):
        t = tried.get(str(r["key"]), "")
        return (not on_ground(r), t) if ground_first else (t, not on_ground(r))
    for row in sorted(reader.candidates(conn), key=order):
        key = str(row["key"])
        lk = cached(conn, reader.cc, key, reader.version)
        if lk is not None and getattr(reader, "stale", None) and reader.stale(lk):
            lk = None                                   # a read the reader now knows was wrong
        waiting = lk is None and bool(recent) and tried.get(key, "") >= recent
        over = lk is None and (budget_seconds is not None and clock() - start > budget_seconds
                               or limit is not None and fetched >= limit)
        # REFS WITHOUT THE NETWORK unless this vote is fetched now (24 December
        # 2026). A reader's refs() may ask the source to choose a document (the
        # Sejm's print records: whether a -A exists, which report came last),
        # and it was asked for every candidate, the cached, the waiting and the
        # over-budget ones too: Poland's daily step ran 40 minutes past its
        # 5-minute budget on 23 and 24 December, one slow Sejm request a vote.
        # Whether refs() is empty never depends on those answers, so a vote
        # that is not fetched now gets its refs offline.
        reader.offline = lk is not None or waiting or over
        try:
            refs = reader.refs(row)
        finally:
            reader.offline = False
        if not refs:
            continue
        if waiting:
            waited += 1
            continue
        if lk is None:
            if over:
                out.append(Outcome(key, row.get("date"), row.get("title"), "skipped"))
                continue
            fetched += 1
            try:
                lk = reader.fetch(row, refs)
            except Exception as exc:                    # noqa: BLE001 - fail loud, never fatal
                lk = unreadable(refs, "{0}: {1}".format(type(exc).__name__, str(exc)[:160]))
            if refused(lk):
                refusals += 1
                out.append(Outcome(key, row.get("date"), row.get("title"), "skipped"))
                continue
            if lk.status == "ok":
                store(conn, reader.cc, key, lk, today,
                      reader.version_for(lk) if hasattr(reader, "version_for") else reader.version)
            if lk.status != "ok" or key in tried:
                note_try(conn, reader.cc, key, lk.status == "ok",
                         today + "T00:00:00Z" if today else None)
            if fetched % COMMIT_EVERY == 0:
                conn.commit()             # a long first read keeps what it has read if it is stopped
        o = Outcome(key, row.get("date"), row.get("title"), lk.status, cached=lk.cached,
                    before=_json_list(row.get("areas")))
        if lk.gap:
            o.gap = lk.gap
            gaps.append("{0} {1} ({2}): {3}".format(reader.cc.upper(), key, row.get("date") or "?", lk.gap))
        if lk.status == "ok":
            result, labels = match(lk, tax, wl, mask)
            o.labels = labels
            if labels:
                o.areas, o.terms = list(result.issue_areas), result.matched_terms + result.watchlist_hits
                g = gated(lk, labels, tax, wl, mask, result)
                o.ledger = g is not None
                o.why = describe(lk, labels)
                if g is not None:
                    o.applied, o.applied_terms = list(g.issue_areas), list(g.matched_terms)
                    if apply:
                        o.changed = bool(reader.apply(conn, row, g))
            save_match(conn, reader.cc, key, result, labels, o.ledger, today)
        out.append(o)
    conn.commit()
    if record_gaps and gaps:
        feed = "{0}-amendment-text".format(reader.cc)
        # RECORDED ONCE (22 November 2026, Chris: "Yes, quiet them"). An
        # unreadable text is asked again every run (a document can be fixed at
        # the source) but a gap already on record is not recorded again: the
        # same scanned or headless PDFs filled the table every week (26 a run
        # in Argentina and in Hungary). The summary line above still counts them.
        seen = {r[0] for r in conn.execute("SELECT detail FROM gaps WHERE feed = ?", (feed,))}
        known = sum(1 for g in gaps if g in seen)
        gaps = [g for g in gaps if g not in seen]
        if known:
            log("  {0}: {1} unreadable text(s) already on record, not recorded again".format(
                reader.cc.upper(), known))
        for g in gaps[:MAX_GAP_ROWS]:
            db.record_gap(conn, feed, g)
        if len(gaps) > MAX_GAP_ROWS:
            db.record_gap(conn, feed, "{0} more vote(s) whose amendment text could not be read "
                                      "(tools/amendment_text.py --cc {1} --report lists them)".format(
                                          len(gaps) - MAX_GAP_ROWS, reader.cc))
    skipped = sum(1 for o in out if o.status == "skipped")
    if skipped:
        log("  {0}: {1} vote(s) left for the next run (budget/limit); read next week".format(
            reader.cc.upper(), skipped))
    if refusals:
        log("  {0}: {1} of them refused by the source (HTTP 403, 429 or 503, or a host skipped); "
            "asked again next run, no gap recorded".format(reader.cc.upper(), refusals))
    if waited:
        log("  {0}: {1} vote(s) missed in the last {2} days not asked again today (daily sweep)".format(
            reader.cc.upper(), waited, RETRY_DAYS))
    return out


class Reader:
    """Base for a country reader; see the module docstring."""

    cc = None
    offline = False       # set by run() while refs() is asked for a vote it will not fetch
    version = "1"         # bump when the link or the purpose rule changes: cached reads are redone
    table = None          # the division table
    key_col = None        # its key column

    def taxonomy(self):
        raise NotImplementedError

    def candidates(self, conn):
        raise NotImplementedError

    def refs(self, row):
        raise NotImplementedError

    def fetch(self, row, refs):
        raise NotImplementedError

    def stale(self, lookup):
        """True for a cached read to do again although its version matches
        (a layout read wrong before a fix, Poland 22 December 2026)."""
        return False

    def version_for(self, lookup):
        """The version a new read is stored by (version, or "version.<tag>"
        once a stale read is done again, so it is not read a third time)."""
        return self.version

    def apply(self, conn, row, result):
        return apply_columns(conn, self.table, self.key_col, row["key"], result)
