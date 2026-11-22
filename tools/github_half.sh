#!/bin/bash
# The GitHub-side step, shared (13 October 2026). Some legislatures answer
# GitHub's US runners and not the Mac Mini (or anything on a UK network):
#
#   source             job                  workflow input   reader
#   senate.gov         jobs/us-weekly.sh    senate_only      tools/us_rollcalls.py (Senate)
#   NJ, MA, MI         jobs/us-weekly.sh    states_github    tools/us_states_github.py
#   Santa Catarina     jobs/br-weekly.sh    states_github    tools/br_states.py --sources sc
#
# THE STORE-SAFETY PATTERN (one store writer at a time; never dispatched from
# the laptop). The weekly runs on the Mini first. At the START of its run,
# before it writes anything, the Mini asks GitHub (gh workflow run) for a run
# of the same workflow with the half's input set, and waits while it HOLDS
# ITS LOCK, so no other Mini job writes the store meanwhile; GitHub's run is
# in the parl-monitor-state concurrency group, so no other GitHub job does
# either. GitHub's run pulls the store, reads the GitHub-only sources,
# publishes the raw archive and the store (db_state.py --push, which refuses
# to publish over a store it has not seen) and commits the sidecar. The Mini
# then pulls the branch and the store again and does the rest of its week,
# leaving those sources out. GitHub's own scheduled run (the backup, when
# the Mini has not run) reads them inline. There is no separate GitHub
# schedule to overlap with the Mini: the half runs inside the weekly's own
# slot, while the Mini waits.
#
#     source tools/github_half.sh
#     github_half us-weekly.yml -f senate_only=true -f states_github=true && echo published
#
# Returns 0 only when GitHub's run started, its pull job ran AND passed
# ("success" alone is not enough: a run whose gate skipped the work also
# succeeds, as the Senate half did on 10 October 2026), and the store was
# fetched again. Never call it on GitHub (GITHUB_ACTIONS) or from the laptop.

github_half() {
  local workflow="$1"; shift
  if [ -n "${GITHUB_ACTIONS:-}" ] || [ -z "${GH_TOKEN:-}" ] || ! command -v gh >/dev/null 2>&1; then
    echo "  github-half: gh unavailable here (or already on GitHub); not dispatched"
    return 2
  fi
  local repo=thejoycething-code/parl-monitor
  local branch since run_id=
  branch=$(git rev-parse --abbrev-ref HEAD)
  since=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  # IN A COLLECT LANE (tools/mini_run.sh step 0c; 14 November 2026) the
  # Mini holds no lock, so GitHub must not publish: it runs with stage_only,
  # collects on a copy with change capture on and hands its change back as
  # the artifact "half-stage", which goes into this job's stage folder; the
  # save merges it with the lane's own under the lock. No store pull here:
  # the lane's copy must stay the one its capture began on.
  local stage_mode=
  if [ "${COLLECT_PHASE:-}" = collect ] && [ -n "${COLLECT_STAGE:-}" ]; then
    stage_mode=1
    set -- "$@" -f stage_only=true
  fi
  if ! gh workflow run "$workflow" -R "$repo" --ref "$branch" "$@"; then
    echo "  github-half: could not dispatch $workflow"
    return 3
  fi
  for _ in $(seq 1 20); do
    sleep 6
    run_id=$(gh run list -R "$repo" --workflow "$workflow" --event workflow_dispatch \
             --branch "$branch" -L 5 --json databaseId,createdAt \
             --jq "[.[] | select(.createdAt >= \"$since\")][0].databaseId // empty")
    [ -n "$run_id" ] && break
  done
  # Judge the run by its pull job, not the whole run (21 October 2026): run
  # 39613757664 published the store from its pull job, then failed in a later
  # job; the Mini read "failed", never fetched the store again, and its own
  # week was refused at db_state.py --push ("the store moved under you"). So
  # wait for the run to end whatever its result, and whenever a run started,
  # fetch the branch and the store again before going on: a store the run
  # did not publish is already current and costs one check.
  if [ -n "$run_id" ]; then
    # Poll once a minute, and ride out API errors (15 November 2026: three
    # Mexico history shards side by side, each `gh run watch` asking every
    # 3 s, spent the account's 5,000 API calls an hour; all three halves
    # read "staged nothing" while their runs were still working).
    # SAY WHAT GOES WRONG, AND STOP BEFORE THE JOB'S CLOCK (19 November 2026:
    # the first Guatemala history run finished on GitHub at 14:49, but every
    # status look here failed silently until the 6,000 s JOB_TIMEOUT killed
    # the job at 15:40, so its staged change was never fetched). A failed
    # look is logged (the first and every tenth), and the wait ends while
    # there is still time to fetch the artifact: GITHUB_HALF_RESERVE seconds
    # (default 600) before JOB_TIMEOUT, counted on this shell's SECONDS.
    local status= polls=0 err= reserve="${GITHUB_HALF_RESERVE:-600}"
    echo "  github-half: waiting for run $run_id of $workflow"
    while :; do
      err=$(mktemp)
      status=$(gh run view "$run_id" -R "$repo" --json status --jq .status 2>"$err") || {
        status=
        if [ $((polls % 10)) -eq 0 ]; then
          echo "  github-half: status look $((polls + 1)) failed: $(head -c 200 "$err" | tr '\n' ' ')"
        fi
      }
      rm -f "$err"
      [ "$status" = completed ] && break
      polls=$((polls + 1))
      if [ "$polls" -ge "${GITHUB_HALF_MAX_POLLS:-240}" ]; then
        echo "  github-half: run $run_id still '${status:-unknown}' after $polls look(s); giving up the wait"
        break
      fi
      if [ -n "${JOB_TIMEOUT:-}" ] && [ $((SECONDS + reserve)) -ge "$JOB_TIMEOUT" ]; then
        echo "  github-half: run $run_id still '${status:-unknown}' with ${reserve}s of the job's clock left; fetching what it staged"
        break
      fi
      sleep "${GITHUB_HALF_POLL:-60}"
    done
    local pulled= tries
    for tries in 1 2 3 4 5 6 7 8 9 10; do
      pulled=$(gh run view "$run_id" -R "$repo" --json jobs \
               --jq '[.jobs[] | select(.name == "pull")][0].conclusion // "missing"' 2>/dev/null) \
        && [ -n "$pulled" ] && break
      sleep "${GITHUB_HALF_POLL:-60}"
    done
    if [ -n "$stage_mode" ]; then
      local got="$COLLECT_STAGE/.half-$run_id" f
      rm -rf "$got"
      local fetched=
      for tries in 1 2 3 4 5; do
        rm -rf "$got"
        gh run download "$run_id" -R "$repo" -n half-stage -D "$got" >/dev/null 2>"$got.err" \
          && { fetched=1; rm -f "$got.err"; break; }
        echo "  github-half: artifact fetch $tries failed: $(head -c 200 "$got.err" 2>/dev/null | tr '\n' ' ')"
        rm -f "$got.err"
        [ "$pulled" = missing ] && break   # no pull job: nothing was staged
        sleep "${GITHUB_HALF_POLL:-60}"
      done
      if [ -n "$fetched" ]; then
        # Data first, each stage's .json last: a stage without its .json is
        # never applied (tools/collect_stage.py pending).
        for f in "$got"/* "$got"/.[!.]*; do
          [ -e "$f" ] || continue
          case "$f" in *.json) ;; *) mv -f "$f" "$COLLECT_STAGE/" ;; esac
        done
        for f in "$got"/*.json; do [ -e "$f" ] && mv -f "$f" "$COLLECT_STAGE/"; done
        rm -rf "$got"
        if [ "$pulled" = "success" ]; then
          echo "  github-half: run $run_id of $workflow staged its change for this job's save"
          return 0
        fi
        echo "  github-half: run $run_id of $workflow: its pull job ended '$pulled'; what it staged is kept"
        return 1
      fi
      rm -rf "$got"
      echo "  github-half: run $run_id of $workflow staged nothing (pull job '$pulled')"
      return 1
    fi
    git pull -q --rebase --autostash origin "$branch"
    python3 tools/db_state.py --pull
    if [ "$pulled" = "success" ]; then
      echo "  github-half: run $run_id of $workflow published; store fetched again"
      return 0
    fi
    echo "  github-half: run $run_id of $workflow: its pull job ended '$pulled'; store fetched again anyway"
    return 1
  fi
  echo "  github-half: run none of $workflow never started"
  return 1
}
