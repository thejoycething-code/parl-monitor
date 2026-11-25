"""The stance pass for twenty editions: where a member stands, from their own
words (23 October 2026: Chris, "Do whatever else is possible for parity").

Canada (tools/ca_stance.py) and Germany (tools/de_stance.py) read a member's
own speeches and written questions onto the -2..+2 gradient with the free
session judge, and the readings place members on the 5CA where no signed
reading does. This is the same pass for the other editions, ONE module with
a small adapter per store instead of twenty copies:

    us  Congressional Record speeches (us_record_speeches; the matched
        passage only, the full speech is not stored)
    ie  Oireachtas debates (ie_speeches, passage only) and parliamentary
        questions (ie_questions, the question's own words)
    au  Hansard (au_speeches, passage only)
    eu  plenary speeches (eu_speeches, passage only) and written questions
        (eu_pqs, the title only)
    fr es it pt nl be at ch pl sk hr hu br ar
        the chamber layer's <cc>_speeches (the whole speech) and
        <cc>_questions (src/chamber_store.py), Slovakia's interpellations
        (sk_interpellations, the subject) and Spain's historic questions
        (es_hist_questions, the title)
    mx  nothing stored yet: no speech or question layer (listed, empty)
    latam
        Peru's congressional questions (pe_questions, the summary),
        Uruguay's and Bolivia's (uy_questions, bo_questions), Panama's
        bills by their first proponent (pa_bills) and Honduras's agenda
        items by their author (hn_agenda_items). Since 25 November 2026
        Uruguay, Bolivia, Panama and Honduras have words-only 5CA sheets
        (src/country5ca.WORDS_ONLY): these readings are all that places
        anyone there.

Canada and Germany keep their own passes (tools/ca_stance.py,
tools/de_stance.py); nothing here reads or writes their refs.

ON OUR GROUND AND ON A SHEET. An item is queued only when (1) its areas,
less migration (stance.HIDDEN_AREAS) and areas with no stated position
(stance.positioned), leave something to place against, and (2) it is
attributed to a member of the country's 5CA roster: the source's own
member id, else the name as printed (src/country_live.match_member, the
words-since-the-last-vote matcher). A minister or other government speaker
is not a member voting in the chamber (src/country_since_vote.is_government)
and is never queued: a reading of them would place nobody.

THE WHOLE TEXT WHERE WE HOLD IT. tools/de_stance.py says why (Lord Farmer's
excerpt read as support for the bill his speech opposed): stance.
_evidence_text centres its window on the excerpt inside the full text. Where
a store holds only the matched passage (US, IE, AU, EU speeches) the item
says so to the judge, and its reading is a weaker kind, 'excerpt', below a
whole speech in placement (READ_TIER). A question held only as a title or
summary says so too.

REFS are '<cc>-speech:<id>', '<cc>-question:<id>' and, for Slovakia,
'sk-interpellation:<id>', stored in the shared `stance` table as the UK,
Germany and Canada store theirs (model 'claude-code-session').

FREE ONLY. No paid path here at all. tools/stance_pass.py --queue-out /
--queue-in is run by tools/session_judge.sh with uk_stance_judge.
STANCE_PROMPT from the Sunday editions-session-judge job
(jobs/editions-session-judge.sh), at most STANCE_PASS_MAX items a run, in a
fair order: whole speeches before passages, passages before questions, and
within each the countries in turn, newest first, so no one country's
backlog starves the rest.

WHAT IT CHANGES. The readings are AUTOMATIC: the judge's, never signed off.
They place a member on the 5CA by Canada's rule (tools/ca_5ca.py, after
Germany's tools/de_5ca.place), applied by `finish_row` below in every 5CA
builder (src/country5ca.py, tools/us_5ca.py, tools/ie_5ca.py,
tools/au_5ca.py; tools/make_eu_5ca.py through `read_column`):
    1. a SIGNED act (a confirmed vote, derived vote or sponsorship reading)
       decides as before: nothing a reading says moves it;
    2. else readings decide, the strongest tier present (a whole speech,
       then a passage, then a question), by Germany's side rule;
    3. else an automatic vote verdict, as before.
A row a reading decides carries [SPEECH READING] after the name (Canada's
label), and its Based on says "automatic, not signed off". The member
profiles (src/member_profiles.py) show it on "## 5CA placement".
"""

from __future__ import annotations

import dataclasses
import json
import re
from typing import Optional

from src import readings5ca as r5
from src import stance

SESSION_MODEL = "claude-code-session"
QUEUE_MARKER = "<!-- stance-pass-session-queue v1 -->"

# The twenty editions, in the order --pending lists them.
EDITIONS = ("us", "ie", "au", "eu", "fr", "es", "it", "pt", "nl", "be", "at", "ch", "pl",
            "sk", "hr", "hu", "br", "ar", "mx", "latam")
LATAM = ("pe", "uy", "bo", "pa", "hn")     # the Latam monitor's stores with members' own words
COMMON = ("fr", "it", "pt", "nl", "be", "at", "ch", "pl", "sk", "hr", "hu", "br", "ar")

NAMES = {"us": "United States Congress", "ie": "Oireachtas (Ireland)", "au": "Parliament of Australia",
         "eu": "European Parliament", "fr": "French Parliament", "es": "Cortes Generales (Spain)",
         "it": "Italian Parliament", "pt": "Assembleia da República (Portugal)",
         "nl": "Dutch Parliament", "be": "Belgian Chamber", "at": "Austrian Parliament",
         "ch": "Swiss Federal Assembly", "pl": "Polish Sejm", "sk": "National Council of Slovakia",
         "hr": "Croatian Sabor", "hu": "Hungarian National Assembly", "br": "Brazilian Congress",
         "ar": "Argentine Congress", "mx": "Mexican Congress", "pe": "Congress of Peru",
         "uy": "Uruguayan General Assembly", "bo": "Plurinational Legislative Assembly of Bolivia",
         "pa": "National Assembly of Panama", "hn": "National Congress of Honduras"}

# Placement tiers (Germany's tools/de_5ca.TIER, Canada's READ_TIER): a whole
# speech over the matched passage alone, both over a question.
READ_TIER = {"speech": 2, "excerpt": 1, "question": 0}
READ_LABEL = {"speech": "a speech reading (stance pass, automatic, not signed off)",
              "excerpt": "a reading of a speech's matched passage (stance pass, automatic, "
                         "not signed off)",
              "question": "a question reading (stance pass, automatic, not signed off)"}
READ_TAG = " [SPEECH READING]"
READ_NOTE = ("Rows marked [SPEECH READING] are placed by the stance pass's AUTOMATIC readings of the "
             "member's own speeches or questions (src/stance_pass.py, the free session judge, not "
             "signed off), only where no signed reading places them.")
# The queue's order: whole speeches, then passages, then questions with
# their text, then those held as a title or summary only.
RANK = {("speech", False): 0, ("excerpt", False): 1, ("question", False): 2, ("question", True): 3}


@dataclasses.dataclass
class Source:
    cc: str              # the store's country code (pe, uy, bo for the Latam edition)
    edition: str         # the edition it reports under
    noun: str            # the ref's noun: speech, question, interpellation
    kind: str            # speech | excerpt | question (READ_TIER)
    sql: str             # id, date, chamber, who, party, member, subject, text, excerpt, areas, role
    roster: Optional[str]  # how members are keyed: c5, us, ie, au, eu, or None (no 5CA)
    title_only: bool = False

    def ref(self, item_id):
        # Whitespace becomes '_' (France's "QE 17978", Peru's "PI 00295/2026"):
        # a queue item's id is one token (uk_stance_judge.read_queue).
        return "{0}-{1}:{2}".format(self.cc, self.noun, re.sub(r"\s+", "_", str(item_id).strip()))

    @property
    def prefix(self):
        return "{0}-{1}:".format(self.cc, self.noun)


def _common_speeches(cc):
    return Source(cc, cc, "speech", "speech",
                  "SELECT speech_id AS id, date, chamber, speaker AS who, party, person_id AS member, "
                  "debate AS subject, text, excerpt, areas, role FROM {0}_speeches".format(cc), "c5")


def _common_questions(cc):
    # Most chamber collectors hold a question's title only; a row with text
    # is read whole (title_only is decided per row, below).
    return Source(cc, cc, "question", "question",
                  "SELECT question_id AS id, date, NULL AS chamber, asker AS who, party, NULL AS member, "
                  "title AS subject, text, NULL AS excerpt, areas, kind AS role "
                  "FROM {0}_questions".format(cc), "c5")


SOURCES = (
    [Source("us", "us", "speech", "excerpt",
            "SELECT speech_key AS id, date, chamber, COALESCE(name, speaker) AS who, party, "
            "bioguide AS member, title AS subject, NULL AS text, excerpt, areas, sub_class AS role "
            "FROM us_record_speeches", "us"),
     Source("ie", "ie", "speech", "excerpt",
            "SELECT speech_key AS id, date, chamber, speaker AS who, party, member_code AS member, "
            "COALESCE(section_title, committee) AS subject, NULL AS text, excerpt, areas, role "
            "FROM ie_speeches", "ie"),
     Source("ie", "ie", "question", "question",
            "SELECT question_key AS id, date, 'dail' AS chamber, asker AS who, party, "
            "member_code AS member, heading AS subject, question AS text, NULL AS excerpt, areas, "
            "qtype AS role FROM ie_questions", "ie"),
     Source("au", "au", "speech", "excerpt",
            "SELECT speech_key AS id, date, chamber, name AS who, party, person_id AS member, "
            "COALESCE(minor_heading, major_heading) AS subject, NULL AS text, excerpt, areas, "
            "kind AS role FROM au_speeches", "au"),
     Source("eu", "eu", "speech", "excerpt",
            "SELECT s.speech_id AS id, s.date, 'ep' AS chamber, m.name AS who, m.group_label AS party, "
            "s.person_id AS member, s.debate AS subject, NULL AS text, s.excerpt, s.areas, "
            "NULL AS role FROM eu_speeches s LEFT JOIN eu_meps m ON m.person_id = s.person_id", "eu"),
     Source("eu", "eu", "question", "question",
            "SELECT q.identifier AS id, q.date, 'ep' AS chamber, m.name AS who, m.group_label AS party, "
            "q.asker AS member, q.title AS subject, NULL AS text, NULL AS excerpt, q.areas, "
            "NULL AS role FROM eu_pqs q LEFT JOIN eu_meps m ON m.person_id = q.asker", "eu",
            title_only=True)]
    + [_common_speeches(cc) for cc in COMMON]
    + [_common_questions(cc) for cc in COMMON]
    + [Source("sk", "sk", "interpellation", "question",
              "SELECT int_id AS id, submitted AS date, 'nrsr' AS chamber, questioner AS who, "
              "NULL AS party, NULL AS member, subject, NULL AS text, NULL AS excerpt, areas, "
              "'interpellation' AS role FROM sk_interpellations", "c5", title_only=True),
       Source("es", "es", "question", "question",
              "SELECT question_key AS id, date, 'congreso' AS chamber, asker AS who, NULL AS party, "
              "NULL AS member, title AS subject, NULL AS text, NULL AS excerpt, areas, "
              "status AS role FROM es_hist_questions", "c5", title_only=True),
       Source("pe", "latam", "question", "question",
              "SELECT question_key AS id, date, chamber, askers AS who, NULL AS party, "
              "asker_keys AS member, addressee AS subject, summary AS text, NULL AS excerpt, areas, "
              "NULL AS role FROM pe_questions", "c5", title_only=True),
       Source("uy", "latam", "question", "question",
              "SELECT question_key AS id, date, chamber, autores AS who, NULL AS party, NULL AS member, "
              "organismo AS subject, tema AS text, NULL AS excerpt, areas, NULL AS role "
              "FROM uy_questions", "c5", title_only=True),
       Source("bo", "latam", "question", "question",
              "SELECT question_key AS id, date, chamber, askers AS who, NULL AS party, "
              "CASE WHEN askers LIKE '%/%' THEN askers ELSE asker_keys END AS member, "
              "addressee AS subject, summary AS text, NULL AS excerpt, areas, "
              "NULL AS role FROM bo_questions", "c5", title_only=True),
       # Words-only sheets (25 November 2026, src/country5ca.WORDS_ONLY): a
       # bill's title by its first proponent (Panama, 'H.D' the deputy's
       # title, dropped), and an agenda item by its named author (Honduras).
       # Read like a question held as a title: the lowest tier.
       Source("pa", "latam", "bill", "question",
              "SELECT ficha AS id, presented AS date, 'asamblea' AS chamber, "
              "TRIM(CASE WHEN instr(REPLACE(proponent, 'H.D ', ''), ',') > 0 "
              "THEN substr(REPLACE(proponent, 'H.D ', ''), 1, instr(REPLACE(proponent, 'H.D ', ''), ',') - 1) "
              "ELSE REPLACE(proponent, 'H.D ', '') END) AS who, NULL AS party, NULL AS member, "
              "'bill' AS subject, title AS text, NULL AS excerpt, areas, NULL AS role FROM pa_bills",
              "c5", title_only=True),
       Source("hn", "latam", "bill", "question",
              "SELECT room_item_id AS id, substr(first_seen, 1, 10) AS date, 'congreso' AS chamber, "
              "author_name AS who, NULL AS party, NULL AS member, item_type AS subject, name AS text, "
              "NULL AS excerpt, areas, NULL AS role FROM hn_agenda_items "
              "WHERE author_name IS NOT NULL AND author_name != ''", "c5", title_only=True)])

NOUN_LABEL = {"interpellation": "INTERPELLATION", "bill": "BILL PROPOSED"}
QUESTION_TEXT_MIN = 200   # shorter than this, a question's "text" is a rubric or a title
PREFIXES = tuple(sorted({s.prefix for s in SOURCES}))
_VALID_DATE = re.compile(r"^(19|20)\d\d-\d\d-\d\d")


def sources(edition=None, cc=None):
    return [s for s in SOURCES if (edition is None or s.edition == edition) and (cc is None or s.cc == cc)]


def _one(text):
    return " ".join(str(text or "").split())


def _date(raw):
    raw = str(raw or "")
    return raw[:10] if _VALID_DATE.match(raw) else ""


def _areas(raw):
    try:
        got = json.loads(raw or "[]") if isinstance(raw, str) else (raw or [])
    except (TypeError, ValueError):
        return []
    areas = []
    for a in got if isinstance(got, list) else []:
        try:
            areas.append(int(a))
        except (TypeError, ValueError):
            continue
    hidden = set(stance.HIDDEN_AREAS)
    return [a for a in stance.positioned(sorted(set(areas))) if a not in hidden]


def _rows(conn, sql):
    try:
        cur = conn.execute(sql)
    except Exception:                                   # noqa: BLE001 - a store without the table
        if "m.group_label" not in sql:
            return []
        # eu_meps gains group_label from the EP roster collector; a store
        # without it still reads the items, without the group.
        return _rows(conn, sql.replace("m.group_label", "NULL"))
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _json_first(raw):
    try:
        got = json.loads(raw) if isinstance(raw, str) and raw.startswith("[") else raw
    except ValueError:
        return raw
    if isinstance(got, list):
        return got[0] if len(got) == 1 else None
    return got


# A printed asker with co-signers after the first name (13 November 2026):
# "Alicja Łepkowska-Gołaś and 3 other(s)" (the Sejm's interpellations, Brazil's
# requerimentos), "Blanco y otros", "Silva e outros". The first-named member is
# the asker; until this was stripped, 282 Polish and 58 Brazilian questions on
# our ground matched nobody and were never read ("not on the roster").
COSIGNERS = re.compile(r"\s+(?:and \d+ others?(?:\(s\))?|y otros|e outros|et al\.?)\s*$", re.I)


def _first_asker(who):
    return COSIGNERS.sub("", who).strip() if isinstance(who, str) else who


def _display(raw):
    """A printed name, or a JSON list of names (Peru, Bolivia) joined."""
    if isinstance(raw, str) and raw.startswith("["):
        try:
            return ", ".join(_one(x) for x in json.loads(raw) if x)
        except ValueError:
            pass
    return _one(raw)


# Panama's roster prints a deputy by a short name ('YARELIS RODRÍGUEZ') and
# its bills by the full one ('H.D YARELIS ANAYANSI RODRÍGUEZ BATISTA'): there,
# a roster name of two words or more all within the printed name, and only
# one such, is the member (25 November 2026, the words-only sheets).
SHORT_ROSTER_NAMES = ("pa", "hn", "uy", "bo")


def _short_name(ros, who):
    from src import country_debatepack as dp
    want = dp.name_tokens(who or "")
    hits = [m for m in ros.values()
            if len(dp.name_tokens(m.get("name"))) >= 2 and dp.name_tokens(m.get("name")) <= want]
    if len(hits) == 1:
        return hits[0], "short name"
    return None, "ambiguous name" if hits else "not on the roster"


class Members:
    """Who an item belongs to, keyed as that country's 5CA roster keys them.
    One instance per run: the rosters are read once."""

    SQL = {"us": "SELECT bioguide AS k, name FROM us_members",
           "ie": "SELECT member_code AS k, name FROM ie_members",
           "au": "SELECT person_id AS k, name FROM au_members",
           "eu": "SELECT person_id AS k, name FROM eu_meps"}

    def __init__(self, conn):
        self.conn = conn
        self._cache = {}

    def roster(self, kind, cc):
        key = (kind, cc)
        if key not in self._cache:
            if kind == "c5":
                from src import country_debatepack as dp
                try:
                    self._cache[key] = dp.roster(self.conn, cc)
                except Exception:                       # noqa: BLE001 - a store without the tables
                    self._cache[key] = {}
            else:
                self._cache[key] = {str(r["k"]): r for r in _rows(self.conn, self.SQL[kind])}
        return self._cache[key]

    def key(self, src, row):
        """(member key, name) or (None, why)."""
        if src.roster is None:
            return None, "no 5CA for this store"
        ros = self.roster(src.roster, src.cc)
        if src.roster != "c5":
            k = str(row.get("member") or "")
            return (k, ros[k].get("name")) if k in ros else (None, "not on the roster")
        from src import country_live as cl
        from src import country_since_vote as csv_
        if csv_.is_government(row.get("role")):
            return None, "government"
        member_id = _json_first(row.get("member"))
        who = _first_asker(_json_first(row.get("who")))
        m, how = cl.match_member(ros, who, row.get("party"), member_id)
        if m is None and how == "not on the roster" and src.cc in SHORT_ROSTER_NAMES:
            m, how = _short_name(ros, who)
        if m is None:
            return None, how
        return str(m["member_id"]), m.get("name")


@dataclasses.dataclass
class Item:
    ref: str
    source: Source
    date: str
    member: Optional[str]
    name: Optional[str]
    chamber: Optional[str]
    areas: list
    evidence: stance.Evidence
    title_only: bool
    why_not: Optional[str] = None        # why it is not queued (no member, no 5CA)

    @property
    def rank(self):
        return RANK[(self.source.kind, self.title_only)]


def items(conn, members=None, editions=None, unscored_only=True):
    """Every stance-pass item on our ground, as Items (queueable or not)."""
    stance.ensure_table(conn)
    done = readings(conn) if unscored_only else {}
    members = members or Members(conn)
    out = []
    for src in SOURCES:
        if editions and src.edition not in editions:
            continue
        for r in _rows(conn, src.sql):
            if r.get("id") in (None, ""):
                continue
            ref = src.ref(r["id"])
            if ref in done:
                continue
            areas = _areas(r.get("areas"))
            if not areas:
                continue
            text = _one(r.get("text"))
            subject = _one(r.get("subject"))
            title_only = src.title_only
            if src.kind == "question" and (not text or (src.cc in COMMON and len(text) < QUESTION_TEXT_MIN)):
                # France stores a rubric ("famille") and Belgium the title's
                # French translation where the question's words would be:
                # not the member's own words, so the item is the title.
                title_only = True
                text = subject + (" / " + text if text and text != subject else "")
            key, name = members.key(src, r)
            why_not = None if key else name
            who = name or _display(r.get("who")) or "?"
            line = "{0}{1}, {2} ({3}){4}, {5}: {6}".format(
                who, " ({0})".format(_one(r.get("party"))) if r.get("party") else "",
                {"speech": "a speech", "excerpt": "a speech", "question": "a question"}[src.kind]
                if src.noun != "interpellation" else "an interpellation",
                NAMES.get(src.cc, src.cc), " " + str(r["chamber"]) if r.get("chamber") else "",
                _date(r.get("date")) or "?", subject[:120])
            if src.kind == "excerpt":
                line += " [the matched passage only: the full speech is not stored]"
            elif title_only:
                line += " [the title or summary only: the full question is not stored]"
            ev = stance.Evidence(ref=ref, kind="speech" if src.kind != "question" else "question",
                                 line=line, areas=areas, text=text,
                                 excerpt=_one(r.get("excerpt")) if src.kind != "question" else text[:400])
            out.append(Item(ref, src, _date(r.get("date")), key, name, r.get("chamber"), areas, ev,
                            title_only, why_not))
    return out


def queue_order(got):
    """Queueable items in the fair order: by RANK, then the countries in turn
    (round robin, newest first within each), then the date."""
    by = {}
    for it in got:
        if it.why_not is None:
            by.setdefault((it.rank, it.source.cc), []).append(it)
    keyed = []
    for (rank, cc), lst in by.items():
        lst.sort(key=lambda i: (i.date, i.ref), reverse=True)
        for n, it in enumerate(lst):
            keyed.append(((rank, n, cc), it))
    keyed.sort(key=lambda p: p[0])
    return [it for _, it in keyed]


def readings(conn, prefixes=PREFIXES):
    """{ref: (stance, why)} for every stance-pass reading stored."""
    try:
        where = " OR ".join("ref LIKE ?" for _ in prefixes)
        return {r[0]: (r[1], r[2]) for r in conn.execute(
            "SELECT ref, stance, why FROM stance WHERE " + where, [p + "%" for p in prefixes])}
    except Exception:                                   # noqa: BLE001 - no stance table
        return {}


def tag(reading):
    """'stance pass +2: why' for a sheet line, or None."""
    if not reading or reading[0] is None:
        return None
    why = _one(reading[1])[:120]
    return "stance pass {0:+d}{1}".format(int(reading[0]), ": " + why if why else "")


def member_reads(conn, cc, area, members=None):
    """{member key: [(stance, date, line, kind)]}: the stored readings of one
    store's items on `area`, keyed as the country's 5CA roster keys members.
    For the 5CA builders, which take only the members of the sheet's own
    chamber from it."""
    read = readings(conn, tuple(s.prefix for s in sources(cc=cc)))
    if not read:
        return {}
    members = members or Members(conn)
    out = {}
    for src in sources(cc=cc):
        for r in _rows(conn, src.sql):
            ref = src.ref(r.get("id"))
            reading = read.get(ref)
            if not reading or reading[0] is None or area not in _areas(r.get("areas")):
                continue
            key, _name = members.key(src, r)
            if not key:
                continue
            date = _date(r.get("date"))
            label = "{0} {1} {2}: \"{3}\" [{4}; automatic, not signed off]".format(
                date or "?", {"speech": "SPEECH", "excerpt": "SPEECH (passage)",
                              "question": "QUESTION"}[src.kind] if src.noun not in NOUN_LABEL
                else NOUN_LABEL[src.noun], r5.clip(r.get("subject"), 60),
                r5.clip(r.get("excerpt") or r.get("text") or r.get("subject"), 100), tag(reading))
            out.setdefault(key, []).append((int(reading[0]), date, label, src.kind))
    return out


def areas_read(conn, cc):
    """The areas on which at least one of this store's items has a reading."""
    read = readings(conn, tuple(s.prefix for s in sources(cc=cc)))
    if not read:
        return set()
    out = set()
    for src in sources(cc=cc):
        for r in _rows(conn, src.sql):
            got = read.get(src.ref(r.get("id")))
            if got and got[0] is not None:
                out.update(_areas(r.get("areas")))
    return out


# --- placement (Canada's rule, tools/ca_5ca.place / read_place) ------------------------

def read_place(items_):
    """(column, deciding reading) over directional readings: Germany's rule
    within the strongest tier present. SIDE: the side with at least two more
    events (same kind, same day = one event), else the most recent reading's
    (a same-day tie to the stronger); COLUMN: the strongest on that side."""
    top = max(READ_TIER[s[3]] for s in items_)
    pool = [s for s in items_ if READ_TIER[s[3]] == top]
    ours = [s for s in pool if s[0] > 0]
    theirs = [s for s in pool if s[0] < 0]
    n_ours = len({(s[3], (s[1] or "")[:10]) for s in ours})
    n_theirs = len({(s[3], (s[1] or "")[:10]) for s in theirs})
    if n_ours - n_theirs >= 2:
        side = ours
    elif n_theirs - n_ours >= 2:
        side = theirs
    else:
        lead = max(pool, key=lambda s: ((s[1] or "")[:10], abs(s[0])))
        side = ours if lead[0] > 0 else theirs
    strong = any(abs(s[0]) >= 2 for s in side)
    positive = side is ours
    column = ("++" if strong else "+") if positive else ("--" if strong else "-")
    return column, max(side, key=lambda s: s[1] or "")


def read_column(read):
    """(column, deciding reading, confidence) from readings alone, or
    (None, None, None) when they place nobody. A whole speech read 0 is
    'neutral (spoke, no stance)'; a passage or a question read 0 says nothing."""
    directional = [s for s in read if s[0]]
    if directional:
        column, decided = read_place(directional)
        against = [s for s in directional if (s[0] > 0) != (decided[0] > 0)]
        if against:
            conf = "conflicting ({0} item{1} point the other way)".format(
                len(against), "s" if len(against) > 1 else "")
        elif len(directional) == 1:
            conf = "thin (only 1 evidence item on record)"
        else:
            conf = "consistent ({0} items)".format(len(directional))
        return column, decided, conf
    neutral = sorted((s for s in read if s[0] == 0 and s[3] == "speech"),
                     key=lambda s: s[1] or "", reverse=True)
    if neutral:
        return "0", neutral[0], "neutral (spoke, no stance)"
    return None, None, None


def finish_row(pid, lines, scored, weights, name, party, where, sitting, cap_note=None,
               today=None, read=()):
    """src/readings5ca.finish_row with the stance pass's readings (`read`:
    [(stance, date, line, kind)] from member_reads) placed by Canada's rule:
    a signed act decides; else the readings; else an automatic verdict.
    Every directional item counts for the MIXED RECORD flag. With no
    readings it is r5.finish_row exactly."""
    read = list(read or ())
    lines = list(lines) + [s[2] for s in read]
    signed = [s for s in scored if s[0] is not None and s[3] != r5.AUTO_KIND]
    column = decided = conf = None
    if read and not signed and (any(s[0] for s in read) or not any(s[0] for s in scored)):
        # Readings over an automatic verdict; a neutral speech only where no
        # automatic verdict points either way either.
        column, decided, conf = read_column(read)
    if not column:
        row = r5.finish_row(pid, lines, scored, weights, name, party, where, sitting,
                            cap_note=cap_note, today=today)
        signs = {(1 if s[0] > 0 else -1) for s in scored + read if s[0]}
        if len(signs) > 1 and not row["conflict"]:
            row["conflict"] = True
            row["comments"].insert(0, "MIXED RECORD: directional evidence on both sides -- read "
                                      "the acts, not the column")
        row["speech_reading"] = False
        return _champion(row, scored, read)
    row = r5.finish_row(pid, lines, [], weights, name, party, where, sitting, today=today)
    row["column"] = column
    if column == "++" and cap_note:
        row["column"], row["capped"] = "+", True
        row["comments"].insert(0, cap_note)
    signs = {(1 if s[0] > 0 else -1) for s in scored + read if s[0]}
    if len(signs) > 1:
        row["conflict"] = True
        row["comments"].insert(0, "MIXED RECORD: directional evidence on both sides -- read the "
                                  "acts, not the column")
    row["based_on"] = stance.based_on(READ_LABEL[decided[3]], (decided[1] or today or "")[:10] or today)
    row["confidence"] = conf
    row["decision_maker"] += READ_TAG
    row["speech_reading"] = True
    return _champion(row, scored, read)


def _champion(row, scored, read):
    """++ is a champion (Chris, 14 November 2026; stance.champion_cap): every
    act with us AND at least three speeches, questions or bills of their own."""
    column, note = stance.champion_cap(row["column"], list(scored) + list(read))
    if note:
        row["column"] = column
        row["comments"].insert(0, note)
    opp = stance.opponent_tag(row["column"], list(scored) + list(read))
    if opp:
        row["comments"].insert(0, opp)
    return row


# --- the session queue -------------------------------------------------------------------

SYSTEM_PROMPT = stance.SYSTEM_PROMPT.replace(
    "You are the stance-classification layer of CitizenGO UK's parliamentary monitor.",
    "You are the stance-classification layer of CitizenGO's parliamentary monitors outside the "
    "UK: the United States, Ireland, Australia, the European Parliament, France, Spain, Italy, "
    "Portugal, the Netherlands, Belgium, Austria, Switzerland, Poland, Slovakia, Croatia, "
    "Hungary, Brazil, Argentina, Mexico and Peru. Each item's line names its parliament. Never "
    "mark a member down for not being British: a matter in these areas in their own country, or "
    "in the EU, is fully in scope. Most texts are in the parliament's own language and have not "
    "been translated: judge them as they stand, and write WHY in ENGLISH. The inputs are a "
    "member's SPEECH (where the line says 'the matched passage only', judge the passage and be "
    "slow to place on it: the speech around it is not stored) or a QUESTION they put to the "
    "government (where the line says 'the title or summary only', that is all there is). Judge "
    "the member's OWN words, never what they quote or the interjections around them; a question "
    "that only seeks information is 0.", 1)
assert SYSTEM_PROMPT != stance.SYSTEM_PROMPT

QUEUE_HEADER_TITLE = "# Stance pass queue (twenty editions)"


def queue_text(chosen, today):
    import uk_stance_judge                              # tools/ on sys.path (tools/stance_pass.py)
    head = uk_stance_judge.HEADER.replace("# UK stance queue", QUEUE_HEADER_TITLE)
    blocks = [head.format(today=today, marker=QUEUE_MARKER, system_prompt=SYSTEM_PROMPT.strip())]
    for it in chosen:
        ev = it.evidence
        blocks += ["### item: {0}".format(ev.ref),
                   "- kind: {0} | areas: {1}".format(
                       "question" if it.source.kind == "question" else "speech",
                       ", ".join(str(a) for a in ev.areas) or "-"),
                   "- line: {0}".format(_one(ev.line)),
                   "- text: {0}".format(_one(stance._evidence_text(ev))),
                   "STANCE: ", "WHY: ", ""]
    return "\n".join(blocks)


def pending(conn, editions=None):
    """{edition: {cc: {speech, excerpt, question, title_only, queueable, not_queued: {why: n}}}}."""
    out = {e: {} for e in (editions or EDITIONS)}
    for it in items(conn, editions=editions):
        d = out.setdefault(it.source.edition, {}).setdefault(it.source.cc, {
            "speech": 0, "excerpt": 0, "question": 0, "title_only": 0, "queueable": 0,
            "not_queued": {}})
        if it.why_not is None:
            d["queueable"] += 1
            d[it.source.kind] += 1
            d["title_only"] += it.title_only
        else:
            d["not_queued"][it.why_not] = d["not_queued"].get(it.why_not, 0) + 1
    return out
