#!/bin/bash
# Switzerland weekly: members, sessions, businesses and the recorded votes of
# the Nationalrat and the Staenderat (tools/ch_rollcalls.py), the cantonal
# parliaments (tools/ch_cantons.py), then publish the raw archive and the store.
#
# Called by .github/workflows/ch-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh ch-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards.
#
#     CH_RECLASSIFY=true    re-read the legislature's businesses and re-derive
#                           every stored CH business's and division's areas
#                           before the pull (after a taxonomy or watchlist-ch
#                           change; about two minutes of network)
#     CH_PUBLISH=false      collect only. The GitHub workflow sets it and
#                           publishes in its own steps, under the same
#                           condition as its commit step, as every store
#                           workflow there does (tests/test_workflow_guards.py
#                           StorePublishGuardTests). On the Mini, publishing is
#                           this script's last step, as mini_run.sh requires.
#
# Exit codes on the Mini. The collector exits 3 when it stored what it could
# and recorded gaps (in the gaps table and as [gap] lines in the log): that
# run is still published, and this script exits 0 so mini_run.sh commits the
# sidecars with it. Any other failure publishes NOTHING and exits non-zero: a
# half-written store is not worth a published store whose sidecar never got
# committed, and the next run re-reads whatever this one missed. With
# CH_PUBLISH=false the collector's exit code is passed straight through, so a
# gap turns the GitHub step red and the failure alert hears of it.
#
# THE EDITION (10 October 2026): after the collector, the Swiss weekly
# edition (tools/ch_monitor.py, src/country_edition.py) is rendered to
# editions/ch-monitor-<date>.md and DMed to Chris alone. Once a day: an
# edition already committed for today is rewritten, not resent. Its failure
# is a [gap] line and never costs the store.
#
# mini_run: commit editions profiles briefs reviews
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -eo pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped by db_state.py --push) is keyed on the
# workflow's name; on the Mini there is no GITHUB_WORKFLOW, so name it here or
# the coverage watch would never see the Mini's runs.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Switzerland weekly}"
# TICINO FROM GITHUB (22 November 2026, Chris: "Yes, all three"). www4.ti.ch
# has not answered the Mini since at least 31 October (robots.txt times out)
# while GitHub's runners read it (probe run 45042699593: robots.txt 200, the
# calendar 200). While it does not answer here, GitHub's half reads Ticino's
# Gran Consiglio acts (ch_cantons) and its forward agenda (regional_agenda),
# and the Mini leaves Ticino out of both. Any HTTP answer at all keeps it on
# the Mini. The pattern of jobs/br-weekly.sh (Santa Catarina) and
# tools/github_half.sh.
# FEDERAL COURT FROM GITHUB (5 December 2026): search.bger.ch has answered
# the Mini 403 since 28 November (ch_rulings stale from 21 November). While
# it refuses here, the GitHub half reads the court's new decisions too, and
# the Mini skips its own courts step. A GitHub refusal is a [gap] line there.
if [ "${CH_TI_GITHUB:-}" = "true" ] || [ "${CH_COURTS_GITHUB:-}" = "true" ]; then
  if [ "${CH_TI_GITHUB:-}" = "true" ]; then
    echo "ch-weekly: the GitHub half: Ticino (www4.ti.ch does not answer the Mini)"
    python3 tools/ch_cantons.py --canton ti --budget-seconds 420 \
      || echo "  [gap] ch-cantons ti (GitHub half) recorded gaps or failed"
    python3 tools/regional_agenda.py ch --regions ti --budget-seconds 300 \
      || echo "  [gap] ch-regional-agenda ti (GitHub half) recorded gaps or failed"
  fi
  if [ "${CH_COURTS_GITHUB:-}" = "true" ]; then
    echo "ch-weekly: the GitHub half: Federal Supreme Court (search.bger.ch refuses the Mini)"
    # A backfill (jobs/ch-courts-backfill.sh) names a range of daily lists.
    CH_COURTS_ARGS=(--budget-seconds 300)
    if [ -n "${CH_COURTS_SINCE:-}" ]; then
      CH_COURTS_ARGS=(--since "$CH_COURTS_SINCE" --budget-seconds 2700)
      [ -n "${CH_COURTS_UNTIL:-}" ] && CH_COURTS_ARGS+=(--until "$CH_COURTS_UNTIL")
    fi
    python3 tools/country_courts.py ch "${CH_COURTS_ARGS[@]}" \
      || echo "  [gap] ch-courts (GitHub half) recorded gaps or failed"
  fi
  # The workflow publishes or stages (CH_PUBLISH=false there).
  exit 0
fi
CH_CANTONS_ARGS=()
CH_COURTS_HERE=1
if [ -z "${GITHUB_ACTIONS:-}" ]; then
  HALF_ARGS=()
  ti_code=$(curl -sS -o /dev/null -m 30 -A "CitizenGO-ParlMonitor/1.0" -w '%{http_code}' \
    "https://www4.ti.ch/robots.txt" 2>/dev/null || true)
  if [ -z "$ti_code" ] || [ "$ti_code" = "000" ]; then
    echo "ch-weekly: www4.ti.ch does not answer this machine; asking GitHub for the Ticino half"
    HALF_ARGS+=(-f ti_github=true)
  fi
  # 9 December 2026: the court's Imperva front answers curl 200 with its
  # JavaScript challenge page (_Incapsula_Resource, under 1 KB) while the
  # collector itself gets 403, so a 200 alone does not mean the Mini may read it.
  bger_body=$(mktemp)
  bger_code=$(curl -sS -o "$bger_body" -m 30 -A "CitizenGO-ParlMonitor/1.0" -w '%{http_code}' \
    "https://search.bger.ch/ext/eurospider/live/de/php/aza/http/index_aza.php?date=$(date -u +%Y%m%d)&lang=de&mode=news" \
    2>/dev/null || true)
  grep -q "_Incapsula_Resource" "$bger_body" 2>/dev/null && bger_code="$bger_code challenge"
  rm -f "$bger_body"
  if [ -z "$bger_code" ] || [ "$bger_code" = "000" ] || [ "$bger_code" = "403" ] \
     || [[ "$bger_code" == *challenge ]]; then
    echo "ch-weekly: search.bger.ch refuses this machine ($bger_code); asking GitHub for the court half"
    HALF_ARGS+=(-f courts_github=true)
  fi
  if [ "${#HALF_ARGS[@]}" -gt 0 ]; then
    source tools/github_half.sh
    if github_half ch-weekly.yml "${HALF_ARGS[@]}"; then
      echo "GitHub read its half (${HALF_ARGS[*]})"
      if [[ " ${HALF_ARGS[*]} " == *" ti_github=true "* ]]; then
        CH_CANTONS_ARGS=(--exclude ti)
        export REGIONAL_AGENDA_EXCLUDE=ti
      fi
      [[ " ${HALF_ARGS[*]} " == *" courts_github=true "* ]] && CH_COURTS_HERE=
    else
      echo "  [gap] ch-weekly: GitHub's half (${HALF_ARGS[*]}) failed, never started or could not be asked for; it is tried from here"
    fi
  fi
fi
if [ "${CH_RECLASSIFY:-}" = "true" ]; then
  python3 tools/country_petitions.py ch --reclassify
  python3 tools/country_gov_docs.py ch --reclassify
  python3 tools/ch_rollcalls.py --reclassify
  python3 tools/ch_chamber.py --reclassify
  python3 tools/ch_cantons.py --reclassify || echo "  [gap] the cantonal reclassify failed"
fi
rc=0
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 45 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
# The third argument keeps the cantons' 7 minutes (below) out of it.
python3 tools/ch_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 2700 "$SECONDS" 1020)" || rc=$?
# The cantonal parliaments (CH7, tools/ch_cantons.py,
# docs/switzerland-cantons-scope.md): Zuerich, Bern, Geneva, Vaud and Ticino
# into ch_canton_acts / ch_canton_divisions, before the edition, which shows them
# in a Cantons section of their own. About 60 requests (Bern's two daily
# exports are 17 MB); every request asks robots.txt first. Its failure (exit
# other than 0 or 3) is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  r=0
  python3 tools/ch_cantons.py "${CH_CANTONS_ARGS[@]}" --budget-seconds "$(bash tools/collector_budget.sh 420 "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] the cantonal parliaments step failed (exit $r); last week's acts stand"
  fi
# Forward regional agendas (tools/regional_agenda_step.sh, 16 October 2026):
# the regional parliaments' upcoming plenary and committee agendas, orders of
# the day and session calendars into regional_agenda, for the countdown. At
# most five minutes (kept back from the collector's budget above); a region
# not read is a [gap] line and keeps its stored rows, never the run's.
bash tools/regional_agenda_step.sh ch "$SECONDS"
fi
# What was said and asked in the chamber (tools/ch_chamber.py, parity layer 5):
# time-boxed to what is left of the hour, never fatal, skipped on GitHub.
bash tools/chamber_step.sh ch "$SECONDS"
# What a vote is ON, not just its title (19 October 2026, tools/amendment_text.py):
# for votes that only name an amendment, minority proposal or motion, the proposals printed in the Amtliches Bulletin (OData Transcript: src/amendtext_ch.py),
# matched with the country's taxonomy; a tier-1 term in the text's purpose adds its
# areas to the vote (amendment_text). After the collector and any reclassify,
# because it re-applies every cached match the collector's upsert reset. New
# reads within its budget; the rest wait a week (the backlog is read by
# jobs/amendtext-backfill.sh, AMENDTEXT_CC="ch"). Its failure (exit other
# than 0 or 3) is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  r=0
  python3 tools/amendment_text.py --cc ch --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] the amendment text step failed (exit $r); last week's reads stand"
  fi
fi
# The week ahead (src/agenda.py, tools/country_agenda.py): the agenda read
# into the store after the collector, so its bills match this week's store
# and the edition below shows it. Its failure is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_agenda.py ch || echo "  [gap] the week-ahead agenda step failed"
fi
# Petitions and consultations (tools/country_petitions.py, src/petitions.py):
# this country's open petitions, initiatives and consultations read into the
# store before the edition, which shows the new ones on our ground, the
# thresholds crossed and the deadlines. Its failure is a [gap] line, never
# the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_petitions.py ch || echo "  [gap] the petitions step failed"
fi
# Ministers and departments (tools/pull_intl_ministers.py, src/intl_ministers.py,
# 29 October 2026): who holds each government post, for /ch/ministers.html.
# robots.txt asked for every request, 2.5 s apart; a refused or unreadable
# list is a [gap] that keeps the stored rows and marks nobody gone (exit 3).
# At most five minutes of what the hour leaves; never fatal.
python3 tools/pull_intl_ministers.py ch --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] ch-ministers recorded gaps or failed; the Ministers page shows the last read"
# Court rulings (tools/country_courts.py, src/court_sources/ch.py; parity
# package 6, 21 October 2026): the constitutional or supreme court's new
# decisions into ch_rulings, before the edition, which shows those on our
# ground. At most five minutes of what the hour leaves
# (tools/collector_budget.sh); robots.txt asked for every request; exit 3
# is gaps recorded. Never fatal: a failure is a [gap] line.
if [ -n "$CH_COURTS_HERE" ]; then
  python3 tools/country_courts.py ch --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
    || echo "  [gap] ch-courts recorded gaps or failed; the next run retries"
fi
# The committees' press releases (tools/ch_committee_releases.py, 29 October
# 2026): committee meetings are confidential (Art. 47 ParlG), so the
# Committees page shows each committee's published decisions. New and changed
# releases from parlament.ch's sitemap, one request every 2.5 s, robots.txt
# asked; the first runs drain the legislature's backfill (about 630 releases
# found through the Wayback index, discovery only) newest first, at most ten
# minutes a week. Exit 3 is gaps recorded. Never fatal.
python3 tools/ch_committee_releases.py --budget-seconds "$(bash tools/collector_budget.sh 600 "$SECONDS")" \
  || echo "  [gap] ch-committee-releases recorded gaps or failed; the next run retries"
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh ch
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment and disallowance deadlines are
# this week's countdown rows. Never fatal.
bash tools/secondary_leg_step.sh ch
# The edition, from the store just collected (not when the collector failed
# outright: a half-read week is not worth a DM).
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
if { [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; }; then
  TODAY=$(date +%Y-%m-%d)
  # THE REVIEW WINDOW (src/edition_review.py, config/edition-review.yaml): with the
  # review on, --dm writes reviews/ch-review-<date>.md instead of sending, and
  # jobs/edition-publish.sh sends the edition, honouring the review, at the window's end.
  if git ls-files --error-unmatch "editions/ch-monitor-$TODAY.md" >/dev/null 2>&1; then
    echo "edition for $TODAY already committed: rewriting it, not resending the DM"
    python3 tools/ch_monitor.py --edition || echo "  [gap] the edition failed to render"
  else
    python3 tools/ch_monitor.py --edition --dm || echo "  [gap] the edition or its DM failed"
  fi
fi
# Member intelligence (tools/member_intel.py, src/member_intel.py): committees and the Interessenbindungen, ws.parlament.ch OData,
# into mi_groups / mi_interests before the profiles read them. A failure is a
# [gap] line; last week's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_intel.py ch \
    || echo "  [gap] member-intel: ch not fully read; last week's rows kept"
fi
# Length of service (tools/member_service.py, src/member_service.py): every period each
# member has sat, from ws.parlament.ch MemberCouncilHistory, one request a week;
# (the tool skips a read that is not due), before the profiles and vote pages read it.
# A failure is a [gap] line; last run's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_service.py ch \
    || echo "  [gap] member-service: ch not fully read; last run's rows kept"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/ch/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_profiles.py ch \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# this country's watched and tier-1 votes not briefed yet, written to
# data/briefs/ and sent in one DM to Chris alone, de-duplicated in
# data/vote-briefs/ch.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_vote_briefs.py --country ch --send \
    || echo "  [gap] vote briefs failed for ch; the next run retries"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "ch-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
if [ "${CH_PUBLISH:-true}" = "false" ]; then
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "ch-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/ch_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc ch \
  || echo "  [gap] country-briefs failed for ch; last week's briefs stand"
# Debate packs (tools/country_debate_packs.py, src/country_packs_auto.py, 21
# October 2026): a pack in data/packs/ for each big date or watched bill on
# this country's countdown in the next fortnight, in its language with an
# English staff summary (summary.md), refreshed while the debate is ahead.
# Offline, from the store as it stands; sends nothing, no social clips. A
# failure is a [gap] line and never costs the store.
python3 tools/country_debate_packs.py --cc ch \
  || echo "  [gap] debate packs failed for ch; last week's packs stand"
# Results by canton (tools/pull_ch_seat_results.py, 29 October 2026) for the
# Constituencies page and its canton pages (src/ch_constituencies.py): the
# BFS's election files on dam-api.bfs.admin.ch, 2.5 s apart, robots.txt asked
# at run time. Each file is a past election's and is read once (about 105 MB
# and a minute the first time), then only re-stamped. A refused or unreadable
# file is a [gap] that keeps what is stored (exit 3); never the run's.
r=0
python3 tools/pull_ch_seat_results.py || r=$?
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
  echo "  [gap] ch-seat-results exited $r; the Constituencies pages show the last read"
fi
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
