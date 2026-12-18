# Brief: country edition adapters (parallel batch)

You build weekly country editions for CitizenGO's parliamentary monitor on top of a shared framework another agent is writing right now on branch `editions-core` (`src/country_edition.py`, plus the AT/NL/BE/PL adapters). Your prompt names your countries, worktree and branch.

Read first: `CLAUDE.md`; `docs/country-decisions-2026-10-10.md` (Chris's signed-off spec, incl. per-country decisions and X16 AI judge OFF); your countries' `docs/<country>-scope.md`; their stores/collectors (`src/<cc>_store.py`, `tools/<cc>_rollcalls.py`); `tools/us_monitor.py`, `tools/de_monitor.py`, `tools/latam_monitor.py`, `src/latam_noise.py`, `config/latam-noise.yaml`, `config/latam-mute.yaml`.

## Sequence
1. **Without waiting:** study each country's store and scoping data (symlink the main checkout's `data/raw` read-only if needed; remove it at the end), decide what each edition section draws from (new items on our ground, stage moves, recorded votes with tally and party split and member positions where available, watchlist movements, week ahead where agenda data exists), and draft each country's noise config (procedural exclusions, evidence rules).
2. **Framework:** run `git fetch origin && git merge origin/editions-core` until `src/country_edition.py` exists there (check between your other steps; the framework agent was asked to push its interface first). Build ONLY adapters + `tools/<cc>_monitor.py` entry points + per-country config against that interface. Do not edit `src/country_edition.py` yourself; if you need an interface change, make the smallest additive change in your adapter or a helper module of your own and say so in your report. Merge origin/editions-core again before finishing.
3. **Edition shape:** one weekly edition per country, Slack DM to Chris alone (reuse the existing helper and forced ID), archived to `editions/<cc>-monitor-<date>.md`; source titles verbatim with English takeaways; British spelling, no em dashes in output; `TRIAGE=stub`; never raw keyword hits; no [ACT] without an owner; render as the last step of each country's existing weekly job (`jobs/<cc>-weekly.sh` + workflow), no new plists.
4. **Samples:** one SAMPLE edition per country from scoping data into `editions/`, hand-checked for noise; tune noise config without dropping relevant items. Report counts.
5. Tests per adapter; full suite (pre-existing failures on main: `test_db_state` bootstrap, maybe `test_raw_state`).

Rules: no paid services, no AI API calls, never DM anyone but Chris, never dispatch store-writing GitHub workflows from the laptop, never bypass bot checks or use credentials found in site code. Stdlib-first. Small plain commits ending with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Push your branch; merge latest origin/main and origin/editions-core before finishing; do NOT push to main or open a PR.

Report back (under 250 words): per-country sample item counts and noise notes, any interface additions, tests.
