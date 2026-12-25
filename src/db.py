"""SQLite schema and connection helper (handoff section 5).

The store is the single source of truth: the digest, alerts and MP
intelligence are all queries over these tables. Nothing is written "for the
digest". The schema below is the handoff section 5 model verbatim, with
`IF NOT EXISTS` so init is idempotent.
"""

from __future__ import annotations

import os
import sqlite3
import threading

# Brief follow-through and member posts (22 November 2026, Chris: "Build 1",
# "Build 2", "Do A and B"). Declared here, the single source; the tools that
# write them execute these same statements so a test store needs no init_db.
BRIEF_STAGE_WATCH_SQL = """CREATE TABLE IF NOT EXISTS brief_stage_watch (
  -- A bill brief's subject as last seen (tools/brief_stage_updates.py): the
  -- baseline its stage moves and its close are compared with.
  slug TEXT PRIMARY KEY, bill_id INTEGER, stage TEXT, status TEXT,
  next_key_date TEXT, first_seen TEXT, updated_at TEXT, last_comment TEXT
)"""
BRIEF_EVALUATE_SQL = """CREATE TABLE IF NOT EXISTS brief_evaluate (
  -- A brief's Evaluate links (tools/brief_evaluate.py): its petition ids and
  -- the Asana and Doc links, and when the pre-fill ran.
  slug TEXT PRIMARY KEY, petitions TEXT, asana_project TEXT, evaluate_task TEXT,
  copy_doc TEXT, closed_at TEXT, filled_at TEXT, commented_at TEXT
)"""
MEMBER_POSTS_SQL = """CREATE TABLE IF NOT EXISTS member_posts (
  -- A member's public social post on our ground (tools/member_posts.py by
  -- hand, tools/bluesky_posts.py from Bluesky). Never read by the 5CA: posts
  -- feed src/on_record.py only.
  url TEXT PRIMARY KEY, member_id INTEGER, platform TEXT NOT NULL,
  account TEXT, posted TEXT, text TEXT, areas TEXT, matched_terms TEXT,
  tier INTEGER, stance INTEGER, stance_why TEXT, stance_by TEXT,
  source TEXT NOT NULL, added_by TEXT, first_seen TEXT NOT NULL
)"""

SOCIAL_SEEN_SQL = """CREATE TABLE IF NOT EXISTS social_seen (
  -- Every X or Facebook post link tools/social_posts.py has found for a
  -- member, read or not: the queue it drains one post at a time, and the
  -- record of what each link held (kept into member_posts, not ours, gone).
  url TEXT PRIMARY KEY, member_id INTEGER, platform TEXT NOT NULL,
  account TEXT, post_id TEXT, found_via TEXT NOT NULL, found_on TEXT NOT NULL,
  capture TEXT, posted TEXT, fetched_on TEXT, outcome TEXT
)"""

SOCIAL_SCAN_SQL = """CREATE TABLE IF NOT EXISTS social_scan (
  -- Each X or Facebook account whose archive index tools/social_posts.py
  -- has read back to `back_to`: the backfill's cursor, so it runs in batches
  -- that each save (jobs/social-backfill.sh; 22 November 2026).
  platform TEXT NOT NULL, account TEXT NOT NULL, member_id INTEGER,
  back_to TEXT NOT NULL, scanned_on TEXT NOT NULL,
  PRIMARY KEY (platform, account)
)"""

ON_RECORD_CHECKS_SQL = """CREATE TABLE IF NOT EXISTS on_record_checks (
  -- A second reading of a said-versus-voted record (tools/on_record_check.py,
  -- the free session judge; 22 November 2026, Chris: "Do 3"): do the words
  -- and the vote really point opposite ways on the same question? 'not'
  -- drops the record; 'real' marks it checked.
  word_ref TEXT NOT NULL, vote_ref TEXT NOT NULL, member_id INTEGER,
  verdict TEXT NOT NULL, why TEXT, checked_by TEXT, checked_on TEXT NOT NULL,
  PRIMARY KEY (word_ref, vote_ref)
)"""

# Members' election ad spend (src/ad_spend.py, tools/pull_ad_spend.py; 24
# November 2026, Chris: "members' political ad spend"): Google's political
# ads report, an advertiser linked to a member by the FEC's committees.
AD_SPEND_SQL = """CREATE TABLE IF NOT EXISTS ad_spend (
    cc           TEXT NOT NULL,          -- 'us'
    member_key   TEXT NOT NULL,          -- the member's key in that country (bioguide)
    source       TEXT NOT NULL,          -- 'google'
    advertiser_id TEXT NOT NULL,         -- 'AR17536331266041839617'
    advertiser   TEXT,                   -- the advertiser's name as Google prints it
    how          TEXT,                   -- 'fec-committee C00694323': why it is the member's
    regions      TEXT,
    creatives    INTEGER,
    spend        TEXT,                   -- JSON {"USD": 4100}: total since Google began (2018)
    recent       TEXT,                   -- JSON {"USD": 300}: the last RECENT_DAYS of weeks
    last_week    TEXT,                   -- the latest week with spend
    url          TEXT,
    first_seen   TEXT,
    last_seen    TEXT,
    PRIMARY KEY (cc, member_key, source, advertiser_id)
)"""


# Members lobbied (src/lobbying.py, 24 November 2026, Chris: "financial
# disclosures and lobbying meetings"): one row per member and lobbying return
# that names them as lobbied. Ireland first (the Register of Lobbying).
LOBBYING_SQL = """CREATE TABLE IF NOT EXISTS lobbying (
    cc           TEXT NOT NULL,          -- 'ie'
    member_key   TEXT NOT NULL,          -- the member's key in that country (Oireachtas member code)
    source       TEXT NOT NULL,          -- 'lobbying.ie'
    return_id    TEXT NOT NULL,          -- the register's own id for the return
    lobbyist     TEXT,
    client       TEXT,                   -- on whose behalf, when a client is named
    period       TEXT,                   -- the return period as the register prints it
    published    TEXT,                   -- ISO date the return was published
    matter       TEXT,                   -- relevant matter
    area         TEXT,                   -- public policy area
    details      TEXT,                   -- specific details
    intended     TEXT,                   -- intended results
    activities   TEXT,                   -- JSON [[description, kind, count]]
    lobbied_as   TEXT,                   -- the title the return gives the member ('TD', 'Minister')
    url          TEXT,
    first_seen   TEXT,
    last_seen    TEXT,
    PRIMARY KEY (cc, member_key, source, return_id)
)"""


MP_ADS_SQL = """CREATE TABLE IF NOT EXISTS mp_ads (
  -- A member's own paid political or issue ad on Facebook or Instagram, from
  -- Meta's Ad Library API (tools/mp_ads.py; 22 November 2026, Chris: "Add in
  -- 5"). areas: the taxonomy areas its text is on ([] when none of ours).
  ad_id TEXT PRIMARY KEY, member_id INTEGER, page_id TEXT, page_name TEXT,
  started TEXT, stopped TEXT, body TEXT, snapshot_url TEXT,
  spend_lower TEXT, spend_upper TEXT, bylines TEXT, areas TEXT, first_seen TEXT NOT NULL,
  -- Outside the UK (4 December 2026): the country and the profile's key;
  -- member_id is then NULL. tools/mp_ads.ensure adds them to older stores.
  cc TEXT NOT NULL DEFAULT 'uk', member_key TEXT
)"""

MP_AD_PAGES_SQL = """CREATE TABLE IF NOT EXISTS mp_ad_pages (
  -- The Facebook page IDs a member's ads were paid from, once matched by name.
  member_id INTEGER NOT NULL, page_id TEXT NOT NULL, page_name TEXT, first_seen TEXT NOT NULL,
  PRIMARY KEY (member_id, page_id)
)"""

MP_AD_CHECKS_SQL = """CREATE TABLE IF NOT EXISTS mp_ad_checks (
  -- When tools/mp_ads.py last asked Meta's Ad Library about a member outside
  -- the UK (4 December 2026): each run takes the members asked longest ago.
  cc TEXT NOT NULL, member_key TEXT NOT NULL, checked TEXT NOT NULL,
  PRIMARY KEY (cc, member_key)
)"""

TARGET_ASKS_SQL = """CREATE TABLE IF NOT EXISTS target_asks (
  -- A drafted ask to one persuadable member on one live bill, in their own
  -- words where they have any (tools/target_asks.py, the free session judge;
  -- Chris, 22 November 2026: "build 2"). Drafts only: nothing sends them.
  -- status draft | approved | rejected, set by Chris (tools/target_asks.py).
  bill_id INTEGER NOT NULL, member_id INTEGER NOT NULL, ask TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'draft', drafted_by TEXT, drafted_on TEXT NOT NULL, decided_on TEXT,
  PRIMARY KEY (bill_id, member_id)
)"""

TARGET_SNAPSHOTS_SQL = """CREATE TABLE IF NOT EXISTS target_snapshots (
  -- Each live bill's target list as it stood, once a week (tools/
  -- target_outcomes.py; Chris, 22 November 2026: "build 3"), so the next
  -- division on the bill can say which openings foretold a vote with us.
  -- kind persuadable | ally; openings: JSON list of opening kinds.
  bill_id INTEGER NOT NULL, member_id INTEGER NOT NULL, snapped_on TEXT NOT NULL,
  kind TEXT NOT NULL, score REAL, openings TEXT, record_with INTEGER, record_against INTEGER,
  supporters INTEGER, campaigned INTEGER,
  PRIMARY KEY (bill_id, member_id, snapped_on)
)"""

OPPOSITION_ITEMS_SQL = """CREATE TABLE IF NOT EXISTS opposition_items (
  -- What the campaigns on the other side publish on our issues (tools/
  -- opposition_watch.py; Chris, 22 November 2026: "build 4"): each item from
  -- the feeds in config/opposition.yaml that the taxonomy keeps.
  url TEXT PRIMARY KEY, org TEXT NOT NULL, title TEXT, published TEXT, summary TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER, first_seen TEXT NOT NULL
)"""

# The 100,000 e-petition watch (tools/petition_watch.py; Chris, 22 November
# 2026: "Build 3 ... petitions reaching 100k"): one row per petition and band
# alerted, so each alert goes once.
PETITION_ALERTS_SQL = """CREATE TABLE IF NOT EXISTS petition_alerts (
  petition_id INTEGER NOT NULL,
  band        TEXT NOT NULL,      -- 'on-course' | 'reached'
  signatures  INTEGER NOT NULL,
  sent_on     TEXT NOT NULL,
  PRIMARY KEY (petition_id, band)
)"""
# Drafted responses to open consultations and calls for evidence on our issues
# (src/response_drafts.py; Chris, 22 November 2026: "Definitely build 2, this
# will be big for us"). Drafts only: Chris edits and submits.
RESPONSE_DRAFTS_SQL = """CREATE TABLE IF NOT EXISTS response_drafts (
  key         TEXT PRIMARY KEY,   -- 'govuk:<base_path>' | 'committee:<business id>'
  kind        TEXT NOT NULL,      -- 'consultation' | 'evidence'
  title       TEXT NOT NULL,
  url         TEXT,
  closes      TEXT,               -- YYYY-MM-DD; NULL = no deadline given
  draft       TEXT NOT NULL,
  status      TEXT NOT NULL DEFAULT 'draft',  -- draft | approved | rejected | submitted | skipped
  drafted_by  TEXT, drafted_on TEXT NOT NULL,
  notified_on TEXT, decided_on TEXT
)"""
RESPONSE_GUIDES_SQL = """CREATE TABLE IF NOT EXISTS response_guides (
  -- Three points a supporter can make, written by the session judge with the
  -- drafted response (tools/response_drafts.py; D4, 22 November 2026).
  key TEXT PRIMARY KEY, guide TEXT NOT NULL, drafted_on TEXT NOT NULL
)"""
OPPOSITION_ECHOES_SQL = """CREATE TABLE IF NOT EXISTS opposition_echoes (
  -- A member naming one of those organisations in Parliament (a speech,
  -- question or motion held in mp_events): who carries their lines.
  ref TEXT NOT NULL, member_id INTEGER, org TEXT NOT NULL, date TEXT, line TEXT,
  first_seen TEXT NOT NULL, PRIMARY KEY (ref, org)
)"""

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
  id TEXT PRIMARY KEY,            -- '{feed}:{source_id}'
  captured_at TEXT NOT NULL,
  source_feed TEXT NOT NULL,      -- bills|pq|wms|edm|si|division|whatson|consultation|scotland|committee
  item_type TEXT NOT NULL,
  title TEXT, url TEXT,
  legislature TEXT,               -- Commons|Lords|Holyrood|Senedd|NIA
  jurisdiction TEXT,
  event_date TEXT, deadline TEXT,
  date_tabled TEXT,               -- PQs: required for deep links
  issue_areas TEXT,               -- json list of area numbers
  matched_terms TEXT,             -- json list, for taxonomy maintenance
  tier INTEGER, triage_score INTEGER,
  priority_tag TEXT,              -- ACT|WATCH|NOTE (human-set at review)
  why_it_matters TEXT,            -- <=35 words, drafted by triage, edited by human
  owner TEXT, action_status TEXT DEFAULT 'none',
  mp_refs TEXT, bill_ref INTEGER,
  raw_path TEXT,                  -- provenance pointer into data/raw/
  extra TEXT                      -- feed-specific structured payload (json)
);
CREATE TABLE IF NOT EXISTS bills_board (
  bill_id INTEGER PRIMARY KEY, title TEXT, sponsor TEXT,
  house TEXT, stage TEXT, next_key_date TEXT, what_next TEXT,
  areas TEXT, status TEXT,        -- live|closed
  closed_note TEXT, closed_edition TEXT,
  session_ids TEXT, last_update TEXT, board_snapshot TEXT -- json of prior edition row for movement marker
);
CREATE TABLE IF NOT EXISTS members (id INTEGER PRIMARY KEY, name TEXT, party TEXT, seat TEXT, house TEXT);
CREATE TABLE IF NOT EXISTS mp_events (member_id INTEGER, date TEXT, kind TEXT, ref TEXT, line TEXT,
  areas TEXT,                     -- json list of area numbers (5CA per-area scoring)
  excerpt TEXT                    -- the matching passage: why this row exists
);
-- The deep link for a written question. The ledger stores pq:{internal id},
-- but Parliament's permalink is built from dateTabled + uin, and the ledger
-- keeps dateAnswered -- so 206 of the rows rendered on the public page ended
-- "official written question record" as PLAIN TEXT under a blurb promising a
-- link to the official record. Both fields are in the archived payloads, so
-- this is recoverable offline: tools/backfill_pq_links.py, no API calls.
CREATE TABLE IF NOT EXISTS pq_link (
  pq_id  TEXT PRIMARY KEY,
  uin    TEXT NOT NULL,
  tabled TEXT NOT NULL          -- YYYY-MM-DD, the date the question was tabled
);
-- Every period a member has served, from Members/History. NOT the same as
-- members.since, which is only the CURRENT period: 284 sitting members have
-- votes in our ledger predating theirs, because members.since is 2024-07-04
-- for everyone re-elected at the general election however long they have
-- served. Diane Abbott, an MP since 1987, read "MP since 4 July 2024", and
-- an absence in a 2020 division was excused as "not yet an MP" for members
-- who were sitting at the time.
CREATE TABLE IF NOT EXISTS member_service (
  member_id INTEGER NOT NULL,
  started TEXT NOT NULL,          -- ISO date
  ended TEXT,                     -- ISO date, NULL while serving
  seat TEXT,
  PRIMARY KEY (member_id, started)
);
CREATE INDEX IF NOT EXISTS idx_member_service ON member_service (member_id);
-- Which party a member sat for, and when. A whip is a PARTY instruction, so
-- "was this member whipped on this division" cannot be answered without
-- knowing the party they belonged to ON THAT DAY. Defectors change party
-- mid-Parliament, and members.party is only today's.
CREATE TABLE IF NOT EXISTS member_party (
  member_id INTEGER NOT NULL,
  party TEXT NOT NULL,
  started TEXT NOT NULL,
  ended TEXT,
  PRIMARY KEY (member_id, started)
);
-- Published profile detail from the Members API register. NOT researched by
-- us: these are the details each member has given Parliament FOR publication,
-- which is what makes them safe to republish (Christopher, 2026-08-26).
-- Addresses are deliberately not stored: a "Constituency office" record is
-- often a member's home, and publishing where someone lives is a different
-- act from reporting their parliamentary record. Only email, phone and web
-- addresses are kept.
CREATE TABLE IF NOT EXISTS member_contact (
  member_id INTEGER NOT NULL,
  kind TEXT NOT NULL,             -- email | phone | website | x | facebook | ...
  value TEXT NOT NULL,
  PRIMARY KEY (member_id, kind)
);
-- Ministerial, shadow and committee roles. A whip's or minister's vote is
-- differently constrained from a backbencher's, and the committees are where
-- our issues actually get scrutinised.
CREATE TABLE IF NOT EXISTS member_post (
  member_id INTEGER NOT NULL,
  kind TEXT NOT NULL,             -- government | opposition | committee | other
  name TEXT NOT NULL,
  started TEXT,
  ended TEXT,                     -- NULL = current
  PRIMARY KEY (member_id, kind, name, started)
);
-- The seat, and how safe it is. Public, routinely published, and it tells a
-- constituent how much their own vote weighs.
CREATE TABLE IF NOT EXISTS member_seat (
  member_id INTEGER PRIMARY KEY,
  constituency_id INTEGER,
  majority INTEGER,
  electorate INTEGER,
  turnout INTEGER,
  result TEXT,
  election_date TEXT,
  synopsis TEXT                   -- Parliament's own one-line summary
);
-- Who actually sat through a bill committee, from the roster printed at the
-- top of each Public Bill Committee sitting in Hansard: a dagger by a name
-- means "attended the Committee" that day. Collected by
-- tools/pull_pbc_attendance.py for the bills named in config/vote_tracker.yaml
-- (pbc_attendance). Created HERE, not by the tool -- the sp_scored lesson:
-- a table the tool creates exists only where the tool has run.
--
-- COLLECTED BUT NOT DISPLAYED (Christopher, 2026-08-31): no page reads this
-- yet. member_id is NULL when the printed name could not be matched to the
-- roster with confidence; the printed name is kept either way, so nothing
-- is silently dropped.
CREATE TABLE IF NOT EXISTS committee_attendance (
  bill TEXT NOT NULL,             -- the bill, as Hansard titles its sittings
  debate_id TEXT NOT NULL,        -- the sitting's DebateSectionExtId
  sitting TEXT,                   -- 'First sitting', as printed (incl. typos)
  date TEXT NOT NULL,
  member_id INTEGER,              -- resolved against members; NULL = no match
  name TEXT NOT NULL,             -- as printed: 'Kruger, Danny'
  role TEXT NOT NULL,             -- 'member' | 'chair'
  attended INTEGER NOT NULL,      -- 1 = dagger in the roster
  PRIMARY KEY (debate_id, name, role)
);
-- APPG officers, from the Register of All-Party Parliamentary Groups.
-- publications.parliament.uk sits behind a Cloudflare JS challenge that
-- blocks CI and the Wayback Machine alike, so the register is scraped in a
-- browser session into data/appg/register-<edition>.json (committed), and
-- tools/load_appgs.py loads those files OFFLINE -- the backfill_pq_links
-- pattern. The register publishes officers only (since the 2024 rules);
-- general membership is not on the public record.
CREATE TABLE IF NOT EXISTS appg_officers (
  edition TEXT NOT NULL,          -- register date, '2026-06-29'
  slug TEXT NOT NULL,             -- 'dying-well', the register's page name
  group_name TEXT NOT NULL,
  purpose TEXT,                   -- the group's own words, verbatim
  category TEXT,
  role TEXT NOT NULL,             -- 'Chair & Registered Contact', 'Officer'
  name TEXT NOT NULL,             -- as printed
  party TEXT,
  member_id INTEGER,              -- resolved against members; NULL = no match
  PRIMARY KEY (edition, slug, role, name)
);
-- The Register of Members' Financial Interests, from the Interests API
-- (interests-api.parliament.uk) via tools/pull_interests.py. Public record,
-- published by Parliament for publication. `fields` keeps the structured
-- detail (donor, value, dates) as JSON for campaign research; the public
-- page ships only a count and a link to the official register.
CREATE TABLE IF NOT EXISTS member_interest (
  interest_id INTEGER PRIMARY KEY,
  member_id INTEGER NOT NULL,
  house TEXT,                     -- 'Commons' | 'Lords'
  category TEXT NOT NULL,
  summary TEXT,
  registered TEXT, published TEXT,
  fields TEXT                     -- the API's field list, JSON
);
-- EVERY Commons division of the current Parliament, not only the matched
-- ones: whole-record party alignment and whip defiance need the full
-- corpus (Christopher, 2026-08-31, for the 5CA). Collected by
-- tools/pull_division_rolls.py; payloads are NOT archived to data/raw --
-- 575 of them would put ~30MB into git for bytes these rows already carry.
CREATE TABLE IF NOT EXISTS cv_divisions (
  division_id INTEGER PRIMARY KEY,
  date TEXT NOT NULL,
  title TEXT NOT NULL,
  ayes INTEGER, noes INTEGER
);
-- Clause text read for divisions whose titles only NUMBER a clause ("Health
-- Bill: Report Stage: New Clause 142"): src/clausetext.py. One row per
-- division read successfully, so a division is never re-read; failures are
-- not stored and are retried. division_key is house initial + id (c2421).
CREATE TABLE IF NOT EXISTS clause_text (
  division_key TEXT PRIMARY KEY,
  bill TEXT, bill_id INTEGER,
  stage TEXT, stage_id INTEGER,
  refs TEXT,                      -- json [{kind, number}]
  clauses TEXT,                   -- json [{label, amendment_id, url, decision, text}]
  fetched_at TEXT NOT NULL
);
-- Amendment, motion and resolution texts read for COUNTRY votes whose titles
-- only name them (src/amendtext.py, src/amendtext_<cc>.py, 16 October 2026):
-- the country analogue of clause_text. One row per vote read successfully
-- (failures are retried); the texts are kept so a taxonomy change re-matches
-- offline. ledger = 1 when a tier-1 term sat in the text's purpose and the
-- division took the areas.
CREATE TABLE IF NOT EXISTS amendment_text (
  cc TEXT NOT NULL,
  division_key TEXT NOT NULL,     -- the country division table's own key
  refs TEXT,                      -- json: the source's identifiers the vote names
  texts TEXT,                     -- json [{label, kind, source_id, url, purpose, text}]
  fetched_at TEXT NOT NULL,
  reader_version TEXT,            -- the reader's VERSION when read: a change re-reads
  areas TEXT, matched_terms TEXT, tier INTEGER,
  labels TEXT,                    -- json: the texts that carried the match
  ledger INTEGER,                 -- 1: gate passed, areas applied to the division
  match_source TEXT,              -- 'amendment text' when anything matched
  matched_at TEXT,
  PRIMARY KEY (cc, division_key)
) WITHOUT ROWID;
-- A vote whose amendment text was asked for and could not be read (11 December
-- 2026): when it was last tried, so a run reads the votes never asked before it
-- asks these again. A row goes when its text is read. Never a reading.
CREATE TABLE IF NOT EXISTS amendment_text_tries (
  cc TEXT NOT NULL,
  division_key TEXT NOT NULL,
  tried_at TEXT NOT NULL,         -- ISO timestamp, UTC
  PRIMARY KEY (cc, division_key)
) WITHOUT ROWID;
-- The government's answer to a COUNTRY's parliamentary question
-- (src/pq_answers.py, src/pq_answers_<cc>.py, 19 October 2026): the country
-- analogue of the UK's question text and answer (tools/backfill_pq_text.py).
-- One row per question on our ground read successfully; the question's and
-- the answer's texts kept whole so a taxonomy change re-matches offline.
-- areas are what the tier-1 gate (src/amendtext.gated) let the question row
-- take from the question's own words; answer_areas are the answer's beyond
-- them, review only (a minister's words are not the asker's ground).
CREATE TABLE IF NOT EXISTS pq_answers (
  cc TEXT NOT NULL,
  question_key TEXT NOT NULL,     -- the country edition's item key for the question
  status TEXT NOT NULL,           -- answered | unanswered | partial | withdrawn
  question_text TEXT,             -- the question as tabled, whole
  answer_text TEXT,               -- the answer, whole (NULL while unanswered)
  answered TEXT,                  -- ISO date of the (latest) answer
  due TEXT,                       -- ISO date the answer is due, where the source says
  ministry TEXT,                  -- the answering ministry or office, as printed
  answered_by TEXT,               -- the minister who signed, as printed
  asker TEXT,                     -- as printed
  asker_id TEXT,                  -- the country member table's id (the reader's member_table)
  asker_linked INTEGER,           -- 1: asker_id is in the member table; 0: not (yet)
  url TEXT, refs TEXT, language TEXT,
  key_line TEXT,                  -- ONE sentence of the answer, verbatim: what the edition shows
  areas TEXT, matched_terms TEXT, tier INTEGER,
  answer_areas TEXT, answer_terms TEXT,
  fetched_at TEXT NOT NULL,       -- when the texts were read
  checked_at TEXT,                -- when the source was last asked
  reader_version TEXT,
  PRIMARY KEY (cc, question_key)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS cv_votes (
  division_id INTEGER NOT NULL,
  member_id INTEGER NOT NULL,
  side TEXT NOT NULL,             -- A | N | TA | TN | X (no vote recorded)
  party TEXT,                     -- as the division list printed it THAT DAY
  PRIMARY KEY (division_id, member_id)
) WITHOUT ROWID;
-- Computed by the same tool after each pull: one row per member, plus one
-- row per defiance so the events are listable without recomputation.
-- "Whipped" here is the bloc inference the tracker already uses (two
-- largest parties >=98% on opposite sides); "defied" is voting against
-- your own party's bloc in such a division. 5CA-facing, not public.
CREATE TABLE IF NOT EXISTS mp_alignment (
  member_id INTEGER PRIMARY KEY,
  since TEXT, until TEXT,         -- the corpus window this row covers
  eligible INTEGER,               -- divisions the lists name them in
  voted INTEGER,
  with_party INTEGER, against_party INTEGER,
  whipped INTEGER, defied INTEGER,
  computed_at TEXT
);
CREATE TABLE IF NOT EXISTS mp_defiance (
  member_id INTEGER NOT NULL,
  division_id INTEGER NOT NULL,
  date TEXT NOT NULL, title TEXT NOT NULL,
  side TEXT NOT NULL,             -- the vote they cast
  party TEXT NOT NULL,            -- the bloc they defied
  party_with INTEGER, party_against INTEGER,
  PRIMARY KEY (member_id, division_id)
);
-- E-petition signature counts, one row per petition per Sunday seen, so the
-- edition can say how fast a petition on our ground is moving (the early
-- warning is the velocity, not the level). Christopher, 2026-09-07.
-- E-petitions on our ground, COLLATED ONLY: not judged, not in the edition
-- (Christopher, 2026-09-07: "I'd like petitions not to be included in the
-- weekly report"). One row per petition, refreshed each sweep.
CREATE TABLE IF NOT EXISTS petitions (
  id          INTEGER PRIMARY KEY,
  action      TEXT NOT NULL,
  url         TEXT NOT NULL,
  state       TEXT,
  signatures  INTEGER NOT NULL,
  areas       TEXT,               -- json list of area numbers
  matched     TEXT,               -- json list of matched terms
  tier        INTEGER,
  opened_at   TEXT, closing_date TEXT,
  response_reached TEXT, government_response_at TEXT,
  debate_reached TEXT, debate_scheduled_on TEXT, scheduled_debate_date TEXT,
  debate_outcome_at TEXT,
  milestone   TEXT,
  first_seen  TEXT NOT NULL,
  last_seen   TEXT NOT NULL
);
-- Every amendment tabled to a watched Bill, whatever its subject, so the
-- weekly diff can say what is NEW and what was DECIDED since last edition.
-- Only those on our ground become items (Christopher, 2026-09-07).
-- The judge evaluation corpus (src/evalbank.py, 2026-09-07): every live
-- verdict, and the human verdict when one is given.
CREATE TABLE IF NOT EXISTS judge_verdicts (
  week TEXT NOT NULL, item_id TEXT NOT NULL,
  feed TEXT, title TEXT, tier INTEGER, candidate_areas TEXT, watchlist_hit INTEGER,
  score INTEGER, why TEXT, areas TEXT,
  model TEXT, prompt_sha TEXT, mode TEXT,
  human_score INTEGER, human_note TEXT, human_source TEXT, labelled_at TEXT,
  -- What KIND of reply a written question got, as the judge read it, and as
  -- a reviewer read it (2026-09-25). Kept beside the score rather than in
  -- items alone so the bank can measure the label the way it measures the
  -- score: the edition ROUTES on answer_kind, so a judge that drifts on it
  -- silently moves real answers into "added nothing new".
  answer_kind TEXT, human_answer_kind TEXT,
  captured_at TEXT NOT NULL,
  PRIMARY KEY (week, item_id)
);
-- Every Hansard section of every sitting day the pull has seen, so a
-- What's On event can be linked to its Hansard page once it has happened
-- (Christopher, 2026-09-07: "Add Hansard links to Week ahead rows after
-- debates").
CREATE TABLE IF NOT EXISTS hansard_sections (
  ext_id      TEXT PRIMARY KEY,
  date        TEXT NOT NULL, house TEXT NOT NULL, section TEXT,
  title       TEXT NOT NULL, tag TEXT,
  captured_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS bill_amendments (
  amendment_id TEXT PRIMARY KEY,
  bill_id      INTEGER NOT NULL,
  stage_id     INTEGER, stage TEXT, house TEXT,
  marshalled   TEXT, kind TEXT,
  summary      TEXT, explanatory TEXT, lines TEXT,
  lead         TEXT, sponsors TEXT,        -- json list
  decision     TEXT,
  areas        TEXT, matched TEXT, tier INTEGER,
  on_ground    INTEGER NOT NULL DEFAULT 0,
  first_seen   TEXT NOT NULL, last_seen TEXT NOT NULL,
  decided_seen TEXT                        -- first sweep that saw a decision other than NoDecision
);
-- Devolved petitions (Senedd, Holyrood): collated only, on the companion
-- page with Westminster's. Key '<nation>:<id>' because the Senedd's ids
-- share a number space with nothing else here and Holyrood uses PE numbers.
CREATE TABLE IF NOT EXISTS dv_petitions (
  key         TEXT PRIMARY KEY,
  nation      TEXT NOT NULL,
  id          TEXT NOT NULL,
  action      TEXT NOT NULL, url TEXT NOT NULL,
  state       TEXT, signatures INTEGER NOT NULL,
  areas       TEXT, matched TEXT, tier INTEGER,
  opened      TEXT, closes TEXT,
  milestone   TEXT,
  first_seen  TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dv_petition_snapshots (
  key         TEXT NOT NULL,
  captured_at TEXT NOT NULL,
  signatures  INTEGER NOT NULL,
  PRIMARY KEY (key, captured_at)
);
CREATE TABLE IF NOT EXISTS petition_snapshots (
  petition_id INTEGER NOT NULL,
  captured_at TEXT NOT NULL,      -- YYYY-MM-DD, the Sunday we saw the count
  signatures  INTEGER NOT NULL,
  PRIMARY KEY (petition_id, captured_at)
);
CREATE TABLE IF NOT EXISTS edm_signatures (edm_id INTEGER, edition TEXT, count INTEGER, PRIMARY KEY (edm_id, edition));
CREATE TABLE IF NOT EXISTS editions (week_commencing TEXT PRIMARY KEY, generated_at TEXT, mode TEXT, path TEXT);
-- UN monitor. A UPR recommendation is a position taken by one state towards
-- another, so both states are first-class here rather than one being an
-- attribute of the other: the interesting cut is often who is DOING the
-- pressing, not who is receiving it.
CREATE TABLE IF NOT EXISTS upr_recommendations (
  id TEXT PRIMARY KEY,            -- uwazi sharedId, stable across edits
  first_seen TEXT,                -- set once; what makes "new this month" answerable
  captured_at TEXT NOT NULL,
  text TEXT,
  state_under_review TEXT, sur_group TEXT,
  recommending_state TEXT, rs_group TEXT,
  response TEXT,                  -- Supported | Noted | Not Supported
  refused INTEGER,                -- 1 for Noted or Not Supported; see upr.py
  issues TEXT,                    -- json list of UPR issue tags
  issue_areas TEXT,               -- json list of OUR area numbers
  matched_terms TEXT,             -- json list, for taxonomy maintenance
  cycle TEXT, session TEXT, action_category TEXT,
  url TEXT
);
-- UN forward calendar. One row per dated thing the UN has announced, so a
-- weekly message can report what is NEW and what has DISAPPEARED rather than
-- re-listing the same fifteen calls every week.
-- Ids are constructed to be stable across runs but NOT to include the date,
-- so a deadline that moves shows up as a change to one row instead of as one
-- row vanishing and another appearing.
CREATE TABLE IF NOT EXISTS un_calendar (
  id TEXT PRIMARY KEY,            -- 'call:<slug>' | 'session:<body>:<n>' | 'treaty:<treaty>:<country>:<doc>' | 'meeting:<uuid>'
  kind TEXT NOT NULL,             -- session|call|treaty|meeting
  title TEXT, body TEXT,
  starts TEXT, ends TEXT,         -- ISO; starts may carry a time for meetings
  approximate INTEGER,            -- 1 when only the month is published
  areas TEXT,                     -- json list of OUR area numbers, or null
  url TEXT,
  first_seen TEXT NOT NULL,       -- set once; never moved by a re-read
  last_seen TEXT NOT NULL,
  gone_at TEXT                    -- set when a still-future item stops being listed
);
-- UN documents discovered by symbol (draft resolutions). Separate from
-- un_calendar because a draft has no date: what matters is that it exists and
-- when we first saw it, which is what makes "new drafts this week" answerable.
CREATE TABLE IF NOT EXISTS un_documents (
  symbol TEXT PRIMARY KEY,        -- 'A/C.3/81/L.7'
  body TEXT,                      -- 'Third Committee' | 'Human Rights Council'
  session INTEGER,
  url TEXT, size INTEGER,
  agenda_item INTEGER,
  subject TEXT,                   -- the AGENDA ITEM title
  title TEXT,                     -- the draft's OWN title, where it has one
  amends TEXT,                    -- the draft an amendment attacks
  instruction TEXT,               -- an amendment's operative text
  event TEXT,                     -- 'mandate' etc: a campaign trigger type
  kind TEXT,                      -- resolution | decision | note
  dated TEXT,
  areas TEXT,                     -- json list of OUR area numbers
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- Recorded votes from HRC session reports. One row per state per vote, which
-- is what makes "how did Nigeria vote on every SRHR text" a single query --
-- the same shape as mp_events for Westminster divisions.
-- The one vote table NOT made WITHOUT ROWID (12 October 2026,
-- tools/store_compact.py): `draft` is in the key but may be NULL (a vote with
-- no draft symbol before it), which a WITHOUT ROWID table refuses. It is
-- tiny and the UN pipeline is paused, so it keeps its rowid.
CREATE TABLE IF NOT EXISTS un_votes (
  report TEXT NOT NULL,           -- 'A/HRC/58/2'
  draft TEXT,                     -- 'A/HRC/58/L.30/Rev.1'; joins to un_documents
  state TEXT NOT NULL,
  position TEXT NOT NULL,         -- for | against | abstain
  captured_at TEXT NOT NULL,
  PRIMARY KEY (report, draft, state)
);
-- UN General Assembly and Security Council votes, 2010 on, from the UN
-- Digital Library's voting data (tools/un_dl_votes.py, 17 December 2026).
CREATE TABLE IF NOT EXISTS un_resolutions (
  record_id TEXT PRIMARY KEY,     -- the Digital Library's record number
  symbol TEXT,                    -- 'A/RES/78/123', 'S/RES/2712(2023)'
  body TEXT,                      -- 'General Assembly' | 'Security Council'
  meeting TEXT,                   -- 'A/78/PV.45'
  date TEXT,
  title TEXT,
  agenda_item TEXT,
  agenda_title TEXT,
  subject TEXT,
  vote_note TEXT,                 -- 'RECORDED ...' | 'ADOPTED WITHOUT VOTE'
  yes INTEGER, no INTEGER, abstain INTEGER, non_voting INTEGER, members INTEGER,
  areas TEXT, matched_terms TEXT, tier TEXT,
  url TEXT,
  first_seen TEXT, last_seen TEXT
);
CREATE INDEX IF NOT EXISTS un_resolutions_date ON un_resolutions(date);
-- What each state said on our ground in the General Assembly's plenary, 2010
-- on, from its verbatim records (tools/un_ga_speeches.py, 18 December 2026).
-- States, not members: nothing here feeds a member's score.
CREATE TABLE IF NOT EXISTS un_speeches (
  speech_id TEXT PRIMARY KEY,     -- 'A/77/PV.55#5' (order in the record)
  symbol TEXT NOT NULL, body TEXT, date TEXT,
  speaker TEXT, state TEXT, agenda_item TEXT, words TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER, url TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS un_state_votes (
  record_id TEXT NOT NULL,
  state_code TEXT NOT NULL,       -- ISO 3166 alpha-3 as the Library prints it
  state TEXT,
  position TEXT NOT NULL,         -- for | against | abstain | not voting
  PRIMARY KEY (record_id, state_code)
) WITHOUT ROWID;
-- UN member states and observers, their diplomats, and the envoys' careers
-- (src/un_people.py, tools/un_people.py, 18 December 2026). From the UN
-- Blue Book (bluebook.e-delegate.un.org/data.json) and Wikidata. Official
-- phones and e-mails are kept; a spouse only when Wikidata shows them in
-- political office (Chris, 18 December 2026).
CREATE TABLE IF NOT EXISTS un_missions (
  mission TEXT PRIMARY KEY,       -- the Blue Book's key: 'RUSSIAN FEDERATION'
  name TEXT, long_name TEXT, member_since TEXT,
  category TEXT,                  -- '1' member state, '2' observer state, others bodies
  website TEXT, address TEXT, phone TEXT, email TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS un_diplomats (
  diplomat_id TEXT PRIMARY KEY,   -- the Blue Book's BB_RefId
  mission TEXT NOT NULL,
  title TEXT, first_name TEXT, last_name TEXT, name TEXT,
  rank TEXT,                      -- 'Ambassador Extraordinary and Plenipotentiary'
  function TEXT,                  -- 'Permanent Representative', 'Deputy ...'
  position INTEGER,
  appointed TEXT, credentials TEXT,
  phone TEXT, email TEXT,         -- official, as the Blue Book prints them (Chris, 18 Dec)
  qid TEXT,                       -- the Wikidata item, matched one to one
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS un_diplomats_mission ON un_diplomats(mission);
CREATE TABLE IF NOT EXISTS un_delegates (
  body TEXT NOT NULL DEFAULT 'ga',  -- ga | csw (Status of Women) | cpd (Population and Development)
  session INTEGER NOT NULL,       -- ga: the session (65 = 2010-11); csw, cpd: the year
  symbol TEXT NOT NULL,           -- ST/SG/SER.C/L.619, E/CN.6/2025/INF/1
  heading TEXT NOT NULL,          -- the state as the list prints it
  mission TEXT,                   -- un_missions code where the heading matches one
  seq INTEGER NOT NULL,           -- order within the state's delegation
  role TEXT NOT NULL,             -- head|representative|alternate|adviser|delegate
  title TEXT, name TEXT NOT NULL, name_key TEXT, function TEXT,
  PRIMARY KEY (body, session, heading, seq)
);
CREATE INDEX IF NOT EXISTS un_delegates_mission ON un_delegates(mission);
CREATE INDEX IF NOT EXISTS un_delegates_name ON un_delegates(name_key);
-- Universal Periodic Review recommendations on our ground (src/ingest/un_upr.py,
-- 18 December 2026): which states told the reviewed state to do what.
CREATE TABLE IF NOT EXISTS un_upr_recs (
  rec_id TEXT PRIMARY KEY,        -- 'A/HRC/63/4#140.45'
  symbol TEXT NOT NULL, session INTEGER, date TEXT,
  reviewed TEXT,                  -- the state under review, as the report names it
  number TEXT, words TEXT,
  by_states TEXT,                 -- json list: the states that made it
  status TEXT,                    -- supported | examined | noted (as printed in the report)
  areas TEXT, matched_terms TEXT, tier INTEGER, url TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS un_upr_recs_reviewed ON un_upr_recs(reviewed);
CREATE TABLE IF NOT EXISTS un_people (
  qid TEXT PRIMARY KEY,
  name TEXT, description TEXT, born TEXT,
  envoy_posts TEXT,               -- json [[state, start, end]]: their UN envoy posts
  positions TEXT,                 -- json [[office, start, end, of]]: every P39, newest first
  spouses TEXT,                   -- json [[qid, name]]: only spouses who hold(held) office (P39)
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- Northern Ireland Assembly. A SEPARATE table from `items` on purpose: the
-- published edition is built by "SELECT ... FROM items", so anything stored
-- there can reach the Slack digest. NI is a watching brief (Christopher,
-- 2026-08-18) and must stay off that report, so the separation is structural
-- rather than a flag on a row that a later query could forget to filter.
CREATE TABLE IF NOT EXISTS ni_items (
  id TEXT PRIMARY KEY,            -- 'ni-question:21109' | 'ni-motion:448545' | 'ni-diary:19841'
  kind TEXT NOT NULL,             -- question|motion|diary
  reference TEXT,                 -- 'AQW 4832/08'; motions and diary have none
  title TEXT,                     -- motion title, diary organisation, question text
  dated TEXT,                     -- tabled date, or the event date for diary rows
  tablers TEXT,                   -- motions: raw "Name (PARTY) / Name (PARTY)"
  parties TEXT,                   -- json list, motions only
  category TEXT,                  -- motion category, or diary event type
  areas TEXT,                     -- json list of OUR area numbers
  matched_terms TEXT,             -- json list, for taxonomy maintenance
  url TEXT,
  tabler_person_id TEXT,          -- joins to ni_members; null until enriched
  tabler TEXT, tabler_seat TEXT,
  minister TEXT, department TEXT,
  answered TEXT, answer TEXT,     -- answer stored whole, displayed truncated
  answer_areas TEXT,              -- areas from the MINISTER'S answer. SEPARATE
  answer_terms TEXT,              -- from `areas` on purpose: `areas` is the
  answer_shape TEXT,              -- MLA's evidence and feeds the 5CA, and a
                                  -- Minister's words are not the asker's
                                  -- position. answer_shape names the kind of
                                  -- refusal where there is one (see ni_answers).
  body TEXT,                      -- a motion's operative TEXT, stored whole so
                                  -- re-classification never re-fetches. `title`
                                  -- is the 3-6 word label that classified 0 of
                                  -- 33; this is what actually carries meaning.
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- The 90 sitting MLAs. Needed because no question or division payload carries
-- a party: they give a PersonId and expect you to join.
CREATE TABLE IF NOT EXISTS ni_members (
  person_id TEXT PRIMARY KEY,
  name TEXT, display_name TEXT, party TEXT, constituency TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- Party AS AT a date, one row per member per date we have had reason to ask
-- about. ni_members holds the CURRENT roster and answers "who is an MLA now";
-- this answers "whose party was what when they said it", which is the only
-- honest basis for attributing a question or a vote. A floor-crosser reads
-- differently in the two tables by design: Doug Beattie asked as UUP leader
-- and sits as an Independent now, and the row must show the party he held on
-- the day. Sparse on purpose -- dates are fetched only when needed.
CREATE TABLE IF NOT EXISTS ni_affiliations (
  person_id TEXT NOT NULL,
  as_at TEXT NOT NULL,            -- the date asked about, not a term boundary
  party TEXT, constituency TEXT, display_name TEXT,
  captured_at TEXT NOT NULL,
  PRIMARY KEY (person_id, as_at)
);
-- Assembly divisions. `bill` is DERIVED from the subject (see bill_of) because
-- the subject names an amendment number, not what the amendment says, and is
-- truncated at 100 characters. Grouping by bill is the only usable unit.
-- COLUMN OWNERSHIP, and why it is written down. tools/ni_divisions.py owns
-- identity and `watched`; tools/ni_classify.py owns everything derived from
-- Hansard (areas, matched_terms, evidence*, excerpt, item*, amendment_no,
-- on_amendment, classified_at). The harvester upserts by NAME rather than
-- INSERT OR REPLACE precisely so a later harvest cannot blank a classification
-- -- which it did, and which would have looked exactly like the bug being fixed.
CREATE TABLE IF NOT EXISTS ni_divisions (
  doc_id TEXT PRIMARY KEY,
  event_id TEXT,
  subject TEXT,                   -- verbatim, truncated by the API at 100 chars
  bill TEXT,                      -- derived group key
  dated TEXT,
  kind TEXT,                      -- 'Simple Majority' | 'Cross-Community'
  areas TEXT,                     -- json list, from the AMENDMENT TEXT via Hansard
  matched_terms TEXT,
  watched INTEGER,                -- 1 when a human listed the bill in ni_watch.yaml
  item_id TEXT,                   -- Hansard plenary item id: an ID, not a title
  item_name TEXT,                 -- Header text, UNTRUNCATED, with stage
  amendment_no INTEGER,           -- from the Hansard 'Question put' line
  on_amendment INTEGER,           -- 1 = amendment vote, 0 = whole question
  evidence TEXT,                  -- the amendment's own wording, stored whole
  evidence_source TEXT,           -- amendment-text | item-text | no-text
  excerpt TEXT,                   -- strongest passage, for display
  classified_at TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- Who tabled a motion. The 5CA's missing middle: NI had votes (which need a
-- human meaning line) and questions (activity, never direction) but nothing
-- between them. Sponsoring a motion is a chosen act of advancing a specific
-- text, which is why Westminster weights an EDM sponsored above one signed --
-- and `sequence` carries exactly that split, 1 being the proposer.
--
-- The motion list's MotionTablers string cannot replace this: no PersonId, so
-- no join to the roster, and its order after the first name is not the tabling
-- sequence.
CREATE TABLE IF NOT EXISTS ni_sponsors (
  doc_id TEXT NOT NULL,           -- the motion's DocumentID
  person_id TEXT NOT NULL,        -- joins to ni_members / ni_affiliations
  sequence INTEGER,               -- 1 = proposer, 2+ = co-signatory
  name TEXT, seat TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  PRIMARY KEY (doc_id, person_id)
);
-- Committee agenda items, one row per SLOT in a meeting. The business diary
-- names the committee and the room; this names the subject being taken, which
-- is the difference between "the Health Committee meets on Thursday" and "the
-- Health Committee takes X on Thursday".
--
-- Keyed on (event_id, item_order), NOT item_id: one subject occupies several
-- slots, because a committee commonly runs an item in public and then again in
-- closed session. Keying on item_id collapsed the 20 August meeting's nine
-- slots to four and took the public/closed distinction with them.
CREATE TABLE IF NOT EXISTS ni_agenda (
  event_id TEXT NOT NULL,         -- joins to ni_items 'ni-diary:<event_id>'
  item_order INTEGER NOT NULL,
  item_id TEXT,                   -- the SUBJECT id; repeats across slots
  committee TEXT, business TEXT, item_type TEXT,
  session TEXT,                   -- 'Public, 10:00 AM - 10:05 AM'
  dated TEXT,
  areas TEXT, matched_terms TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  PRIMARY KEY (event_id, item_order)
);
-- Forward business at Holyrood and the Senedd (15 October 2026), one row
-- per agenda item of a Chamber/Plenary sitting or a committee meeting, from
-- the day of the run to as far ahead as each source publishes (Holyrood's
-- What's on about four weeks, with committee agendas about a week ahead;
-- the Senedd's ModernGov web service lists sittings two months ahead and
-- each agenda once published). ni_agenda's conventions: the business text
-- is classified with the English taxonomy, areas/matched_terms are JSON,
-- first_seen survives a re-read and last_seen is the run that saw it.
-- A day (sp) or meeting (sd) read in full replaces its rows: an item the
-- source no longer lists is removed, so a placeholder ("Scottish Government
-- Business") does not linger beside the debate that replaced it.
-- Written by tools/sp_agenda.py and tools/sd_agenda.py (src/devolved_agenda.py).
--   body       'Chamber' / 'Plenary', or the committee's name
--   item_type  procedural | questions | statement | debate | members'
--              business | bill stage | legislative consent | subordinate
--              legislation | petition | committee evidence | committee
--              business | chamber business | to be announced
--   source     sp: 'whats-on' (parliament.scot) or 'business-programme'
--              (data.parliament.scot, the fallback); sd: 'moderngov'
CREATE TABLE IF NOT EXISTS sp_agenda (
  key TEXT PRIMARY KEY,           -- sp:<date>:<body>:<business slug>[#n]
  dated TEXT NOT NULL,            -- YYYY-MM-DD
  item_time TEXT, body TEXT NOT NULL, item_order INTEGER,
  business TEXT NOT NULL, detail TEXT, item_type TEXT,
  reference TEXT,                 -- S7M-..... where the item is one motion
  meeting_id TEXT, url TEXT, source TEXT,
  areas TEXT, matched_terms TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS sp_agenda_dated ON sp_agenda (dated);
CREATE TABLE IF NOT EXISTS sd_agenda (
  key TEXT PRIMARY KEY,           -- sd:<meeting id>:<agenda item id>
  dated TEXT NOT NULL,
  item_time TEXT, body TEXT NOT NULL, item_order INTEGER,
  business TEXT NOT NULL, detail TEXT, item_type TEXT,
  reference TEXT,                 -- NDM.... / the item number
  meeting_id TEXT, url TEXT, source TEXT,
  areas TEXT, matched_terms TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS sd_agenda_dated ON sd_agenda (dated);
-- Regional parliaments' FORWARD business (16 October 2026): UK parity for
-- the devolved forward agendas, one table for every country's regional
-- parliaments (German Landtage, Austrian Landtage, Swiss cantons, Belgian
-- regions and communities, Canadian provinces, Australian states, US
-- states, Spanish autonomous parliaments, Italian regional councils,
-- Brazilian assemblies, Mexican state congresses ...). One row per agenda
-- item (or one per booked sitting whose agenda is not yet published:
-- item_type 'to be announced'). sp_agenda's conventions: business text
-- classified in the country's (or region's) language, areas/matched_terms
-- JSON, first_seen survives a re-read, last_seen is the run that saw it,
-- and a meeting/day/window read in full replaces its rows (an item the
-- source no longer lists is removed). A region that could not be read
-- keeps its rows and records a gap. Written by tools/regional_agenda.py
-- (src/regional_agenda.py, one source module per country in
-- src/regional_agendas/). regional_agenda_runs: one row per region per run
-- (status read | gap | no-route | blocked | skipped), the coverage line's source.
CREATE TABLE IF NOT EXISTS regional_agenda (
  key TEXT PRIMARY KEY,           -- <cc>:<region>:<meeting or date/body>:<item>
  cc TEXT NOT NULL,               -- 'de', 'ca', 'us' ...
  region TEXT NOT NULL,           -- the region's code ('BY', 'on', 'CA', 'cat')
  region_name TEXT,               -- 'Bayern', 'Ontario', 'California'
  body TEXT NOT NULL,             -- 'Plenum' / the chamber / the committee's name
  dated TEXT NOT NULL,            -- YYYY-MM-DD
  item_time TEXT, item_order INTEGER,
  meeting_id TEXT,                -- the source's id for the sitting/meeting
  business TEXT NOT NULL,         -- the item's own words
  detail TEXT, item_type TEXT,    -- src/regional_agenda.item_type
  reference TEXT,                 -- a printed document/bill number, when one
  url TEXT, source TEXT,          -- the route ('parlis-tagesordnung', 'order-paper')
  lang TEXT,                      -- the taxonomy language the text was read in
  areas TEXT, matched_terms TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS regional_agenda_dated ON regional_agenda (cc, dated);
CREATE INDEX IF NOT EXISTS regional_agenda_region ON regional_agenda (cc, region, dated);
CREATE TABLE IF NOT EXISTS regional_agenda_runs (
  cc TEXT NOT NULL, region TEXT NOT NULL, run_date TEXT NOT NULL,
  status TEXT NOT NULL,           -- read | gap | no-route | blocked | skipped
  items INTEGER, on_ground INTEGER,
  horizon TEXT,                   -- the latest dated item read
  note TEXT,                      -- the route, or why there is none
  PRIMARY KEY (cc, region, run_date)
);
-- One row per Hansard sitting already fetched, so a re-run costs nothing --
-- the same job ni_store.dates_present does for rosters.
-- Profiles for devolved members, added 2026-08-29. Westminster members have
-- had contact details, posts and seat history since the profile work in
-- August; MSs, MSPs and MLAs had a name, a party and nothing else, so a
-- devolved page could not have shown who anyone is.
--
-- One table for all three nations, keyed by nation + the id that nation
-- uses, because the shapes agree even though the sources do not: NI gives
-- contact and roles from members.asmx, Scotland gives roles and seats from
-- data.parliament.scot. Wales publishes neither and is absent by fact, not
-- by omission.
-- Scored Holyrood votes, from config/holyrood_votes.yaml via
-- tools/sp_score.py. Created HERE and not by the tool: sp_score.py made it
-- with CREATE TABLE IF NOT EXISTS, so it existed only where that tool had
-- run -- which was my laptop. The next deploy pulled the CI store, which
-- had never heard of it, and published that back over the top. The rows
-- were written, reported, and gone within the hour.
--
-- verdict is NULL until the division is signed off, the same rule the
-- Westminster builder applies to `good`.
CREATE TABLE IF NOT EXISTS sp_scored (
  division_key TEXT NOT NULL,
  person_id TEXT NOT NULL,
  vote TEXT NOT NULL,             -- Yes | No | Abstain | Not Voted
  verdict TEXT,                   -- good | bad | NULL when unsigned
  PRIMARY KEY (division_key, person_id)
);
CREATE TABLE IF NOT EXISTS dv_contact (
  nation TEXT NOT NULL,           -- 'ni' | 'scotland' | 'wales'
  person_id TEXT NOT NULL,
  kind TEXT NOT NULL,             -- 'email' | 'phone' | 'address' | 'website'
  value TEXT NOT NULL,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  PRIMARY KEY (nation, person_id, kind, value)
);
CREATE TABLE IF NOT EXISTS dv_post (
  nation TEXT NOT NULL,
  person_id TEXT NOT NULL,
  kind TEXT NOT NULL,             -- 'committee' | 'government' | 'party' | 'other'
  name TEXT NOT NULL,
  started TEXT, ended TEXT,       -- ended NULL = still held
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  PRIMARY KEY (nation, person_id, kind, name, started)
);
-- Westminster written questions on our issues still awaiting an answer
-- (tools/pull_pq_awaiting.py, 24 October 2026): a snapshot of what waits now.
CREATE TABLE IF NOT EXISTS pq_awaiting (
  id TEXT PRIMARY KEY,
  uin TEXT, house TEXT, heading TEXT, question_text TEXT,
  member_id INTEGER, member TEXT, party TEXT,
  department TEXT, tabled TEXT, due TEXT, areas TEXT, url TEXT,
  seen TEXT NOT NULL
);
-- Westminster select committees' calls for evidence on our issues
-- (tools/pull_calls_for_evidence.py, 26 October 2026, the Committees API).
-- A call no longer listed keeps its row; last_seen then trails the run.
CREATE TABLE IF NOT EXISTS committee_calls (
  id INTEGER PRIMARY KEY,         -- CommitteeBusiness id
  title TEXT, business_type TEXT,
  committees TEXT, house TEXT,    -- '; '-joined
  opened TEXT, closes TEXT,       -- closes NULL = no end date given
  scope TEXT, areas TEXT, matched_terms TEXT, tier INTEGER, url TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- Elections to come (tools/pull_elections.py, 26 October 2026): Democracy
-- Club's Every Election API, ballots and organisation groups with a future
-- poll date. A snapshot: replaced on each run.
CREATE TABLE IF NOT EXISTS upcoming_elections (
  election_id TEXT PRIMARY KEY,   -- 'local.reading.caversham-heights.by.2026-11-26'
  poll_date TEXT NOT NULL,
  kind TEXT,                      -- 'local' | 'parl' | 'sp' | 'senedd' | 'nia' | 'mayor' | 'pcc' | 'gla' ...
  level TEXT,                     -- 'ballot' | 'organisation'
  title TEXT, organisation TEXT, org_slug TEXT, org_type TEXT,
  division TEXT, division_code TEXT,                -- an ONS ward (gss:) where given
  seats INTEGER, seats_total INTEGER,
  by_election INTEGER, cancelled INTEGER, reason TEXT,
  url TEXT, seen TEXT NOT NULL
);
-- Council by-elections from Open Council Data UK (tools/pull_elections.py, 26
-- October 2026; CC BY-SA 4.0): its archive of results (from and to party) and
-- its list of vacancies to come (defending party; poll_date NULL until set).
CREATE TABLE IF NOT EXISTS council_byelections (
  status TEXT NOT NULL,           -- 'result' | 'upcoming'
  poll_date TEXT,                 -- ISO; NULL for a vacancy with no date yet
  council TEXT NOT NULL, ward TEXT NOT NULL,
  defending TEXT,                 -- the party that held the seat ('From')
  winner TEXT,                    -- 'To'; NULL until the result
  result TEXT,                    -- 'gain' | 'hold'; NULL until the result
  control TEXT,                   -- the council's control, as Open Council Data gives it (upcoming only)
  url TEXT, seen TEXT NOT NULL
);
-- Councils with scheduled elections (Open Council Data UK's elections page,
-- tools/pull_elections.py, 26 October 2026): seats ending that year, cycle and
-- its notes (new authorities, paused elections, re-warding). model 'Mayor' is a
-- single-authority mayor the page names; council '' with model 'Note' is the
-- page's own note above its table.
CREATE TABLE IF NOT EXISTS council_elections_due (
  year INTEGER NOT NULL, council TEXT NOT NULL,
  model TEXT NOT NULL DEFAULT '', -- 'District', 'Unitary', ... | 'Mayor' | 'Note'
  cycle TEXT, seats_up INTEGER, total INTEGER, control TEXT, note TEXT,
  url TEXT, seen TEXT NOT NULL,
  PRIMARY KEY (year, council, model)
);
-- Commons early day motions on our issues over the current session, and who
-- signed them (tools/pull_edms.py, 26 October 2026): the Oral Questions and
-- Motions API's list and detail. signatures counts live (unwithdrawn) names.
CREATE TABLE IF NOT EXISTS edms (
  id INTEGER PRIMARY KEY,         -- the API's EDM id (edm.parliament.uk/early-day-motion/<id>)
  uin TEXT, title TEXT, motion_text TEXT,
  status TEXT,                    -- 'Published' | 'Withdrawn'
  status_date TEXT, date_tabled TEXT,
  member_id INTEGER, sponsor TEXT, party TEXT, seat TEXT,
  signatures INTEGER,
  prayer_si TEXT,                 -- the negative SI prayed against, NULL if not a prayer
  amendment_to INTEGER,           -- the motion an amendment amends, NULL for a motion
  areas TEXT, matched_terms TEXT, -- json lists from src/filter.py
  tier INTEGER,                   -- src/filter.py: 1 a tier-1 term, 2 tier 2 or the watchlist only
  url TEXT, session_start TEXT,
  seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS edm_signatories (
  edm_id INTEGER NOT NULL,
  member_id INTEGER NOT NULL,
  name TEXT, party TEXT, seat TEXT,
  sponsoring_order INTEGER,       -- 1 = primary sponsor, 2-6 the other sponsors
  signed TEXT,                    -- CreatedWhen, YYYY-MM-DDTHH:MM:SS
  withdrawn INTEGER DEFAULT 0, withdrawn_date TEXT,
  PRIMARY KEY (edm_id, member_id)
);
-- UK Government departments, ministerial posts and responsibilities
-- (tools/pull_ministers.py, 26 October 2026) for the ministers page:
-- departments and posts from the Members API (one row per post holder;
-- gone_seen = the first pull that no longer listed them), responsibilities
-- from GOV.UK's Content API (OGL), and who answered each of our written
-- questions from the Written Questions API.
CREATE TABLE IF NOT EXISTS gov_departments (
  id INTEGER PRIMARY KEY,         -- the Members API's department id
  name TEXT NOT NULL, url TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS gov_posts (
  post_id INTEGER NOT NULL, department_id INTEGER NOT NULL,
  post TEXT NOT NULL, hansard_name TEXT,
  member_id INTEGER NOT NULL, member TEXT, party TEXT, house TEXT,
  started TEXT, ended TEXT, paid INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL, gone_seen TEXT,
  PRIMARY KEY (post_id, department_id, member_id, started)
);
CREATE TABLE IF NOT EXISTS gov_responsibilities (
  department TEXT NOT NULL,       -- GOV.UK's organisation title
  person TEXT NOT NULL,           -- as GOV.UK names them
  member_id INTEGER,              -- matched by name to a gov_posts holder, else NULL
  role TEXT NOT NULL, role_url TEXT NOT NULL,
  body TEXT,                      -- the role page's responsibilities, plain text
  started TEXT,
  seen TEXT NOT NULL,
  PRIMARY KEY (department, role_url, person)
);
CREATE TABLE IF NOT EXISTS pq_answerer (
  item_id TEXT PRIMARY KEY,       -- items.id, 'pq:<id>'
  answering_member_id INTEGER, answering_member TEXT,
  answering_party TEXT, answering_house TEXT,
  answering_body_id INTEGER, answering_body TEXT,
  date_answered TEXT,
  seen TEXT NOT NULL
);
-- The Bills section (src/bills_page.py, 26 October 2026). Each Westminster bill
-- on the bills board as the Bills API holds it (tools/pull_bill_stages.py):
-- its type, sponsors and current stage, and every stage with its sitting dates
-- (id is the API's bill-stage id, the stage_id bill_amendments carries).
CREATE TABLE IF NOT EXISTS uk_bill_details (
  bill_id INTEGER PRIMARY KEY,
  short_title TEXT, long_title TEXT, bill_type TEXT,
  sponsors TEXT,                  -- json [{name, member_id, party, house, organisation}]
  originating_house TEXT, current_house TEXT,
  current_stage TEXT, current_stage_id INTEGER,
  is_act INTEGER, is_defeated INTEGER, withdrawn TEXT,
  session_ids TEXT, last_update TEXT,
  seen TEXT NOT NULL
);
-- Commons divisions on each board bill (tools/pull_bill_stages.py, 27 October
-- 2026, the Commons Votes API): the Bills API can leave an amendment voted down
-- on division as "NoDecision" (Health Bill NC142 and NC143, 8 September 2026),
-- so the Bills section reads the outcome from the division itself.
CREATE TABLE IF NOT EXISTS uk_bill_divisions (
  division_id INTEGER PRIMARY KEY,
  bill_id INTEGER NOT NULL,
  date TEXT, title TEXT, ayes INTEGER, noes INTEGER, url TEXT,
  seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS uk_bill_stages (
  id INTEGER PRIMARY KEY,         -- the API's bill-stage id
  bill_id INTEGER NOT NULL,
  stage_type INTEGER, description TEXT, abbreviation TEXT, house TEXT,
  sort_order INTEGER, session_id INTEGER,
  sittings TEXT,                  -- json list of ISO dates
  seen TEXT NOT NULL
);
-- Statutory instruments laid in this Parliament on our issues, or made under an
-- Act on the bills board (tools/pull_sis.py, from the Statutory Instruments
-- API). deadline is the end of the objection (or approval/scrutiny) period as
-- Parliament's own procedure record dates it; NULL when it records none.
CREATE TABLE IF NOT EXISTS uk_sis (
  id TEXT PRIMARY KEY,            -- the API's instrument id
  name TEXT, procedure TEXT, paper TEXT,
  laid TEXT, made TEXT,
  acts TEXT,                      -- json list of enabling Act names
  bill_id INTEGER,                -- the bills-board bill that became the parent Act
  reason TEXT,                    -- taxonomy | act | both
  areas TEXT, matched TEXT,
  deadline TEXT, deadline_kind TEXT,
  status TEXT, in_force TEXT,
  text_link TEXT, url TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- Statements to Parliament on our issues since July 2024 (tools/pull_statements.py,
-- 26 October 2026): written ministerial statements (Written Statements API) and
-- oral statements and urgent questions (Hansard API), kept when the taxonomy
-- matches. id is the items table's own ('wms:<id>', 'oral:<ext id>').
CREATE TABLE IF NOT EXISTS statements (
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL,             -- 'written' | 'oral' | 'urgent'
  house TEXT,                     -- Commons | Lords
  made TEXT NOT NULL,             -- YYYY-MM-DD
  title TEXT NOT NULL,
  department TEXT,                -- answering body (written statements)
  minister TEXT,                  -- member role or name as the source gives it
  uin TEXT, url TEXT,
  excerpt TEXT,                   -- the passage that matched, or the opening
  areas TEXT, matched_terms TEXT, tier INTEGER,
  linked TEXT,                    -- json list of linked statement ids (the other House's copy)
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- UK Supreme Court cases (tools/pull_judgments.py, 26 October 2026): the
-- Court's own case pages (supremecourt.uk, Open Government Licence), reached
-- from its hearing list, future judgments and monthly permission-to-appeal
-- decisions. One row per case the collector has read, on our ground or not
-- (areas '[]'), so a decided case is not fetched again; the courts page shows
-- only those with areas. issue is the Court's own "Issue" text, verbatim.
-- LOOSE-MATCH VERDICTS (27 October 2026, Chris: "Opt for 4 and build this
-- across the monitoring stack"). The tables below match our issues on a
-- term in a title or passage, which lets in near misses (a "foster care"
-- motion about tax, a statement naming "abortion" in a list). The Mini's
-- session judge (tools/loose_judge.py through tools/session_judge.sh, on the
-- plan, never the API) scores each matched row once, 0-3, and the pages hide
-- a 0 by default. A table of its own, not columns on the source tables:
-- three of them are rewritten with INSERT OR REPLACE on every pull, which
-- would wipe a score kept beside the row.
CREATE TABLE IF NOT EXISTS loose_verdicts (
  item TEXT PRIMARY KEY,          -- '<table>:<key>', e.g. 'edms:66123', 'uksc_cases:UKSC/2025/0194'
  score INTEGER NOT NULL,         -- 0 = off our issues (hidden by default) .. 3 = campaign trigger
  why TEXT,                       -- the judge's one sentence
  judged_at TEXT NOT NULL
);
-- Court rulings in Scotland and Northern Ireland (tools/uk_courts.py,
-- 14 December 2026): every opinion the Scottish courts and the Judiciary NI
-- publish, read once; areas '[]' when off our ground, so nothing is fetched
-- twice. read: 'read' (text matched), 'title' (PDF unreadable, title only).
-- Since 22 December 2026 also Employment Tribunal and EAT decisions from
-- GOV.UK (tools/uk_tribunals.py): keys 'et:/employment-tribunal-decisions/..'
-- and 'eat:/employment-appeal-tribunal-decisions/..', ncn the case number,
-- jurisdiction england-and-wales or scotland. Areas through src/court_gate.py.
CREATE TABLE IF NOT EXISTS uk_court_rulings (
  key TEXT PRIMARY KEY,           -- 'sc:/media/.../2026csih55-....pdf', 'ni:2026-nica-54'
  jurisdiction TEXT NOT NULL,     -- scotland | northern-ireland | england-and-wales
  court TEXT, title TEXT, ncn TEXT, judges TEXT,
  decided TEXT,                   -- ISO date of the opinion
  url TEXT, pdf_url TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER, excerpt TEXT,
  read TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_uk_court_rulings_decided ON uk_court_rulings(jurisdiction, decided);
-- Find Case Law judgments read by the history back-fill (tools/fcl_backfill.py,
-- 22 December 2026, held until The National Archives' licence): one row per
-- judgment read, on our ground or not, so a re-run reads only what is new.
-- The judgments on our ground are stored in items (feed 'judgment').
CREATE TABLE IF NOT EXISTS fcl_read (
  key TEXT PRIMARY KEY,           -- the neutral citation without spaces, or the URL
  court TEXT, published TEXT, ours INTEGER, read_at TEXT
);

CREATE TABLE IF NOT EXISTS uksc_cases (
  case_id TEXT PRIMARY KEY,       -- 'UKSC/2025/0194'
  title TEXT, status TEXT,        -- the Court's own status: 'Awaiting judgment', 'Judgment given', ...
  area_of_law TEXT, issue TEXT,
  date_of_issue TEXT,
  pta_decision TEXT, pta_date TEXT, pta_reasons TEXT,
  hearing_start TEXT, hearing_end TEXT,
  judgment_due TEXT,              -- from the Court's future judgments page
  judgment_date TEXT, ncn TEXT,   -- '[2026] UKSC 18'
  appealed TEXT,                  -- the judgment appealed, as the Court cites it
  restrictions INTEGER DEFAULT 0, -- 1 when the page says reporting restrictions apply
  url TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT NOT NULL, seen TEXT NOT NULL
);
-- Westminster committee scrutiny on our issues (tools/pull_committees.py,
-- 26 October 2026): committee business of this Parliament (inquiries,
-- non-inquiry sessions, legislative scrutiny) from the Committees API, its
-- public evidence sessions and witnesses, and its publications. Every business
-- the API lists is a row (scope NULL until its detail is read, kept 1 when the
-- taxonomy matches its title and terms of reference); sessions, witnesses and
-- publications are kept for kept business only.
CREATE TABLE IF NOT EXISTS committee_business (
  id INTEGER PRIMARY KEY,         -- CommitteeBusiness id (committees.parliament.uk/work/<id>/)
  title TEXT NOT NULL, type TEXT,
  committee_id INTEGER, committee TEXT, house TEXT,   -- Commons | Lords | Joint
  open_date TEXT, close_date TEXT,                     -- close_date NULL = still open
  scope TEXT,                     -- terms of reference as plain text, the source's own
  evidence_periods TEXT,          -- json [{start, end, type, open}] written submission periods
  areas TEXT, matched_terms TEXT, tier INTEGER,
  kept INTEGER NOT NULL DEFAULT 0,
  detail_read TEXT,               -- date the scope was read; NULL = title only so far
  fetched TEXT,                   -- date sessions and publications were last read
  url TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS committee_sessions (
  activity_id INTEGER PRIMARY KEY,
  business_id INTEGER NOT NULL,
  event_id INTEGER, start TEXT, end TEXT, location TEXT,
  activity_type TEXT,             -- 'Oral evidence' | 'Debate' ...
  event_type TEXT,
  transcript_url TEXT             -- the oral evidence transcript, once published
);
CREATE INDEX IF NOT EXISTS committee_sessions_business ON committee_sessions (business_id);
CREATE TABLE IF NOT EXISTS committee_witnesses (
  activity_id INTEGER NOT NULL,
  position INTEGER NOT NULL,
  name TEXT NOT NULL,
  organisations TEXT,             -- json [{name, role}]
  member_id INTEGER,              -- MNIS id when the witness is an MP or peer
  member_house TEXT,              -- Commons | Lords
  PRIMARY KEY (activity_id, position)
);
CREATE TABLE IF NOT EXISTS committee_publications (
  id INTEGER PRIMARY KEY,
  business_id INTEGER NOT NULL,
  type TEXT, description TEXT, published TEXT,
  response_to INTEGER, responding_department TEXT,
  url TEXT
);
CREATE INDEX IF NOT EXISTS committee_publications_business ON committee_publications (business_id);
-- Written evidence to inquiries on our issues (G3, Chris 22 November 2026):
-- who submitted it, from the Committees API's /WrittenEvidence for kept
-- business (tools/pull_committees.py). organisations: json [names].
CREATE TABLE IF NOT EXISTS committee_written_evidence (
  id INTEGER PRIMARY KEY,
  business_id INTEGER NOT NULL,
  reference TEXT, published TEXT,
  witnesses TEXT,                 -- json [names]
  organisations TEXT,             -- json [names]
  url TEXT
);
CREATE INDEX IF NOT EXISTS committee_written_evidence_business ON committee_written_evidence (business_id);
-- Ministers' meetings with groups on our issues (G2, 22 November 2026):
-- tools/ministers_meetings.py from each department's quarterly GOV.UK
-- transparency release. Only meetings naming a group on our issues
-- (src/issue_orgs) or with a purpose on our ground are kept.
CREATE TABLE IF NOT EXISTS ministerial_meetings (
  doc_path TEXT NOT NULL, n INTEGER NOT NULL,
  department TEXT, minister TEXT, date TEXT,
  organisation TEXT, purpose TEXT,
  groups TEXT,                    -- json [[name, 'ours'|'other']]
  areas TEXT,                     -- json [issue area ids]
  url TEXT, first_seen TEXT,
  PRIMARY KEY (doc_path, n)
);
CREATE TABLE IF NOT EXISTS ministerial_meeting_docs (
  path TEXT PRIMARY KEY, title TEXT, department TEXT, published TEXT,
  files TEXT, read_on TEXT, rows INTEGER
);
CREATE TABLE IF NOT EXISTS ministerial_meeting_seen (
  key TEXT PRIMARY KEY, first_seen TEXT
);
-- Electoral Commission donations to regulated donees FROM groups on our
-- issues (G4, 22 November 2026): tools/pull_ec_donations.py. member_id is
-- the members row the donee's name matches once, else NULL.
CREATE TABLE IF NOT EXISTS ec_donations (
  ec_ref TEXT PRIMARY KEY,
  donee TEXT, donee_type TEXT, member_id INTEGER,
  donor TEXT, org TEXT, side TEXT,
  value REAL, accepted TEXT, nature TEXT, url TEXT, seen TEXT
);
-- Westminster general election results by seat (tools/pull_seat_results.py,
-- 25 October 2026): Parliament's results site for 2010 onwards (with its
-- notional results on new boundaries), and each current seat's Wikipedia
-- article for earlier elections. One row per candidate. seat is the name as
-- the source gives it; current is the 2024 seat (ONS code) it is history for.
CREATE TABLE IF NOT EXISTS seat_results (
  current TEXT NOT NULL,          -- 2024 seat code, e.g. E14001105
  election TEXT NOT NULL,         -- '2024', 'Oct 1974', '2019 notional'
  poll_date TEXT,
  seat TEXT,                      -- the seat's name at that election
  candidate TEXT NOT NULL,
  party TEXT,
  votes INTEGER, share REAL, change REAL,
  position INTEGER,
  elected INTEGER,                -- 1 for each winner (two-member boroughs elected two)
  electorate INTEGER, turnout INTEGER, majority INTEGER,
  source TEXT NOT NULL,           -- 'parliament' | 'wikipedia'
  url TEXT,
  PRIMARY KEY (current, election, position)   -- two "Greg Smith"s stood in Mid Bucks in 2024
);
-- Each seat's Wikipedia infobox facts (tools/pull_seat_results.py, 25 October
-- 2026): when it was created, from which seats, its type, county and towns.
CREATE TABLE IF NOT EXISTS seat_info (
  current TEXT PRIMARY KEY,       -- 2024 seat code
  created TEXT, abolished TEXT, type TEXT, previous TEXT, county TEXT, towns TEXT, members TEXT,
  url TEXT
);
-- Councils (tools/pull_councils.py, 25 October 2026): Open Council Data UK's
-- compositions and councillors (public domain CSVs), ONS ward lookups, and each
-- council's latest election results from Wikipedia (CC BY-SA, URL per row).
CREATE TABLE IF NOT EXISTS council (
  code TEXT PRIMARY KEY,          -- ONS code: E06/E07/E08/E09 district or unitary, E10 county, S12, W06, N09
  name TEXT NOT NULL, year INTEGER, total INTEGER,
  seats TEXT,                     -- JSON {con, lab, ld, green, ukip, ref, pc, snp, other}
  control TEXT,                   -- as Open Council Data gives it: 'LAB', 'NOC', 'SNP plurality'
  next_election TEXT, last_election TEXT, wiki_url TEXT
);
CREATE TABLE IF NOT EXISTS council_history (
  code TEXT NOT NULL, name TEXT, year INTEGER NOT NULL, total INTEGER, seats TEXT, control TEXT,
  PRIMARY KEY (code, year)
);
CREATE TABLE IF NOT EXISTS councillors (
  council_code TEXT NOT NULL, ward TEXT, ward_code TEXT,   -- ward_code: an ONS ward or county division
  name TEXT NOT NULL, party TEXT, next_election TEXT
);
CREATE TABLE IF NOT EXISTS council_wards (
  ward_code TEXT PRIMARY KEY, ward TEXT, lad_code TEXT, pcon_code TEXT, ctyua_code TEXT,
  ced_code TEXT, ced TEXT          -- the county division holding the ward, in two-tier England
);
CREATE TABLE IF NOT EXISTS local_results (
  council_code TEXT NOT NULL, election TEXT NOT NULL, ward TEXT NOT NULL, position INTEGER NOT NULL,
  candidate TEXT, party TEXT, votes INTEGER, share REAL, elected INTEGER, url TEXT,
  PRIMARY KEY (council_code, election, ward, position)
);
-- Marshalled Lists of Amendments (13 December 2026): each amendment's own
-- wording, for a division whose Hansard printed only its number
-- (src/ingest/ni_marshalled.py; read offline by tools/ni_classify.py).
CREATE TABLE IF NOT EXISTS ni_marshalled (
  url TEXT NOT NULL,              -- the list page
  amendment_no INTEGER NOT NULL,
  bill TEXT,                      -- ni_marshalled.bill_key
  stage TEXT,                     -- consideration | further consideration
  sitting TEXT,                   -- the sitting the list was printed for
  text TEXT,
  captured_at TEXT NOT NULL,
  PRIMARY KEY (url, amendment_no)
);
CREATE TABLE IF NOT EXISTS ni_committees (
  committee_id TEXT PRIMARY KEY,  -- OrganisationId from organisations.asmx
  name TEXT NOT NULL,
  abbreviation TEXT,              -- 'HEA', 'EDU' -- how the Assembly refers to it
  kind TEXT NOT NULL,             -- Statutory | Standing | AdHoc | Other
  areas TEXT, matched_terms TEXT, -- taxonomy over the committee's NAME (remit, not subject)
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ni_sittings (
  dated TEXT PRIMARY KEY,
  components INTEGER,             -- a sudden drop is a signal, not noise
  divisions INTEGER,
  captured_at TEXT NOT NULL
);
-- One row per MLA per division: the same shape as mp_events for Westminster
-- divisions, so "how did this MLA vote on every X" is a single query.
-- `designation` is NI-specific and load-bearing: a cross-community vote needs
-- majorities in both, so a bare for/against tally misreads it.
CREATE TABLE IF NOT EXISTS ni_votes (
  doc_id TEXT NOT NULL,
  person_id TEXT NOT NULL,
  member TEXT,
  vote TEXT NOT NULL,             -- aye | no | abstain | (verbatim if unknown)
  designation TEXT,               -- Unionist | Nationalist | Other
  captured_at TEXT NOT NULL,
  PRIMARY KEY (doc_id, person_id)
) WITHOUT ROWID;
-- ============================= HOLYROOD ====================================
-- Scottish Parliament watching brief (2026-08-20). Same rules as ni_*: its own
-- tables, never `items`/`mp_events`, so it structurally cannot reach the Slack
-- digest. Unlike NI there is NO search API -- data.parliament.scot serves
-- whole-year dumps -- so every row of the fetched years is classified by the
-- taxonomy directly and NO sweep terms exist to go stale.
CREATE TABLE IF NOT EXISTS sp_items (
  id TEXT PRIMARY KEY,            -- 'sp-question:S6W-12345' | 'sp-motion:447623'
  kind TEXT NOT NULL,             -- question|motion
  reference TEXT,                 -- 'S6W-12345' event reference where present
  title TEXT,
  dated TEXT,                     -- SubmissionDateTime date part
  msp_id TEXT,                    -- PersonID; joins sp_members
  party TEXT,                     -- as carried ON THE ROW by the API itself
  areas TEXT,                     -- json list of OUR area numbers
  matched_terms TEXT,             -- json list, for taxonomy maintenance
  body TEXT,                      -- ItemText stored whole: the DB is the
                                  -- archive here, because the year dumps are
                                  -- not mirrored into data/raw (110MB of
                                  -- motions a week has no place in git; the
                                  -- API serves them canonically by year).
  answered TEXT,                  -- AnswerDate
  answer TEXT,                    -- AnswerText, stored ONLY for matched rows:
                                  -- classification runs on the QUESTION text,
                                  -- so unmatched rows keep enough to re-test
                                  -- a taxonomy change without carrying ~7MB a
                                  -- year of answers nobody will read.
  answered_by TEXT,               -- AnsweredByMSP id
  cross_party INTEGER,            -- CrossPartySupport flag on motions
  tier INTEGER,                   -- 1 = tier-1 match; 2 = tier-2 only. The
                                  -- monitor shows tier 1 and counts tier 2:
                                  -- Holyrood motion culture is congratulatory
                                  -- ("welcomes...", thousands a year), and the
                                  -- first pull filed a dental-charity
                                  -- fundraiser under assisted dying via the
                                  -- tier-2 term "hospice". Westminster gates
                                  -- tier 2 behind paid triage; the watching
                                  -- brief gates it behind this column.
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- All 416 people who have ever sat; IsCurrent marks the 129 sitting MSPs.
CREATE TABLE IF NOT EXISTS sp_members (
  person_id TEXT PRIMARY KEY,
  name TEXT, preferred_name TEXT, is_current INTEGER,
  party TEXT,                     -- current party, from the null-until range
  constituency TEXT,              -- Person.ConstituencyRegion off vote rows
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- Party membership AS DATE RANGES, straight from /api/memberparties -- unlike
-- NI, where party-as-at had to be reconstructed per date, Holyrood publishes
-- the ranges natively (ValidFromDate/ValidUntilDate, null until = current).
-- 976 rows total; a floor-crosser is two rows.
CREATE TABLE IF NOT EXISTS sp_affiliations (
  id TEXT PRIMARY KEY,            -- the API's own row ID
  person_id TEXT NOT NULL,
  party_id TEXT, party TEXT,
  valid_from TEXT, valid_until TEXT,   -- null valid_until = current
  captured_at TEXT NOT NULL
);
-- Holyrood divisions. Classification is an EXACT-KEY join: the reference
-- 'S7M-00469.5' is amendment 5 to motion S7M-00469, and BOTH are rows in the
-- motions dump with their own full text, already stored in sp_items. So a
-- division inherits areas from its own amendment's wording -- the thing NI
-- needed a Hansard parser for arrives here as a foreign key.
CREATE TABLE IF NOT EXISTS sp_divisions (
  key TEXT PRIMARY KEY,           -- 'm<MotionAgendaItemID>' or
                                  -- 'b<BackupAgendaItemID>': two Detail
                                  -- schemas coexist in the dump and 11 of 151
                                  -- divisions in 2026 carry only the second.
  reference TEXT,                 -- 'S7M-00469.5'
  title TEXT, dated TEXT, session TEXT,
  vote_for INTEGER, vote_against INTEGER, result TEXT,
  abstentions INTEGER,
  amendment_no TEXT,              -- bill amendments only, from the OR
  source TEXT,                    -- 'votesmotion' (per-MSP votes held) or
                                  -- 'official-report' (a bill amendment: its
                                  -- roll is read from the OR's printed names
                                  -- since 13 Dec 2026; see roll_status)
  roll_status TEXT,               -- OR rows: exact | yesno | short (names
                                  -- held) | mismatch | none | duplicate (a
                                  -- votesmotion division holds the votes)
  item_id TEXT,                   -- sp_items id of the amendment/motion voted
  areas TEXT, matched_terms TEXT, tier INTEGER,   -- from that item's wording
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sp_votes (
  division_key TEXT NOT NULL,
  person_id TEXT NOT NULL,
  vote TEXT,                      -- Yes | No | Abstain | Not Voted: every MSP
                                  -- appears, so absence is data, not a gap
  party TEXT,                     -- stamped on the vote row by the API itself
  shares_party TEXT,              -- the API's own whip-agreement flag
  PRIMARY KEY (division_key, person_id)
) WITHOUT ROWID;
-- Holyrood speech ledger: Official Report contributions that match the
-- taxonomy, passage-filtered like the Westminster ledger. Speeches are
-- ACTIVITY evidence in the SP 5CA -- there is no Claude stance scoring in a
-- watching brief, so a speech never places anyone; it shows engagement and
-- gives the campaigner a dated, quotable excerpt.
CREATE TABLE IF NOT EXISTS sp_events (
  key TEXT PRIMARY KEY,           -- 'orc<ContributionID>'
  person_id TEXT NOT NULL,
  dated TEXT, heading TEXT,
  areas TEXT, matched_terms TEXT,
  excerpt TEXT,                   -- the strongest-matching passage
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- Holyrood bills: identity from /api/bills, latest stage joined from
-- /api/BillStages. first_seen is the NEW-BILL flag: a bill absent last run
-- and present now is surfaced by the pull and the monitor.
CREATE TABLE IF NOT EXISTS sp_bills (
  bill_id TEXT PRIMARY KEY,
  reference TEXT, name TEXT, person_id TEXT,
  latest_stage TEXT, latest_stage_date TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- Co-signatories of Holyrood motions, fetched per-id for tier-1 matched
-- motions only (the full-dump endpoint cannot be served; see holyrood.py).
CREATE TABLE IF NOT EXISTS sp_supports (
  motion_uid TEXT NOT NULL,       -- sp_items UniqueID (the sp-motion: suffix)
  person_id TEXT NOT NULL,
  lodged TEXT,
  fetched_at TEXT NOT NULL,
  PRIMARY KEY (motion_uid, person_id)
);
-- ============================== SENEDD =====================================
-- Welsh Parliament watching brief, phase 1 (2026-08-21): written questions by
-- ID-walking record.senedd.wales (no data API exists; docs/api-notes.md).
-- Same rules as ni_*/sp_*: own tables, never items/mp_events, off Slack.
CREATE TABLE IF NOT EXISTS sd_items (
  id TEXT PRIMARY KEY,            -- 'sd-question:100032'
  kind TEXT NOT NULL,             -- question (phase 1)
  reference TEXT,                 -- 'WQ100032'
  member_name TEXT,               -- from the page; NO PARTY in phase 1 --
  constituency TEXT,              -- the party source (ModernGov) rejects our
                                  -- honest User-Agent, and spoofing a browser
                                  -- is a decision, not a default
  dated TEXT, welsh INTEGER,      -- tabled date; tabled-in-Welsh marker
  body TEXT,                      -- question text, stored whole (the archive)
  answered TEXT, answered_by TEXT,
  answer TEXT,                    -- kept only for matched rows (the sp rule)
  areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- ============================ LONDON ASSEMBLY ===============================
-- London Assembly (13 December 2026, the UK gaps thread): its own tables, as
-- the devolved ones, so nothing here can reach the Slack digest. Read from
-- the Assembly's Modern.gov minutes and written-answer reports
-- (src/ingest/london_assembly.py, tools/la_pull.py). Members are keyed by
-- name: the sources print names only, and la_members holds the sitting 25.
CREATE TABLE IF NOT EXISTS la_members (
  name TEXT PRIMARY KEY,          -- honours and 'AM' dropped (norm_name)
  party TEXT, seat TEXT, role TEXT,
  sitting INTEGER,                -- 1 on the current index, 0 once off it
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS la_items (
  id TEXT PRIMARY KEY,            -- 'la-question:2026/3547'
  kind TEXT NOT NULL,             -- question (to the Mayor)
  reference TEXT,                 -- '2026/3547'
  title TEXT,
  member_name TEXT,               -- the asking Member, as printed (normalised)
  dated TEXT,                     -- the Mayor's Question Time it was put to
  meeting_id INTEGER,
  body TEXT,                      -- the question, whole
  answer TEXT,                    -- kept only for rows on our ground
  areas TEXT, matched_terms TEXT, tier INTEGER,
  url TEXT,                       -- the written-answer report it came from
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS la_divisions (
  id TEXT PRIMARY KEY,            -- 'la-div:8042:7.21' (meeting id, minute)
  meeting_id INTEGER NOT NULL,
  dated TEXT,
  para TEXT,
  on_amendment INTEGER,
  result TEXT,                    -- carried | not carried | unanimous
  for_n INTEGER, against_n INTEGER, abstain_n INTEGER,
  recorded INTEGER,               -- 1 = named recorded vote (Standing Order 2.7)
  names_status TEXT,              -- none | exact | yesno | mismatch
  proposer TEXT,
  motion TEXT,                    -- the quoted text voted on, whole
  areas TEXT, matched_terms TEXT, tier INTEGER,
  url TEXT,                       -- the printed minutes
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS la_votes (
  division_id TEXT NOT NULL,
  member_name TEXT NOT NULL,
  vote TEXT NOT NULL,             -- for | against | abstain
  captured_at TEXT NOT NULL,
  PRIMARY KEY (division_id, member_name)
) WITHOUT ROWID;
-- UK council meetings (22 December 2026, Chris: "Build cities and councils
-- for the UK only for now"; tools/uk_councils_pull.py, src/ingest/uk_councils.py).
-- One row per meeting read, so a meeting is read once its minutes are out and
-- not again; and one row per passage of a minute on our ground, which the
-- James Bot top-three alerts read (one sitting = council + meeting_id). Never
-- items/mp_events: nothing here reaches the Monday digest.
CREATE TABLE IF NOT EXISTS uk_council_meetings (
  council TEXT NOT NULL,          -- GOV.UK slug, config/uk_councils.yaml
  meeting_id INTEGER NOT NULL,    -- the council's Modern.gov meeting id
  committee_id INTEGER, committee TEXT,
  dated TEXT,
  webcast INTEGER DEFAULT 0,
  minutes_published INTEGER DEFAULT 0,
  items INTEGER, moments INTEGER,
  url TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  PRIMARY KEY (council, meeting_id)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS uk_council_moments (
  moment_id TEXT PRIMARY KEY,     -- 'ukc:<council>:<meeting>:<item>:<passage hash>'
  council TEXT NOT NULL, council_name TEXT,
  body TEXT,                      -- the committee, or 'Council' for full council
  meeting_id INTEGER NOT NULL, meeting_date TEXT,
  item_title TEXT,
  source_kind TEXT NOT NULL,      -- minutes | transcript | video_captions
  source_url TEXT,
  speaker TEXT, party TEXT, role TEXT,
  quote TEXT NOT NULL,            -- verbatim, at most ~400 characters
  areas TEXT, matched_terms TEXT, -- JSON lists, as the speech tables
  video_url TEXT, start_seconds INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_uk_council_moments_sitting ON uk_council_moments(council, meeting_id);
-- Each council meeting's recording, as tools/uk_councils_video.py found it
-- (22 December 2026): one row per meeting looked at, kind 'none' when no
-- recording was found, so a meeting is looked at once.
CREATE TABLE IF NOT EXISTS uk_council_videos (
  council TEXT NOT NULL,
  meeting_id INTEGER NOT NULL,
  kind TEXT NOT NULL,             -- youtube | vimeo | public-i | link | none
  url TEXT NOT NULL,              -- '' for none
  video_id TEXT,                  -- the YouTube id
  caption_words INTEGER,          -- automatic caption words read (0: none)
  note TEXT,
  read_at TEXT NOT NULL,
  PRIMARY KEY (council, meeting_id, url)
) WITHOUT ROWID;
-- Members' words on our ground from the published transcripts of Plenary and
-- Mayor's Question Time (16 December 2026, tools/la_pull.py): one row per
-- turn that passage-matches the taxonomy.
CREATE TABLE IF NOT EXISTS la_speeches (
  id TEXT PRIMARY KEY,            -- 'la-speech:s108086-12' (document id, turn)
  meeting_id INTEGER,             -- the meeting whose papers carried the transcript
  dated TEXT,                     -- the meeting the transcript records
  member_name TEXT NOT NULL,      -- normalised, as la_members
  heading TEXT,
  areas TEXT, matched_terms TEXT, excerpt TEXT, url TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- Senedd roster from mySociety parlparse (the honest party source: the
-- Senedd's own party pages sit behind a WAF that rejects our User-Agent, and
-- parlparse is maintained, public and needs no games -- 96 members stamped
-- from the May 2026 expansion election).
CREATE TABLE IF NOT EXISTS sd_members (
  person_id TEXT PRIMARY KEY,     -- parlparse person id
  name TEXT, party TEXT, post TEXT,
  start_date TEXT, end_date TEXT, -- null end = sitting
  captured_at TEXT NOT NULL
);
-- Every name a member is known by, so a vote cast under one of them
-- reaches the right person. parlparse records "Main" and "Alternate"
-- names, and peers carry their surname in `lordname` rather than
-- `family_name` -- which is why the First Minister sat in the roster as
-- "Mair Eluned" and matched nothing. Populated by tools/sd_members.py;
-- read by src/devolved.py. The chamber column is there because Wales is
-- simply the first chamber that has to join votes BY NAME.
-- A HEARTBEAT PER PIPELINE. Westminster's tables carry no captured_at,
-- so nothing in the store could answer "did the Sunday pull run?" -- and
-- on 2026-09-03 nothing answered "did the UPR harvest survive?" either.
-- Written by tools/db_state.py --push, which every workflow ends with, so
-- one row per workflow records the last time that pipeline successfully
-- published. Read by tools/coverage.py.
CREATE TABLE IF NOT EXISTS sweep_log (
  source TEXT NOT NULL,           -- 'hansard-speeches' today; one row per source per day
  day TEXT NOT NULL,              -- the sitting day swept, ISO
  house TEXT NOT NULL,            -- 'Commons' | 'Lords'
  sat INTEGER NOT NULL,           -- 1 the House sat, 0 it did not (recorded so a
                                  -- recess day is never re-checked)
  swept_at TEXT NOT NULL,
  found INTEGER DEFAULT 0,        -- ledger rows written
  gaps TEXT,                      -- terms the API refused, so a gap is visible
  PRIMARY KEY (source, day, house)
);
CREATE TABLE IF NOT EXISTS source_runs (
  source TEXT PRIMARY KEY,        -- workflow name, or 'local'
  last_run TEXT NOT NULL,         -- ISO date of the last successful push
  run_id TEXT,
  note TEXT
);
CREATE TABLE IF NOT EXISTS member_aliases (
  chamber TEXT NOT NULL,          -- 'wales' today
  person_id TEXT NOT NULL,
  name TEXT NOT NULL,
  kind TEXT,                      -- Main | Alternate | lordname
  captured_at TEXT,
  PRIMARY KEY (chamber, person_id, name)
);
-- Senedd plenary divisions from the undocumented XMLExport (found via
-- mySociety's scraper; docs/api-notes.md). Per-member votes, full chamber.
CREATE TABLE IF NOT EXISTS sd_divisions (
  key TEXT PRIMARY KEY,           -- the export's Contribution_ID
  meeting_id INTEGER, dated TEXT,
  title TEXT,                     -- Vote_Name_English: what was voted on
  total_for INTEGER, total_against INTEGER, total_abstain INTEGER,
  result TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,  -- taxonomy over the title
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sd_votes (
  division_key TEXT NOT NULL,
  member_id TEXT NOT NULL,        -- the Record's own member id
  member_name TEXT,
  result TEXT,                    -- For | Against | Abstain
  PRIMARY KEY (division_key, member_id)
) WITHOUT ROWID;
-- Senedd speech ledger: attributed plenary contributions matching the
-- taxonomy, passage-filtered. Activity evidence only -- the watching-brief
-- rule: no stance scoring, a speech never places, it gives a dated quotable
-- excerpt.
CREATE TABLE IF NOT EXISTS sd_events (
  key TEXT PRIMARY KEY,           -- 'sdc<Contribution_ID>'
  member_id TEXT NOT NULL, member_name TEXT,
  dated TEXT, heading TEXT,
  areas TEXT, matched_terms TEXT,
  excerpt TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- Senedd bill register: iids from the legislation pages plus any tracking
-- page surfacing in mgWhatsNew (new-bill discovery); stage parsed from the
-- tracking page's PROSE (the scotland.py pattern -- no status field exists).
CREATE TABLE IF NOT EXISTS sd_bills (
  iid INTEGER PRIMARY KEY,        -- ModernGov issue id
  title TEXT,
  latest_stage TEXT,              -- 'Stage 3' | 'Royal Assent' | 'Withdrawn or rejected' | 'Introduced'
  stage_date TEXT,                -- only Royal Assent carries a parseable date
  areas TEXT, matched_terms TEXT, -- taxonomy over the title
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sp_committees (
  committee_id TEXT PRIMARY KEY,  -- data.parliament.scot Committees.ID
  name TEXT NOT NULL,
  short_name TEXT,
  valid_from TEXT, valid_until TEXT,  -- NULL until = still sitting; the API
                                      -- returns all 169 committees ever, and
                                      -- only 16 are live in this session
  areas TEXT, matched_terms TEXT, -- taxonomy over the NAME (remit, not subject)
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sd_committees (
  committee_id TEXT PRIMARY KEY,  -- ModernGov committee id (Plenary is 908)
  name TEXT NOT NULL,
  next_meeting TEXT,              -- ISO date from the detail page's prose; NULL = none announced
  next_meeting_id TEXT,           -- ModernGov MId for that sitting's agenda page
  areas TEXT, matched_terms TEXT, -- taxonomy over the committee's NAME (remit, not subject)
  meetings_seen INTEGER DEFAULT 0,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dg_consultations (
  key TEXT PRIMARY KEY,           -- '<nation>:<url path>'
  nation TEXT NOT NULL,           -- 'scotland' | 'wales' | 'ni'
  title TEXT, url TEXT,
  summary TEXT,                   -- listing summary (Citizen Space) or topics (gov.wales)
  opened TEXT, closes TEXT,       -- ISO dates from the detail page; NULL = not parsed
  areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eu_consultations (
  key TEXT PRIMARY KEY,           -- HYS numeric initiative id, as text
  reference TEXT,                 -- Commission reference (Ares/COM/PLAN...)
  title TEXT, url TEXT,           -- EN short title; public Have-your-say page
  summary TEXT,                   -- dossierSummary from the detail endpoint
  act_type TEXT,                  -- foreseenActType (REG, DIR, REG_DEL...)
  topics TEXT,                    -- JSON list of HYS topic labels
  stage TEXT,                     -- frontEndStage of the OPEN window
  opened TEXT, closes TEXT,       -- ISO dates of the current feedback window
  areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eu_pqs (
  identifier TEXT PRIMARY KEY,    -- 'E-10-2026-000002'
  date TEXT, title TEXT, asker TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eu_judgments (
  item_id TEXT PRIMARY KEY,       -- HUDOC itemid
  case_name TEXT, doc_type TEXT, app_no TEXT,
  conclusion TEXT, date TEXT, respondent TEXT, url TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eu_ecis (
  reg_num TEXT PRIMARY KEY,       -- 'ECI(2026)000004'
  title TEXT, status TEXT,        -- ONGOING / VERIFICATION / ANSWERED
  supporters INTEGER, prev_supporters INTEGER,
  support_link TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  -- The register's details record (20 October 2026, tools/eu_eci.py), for
  -- an ONGOING initiative on our ground: when collection opened and its
  -- deadline, ISO dates. NULL when not read.
  collection_start TEXT, deadline TEXT
);
CREATE TABLE IF NOT EXISTS eu_cmte_meetings (
  uid TEXT PRIMARY KEY,           -- eMeeting event uid
  committee TEXT, reference TEXT, -- 'LIBE', 'LIBE(2026)0902_1'
  date TEXT, title TEXT, venue TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- The committees' agenda points (20 October 2026, src/eu_cmte_agenda.py):
-- eMeeting's OJ/oj route, one row per point of a meeting.
CREATE TABLE IF NOT EXISTS eu_cmte_agenda (
  meeting_ref TEXT NOT NULL,      -- 'LIBE(2026)1019_1', 'CJ03(2026)1019_1'
  item_key TEXT NOT NULL,         -- eMeeting's item uid
  item_no TEXT, committee TEXT, joint_organs TEXT,
  date TEXT, time TEXT, title TEXT,
  procedure_ref TEXT,             -- OEIL '2026/0191(NLE)'
  procedure_type TEXT, rapporteurs TEXT, vote INTEGER, deadlines TEXT,
  heading TEXT, kind TEXT,        -- 'item' | 'procedural'
  areas TEXT, matched_terms TEXT, tier INTEGER, watched INTEGER,
  url TEXT, dropped INTEGER NOT NULL DEFAULT 0,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  PRIMARY KEY (meeting_ref, item_key)
);
-- The EP's delegated-act (DEA) and RPS procedures already read by
-- src/secondary_leg_sources/eu.py (20 October 2026): their title and
-- classification, so each is fetched from the API once, not every week.
CREATE TABLE IF NOT EXISTS eu_dea_seen (
  process_id TEXT PRIMARY KEY,    -- '2026-2680'
  label TEXT, process_type TEXT, title TEXT, referral TEXT, lead TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eu_cmte_docs (
  identifier TEXT PRIMARY KEY,    -- 'LIBE-PR-123456'
  committee TEXT, work_type TEXT,
  date TEXT, title TEXT,          -- EN title from the per-doc fetch
  areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- How each EU government voted in the Council on acts on our ground, 2009 to
-- May 2023, from the Council's discontinued open dataset via the Wayback
-- Machine (tools/eu_council_votes.py, 17 December 2026). Governments, not
-- people: nothing here feeds a member's score.
CREATE TABLE IF NOT EXISTS eu_council_acts (
  act_id TEXT PRIMARY KEY,        -- 'CV1-30431' (2009-16 cube), 'CV2-4133' (2016-23)
  date TEXT, title TEXT, procedure_ref TEXT, policy_area TEXT,
  council_action TEXT, voting_rule TEXT, configuration TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER, inherited_from TEXT, url TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eu_council_positions (
  act_id TEXT NOT NULL, country TEXT NOT NULL,   -- 'AT', 'EL'
  position TEXT NOT NULL,         -- favor, against, abstention, not participating
  PRIMARY KEY (act_id, country)
) WITHOUT ROWID;
-- Who spoke in which plenary debate on our ground, 2010 to June 2021, from
-- Parltrack's MEP activities (tools/eu_parltrack_speeches.py, 17 December
-- 2026). No words: participation only, so never in eu_speeches (whose rows
-- feed the stance pass).
CREATE TABLE IF NOT EXISTS eu_debate_turns (
  reference TEXT NOT NULL,        -- 'P8_CRE-REV(2018)06-12(2-367-0000)'
  person_id TEXT NOT NULL,
  date TEXT, debate TEXT, url TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  PRIMARY KEY (reference, person_id)
);
CREATE TABLE IF NOT EXISTS eu_speeches (
  speech_id TEXT PRIMARY KEY,     -- 'MTG-PL-...-OTH-...'
  person_id TEXT, date TEXT,
  debate TEXT,                    -- EN debate title
  excerpt TEXT,                   -- EN text, trimmed for the card
  areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- GERMANY (22 September 2026). abgeordnetenwatch.de, open and keyless,
-- carries the Bundestag's and all sixteen Landtage's namentliche
-- Abstimmungen with every member's position on one call. Poll ids are a
-- single global id space across all seventeen parliaments (probed), so
-- vote_id is a safe primary key and `parliament` is description, not key.
--
-- Areas arrived with config/taxonomy-de.yaml (v0.1, same day): they were
-- absent for exactly as long as the only taxonomy was English, which
-- matched 1 useful vote in 68 over this House. The German lists are an AI
-- first draft awaiting the German team, so a German area is a weaker claim
-- than an English one and every surface says so.
-- The Bundestag's OWN register of every member since 1949, from
-- MdB-Stammdaten.zip on its open-data page (26 September 2026). Keyless,
-- and a different id space from abgeordnetenwatch's -- de_members keys on a
-- candidacy_mandate, this keys on the Bundestag's member id -- so the two
-- are joined by name, never by id.
--
-- Why it is worth holding: it reaches back to 1949 where abgeordnetenwatch
-- covers the current parliaments, and it carries ORTSZUSATZ, the
-- constituency the Stenografischer Bericht prints to tell two members of
-- the same name apart ("Michael Brand (Fulda)"). That form defeated the
-- speech parser until 25 September; this is the authoritative list of who
-- has one.
--
-- RELIGION IS DELIBERATELY NOT STORED. The file carries it. It is special
-- category data, holding it is not necessary for anything this monitor
-- does, and a public register being the source does not make it ours to
-- keep. VITA_KURZ, party, profession and dates are role-related public
-- record and are kept.
CREATE TABLE IF NOT EXISTS de_mdb (
  mdb_id      TEXT PRIMARY KEY,   -- the Bundestag's own id, e.g. 11005627
  nachname    TEXT NOT NULL,
  vorname     TEXT,
  ortszusatz  TEXT,               -- 'Fulda' in 'Michael Brand (Fulda)'
  titel       TEXT,               -- AKAD_TITEL
  praefix     TEXT,               -- 'von', 'zu'
  adel        TEXT,
  partei      TEXT,               -- PARTEI_KURZ
  geschlecht  TEXT,
  beruf       TEXT,
  geburtsdatum TEXT,
  sterbedatum TEXT,
  vita_kurz   TEXT,
  first_wp    INTEGER,
  last_wp     INTEGER,
  captured_at TEXT NOT NULL
);
-- One row per Wahlperiode served. A member re-elected has several.
CREATE TABLE IF NOT EXISTS de_mdb_terms (
  mdb_id      TEXT NOT NULL,
  wp          INTEGER NOT NULL,
  von         TEXT, bis TEXT,
  mandatsart  TEXT,              -- Direktwahl / Landesliste
  wkr_nummer  TEXT, wkr_name TEXT, wkr_land TEXT,
  liste       TEXT,
  PRIMARY KEY (mdb_id, wp)
);
CREATE TABLE IF NOT EXISTS de_members (
  person_id TEXT PRIMARY KEY,     -- abgeordnetenwatch candidacy_mandate id
  name TEXT,
  party TEXT,                     -- the Fraktion label, as the API gives it
  parliament TEXT,                -- abgeordnetenwatch parliament id ('5' = Bundestag)
  parliament_label TEXT,
  legislature TEXT,
  -- PROFILE (24 September 2026). Official, role-related, public: who they
  -- are in the House, never anything personal. politician_id is
  -- abgeordnetenwatch's id for the PERSON, where person_id above is the id
  -- for one MANDATE -- a member re-elected holds a new mandate and the same
  -- politician_id, which is what lets service be followed across terms.
  politician_id TEXT,
  profile_url TEXT,
  constituency TEXT,              -- '92 - Köln I', when directly elected
  electoral_list TEXT,            -- 'Landesliste Nordrhein-Westfalen'
  -- 'constituency' or 'list'. A campaigning distinction, not a clerical
  -- one: a directly elected member answers to a place, a list member does
  -- not, and that changes who can usefully write to them.
  mandate_won TEXT,
  -- 1 while abgeordnetenwatch lists the mandate among the legislature's
  -- CURRENT ones, 0 once it has gone (29 September 2026). last_seen cannot
  -- say this: eight departed members (Baerbock, Habeck and six others) kept
  -- rows here, and the German 5CA counted 638 in a 630-seat House. NULL
  -- means never checked. Set by tools/de_profiles.py --roster.
  sitting INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS de_divisions (
  vote_id TEXT PRIMARY KEY,       -- abgeordnetenwatch poll id, globally unique
  parliament TEXT, parliament_label TEXT,
  legislature TEXT, date TEXT,
  label TEXT,                     -- the German title, verbatim; never translated here
  yes INTEGER, no INTEGER, abstain INTEGER, absent INTEGER,
  -- The House's OWN outcome, from field_accepted, never derived from the
  -- tallies: the same rule the EU side learned on the ePrivacy vote.
  accepted INTEGER,
  committee TEXT,
  topics TEXT,                    -- JSON list of the API's own German topic labels
  document_url TEXT,              -- the Drucksache the House voted on
  -- Matched against config/taxonomy-de.yaml, never the English one.
  areas TEXT, matched_terms TEXT, tier INTEGER,
  -- The DIP document this vote took its ground from when its own label
  -- matched nothing. A vote label is terse ("Sportfoerdergesetz"); the
  -- Drucksache is where the subject lives. Same rule as eu_divisions.
  inherited_from TEXT,
  triage_score INTEGER, why_it_matters TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- The DIP document layer (22 September 2026). TWO tables, not one, because
-- the two things have different lifecycles and the repo already ran the
-- merged experiment on the EU side and split it.
--
-- A Vorgang is the PROCESS and it MOVES, so it carries its stage and the
-- previous one, like eu_dossiers. A Drucksache is the PAPER and is FINAL, so
-- it carries body_read and is read once, like eu_texts. Merging them would
-- force a body_read onto rows that never have a body and a movement column
-- onto rows that never move.
CREATE TABLE IF NOT EXISTS de_vorgaenge (
  vorgang_id TEXT PRIMARY KEY,    -- DIP's own id
  wahlperiode TEXT, titel TEXT,
  vorgangstyp TEXT,               -- Gesetzgebung, Kleine Anfrage, Antrag ...
  sachgebiet TEXT,                -- DIP's own subject field, German, verbatim
  initiative TEXT,                -- who brought it
  datum TEXT,
  stand TEXT, prev_stand TEXT, moved_date TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  triage_score INTEGER, why_it_matters TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- The paper. EXCERPT ONLY, never the full body: a Plenarprotokoll is a whole
-- sitting day, and the store is carried as a release asset. Full text lives
-- in data/raw/ through HttpClient, which is provenance; the store keeps the
-- passage that earned the match, exactly as eu_texts does.
CREATE TABLE IF NOT EXISTS de_documents (
  doc_id TEXT PRIMARY KEY,        -- 'drucksache:21/5319' | 'plenarprotokoll:21/42'
  vorgang_id TEXT,
  kind TEXT,                      -- 'drucksache' | 'plenarprotokoll'
  wahlperiode TEXT, nummer TEXT, datum TEXT,
  titel TEXT, url TEXT,
  excerpt TEXT, body_read TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  triage_score INTEGER, why_it_matters TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS stance (
  -- Where a parliamentarian stands on the evidence, +2 ally .. -2 opponent.
  -- Written by tools/score_stance.py and tools/de_stance.py; read by the
  -- 5CA, the issue pages and the vote tracker. Refs are namespaced by
  -- source ('pq:', 'edm:', 'div:', 'de-speech:') so Westminster and German
  -- evidence share the table without colliding.
  --
  -- src/stance.ensure_table() still creates it at the point of use and that
  -- is deliberate -- it is called from tools that may run against a bare
  -- connection -- but it is declared HERE too so a store built from the
  -- schema alone has it. The shapes are identical; whichever runs first is
  -- a no-op for the other.
  ref TEXT PRIMARY KEY,
  stance INTEGER,
  why TEXT,
  model TEXT,
  scored_at TEXT
);
CREATE TABLE IF NOT EXISTS stance_area (
  -- A speech's (or question's, or motion's) stance ON ONE AREA (22 December
  -- 2026). `stance` holds one score per ref, and the 5CA applied it to every
  -- area the ref is filed under, so an abortion speech also tagged gender
  -- medicine placed its speaker on gender medicine (Tonia Antoniazzi at --).
  -- Where a ref has rows here, src/stance.suggest_rows reads the area's own row
  -- and an area with no row counts 0 for that ref. Refs with no rows here keep
  -- the one score, as before. Written by tools/import_area_scores.py.
  ref TEXT NOT NULL,
  area INTEGER NOT NULL,
  stance INTEGER,
  why TEXT,
  model TEXT,
  scored_at TEXT,
  PRIMARY KEY (ref, area)
);
CREATE TABLE IF NOT EXISTS edition_scores (
  -- The free session judge's scores for the weekly country editions and the
  -- Latam monitor (tools/edition_judge.py, jobs/editions-session-judge.sh:
  -- Claude Code on the Mac Mini, plan allowance, no API spend; 10 October
  -- 2026). Kept apart from the rows they score, keyed '<cc>:<kind>:<key>'
  -- as the editions build their items (src/edition_judge.item_id), written
  -- once per item, ever. Read by src/country_edition.py, src/latam.py and
  -- tools/latam_alerts.py; an edition without a row renders as before.
  item TEXT PRIMARY KEY,
  cc TEXT NOT NULL,
  score INTEGER NOT NULL,   -- 0-3, src/triage.py's rubric
  why TEXT,
  model TEXT,
  scored_at TEXT
);
CREATE TABLE IF NOT EXISTS vote_meanings (
  -- Plain-English vote meanings for the new countries' watched and tier-1
  -- votes (src/vote_meanings.py, tools/vote_meanings.py; 11 October 2026):
  -- what a Yes and a No meant, one row per division, with where the line
  -- came from: 'rule' (the vote's wording and the bill), 'judge' (the free
  -- session judge, Claude Code on the Mac Mini, no API spend) or
  -- 'judge-unclear' (read, nothing to say; not offered again). A person's
  -- line lives in config/vote-meanings-<cc>.yaml and wins at render time.
  cc TEXT NOT NULL,
  division_key TEXT NOT NULL,
  meaning_yes TEXT,
  meaning_no TEXT,
  source TEXT NOT NULL,
  basis TEXT,
  quality TEXT,
  made_on TEXT,
  PRIMARY KEY (cc, division_key)
);
CREATE TABLE IF NOT EXISTS vote_verdicts (
  -- AUTOMATIC "with us" verdicts for the countries' recorded votes on our
  -- ground (src/vote_verdicts.py, tools/vote_verdicts.py; 20 October 2026):
  -- which lobby was with CitizenGO, read from config/settled_positions.yaml
  -- by rules or by the free session judge (no API spend). Never signed off:
  -- a signed reading in config/<cc>_stance.yaml always wins.
  cc TEXT NOT NULL,
  division_key TEXT NOT NULL,
  with_us_side TEXT,                -- 'yes' | 'no'; NULL = judged unclear
  basis TEXT NOT NULL,              -- 'rules' | 'judge'
  confidence TEXT,                  -- 'high' | 'medium'
  position_area INTEGER,
  reason TEXT,
  rule TEXT,
  positions_version TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'automatic',
  made_on TEXT,
  inputs_hash TEXT,                 -- judge rows: a fingerprint of what the judge read
  PRIMARY KEY (cc, division_key)
);
CREATE TABLE IF NOT EXISTS country_whylines (
  -- The short lines the country editions and their staff home pages carry
  -- (src/country_whylines.py, tools/country_whylines.py; 19 October 2026):
  -- a countdown row's why-line, a key question's two-sentence summary, a
  -- speech's "what they argued" (the 5CA card), written in English by the
  -- free session judge (Claude Code on the Mac Mini, no API spend). Keyed
  -- '<cc>:<kind>:<key>'; line '' when the judge answered UNCLEAR. An item
  -- without a row renders as before.
  item TEXT PRIMARY KEY,
  cc TEXT NOT NULL,
  kind TEXT NOT NULL,
  line TEXT NOT NULL,
  source_sha TEXT,
  model TEXT NOT NULL,
  written_at TEXT
);
CREATE TABLE IF NOT EXISTS pull_log (
  -- Which long backfills have been completed, so a one-off deep pull is not
  -- silently redone. tools/pull_interests.py writes it under the marker
  -- 'interests-backfill' (the week column is reused as a free-text key).
  -- run_weekly.py creates it inline too, so the writer was safe; declaring
  -- it here is for the schema's completeness and for db.TABLES.
  week TEXT PRIMARY KEY,
  completed_at TEXT
);
CREATE TABLE IF NOT EXISTS division_whip (
  -- Whether a Lords division was whipped, from the House's own isWhipped
  -- flag. Written by tools/annotate_whips.py; it matters because a free
  -- vote and a whipped one mean very different things about a member's own
  -- position, which is exactly what the 5CA reads stance for.
  -- THIS IS THE ONE THAT WAS ACTUALLY BROKEN. tools/annotate_whips.py
  -- writes it with no CREATE TABLE anywhere in the repo, and src/stance.py
  -- reads it. On a store built from the schema alone the write would raise
  -- and the whip flags would never exist -- and a free vote read as a
  -- whipped one says the opposite thing about a member's own position,
  -- which is exactly what the 5CA uses stance for.
  ref_base TEXT PRIMARY KEY,
  whipped INTEGER
);
CREATE TABLE IF NOT EXISTS brief_log (
  -- One row per Campaigns Brief EVER generated, so a scheduled run can never
  -- overwrite a campaigner's edits. Written by tools/make_briefs.py and
  -- tools/de_briefs.py; read by brief_status.py, check_brief_approvals.py and
  -- publish_briefs_to_drive.py.
  --
  -- DECLARED HERE from 24 September 2026, when the German generator started
  -- writing to it. make_briefs.ensure_log() creates it at the point of use
  -- and still does, but de_briefs.py only CALLS that -- so reading de_briefs
  -- alone you cannot tell the table exists, which is precisely what the
  -- undeclared-table check flagged. Shared state belongs in the schema.
  -- Columns match the live table exactly, so init_db is a no-op on every
  -- store that already has it.
  slug TEXT PRIMARY KEY,
  subject TEXT,
  generated_at TEXT,
  path TEXT,
  status TEXT,
  asana_gid TEXT,
  drive_file_id TEXT,
  followup_gid TEXT
);
CREATE TABLE IF NOT EXISTS campaign_performance (
  -- EN GB campaign figures per petition, the RF#1 benchmark the Campaigns
  -- Briefs score against. Written by tools/log_campaign_performance.py (hand
  -- logs), tools/load_looker_campaigns.py and, from 19 October 2026,
  -- tools/looker_live.py (live Looker figures before every brief run); read
  -- by tools/make_briefs.py. The writers still create it at the point of
  -- use; declaring it here puts the live pull's shared state in db.TABLES.
  -- Columns match the live table exactly, so init_db is a no-op on every
  -- store that already has it.
  petition_id INTEGER PRIMARY KEY,
  name TEXT,
  launch_date TEXT,
  last_activity TEXT,
  new_members INTEGER,
  reactivated INTEGER,
  signatures INTEGER,
  areas TEXT,
  source TEXT,
  logged_at TEXT,
  raised_eur REAL,
  donations_once INTEGER,
  donations_monthly INTEGER,
  monthly_12mo_eur REAL,
  final INTEGER
);
CREATE TABLE IF NOT EXISTS looker_campaigns (
  -- Looker campaign figures (signatures, new members, email-attributed EUR)
  -- per Looker program key. Written by tools/load_looker_campaigns.py (the
  -- hand export) and tools/looker_live.py (Bluebook 3.0 money, live); read
  -- by tools/make_briefs.py for RF#1. Declared here for the same reason as
  -- campaign_performance; columns in the live table's order.
  program TEXT PRIMARY KEY,
  list_name TEXT,
  campaign_name TEXT,
  bound TEXT,
  looker_topic TEXT,
  start_date TEXT,
  signatures INTEGER,
  new_members INTEGER,
  otd_eur REAL,
  md_eur REAL,
  sent_emails INTEGER,
  areas TEXT,
  logged_at TEXT NOT NULL,
  area_source TEXT
);
CREATE TABLE IF NOT EXISTS publish_log (
  -- Which Slack canvas and channel message carry which week's WESTMINSTER
  -- edition. Written by run_monday.py after a successful publish; read by
  -- tools/republish_canvas.py, which rewrites a canvas in place rather than
  -- posting the edition to the channel twice.
  --
  -- run_monday.py ALSO creates this inline before writing, so the publish
  -- itself was never at risk. What was at risk is the READER: on a store
  -- built from the schema alone, republish_canvas.py's SELECT would fail
  -- before any publish had ever run. Declaring it here fixes that and puts
  -- it in db.TABLES where the structural tests can see it. The two
  -- definitions are identical and each is a no-op for the other.
  week TEXT PRIMARY KEY,
  message_ts TEXT,
  canvas_id TEXT,
  asana_gid TEXT,
  published_at TEXT
);
CREATE TABLE IF NOT EXISTS de_affiliations (
  -- Which committees a member sits on, and in what role. The German
  -- equivalent of ni_affiliations and sp_affiliations: a member on the
  -- Ausschuss für Familie is a different proposition from one who is not,
  -- and "foreperson" is a different proposition again.
  person_id TEXT NOT NULL,
  committee TEXT NOT NULL,
  role TEXT,                      -- 'member' | 'foreperson' | ... verbatim
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  PRIMARY KEY (person_id, committee)
);
CREATE TABLE IF NOT EXISTS de_canvas (
  -- Which Slack canvas holds which German edition, so a re-send REWRITES it
  -- instead of creating another. canvases.create always makes a new document,
  -- so three re-sends on 23 September 2026 left three canvases standing and
  -- the weekly would have added one every Sunday for ever.
  --
  -- Keyed on the EDITION DATE, not on one permanent canvas. An edition is a dated
  -- record: a permanent link whose content silently became next week's would
  -- make last week's link lie about what it showed. Same week, same canvas;
  -- new week, new canvas.
  edition_date TEXT PRIMARY KEY,
  canvas_id TEXT NOT NULL,
  first_published TEXT NOT NULL,
  last_updated TEXT,
  revisions INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS de_committee_reports (
  -- Committee recommendations, committee reports, and notifications laid
  -- before the Bundestag. Westminster's edition has "Committee reports and
  -- Government responses" and Germany had no equivalent, which left a hole
  -- at the most actionable moment in a bill's life: a Beschlussempfehlung is
  -- the committee telling the House what to do with a bill, published BEFORE
  -- the vote rather than after it.
  --
  -- Unlike an Änderungsantrag, the title here carries the BILL'S OWN NAME
  -- ("... - Entwurf eines Ersten Gesetzes zur Änderung des
  -- Wissenschaftsfreiheitsgesetzes"), so these classify on their own words
  -- and fall back to the parent only when that finds nothing.
  doc_id TEXT PRIMARY KEY,        -- 'drucksache:21/8164'
  kind TEXT,                      -- 'committee report' | 'notification'
  drucksachetyp TEXT,             -- DIP's own type, verbatim
  datum TEXT, titel TEXT,
  committee TEXT,                 -- the Ausschuss, or the issuing body
  vorgang_id TEXT, vorgang_titel TEXT,
  parent_drucksachen TEXT,        -- JSON: the papers it reports on
  inherited INTEGER,              -- 1 when the areas came from the parent
  url TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  triage_score INTEGER, why_it_matters TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS de_amendments (
  -- Änderungsanträge: amendments moved to a bill in second reading.
  --
  -- AN AMENDMENT IS ADMITTED BY ITS PARENT, not by its own words. Its title
  -- is pure procedure -- "zu der zweiten Beratung des Gesetzentwurfs der
  -- Bundesregierung - Drucksachen 21/6130, 21/6559" -- so classifying it
  -- alone would find nothing, every week, and look like a quiet Parliament.
  -- DIP hands each one a vorgangsbezug naming the Vorgang it amends, and
  -- that is the join: an amendment to a bill on our board is on our ground
  -- whatever its own title says. The same inheritance the divisions use.
  doc_id TEXT PRIMARY KEY,        -- 'drucksache:21/7031'
  datum TEXT, titel TEXT,
  urheber TEXT,                   -- who moved it
  vorgang_id TEXT,                -- the Vorgang it amends, from vorgangsbezug
  vorgang_titel TEXT,             -- carried so the edition can name the bill
  inherited INTEGER,              -- 1 when its areas came from the parent
  url TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  triage_score INTEGER, why_it_matters TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS de_judgments (
  -- Bundesverfassungsgericht: cases the court has listed for decision.
  -- Westminster has a courts section and Germany had none, which matters
  -- more here than in London: the BVerfG rules directly on abortion,
  -- religious freedom, family law and speech, and its judgments bind the
  -- legislature rather than merely informing it.
  --
  -- FORWARD BUT UNDATED. The source is the court's "Geplante Entscheidungen"
  -- list -- what the Senates intend to decide -- and it publishes a stage,
  -- never a judgment date. So this section says what is COMING, and cannot
  -- say when; the edition must not imply otherwise.
  case_no TEXT PRIMARY KEY,       -- Aktenzeichen, e.g. '1 BvR 2490/24'
  senat TEXT,                     -- Erster / Zweiter Senat
  rapporteur TEXT,                -- Berichterstatter, from the table caption
  subject TEXT,                   -- 'Informationen zum Verfahren': the substance
  stage TEXT,                     -- 'Stand des Verfahrens'
  url TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  triage_score INTEGER, why_it_matters TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS de_petitions (
  -- THE ONLY GERMAN SOURCE WITH A DEADLINE. Every other German section says
  -- what is happening; this one says respond by a date. A Bundestag
  -- e-petition open for co-signature (Mitzeichnungsfrist) carries a real,
  -- published closing date, which is what makes the edition actionable
  -- rather than only observational.
  petition_id TEXT PRIMARY KEY,
  title TEXT, topic TEXT,
  opened TEXT, closes TEXT,       -- ISO, from the page's own epoch millis
  signatures INTEGER,
  url TEXT,
  body_read TEXT, excerpt TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  triage_score INTEGER, why_it_matters TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS de_petition_snapshots (
  -- Movement between sweeps. The same shape Westminster's petition
  -- snapshots use: a count on its own says nothing, a count against last
  -- week says whether it is going anywhere.
  petition_id TEXT NOT NULL,
  captured_at TEXT NOT NULL,
  signatures INTEGER,
  PRIMARY KEY (petition_id, captured_at)
);
CREATE TABLE IF NOT EXISTS de_speeches (
  -- WHO SAID WHAT, the layer Westminster's ledger is built on and the one
  -- Germany lacked entirely. Source: DIP's plenarprotokoll-text, which
  -- returns the Stenografischer Bericht in full -- 370k to 650k characters
  -- per sitting day, and 98% of that is inside a speech.
  --
  -- ONLY SPEECHES ON OUR GROUND ARE STORED. A sitting day carries about a
  -- hundred speeches and the corpus runs to 4,674 protocols; keeping them all
  -- would be a copy of the Bundestag rather than a monitor. What is NOT
  -- stored is counted instead, per protocol, so the discard is a number
  -- somebody can see rather than a silence.
  speech_id TEXT PRIMARY KEY,     -- 'protokoll:21/94#12' -- protocol + ordinal
  protocol TEXT,                  -- dokumentnummer, e.g. '21/94'
  wahlperiode TEXT, date TEXT,
  speaker TEXT,                   -- verbatim from the heading, never invented
  party TEXT,                     -- the Fraktion in brackets, when there is one
  role TEXT,                      -- 'member' | 'minister' | 'chair'
  person_id TEXT,                 -- de_members.person_id when the name resolves
  excerpt TEXT,                   -- the passage that matched
  -- THE WHOLE SPEECH, for matched speeches only. Not storage for its own
  -- sake: src/stance.py centres its window on the excerpt INSIDE the full
  -- text, because excerpt-only scoring is a failure this repo has already
  -- paid for by name -- Lord Farmer's excerpt read as support for the
  -- assisted dying Bill when the surrounding speech was plainly against it,
  -- and that misread flipped his placement (2026-08-11). A German stance
  -- pass reading 400 characters would repeat it in a second language.
  -- Only matched speeches are kept, so this is ~125 rows, not 4,674 sittings.
  text TEXT,
  url TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  triage_score INTEGER, why_it_matters TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS de_protocols (
  -- One row per sitting day READ, whether or not anything matched. Without
  -- it, "no speeches on our ground in September" and "September was never
  -- read" are the same empty query -- and the second is a bug wearing the
  -- first's clothes.
  protocol TEXT PRIMARY KEY,
  wahlperiode TEXT, date TEXT, url TEXT,
  speeches INTEGER,               -- headings found
  matched INTEGER,                -- how many were on our ground
  chars INTEGER,
  read_on TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS de_authorship (
  -- WHO PUT THEIR NAME TO A DRUCKSACHE (29 September 2026, for the German
  -- 5CA). A German member's own acts beyond speech: co-sponsoring a group
  -- bill, co-authoring a motion, asking a question. Names as printed, one
  -- row per author per document, resolved to de_members by name at read
  -- time (the two id spaces never join by id).
  --
  -- WHERE THE NAMES COME FROM, because DIP truncates: vorgangsposition's
  -- activity list shows 2-4 authors of a 312-author motion. So `source`
  -- records which of three routes gave the name: 'signers' (the block after
  -- the last "Berlin, den" -- every signer of a GROUP bill or motion),
  -- 'cover' (the "der Abgeordneten ... und der Fraktion" line of a Fraktion
  -- paper, whose signature block is only its two leaders), or 'activity'
  -- (DIP's own list, complete only when it is not truncated).
  nummer TEXT NOT NULL,            -- Drucksache number, '20/13775'
  -- As printed for 'cover' and 'activity'. For 'signers', the de_members
  -- name found in the block: a two-column block cannot be split by line.
  author TEXT NOT NULL,
  wahlperiode TEXT, vorgang_id TEXT,
  art TEXT,                        -- DIP's position type: Antrag, Gesetzentwurf, Kleine Anfrage, Frage...
  datum TEXT, titel TEXT,
  source TEXT,                     -- signers | cover | activity
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  -- The Vorgang is in the key: written questions are printed several to a
  -- Drucksache, so a member asking two in one (20/10565) would otherwise keep
  -- only the first -- six rows lost on the first run.
  PRIMARY KEY (nummer, vorgang_id, author)
);
CREATE TABLE IF NOT EXISTS de_agenda (
  -- THE FORWARD LOOK, and the only German source that points at the future.
  -- Measured 23 September 2026: DIP returns ZERO results for any future date
  -- -- it records what has happened. The Bundestag's Tagesordnungen RSS is a
  -- rolling window of sittings still to come, so this table is how the
  -- edition can say "coming up" about a date rather than about a stage.
  item_id TEXT PRIMARY KEY,       -- the agenda PDF url; the feed's own guid
  kind TEXT,                      -- 'committee' (plenary later, if it lands)
  committee TEXT,                 -- the Ausschuss, from the RSS title
  title TEXT,                     -- the RSS title, verbatim
  date TEXT, time TEXT,           -- when it sits; ISO date, HH:MM
  openness TEXT,                  -- 'public' | 'partly public' | 'closed' | NULL
  url TEXT,                       -- the agenda PDF
  -- The SUBJECT is inside the PDF, never in the title: a committee name is
  -- far too broad to classify on. body_read is stamped whether the read
  -- worked or not, so an unreadable agenda is not retried for ever.
  body_read TEXT, excerpt TEXT,
  drucksachen TEXT,               -- JSON list of BT-Drucksache numbers cited
  areas TEXT, matched_terms TEXT, tier INTEGER,
  triage_score INTEGER, why_it_matters TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS de_votes (
  vote_id TEXT NOT NULL,
  person_id TEXT NOT NULL,
  position TEXT NOT NULL,         -- 'yes' | 'no' | 'abstain' | 'no_show'
  PRIMARY KEY (vote_id, person_id)
) WITHOUT ROWID;
-- The Constituencies page and its Wahlkreis pages (29 October 2026,
-- tools/pull_de_seat_results.py, src/de_seat_results.py,
-- src/de_constituencies.py): the Bundeswahlleiterin's results by Wahlkreis
-- for every Bundestag election since 1949, each on the Wahlkreise of its day.
-- Written only by tools/pull_de_seat_results.py; an election's rows are
-- replaced whole when it is re-read. Names, parties and votes only.
CREATE TABLE IF NOT EXISTS de_seat_areas (
  year INTEGER NOT NULL,          -- 1949 ... 2025
  wkr INTEGER NOT NULL,           -- the Wahlkreis number of that election
  name TEXT,                      -- its name that election, as the file prints it
  land TEXT,                      -- 'SH', 'NW' ...
  eligible INTEGER, voters INTEGER,
  valid_erst INTEGER, valid_zweit INTEGER,   -- 1949: one vote, valid_zweit NULL
  turnout REAL,
  winner_party TEXT,              -- the party (or independent) with the most first votes
  margin INTEGER, margin_pct REAL,           -- first votes over the runner-up
  -- 1 the first-vote winner took the seat; 0 not (2025 on: no
  -- Zweitstimmendeckung, the 2023 reform); before 2025 always 1.
  covered INTEGER,
  elected TEXT,                   -- 2025: the member elected (gewaehlte_02.xml); NULL otherwise
  last_seen TEXT,
  PRIMARY KEY (year, wkr)
);
CREATE TABLE IF NOT EXISTS de_seat_results (
  year INTEGER NOT NULL,
  wkr INTEGER NOT NULL,
  party TEXT NOT NULL,            -- the group as that election's file names it ('GRÜNE', 'PDS' ...)
  independent INTEGER,            -- 1 an Einzelbewerber or Wählergruppe (2017 on)
  erst INTEGER, erst_pct REAL,    -- first votes (the Wahlkreis's candidate)
  zweit INTEGER, zweit_pct REAL,  -- second votes (the Land list)
  -- 2025 only: the 2021 result recalculated by the Bundeswahlleiterin onto
  -- the 2025 Wahlkreise (the file's VorpAnzahl), for the change since.
  erst_prev INTEGER, erst_prev_pct REAL,
  zweit_prev INTEGER, zweit_prev_pct REAL,
  position INTEGER,               -- rank by first votes
  last_seen TEXT,
  PRIMARY KEY (year, wkr, party)
);
CREATE TABLE IF NOT EXISTS de_seat_list (
  year INTEGER NOT NULL,          -- 2025
  wkr INTEGER NOT NULL,           -- the Wahlkreis the list member also stood in
  name TEXT NOT NULL,
  party TEXT,                     -- the list's party, in full
  land TEXT,
  place INTEGER,                  -- the list place
  last_seen TEXT,
  PRIMARY KEY (year, wkr, name)
);
CREATE TABLE IF NOT EXISTS de_seat_events (
  year INTEGER PRIMARY KEY,
  read_at TEXT,                   -- when the election's file was last read
  source TEXT,                    -- the file read
  wahlkreise INTEGER,             -- Wahlkreise read (299 since 2002)
  seated INTEGER,                 -- of them, the first-vote winner seated (276 in 2025)
  first_seen TEXT,
  last_seen TEXT                  -- re-stamped every run the step completes
);
CREATE TABLE IF NOT EXISTS eu_meps (
  person_id TEXT PRIMARY KEY,     -- 'person/197529' -> '197529'
  name TEXT,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eu_divisions (
  vote_id TEXT PRIMARY KEY,       -- decision event id (MTG-PL-...-DEC-N)
  sitting_id TEXT, date TEXT,
  label TEXT,                     -- EN vote label
  favor INTEGER, against INTEGER, abstention INTEGER,
  -- The Parliament's OWN outcome (ADOPTED | REJECTED | ...), never derived
  -- from the tallies. Added 17 Sept 2026: a second-reading rejection needs a
  -- majority of COMPONENT members, so the 9 July proposal to reject the
  -- ePrivacy derogation drew 314 for against 276 and was REJECTED all the
  -- same. Any code reading "more for than against means carried" is wrong on
  -- exactly the votes that decide things. Nothing derived an outcome when
  -- this was added, so nothing was wrong yet; the column is here so nothing
  -- ever has to guess.
  outcome TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  -- The adopted text whose areas this vote took when its own label matched
  -- nothing (18 Sept 2026). Set only by inheritance; a label-matched vote
  -- stays NULL. Its triage score is the TEXT's, copied by eu_triage --
  -- one judgement per text, not one per roll call: the first pass without
  -- this put 587 amendment votes in the queue.
  inherited_from TEXT,
  -- verdicts (our_side / meaning lines) deliberately ABSENT: they are
  -- signed off per division by Christopher, never derived (the Lords
  -- inversion lesson, 2026-08-31)
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eu_votes (
  vote_id TEXT NOT NULL,
  person_id TEXT NOT NULL,
  position TEXT NOT NULL,         -- 'favor' | 'against' | 'abstention'
  PRIMARY KEY (vote_id, person_id)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS eu_texts (
  identifier TEXT PRIMARY KEY,    -- 'TA-10-2026-0006'
  date TEXT, title TEXT,          -- adoption date; EN title
  procedure TEXT,                 -- procedure id parsed from the DEC event
  -- The BODY, added 17 Sept 2026. Adopted texts were matched on their title
  -- alone and Parliament titles are generic: "Impact of social media and the
  -- online environment on young people" is a hundred operative paragraphs on a
  -- minimum age for social media, and it matched nothing. doc_url is the ELI
  -- distribution path (the doceo page bot-walls; this one answers); excerpt is
  -- the strongest matching passage, the evidence for the areas; body_read is
  -- the date we read it, so the drain is incremental and a text is never
  -- fetched twice.
  doc_url TEXT, excerpt TEXT, body_read TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eu_agenda (
  activity_id TEXT PRIMARY KEY,   -- 'MTG-PL-2026-09-14-OJ-ITM-D-2'
  sitting_id TEXT, date TEXT,     -- the plenary sitting and its day
  label TEXT,                     -- EN activity label (the debate/vote name)
  activity_type TEXT,             -- PLENARY_DEBATE / PLENARY_VOTE / ...
  areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eu_dossiers (
  process_id TEXT PRIMARY KEY,    -- EP Open Data id ('2022-0155')
  label TEXT,                     -- OEIL reference ('2022/0155(COD)')
  title TEXT,                     -- EN process_title from the API
  stage TEXT,                     -- current_stage URI's terminal code (RDG1...)
  prev_stage TEXT, moved_date TEXT, -- movement detection, edition's board
  areas TEXT, why TEXT,           -- from config/eu_watchlist.yaml
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
-- The watched dossiers' dated history (21 October 2026, UK-parity package
-- 14): every activity the EP Open Data procedure record lists (consists_of:
-- referral, draft report and opinions tabled, committee votes, trilogues,
-- plenary debate, vote and decision) and every plenary slot it was booked
-- into (was_scheduled_in, foreseen = 1). tools/eu_dossiers.py already fetched
-- this record weekly for the stage alone and threw the rest away; the bill
-- timelines (src/country_votes.eu_events) now show it.
CREATE TABLE IF NOT EXISTS eu_dossier_events (
  process_id TEXT NOT NULL,       -- eu_dossiers.process_id ('2022-0155')
  activity_id TEXT NOT NULL,      -- 'LIBE-PR-746811-DEPOT-2023-04-19'
  date TEXT,                      -- activity_date (ISO)
  activity_type TEXT,             -- terminal code: REFERRAL, PLENARY_VOTE ...
  stage TEXT,                     -- occured_at_stage's code (RDG1...) or NULL
  foreseen INTEGER NOT NULL DEFAULT 0,  -- 1: a booked plenary slot (was_scheduled_in)
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  PRIMARY KEY (process_id, activity_id)
);
-- Per-member verdicts for the Senedd and the Assembly, mirroring
-- sp_scored: the config is the authority, this is its applied product.
-- Written by tools/devolved_score.py; read by the tracker pages. An
-- UNSIGNED division writes rows with verdict NULL, so the page can show
-- how someone voted without claiming what it meant.
CREATE TABLE IF NOT EXISTS sd_scored (
  division_key TEXT NOT NULL, person_id TEXT NOT NULL,
  vote TEXT, verdict TEXT,
  PRIMARY KEY (division_key, person_id)
);
CREATE TABLE IF NOT EXISTS ni_scored (
  division_key TEXT NOT NULL, person_id TEXT NOT NULL,
  vote TEXT, verdict TEXT,
  PRIMARY KEY (division_key, person_id)
);
CREATE TABLE IF NOT EXISTS evaluations (
  division_ref TEXT NOT NULL,     -- 'div:c2071' (no lobby suffix)
  area INTEGER NOT NULL,
  member_id TEXT NOT NULL,
  predicted TEXT,                 -- the 5CA column as at the day before
  actual TEXT,                    -- 'aye' | 'no' | 'absent'
  outcome TEXT NOT NULL,          -- hit | miss | no-prediction | no-vote
  based_on TEXT,                  -- what the prediction rested on
  evaluated_at TEXT NOT NULL,
  PRIMARY KEY (division_ref, area, member_id)
);
CREATE TABLE IF NOT EXISTS api_spend (
  dated TEXT NOT NULL,            -- when the call was made
  pass_name TEXT NOT NULL,        -- 'triage' | 'stance'
  model TEXT NOT NULL,
  calls INTEGER NOT NULL DEFAULT 1,
  input_tokens INTEGER, output_tokens INTEGER,
  cache_read_tokens INTEGER, cache_write_tokens INTEGER
);
CREATE TABLE IF NOT EXISTS gaps (edition TEXT, feed TEXT, detail TEXT);
-- The UNIQUE index on gaps is NOT created here. Every store in existence
-- already holds duplicates, and CREATE UNIQUE INDEX throws against them --
-- inside executescript, which fails init_db, which kills every tool that
-- opens the store. It is applied by _migrate_gaps() below, after the
-- duplicates are removed.
CREATE TABLE IF NOT EXISTS discards (edition TEXT, item_id TEXT, title TEXT, matched_terms TEXT);
-- Ireland (23 December 2026): one row per day tools/ie_judgments.py asked
-- judgments.courts.ie, so it asks at most once a day (the access described to
-- the Courts Service). Switched off until their written yes.
CREATE TABLE IF NOT EXISTS ie_official_reads (date TEXT PRIMARY KEY, requests INTEGER NOT NULL,
  rows INTEGER NOT NULL, gaps INTEGER NOT NULL, at TEXT NOT NULL);
-- Government consultations and publications on our ground, every country
-- edition but the UK (whose own table is govuk_docs): one shared table keyed
-- (cc, doc_id), filled by tools/country_gov_docs.py through src/gov_docs.py and
-- one reader per country (src/gov_doc_sources/<cc>.py), 16 October 2026.
-- A consultation (or call for evidence, or draft regulation or bill out for
-- comment) with a closing_date is a DEADLINE row in the country countdown;
-- src/gov_docs.DEADLINE_TYPES lists the doc_types that count.
CREATE TABLE IF NOT EXISTS gov_docs (
  cc TEXT NOT NULL,               -- 'de', 'fr', 'us', ...
  doc_id TEXT NOT NULL,           -- '<source>:<the source's own id>'
  title TEXT NOT NULL,            -- verbatim, native language
  doc_type TEXT,                  -- consultation / call_for_evidence / regulation_draft /
                                  -- bill_draft / regulation / law / publication / guidance /
                                  -- statistics / report / press_release / consultation_outcome
  body TEXT,                      -- ministry or agency, as printed
  published TEXT,                 -- ISO date published (or opened for comment)
  closing_date TEXT,              -- ISO date responses close (NULL: none published)
  url TEXT,
  areas TEXT,                     -- JSON list of area numbers (the country's taxonomies)
  matched_terms TEXT,             -- JSON list
  tier INTEGER,
  first_seen TEXT NOT NULL,
  last_seen TEXT NOT NULL,
  source TEXT,                    -- the reader's short code ('bmj', 'boe', 'fr-api')
  summary TEXT,                   -- the source's own description, verbatim, capped
  status TEXT,                    -- the source's own word ('open', 'En cours', ...)
  watch_keys TEXT,                -- JSON: watchlist keys at collection
  PRIMARY KEY (cc, doc_id)
);
CREATE INDEX IF NOT EXISTS gov_docs_close ON gov_docs (cc, closing_date);
-- Every page src/gov_docs.py has read for a text match (18 October 2026),
-- matched or not, so a document is read again only when its date changes.
CREATE TABLE IF NOT EXISTS gov_doc_text_reads (
  cc TEXT NOT NULL,
  doc_id TEXT NOT NULL,
  published TEXT,
  read_on TEXT NOT NULL,
  matched INTEGER NOT NULL,
  PRIMARY KEY (cc, doc_id)
);
CREATE TABLE IF NOT EXISTS gov_doc_runs (
  cc TEXT NOT NULL,
  source TEXT NOT NULL,
  run_date TEXT NOT NULL,
  ok INTEGER NOT NULL,            -- 1 read in full, 0 partial or failed
  listed INTEGER,                 -- items the source listed in the window
  kept INTEGER,                   -- of which on our ground (stored)
  note TEXT,                      -- the gaps, or the source's own note
  PRIMARY KEY (cc, source, run_date)
);
-- Secondary legislation on our ground, every country edition but the UK
-- (whose SIs are items rows with their steps in extra): one shared design,
-- src/secondary_leg.py, one adapter per country
-- (src/secondary_leg_sources/<cc>.py), 19 October 2026. A step of a
-- DEADLINE_STEPS kind (comment_closes, scrutiny_deadline) is a DEADLINE row
-- in the country countdown (secondary_leg.deadline_rows).
CREATE TABLE IF NOT EXISTS sec_leg (
  cc TEXT NOT NULL,
  inst_id TEXT NOT NULL,          -- '<source>:<the source's own id>'
  title TEXT NOT NULL,            -- verbatim, native language
  kind TEXT,                      -- the source's own word: 'Legislative instrument', 'SOR', 'Proposed Rule'
  body TEXT,                      -- the department, agency or maker, as printed
  url TEXT,
  procedure TEXT,                 -- the scrutiny route in words; NULL where none exists
  stage TEXT,                     -- the latest step (secondary_leg.STAGE_ORDER)
  stage_date TEXT,
  deadline TEXT,                  -- the soonest deadline step still ahead
  deadline_kind TEXT,             -- comment_closes / scrutiny_deadline
  status TEXT,                    -- a line read from the steps only
  areas TEXT,                     -- JSON list (the underlying collector's classification)
  matched_terms TEXT,
  tier INTEGER,
  watch_keys TEXT,
  refs TEXT,                      -- JSON: the ids it was built from (gov_docs, gazette, docket)
  source TEXT,
  first_seen TEXT NOT NULL,
  last_seen TEXT NOT NULL,
  PRIMARY KEY (cc, inst_id)
);
CREATE TABLE IF NOT EXISTS sec_leg_steps (
  cc TEXT NOT NULL,
  inst_id TEXT NOT NULL,
  step TEXT NOT NULL,             -- secondary_leg.STEPS
  date TEXT NOT NULL,             -- ISO; '' when no source printed one
  house TEXT NOT NULL DEFAULT '', -- 'House', 'Senate', ... ; '' for none
  detail TEXT,                    -- the source's own words
  url TEXT,
  source TEXT,
  first_seen TEXT,
  PRIMARY KEY (cc, inst_id, step, date, house)
);
CREATE INDEX IF NOT EXISTS sec_leg_steps_date ON sec_leg_steps (cc, step, date);
CREATE TABLE IF NOT EXISTS sec_leg_runs (
  cc TEXT NOT NULL,
  source TEXT NOT NULL,
  run_date TEXT NOT NULL,
  ok INTEGER NOT NULL,
  listed INTEGER,
  kept INTEGER,
  note TEXT,
  PRIMARY KEY (cc, source, run_date)
);
"""
SCHEMA = SCHEMA + ";\n".join((BRIEF_STAGE_WATCH_SQL, BRIEF_EVALUATE_SQL, MEMBER_POSTS_SQL, SOCIAL_SEEN_SQL, SOCIAL_SCAN_SQL, ON_RECORD_CHECKS_SQL, MP_ADS_SQL, MP_AD_PAGES_SQL, MP_AD_CHECKS_SQL, AD_SPEND_SQL, LOBBYING_SQL, TARGET_ASKS_SQL, TARGET_SNAPSHOTS_SQL, OPPOSITION_ITEMS_SQL, OPPOSITION_ECHOES_SQL, PETITION_ALERTS_SQL, RESPONSE_DRAFTS_SQL, RESPONSE_GUIDES_SQL)) + ";\n"


# NOT SENT IS NOT A GAP (22 November 2026, Chris: "Yes, quiet them"). A
# request a client refused to send because this run's request cap was spent,
# or because the host had already refused us and was closed (src/http.py
# HostClosed: "<host> not asked: ..."; a job-wide close: "closed earlier in
# this job"), is a deferral: the refusals that closed the host are recorded
# as gaps themselves and the [breaker] line says it once. Recorded one by
# one they buried real outages: 5,187 of November's 21,805 gap rows, 652 in
# one day from Hungary's history backfill alone.
_DEFERRED = __import__("re").compile(
    r"not asked: (request cap \d+ reached for this run|refused \d+ request\(s\) in a row"
    r"|closed earlier in this job|never requested by)"
    r"|closed earlier in this job \(")


def deferred(detail):
    """True when `detail` is a request never sent (see _DEFERRED)."""
    return bool(_DEFERRED.search(str(detail or "")))


def record_gap(conn, feed, detail, edition=None):
    """Persist one gap AND print it. Returns the row's detail.

    A gap is a source that did not answer, or answered without the field we
    needed. Printing it makes the run log honest; the row makes it
    queryable afterwards, which is the difference between "I remember that
    week being bad" and knowing which feed failed and when.

    Written once here because it was written twice already -- Holyrood kept
    a private copy and the Senedd tools inlined the INSERT -- while the NI
    tools collected gaps in a list, printed them, and persisted nothing. The
    health summary greps the logs, so nothing was hidden; nothing was
    recoverable either.
    """
    import datetime as _dt
    if deferred(detail):
        print("  [deferred] {0}: {1}".format(feed, detail))
        return detail
    conn.execute(
        "INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?, ?, ?)",
        (edition or _dt.date.today().isoformat(), feed, str(detail)))
    conn.commit()
    print("  [gap] {0}: {1}".format(feed, detail))
    return detail


def record_gaps(conn, feed, details, edition=None):
    """Persist a collected list of gaps, printing each. Returns the count.

    The NI tools gather gaps as they go and report at the end, so they need
    the plural form; nothing else changes about how they read.
    """
    details = [d for d in details or [] if not deferred(d)]
    for detail in details:
        conn.execute(
            "INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?, ?, ?)",
            (edition or __import__("datetime").date.today().isoformat(),
             feed, str(detail)))
    conn.commit()
    return len(details)


# Tables the schema is expected to create; used by init verification and tests.
TABLES = (
    "campaign_performance",
    "looker_campaigns",
    "items",
    "sweep_log",
    "petitions",
    "petition_snapshots",
    "bill_amendments",
    "hansard_sections",
    "dv_petitions",
    "dv_petition_snapshots",
    "judge_verdicts",
    "bills_board",
    "members",
    "member_service",
    "member_party",
    "member_contact",
    "member_post",
    "member_seat",
    "committee_attendance",
    "appg_officers",
    "member_interest",
    "cv_divisions",
    "cv_votes",
    "clause_text",
    "amendment_text",
    "amendment_text_tries",
    "pq_answers",
    "mp_alignment",
    "mp_defiance",
    "mp_events",
    "pq_link",
    "edm_signatures",
    "editions",
    "gaps",
    "discards",
    "ie_official_reads",
    "upr_recommendations",
    "un_calendar",
    "un_documents",
    "un_votes",
    "un_resolutions",
    "eu_debate_turns",
    "eu_council_acts",
    "eu_council_positions",
    "un_state_votes",
    "un_speeches",
    "un_missions",
    "un_diplomats",
    "un_people",
    "un_delegates",
    "un_upr_recs",
    "sp_items",
    "sp_members",
    "sp_affiliations",
    "sp_divisions",
    "sp_votes",
    "sp_events",
    "sp_bills",
    "sp_supports",
    "sd_items",
    "sd_members",
    "ni_marshalled",
    "la_members",
    "la_items",
    "la_divisions",
    "la_votes",
    "la_speeches",
    "uk_council_meetings",
    "uk_council_moments",
    "uk_council_videos",
    "uk_court_rulings",
    "fcl_read",
    "member_aliases",
    "source_runs",
    "sd_divisions",
    "sd_votes",
    "sd_events",
    "sd_bills",
    "sp_committees",
    "sd_committees",
    "dg_consultations",
    "eu_consultations",
    "eu_dossiers",
    "eu_dossier_events",
    "eu_agenda",
    "eu_texts",
    "eu_meps",
    "eu_divisions",
    "eu_votes",
    # Canada (tools/ca_*.py). Created by src/ca_store.ensure_schema, which
    # init_db calls: the Canadian tables stayed out of the shared schema while
    # they were groundwork, and the "every table written is declared" test in
    # tests/test_db.py caught that they were therefore never declared at all.
    "ca_members",
    "ca_gov_posts",          # 28 October 2026, tools/pull_ca_ministers.py
    "ca_gov_pm_roles",
    "ca_shadow_posts",
    "ca_divisions",
    "ca_votes",
    "ca_bills",
    "ca_sittings",
    "ca_house_calendar",     # 29 October 2026, tools/pull_ca_house_calendar.py
    "ca_senate_calendar",    # 17 December 2026, tools/pull_ca_senate_calendar.py
    "ca_speeches",
    "ca_speaker_roles",
    "ca_openparl_politicians",
    "ca_openparl_committees",
    "ca_openparl_meetings",
    "ca_openparl_qbackfill",
    "ca_openparl_qsessions",
    "ca_openparl_meeting_studies",
    "ca_house_business",
    "ca_house_business_read",
    "ca_parlinfo_ids",
    "ca_elections",                   # the Elections page (28 October 2026, tools/ca_elections.py)
    "ca_election_results",
    "ca_petitions",
    "ca_senators",
    "ca_gazette_issues",
    "ca_gazette_items",
    "ca_committee_meetings",
    "ca_testimony",
    "ca_senate_sittings",
    "ca_committee_reports",
    # United States Congress (tools/us_rollcalls.py), created by
    # src/us_store.ensure_schema -- declared from day one.
    "us_members",
    "us_gov_posts",          # 29 October 2026, tools/pull_us_ministers.py
    "us_bills",
    "us_cosponsors",
    "us_divisions",
    "us_votes",
    # Australia's Federal Parliament (tools/au_rollcalls.py), created by
    # src/au_store.ensure_schema -- declared from day one.
    "au_members",
    "au_offices",
    "au_bills",
    "au_divisions",
    "au_votes",
    "au_hansard_files",
    # Australia's week ahead (tools/au_schedule.py, 9 October 2026), same module.
    "au_instruments",
    "au_sitting_days",
    "au_parliaments",
    # The Constituencies page (tools/pull_au_seat_results.py, 29 October 2026), same module.
    "au_seat_results",
    "au_seat_events",
    # The House's business from HouseLive (tools/au_schedule.py, 20 October 2026).
    "au_house_business",
    # The Ministry and the shadow ministry (tools/pull_au_ministers.py, 29 October 2026), same module.
    "au_ministries",
    "au_gov_posts",
    # Ministers of the EU and the European editions (tools/pull_intl_ministers.py,
    # 29 October 2026), created by src/intl_ministers.ensure_schema.
    "gov_posts_intl",
    "gov_posts_intl_reads",
    # Committees: the Handbook's and the Hansard's (tools/au_committees.py, 29 October 2026), same module.
    "au_committees",
    "au_committee_members",
    "au_committee_events",
    "au_committee_days",
    # Australian debates (tools/au_debates.py, 9 October 2026), same module.
    "au_speeches",
    "au_debate_days",
    # The Elections page (tools/pull_au_elections.py, 29 October 2026), same module.
    "au_elections",
    "au_election_results",
    # Petitions from the Hansard (tools/au_petitions.py, 29 October 2026), same module.
    "au_petition_days",
    "au_petition_responses",
    # Australia's states and territories (tools/au_states.py, 13 October
    # 2026): bills with their stage, Acts, NSW divisions and members, created
    # by src/au_states_store.ensure_schema.
    "aus_bills",
    "aus_bill_events",
    "aus_acts",
    "aus_divisions",
    "aus_votes",
    "aus_members",
    "aus_hansard_days",
    "aus_reads",
    "aus_nt_records",
    # The week ahead (tools/us_schedule.py, 9 October 2026).
    "us_schedule",
    "us_meetings",
    "us_witnesses",           # each House meeting's witnesses (24 November 2026)
    "us_schedule_weeks",
    "us_elections",           # the Elections page (29 October 2026, tools/us_elections.py)
    # The US executive and the Supreme Court (9 October 2026):
    # tools/us_federal_register.py and tools/us_courts.py, same module.
    "us_fr_documents",
    "us_court_cases",
    "us_court_orders",
    # The Congressional Record (tools/us_record.py, phase 3a, 9 October
    # 2026), same module.
    "us_record_days",
    "us_record_speeches",
    "us_record_bills",
    # Rules received under the Congressional Review Act (src/us_cra.py, 23
    # October 2026: Chris, parity for the leaders), same module.
    "us_cra_receipts",
    "us_cra_days",
    # The Constituencies pages (29 October 2026, tools/pull_us_seat_results.py), same module.
    "us_house_roll",
    "us_seat_terms",
    "us_seat_results",
    # The fifty state legislatures (tools/us_states.py, 9 October 2026),
    # created by src/us_states_store.ensure_schema.
    "uss_sessions",
    "uss_bills",
    "uss_actions",
    "uss_sponsors",
    "uss_votes",
    "uss_vote_people",
    "uss_people",
    "uss_people_past",
    "uss_vote_links",
    "uss_api_ledger",
    # Alternative sources for the states (13 October 2026): LegiScan and the
    # states' own feeds, same module.
    "uss_bill_sources",
    "uss_source_ledger",
    # The bills' printed versions, amendments and digests (20 December 2026).
    "uss_documents",
    # Ireland, the Oireachtas (tools/ie_rollcalls.py), created by
    # src/ie_store.ensure_schema -- declared from day one.
    "ie_members",
    "ie_member_parties",
    "ie_bills",
    "ie_sponsors",
    "ie_bill_debates",
    "ie_divisions",
    "ie_votes",
    "ie_gov_posts",           # the Ministers page (29 October 2026, tools/pull_ie_ministers.py)
    "ie_spokespeople",
    # Ireland phase 2 (tools/ie_questions.py, ie_debates.py, ie_schedule.py).
    "ie_questions",
    "ie_speeches",
    "ie_testimony",
    "ie_windows",
    "ie_elections",           # the Elections page (29 October 2026, tools/ie_elections.py)
    "ie_schedule",
    "ie_schedule_days",
    "ie_seat_holders",        # the Constituencies page (29 October 2026, tools/pull_ie_seat_history.py)
    "ie_seat_results",
    "ie_seat_articles",
    # Austria's Parliament (tools/at_rollcalls.py), created by
    # src/at_store.ensure_schema -- declared from day one.
    "at_members",
    "at_items",
    "at_divisions",
    "at_votes",
    # Austria's nine Landtage (tools/at_landtage.py, AT6), created by
    # src/atl_store.ensure_schema -- declared from day one.
    "atl_items",
    # The UK edition's civic layer (16 October 2026): e-petitions
    # (tools/uk_petitions.py) and GOV.UK consultations and publications
    # (tools/govuk_docs.py), created by src/uk_civic_store.ensure_schema.
    "uk_petitions",
    "uk_petition_counts",
    "govuk_docs",
    "govuk_text_reads",     # texts read for a match (18 October 2026)
    "uk_civic_runs",
    "stats_releases",       # official statistics calendar (tools/stats_watch.py, 22 October 2026)
    "atl_reads",
    "atl_votes",            # Land votes by Klub, phase 2 (28 October 2026)
    # The Netherlands' Tweede Kamer (tools/nl_rollcalls.py), created by
    # src/nl_store.ensure_schema -- declared from day one.
    "nl_fracties",
    "nl_members",
    "nl_zaken",
    "nl_divisions",
    "nl_votes",
    # The Eerste Kamer (NL4, 10 October 2026; tools/nl_eerstekamer.py).
    "nl_ek_bills",
    "nl_ek_divisions",
    "nl_ek_votes",
    # Poland's Sejm (tools/pl_rollcalls.py), created by
    # src/pl_store.ensure_schema -- declared from day one.
    "pl_members",
    "pl_prints",
    "pl_processes",
    "pl_divisions",
    "pl_votes",
    # Hungary's official gazette, the Magyar Közlöny (tools/hu_gazette.py,
    # phase 0), created by src/hu_store.ensure_schema -- declared from day one.
    "hu_gazette_issues",
    "hu_gazette_entries",
    # The Országgyűlés's record (HU7, 10 October 2026): members, papers,
    # recorded votes and positions, loaded once from karzat's open data
    # (tools/hu_karzat_backfill.py) until the W-API token arrives (HU1).
    "hu_members",
    "hu_papers",
    "hu_divisions",
    "hu_votes",
    "hu_sources",
    # The W-API (20 October 2026, tools/hu_rollcalls.py): a paper's events
    # and the term's sitting days.
    "hu_paper_events",
    "hu_sittings",
    # Every mandate of every term and the dated groups, from each member's
    # kepviselo record (20 October 2026, the earlier-terms fill).
    "hu_mandates",
    "hu_group_spells",
    # The committees, their seats (into mi_groups) and their meeting
    # invitations (21 October 2026, UK-parity package 7, the W-API's bizottsag).
    "hu_committees",
    "hu_committee_meetings",
    # Earlier terms' papers (15 December 2026, tools/hu_past_papers.py).
    "hu_past_papers",
    "hu_past_paper_months",
    # Italy's Parliament (tools/it_rollcalls.py), created by
    # src/it_store.ensure_schema -- declared from day one.
    "it_members",
    "it_bills",
    "it_divisions",
    "it_votes",
    # IT3 (12 October 2026): the regional councils (tools/it_regions.py).
    "it_reg_acts",
    # The Senate's amendment texts (12 October 2026, tools/it_senato_amendments.py).
    "it_senate_amendments",
    "it_senate_amendment_votes",
    "it_senate_amend_acts",
    # Bill articles for Italian votes (25 December 2026, src/it_article_texts.py).
    "it_bill_articles",
    "it_article_votes",
    # The Constituencies page (tools/pull_it_seat_results.py, 29 October 2026), src/it_store.py.
    "it_seat_results",
    "it_seat_lists",
    "it_seat_events",
    # The Camera's sitting records read (tools/it_stenografici.py, 11 December 2026).
    "it_steno_sittings",
    # Swiss Federal Assembly (tools/ch_rollcalls.py), created by
    # src/ch_store.ensure_schema -- declared from day one.
    "ch_members",
    "ch_sessions",
    "ch_businesses",
    "ch_divisions",
    "ch_votes",
    # CH7 (13 October 2026): the cantonal parliaments (tools/ch_cantons.py).
    "ch_canton_acts",
    "ch_canton_divisions",
    # 13 October 2026: members' votes in Basel-Stadt and Thurgau (written permissions).
    "ch_canton_votes",
    "ch_canton_divisions_set_aside",  # duplicate rows, kept (src/votes_set_aside.py, 11 December 2026)
    # 29 October 2026: the committees' press releases (tools/ch_committee_releases.py).
    "ch_committee_releases",
    "ch_committee_decisions",
    # Belgium's federal Chamber (tools/be_rollcalls.py), created by
    # src/be_store.ensure_schema -- declared from day one.
    "be_members",
    "be_member_terms",
    "be_senators",
    "be_dossiers",
    "be_sittings",
    "be_divisions",
    "be_votes",
    # Belgium's community and regional parliaments (tools/be_regions.py, 13
    # October 2026), created by src/be_regions_store.ensure_schema.
    "ber_docs",
    "ber_votes",
    "ber_positions",
    "ber_members",
    "ber_reads",
    # France's Assemblee nationale (tools/fr_rollcalls.py), created by
    # src/fr_store.ensure_schema -- declared from day one.
    "fr_members",
    "fr_groups",
    "fr_dossiers",
    "fr_divisions",
    "fr_votes",
    # The Senat (FR5, 10 October 2026; tools/fr_senat.py).
    "fr_senat_dossiers",
    "fr_senat_dump",
    "fr_bulk_seen",               # the AN bulk zips last archived (12 November 2026)
    # Portugal's Assembleia da Republica (tools/pt_rollcalls.py), created by
    # src/pt_store.ensure_schema -- declared from day one.
    "pt_members",
    "pt_initiatives",
    "pt_authors",
    "pt_divisions",
    "pt_group_votes",
    "pt_votes",
    # X8 constitutional courts (tools/<cc>_courts.py; src/courts.py), created
    # by each country's store module -- declared from day one.
    "pt_rulings",
    "pl_rulings",                 # tools/country_courts.py (parity package 6)
    "mx_rulings",                 # tools/country_courts.py (parity package 6)
    "ar_rulings",                 # tools/country_courts.py (parity package 6)
    "br_rulings",                 # tools/country_courts.py (parity package 6)
    # The Elections page (tools/pull_br_elections.py, 29 October 2026), src/br_store.py.
    "br_elections",
    "br_election_totals",
    "br_election_results",
    "ie_rulings",                 # tools/country_courts.py (parity package 6)
    "ch_rulings",                 # tools/country_courts.py (parity package 6)
    # The Constituencies page (tools/pull_ch_seat_results.py, 29 October 2026), src/ch_store.py.
    "ch_seat_parties",
    "ch_seat_results",
    "ch_seat_events",
    "hr_rulings",                 # tools/country_courts.py (parity package 6)
    "sk_rulings",                 # tools/country_courts.py (parity package 6)
    "hu_rulings",                 # tools/country_courts.py (parity package 6)
    "be_rulings",                 # tools/country_courts.py (parity package 6)
    "it_rulings",                 # tools/country_courts.py (parity package 6)
    "at_rulings",                 # tools/country_courts.py (parity package 6)
    "nl_rulings",                 # tools/country_courts.py (parity package 6)
    "es_rulings",                 # tools/country_courts.py (parity package 6)
    "fr_rulings",                 # tools/country_courts.py (parity package 6)
    # Slovakia's Národná rada (tools/sk_rollcalls.py), created by
    # src/sk_store.ensure_schema -- declared from day one.
    "sk_members",
    "sk_bills",
    "sk_divisions",
    "sk_votes",
    "sk_interpellations",
    "sk_slovlex",                 # tools/sk_slovlex.py (Slov-Lex, parity package 17)
    # Croatia's Sabor (tools/hr_rollcalls.py), created by
    # src/hr_store.ensure_schema -- declared from day one.
    "hr_members",
    "hr_items",
    "hr_divisions",
    "hr_votes",
    "hr_transcripts",      # party history from transcripts (X6, 10 October 2026)
    "hr_party_seen",
    # Spain's Congreso de los Diputados (tools/es_rollcalls.py), created by
    # src/es_store.ensure_schema -- declared from day one.
    "es_members",
    "es_initiatives",
    "es_divisions",
    "es_votes",
    "es_vote_days",
    "es_senators",                # the Senado's senators, tools/es_senado.py (11 December 2026)
    # Spain's regional layer (tools/es_regions.py, 12 October 2026): the
    # communities' laws from the BOE and the regional parliaments' bills in
    # passage, created by src/es_regions_store.ensure_schema.
    "esr_laws",
    "esr_bills",
    "esr_reads",
    "esr_members",                # regional deputies and parties, tools/esr_members.py (4 December 2026)
    "esr_speeches",               # regional speeches on our ground, tools/esr_chamber.py (11 December 2026)
    "esr_questions",              # regional questions on our ground, tools/esr_questions.py (11 December 2026)
    "esr_record_reads",           # the regional transcripts read, tools/esr_chamber.py
    # Poland's regional layer (tools/pl_regions.py, 13 October 2026): the
    # sixteen sejmiki's acts from the voivodeship journals and the sejmiki's
    # own registers, created by src/pl_regions_store.ensure_schema.
    "plr_acts",
    "plr_reads",
    # Brazil's National Congress (tools/br_rollcalls.py), created by
    # src/br_store.ensure_schema -- declared from day one.
    "br_members",
    "br_bills",
    "br_divisions",
    "br_votes",
    "br_orientations",
    # The Ministers of State (tools/pull_br_ministers.py, 29 October 2026), same module.
    "br_gov_posts",
    # Brazil's state assemblies (tools/br_states.py, 13 October 2026): the
    # bills, votes and members the readable Assembleias publish, created by
    # src/brs_store.ensure_schema.
    "brs_bills",
    "brs_votes",
    "brs_positions",
    "brs_members",
    "brs_reads",
    # Chile's National Congress (tools/cl_rollcalls.py), created by
    # src/cl_store.ensure_schema -- declared from day one.
    "cl_members",
    "cl_party_spells",
    "cl_bills",
    "cl_divisions",
    "cl_votes",
    "cl_resolutions",            # 23 October 2026: the Cámara's proyectos de resolución
    "cl_rulings",                # 22 December 2026: tools/cl_tc_rulings.py
    "cl_votes_set_aside",  # duplicate rows, kept (src/votes_set_aside.py, 11 December 2026)
    # Dominican Republic Congress (tools/do_rollcalls.py), created by
    # src/do_store.ensure_schema -- declared from day one.
    "do_members",
    "do_bills",
    "do_sessions",
    "do_divisions",
    "do_votes",
    "do_senate_actas",           # 19 November 2026: Senate actas read (tools/do_senate_actas.py)
    # El Salvador's Asamblea Legislativa (tools/sv_rollcalls.py), created by
    # src/sv_store.ensure_schema -- declared from day one.
    "sv_members",
    "sv_sessions",
    "sv_dictamenes",
    "sv_piezas",
    "sv_divisions",
    "sv_votes",
    "sv_vote_days",
    # Peru's Congress (tools/pe_rollcalls.py), created by
    # src/pe_store.ensure_schema -- declared from day one.
    "pe_members",
    "pe_bills",
    "pe_divisions",
    "pe_votes",
    "pe_vote_files",
    "pe_rulings",
    "pe_vote_ocr",
    "pe_regional_norms",
    "pe_questions",                 # tools/pe_questions.py (20 October 2026)
    "pe_roster_docs",               # tools/pe_congress_roster.py (10 December 2026)
    "pe_bill_docs",                 # tools/pe_congress_roster.py --bill-authors (18 December 2026)
    "pe_votes_inferred_links",      # tools/pe_congress_roster.py link_one_absent (18 December 2026)
    "pe_votes_split",               # 2026 rows that ran members together, as stored (16 December 2026)
    "pe_divisions_set_aside",  # the same for whole vote records (13 December 2026)
    "pe_votes_set_aside",  # duplicate rows, kept (src/votes_set_aside.py, 11 December 2026)
    # The Latam edition's ministers, Peru and Uruguay (tools/pull_latam_ministers.py,
    # 29 October 2026), created by src/latam_ministers.ensure_schema.
    "latam_gov_posts",
    # Ecuador's Asamblea Nacional (tools/ec_rollcalls.py), created by
    # src/ec_store.ensure_schema -- declared from day one.
    "ec_members",
    "ec_roster",
    "ec_divisions",
    "ec_votes",
    "ec_rulings",
    # Guatemala's Congreso de la República (tools/gt_rollcalls.py), created
    # by src/gt_store.ensure_schema -- declared from day one.
    "gt_members",
    "gt_initiatives",
    "gt_sessions",
    "gt_divisions",
    "gt_votes",
    # Mexico's Chamber of Deputies (tools/mx_rollcalls.py), created by
    # src/mx_store.ensure_schema -- declared from day one.
    "mx_members",
    "mx_iniciativas",
    "mx_divisions",
    "mx_votes",
    "mx_reservas",                  # tools/mx_reservas.py (20 October 2026; GitHub-side)
    # tools/mx_gaceta.py (23 October 2026; GitHub-side): the actas' seat
    # changes, the SITL curricula, and (chamber_store, kind 'proposicion')
    # the proposiciones con punto de acuerdo.
    "mx_seat_events",
    "mx_profiles",
    "mx_questions",
    "mx_speeches",                  # tools/mx_chamber.py (29 October 2026; GitHub-side)
    "mx_record_reads",
    # The Senate, from Gobernación's SIL (tools/mx_senate.py, 25 November 2026; Mac Mini).
    "mx_sen_members",
    "mx_sen_divisions",
    "mx_sen_votes",
    "mx_sen_reads",
    # Mexico's 32 state congresses (tools/mxs_collect.py, 12 October 2026),
    # created by src/mxs_store.ensure_schema -- declared from day one.
    "mxs_items",
    "mxs_reads",
    # Argentina's National Congress (tools/ar_rollcalls.py), created by
    # src/ar_store.ensure_schema -- declared from day one.
    "ar_members",
    "ar_bills",
    "ar_divisions",
    "ar_votes",
    "ar_reads",                     # Orden del Día links, finished Senate years (21 October 2026)
    "ar_news",                      # Parlamentario.com headlines (tools/ar_news.py, 19 November 2026)
    # Argentina's provincial layer (tools/ar_regions.py, 13 October 2026):
    # the 24 jurisdictions' laws (SAIJ) and four legislatures' bills,
    # created by src/ar_regions_store.ensure_schema.
    "arp_laws",
    "arp_bills",
    "arp_reads",
    # Colombia's Congress (tools/co_rollcalls.py), created by
    # src/co_store.ensure_schema -- declared from day one.
    "co_bills",
    "co_members",
    "co_attendance",
    "co_divisions",
    "co_votes",
    "co_votes_set_aside",  # duplicate rows moved out, kept (src/votes_set_aside.py)
    "co_rulings",
    "co_gacetas",
    "co_registers",
    # Bolivia's Asamblea Legislativa Plurinacional (tools/bo_rollcalls.py),
    # created by src/bo_store.ensure_schema -- declared from day one.
    "bo_members",
    "bo_bills",
    "bo_bill_changes",
    "bo_questions",
    "bo_divisions",                 # rolls called aloud (tools/bo_chamber.py, 13 December 2026)
    "bo_votes",
    # Panama's Asamblea Nacional (tools/pa_rollcalls.py), created by
    # src/pa_store.ensure_schema -- declared from day one. No votes table:
    # the Asamblea publishes no per-member votes (docs/panama-scope.md).
    "pa_members",
    "pa_bills",
    "pa_bill_stages",
    "pa_agenda",
    "pa_agenda_items",
    "pa_tallies",                   # tools/pa_tallies.py (20 October 2026)
    "pa_tallies_read",              # how far its backfill has read (tools/pa_tallies.py)
    # The Latam edition's results by electoral area (tools/pull_latam_seat_results.py,
    # 29 October 2026), created by src/latam_constituencies.ensure_schema.
    "latam_seat_results",
    # Honduras's Congreso Nacional (tools/hn_rollcalls.py), created by
    # src/hn_store.ensure_schema -- declared from day one.
    "hn_members",
    "hn_sessions",
    "hn_agenda_items",
    "hn_bills",
    "hn_news",
    "hn_gazette",
    "hn_divisions",                 # the voting board of 2012 and 2013 (tools/hn_votes.py)
    "hn_votes",
    "hn_att_sittings",              # the conference reports of 2012 to 2018 (tools/hn_attendance.py)
    "hn_attendance",
    # Uruguay (tools/uy_rollcalls.py), created by
    # src/uy_store.ensure_schema -- declared from day one.
    "uy_members",
    "uy_questions",
    "uy_sittings",
    "uy_laws",
    "uy_diario_reads",
    "uy_diario_votes",
    "uy_named_divisions",           # votes the Cámara called by name (src/uy_named.py, 16 December 2026)
    "uy_named_votes",
    "uy_named_reads",
    "uy_decrees",
    # The Latam edition's election results (tools/pull_latam_elections.py,
    # 29 October 2026), created by src/latam_elections.ensure_schema.
    "latam_election_results",
    # The Latam monitor's light checks (tools/ve_news.py, tools/nic_gaceta.py),
    # created by src/latam_store.ensure_schema -- declared from day one.
    "ve_news",
    "ve_rulings",
    "nic_gazette_issues",
    "nic_gazette_items",
    # What was said and asked in the chamber in the new country editions
    # (parity layer 5, 10 October 2026; tools/<cc>_chamber.py), created by src/chamber_store.ensure_schema for
    # every code in chamber_store.COUNTRIES -- declared from day one.
    "nl_speeches",
    "nl_questions",
    "nl_record_reads",
    "ch_speeches",
    "ch_record_reads",
    "at_speeches",
    "at_record_reads",
    "pl_questions",
    "pl_speeches",
    "pl_record_reads",
    "fr_speeches",
    "fr_questions",
    "fr_record_reads",
    # The Constituencies page (tools/pull_fr_seat_results.py, 29 October 2026), src/fr_store.py.
    "fr_seat_results",
    "fr_seat_totals",
    "fr_seat_events",
    "br_questions",
    "br_speeches",
    "br_record_reads",
    # The Constituencies page (tools/pull_br_seat_results.py, 29 October 2026), src/br_store.py.
    "br_seat_results",
    "br_seat_parties",
    "br_seat_events",
    "pt_questions",
    "pt_record_reads",
    "be_speeches",
    "be_record_reads",
    # Remaining speech coverage (11 October 2026, branch gaps-speeches).
    "hr_speeches",
    "hr_record_reads",
    "sk_speeches",
    "sk_record_reads",
    # Written questions, for the government's answers (19 October 2026,
    # src/pq_answers.py): Belgium's and Croatia's added to their chamber
    # collectors, and Canada's Order Paper questions (tools/ca_chamber.py).
    "be_questions",
    "hr_questions",
    "ca_questions",
    "ca_record_reads",
    # Parity packages 10 and 11 (21 October 2026, branch speeches-questions):
    # Italy, Argentina and Hungary join; Portugal gains speeches.
    "it_speeches",
    "it_questions",
    "it_record_reads",
    # The Dominican Republic's Cámara de Diputados speeches (13 November 2026,
    # tools/do_chamber.py).
    "do_speeches",
    "do_record_reads",
    # Guatemala's plenary speeches from the Diario de Sesiones (19 November
    # 2026, tools/gt_chamber.py).
    # Peru's plenary speeches from the Diario de los Debates (10 December
    # 2026, tools/pe_chamber.py).
    "pe_speeches",
    "pe_record_reads",
    # Uruguay's, from the Diario de Sesiones (13 December 2026, tools/uy_chamber.py).
    "uy_speeches",
    # Panama's, from Legispan's actas (13 December 2026, tools/pa_chamber.py).
    "pa_speeches",
    "pa_record_reads",
    # Chile's, from the BCN's session diaries (13 December 2026, tools/cl_chamber.py).
    "cl_speeches",
    # Ecuador's, from its archive's minutes (13 December 2026, tools/ec_chamber.py).
    "ec_speeches",
    "ec_record_reads",
    # Bolivia's, from El Redactor (13 December 2026, tools/bo_chamber.py).
    "bo_speeches",
    "bo_record_reads",
    # Honduras's, from the actas C-Libre published (13 December 2026, tools/hn_chamber.py).
    "hn_speeches",
    "hn_record_reads",
    "cl_record_reads",
    "uy_record_reads",
    # Colombia's, from the Gaceta del Congreso (13 December 2026, tools/co_chamber.py).
    "co_speeches",
    "co_record_reads",
    "gt_speeches",
    "gt_record_reads",
    "gt_rulings",            # 22 December 2026: tools/gt_cc_gacetas.py
    "gt_diario_votes",       # the votes the Diario prints, with their texts (tools/gt_chamber.py)
    "ar_speeches",
    "ar_questions",
    "ar_record_reads",
    "hu_speeches",
    "hu_record_reads",
    "pt_speeches",
    # The new countries' week ahead (tools/country_agenda.py), one table for
    # every country keyed (cc, item_id), created by src/agenda.ensure_schema
    # -- declared from day one.
    "country_agenda",
    "country_agenda_runs",
    # The new countries' petitions and consultations (tools/country_petitions.py,
    # 11 October 2026), one table for every country keyed (cc, item_id), created
    # by src/petitions.ensure_schema -- declared from day one.
    "country_petitions",
    "country_petition_snapshots",
    "country_petition_runs",
    # Government consultations and publications for every country edition
    # but the UK (tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026).
    "gov_docs",
    "gov_doc_runs",
    "gov_doc_text_reads",
    # Secondary legislation for every country edition but the UK
    # (tools/country_secondary_leg.py, src/secondary_leg.py, 19 October 2026).
    "sec_leg",
    "sec_leg_steps",
    "sec_leg_runs",
    # The history backfill's progress, a row per country, kind and period
    # (tools/history_backfill.py, 23 October 2026: Chris, "backfill everyone
    # back to 2010"), created by src/history_backfill.ensure_schema.
    "history_backfill_progress",
    # Earlier sessions' UK bills on our ground (tools/uk_bills_history.py,
    # the history backfill), apart from the live board.
    "uk_bills_history",
    # Northern Ireland plenary speeches on our ground and the sittings read
    # (tools/ni_speeches.py, the history backfill).
    "ni_speeches",
    "ni_speech_reads",
    "ni_committee_reads",
    "uk_oral_evidence_reads",
    "sd_committee_pdf_reads",
    # Spain's written questions and debate interventions of earlier
    # legislatures, and what was read (tools/es_history.py, the history backfill).
    "es_hist_questions",
    "es_hist_interventions",
    "es_hist_reads",
    # UK select committee reports and Government responses of past years
    # (tools/uk_committees_history.py, the history backfill).
    "uk_committee_pubs_history",
    # Canadian provinces (tools/prov_collect.py), created by
    # src/prov_store.ensure_schema -- declared from day one, unlike ca_*.
    "prov_members",
    "prov_member_terms",
    "prov_divisions",
    "prov_votes",
    "prov_division_bills",
    # duplicate rows, kept (src/votes_set_aside.py, 11 December 2026)
    "prov_divisions_set_aside",
    "prov_votes_set_aside",
    "prov_division_bills_set_aside",
    "prov_bills",
    "prov_sittings",
    "prov_speeches",
    "prov_speech_sittings",
    "prov_scores",
    "edition_scores",
    "vote_meanings",
    "vote_verdicts",
    "country_whylines",
    "ca_judgments",
    "ca_leave",
    "ca_seat_results",          # the Constituencies page (tools/pull_ca_seat_results.py)
    "de_members",
    # The Bundestag's own register, a different id space from
    # abgeordnetenwatch's de_members above; the two join by name, never id.
    "de_mdb",
    "de_mdb_terms",
    "de_divisions",
    "de_votes",
    "de_vorgaenge",
    "de_documents",
    "de_agenda",
    "de_amendments",
    "de_committee_reports",
    "de_affiliations",
    "de_canvas",
    # The Constituencies page (tools/pull_de_seat_results.py, 29 October 2026).
    "de_seat_areas",
    "de_seat_results",
    "de_seat_list",
    "de_seat_events",
    "brief_log",
    "brief_stage_watch",
    "brief_evaluate",
    "member_posts",
    "social_seen",
    "social_scan",
    "on_record_checks",
    "mp_ads",
    "ad_spend",               # members' election ad spend, Google's report (src/ad_spend.py, 24 November 2026)
    "lobbying",               # members named in lobbying returns, Ireland first (src/lobbying.py, 24 November 2026)
    "mp_ad_pages",
    "mp_ad_checks",           # members abroad asked about, for rotation (tools/mp_ads.py, 4 December 2026)
    "target_asks",
    "target_snapshots",
    "opposition_items",
    "opposition_echoes",
    "petition_alerts",
    "response_drafts",
    "response_guides",
    "publish_log",
    "stance",
    "stance_area",
    "pull_log",
    "division_whip",
    "de_judgments",
    "de_rulings",                 # tools/country_courts.py de (22 December 2026)
    "de_petitions",
    "de_petition_snapshots",
    # The Petitionsausschuss's Sammelübersichten from DIP (29 October 2026,
    # tools/de_petition_decisions.py), created by src/de_petition_decisions.ensure_schema.
    "de_petition_lists",
    "de_petition_decisions",
    "de_speeches",
    "de_protocols",
    "de_authorship",
    "eu_ecis",
    "eu_judgments",
    "eu_pqs",
    "eu_cmte_meetings",
    "eu_cmte_agenda",
    "eu_dea_seen",
    "eu_cmte_docs",
    "eu_speeches",
    "api_spend",
    "sd_scored",
    "ni_scored",
    "evaluations",
    "ni_items",
    "ni_members",
    "ni_affiliations",
    "ni_divisions",
    "ni_sponsors",
    "ni_agenda",
    "sp_agenda",
    "sd_agenda",
    "regional_agenda",
    "regional_agenda_runs",
    "sp_scored",
    "dv_contact",
    "dv_post",
    "pq_awaiting",
    "committee_calls",
    "upcoming_elections",
    "council_byelections",
    "council_elections_due",
    "gov_departments",
    "gov_posts",
    "gov_responsibilities",
    "pq_answerer",
    "uk_bill_details",
    "uk_bill_stages",
    "uk_bill_divisions",
    "uk_sis",
    "statements",
    "uksc_cases",
    "loose_verdicts",
    "committee_business",
    "committee_sessions",
    "committee_witnesses",
    "committee_publications",
    "committee_written_evidence",
    "ministerial_meetings",
    "ministerial_meeting_docs",
    "ministerial_meeting_seen",
    "ec_donations",
    "seat_results",
    "seat_info",
    "council",
    "council_history",
    "councillors",
    "council_wards",
    "local_results",
    "ni_committees",
    "ni_sittings",
    "ni_votes",
    "edms",
    "edm_signatories",
)

# The vote tables stored as numbers (src/vote_intern.py, 12 November 2026):
# each is a view under its old name (declared above) over <table>_n, with
# one dictionary of strings per country, <cc>_vote_keys.
from src import vote_intern as _vote_intern  # noqa: E402

TABLES = TABLES + tuple(n for spec in _vote_intern.SPECS.values()
                        for n in (spec.store, spec.keys))


# Every eu_ table the triage judge scores (mirrors tools/eu_triage.SOURCES).
EU_TRIAGED = ("eu_consultations", "eu_agenda", "eu_texts", "eu_divisions", "eu_pqs",
              "eu_cmte_docs", "eu_judgments", "eu_ecis", "eu_speeches")


# --- the write lock (24 October 2026: Chris, "fix the Ecuador lock issue now") ----------
#
# SQLite has ONE writer. A connection that has run an INSERT/UPDATE/DELETE
# holds the write lock until it commits, and the parallel history backfill
# (src/backfill_pool.py) runs several collectors on one store: on 23 October
# a collector writing inside a paced fetch loop and committing only after it
# (tools/eu_pqs.py, up to 3,000 requests) held the lock past everyone's
# 10-minute busy wait, and ec:votes died "database is locked" twice. The
# collectors now commit per item (src/write_hold_scan.py guards them); two
# nets sit under that:
#   * COMMIT_BEFORE_FETCH_ENV (set by src/history_backfill.pacing_env for every
#     backfill collector): connections from connect() are remembered, and
#     src/http.HttpClient calls release_write_lock() before every request,
#     committing any of them (this thread's) left inside a transaction. A
#     request is never sent with the write lock held.
#   * write_retry(): a short write retried with backoff on "database is
#     locked" instead of failing the plan.
COMMIT_BEFORE_FETCH_ENV = "PM_COMMIT_BEFORE_FETCH"
_LIVE = None                        # weakref.WeakSet of tracked connections, once enabled


class _TrackedConnection(sqlite3.Connection):
    """A plain sqlite3 connection that can be weakly referenced (the base
    class cannot), remembering the thread that opened it."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        import threading
        self._owner = threading.get_ident()


def _tracking():
    return (os.environ.get(COMMIT_BEFORE_FETCH_ENV) or "").strip() not in ("", "0")


def release_write_lock():
    """Commit every tracked connection of this thread that is inside a
    transaction. Returns how many were committed. Nothing unless
    COMMIT_BEFORE_FETCH_ENV is set."""
    if _LIVE is None:
        return 0
    import threading
    me, n = threading.get_ident(), 0
    for conn in list(_LIVE):
        if getattr(conn, "_owner", None) != me:
            continue
        try:
            if conn.in_transaction:
                conn.commit()
                n += 1
        except sqlite3.Error:       # closed, or the commit itself is refused: leave it
            continue
    return n


def is_locked(exc):
    """True for SQLite's "database is locked" / "database table is locked"."""
    return isinstance(exc, sqlite3.OperationalError) and "locked" in str(exc).lower()


def write_retry(conn, fn, attempts=5, base_s=1.0, sleep=None, log=None):
    """Run fn() (a short write) and commit; on "database is locked" roll back,
    wait (base_s, 2x, 4x ...) and try again, up to `attempts` times. The last
    failure is raised. Returns fn()'s value."""
    import time as _time
    sleep = sleep or _time.sleep
    for attempt in range(1, max(1, attempts) + 1):
        try:
            out = fn()
            conn.commit()
            return out
        except sqlite3.OperationalError as exc:
            if not is_locked(exc) or attempt >= attempts:
                raise
            try:
                conn.rollback()
            except sqlite3.Error:
                pass
            wait = base_s * (2 ** (attempt - 1))
            if log:
                log("  [store] database is locked; retry {0}/{1} in {2:.0f}s".format(
                    attempt, attempts - 1, wait))
            sleep(wait)


def connect(path):
    """Open a connection with dict-like rows and foreign keys enabled."""
    global _LIVE
    if _tracking():
        import weakref
        conn = sqlite3.connect(path, factory=_TrackedConnection)
        if _LIVE is None:
            _LIVE = weakref.WeakSet()
        _LIVE.add(conn)
    else:
        conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    # Backfills may run concurrently (e.g. Hansard alongside PQ/EDM); both
    # commit in tiny transactions, so a generous busy wait absorbs overlap.
    # 30s was NOT enough on 2026-08-21: sp_pull held one transaction across
    # 10,588 motion inserts and starved the stance scorer past its patience,
    # twice. The real fix is batched commits in the bulk writers (done), but
    # the timeout is also raised so a future long writer degrades a
    # concurrent job to slow instead of dead.
    # PM_SQLITE_BUSY_MS (23 October 2026: Chris, "expedite ... running
    # concurrently on the Mini"): the parallel history backfill runs several
    # collectors on one store at once and waits longer (src/backfill_pool.py).
    try:
        busy = int(os.environ.get("PM_SQLITE_BUSY_MS") or 120000)
    except ValueError:
        busy = 120000
    conn.execute("PRAGMA busy_timeout = {0}".format(max(busy, 1000)))
    return conn


def _migrate_gaps(conn):
    """Deduplicate gaps, then make duplicates impossible.

    Ordering matters and I got it wrong once: I put the UNIQUE index in the
    schema script, which runs against stores that already hold duplicates.
    CREATE UNIQUE INDEX threw inside executescript, init_db raised, and
    every tool that opens the store died -- a green local run and a broken
    CI run, because I had deduped my own copy first.

    Safe to run on every open: the DELETE is a no-op once the index exists.
    """
    have = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='index' AND name='gaps_once'"
    ).fetchone()
    if have:
        return 0
    removed = conn.execute("""
        DELETE FROM gaps WHERE rowid NOT IN
          (SELECT MIN(rowid) FROM gaps GROUP BY edition, feed, detail)
    """).rowcount
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS gaps_once "
                 "ON gaps (edition, feed, detail)")
    conn.commit()
    return max(removed, 0)


# A STEP heartbeat (source_runs, tools/coverage.py) says the weekly's step
# ran. A history backfill runs the same collectors for past periods
# (tools/history_backfill.py sets PM_BACKFILL=1 for them, 23 October 2026:
# Chris, "backfill everyone back to 2010"), and its run must not stamp the
# weekly's heartbeat: a backfill would mask a dead weekly. Every step
# heartbeat goes through here.
BACKFILL_ENV = "PM_BACKFILL"


def backfill_run():
    """True inside a history backfill run (PM_BACKFILL=1)."""
    return os.environ.get(BACKFILL_ENV) == "1"


def step_heartbeat(conn, source, last_run, note):
    """Stamp `source`'s step heartbeat in source_runs, unless this is a
    history backfill run. True when stamped."""
    if backfill_run():
        return False
    conn.execute("INSERT OR REPLACE INTO source_runs (source, last_run, run_id, note) "
                 "VALUES (?,?,?,?)", (source, last_run, os.environ.get("GITHUB_RUN_ID"), note))
    return True


# CitizenGO's UK campaign tables were named ca_* until 24 November 2026, which
# read as Canada (every Canadian table is ca_*): a trap for staff and, once the
# allies' connector existed, for allies too (Chris: "Fix the naming trap for
# allies and CitizenGO"). cgo_ is used by no country.
CAMPAIGN_RENAMES = (
    ("ca_campaigns", "cgo_campaigns"), ("ca_predictions", "cgo_predictions"),
    ("ca_outcomes", "cgo_outcomes"), ("ca_snapshots", "cgo_snapshots"),
    ("ca_member_state", "cgo_member_state"),
)


def _migrate_campaign_names(conn):
    """Rename the five ca_* campaign tables to cgo_*. Idempotent.

    Where both names exist (a writer made the new table before this ran, or a
    job's copy merged the old one back), the old rows are carried over without
    overwriting newer ones and the old table is dropped."""
    have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    for old, new in CAMPAIGN_RENAMES:
        if old not in have:
            continue
        if new not in have:
            conn.execute('ALTER TABLE "{0}" RENAME TO "{1}"'.format(old, new))
            continue
        cols = [r[1] for r in conn.execute('PRAGMA table_info("{0}")'.format(new))]
        old_cols = {r[1] for r in conn.execute('PRAGMA table_info("{0}")'.format(old))}
        shared = ", ".join('"{0}"'.format(c) for c in cols if c in old_cols)
        if shared:
            conn.execute('INSERT OR IGNORE INTO "{0}" ({1}) SELECT {1} FROM "{2}"'.format(new, shared, old))
        conn.execute('DROP TABLE "{0}"'.format(old))


_SCHEMA_TEMPLATES = {}
_SCHEMA_TEMPLATE_LOCK = threading.Lock()


def _schema_template_wanted(conn):
    """True when init_db may copy a ready-made schema into conn: the switch
    PM_SCHEMA_TEMPLATE=1 is on (tests/conftest.py sets it), the connection
    holds nothing at all and has no transaction open."""
    if os.environ.get("PM_SCHEMA_TEMPLATE") != "1" or conn.in_transaction:
        return False
    if conn.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
        return False
    return [r[1] for r in conn.execute("PRAGMA database_list")] == ["main"]


def init_db(conn):
    """Create all tables if absent, and apply column migrations. Idempotent.

    THE SCHEMA TEMPLATE (16 December 2026, Chris: "many efficiency savings"
    in the test suite): building the ~1,500 tables, indexes, views and
    triggers takes 0.4 s, and the suite does it for most of its 14,000
    tests. With PM_SCHEMA_TEMPLATE=1 an EMPTY connection gets a copy of a
    store built once per process (sqlite3 backup, ~5 ms) instead; the copy
    is the same schema, byte for byte (tests/test_schema_template.py). A
    store that holds anything takes the full path below as always."""
    if _schema_template_wanted(conn):
        from src import vote_intern
        # what decides the schema: the text, and which vote tables are interned
        key = (SCHEMA, tuple(sorted((n, id(s)) for n, s in vote_intern.SPECS.items())))
        with _SCHEMA_TEMPLATE_LOCK:
            tpl = _SCHEMA_TEMPLATES.get(key)
            if tpl is None:
                tpl = sqlite3.connect(":memory:", check_same_thread=False)
                _init_db(tpl)
                _SCHEMA_TEMPLATES[key] = tpl
            tpl.backup(conn)
        return conn
    return _init_db(conn)


def rebuild_un_delegates(conn):
    """Drop and re-create un_delegates with this code's key, rows kept.

    tools/un_people.py calls it on every run (18 December 2026): a lane's
    store copy is migrated to the new key before capture begins, so its rows
    staged as keyed rows that the published table, still on the old key,
    could not take ("ON CONFLICT clause does not match"). Re-created inside
    the job, the table is staged whole and the save replaces it."""
    cols = [r[1] for r in conn.execute("PRAGMA table_info(un_delegates)")]
    rows = conn.execute("SELECT * FROM un_delegates").fetchall() if cols else []
    conn.execute("DROP TABLE IF EXISTS un_delegates")
    start = SCHEMA.index("CREATE TABLE IF NOT EXISTS un_delegates (")
    end = SCHEMA.index("-- Universal Periodic Review recommendations")
    conn.executescript(SCHEMA[start:end])
    if rows:
        if "body" not in cols:
            rows = [("ga",) + tuple(r) for r in rows]
            cols = ["body"] + cols
        conn.executemany("INSERT OR REPLACE INTO un_delegates ({0}) VALUES ({1})".format(
            ", ".join(cols), ", ".join("?" * len(cols))), [tuple(r) for r in rows])
    return len(rows)


def _migrate_un_delegates(conn):
    """un_delegates gained `body` (and it joined the key) on 18 December 2026,
    hours after it was made for the General Assembly lists alone: rebuild an
    older table, its rows kept as 'ga'."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(un_delegates)")}
    if not cols or "body" in cols:
        return
    conn.execute("ALTER TABLE un_delegates RENAME TO un_delegates_old")
    for name in ("un_delegates_mission", "un_delegates_name"):
        conn.execute("DROP INDEX IF EXISTS " + name)
    start = SCHEMA.index("CREATE TABLE IF NOT EXISTS un_delegates (")
    end = SCHEMA.index("CREATE TABLE IF NOT EXISTS un_people (")
    conn.executescript(SCHEMA[start:end])
    conn.execute("INSERT INTO un_delegates (body, session, symbol, heading, mission, seq, role, title, name,"
                 " name_key, function) SELECT 'ga', session, symbol, heading, mission, seq, role, title, name,"
                 " name_key, function FROM un_delegates_old")
    conn.execute("DROP TABLE un_delegates_old")


def _init_db(conn):
    from src import vote_intern   # eu_votes and sp_votes are stored as numbers
    vote_intern.ensure_for(conn, SCHEMA)
    conn.executescript(SCHEMA)
    _migrate_gaps(conn)
    _migrate_campaign_names(conn)
    _migrate_un_delegates(conn)
    # amendment_text gained reader_version on 16 October 2026, the day it was made.
    at_cols = {r[1] for r in conn.execute("PRAGMA table_info(amendment_text)")}
    if at_cols and "reader_version" not in at_cols:
        conn.execute("ALTER TABLE amendment_text ADD COLUMN reader_version TEXT")
    cols = {r[1] for r in conn.execute("PRAGMA table_info(items)")}
    if "extra" not in cols:
        conn.execute("ALTER TABLE items ADD COLUMN extra TEXT")
    # What KIND of reply a written question got, as the triage judge read it
    # (2026-09-25). Three of the six classes the edition shows are detected
    # by rule because departments phrase them formulaically; "gave figures"
    # and "restated existing policy" are judgements, and a regex attempt at
    # them filed four palliative-care answers under figures with no figure
    # in any of them. NULL for every item that is not a written question,
    # and for questions scored before this existed.
    if "answer_kind" not in cols:
        conn.execute("ALTER TABLE items ADD COLUMN answer_kind TEXT")
    # de_speeches gained `text` on 2026-09-23, after rows already existed.
    # CREATE TABLE IF NOT EXISTS does nothing to a table that is already
    # there, so without this the column is present in the schema and absent
    # from the store -- and tools/de_stance.py read it and died. A schema
    # change that cannot reach existing rows is not a schema change.
    # de_members gained its profile columns on 24 September 2026, after
    # 2,517 rows already existed. CREATE TABLE IF NOT EXISTS does nothing to
    # a table that is already there.
    mem_cols = {r[1] for r in conn.execute("PRAGMA table_info(de_members)")}
    if mem_cols:
        for col in ("politician_id", "profile_url", "constituency",
                    "electoral_list", "mandate_won"):
            if col not in mem_cols:
                conn.execute(
                    "ALTER TABLE de_members ADD COLUMN {0} TEXT".format(col))
        if "sitting" not in mem_cols:
            conn.execute("ALTER TABLE de_members ADD COLUMN sitting INTEGER")
    # de_authorship's key gained vorgang_id on 29 September 2026 (written
    # questions share a Drucksache, so (nummer, author) dropped a member's
    # second question). CREATE TABLE IF NOT EXISTS cannot change a key, so a
    # store made before then is rebuilt here, rows kept.
    au_pk = [r[1] for r in sorted(conn.execute("PRAGMA table_info(de_authorship)"),
                                  key=lambda r: r[5]) if r[5]]
    if au_pk and au_pk != ["nummer", "vorgang_id", "author"]:
        conn.execute("ALTER TABLE de_authorship RENAME TO de_authorship_old")
        conn.executescript(SCHEMA[SCHEMA.index("CREATE TABLE IF NOT EXISTS de_authorship"):
                                  SCHEMA.index(");", SCHEMA.index("CREATE TABLE IF NOT EXISTS de_authorship")) + 2])
        conn.execute("INSERT OR IGNORE INTO de_authorship SELECT nummer, author, wahlperiode, "
                     "vorgang_id, art, datum, titel, source, first_seen, last_seen "
                     "FROM de_authorship_old")
        conn.execute("DROP TABLE de_authorship_old")
    sp_cols = {r[1] for r in conn.execute("PRAGMA table_info(de_speeches)")}
    if sp_cols and "text" not in sp_cols:
        conn.execute("ALTER TABLE de_speeches ADD COLUMN text TEXT")
    gd_cols = {r[1] for r in conn.execute("PRAGMA table_info(gov_docs)")}
    for column in ("matched_in", "excerpt"):            # text matches, 18 October 2026
        if gd_cols and column not in gd_cols:
            conn.execute("ALTER TABLE gov_docs ADD COLUMN {0} TEXT".format(column))
    ev_cols = {r[1] for r in conn.execute("PRAGMA table_info(mp_events)")}
    if "areas" not in ev_cols:
        conn.execute("ALTER TABLE mp_events ADD COLUMN areas TEXT")
    if "excerpt" not in ev_cols:
        conn.execute("ALTER TABLE mp_events ADD COLUMN excerpt TEXT")
    m_cols = {r[1] for r in conn.execute("PRAGMA table_info(members)")}
    for column in ("since", "list_as"):
        if column not in m_cols:
            # since = start of the current membership period, which is what
            # "Not yet an MP for this division" depends on; list_as = how
            # Parliament sorts names.
            conn.execute("ALTER TABLE members ADD COLUMN {0} TEXT".format(column))
    if "current_peer" not in m_cols:
        conn.execute("ALTER TABLE members ADD COLUMN current_peer INTEGER")
    u_cols = {r[1] for r in conn.execute("PRAGMA table_info(upr_recommendations)")}
    if u_cols and "first_seen" not in u_cols:
        # Added 2026-08-17. captured_at is refreshed on every upsert, so it
        # cannot answer "what arrived since last month" -- which is the whole
        # point of a monthly run. Backfilled from captured_at: those rows
        # were genuinely first seen at the initial harvest.
        conn.execute("ALTER TABLE upr_recommendations ADD COLUMN first_seen TEXT")
        conn.execute("UPDATE upr_recommendations SET first_seen = captured_at "
                     "WHERE first_seen IS NULL")
    d_cols = {r[1] for r in conn.execute("PRAGMA table_info(un_documents)")}
    if d_cols:
        # Added 2026-08-17 once pypdf made subjects readable: the table was
        # created a few hours earlier holding symbols only.
        for column, decl in (("agenda_item", "INTEGER"), ("subject", "TEXT"),
                             ("title", "TEXT"), ("amends", "TEXT"),
                             ("instruction", "TEXT"), ("event", "TEXT"),
                             ("kind", "TEXT"),
                             ("dated", "TEXT"), ("areas", "TEXT")):
            if column not in d_cols:
                conn.execute("ALTER TABLE un_documents ADD COLUMN {0} {1}"
                             .format(column, decl))
    n_cols = {r[1] for r in conn.execute("PRAGMA table_info(ni_items)")}
    if n_cols:
        # Added 2026-08-18 with MLA attribution: the table was created earlier
        # the same day holding no tabler, because the question SEARCH endpoint
        # returns no member name. GetQuestionDetails supplies these.
        for column in ("tabler_person_id", "tabler", "tabler_seat", "minister",
                       "department", "answered", "answer", "body",
                       "answer_areas", "answer_terms", "answer_shape"):
            if column not in n_cols:
                conn.execute("ALTER TABLE ni_items ADD COLUMN {0} TEXT"
                             .format(column))
    nd_cols = {r[1] for r in conn.execute("PRAGMA table_info(ni_divisions)")}
    if nd_cols:
        # Added 2026-08-18 with Hansard classification: the table was created
        # earlier the same day, when a division's areas could only come from its
        # subject line -- which yielded 0 of 139.
        for column, decl in (("item_id", "TEXT"), ("item_name", "TEXT"),
                             ("amendment_no", "INTEGER"),
                             ("on_amendment", "INTEGER"), ("evidence", "TEXT"),
                             ("evidence_source", "TEXT"), ("excerpt", "TEXT"),
                             ("classified_at", "TEXT")):
            if column not in nd_cols:
                conn.execute("ALTER TABLE ni_divisions ADD COLUMN {0} {1}"
                             .format(column, decl))
    # sp_divisions.roll_status (13 Dec 2026): Official Report rolls read.
    spd_cols = {r[1] for r in conn.execute("PRAGMA table_info(sp_divisions)")}
    if spd_cols and "roll_status" not in spd_cols:
        try:
            conn.execute("ALTER TABLE sp_divisions ADD COLUMN roll_status TEXT")
        except sqlite3.OperationalError as exc:
            # Two collectors of one backfill pool opened the same new store
            # at once (13 December 2026): the second one's ALTER found the
            # column the first had just added. That is success, not a fault.
            if "duplicate column" not in str(exc):
                raise
    # eu_divisions.outcome (17 Sept 2026): the Parliament's own verdict on a
    # division, so nothing has to infer one from the tallies. A second-reading
    # rejection needs a majority of COMPONENT members, so 314 for against 276
    # is still REJECTED.
    et_cols = {r[1] for r in conn.execute("PRAGMA table_info(eu_texts)")}
    if et_cols:
        for column in ("doc_url", "excerpt", "body_read"):
            if column not in et_cols:
                conn.execute("ALTER TABLE eu_texts ADD COLUMN {0} TEXT".format(column))
    ed_cols = {r[1] for r in conn.execute("PRAGMA table_info(eu_divisions)")}
    if ed_cols and "outcome" not in ed_cols:
        conn.execute("ALTER TABLE eu_divisions ADD COLUMN outcome TEXT")
    if ed_cols and "inherited_from" not in ed_cols:
        conn.execute("ALTER TABLE eu_divisions ADD COLUMN inherited_from TEXT")
    # The ECI's collection dates (20 October 2026, tools/eu_eci.py details).
    eci_cols = {r[1] for r in conn.execute("PRAGMA table_info(eu_ecis)")}
    for column in ("collection_start", "deadline"):
        if eci_cols and column not in eci_cols:
            conn.execute("ALTER TABLE eu_ecis ADD COLUMN {0} TEXT".format(column))
    # Germany: the store already holds 68 Bundestag votes from the day the
    # tables carried no areas at all.
    dd_cols = {r[1] for r in conn.execute("PRAGMA table_info(de_divisions)")}
    if dd_cols:
        for column, kind in (("parliament", "TEXT"), ("parliament_label", "TEXT"),
                             ("areas", "TEXT"), ("matched_terms", "TEXT"),
                             ("tier", "INTEGER"), ("inherited_from", "TEXT"),
                             ("triage_score", "INTEGER"), ("why_it_matters", "TEXT")):
            if column not in dd_cols:
                conn.execute("ALTER TABLE de_divisions ADD COLUMN {0} {1}".format(column, kind))
    dm_cols = {r[1] for r in conn.execute("PRAGMA table_info(de_members)")}
    if dm_cols:
        for column in ("parliament", "parliament_label"):
            if column not in dm_cols:
                conn.execute("ALTER TABLE de_members ADD COLUMN {0} TEXT".format(column))
    # The judge's columns belong to the SCHEMA (18 Sept 2026). tools/eu_triage.py
    # used to add them itself, so the 9 Sept rebuild lost every EU score
    # silently and no EU table carried triage_score at all until someone
    # looked. Anything a tool adds outside this file does not survive a rebuild.
    for table in EU_TRIAGED:
        cols = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}
        if not cols:
            continue
        if "triage_score" not in cols:
            conn.execute("ALTER TABLE {0} ADD COLUMN triage_score INTEGER".format(table))
        if "why_it_matters" not in cols:
            conn.execute("ALTER TABLE {0} ADD COLUMN why_it_matters TEXT".format(table))
    if "current_mp" not in m_cols:
        # 1 = sitting MP per the Commons roster pull; peers and former
        # members stay NULL. Full-roster 5CA sheets select on this flag.
        conn.execute("ALTER TABLE members ADD COLUMN current_mp INTEGER")
    # vote_verdicts gained inputs_hash on 20 October 2026, after the laptop
    # batch's verdicts were stored (src/vote_verdicts.py: OFFERED AGAIN).
    vv_cols = {r[1] for r in conn.execute("PRAGMA table_info(vote_verdicts)")}
    if vv_cols and "inputs_hash" not in vv_cols:
        conn.execute("ALTER TABLE vote_verdicts ADD COLUMN inputs_hash TEXT")
    conn.commit()
    # Canada's tables live in their own module (src/ca_store.py), with
    # their own column migrations; they are created here so every store
    # carries them and db.TABLES stays true.
    from src import ca_store
    ca_store.ensure_schema(conn)
    from src import prov_store
    prov_store.ensure_schema(conn)
    from src import us_store
    us_store.ensure_schema(conn)
    from src import us_states_store
    us_states_store.ensure_schema(conn)
    from src import au_store
    au_store.ensure_schema(conn)
    from src import au_states_store
    au_states_store.ensure_schema(conn)
    from src import ie_store
    ie_store.ensure_schema(conn)
    from src import at_store
    at_store.ensure_schema(conn)
    from src import atl_store
    atl_store.ensure_schema(conn)
    from src import nl_store
    nl_store.ensure_schema(conn)
    from src import pl_store
    pl_store.ensure_schema(conn)
    from src import hu_store
    hu_store.ensure_schema(conn)
    from src import it_store
    it_store.ensure_schema(conn)
    from src import ch_store
    ch_store.ensure_schema(conn)
    from src import de_petition_decisions
    de_petition_decisions.ensure_schema(conn)
    from src import be_store
    be_store.ensure_schema(conn)
    from src import be_regions_store
    be_regions_store.ensure_schema(conn)
    from src import fr_store
    fr_store.ensure_schema(conn)
    from src import pt_store
    pt_store.ensure_schema(conn)
    from src import sk_store
    sk_store.ensure_schema(conn)
    from src import hr_store
    hr_store.ensure_schema(conn)
    from src import es_store
    es_store.ensure_schema(conn)
    from src import es_regions_store
    es_regions_store.ensure_schema(conn)
    from src import pl_regions_store
    pl_regions_store.ensure_schema(conn)
    from src import br_store
    br_store.ensure_schema(conn)
    from src import brs_store
    brs_store.ensure_schema(conn)
    from src import cl_store
    cl_store.ensure_schema(conn)
    from src import do_store
    do_store.ensure_schema(conn)
    from src import sv_store
    sv_store.ensure_schema(conn)
    from src import pe_store
    pe_store.ensure_schema(conn)
    from src import latam_ministers
    latam_ministers.ensure_schema(conn)
    from src import ec_store
    ec_store.ensure_schema(conn)
    from src import gt_store
    gt_store.ensure_schema(conn)
    from src import mx_store
    mx_store.ensure_schema(conn)
    from src import mxs_store
    mxs_store.ensure_schema(conn)
    from src import ar_store
    ar_store.ensure_schema(conn)
    from src import ar_regions_store
    ar_regions_store.ensure_schema(conn)
    from src import co_store
    co_store.ensure_schema(conn)
    from src import bo_store
    bo_store.ensure_schema(conn)
    from src import pa_store
    pa_store.ensure_schema(conn)
    from src import latam_constituencies
    latam_constituencies.ensure_schema(conn)
    from src import hn_store
    hn_store.ensure_schema(conn)
    from src import uy_store
    uy_store.ensure_schema(conn)
    from src import latam_elections
    latam_elections.ensure_schema(conn)
    from src import latam_store
    latam_store.ensure_schema(conn)
    # The Bundesverfassungsgericht's decisions (tools/country_courts.py de,
    # 22 December 2026).
    from src import de_store
    de_store.ensure_schema(conn)
    from src import chamber_store
    chamber_store.ensure_schema(conn)
    # Ministers of the EU and the European editions (29 October 2026), one shared table.
    from src import intl_ministers
    intl_ministers.ensure_schema(conn)
    # ca_questions (chamber_store's) carries ca_store's provenance column
    # (22 October 2026): added now that the table exists.
    ca_store.add_columns(conn)
    from src import agenda
    agenda.ensure_schema(conn)
    from src import petitions
    petitions.ensure_schema(conn)
    from src import uk_civic_store
    uk_civic_store.ensure_schema(conn)
    from src import history_backfill
    history_backfill.ensure_schema(conn)
    # Earlier sessions' UK bills on our ground (tools/uk_bills_history.py).
    conn.executescript("""CREATE TABLE IF NOT EXISTS uk_bills_history (
  bill_id INTEGER PRIMARY KEY, session_id INTEGER, introduced_session_id INTEGER,
  title TEXT, former_title TEXT, originating_house TEXT, current_house TEXT, stage TEXT,
  is_act INTEGER, is_defeated INTEGER, withdrawn TEXT, last_update TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER, url TEXT, first_seen TEXT, last_seen TEXT);""")
    # Northern Ireland plenary speeches on our ground (tools/ni_speeches.py,
    # 23 October 2026), and each sitting read, so a rerun reads the rest.
    conn.executescript("""CREATE TABLE IF NOT EXISTS ni_speeches (
  speech_key TEXT PRIMARY KEY,    -- 'nis<the Speaker component id>'
  dated TEXT, person_id TEXT, speaker TEXT, heading TEXT,
  areas TEXT, matched_terms TEXT, excerpt TEXT, first_seen TEXT, last_seen TEXT);
CREATE TABLE IF NOT EXISTS ni_speech_reads (
  dated TEXT PRIMARY KEY, speeches INTEGER, ours INTEGER, read_on TEXT);
-- Committee Official Reports read from the AIMS portal (tools/ni_committee_evidence.py,
-- 16 December 2026): one row per report, so a re-run reads only new ones.
CREATE TABLE IF NOT EXISTS ni_committee_reads (
  agenda_id TEXT PRIMARY KEY, dated TEXT, committee TEXT, contributions INTEGER, ours INTEGER,
  read_on TEXT);
-- Westminster select committee transcripts read from the Committees API
-- (tools/uk_oral_evidence.py, 16 December 2026): one row per transcript.
CREATE TABLE IF NOT EXISTS uk_oral_evidence_reads (
  oral_evidence_id TEXT PRIMARY KEY, dated TEXT, turns INTEGER, ours INTEGER, read_on TEXT);
-- Senedd committee transcripts of 2010 to Nov 2017, read as PDF from Wayback
-- copies (tools/sd_committee_pdfs.py, 18 December 2026): one row per document
-- (committee NULL when the document was not a transcript).
CREATE TABLE IF NOT EXISTS sd_committee_pdf_reads (
  doc_id TEXT PRIMARY KEY, dated TEXT, committee TEXT, turns INTEGER, ours INTEGER, read_on TEXT);""")
    # Spain's written questions and debate interventions of earlier
    # legislatures, on our ground (tools/es_history.py, 23 October 2026).
    conn.executescript("""CREATE TABLE IF NOT EXISTS es_hist_questions (
  question_key TEXT PRIMARY KEY,  -- '<legislature>/<expediente>': 'X/184/000001'
  legislature TEXT, expediente TEXT, date TEXT, title TEXT, asker TEXT, status TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER, first_seen TEXT, last_seen TEXT);
CREATE TABLE IF NOT EXISTS es_hist_interventions (
  intervention_key TEXT PRIMARY KEY,  -- '<legislature>/<YYYYMMDD>/<doc>'
  legislature TEXT, date TEXT, speaker TEXT, role TEXT, sitting TEXT, initiative TEXT,
  initiative_title TEXT, diario TEXT, url TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER, first_seen TEXT, last_seen TEXT);
CREATE TABLE IF NOT EXISTS uk_committee_pubs_history (
  publication_id INTEGER PRIMARY KEY, published TEXT, type TEXT, committee TEXT, house TEXT,
  description TEXT, business TEXT, responding_department TEXT, response_to INTEGER, url TEXT,
  areas TEXT, matched_terms TEXT, tier INTEGER, first_seen TEXT, last_seen TEXT);
CREATE TABLE IF NOT EXISTS es_hist_reads (
  kind TEXT NOT NULL, read_key TEXT NOT NULL, items INTEGER, ours INTEGER, read_on TEXT,
  PRIMARY KEY (kind, read_key));""")
    return conn
