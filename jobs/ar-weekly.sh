#!/bin/bash
# Argentina weekly: members of both chambers, the Diputados register of
# expedientes, and Senate roll calls with every senator's position
# (tools/ar_rollcalls.py), the provincial legislatures (tools/ar_regions.py),
# then publish the raw archive and the store.
#
# Called by .github/workflows/ar-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh ar-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards.
#
#     AR_RECLASSIFY=true    re-derive every stored AR expediente's, division's
#                           and provincial law's and bill's areas, offline, before the pull (after
#                           config/taxonomy-es.yaml or watchlist-ar changes)
#     AR_PUBLISH=false      collect only. The GitHub workflow sets it and
#                           publishes in its own steps, under the same
#                           condition as its commit step, as every store
#                           workflow there does. On the Mini, publishing is
#                           this script's last step, as mini_run.sh requires.
#
# Exit codes on the Mini. The collector exits 3 when it stored what it could
# and recorded gaps (in the gaps table and as [gap] lines in the log): that
# run is still published, and this script exits 0 so mini_run.sh commits the
# sidecars with it. Any other failure publishes NOTHING and exits non-zero.
# With AR_PUBLISH=false the collector's exit code is passed straight through,
# so a gap turns the GitHub step red and the failure alert hears of it.
#
# Diputados roll calls are NOT collected (votaciones.hcdn.gob.ar refuses every
# client we have tried, re-tried from the laptop and the Mini on 21 October
# 2026; the open-data set stops in 2019; docs/argentina-scope.md). The
# collector says so in one line each run and does not count it as a gap.
# Since 21 October 2026 the Mini also probes HCDN's own actas on
# www.hcdn.gob.ar (tools/ar_hcdn_actas.py, below), which stores Diputados
# roll calls only if they turn out to carry member-by-member votes.
#
# THE EDITION (10 October 2026): after the collector, the Argentine weekly
# edition (tools/ar_monitor.py, src/editions/ar.py on
# src/country_edition.py) is rendered to editions/ar-monitor-<date>.md and
# DMed to Chris alone. Once a day: an edition already committed for today
# is rewritten, not resent. Its failure is a [gap] line and never costs the
# store.
#
# mini_run: commit editions profiles briefs reviews
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026, Chris: "Build all of this"), its GitHub half too: in a lane,
# tools/github_half.sh asks GitHub to stage its change (stage_only) instead
# of publishing, and the save merges both. MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -eo pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped by db_state.py --push) is keyed on the
# workflow's name; on the Mini there is no GITHUB_WORKFLOW, so name it here or
# the coverage watch would never see the Mini's runs.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Argentina weekly}"
if [ "${AR_RECLASSIFY:-}" = "true" ]; then
  python3 tools/country_petitions.py ar --reclassify
  python3 tools/country_gov_docs.py ar --reclassify
  python3 tools/ar_rollcalls.py --reclassify
  python3 tools/ar_regions.py --reclassify
  python3 tools/ar_chamber.py --reclassify
  python3 tools/ar_news.py --reclassify
fi
# THE GITHUB HALF (13 November 2026: the all-countries audit, "Argentina bills
# 13 days stale"). Two Argentine hosts answer GitHub's runners and not the Mini:
# www.boletinoficial.gob.ar timed out at robots.txt on every weekly from 24
# October (GitHub's runner read it on 13 November), and datos.hcdn.gob.ar
# answered the Mini's one request a run twice in five weeks (the register,
# whose turn the roster, the watched keys and the decrees took in between,
# was read once: nothing published after 6 October was stored). So when the
# Boletín does not answer here, or the newest stored Diputados expediente is
# older than AR_REGISTER_STALE_DAYS, the Mini asks GitHub for a half
# (tools/github_half.sh: it holds its lock and waits; GitHub's run is the only
# store writer meanwhile): the Boletín Oficial's week and ONE datos.hcdn.gob.ar
# turn from GitHub's address, then the Mini takes its own one turn as before.
# Still one request a run from each address. www.hcdn.gob.ar only while it
# does not answer the Mini (AR4 as changed by Chris, 22 November 2026).
if [ "${AR_GITHUB_HALF:-}" = "true" ]; then
  echo "ar-weekly: the GitHub half: one datos.hcdn.gob.ar turn and the Boletín Oficial's week"
  # The HCDN hold (src/hcdn_hold.py): GitHub asks the home page once itself, and
  # takes no datos.hcdn.gob.ar turn while the hosts answer with a challenge or 403.
  r=0
  python3 -m src.hcdn_hold || r=$?
  if [ "$r" -eq 0 ]; then
    echo "ar-rollcalls (GitHub half): hcdn.gob.ar held; no datos.hcdn.gob.ar turn"
  else
    r=0
    python3 tools/ar_rollcalls.py --no-senate --no-members --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" || r=$?
    if [ "$r" -ne 0 ]; then echo "  [gap] ar-rollcalls (GitHub half) exited $r; what it stored stands"; fi
  fi
  r=0
  python3 tools/country_gov_docs.py ar --sources bo || r=$?
  if [ "$r" -ne 0 ]; then echo "  [gap] ar-govdocs-bo (GitHub half) exited $r; what it read is stored"; fi
  # www.hcdn.gob.ar FROM GITHUB (22 November 2026, Chris: "Yes, change AR4"):
  # only when the Mini found the host silent (AR_HCDN_HALF), the same two
  # steps the Mini runs, with the same pacing: one robots.txt, no retries.
  if [ "${AR_HCDN_HALF:-}" = "true" ]; then
    echo "ar-weekly: www.hcdn.gob.ar does not answer the Mini; reading it from GitHub's runner (AR4, 22 November 2026)"
    python3 tools/ar_hcdn_actas.py --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
      || echo "  [gap] ar-hcdn-actas (GitHub half) recorded gaps or failed"
    # ar-jgm-informes: no longer here (15 December 2026): the Mini reads the
    # Jefatura's own list on argentina.gob.ar, which is not an hcdn host.
  fi
  # The workflow publishes (AR_PUBLISH=false there); gaps are in the store.
  exit 0
fi
GOVDOCS_ARGS=()
if [ -z "${GITHUB_ACTIONS:-}" ]; then
  NEED_BO=false
  NEED_REGISTER=false
  BO_ROBOTS="https://www.boletinoficial.gob.ar/robots.txt"
  if ! curl -fsS -o /dev/null -m 30 -A "CitizenGO-ParlMonitor/1.0" "$BO_ROBOTS" 2>/dev/null; then
    echo "ar-weekly: the Boletín Oficial does not answer this machine"
    NEED_BO=true
  fi
  if python3 tools/ar_register_age.py --stale-days "${AR_REGISTER_STALE_DAYS:-14}"; then
    NEED_REGISTER=true
  fi
  # www.hcdn.gob.ar went silent for the Mini on 14 November 2026 (every robots.txt
  # timed out; the Senate answers). Chris, 22 November 2026: "Yes, change AR4":
  # while it does not answer here, GitHub's half reads it. Any HTTP answer at
  # all, even a refusal, keeps it on the Mini as before.
  # THE HCDN HOLD (25 November 2026, src/hcdn_hold.py): one home-page
  # request says whether the hosts answer with a bot challenge (every
  # hcdn host has since 24 November, to the Mini and GitHub alike). While
  # they do, no step asks any hcdn host and GitHub is asked for no HCDN or
  # register half; the first answer without a challenge or refusal lifts it
  # (the home page since 2 December: robots.txt answered while pages refused).
  NEED_HCDN=false
  r=0
  python3 -m src.hcdn_hold || r=$?
  if [ "$r" -eq 0 ]; then
    HCDN_HELD=true
    NEED_REGISTER=false
  elif [ "$r" -eq 2 ]; then
    NEED_HCDN=true
  fi
  if [ "$NEED_BO" = "true" ] || [ "$NEED_REGISTER" = "true" ] || [ "$NEED_HCDN" = "true" ]; then
    source tools/github_half.sh
    if github_half ar-weekly.yml -f github_half=true -f hcdn_half="$NEED_HCDN"; then
      echo "GitHub published its half (Boletín $NEED_BO, register $NEED_REGISTER, HCDN $NEED_HCDN)"
      # The Boletín is GitHub's this week: the Mini reads the consultations only.
      if [ "$NEED_BO" = "true" ]; then GOVDOCS_ARGS=(--sources cp); fi
      if [ "$NEED_HCDN" = "true" ]; then HCDN_ON_GITHUB=true; fi
    else
      echo "  [gap] the Argentina half on GitHub failed, never started or could not be asked for; the Boletín Oficial, GitHub's register turn and www.hcdn.gob.ar are missing this week"
    fi
  fi
fi
rc=0
# AR6 (10 October 2026): AR_SENATE_BACKFILL=true also reads the 2024 and 2025
# Senate actas. Since 21 October 2026 the weekly does this on its own: after
# the current year it walks back to 2023 (tools/ar_rollcalls.py senate_years),
# a year at a time within the budget, until each earlier year is wholly
# stored, and links actas that name only an Orden del Día to their bills.
years=()
if [ "${AR_SENATE_BACKFILL:-}" = "true" ]; then
  years=(--years 2024 2025 "$(date -u +%Y)")
fi
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 45 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
# The third argument keeps the provincial step's 300 s, the Diputados
# actas probe's 300 s and the Senate chamber step's 600 s (all below) out of it.
hold=()
if [ "${HCDN_HELD:-}" = "true" ]; then hold=(--no-hcdn); fi
python3 tools/ar_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 2700 "$SECONDS" 1500)" "${years[@]}" "${hold[@]}" || rc=$?
# DIPUTADOS ACTAS PROBE (21 October 2026, tools/ar_hcdn_actas.py): Chris agreed
# that this scheduled script may probe the Cámara de Diputados' own "actas de
# votación" on www.hcdn.gob.ar (AR4: the monitor on the Mac Mini reads that
# host, never a Claude session, so it is skipped on GitHub's backup run).
# robots.txt first (src/robots_guard, every redirect hop), the honest UA, no
# retries, a 10 s floor or robots.txt's Crawl-delay: the listing (the first
# run finds it on the home page) and at most three acta documents. It logs
# what it found ("ar-hcdn-actas: ... VERDICT ...") and writes
# data/ar-hcdn-actas-probe.json; only if the actas carry member-by-member
# votes are they stored, as Senate actas are (ar_divisions/ar_votes, chamber
# 'diputados'). Any refusal, timeout or bot page is a [gap] line and stops the
# step for the run; it never costs the store or the edition.
# THE COMMITTEE AGENDA (29 October 2026: Chris approved): the same step first
# reads www.hcdn.gob.ar/comisiones/agenda/ (robots.txt first, same pacing, no
# retry) and at most 12 meeting pages not read before, into
# data/ar-hcdn-agenda.json; tools/country_agenda.py ar (below) adds those
# meetings to country_agenda beside the Senate's (src/agendas/ar.py).
# When the Mini cannot reach the host, GitHub's half read it instead (above).
if [ "${HCDN_HELD:-}" = "true" ]; then
  echo "ar-hcdn-actas: held (www.hcdn.gob.ar answers with a bot challenge; src/hcdn_hold.py)"
elif [ "${HCDN_ON_GITHUB:-}" = "true" ]; then
  echo "ar-hcdn-actas: read by GitHub's half this week (www.hcdn.gob.ar does not answer the Mini)"
elif [ "${GITHUB_ACTIONS:-}" != "true" ]; then
  python3 tools/ar_hcdn_actas.py --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS" 600)" \
    || echo "  [gap] ar-hcdn-actas recorded gaps or failed; the next weekly probes once more"
else
  echo "ar-hcdn-actas: not run on GitHub (AR4: www.hcdn.gob.ar is read by the Mac Mini's scheduled monitor only)"
fi
# THE JEFE DE GABINETE'S WRITTEN ANSWERS (13 November 2026, Chris: "build the
# mini reader", tools/ar_jgm_informes.py): the Cámara's copies of the Informes
# de Gestión (argentina.gob.ar's robots.txt shuts out its PDFs). The index on
# www.hcdn.gob.ar, then at most two informe PDFs not yet read, newest first,
# back to 2010; questions on our ground go to ar_questions (kind
# 'jgm-informe') with the answer in pq_answers. robots.txt first, no retry, a
# 10 s floor; Mac Mini only (AR4). A gap never costs the run.
# 15 December 2026: the Jefatura's own list on argentina.gob.ar first (not an
# hcdn host, so never held); the Chamber's index only when that list fails and
# www.hcdn.gob.ar is not held (--no-hcdn otherwise).
if [ "${GITHUB_ACTIONS:-}" != "true" ]; then
  jgm_args=()
  if [ "${HCDN_HELD:-}" = "true" ] || [ "${HCDN_ON_GITHUB:-}" = "true" ]; then jgm_args+=(--no-hcdn); fi
  python3 tools/ar_jgm_informes.py "${jgm_args[@]}" \
    --budget-seconds "$(bash tools/collector_budget.sh 420 "$SECONDS" 600)" \
    || echo "  [gap] ar-jgm-informes recorded gaps or failed; the next weekly asks once more"
fi
# DIPUTADOS ROLL CALLS FROM ARGENTINADATOS (27 November 2026, tools/ar_argdatos.py):
# the open copy of HCDN's actas (api.argentinadatos.com, an independent
# project; its terms allow a local copy and publication with a citation),
# every deputy's vote since 2010. One request for the roster and one per
# year not yet finished, 5 s apart; never hcdn.gob.ar. A gap never costs the run.
if [ "${GITHUB_ACTIONS:-}" != "true" ]; then
  python3 tools/ar_argdatos.py || echo "  [gap] ar-argdatos recorded gaps or failed; the next weekly reads again"
  # 2010 to May 2019 from votaciones-ar-datasets (MIT, a 2019 copy of the
  # Chamber's votaciones site, raw.githubusercontent.com; tools/ar_votaciones_ds.py,
  # 28 November 2026): each year once, after ArgentinaDatos, never doubling it.
  python3 tools/ar_votaciones_ds.py || echo "  [gap] ar-votaciones-ds recorded gaps or failed; the next weekly reads again"
  # Actas the Chamber emails us (10 December 2026, tools/ar_hcdn_supplied.py):
  # PDFs committed under data/ar/hcdn-supplied/<year>/ by the Gmail check; read
  # once each, never a request to hcdn.gob.ar. A gap never costs the run.
  python3 tools/ar_hcdn_supplied.py || echo "  [gap] ar-hcdn-supplied recorded gaps or failed; the next weekly reads again"
  # The Chamber's own vote pages (18 December 2026, tools/ar_wayback_votes.py
  # --live): votaciones.hcdn.gob.ar answers the Mini again. New ids past the
  # newest held, then the unheld ids back to May 2019, robots.txt and its
  # Crawl-delay kept, 5 s apart; never while the HCDN hold is on (AR4: the Mini
  # only). jobs/ar-votaciones-backfill.sh reads the back years by hand.
  if [ "${HCDN_HELD:-}" != "true" ]; then
    python3 tools/ar_wayback_votes.py --live --max-pages 150 \
      --budget-seconds "$(bash tools/collector_budget.sh 900 "$SECONDS" 1200)" \
      || echo "  [gap] ar-votaciones (live) recorded gaps or pages remain; the next weekly reads on"
  fi
fi
# CONGRESS IN THE NEWS (19 November 2026, Chris: "News watch", tools/ar_news.py):
# Parlamentario.com's RSS back to the newest stored headline, at most twelve
# pages, robots.txt asked, 3 s apart; headline, link, date, categories and the
# feed's short summary only (the site's terms). Before the edition, which lists
# the headlines on our ground. A gap never costs the run.
python3 tools/ar_news.py || echo "  [gap] ar-news recorded gaps or failed; the next weekly reads back further"
# What a Senate vote "en particular" is ON (21 October 2026, tools/amendment_text.py,
# src/amendtext_ar.py): the article or title of the dictamen in the acta's Orden
# del Día (the Senate's own PDF, never HCDN), matched with the Spanish terms; a
# tier-1 term in the part adds its areas to the vote. Cached and re-applied after
# the collector; five minutes at most; exit 3 is gaps (a scanned Orden, a part
# quoted twice), never the run's failure.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  r=0
  python3 tools/amendment_text.py --cc ar --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] the amendment text step failed (exit $r); last week's reads stand"
  fi
fi
# PROVINCIAL LEGISLATURES (13 October 2026, docs/argentina-regions-scope.md):
# the 24 jurisdictions' laws through SAIJ (four JSON pages) and Buenos Aires
# province's normative system, and the bills of eight legislatures (Diputados
# of Buenos Aires province, the CABA Legislatura, Córdoba, the Entre Ríos
# Senate, Río Negro, Chubut, Jujuy, Corrientes Diputados, and since 13 October
# 2026 Santa Fe Diputados' SIEL and Salta's two chambers, with Salta
# Diputados' Asuntos Entrados PDFs, at most two a run) (tools/ar_regions.py):
# about 43 requests, four to five minutes
# measured, robots.txt asked per host on this run. Before the edition, which
# shows it as its "Provincial legislatures" section. Gaps go to the store
# and arp_reads; a failure never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/ar_regions.py --budget-seconds "$(bash tools/collector_budget.sh 420 "$SECONDS")" \
    || echo "  [gap] ar-regions recorded gaps or failed; the next run retries"
fi
# Forward regional agendas (tools/regional_agenda_step.sh, 16 October 2026):
# the regional parliaments' upcoming plenary and committee agendas, orders of
# the day and session calendars into regional_agenda, for the countdown. At
# most five minutes (kept back from the collector's budget above); a region
# not read is a [gap] line and keeps its stored rows, never the run's.
bash tools/regional_agenda_step.sh ar "$SECONDS"
# The week ahead (src/agenda.py, tools/country_agenda.py): the Senate's agenda
# read into the store after the collector, so its expedientes match this week's
# store and the edition below shows it. Its failure is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_agenda.py ar || echo "  [gap] the week-ahead agenda step failed"
fi
# Petitions and consultations (tools/country_petitions.py, src/petitions.py):
# this country's open petitions, initiatives and consultations read into the
# store before the edition, which shows the new ones on our ground, the
# thresholds crossed and the deadlines. Its failure is a [gap] line, never
# the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_petitions.py ar || echo "  [gap] the petitions step failed"
fi
# What was said and asked in the Senate (tools/ar_chamber.py, parity packages
# 10 and 11, 21 October 2026): the versiones taquigráficas and the pedidos de
# informes in the Asuntos Entrados, both listed by the Senate's open data. The
# Senate only: the Cámara's hosts are never asked from this step (AR4).
# Time-boxed to what is left of the hour (at most ten minutes), never fatal,
# skipped on GitHub (tools/chamber_step.sh).
bash tools/chamber_step.sh ar "$SECONDS"
# Court rulings (tools/country_courts.py, src/court_sources/ar.py; parity
# package 6, 21 October 2026): the constitutional or supreme court's new
# decisions into ar_rulings, before the edition, which shows those on our
# ground. At most five minutes of what the hour leaves
# (tools/collector_budget.sh); robots.txt asked for every request; exit 3
# is gaps recorded. Never fatal: a failure is a [gap] line.
python3 tools/country_courts.py ar --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] ar-courts recorded gaps or failed; the next run retries"
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh ar "${GOVDOCS_ARGS[@]}"
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment and disallowance deadlines are
# this week's countdown rows. Never fatal.
bash tools/secondary_leg_step.sh ar
# The edition, from the store just collected (not when the collector failed
# outright: a half-read week is not worth a DM).
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  TODAY=$(date +%Y-%m-%d)
  # THE REVIEW WINDOW (src/edition_review.py, config/edition-review.yaml): with the
  # review on, --dm writes reviews/ar-review-<date>.md instead of sending, and
  # jobs/edition-publish.sh sends the edition, honouring the review, at the window's end.
  if git ls-files --error-unmatch "editions/ar-monitor-$TODAY.md" >/dev/null 2>&1; then
    echo "edition for $TODAY already committed: rewriting it, not resending the DM"
    python3 tools/ar_monitor.py --edition || echo "  [gap] the edition failed to render"
  else
    python3 tools/ar_monitor.py --edition --dm || echo "  [gap] the edition or its DM failed"
  fi
fi
# Length of service (tools/member_service.py, src/member_service.py): every period each
# member has sat, from the rosters' own mandate dates already in the store, no fetch;
# (the tool skips a read that is not due), before the profiles and vote pages read it.
# A failure is a [gap] line; last run's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_service.py ar \
    || echo "  [gap] member-service: ar not fully read; last run's rows kept"
fi
# Committee seats (tools/member_intel.py ar, src/member_intel.fetch_ar, 21
# October 2026, UK-parity package 7): every body on the Senate's committee
# list (its permanent and bicameral committees) with its members and offices
# from its own page on www.senado.gob.ar (about 50 requests, robots.txt
# asked), into mi_groups before the profiles read them. The Cámara de
# Diputados' site is never asked. A failure is a [gap] line; last week's rows stand.
# Declarations of assets (tools/member_intel.py ar, src/member_registers.py, 21
# October 2026): the Oficina Anticorrupción's consolidated Declaraciones Juradas
# Patrimoniales Integrales (datos.jus.gob.ar, Crawl-delay 10), national legislators
# only, into mi_interests before the profiles read them. The family group's file
# is never downloaded; a year already read costs one request. Never hcdn.gob.ar.
# A failure is a [gap] line; last week's rows stand.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_intel.py ar \
    || echo "  [gap] member-intel: ar not fully read; last week's rows kept"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/ar/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_profiles.py ar \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
if [ "${AR_PUBLISH:-true}" = "false" ]; then
  exit "$rc"
fi
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# this country's watched and tier-1 votes not briefed yet, written to
# data/briefs/ and sent in one DM to Chris alone, de-duplicated in
# data/vote-briefs/ar.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_vote_briefs.py --country ar --send \
    || echo "  [gap] vote briefs failed for ar; the next run retries"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "ar-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "ar-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/ar_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc ar \
  || echo "  [gap] country-briefs failed for ar; last week's briefs stand"
# Debate packs (tools/country_debate_packs.py, src/country_packs_auto.py, 21
# October 2026): a pack in data/packs/ for each big date or watched bill on
# this country's countdown in the next fortnight, in its language with an
# English staff summary (summary.md), refreshed while the debate is ahead.
# Offline, from the store as it stands; sends nothing, no social clips. A
# failure is a [gap] line and never costs the store.
python3 tools/country_debate_packs.py --cc ar \
  || echo "  [gap] debate packs failed for ar; last week's packs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
