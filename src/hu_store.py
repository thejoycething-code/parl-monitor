"""Tables for the Hungarian monitor, phase 0 (10 October 2026): the Magyar
Közlöny, Hungary's official gazette (tools/hu_gazette.py).

Chris, 10 October 2026 (docs/country-decisions-2026-10-10.md, HU6 "build
now"): the parliament's own site (parlament.hu) answers every client of ours
with a CAPTCHA, and its W-API needs a personal token (HU1), so the first
Hungarian leg is the gazette: what became law, without who voted. See
docs/hungary-scope.md, "Proposed phasing".

SEPARATION GUARANTEE. Nothing outside tools/hu_*.py writes these tables, and
nothing here touches another jurisdiction's table. Created by db.init_db so
every store carries them and db.TABLES stays true.

KEYS.
  * AN ISSUE is '<year>/<serial>', '2026/148': the Magyar Közlöny numbers its
    issues from 1 each year ("Magyar Közlöny 2026. évi 148. szám").
  * AN ENTRY (one line of an issue's contents page, the Tartalomjegyzék) is
    keyed on its OFFICIAL DESIGNATION, verbatim with the spaces normalised:
    '2026. évi LVI. törvény', '22/2026. (V. 27.) OGY határozat',
    '225/2026. (X. 6.) Korm. rendelet', '10/2026. (X. 8.) HM rendelet'. The
    designation is unique: numbers restart each year and the year is in it,
    and a ministry's decrees carry the ministry. Titles are never keys
    ("... módosításáról" opens hundreds of entries a year). An amendment to
    the Fundamental Law has no number; its designation is its own heading,
    'Magyarország Alaptörvényének tizenhetedik módosítása (2026. ...)'.

TYPES (hu_gazette_entries.type), read off the designation:
    act              törvény (an Act of Parliament)
    fundamental_law  Magyarország Alaptörvényének ... módosítása
    ogy_resolution   OGY határozat (a resolution of the Országgyűlés)
    gov_decree       Korm. rendelet (a government decree)
    gov_resolution   Korm. határozat (a government resolution)
    ministerial_decree  any other rendelet (a minister's, the MNB's, an
                     autonomous regulator's: 'BM rendelet', 'SZTFH rendelet')
    ab_decision      AB határozat / AB végzés (the Constitutional Court)
    ke_decision      KE határozat (the President of the Republic)
    pm_decision      ME határozat (the Prime Minister)
    other            anything else (the Kúria's local-government decisions,
                     notices)

HU4 (Chris, 10 October 2026): every amendment to the Fundamental Law goes to
triage whatever its words. Its title names no subject ("Magyarország
Alaptörvényének tizenhetedik módosítása"), so no term can catch it; the
collector stores `rule = 'HU4'` and the edition treats it as watched.

THE PARLIAMENT'S RECORD (HU7, 10 October 2026): members, papers (irományok),
recorded votes and member positions, keyed exactly as the W-API keys them,
so the token's collector (HU1, phase 1) writes the same rows:

  * A MEMBER is the parliament's own identifier, `p_azon` ('a011').
  * A PAPER is its number in the term, 'T/324' (a bill), 'H/179' (a
    resolution), 'I/49' (an interpellation), 'K/463', 'A/77', 'S/3', 'B/1'.
    Numbers restart each term; the 43rd began on 9 May 2026. Never a title.
  * A DIVISION is the vote's timestamp, '2026.07.13.18:19:08', as the
    W-API's `szavazas` service takes it. A vote often has no title of its
    own: what was put is its motion ('324/14', the bill's consolidated
    text; 'T/324', the bill; 'I/49', the minister's answer), joined to its
    paper by the paper's number in the term (the `izon`, '324'), never by
    title.
  * A POSITION is (division, member), with the member's group AT THE VOTE
    and the record's own word for the position (POSITIONS).

PROVENANCE. Every row carries `source`: 'karzat@<commit>' for a row loaded
from karzat's open data (tools/hu_karzat_backfill.py, CC BY 4.0, see
KARZAT_ATTRIBUTION), and `as_of`, the date the data stood at. hu_sources
holds one row per load (commit, licence, attribution, window, counts). The
House's own record wins: a loader of karzat's files never overwrites a row
whose source is not karzat's.

HU5 (Chris, 10 October 2026): a vote on accepting a minister's answer to an
interpellation counts as a division, on our ground when the interpellation
is; such a division carries `rule = 'HU5'`.
"""

from __future__ import annotations

import json
import os
import re

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WATCHLIST = os.path.join(ROOT, "config", "watchlist-hu.yaml")

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS hu_gazette_issues (
        issue_key    TEXT PRIMARY KEY,   -- '2026/148'
        year         INTEGER NOT NULL,
        serial       INTEGER NOT NULL,
        date         TEXT,               -- '2026-10-08', the feed's or listing's own date
        url          TEXT,               -- the issue's page on magyarkozlony.hu
        pdf_url      TEXT,               -- the PDF ("letoltes")
        pages        INTEGER,            -- PDF pages read (the contents and a few after)
        entries      INTEGER,            -- contents entries stored
        contents_ok  INTEGER,            -- 1 when the contents page was read
        read_at      TEXT,
        last_seen    TEXT                -- last time the feed or listing showed it
    )""",
    """CREATE TABLE IF NOT EXISTS hu_gazette_entries (
        entry_key    TEXT PRIMARY KEY,   -- the official designation, see KEYS
        issue_key    TEXT NOT NULL,      -- '2026/148'
        date         TEXT,               -- the issue's date
        page         INTEGER,            -- the gazette page the entry starts on
        type         TEXT,               -- see TYPES
        number       TEXT,               -- 'LVI/2026', '225/2026'; NULL for an amendment
        issuer       TEXT,               -- 'OGY', 'Korm.', 'AB', 'BM', ...; NULL for an Act
        title        TEXT,               -- the contents line's title, verbatim
        areas        TEXT,               -- JSON list; [] = read and off our ground
        matched_terms TEXT,              -- JSON list
        tier         INTEGER,
        rule         TEXT,               -- 'HU4' for an amendment to the Fundamental Law
        watched      INTEGER,            -- 1 when config/watchlist-hu.yaml names the key
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS hu_gazette_entries_date ON hu_gazette_entries (date)",
    "CREATE INDEX IF NOT EXISTS hu_gazette_entries_issue ON hu_gazette_entries (issue_key)",
    """CREATE TABLE IF NOT EXISTS hu_members (
        member_id    TEXT PRIMARY KEY,   -- p_azon, 'a011'
        name         TEXT,
        faction      TEXT,               -- the group now (or when the mandate ended)
        current      INTEGER,
        mandate_kind TEXT,               -- 'egyeni' (constituency), 'lista' (list)
        county       TEXT,
        constituency_no INTEGER,
        mandate_from TEXT,
        mandate_to   TEXT,
        source       TEXT NOT NULL,      -- 'karzat@<commit>', or the W-API's collector
        as_of        TEXT,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS hu_papers (
        paper_key    TEXT PRIMARY KEY,   -- 'T/324', see KEYS
        izon         TEXT,               -- '324', the paper's number in the term
        kind         TEXT,               -- the letter: T, H, I, K, A, S, B, Y
        type         TEXT,               -- the record's type, verbatim
        main_type    TEXT,               -- 'törvényjavaslat', 'interpelláció', ...
        title        TEXT,
        status       TEXT,               -- the record's status, verbatim
        submitted_on TEXT,
        submitters   TEXT,               -- JSON list, verbatim
        addressee    TEXT,               -- the minister a question is put to
        procedure    TEXT,               -- 'normal', 'surgos', 'kiveteles', ...
        promulgated_issue TEXT,          -- '2026/92', a hu_gazette_issues key
        promulgated_on TEXT,
        law_ref      TEXT,               -- '2026. évi XX. törvény', a hu_gazette_entries key
        final_vote_ts TEXT,              -- a hu_divisions key
        url          TEXT,               -- the paper's text
        areas        TEXT,               -- JSON list; [] = read and off our ground
        matched_terms TEXT,
        tier         INTEGER,
        rule         TEXT,               -- 'HU4' for an amendment to the Fundamental Law
        watched      INTEGER,
        source       TEXT NOT NULL,
        as_of        TEXT,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS hu_divisions (
        vote_ts      TEXT PRIMARY KEY,   -- '2026.07.13.18:19:08', see KEYS
        date         TEXT,
        time         TEXT,
        mode         TEXT,               -- the record's own words: 'Listás az összes képviselő 2/3-ával'
        secret       INTEGER,            -- 1 for a secret ballot: no positions
        kind         TEXT,               -- 'dontes' (a decision), 'jelenlet' (a quorum call)
        majority     TEXT,               -- 'egyszeru', 'ketharmad_jelenlevo', 'ketharmad_osszes',
                                         -- 'abszolut', 'negyotod_jelenlevo'
        yes          INTEGER,            -- igen
        no           INTEGER,            -- nem
        abstain      INTEGER,            -- tartózkodott
        total        INTEGER,            -- votes cast
        passed       INTEGER,
        result       TEXT,               -- 'Elfogadva', verbatim
        motion       TEXT,               -- what was put: 'T/324', '324/14', 'I/49'
        motion_kind  TEXT,               -- 'T', 'I', ..., 'amendment'
        outcome      TEXT,               -- the record's words: 'önálló indítvány elfogadva'
        paper_key    TEXT,               -- the motion's paper, a hu_papers key
        title        TEXT,               -- the motion's title (its paper's)
        group_tallies TEXT,              -- JSON [{faction, igen, nem, tartozkodott, ...}]
        areas        TEXT,
        matched_terms TEXT,
        tier         INTEGER,
        rule         TEXT,               -- 'HU4' (an amendment) or 'HU5' (an interpellation answer)
        watched      INTEGER,
        source       TEXT NOT NULL,
        as_of        TEXT,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS hu_votes (
        vote_ts      TEXT NOT NULL,      -- a hu_divisions key
        member_id    TEXT NOT NULL,      -- a hu_members key
        name         TEXT,
        faction      TEXT,               -- the member's group AT THE VOTE
        position     TEXT,               -- POSITIONS, the record's own word
        source       TEXT NOT NULL,
        as_of        TEXT,
        PRIMARY KEY (vote_ts, member_id)
    ) WITHOUT ROWID""",
    """CREATE TABLE IF NOT EXISTS hu_sources (
        source       TEXT PRIMARY KEY,   -- 'karzat@<commit>'
        name         TEXT,
        url          TEXT,
        licence      TEXT,
        attribution  TEXT,               -- shown wherever the source's rows are
        commit_sha   TEXT,
        derived_at   TEXT,               -- when the source derived its files
        data_from    TEXT,
        data_to      TEXT,               -- the as-of date of its votes
        loaded_at    TEXT,
        counts       TEXT                -- JSON {members, papers, divisions, positions}
    )""",
    # The W-API (20 October 2026, tools/hu_rollcalls.py): a paper's events, as
    # the iromany service lists them, rewritten whole at each read.
    """CREATE TABLE IF NOT EXISTS hu_paper_events (
        paper_key    TEXT NOT NULL,      -- a hu_papers key
        seq          INTEGER NOT NULL,   -- the event's place in the record's list
        date         TEXT,
        description  TEXT,               -- the record's words: 'általános vita megkezdve'
        related      TEXT,               -- the committee or body it names
        note         TEXT,
        speech       TEXT,               -- '15/169': sitting day / speech number
        source       TEXT NOT NULL,
        as_of        TEXT,
        PRIMARY KEY (paper_key, seq)
    ) WITHOUT ROWID""",
    # The sitting days of the term (the ulesnap service).
    """CREATE TABLE IF NOT EXISTS hu_sittings (
        date         TEXT PRIMARY KEY,   -- '2026-10-19'
        day_no       INTEGER,            -- the term's sitting-day number (ulnap)
        weekday      TEXT,               -- 'hétfő', verbatim
        session      TEXT,               -- '2026. őszi'
        kind         TEXT,               -- 'Rendes', 'Rendkívüli'
        note         TEXT,
        votes_read   TEXT,               -- when its votes (szavazasok) were last read
        source       TEXT NOT NULL,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # Every mandate of every term (20 October 2026, the earlier-terms fill,
    # tools/hu_rollcalls.py step 1b): the kepviselo record's valasztasok, one
    # row a mandate, rewritten whole for a member at each read of their record.
    """CREATE TABLE IF NOT EXISTS hu_mandates (
        member_id    TEXT NOT NULL,      -- a hu_members key (p_azon)
        ciklus       TEXT NOT NULL,      -- the record's term: '2022-2026', '2026-'
        start        TEXT NOT NULL,      -- mandatum_kezdete, ISO; '' when the record gives none
        term         INTEGER,            -- the House's number for it: 42 (src/hu_wapi.TERM_NUMBERS)
        end          TEXT,               -- mandatum_vege; NULL while sitting
        elected_on   TEXT,               -- megvalasztas_napja: the election (or list) day
        district     TEXT,               -- valasztokerulet, verbatim: 'Vas 2. OEVK', 'Országos lista'
        kind         TEXT,               -- 'egyeni', 'teruleti_lista', 'orszagos_lista',
                                         -- 'nemzetisegi_lista'; NULL when the name says neither
        source       TEXT NOT NULL,
        as_of        TEXT,
        PRIMARY KEY (member_id, ciklus, start)
    ) WITHOUT ROWID""",
    # The parliamentary group for each dated stretch of each term (the same
    # record's kepvcsop-tagsagok): the group at the vote for any day since 1990.
    """CREATE TABLE IF NOT EXISTS hu_group_spells (
        member_id    TEXT NOT NULL,
        ciklus       TEXT NOT NULL,
        grp          TEXT NOT NULL,      -- kepvcsop, verbatim: 'Fidesz', 'független'
        start        TEXT NOT NULL,      -- tol_datum, ISO; '' when the record gives none
        term         INTEGER,
        end          TEXT,               -- ig_datum; NULL while it lasts
        source       TEXT NOT NULL,
        as_of        TEXT,
        PRIMARY KEY (member_id, ciklus, start, grp)
    ) WITHOUT ROWID""",
    # The committees and sub-committees of the term (21 October 2026, UK-parity
    # package 7, tools/hu_rollcalls.py step 4b: the W-API's bizottsagok and
    # bizottsag). The seats themselves go to the shared mi_groups table
    # (src/member_intel.py, source 'hu-bizottsagok'), which the profiles read.
    """CREATE TABLE IF NOT EXISTS hu_committees (
        committee_id TEXT PRIMARY KEY,   -- the W-API's id: '002J'
        name         TEXT NOT NULL,      -- verbatim
        kind         TEXT,               -- tipus, verbatim: 'állandó', 'vizsgáló', 'Albizottság'
        parent_id    TEXT,               -- a sub-committee's committee
        created      TEXT,               -- letrehozas, ISO
        seats        INTEGER,            -- chair, vice-chairs and members listed
        next_meeting TEXT,               -- the invitation's date as last read, ISO
        source       TEXT NOT NULL,
        first_seen   TEXT,
        last_seen    TEXT                -- the run that last listed it
    )""",
    # Every meeting invitation the API has shown (it shows only the next one):
    # the agenda's committee points (src/agendas/hu.py).
    """CREATE TABLE IF NOT EXISTS hu_committee_meetings (
        committee_id TEXT NOT NULL,
        date         TEXT NOT NULL,      -- ISO
        time         TEXT NOT NULL,      -- '14:00'; '' when the record gives none
        name         TEXT,               -- the committee's name when seen
        url          TEXT,               -- the invitation's page on parlament.hu
        source       TEXT NOT NULL,
        first_seen   TEXT,
        last_seen    TEXT,
        PRIMARY KEY (committee_id, date, time)
    ) WITHOUT ROWID""",
    "CREATE INDEX IF NOT EXISTS hu_divisions_date ON hu_divisions (date)",
    "CREATE INDEX IF NOT EXISTS hu_divisions_paper ON hu_divisions (paper_key)",
    "CREATE INDEX IF NOT EXISTS hu_papers_submitted ON hu_papers (submitted_on)",
    # Earlier terms' papers from the public site's papers query
    # (15 December 2026, tools/hu_past_papers.py; the W-API lists only the
    # sitting term).
    """CREATE TABLE IF NOT EXISTS hu_past_papers (
        term         INTEGER NOT NULL,
        paper_key    TEXT NOT NULL,      -- 'K/5737', the term's own number
        izon         TEXT,
        kind         TEXT,               -- the letter: T, H, I, K, J, ...
        main_type    TEXT,               -- 'kérdés', 'interpelláció', 'törvényjavaslat', ...
        title        TEXT,
        status       TEXT,               -- verbatim ('tárgyalása lezárva')
        submitted_on TEXT,               -- Budapest date
        submitters   TEXT,               -- JSON list of names, verbatim ('Dr. X Y (MSZP)')
        submitter_ids TEXT,              -- JSON list of member ids (p_azon), same order
        felicitas_id TEXT,
        areas        TEXT,               -- JSON list; [] = read and off our ground
        matched_terms TEXT,
        tier         INTEGER,
        rule         TEXT,
        watched      INTEGER,
        first_seen   TEXT,
        last_seen    TEXT,
        PRIMARY KEY (term, paper_key)
    )""",
    "CREATE INDEX IF NOT EXISTS hu_past_papers_date ON hu_past_papers (submitted_on)",
    """CREATE TABLE IF NOT EXISTS hu_past_paper_months (
        term   INTEGER NOT NULL,
        month  TEXT NOT NULL,            -- '2012-01'
        papers INTEGER,
        read_on TEXT,
        PRIMARY KEY (term, month)
    )""",
)

# Parity package 6 (21 October 2026): the top court's rulings on our ground,
# the shared shape (src/courts.py); written only by tools/country_courts.py hu.
from src import courts as _courts  # noqa: E402

SCHEMA = SCHEMA + _courts.schema("hu")

TABLES = ("hu_gazette_issues", "hu_gazette_entries", "hu_members", "hu_papers",
          "hu_divisions", "hu_votes", "hu_sources", "hu_paper_events", "hu_sittings",
          "hu_mandates", "hu_group_spells", "hu_committees", "hu_committee_meetings",
          "hu_rulings", "hu_past_papers", "hu_past_paper_months")

# Columns added after a table was first created (the W-API, 20 October 2026):
# ensure_schema adds the ones a store lacks.
ADDED_COLUMNS = (
    ("hu_papers", "status_kind", "TEXT"),       # iromanyok: 'folyamatban', 'lezárt', verbatim
    ("hu_papers", "page_url", "TEXT"),          # the paper's page on parlament.hu
    ("hu_papers", "details_at", "TEXT"),        # when its iromany record was last read
    ("hu_papers", "last_sub", "INTEGER"),       # the highest sub-document number it lists
    ("hu_divisions", "note", "TEXT"),           # Megjegyzés: whom an election vote elected
    ("hu_divisions", "motion_by", "TEXT"),      # JSON: the motion's submitters, verbatim
    ("hu_divisions", "positions_read", "INTEGER"),  # 1 once szavazas was read
    ("hu_members", "image_url", "TEXT"),
    # When the member's kepviselo record (every term's mandates) was last
    # read, and what it gave (20 October 2026): tools/hu_rollcalls.mandates_queue.
    ("hu_members", "mandates_read", "TEXT"),
    ("hu_members", "mandates_found", "INTEGER"),
    # The invitation as the public pages give it (15 November 2026,
    # tools/hu_felicitas.py invitations_step): its id, the room, the agenda
    # (JSON list of the items, verbatim), the time's footnote, and the day a
    # listed invitation was no longer listed (withdrawn; the agenda skips it).
    ("hu_committee_meetings", "invitation_id", "TEXT"),
    ("hu_committee_meetings", "place", "TEXT"),
    ("hu_committee_meetings", "agenda", "TEXT"),
    ("hu_committee_meetings", "note", "TEXT"),
    ("hu_committee_meetings", "withdrawn", "TEXT"),
)

# The six positions the record carries, plus an excused absence (igazoltan
# távol), which karzat also records; abstention is a political act here.
POSITIONS = {"i": "igen", "n": "nem", "t": "tartozkodott", "j": "jelen_nem_szavazott",
             "s": "nem_szavazott", "h": "bejelentett_hianyzo", "v": "igazoltan_tavol"}
YES, NO, ABSTAIN = ("igen",), ("nem",), ("tartozkodott",)

MAJORITIES = {"egyszeru": "a simple majority",
              "abszolut": "an absolute majority (half of all MPs)",
              "ketharmad_jelenlevo": "two-thirds of those present",
              "ketharmad_osszes": "two-thirds of all MPs",
              "negyotod_jelenlevo": "four-fifths of those present",
              "negyotod_osszes": "four-fifths of all MPs"}

KARZAT = "karzat"
KARZAT_URL = "https://github.com/abognar-git/karzat"
KARZAT_LICENCE = "CC BY 4.0"
KARZAT_ATTRIBUTION = ("Votes, papers and members before the parliament's own feed from karzat "
                      "(github.com/abognar-git/karzat, open data under CC BY 4.0), derived "
                      "from the Országgyűlés's record")


def is_karzat(source):
    return bool(source) and str(source).startswith(KARZAT + "@")


# THE W-API (20 October 2026, tools/hu_rollcalls.py, src/hu_wapi.py): the
# House's own record, read with the token the Office issued (HU1). Its rows
# carry source = 'wapi' and win over karzat's: a W-API upsert overwrites a
# karzat row, keeping only what the API does not give (a member's mandate
# dates, a paper's Act number), and karzat's loader never touches a W-API row.
WAPI = "wapi"
WAPI_NAME = "the Országgyűlés's W-API (www.parlament.hu/cgi-bin/web-api-pub/)"


def is_wapi(source):
    return source == WAPI

# The W-API's words for a member's position (szavazas, by name), measured on
# 20 October 2026, and the store's (POSITIONS above, karzat's codes).
WAPI_POSITIONS = {"igen": "igen", "nem": "nem", "tart.": "tartozkodott",
                  "tartózkodik": "tartozkodott", "tartózkodott": "tartozkodott",
                  "tartózkodás": "tartozkodott",
                  "jelen, nem szav.": "jelen_nem_szavazott",
                  "jelen, nem szavazott": "jelen_nem_szavazott", "nem szav.": "nem_szavazott",
                  "nem szavazott": "nem_szavazott",
                  "előre bejelentett hiányzó": "bejelentett_hianyzo",
                  "ig.távol": "igazoltan_tavol", "igazoltan távol": "igazoltan_tavol"}


def wapi_position(word):
    """The store's position for the record's word; an unknown word is kept
    verbatim (and reported by the collector), never guessed."""
    w = " ".join((word or "").split()).lower()
    return WAPI_POSITIONS.get(w, word)


# Szavazási mód (the vote's mode) -> (majority, secret, kind). Measured on the
# term's 431 votes to 19 October 2026; an unknown mode keeps majority None.
MODES = {
    "Listás": ("egyszeru", 0, "dontes"),
    "Listás az összes képviselő felével": ("abszolut", 0, "dontes"),
    "Listás a jelenlevők 2/3-ával": ("ketharmad_jelenlevo", 0, "dontes"),
    "Listás az összes képviselő 2/3-ával": ("ketharmad_osszes", 0, "dontes"),
    "Listás a jelenlevők 4/5-ével": ("negyotod_jelenlevo", 0, "dontes"),
    "Listás az összes képviselő 4/5-ével": ("negyotod_osszes", 0, "dontes"),
    "Titkos": ("egyszeru", 1, "dontes"),
    "Titkos az összes képviselő 2/3-ával": ("ketharmad_osszes", 1, "dontes"),
    "Titkos az összes képviselő felével": ("abszolut", 1, "dontes"),
    "Jelenlét megállapítás": (None, 0, "jelenlet"),
}


def mode_of(mode):
    """(majority, secret, kind) from the record's Szavazási mód."""
    m = " ".join((mode or "").split())
    if m in MODES:
        return MODES[m]
    secret = 1 if m.lower().startswith("titkos") else 0
    return None, secret, "jelenlet" if "jelenlét" in m.lower() else "dontes"


def passed_of(result):
    r = (result or "").strip().lower()
    if r.startswith("elfogad"):
        return 1
    if r.startswith("elutas") or r.startswith("elvet"):
        return 0
    return None


# --- classification (shared by the karzat loader and the W-API collector) ----

TAXONOMY = os.path.join(ROOT, "config", "taxonomy-hu.yaml")
INTERPELLATION_ANSWER = "interpellációs választ"   # "... az interpellációs választ elfogadta"


def load_taxonomy(path=None):
    from src import filter as filt
    return filt.load_taxonomy(path or TAXONOMY, country="hu")


def is_amendment(title):
    return bool(AMENDMENT.search(norm(title)))


def classify_title(tax, title):
    """(areas, terms, tier) from a Hungarian title alone."""
    from src import filter as filt
    res = filt.filter_item(tax, filt.Watchlist(entities=[], bill_titles=[], act_shorts=[]),
                           title or "")
    return sorted(set(res.issue_areas or [])), list(res.matched_terms or []), res.tier


def classify_paper(tax, wl, key, title):
    """(areas, terms, tier, rule, watched): the title, HU4, the watchlist by key."""
    areas, terms, tier = classify_title(tax, title)
    rule = "HU4" if is_amendment(title) else None
    entry = wl.get(key)
    watched = entry is not None
    if watched:
        areas = sorted(set(areas) | {int(a) for a in (entry.get("areas") or [])})
        tier = tier or 2
    return areas, terms, tier, rule, watched


def classify_division(tax, wl, paper_key, title, motion_kind, outcome):
    """A vote takes its paper's classification; HU4 for an amendment to the
    Fundamental Law, HU5 for a vote on an interpellation answer."""
    areas, terms, tier, rule, watched = classify_paper(tax, wl, paper_key, title)
    if rule is None and (motion_kind == "I" or INTERPELLATION_ANSWER in (outcome or "")):
        rule = "HU5"
    return areas, terms, tier, rule, watched


# Papers are numbered afresh each term, and hu_papers holds the current term's
# under the bare number ('T/294'). A vote of an earlier term carries its term
# ('T/294 (38)'), so it never joins the current term's paper of that number
# (11 December 2026: 1,390 votes of 2006-2026 bore a 2026 paper's title, and
# 202 its areas). tools/hu_rollcalls.py moves CURRENT_FROM with a new term.
TERM_STARTS = {38: "2006-05-16", 39: "2010-05-14", 40: "2014-05-06", 41: "2018-05-08",
               42: "2022-05-02", 43: "2026-05-09"}
CURRENT_FROM = max(TERM_STARTS.values())


def term_of(date):
    """The term a day fell in, or None before the first we read."""
    got = [t for t, start in TERM_STARTS.items() if (date or "") >= start]
    return max(got) if got else None


def past_term(date):
    return bool(date) and date < CURRENT_FROM


def term_key(key, date):
    """A vote's paper key: bare in the current term, with its term before it."""
    if not key or not past_term(date) or key.endswith(")"):
        return key
    return "{0} ({1})".format(key, term_of(date) or "?")


def paper_of(motion, by_izon):
    """The paper key a motion names: 'T/324' as it is, '324/14' by izon."""
    m = MOTION.match(norm(motion))
    if not m:
        return None
    letter, izon, _ = m.groups()
    if letter:
        return "{0}/{1}".format(letter, izon)
    return by_izon.get(izon)


def motion_kind(motion):
    """karzat's convention, kept so both sources read alike: the paper's
    letter for a motion that is the paper itself ('T/324' -> 'T', 'I/49' ->
    'I'), 'amendment' for a sub-document ('324/14', '324/5': an amendment,
    a summary amendment or the consolidated text; the outcome says which),
    None when there is no motion."""
    m = MOTION.match(norm(motion))
    if not m:
        return None
    letter, _, sub = m.groups()
    if letter:
        return letter
    return "amendment" if sub else None


def is_amendment_vote(outcome):
    """A vote on an amendment's own text: the outcome names a 'módosító
    javaslat' (an MP's maintained amendment, a summary amendment, an
    out-of-scope amendment, an amendment before the final vote)."""
    return "módosító" in (outcome or "")

TYPE_NAMES = {
    "act": "Act",
    "fundamental_law": "Amendment to the Fundamental Law",
    "ogy_resolution": "Resolution of the Országgyűlés",
    "gov_decree": "Government decree",
    "gov_resolution": "Government resolution",
    "ministerial_decree": "Decree",
    "ab_decision": "Constitutional Court decision",
    "ke_decision": "Decision of the President of the Republic",
    "pm_decision": "Decision of the Prime Minister",
    "other": "Gazette entry",
}

# Roman numerals, for an Act's number ('2026. évi LVI. törvény' is Act 56).
_ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}

ACT = re.compile(r"^(\d{4})\. évi ([IVXLCDM]+)\. törvény$")
NUMBERED = re.compile(r"^(\d+)/(\d{4})\. \(([IVX]+)\. ?(\d{1,2})\.\) (.+?) "
                      r"(rendelet|rendelete|határozat|határozata|végzés|végzése|utasítás|"
                      r"ítélet|közlemény)$")
AMENDMENT = re.compile(r"^Magyarország Alaptörvényének\b.*\bmódosítás", re.I)
# A motion that names its paper's number in the term: '324/14' (a text or an
# amendment of paper 324) or 'T/324' (the paper itself).
MOTION = re.compile(r"^(?:([A-Z])/)?(\d+)(?:/(\d+))?$")


def ensure_schema(conn):
    for stmt in SCHEMA:
        conn.execute(stmt)
    for table, col, kind in ADDED_COLUMNS:
        have = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}
        if col not in have:
            conn.execute("ALTER TABLE {0} ADD COLUMN {1} {2}".format(table, col, kind))
    conn.commit()
    return conn


def issue_key(year, serial):
    return "{0}/{1}".format(int(year), int(serial))


def norm(text):
    """Spaces normalised (the PDF's no-break spaces included), ends stripped."""
    return re.sub(r"[\s  ]+", " ", text or "").strip()


def roman(numeral):
    total = prev = 0
    for ch in reversed(numeral or ""):
        v = _ROMAN.get(ch, 0)
        total += -v if v < prev else v
        prev = max(prev, v)
    return total


def classify_designation(designation):
    """(type, number, issuer) from an entry's official designation."""
    d = norm(designation)
    if AMENDMENT.search(d):
        return "fundamental_law", None, "OGY"
    m = ACT.match(d)
    if m:
        return "act", "{0}/{1}".format(m.group(2), m.group(1)), None
    m = NUMBERED.match(d)
    if m:
        number = "{0}/{1}".format(m.group(1), m.group(2))
        issuer, form = m.group(5).strip(), m.group(6)
        decree = form.startswith("rendelet")
        if issuer == "OGY":
            kind = "ogy_resolution"
        elif issuer == "Korm.":
            kind = "gov_decree" if decree else "gov_resolution"
        elif issuer == "AB":
            kind = "ab_decision"
        elif issuer == "KE":
            kind = "ke_decision"
        elif issuer == "ME":
            kind = "pm_decision"
        elif decree:
            kind = "ministerial_decree"
        else:
            kind = "other"
        return kind, number, issuer
    return "other", None, None


def watchlist(path=None):
    """{key: entry} from config/watchlist-hu.yaml: every mapping section
    merged (`gazette:` keyed on a gazette designation, `papers:` keyed on a
    parliamentary paper number for phase 1). {} when there is no file."""
    path = path or WATCHLIST
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    out = {}
    for section in raw.values():
        if isinstance(section, dict):
            for key, entry in section.items():
                out[norm(str(key))] = entry if isinstance(entry, dict) else {}
    return out


def dumps(values):
    return json.dumps(list(values or []), ensure_ascii=False)
