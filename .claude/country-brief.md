# Common brief: new country edition of the CitizenGO parliamentary monitor

Your prompt gives: COUNTRY, code CC (lowercase) / CCU (uppercase), language, worktree path, branch, and country notes.

Work ONLY in your worktree (branch already created off origin/main). Do not touch the main checkout `~/parl-monitor` or any other worktree except to READ them as references.

## Context
The repo `thejoycething-code/parl-monitor` monitors parliaments for CitizenGO (a values campaign group: life, family, gender ideology, religious freedom, free speech, education/parental rights, etc.). Existing editions: UK, Canada (Quebec with French `taxonomy-qc`), Germany (`taxonomy-de`, `tools/de_*.py`, `docs/germany-scope.md`), EU, UN, US (`docs/us-scope.md`, `tools/us_rollcalls.py`, `src/us_store.py`, `config/watchlist-us.yaml`, `tests/test_us_rollcalls.py`, `tools/us_monitor.py`). About 18 other countries are being built in parallel worktrees under `~/parl-monitor/.claude/worktrees/` (Spain, Argentina, Mexico, Colombia, Chile, Peru for Spanish; Brazil for Portuguese; etc.). `.claude/worktrees/australia` has the newest Mini-first job pattern: `jobs/au-weekly.sh`, `ops/launchd/net.citizengo.parlmonitor.au-weekly.plist`, `.github/workflows/au-weekly.yml` gated by mini-check with an `AU_WEEKLY` variable. Read `CLAUDE.md` and skim `docs/claude-code-handoff-parl-monitor.md`, `docs/germany-scope.md` (key precedent: the English taxonomy is blind to other languages) and `docs/us-scope.md` before starting.

## Decisions already made by Chris (apply them, do not re-ask)
- Own edition per country, delivered to Chris alone (Slack DM), like the US.
- Shared taxonomy concept, but **never edit `config/taxonomy.yaml` or any existing taxonomy file**. PROPOSE the native-language term list (all CitizenGO areas, local legal terms, stems for inflected languages) inside the scope doc, noting which terms are country-specific so lists sharing a language can be merged. Chris approves before any `taxonomy-<lang>` file is generated.
- National parliament first; regional/state bodies later (just list them). Note courts or referendums if they are a major channel.
- Mac Mini is the default runtime, GitHub Actions the backup. No new paid services. Never post publicly anywhere.

## What to deliver
1. **`docs/<country>-scope.md`, live-probed** (every number measured, like germany-scope.md): official/open sources (bills, recorded votes with per-member positions, members/parties, agenda, questions), endpoints, formats, key/account needed?, rate limits, quirks; how many recent items touch CitizenGO ground with native-language terms; proposed terms; phase plan; and a clear **"Waiting on Chris"** list. If the parliament has little real independence or data (e.g. an authoritarian context), say so plainly and recommend whether an edition is worth it. Probe politely (UA, throttle, as `src/http.py` does) and archive raw responses under `data/raw/`.
2. **Phase 1 collector, if an open source supports it without a key**: `tools/<cc>_rollcalls.py`, `src/<cc>_store.py`, `config/watchlist-<cc>.yaml` (keyed by bill ID, never title), fixtures under `tests/fixtures/<cc>/`, `tests/test_<cc>_rollcalls.py`, and the Mini-first weekly job (`jobs/<cc>-weekly.sh`, launchd plist, `.github/workflows/<cc>-weekly.yml` gated with `<CCU>_WEEKLY`). If the source needs a key, is PDF-only and unworkable, or is hostile, stop after the scope doc and record the blocker.
3. Keep edits to shared files (`src/db.py`, `tools/coverage.py`, `alert.yml`, etc.) minimal and list every one in the scope doc; about 30 country branches will merge later.
4. Stdlib-first Python, British spelling, no em dashes in docs. Run the full test suite before you finish; report honestly if anything fails.
5. Small plain commits on your branch, each message ending with the line `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Then `git push -u origin <branch>`. **Never push to or merge into main, never open a PR, never add any CitizenGO work GitHub account to the repo.**

## Report back (under 250 words)
Sources found and whether they work; what was built and test results; taxonomy match finding; the Waiting-on-Chris list; files touched outside the country's own files.

## Extra rules (added after the first reports)
- If any site shows a CAPTCHA or bot challenge, never solve or bypass it (no browser user-agent spoofing either); record it as a blocker.
- Keep probe scripts and scratch files inside your own worktree, never a shared scratch directory: many country agents run at once and were overwriting each other.
- Job scripts and workflow comments must list publish commands in the order `tests/test_raw_state` expects (see the Spain branch for a correct example).

Hard rules: respect robots.txt; never bypass CAPTCHAs/bot checks; never use credentials found in site code; identify as "CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)"; polite rates; no paid AI API; never post publicly; DMs to Chris only; never hand-edit generated taxonomy YAML; never store spouses' data. You may test collectors against live sites from the laptop at low volume, but do not write to /Users/chrisjoyce/parl-monitor/data/parl-monitor.db (use a temp copy or fixtures).

Finish: commit (message ends with a blank line then "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"), git push origin HEAD:<branch>, open a PR with `cd /tmp && gh pr create --repo thejoycething-code/parl-monitor --head <branch> --base main ...` (gh fails inside repo dirs), body ending "🤖 Generated with [Claude Code](https://claude.com/claude-code)", and merge with `cd /tmp && gh pr merge <n> --repo thejoycething-code/parl-monitor --merge --delete-branch` once tests pass (merge origin/main in first if it moved; on conflicts keep both sides, esp. in the handover doc). Report: PR number, regions covered vs blocked (with reasons), what the edition now shows, any Mini job Chris needs to install.

STANDING RULE (Chris, 13 October 2026: "Do this always when AI is blocked"): whenever a source blocks us (bot check, Cloudflare/WAF, robots.txt, geo-block, JavaScript-only), explore legitimate alternative routes before recording a gap: official gazettes, open-data portals or APIs on other hosts, the parliament's own data/FTP/GitHub, legal databases (court, justice ministry), official PDF records (votes and proceedings), the JSON feed a JS app itself loads if robots.txt allows it, hosts reachable from GitHub's runners. Never bypass the block itself. Report what was tried.
