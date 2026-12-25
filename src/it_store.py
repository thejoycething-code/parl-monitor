"""Tables for the Italian Parliament monitor (phase 1, 9 October 2026):
bills of both chambers, the recorded votes of the Senato and the Camera dei
Deputati, and every member's position on the votes on our ground.

See docs/italy-scope.md for what was measured and why. The schema follows the
US precedent (src/us_store.py): its own module, idempotent statements, created
by db.init_db so every store carries it and db.TABLES stays true.

SEPARATION GUARANTEE. Nothing outside tools/it_*.py writes these tables, and
nothing here touches another jurisdiction's table.

KEYS.
  * A bill is one READING of a bill in one chamber, as Parliament numbers it:
    '19/S.1056' or '19/C.2628' (legislature / chamber.number, with the letter
    suffix of a later reading kept: '19/C.2822-B'). It is the number on the
    vote titles and on both chambers' sites. `id_ddl` is the Senate's own ID
    for the bill across all its readings, which is how C.887 and the S.824
    it became are known to be one bill. Titles are never keys: dozens of
    bills are called "Modifica all'articolo 12 della legge 19 febbraio 2004,
    n. 40".
  * A division is the chamber's own vote ID: 'senato-19-167-42' (legislature,
    sitting, vote, as dati.senato.it numbers it) or 'camera-vs19_723_001'
    (the dati.camera.it identifier, which Openpolis carries unchanged).
  * A member is 'S:<dati.senato.it senator ID>' or 'C:<Openpolis membership
    ID>' ('S:32600', 'C:207'). The two chambers have separate identity
    schemes; a member who moves chamber has two keys. The Openpolis slug is
    not used: it carries the birth date and reads '...-none' until Openpolis
    has one, so it can change under a stored vote.
  * A Camera membership is one legislature's: the same deputy is C:591 in
    the 19th and C:718 in the 18th, or 'CD:<Camera ID>' before. The keys
    stay as written; `it_members.person_key` joins one person's keys
    (src/it_people.py, 13 December 2026) and readers group by it.

GROUP IS STORED PER VOTE, as party is in Canada and the US: Italian members
change parliamentary group often. `it_votes.grp` is the group at the vote;
`it_members.grp` is only the latest.

POSITIONS ARE STORED FOR EVERY VOTE since X15 (Chris, 10 October 2026), our
ground first. Before that, ONLY FOR VOTES ON OUR GROUND. The 19th legislature has
about 1.6 million Senate positions and 9.6 million Camera positions (Openpolis
count); storing them all would treble the store for votes nobody reads. A
division on our ground with `positions_fetched = 0` is fetched on the next
run, so a taxonomy change that brings an old vote onto our ground heals
itself.

THE CAMERA HAS TWO SOURCES (IT2, Chris, 10 October 2026: keep Openpolis,
add the official dati.camera.it service as a backup, or main when it is
quicker). Both carry the Camera's own vote identifier, so a division key
never depends on the source. A Camera member read from dati.camera.it is
matched to their Openpolis key by name ('C:207'); `it_members.camera_id`
keeps the Camera's own deputy ID ('302422') once matched, and a deputy who
matches no Openpolis member is keyed 'CD:<Camera deputy ID>' rather than
guessed. `it_divisions.positions_source` says where a division's positions
came from ('openpolis' / 'camera'). Added 10 October 2026, additively
(ADDED_COLUMNS). A Senate division says 'senato' or 'openpolis' since 21
October 2026 (tools/it_rollcalls.py: the Senate's endpoint refused us), and
a senator Openpolis names who matches no Senate key is 'SO:<Openpolis ID>'.

THE REGIONAL COUNCILS (IT3, 12 October 2026). `it_reg_acts` holds the bills
and motions of the councils with a usable source (tools/it_regions.py,
docs/italy-regions-scope.md): Lombardia, Lazio, Campania, Toscana, Sardegna, Piemonte, Puglia, Marche, Abruzzo, Emilia-Romagna, Friuli Venezia Giulia, Basilicata, Valle d'Aosta, Sicilia and the Provincia
autonoma di Trento. A council's own numbering is kept in the key, so a
regional act never collides with a national reading. Where the source dates a
status (Lombardia's committee and Aula votes) `status_date` is that date;
where it prints only the current status, a run that sees it change stamps the
day it saw it and sets `status_seen`, and the first sighting is never a
change.

THE SENATE'S AMENDMENT TEXTS (12 October 2026, Chris: "Yes, build it").
`it_senate_amendments` holds the text of every amendment and order of the
day (ordine del giorno) the Senate publishes for an act with votes on our
ground, read by tools/it_senato_amendments.py from the Senate's own
Akoma Ntoso repository (github.com/SenatoDellaRepubblica/AkomaNtosoBulkData,
Leg<n>/Atto<idFase, 8 digits>/emend for the Assembly, emendc for
committee). One row per file, keyed by its path in that repository, with
the file's git blob sha so an unchanged file is never fetched twice.
`number` is the Senate's FRBRnumber, the number the vote wording uses
("1.23", "2.0.2", "G1.104", "7.0.100/151"); `sede` is 'A' (Assembly) or
'C' (committee), because a committee's 1.13 and the Assembly's 1.13 are
different texts. `it_senate_amendment_votes` links each Senate amendment
vote on our ground to its text by (act, Assembly, number) read from the
vote's wording: 'linked', 'split' (only a part was put: "1a parte"; the
whole text is linked and the vote flagged, the part is never guessed),
'not_found', 'ambiguous' (two texts carry the number) or 'not_read' (an
act the vote names is not read yet). `it_senate_amend_acts` is the per-act state:
the idFase from dati.senato.it, the folder's tree sha and when it was read.

A BILL LAPSES WITH ITS LEGISLATURE. The 19th ends by October 2027 at the
latest; every pending bill dies and comes back, if at all, under a new
number. `it_bills.legislature` is what a board reads, never `status`.
"""

from __future__ import annotations

import json
import os

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS it_members (
        member_key   TEXT PRIMARY KEY,   -- 'S:32600' / 'C:207'
        chamber      TEXT NOT NULL,      -- 'senato' / 'camera'
        name         TEXT,
        grp          TEXT,               -- latest group seen; see it_votes.grp
        groups       TEXT,               -- JSON [{from, to, grp}], Senate only (dati.senato.it)
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS it_bills (
        bill_key     TEXT PRIMARY KEY,   -- '19/S.1056', '19/C.2628', '19/C.2822-B'
        legislature  INTEGER NOT NULL,
        chamber      TEXT NOT NULL,      -- 'S' / 'C'
        number       TEXT NOT NULL,      -- '1056', '2822-B'
        id_ddl       TEXT,               -- the Senate's ID for the bill across readings
        title        TEXT,
        short_title  TEXT,               -- the Senate's titoloBreve
        nature       TEXT,               -- 'ordinaria', 'di conversione di decreto-legge', ...
        initiative   TEXT,               -- the Senate's descrIniziativa (who presented it)
        presented    TEXT,
        status       TEXT,               -- the Senate's own words: 'approvato', 'assorbito', ...
        status_date  TEXT,
        law          TEXT,               -- 'Legge 30/2024' once enacted
        subjects     TEXT,               -- JSON: TESEO subject terms at the 'Generale' level
        areas        TEXT,               -- JSON list; taxonomy + watchlist-it by key
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS it_divisions (
        division_key TEXT PRIMARY KEY,   -- 'senato-19-167-42' / 'camera-vs19_723_001'
        chamber      TEXT NOT NULL,      -- 'senato' / 'camera'
        legislature  INTEGER NOT NULL,
        sitting      INTEGER,
        number       INTEGER,            -- the vote's number within its sitting
        date         TEXT,
        title        TEXT,               -- the chamber's label: 'Em. 1.1', 'Votazione finale'
        bill_key     TEXT,               -- '19/C.887', or NULL (motions, procedure)
        bill_keys    TEXT,               -- JSON: every reading the vote names (joint texts)
        bill_inferred INTEGER DEFAULT 0, -- 1: Camera vote whose title names no bill; see it_rollcalls
        is_final     INTEGER,
        outcome      TEXT,               -- the source's own words, never derived
        ayes         INTEGER,
        noes         INTEGER,
        abstentions  INTEGER,
        own_areas    TEXT,               -- JSON: matched on the vote's OWN text
        areas        TEXT,               -- JSON: own + the bill's
        matched_terms TEXT,
        tier         INTEGER,
        positions_fetched INTEGER DEFAULT 0,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # Since 12 November 2026 stored as numbers (src/vote_intern.py): it_votes_n,
    # the dictionary it_vote_keys, and it_votes a view with these columns,
    # read and written as before. A store from before keeps this plain table
    # until tools/votes_intern.py converts it.
    """CREATE TABLE IF NOT EXISTS it_votes (
        division_key TEXT NOT NULL,
        member_key   TEXT NOT NULL,
        position     TEXT,               -- aye / no / abstain / present / mission / absent / secret
        grp          TEXT,               -- AT THE VOTE
        PRIMARY KEY (division_key, member_key)
    ) WITHOUT ROWID""",
    # IT3 (12 October 2026): acts of the regional councils (tools/it_regions.py,
    # docs/italy-regions-scope.md). One table for every council, keyed
    # '<region>/<legislature>/<the council's own id>': 'lom/XII/pdl-212',
    # 'tn/XVII/at3009929', 'cam/XII/36089', 'mar/XII/pdl-72'.
    """CREATE TABLE IF NOT EXISTS it_reg_acts (
        act_key      TEXT PRIMARY KEY,
        region       TEXT NOT NULL,      -- 'lom' / 'laz' / 'cam' / 'tos' / 'mar' / 'tn'
        kind         TEXT NOT NULL,      -- the council's own type: 'Pdl', 'DDL', 'MOZ', ...
        legislature  TEXT,               -- the council's numbering: 'XII', 'XVII'
        number       TEXT,               -- '212', or NULL (a Trento motion before it is numbered)
        label        TEXT,               -- 'Disegno di legge n. 94/XVII', as the council prints it
        title        TEXT,
        presented    TEXT,
        status       TEXT,               -- the council's own words, never derived
        status_date  TEXT,               -- the source's date of the status; else the run that saw it change
        status_seen  INTEGER DEFAULT 0,  -- 1: status_date is when a run SAW the change, not the source's date
        initiative   TEXT,               -- first signatory, signatories or initiative, as printed
        committee    TEXT,
        law          TEXT,               -- 'l.r. 23/2026' once enacted, where the source says
        subject      TEXT,               -- the council's own subject heading (Trento's materia)
        url          TEXT,
        areas        TEXT,               -- JSON list; taxonomy-it + watchlist-it 'regional' by key
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # The Senate's amendment texts (12 October 2026, tools/it_senato_amendments.py):
    # see the module docstring.
    """CREATE TABLE IF NOT EXISTS it_senate_amendments (
        file_path    TEXT PRIMARY KEY,   -- 'Leg19/Atto00059761/emend/01503268-em.akn.xml'
        legislature  INTEGER NOT NULL,
        act          TEXT NOT NULL,      -- '19/S.1735' (it_bills.bill_key)
        id_fase      INTEGER,            -- the Senate's idFase of the reading
        sede         TEXT NOT NULL,      -- 'A' Assembly (emend) / 'C' committee (emendc)
        number       TEXT,               -- FRBRnumber: '1.23', 'G1.104', '7.0.100/151'
        number_norm  TEXT,               -- src/it_amendments.norm(number), the join key
        kind         TEXT,               -- FRBRname: 'Emendamento', 'Ordine del giorno', ...
        proposers    TEXT,               -- JSON list of docProponent names, as printed
        text         TEXT,               -- amendmentBody, paragraphs joined by newlines
        presented    TEXT,               -- FRBRdate 'presentazione'
        frbr_uri     TEXT,               -- <http://dati.senato.it/19/Emend/S/1735/A/1.23>, an identifier
        file_sha     TEXT,               -- the git blob sha (checked on download)
        url          TEXT,               -- the file on github.com
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS it_senate_amendments_num ON it_senate_amendments (act, sede, number_norm)",
    """CREATE TABLE IF NOT EXISTS it_senate_amendment_votes (
        division_key TEXT NOT NULL,      -- 'senato-19-424-2'
        number       TEXT NOT NULL,      -- as the wording gives it: '1.23'
        part         TEXT,               -- '1a parte' on a split vote, else NULL
        status       TEXT NOT NULL,      -- linked / split / not_found / ambiguous / not_read
        act          TEXT,               -- the act whose text matched
        file_path    TEXT,               -- it_senate_amendments.file_path, when linked or split
        linked_on    TEXT,
        PRIMARY KEY (division_key, number)
    ) WITHOUT ROWID""",
    # The articles of the bills Italian votes name (25 December 2026,
    # src/it_article_texts.py): the Senate's prints of each bill, from the
    # Senate's AkomaNtosoBulkData repository, one row per article.
    """CREATE TABLE IF NOT EXISTS it_bill_articles (
        act          TEXT NOT NULL,      -- the Senate stage whose print it is: '18/S.1200'
        print_kind   TEXT NOT NULL,      -- ddlcomm (committee text) / ddlmess (as approved) / ddlpres (as presented)
        file_path    TEXT NOT NULL,      -- the file in the repository
        article      TEXT NOT NULL,      -- '5', '7-bis'
        heading      TEXT,
        text         TEXT,
        url          TEXT,               -- the file on github.com
        first_seen   TEXT,
        last_seen    TEXT,
        PRIMARY KEY (act, print_kind, article)
    ) WITHOUT ROWID""",
    # Which article each vote names, and the print it is read from.
    """CREATE TABLE IF NOT EXISTS it_article_votes (
        division_key TEXT PRIMARY KEY,
        article      TEXT NOT NULL,      -- the article the title names (an article vote) or amends
        status       TEXT NOT NULL,      -- linked / no_senate_print / not_in_print / not_read
        act          TEXT,               -- it_bill_articles.act, when linked
        print_kind   TEXT,
        label        TEXT,               -- what the judge is told the text is
        linked_on    TEXT
    ) WITHOUT ROWID""",
    """CREATE TABLE IF NOT EXISTS it_senate_amend_acts (
        act          TEXT PRIMARY KEY,   -- '19/S.824'
        id_fase      INTEGER,
        tree_sha     TEXT,               -- the act folder's git tree sha when last read
        files        INTEGER,            -- emend + emendc files in the folder
        checked      TEXT,               -- the day the folder was last read
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS it_reg_acts_region ON it_reg_acts (region, presented)",
    "CREATE INDEX IF NOT EXISTS it_divisions_bill ON it_divisions (bill_key)",
    "CREATE INDEX IF NOT EXISTS it_votes_member ON it_votes (member_key)",
)

# Parity package 6 (21 October 2026): the top court's rulings on our ground,
# the shared shape (src/courts.py); written only by tools/country_courts.py it.
from src import courts as _courts  # noqa: E402

SCHEMA = SCHEMA + _courts.schema("it")

TABLES = ("it_members", "it_bills", "it_divisions", "it_votes", "it_reg_acts",
          "it_senate_amendments", "it_senate_amendment_votes", "it_senate_amend_acts",
          "it_rulings")

# The Constituencies page and its collegio pages (29 October 2026,
# tools/pull_it_seat_results.py, src/it_seat_results.py,
# src/it_constituencies.py): the Ministero dell'Interno's 2022 results summed
# per collegio. Written only by tools/pull_it_seat_results.py; a chamber's
# rows are replaced whole when it is re-read. Only the candidate's name,
# lists, votes and outcome are kept (never the birth date, birthplace or sex).
SCHEMA = SCHEMA + (
    """CREATE TABLE IF NOT EXISTS it_seat_results (
        year          INTEGER NOT NULL,   -- 2022
        chamber       TEXT NOT NULL,      -- 'camera' / 'senato'
        collegio      TEXT NOT NULL,      -- the collegio uninominale: 'piemonte-1-u03'
        circ          TEXT,               -- circoscrizione (Camera) or region (Senato), as printed
        number        INTEGER,            -- U03 -> 3
        collegio_name TEXT,               -- 'COLLEGNO', as printed
        pluri         TEXT,               -- its collegio plurinominale: 'piemonte-1-p01' (none in Valle d'Aosta, TAA Senato)
        position      INTEGER NOT NULL,   -- rank by votes
        candidate     TEXT NOT NULL,      -- 'ELENA MACCANTI'
        lists         TEXT,               -- JSON [list or mark, ...] backing the candidate
        coalition     TEXT,               -- src/it_parties.coalition
        votes         INTEGER,            -- the candidate's votes, every comune summed
        share         REAL,               -- per cent of the candidates' votes in the collegio
        elected       INTEGER,            -- 1: the most votes, the seat
        electors      INTEGER,            -- the collegio's, on every row
        voters        INTEGER,
        last_seen     TEXT,
        PRIMARY KEY (year, chamber, collegio, candidate)
    )""",
    """CREATE TABLE IF NOT EXISTS it_seat_lists (
        year          INTEGER NOT NULL,
        chamber       TEXT NOT NULL,
        level         TEXT NOT NULL,      -- 'U' collegio uninominale / 'P' collegio plurinominale
        area          TEXT NOT NULL,      -- 'piemonte-1-u03' / 'piemonte-1-p01'
        circ          TEXT,
        list          TEXT NOT NULL,      -- as printed (src/it_parties.clean)
        votes         INTEGER,            -- list votes
        share         REAL,               -- per cent of the lists' votes there
        seats         INTEGER,            -- 'P': the list's candidates elected in this collegio; 'U': NULL
        last_seen     TEXT,
        PRIMARY KEY (year, chamber, level, area, list)
    )""",
    """CREATE TABLE IF NOT EXISTS it_seat_events (
        year          INTEGER NOT NULL,
        chamber       TEXT NOT NULL,
        read_at       TEXT,               -- when the chamber's zip was last read
        collegi       INTEGER,            -- single-member winners as read (147 / 74)
        list_seats    INTEGER,            -- list candidates elected in the collegi plurinominali, as read
        first_seen    TEXT,
        last_seen     TEXT,               -- re-stamped every run the step completes
        PRIMARY KEY (year, chamber)
    )""",
)
TABLES = TABLES + ("it_seat_results", "it_seat_lists", "it_seat_events")

# The Camera's printed sitting records of 2008 to 2018 (11 December 2026,
# tools/it_stenografici.py): which sittings have been read, so a run resumes
# and a sitting without a vote is not asked for twice.
SCHEMA = SCHEMA + (
    """CREATE TABLE IF NOT EXISTS it_steno_sittings (
        legislature  INTEGER NOT NULL,
        sitting      INTEGER NOT NULL,
        date         TEXT,
        votes        INTEGER,            -- electronic votes in its annex
        untrusted    INTEGER,            -- of them, with a grid that does not add up
        status       TEXT,               -- 'read' / 'missing' (the record answers 404)
        url          TEXT,
        read_at      TEXT,
        PRIMARY KEY (legislature, sitting)
    )""",
)
TABLES = TABLES + ("it_steno_sittings",)

# Columns added after a table was first shipped: (table, column, type).
# IT2 (10 October 2026): the dati.camera.it backup for the Camera.
ADDED_COLUMNS = (
    ("it_members", "camera_id", "TEXT"),            # the Camera's deputy ID, '302422'
    ("it_divisions", "positions_source", "TEXT"),   # 'openpolis' / 'camera' / 'senato'
    # One deputy, one person (13 December 2026, src/it_people.py): the
    # Openpolis person behind a membership, and the person's canonical key.
    ("it_members", "op_person", "TEXT"),            # '822250'
    ("it_members", "person_key", "TEXT"),           # the person's key; NULL: their own
    ("it_members", "person_via", "TEXT"),           # 'camera_id', 'openpolis', 'name', ...
)


def ensure_schema(conn):
    from src import vote_intern   # it_votes is stored as numbers (src/vote_intern.py)
    vote_intern.run_schema(conn, SCHEMA)
    for table, column, kind in ADDED_COLUMNS:
        have = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}
        if column not in have:
            conn.execute("ALTER TABLE {0} ADD COLUMN {1} {2}".format(table, column, kind))
    conn.commit()
    return conn


# --- the Italian watchlist, applied by bill KEY ----------------------------
#
# As in the US (src/us_store.py), never by title: Italian bill titles name
# the statute they amend, so "legge 19 febbraio 2004, n. 40" is the title of
# a dozen bills, some of them on surrogacy and some on IVF access.

_WATCH = {}


def watchlist(path=None):
    """{bill_key: (areas, why)} from config/watchlist-it.yaml: its `bills`
    and, since IT3 (12 October 2026), its `regional` section, keyed by
    it_reg_acts.act_key ('lom/XII/pdl-212')."""
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "config", "watchlist-it.yaml")
    if path not in _WATCH:
        with open(path, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        _WATCH[path] = {k: (list(v.get("areas") or []), v.get("why"))
                        for section in ("bills", "regional")
                        for k, v in (raw.get(section) or {}).items()}
    return _WATCH[path]


def add_watch_areas(res, bill_key, path=None):
    """Union a watched bill's areas into a FilterResult, in place, and say so
    in watchlist_hits so the stored row shows where the area came from."""
    hit = watchlist(path).get(bill_key)
    if not hit:
        return res
    areas, _why = hit
    res.issue_areas = sorted(set(res.issue_areas or []) | set(areas))
    res.watchlist_hits = list(res.watchlist_hits or []) + ["watch:" + bill_key]
    if res.tier is None:
        res.tier = 2
    return res


def dumps(values):
    return json.dumps(values or [], ensure_ascii=False)
