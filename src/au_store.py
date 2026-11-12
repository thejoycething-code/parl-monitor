"""Tables for the Australian Federal Parliament monitor (phase 1, 9 October
2026): members, bills, House and Senate divisions and every member's vote.

See docs/australia-scope.md for what was measured and why. The schema follows
the US precedent (src/us_store.py): its own module, idempotent statements,
created by db.init_db so every store carries it and db.TABLES stays true.

SEPARATION GUARANTEE. Nothing outside tools/au_*.py writes these tables, and
nothing here touches another jurisdiction's table.

KEYS.
  * A bill is the Parliament's own bill ID, 'r7532' (introduced in the House)
    or 's1518' (introduced in the Senate). It is the ID ParlInfo, the Hansard
    and the Federal Register of Legislation all use. Titles are never keys:
    "Treasury Laws Amendment (2025 Measures No. 1) Bill" exists in every
    Parliament.
  * A member is the OpenAustralia PERSON ID ('10007'), the identity the
    division lists carry (through an office ID that resolves to a person).
    The APH's own PHID ('R36') is kept beside it where the Parliamentary
    Handbook gives exactly one match, never a guessed one.
  * A division is '<chamber>-<date>-<number>', 'senate-2026-09-17-8': each
    chamber numbers its divisions from 1 on every sitting day.

PARTY IS STORED PER VOTE, as in Canada and the US: `au_votes.party` is the
party of the office spell the division list names (OpenAustralia opens a new
office ID when a member changes party). `au_members.party` is only the latest.

A BILL LAPSES WITH ITS PARLIAMENT. When the House is dissolved for an
election every bill before either House lapses; it comes back, if at all,
under a new ID. Nothing in a bill's own record says so, so `au_bills.parliament`
is what a board reads, never `last_stage`.
"""

from __future__ import annotations

import json
import os

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS au_members (
        person_id    TEXT PRIMARY KEY,   -- OpenAustralia person ID: '10007'
        name         TEXT,
        party        TEXT,               -- latest seen; see au_votes.party
        house        TEXT,               -- 'house' / 'senate', latest office
        electorate   TEXT,               -- House division, or the senator's state
        phid         TEXT,               -- APH Parliamentary Handbook ID, only when unambiguous
        current      INTEGER,            -- 1 while an office is open
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS au_offices (
        office_id    TEXT PRIMARY KEY,   -- 'member/857', 'lord/100969' (OpenAustralia)
        person_id    TEXT NOT NULL,
        house        TEXT,
        party        TEXT,               -- the party for THIS spell (see role)
        role         TEXT,               -- 'PRES', 'DPRES', 'SPK', 'CWM': OpenAustralia
                                         -- opens a spell for the chair and writes the
                                         -- role where the party goes; party is then the
                                         -- person's last real party before it
        electorate   TEXT,
        from_date    TEXT,
        to_date      TEXT                -- '9999-12-31' while open
    )""",
    """CREATE TABLE IF NOT EXISTS au_bills (
        bill_id      TEXT PRIMARY KEY,   -- 'r7532' / 's1518'
        parliament   INTEGER,            -- 48: the Parliament it was first seen in
        origin       TEXT,               -- 'house' / 'senate', from the ID's prefix
        title        TEXT,               -- as the Hansard heading names it
        first_date   TEXT,               -- first sitting day the Hansard names it
        last_stage   TEXT,               -- 'Second Reading', 'Third Reading', ...
        last_stage_chamber TEXT,
        last_stage_date TEXT,
        act_id       TEXT,               -- Federal Register of Legislation: 'C2026A00005'
        act_name     TEXT,
        assent_date  TEXT,
        areas        TEXT,               -- JSON list; taxonomy + watchlist-au by key
        matched_terms TEXT,              -- JSON list
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS au_divisions (
        division_key TEXT PRIMARY KEY,   -- 'senate-2026-09-17-8'
        chamber      TEXT NOT NULL,      -- 'house' / 'senate'
        parliament   INTEGER,
        date         TEXT NOT NULL,
        number       INTEGER NOT NULL,   -- the day's division number
        time         TEXT,
        major_heading TEXT,
        minor_heading TEXT,              -- 'Universities Accord (...) Bill 2026; Second Reading'
        bill_ids     TEXT,               -- JSON list: every bill tagged on the debate (cognates)
        question     TEXT,               -- the Chair's words: 'The question is that ...'
        motion       TEXT,               -- the nearest 'I move ...' before it, if any
        ayes         INTEGER,
        noes         INTEGER,
        pairs        INTEGER,
        own_areas    TEXT,               -- JSON: matched on the division's OWN text
        areas        TEXT,               -- JSON: own + every tagged bill's
        matched_terms TEXT,
        tier         INTEGER,
        source_url   TEXT,               -- the ParlInfo Hansard page
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS au_votes (
        division_key TEXT NOT NULL,
        person_id    TEXT NOT NULL,
        office_id    TEXT,
        position     TEXT,               -- 'Aye' / 'No' / 'Paired' (side not published)
        party        TEXT,               -- AT THE VOTE: the office spell's party
        electorate   TEXT,
        PRIMARY KEY (division_key, person_id)
    ) WITHOUT ROWID""",
    # One row per Hansard day file read, with the listing's own modified stamp:
    # OpenAustralia re-parses old days (all of June 2026 was rewritten on 25
    # August), so a file is re-read only when its stamp moves.
    """CREATE TABLE IF NOT EXISTS au_hansard_files (
        path         TEXT PRIMARY KEY,   -- 'senate_debates/2026-09-17.xml'
        chamber      TEXT,
        date         TEXT,
        listed_modified TEXT,            -- as the directory listing gives it
        read_at      TEXT,
        divisions    INTEGER
    )""",
    # --- the week ahead (tools/au_schedule.py, 9 October 2026) ---------------
    # The APH sitting calendar, Notice Papers and Daily Programs are on
    # aph.gov.au, which refuses our collectors. What answers is the Federal
    # Register of Legislation: every legislative instrument open for
    # disallowance, with the LAST DAY each House can disallow it. That day is
    # the fifteenth sitting day after tabling, counted on the Register's own
    # copy of the sitting calendar, so every such date still ahead is a day
    # that House is due to sit (au_sitting_days).
    """CREATE TABLE IF NOT EXISTS au_instruments (
        title_id     TEXT PRIMARY KEY,   -- Register title ID: 'F2026L00968'
        name         TEXT,
        collection   TEXT,               -- 'LegislativeInstrument'
        making_date  TEXT,
        registered_at TEXT,
        last_day_house  TEXT,            -- last day the House can disallow; NULL when the
        last_day_senate TEXT,            -- Register gives none (9999-12-31: not yet tabled
                                         -- there, or a disallowance motion is pending)
        enabling_acts TEXT,              -- JSON: Register IDs of the Acts it is made under
        bill_id      TEXT,               -- the bill of this Parliament whose Act enables it
                                         -- (au_bills.act_id), when one does
        own_areas    TEXT,               -- JSON: matched on the instrument's own name
        areas        TEXT,               -- JSON: own + the enabling Act's (watchlist-au acts:)
                                         -- + the enabling bill's
        areas_from   TEXT,               -- 'own' / 'act' / 'bill'
        matched_terms TEXT,
        tier         INTEGER,
        scrutiny     TEXT,               -- JSON: tabling and disallowance motion events;
                                         -- read only for instruments on our ground
        open         INTEGER,            -- 1 while the Register lists it open for disallowance
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS au_sitting_days (
        chamber      TEXT NOT NULL,      -- 'house' / 'senate'
        date         TEXT NOT NULL,
        source       TEXT,               -- 'frl-disallowance': a last day for disallowance
        instruments  INTEGER,            -- how many open instruments' clocks end that day
        first_seen   TEXT,
        last_seen    TEXT,
        PRIMARY KEY (chamber, date)
    )""",
    # The Parliamentary Handbook's own record of each Parliament: a
    # dissolution date appearing here is the one signal that every bill
    # before Parliament has lapsed.
    # The House's business for its coming sitting days, from HouseLive
    # (src/au_houselive.py, tools/au_schedule.py, 20 October 2026): each
    # Daily Program item and each Notice Paper entry that links a bill.
    # Re-read every run: a day's rows are replaced when that day is read.
    """CREATE TABLE IF NOT EXISTS au_house_business (
        item_id      TEXT PRIMARY KEY,   -- 'dp/2026-10-15/3', 'np/2026-10-15/r7559'
        date         TEXT NOT NULL,      -- the sitting day the document is for
        source       TEXT,               -- 'program' (Daily Program) / 'notice paper'
        time         TEXT,               -- 'HH:MM' from the Program's time heading
        status       TEXT,               -- the rubric ('Government business - Notices')
        text         TEXT,               -- the item, verbatim (dashes as ' - ')
        bills        TEXT,               -- JSON: the ParlInfo bill IDs it links ('r7553')
        url          TEXT,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # The Constituencies page (29 October 2026, tools/pull_au_seat_results.py,
    # src/au_constituencies.py): every candidate's result in every division
    # at each federal general election 2004-2025 and House by-election since
    # 2005 the AEC Tally Room publishes, keyed on the division's name AT THAT
    # ELECTION (a seat's history is its same-name record). votes are first
    # preferences (all vote types), tcp_votes the two-candidate-preferred
    # count; a by-election before 2017 has who was elected and for which
    # party only. AEC data, CC BY 4.0. Read once per event.
    """CREATE TABLE IF NOT EXISTS au_seat_results (
        event_id     TEXT NOT NULL,      -- the AEC's: '31496' (2025)
        kind         TEXT,               -- 'ge' / 'by'
        year         INTEGER,
        seat         TEXT NOT NULL,      -- the division's name at that election
        state        TEXT,               -- 'NSW'
        position     INTEGER NOT NULL,   -- by first preferences
        candidate    TEXT NOT NULL,
        party        TEXT,               -- the AEC's name, as printed
        party_ab     TEXT,
        votes        INTEGER,            -- first preferences
        share        REAL,               -- per cent of the formal first preferences
        swing        REAL,               -- the AEC's first-preference swing, points
        elected      INTEGER,
        tcp_votes    INTEGER,            -- the two-candidate-preferred count, the TCP pair only
        tcp_share    REAL,
        majority     INTEGER,            -- the winner's TCP margin, on the winner's row
        total_votes  INTEGER,            -- formal first preferences in the division
        source       TEXT,               -- 'aec-csv' / 'aec-division-page' / 'aec-tcp-polling-places'
        url          TEXT,
        last_seen    TEXT,
        PRIMARY KEY (event_id, seat, position)
    )""",
    # One row per event read (or marked as publishing nothing), so each is read once.
    """CREATE TABLE IF NOT EXISTS au_seat_events (
        event_id     TEXT PRIMARY KEY,
        kind         TEXT,
        year         INTEGER,
        division     TEXT,               -- a by-election's
        url          TEXT,
        source       TEXT,               -- as au_seat_results.source, or 'none: why'
        rows         INTEGER,
        read_at      TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS au_parliaments (
        parliament   INTEGER PRIMARY KEY,
        name         TEXT,
        election     TEXT,
        opening      TEXT,
        dissolution  TEXT,               -- NULL while the Parliament stands
        ended        TEXT,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # The Elections page (29 October 2026, tools/pull_au_elections.py,
    # src/au_elections.py, src/country_elections_page.py): every federal
    # general election since 2001 and House by-election since 2005 the AEC
    # Tally Room lists, keyed on the AEC's event ID. poll_date is the
    # Handbook's (a Parliament's DateElection, or the by-election winner's
    # service record), NULL when neither dates it, never guessed.
    """CREATE TABLE IF NOT EXISTS au_elections (
        event_id     TEXT PRIMARY KEY,   -- the AEC's: '31496' (2025), '31633' (Farrer 2026)
        kind         TEXT NOT NULL,      -- 'ge' / 'by'
        year         INTEGER,
        name         TEXT,               -- the index's: '2026 Farrer by-election'
        division     TEXT,               -- a by-election's division
        poll_date    TEXT,
        date_source  TEXT,               -- 'handbook-parliaments' / 'handbook-service'
        winner       TEXT,               -- a by-election's, as the Handbook names them
        url          TEXT,               -- the event's Tally Room page
        results_source TEXT,             -- 'members-elected' / 'tcp-page' / 'tcp-polling-places' / 'none: ...'
        results_read TEXT,               -- when; NULL until read (read once)
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # The AEC's results for each event, read once: a general election's
    # members elected (one row per division, no votes), a by-election's TCP
    # candidates (votes and share from the division page from 2017; before,
    # who was elected only). AEC data, CC BY 4.0.
    """CREATE TABLE IF NOT EXISTS au_election_results (
        event_id     TEXT NOT NULL,
        division     TEXT NOT NULL,
        state        TEXT,
        candidate    TEXT NOT NULL,
        party        TEXT,               -- the AEC's name, as printed ('Liberal', 'One Nation')
        party_ab     TEXT,
        votes        INTEGER,            -- TCP votes, where the division page gives them
        share        REAL,               -- TCP per cent
        elected      INTEGER,
        source       TEXT,
        url          TEXT,
        last_seen    TEXT,
        PRIMARY KEY (event_id, division, candidate)
    )""",
    # --- debates (tools/au_debates.py, 9 October 2026) ------------------------
    # Speeches on our ground from the same OpenAustralia day files the
    # divisions come from. Only speeches on our ground are stored, with an
    # excerpt of at most 400 characters, never the text.
    """CREATE TABLE IF NOT EXISTS au_speeches (
        speech_key   TEXT PRIMARY KEY,   -- 'senate/2026-09-16.10.1': chamber + OpenAustralia
                                         -- speech ID of the speech's first segment
        chamber      TEXT NOT NULL,      -- 'house' / 'senate'
        parliament   INTEGER,
        date         TEXT NOT NULL,
        time         TEXT,
        person_id    TEXT,               -- OpenAustralia person ID (au_members)
        office_id    TEXT,
        phid         TEXT,               -- APH Handbook ID, when au_members has one
        name         TEXT,               -- as the Hansard names the speaker
        party        TEXT,               -- AT THE TIME: the office spell's party
        kind         TEXT,               -- 'speech' / 'motion' (moved: 'I move') /
                                         -- 'notice' (under the NOTICES heading)
        major_heading TEXT,
        minor_heading TEXT,
        bill_ids     TEXT,               -- JSON: bills tagged on the debate (it is ON them)
        words        INTEGER,
        own_areas    TEXT,               -- JSON: the speaker's own words (and the heading,
                                         -- for a speech of MIN_WORDS or more)
        areas        TEXT,               -- JSON: own + a bill's, in the narrow cases only
        areas_from   TEXT,               -- 'own' / 'watch' / 'bill'
        matched_terms TEXT,
        tier         INTEGER,
        excerpt      TEXT,               -- at most 400 characters
        url          TEXT,               -- the OpenAustralia page for the speech
        source_url   TEXT,               -- the ParlInfo Hansard page the parse names
        triage_score INTEGER,
        why_it_matters TEXT,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # One row per day file read for debates, with the listing's stamp (a
    # re-parsed day is read again) and what came of it.
    """CREATE TABLE IF NOT EXISTS au_debate_days (
        path         TEXT PRIMARY KEY,   -- 'senate_debates/2026-09-16.xml'
        chamber      TEXT,
        date         TEXT,
        listed_modified TEXT,
        read_at      TEXT,
        speeches     INTEGER,            -- speeches read (interjections and unknown speakers aside)
        ours         INTEGER,            -- of those, stored as on our ground
        unresolved   INTEGER,            -- segments whose speaker resolved to no person
        last_seen    TEXT                -- re-stamped every run while the listing names it
    )""",
    # The Ministry and the Opposition's shadow ministry (29 October 2026, the
    # Australia "Ministers and departments" page; tools/pull_au_ministers.py,
    # src/au_ministers.py, src/country_ministers_page.py), both from the
    # Parliamentary Handbook API. au_ministries is every Ministry since 1901
    # and every shadow ministry the Handbook lists; au_gov_posts the current
    # one's records (ministryrecords / shadowministryrecords), one row per
    # person, post and start date, keyed on the Handbook's PHID (au_members.phid
    # where unambiguous). started/ended are the Handbook's own; a post a
    # complete read no longer lists is gone_seen, dated by the read, as the
    # UK's gov_posts. A refused week keeps every row as it was.
    """CREATE TABLE IF NOT EXISTS au_ministries (
        kind         TEXT NOT NULL,      -- 'ministry' / 'shadow'
        mid          INTEGER NOT NULL,   -- the Handbook's MID / SMID: 75, 48
        ordinal      TEXT,               -- '75th'
        name         TEXT,               -- 'Albanese Ministry (2nd)', 'Taylor Shadow Ministry'
        started      TEXT,
        ended        TEXT,               -- NULL while it stands
        first_seen   TEXT,
        last_seen    TEXT,
        PRIMARY KEY (kind, mid)
    )""",
    """CREATE TABLE IF NOT EXISTS au_gov_posts (
        kind         TEXT NOT NULL,      -- 'ministry' / 'shadow'
        mid          INTEGER NOT NULL,   -- au_ministries.mid
        phid         TEXT NOT NULL,      -- the Handbook's PHID: 'R36'
        title        TEXT NOT NULL,      -- Role, Prep and Entity joined: 'Minister for the Arts'
        started      TEXT NOT NULL,      -- RDateStart, the Handbook's ('' when it gives none)
        role         TEXT,               -- 'Minister', 'Cabinet Minister', 'Assistant Minister', ...
        prep         TEXT,
        entity       TEXT,               -- the portfolio, as printed
        display_name TEXT,               -- 'BOWEN, the Hon. Christopher (Chris) Eyles'
        chamber      TEXT,               -- 'Member' / 'Senator'
        ended        TEXT,               -- RDateEnd, the Handbook's
        first_seen   TEXT,
        last_seen    TEXT,
        gone_seen    TEXT,               -- the day a complete read no longer listed it
        PRIMARY KEY (kind, mid, phid, title, started)
    )""",
    # Petitions as the Hansard prints them (29 October 2026, tools/au_petitions.py,
    # src/au_petitions.py): the petitions themselves are country_petitions rows
    # (cc 'au'); these are the days read and the House's ministerial responses.
    """CREATE TABLE IF NOT EXISTS au_petition_days (
        path         TEXT PRIMARY KEY,   -- 'representatives_debates/2026-10-12.xml' (the scrapedxml listing's)
        chamber      TEXT,
        date         TEXT,
        listed_modified TEXT,            -- the scrapedxml listing's stamp when read
        read_at      TEXT,
        petitions    INTEGER,            -- petitions presented or tabled that day
        responses    INTEGER,            -- ministerial responses presented (House)
        ours         INTEGER,            -- petitions on our ground
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS au_petition_responses (
        date         TEXT NOT NULL,      -- the day the House's Petitions Committee presented it
        seq          INTEGER NOT NULL,   -- its place in that day's list, from 1
        subject      TEXT,               -- the Hansard's heading: 'Migration'
        minister     TEXT,               -- 'Assistant Minister for Immigration, Mr Thistlethwaite'
        cites        TEXT,               -- JSON: petition numbers its letter names ('EN10015')
        excerpt      TEXT,               -- the letter, at most 600 characters
        areas        TEXT,               -- JSON, from the subject and the excerpt
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT,
        PRIMARY KEY (date, seq)
    )""",
    "CREATE INDEX IF NOT EXISTS au_speeches_date ON au_speeches (date)",
    "CREATE INDEX IF NOT EXISTS au_votes_member ON au_votes (person_id)",
    "CREATE INDEX IF NOT EXISTS au_offices_person ON au_offices (person_id)",
)

TABLES = ("au_members", "au_offices", "au_bills", "au_divisions", "au_votes", "au_elections", "au_election_results",
          "au_hansard_files", "au_instruments", "au_sitting_days", "au_parliaments",
          "au_speeches", "au_debate_days", "au_house_business", "au_ministries", "au_gov_posts",
          "au_petition_days", "au_petition_responses")


# The judge's score and why-line (tools/au_triage.py), added after the first
# live run (9 October 2026). Scored once, ever, as every judge here is.
ADDED_COLUMNS = (
    ("au_bills", "triage_score", "INTEGER"),
    ("au_bills", "why_it_matters", "TEXT"),
    ("au_divisions", "triage_score", "INTEGER"),
    ("au_divisions", "why_it_matters", "TEXT"),
)

# The Constituencies page's tables (29 October 2026, tools/pull_au_seat_results.py).
TABLES += ("au_seat_results", "au_seat_events")
# Committees (tools/au_committees.py, 29 October 2026), on their own lines.
SCHEMA += (
    # Committees (29 October 2026, tools/au_committees.py, src/au_committees.py):
    # the Parliamentary Handbook's current committees and their members, and
    # the committee business the Hansard records (reports, government
    # responses, referrals and reporting dates). `stale` says why a row the
    # Handbook calls current is not (see src/au_committees.py, STALE MEMBERSHIP).
    """CREATE TABLE IF NOT EXISTS au_committees (
        cid          TEXT PRIMARY KEY,   -- the Handbook's CID: 'CS116'
        name         TEXT,               -- 'Community Affairs: Legislation'
        chamber      TEXT,               -- 'House' / 'Senate' / 'Joint'
        ctype        TEXT,               -- 'Senate Legislative and General Purpose Standing', ...
        started      TEXT,
        ended        TEXT,
        parliaments  TEXT,               -- JSON: the Parliaments it sat in
        member_count INTEGER,            -- the Handbook's CurrentMemberCount (not trusted for seats)
        stale        TEXT,               -- why it is not current although the Handbook says so; NULL when it is
        members_read TEXT,               -- the day its members were last read
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS au_committee_members (
        cid          TEXT NOT NULL,
        phid         TEXT NOT NULL,      -- the Handbook's PHID (au_members.phid)
        name         TEXT,               -- 'WHITEAKER, Ellie', as the Handbook prints it
        roles        TEXT,               -- 'Chair, Member', 'Substitute member'
        started      TEXT NOT NULL,
        ended        TEXT,               -- NULL while open
        stale        TEXT,               -- why an open service is no seat; NULL when it is one
        last_seen    TEXT,
        PRIMARY KEY (cid, phid, started)
    )""",
    """CREATE TABLE IF NOT EXISTS au_committee_events (
        event_key    TEXT PRIMARY KEY,   -- 'senate-2026-10-15-1-r4'
        chamber      TEXT,
        date         TEXT,
        committee    TEXT,               -- as the Hansard names it: 'Economics Legislation Committee'
        kind         TEXT,               -- report / response / reference / referral / reporting_date / appointment / membership / other
        subject      TEXT,               -- the inquiry or the bills, from the words said
        bill_titles  TEXT,               -- JSON: titles named
        bills        TEXT,               -- JSON: bill IDs ('r7553'), tagged or joined by title
        report_by    TEXT,               -- ISO reporting date, when set or extended
        outcome      TEXT,               -- agreed / negatived (a motion), NULL when not one
        via          TEXT,               -- 'Selection of Bills Committee report No. 13 of 2026'
        excerpt      TEXT,               -- at most 600 characters of what was said
        speaker      TEXT,
        office_id    TEXT,
        own_areas    TEXT,               -- JSON: its own words
        areas        TEXT,               -- JSON: + its bills' areas
        areas_from   TEXT,               -- 'own' / 'bill' / 'watch'
        matched_terms TEXT,
        tier         INTEGER,
        url          TEXT,               -- the OpenAustralia page of the speech
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS au_committee_days (
        path         TEXT PRIMARY KEY,   -- 'senate_debates/2026-10-15.xml'
        chamber      TEXT,
        date         TEXT,
        listed_modified TEXT,
        read_at      TEXT,
        events       INTEGER,
        ours         INTEGER,
        last_seen    TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS au_committee_events_date ON au_committee_events (date)",
)
TABLES += ("au_committees", "au_committee_members", "au_committee_events", "au_committee_days")


def ensure_schema(conn):
    from src import vote_intern   # the votes table is stored as numbers (src/vote_intern.py)
    vote_intern.run_schema(conn, SCHEMA)
    for table, column, kind in ADDED_COLUMNS:
        have = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}
        if column not in have:
            conn.execute("ALTER TABLE {0} ADD COLUMN {1} {2}".format(table, column, kind))
    conn.commit()
    return conn


# --- the Australian watchlist, applied by bill KEY ---------------------------
#
# As in the US: a key is exact, a title term is not. "Sex Discrimination
# Amendment" names a dozen bills a Parliament, most of them about something
# else; the one that matters is a bill ID.

_WATCH = {}


def watchlist(path=None):
    """{bill_id: (areas, why)} from config/watchlist-au.yaml."""
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "config", "watchlist-au.yaml")
    if path not in _WATCH:
        with open(path, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        _WATCH[path] = {k: (list(v.get("areas") or []), v.get("why"))
                        for k, v in (raw.get("bills") or {}).items()}
    return _WATCH[path]


_ACTS = {}


def act_watchlist(path=None):
    """{Register title ID: (areas, why)} from the acts: section of
    config/watchlist-au.yaml: principal Acts whose instruments are ours."""
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "config", "watchlist-au.yaml")
    if path not in _ACTS:
        with open(path, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        _ACTS[path] = {k: (list(v.get("areas") or []), v.get("why"))
                       for k, v in (raw.get("acts") or {}).items()}
    return _ACTS[path]


def add_watch_areas(res, bill_id, path=None):
    """Union a watched bill's areas into a FilterResult, in place, and say so
    in watchlist_hits so the stored row shows where the area came from."""
    hit = watchlist(path).get(bill_id)
    if not hit:
        return res
    areas, _why = hit
    res.issue_areas = sorted(set(res.issue_areas or []) | set(areas))
    res.watchlist_hits = list(res.watchlist_hits or []) + ["watch:" + bill_id]
    if res.tier is None:
        res.tier = 2
    return res


def dumps(values):
    return json.dumps(values or [])
