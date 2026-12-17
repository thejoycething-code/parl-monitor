"""Tables for the Canadian monitor: House divisions and bills (phase 1),
Hansard, petitions, Senate votes and the Canada Gazette (phase 2), Senate
Debates and House and joint committee evidence (ca_senate_sittings,
ca_committee_meetings, ca_testimony; 2 October 2026; Senate committees and
ca_committee_reports joined 12 October 2026), and the Supreme Court of
Canada (ca_judgments, ca_leave).

WHY A MODULE OF ITS OWN. Every other jurisdiction's schema lives in
`src/db.py`. These tables were kept here while the Canadian monitor was
groundwork, so a scoping build could not collide with work in progress on the
shared schema. Since phase 3 (26 September 2026) `db.init_db` calls
`ensure_schema` and the names are in `db.TABLES`: tests/test_db.py fails any
table written but not declared, and had been failing on these since phase 1.
The statements stay here, idempotent, with their own column migrations.

SEPARATION GUARANTEE. Nothing outside tools/ca_*.py reads or writes these
tables, and nothing here touches a Westminster, devolved, EU or German table.

PARTY IS STORED PER VOTE. The House publishes each participant's caucus on
the division itself, so `ca_votes.party` is the party the member voted in,
not the one they sit in today. `ca_members.party` is only the latest seen.
The Northern Ireland roster taught that joining a past vote to today's party
misattributes every floor-crosser (src/ni_store.py).
"""

from __future__ import annotations

import json
import re

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS ca_members (
        person_id    TEXT PRIMARY KEY,   -- the House's PersonId
        name         TEXT,
        party        TEXT,               -- latest caucus seen; see ca_votes.party
        constituency TEXT,
        province     TEXT,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # The Ministry and the parliamentary secretaries (28 October 2026, the
    # Canada "Ministers and departments" page; tools/pull_ca_ministers.py,
    # src/country_ministers_page.py). ca_gov_posts is the House's own lists
    # (ourcommons.ca /members/en/ministry/xml and /Members/en/parliamentary-secretaries/
    # xml): one row per holder and title, keyed on the House's PersonId.
    # started/ended are the House's dates (the Ministry only: the
    # parliamentary secretaries' list has none, so their changes are dated by
    # snapshot, first_seen and gone_seen, as the UK's gov_posts). Only a
    # complete read of a list marks a holder it no longer lists gone; a
    # refused week keeps every row as it was.
    """CREATE TABLE IF NOT EXISTS ca_gov_posts (
        kind         TEXT NOT NULL,      -- 'ministry' or 'parliamentary_secretary'
        person_id    TEXT NOT NULL,      -- the House's PersonId (ca_members)
        title        TEXT NOT NULL,      -- the House's title, verbatim
        name         TEXT,
        honorific    TEXT,               -- 'Hon.', 'Right Hon.'
        precedence   INTEGER,            -- the Ministry's order of precedence
        province     TEXT,
        constituency TEXT,               -- parliamentary secretaries only
        caucus       TEXT,               -- parliamentary secretaries only
        started      TEXT,               -- FromDateTime, the House's
        ended        TEXT,               -- ToDateTime, the House's
        first_seen   TEXT,
        last_seen    TEXT,
        gone_seen    TEXT,               -- the day a complete read no longer listed it
        PRIMARY KEY (kind, person_id, title)
    )""",
    # The Prime Minister's Office's own pages (pm.gc.ca /en/cabinet,
    # /en/secretaries-state, /en/parliamentary-secretaries; Crown copyright,
    # non-commercial reproduction allowed): the fuller titles the House
    # shortens ('Minister of Justice and Attorney General of Canada and
    # Minister responsible for ...'), and who sits in Cabinet. No PersonId:
    # person_id is matched by name (src/ca_ministers.match), NULL
    # when no one fits, never a guess.
    """CREATE TABLE IF NOT EXISTS ca_gov_pm_roles (
        page         TEXT NOT NULL,      -- 'cabinet', 'secretaries-state', 'parliamentary-secretaries'
        name         TEXT NOT NULL,      -- as printed, honorific dropped
        role         TEXT,               -- as printed
        position     INTEGER,            -- order on the page
        person_id    TEXT,               -- matched by name, else NULL
        first_seen   TEXT,
        last_seen    TEXT,
        gone_seen    TEXT,
        PRIMARY KEY (page, name)
    )""",
    # The Official Opposition's shadow cabinet (28 October 2026: Chris
    # approved the source the same day): the Conservative Party's own page,
    # www.conservative.ca/team/shadow-cabinet/ (tools/pull_ca_ministers.py).
    # One row per member and critic role; the member is matched to
    # ca_members by riding and name as src/ca_wikidata.match does, unique or
    # nothing: an entry no sitting member fits is a gap, never stored on a
    # guess. No dates on the page: changes are first_seen / gone_seen.
    """CREATE TABLE IF NOT EXISTS ca_shadow_posts (
        person_id    TEXT NOT NULL,      -- the House's PersonId (ca_members)
        role         TEXT NOT NULL,      -- as printed: 'Shadow Minister for Finance'
        name         TEXT,               -- as printed, honorific dropped
        riding       TEXT,               -- as printed (in the page's commented-out markup)
        position     INTEGER,            -- order on the page
        first_seen   TEXT,
        last_seen    TEXT,
        gone_seen    TEXT,
        PRIMARY KEY (person_id, role)
    )""",
    """CREATE TABLE IF NOT EXISTS ca_divisions (
        division_key TEXT PRIMARY KEY,   -- '<chamber>-<parl>-<session>-<number>'
        chamber      TEXT NOT NULL,      -- 'commons' or 'senate'
        parliament   INTEGER NOT NULL,
        session      INTEGER NOT NULL,
        number       INTEGER NOT NULL,
        date         TEXT,               -- ISO date-time as the House gives it
        subject      TEXT,
        result       TEXT,               -- the House's own words, never derived
        yeas         INTEGER,
        nays         INTEGER,
        paired       INTEGER,
        doc_type     TEXT,               -- 'Legislative Process', 'Supply', ...
        bill_number  TEXT,               -- 'C-9', or NULL for a motion
        areas        TEXT,               -- JSON list; English taxonomy + watchlist-ca
        matched_terms TEXT,              -- JSON list
        tier         INTEGER,
        positions_fetched INTEGER NOT NULL DEFAULT 0,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS ca_votes (
        division_key TEXT NOT NULL,
        person_id    TEXT NOT NULL,
        position     TEXT,               -- 'Yea' / 'Nay' / 'Paired'
        party        TEXT,               -- caucus AT THE VOTE
        PRIMARY KEY (division_key, person_id)
    ) WITHOUT ROWID""",
    """CREATE TABLE IF NOT EXISTS ca_bills (
        bill_key     TEXT PRIMARY KEY,   -- '<parl>-<session>/<number>'
        parliament   INTEGER NOT NULL,
        session      INTEGER NOT NULL,
        number       TEXT NOT NULL,      -- 'C-34', 'S-209'
        legisinfo_id TEXT,
        long_title   TEXT,
        short_title  TEXT,
        status       TEXT,
        is_government INTEGER,
        sponsor      TEXT,
        latest_event TEXT,
        latest_event_at TEXT,
        royal_assent_at TEXT,
        areas        TEXT,
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # Phase 2 (26 September 2026): Hansard and petitions.
    #
    # Every sitting READ gets a row whatever it held, so "nothing on our
    # ground that week" can be told apart from "that week was never read".
    """CREATE TABLE IF NOT EXISTS ca_sittings (
        sitting_key  TEXT PRIMARY KEY,   -- '<parl>-<session>-<number>'
        parliament   INTEGER NOT NULL,
        session      INTEGER NOT NULL,
        number       INTEGER NOT NULL,
        date         TEXT,
        interventions INTEGER,           -- every Intervention in the XML
        chair        INTEGER,            -- the presiding officer's, counted not stored
        stored       INTEGER,            -- speeches on our ground
        unresolved   INTEGER,            -- stored speeches with no person_id
        chars        INTEGER,
        read_at      TEXT
    )""",
    # The House's published sitting calendar (29 October 2026; tools/
    # pull_ca_house_calendar.py, src/ca_calendar.py): one row per day the
    # calendar marks as a sitting, per calendar year, replaced whole on each
    # good read of that year. The Canada edition's Sitting calendar draws
    # these days as expected and the gaps between them as recesses.
    """CREATE TABLE IF NOT EXISTS ca_house_calendar (
        date         TEXT PRIMARY KEY,   -- ISO day the calendar marks 'chamber-meeting'
        year         INTEGER NOT NULL,   -- the calendar page it came from
        last_seen    TEXT NOT NULL      -- the read that stored it
    )""",
    # The Senate's published sitting calendar (17 December 2026; tools/
    # pull_ca_senate_calendar.py, src/ca_senate_calendar.py): one row per day
    # the year's PDF shades, 'fixed' (dark) or 'possible' (light), replaced
    # whole on each good read of that year.
    """CREATE TABLE IF NOT EXISTS ca_senate_calendar (
        date         TEXT PRIMARY KEY,   -- ISO day shaded on the calendar
        year         INTEGER NOT NULL,   -- the calendar PDF it came from
        kind         TEXT NOT NULL,      -- 'fixed' or 'possible'
        last_seen    TEXT NOT NULL      -- the read that stored it
    )""",
    """CREATE TABLE IF NOT EXISTS ca_speeches (
        speech_id    TEXT PRIMARY KEY,   -- the Hansard Intervention id
        sitting_key  TEXT NOT NULL,
        date         TEXT,
        time         TEXT,               -- 'HH:MM', the last Hansard timestamp before it
        rubric       TEXT,               -- 'Government Orders', 'Oral Questions', ...
        subject      TEXT,               -- SubjectOfBusinessTitle
        bill_number  TEXT,
        kind         TEXT,               -- the House's Type: Debate/Question/Answer/Interjection
        db_id        TEXT,               -- Hansard Affiliation DbId: a ROLE, not a person
        person_id    TEXT,               -- resolved to ca_members, or NULL, never guessed
        speaker      TEXT,               -- the label exactly as printed
        party        TEXT,               -- as printed in the label, when it is
        text         TEXT,
        areas        TEXT,
        matched_terms TEXT,
        excerpt      TEXT,
        first_seen   TEXT
    )""",
    # Hansard's DbId identifies a member IN A ROLE: Kevin Lamoureux speaking
    # as a parliamentary secretary has a different DbId from his members'
    # PersonId, and a minister's later interventions are labelled only
    # "Minister of Finance". The map is learned from labels that carry a
    # riding, and kept, so a bare role label resolves on a later sitting.
    """CREATE TABLE IF NOT EXISTS ca_speaker_roles (
        db_id        TEXT PRIMARY KEY,
        person_id    TEXT NOT NULL,
        label        TEXT,
        how          TEXT,               -- 'riding' or 'name': which key resolved it
        first_seen   TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS ca_petitions (
        petition_id  TEXT PRIMARY KEY,   -- 'e-7000' or '451-00001', the page's own number
        presented_number TEXT,           -- '451-01121' once presented; NULL while open
        kind         TEXT,               -- 'E-petition' / 'Paper petition'
        category     TEXT,               -- the House's subject, e.g. 'Health'
        keywords     TEXT,               -- JSON list of the House's index terms
        addressee    TEXT,
        prayer       TEXT,
        opened       TEXT,
        closed       TEXT,
        presented    TEXT,
        mp_person_id TEXT,               -- the sponsoring/presenting member's PersonId
        mp_name      TEXT,
        response_tabled TEXT,
        response_by  TEXT,
        response_text TEXT,              -- on our ground only
        signatures   INTEGER,
        areas        TEXT,
        matched_terms TEXT,
        tier         INTEGER,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # Senate (phase 2b). Senators have their own id space on sencanada.ca,
    # so their rows in ca_votes carry person_id 'senator-<id>' and can never
    # collide with a House PersonId. Divisions share ca_divisions with
    # chamber='senate'; the Senate publishes no division number, so `number`
    # is the vote's details id.
    """CREATE TABLE IF NOT EXISTS ca_senators (
        person_id    TEXT PRIMARY KEY,   -- 'senator-<sencanada id>'
        name         TEXT,               -- 'Martin, Yonah', as the Senate prints it
        affiliation  TEXT,               -- latest seen; ca_votes.party is at the vote
        province     TEXT,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # Canada Gazette (phase 2b). Part I carries notices and PROPOSED
    # regulations with their comment period; Part II carries made
    # regulations (SOR) and statutory instruments (SI). Every issue READ gets
    # a row, as every Hansard sitting does.
    """CREATE TABLE IF NOT EXISTS ca_gazette_issues (
        issue_key    TEXT PRIMARY KEY,   -- 'p1-2026-09-26'
        part         INTEGER NOT NULL,
        date         TEXT NOT NULL,
        title        TEXT,
        url          TEXT,
        items        INTEGER,
        ours         INTEGER,
        read_at      TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS ca_gazette_items (
        item_key     TEXT PRIMARY KEY,   -- the item's URL, with its #anchor for a notice
        issue_key    TEXT NOT NULL,
        part         INTEGER,
        date         TEXT,
        section      TEXT,               -- 'Government notices', 'Proposed Regulations', ...
        department   TEXT,               -- the index's sub-heading
        title        TEXT,
        url          TEXT,
        kind         TEXT,               -- 'regulation'/'extra'/'document' (own page) or 'notice' (anchor on a shared page)
        registration TEXT,               -- 'SOR/2026-184' for Part II
        comment_days INTEGER,            -- Part I: 'within N days after the date of publication'
        comment_until TEXT,              -- date + comment_days
        areas        TEXT,
        matched_terms TEXT,
        tier         INTEGER,
        excerpt      TEXT,
        matched_on   TEXT,               -- 'body', 'title' (a notice whose anchor was not found) or 'pdf' (a PDF-only issue's English column)
        text         TEXT,               -- a NOTICE's own text; a regulation's lives at url
        first_seen   TEXT
    )""",
    # Senate Debates (2 October 2026, tools/ca_senate_debates.py). Senate
    # sittings get a table of their own, NOT ca_sittings: ca_hansard's
    # next_sitting and backfill take MAX(number) per session with no chamber,
    # so Senate sitting 79 would move the House frontier. The key is the
    # index URL's own '<PS>/<NNN>db_<date>' -- URLs are never built from a
    # number (the soft-404). Every sitting READ gets a row whatever it held.
    """CREATE TABLE IF NOT EXISTS ca_senate_sittings (
        sitting_key  TEXT PRIMARY KEY,   -- '432/029db_2021-02-17', from the session index
        parliament   INTEGER NOT NULL,
        session      INTEGER NOT NULL,
        number       INTEGER NOT NULL,
        date         TEXT,
        url          TEXT,
        interventions INTEGER,           -- every speaker label on the page
        chair        INTEGER,            -- the Speaker's and collective labels, counted not stored
        speakers     INTEGER,            -- distinct individual speakers
        members_resolved INTEGER,        -- of those, resolved to a person_id
        on_ground    INTEGER,            -- speeches stored
        unresolved   INTEGER,            -- stored speeches with no person_id
        read_on      TEXT
    )""",
    # Committee evidence (tools/ca_committees.py, 2 October 2026). Every
    # meeting READ gets a row whatever it held -- as every Hansard sitting
    # does -- so a quiet meeting is not mistaken for one never read. Members'
    # interventions go to ca_speeches (forum='committee'); witnesses never do.
    """CREATE TABLE IF NOT EXISTS ca_committee_meetings (
        meeting_key  TEXT PRIMARY KEY,   -- '<parl>-<session>-<ACR>-<number>', e.g. '44-1-AMAD-10'
        committee    TEXT NOT NULL,      -- the acronym: JUST, AMAD, ...
        parliament   INTEGER NOT NULL,
        session      INTEGER NOT NULL,
        number       INTEGER NOT NULL,
        date         TEXT,
        studies      TEXT,               -- JSON list of the meeting list's study titles
        in_camera    INTEGER,            -- 1 = the list shows the lock
        status       TEXT,               -- 'read' / 'in_camera' (no evidence, never a gap) / 'no_evidence' (public, transcript not linked yet: re-checked)
        site_meeting_id TEXT,            -- the site's meeting id (meeting-item-<id>)
        evidence_url TEXT,
        xml_url      TEXT,
        interventions INTEGER,           -- every Intervention in the XML
        chair        INTEGER,            -- chair and officers: counted, not stored
        members      INTEGER,            -- members' and senators' interventions
        witnesses    INTEGER,            -- Affiliation Type 28
        speeches     INTEGER,            -- members' on our ground (ca_speeches)
        testimony    INTEGER,            -- witnesses' on our ground (ca_testimony)
        unresolved   INTEGER,            -- stored speeches with no person_id
        chars        INTEGER,
        read_on      TEXT
    )""",
    # A WITNESS (Affiliation Type 28) is never a member: no person_id, never
    # in ca_speeches, never in any member's record. What they said on our
    # ground is kept here as a witness index -- who testified, for whom.
    """CREATE TABLE IF NOT EXISTS ca_testimony (
        testimony_id TEXT PRIMARY KEY,   -- 'cmte-<PS>-<ACR>-<NN>-<intervention id>'
        intervention_id TEXT,            -- the XML's Intervention id
        meeting_key  TEXT NOT NULL,
        committee    TEXT,
        date         TEXT,
        time         TEXT,
        subject      TEXT,               -- the meeting's study titles, the title passage
        db_id        TEXT,               -- the committee Affiliation DbId (not a Hansard one)
        label        TEXT,               -- this intervention's label as printed
        witness      TEXT,               -- 'Dr. Ramona Coelho', from the first full label
        affiliation  TEXT,               -- 'Physician, As an Individual', as printed
        organisation TEXT,               -- its last part: 'As an Individual'
        text         TEXT,
        excerpt      TEXT,
        areas        TEXT,
        matched_terms TEXT,
        first_seen   TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS ca_testimony_meeting ON ca_testimony (meeting_key)",
    # Committee reports, House and Senate (tools/ca_committee_reports.py,
    # 12 October 2026). Every report READ gets a row, ours or not, so it is
    # never fetched twice; the list page is re-read every run, which is how a
    # government response published months later reaches the row
    # (response_url, response_date: NULL until one is published).
    """CREATE TABLE IF NOT EXISTS ca_committee_reports (
        report_key   TEXT PRIMARY KEY,   -- 'commons-44-1-JUST-4' / 'senate-45-1-SOCI-158141' (the Senate's report id)
        chamber      TEXT NOT NULL,      -- 'commons' (House and joint) or 'senate'
        committee    TEXT NOT NULL,      -- the acronym: JUST, SOCI, ...
        parliament   INTEGER NOT NULL,
        session      INTEGER NOT NULL,
        number       INTEGER,            -- 'Report 4'; the Senate's 'Twelfth Report' is 12
        title        TEXT,               -- the report's title, or the Senate list's description
        study        TEXT,               -- the study or bill it reports on, as listed
        date         TEXT,               -- presented (House: or concurred in) / the Senate report's date
        url          TEXT,               -- the report itself (DocumentViewer / sencanada report page)
        pdf_url      TEXT,
        recommendations_url TEXT,        -- the House report's LIST OF RECOMMENDATIONS page
        recommendations INTEGER,         -- how many it lists; NULL = no list (a bill report)
        text         TEXT,               -- what was matched: the recommendations, or the Senate report's body (clipped)
        excerpt      TEXT,
        areas        TEXT,
        matched_terms TEXT,
        tier         INTEGER,
        response_url TEXT,               -- the government response, once published
        response_date TEXT,
        first_seen   TEXT,
        last_seen    TEXT                -- the list page last showed it
    )""",
    "CREATE INDEX IF NOT EXISTS ca_committee_reports_date ON ca_committee_reports (date)",
    # Supreme Court of Canada (tools/ca_courts.py, 2 October 2026). CONTEXT
    # ONLY: a judgment never places a parliamentarian and never enters a 5CA
    # sheet; a stance file may cite one in a reading's `why`.
    #
    # Every judgment READ gets a row, ours or not, so the feed's re-listing
    # of an updated old judgment (Ford v. Quebec, 1988, beside 2026 SCC 31)
    # is recognised by its id and never read twice.
    """CREATE TABLE IF NOT EXISTS ca_judgments (
        judgment_id  TEXT PRIMARY KEY,   -- Lexum item id ('14637'); a Federal Court row is 'fc-<id>'
        court        TEXT NOT NULL,      -- 'SCC' or 'FC'
        citation     TEXT,               -- '2015 SCC 5'
        scr          TEXT,               -- '[2015] 1 SCR 331', once reported
        docket       TEXT,               -- the SCC case number; joins ca_leave.docket
        date         TEXT,
        title        TEXT,
        subjects     TEXT,               -- JSON list, the Court's own ('Constitutional law')
        judges       TEXT,               -- JSON list, as printed ('McLachlin, Beverley')
        on_appeal_from TEXT,             -- 'British Columbia'
        interveners  TEXT,               -- JSON list of names; NULL = not parsed, [] = none
        headnote     TEXT,               -- from 'Indexed as' up to 'Cases Cited': what is matched
        excerpt      TEXT,               -- the strongest qualifying passage
        matched_on   TEXT,               -- 'headnote', 'opening' (no Cases Cited found) or 'reasons' (FC)
        areas        TEXT,
        matched_terms TEXT,
        tier         INTEGER,
        triage_score INTEGER,            -- tools/ca_triage.py, once ever
        why_it_matters TEXT,
        url          TEXT,
        first_seen   TEXT,
        last_seen    TEXT
    )""",
    # Applications for leave to appeal: the early-warning layer. A GRANTED
    # leave is classified on the Registrar's case summary from the docket
    # page; a dismissed one is stored with no summary (the lower court's
    # ruling stands, and the leave text names only the parties).
    """CREATE TABLE IF NOT EXISTS ca_leave (
        docket       TEXT PRIMARY KEY,   -- the SCC case number
        lexum_id     TEXT,               -- the leave document's Lexum id: a feed item is read once
        status       TEXT,               -- 'Granted' / 'Dismissed', the Court's word
        decided      TEXT,
        title        TEXT,
        on_appeal_from TEXT,
        summary      TEXT,               -- Registrar's keywords + summary (granted only)
        excerpt      TEXT,
        areas        TEXT,
        matched_terms TEXT,
        tier         INTEGER,
        url          TEXT,               -- the docket page
        first_seen   TEXT                -- written once per decision: no sighting column
    )""",
    "CREATE INDEX IF NOT EXISTS ca_judgments_docket ON ca_judgments (docket)",
    "CREATE INDEX IF NOT EXISTS ca_leave_lexum ON ca_leave (lexum_id)",
    "CREATE INDEX IF NOT EXISTS ca_gazette_items_issue ON ca_gazette_items (issue_key)",
    "CREATE INDEX IF NOT EXISTS ca_speeches_sitting ON ca_speeches (sitting_key)",
    "CREATE INDEX IF NOT EXISTS ca_speeches_person ON ca_speeches (person_id)",
    "CREATE INDEX IF NOT EXISTS ca_petitions_presented ON ca_petitions (presented_number)",
    "CREATE INDEX IF NOT EXISTS ca_divisions_date ON ca_divisions (date)",
    "CREATE INDEX IF NOT EXISTS ca_votes_person ON ca_votes (person_id)",
    # openparliament.ca's politicians, keyed by its slug (22 October 2026:
    # Chris, openparliament.ca fallback while the House refuses us;
    # tools/ca_openparliament.py). person_id is the House's PersonId (matched
    # to ca_members by name and riding, or from the record's parl_mp_id),
    # else 'openparliament:<slug>'; memberships maps each of the politician's
    # membership URLs to its party, so a ballot is filed under the caucus it
    # was cast in.
    """CREATE TABLE IF NOT EXISTS ca_openparl_politicians (
        slug         TEXT PRIMARY KEY,
        person_id    TEXT,
        parl_mp_id   TEXT,
        name         TEXT,
        riding       TEXT,
        province     TEXT,
        party        TEXT,               -- the current party openparliament.ca lists
        memberships  TEXT,               -- JSON {membership url: party}
        how          TEXT,               -- 'name+riding', 'name', 'parl_mp_id' or 'slug'
        read_at      TEXT
    )""",
    # House committees and their meetings as openparliament.ca lists them
    # (22 October 2026: Chris, more of the House from openparliament.ca while
    # the House refuses us; tools/ca_openparliament.py). The committee's
    # acronym for a session (HESA, JUST) is read once from its detail record,
    # so a meeting keys as the House's does ('45-1-HESA-12'). A meeting row
    # is what the list said on read_at: date, number, in camera, whether
    # openparliament.ca holds its evidence. src/agendas/ca.py maps the
    # meetings ahead into the week ahead when the House's own notices refuse
    # us. No study titles: the API gives none.
    """CREATE TABLE IF NOT EXISTS ca_openparl_committees (
        slug         TEXT PRIMARY KEY,   -- 'health', 'justice'
        name         TEXT,
        short_name   TEXT,
        parent_slug  TEXT,               -- a subcommittee's committee
        acronyms     TEXT,               -- JSON {session: acronym}, from the detail record
        read_at      TEXT,               -- the list
        detail_read_at TEXT              -- the detail record
    )""",
    """CREATE TABLE IF NOT EXISTS ca_openparl_meetings (
        url          TEXT PRIMARY KEY,   -- '/committees/health/45-1/12/'
        committee    TEXT,               -- the slug
        acronym      TEXT,               -- for the session, when known
        session      TEXT,               -- '45-1'
        number       INTEGER,
        date         TEXT,
        in_camera    INTEGER,
        has_evidence INTEGER,
        meeting_key  TEXT,               -- '45-1-HESA-12' when the acronym is known
        first_seen   TEXT,
        read_at      TEXT
    )""",
    # The study titles of each House committee meeting ahead, from the
    # meeting's page on openparliament.ca's main site ("On the agenda": each
    # activity's link and name), since the API gives none (22 October 2026:
    # Chris, 'Build all 4'; tools/ca_openparliament.py part 'studies'). One
    # row per meeting and activity; ca_openparl_meetings.studies_read_at says
    # when the page was last read (at most daily).
    """CREATE TABLE IF NOT EXISTS ca_openparl_meeting_studies (
        meeting_url  TEXT NOT NULL,      -- '/committees/health/45-1/12/'
        activity_id  TEXT NOT NULL,      -- openparliament.ca's /committees/activities/<id>/
        title        TEXT NOT NULL,      -- verbatim
        seq          INTEGER,            -- order on the page
        read_at      TEXT,
        PRIMARY KEY (meeting_url, activity_id)
    )""",
    # The Thursday "Business of the House" exchange in the Hansard (22
    # October 2026: Chris, 'Build all 4'; tools/ca_openparliament.py part
    # 'business'): every statement under the heading, from the speeches the
    # weekly already reads (or one /speeches/ read for a Thursday read
    # before). answer=1 marks the Government House Leader's (or their
    # parliamentary secretary's) reply, which src/agendas/ca.py parses into
    # the week ahead while the Projected Order of Business refuses us. bills
    # is JSON [[session, number]] from the statement's own bill links.
    """CREATE TABLE IF NOT EXISTS ca_house_business (
        speech_id    TEXT PRIMARY KEY,
        sitting_date TEXT NOT NULL,
        sitting_key  TEXT,
        seq          INTEGER,
        speaker      TEXT,               -- the Hansard's attribution, verbatim
        person_id    TEXT,
        answer       INTEGER,
        text         TEXT,
        bills        TEXT,
        url          TEXT,               -- the sitting on openparliament.ca
        read_at      TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS ca_house_business_read (
        sitting_date TEXT PRIMARY KEY,
        url          TEXT,
        read_at      TEXT,
        found        INTEGER             -- statements under the heading
    )""",
    # Each sitting MP's ParlInfo person ID (the Library of Parliament,
    # lop.parl.ca), from Wikidata's P6616 (22 October 2026: Chris, 'Build all
    # 4'; tools/ca_parlinfo.py), and when ParlInfo was last asked for the
    # MP's profile and what it answered. ParlInfo answers a Cloudflare bot
    # check since 21 October 2026: nothing of a profile is stored.
    """CREATE TABLE IF NOT EXISTS ca_parlinfo_ids (
        person_id    TEXT PRIMARY KEY,   -- the House's PersonId (ca_members)
        parlinfo_id  TEXT,               -- ParlInfo's personId, from Wikidata P6616
        qid          TEXT,               -- the Wikidata item
        matched_at   TEXT,
        asked_at     TEXT,               -- the last ParlInfo request for this MP
        answer       TEXT                -- 'challenge', 'refused', 'page (not parsed)'
    )""",
    # The written-question backfill's ledger (22 October 2026: Chris,
    # backfill written questions and answers from earlier Parliaments;
    # tools/ca_openparliament.py --backfill-questions). One row per sitting
    # read to the end of its written questions: a rerun skips it. found is
    # the questions (and bare numbers) the sitting printed, ours those on our
    # ground. ca_openparl_qsessions says how many sittings openparliament.ca
    # listed for a session, so a finished session is never listed again.
    """CREATE TABLE IF NOT EXISTS ca_openparl_qbackfill (
        sitting_date TEXT PRIMARY KEY,   -- '2023-09-18' (the House sits once a day)
        session      TEXT,               -- '44-1'
        url          TEXT,               -- '/debates/2023/9/18/'
        done_at      TEXT,
        found        INTEGER,
        ours         INTEGER,
        pages        INTEGER             -- /speeches/ pages read for it
    )""",
    """CREATE TABLE IF NOT EXISTS ca_openparl_qsessions (
        session      TEXT PRIMARY KEY,
        since        TEXT,               -- the --since it was listed from
        sittings     INTEGER,
        listed_at    TEXT
    )""",
    # The Elections page (28 October 2026, tools/ca_elections.py,
    # src/country_elections_page.py): every election to come or just held,
    # federal and provincial. Federal vacancies and by-elections from
    # Elections Canada's news releases and elections index; general elections
    # from config/ca_elections.yaml (fixed-date statutes), each date checked
    # against its agency's page where robots.txt allows. poll_date is NULL for
    # a vacancy whose by-election is not called yet.
    """CREATE TABLE IF NOT EXISTS ca_elections (
        election_key TEXT PRIMARY KEY,   -- 'fed-by-35015-2026-09-21', 'fed-ge', 'prov-ge-qc'
        kind         TEXT NOT NULL,      -- 'fed-ge' | 'fed-by' | 'prov-ge' | 'prov-by'
        jurisdiction TEXT NOT NULL,      -- 'ca' (federal) or a province/territory code ('qc')
        district_number TEXT,            -- Elections Canada's five-digit code (federal seats)
        district     TEXT,               -- the riding; the province or territory for a general election
        province     TEXT,
        status       TEXT NOT NULL,      -- 'scheduled' | 'vacant' | 'called' | 'held'
        poll_date    TEXT,               -- ISO; NULL until a by-election is called
        date_rule    TEXT,               -- 'on or before' for a fixed date a dissolution can bring forward
        last_date    TEXT,               -- a general election's previous polling day
        vacancy_date TEXT, call_from TEXT, call_by TEXT, earliest_poll TEXT,
        statute      TEXT,
        shift        TEXT,               -- what the statute says moves a fixed date (a federal clash)
        verified     TEXT,               -- how the date was confirmed, or why it was not
        source       TEXT, url TEXT,
        last_seen    TEXT NOT NULL       -- the run that last read it
    )""",
    # Official results (Elections Canada's Official Voting Results, table 12,
    # Open Government Licence - Canada): the 45th general election, for each
    # seat's last result, and every by-election since. One row a candidate.
    """CREATE TABLE IF NOT EXISTS ca_election_results (
        election     TEXT NOT NULL,      -- 'ge45' | 'by-2026-04-13'
        poll_date    TEXT,
        district_number TEXT NOT NULL,
        district     TEXT,
        province     TEXT,
        candidate    TEXT NOT NULL,
        party        TEXT,               -- Elections Canada's English label ('NDP-New Democratic Party')
        votes        INTEGER,
        share        REAL,
        majority     INTEGER,            -- the winner's row only
        elected      INTEGER,            -- 1 for the most votes
        incumbent    INTEGER,            -- '**' in the table
        url          TEXT,
        last_seen    TEXT,
        PRIMARY KEY (election, district_number, candidate)
    )""",
    # The Constituencies page (28 October 2026, tools/pull_ca_seat_results.py):
    # every candidate's result at each election we hold for a riding, keyed on
    # the riding of the 2023 Representation Order it is history for (its
    # five-digit district number, never its name: 17 ridings were renamed
    # after April 2025). One row per candidate; a notional result has one row
    # per party. `link` says how an older riding reached today's:
    # 'code' (the same 2023 district), 'transposition' (Elections Canada's
    # 2021 result on the 2023 lines) or 'same name' (a riding of the 2013
    # order with the same name in the same province). Official rows are
    # source 'elections-canada'; nothing else may overwrite them.
    """CREATE TABLE IF NOT EXISTS ca_seat_results (
        current      TEXT NOT NULL,      -- 2023 district number, '12006'
        election     TEXT NOT NULL,      -- '2025', '2021 notional', '2021', 'Apr 2026 by-election'
        poll_date    TEXT,
        seat         TEXT,               -- the riding's name at that election
        seat_code    TEXT,               -- its district number at that election
        candidate    TEXT NOT NULL,      -- the party's name for a notional row
        party        TEXT,
        votes        INTEGER,
        share        REAL,
        change       REAL,               -- points on the same party at the previous general election
        position     INTEGER,
        elected      INTEGER,
        incumbent    INTEGER,            -- Elections Canada's ** mark
        electorate   INTEGER,
        turnout      INTEGER,            -- valid votes
        majority     INTEGER,            -- on the winner's row
        link         TEXT,
        source       TEXT NOT NULL,      -- 'elections-canada'
        url          TEXT,
        rev          TEXT,               -- a source revision, where it has one
        last_seen    TEXT,
        PRIMARY KEY (current, election, position)
    )""",
)

# Provenance (22 October 2026: Chris, openparliament.ca fallback while the
# House refuses us). ca_divisions, ca_members, ca_sittings, ca_speeches, and
# since the same day's second round ca_bills and ca_questions, carry
# `source`: NULL is the House's (or the Senate's) own record, OPENPARLIAMENT a
# row tools/ca_openparliament.py wrote from openparliament.ca's
# republication. Pages that show a source credit OPENPARLIAMENT_CREDIT,
# except MPs' contact details (22 October 2026: Chris, contact details are
# freely available official information and are never credited to
# openparliament.ca; the mi_contacts source key is internal provenance only).
OPENPARLIAMENT = "openparliament"
OPENPARLIAMENT_CREDIT = "openparliament.ca (republishing House of Commons data)"


def from_openparliament(row):
    """True when a store row (sqlite3.Row or dict) came from openparliament.ca."""
    try:
        return row["source"] == OPENPARLIAMENT
    except (KeyError, IndexError):
        return False


# Columns added after a table first shipped. CREATE TABLE IF NOT EXISTS
# never alters an existing table, so a store made before the column existed
# would silently lack it; each is added here if missing.
ADDED_COLUMNS = (
    # Senators' names as people read them (17 December 2026, Chris's Canada
    # "Known problems" list: senators were "Surname, First" next to MPs'
    # "First Surname"). `name` keeps the Senate's printed form, which every
    # key, file name and name match is built on; `display_name` is
    # "First Surname" (member_profiles.senator_display), filled below.
    ("ca_senators", "display_name", "TEXT"),
    ("ca_divisions", "abstentions", "INTEGER"),   # the Senate records them; the House does not
    # 2 October 2026: Senate debates and committee evidence join ca_speeches.
    # chamber: 'commons' (NULL on older rows means commons) or 'senate';
    # forum: 'floor' (NULL means floor) or 'committee'; committee: the
    # acronym (JUST, AMAD, LCJC) when forum is committee. A speech is
    # activity in the 5CA, never direction, wherever it was given.
    ("ca_speeches", "chamber", "TEXT"),
    ("ca_speeches", "forum", "TEXT"),
    ("ca_speeches", "committee", "TEXT"),
    # 12 October 2026: Senate committee transcripts (tools/ca_senate_
    # committees.py) share the House's meeting and testimony tables. chamber
    # 'senate' marks theirs; NULL on older rows means the House (or a joint
    # committee, which the House collector reads).
    ("ca_committee_meetings", "chamber", "TEXT"),
    ("ca_testimony", "chamber", "TEXT"),
    # A speaker who does not resolve to a person_id but must stay one person
    # across sittings: a senator who left before 42-1 (ca_senators is built
    # from recorded votes, published from December 2015). The folded full
    # name from the 'Hon. First Last' label -- a key, NEVER an id.
    ("ca_speeches", "speaker_key", "TEXT"),
    # Phase 3 (the 5CA). Sponsoring a private member's bill is a chosen act
    # of advancing a text, so the sponsor must join to a member by id, never
    # by name. LEGISinfo gives SponsorPersonId for House bills.
    ("ca_bills", "sponsor_person_id", "TEXT"),
    # 1 = on the House's CURRENT roster (members/en/search/xml with no
    # parliament), 0 = has left. NULL = never checked. The 5CA lists everyone
    # who cast a tracked vote and labels the departed former, so it needs to
    # know which is which without guessing from dates the House never gives.
    ("ca_members", "sitting", "INTEGER"),
    # The Canadian judge (tools/ca_triage.py, 27 September 2026): petitions
    # were matched by the taxonomy but never scored, and 1,600-odd "on our
    # ground" included tier-2 noise (US tariffs, IRGC agents) that only a
    # judgement can separate. Same two columns every German table carries.
    ("ca_petitions", "triage_score", "INTEGER"),
    ("ca_petitions", "why_it_matters", "TEXT"),
    # The business date the member's name/party/riding were read AS OF: the
    # division's date, or a roster membership's FromDateTime. A source only
    # overwrites them if it is at least as recent. Without it the backfill
    # to 2010 (read after the current session) left sitting MPs under their
    # 2011 names and ridings: "Michelle Rempel", Kyle Seeback in Brampton
    # West (29 September 2026).
    ("ca_members", "as_of", "TEXT"),
    # 9 October 2026, for the edition (tools/ca_monitor.py): the list feed's
    # LatestBillEventDateTime is a placeholder for every bill, so what moved
    # this week comes from the stage dates. bill_type is LEGISinfo's document
    # type ('House Government Bill', 'Private Member’s Bill', ...);
    # introduced_at is first reading in the originating chamber; last_stage
    # and last_stage_at are the latest completed major stage and the latest
    # stage date (a defeat is not a stage: status says 'Bill defeated').
    ("ca_bills", "bill_type", "TEXT"),
    ("ca_bills", "introduced_at", "TEXT"),
    ("ca_bills", "last_stage", "TEXT"),
    ("ca_bills", "last_stage_at", "TEXT"),
    # 22 October 2026: provenance, see OPENPARLIAMENT (after SCHEMA).
    ("ca_divisions", "source", "TEXT"),
    ("ca_members", "source", "TEXT"),
    ("ca_sittings", "source", "TEXT"),
    ("ca_speeches", "source", "TEXT"),
    # 22 October 2026 (Chris, more of the House from openparliament.ca while
    # the House refuses us): bills read from openparliament.ca while LEGISinfo
    # refuses us, written questions found in the Hansard it republishes, and
    # when each MP's contact details were last read there (read at most
    # weekly). ca_questions is chamber_store's table, created after this
    # module's: add_columns() runs again once it exists (src/db.init_db).
    ("ca_bills", "source", "TEXT"),
    ("ca_questions", "source", "TEXT"),
    ("ca_openparl_politicians", "contacts_read_at", "TEXT"),
    # 22 October 2026 (Chris, 'Build all 4'): when a meeting's page on
    # openparliament.ca was last read for its study titles, and the time it
    # gives ('11:00').
    ("ca_openparl_meetings", "studies_read_at", "TEXT"),
    ("ca_openparl_meetings", "time", "TEXT"),
)


# A member's name, party and riding come from the most recent source only:
# a division overwrites them if it is at least as recent as what the row was
# read as of (ca_members.as_of), and never otherwise. ca_votes.party keeps
# the party AT EACH VOTE whatever happens here.
MEMBER_UPSERT = (
    "INSERT INTO ca_members (person_id, name, party, constituency, province, "
    "first_seen, last_seen, as_of) VALUES (?,?,?,?,?,?,?,?) "
    "ON CONFLICT(person_id) DO UPDATE SET "
    "name=CASE WHEN {newer} THEN COALESCE(excluded.name, ca_members.name) ELSE ca_members.name END, "
    "party=CASE WHEN {newer} THEN COALESCE(excluded.party, ca_members.party) ELSE ca_members.party END, "
    "constituency=CASE WHEN {newer} THEN COALESCE(excluded.constituency, ca_members.constituency) "
    "ELSE ca_members.constituency END, "
    "province=CASE WHEN {newer} THEN COALESCE(excluded.province, ca_members.province) "
    "ELSE ca_members.province END, "
    "as_of=CASE WHEN {newer} THEN excluded.as_of ELSE ca_members.as_of END, "
    "last_seen=excluded.last_seen").format(
        newer="COALESCE(excluded.as_of, '') >= COALESCE(ca_members.as_of, '')")


def speech_title(subject, bill_number=None, long_title=None):
    """The title passage a Senate speech is matched with: its subject (h2 --
    h3) plus the bill and its LONG title, which the caller joins from ca_bills
    on (parliament, session, number), never on the number alone. Shared by
    tools/ca_senate_debates.py and tools/ca_retag.py, so a retag re-reads
    exactly the passage the collector read."""
    parts = [subject] if subject else []
    if bill_number:
        parts.append("Bill {0}{1}".format(bill_number, ", " + long_title if long_title else ""))
    return " — ".join(parts) or None


def ensure_schema(conn):
    for stmt in SCHEMA:
        conn.execute(stmt)
    return add_columns(conn)


def add_columns(conn):
    """ADDED_COLUMNS, each added if missing. A table not created yet (another
    module's, as ca_questions) is skipped: src/db.init_db calls this again
    once every module has made its tables."""
    for table, column, kind in ADDED_COLUMNS:
        have = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}
        if have and column not in have:
            conn.execute("ALTER TABLE {0} ADD COLUMN {1} {2}".format(table, column, kind))
    fill_senator_display(conn)
    conn.commit()
    return conn


def senator_display(name):
    """'Simons, Paula' -> 'Paula Simons'; a name with no single comma as it is."""
    name = " ".join(str(name or "").split())
    if name.count(",") != 1:
        return name
    surname, given = (x.strip() for x in name.split(","))
    return "{0} {1}".format(given, surname).strip() if given and surname else name


def fill_senator_display(conn):
    """ca_senators.display_name for every row whose name changed or is new."""
    have = {r[1] for r in conn.execute("PRAGMA table_info(ca_senators)")}
    if "display_name" not in have:
        return 0
    rows = conn.execute("SELECT person_id, name, display_name FROM ca_senators").fetchall()
    n = 0
    for pid, name, shown in rows:
        want = senator_display(name) or None
        if want != shown:
            conn.execute("UPDATE ca_senators SET display_name = ? WHERE person_id = ?", (want, pid))
            n += 1
    return n


_BILL_KEYS = {}


def bill_key_areas(path=None):
    """{'<parl>-<sess>/<number>': [areas]} from config/watchlist-ca.yaml.

    The watchlist loader matches a bill by its TITLE in the subject line,
    which cannot reach a division whose stored title is generic: Bill C-16
    (2016, gender identity) is printed as "An Act to amend the Canadian
    Human Rights Act and the Criminal Code" with nothing after it. So the
    key, which the file already carries, is honoured too: any division on
    that bill in that session takes its areas (2 October 2026). Used by
    tools/ca_rollcalls.py (Commons) and tools/ca_senate.py (Senate)."""
    import os
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "config", "watchlist-ca.yaml")
    if path not in _BILL_KEYS:
        with open(path, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        _BILL_KEYS[path] = {str(k): list(v.get("areas") or [])
                            for k, v in (raw.get("bills") or {}).items()}
    return _BILL_KEYS[path]


def add_bill_key_areas(res, parliament, session, bill_number, path=None):
    """Merge a watched bill KEY's areas into a FilterResult, in place, then
    apply the bill's reviewed area correction if it has one."""
    if not bill_number:
        return res
    key = "{0}-{1}/{2}".format(parliament, session, bill_number)
    extra = bill_key_areas(path).get(key)
    if extra:
        res.issue_areas = sorted(set(res.issue_areas or []) | set(extra))
        res.tier = res.tier or 1
        if key not in (res.watchlist_hits or []):
            res.watchlist_hits = list(res.watchlist_hits or []) + [key]
    return correct_areas(res, parliament, session, bill_number)


_CORRECTIONS = {}


def area_corrections(path=None):
    """{'<parl>-<sess>/<number>': {'areas': [...], 'not_areas': [...]}} from
    config/ca_area_corrections.yaml (8 October 2026: Roxanne's Law, C-510 of
    the 40th Parliament, filed under assisted dying on the word "coercion").
    Each entry is reviewed and keyed to one bill."""
    import os
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "config", "ca_area_corrections.yaml")
    if path not in _CORRECTIONS:
        raw = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                raw = yaml.safe_load(fh) or {}
        _CORRECTIONS[path] = {str(k): {"areas": list(v.get("areas") or []),
                                       "not_areas": list(v.get("not_areas") or []),
                                       "speech_titles": list(v.get("speech_titles") or [])}
                              for k, v in (raw.get("bills") or {}).items()}
    return _CORRECTIONS[path]


ITEM_TABLES = {"ca_petitions": ("petition_id", ""), "ca_questions": ("question_id", ""),
               "gov_docs": ("doc_id", " AND cc = 'ca'")}


def item_corrections(path=None):
    """[{table, id, not_areas}] from config/ca_area_corrections.yaml `items:`
    (17 December 2026): reviewed corrections of single stored rows."""
    import os
    import yaml
    path = path or os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "config", "ca_area_corrections.yaml")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    return [{"table": e["table"], "id": str(e["id"]), "not_areas": [int(a) for a in e.get("not_areas") or []]}
            for e in raw.get("items") or [] if e.get("table") in ITEM_TABLES and e.get("id")]


def correct_item_areas(conn, path=None):
    """Take each reviewed item correction's `not_areas` off its stored row
    (areas and, where the row has one, tier: no area left, no tier). Returns
    the rows changed. A row not in the store yet is skipped."""
    changed = 0
    for c in item_corrections(path):
        col, extra = ITEM_TABLES[c["table"]]
        try:
            row = conn.execute("SELECT areas FROM {0} WHERE {1} = ?{2}".format(c["table"], col, extra),
                               (c["id"],)).fetchone()
        except Exception:                                   # noqa: BLE001 - a store without the table
            continue
        if not row:
            continue
        try:
            have = [int(a) for a in json.loads(row[0] or "[]")]
        except (TypeError, ValueError):
            have = []
        keep = [a for a in have if a not in c["not_areas"]]
        if keep == have:
            continue
        conn.execute("UPDATE {0} SET areas = ?{1} WHERE {2} = ?{3}".format(
            c["table"], ", tier = NULL" if not keep else "", col, extra), (json.dumps(keep), c["id"]))
        changed += 1
    conn.commit()
    return changed


def _fold_title(text):
    t = (text or "").replace("\u2019", "'").replace("\u2018", "'")
    return " ".join(t.split()).casefold()


def speech_correction(sitting_key, bill_number, subject, path=None):
    """(bill key, correction) when a speech belongs to a corrected bill's
    debate, else (None, None). A speech belongs to it when its sitting is in
    the bill's session (the key opens '<parl>-<sess>-') and either its
    bill_number is the bill's or its subject is one of the entry's
    `speech_titles` (the debate heading as the House prints it: Roxanne's
    Law's second-reading debate of 1 November 2010 is headed by its short
    title and carries no bill number). 8 October 2026."""
    m = re.match(r"^(\d+)-(\d+)-", sitting_key or "")
    if not m:
        return None, None
    prefix = "{0}-{1}/".format(m.group(1), m.group(2))
    for key, c in area_corrections(path).items():
        if not key.startswith(prefix):
            continue
        if bill_number and bill_number == key[len(prefix):]:
            return key, c
        if subject and _fold_title(subject) in {_fold_title(t) for t in c["speech_titles"]}:
            return key, c
    return None, None


def correct_speech_areas(areas, terms, sitting_key, bill_number, subject, path=None):
    """(areas, terms) with a corrected bill's correction applied to a speech of
    its debate: `not_areas` removed (the speech's own passages decide every
    other area, so `areas` is NOT added), and 'corrected:<key>' among the
    terms. Unchanged for any other speech."""
    key, c = speech_correction(sitting_key, bill_number, subject, path)
    if not c:
        return list(areas or []), list(terms or [])
    out = sorted(set(areas or []) - set(c["not_areas"]))
    if out == sorted(set(areas or [])):
        return list(areas or []), list(terms or [])
    mark = "corrected:" + key
    return out, list(terms or []) + ([mark] if mark not in (terms or []) else [])


def removed_speech_areas(sitting_key, bill_number, subject, path=None):
    _, c = speech_correction(sitting_key, bill_number, subject, path)
    return set(c["not_areas"]) if c else set()


def removed_areas(parliament, session, bill_number, path=None):
    """The areas a reviewed correction takes off this bill and its divisions."""
    if not bill_number:
        return set()
    c = area_corrections(path).get("{0}-{1}/{2}".format(parliament, session, bill_number))
    return set(c["not_areas"]) if c else set()


def correct_areas(res, parliament, session, bill_number, path=None):
    """Apply a bill's reviewed area correction to a FilterResult, in place:
    its `areas` added, its `not_areas` removed, and the correction named
    among the hits ('corrected:<key>')."""
    if not bill_number:
        return res
    key = "{0}-{1}/{2}".format(parliament, session, bill_number)
    c = area_corrections(path).get(key)
    if not c:
        return res
    res.issue_areas = sorted((set(res.issue_areas or []) | set(c["areas"])) - set(c["not_areas"]))
    res.tier = (res.tier or 1) if res.issue_areas else None
    mark = "corrected:" + key
    if mark not in (res.watchlist_hits or []):
        res.watchlist_hits = list(res.watchlist_hits or []) + [mark]
    return res
