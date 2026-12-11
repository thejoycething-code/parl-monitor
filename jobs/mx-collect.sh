#!/bin/bash
# Mexico weekly, the work: deputies, iniciativas, votes and positions of the
# Chamber of Deputies (tools/mx_rollcalls.py), then the state congresses
# (tools/mxs_collect.py).
#
# mini_run: commit editions profiles briefs reviews
#
# Called by .github/workflows/mx-weekly.yml and, since 10 December 2026, on
# the Mac Mini by `tools/mini_run.sh mx-collect`, which jobs/mx-weekly.sh
# queues when the Chamber answers through the Mexican in-country route
# (docs/geo-routes.md); otherwise the Mini dispatches the workflow.
# On the Mini (MINI_JOB=mx-collect) this script publishes the raw archive and
# the store itself as its last step. The workflow
# fetches the store first, then publishes the raw archive and the store in
# its own steps (under the commit step's condition, as every store workflow
# does) and commits the sidecars.
#
#     MX_RECLASSIFY=true    re-derive every stored iniciativa's and vote's
#                           areas, offline, before the pull (after
#                           config/taxonomy-es.yaml or watchlist-mx changes)
#
# Exit codes. The collector exits 3 when it stored what it could and recorded
# gaps (in the gaps table and as [gap] lines in the log): this script exits 0
# for that, so the run is green and its gaps are read from the summary. Any
# other failure exits non-zero and fails the step.
#
# THE EDITION (10 October 2026): after the collector, the Mexican FORTNIGHTLY
# edition (tools/mx_monitor.py, src/editions/mx.py on
# src/country_edition.py) is rendered to editions/mx-monitor-<date>.md and
# DMed to Chris alone. It runs here, at the end of the GitHub job, because
# the work does (X9: odd ISO weeks), and its window is a fortnight
# (Country.cadence_days in src/editions/mx.py). Once a day: an edition already committed
# for today is rewritten, not resent. Its failure is a [gap] line and never
# costs the store. The workflow commits editions/ with data/.
set -eo pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Mexico weekly}"
if [ "${MX_RECLASSIFY:-}" = "true" ]; then
  python3 tools/mx_rollcalls.py --reclassify
  python3 tools/mx_chamber.py --reclassify || echo "  [gap] mx-chamber: reclassify failed"
fi
rc=0
# The first run reads every vote of the LXVI (285 to 2 October 2026, about
# nine pages each at one a second); the budget stops it cleanly and the rest
# drains on later runs.
python3 tools/mx_rollcalls.py --budget-seconds 2400 || rc=$?
# The reservas decided before each vote on reserved articles (20 October 2026,
# branch gaps-latam, tools/mx_reservas.py): the Gaceta Parlamentaria's Proyecto
# de Acta of the sitting, tied to the vote by date and tally; robots.txt asked
# on the runner (the hosts refuse UK addresses: unmeasured until this runs).
# At most fifteen minutes (10 December 2026: the LXIV and LXV join, about 150
# vote days to catch up; MX_RESERVAS_SECONDS overrides); exit 3 is gaps
# recorded; never fatal.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/mx_reservas.py --budget-seconds "${MX_RESERVAS_SECONDS:-900}" \
    || echo "  [gap] mx-reservas recorded gaps or failed; the next run retries"
fi
# The GitHub half widened (23 October 2026: Chris, 'Try everything here now';
# tools/mx_gaceta.py, src/agendas/mx.py): one walk of the Gaceta's day issues
# from tomorrow back ten days for the plenary's orden del día and the
# committees' convocatorias (country_agenda), the proposiciones con punto de
# acuerdo on our ground (mx_questions) and the seat changes the actas narrate
# (mx_seat_events: oaths, leaves, returns); and, every 28 days, each sitting
# deputy's SITL curricula (mx_profiles; 499 pages at one a second, its own
# ten-minute budget). Before the length-of-service step, which reads the oaths.
# About 60 requests a run besides the curricula, then (13 November 2026) the
# older issues' proposiciones back to the LXVI's start, newest first, on their
# own 15-minute clock (--backlog-seconds) until none is owed. Exit 3 is gaps
# recorded; never fatal.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/mx_gaceta.py --profiles --budget-seconds 300 --profile-budget-seconds 600 \
    || echo "  [gap] mx-gaceta recorded gaps or failed; the next run retries"
fi
# Plenary speeches (29 October 2026: Chris, "Extend Mexico"; tools/mx_chamber.py):
# the Crónica Parlamentaria's versiones estenográficas / Diario de los Debates on
# cronica.diputados.gob.mx, robots.txt asked here on the runner (the host refuses
# UK addresses). Its indexes are remembered (data/mx-chamber-state.json); each
# sitting is read once (mx_record_reads), at most eight a run, oldest first;
# speeches on our ground into mx_speeches. Five minutes at most; exit 3 is gaps
# recorded; never fatal.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  # 15 minutes, not 5 (13 November 2026): the LXVI's older sittings drain too
  # (tools/mx_chamber.py LXVI_FROM), at about two seconds a sitting.
  python3 tools/mx_chamber.py --budget-seconds "$(bash tools/collector_budget.sh 900 "$SECONDS")" \
    || echo "  [gap] mx-chamber recorded gaps or failed; the next run retries"
fi
# Length of service (tools/member_service.py, src/member_service.py): every period each
# member has sat, from the SITL legislatures already in the store, no fetch;
# (the tool skips a read that is not due), before the profiles and vote pages read it.
# A failure is a [gap] line; last run's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_service.py mx \
    || echo "  [gap] member-service: mx not fully read; last run's rows kept"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/mx/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_profiles.py mx \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
# The 32 state congresses (tools/mxs_collect.py, src/ingest/mxs_*.py,
# docs/mexico-regions-scope.md, 12 October 2026): what each readable state
# lists, stored in mxs_items for the edition's "State congresses" section,
# plus the decrees four closed congresses adopted, read from their states'
# official gazettes (SLP, Campeche, Durango, Querétaro; same step and clock),
# and, through the Supreme Court's compilation of the gazettes, Puebla and
# (29 October 2026) the 14 states with no congress reader: adopted acts only.
# Here, on GitHub, because several state hosts refuse UK addresses as the
# Chamber's do. Its own clock (15 minutes); exit 3 means it stored what it
# could and recorded gaps. Any failure is a [gap] line and never costs the
# federal store. MX_RECLASSIFY re-derives the stored state items too.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  if [ "${MX_RECLASSIFY:-}" = "true" ]; then
    python3 tools/mxs_collect.py --reclassify || echo "  [gap] mx-states: reclassify failed"
  fi
  src=0
  python3 tools/mxs_collect.py --budget-seconds "$(bash tools/collector_budget.sh 900 "$SECONDS")" || src=$?
  if [ "$src" -ne 0 ] && [ "$src" -ne 3 ]; then
    echo "  [gap] mx-states: the state congresses step failed (exit $src); last run's rows stand"
  fi
fi
# Forward regional agendas (tools/regional_agenda_step.sh, 16 October 2026):
# the state congresses' upcoming plenary and committee agendas into regional_agenda,
# for the countdown. At most five minutes (on GitHub, where this job runs, the cap
# stands); a region not read is a [gap] line
# and keeps its stored rows, never the run's.
bash tools/regional_agenda_step.sh mx "$SECONDS"
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "mx-rollcalls failed (exit $rc)"
  exit "$rc"
fi
# Court rulings (tools/country_courts.py, src/court_sources/mx.py; parity
# package 6, 21 October 2026): the constitutional or supreme court's new
# decisions into mx_rulings, before the edition, which shows those on our
# ground. At most five minutes of what the hour leaves
# (tools/collector_budget.sh); robots.txt asked for every request; exit 3
# is gaps recorded. Never fatal: a failure is a [gap] line.
python3 tools/country_courts.py mx --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] mx-courts recorded gaps or failed; the next run retries"
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh mx
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment deadlines are this week's
# countdown rows. Never fatal.
bash tools/secondary_leg_step.sh mx
# The edition, from the store just collected (not when the collector failed
# outright: a half-read week is not worth a DM).
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  TODAY=$(date +%Y-%m-%d)
  # THE REVIEW WINDOW (src/edition_review.py, config/edition-review.yaml): with the
  # review on, --dm writes reviews/mx-review-<date>.md instead of sending (committed
  # by the workflow), and the Mini's jobs/edition-publish.sh sends it at the window's end.
  if git ls-files --error-unmatch "editions/mx-monitor-$TODAY.md" >/dev/null 2>&1; then
    echo "edition for $TODAY already committed: rewriting it, not resending the DM"
    python3 tools/mx_monitor.py --edition || echo "  [gap] the edition failed to render"
  else
    python3 tools/mx_monitor.py --edition --dm || echo "  [gap] the edition or its DM failed"
  fi
fi
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# this country's watched and tier-1 votes not briefed yet, written to
# data/briefs/ and sent in one DM to Chris alone, de-duplicated in
# data/vote-briefs/mx.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_vote_briefs.py --country mx --send \
    || echo "  [gap] vote briefs failed for mx; the next run retries"
fi
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/mx_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc mx \
  || echo "  [gap] country-briefs failed for mx; last week's briefs stand"
# Debate packs (tools/country_debate_packs.py, src/country_packs_auto.py, 21
# October 2026): a pack in data/packs/ for each big date or watched bill on
# this country's countdown in the next fortnight, in its language with an
# English staff summary (summary.md), refreshed while the debate is ahead.
# Offline, from the store as it stands; sends nothing, no social clips. A
# failure is a [gap] line and never costs the store.
python3 tools/country_debate_packs.py --cc mx \
  || echo "  [gap] debate packs failed for mx; last week's packs stand"
[ "$rc" -eq 3 ] && echo "mx-rollcalls recorded gaps; keeping what it stored"
if [ "${MINI_JOB:-}" = mx-collect ] && [ -z "${GITHUB_ACTIONS:-}" ]; then
  # The Mini's caller: the archive before the store, both merge, never clobber.
  python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1
  python3 tools/db_state.py --push
  [ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
fi
exit 0
