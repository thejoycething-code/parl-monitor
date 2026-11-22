#!/bin/bash
# Senedd weekly on the Mac Mini (tools/mini_run.sh sd-weekly, Thursdays 07:00 London).
# Includes the forward agenda (tools/sd_agenda.py -> sd_agenda).
# .github/workflows/sd-weekly.yml is the backup and skips itself when this has run
# (mini-check).
#
# THE SAME STEPS AS THE WORKFLOW'S SCHEDULED RUN, IN ITS ORDER
# (tests/test_mini_jobs.py holds the two together). As there, every step runs whatever the one before did.
# Whatever was gathered is published, as the workflow's guarded publish
# steps do.
# The Senedd's vote page on the shared template (sd-votes.html, src/uk_vote_pages.py),
# rebuilt from this run's store, goes out with the commit (the workflow's
# `git add` names the same file). The old ms-votes.html is gone
# (23 October 2026: Chris, 'Remove the partner vote trackers').
# mini_run: commit partner_site/sd-votes.html
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mac Mini there is no GITHUB_WORKFLOW, so name it.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Senedd weekly}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1

rc=0
python3 tools/sd_members.py || rc=1
python3 tools/sd_pull.py || rc=1
python3 tools/sd_divisions.py --parl 908 || rc=1
python3 tools/sd_bills.py || rc=1
python3 tools/sd_committees.py || rc=1
python3 tools/sd_agenda.py || rc=1
python3 tools/dg_consultations.py --nation wales || rc=1
python3 tools/dv_petitions.py --nation wales || rc=1
python3 tools/devolved_score.py --nation wales --apply || rc=1
python3 tools/devolved_5ca.py --nation wales || rc=1
python3 tools/make_country_votes.py --country sd || rc=1
# Secondary legislation (23 October 2026: Chris, "source the data where we
# are short"): the Welsh Statutory Instruments on our ground from legislation.gov.uk
# with their making, laying and coming into force (tools/secondary_leg_step.sh,
# src/secondary_leg_sources/sd.py), for the UK edition's devolved section.
# Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/secondary_leg_step.sh sd

# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
