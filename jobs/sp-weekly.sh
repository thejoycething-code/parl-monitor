#!/bin/bash
# Holyrood weekly on the Mac Mini (tools/mini_run.sh sp-weekly, Fridays 07:00
# London): roster, questions and motions, divisions and member votes,
# committee scrutiny, the forward agenda (sp_agenda), Scottish Government consultations, petitions, the scored
# divisions and the Holyrood 5CA sheets; then the raw archive and the store.
# .github/workflows/sp-weekly.yml is the backup and skips itself when this
# has run (mini-check).
#
# THE SAME STEPS AS THE WORKFLOW, IN ITS ORDER (tests/test_mini_jobs.py holds
# the two together). As there, every step runs whatever the one before did,
# and whatever was gathered is published. Nothing here spends or posts.
# Holyrood's vote page on the shared template (sp-votes.html, src/uk_vote_pages.py),
# rebuilt from this run's store, goes out with the commit (the workflow's
# `git add` names the same file). The old msp-votes.html is gone
# (23 October 2026: Chris, 'Remove the partner vote trackers').
# mini_run: commit partner_site/sp-votes.html
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mac Mini there is no GITHUB_WORKFLOW, so name it.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Holyrood weekly}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1

rc=0
python3 tools/sp_pull.py || rc=1
python3 tools/sp_divisions.py || rc=1
python3 tools/sp_committees.py || rc=1
python3 tools/sp_agenda.py || rc=1
python3 tools/dg_consultations.py --nation scotland || rc=1
python3 tools/dv_petitions.py --nation scotland || rc=1
python3 tools/sp_score.py --apply || rc=1
python3 tools/devolved_5ca.py --nation scotland || rc=1
python3 tools/make_country_votes.py --country sp || rc=1
# Secondary legislation (23 October 2026: Chris, "source the data where we
# are short"): the Scottish Statutory Instruments on our ground from legislation.gov.uk
# with their making, laying and coming into force (tools/secondary_leg_step.sh,
# src/secondary_leg_sources/sp.py), for the UK edition's devolved section.
# Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/secondary_leg_step.sh sp

# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
