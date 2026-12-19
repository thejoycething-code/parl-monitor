#!/bin/bash
# NI Assembly weekly on the Mac Mini (tools/mini_run.sh ni-weekly, Saturdays 07:00 London).
# .github/workflows/ni-weekly.yml is the backup and skips itself when this has run
# (mini-check).
#
# THE SAME STEPS AS THE WORKFLOW'S SCHEDULED RUN, IN ITS ORDER
# (tests/test_mini_jobs.py holds the two together). As there, the first three steps stop at the first failure and the rest run whatever happened.
# Whatever was gathered is published, as the workflow's guarded publish
# steps do.
# The Assembly's vote page on the shared template (ni-votes.html, src/uk_vote_pages.py),
# rebuilt from this run's store, goes out with the commit (the workflow's
# `git add` names the same file). The old mla-votes.html is gone
# (23 October 2026: Chris, 'Remove the partner vote trackers').
# mini_run: commit partner_site/ni-votes.html
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mac Mini there is no GITHUB_WORKFLOW, so name it.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-NI Assembly weekly}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1

rc=0
# The Marshalled Lists of Amendments (13 December 2026): an amendment's own
# wording where Hansard printed only its number, read by ni_classify below.
# New lists only; a gap here never stops the weekly.
# Exit 3 is "some lists unread" (gaps recorded, e.g. two 2013-14 lists with
# no amendments in them): not a failure of the job (19 December 2026).
python3 tools/ni_marshalled.py --budget-seconds 900 || [ $? -eq 3 ] || rc=1
(
  set -e
  python3 tools/ni_pull.py
  python3 tools/ni_divisions.py
  python3 tools/ni_classify.py --apply
  # Member votes for divisions the classifier has just put on our ground
  # (13 December 2026): the first pass ran before ni_classify, so a division
  # on an unwatched bill (Marriage and Civil Partnership Bill, 7 December)
  # never got its MLAs' votes. The window is the weekly's own.
  python3 tools/ni_divisions.py --classified
) || rc=1
python3 tools/ni_committees.py || rc=1
# The Assembly's own words (13 November 2026): plenary speeches on our ground
# from the Official Report's open data, the last 60 days' sittings not yet
# read (tools/ni_speeches.py). Before this the store held none; the history
# backfill owns the years before.
python3 tools/ni_speeches.py --since-days 60 --budget-seconds 600 || rc=1
python3 tools/ni_committee_evidence.py --sessions latest --budget-seconds 900 --gaps-ok || rc=1
python3 tools/dg_consultations.py --nation ni || rc=1
python3 tools/devolved_score.py --nation ni --apply || rc=1
python3 tools/devolved_5ca.py --nation ni || rc=1
python3 tools/make_country_votes.py --country ni || rc=1
# Secondary legislation (23 October 2026: Chris, "source the data where we
# are short"): the Northern Ireland Statutory Rules on our ground from legislation.gov.uk
# with their making, laying and coming into force (tools/secondary_leg_step.sh,
# src/secondary_leg_sources/ni.py), for the UK edition's devolved section.
# Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/secondary_leg_step.sh ni

# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
