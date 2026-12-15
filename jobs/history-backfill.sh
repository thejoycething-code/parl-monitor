#!/bin/bash
# Everything we record, back to 1 January 2010, a country and a kind at a
# time, on the Mac Mini, repeatedly until nothing is left (23 October 2026:
# Chris, "backfill everyone back to 2010" ... "I mean votes and everything we
# record"). Not a feed (no workflow). By hand, or NIGHTLY since 13 November
# 2026 as a drain: ops/launchd/net.citizengo.parlmonitor.history-backfill.plist
# runs it with HB_PLANS=auto (what is owed, votes first) and, once nothing is
# owed, it pulls and publishes nothing; then remove the plist. Like every
# *-backfill it yields the lock to a scheduled job (src/drain.py).
#
#   cd ~ && HB_COUNTRY=pl HB_KIND=votes JOB_TIMEOUT=15600 nohup \
#     ~/runner/parl-monitor/tools/mini_run.sh history-backfill \
#     >> ~/runner/logs/history-backfill.log 2>&1 &
#
#     HB_COUNTRY    the edition's code (required): uk sp sd ni ie de fr nl pl ...
#     HB_KIND       votes | members | questions | speeches | bills | committees |
#                   secondary | petitions | registers (required)
#     HB_SINCE      back to this date (default 2010-01-01)
#     HB_MINUTES    the clock (default 240), cut to what JOB_TIMEOUT leaves
#                   after the pull less 25 minutes (tools/collector_budget.sh)
#     HB_FORCE_HOURS=1  run a plan with quiet hours (Germany's abgeordnetenwatch:
#                   22:00-06:00 London) outside them
#     HB_PERIODS    only these periods ("2016,2015")
#     HB_REDO=1     with HB_PERIODS: read those periods again even when done
#                   (a collector that learned to read more, 25 November 2026)
#     HB_SKIP_WHEN_DONE=1  with HB_COUNTRY/HB_KIND: exit 0 at once, before the
#                   pull, when every period of the plan is done
#     HB_PLANS      instead of HB_COUNTRY/HB_KIND: "nl:votes pl:votes uk:questions",
#                   or "auto" (the nightly drain: what is owed, votes first;
#                   HB_AUTO_LIMIT plans at most, HB_AUTO_SKIP="ca au" leaves
#                   countries out)
#                   run side by side in THIS job, HB_WORKERS (default 4) at a
#                   time, never two plans on one site at once; HB_MINUTES is
#                   the clock of the whole job; one publish at the end
#                   (src/backfill_pool.py; 23 October 2026: Chris, "expedite
#                   ... running concurrently on the Mini")
#
# tools/history_backfill.py runs the country's EXISTING collector period by
# period (a term, a legislature, a session, a year; src/history_plans.py),
# newest first, skipping the periods history_backfill_progress marks done,
# one request at a time: 2 s between requests to a host at least, 5 s or
# more for a host that refused us before, never a blocked host (the
# Canadian House's, aph.gov.au), a cap per host per run, Retry-After
# honoured, and the run stops at a host the breaker closes. Exit 3: stored
# what it could, with gaps. `--status` / `--estimate` / `--inventory` print
# what is left, what it costs and what the store holds. Then the raw archive
# and the store are published, as every collector's job. Never beside
# another job that writes the store (mini_run's lock).
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never a weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-History backfill}"
export PYTHONUNBUFFERED=1
if [ -z "${HB_PLANS:-}" ]; then
  : "${HB_COUNTRY:?HB_COUNTRY=<cc> (or HB_PLANS) is required}"
  : "${HB_KIND:?HB_KIND=<kind> (or HB_PLANS) is required}"
fi
# HB_PLANS=auto (13 November 2026, ops/launchd/...history-backfill.plist,
# nightly): the plans still owed, votes first (tools/history_backfill.py
# auto_keys). Nothing owed: no pull, no publish.
if [ "${HB_PLANS:-}" = "auto" ]; then
  left_rc=0
  python3 tools/history_backfill.py --plans auto --left --since "${HB_SINCE:-2010-01-01}" || left_rc=$?
  if [ "$left_rc" = "4" ]; then
    echo "history drain: nothing left to backfill; no pull, no publish (remove its plist)"
    exit 0
  fi
fi
if [ "${HB_SKIP_WHEN_DONE:-}" = "1" ] && [ -z "${HB_PLANS:-}" ]; then
  left_rc=0
  python3 tools/history_backfill.py --country "$HB_COUNTRY" --kind "$HB_KIND" \
    --since "${HB_SINCE:-2010-01-01}" --left || left_rc=$?
  if [ "$left_rc" = "4" ]; then
    echo "nothing left for $HB_COUNTRY $HB_KIND: no pull, no publish (remove its plist)"
    exit 0
  fi
fi
python3 tools/raw_state.py --pull || exit 1

# The clock is HB_MINUTES or what the job has left, whichever is less (22
# November 2026). HB_MINUTES alone started counting only here, after the pull
# (63 raw folders a night), while JOB_TIMEOUT counts from the job's start: on
# 20, 21 and 22 November the pool's clock ran past the job's limit, the job was
# killed before the pool's own stop, and each night read as FAILED. Leaves
# collector_budget.sh's 25 minutes for the pool's stop, the store's journal
# and the stage.
HB_CLOCK=$(( $(bash tools/collector_budget.sh $(( ${HB_MINUTES:-240} * 60 )) "$SECONDS") / 60 ))
echo "history backfill: clock ${HB_CLOCK} min (HB_MINUTES ${HB_MINUTES:-240}, ${SECONDS}s spent of JOB_TIMEOUT ${JOB_TIMEOUT:-3600}s)"

rc=0
if [ -n "${HB_PLANS:-}" ]; then
  python3 tools/history_backfill.py --plans "$HB_PLANS" --workers "${HB_WORKERS:-4}" \
    --since "${HB_SINCE:-2010-01-01}" --minutes "$HB_CLOCK" || rc=$?
else
  python3 tools/history_backfill.py --country "$HB_COUNTRY" --kind "$HB_KIND" \
    --since "${HB_SINCE:-2010-01-01}" --minutes "$HB_CLOCK" || rc=$?
fi

# A PARTIAL NIGHT IS OK (22 November 2026, Chris: "count partial backfill
# nights as ok"). Exit 3 is the drain doing its job: what it read is stored,
# the periods left go to later nights, and its gaps are in the gaps table and
# the log. Every night read FAILED for that alone, so a red X said nothing.
# Still failures: a plan that failed (the pool's exit 2), nothing run (1), the
# job's time limit (tools/mini_run.sh) and a failed publish (below).
if [ "$rc" = "3" ]; then
  echo "history backfill: a partial night (periods left for later nights; gaps above and in the gaps table); counted ok"
  rc=0
fi
# The archive before the store; both merge, never clobber. A failed publish
# is a failure whatever the backfill said.
# Who spoke, on speeches already stored; offline, a second or two.
python3 tools/speech_parties.py || echo "speech parties: failed; the collection is saved all the same"
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
