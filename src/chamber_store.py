"""What was said and asked in the chamber, for the new country editions.

Parity layer 5 (docs/country-parity-handover.md, 10 October 2026): debates,
speeches and parliamentary questions for the countries built on 9-10 October,
generalised from Germany's speeches (tools/de_speeches.py) and Ireland's
questions and debates (tools/ie_questions.py, tools/ie_debates.py). Each
country keeps its own collector,
because every source has its own shape: tools/<cc>_chamber.py, one per country,
holding only the fetch and the parse. Everything after the fetch lives here,
once: the tables, the classification, the store writes, the run loop (budget,
gaps, heartbeat, exit codes) and the edition items.

THE TABLES, per country, created for every code in COUNTRIES by db.init_db
(declared in db.TABLES, as every store's are):

    <cc>_speeches      one row per SPEECH on our ground (a member's turn at
                       the lectern, an interjection), never a whole sitting
    <cc>_questions     one row per written or oral question, interpellation
                       or request for information on our ground
    <cc>_record_reads  one row per source document read (a sitting's report,
                       a week of questions), with what it held and how much
                       of it was ours, whether or not anything matched, so
                       "nothing on our ground" can be told from "never read"

SEPARATION GUARANTEE. Only tools/<cc>_chamber.py writes a country's tables, through the functions below; nothing here touches
another jurisdiction's table.

THE LONG-TRANSCRIPT GUARD. A sitting's report runs to hundreds of thousands
of characters and brushes every subject, so a speech is classified on ITS OWN
WORDS, passage by passage (src/filter.match_passages, as Germany's and the
Westminster ledger's are): a passage must carry a tier-1 term (or a watchlist
entity) with its guards in the same passage. A tier-2 passage counts only when
the debate's own title is on our ground at tier 1. The chair calling the next
speaker is never stored. Nothing is matched against the sitting as a whole.

QUESTIONS are short: the question's title and, where the source gives it, its
subject index and summary, through src/filter.filter_item (tier 1 or 2). The
ANSWER never lends an area (a minister's words are not the asker's ground) and
is never pasted into an edition: the row keeps at most whether and when it
was answered. Since 19 October 2026 the question's full text and the
government's answer are read for the questions on our ground by
src/pq_answers.py (tools/pq_answers.py, a reader per country), which stores
both whole in pq_answers, may add to a row the areas whose tier-1 term is in
the QUESTION's own words (src/amendtext.gated; the answer still lends none),
and puts one line under the question in the edition: who answered, when, and
one sentence of the answer.

IN THE EDITION (src/country_edition.py, kinds "speech" and "question"):
speeches are grouped by debate, one entry per debate in the window (its days
named), naming the speakers on our ground with a short excerpt each (the source's own words,
verbatim, in the original language); questions are one entry each. A
country's coverage lines say what was read in the window.

Read-only except for the store_* functions.
"""

from __future__ import annotations

import hashlib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The countries with a chamber collector (tools/<cc>_chamber.py) and what it
# reads. A code here gets its three tables. HEARTBEAT is the STEP heartbeat
# each collector stamps in source_runs after a run with no gap
# (tools/coverage.py AWAITING_FIRST_RUN), as Ireland's phase-2 steps do.
COUNTRIES = {
    "nl": ("speeches", "questions"),
    "ch": ("speeches",),
    "at": ("speeches",),
    "pl": ("questions", "speeches"),
    "fr": ("speeches", "questions"),
    "br": ("questions", "speeches"),
    "pt": ("questions",),
    "be": ("speeches", "questions"),   # written questions since 19 October 2026 (tools/be_chamber.py)
    # Remaining speech coverage (11 October 2026, branch gaps-speeches):
    # Croatia (the Sabor's transcripts), Slovakia (the NR SR's debate
    # record), and speeches added to Poland (the Sejm's per-statement
    # transcripts) and Brazil (the Câmara's plenary speeches). Additive:
    # each country's existing feed keeps its tables and its step order.
    "hr": ("speeches", "questions"),      # questions: e-Doc cards (19 October 2026)
    "sk": ("speeches",),
    # Canada: House of Commons written questions only (19 October 2026,
    # tools/ca_chamber.py); Canada's speeches are ca_speeches (tools/ca_hansard.py).
    "ca": ("questions",),
    # Parity packages 10 and 11 (21 October 2026, branch speeches-questions):
    # Italy (the Camera's stenografici and its sindacato ispettivo through
    # dati.camera.it), Portugal's speeches (the Diário da Assembleia, I Série,
    # beside its questions), Argentina (the Senate's versiones taquigráficas
    # and its pedidos de informes) and Hungary (the W-API's felszólalások).
    "it": ("speeches", "questions"),
    "ar": ("speeches", "questions"),
    "hu": ("speeches",),
}
# Portugal's speeches joined its questions on 21 October 2026 (additive).
COUNTRIES["pt"] = ("questions", "speeches")
# Mexico's proposiciones con punto de acuerdo (23 October 2026: Chris, 'Try
# everything here now'): the Gaceta's Anexo III, read on GitHub's runners by
# tools/mx_gaceta.py, kind 'proposicion'. Speeches since 29 October 2026
# (Chris approved): the Crónica's versiones estenográficas and Diario de los
# Debates, read on the runners by tools/mx_chamber.py.
COUNTRIES["mx"] = ("questions", "speeches")


# The Dominican Republic (13 November 2026: Chris, "proceed filling other
# gaps"): the Cámara de Diputados' Debates and Actas (tools/do_chamber.py).
COUNTRIES["do"] = ("speeches",)
# Guatemala (19 November 2026: Chris, "Yes please"): the Congreso's Diario de
# Sesiones, February 2024 to September 2026, sent as PDFs in answer to
# information request 727-2026 and read from a folder on the Mac Mini
# (tools/gt_chamber.py --dir; congreso.gob.gt's robots.txt disallows *.pdf).
COUNTRIES["gt"] = ("speeches",)
# Peru (10 December 2026): the Diario de los Debates, 1992 on, a
# sitting's transcript (tools/pe_chamber.py).
COUNTRIES["pe"] = ("speeches",)
# Uruguay (13 December 2026): the Cámara's Diario de Sesiones, 2020 on
# (tools/uy_chamber.py).
COUNTRIES["uy"] = ("speeches",)
# Colombia (13 December 2026): both chambers' plenary actas in the Gaceta del
# Congreso (tools/co_chamber.py).
COUNTRIES["co"] = ("speeches",)
# Panama (13 December 2026): the plenary's and the committees' actas on Legispan
# (tools/pa_chamber.py).
COUNTRIES["pa"] = ("speeches",)
# Chile (13 December 2026): both chambers' session diaries, from the BCN's open
# data (tools/cl_chamber.py).
COUNTRIES["cl"] = ("speeches",)
# Ecuador (13 December 2026): the plenary's minutes in the Asamblea's own
# archive (tools/ec_chamber.py).
COUNTRIES["ec"] = ("speeches",)
# Bolivia (13 December 2026): the Diputados' verbatim record, El Redactor
# (tools/bo_chamber.py).
COUNTRIES["bo"] = ("speeches",)
# Honduras (13 December 2026): the Congreso's actas of 2011 to 2021, as C-Libre
# published them (tools/hn_chamber.py).
COUNTRIES["hn"] = ("speeches",)
# Countries with no src/editions/<cc>.py: the taxonomy files their chamber
# collector reads (as their vote collector does).
NO_EDITION_TAXONOMIES = {"do": (("taxonomy-es.yaml", "do"),),
                         "gt": (("taxonomy-es.yaml", "gt"),),
                         "pe": (("taxonomy-es.yaml", "pe"),),
                         "uy": (("taxonomy-es.yaml", "uy"),),
                         "co": (("taxonomy-es.yaml", "co"),),
                         "pa": (("taxonomy-es.yaml", "pa"),),
                         "cl": (("taxonomy-es.yaml", "cl"),),
                         "ec": (("taxonomy-es.yaml", "ec"),),
                         "bo": (("taxonomy-es.yaml", "bo"),),
                         "hn": (("taxonomy-es.yaml", "hn"),)}


def heartbeat(cc):
    return "{0} chamber".format(cc.upper())


# A country's first run reads from here (its tables are watched from the
# first heartbeat, so they must not start empty): the September 2026
# sittings, the month the new countries were built.
FIRST_RUN_FROM = "2026-09-01"

# THE QUESTIONS' ONE-OFF BACKFILL (21 October 2026, branch pq-answers-fix).
# The parity audit found the French, Portuguese, Brazilian and Belgian answer
# readers finding every question unanswered, and the Dutch and Polish ones
# thin. Not a reader bug: each reader, asked live that day, reads answered
# questions correctly (FR QE 12000, PT P/1830, NL 2026Z19366, PL I 10/19596),
# and the questions on our ground were all tabled since FIRST_RUN_FROM, too
# recent to be answered. Governments take months: of the Assemblée's
# questions écrites tabled in September 2026, 48 of 806 had an answer on 21
# October, against 401 of 560 a year before; Portugal's, 43 of 191; the
# Câmara's RICs of early September were still with its Mesa, not yet sent to
# the minister; every Dutch one of September had a delay notice. Croatia's
# e-Doc walk only ever read since its last lookback (8 questions, none on our
# ground) because its speeches had already made its first run. So, ONCE per
# country, the questions step reads back to QUESTIONS_FROM: the questions
# whose answers are coming in now. Marked done in <cc>_record_reads
# (QUESTIONS_BACKFILL_DOC) when the step finished inside its budget with no
# gap; a run the budget or a failed list stopped tries again next week. Countries with an answer reader
# that needed it only; the others keep their window.
QUESTIONS_FROM = "2026-03-01"
QUESTIONS_BACKFILL = ("fr", "pt", "br", "be", "nl", "pl", "hr")
QUESTIONS_BACKFILL_DOC = "questions-backfill:" + QUESTIONS_FROM
# THE WHOLE TERM FOR THE LEADERS (23 October 2026: Chris, parity for the
# leaders). The UK keeps every written question of the session with its
# answer; March 2026 left the Netherlands without the Kamer's first four
# months and Poland without two and a half years of its term. These read
# back to the start of the current term instead, once, by the same rule
# (first, marked done in <cc>_record_reads under their own date only when
# the step finished in its budget with no gap). France reads its whole
# legislature every week from its dumps (tools/fr_chamber.py), so needs none.
QUESTIONS_TERM_FROM = {
    "nl": "2025-11-12",         # the Tweede Kamer installed after the election of 29 October 2025
    "pl": "2023-11-13",         # the Sejm's 10th term
}


def questions_from(cc):
    """How far back this country's questions are read once: the start of the
    term for the leaders (QUESTIONS_TERM_FROM), else QUESTIONS_FROM."""
    return QUESTIONS_TERM_FROM.get(cc, QUESTIONS_FROM)


def backfill_doc(cc):
    return "questions-backfill:" + questions_from(cc)


def questions_backfill_due(conn, cc):
    """True when this country's questions have not yet been read back to
    questions_from(cc)."""
    if cc not in QUESTIONS_BACKFILL or "questions" not in COUNTRIES.get(cc, ()):
        return False
    try:
        return conn.execute("SELECT 1 FROM {0}_record_reads WHERE doc_id=?".format(cc),
                            (backfill_doc(cc),)).fetchone() is None
    except Exception:                                   # noqa: BLE001 - no table yet
        return False

SPEECH_CAP = 20000          # a whole speech, as Germany keeps (src/stance.py reads it)
EXCERPT = 260
WHYLINE_EXCERPT = 120       # the excerpt kept beside a speech's English line
MAX_SPEAKERS = 6            # speakers named under one debate in the edition
QUESTION_TEXT_CAP = 2000

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS {cc}_speeches (
        speech_id    TEXT PRIMARY KEY,   -- '<document>#<n>': stable within a report
        doc_id       TEXT,               -- the report it came from ({cc}_record_reads)
        date         TEXT,               -- ISO date of the sitting
        chamber      TEXT,               -- where the source has two
        debate_id    TEXT,               -- the debate: its title's short_id where the source
                                         -- restarts its own numbering each sitting
        debate       TEXT,               -- its title, verbatim
        speaker      TEXT,               -- as printed
        party        TEXT,               -- AT THE SPEECH, as printed
        role         TEXT,               -- 'member', 'minister', 'interjection', ...
        person_id    TEXT,               -- the source's own member id, when it gives one
        excerpt      TEXT,               -- the strongest matching passage, clipped
        text         TEXT,               -- the speech, capped at SPEECH_CAP
        url          TEXT,
        areas        TEXT,               -- JSON: from the speech's own passages
        matched_terms TEXT,              -- JSON list
        tier         INTEGER,
        title_areas  TEXT,               -- JSON: the debate title's areas (context only)
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS {cc}_questions (
        question_id  TEXT PRIMARY KEY,   -- the source's own number
        kind         TEXT,               -- 'written', 'oral', 'interpellation', 'request', ...
        date         TEXT,               -- ISO date tabled
        title        TEXT,               -- verbatim
        text         TEXT,               -- summary or question text where given, capped
        asker        TEXT,               -- as printed; several joined by '; '
        party        TEXT,               -- at the question, where given
        addressee    TEXT,               -- the minister or office asked
        answered     TEXT,               -- ISO date of the answer, 'yes' (answered, date not
                                         -- given), 'untracked' (the source does not say),
                                         -- or NULL (no answer yet)
        url          TEXT,
        areas        TEXT,               -- JSON: the question's own words only
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS {cc}_record_reads (
        doc_id       TEXT PRIMARY KEY,   -- a report, a sitting, a week of questions
        feed         TEXT,               -- 'speeches' or 'questions'
        date         TEXT,               -- the sitting's or window's date
        version      TEXT,               -- the source's status ('Ongecorrigeerd', ...)
        segments     INTEGER,            -- speeches or questions it held
        matched      INTEGER,            -- of which on our ground
        chars        INTEGER,            -- characters read, so a short read shows
        status       TEXT,               -- 'read', or 'partial' when a budget stopped it
        read_on      TEXT,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS {cc}_speeches_date ON {cc}_speeches (date)",
    "CREATE INDEX IF NOT EXISTS {cc}_questions_date ON {cc}_questions (date)",
)


def tables(cc):
    """The country's tables: speeches and questions only for the feeds it
    collects (an empty questions table for a country that collects none
    would read as a wipe to tools/coverage.py), and always its reads."""
    feeds = COUNTRIES.get(cc, ("speeches", "questions"))
    return tuple("{0}_{1}".format(cc, f) for f in ("speeches", "questions") if f in feeds) + \
        ("{0}_record_reads".format(cc),)


TABLES = tuple(t for cc in COUNTRIES for t in tables(cc))


def ensure_schema(conn, codes=None):
    """Create each country's tables (and their indexes) for the feeds it has."""
    for cc in codes or COUNTRIES:
        mine = tables(cc)
        for stmt in SCHEMA:
            target = re.search(r" ON \{cc\}_(\w+)", stmt) or re.search(r"EXISTS \{cc\}_(\w+)",
                                                                        stmt)
            table = "{0}_{1}".format(cc, target.group(1))
            if table in mine:
                conn.execute(stmt.format(cc=cc))
    conn.commit()
    return conn


# --- classification ----------------------------------------------------------------

def load_taxonomies(cc, by_file=False):
    """[Taxonomy] from the country's edition adapter (src/editions/<cc>.py),
    so the collector and the edition can never read different lists; with
    by_file, {file name: Taxonomy}, for a bilingual country that routes each
    speech to the list of its language (Switzerland)."""
    from src import filter as filt
    import importlib
    try:
        pairs = importlib.import_module("src.editions.{0}".format(cc)).COUNTRY.taxonomies
    except ImportError:
        # A country with no edition adapter (the Dominican Republic, 13
        # November 2026): the list its own collector already reads.
        pairs = NO_EDITION_TAXONOMIES[cc]
    out = {}
    for fname, code in pairs:
        path = os.path.join(ROOT, "config", fname)
        if os.path.exists(path):
            out[fname] = filt.load_taxonomy(path, country=code)
    return out if by_file else list(out.values())


def empty_watchlist():
    """The new countries' watchlists key on numbers, never words
    (config/watchlist-<cc>.yaml), so nothing is matched on a name here."""
    from src import filter as filt
    return filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])


class Match:
    """What a speech or question matched: areas, terms, tier, excerpt."""

    def __init__(self, areas=(), terms=(), tier=None, excerpt=None):
        self.areas = sorted(set(areas))
        self.terms = list(terms)
        self.tier = tier
        self.excerpt = excerpt

    def __bool__(self):
        return bool(self.areas)


def classify_title(taxes, title):
    """The debate title's own match (context for the tier-2 rule; never stored
    as a speech's areas)."""
    from src import filter as filt
    wl = empty_watchlist()
    areas, terms, tier = set(), [], None
    for tax in taxes:
        res = filt.filter_item(tax, wl, title or "", title=title or "")
        areas.update(res.issue_areas or [])
        terms += [t for t in res.matched_terms if t not in terms]
        if res.tier and (tier is None or res.tier < tier):
            tier = res.tier
    return Match(areas, terms, tier)


def classify_speech(taxes, body, title_match=None):
    """A speech on its own words, passage by passage (see the module docstring:
    tier 1 in a passage, or tier 2 when the debate title is tier 1)."""
    from src import filter as filt
    wl = empty_watchlist()
    matches = []
    for tax in taxes:
        matches += filt.match_passages(tax, wl, body or "")
    tier = 1 if matches else None
    if not matches and title_match is not None and title_match.tier == 1:
        for tax in taxes:
            for passage in filt.split_passages(body or ""):
                res = filt.filter_item(tax, wl, passage, title="")
                if res.tier == 2 and res.issue_areas:
                    matches.append(filt.PassageMatch(passage=passage, result=res))
        tier = 2 if matches else None
    areas, terms, excerpt = filt.aggregate_passages(matches, max_excerpt=EXCERPT)
    if matches:
        excerpt = centred_excerpt(max(matches, key=lambda m: (
            1 if m.result.tier == 1 else 0,
            len(m.result.matched_terms) + len(m.result.watchlist_hits),
            -len(m.passage))), terms) or excerpt
    return Match(areas, terms, tier if areas else None, excerpt)


def centred_excerpt(match, terms, width=EXCERPT - 8):
    """The passage clipped AROUND its first matched term, so the excerpt the
    edition quotes shows why the speech is there (a 900-character passage
    clipped from its start often does not)."""
    import unicodedata
    passage = " ".join(match.passage.split())
    if len(passage) <= width:
        return passage

    def fold(t):
        return "".join(c for c in unicodedata.normalize("NFKD", t)
                       if not unicodedata.combining(c)).lower()

    folded = fold(passage)
    at = None
    for term in terms:
        stem = fold(str(term)).replace("*", "").strip()
        i = folded.find(stem) if stem else -1
        if i >= 0 and (at is None or i < at):
            at = i
    if at is None:
        return None
    start = max(0, at - width // 3)
    end = min(len(passage), start + width)
    start = max(0, end - width)
    if start:
        start = passage.find(" ", start) + 1 or start
    if end < len(passage):
        end = passage.rfind(" ", start, end) if passage.rfind(" ", start, end) > start else end
    return ("..." if start else "") + passage[start:end].strip() + ("..." if end < len(passage)
                                                                  else "")


def classify_question(taxes, *fields):
    """A question on its own words (title first, then subject and summary)."""
    from src import filter as filt
    wl = empty_watchlist()
    areas, terms, tier = set(), [], None
    for tax in taxes:
        res = filt.filter_item(tax, wl, *[f or "" for f in fields])
        areas.update(res.issue_areas or [])
        terms += [t for t in res.matched_terms if t not in terms]
        if res.issue_areas and res.tier and (tier is None or res.tier < tier):
            tier = res.tier
    return Match(areas, terms, tier if areas else None)


# --- text helpers --------------------------------------------------------------------

_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"[ \t\r\f\v]+")


def html_text(html):
    """Plain text from an HTML or XML fragment, paragraphs kept as lines."""
    import html as htmlmod
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", html or "")
    t = re.sub(r"(?i)<\s*(br|/p|/div|/li|/h\d|/tr)\b[^>]*>", "\n", t)
    t = htmlmod.unescape(_TAG.sub(" ", t))
    lines = [_WS.sub(" ", ln).strip() for ln in t.split("\n")]
    return "\n".join(ln for ln in lines if ln)


def short_id(*parts):
    """A stable short key from text parts (a debate with no id of its own)."""
    return hashlib.sha1("|".join(str(p or "") for p in parts).encode("utf-8")).hexdigest()[:12]


def dumps(areas):
    """Area numbers as stored everywhere in this repo: a sorted JSON list."""
    return json.dumps(sorted(set(int(a) for a in areas or [])))


# --- writes --------------------------------------------------------------------------

def store_speech(conn, cc, rec, match, today):
    """Insert or refresh one speech on our ground. `rec` keys: speech_id,
    doc_id, date, chamber, debate_id, debate, speaker, party, role,
    person_id, text, url, title_areas."""
    conn.execute(
        "INSERT INTO {0}_speeches (speech_id, doc_id, date, chamber, debate_id, debate, "
        "speaker, party, role, person_id, excerpt, text, url, areas, matched_terms, tier, "
        "title_areas, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(speech_id) DO UPDATE SET doc_id=excluded.doc_id, date=excluded.date, "
        "debate=excluded.debate, speaker=excluded.speaker, party=excluded.party, "
        "role=excluded.role, person_id=COALESCE(excluded.person_id, {0}_speeches.person_id), "
        "excerpt=excluded.excerpt, text=excluded.text, url=excluded.url, "
        "areas=excluded.areas, matched_terms=excluded.matched_terms, tier=excluded.tier, "
        "title_areas=excluded.title_areas, last_seen=excluded.last_seen".format(cc),
        (rec["speech_id"], rec.get("doc_id"), rec.get("date"), rec.get("chamber"),
         rec.get("debate_id"), rec.get("debate"), rec.get("speaker"), rec.get("party"),
         rec.get("role"), rec.get("person_id"), match.excerpt,
         (rec.get("text") or "")[:SPEECH_CAP], rec.get("url"), dumps(match.areas),
         json.dumps(match.terms, ensure_ascii=False), match.tier,
         dumps(rec.get("title_areas") or []), today, today))


def forget_speeches(conn, cc, doc_id, keep):
    """A report re-read in a newer version: drop its rows that no longer
    match (a corrected transcript can lose a passage), keep the rest."""
    keep = set(keep)
    for (sid,) in conn.execute("SELECT speech_id FROM {0}_speeches WHERE doc_id=?".format(cc),
                               (doc_id,)).fetchall():
        if sid not in keep:
            conn.execute("DELETE FROM {0}_speeches WHERE speech_id=?".format(cc), (sid,))


def store_question(conn, cc, rec, match, today):
    """Insert or refresh one question on our ground. `rec` keys: question_id,
    kind, date, title, text, asker, party, addressee, answered, url."""
    conn.execute(
        "INSERT INTO {0}_questions (question_id, kind, date, title, text, asker, party, "
        "addressee, answered, url, areas, matched_terms, tier, first_seen, last_seen) VALUES "
        "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(question_id) DO UPDATE SET "
        "kind=excluded.kind, date=excluded.date, title=excluded.title, text=excluded.text, "
        "asker=excluded.asker, party=excluded.party, addressee=excluded.addressee, "
        "answered=COALESCE(excluded.answered, {0}_questions.answered), url=excluded.url, "
        "areas=excluded.areas, matched_terms=excluded.matched_terms, tier=excluded.tier, "
        "last_seen=excluded.last_seen".format(cc),
        (rec["question_id"], rec.get("kind"), rec.get("date"), rec.get("title"),
         (rec.get("text") or "")[:QUESTION_TEXT_CAP] or None, rec.get("asker"),
         rec.get("party"), rec.get("addressee"), rec.get("answered"), rec.get("url"),
         dumps(match.areas), json.dumps(match.terms, ensure_ascii=False), match.tier,
         today, today))


def mark_read(conn, cc, doc_id, feed, date, version, segments, matched, chars, today,
              status="read"):
    conn.execute(
        "INSERT INTO {0}_record_reads (doc_id, feed, date, version, segments, matched, chars, "
        "status, read_on, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(doc_id) DO UPDATE SET version=excluded.version, "
        "segments=excluded.segments, matched=excluded.matched, chars=excluded.chars, "
        "status=excluded.status, read_on=excluded.read_on, last_seen=excluded.last_seen"
        .format(cc), (doc_id, feed, date, version, segments, matched, chars, status, today,
                      today, today))


def seen(conn, cc, doc_id, today):
    """Re-stamp a document the listing still shows (the source answered)."""
    conn.execute("UPDATE {0}_record_reads SET last_seen=? WHERE doc_id=?".format(cc),
                 (today, doc_id))


def read_state(conn, cc, doc_id):
    """(version, status) of a document already read, or (None, None)."""
    row = conn.execute("SELECT version, status FROM {0}_record_reads WHERE doc_id=?".format(cc),
                       (doc_id,)).fetchone()
    return (row[0], row[1]) if row else (None, None)


def stamp(conn, heartbeat, today, note):
    """A STEP heartbeat in source_runs (tools/coverage.py AWAITING_FIRST_RUN)."""
    from src import db
    db.step_heartbeat(conn, heartbeat, today, note)


# The line a collector prints when its whole source is down or challenging us,
# so the history backfill does not count the run against the period
# (src/history_backfill.py, 13 December 2026).
SOURCE_DOWN = "[source down]"


def gap(conn, feed, detail, log=print):
    """A gap in the shared gaps table and a [gap] line in the log."""
    from src import db
    try:
        db.record_gap(conn, feed, detail)           # prints the [gap] line itself
    except Exception:                               # noqa: BLE001
        log("  [gap] {0}: {1}".format(feed, detail))


def not_found(exc):
    """True when a fetch failed on a 404 (a document listed before it is
    published), which is not a gap: it is read when it appears. A robots.txt
    refusal (src/robots_guard.RobotsRefused) is never "not found", whatever
    digits its URL holds: it is a gap."""
    if getattr(exc, "host_skipped", None) is not None:
        return False
    return "HTTP Error 404" in str(exc) or "404" in str(getattr(exc, "cause", "") or "")


# --- the edition ---------------------------------------------------------------------

QUESTION_KINDS = {
    "written": "Written question", "oral": "Oral question",
    "interpellation": "Interpellation", "request": "Request for information",
    "government": "Question to the government", "urgent": "Urgent question",
    # The French Sénat's (tools/fr_chamber.py, 23 October 2026: Chris, parity
    # for the leaders), told apart from the Assemblée's in the edition's line.
    "senate written": "Written question (Sénat)", "senate oral": "Oral question (Sénat)",
    "senate government": "Question to the government (Sénat)",
    # Mexico's (tools/mx_gaceta.py): a deputy's motion asking the Executive or
    # another body to act or report, turned to a committee.
    "proposicion": "Proposición con punto de acuerdo",
}


def _speaker(r):
    who = r["speaker"] or "Unnamed speaker"
    if r["party"]:
        who += " ({0})".format(r["party"])
    if r["role"] and r["role"] not in ("member",):
        who += ", " + r["role"]
    return who


# Countries whose <cc>_speeches table predates this module and has its own
# shape (16 October 2026, additive): Germany's de_speeches (tools/de_speeches.py)
# has no chamber or debate columns, and its speeches are the German edition's
# own section (tools/de_monitor.py). src/editions/de.py, a reader for the
# shared frameworks, gets none from here.
# Canada's ca_speeches (src/ca_store.py: Hansard and committee interventions,
# read by tools/ca_monitor.py) likewise; src/editions/ca.py is a reader too.
LEGACY = ("de", "ca")
# The columns of the shared speech table this reader groups on. A
# <cc>_speeches table without them has its own shape and its own reader
# (20 October 2026): the EU's eu_speeches (no chamber, debate_id or
# speaker), Australia's au_speeches (OpenAustralia's parse), Ireland's and
# the provinces'. Before this check the EU's raised IndexError on "chamber"
# in every country_edition.gather for the EU, so the EU tracker
# (src/country_site.py) and its vote timelines read none of the EU's own
# items; Australia's escaped only because its table has no speech_id to
# order by, which the reader takes for a missing table.
SHARED_SPEECH_COLUMNS = ("speech_id", "doc_id", "date", "chamber", "debate_id", "debate",
                         "speaker", "party", "role", "excerpt", "url", "areas",
                         "matched_terms", "tier")


def shared_speeches(conn, cc):
    """True when <cc>_speeches has the shared shape (or is missing, which the
    reader already reads as no rows); False for a table of its own shape."""
    have = {r[1] for r in conn.execute("PRAGMA table_info({0}_speeches)".format(cc))}
    return not have or set(SHARED_SPEECH_COLUMNS) <= have


def _has_pq_answers(conn):
    try:
        return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND "
                            "name='pq_answers'").fetchone() is not None
    except Exception:                                   # noqa: BLE001
        return False


def edition_items(conn, cc, since, until, wl):
    """The country's speeches (one item per debate and sitting) and questions
    on our ground in the window, for src/country_edition.py. [] when the
    country has no such tables, or keeps its own (LEGACY); no speeches from a
    speech table of another shape (shared_speeches)."""
    from src import country_edition as ce
    if cc in LEGACY or not re.match(r"^[a-z]+$", cc or ""):
        return []
    from src import country_whylines
    # The session judge's English line on what each member argued (the 5CA
    # card's line, src/country_whylines.py, 19 October 2026), when written.
    said = country_whylines.load(conn, cc)
    out = []
    groups = {}
    speeches = ce.rows(conn, "SELECT * FROM {0}_speeches WHERE {1} ORDER BY date, speech_id"
                       .format(cc, ce.window_sql("date")), (since, until)) \
        if shared_speeches(conn, cc) else []
    for r in speeches:
        if not ce.areas_of(r["areas"]):
            continue
        # One entry per debate in the window: a bill debated over three days
        # is one item, its days named in the takeaway.
        k = (r["chamber"] or "", r["debate_id"] or r["debate"] or r["doc_id"])
        groups.setdefault(k, []).append(r)
    for (chamber, debate_id), rs in groups.items():
        areas = sorted({a for r in rs for a in ce.areas_of(r["areas"])})
        tiers = [r["tier"] for r in rs if r["tier"]]
        days = sorted({r["date"] for r in rs if r["date"]})
        names = []
        for r in rs:
            n = r["speaker"] or "an unnamed speaker"
            if n not in names:
                names.append(n)
        lines = []
        for r in rs[:MAX_SPEAKERS]:
            line = said.get(country_whylines.item_key(cc, "speech", r["speech_id"]))
            if line:
                lines.append("{0}{1}: {2} (“{3}”)".format(
                    _speaker(r), " ({0})".format(ce.short_date(r["date"])) if len(days) > 1 else "",
                    line.rstrip("."), ce.clip(ce.clean(r["excerpt"]), WHYLINE_EXCERPT)))
                continue
            lines.append("{0}{1}: “{2}”".format(
                _speaker(r), " ({0})".format(ce.short_date(r["date"])) if len(days) > 1 else "",
                ce.clip(ce.clean(r["excerpt"]), EXCERPT)))
        if len(rs) > MAX_SPEAKERS:
            lines.append("And {0} more speech(es) on our ground in this debate, in the store."
                         .format(len(rs) - MAX_SPEAKERS))
        take = "{0} speech{1} on our ground{2}{3}, each matched in its own words: {4}".format(
            len(rs), "" if len(rs) == 1 else "es", " ({0})".format(chamber) if chamber else "",
            " on {0}".format(", ".join(ce.short_date(d) for d in days)) if len(days) > 1 else "",
            ", ".join(names[:8]) + (" and others" if len(names) > 8 else ""))
        key = "debate-" + short_id(chamber, debate_id)
        out.append(ce.item(cc, "speech", key, days[-1] if days else rs[0]["date"],
                           rs[0]["debate"] or "(debate title not published)", areas,
                           min(tiers) if tiers else None, False, url=rs[-1]["url"],
                           lines=lines, terms=rs[0]["matched_terms"], takeaway=take))
    # A question asked before the window whose ANSWER came in it is an item
    # too (21 October 2026, branch pq-answers-fix: answers take months, so
    # most arrive for questions the edition listed weeks ago, or never did,
    # QUESTIONS_FROM); it keeps its asked date and its line says when it
    # was answered (src/pq_answers.annotate).
    answered_sql = ""
    if _has_pq_answers(conn):
        answered_sql = (" OR question_id IN (SELECT question_key FROM pq_answers WHERE cc=? AND "
                        "status IN ('answered', 'partial') AND {0})".format(ce.window_sql("answered")))
    for r in ce.rows(conn, "SELECT * FROM {0}_questions WHERE ({1}){2} ORDER BY date, question_id"
                     .format(cc, ce.window_sql("date"), answered_sql),
                     (since, until) + ((cc, since, until) if answered_sql else ())):
        watched = r["question_id"] in wl
        if not ce.on_ground(r["areas"], watched):
            continue
        what = QUESTION_KINDS.get(r["kind"], (r["kind"] or "Question").capitalize())
        take = what
        if r["asker"]:
            take += " from {0}{1}".format(r["asker"], " ({0})".format(r["party"])
                                          if r["party"] else "")
        if r["addressee"]:
            asked = [a.strip() for a in r["addressee"].split(";") if a.strip()]
            take += " to {0}{1}".format("; ".join(asked[:2]), " and {0} more".format(
                len(asked) - 2) if len(asked) > 2 else "")
        answered = r["answered"]
        if answered and re.match(r"\d{4}-\d{2}-\d{2}", answered):
            take += "; answered {0}".format(ce.short_date(answered[:10]))
        elif answered == "untracked":
            pass
        elif answered:
            take += "; answered"
        else:
            take += "; no answer recorded yet"
        out.append(ce.item(cc, "question", r["question_id"], r["date"], r["title"],
                           ce.areas_of(r["areas"]), r["tier"], watched, url=r["url"],
                           terms=r["matched_terms"], takeaway=ce.clip(take, 300)))
    return out


def coverage_lines(conn, cc, since, until):
    """What was read in the window: English lines for the edition's Coverage.
    [] when the country has no such tables or read nothing in the window."""
    from src import country_edition as ce
    if cc in LEGACY:
        return []
    out = []
    for feed, what, unit in (("speeches", "Said in the chamber", "speeches"),
                             ("questions", "Questions", "questions")):
        got = ce.rows(conn, "SELECT COUNT(*), COALESCE(SUM(segments),0), COALESCE(SUM(matched),0),"
                            " SUM(status='partial') FROM {0}_record_reads WHERE feed=? AND {1}"
                      .format(cc, ce.window_sql("date")), (feed, since, until))
        if not got or not got[0][0]:
            continue
        n, segs, matched, partial = got[0][0], got[0][1], got[0][2], got[0][3] or 0
        line = "{0}: {1} {2} read in the window, {3} {4} in them, {5} on our ground".format(
            what, n, "report(s)" if feed == "speeches" else "batch(es)", segs, unit, matched)
        if feed == "speeches":
            line += " (each speech matched in its own words, never the whole sitting)"
        if partial:
            line += "; {0} read only in part (a time budget), to finish next run".format(partial)
        out.append(line + ".")
    return out


# --- the run loop every tools/<cc>_chamber.py shares ---------------------------------

class Run:
    """What a country's fetch functions are handed: the store, the client, the
    window, the time budget, the taxonomies, and the counters the summary and
    the exit code read. A fetch function calls the store_* functions through
    `speech()` / `question()` and reports trouble with `gap()`; it checks
    `budget.exhausted()` between documents and marks a document it could not
    finish 'partial' so the next run reads it again whole."""

    def __init__(self, cc, conn, client, today, since, budget, taxes, dry_run=False, log=print):
        self.cc, self.conn, self.client, self.today = cc, conn, client, today
        self.since, self.budget, self.taxes = since, budget, taxes
        # The end of the window, when the history backfill reads a past
        # period (--until, 23 October 2026: Chris, "backfill everyone back to
        # 2010"). None: up to today. Only the steps that can bound a list by
        # date honour it (Netherlands, Brazil); run.today stays the day the
        # rows are stamped.
        self.until = None
        # An earlier term or legislature (--term, the history backfill): only
        # the steps that take one read it; None is the current.
        self.term = None
        self.dry_run, self.log = dry_run, log
        self.docs = self.segments = self.speeches = self.questions = self.gaps = 0
        # Gaps the source itself holds (27 October 2026, Chris approved): a
        # rerun would record them again (src/history_backfill.PERMANENT_MARK).
        self.permanent_gaps = 0
        self.stopped = False

    def gap(self, detail, permanent=False):
        """Record a gap. permanent=True: the source's own, a rerun of the same
        files would record it again (a speaker id no roster has, a cell the
        source truncates); anything else (a fetch failure, a refusal, a
        roster not read) is transient and the period is retried."""
        self.gaps += 1
        self.permanent_gaps += bool(permanent)
        gap(self.conn, "{0}-chamber".format(self.cc), detail, self.log)

    def only_permanent_gaps(self):
        """True when this run recorded gaps and every one was permanent."""
        return bool(self.gaps) and self.gaps == self.permanent_gaps

    def speech(self, rec, match):
        self.speeches += 1
        if not self.dry_run:
            store_speech(self.conn, self.cc, rec, match, self.today)

    def question(self, rec, match):
        self.questions += 1
        if not self.dry_run:
            store_question(self.conn, self.cc, rec, match, self.today)

    def read(self, doc_id, feed, date, version, segments, matched, chars, status="read"):
        self.docs += 1
        self.segments += segments
        if not self.dry_run:
            mark_read(self.conn, self.cc, doc_id, feed, date, version, segments, matched, chars,
                      self.today, status)
            self.conn.commit()

    def out_of_time(self, what, done):
        if self.budget.exhausted():
            if not self.stopped:
                self.log(self.budget.disclose(what, done))
            self.stopped = True
            return True
        return False


def reclassify(conn, cc, taxes=None, log=print, route=None):
    """Re-derive stored speeches' and questions' areas, offline, after a
    taxonomy change. Rows that fall off our ground keep their (now empty)
    areas: rows are never deleted here, and the edition skips them."""
    taxes = taxes if taxes is not None else load_taxonomies(cc)
    changed = 0
    mine = tables(cc)
    speeches_sql = ("SELECT speech_id, debate, text, areas FROM {0}_speeches".format(cc)
                    if "{0}_speeches".format(cc) in mine else "SELECT 1, 2, 3, 4 WHERE 0")
    questions_sql = ("SELECT question_id, title, text, areas FROM {0}_questions WHERE kind IS NULL OR kind NOT LIKE '%-replaced'".format(cc)
                     if "{0}_questions".format(cc) in mine else "SELECT 1, 2, 3, 4 WHERE 0")
    for sid, debate, text, areas in conn.execute(speeches_sql).fetchall():
        use, words = route(text) if route else (taxes, text)
        m = classify_speech(use, words, classify_title(taxes, debate))
        new = dumps(m.areas)
        changed += new != (areas or "[]")
        conn.execute("UPDATE {0}_speeches SET areas=?, matched_terms=?, tier=?, excerpt=? "
                     "WHERE speech_id=?".format(cc),
                     (new, json.dumps(m.terms, ensure_ascii=False), m.tier, m.excerpt, sid))
    for qid, title, text, areas in conn.execute(questions_sql).fetchall():
        m = classify_question(taxes, title, text)
        new = dumps(m.areas)
        changed += new != (areas or "[]")
        conn.execute("UPDATE {0}_questions SET areas=?, matched_terms=?, tier=? "
                     "WHERE question_id=?".format(cc),
                     (new, json.dumps(m.terms, ensure_ascii=False), m.tier, qid))
    conn.commit()
    log("{0}-chamber: reclassified; {1} row(s) changed area".format(cc, changed))
    return changed


def main(cc, steps, argv=None, lookback_days=21, budget_seconds=900.0, doc=None,
         configure=None, route=None):
    """The entry point of tools/<cc>_chamber.py. `steps` is {'speeches': fn,
    'questions': fn}, each fn(run) fetching and storing its feed.

    Exit codes, as the weekly jobs read them: 0 all read; 3 stored what it
    could and recorded gaps (the job still publishes); 1 nothing usable."""
    import argparse
    import datetime
    from src import db, drain
    from src.http import HttpClient
    from src.robots_guard import guard
    ap = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--since", help="ISO date; default {0} days back (documents dated "
                                    "after it are read or re-read)".format(lookback_days))
    ap.add_argument("--only", choices=sorted(steps), help="one feed only")
    ap.add_argument("--term", help="an earlier term or legislature for the steps that take one "
                                   "(the history backfill): Poland's Sejm term, ...")
    ap.add_argument("--until", help="ISO date: the window's end, for a past period (the history "
                                    "backfill); honoured by the steps that can bound a list")
    ap.add_argument("--budget-seconds", type=float, default=budget_seconds)
    ap.add_argument("--dry-run", action="store_true", help="fetch and count; store nothing")
    ap.add_argument("--reclassify", action="store_true", help="re-derive areas, offline")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    taxes = load_taxonomies(cc)
    if args.reclassify:
        reclassify(conn, cc, taxes, route=route)
        return 0
    # A daily sweep reads back to the last good run (src/sweep.py, 16 December
    # 2026); the weekly keeps lookback_days.
    from src import sweep
    since = args.since or (datetime.date.today()
                           - datetime.timedelta(days=sweep.days(lookback_days, conn))).isoformat()
    if not args.since and not conn.execute(
            "SELECT 1 FROM {0}_record_reads LIMIT 1".format(cc)).fetchone():
        since = min(since, FIRST_RUN_FROM)
        print("{0}-chamber: first run, reading from {1}".format(cc, since))
    client = guard(HttpClient(raw_dir=args.raw_dir), 'chamber-store')
    if configure:
        configure(client)
    run = Run(cc, conn, client, today, since, drain.Budget(args.budget_seconds), taxes,
              dry_run=args.dry_run)
    run.until = args.until
    run.term = args.term
    # The questions' one-off backfill (QUESTIONS_FROM): never with an explicit
    # --since, and its step goes first so the speeches cannot spend its time.
    back_to = questions_from(cc)
    backfill = (not args.since and not sweep.daily() and "questions" in steps
                and questions_backfill_due(conn, cc) and since > back_to)
    order = list(steps.items())
    if backfill:
        order.sort(key=lambda kv: kv[0] != "questions")
    broke = False
    for name, fn in order:
        if args.only and name != args.only:
            continue
        if run.budget.exhausted():
            run.log("  {0}-chamber: no time left for {1}; next run".format(cc, name))
            break
        filling = backfill and name == "questions"
        if filling:
            run.since = back_to
            run.log("  {0}-chamber: questions read back to {1} once ({2})".format(
                cc, back_to, "the term's start" if cc in QUESTIONS_TERM_FROM else "QUESTIONS_FROM"))
        done, gaps_before = False, run.gaps
        try:
            fn(run)
            # Done only when the step finished in its budget with no new gap
            # (a list that failed is read again next run, 22 October 2026).
            done = not run.stopped and run.gaps == gaps_before
        except Exception as exc:                    # noqa: BLE001
            broke = True
            run.gap("{0} failed: {1}: {2}".format(name, type(exc).__name__, str(exc)[:160]))
        if filling:
            run.since = since
            if done and not args.dry_run:
                mark_read(conn, cc, backfill_doc(cc), "questions", today, None, 0, 0, 0,
                          today)
            elif not done:
                run.log("  {0}-chamber: the questions backfill did not finish; next run "
                        "again".format(cc))
        if not args.dry_run:
            conn.commit()
    if not args.dry_run:
        from src import former_members
        n = former_members.fill(conn, cc)
        conn.commit()
        if n:
            print("  {0}-chamber: {1} stored speech(es) given their speaker's party".format(cc, n))
    print("{0}-chamber: {1} document(s) read since {2}, {3} segment(s) in them; {4} speech(es) "
          "and {5} question(s) on our ground{6}; {7} gap(s){8}.".format(
              cc, run.docs, since, run.segments, run.speeches, run.questions,
              " (dry run, nothing stored)" if args.dry_run else "", run.gaps,
              "; stopped by the time budget, the rest next run" if run.stopped else ""))
    # A past period (--until, the history backfill) is not the weekly's
    # step: its heartbeat is left alone.
    if not args.dry_run and not run.gaps and not args.until and not args.term:
        stamp(conn, heartbeat(cc), today,
              "step heartbeat: tools/{0}_chamber.py".format(cc))
        conn.commit()
    conn.close()
    if run.gaps:
        # A past period whose list was gone through to its end, every document
        # left in it broken at the source (Honduras's five 404s, Chile's seven
        # 500s of 2026), is gaps, not a failure: exit 1 stopped the history
        # backfill there and no older year was ever tried (14 December 2026).
        # A host that refuses us still stops it, by the breaker's own line.
        past = (args.until or args.term) and not broke
        if past and not run.stopped and run.only_permanent_gaps():
            # Every gap the source's own (a Diario taken down with no copy,
            # 24 December 2026): the history backfill closes the period.
            from src import history_backfill as hb
            print(hb.permanent_line(run.gaps, "documents gone from the source"))
        return 3 if (run.docs or run.speeches or run.questions or past) else 1
    return 0
