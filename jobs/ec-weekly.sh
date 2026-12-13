#!/bin/bash
# Ecuador weekly: plenary votes with every member's position, the member
# register and the sitting roster of the Asamblea Nacional
# (tools/ec_rollcalls.py), then publish the raw archive and the store.
#
# Called by .github/workflows/ec-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh ec-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards; publishing is this script's
# own last step, as mini_run.sh requires.
#
#     EC_RECLASSIFY=true    re-derive every stored EC division's areas,
#                           offline, before the pull (after
#                           config/taxonomy-es.yaml or watchlist-ec changes)
#
# The first run backfills period 8 (14 May 2025 onwards): about 520 vote
# details at one request a second plus the service's own second, roughly
# 20 minutes. The budget (45 minutes) stops a longer run cleanly and the
# next run resumes from the store. Earlier periods are a deliberate
# one-off (--period 7, --period 6), not this job's business.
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
# The heartbeat (source_runs, stamped when the store is published) is keyed on
# the workflow's name; on the Mini there is no GITHUB_WORKFLOW, so name it here
# or the coverage watch would never see the Mini's runs.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Ecuador weekly}"
if [ "${EC_RECLASSIFY:-}" = "true" ]; then
  python3 tools/ec_rollcalls.py --reclassify
fi
rc=0
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 45 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
python3 tools/ec_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 2700 "$SECONDS")" || rc=$?
# X8 (10 October 2026): the Corte Constitucional's judgments and bulletins
# (tools/ec_courts.py, its WordPress API, one or two requests).
# Gaps go to the store; a failure never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/ec_courts.py \
    || echo "  [gap] ec-courts recorded gaps or failed; the next run retries"
fi
# What was said in the plenary (tools/ec_chamber.py, 13 December 2026): up to 6
# sets of minutes the Asamblea's archive has opened since last week; the years
# before by the history backfill. Its failure is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/ec_chamber.py --only speeches \
    --budget-seconds "$(bash tools/collector_budget.sh 600 "$SECONDS")" \
    || [ $? -eq 3 ] || echo "  [gap] ec-chamber failed; the next run retries"
fi
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# this country's watched and tier-1 votes not briefed yet, written to
# data/briefs/ and sent in one DM to Chris alone, de-duplicated in
# data/vote-briefs/ec.json (committed with data/). Before the alerts:
# a vote briefed here is not alerted again. Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_vote_briefs.py --country ec --send \
    || echo "  [gap] vote briefs failed for ec; the next run retries"
fi
# Government publications and secondary legislation (20 October 2026, branch
# gaps-latam): the Registro Oficial's issue sumarios (src/gov_doc_sources/ec.py,
# its WordPress feeds, about ten requests) into gov_docs, then the decrees,
# acuerdos, resoluciones and ordinances on our ground into sec_leg
# (src/secondary_leg_sources/ec.py, a mirror). Never fatal: a source that
# failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh ec
bash tools/secondary_leg_step.sh ec
# Instant Latam alerts (tools/latam_alerts.py): this country's watched and
# tier-1 items, a short DM each to Chris alone, de-duplicated in
# data/latam-alerts/ec.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/latam_alerts.py --country ec --send \
    || echo "  [gap] latam-alerts failed for ec; the next run retries"
fi
# Cross-party groups (tools/member_intel.py ec, src/member_intel.fetch_ec, 21
# October 2026, UK-parity package 8): the Asamblea's interparliamentary
# friendship groups, one page, into mi_groups before the profiles read them.
# A failure is a [gap] line; last week's rows stand.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_intel.py ec \
    || echo "  [gap] member-intel: ec not fully read; last week's rows kept"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/ec/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_profiles.py ec \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "ec-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "ec-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/ec_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc ec \
  || echo "  [gap] country-briefs failed for ec; last week's briefs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
