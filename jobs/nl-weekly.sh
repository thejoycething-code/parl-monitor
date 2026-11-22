#!/bin/bash
# Netherlands weekly: the Tweede Kamer's fracties, members and every vote
# with every position (tools/nl_rollcalls.py), then publish the raw archive
# and the store.
#
# Called by .github/workflows/nl-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh nl-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards; publishing is this script's
# own last step, as mini_run.sh requires.
#
#     NL_RECLASSIFY=true    re-derive every stored NL zaak's and vote's areas,
#                           offline, before the pull (after Chris approves
#                           config/taxonomy-nl.yaml, or a watchlist-nl change),
#                           the Eerste Kamer's included (NL4)
#
# THE EERSTE KAMER (NL4, 10 October 2026): tools/nl_eerstekamer.py runs after
# the Tweede Kamer's collector, reading eerstekamer.nl's vote pages back to two
# weeks before its newest stored vote (the first run back to June 2023).
#
# Exit codes. The collector exits 3 when it stored what it could and recorded
# gaps (in the gaps table and as [gap] lines in the log): that run is still
# published, and this script exits 0 so the caller commits the sidecars with
# it. Any other failure publishes NOTHING and exits non-zero: a half-written
# store is not worth the divergence of a published store whose sidecar never
# got committed, and the next run re-reads whatever this one missed (the
# collector re-reads a six-week window every week).
#
# THE EDITION (10 October 2026): after the collector, the Dutch weekly
# edition (tools/nl_monitor.py, src/country_edition.py) is rendered to
# editions/nl-monitor-<date>.md and DMed to Chris alone. Once a day: an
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
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mini there is no GITHUB_WORKFLOW, so name it here or
# the coverage watch would never see the Mini's runs.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Netherlands weekly}"
if [ "${NL_RECLASSIFY:-}" = "true" ]; then
  python3 tools/country_petitions.py nl --reclassify
  python3 tools/country_gov_docs.py nl --reclassify
  python3 tools/nl_rollcalls.py --reclassify
  python3 tools/nl_chamber.py --reclassify
  python3 tools/nl_eerstekamer.py --reclassify
fi
rc=0
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 45 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
python3 tools/nl_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 2700 "$SECONDS" 600)" || rc=$?
# The Eerste Kamer (NL4, 10 October 2026): its vote pages on eerstekamer.nl,
# politely (one page a second, robots.txt respected). A gap (exit 3) is
# reported like the Tweede Kamer's; a failure is logged and never stops the
# Tweede Kamer's publish below (the EK pull commits only at its end).
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  ek=0
  python3 tools/nl_eerstekamer.py --budget-seconds 600 || ek=$?
  if [ "$ek" -eq 3 ]; then
    rc=3
  elif [ "$ek" -ne 0 ]; then
    echo "  [gap] nl-eerstekamer failed (exit $ek); the Tweede Kamer is still published"
  fi
fi
# What was said and asked in the chamber (tools/nl_chamber.py, parity layer 5):
# time-boxed to what is left of the hour, never fatal, skipped on GitHub.
bash tools/chamber_step.sh nl "$SECONDS"
# What a vote is ON, not just its title (16 October 2026, tools/amendment_text.py,
# src/amendtext_nl.py): for votes whose titles only name an amendment, motion or
# order of the day, the Tweede Kamer's OData: each amendment's or motion's own document, matched with the country's taxonomy; a tier-1 term in
# the text's purpose adds its areas to the vote (amendment_text). After the
# collector and any reclassify, because it re-applies every cached match the
# collector's upsert reset. New reads within its budget; the rest wait a week.
# Its failure (exit other than 0 or 3) is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  r=0
  python3 tools/amendment_text.py --cc nl --budget-seconds "$(bash tools/collector_budget.sh 900 "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] the amendment text step failed (exit $r); last week's reads stand"
  fi
fi
# The week ahead (src/agenda.py, tools/country_agenda.py): the agenda read
# into the store after the collector, so its bills match this week's store
# and the edition below shows it. Its failure is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_agenda.py nl || echo "  [gap] the week-ahead agenda step failed"
fi
# Petitions and consultations (tools/country_petitions.py, src/petitions.py):
# this country's open petitions, initiatives and consultations read into the
# store before the edition, which shows the new ones on our ground, the
# thresholds crossed and the deadlines. Its failure is a [gap] line, never
# the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_petitions.py nl || echo "  [gap] the petitions step failed"
fi
# Ministers and departments (tools/pull_intl_ministers.py, src/intl_ministers.py,
# 29 October 2026): who holds each government post, for /nl/ministers.html.
# robots.txt asked for every request, 2.5 s apart; a refused or unreadable
# list is a [gap] that keeps the stored rows and marks nobody gone (exit 3).
# At most five minutes of what the hour leaves; never fatal.
python3 tools/pull_intl_ministers.py nl --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] nl-ministers recorded gaps or failed; the Ministers page shows the last read"
# Court rulings (tools/country_courts.py, src/court_sources/nl.py; parity
# package 6, 21 October 2026): the constitutional or supreme court's new
# decisions into nl_rulings, before the edition, which shows those on our
# ground. At most five minutes of what the hour leaves
# (tools/collector_budget.sh); robots.txt asked for every request; exit 3
# is gaps recorded. Never fatal: a failure is a [gap] line.
python3 tools/country_courts.py nl --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] nl-courts recorded gaps or failed; the next run retries"
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh nl
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment and disallowance deadlines are
# this week's countdown rows. Never fatal.
bash tools/secondary_leg_step.sh nl
# The edition, from the store just collected (not when the collector failed
# outright: a half-read week is not worth a DM).
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  TODAY=$(date +%Y-%m-%d)
  # THE REVIEW WINDOW (src/edition_review.py, config/edition-review.yaml): with the
  # review on, --dm writes reviews/nl-review-<date>.md instead of sending, and
  # jobs/edition-publish.sh sends the edition, honouring the review, at the window's end.
  if git ls-files --error-unmatch "editions/nl-monitor-$TODAY.md" >/dev/null 2>&1; then
    echo "edition for $TODAY already committed: rewriting it, not resending the DM"
    python3 tools/nl_monitor.py --edition || echo "  [gap] the edition failed to render"
  else
    python3 tools/nl_monitor.py --edition --dm || echo "  [gap] the edition or its DM failed"
  fi
fi
# Member intelligence (tools/member_intel.py, src/member_intel.py): committee seats and nevenfuncties, gegevensmagazijn OData,
# into mi_groups / mi_interests before the profiles read them. A failure is a
# [gap] line; last week's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_intel.py nl \
    || echo "  [gap] member-intel: nl not fully read; last week's rows kept"
fi
# Attendance (tools/country_attendance.py, src/attendance.py): the Tweede Kamer's committee-debate participants and zaken (Activiteit OData, two requests),
# into att_sittings / att_marks / att_referrals before the profiles read them. A failure is a
# [gap] line; last week's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_attendance.py nl \
    || echo "  [gap] attendance: nl not fully read; last week's rows kept"
fi
# Length of service (tools/member_service.py, src/member_service.py): every period each
# member has sat, from the gegevensmagazijn's FractieZetelPersoon, a few pages a week;
# (the tool skips a read that is not due), before the profiles and vote pages read it.
# A failure is a [gap] line; last run's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_service.py nl \
    || echo "  [gap] member-service: nl not fully read; last run's rows kept"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/nl/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_profiles.py nl \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# this country's watched and tier-1 votes not briefed yet, written to
# data/briefs/ and sent in one DM to Chris alone, de-duplicated in
# data/vote-briefs/nl.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_vote_briefs.py --country nl --send \
    || echo "  [gap] vote briefs failed for nl; the next run retries"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "nl-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "nl-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/nl_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc nl \
  || echo "  [gap] country-briefs failed for nl; last week's briefs stand"
# Debate packs (tools/country_debate_packs.py, src/country_packs_auto.py, 21
# October 2026): a pack in data/packs/ for each big date or watched bill on
# this country's countdown in the next fortnight, in its language with an
# English staff summary (summary.md), refreshed while the debate is ahead.
# Offline, from the store as it stands; sends nothing, no social clips. A
# failure is a [gap] line and never costs the store.
python3 tools/country_debate_packs.py --cc nl \
  || echo "  [gap] debate packs failed for nl; last week's packs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
