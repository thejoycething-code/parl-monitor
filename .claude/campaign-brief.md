# Common brief: campaign tools for the new countries (10 October 2026)

You build one campaign tool for the countries added on 9-10 October, on top of the 5CA layer just merged (PR #65: `tools/country_5ca.py`, `src/country5ca.py`, `config/<cc>_stance.yaml`, `config/stance_signers.yaml`, `docs/5ca-<cc>-readings.md`, `tools/stance_digest.py`). Other agents are building other layers in parallel.

Read first: `CLAUDE.md`; `docs/country-parity-handover.md`; `docs/country-decisions-2026-10-10.md`; `docs/5ca-notes.md`; the 5CA layer above; the existing UK/DE/CA implementation named in your prompt (reuse and generalise it).

Hard rule: **only CONFIRMED stances may drive anything a campaigner or partner sees as a placement, target or recommendation.** Today none are confirmed, so every output must render correctly in the "awaiting sign-off" state (a clear placeholder, never a guessed placement). Build and test against confirmed readings in a scratch copy only; commit no confirmations.

Other rules: reuse the edition framework / profiles / agendas where they exist on main (more parity branches are merging; merge origin/main often). No paid services, no AI API calls (the free session judge exists). Never DM anyone but Chris. Never dispatch store-writing GitHub workflows from the laptop. Prefer steps in existing jobs over new Mini jobs; any new Mini job goes into `ops/install_country_jobs.sh`. Stdlib-first, British spelling, no em dashes. Text written for campaigners in a country's own language where the UK/DE pattern does so (German briefs are in German). Tests with fixtures; full suite (known failure `test_db_state` bootstrap; `python3 -m unittest` if pytest is missing). Update `tools/coverage.py`, `docs/mac-mini.md` if jobs change, and your row in the handover doc. Small plain commits ending with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Push your branch; merge latest origin/main before finishing; do NOT push to main or open a PR.

Report back (under 200 words): what you built, how it behaves before sign-off, samples (from scratch confirmations), tests, anything for Chris.
