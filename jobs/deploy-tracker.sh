#!/bin/bash
# Deploy tracker: rebuild the staff site from the store, run the suite as the
# gate, deploy it to Vercel ("CitizenGO Teammates", project
# cgo-political-monitor (named cgo-political-monitor-mcp until 22 Dec 2026), serving parliamentary-monitor.vercel.app and the
# staff connector at parl-monitor-mcp.vercel.app), then publish the raw archive.
#
# ONE DEPLOYMENT, TWO ADDRESSES (15 December 2026, Chris: "I want to merge
# also for efficiency so the one project houses everything"): the upload is
# tools/vercel_bundle.py's tree, the built partner_site/ plus the connector
# (mcp_server/), never partner_site/ alone, which would take the connector
# down. The project builds nothing from GitHub pushes: this job is the only
# way either side reaches production.
#
# ON THE MAC MINI FIRST (22 October 2026: Chris, "go ahead with 1-3" -- repo
# going private, Actions minutes). On a GitHub runner the suite alone took
# 15-35 minutes of a 45-minute job, every deploy; on the Mini it costs no
# minutes. Run by tools/mini_run.sh deploy-tracker: by hand, and by
# jobs/monday-publish.after.sh once the Monday publish has landed (it queues
# this job behind its own lock rather than running it inline). No plist: it
# has no slot of its own.
#
# Called by .github/workflows/deploy-tracker.yml too, the manual fallback
# (one script, two callers, so the two cannot drift). Each caller fetches the
# store first and commits afterwards: mini_run.sh commits data/ and the
# pages named below; the workflow its own list.
#
# READS the store and never writes it: no store publish, no sidecar.
# Some builders open it through db.init_db, which may apply a migration the
# published store does not have yet; on the Mini that would change the store
# without publishing it, and mini_run.sh fails such a run. So the Mini keeps
# an APFS clone of the store from before the build and puts it back after.
#
# THE SUITE IS THE GATE, after the build and before the deploy (29 Sept 2026):
# it tests exactly the pages about to ship, and a red suite stops the deploy.
# Since 27 November 2026 the code-only tests start with the pull and the site
# and data tests run after the build; the deploy waits for both.
# SKIP_SUITE=true skips it (the workflow's skip_suite input, 22 October 2026):
# only for a GitHub retry of a deploy whose suite the Mini already ran.
#
# NEEDS, on the Mini (docs/mac-mini.md, "Deploy tracker on the Mini"):
#     VERCEL_TOKEN in ~/runner/env      the Vercel token GitHub holds as the
#                                       VERCEL_TOKEN secret ("parl-monitor-actions"
#                                       in Vercel); secrets are write-only, so
#                                       Chris copies it from Vercel himself
#     VERCEL_ORG_ID, VERCEL_PROJECT_ID  in ~/runner/env too (optional: the
#                                       defaults below are the workflow's)
#     node + npx on PATH                brew install node
#     pytest, pytest-xdist in the venv  ~/runner/venv/bin/pip install pytest==8.4.2 pytest-xdist==3.8.0
# VERCEL_ORG_ID and VERCEL_PROJECT_ID are not secrets (the workflow carries
# them in clear): ~/runner/env's values win, else the workflow's.
# Each is checked before anything is built, so a missing one fails in seconds.
#
# mini_run: commit partner_site/uk-votes.html partner_site/sp-votes.html partner_site/sd-votes.html partner_site/ni-votes.html partner_site/eu-votes.html
# mini_run: build-only
# mini_run: own-lane deploy
# (14 November 2026: the deploy publishes no store, so it no longer waits
# behind the writers, nor they behind it; tools/mini_run.sh step 0a.)
# (a failed deploy commits none of its pages, only the sidecars: mini_run.sh step 4)
set -o pipefail
cd "$(dirname "$0")/.."
export PYTHONUNBUFFERED=1
# Every step is timed (12 November 2026, Chris: "Do 1, 2, 4 and 5"): the
# deploy took 35 to 55 minutes and its log could not say where. `t` runs a
# step, prints "[time] Ns <step>" and keeps the line; the slowest steps are
# listed before the upload and at the end. Exit codes pass through.
STEP_TIMES="$(mktemp -t deploy-times.XXXXXX)"
# The label is the command with any value after --token (and any argument
# holding a secret's value) replaced by ***, so no credential reaches the log.
t() {
  local started=$SECONDS rc label= hide=
  "$@"; rc=$?
  for a in "$@"; do
    if [ -n "$hide" ] || { [ -n "${VERCEL_TOKEN:-}" ] && [[ "$a" == *"$VERCEL_TOKEN"* ]]; }; then a='***'; fi
    hide=; [ "$a" = "--token" ] && hide=1
    case "$a" in --token=*) a='--token=***' ;; esac
    label="$label${label:+ }$a"
  done
  printf '%5ds  %s\n' "$(( SECONDS - started ))" "${label:0:160}" | tee -a "$STEP_TIMES" | sed 's/^/  [time] /'
  return $rc
}
# The UK feeds' --if-empty pulls (12 November 2026, Chris: "Build 4"). The
# deploy's step timings showed them at 1,650 of its 2,550 seconds, and all the
# page building under three minutes: the Sunday pull had not stored those
# tables since 25 October, and the deploy never publishes the store, so every
# deploy fetched them again and threw them away. They are the Sunday pull's
# (and jobs/uk-fill-backfill.sh's) now; a page whose table is empty shows
# what the store holds. DEPLOY_UK_PULLS=1 brings them back for one run.
uk_pull() {
  if [ "${DEPLOY_UK_PULLS:-0}" = 1 ]; then
    t "$@"
  else
    echo "  skipped (the Sunday pull fills it): $2"
  fi
}
slowest() {
  echo "  slowest steps so far (of $(wc -l < "$STEP_TIMES" | tr -d ' '), ${SECONDS}s in all):"
  sort -rn "$STEP_TIMES" | head -10 | sed 's/^/    /'
}
# The country editions' staff-site pages (src/country_site.py) are ON (Christopher,
# 20 October 2026: "Turn the country tracker pages on"). Unset or 0 turns them off.
export TRACKER_COUNTRIES="${TRACKER_COUNTRIES-all}"
export VERCEL_ORG_ID="${VERCEL_ORG_ID:-team_rpnwoDBcJ5Wz1K5P8UCTGY2k}"
export VERCEL_PROJECT_ID="${VERCEL_PROJECT_ID:-prj_Cv2N8QJyqEKqdtphNT5X79sIVYsq}"
RUNNER="${RUNNER_HOME:-$HOME/runner}"
# The CLI is pinned (13 November 2026): vercel@latest looked the newest one
# up on npm every deploy and could change under us. Raise VERCEL_CLI on purpose.
VERCEL_CLI="${VERCEL_CLI:-vercel@65.8.0}"

# ~/runner/env holds plain assignments and tools/mini_run.sh sources it
# without exporting (jobs/hu-weekly.sh, 21 October 2026), so read the token
# from the file for this job's steps. Never echoed; on GitHub it is a secret.
if [ -z "${VERCEL_TOKEN:-}" ] && [ -z "${GITHUB_ACTIONS:-}" ] && [ -r "$RUNNER/env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$RUNNER/env"
  set +a
fi
if [ -z "${VERCEL_TOKEN:-}" ]; then
  echo "VERCEL_TOKEN is not set: nothing built, nothing deployed." >&2
  echo "Add it to $RUNNER/env on the Mac Mini (a line VERCEL_TOKEN=..., the same token" >&2
  echo "as the repo's VERCEL_TOKEN secret), or set the secret for the GitHub fallback." >&2
  exit 1
fi
export VERCEL_TOKEN
if ! command -v npx >/dev/null 2>&1; then
  echo "npx is not on PATH: the Vercel CLI cannot run. On the Mini: brew install node" >&2
  exit 1
fi
if [ "${SKIP_SUITE:-}" != "true" ] && ! python3 -c "import pytest, xdist" >/dev/null 2>&1; then
  echo "pytest and pytest-xdist are missing: the suite cannot gate the deploy." >&2
  echo "On the Mini: $RUNNER/venv/bin/pip install pytest==8.4.2 pytest-xdist==3.8.0" >&2
  exit 1
fi

# A clean site to build into (Mini only; 23 October 2026: Chris, "Fix them
# here and now"). A GitHub runner starts from a fresh checkout; the Mini's
# clone kept the last deploy's output -- pages built after the suite (packs,
# vote briefs, the wrap), the country folders, an unwrapped search.json --
# and the next run's suite compared those leftovers with the committed pages
# (UKUnchanged) and stopped the deploy. Everything under partner_site/ is
# either committed or rebuilt by this job, so it goes back to HEAD first.
if [ -z "${GITHUB_ACTIONS:-}" ]; then
  git checkout -q -- partner_site docs
  git clean -q -fdx -- partner_site
fi

# The store as pulled, kept aside (Mini only; a clone costs no space on APFS,
# but only on the store's own volume: since the SSD move, 15 November 2026,
# ~/runner itself is on the internal disk, so the copy sits inside the
# clone's .git, beside the store, never tracked).
STORE=data/parl-monitor.db
SNAP=
if [ -z "${GITHUB_ACTIONS:-}" ] && [ -f "$STORE" ]; then
  SNAP="$(git rev-parse --absolute-git-dir)/deploy-tracker.store"
  rm -f "$SNAP"
  cp -c -p "$STORE" "$SNAP" 2>/dev/null || cp -p "$STORE" "$SNAP" || SNAP=
fi
# THE WORK FOLDER ON THE CLONE'S OWN DISK (29 November 2026, Chris: "Yes, fix
# and re-time"): the site tests' tree is cloned into it, and a clone works only
# within one volume. In the temp folder (the internal disk) every clone fell
# back to a full copy, 164 s of the deploy; beside the clone (the SSD on the
# Mini, outside the repository) it takes about a second. The temp folder when
# that is not writable, and on GitHub. cd -P: the lane is reached through
# ~/runner/lane-deploy, a link, and a plain cd .. went back to ~/runner on the
# internal disk (the first run with this, 112 s of copying).
WORK=
if [ -z "${GITHUB_ACTIONS:-}" ]; then
  # A run killed outright leaves its folder; one over a day old goes.
  find "$(cd -P .. && pwd -P)" -maxdepth 1 -name '.deploy-work.*' -mtime +1 -exec rm -rf {} + 2>/dev/null
  WORK="$(mktemp -d "$(cd -P .. && pwd -P)/.deploy-work.XXXXXX" 2>/dev/null)" || WORK=
fi
[ -n "$WORK" ] || WORK="$(mktemp -d -t deploy-tracker.XXXXXX)"
restore() {
  # A job that stops between the wrap and the upload puts the committed pages
  # back as built, so nothing shared is ever committed.
  if [ -d "$WORK/committed-pages" ] && declare -F put_committed_back >/dev/null; then
    put_committed_back >/dev/null 2>&1 \
      || echo "  [warn] could not put the committed pages back; git checkout -- partner_site before committing"
  fi
  # Code tests still running when the job stops early go with it.
  if [ -n "${EARLY_PID:-}" ]; then pkill -TERM -P "$EARLY_PID" 2>/dev/null; kill "$EARLY_PID" 2>/dev/null; wait "$EARLY_PID" 2>/dev/null; fi
  if [ -n "${SITE_PID:-}" ]; then pkill -TERM -P "$SITE_PID" 2>/dev/null; kill "$SITE_PID" 2>/dev/null; wait "$SITE_PID" 2>/dev/null; fi
  rm -rf "$WORK"
  rm -f -- "$STEP_TIMES"
  if [ -n "$SNAP" ] && [ -f "$SNAP" ]; then
    if [ "$STORE" -nt "$SNAP" ] || [ "$SNAP" -nt "$STORE" ]; then
      echo "  the build touched the store; putting the pulled copy back (it is never published from here)"
      mv -f "$SNAP" "$STORE" && rm -f "$STORE-journal" "$STORE-wal" "$STORE-shm"
    else
      rm -f "$SNAP"
    fi
  fi
}
trap restore EXIT

# RAW_PULL_ARGS narrows the pull on a GitHub runner, where the whole
# archive outgrows the disk; its workflow sets it (24 October 2026: Chris,
# "Apply all these fixes"). Unset on the Mac Mini, which keeps the archive
# and pulls it all.
SUITE_STAMP="$RUNNER/cache/suite-green"
CODE_KEY=$( { for p in src tools tests config jobs; do git rev-parse "HEAD:$p" 2>/dev/null; done
              git ls-files -s -- '*.py' ':!:*/*'; git diff HEAD -- src tools tests config jobs '*.py'; } \
            | shasum | cut -c1-40)
# The site and data tests read what the build writes, so they run after it;
# every other test file reads only the code, so it runs now, alongside the
# raw pull and the build (27 November 2026, Chris: "also run code tests
# during the pull"). The pull waits on the network, and the code tests were
# about 13 of the deploy's minutes run after it. EARLY_CODE_TESTS=0 runs the
# whole suite after the build as before.
SITE_TESTS=$(grep -lE 'partner_site|"data"|'"'"'data'"'"'|data/|profiles/' tests/test_*.py | tr '\n' ' ')
# shellcheck disable=SC2086
CODE_TESTS=$(printf '%s\n' tests/test_*.py | grep -vxF -f <(printf '%s\n' $SITE_TESTS) | tr '\n' ' ')
SUITE_FULL=1
if [ "${FULL_SUITE:-}" != 1 ] && [ -f "$SUITE_STAMP" ] && [ "$(cat "$SUITE_STAMP")" = "$CODE_KEY" ]; then
  SUITE_FULL=0
  echo "  code unchanged since the last green suite: the site and data tests only ($(echo $SITE_TESTS | wc -w | tr -d ' ') files)"
fi
EARLY_PID=
if [ "${SKIP_SUITE:-}" != "true" ] && [ "$SUITE_FULL" = 1 ] && [ "${EARLY_CODE_TESTS:-1}" != 0 ]; then
  # shellcheck disable=SC2086
  ( python3 -m pytest -q -n "${EARLY_TEST_WORKERS:-5}" -p no:cacheprovider --tb=short $CODE_TESTS \
      > "$WORK/suite-code.log" 2>&1; echo $? > "$WORK/suite-code.rc" ) &
  EARLY_PID=$!
  echo "  code tests started alongside the pull: $(echo $CODE_TESTS | wc -w | tr -d ' ') files, ${EARLY_TEST_WORKERS:-5} workers"
fi

# THE WRITERS' COPY AS A SEED (Mini only; 27 November 2026, Chris: "Find
# efficiencies so it can deploy below the current 60 minute limit"). The
# lane's changed day folders came down from GitHub every morning, 11 to 53
# minutes of the run, while the writers' clone on the same SSD already held
# them: a folder whose local copy there matches the published digest is
# copied (an APFS clone) instead. Anything else is downloaded as before.
RAW_SEED_ARGS=()
SEED_RAW="$RUNNER/parl-monitor/data/raw"
if [ -z "${GITHUB_ACTIONS:-}" ] && [ -d "$SEED_RAW" ] \
   && [ "$(cd "$SEED_RAW" && pwd -P)" != "$(cd data/raw 2>/dev/null && pwd -P)" ]; then
  RAW_SEED_ARGS=(--seed "$SEED_RAW")
fi
# shellcheck disable=SC2086
t python3 tools/raw_state.py --pull ${RAW_PULL_ARGS:-} ${RAW_SEED_ARGS[@]+"${RAW_SEED_ARGS[@]}"} || exit 1
# The build's own raw files (a division payload fetched for a newly configured
# id) are the only thing this job ever adds to the archive. Mark the moment the
# pull ended, so the push at the end runs only when the build wrote something
# (19 November 2026: every deploy re-sent the same four day folders whole,
# about 1 GB and 9 minutes, though no file in them had changed).
RAW_MARK="$WORK/raw-pulled"
touch "$RAW_MARK"
# ONE BUILD, SHARED (28 November 2026, Chris: "Do all 5" of the deploy
# speed-ups): make_country_votes and make_politicians each built every
# country's vote data, edition items and older vote pages from the same store,
# about 290 s twice. src/run_cache keeps the first build of each for the later
# steps of this run, keyed on the store's size and time, so a step that writes
# the store between them is a miss, never a stale page.
export PM_RUN_CACHE="$WORK/run-cache"
# The countries' vote pages and editions each built in this many processes
# (29 November 2026, Chris: "Do all five"; PM_BUILD_WORKERS in
# tools/make_country_votes.py and src/country_site.py). 1: one after another.
# 2, not 4 (29 November 2026): beside the code tests and the other builds, 4
# asked for more cores than the Mini has, and every step ran slower.
export PM_BUILD_WORKERS="${PM_BUILD_WORKERS:-2}"

# Build the tracker, the country pages (the what-changed snapshots stay with
# the Monday publish: --no-snapshot) and the countries' vote pages, so the
# shared member card (src/member_cards.py) reaches them on every deploy.
# The old partner vote trackers (make_vote_tracker, make_eu_tracker: mp-votes.html,
# eu-votes.html of old) are gone (23 October 2026: Chris, 'Remove the partner vote trackers'); the UK's chambers and the EU
# are built by make_country_votes on the shared template.
t python3 tools/make_tracker.py --no-snapshot || exit 1      # the UK tracker and its Calendar, every deploy (25 Oct 2026; was Monday only)
t python3 tools/pull_sittings.py || echo "sittings not refreshed; the last good calendar stands"   # devolved sitting days for the live Home (26 Oct 2026)
t python3 tools/make_sittings_page.py partner_site || exit 1   # the sitting calendar, five legislatures side by side (26 Oct 2026)
# The Today page (A1, 22 November 2026): the week's messages that were not
# DMed, under a health card from a feed written now (not yesterday's 07:30).
TODAY_STATUS="$(mktemp -t today-status.XXXXXX)"
t python3 tools/status_feed.py --out "$TODAY_STATUS" || echo "  [gap] status feed for the Today page failed"
t python3 tools/make_today.py partner_site --status "$TODAY_STATUS" || echo "  [gap] Today page not rebuilt"
# The job grid and effort versus yield (H1, H5): the same fresh feed, plus the Mini's logs.
t python3 tools/make_jobs_page.py partner_site --status "$TODAY_STATUS" || echo "  [gap] Jobs page not rebuilt"
t python3 tools/make_home.py partner_site || echo "home page not rebuilt; Monday's stands"   # Home live every weekday (25 Oct 2026)
t python3 -c "from src import site_search; site_search.write('partner_site', 'data/parl-monitor.db')" || exit 1   # search follows the rebuilt tracker
# Canada's riding results (28 October 2026): the Canada weekly keeps them; until the
# store first has them, read them here (about two minutes) for the Constituencies pages.
t python3 tools/pull_ca_seat_results.py --if-empty || echo "Canada riding results not pulled; the ridings show MPs only"
# Australia's division results (29 October 2026): the Australia weekly keeps them; until the
# store first has them, read them here (about three minutes) for the Constituencies pages.
t python3 tools/pull_au_seat_results.py --if-empty || echo "Australia division results not pulled; no Constituencies pages yet"
# The US's districts (29 October 2026): the US weekly keeps them; until the store first has
# them, read them here (about a minute: the FEC asks ten seconds between requests).
t python3 tools/pull_us_seat_results.py --if-empty || echo "US district results not pulled; the districts show the roll only"
# Brazil's state results (29 October 2026): the Brazil weekly keeps them; until the store
# first has them, read them here (three years of TSE files, about 1.5 GB, some five minutes).
t python3 tools/pull_br_seat_results.py --if-empty || echo "Brazil state results not pulled; no Constituencies pages yet"
# France's circonscription results (29 October 2026): the France weekly keeps them; until the store
# first has them, read them here (data.gouv.fr's tabular API, about 100 requests, some five minutes).
t python3 tools/pull_fr_seat_results.py --if-empty || echo "France circonscription results not pulled; no Constituencies pages yet"
# Switzerland's canton results (29 October 2026): the Switzerland weekly keeps them; until the store
# first has them, read them here (five BFS files, about 105 MB, a minute).
t python3 tools/pull_ch_seat_results.py --if-empty || echo "Switzerland canton results not pulled; no Constituencies pages yet"
# Italy's collegi (29 October 2026): the Italy weekly keeps them; until the store first has
# them, read them here (two 1.2 MB zips from the Ministero dell'Interno, under ten seconds).
t python3 tools/pull_it_seat_results.py --if-empty || echo "Italy collegio results not pulled; no Constituencies pages yet"
# Germany's Wahlkreis results (29 October 2026): the Germany weekly keeps them; until the store
# first has them, read them here (three files, about 4 MB, ten seconds).
t python3 tools/pull_de_seat_results.py --if-empty || echo "Germany Wahlkreis results not pulled; no Constituencies pages yet"
# SIDE BY SIDE (28 November 2026, Chris: "Do all 5"): the country editions
# and the countries' vote pages write different pages and only read the
# store, so they build at once; each step's own lines are printed together
# when both are done. Germany's, the US's, Ireland's and Australia's vote
# pages too, from their data adapter (src/older_vote_pages.py) (23 October
# 2026: Chris, 'Move them onto the shared template'); their own tools are gone.
side_by_side() {
  # side_by_side NAME CMD... -- NAME CMD... : run each in the background, print
  # each one's output in order once all are done; SIDE_RC_<NAME> holds its rc.
  local names=() pids=() name
  while [ $# -gt 0 ]; do
    name=$1; shift
    local cmd=()
    while [ $# -gt 0 ] && [ "$1" != "--" ]; do cmd+=("$1"); shift; done
    [ "${1:-}" = "--" ] && shift
    ( t "${cmd[@]}" ) > "$WORK/side-$name.log" 2>&1 &
    names+=("$name"); pids+=($!)
  done
  local i rc
  for i in "${!pids[@]}"; do
    wait "${pids[$i]}"; rc=$?
    cat "$WORK/side-${names[$i]}.log"
    printf -v "SIDE_RC_${names[$i]}" '%s' "$rc"
  done
}
side_by_side tracker python3 tools/make_country_tracker.py --no-snapshot \
  -- votes python3 tools/make_country_votes.py
[ "$SIDE_RC_tracker" -eq 0 ] || exit 1
[ "$SIDE_RC_votes" -eq 0 ] || echo "[gap] the new-country vote pages failed; the committed ones stand"

# THE TEST GATE, in parallel (pytest-xdist, one process per worker; 20 October
# 2026). Keep the whole log; on red show the verdict, the failing tests and
# their assertions (18 Sept 2026: `| tail -3` hid the failure).
# -p no:cacheprovider: no .pytest_cache in the tree the deploy commits.
# The whole suite only when the CODE changed (13 November 2026, Chris: "Build
# all"). The code's fingerprint is the git trees of src, tools, tests, config,
# jobs and the top-level scripts; once the whole suite has passed on one, a
# later deploy on the same code runs only the tests that read the built site
# or the repo's data (partner_site, data/, profiles/), which are what a
# day's new data can break. FULL_SUITE=1 runs it all regardless.
# THE GATE BESIDE THE BUILD (28 November 2026, Chris: "Do all 5"). The site
# tests read the pages built so far and the repo's data; they held up the
# rest of the build and the upload for 5 to 8 minutes. They now run on an
# instant copy of this tree (APFS clones; data/raw linked, never written by
# a test) while the build goes on, and the upload is staged without its
# domains: only when these and the code tests are green is it promoted, so a
# red gate still puts nothing live.
SITE_PID=
gate_finish() {
  # Wait for the site tests and the code tests; exit (nothing goes live) on red.
  [ "${SKIP_SUITE:-}" = "true" ] && return 0
  [ "${GATE_DONE:-}" = 1 ] && return 0
  GATE_DONE=1
  if [ -n "$SITE_PID" ]; then
    t wait "$SITE_PID"; rc=$?
    SITE_PID=
  else
    rc=$(cat "$WORK/suite.rc" 2>/dev/null || echo 1)
  fi
  grep -E "^[0-9]+ (passed|failed|errors?)|[0-9]+ (passed|failed|errors?).* in [0-9.]+s" "$WORK/suite.log" | tail -1
  if [ -n "$EARLY_PID" ]; then
    t wait "$EARLY_PID"
    EARLY_PID=
    code_rc=$(cat "$WORK/suite-code.rc" 2>/dev/null || echo 1)
    grep -E "^[0-9]+ (passed|failed|errors?)|[0-9]+ (passed|failed|errors?).* in [0-9.]+s" "$WORK/suite-code.log" \
      | tail -1 | sed 's/^/code tests: /'
    cat "$WORK/suite-code.log" >> "$WORK/suite.log"
    [ "$rc" -eq 0 ] && rc=$code_rc
  fi
  if [ $rc -eq 0 ] && [ "$SUITE_FULL" = 1 ]; then
    mkdir -p "$(dirname "$SUITE_STAMP")" && echo "$CODE_KEY" > "$SUITE_STAMP"
  fi
  if [ $rc -ne 0 ]; then
    echo "test gate red: nothing deployed"
    grep -nE "^(FAILED|ERROR) |^E +|^(tests|tools|src)/[^ ]+:[0-9]+: " "$WORK/suite.log" | head -60
    exit $rc
  fi
}
clone_entry() {
  python3 -c 'import ctypes, sys
libc = ctypes.CDLL(None, use_errno=True)
sys.exit(1 if libc.clonefile(sys.argv[1].encode(), sys.argv[2].encode(), 0) else 0)' "$1" "$2" 2>/dev/null \
    || { echo "  test tree: $1 copied, not cloned (another volume?)"; rm -rf "$2"; cp -c -R "$1" "$2"; }
}
test_tree() {
  # An instant copy of this checkout for the tests: every entry cloned but
  # data/raw, which is linked.
  # One clonefile(2) per top-level entry (29 November 2026, Chris: "Do all
  # five"): a directory is cloned whole in one call, 0.5 s for the 68,000
  # files that took 68 s cloned one by one with cp -c; an entry it refuses
  # (another volume, an older macOS) is copied with cp -c -R as before.
  local dest=$1 e
  mkdir -p "$dest/data" || return 1
  for e in $(ls -A | grep -vx data); do clone_entry "$e" "$dest/$e" || return 1; done
  for e in $(ls -A data | grep -vx raw); do clone_entry "data/$e" "$dest/data/$e" || return 1; done
  [ -e data/raw ] && ln -s "$PWD/data/raw" "$dest/data/raw"
  return 0
}
if [ "${SKIP_SUITE:-}" = "true" ]; then
  echo "test gate SKIPPED (SKIP_SUITE=true): the suite ran elsewhere on this commit"
else
  if [ -n "$EARLY_PID" ] || [ "$SUITE_FULL" = 0 ]; then SUITE_TARGETS=$SITE_TESTS; else SUITE_TARGETS=tests; fi
  if [ "${GATE_BESIDE_BUILD:-1}" != 0 ] && t test_tree "$WORK/test-tree"; then
    # shellcheck disable=SC2086
    ( cd "$WORK/test-tree" && python3 -m pytest -q -n "${SITE_TEST_WORKERS:-6}" -p no:cacheprovider --tb=short \
        $SUITE_TARGETS > "$WORK/suite.log" 2>&1 ) &
    SITE_PID=$!
    echo "  site tests started beside the build on a copy of this tree ($(echo $SUITE_TARGETS | wc -w | tr -d ' ') file(s))"
  else
    rm -rf "$WORK/test-tree"
    # shellcheck disable=SC2086
    t python3 -m pytest -q -n auto -p no:cacheprovider --tb=short $SUITE_TARGETS > "$WORK/suite.log" 2>&1
    echo $? > "$WORK/suite.rc"
    gate_finish
  fi
fi

# The onside choices and requests made on the site (debate packs items 1 and
# 2, 20 October 2026): partner_site/api/packs.js keeps them in the site's
# private Blob store. Its key comes from the Vercel project's settings, stays
# in this step's files and is never printed. A failure skips the copy; it
# never stops a deploy.
(
  set +e
  . tools/blob_key.sh   # Pass first, then the projects' settings (15 Dec 2026)
  blob_key "$WORK" || { echo "no Blob key (Pass or the site's settings): skipped"; exit 0; }
  [ -n "${GITHUB_ACTIONS:-}" ] && echo "::add-mask::$BLOB_READ_WRITE_TOKEN"
  export BLOB_READ_WRITE_TOKEN
  mkdir -p "$WORK/blobjs" && npm i --prefix "$WORK/blobjs" --no-save --silent @vercel/blob@2.8.0 >/dev/null 2>&1
  cp tools/pull_pack_inputs.mjs "$WORK/blobjs/" && node "$WORK/blobjs/pull_pack_inputs.mjs" "$PWD/data/packs" \
    || echo "pull failed: skipped"
  # The marks made on the site (B3 thumbs, F1 "wrong", the F4 monthly check):
  # data/marks/marks.json, read by the check page below and the Monday judge evaluation.
  cp tools/pull_marks.mjs "$WORK/blobjs/" && node "$WORK/blobjs/pull_marks.mjs" "$PWD/data/marks" \
    || echo "marks pull failed: skipped"
  exit 0
)

# The Debate packs library and the UK Vote briefs page (the countries' are
# built by make_country_tracker), the member photos packed one file per
# country (never fatal: without them the cards show initials), then every
# page wrapped in the staff site's sidebar (idempotent).
# The edition's "Why this item" lines and thumbs (B3, F1), and the monthly
# five-minute check (F4), both from the store and the marks pulled above.
t python3 tools/make_edition_marks.py partner_site || echo "[gap] edition marks not added; the edition reads as before"
t python3 tools/make_judge_check.py partner_site || echo "[gap] the monthly check page not rebuilt"
t python3 tools/pack_thumbs.py || echo "[gap] pack thumbnails not made; cards keep a plain tile"
t python3 tools/make_debate_packs.py partner_site || exit 1
t python3 tools/make_vote_briefs.py partner_site || exit 1
t python3 tools/make_campaign_briefs.py partner_site || exit 1   # the UK RF4 campaign briefs with their 5CA (18 Nov 2026)
# Politician Profiles: every sitting MP, peer, MSP, MS and MLA (src/politicians.py,
# 23 October 2026), from the vote pages' own data, the 5CA and the tracker built above.
side_by_side politicians python3 tools/make_politicians.py partner_site \
  -- voteday python3 tools/make_vote_day.py partner_site                  # D2 (22 Nov 2026)
[ "$SIDE_RC_politicians" -eq 0 ] || exit 1
[ "$SIDE_RC_voteday" -eq 0 ] || echo "[gap] vote-day sheets not built"
t python3 -c "from src import db, meetings_page; print('meetings page:', meetings_page.build('partner_site', db.connect('data/parl-monitor.db'))[1])" || echo "[gap] ministers' meetings page not built"   # G2 (22 Nov 2026)
t python3 tools/make_petitions_page.py partner_site || exit 1
# Consultations and calls for evidence (26 October 2026): the Sunday pull keeps
# the committees' calls; until the store first has them, fetch them here.
uk_pull python3 tools/pull_calls_for_evidence.py --if-empty || echo "calls for evidence not pulled; the consultations page shows no committee calls"
t python3 tools/make_consultations_page.py partner_site || exit 1
# Early day motions (26 October 2026): the Sunday pull keeps them; until the store first has them, fetch them here (about five minutes).
uk_pull python3 tools/pull_edms.py --if-empty || echo "early day motions not pulled; the EDM page shows what the store has"
t python3 tools/make_edms_page.py partner_site || exit 1
# Ministers and departments (26 October 2026): the Sunday pull keeps the posts;
# until the store first has them, fetch them here (under a minute).
uk_pull python3 tools/pull_ministers.py --if-empty || echo "ministers not pulled; the ministers page shows what the store has"
t python3 tools/make_ministers_page.py partner_site || exit 1
# The Bills section (src/bills_page.py, 26 October 2026): the Sunday pull keeps the
# stages and SIs; until the store first has them, fetch them here (about a minute).
uk_pull python3 tools/pull_bill_stages.py --if-empty || echo "bill stages not pulled; bill pages show the board's stage only"
uk_pull python3 tools/pull_sis.py --if-empty || echo "SIs not pulled; Acts show no regulations yet"
t python3 tools/make_bills_page.py partner_site || exit 1
# The campaigns calendar (src/moments.py; 22 November 2026, Chris: "build 5"):
# calendar.html behind the password, calendar.ics for Google Calendar with
# ?key=CALENDAR_KEY. Never fatal: last week's stays up.
t python3 tools/make_calendar.py partner_site || echo "[gap] calendar not built; last deploy's stands"
# Statements and publications archive (26 October 2026): the Sunday pull keeps the
# statements table; until the store first has it, fetch the history here (about 25 minutes).
# Statements: the last 90 days here (a few minutes); the Sunday pull reads back to July 2024.
uk_pull python3 tools/pull_statements.py --if-empty --since "$(python3 -c 'import datetime; print(datetime.date.today() - datetime.timedelta(days=90))')" || echo "statements not pulled; the archive shows the weekly statements and GOV.UK only"
t python3 tools/make_statements_page.py partner_site || exit 1
# Courts and judgments (26 October 2026): the Sunday pull keeps the Supreme Court's cases;
# until the store first has them, fetch them here (a few minutes, one request a second).
uk_pull python3 tools/pull_judgments.py --if-empty || echo "Supreme Court cases not pulled; the courts page shows stored judgments only"
t python3 tools/make_courts_page.py partner_site || exit 1
# Committees (26 October 2026): the Sunday pull keeps the Committees API's business,
# sessions and publications; until the store first has them, a quick title-only read here.
uk_pull python3 tools/pull_committees.py --if-empty || echo "committees not pulled; the Committees page shows what the store holds"
t python3 tools/make_committees_page.py partner_site || exit 1
t python3 -c "from src import db, alerts_page; print('alerts page:', alerts_page.build('partner_site', db.connect('data/parl-monitor.db'))[1])" || echo "[gap] sitting alerts page not built"   # James Bot alerts + UK council moments (22 Dec 2026)
t python3 tools/make_questions_page.py partner_site || exit 1
t python3 tools/make_site_index.py partner_site || exit 1
# Seat results history (25 October 2026): the Sunday pull keeps it; until the
# store first has it, fetch it here (about a minute). The map's shapes are data/geo.
uk_pull python3 tools/pull_seat_results.py --if-empty || echo "seat results not pulled; seat pages show the 2024 result only"
uk_pull python3 tools/pull_councils.py --if-empty || echo "councils not pulled; the map shows councils without control"   # until the Sunday pull fills the store (25 Oct 2026)
t python3 tools/make_constituencies.py partner_site || exit 1
t python3 tools/make_vote_forecast.py partner_site || echo "vote forecast not built"   # staff page and data/vote-forecast-ledger.json (27 Nov 2026)
# Elections page (26 October 2026): Democracy Club's Every Election and Open Council
# Data's by-elections; the Sunday pull keeps them, this fills an empty store once.
uk_pull python3 tools/pull_elections.py --if-empty || echo "elections not pulled; the elections page shows the store's results only"
t python3 tools/make_elections_page.py partner_site || exit 1
t python3 tools/make_coverage_page.py partner_site || echo "data health page not built"   # Data health, beside Index (26 Oct 2026)
t python3 tools/member_photos.py pack partner_site || echo "member photos not packed; cards show initials"
put_committed_back() {
  python3 tools/wrap_site.py --restore-committed partner_site "$WORK/committed-pages" \
    && python3 tools/wrap_site.py --inline-data partner_site
}
# The committed pages share their styles, scripts and menus in this copy too
# (tools/wrap_site.py share_committed, 27 November 2026): each is saved
# first, in $WORK/committed-pages, and put back after the upload below, or
# by restore() if the job stops before then.
t python3 tools/wrap_site.py partner_site --share-committed "$WORK/committed-pages" || exit 1

# Vercel prints its labelled lines (Inspect, Production) to STDERR, so both
# are kept (7 Sept 2026); the summary line never fails a deploy that happened.
# --archive=tgz (25 October 2026): the site passed the CLI's 15,000-file limit
# when the seat pages arrived (15,356); one archive upload has no file count.
# Only the new files (13 November 2026, Chris: "Build all"):
# tools/vercel_deploy.py sends Vercel the list of file shas and uploads only
# what it lacks, instead of the 200 MB archive. VERCEL_API_DEPLOY in
# ~/runner/env: unset or 0, the archive as before; "preview", the archive goes
# live and the API deploys a preview beside it, a test that never fails the
# deploy; 1, the API deploys production, and if Vercel refuses it before a
# deployment exists (exit 3: a file limit, an API change) the archive goes up.
# The website and the connector as one tree (tools/vercel_bundle.py): hard
# links into $WORK, so it costs seconds. Everything below uploads this.
DEPLOY_DIR="$WORK/bundle"
t python3 tools/vercel_bundle.py partner_site "$DEPLOY_DIR" || exit 1
archive_deploy() {
  t npx --yes "$VERCEL_CLI" deploy "$DEPLOY_DIR" --prod --yes --archive=tgz --token "$VERCEL_TOKEN" 2>&1 | tee "$WORK/deploy.log"
  [ "${PIPESTATUS[0]}" -eq 0 ] || { echo "vercel deploy failed"; exit 1; }
}
slowest
if [ -n "$SITE_PID" ] && [ "${VERCEL_API_DEPLOY:-0}" = 0 ]; then
  # Staged: production files without the domains, promoted once the gate is green.
  t npx --yes "$VERCEL_CLI" deploy "$DEPLOY_DIR" --prod --skip-domain --yes --archive=tgz \
    --token "$VERCEL_TOKEN" > "$WORK/deploy.out" 2> "$WORK/deploy.log"
  rc=$?
  cat "$WORK/deploy.out" >> "$WORK/deploy.log"
  [ "$rc" -eq 0 ] || { tail -20 "$WORK/deploy.log"; echo "vercel deploy failed"; exit 1; }
  STAGED_URL=$(grep -Eo 'https://[A-Za-z0-9.-]+\.vercel\.app' "$WORK/deploy.out" | tail -1)
  [ -n "$STAGED_URL" ] || { tail -20 "$WORK/deploy.log"; echo "vercel deploy gave no URL"; exit 1; }
  echo "  staged (not live): $STAGED_URL"
  gate_finish
  t npx --yes "$VERCEL_CLI" promote "$STAGED_URL" --yes --token "$VERCEL_TOKEN" 2>&1 | tee -a "$WORK/deploy.log"
  [ "${PIPESTATUS[0]}" -eq 0 ] || { echo "vercel promote failed: the staged deployment is not live"; exit 1; }
  echo "  Production      $STAGED_URL"
else
gate_finish
case "${VERCEL_API_DEPLOY:-0}" in
  1)
    t python3 tools/vercel_deploy.py "$DEPLOY_DIR" --prod 2>&1 | tee "$WORK/deploy.log"
    rc=${PIPESTATUS[0]}
    if [ "$rc" -eq 3 ]; then
      echo "  [gap] Vercel refused the file-by-file deploy; the archive goes up instead"
      archive_deploy
    elif [ "$rc" -ne 0 ]; then
      echo "vercel deploy failed"; exit 1
    fi ;;
  preview)
    archive_deploy
    # Vercel refuses a file-by-file deploy of more than 15,000 files; the site
    # is over 45,000, so the preview only failed every run (19 November 2026).
    n_files=$(find "$DEPLOY_DIR" -type f | wc -l | tr -d ' ')
    if [ "$n_files" -gt 15000 ]; then
      echo "  file-by-file preview skipped: $n_files files, Vercel takes at most 15,000; the site is live from the archive"
    else
      t python3 tools/vercel_deploy.py "$DEPLOY_DIR" 2>&1 | tee "$WORK/preview.log" \
        || echo "  [gap] the file-by-file preview deploy did not finish (see above); the site is live from the archive"
    fi ;;
  *)
    archive_deploy ;;
esac
fi
grep -E "Production" "$WORK/deploy.log" | tail -1 || echo "deployed (see log)"
# The vote pages' data back inline (tools/wrap_site.py share_data, 19 November
# 2026): what this job commits is each page whole, as built.
t python3 tools/wrap_site.py --restore-committed partner_site "$WORK/committed-pages" || exit 1
rm -rf "$WORK/committed-pages"            # back as built: restore() must not apply them again
t python3 tools/wrap_site.py --inline-data partner_site || exit 1

# A division payload fetched for a newly configured id lands here. Only the
# day folders the build wrote into go up (20 November 2026: one new file in
# today's folder sent five day folders whole, about 1.3 GB, because the lane's
# copies of the older days differ slightly from the published ones).
RAW_NEW="$(find data/raw -type f -newer "$RAW_MARK" 2>/dev/null | cut -d/ -f3 | sort -u | paste -sd, -)"
if [ -n "$RAW_NEW" ]; then
  t python3 tools/raw_state.py --push --only "$RAW_NEW" || exit 1
else
  echo "raw archive: the build added no raw files; nothing to publish"
fi
slowest
