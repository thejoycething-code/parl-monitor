#!/bin/bash
# Dominican Republic weekly: the Camara de Diputados' iniciativas, plenary
# sessions, recorded votes with deputies' positions, and the legislator list,
# all from the Chamber's SIL Ciudadano (tools/do_rollcalls.py); then publish
# the raw archive and the store.
#
# Called by .github/workflows/do-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh do-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards; publishing is this script's
# own last step, as mini_run.sh requires.
#
#     DO_RECLASSIFY=true    re-derive every stored DO iniciativa's and vote's
#                           areas, offline, before the pull (after
#                           config/taxonomy-es.yaml or watchlist-do changes)
#
# The first run backfills the 2024-2028 period: about 650 iniciativa pages,
# 203 sessions and 2,600 votes (each with one request for its iniciativas),
# at one request a second to the SIL. The budget (at most 45 minutes; about
# 35 on the Mini, whose publish takes a quarter of the hour) stops it
# cleanly and the next run resumes from the store, so the backfill is spread
# over a few weeks rather than hammering the SIL in one. Later weeks
# re-read the iniciativa list (about 11 minutes) and only the new sessions.
#
# Exit codes. The collector exits 3 when it stored what it could and recorded
# gaps (in the gaps table and as [gap] lines in the log): that run is still
# published, and this script exits 0 so the caller commits the sidecars with
# it. Any other failure publishes NOTHING and exits non-zero.
# mini_run: commit profiles briefs
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -eo pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mini there is no GITHUB_WORKFLOW, so name it here or
# the coverage watch would never see the Mini's runs.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Dominican Republic weekly}"
if [ "${DO_RECLASSIFY:-}" = "true" ]; then
  python3 tools/do_rollcalls.py --reclassify
fi
rc=0
# DO4 (Chris, 10 October 2026): backfill the 2020-2024 period's votes too.
# The current period's iniciativas and then the votes are read first
# (tools/do_rollcalls.py), then the 2020-2024 votes (until 13 November 2026
# --period read that period's iniciativas only, never its votes), then its
# iniciativas, so the backfill only spends what the budget leaves,
# and it resumes where it stopped (13 November 2026: it restarted from page 1
# each week and starved the votes; none after 8 July 2025 was stored).
# DO_BACKFILL=false turns it off.
periods=()
if [ "${DO_BACKFILL:-true}" = "true" ]; then
  periods=(--period 2020-2024)
fi
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 45 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
# The third argument keeps the later budgeted steps' 900 s (the amendment
# text, the gov docs and secondary legislation steps, below) out of it.
python3 tools/do_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 2700 "$SECONDS" 900)" "${periods[@]}" || rc=$?
# The modificaciones a vote decided (20 October 2026, branch gaps-latam,
# tools/amendment_text.py, src/amendtext_do.py): read from the sitting's acta
# in the SIL (published two to nine months late; a session with no acta yet
# is a gap retried next run). Within five minutes; exit 3 is gaps recorded.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/amendment_text.py --cc do --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS" 600)" \
    || [ $? -eq 3 ] || echo "  [gap] do-amendment-text failed; the next run retries"
fi
# Government publications and secondary legislation (20 October 2026, branch
# gaps-latam): the Consultoría Jurídica's Gaceta Oficial índices and public
# consultations on draft regulations (src/gov_doc_sources/do.py) into
# gov_docs, then the decrees and drafts on our ground into sec_leg
# (src/secondary_leg_sources/do.py, a mirror). Never fatal.
bash tools/gov_docs_step.sh do
bash tools/secondary_leg_step.sh do
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# this country's watched and tier-1 votes not briefed yet, written to
# data/briefs/ and sent in one DM to Chris alone, de-duplicated in
# data/vote-briefs/do.json (committed with data/). Before the alerts:
# a vote briefed here is not alerted again. Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_vote_briefs.py --country do --send \
    || echo "  [gap] vote briefs failed for do; the next run retries"
fi
# Instant Latam alerts (tools/latam_alerts.py): this country's watched and
# tier-1 items, a short DM each to Chris alone, de-duplicated in
# data/latam-alerts/do.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/latam_alerts.py --country do --send \
    || echo "  [gap] latam-alerts failed for do; the next run retries"
fi
# Length of service (tools/member_service.py, src/member_service.py): every period each
# member has sat, from the SIL's period already in the store, no fetch;
# (the tool skips a read that is not due), before the profiles and vote pages read it.
# A failure is a [gap] line; last run's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_service.py do \
    || echo "  [gap] member-service: do not fully read; last run's rows kept"
fi
# The sittings ahead (tools/country_agenda.py do, src/agenda.py; 23 October 2026:
# Chris, 'source the data where we are short'): the Cámara de Diputados' order of the day (src/agendas/do.py: the SIL's sesion/ordenes and one PDF a sitting, at most four),
# into country_agenda after the collector so the bills they name match this
# week's store, for the Latam monitor's countdown. A failure is a [gap] line;
# last week's points stand.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_agenda.py do || echo "  [gap] the week-ahead agenda step failed"
fi
# What was said in the Cámara de Diputados (tools/do_chamber.py, 13 November
# 2026): each sitting's Debates transcript, or its Acta once that replaces
# it, each member's contribution matched on its own words, into do_speeches.
# Time-boxed to what is left of the hour (at most ten minutes), six
# transcripts a run; never fatal, skipped on GitHub (tools/chamber_step.sh).
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  bash tools/chamber_step.sh do "$SECONDS"
fi
# The Senate's votes worked out from its plenary actas (tools/do_senate_actas.py,
# 19 November 2026): the DSpace archive memoriahistorica.senadord.gob.do,
# actas from 2022 not read yet, oldest first, at most ten minutes of what is
# left. Per-senator rows only where the voters are proven (Chris: "proven
# ones score, flagged"). The first runs work through the 262-acta backlog;
# later weeks read the few new ones (posted two to eight months late).
# The vote-sheet watch (27 November 2026; Chris: "a job that will
# automatically look for those sheets and do the desired work when it first
# comes up"): every acta read, and every acta the archive has changed since
# (its lastModified, then its files' checksums), is searched after its
# signatures for the electronic-vote sheets the actas promise but leave out,
# as text or as a picture read by tesseract. A sheet whose numbers fit a vote
# box names every senator ("Sí (hoja de votación)"); the first one ever, and
# any that cannot be read, DMs Chris.
# Never fatal; exit 3 is gaps recorded.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  sen_budget=$(bash tools/collector_budget.sh 600 "$SECONDS")
  if [ "$sen_budget" -gt 60 ]; then
    python3 tools/do_senate_actas.py --budget-seconds "$sen_budget" \
      || [ $? -eq 3 ] || echo "  [gap] do-senate-actas failed; the next run retries"
  else
    echo "  [gap] do-senate-actas: no time left this run; the next run reads it"
  fi
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/do/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_profiles.py do \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "do-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "do-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/do_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc do \
  || echo "  [gap] country-briefs failed for do; last week's briefs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
