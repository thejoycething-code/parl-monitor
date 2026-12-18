# Common brief: parity work for the new country editions (10 October 2026)

You are adding one parity layer to CitizenGO's parliamentary monitor for the countries built on 9-10 October. Your prompt names your layer, worktree and branch. Six other agents are building other layers in parallel on their own branches.

Read first: `CLAUDE.md`; `docs/country-parity-handover.md` (the plan: find your layer); `docs/country-decisions-2026-10-10.md` (Chris's signed-off decisions); the relevant `docs/<country>-scope.md` files; the edition framework `src/country_edition.py` and `src/editions/*.py`; the stores `src/<cc>_store.py` and collectors `tools/<cc>_rollcalls.py`; and the EXISTING implementation of your layer for UK/DE/US/IE/AU/CA (named in your prompt) — reuse and generalise it rather than writing a parallel version.

Rules:
- Keep each country's existing behaviour and every existing test passing; additive changes to shared modules only, documented in their docstrings.
- Never bypass CAPTCHAs/bot checks, respect robots.txt, never use credentials found in site code. No paid services, no AI API calls (the free session judge exists: `tools/edition_judge.py`). Never DM anyone but Chris (reuse the existing helper and forced ID). Never dispatch store-writing GitHub workflows from the laptop.
- New Mini jobs: Mini-first with GitHub backup only where the country already uses GitHub; add them to `ops/install_country_jobs.sh`; pick slots clear of every existing job (check all plists and workflow crons; Saturday is full); prefer adding a step to an existing country weekly job over a new job.
- Probe live sources only through `src/http.py` (UA, throttle), archive raw to `data/raw/`.
- Stdlib-first Python, British spelling, no em dashes in docs or output.
- Tests with fixtures; full suite (known failure: `test_db_state` bootstrap; use `python3 -m unittest` if pytest is missing; symlink the main checkout's `data/raw` read-only only if needed, remove after). Produce a SAMPLE output per country where it makes sense, hand-checked.
- Update `tools/coverage.py`, `docs/mac-mini.md`, the handover doc's table (your row) and the relevant scope docs' phase lists.
- Small plain commits ending with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Push your branch. Merge latest origin/main before finishing (others will have merged; keep both sides of conflicts in shared files). Do NOT push to main or open a PR.

Report back (under 250 words): what you built per country, what you could not and why, samples, tests, any Mini step, anything for Chris.

Hard rules: respect robots.txt; never bypass CAPTCHAs/bot checks; never use credentials found in site code; identify as "CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)"; polite rates; no paid AI API; never post publicly; DMs to Chris only; never hand-edit generated taxonomy YAML; never store spouses' data. You may test collectors against live sites from the laptop at low volume, but do not write to /Users/chrisjoyce/parl-monitor/data/parl-monitor.db (use a temp copy or fixtures).

Finish: commit (message ends with a blank line then "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"), git push origin HEAD:<branch>, open a PR with `cd /tmp && gh pr create --repo thejoycething-code/parl-monitor --head <branch> --base main ...` (gh fails inside repo dirs), body ending "🤖 Generated with [Claude Code](https://claude.com/claude-code)", and merge with `cd /tmp && gh pr merge <n> --repo thejoycething-code/parl-monitor --merge --delete-branch` once tests pass (merge origin/main in first if it moved; on conflicts keep both sides, esp. in the handover doc). Report: PR number, regions covered vs blocked (with reasons), what the edition now shows, any Mini job Chris needs to install.

STANDING RULE (Chris, 13 October 2026: "Do this always when AI is blocked"): whenever a source blocks us (bot check, Cloudflare/WAF, robots.txt, geo-block, JavaScript-only), explore legitimate alternative routes before recording a gap: official gazettes, open-data portals or APIs on other hosts, the parliament's own data/FTP/GitHub, legal databases (court, justice ministry), official PDF records (votes and proceedings), the JSON feed a JS app itself loads if robots.txt allows it, hosts reachable from GitHub's runners. Never bypass the block itself. Report what was tried.
