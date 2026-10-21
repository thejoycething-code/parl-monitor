#!/bin/bash
# Daily vote briefs on the Mac Mini (tools/mini_run.sh vote-briefs-daily):
# ONE job for every country whose parliament publishes its votes the same day
# cheaply and openly, read directly: the Netherlands (Tweede Kamer OData),
# Poland (Sejm API), Switzerland (the Nationalrat, OData), Brazil (Câmara API
# v2 and Senado) and Italy (Senate SPARQL, Openpolis for the Camera).
#
# Handover item 1 (docs/country-parity-handover.md, 10 October 2026). Each
# country's own collector parses and classifies the last few days of votes
# into a throwaway store in a temporary directory (src/vote_brief_sources.py);
# the edition's own reader picks the watched and tier-1 votes; each is
# briefed once to data/briefs/ and the run sends ONE DM to Chris alone
# (src/country_vote_brief.py). data/vote-briefs/<cc>.json, shared with the
# step in each country's weekly job, keeps a vote from being briefed twice.
# Every other country with member votes is briefed after its weekly (or
# fortnightly) collection instead; France too (one 27 MB nightly zip).
#
# THE DAILY SWEEP (11 October 2026; src/country_day_sweep.py, readers in
# src/day_sweep_sources.py): the same run then reads what is NEW on our
# ground, not only votes (bills, motions, questions, agenda points) for the
# Netherlands, Poland, Switzerland, Brazil, Italy, Austria, France (its
# agenda, once a day) and Spain (from 23 December 2026) into the same
# throwaway store; tier 1 and watched only, judged by the noise rules'
# minimum evidence like the briefs, de-duplicated against the weekly
# editions, the vote briefs and data/day-sweep/<cc>.json, and the run sends
# ONE DM for the briefs and the new items together (nothing when nothing).
# Measured 11 October 2026: about 45 s for the whole run, votes and sweep.
# The same evening (branch gaps-day-sweep) the sweep added Belgium,
# Portugal, Croatia, Slovakia, Argentina, France's new dossiers, and Chile,
# Peru, Ecuador, Bolivia, the Dominican Republic, Panama, Honduras and
# Uruguay through the Latam alerts' path and ledger (no double send with
# tools/latam_alerts.py): about 2 minutes for the whole run from the laptop
# (55 s before), each request retried at most once.
#
# GERMANY (16 October 2026, branch de-ca-gaps): the Bundestag's recorded
# votes from abgeordnetenwatch (its newest votes, sorted by date: 2 requests
# on a quiet day, 2.5 s apart) and, in the sweep, DIP's Vorgänge dated in the
# window (one paged query) and the Bundestag's agenda (the plenary
# Tagesordnung PDF and the committees' sittings, once a day), through the
# reader adapter src/editions/de.py. About 5 s from the laptop.
#
# PARITY PACKAGE 4 (21 October 2026, branch day-sweep-more): same-day vote
# readers for the countries briefed only after their weekly: France (the
# Assemblée's own scrutin pages, 30 s apart as its robots.txt asks; the
# dossiers from data/vote-briefs/fr-parents.json), Hungary (the W-API, token
# on the Mini alone), Croatia (the current session's agenda and the vote
# service; sessions from data/vote-briefs/hr-parents.json), Belgium (the
# newest two plenary records), Argentina (the Senate's actas only; never
# www.hcdn.gob.ar or datos.hcdn.gob.ar) and Austria (the window's plenary
# Tagesordnungen and the history pages of the items on our ground). Portugal
# stays weekly (a PDF per sitting whose votes carry no key the weekly's
# record shares). The sweep adds Canada, the US (Congress.gov with the
# weekly's key; the House floor lists), Ireland (the Oireachtas API and
# schedule), Australia (OpenAustralia's Hansard and HouseLive, once a day)
# and Hungary (the W-API's papers). Each reader caps its own requests
# (FR_POSITIONS, HR_VOTES, BE_SITTINGS, AT_DETAILS, HU_POSITIONS, HU_DETAILS);
# measured from the laptop on 21 October 2026 (a quiet day) the new readers
# added about 3.5 minutes (sweep: Canada 38 s, the US 43 s, Ireland 23 s,
# Australia 35 s; votes about a minute, France's 30 s spacing most of it);
# the whole dry run took 13 minutes there, 4.3 of them Italy's and Germany's
# readers timing out from the laptop, inside JOB_TIMEOUT 1200 (the plist's).
# A heavy French day can add up to 2.5 minutes more (FR_MAX_PAGES,
# FR_POSITIONS). Watch the Mini's first runs' durations.
#
# THE EUROPEAN PARLIAMENT (22 October 2026, branch eu-vote-briefs, UK-parity
# package 11): plenary roll calls from the Parliament's Open Data API
# (src/vote_brief_sources.EU): the year's meetings, each sitting's vote
# results in the window, and one decision call per vote under a tier-1 or
# watched item, at most EU_EVENTS (60) a run and never one already briefed.
# 5 s on a day with no sitting in the window; 46 s from the laptop for
# 19-22 October 2026 (three sittings); 59 s replaying 16-17 September with
# the Hong Kong resolution's two roll calls. MEP names and groups come from
# data/vote-briefs/eu-parents.json (the EU weekly writes it).
#
# PORTUGAL'S DIÁRIO DA REPÚBLICA (16 October 2026, Chris: read it daily): its
# official RSS feeds carry only the latest issue, so the weekly gov_docs step
# saw about one issue in five. Each day this job reads the two feeds (Série I
# and Série II Parte C; robots.txt asked through the guard, about 5 s) into
# the committed ledger data/gov-docs-daily/pt.json, keyed by act (no
# duplicates), every act matching the taxonomy kept 35 days
# (tools/country_gov_docs.py pt --daily, src/gov_doc_sources/pt.py). No store
# is opened: the Portugal weekly's gov_docs step stores the ledger's acts in
# gov_docs beside the latest issue, and stays the backstop. Never fatal.
#
# Lean: a quiet day costs a handful of requests per country; a reader that
# fails is a [gap] line and costs the others nothing. No store is read or
# written; the raw payloads it archived are published at the end.
#
# MINI ONLY, NO GITHUB WORKFLOW (the backstop is each country's weekly step).
#
#     VOTE_BRIEFS_DAYS=N   look back N days (default 3)
#     DAY_SWEEP=off        brief the votes only, no sweep of new items
#
# mini_run: no-store   (reads and writes no store, so the Mini skips the pull)
set -eo pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Daily vote briefs}"
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
export PYTHONUNBUFFERED=1
ARGS=(--daily --send)
[ -n "${VOTE_BRIEFS_DAYS:-}" ] && ARGS+=(--days "$VOTE_BRIEFS_DAYS")
[ "${DAY_SWEEP:-}" = "off" ] && ARGS+=(--no-sweep)
python3 tools/country_gov_docs.py pt --daily \
  || echo "  [gap] pt-govdocs: the daily Diário read failed or had gaps; the weekly reads the latest issue"
python3 tools/country_vote_briefs.py "${ARGS[@]}"
# No pull first: a push merges the published folder beneath the local
# files, so a folder two runs archive into on the same day ends as the union.
python3 tools/raw_state.py --push
