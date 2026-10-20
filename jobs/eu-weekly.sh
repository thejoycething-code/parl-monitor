#!/bin/bash
# EU weekly on the Mac Mini (tools/mini_run.sh eu-weekly, Saturdays 11:00 London).
# .github/workflows/eu-weekly.yml is the backup and skips itself when this has run
# (mini-check).
#
# THE SAME STEPS AS THE WORKFLOW'S SCHEDULED RUN, IN ITS ORDER
# (tests/test_mini_jobs.py holds the two together). As there, the steps stop at the first failure.
# Whatever was gathered is published, as the workflow's guarded publish
# steps do.
# Triage no longer spends (paid AI off, 16 October 2026): without
# EU_TRIAGE_PAID=1 it leaves its rows to the free session judge
# (jobs/europe-session-judge.sh, Mondays 14:30). The edition is DMed, with the
# secrets in config/secrets.yaml, as the workflow writes them.
#
# mini_run: commit editions partner_site docs briefs
set -o pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mac Mini there is no GITHUB_WORKFLOW, so name it.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-EU weekly}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1

rc=0
(
  set -e
  python3 tools/eu_dossiers.py
  python3 tools/eu_agenda.py
  python3 tools/eu_texts.py
  python3 tools/eu_rollcalls.py
  python3 tools/eu_courts.py
  python3 tools/eu_pqs.py
  # The Commission's answers to the questions on our ground (19 October 2026,
  # tools/pq_answers.py, src/pq_answers_eu.py); exit 3 is gaps recorded.
  python3 tools/pq_answers.py --cc eu --budget-seconds 300 || [ $? -eq 3 ]
  python3 tools/eu_eci.py
  # eu_committees.py also reads every committee's agenda points from eMeeting
  # (20 October 2026, src/eu_cmte_agenda.py).
  python3 tools/eu_committees.py
  # Delegated acts and RPS measures with their objection periods (20 October
  # 2026, src/secondary_leg_sources/eu.py): never fatal, five minutes at most.
  bash tools/secondary_leg_step.sh eu
  python3 tools/eu_speeches.py
  python3 tools/eu_meps_enrich.py
  python3 tools/eu_triage.py
  # The shared agenda (tools/country_agenda.py eu, src/agendas/eu.py, 19 October
  # 2026): maps eu_agenda and eu_committees into country_agenda for the
  # countdown tables, before the edition. A failure is a [gap], never the run's.
  python3 tools/country_agenda.py eu || echo "  [gap] the shared agenda step failed for eu"
  python3 tools/eu_monitor.py --edition --dm
  python3 tools/make_eu_tracker.py
  python3 tools/make_eu_5ca.py
) || rc=1

# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
