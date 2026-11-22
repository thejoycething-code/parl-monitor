#!/bin/bash
# Australia weekly: members, bills and House and Senate divisions of the
# Federal Parliament (tools/au_rollcalls.py), the week ahead
# (tools/au_schedule.py), speeches on our ground (tools/au_debates.py), the
# states and territories (tools/au_states.py), the judge when AU_JUDGE is on,
# the edition and its DM to Christopher (tools/au_monitor.py), then (on the
# Mini) publish the raw archive and the store.
#
# Called by .github/workflows/au-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh au-weekly. One script, two callers. Both callers fetch
# the store first and commit data/, editions/, partner_site/ and docs/
# afterwards.
#
#     AU_RECLASSIFY=true    re-derive every stored AU bill's and division's
#                           areas, offline, before the pull (after a taxonomy
#                           or watchlist-au change), the states' too
#                           (watchlist-au-states)
#     AU_JUDGE=on           score new items with the PAID API judge (SPEND
#                           NEEDS A YES; read from the repo variable when unset
#                           and gh is available). The paid alternative, OFF:
#                           since 9 October 2026 the free default is the
#                           session judge, jobs/au-session-judge.sh (Claude
#                           Code on the Mini, Fridays 03:10), which rewrites
#                           this edition with its scores.
#     AU_PUBLISH=false      collect and write the edition only. The GitHub workflow sets it and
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
# AU_PUBLISH=false the collector's exit code is passed straight through, so a
# gap turns the GitHub step red and the failure alert hears of it.
#
# SPEAKS ONCE A DAY. An edition already committed for today means another
# run (the Mini, or a GitHub backup) has sent the DM: it is rewritten, not
# resent, as jobs/us-weekly.sh does.
#
# mini_run: commit editions partner_site docs briefs
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -eo pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped by db_state.py --push) is keyed on the
# workflow's name; on the Mini there is no GITHUB_WORKFLOW, so name it here or
# the coverage watch would never see the Mini's runs.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Australia weekly}"
# The DM goes to Christopher alone (decided 9 October 2026). On the Mini the
# Slack token comes from ~/runner/env, as for Division watch.
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
if [ "${AU_RECLASSIFY:-}" = "true" ]; then
  python3 tools/au_rollcalls.py --reclassify
  python3 tools/au_states.py --reclassify || echo "  [gap] the states reclassify failed"
  python3 tools/au_petitions.py --reclassify || echo "  [gap] the petitions reclassify failed"
fi
rc=0
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 45 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
# The third argument keeps the debates' 10 minutes, the states' 8 and the
# forward regional agendas' 5 (below).
python3 tools/au_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 2700 "$SECONDS" 1380)" || rc=$?
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "au-rollcalls failed (exit $rc); no edition, nothing published"
  exit "$rc"
fi

# What a division is ON, in full (19 October 2026, tools/amendment_text.py,
# src/amendtext_au.py): the Chair's question and the motion or amendment moved,
# whole, from the same OpenAustralia day files (the collector keeps 600 and
# 2,500 characters); a tier-1 term in their operative words adds its areas to
# the division (amendment_text, own_areas). A sheet printed only on aph.gov.au
# (which refuses us) is a gap. After the collector, because it re-applies
# every cached match the collector's upsert reset. At most 5 minutes; the rest
# wait a week. Its failure is a [gap] line, never the run's.
r=0
python3 tools/amendment_text.py --cc au --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS" 1380)" || r=$?
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
  echo "  [gap] the amendment text step failed (exit $r); last week's reads stand"
fi

# The week ahead (tools/au_schedule.py): the Register's open-for-disallowance
# list and the Handbook's Parliaments, and (20 October 2026) the House's own
# calendar, Daily Program and Notice Paper from HouseLive (live.reps.gov.au,
# robots.txt asked) into au_sitting_days and au_house_business, which the
# shared agenda step below maps: a few requests, under a minute. After
# the collector, because an instrument joins its enabling Act's bill through
# au_bills. A failure is a gap, never a lost edition: the edition then says
# when the week ahead was last read, or that it never was.
python3 tools/au_schedule.py || echo "  [gap] au-schedule exited non-zero; Coming up shows the last read"

# The Ministry and the Opposition's shadow ministry (tools/pull_au_ministers.py,
# 29 October 2026) for the Ministers page (src/country_ministers_page.py): four
# requests to the Parliamentary Handbook API, 2.5 s apart, through
# src/robots_guard. A refused or unreadable answer is a [gap] that keeps the
# stored rows and marks nobody gone (exit 3); never the run's.
r=0
python3 tools/pull_au_ministers.py || r=$?
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
  echo "  [gap] au-ministers exited $r; the Ministers page shows the last read"
fi

# Committees (tools/au_committees.py, src/au_committees.py, 29 October 2026):
# aph.gov.au's committee pages refuse us, so the Parliamentary Handbook API
# gives the current committees and their seats (stale memberships left out),
# and the Hansard's COMMITTEES sections the business: references and the
# Selection of Bills Committee's referrals with their reporting dates,
# reports presented and government responses, for the Committees page's
# inquiry cards and the shared agenda's reporting dates (below). After the
# collector: a day file it fetched this run is read from today's archive, no
# second download. At most seven minutes; the Parliament's backfill drains
# newest first over a few runs. A failure is a gap, never the run's.
python3 tools/au_committees.py --budget-seconds "$(bash tools/collector_budget.sh 420 "$SECONDS" 1380)" \
  || echo "  [gap] au-committees exited non-zero; the Committees page shows the last read"

# Debates (tools/au_debates.py): speeches on our ground from the same day
# files, after the collector so au_offices knows every speaker. Newest days
# first under a 10-minute budget (the workflow allows 60 minutes in all):
# the 48th Parliament's backfill (158 day files, about 8 s each) drains over
# three runs, then a sitting week is about a minute. A failure is a gap: the
# days it missed are read next run.
python3 tools/au_debates.py --budget-seconds 600 || echo "  [gap] au-debates exited non-zero; unread days wait for next week"

# Elections (tools/pull_au_elections.py, 29 October 2026) for the Elections
# page (src/country_elections_page.py): the AEC Tally Room's index and two
# Parliamentary Handbook lists every run (three requests), each event's
# results once (about 70 requests the first run, five minutes at most; the
# rest wait a week), 2.5 s apart per host, robots.txt asked at run time. A
# refused page is a [gap] that keeps what is stored (exit 3); never the run's.
r=0
python3 tools/pull_au_elections.py --budget-seconds 300 || r=$?
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
  echo "  [gap] au-elections exited $r; the Elections page shows the last read"
fi

# Petitions (tools/au_petitions.py, src/au_petitions.py, 29 October 2026):
# aph.gov.au's e-petitions refuse us, so the petitions the House presents
# and the Senate receives are read from the official Hansard XML that
# OpenAustralia mirrors (origxml), into country_petitions (cc au) for the
# edition's Petitions block and the shared petitions page, with the House's
# ministerial responses. After the collector: a day file it fetched this run
# is read from today's archive (no second download) and only a day with a
# PETITIONS heading costs an origxml fetch. Newest first, at most five
# minutes; the 48th Parliament's backfill drains over a few runs. A failure
# is a gap, never the run's.
python3 tools/au_petitions.py --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS" 780)" \
  || echo "  [gap] au-petitions exited non-zero; unread days wait for next week"

# The states and territories (tools/au_states.py, docs/australia-states-scope.md,
# 13 October 2026): each state's bills with their stage, Acts, and divisions
# with every member's vote (New South Wales from its Hansard API; Victoria,
# South Australia, Tasmania and the ACT from their Votes and Proceedings,
# Minutes or Hansard records, added the same day), into the aus_* tables, for
# the edition's States and territories section. Twelve sources, robots.txt
# asked at run time; the budget went from 5 to 8 minutes for the four records
# sources, each capped per run, whose first backfill and NSW's drain newest
# first over a few weekly runs. Exit 3 is gaps recorded, never a lost
# edition: last week's rows stand.
python3 tools/au_states.py --budget-seconds "$(bash tools/collector_budget.sh 480 "$SECONDS")" \
  || echo "  [gap] au-states: the states layer recorded gaps or failed; last week's rows stand"
# Forward regional agendas (tools/regional_agenda_step.sh, 16 October 2026):
# the states' and territories' notice papers, sitting calendars and committee
# hearings into regional_agenda, for the countdown. At most five minutes (kept
# back from the collector's budget above); never the run's.
bash tools/regional_agenda_step.sh au "$SECONDS"

# Division results (tools/pull_au_seat_results.py, 29 October 2026) for the
# Constituencies page and its seat pages (src/au_constituencies.py): the AEC
# Tally Room's index every run (one request), each event's results once
# (about 75 requests the first time, five minutes at most; the rest wait a
# week), 2.5 s apart, robots.txt asked at run time. A refused page is a [gap]
# that keeps what is stored (exit 3); never the run's.
r=0
python3 tools/pull_au_seat_results.py --budget-seconds 300 || r=$?
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
  echo "  [gap] au-seat-results exited $r; the Constituencies pages show the last read"
fi

JUDGE="${AU_JUDGE:-}"
if [ -z "$JUDGE" ] && [ -z "${GITHUB_ACTIONS:-}" ] && command -v gh >/dev/null 2>&1; then
  JUDGE=$(gh variable get AU_JUDGE -R thejoycething-code/parl-monitor 2>/dev/null || true)
fi
if [ "$JUDGE" = "on" ]; then
  python3 tools/au_triage.py --limit 800 --budget-seconds 1800 || echo "  [gap] au-triage exited non-zero; unscored items wait for next week"
else
  python3 tools/au_triage.py --dry-run
fi

# The 5CA sheets (tools/au_5ca.py, data/5ca/au-5ca-*.csv): offline, from the
# store just collected, as prov_5ca.py runs in the provinces weekly. Only
# SIGNED readings in config/au_stance.yaml place anyone. A failure is a gap,
# never a lost week.
python3 tools/au_5ca.py --all || echo "  [gap] the 5CA sheets failed; last week's stand"

# The vote page (partner_site/au-votes.html) is no longer built here (23 October 2026: Chris, 'Move them onto the shared template'):
# tools/make_country_votes.py writes it on the shared template
# (src/older_vote_pages.py) at every deploy (jobs/deploy-tracker.sh) and in the
# Sunday editions-session-judge job. tools/make_au_votes.py and the docs/ copy
# are gone.

TODAY=$(date +%Y-%m-%d)
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh au
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment and disallowance deadlines are
# this week's countdown rows. Never fatal.
bash tools/secondary_leg_step.sh au
# The shared agenda (tools/country_agenda.py au, src/agendas/au.py, 19 October
# 2026): maps what tools/au_schedule.py stored into country_agenda, the
# countdown layout's sitting-days line and This week / Further afield tables.
# After that step, before the edition. A failure is a [gap]; the edition
# renders from the last run.
python3 tools/country_agenda.py au || echo "  [gap] the shared agenda step failed for au"
if git ls-files --error-unmatch "editions/au-monitor-$TODAY.md" >/dev/null 2>&1; then
  echo "edition for $TODAY already committed: rewriting it, not resending the DM"
  python3 tools/au_monitor.py --edition
else
  python3 tools/au_monitor.py --edition --dm
fi
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py, 21
# October 2026): a draft RF4 brief in briefs/ for each new watched or tier-1
# bill (this edition's own bill table, src/country_briefs.own_bills), NOT
# READY until its direction is confirmed in config/au_stance.yaml; unedited
# briefs are refreshed. Offline, from the store as it stands; sends nothing.
# A failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc au \
  || echo "  [gap] country-briefs failed for au; last week's briefs stand"
# Debate packs (tools/country_debate_packs.py, src/country_packs_auto.py, 21
# October 2026): a pack in data/packs/ for each big date or watched bill on
# this country's countdown in the next fortnight, in its language with an
# English staff summary (summary.md), refreshed while the debate is ahead.
# Offline, after the edition, from the store as it stands; sends nothing, no
# social clips. A failure is a [gap] line and never costs the store.
python3 tools/country_debate_packs.py --cc au \
  || echo "  [gap] debate packs failed for au; last week's packs stand"

if [ "${AU_PUBLISH:-true}" = "false" ]; then
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "au-rollcalls recorded gaps; publishing what it stored"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
