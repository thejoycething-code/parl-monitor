#!/bin/bash
# Country editions and Latam session judge on the Mac Mini
# (tools/mini_run.sh editions-session-judge, Sundays 16:45 London, after the
# last of the week's country weeklies: the Saturday European and Latin
# American ones and Sunday's Uruguay, Dominican Republic, El Salvador,
# Bolivia and Honduras).
#
# THE FREE JUDGE (Chris, 10 October 2026; docs/country-decisions-2026-10-10.md,
# X16 and "The free session judge"): Claude Code on the Mini, signed in to
# Chris's claude.ai account, scores the fifteen country editions' and the
# Latam monitor's pending items on the plan allowance, not the API
# (tools/session_judge.sh, tools/edition_judge.py --queue-out / --queue-in).
# The paid AI judge stays off.
#
# LEAN ON THE PLAN, which Chris's other scheduled jobs share: ONE job a week
# for all sixteen, at most SESSION_JUDGE_MAX items (100) in sessions of 25,
# in one priority order across countries (watched, then tier 1, then tier 2,
# newest first).
#
# MINI ONLY, NO GITHUB WORKFLOW: the CLI and the subscription live here. Its
# heartbeat is its own ("Editions session judge", tools/coverage.py
# ON_DEMAND), and a failure DMs through mini_run.sh.
#
# CANADA (22 October 2026): the scores below also read the Canada federal
# edition's divisions, bills, debates and written questions
# (src/editions/ca.judge_items), on the same cap and in the same fair order,
# about 8 a week (0 to 14 in the weeks of 21 September to 18 October 2026);
# and Canada's stance pass reads its speeches and questions after the
# why-lines, on what they leave (CANADA'S STANCE PASS, below).
#
# Order: score; the vote meanings and the why-lines (THE WHY-LINES, below);
# rewrite in place the editions of the countries scored today
# (the latest edition of each, within its cadence; the Latam edition when
# under a week old), with ONE DM to Chris only when the scores changed what
# leads an edition already sent; the Latam alert pass for every country, so
# the tier-1 items held for the judge go out now if it scored them 2 or 3;
# then the raw archive and the store. When claude is missing or not signed
# in, a [gap] line: nothing is scored or rewritten, and only the store (with
# the rule-made vote meanings, below) is published.
#
# THE 5CA STANCE STEPS (10 October 2026; src/country5ca.py, docs/5ca-notes.md
# "The new country editions"), first and offline, seconds to run: prune the
# unsigned, untouched entries whose vote a reclassification took off our
# ground (11 October 2026, --prune-off-ground: Switzerland's IVG guard; a
# confirmed or hand-edited entry is kept and reported), draft
# config/<cc>_stance.yaml entries for the week's new watched and tier-1 votes
# in every new country (by rules, no AI), bring untouched drafts into line
# with any bill direction a person changed (--resync-directions), draft the
# untouched needs_reading votes whose bill has since been given a direction
# (12 October 2026, --fill-directions: they were drafted before it existed and
# nothing else revisits them; it also drafts the amendment entries a reader
# gave an amendment_direction, as every amendment is now read and scored),
# confirm on
# Chris's delegation every draft that passes every automatic check
# (11 October 2026, --auto-confirm: "Automate the checks and we'll make it so
# teams can amend as and when errors come up. Like we're doing with Canada.";
# the rest stay drafts with the check they failed; amended, confirmed and
# hand-edited entries are never touched; docs/5ca-notes.md "Automatic
# sign-off and amendments"), so the sheets below reflect it,
# rewrite each docs/5ca-<cc>-readings.md keeping any ticks not yet applied,
# write the 5CA sheets from CONFIRMED readings only (data/5ca/<cc>-5ca-*.csv),
# rewrite each docs/5ca-<cc>-shortlist.md (11 October 2026, src/shortlist5ca.py:
# the waiting readings ranked by what to sign first; it confirms nothing),
# then the new countries' 5CA tracker and partner sheet
# (tools/make_country_5ca_web.py: docs/5ca-countries.html always;
# partner_site/5ca-countries.html only for countries with a confirmed reading
# that places someone, removed when none has; Monday's deploy ships it),
# then the 5CA canvases for Chris alone (tools/country_5ca_post.py --refresh,
# 11 October 2026: only the canvases whose CONFIRMED readings changed are
# rewritten in place, shared with his user id, never a channel; one DM lists
# them; nothing confirmed or nothing changed, no Slack call and no message; ids
# in data/5ca/country-post-state.json. NO NEW CANVAS is created here
# (23 October 2026: Chris, "Don't send me 5CA canvases unless requested or
# built elsewhere"): a newly publishable area waits for a run by hand with
# --create; never pass --create in this job),
# then the weekly "stances awaiting sign-off" digest, one DM to Chris, once
# per ISO week, led by each country's top 5 to sign (tools/stance_digest.py).
# A failure is a [gap] line; the judge still runs. They read the store and write no table, so they need no
# publish of their own.
#
# DRIVE (11 October 2026; tools/country_drive.py, src/country_drive.py): the
# new countries' campaign briefs (briefs/<cc>-*.csv, from each weekly) become
# Sheets from the UK brief template, and their real (non-sample) debate packs
# are uploaded, under "Country editions/<Country>/" in the Automated Briefs
# shared drive, as the UK's are. Only what is new or changed:
# data/country-drive.json (committed with data/) and each sheet's slug tag
# keep a rerun from making a second copy. At most 30 new sheets a run. Before
# the judge, so a judge gap never skips it; its failure is a [gap] line.
#
# THE VOTE PAGES (11 October 2026; src/country_votes.py), after the judge so
# its scores decide what is on our ground, offline, a minute at most: the new
# countries' vote pages (partner_site/<cc>-votes.html), the vote tracker
# (partner_site/votes-countries.html) and the watched bills' timelines
# (partner_site/bill-timelines.html), all behind the partner passphrase;
# Monday's deploy ships them. Records only: no for/against judgement on any
# vote until its reading is CONFIRMED. Run on a judge gap too (exit 3), since
# the pages need no judge. A failure is a [gap] line; last week's pages stand.
#
# mini_run: commit editions config docs partner_site reviews
# mini_run: score-outside-lock
# (14 November 2026, tools/judge_stage.py): on the Mini the scoring runs in
# the judge's own clone against a copy of the store, outside the writers'
# lock; then, under the lock, JUDGE_PHASE=save applies the staged queues and
# the rest of this script runs as before. Unset (GitHub, by hand): one pass.
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Editions session judge}"
export PYTHONUNBUFFERED=1
# The DMs go to Chris alone (the tools also force his id).
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"

# Not in the score phase (mini_run.sh step 0b): its store is a copy and its
# files are thrown away, and these send DMs and write to Drive. They run in
# the save phase, under the writers' lock, as they always did.
if [ "${JUDGE_PHASE:-}" != score ]; then
  python3 tools/country_5ca.py --all-countries --prune-off-ground --draft --resync-directions --fill-directions \
    --auto-confirm --signoff-doc --sheets --shortlist \
    || echo "  [gap] the 5CA stance step failed for a country; the others stand"
  python3 tools/make_country_5ca_web.py || echo "  [gap] the new-country 5CA pages failed; last week's stand"
  python3 tools/country_5ca_post.py --all-countries --refresh \
    || echo "  [gap] the new-country 5CA canvases were not all refreshed; next week's run retries"
  python3 tools/stance_digest.py --dm || echo "  [gap] the stance digest DM failed; next week's covers it"
  # --ready-only: briefs reach the campaigners' shared drive only once signed off
  # (no NOT READY drafts there); debate packs are unaffected.
  python3 tools/country_drive.py --ready-only || echo "  [gap] country-drive: some briefs or packs did not reach Drive; the next run retries"
fi

# THE VOTE MEANINGS (11 October 2026; src/vote_meanings.py): first the rule
# lines (offline, seconds) for every watched and tier-1 vote in the new
# countries, stored per division in vote_meanings; then, AFTER the editions'
# scores and only with what is left of the same weekly budget, the session
# judge writes the lines the rules could not (YES/NO, tools/vote_meanings.py).
python3 tools/vote_meanings.py --rules || echo "  [gap] the vote-meaning rules failed for a country"

# THE AUTOMATIC VOTE VERDICTS (20 October 2026; src/vote_verdicts.py,
# config/settled_positions.yaml; Chris: "Apply scores for me based on our
# settled positions. No human check needed."): the rule verdicts (offline,
# seconds) for every country's votes on our ground, after the 5CA step above
# so a reading confirmed today is followed, and before the vote pages and the
# store. Every verdict is AUTOMATIC, not signed off, and every page says so.
# On a judge gap the rule verdicts still go out with the store.
# THE JUDGE MOVED (20 October 2026, branch `verdicts-faster`): the session
# judge that read what the rules could not (VOTE_VERDICTS_MAX, 150 a week)
# now runs DAILY in its own job, jobs/vote-verdicts-judge.sh (05:05 London,
# VOTE_VERDICTS_DAILY_MAX, 100 queue items a day), so this job no longer
# spends plan allowance on it.
python3 tools/vote_verdicts.py --rules || echo "  [gap] the vote-verdict rules failed for a country"

rc=0
MAX="${SESSION_JUDGE_MAX:-100}"
vote_pages() {
  # Portraits first (12 October 2026, src/portraits.py): only countries whose
  # photo licence is usable (docs/portraits-logos-licences.md: OK, internal,
  # or used on Chris's instruction; never "not allowed"), at most 150 new
  # photos each a run, robots.txt obeyed; the manifests go out with data/.
  python3 tools/fetch_portraits.py || echo "  [gap] portraits: some were not fetched; the cached ones stand"
  python3 tools/make_country_votes.py || echo "  [gap] the new-country vote pages failed; last week's stand"
}
gap=""
if [ "${JUDGE_PHASE:-}" = save ]; then
  # SCORED OUTSIDE THE LOCK (14 November 2026, mini_run.sh step 0b): the
  # score phase ran the judges below against a copy and staged their queues;
  # here they go into the store, and the rest of the job runs as ever. A
  # score phase that found claude missing or signed out leaves a "gap" mark.
  if [ -f "${JUDGE_STAGE:?}/gap" ]; then
    gap=1
    rm -f "$JUDGE_STAGE/gap"
  fi
  python3 tools/judge_stage.py apply
  src=$?
  if [ "$src" -eq 4 ]; then
    echo "  nothing staged by the score phase"
  else
    [ "$src" -eq 0 ] || rc=1
    gap=""                    # scores did arrive: rewrite with them
  fi
  [ -n "$gap" ] && vote_pages # offline, no judge needed; committed by mini_run.sh
else
  JLOG=$(mktemp "${TMPDIR:-/tmp}/editions-judge.XXXXXX")
  bash tools/session_judge.sh tools/edition_judge.py "${SESSION_JUDGE_MAX:-100}" 25 > "$JLOG" 2>&1
  jrc=$?
  cat "$JLOG"
  offered=$(sed -n 's/.*; \([0-9][0-9]*\) offered, cap.*/\1/p' "$JLOG" | tail -1)
  rm -f "$JLOG"
  if [ "$jrc" -eq 3 ]; then
    gap=1                     # a gap, already logged: no judge this week
    if [ "${JUDGE_PHASE:-}" = score ]; then
      touch "${JUDGE_STAGE:?}/gap"
      exit 0
    fi
    vote_pages                # offline, no judge needed; committed by mini_run.sh
  else
    [ "$jrc" -eq 0 ] || rc=1
    left=$((MAX - ${offered:-$MAX}))
    if [ "$left" -gt 0 ]; then
      echo "vote meanings: $left of the week's $MAX session items left after the scores"
      SESSION_JUDGE_PROMPT="$(python3 -c 'import sys; sys.path.insert(0, "tools"); import vote_meanings; print(vote_meanings.MEANING_PROMPT)')" \
        bash tools/session_judge.sh tools/vote_meanings.py "$left" 25 || rc=1
    else
      echo "vote meanings: the scores used the week's $MAX session items; the meanings wait a week"
    fi
    # THE WHY-LINES (19 October 2026; src/country_whylines.py): the short
    # English lines the UK home and edition carry, for the countdown editions,
    # Germany, Canada and (20 October 2026) Australia: a row's why-line, a key question's two-sentence
    # summary, a speech's "what they argued" (the 5CA card). A budget of their
    # own (COUNTRY_WHYLINES_MAX, 200 a week, 20 to a session), after the scores
    # and meanings so they never starve the editions' own judge; before the
    # rewrite, so this week's editions carry them, and well before the Monday
    # publish (04:00), which draws the country home pages from those editions.
    # 200, not 60 (20 October 2026): the editions show 60 to 77 new items a
    # week (measured on store 75ab9c3204e0, Sundays 27 September to 18 October)
    # and 198 were pending, so 60 never caught up. session_judge.sh stops when
    # the queue is empty, so a normal week is three or four sessions of 20; the
    # cap only bounds a backlog week (ten sessions at most). docs/mac-mini.md.
    # Still 200 with Australia (20 October 2026): 58 to 85 new items a week in
    # all (store 0de35edac113, Sundays 13 September to 18 October), Australia's
    # 21 to 63 in a sitting week and none in a recess; about 150 at worst.
    WLOG=$(mktemp "${TMPDIR:-/tmp}/editions-whylines.XXXXXX")
    SESSION_JUDGE_PROMPT="$(python3 -c 'import sys; sys.path.insert(0, "."); from src import country_whylines; print(country_whylines.PROMPT)')" \
      bash tools/session_judge.sh tools/country_whylines.py "${COUNTRY_WHYLINES_MAX:-200}" 20 > "$WLOG" 2>&1 || rc=1
    cat "$WLOG"
    woffered=$(sed -n 's/.*; \([0-9][0-9]*\) offered, cap.*/\1/p' "$WLOG" | tail -1)
    rm -f "$WLOG"
    # CANADA'S STANCE PASS (22 October 2026, branch ca-judge-stance;
    # tools/ca_stance.py): the speeches and written questions on our ground,
    # read onto the -2..+2 gradient as Westminster's and Germany's are. NO NEW
    # BUDGET: only what the why-lines left of COUNTRY_WHYLINES_MAX, and at most
    # CA_STANCE_MAX (40) a week, newest first. A sitting week brings about 30
    # (27 speeches in each of the weeks of 14 September and 5 October, 1 or 2
    # written questions), so the cap keeps pace in a normal week; the 24,780
    # older speeches are never reached this way, by design.
    wleft=$(( ${COUNTRY_WHYLINES_MAX:-200} - ${woffered:-${COUNTRY_WHYLINES_MAX:-200}} ))
    cmax=${CA_STANCE_MAX:-40}
    [ "$wleft" -lt "$cmax" ] && cmax=$wleft
    if [ "$cmax" -gt 0 ]; then
      echo "ca stance: $cmax of the why-lines' ${COUNTRY_WHYLINES_MAX:-200} left this week"
      SESSION_JUDGE_PROMPT="$(python3 -c 'import sys; sys.path.insert(0, "tools"); import uk_stance_judge as s; print(s.STANCE_PROMPT)')" \
        bash tools/session_judge.sh tools/ca_stance.py "$cmax" 20 || rc=1
    else
      echo "ca stance: the why-lines used the week's budget; Canada's stances wait a week"
    fi
    # THE STANCE PASS FOR TWENTY EDITIONS (23 October 2026: Chris, "Do
    # whatever else is possible for parity"; src/stance_pass.py,
    # tools/stance_pass.py): the US, Ireland, Australia, the EU, the European
    # and Latin American editions' speeches and questions on our ground, read
    # onto -2..+2 as Canada's are above, by the same free judge. Its OWN cap,
    # STANCE_PASS_MAX (100) a week, in sessions of 20 (JUDGE_WORKERS applies),
    # in the module's fair order: whole speeches, then passages, then
    # questions, the countries in turn, newest first. The backlog on store
    # 075b376e48c1 (23 October 2026) was 4,870 items, most of them Ireland's
    # 2,502 questions; tools/stance_pass.py --pending counts it. The readings
    # are AUTOMATIC: they place a member on a 5CA only where no signed reading
    # does, labelled [SPEECH READING], from the next weekly's sheets.
    echo "stance pass: at most ${STANCE_PASS_MAX:-100} speeches and questions this week"
    SESSION_JUDGE_PROMPT="$(python3 -c 'import sys; sys.path.insert(0, "tools"); import uk_stance_judge as s; print(s.STANCE_PROMPT)')" \
      bash tools/session_judge.sh tools/stance_pass.py "${STANCE_PASS_MAX:-100}" 20 || rc=1
  fi
  [ "${JUDGE_PHASE:-}" = score ] && exit $rc  # a copy: the save phase applies what was staged
fi

if [ -z "$gap" ]; then
  # AUSTRALIA AND CANADA (20 October 2026): their editions are rendered by
  # their own monitors (tools/au_monitor.py, Fridays; tools/ca_monitor.py,
  # Tuesdays), not by edition_judge --rerender, so when the why-lines above
  # wrote any line for one of them today, its latest edition of the last
  # seven days is rewritten here (no DM; the weekly sent it), so the Monday
  # publish's country home page carries the lines. The rewrite guard
  # (src/monitor_countdown.write_guarded) keeps an edition built from a newer
  # agenda run than this store's. Germany needs none: its weekly runs on
  # Sunday at 20:00, after this job, and renders with the lines.
  WEEK_AGO=$(python3 -c 'import datetime; print(datetime.date.today() - datetime.timedelta(days=7))')
  # Canada also when the scores above read one of its divisions, bills,
  # debates or questions (22 October 2026: src/editions/ca.judge_items).
  for cc in au ca; do
    if python3 tools/country_whylines.py --wrote "$cc" || \
       { [ "$cc" = ca ] && python3 tools/edition_judge.py --scored-today ca; }; then
      LATEST=$(ls editions/$cc-monitor-*.md 2>/dev/null | sort | tail -1 | sed "s/.*$cc-monitor-\(.*\)\.md/\1/")
      if [ -n "$LATEST" ] && [[ ! "$LATEST" < "$WEEK_AGO" ]]; then
        python3 tools/${cc}_monitor.py --edition --date "$LATEST" \
          || { echo "  [gap] the $cc edition was not rewritten with its why-lines"; rc=1; }
      fi
    fi
  done

  # The week's editions, rewritten with the scores and the meaning lines; one
  # DM only if a lead changed.
  python3 tools/edition_judge.py --rerender --dm || { echo "  [gap] the rewrite failed"; rc=1; }

  # The vote pages, tracker and bill timelines, with this week's scores.
  vote_pages

  # The Latam alerts, every country: releases what was held for the judge.
  python3 tools/latam_alerts.py --send || echo "  [gap] latam-alerts failed; the next country run retries"

  # The archive before the store; both merge, never clobber.
  python3 tools/raw_state.py --push || rc=1
fi
# The store: the scores and meanings, or (on a gap) the rule-made meanings alone.
python3 tools/db_state.py --push || rc=1
exit $rc
