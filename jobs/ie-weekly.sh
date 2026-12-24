#!/bin/bash
# Ireland weekly: Oireachtas members, bills and divisions (with the amendment
# behind each amendment vote) into the ie_* tables; the week ahead,
# parliamentary questions and debate speeches (phase 2); the judge when
# IE_JUDGE is on; then the edition and its DM to Christopher.
#
# Called by .github/workflows/ie-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh ie-weekly. One script, two callers (docs/mac-mini.md).
# Both callers fetch the store first and commit data/, editions/, partner_site/
# and docs/ after.
#
#     IE_RECLASSIFY=true   re-derive stored areas offline first (after a
#                          taxonomy or watchlist-ie change)
#     IE_JUDGE=on          score new items with the PAID API judge (read from
#                          the repo variable when unset and gh is available).
#                          The paid alternative, OFF: since 9 October 2026
#                          the free default is the session judge,
#                          jobs/ie-session-judge.sh (Claude Code on the Mini,
#                          Fridays 18:30), which rewrites this edition with
#                          its scores.
#     IE_QUESTIONS_BUDGET / IE_DEBATES_BUDGET
#                          seconds for the questions and debates steps (else
#                          what the job has left, capped; see below)
#     IE_PUBLISH=false     leave publishing to the caller (the workflow, whose
#                          own guarded steps publish the archive and the
#                          store, as in us-weekly.yml); exit with the
#                          collector's status, so gaps turn the step red
#
# By default (the Mini) this script publishes too: the raw archive, then the
# store. GAPS DO NOT FAIL IT THEN. A published store whose sidecar is never
# committed is refused by every later pull (SHA MISMATCH), and mini_run.sh
# commits only after a clean exit. So a run that finished publishes and
# exits 0, its gaps in the gaps table and as "[gap]" lines in the log; a run
# that crashed publishes nothing and fails.
#
# SPEAKS ONCE A DAY, as jobs/us-weekly.sh does. An edition already committed
# for today means another run (the Mini, or a GitHub backup) has sent the DM:
# it is rewritten, not resent. The edition is written even in a week with
# gaps; it says what it holds.
#
# mini_run: commit editions partner_site docs briefs
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -eo pipefail
cd "$(dirname "$0")/.."
# The heartbeat names the pipeline, not "local", when the Mini runs this
# (tools/db_state.py stamps GITHUB_WORKFLOW into source_runs).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Ireland weekly}"
# The DM goes to Christopher alone (9 October 2026). On the Mini the Slack
# token comes from ~/runner/env, as for Division watch and the US weekly.
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
LOG="${IE_LOG:-$(mktemp -t ie-weekly.XXXXXX)}"
LOG_DIR="$(dirname "$LOG")"
if [ "${IE_RECLASSIFY:-}" = "true" ]; then
  python3 tools/ie_rollcalls.py --reclassify
fi
rc=0
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 25 minutes (tools/collector_budget.sh).
python3 tools/ie_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 1500 "$SECONDS")" 2>&1 | tee "$LOG" || rc=$?
if ! grep -q "  store: " "$LOG"; then
  echo "ie-weekly: the collector did not finish (exit $rc); no edition, nothing published"
  [ "$rc" -eq 0 ] && rc=1
  exit "$rc"
fi
[ "$rc" -ne 0 ] && echo "ie-weekly: finished with gaps (exit $rc); going on with what it stored"

# What a vote is ON, not just its question (19 October 2026, tools/amendment_text.py,
# src/amendtext_ie.py): for divisions on a motion, and amendment votes whose
# mover the collector did not find (a deferred division), the motion's or
# amendment's own words from the division's debate section; a tier-1 term in
# its operative words adds its areas to the vote (amendment_text, own_areas).
# After the collector, because it re-applies every cached match the collector's
# upsert reset. At most 5 minutes; the rest wait a week. Its failure is a
# [gap] line, never the run's.
r=0
python3 tools/amendment_text.py --cc ie --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS" 2100)" || r=$?
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
  echo "  [gap] the amendment text step failed (exit $r); last week's reads stand"
fi
# The Ministers page (tools/pull_ie_ministers.py, 29 October 2026;
# src/country_ministers_page.py): the Government and the Ministers of State
# from the Oireachtas members API (two requests), the Tánaiste and the
# Sinn Féin, Labour and Social Democrats front benches from English Wikipedia's
# Action API (four requests; approved 29 October 2026), 2.5 seconds apart per
# host. After the collector, whose ie_members the spokespeople are matched to.
# A refused source is a [gap] that keeps the stored rows; never fatal.
python3 tools/pull_ie_ministers.py | tee "$LOG_DIR/ie-ministers.log" \
  || echo "  [gap] the ministers step ended with gaps; the rows stored stand"

# Phase 2 (9 October 2026): the week ahead, parliamentary questions and debate
# speeches, before the judge (which scores questions and speeches) and the
# edition (its Coming up, Questions and Debate sections). Their gaps are
# logged, never fatal: the edition says what the store holds, as in
# jobs/us-weekly.sh.
#
# The schedule is one page (about 1.7 MB) and seconds. Questions and debates
# read a week at a time, newest first, and their backfill to the Dáil's first
# sitting (about 95 weeks: 30 s a week of questions, 25 s a week of debates,
# measured) DRAINS OVER RUNS. Each gets WHAT THE JOB HAS LEFT, capped: at most
# 5 minutes each on GitHub (the backup; keep it inside the workflow's 45) and
# 15 and 20 on the Mini, always keeping 20 minutes for the judge and, for
# the edition and the store transfers, 5 on GitHub and 20 on the Mini (its
# store upload took 13 to 16 minutes on 10 and 11 October 2026;
# tools/collector_budget.sh). The Mini's limit is the JOB_TIMEOUT that
# tools/mini_run.sh exports (90 minutes, set in the plist on 11 October 2026: the store upload alone takes 13 to 16).
# The week ahead (tools/ie_schedule.py): the detailed schedule page and, since
# 20 October 2026, the Dáil's order paper app (dailbusinessapi.oir.ie, its
# Business Committee's Thursday slots about five weeks ahead, and the report's
# resumption date after a recess). Two or three requests more.
python3 tools/ie_schedule.py | tee "$LOG_DIR/ie-schedule.log" \
  || echo "  [gap] the week-ahead step ended with gaps; the edition says what it has"
if [ -n "${GITHUB_ACTIONS:-}" ]; then JOB_LIMIT=2700; Q_MAX=300; D_MAX=300; TRANSFERS=300
else JOB_LIMIT="${JOB_TIMEOUT:-3600}"; Q_MAX=900; D_MAX=1200; TRANSFERS=1200; fi
JUDGE="${IE_JUDGE:-}"
if [ -z "$JUDGE" ] && [ -z "${GITHUB_ACTIONS:-}" ] && command -v gh >/dev/null 2>&1; then
  JUDGE=$(gh variable get IE_JUDGE -R thejoycething-code/parl-monitor 2>/dev/null || true)
fi
# The 20 minutes kept for the judge are kept only when the paid judge is on
# (IE_JUDGE has been off since 10 October 2026: the free session judge scores
# on the Mini afterwards, in its own job), so questions and debates get them.
if [ "$JUDGE" = "on" ]; then JUDGE_S=1200; else JUDGE_S=0; fi
# GOVDOCS_S (20 October 2026): the gov docs step after these reads eighteen
# sources since the agency readers (src/gov_doc_sources/_ie_agencies.py):
# about four minutes measured on the first two runs (HSE listings and text
# reads the most, 111 s), so questions and debates leave it six.
GOVDOCS_S=360
budget_left() {  # $1: the step's cap
  local left=$(( JOB_LIMIT - SECONDS - JUDGE_S - TRANSFERS - GOVDOCS_S ))
  echo $(( left < $1 ? left : $1 ))
}
Q_BUDGET="${IE_QUESTIONS_BUDGET:-$(budget_left "$Q_MAX")}"
if [ "$Q_BUDGET" -ge 60 ]; then
  python3 tools/ie_questions.py --budget-seconds "$Q_BUDGET" | tee "$LOG_DIR/ie-questions.log" \
    || echo "  [gap] the questions step ended with gaps; the edition shows what the store holds"
else
  echo "  [gap] questions skipped: ${Q_BUDGET}s left in the job's budget" | tee "$LOG_DIR/ie-questions.log"
fi
# The answers' full text (19 October 2026, src/pq_answers_ie.py): the week's
# questions are written by ie_questions.py itself; this drains the older ones
# on our ground (one sitting day a request) and re-applies every stored
# answer's gated areas after a --reclassify. At most five minutes, never fatal.
A_BUDGET="$(budget_left 300)"
if [ "$A_BUDGET" -ge 60 ]; then
  python3 tools/pq_answers.py --cc ie --budget-seconds "$A_BUDGET" | tee "$LOG_DIR/ie-pq-answers.log" \
    || echo "  [gap] the answers step ended with gaps; stored answers stand"
fi
D_BUDGET="${IE_DEBATES_BUDGET:-$(budget_left "$D_MAX")}"
if [ "$D_BUDGET" -ge 60 ]; then
  python3 tools/ie_debates.py --budget-seconds "$D_BUDGET" | tee "$LOG_DIR/ie-debates.log" \
    || echo "  [gap] the debates step ended with gaps; the edition shows what the store holds"
else
  echo "  [gap] debates skipped: ${D_BUDGET}s left in the job's budget" | tee "$LOG_DIR/ie-debates.log"
fi

if [ "$JUDGE" = "on" ]; then
  python3 tools/ie_triage.py --budget-seconds 1200 | tee "$LOG_DIR/ie-triage.log" || rc=$?
fi

# The 5CA sheets (tools/ie_5ca.py, data/5ca/ie-5ca-*.csv): offline, from the
# store just collected, as prov_5ca.py runs in the provinces weekly. Only
# SIGNED readings in config/ie_stance.yaml place anyone. A failure is a gap,
# never a lost week.
python3 tools/ie_5ca.py --all | tee "$LOG_DIR/ie-5ca.log" \
  || echo "  [gap] the 5CA sheets failed; last week's stand"

# The Register of Members' Interests (tools/member_intel.py ie,
# src/member_registers.py, 19 October 2026): each House's newest register PDF
# from data.oireachtas.ie (two requests, never archived: the family rule),
# members' own items into mi_interests; the vote tracker below shows them.
# Since 20 October 2026 also every member's current committee seats (the
# Oireachtas API's /v1/members, two requests) into mi_groups ('ie-committees').
# A failure is a [gap] line; last run's rows stand.
python3 tools/member_intel.py ie | tee "$LOG_DIR/ie-member-intel.log" \
  || echo "  [gap] member-intel: ie not fully read; last run's rows kept"

# Length of service (tools/member_service.py ie, src/member_service.fetch_ie; 23
# October 2026: Chris, "Do whatever else is possible for parity"): every Dáil and
# Seanad membership of each member, dated party spells, offices and committee
# seats from the Oireachtas members API (one House a request, back to the first
# membership of any member held; about 25 requests, every four weeks), before the
# vote page reads it. A failure is a [gap] line; last run's rows stand.
python3 tools/member_service.py ie | tee "$LOG_DIR/ie-member-service.log" \
  || echo "  [gap] member-service: ie not fully read; last run's rows kept"

# The vote page (partner_site/ie-votes.html) is no longer built here (23 October 2026: Chris, 'Move them onto the shared template'):
# tools/make_country_votes.py writes it on the shared template
# (src/older_vote_pages.py) at every deploy (jobs/deploy-tracker.sh) and in the
# Sunday editions-session-judge job. tools/make_ie_votes.py and the docs/ copy
# are gone.

TODAY=$(date +%Y-%m-%d)
# Court rulings (tools/country_courts.py, src/court_sources/ie.py; parity
# package 6, 21 October 2026): the constitutional or supreme court's new
# decisions into ie_rulings, before the edition, which shows those on our
# ground. At most five minutes of what the hour leaves
# (tools/collector_budget.sh); robots.txt asked for every request; exit 3
# is gaps recorded. Never fatal: a failure is a [gap] line.
# The courts' narrowing (src/courts.IE_WEAK, 24 December 2026) re-applied to
# every stored ruling first, offline, so a change to the list reaches rows read
# before it; then the employment decisions resting only on src/ie_wrc DROP terms.
python3 tools/country_courts.py ie --reclassify || echo "  [gap] ie-courts reclassify failed"
python3 tools/ie_wrc.py --regate || echo "  [gap] ie-wrc re-gate failed"
python3 tools/country_courts.py ie --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] ie-courts recorded gaps or failed; the next run retries"
# Employment and equality decisions (tools/ie_wrc.py, 23 December 2026): the
# Workplace Relations Commission's and Labour Court's decisions of the last
# three weeks into ie_rulings (kind 'tribunal'), through the courts' gate, 3 s
# a request. At most five minutes. Never fatal: a failure is a [gap] line.
python3 tools/ie_wrc.py --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] ie-wrc recorded gaps or failed; the next run retries"
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh ie
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment and disallowance deadlines are
# this week's countdown rows. Never fatal.
bash tools/secondary_leg_step.sh ie
# The Constituencies pages (tools/pull_ie_seat_history.py, 29 October 2026;
# src/ie_constituencies.py): the current Dáil's members from the Oireachtas
# members API (every earlier Dáil once, when the store lacks it: 34 requests
# the first time) and each of the 43 constituencies' English Wikipedia
# articles (approved 29 October 2026): one request for their revision ids, the
# changed ones read again, ten to a request; 2.5 seconds apart per host. The
# boundaries are data/geo/ie-dail.geojson (tools/fetch_ie_boundaries.py, by
# hand). Never fatal: a refused source is a [gap] that keeps the stored rows.
python3 tools/pull_ie_seat_history.py | tee "$LOG_DIR/ie-seat-history.log" \
  || echo "  [gap] the seat history step ended with gaps; the rows stored stand"
# The shared agenda (tools/country_agenda.py ie, src/agendas/ie.py, 19 October
# 2026): maps what tools/ie_schedule.py stored into country_agenda, the
# countdown layout's sitting-days line and This week / Further afield tables.
# After that step, before the edition. A failure is a [gap]; the edition
# renders from the last run.
python3 tools/country_agenda.py ie | tee "$LOG_DIR/ie-agenda.log" \
  || echo "  [gap] the shared agenda step failed for ie"
# The Elections page (tools/ie_elections.py, 29 October 2026;
# src/ie_elections_page.py): the Dáil's vacancies and by-election winners from
# the Oireachtas members API, the last general election and the latest
# by-elections' polling day from the Electoral Commission's pages (three
# requests, 2.5 seconds apart per host), the latest possible general election
# from config/ie_elections.yaml. Before the edition. Never fatal.
python3 tools/ie_elections.py | tee "$LOG_DIR/ie-elections.log" \
  || echo "  [gap] the elections step ended with gaps; the rows stored stand"
# Members lobbied (tools/pull_ie_lobbying.py, src/lobbying.py; 24 November
# 2026, Chris: "lobbying meetings"): the Register of Lobbying's returns for
# the open period and the one before (two CSV requests), each return naming a
# sitting TD or senator stored against them. Never fatal.
python3 tools/pull_ie_lobbying.py | tee "$LOG_DIR/ie-lobbying.log" \
  || echo "  [gap] the lobbying step ended with gaps; the rows stored stand"
if git ls-files --error-unmatch "editions/ie-monitor-$TODAY.md" >/dev/null 2>&1; then
  echo "edition for $TODAY already committed: rewriting it, not resending the DM"
  python3 tools/ie_monitor.py --edition | tee "$LOG_DIR/ie-monitor.log"
else
  python3 tools/ie_monitor.py --edition --dm | tee "$LOG_DIR/ie-monitor.log"
fi
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py, 21
# October 2026): a draft RF4 brief in briefs/ for each new watched or tier-1
# bill (this edition's own bill table, src/country_briefs.own_bills), NOT
# READY until its direction is confirmed in config/ie_stance.yaml; unedited
# briefs are refreshed. Offline, from the store as it stands; sends nothing.
# A failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc ie \
  || echo "  [gap] country-briefs failed for ie; last week's briefs stand"
# Debate packs (tools/country_debate_packs.py, src/country_packs_auto.py, 21
# October 2026): a pack in data/packs/ for each big date or watched bill on
# this country's countdown in the next fortnight, in its language with an
# English staff summary (summary.md), refreshed while the debate is ahead.
# Offline, after the edition, from the store as it stands; sends nothing, no
# social clips. A failure is a [gap] line and never costs the store.
python3 tools/country_debate_packs.py --cc ie \
  || echo "  [gap] debate packs failed for ie; last week's packs stand"

if [ "${IE_PUBLISH:-true}" != "true" ]; then
  exit "$rc"
fi
# The archive before the store: a store citing payloads the archive lacks is
# the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
