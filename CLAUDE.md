# CLAUDE.md — CitizenGO Parliamentary Monitor

## Project

A weekly parliamentary monitoring pipeline: ingest UK Parliament open data (plus gov.uk and Holyrood), filter through an issue taxonomy, store structured records in SQLite, render a Monday digest as a byproduct of the store.

**The authoritative spec is `docs/claude-code-handoff-parl-monitor.md`. Read it in full at the start of every work session before writing or changing code.** Companion context (not spec): `docs/keyword-taxonomy.md`, `docs/digest-template.md`, and `docs/pilot-2026-08-03.md` (the reference edition that acceptance reproduces).

## Hard rules (mirror of handoff §11 — never break these)

- Key everything on bill IDs, never titles. Two live bills share a title right now.
- `isDefeated=false` does not mean a bill is alive. Prorogation falls are detected via `includedSessionIds`, per handoff §4.1.
- Never publish raw keyword hits; Parliament's search relevance is loose. Everything goes through filter + triage.
- Never use `answeredWhenFrom` or `expandMember=true` on the Written Questions API.
- Never request What's On ranges over four weeks.
- Never paste full PQ answers into editions: takeaway line and link only.
- Never render an [ACT] item without a non-null owner. Fail the render instead.
- Never hand-edit `config/taxonomy.yaml`; it is generated from `docs/keyword-taxonomy.md`.

## Environment and working norms

- Python 3.11+, stdlib-first (`urllib`, `sqlite3`, `re`) plus `pyyaml`. No frameworks, no ORMs, no async unless a measured need appears.
- Parliament APIs are keyless and may be probed live, but only through `src/http.py` (UA string, throttle, retry with backoff per handoff §3). Archive every raw response to `data/raw/` before parsing, including during development.
- Acceptance tests run against the frozen fixtures in `data/raw/2026-08-01/`. If live data diverges from fixtures, fixtures win for tests; record the divergence in `docs/api-notes.md`.
- `ANTHROPIC_API_KEY` may be absent. Everything must run end to end with `TRIAGE=stub`.
- **No paid AI** (16 October 2026): every model pass is scored by the free session judge on the Mac Mini (`tools/session_judge.sh`). A pass may call the paid API only when its own flag in `src/paid_ai.py` is `1`; a key is never consent, no workflow carries one, and no job sets a flag.
- Rendered editions use British spelling and contain no em dashes.
- **Assume permission; don't ask** (Chris, 8 December 2026): run what the work needs yourself rather than asking
  Chris to run it or to confirm it. Commit, push, open the PR, and squash-merge it once its tests pass (the
  full suite's known baseline failures aside), all without asking; then report the PR in one line. This does
  not override a refusal by the safety check, the Mini rules below, or a decision the spec or Chris keeps for
  himself (sign-offs, clip use under a source's terms, paid AI flags).
- **Start Mini jobs when the work needs them** (Chris, 9 December 2026): a thread starts backfills,
  re-runs and on-demand jobs on the Mac Mini itself, through `tools/mini_run.sh` in their lanes, as soon
  as the work calls for them, without asking Chris to name each one. A brief must not forbid it. The
  Mini rules below still hold (one writer, backfills on the Mini, never the M3 MacBook).
- After a PR merges, remove its worktree and delete its local branch, and delete any other local branch with no commits outside `main`; do it without asking and say so in one line. (Chris, 22 November 2026.)
- Small single-purpose commits with plain descriptive messages. Write tests alongside each ingester using the fixtures. Run the full test suite before reporting any build step complete.
- The full suite: `python3 -m pytest -q -n auto -p no:cacheprovider tests` (pytest-xdist; about 4 minutes on 4 cores, 16 December 2026). The frozen raw fixtures it reads are committed in `tests/fixtures/raw/` and copied into `data/raw/` when missing (tests/conftest.py), so a fresh clone needs no raw pull. Known cloud-only failures: test_au_states ACT hansard (pdftotext version), two test_av_sync (ffmpeg version), test_run_cache test tree (macOS clonefile), test_trackerledger (needs the store).

## Build order and checkpoints

Follow handoff §10 strictly, in order. There are two hard stops for human review; do not work past them without explicit sign-off:

1. **Checkpoint 1, after step 2** (`http.py`, `db.py`, `ingest/bills.py`, `board.py`): demonstrate retry behaviour under a simulated timeout, and the four board transitions (new bill, stage advance, Royal Assent, prorogation fall) tested against bills 4157 and 3774 from fixtures.
2. **Checkpoint 2, after step 7**: present the generated edition side by side with `docs/pilot-2026-08-03.md` and walk the nine acceptance criteria from handoff §9 point by point.

## Weekly operations

**Primary runtime: the Mac Mini** (since 9 October 2026; docs/mac-mini.md).
launchd runs every scheduled job first, at its London time, through
`~/runner/parl-monitor/tools/mini_run.sh <job>` -> `jobs/<job>.sh`, in its own
runner clone (never the dev clone) under one lock. **GitHub Actions is the
backup**: each scheduled workflow's `mini-check` gate skips while the Mini is
running the job and after it has run it (repo variables `MINI_RUN_<JOB>`,
`MINI_LAST_<JOB>`), and runs it only when the Mini did not. State (store, raw
archive, editions, reviews) is committed by each run; **always `git pull`
before local work**, the bot commits to main. The 07:30 London health DM says
what ran where, what failed, what is overdue, and GitHub's minutes.

- **Sunday 02:00 London**: the Sunday pull (jobs/sunday-pull.sh): pull all
  feeds, archive raw, filter, commit state. Items are left unscored for the
  free session judge (Sundays 12:30, jobs/uk-session-judge.sh: Claude Code on
  the Mini's plan allowance); the paid API judge runs only with UK_PAID_JUDGE=1.
- **Monday 04:00 London**: the Monday publish (jobs/monday-publish.sh): render,
  post the edition to #campaigns-en-gb, judge evaluation, commit state; then
  jobs/monday-publish.after.sh queues the Deploy tracker on the Mini
  (jobs/deploy-tracker.sh: rebuild, the suite as the gate, Vercel deploy with
  VERCEL_TOKEN from ~/runner/env). To deploy mid-week, on the Mini:
  `tools/mini_run.sh deploy-tracker`; GitHub's deploy-tracker.yml is the
  manual fallback only.
- **GitHub Actions has no schedules** (22 October 2026, repo going private on
  the free plan's minutes; the last, the US division watch's Senate half,
  went on 6 November 2026: the Mini briefs Senate votes from the
  Congressional Record). Every other workflow is workflow_dispatch only: the
  Mini's launchd slots are the clock, and its failure DMs are the alerts
  (alert.yml is gone). Mexico, Guatemala and the US/Brazil GitHub halves are
  dispatched by the Mini jobs, which wait for them and fail if they fail.
- The weeklies, the daily sweeps, the division watch and the monthlies run the
  same way; `ops/launchd/*.plist` hold their times.
- Local manual runs still work: run_weekly.py / run_monday.py with
  config/secrets.yaml (gitignored; template in secrets.yaml.example).
  On Chris's laptop that file is generated from Proton Pass: the secrets sit
  in the CitizenGO vault, config/secrets.yaml.tpl holds `{{ pass://... }}`
  references, and `tools/secrets_from_pass.sh` writes the file (`--check`
  reports drift). Rotate a key in Pass, then rerun it; never hand-edit the
  generated file. The Mini works the same way (22 November 2026): tools/mini_secrets.sh
  rebuilds its secrets.yaml, ~/runner/env and Google key from Pass before every job,
  logging in with a read-only PAT from its Keychain; never edit ~/runner/env by hand
  (plain settings go in ~/runner/settings). docs/mac-mini.md, "Secrets from Proton Pass".

**Rules for working with the runner** (they keep the repo under 60 GitHub
Actions minutes a day, the bar for making it private again):

- **Backfills, repairs and other long one-off collection run on the Mac Mini,
  never as a GitHub dispatch.** Use `jobs/prov-backfill.sh`,
  `jobs/ca-backfill.sh`, or a new `jobs/<x>-backfill.sh` built the same way,
  through `tools/mini_run.sh` (commands in docs/mac-mini.md). Dispatched
  backfills cost 2,604 Actions minutes in the week to 9 October. A backfill
  names its own heartbeat (coverage.py ON_DEMAND), never the weekly's.
- **Only work that must come from GitHub's network runs there**: scoping
  probes (`*-probe.yml`, `probe-hosts.yml`) that ask whether a site answers
  GitHub's runners, and the halves of a job a site refuses the Mini (US
  weekly's Senate votes). Delete a probe workflow once its collector is built.
- **A new scheduled job gets a Mini job and a gate**: `jobs/<job>.sh` (export
  `GITHUB_WORKFLOW` with its pipeline name; publish the raw archive, then the
  store), a plist in `ops/launchd/`, and `mini-check` in front of its
  workflow. tests/test_mini_jobs.py holds the pairs together.
- **Never run collection in the dev clone while a Mini job may be publishing**,
  and never dispatch a job the Mini is running: the store guard refuses a
  second writer, and the loser fails.

## When uncertain

- Observed API behaviour beats documentation. Record divergences in `docs/api-notes.md` and continue.
- Spec ambiguity: take the smallest reasonable interpretation and flag it in your summary.
- Ideas beyond the spec: log them in `docs/phase-2-notes.md`. Do not build them.
