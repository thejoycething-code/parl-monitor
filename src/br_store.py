"""Tables for the Brazil National Congress monitor (phase 1, 9 October 2026):
members of both chambers, the proposições their recorded votes are about,
every nominal vote of the Câmara dos Deputados and the Senado Federal, each
member's position, and the Câmara party leaders' orientations.

See docs/brazil-scope.md for what was measured and why. The schema follows
the US precedent (src/us_store.py): its own module, idempotent statements,
created by db.init_db so every store carries it and db.TABLES stays true.

SEPARATION GUARANTEE. Nothing outside tools/br_*.py writes these tables,
and nothing here touches another jurisdiction's table.

KEYS.
  * A proposição is its type, number and year as Congress prints them:
    'PL 1904/2024', 'PEC 164/2012'. Since 2019 both chambers share one
    numbering, so a bill keeps its key when it crosses from one house to the
    other. Before 2019 they numbered separately, so a Senate proposição from
    before 2019 is prefixed 'SF ' ('SF PEC 5/2017') rather than risk taking
    a Câmara bill's key. A Câmara record with no number or year (a rapporteur's
    opinion, 'PRL 1/0') is keyed on its Câmara ID: 'camara:2645880'.
    Never a title: titles repeat, and an ementa is rewritten as a bill moves.
  * A member is their chamber and that chamber's own ID: 'camara-160561',
    'senado-5672'. The two houses do not share an ID space, so a deputy who
    becomes a senator is two members here, joined later if ever needed.
  * A vote is 'camara-<idVotacao>' ('camara-2611313-31') or
    'senado-<codigoSessaoVotacao>' ('senado-7101').

PARTY IS STORED PER VOTE: `br_votes.party` is the party printed on that
vote. Brazilian deputies change party often (the party-switch window of
every election year), so `br_members.party` is only the latest seen.

ONLY NOMINAL VOTES ARE STORED. Most decisions in both houses are symbolic
votes, with no individual positions (the Câmara recorded 13,827 votações in
2025 and 550 of them were nominal). A symbolic vote says nothing about any
member, so it is not a division here.
"""

from __future__ import annotations

import json
import os

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS br_members (
        member_key   TEXT PRIMARY KEY,   -- 'camara-160561' / 'senado-5672'
        chamber      TEXT NOT NULL,      -- 'camara' / 'senado'
        source_id    TEXT NOT NULL,      -- the chamber's own ID
        name         TEXT,               -- parliamentary name, as printed
        party        TEXT,               -- latest seen; see br_votes.party
        uf           TEXT,               -- two-letter state
        in_office    INTEGER,            -- 1 when the chamber's current list carries them
        as_of        TEXT,               -- date of the fact stored
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS br_bills (
        bill_key     TEXT PRIMARY KEY,   -- 'PL 1904/2024'
        sigla        TEXT,               -- PL, PEC, PLP, PDL, MPV, REQ ...
        numero       INTEGER,
        ano          INTEGER,
        camara_id    INTEGER,            -- dadosabertos.camara.leg.br proposição ID
        senado_codigo INTEGER,           -- the Senate's codigoMateria
        ementa       TEXT,
        ementa_detalhada TEXT,           -- Câmara only
        keywords     TEXT,               -- Câmara indexing terms; carries words the ementa omits
        presented    TEXT,               -- ISO date
        status       TEXT,               -- latest situação, as printed
        url          TEXT,               -- full text (inteiro teor)
        detail_fetched INTEGER,          -- 1 once the Câmara detail record was read
        areas        TEXT,               -- JSON list; watchlist-br by key (+ taxonomy-pt once approved)
        matched_terms TEXT,              -- JSON list
        tier         INTEGER,
        former_keys  TEXT,               -- JSON list: numbers this bill was stored under before a renumbering
        renamed_on   TEXT,               -- ISO date of the latest renumbering seen
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS br_divisions (
        division_key TEXT PRIMARY KEY,   -- 'camara-2611313-31' / 'senado-7101'
        chamber      TEXT NOT NULL,
        source_id    TEXT NOT NULL,
        date         TEXT,               -- ISO date
        organ        TEXT,               -- 'PLEN' or a committee ('CCJC')
        description  TEXT,               -- the chamber's own words
        result       TEXT,               -- Câmara: 'approved' / 'rejected'; Senado: its code
        yes          INTEGER,
        no           INTEGER,
        other        INTEGER,
        secret       INTEGER,            -- Senado secret ballot: positions say only who voted
        bill_key     TEXT,               -- the substantive proposição voted on, or NULL
        linked_bills TEXT,               -- JSON: every proposição the chamber links to the vote
        own_areas    TEXT,               -- JSON: matched on the vote's OWN text
        areas        TEXT,               -- JSON: own + every linked bill's
        matched_terms TEXT,
        tier         INTEGER,
        positions_fetched INTEGER,       -- 1 once every position is stored; 2 a symbolic committee vote (no roll call); 3 a hole in the source (no positions on 3 days)
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS br_votes (
        division_key TEXT NOT NULL,
        member_key   TEXT NOT NULL,
        position     TEXT,               -- as printed: 'Sim', 'Não', 'Abstenção', 'Obstrução', 'Artigo 17', 'Votou' ...
        party        TEXT,               -- AT THE VOTE
        uf           TEXT,
        PRIMARY KEY (division_key, member_key)
    ) WITHOUT ROWID""",
    """CREATE TABLE IF NOT EXISTS br_orientations (
        division_key TEXT NOT NULL,
        bloc         TEXT NOT NULL,      -- party, bloc, 'Governo', 'Oposição', 'Maioria' ...
        orientation  TEXT,               -- 'Sim', 'Não', 'Liberado', 'Obstrução' ...
        PRIMARY KEY (division_key, bloc)
    )""",
    "CREATE INDEX IF NOT EXISTS br_divisions_bill ON br_divisions (bill_key)",
    "CREATE INDEX IF NOT EXISTS br_votes_member ON br_votes (member_key)",
)

# Parity package 6 (21 October 2026): the top court's rulings on our ground,
# the shared shape (src/courts.py); written only by tools/country_courts.py br.
from src import courts as _courts  # noqa: E402

SCHEMA = SCHEMA + _courts.schema("br")

TABLES = ("br_members", "br_bills", "br_divisions", "br_votes", "br_orientations", "br_rulings")

# The Ministers of State (29 October 2026, the Brazil "Ministers and
# departments" page; tools/pull_br_ministers.py, src/br_ministers.py,
# src/country_ministers_page.py), from the Planalto's list: one row per post
# and holder, in the page's order. The page gives no dates, so first_seen and
# gone_seen (the day a trusted read no longer listed the holder) date the
# changes, as the UK's gov_posts. member_key joins br_members only where one
# member's name fits (src/br_ministers.match), else NULL.
SCHEMA = SCHEMA + (
    """CREATE TABLE IF NOT EXISTS br_gov_posts (
        title        TEXT NOT NULL,      -- as printed: 'Ministra de Estado da Casa Civil da Presidência da República'
        name         TEXT NOT NULL,      -- the holder's full civil name, as printed
        portfolio    TEXT,               -- 'Casa Civil da Presidência da República'
        grp          TEXT,               -- 'presidency' / 'status' (AGU, CGU) / 'ministry'
        gender       TEXT,               -- 'f' / 'm', from Ministra / Ministro
        position     INTEGER,            -- the Planalto's order
        member_key   TEXT,               -- br_members, where unambiguous
        page_updated TEXT,               -- the page's own "Atualizado em", ISO
        first_seen   TEXT,
        last_seen    TEXT,
        gone_seen    TEXT,
        PRIMARY KEY (title, name)
    )""",
)
TABLES = TABLES + ("br_gov_posts",)

MEMBER_UPSERT = (
    "INSERT INTO br_members (member_key, chamber, source_id, name, party, uf, in_office, "
    "as_of, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
    "ON CONFLICT(member_key) DO UPDATE SET "
    "name=COALESCE(br_members.name, excluded.name), "
    "party=CASE WHEN {newer} THEN COALESCE(excluded.party, br_members.party) ELSE br_members.party END, "
    "uf=CASE WHEN {newer} THEN COALESCE(excluded.uf, br_members.uf) ELSE br_members.uf END, "
    "in_office=COALESCE(excluded.in_office, br_members.in_office), "
    "as_of=CASE WHEN {newer} THEN excluded.as_of ELSE br_members.as_of END, "
    "last_seen=excluded.last_seen").format(
        newer="COALESCE(excluded.as_of, '') >= COALESCE(br_members.as_of, '')")


# Columns added after a store was first built (10 October 2026, the edition
# shows both numbers of a renumbered bill): added in place, idempotently.
ADDED_COLUMNS = (
    ("br_bills", "former_keys", "TEXT"),
    ("br_bills", "renamed_on", "TEXT"),
)

# The Elections page (29 October 2026, tools/pull_br_elections.py,
# src/br_elections.py, src/country_elections_page.py): the general
# elections of 2018, 2022 and 2026 from the TSE's open-data results files,
# aggregated to what the page draws; no candidate's personal data. A year's
# rows are replaced whole by a complete read, never in part.
SCHEMA = SCHEMA + (
    """CREATE TABLE IF NOT EXISTS br_elections (
        year         INTEGER NOT NULL,
        round        INTEGER NOT NULL,   -- NR_TURNO: 1, 2
        poll_date    TEXT,               -- DT_ELEICAO, ISO
        election_code TEXT,              -- CD_ELEICAO: '6259' (2026, state offices)
        generated    TEXT,               -- DT_GERACAO of the files read
        results_read TEXT,               -- when we last read them
        first_seen   TEXT,
        last_seen    TEXT,
        PRIMARY KEY (year, round)
    )""",
    """CREATE TABLE IF NOT EXISTS br_election_totals (
        year         INTEGER NOT NULL,
        round        INTEGER NOT NULL,
        office       TEXT NOT NULL,      -- 'president', 'governor', 'senator', 'federal_deputy'
        uf           TEXT NOT NULL,      -- two letters, 'ZZ' abroad (the President), 'BR' the sum
        electorate   INTEGER,            -- QT_APTOS
        turnout      INTEGER,            -- QT_COMPARECIMENTO
        abstentions  INTEGER,
        valid        INTEGER,            -- QT_TOTAL_VOTOS_VALIDOS
        blank        INTEGER,
        null_votes   INTEGER,            -- QT_TOTAL_VOTOS_NULOS
        last_seen    TEXT,
        PRIMARY KEY (year, round, office, uf)
    )""",
    """CREATE TABLE IF NOT EXISTS br_election_results (
        year         INTEGER NOT NULL,
        round        INTEGER NOT NULL,
        office       TEXT NOT NULL,
        uf           TEXT NOT NULL,      -- as br_election_totals.uf
        party        TEXT NOT NULL,      -- the TSE's sigla: 'PT', 'UNIÃO'
        candidate    TEXT NOT NULL,      -- the ballot name (President, governors); '' for a party's row
        number       TEXT,               -- the ballot number (= the party's for the President and governors)
        votes        INTEGER,            -- valid votes; the Chamber's: nominal plus list (legenda)
        seats        INTEGER,            -- seats won (the candidate's 1 or 0)
        party_name   TEXT,
        federation   TEXT,               -- SG_FEDERACAO, where the party ran in one
        elected      INTEGER,            -- candidates: 1 elected, 2 to the second round, 0 not; NULL a state's share of the President's
        status       TEXT,               -- DS_SIT_TOT_TURNO, as printed
        last_seen    TEXT,
        PRIMARY KEY (year, round, office, uf, party, candidate)
    )""",
)
TABLES = TABLES + ("br_elections", "br_election_totals", "br_election_results")


def ensure_schema(conn):
    from src import vote_intern   # the votes table is stored as numbers (src/vote_intern.py)
    vote_intern.run_schema(conn, SCHEMA)
    for table, col, kind in ADDED_COLUMNS:
        have = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}
        if col not in have:
            conn.execute("ALTER TABLE {0} ADD COLUMN {1} {2}".format(table, col, kind))
    conn.commit()
    return conn


def former_keys(raw):
    """The JSON former_keys column as a list ([] for NULL or junk)."""
    try:
        got = json.loads(raw) if isinstance(raw, str) else (raw or [])
    except (TypeError, ValueError):
        return []
    return [str(k) for k in got if k]


# --- the Brazil watchlist, applied by proposição KEY ------------------------
#
# Like the US one and for the same reason: a key is exact, a title is not.
# Many of the bills that matter most have ementas that never name the issue
# (PL 1904/2024 amends "arts. 124 to 128 of the Penal Code", which are the
# abortion articles; PL 2630/2020 is "Liberdade, Responsabilidade e
# Transparência na Internet").

_WATCH = {}


def watchlist(path=None):
    """{bill_key: (areas, why)} from config/watchlist-br.yaml."""
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "config", "watchlist-br.yaml")
    if path not in _WATCH:
        with open(path, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        _WATCH[path] = {k: (list(v.get("areas") or []), v.get("why"))
                        for k, v in (raw.get("bills") or {}).items()}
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


# The Constituencies page and its state pages (29 October 2026,
# tools/pull_br_seat_results.py, src/br_seat_results.py,
# src/br_constituencies.py): the TSE's results summed per state (UF), the
# state being the federal deputies' constituency. Written only by
# tools/pull_br_seat_results.py; a year's rows are replaced whole when it is
# re-read. Only the ballot name, party, votes and outcome are kept.
SCHEMA = SCHEMA + (
    """CREATE TABLE IF NOT EXISTS br_seat_results (
        year         INTEGER NOT NULL,   -- 2026, 2022, 2018
        round        INTEGER NOT NULL,   -- NR_TURNO: 1, or 2 for a second round
        uf           TEXT NOT NULL,      -- the state ('ZZ': the President's votes abroad)
        office       TEXT NOT NULL,      -- 'president' / 'governor' / 'senator' / 'federal_deputy'
        sq           TEXT NOT NULL,      -- the TSE's SQ_CANDIDATO
        name         TEXT,               -- the name on the ballot (NM_URNA_CANDIDATO)
        party        TEXT,               -- SG_PARTIDO, as printed that year
        federation   TEXT,               -- SG_FEDERACAO ('' when none)
        votes        INTEGER,            -- valid nominal votes, every municipality and zone summed
        share        REAL,               -- per cent of the race's valid nominal votes in the state
        elected      INTEGER,            -- 1 elected, 2 into the second round, 0 not
        status       TEXT,               -- DS_SIT_TOT_TURNO: 'ELEITO POR QP', 'ELEITO POR MÉDIA' ...
        position     INTEGER,            -- rank by votes in the race
        last_seen    TEXT,
        PRIMARY KEY (year, round, uf, office, sq)
    )""",
    """CREATE TABLE IF NOT EXISTS br_seat_parties (
        year         INTEGER NOT NULL,
        uf           TEXT NOT NULL,
        office       TEXT NOT NULL,      -- 'federal_deputy'
        party        TEXT NOT NULL,
        federation   TEXT,
        nominal      INTEGER,            -- votes for the party's candidates
        list_votes   INTEGER,            -- votes for the party (legenda), converted votes included
        votes        INTEGER,            -- nominal + list
        share        REAL,               -- per cent of the state's valid votes for federal deputy
        seats        INTEGER,            -- federal deputies elected
        last_seen    TEXT,
        PRIMARY KEY (year, uf, office, party)
    )""",
    """CREATE TABLE IF NOT EXISTS br_seat_events (
        year         INTEGER PRIMARY KEY,
        read_at      TEXT,               -- when the year's files were last read
        generated    TEXT,               -- the TSE's DT_GERACAO of consulta_cand
        deputies     INTEGER,            -- federal deputies elected, as read (513)
        first_seen   TEXT,
        last_seen    TEXT                -- re-stamped every run the step completes
    )""",
)
TABLES = TABLES + ("br_seat_results", "br_seat_parties", "br_seat_events")
