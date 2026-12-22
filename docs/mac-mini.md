# The debate tasks on the Mac Mini

Christopher, 8 October 2026: "Let's move clips to my Mac Mini machine."

Two Claude desktop scheduled tasks make the UK debate packs. They moved from the laptop to the Mac Mini, which stays awake:

| Task | When | What it does |
|---|---|---|
| `debate-day-net` | weekdays 16:45 London | Flags a debate on our ground that grew during the day (tools/debate_watch.py net), commits config/debate_watch.yaml, DMs Christopher when it flags one. |
| `tia-second-reading-debate-pack` | weekdays 18:30 London | On a flagged day: the pack, the selection and sequence, the provisional report (approval DM), the vertical reels and the subtitled full speeches. |

The clips stay on the Mini in `data/packs/<pack>/clips/` for review. Footage reaches Drive only when Christopher publishes (`debate_report.py --publish --with-clips`), as before.

Everything else already runs in GitHub Actions. The Monday publish is started by a cloud routine since 8 October; see `.github/workflows/monday-publish.yml`.

## The move

1. **On the Mini, get the setup script and run it:**
   ```
   gh auth login        # as thejoycething-code, never the work account
   gh repo clone thejoycething-code/parl-monitor ~/parl-monitor
   bash ~/parl-monitor/tools/macmini_setup.sh
   ```
   It installs the Python packages (the bundled ffmpeg, yt-dlp, faster-whisper) and lists what is still to do. Rerun it after each step until it says "Ready".
2. **Copy the two secret files by hand** (AirDrop or a USB stick, not chat or email): `~/parl-monitor/config/secrets.yaml` and `~/parl-monitor/config/google-service-account.json`, from the laptop to the same paths on the Mini.
3. **Turn off sleep** on the Mini (System Settings > Energy). Claude must be open and signed in for scheduled tasks to fire.
4. **Create the tasks.** Open Claude on the Mini, start a Code session in `~/parl-monitor`, and say:
   > Create two scheduled tasks from ops/scheduled-tasks/: debate-day-net, weekdays at 16:45, from debate-day-net.md; and tia-second-reading-debate-pack, weekdays at 18:30, from tia-second-reading-debate-pack.md. Use each file's text (after the front matter) as the task prompt. If my home folder here is not /Users/chrisjoyce, replace that path in the prompts.
5. **Retire the laptop's copies only after the Mini's first clean run** (a quiet 16:45 net and a quiet 18:30 on an unflagged day are enough): disable both tasks in the laptop's Claude app, or ask a session there to.

The prompts in `ops/scheduled-tasks/` are the laptop's task prompts as of 8 October 2026. Edit them there and recreate the tasks when they change.

## Moving everything else (chats, tasks, memory, app profiles)

Migration Assistant is not an option, so `ops/copy_to_mini.sh` copies over the local network with rsync and SSH, from the laptop:

```
bash ops/copy_to_mini.sh you@mac-mini.local          # dry run first
bash ops/copy_to_mini.sh you@mac-mini.local --go     # then for real
```

Before: Remote Login on the Mini, Claude quit on both machines, Full Disk Access for Terminal on the laptop. It copies ~/.claude (Code-tab chats, memory, scheduled tasks, settings), ~/.claude.json, the three Claude app profiles without their caches, ~/.local, and the project folders with their secrets; it leaves out parl-monitor/.claude/worktrees. If the Mini's home folder differs from /Users/chrisjoyce it rewrites the paths afterwards. Cloud routines and claude.ai chats need no copy: they follow the account.

After: sign in to Claude on the Mini (logins are in the Keychain, not copied), `gh auth login`, run `tools/macmini_setup.sh`, then turn the laptop's scheduled tasks off so nothing posts twice.

## The HUDOC relay (8 October 2026)

HUDOC refuses GitHub Actions (403) but answers the Mini. Christopher: "Run the HUDOC search from the Mini". The launchd job `net.citizengo.parlmonitor.hudoc-relay` (plist in `ops/launchd/`) runs `tools/hudoc_relay.sh` daily at 07:30: in its own clone (`~/parl-relay`) it runs `tools/eu_courts.py --relay` and commits the replies to `data/hudoc-relay/`. The EU weekly reads them when its own search is refused, if they are at most 8 days old; otherwise it records a gap as before. Log: `~/parl-chains/hudoc-relay.log`. It needs the Mini awake and `gh` logged in; it never touches the store. The JSON API answers our client with a Cloudflare challenge from the Mini too, so the relay reads HUDOC's RSS search feed; if that also answers GitHub Actions, the relay is a spare.

## US weekly on the Mini (9 October 2026)

Christopher: "add the US weekly to the Mini". `jobs/us-weekly.sh` is now the one script both callers run: `tools/mini_run.sh us-weekly` on the Mini (launchd, Fridays 10:00 London, plist in `ops/launchd/`) and `.github/workflows/us-weekly.yml` as the backup (Friday 10:00 UTC, gated by `mini-check` with `MINI_LAST_US_WEEKLY`; the old 12:00 retry slot is gone).

- **senate.gov refuses Christopher's home connection** (the laptop, 9 October). If it refuses the Mini too, the script dispatches a Senate-only run on GitHub (`senate_only=true`), waits for it to publish the store, fetches the store again and does the rest with `--no-senate`. If that fails, the edition goes out without the week's Senate votes and the log says so in a `[gap]` line.
- **New Jersey, Massachusetts and Michigan answer GitHub only** (13 October 2026, "Add the GitHub step, skip NY"; section "The GitHub-side step" below): the same dispatch asks GitHub for the states half too (`states_github=true`, one run with the Senate half), and the Mini's own Open States step then leaves those three states out.
- **The edition is committed by the runner**: the script's `# mini_run: commit editions` line tells `mini_run.sh` to commit `editions/` beside `data/`.
- **Speaks once a day**: an edition already committed for today is rewritten without resending the DM, so a GitHub backup after a Mini run cannot DM twice.
- **On the Mini, `~/runner/env` needs** `SLACK_BOT_TOKEN` (already there for Division watch) and, only when the repo variable `US_JUDGE` is `on` (the paid alternative; off since 9 October 2026, when the session judge, below, became the default), `ANTHROPIC_API_KEY`. `JOB_TIMEOUT` is three hours in the plist: the step budgets (roll calls, Federal Register, Supreme Court, week ahead, the states, judge, a wait for the Senate half on GitHub) add up to about two and three quarters; the Congressional Record runs last of the collectors on what is left, at most 15 minutes, always keeping 40 for the judge, the edition and the transfers. The Congressional Record step needs `CONGRESS_API_KEY` there too (the same key as the amendment purposes).

Install on the Mini, after `git pull` in `~/runner/parl-monitor`:
```
cp ~/runner/parl-monitor/ops/launchd/net.citizengo.parlmonitor.us-weekly.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.us-weekly.plist
```
A first test by hand: `RUNNER_REF=main bash ~/runner/parl-monitor/tools/mini_run.sh us-weekly` (it posts the DM if no edition is committed for today).

## Next on the Mini: checklist (9 October 2026, end of day)

Everything below is merged to main. In order, after `cd ~/runner/parl-monitor && git pull`:

1. **Keys in `~/runner/env`** (no backticks around the values): `CONGRESS_API_KEY`, `OPENSTATES_API_KEY`, and (optional, from 13 October 2026) `LEGISCAN_API_KEY` once Christopher has a free LegiScan key (without it the US weekly's LegiScan step prints one line and skips; the Kansas, California and Texas feeds need no key); `SLACK_BOT_TOKEN` is already there. The US, Irish and Australian judges no longer need `ANTHROPIC_API_KEY`: since 9 October 2026 the free session judges score them (below, "Session judges"), and `US_JUDGE`, `IE_JUDGE` and `AU_JUDGE` go off after the merge (the key stays for the UK passes, and for a paid judge switched back on).
2. **Install the new plists** (skip any `launchctl list | grep parlmonitor` already shows):
   ```
   for j in us-weekly ie-weekly au-weekly us-division-watch ie-division-watch au-division-watch devolved-watch \
            prov-session-judge us-session-judge ie-session-judge au-session-judge; do
     cp ~/runner/parl-monitor/ops/launchd/net.citizengo.parlmonitor.$j.plist ~/Library/LaunchAgents/
     launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.$j.plist
   done
   ```
   The division watches' first runs brief anything on our ground from their look-back window once; preview without a DM with each tool's `--no-dm --out /tmp/x`. The four session judges need Claude Code signed in to the work account first: `claude auth status --text` must show claude.ai, not an API key (below, "Session judges").
3. **The re-derive runs for taxonomy v1.20 and v1.21**, one at a time (below, "the v1.20 retag"; the baseline `9437b29d~1` still holds for v1.21).
4. **The aph.gov.au probe** (below). The APH Web Manager was emailed on 9 October regardless.

## Next on the Mini: the v1.20 retag (9 October 2026)

Taxonomy v1.20 is merged. The US, Irish and Australian rows were re-derived by
their weeklies; the UK, devolved and EU retag ran on GitHub, did its work, and
then refused to publish because a Mini job was publishing at the same moment.
Run it here instead, then Canada's (the two commands under "Backfills" below:
`retag-backfill` with `RETAG_BASELINE=9437b29d~1`, then `ca-backfill` with
`CA_RETAG=true`). Then the US: its GitHub reclassify runs did their work twice
and lost the store race to Mini jobs both times, so run the weekly here with
both inputs (no DM: today's edition is already committed, so it is rewritten,
not resent):

    cd ~ && US_RECLASSIFY=true US_STATES_FULL=true JOB_TIMEOUT=10800 \
      nohup ~/runner/parl-monitor/tools/mini_run.sh us-weekly \
      >> ~/runner/logs/us-weekly.log 2>&1 &

One at a time: each holds the runner's lock, so starting all three just
queues them (up to LOCK_WAIT each); better to start the next when the last
has finished. Expected, from the GitHub run's dry part: sp_items +118
gained, eu_speeches refused by the trust check (its mapping is wrong, so it is
left alone, as designed).

## Next on the Mini: the aph.gov.au probe (9 October 2026)

**Why.** www.aph.gov.au and parlinfo.aph.gov.au refuse the laptop and, since
run 37887925082 the same day, GitHub's runners too (403 on robots.txt); the
High Court times out. The Mini is the last network to try before asking APH
for access. The APH Web Manager (webmanager@aph.gov.au) was emailed on 9
October 2026 asking for access; the probe still says whether the Mini is
answered meanwhile.

**Steps** (in the development clone, not the runner clone; the probe touches
no store and commits nothing):

```
cd ~/parl-monitor && git pull
mkdir -p /tmp/au-probe && python3 tools/au_probe.py --out /tmp/au-probe | tee /tmp/au-probe/summary.txt
```

It asks once per target (Bills Search, a bill homepage, ParlInfo, Votes and
Proceedings, the Journals of the Senate, the sitting calendar, committees,
Senate estimates, the High Court), honours robots.txt, waits at least 3 s
between requests, and **stops a host at its first 403 or challenge: never
retry with another User-Agent, a VPN or a browser.**

**Then:**

1. Record the table in docs/australia-scope.md, under "The aph.gov.au probe",
   as a "From the Mac Mini" row set beside the GitHub one, and commit it
   (docs only, so straight to main is fine; `git pull --rebase` first).
2. Tell Christopher in one line (Slack self-DM D05LMLVU090):
   - **Refused** (403 or challenge on aph.gov.au/ParlInfo): "APH refuses the
     Mini too; send the APH draft."
   - **Answered**: "APH answers the Mini; hold the APH draft." Then aph.gov.au
     becomes a Mini-only source, as senate.gov is GitHub-only for the US:
     phase 1b (amendment sheets, bills digests, the sitting calendar) can be
     built to run from the Mini, with the GitHub backup logging one [gap].
3. The High Court is separate: a timeout there is not a block, so note it
   and move on.

## Australia weekly (9 October 2026, branch `australia`)

docs/mac-mini-runner.md (the migration list for the launchd runner) is not on this branch, so the new job is recorded here; move this entry into that list when the branches meet.

| Job | Mini (launchd, London time) | GitHub backup (UTC) | Gate |
|---|---|---|---|
| `au-weekly` | Fridays 02:00 (`ops/launchd/net.citizengo.parlmonitor.au-weekly.plist`) | Fridays 02:00, retry 04:00 (`.github/workflows/au-weekly.yml`) | `MINI_LAST_AU_WEEKLY`, grace 200 minutes |

- **One script, two callers:** `jobs/au-weekly.sh` runs `tools/au_rollcalls.py`, the week ahead (`tools/au_schedule.py`, about 20 seconds), debates (`tools/au_debates.py`, 10-minute budget), the paid API judge when the repo variable `AU_JUDGE` is `on` (off: the free session judge, below, is the default since 9 October 2026), then the edition (`tools/au_monitor.py --edition --dm`), and on the Mini publishes the raw archive and the store itself (`raw_state.py --push`, `db_state.py --push`), as `tools/mini_run.sh` requires. It needs the store, so it carries no `no-store` line; its `# mini_run: commit editions` line makes the runner commit `editions/` too.
- **Speaks once a day**, as the US weekly: an edition already committed for today is rewritten without resending the DM.
- **On the Mini, `~/runner/env` needs** `SLACK_BOT_TOKEN` (already there for Division watch) and, only when `AU_JUDGE` is `on` (off), `ANTHROPIC_API_KEY`.
- **The aph.gov.au probe** can be run here by hand, read-only: `python3 tools/au_probe.py --out /tmp/au-probe` (Christopher decides; see docs/australia-scope.md).
- **Heartbeat name:** on the Mini there is no `GITHUB_WORKFLOW`, so the script sets it to "Australia weekly"; otherwise `db_state.py --push` would stamp the run as "local" and the coverage watch would never see it.
- **Why 200 minutes of grace:** the Mini runs once and must cover both GitHub slots. 02:00 London is 01:00 UTC in summer, three hours before the 04:00 retry.
- **Exit codes:** the collector exits 3 when it stored what it could and recorded gaps; the script publishes and exits 0 so the commit step runs. Any other failure publishes nothing and exits non-zero.
- **Install on the Mini** (after the branch is merged to main, because `mini_run.sh` records the slot only for main): `cp ops/launchd/net.citizengo.parlmonitor.au-weekly.plist ~/Library/LaunchAgents/` then `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.au-weekly.plist`.
- **Sources:** data.openaustralia.org.au, handbookapi.aph.gov.au and api.prod.legislation.gov.au all answered the laptop on 9 October 2026; www.aph.gov.au and ParlInfo did not (Azure WAF). Whether the Mini's network fares differently has not been tried.

## Ireland weekly on the runner (9 October 2026, not yet installed)

Like the US weekly, it **writes the store** and sends a DM:

- `jobs/ie-weekly.sh` (one script, two callers): `tools/ie_rollcalls.py`, then, on the Mini, `raw_state.py --push` and `db_state.py --push`. There it exits 0 once both are published, even when the collector recorded gaps, because `mini_run.sh` commits `data/` only after a clean exit and a published store without its committed sidecar is refused by every later pull. Gaps stay in the gaps table and the log, and on the Mini they page nobody yet. On GitHub the workflow sets `IE_PUBLISH=false` and publishes with its own guarded steps, as us-weekly does, so a gap turns the run red and the store and sidecar still land.
- It exports `GITHUB_WORKFLOW="Ireland weekly"` when unset, so a Mini run stamps the pipeline's heartbeat rather than "local".
- **The edition** (`tools/ie_monitor.py`) is written by the same script after the collector, and its `# mini_run: commit editions` line makes the runner commit `editions/` beside `data/`. It **speaks once a day**: an edition already committed for today is rewritten without resending the DM. The DM goes to Christopher alone (`SLACK_DM_USER_ID` defaults to U05LJP0BT61); `~/runner/env` already holds `SLACK_BOT_TOKEN` for Division watch.
- **The judge** (`tools/ie_triage.py`) runs only when the repo variable `IE_JUDGE` is `on` (read with `gh variable get` on the Mini); then `~/runner/env` also needs `ANTHROPIC_API_KEY`. It is off: the free session judge (below, "Session judges") is the default.
- The Mini runs it at 09:30 London, half an hour before the US weekly at 10:00; the lock queues the second for up to 30 minutes.
- launchd: `ops/launchd/net.citizengo.parlmonitor.ie-weekly.plist`, Fridays 09:30 London. Backup: `.github/workflows/ie-weekly.yml`, cron `30 8 * * 5`, gated by `mini-check.yml` with job `IE_WEEKLY`. In winter (GMT) the GitHub slot comes an hour before the Mini, so a punctual backup can run first and the Mini then runs again; both are idempotent.
- Install after merge to main: copy the plist to `~/Library/LaunchAgents` and `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.ie-weekly.plist`. Optional heartbeat: `HC_IE_WEEKLY` in `~/runner/env`.

## Portugal weekly (9 October 2026, branch `portugal`)

| Job | Mini (launchd, London time) | GitHub backup (UTC) | Gate |
|---|---|---|---|
| `pt-weekly` | Saturdays 15:00 (`ops/launchd/net.citizengo.parlmonitor.pt-weekly.plist`) | Saturdays 16:00, retry 19:00 (`.github/workflows/pt-weekly.yml`) | `MINI_LAST_PT_WEEKLY`, grace 320 minutes |

- **One script, two callers:** `jobs/pt-weekly.sh` runs `tools/pt_rollcalls.py`, then publishes the raw archive and the store itself (`raw_state.py --push`, `db_state.py --push`), as `tools/mini_run.sh` requires. It needs the store, so it carries no `no-store` line.
- **Heartbeat name:** the script sets `GITHUB_WORKFLOW` to "Portugal weekly" on the Mini, so the coverage watch sees its runs.
- **Why 320 minutes of grace:** the Mini runs once and must cover both GitHub slots. 15:00 London is 14:00 UTC in summer, five hours before the 19:00 retry.
- **Exit codes:** the collector exits 3 when it stored what it could and recorded gaps; the script publishes and exits 0. Exit 1 (no initiatives read) publishes nothing.
- **Install on the Mini** (after the branch is merged to main): `cp ops/launchd/net.citizengo.parlmonitor.pt-weekly.plist ~/Library/LaunchAgents/` then `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.pt-weekly.plist`.
- **Source:** www.parlamento.pt and app.parlamento.pt answered the laptop on 9 October 2026; each run downloads about 98 MB (the initiatives file is 97 MB, about 80 seconds).

## Slovakia weekly (9 October 2026, branch `slovakia`)

docs/mac-mini-runner.md (the migration list for the launchd runner) is not on this branch, so the new job is recorded here; move this entry into that list when the branches meet. Same pattern as `au-weekly` on the `australia` branch.

| Job | Mini (launchd, London time) | GitHub backup (UTC) | Gate |
|---|---|---|---|
| `sk-weekly` | Tuesdays 02:00 (`ops/launchd/net.citizengo.parlmonitor.sk-weekly.plist`) | Tuesdays 02:00, retry 04:00 (`.github/workflows/sk-weekly.yml`) | `MINI_LAST_SK_WEEKLY`, grace 200 minutes |

- **One script, two callers:** `jobs/sk-weekly.sh` runs `tools/sk_rollcalls.py`, then on the Mini publishes the raw archive and the store itself (`raw_state.py --push`, `db_state.py --push`), as `tools/mini_run.sh` requires. On GitHub it runs with `SK_PUBLISH=false` and the workflow publishes in its own guarded steps. It needs the store, so it carries no `no-store` line.
- **Heartbeat name:** the script sets `GITHUB_WORKFLOW` to "Slovakia weekly" when it is unset, so the Mini's runs reach the coverage watch.
- **Why 200 minutes of grace:** the Mini runs once and must cover both GitHub slots; 02:00 London is 01:00 UTC in summer.
- **Install on the Mini** (after the branch is merged to main): `cp ops/launchd/net.citizengo.parlmonitor.sk-weekly.plist ~/Library/LaunchAgents/` then `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.sk-weekly.plist`.
- **Source:** www.nrsr.sk only (its open-data JSON and its vote pages), both keyless; both answered the laptop on 9 October 2026. The vote pages took 1.7 to 96 seconds each, so the collector stops reading them at 45 minutes and resumes next week.

## Colombia weekly (9 October 2026, branch `colombia`)

docs/mac-mini-runner.md (the migration list for the launchd runner) is not on this branch, so the new job is recorded here; move this entry into that list when the branches meet.

| Job | Mini (launchd, London time) | GitHub backup (UTC) | Gate |
|---|---|---|---|
| `co-weekly` | Thursdays 09:30 (`ops/launchd/net.citizengo.parlmonitor.co-weekly.plist`) | Thursdays 09:30, retry 11:30 (`.github/workflows/co-weekly.yml`) | `MINI_LAST_CO_WEEKLY`, grace 200 minutes |

- **One script, two callers:** `jobs/co-weekly.sh` runs `tools/co_rollcalls.py`, then publishes the raw archive and the store itself (`raw_state.py --push`, `db_state.py --push`), as `tools/mini_run.sh` requires. It needs the store, so it carries no `no-store` line.
- **Heartbeat name:** the script sets `GITHUB_WORKFLOW` to "Colombia weekly" when it is unset, so the Mini's runs reach the coverage watch.
- **Why 200 minutes of grace:** the Mini runs once and must cover both GitHub slots. 09:30 London is 08:30 UTC in summer, three hours before the 11:30 retry (half an hour later than first built: Chile holds 09:00 and 11:00).
- **Exit codes:** the collector exits 3 when it stored what it could and recorded gaps; the script publishes and exits 0 so the commit step runs. Any other failure publishes nothing and exits non-zero.
- **Install on the Mini** (after the branch is merged to main, because `mini_run.sh` records the slot only for main): `cp ops/launchd/net.citizengo.parlmonitor.co-weekly.plist ~/Library/LaunchAgents/` then `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.co-weekly.plist`.
- **Sources:** www.camara.gov.co, leyes.senado.gov.co and www.datos.gov.co all answered the laptop on 9 October 2026 with the honest UA. Whether the Mini's network fares differently has not been tried.

## Hungary weekly, phase 0 (10 October 2026, branch `hu-gazette`)

The Magyar Közlöny (Hungary's official gazette) and the Hungarian edition (HU6, docs/hungary-scope.md). The Országgyűlés's own site answers with a CAPTCHA, so bills and votes wait for the W-API token (HU1).

| Job | Mini (launchd, London time) | GitHub backup (UTC) | Gate |
|---|---|---|---|
| `hu-weekly` | Wednesdays 03:00 (`ops/launchd/net.citizengo.parlmonitor.hu-weekly.plist`) | Wednesdays 03:00, retry 05:00 (`.github/workflows/hu-weekly.yml`) | `MINI_LAST_HU_WEEKLY`, grace 200 minutes |

- **One script, two callers:** `jobs/hu-weekly.sh` runs `tools/hu_gazette.py` (the RSS feed, then each new issue's PDF and its contents page, one request every 2 s), then (since 20 October 2026) `tools/hu_rollcalls.py` (the Országgyűlés's W-API: members, sitting days, votes day by day with every member's position, papers and their events; one request a second; the token `HU_WAPI_TOKEN` from `~/runner/env`, never printed), `tools/amendment_text.py --cc hu` (the amendment PDFs its votes name) and `tools/country_agenda.py hu` (the sitting days), then the edition (`tools/hu_monitor.py --edition --dm`, to Chris alone, once a day), then publishes the raw archive and the store itself (`raw_state.py --push`, `db_state.py --push`). Its `# mini_run: commit editions` line makes the runner commit `editions/` too.
- **The slot:** Saturday is full; nothing else starts on a Wednesday before 05:30 UTC (the coverage watch) on GitHub, or before the 08:00 day sweep on the Mini. Wednesday morning follows the Monday and Tuesday sittings, which suits phase 1's votes too.
- **The first run is the backfill:** no stored issue, so the collector reads back to the start of the term (9 May 2026) through the front-page listing; its 30-minute budget stops it cleanly and the next run resumes. It is the scheduled job's own first run, not a dispatch.
- **Heartbeat name:** the script sets `GITHUB_WORKFLOW` to "Hungary weekly" when it is unset.
- **Exit codes:** the collector exits 3 when it stored what it could and recorded gaps (an issue whose contents could not be read); the script publishes and exits 0. Any other failure publishes nothing and exits non-zero.
- **JOB_TIMEOUT 75 minutes** (since 20 October 2026, was 45; the workflow's timeout is 75 too): the W-API step drains the term's backlog over its first runs. A plist change takes effect only once the plist is re-installed on the Mini (`launchctl bootout gui/$(id -u)/net.citizengo.parlmonitor.hu-weekly`, copy, bootstrap).
- **Install on the Mini** (after the branch is merged to main): `bash ops/install_country_jobs.sh` (it lists `hu-weekly`), or `cp ops/launchd/net.citizengo.parlmonitor.hu-weekly.plist ~/Library/LaunchAgents/` then `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.hu-weekly.plist`.
- **Source:** magyarkozlony.hu answered the laptop on 9 and 10 October 2026 with the honest UA; its robots.txt disallows nothing. Never parlament.hu.

## Hungary: the karzat backfill, by hand, once (10 October 2026, branch `hu-karzat`)

HU7: the 43rd term's papers, recorded votes and member positions from 9 May to 28 August 2026, from karzat's open data (github.com/abognar-git/karzat, `data/derived/`, CC BY 4.0), until the W-API token (HU1). karzat stopped updating around 28 August, so this is a **manual job, not a feed**: no plist, no workflow, no schedule. After the branch is merged to main, on the Mini:

    cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh hu-karzat-backfill \
      >> ~/runner/logs/hu-karzat-backfill.log 2>&1 &

    # pin a karzat commit:          KARZAT_COMMIT=4f932a3a0513b67fc4b2adf31aa9536ae928ae16
    # reload a commit already in:   FORCE=true

- **What it does:** `jobs/hu-karzat-backfill.sh` runs `tools/hu_karzat_backfill.py` (the GitHub API for karzat's newest data commit, then four JSON files from raw.githubusercontent.com at that commit, about 4 MB, archived to `data/raw/<date>/hu-karzat_*`; never parlament.hu, never karzat's site), loads `hu_members`, `hu_papers`, `hu_divisions`, `hu_votes` and `hu_sources`, writes the one-off read for Chris, `editions/hu-karzat-backfill.md` ("since 9 May": every vote and paper on our ground, with the attribution; no DM), then publishes the raw archive and the store. `# mini_run: commit editions` commits the summary.
- **Seconds, not minutes:** measured on the laptop, the load takes under a second once the files are fetched.
- **Rerunning is safe:** every write is an upsert on the parliament's own keys; a commit already loaded is skipped unless `FORCE=true`; a row from the House's own record (the W-API, later) is never overwritten.
- **Heartbeat name:** "Hungary karzat backfill" (`tools/coverage.py` ON_DEMAND), never the weekly's.
- **After a taxonomy or watchlist change:** the weekly's `HU_RECLASSIFY=true` re-derives karzat's rows too (`tools/hu_karzat_backfill.py --reclassify`, offline).
- **The summary again, any time:** `python3 tools/hu_karzat_backfill.py --summary` (stdout) or `--out FILE`.

## Latam monthly and the Latam alerts (10 October 2026, branch `latam`)

The Latam monitor (docs/country-decisions-2026-10-10.md, "Edition structure"): one monthly edition for the fifteen CitizenGO Latam countries, to Chris alone by DM, plus instant alerts between editions.

| Job | Mini (launchd, London time) | GitHub backup (UTC) | Gate |
|---|---|---|---|
| `latam-monthly` | the 1st of each month, 13:15 (`ops/launchd/net.citizengo.parlmonitor.latam-monthly.plist`) | the 1st, 12:15, retry 15:15 (`.github/workflows/latam-monthly.yml`) | `MINI_LAST_LATAM_MONTHLY`, grace 200 minutes |

- **What it runs:** `jobs/latam-monthly.sh`: Venezuela's news check (`tools/ve_news.py`), Nicaragua's La Gaceta check (`tools/nic_gaceta.py`), the alerts for those two, then `tools/latam_monitor.py --edition --dm` and the publish. It needs the store (it reads every Latam country's tables), so it carries no `no-store` line, and it commits `editions/` (`# mini_run: commit editions`). An edition already committed for the day is rewritten, not resent.
- **The slot:** nothing on main starts at :15, and the 1st falls on any weekday, so the slot avoids every weekly's hour (the nearest: Dominican Republic weekly, Sundays 12:00; Bolivia weekly, Sundays 12:30). Saturday is untouched except when the 1st is a Saturday, and then only at :15.
- **The alerts ride on the country jobs.** Each Latam country's weekly script (`jobs/{co,cl,pe,ec,bo,uy,gt,pa,hn,sv,do}-weekly.sh`) runs `tools/latam_alerts.py --country <cc> --send` straight after its collector, on the Mini and on GitHub alike; each workflow passes `SLACK_BOT_TOKEN` to that step. The ledger is `data/latam-alerts/<cc>.json` (one file per country, so two jobs never edit one file), committed with `data/`. The first pass for a country seeds the ledger and sends nothing. On the Mini the token comes from `~/runner/env`, as for Division watch; without it the DM is reported skipped and the run goes on.
- **No consolidated `latam-weekly`.** Each country's Mini plist and GitHub workflow stay as they are: a single plist running eleven collectors in sequence would need every workflow's gate moved to one `MINI_LAST_LATAM_WEEKLY` stamp at one time, and the collectors' slots were spread on purpose (Thursday to Sunday). Guatemala stays fortnightly on GitHub (X9).
- **Heartbeat name:** "Latam monthly", watched by tools/coverage.py (31 days, 7 of grace, as the UPR monthly) and the failure alert.
- **Install on the Mini** (after the branch is merged to main): `cp ops/launchd/net.citizengo.parlmonitor.latam-monthly.plist ~/Library/LaunchAgents/` then `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.latam-monthly.plist`.
- **Sources:** www.asambleanacional.gob.ve (robots.txt allows all) and www.lagaceta.gob.ni (robots.txt 404, nothing disallowed; the issue PDF is embedded in each issue page) both answered the laptop on 9 October 2026 with the honest UA.

## Devolved watch and devolved member records (9 October 2026, branch `devolved-intel`)

Christopher: parity for Scotland, Wales and Northern Ireland.

**The devolved watch** (`jobs/devolved-watch.sh` -> `tools/devolved_brief.py`) is the Westminster division watch's sibling: for each NEW division on our ground at Holyrood, the Senedd or the Assembly it writes `data/briefs/<nation>-division-<id>.md` and sends one DM per run to Christopher alone (U05LJP0BT61, fixed in the tool): the question, result, tally, party split (and the designation split in NI), what matched, the link and the 5CA reading status (the signed direction per lobby, or "awaiting sign-off"). No verdicts. It speaks once per division and looks back seven days, so late publication is caught by the next slot. It touches no store (`# mini_run: no-store`); the runner commits `data/briefs` and `data/raw.json`.

- **Slots, London time:** 20:30 Mon-Thu (after Holyrood's Decision Time results, published 17:08-19:00 on 17 of 27 measured sitting days; the Senedd votes Tue/Wed evening, the Assembly divides Mon/Tue) and 12:45 Tue-Fri (Holyrood's next-morning batch, 09:10-12:22 on 7 of 27 days). At least an hour from every Westminster division watch slot on the runner lock (19:00 and 22:00 Mon-Thu; 14:00, 16:00, 18:00 Fri). GitHub's backup: `.github/workflows/devolved-watch.yml`, crons 19:30 UTC Mon-Thu and 11:45 UTC Tue, Thu and Fri (Wednesday midday is the Provinces weekly's window on GitHub), gated by `mini-check` with `MINI_LAST_DEVOLVED_WATCH`.
- **Needs** `SLACK_BOT_TOKEN` in `~/runner/env` (already there for Division watch). A run fetches Holyrood's 2026 votes (~2MB) and, when there is a division to classify, the motions dump (110MB, about 40 seconds); the Senedd index and vote XMLs; parlparse (27MB) only when a Senedd division is to be briefed; the Assembly's division list, results, member votes and Hansard.
- **First run:** it briefs anything on our ground from the last seven days once. To see what it would say first, without a DM:
  `cd ~/runner/parl-monitor && python3 tools/devolved_brief.py --no-dm --out /tmp/devolved-briefs`

Install, after `git pull` in `~/runner/parl-monitor`:
```
cp ~/runner/parl-monitor/ops/launchd/net.citizengo.parlmonitor.devolved-watch.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.devolved-watch.plist
```
A first test by hand: `RUNNER_REF=main bash ~/runner/parl-monitor/tools/mini_run.sh devolved-watch` (this sends the DM for anything new). One nation, or a longer look back: `DEVOLVED_NATION=ni DEVOLVED_SINCE=2026-09-28 bash ~/runner/parl-monitor/tools/mini_run.sh devolved-watch`.

**Member records** need no install: the Holyrood, Senedd and Assembly weeklies (`jobs/{sp,sd,ni}-weekly.sh`) rebuild `sp-votes.html`, `sd-votes.html` and `ni-votes.html` (the shared vote-page template, `src/uk_vote_pages.py`, through `tools/make_country_votes.py --country sp|sd|ni`) after the 5CA sheets, and the runner commits them (`# mini_run: commit partner_site/<cc>-votes.html`). The old `msp-votes.html`, `ms-votes.html` and `mla-votes.html` were removed on 23 October 2026 (Chris, "Remove the partner vote trackers. The old pages should fall away."): not built, not committed, not redirected (they 404). The Monday publish deploys them as before.

## Weekly country editions (10 October 2026, branch `editions-core`)

The own-edition countries (docs/country-decisions-2026-10-10.md, "Edition structure") each get a weekly edition, to Chris alone by DM, archived to `editions/<cc>-monitor-<date>.md`. One framework renders them all (`src/country_edition.py`; adapters in `src/editions/<cc>.py`; entry points `tools/<cc>_monitor.py`). First batch: Austria, the Netherlands (votes only, NL3), Belgium and Poland. Second batch (branch `editions-it-ch-fr-pt`): Italy, Switzerland, France and Portugal, in `jobs/{it,ch,fr,pt}-weekly.sh` the same way. Austria's weekly also reads seven of the nine Landtage before its edition (`tools/at_landtage.py`, AT6, 12 October 2026: a step of `jobs/at-weekly.sh`, at most five minutes, never fatal; nothing to install; `docs/austria-regions-scope.md`).

- **No new plists or workflows.** The edition is the last step of each country's existing weekly (`jobs/{at,nl,be,pl}-weekly.sh`), after the collector and before the publish, so it runs wherever the weekly runs: the Mini first, GitHub as the backup. A collector that failed outright (not exit 3, gaps) skips the edition.
- **Committed and spoken once a day**, as the US weekly: each script carries `# mini_run: commit editions`, each workflow commits `data/ editions/`, and an edition already committed for today is rewritten without resending the DM.
- **The DM** goes to Chris alone: the scripts default `SLACK_DM_USER_ID` to U05LJP0BT61 and the code forces it whatever the secrets say. On the Mini the token comes from `~/runner/env` (`SLACK_BOT_TOKEN`, already there); the workflows pass the secret. Without a token the DM is reported skipped and the run goes on.
- **Noise:** `config/edition-noise-<cc>.yaml` and `config/edition-mute-<cc>.yaml` (src/noise.py, the Latam filters generalised; no model, X16).

## Chamber step: debates, speeches and questions (10 October 2026, branch `parity-debates`)

What was said and asked in the chamber, for the new country editions (parity layer 5; `src/chamber_store.py`, one collector per country, `tools/<cc>_chamber.py`). Built for the Netherlands, Switzerland, Austria, France, Belgium (speeches) and the Netherlands, Poland, France, Portugal, Brazil (questions).

- **No new plists, jobs or workflows.** Each is a step of its country's existing weekly (`jobs/{nl,ch,at,fr,be,pl,pt,br}-weekly.sh`), between the collector and the edition, through `bash tools/chamber_step.sh <cc> "$SECONDS"`, so nothing needs installing: the Mini picks it up on its next `git pull`.
- **Time-boxed to the hour.** The step gets what is left of the job's `JOB_TIMEOUT` (3600 on the Mini; Poland's is 4500) after 25 minutes for the publish and the later steps, at most ten (`tools/collector_budget.sh`); a minute or less left, it says so and skips, and the next run's three-week lookback reads what it missed.
- **Never fatal, never on GitHub.** A failure is a `[gap]` line (and a row in `gaps`); the store, the edition and the publish go on. On GitHub (`GITHUB_ACTIONS=true`, the backup) the step is skipped: the backups' timeouts are 30 to 60 minutes and the Mini catches up.
- **First run reads from 1 September 2026**, so the tables are not empty when tools/coverage.py starts watching them (`<CC> chamber` step heartbeats, AWAITING_FIRST_RUN until then). Austria's first run takes two or three weeklies to drain (one request per speech).
- **Reclassify:** each `<CC>_RECLASSIFY=true` run also runs `tools/<cc>_chamber.py --reclassify`.
- **By hand on the Mini** (one writer at a time; never while a weekly runs): `cd ~/runner/parl-monitor && python3 tools/nl_chamber.py --since 2026-09-01`.

**Remaining speech coverage (11 October 2026, branch `gaps-speeches`).** Speeches for Croatia, Slovakia, Poland and Brazil on the same layer. Still no new plists, jobs or workflows:

- **Croatia and Slovakia** gain the step: `bash tools/chamber_step.sh hr|sk "$SECONDS"` right after the collector in `jobs/hr-weekly.sh` and `jobs/sk-weekly.sh`, before the edition. Each collector's budget now also keeps back the step's time (`HR_CHAMBER_SECONDS`, `SK_CHAMBER_SECONDS`, 300 each by default). In Croatia the step runs before the party history (`tools/hr_party_history.py`) and hands it every transcript it reads, so nothing is fetched twice. `HR_RECLASSIFY` / `SK_RECLASSIFY` also re-derive the speeches.
- **Poland and Brazil**: speeches are a second feed of the existing step (`tools/pl_chamber.py`, `tools/br_chamber.py`), after the questions. Poland's is one request per statement (about 290 a sitting day): it drains newest day first and resumes where it stopped (each statement read is remembered). Brazil's is one list for the window plus one page per speech whose Câmara summary is on our ground (a few dozen a sitting week).
- **First runs**: Croatia's and Slovakia's read from 1 September 2026 (new heartbeats `HR chamber`, `SK chamber`); Poland's and Brazil's speeches read the three-week lookback, and `pl_speeches` / `br_speeches` are excused while empty until 8 and 30 November (tools/coverage.py AWAITING_STEP_UNTIL).
- **By hand on the Mini** (one writer at a time): `python3 tools/pl_chamber.py --only speeches --since 2026-09-01` drains September's Polish sittings (about 3,000 statements, under an hour).
- No live read for any of the four: none is a measured same-day source (src/country_live.py NOT_QUALIFYING says why per country).

## Week ahead for the country editions (10 October 2026, branch `parity-week-ahead`)

Handover item 4. `tools/country_agenda.py <cc>` reads a country's agenda into the shared `country_agenda` table (src/agenda.py; one source module per country in `src/agendas/`), matches each point to the store's bills by number and flags watched and tier-1 points; the edition's "Week ahead" section shows the next fortnight and its Coverage line says how far the agenda reaches and when the next sitting is.

- **A step, not a job.** It runs inside `jobs/{nl,pl,ch,br,it,fr,at,es,ar}-weekly.sh`, after the collector and before the edition, so it needs no plist, no workflow and no slot: nothing to install beyond the usual `git pull`. Its failure is a `[gap]` line; it never stops the publish or the edition. It adds well under a minute to each weekly (NL one OData page, PL one call, CH two, BR up to 80 pautas at a second each, IT two pages, FR one 8 MB zip, AT the Termine list and up to 40 agendas, ES and AR three or four week pages).
- **Sources:** NL Tweede Kamer OData (Activiteit, Agendapunt); PL Sejm API proceedings (planned sittings included); CH Parliament Webservices (Meeting, Subject: empty between sessions); BR Câmara eventos and pauta, Senado plenary agenda; IT the Camera's Assembly calendar (the Senate refuses us); FR the AN's Agenda.json.zip (archived, as FR3); AT Termine and Tagesordnungen (robots.txt checked per document); ES the Congreso's weekly agenda page (dissolved until 23 December: the section fills when the XVI sits); AR the Senate's agenda of activities (cultural events left out; not the Diputados agenda on www.hcdn.gob.ar).
- **A failed read keeps the last good one**: the edition shows it with its date in the Coverage line, and the gap is in the gaps table as `<cc>-agenda`. The Sejm API did not answer the laptop at times on 10 October (40 s timeouts); with the client's retries the PL step can take a few minutes before it gives up.
- **By hand:** `python3 tools/country_agenda.py pl --db /tmp/x.db` reads into a scratch store; never run it on the runner's store while a weekly is publishing.
- **11 October 2026 (branch `gaps-week-ahead`): BE, PT and SK join, PL adds committees, ES reads the plenary PDF.** The same step now also runs in `jobs/{be,pt,sk}-weekly.sh` (still no plist, workflow or slot). BE reads the Chamber's eMeeting XML (`/agenda/api/meetings/...`: a calendar per ISO week, then each meeting's agenda.xml; robots.txt asks for a 5-second crawl delay, so about 30 to 60 meetings take three to five minutes; a 404 week is simply not convened yet). PT reads the Agenda Parlamentar's calendar JSON (three sections, three calls, seconds). SK reads the open data's Meetings and the programme of each convened sitting (one or two calls; empty between sittings). PL adds one call a day of the window for committee sittings plus one for committee names (22 calls). ES reads the plenary's order of the day PDF linked from the weekly page (pypdf, already on the Mini) and splits it into its numbered items.
- **Not built:** Mexico (the Chamber's hosts refuse UK addresses, so it could not be probed from here; and the Gaceta prints the orden del día on the morning of the sitting, so it is never a week ahead; a GitHub-side reader is left to a later decision); committee agendas in CH (committee meetings are confidential; each committee publishes only a planning PDF of dates). NL, FR, AT and BR already carried committee meetings (NL Activiteit, FR commission meetings in Agenda.json.zip, AT Ausschuss Tagesordnungen when published, BR Câmara committee pautas).

## Petitions and consultations for the country editions (11 October 2026, branch `ukp-petitions-consult`)

`tools/country_petitions.py <cc>` reads a country's petitions, citizens' initiatives and government consultations into the shared `country_petitions` table (src/petitions.py; one source module per country in `src/petition_sources/`), classifies them with the country's taxonomies, snapshots signature counts, and the edition's "Petitions and consultations" section shows the new ones on our ground, thresholds crossed and deadlines.

- **A step, not a job.** It runs inside `jobs/{fr,at,ch,it,pt,pl,be,nl,br,ar,co}-weekly.sh`, after the collector and before the edition (Colombia's rows go to the monthly Latam edition), so there is no plist, workflow or slot to add: nothing to install beyond the usual `git pull`. Its failure is a `[gap]` line (`<cc>-petitions-<source>` in the gaps table) and never stops the publish or the edition. Each `<CC>_RECLASSIFY=true` run also runs `--reclassify`.
- **Time:** seconds for most (one to three requests). France reads 21 listing pages and up to 60 item pages a run (a few minutes on the first runs, while the Sénat's 89 and the AN's matching petitions are read). Brazil's e-Cidadania pages take 20 seconds to several minutes each (measured 11 October): each listing stops paging after 10 minutes, and item pages stop at 15 a run (`--detail-limit 15`) or once the country's step is 10 minutes old (`DETAIL_SECONDS`, every country), so the Brazilian step is bounded at about half an hour and the rest is read next week.
- **The first run is the baseline**: everything already open is stored but not shown as new; only items opened in the edition's window are. From the second run, new items, thresholds crossed and 10,000-signature weeks appear.
- **Campaign view:** `python3 tools/country_petitions.py it at --report` prints every open item on our ground, nearest a threshold first, offline (read-only).
- **By hand:** `python3 tools/country_petitions.py fr --db /tmp/x.db` into a scratch store; never on the runner's store while a weekly is publishing.

## Member profiles in the country weeklies (10 October 2026, branch `parity-profiles`)

Handover item 3: one Markdown profile per member with a record on our ground, for the 23 countries with a member list (`profiles/<cc>/`, an `index.md` per country), from `src/member_profiles.py` through `tools/member_profiles.py <cc>`.

- **No new plists, workflows or cron slots.** It is a step of each country's existing weekly (`jobs/<cc>-weekly.sh`; Mexico's `jobs/mx-collect.sh` on GitHub), after the collector and before the publish, only when the collector stored something (exit 0 or 3). It reads the store and takes seconds; a failure is a `[gap] member-profiles` line and never costs the store.
- **Committed with the store:** each script's `# mini_run: commit` line now names `profiles` (beside `editions` where the country has one), and each workflow's commit step adds `profiles/`. The directory is rewritten whole: a member who no longer has a record loses their file. Nothing is posted or DMed.
- **Croatia** first reads plenary transcripts for party history (`tools/hr_party_history.py`, X6): edoc.sabor.hr, one request a second, newest first, ten minutes a run (`HR_TRANSCRIPT_SECONDS`); the 11th Sabor's ~950 transcripts drain over the first few weeks, then a run reads the week's new ones.
- **Chile** first asks the BCN for senators' party history (`tools/cl_senate_parties.py`, one SPARQL request to datos.bcn.cl, which asks for a 10-second crawl delay).
- Nothing to install on the Mini beyond the usual `git pull` of the runner clone.

## Member intelligence in seven country weeklies (11 October 2026, branch `ukp-member-intel`)

Committees, cross-party groups and registers of interests (`tools/member_intel.py <cc>`, `src/member_intel.py`) for BR, NL, CH, PL, FR, IT and AT, into the store's `mi_groups`, `mi_interests` and `mi_runs`; the profiles step that follows shows them (handover section 3b).

- **No new plists, workflows or cron slots.** A step of `jobs/<cc>-weekly.sh` for those seven, just before the member profiles, only when the collector stored something (exit 0 or 3). A failure is a `[gap] member-intel` line; last week's rows stand and the store is still published.
- **Cost per run:** PL one request; AT two; IT one SPARQL query; FR the 5 MB AMO10 zip; CH about four OData pages; NL about a dozen OData pages; BR one 7.7 MB bulk file, four pages of fronts, then the members of the 8 fronts on our ground and an eighth of the other 312 (about 50 requests at 3 s, under three minutes). `python3 tools/member_intel.py br --full` reads every front at once (about 15 minutes) and is never needed in the weekly.
- **Coverage:** `mi_runs.last_seen` is watched (`tools/coverage.py`, cadence 7, grace 4); the log line `member-intel <cc>:` says what each source gave.
- Nothing to install beyond the usual `git pull` of the runner clone.

## Attendance in five country weeklies (11 October 2026, branch `ukp2-attendance`)

Who attended the committee and plenary sittings (`tools/country_attendance.py <cc>`, `src/attendance.py`) for BR, FR, CL, NL and CO, into the store's `att_sittings`, `att_marks`, `att_referrals` and `att_runs`; the profiles step that follows shows it, and the debate packs show who attended the committee handling the bill (handover section 3c). Plenary vote participation for IT, CH, PL, ES, AR, PE, DO and HU is derived from the stored votes at render time: no step, no fetch.

- **No new plists, workflows or cron slots.** A step of `jobs/<cc>-weekly.sh` for those five, after member intelligence and just before the member profiles, only when the collector stored something (exit 0 or 3). A failure is a `[gap] attendance` line; last week's rows stand and the store is still published.
- **Cost per run (measured 11 October 2026 from the laptop):** BR about 75 s (the 9 MB presence CSV, not archived because the year's file is republished whole each night; the event and organ files; one tramitações request for each of the 38 bills on our ground); FR the 8.4 MB Agenda zip, a few seconds; NL two OData pages; CO nothing fetched (copied from `co_attendance`); CL about 5 minutes on the first run (98 plenary sessions of 2026 at one request each), then only the week's new sessions plus the committee list and one request per committee.
- **Backfill (optional, by hand on the Mini, outside the overnight window):** `python3 tools/country_attendance.py br cl --years 2025 2026` reads the previous year as well. Not needed for the profiles; it lengthens the period the counts cover.
- **Coverage:** `att_runs.last_seen` is watched (`tools/coverage.py`, cadence 7, grace 4); the log line `attendance <cc>:` says what each source gave.

## Portugal's plenary attendance in the Portugal weekly (11 October 2026, branch `pt-attendance`)

The Assembleia's roll for every plenary sitting of the XVII legislature (`tools/country_attendance.py pt`, `src/attendance.py` `fetch_pt`), into the same `att_sittings` / `att_marks` / `att_runs`, so the PT profiles show "Plenary: present at N of M sitting(s)" and the PT debate packs show each named speaker's and member to watch's plenary presence.

- **No new plist, workflow or cron slot.** A step of `jobs/pt-weekly.sh` after the length of service and before the member profiles, when the collector stored something, not on a backfill run (`PT_LEGISLATURE` set). A failure is a `[gap] attendance: pt` line; last week's rows stand.
- **Cost per run (measured 11 October 2026 from the laptop):** the index page (400 KB, about 2 s), a postback per further index page only while sittings are missing, then one roll page per sitting (about 800 KB of HTML, about 66 KB gzipped in the raw archive, under 2 s each): 40 rolls took 69 s. Capped at 40 rolls a run (`PT_MAX_SITTINGS`) and `--budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")"`.
- **Backfill:** automatic. The first three weekly runs read the XVII's 119 sittings 40 at a time (newest first); after that, the week's new sittings and the last three weeks again (a Falta is often justified after the sitting). By hand, outside the overnight window, all at once: `python3 tools/country_attendance.py pt --max-sittings 200`.
- **Coverage:** the shared `att_runs.last_seen` watch; the run's note reads "XVII legislature, N of M listed sittings stored", and the log prints how many deputies matched `pt_members` and the member service.

## Length of service in eighteen country weeklies (11 October 2026, branch `ukp2-service`)

Every period each member has sat and their dated groups (`tools/member_service.py <cc>`, `src/member_service.py`), into the store's `ms_periods`, `ms_party` and `ms_runs`; the profiles and the vote pages read them (handover section 3c).

- **No new plists, workflows or cron slots.** A step of `jobs/<cc>-weekly.sh` (Mexico's `jobs/mx-collect.sh`) for CH, NL, FR, AT, PT, IT, ES, PL, BR, SK, HR, BE, CL, HU, AR, PE, DO and MX, just before the member profiles, only when the collector stored something (exit 0 or 3). A failure is a `[gap] member-service` line; last run's rows stand and the store is still published.
- **Cadence:** the tool reads a source only when it is due (`STALE_DAYS`): weekly for CH and NL (a few requests) and the six store-only countries (CL, HU, AR, PE, DO, MX: no fetch); every four weeks for FR (AMO30, 13 MB), PT (17 files), IT (19 SPARQL queries), ES (17 files), PL (8 terms), SK (9 terms), HR (about 20 pages), BE (9 pages at the Chamber's 5-second crawl delay), AT (one biography a member, about 243 at a second each) and BR (one request a member, about 600; a 25-minute budget). AT and BR read the longest-unread members first; members not reached keep their last rows, and a run cut short is due again the next week. `--force` reads now.
- **Coverage:** `ms_runs.last_seen` is watched (`tools/coverage.py`, cadence 7, grace 4); the log line `member-service <cc>:` says what each source gave, or that it was not due.
- Nothing to install beyond the usual `git pull` of the runner clone.

## Canada committee evidence in the Canada weekly (12 October 2026, branch `ca-committee-evidence`)

- `tools/ca_committees.py --session 45-1` is a step of `jobs/ca-weekly.sh` (Tuesdays 11:00 London, `JOB_TIMEOUT` 7200), after Senate debates and before the courts. No new job and nothing to install: the plist is unchanged.
- Its budget on the Mini is `tools/collector_budget.sh 1200 "$SECONDS" 2700` (the third argument was 1200 until the Senate committee and report steps joined after it, 12 October 2026): at most 20 minutes, less if the steps before it overran, keeping the later steps' 45 minutes and the publish. GitHub's backup keeps the fixed 1,200 s.
- robots.txt is asked at run time (`src/robots_guard.guard`, feed `ca-committees`); a refusal or an unloadable list is a `[gap]` and a gaps row, and the steps after it still run.
- The edition's "Committees: witnesses on our ground" section reads `ca_testimony` and `ca_committee_meetings`; the DM goes to Chris alone, as before.

## Canada Senate committees and committee reports in the Canada weekly (12 October 2026, branch `ca-senate-committees`)

- Two steps of `jobs/ca-weekly.sh` after the House committees and before the courts: `tools/ca_senate_committees.py --session 45-1` (Senate committee transcripts: SOCI, LCJC, RIDR in full, SECD by study title) and `tools/ca_committee_reports.py --session 45-1` (House key nine and Senate three, recommendations and government responses). No new job and nothing to install: the plist is unchanged; `git pull` of the runner clone is enough.
- Budgets on the Mini: `collector_budget.sh 900 "$SECONDS" 1800` (Senate committees, at most 15 minutes) and `collector_budget.sh 600 "$SECONDS" 1200` (reports, at most 10); the House committees' later-steps allowance went from 1200 to 2700 so the three share the hour before the judge and the publish. GitHub's backup keeps fixed caps (900 and 600) and its job timeout rose from 90 to 120 minutes.
- The first runs are the 45-1 baseline: 40 transcripts and 60 reports a week at most, so about three weeks to catch up (LCJC 51 transcripts, SOCI 41, RIDR 21; about 100 reports across the twelve committees).
- robots.txt asked at run time (`src/robots_guard.guard`, feeds `ca-senate-committees` and `ca-committee-reports`); refusals and unloadable pages are `[gap]` lines and gaps rows, never fatal.
- The edition's "Committees: witnesses on our ground" section now names Senate committees ("Senate LCJC") and ends with "Committee reports on our ground"; the DM goes to Chris alone, as before.

## Canada on the shared country frameworks (16 October 2026, branch `ca-gaps`)

- A reader adapter, `src/editions/ca.py`, gives the shared frameworks Canada's House and Senate divisions (caucus at the vote) and bills from the Canada weekly's store; the Canada federal edition stays `tools/ca_monitor.py` with its own DM (not in the review window). No new job, no new plist: `git pull` of the runner clone is enough.
- Three steps of `jobs/ca-weekly.sh` (and the same steps, same order, in `.github/workflows/ca-weekly.yml`), after `tools/ca_5ca.py` and before the edition: `tools/country_agenda.py ca` (the week ahead: House committee notices, the Projected Order of Business, the sitting calendar, the Senate's committee schedule and Order Paper, into `country_agenda` under cc='ca', robots.txt asked at run time), `tools/member_profiles.py ca` (`profiles/ca/`, committed: `# mini_run: commit editions profiles`) and `tools/country_vote_briefs.py --country ca --send` (one DM to Chris alone; ledger `data/vote-briefs/ca.json`, seeded silently on its first pass). Each failure is a `[gap]` line, never a lost week.
- The edition renders the week ahead in the countdown layout (This week, Further afield), additively; with no agenda read it is exactly as before.
- The daily job `vote-briefs-daily` now reads the House of Commons' division XML too (`src/vote_brief_sources.CA`: one request for the session's list, one per division it briefs) and shares the ledger with the weekly step. The Senate's votes come with the weekly.
- The vote page `partner_site/ca-votes.html` and Canada's rows in `votes-countries.html` and `bill-timelines.html` are rebuilt by `tools/make_country_votes.py` in the Sunday `editions-session-judge` job, with every other country; readings from `config/ca_stance.yaml` show only when `src/readings5ca.status` says confirmed.

## The GitHub-side step: NJ, MA, MI and Santa Catarina (13 October 2026, branch `us-github-states`)

Chris, 13 October 2026: "Add the GitHub step, skip NY", and the same day: include Brazil's Santa Catarina and Mato Grosso. These legislatures answer GitHub's US runners and not the Mini (or the laptop):

| Source | Reader | Job | Workflow input |
|---|---|---|---|
| senate.gov (since 9 October) | `tools/us_rollcalls.py` | `jobs/us-weekly.sh` | `senate_only` |
| efdsearch.senate.gov (since 25 November; Senators' financial disclosures, terms accepted in code on Chris's word) | `tools/us_senate_efd.py` | `jobs/us-weekly.sh` | `senate_only` |
| New Jersey, Massachusetts, Michigan | `tools/us_states_github.py` | `jobs/us-weekly.sh` | `states_github` |
| Santa Catarina (ALESC e-Legis) | `tools/br_states.py --sources sc` | `jobs/br-weekly.sh` | `states_github` |

Mato Grosso is not read: its report pages and filters only under `/proposicao?`, which robots.txt disallows, and its API answers 401 without OAuth credentials. New York stays on Open States.

**One store writer at a time.** One helper, `tools/github_half.sh`. At the START of the Mini's run (US weekly Friday 10:00 London; Brazil weekly Saturday 09:30 London), before anything is written, the job checks whether the hosts answer; on the Mini they do not, so it dispatches the same workflow with the half's input (US: one run carrying `senate_only` and `states_github` as needed) and waits while it holds the runner's lock, so no other Mini job writes the store. GitHub's run sits in the `parl-monitor-state` concurrency group, is let through `mini-check` as the Mini's own request (`from-mini`), pulls the store, reads the GitHub-only sources (US: Open States for NJ, MA and MI first, then the legislatures on top), publishes the raw archive and the store with `db_state.py --push` (its lineage check refuses to publish over a store it has not seen) and commits the sidecar. The wait succeeds only when that run's `pull` job ran and passed; the Mini then pulls the branch and the store again and does the rest of its week, leaving those sources out (`--exclude-states nj,ma,mi`, `--exclude-sources sc`). If GitHub cannot be reached, the week goes ahead without them and says so in a `[gap]` line.

**Schedule: no new cron.** The halves run inside the weekly slots, while the Mini waits. GitHub's own backup crons (US Friday 10:00 UTC; Brazil Saturday 09:30 and 13:30 UTC) were removed on 22 October 2026 (Actions minutes); a hand dispatch of the weekly still reads the sources inline. The laptop never dispatches any of this.

**On the Mini:** nothing to install; `git pull` of the runner clone is enough. `GH_TOKEN` comes from `gh auth token` in `tools/mini_run.sh`, as for the Senate half; nothing to add to `~/runner/env`. The US weekly's wait is about 10 to 15 minutes (store fetch, read, store publish on GitHub), inside its three hours; the Brazil weekly's likewise, inside its hour (the state-assemblies step then has less of its budget).

## Installing the country jobs (10 October 2026)

One command installs every country-edition job and the Latam monthly, after the runner clone has pulled main:

```
cd ~/runner/parl-monitor && git pull --ff-only && bash ops/install_country_jobs.sh
```

It skips jobs already loaded, so it is safe to rerun. Mexico's plist is only the clock that dispatches its GitHub run; Guatemala is installed only if `congreso.gob.gt` answers the Mini (GT1), otherwise it stays on GitHub. It also runs the approved reachability checks for Uruguay (UY1, parlamento.gub.uy) and Argentina (AR2, votaciones.hcdn.gob.ar). Log: `~/parl-chains/install-countries.log`.

## Chained jobs (13 November 2026)

Chris, "Build all": jobs that ran within an hour of each other now run back to back under one lock, one clone update and one publish. Each member is still its own `jobs/<x>.sh` and stamps its own heartbeat; inside a chain `MINI_CHAIN_DEFER=1` turns its `raw_state.py --push` / `db_state.py --push` into a stamp, and the chain publishes once at its end. A failed member does not stop the others; the chain fails after publishing. The members are listed on the chain's `# mini_run: chain` line.

| Chain | Mini (London) | Members |
|---|---|---|
| `evening-chain` | 22:00 Mon-Fri | division-watch (Mon-Thu), vote-briefs-daily, day-sweep, ie-division-watch (Tue-Thu), us-division-watch (last) |
| `overnight-watch` | 01:35 Tue-Fri, 06:15 Tue-Sat (no Saturday 01:35: hr-weekly holds the lock 01:30 to about 03:35, and the 14 November run gave up after two hours) | au-division-watch (Tue-Fri), us-division-watch |

The members keep their other slots (division-watch 19:00 and Fridays, vote-briefs-daily 06:40, day-sweep 08:00, ie-division-watch 07:50). The US and Australian watches have no plist of their own any more.

Install after the merge:

```
cd ~/runner/parl-monitor && git pull --ff-only
mkdir -p ~/runner/cache/retired-plists
for j in us-division-watch au-division-watch; do
  launchctl bootout gui/$(id -u)/net.citizengo.parlmonitor.$j
  mv ~/Library/LaunchAgents/net.citizengo.parlmonitor.$j.plist ~/runner/cache/retired-plists/
done
for j in vote-briefs-daily day-sweep division-watch ie-division-watch; do
  launchctl bootout gui/$(id -u)/net.citizengo.parlmonitor.$j
  cp ops/launchd/net.citizengo.parlmonitor.$j.plist ~/Library/LaunchAgents/
  launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.$j.plist
done
for j in evening-chain overnight-watch; do
  cp ops/launchd/net.citizengo.parlmonitor.$j.plist ~/Library/LaunchAgents/
  launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.$j.plist
done
```

## US, Ireland and Australia division watches (9 October 2026, branch `vote-briefs`)

Christopher: "start the same-day vote briefs" for the US, Ireland and Australia, in parity with the UK Division watch. Three jobs, each `# mini_run: no-store` (no store pulled or published; the raw archive is published), each speaking once per division (a brief in `data/briefs/<cc>-division-<key>.md` is never rewritten or resent), one DM per run to Christopher alone (`src/vote_brief.py` fixes the recipient). Shared code: `src/vote_brief.py`; tools: `tools/{us,ie,au}_division_brief.py`.

| Job | Mini (London, launchd) | GitHub backup (UTC, gated by `mini-check`) | Why (measured 9 October 2026) |
|---|---|---|---|
| `us-division-watch` (House) | in `evening-chain` 22:00 Mon-Fri and `overnight-watch` 01:35 Tue-Fri and 06:15 Tue-Sat (was 22:40; 01:40 and 04:40) | `40 21 * * 1-5`, `40 0,3 * * 2-6` (`US_DIVISION_WATCH`) | the last House vote of a 2026 sitting day fell 21:00-01:00 London on 45 of 72 days, 15:00-16:00 on getaway days, 02:00-04:00 on 5; the Clerk's file is up within the hour |
| US Senate half | the Mini, from the Congressional Record, after the House half (`jobs/us-division-watch.sh`) | none since 6 November 2026; the `senate` job is a hand dispatch | senate.gov refuses GitHub too since late October |
| `ie-division-watch` | in `evening-chain` 22:00 Tue-Thu (was 22:50); 07:50 Wed-Fri | `50 21 * * 2-4`, `50 6 * * 3-5` (`IE_DIVISION_WATCH`) | Wednesday deferred divisions 19:00-19:40, late nights to 23:30; the API's lag is unmeasured (no per-division stamp), so an evening and a next-morning slot |
| `au-division-watch` | in `overnight-watch` 01:35 and 06:15 Tue-Fri (was 01:20 and 06:20) | `20 0,5 * * 2-5` (`AU_DIVISION_WATCH`) | OpenAustralia posts a sitting day at 09:05 Canberra the next morning: 22:05-00:05 London by season |

- **On the Mini, `~/runner/env` needs** `SLACK_BOT_TOKEN` (already there for Division watch). `CONGRESS_API_KEY`, already there for the US weekly, lets the US watch give a same-day House amendment vote its purpose before BILLSTATUS catches up.
- **Install on the Mini** (after the branch is merged to main, because `mini_run.sh` records the slot only for main):

```
cd ~/runner/parl-monitor && git pull --ff-only
for j in us-division-watch ie-division-watch au-division-watch; do
  cp ops/launchd/net.citizengo.parlmonitor.$j.plist ~/Library/LaunchAgents/
  launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.$j.plist
done
```

- **A dry run by hand** (prints what would be briefed, sends nothing, writes into a scratch folder): `python3 tools/us_division_brief.py --since 2026-09-15 --no-dm --out /tmp/briefs --raw-dir /tmp/raw` (same flags for `ie_` and `au_`). Optional heartbeats: `HC_US_DIVISION_WATCH`, `HC_IE_DIVISION_WATCH`, `HC_AU_DIVISION_WATCH`.

## Provinces session judge (9 October 2026, branch `prov-free-judge`)

Christopher asked for free alternatives to API-paid scoring ("Do option 2, then set up option 3"). Option 3: **Claude Code on the Mini scores the provinces' pending items on the work subscription's plan allowance, not the API.** It is the default provincial judge; `PROV_JUDGE` (the paid API judge inside the Provinces weekly) stays the alternative, and off.

- **Job:** `jobs/prov-session-judge.sh` through `tools/mini_run.sh`, Wednesdays **16:15 London** (`ops/launchd/net.citizengo.parlmonitor.prov-session-judge.plist`, `JOB_TIMEOUT` 5400), after the Provinces weekly's 11:00 slot (it queues on the runner lock if the weekly is still going) and clear of the 19:00 Division watch. **Mini only:** no GitHub workflow and no `mini-check` gate, because the CLI and the subscription live here. Heartbeat "Provinces session judge" (`tools/coverage.py` ON_DEMAND, no cadence expected); a failure DMs through `mini_run.sh` as for every job.
- **Steps:** `tools/session_judge.sh tools/prov_triage.py 100 25`: up to four rounds of `prov_triage.py --queue-out` (the newest 25 pending items, noise-muted ones left out, with the provincial frame and the text the API judge would read) -> `claude -p` fills in SCORE and WHY -> `prov_triage.py --queue-in` (strict, item by item: one digit 0-3 and a why-line or refused with its reason; written to `prov_scores` exactly as API scores are, model `claude-code-session`, once ever). It stops at 100 items offered (`SESSION_JUDGE_MAX`) or when a round scores nothing, and logs `session judge: N item(s) scored this run`. Then it rewrites the week's edition with the scores (no DM; the weekly sent it), and publishes the raw archive and the store.
- **The exact command** (in a fresh temp folder holding only `queue.md`; the prompt goes on stdin):

```
claude -p --model sonnet --tools Read,Edit --allowedTools Read,Edit \
  --permission-mode acceptEdits --strict-mcp-config --no-session-persistence \
  --restricted --permission-prompts none
```

  `--tools Read,Edit` is all it has; `--restricted` confines those to the folder and ignores user and project settings; `--permission-prompts none` denies anything that would ask; `--strict-mcp-config` loads no MCP server. `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` are unset for it, so a key in `~/runner/env` can never turn it into API spend. Tried on the laptop on 9 October 2026 with two invented items (13 seconds, both scored, file parsed clean); never against the real store there.
- **If `claude` is missing, signed out, or signed in with an API key** (`claude auth status --json` must say `loggedIn` with `authMethod` `claude.ai`), or lacks `--restricted` / `--permission-prompts`: one `[gap]` line, exit clean, the store not opened or published.
- **Install on the Mini** (after the branch is merged to main):

```
claude auth status --text          # must show the work account (claude.ai), not an API key
cd ~/runner/parl-monitor && git pull --ff-only
cp ops/launchd/net.citizengo.parlmonitor.prov-session-judge.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.prov-session-judge.plist
```

  Claude Code must be installed for the user launchd runs as (`~/.local/bin/claude` is on `mini_run.sh`'s PATH) and signed in to the **work account** (`claude auth login`). Each run uses plan allowance (four short sessions of 25 items a week at most), not API spend. A first run by hand: `cd ~ && JOB_TIMEOUT=5400 ~/runner/parl-monitor/tools/mini_run.sh prov-session-judge`.
- **Backlog:** 375 provincial items were unscored on our ground on the store of 9 October 2026 once the noise filter's mutes are left out (426 before); at 100 a week the backlog clears in four weeks, newest first. Raise `SESSION_JUDGE_MAX` in the plist's environment to go faster.
- **The US, Irish and Australian judges** adopted the same queue and runner on 9 October 2026: below.

## Session judges: US, Ireland, Australia (9 October 2026, branch `free-judges-us-ie-au`)

Christopher: "Switch US, Ireland and Australia scoring to the free route". Built on the provinces pattern above: **Claude Code on the Mini scores each country's pending items on the work subscription's plan allowance, not the API, and is the default judge.** `US_JUDGE`, `IE_JUDGE` and `AU_JUDGE` (the paid API judges inside the weeklies, whose gated steps stay) are the alternative, and go off after the merge.

| Job | Mini (launchd, London time) | Cap (`SESSION_JUDGE_MAX`) | `JOB_TIMEOUT` | Heartbeat (ON_DEMAND) |
|---|---|---|---|---|
| `au-session-judge` | Fridays **03:10**, after the Australia weekly (02:00, an hour at most), before the 04:40 US division watch | 100 (4 sessions) | 5400 | "Australia session judge" |
| `ie-session-judge` | Fridays **18:30**, after the Ireland weekly (09:30) and Friday's 18:00 Division watch | 100 (4 sessions) | 5400 | "Ireland session judge" |
| `us-session-judge` | Fridays **19:30**, after the US weekly (10:00, up to three hours) and the Ireland session judge, clear of the 22:00 Day sweep | 150 (6 sessions) | 7200 | "US session judge" |

- **Each job** (`jobs/<cc>-session-judge.sh`, through `tools/mini_run.sh`; Mini only, no GitHub workflow, no `mini-check` gate): `tools/session_judge.sh tools/<cc>_triage.py <cap> 25`, i.e. rounds of `<cc>_triage.py --queue-out` (the newest 25 pending items, with that country's frame and the very text the API judge reads: US bills, roll calls with their amendment purposes, Federal Register, the Court, Record speeches and state bills; Irish bills, divisions, questions and speeches; Australian bills, divisions and speeches) -> `claude -p` (the same confined command as the provinces) -> `<cc>_triage.py --queue-in` (strict, item by item; another judge's file, by its marker line, is refused whole). Scores go through each tool's own `apply()` onto the rows (`triage_score`, `why_it_matters`), once ever; those rows have no model column, so `session_scores` notes each one as model `claude-code-session`. Then the latest edition of the last seven days is rewritten with the scores (no DM), and the raw archive and the store are published.
- **No claude, signed out, or signed in with an API key:** one `[gap]` line, a clean exit, the store not opened or published, exactly as for the provinces. `ANTHROPIC_API_KEY` is never passed to claude.
- **Why these caps** (Christopher's work plan is "5x, keep jobs lean"; 14 sessions of 25 a week, 22 with the provinces' four and the editions' four). Measured with each tool's `--dry-run` on a scratch copy of the store published on 9 October 2026: **nothing pending in any of the three**, because the paid judges scored their first backlogs that day (US 845, Ireland 52, Australia 97 items on our ground). The newer sources are not yet in the published store, so the weekly volume comes from their scope measurements: **US** some 50 to 65 items a week (5 bills, 1 to 2 executive actions, 20 to 25 Record speeches in a sitting week, about 25 state bills out of session), plus the Record's 1,083-speech backfill landing at about 100 a week for ten weeks: 150; **Ireland** about 50 a sitting week (36 questions, 13 speeches), plus a questions and debates backfill of about 3,000 that drains at some 50 a week: 100; **Australia** about 30 a sitting week, plus a 690-speech debates backfill over three runs: 100. Newest first everywhere, so each edition's week is scored before the history. Raise `SESSION_JUDGE_MAX` in a plist's `EnvironmentVariables` to drain faster.
- **Install on the Mini** (after the branch is merged to main): in the checklist loop above, or

```
claude auth status --text          # must show the work account (claude.ai), not an API key
cd ~/runner/parl-monitor && git pull --ff-only
for j in us-session-judge ie-session-judge au-session-judge; do
  cp ops/launchd/net.citizengo.parlmonitor.$j.plist ~/Library/LaunchAgents/
  launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.$j.plist
done
```

  A first run by hand: `cd ~ && JOB_TIMEOUT=7200 ~/runner/parl-monitor/tools/mini_run.sh us-session-judge` (and `ie-`, `au-`). Then switch the repo variables `US_JUDGE`, `IE_JUDGE` and `AU_JUDGE` off (Christopher, after the merge), so the weeklies stop paying.
- **`US_RESCORE`** stays with the paid path (it runs only when `US_JUDGE` is on).

## UK session judge: paid AI off for the UK weekly (16 October 2026, branch `uk-countdown-3`)

Chris, round 3 of the countdown: the Sunday pull's triage (`TRIAGE=auto` used the paid API whenever a key was set), its stance pass (`src/stance.py`) and the Monday devolved judge (`tools/devolved_triage.py`) now use the free session judge like the other editions. **The paid path runs only with `UK_PAID_JUDGE=1`** (`run_weekly.paid_judge_opted_in`); a key in `config/secrets.yaml`, `~/runner/env` or the environment is not consent to spend. Without the flag the pull leaves its items unscored, and the Monday render shows a pending tier-1 or watched item on rules alone (score 2 in memory, no why-line, never a big date).

| Job | Mini (launchd, London time) | Cap (`SESSION_JUDGE_MAX`) | `JOB_TIMEOUT` | Heartbeat (ON_DEMAND) |
|---|---|---|---|---|
| `uk-session-judge` | Sundays **12:30**, between the Sunday pull (02:00, about 40 minutes) and the Monday publish (04:00), after Bolivia (11:00), before Honduras (14:00) and the editions session judge (16:45) | 200 (8 sessions): pull items first (`UK_PULL_MAX` 120), then devolved rows (`UK_DEVOLVED_MAX` 60), then 5CA stances | 7200 | "UK session judge" |

- **Queues:** `tools/uk_pull_judge.py` (every unscored `items` row: watchlist, tier 1, tier 2, newest first; the UK frame and evidence text, a watched Bill's why-line included), `tools/devolved_triage.py --queue-out/--queue-in` (Holyrood, Senedd, NI rows in the 90-day window, divisions first), `tools/uk_stance_judge.py` (its own STANCE -2..2 / WHY queue and prompt, `SESSION_JUDGE_PROMPT`; displayable ground only, so migration-only refs, which render nowhere, are no longer scored). The Monday publish keeps two free catch-ups that start no session when nothing is pending: `uk_whatson_judge.py` (the What's On re-read) and `devolved_triage.py` (40 items).
- **Measured plan use** (one real session on 25 stance items from the store of 16 October 2026: 30 turns, 83 s, about 66k input-side tokens, almost all cached, and 15k output; $0.25 at API list price, paid by nobody). The api_spend table shows the steady state the paid judge saw: 10 to 80 pull items, 10 to 70 devolved rows and 2 to 30 displayable stance refs a week (plus 0 to 40 What's On items on Monday), so **1 to 9 sessions a week, about 65k to 600k input-side and 15k to 130k output tokens**. A backfill week (4,761 displayable stance refs in the week of 28 September) now drains at the cap, newest first, instead of costing 2.7M tokens at once.
- **Install on the Mini** (after the merge): `cp ops/launchd/net.citizengo.parlmonitor.uk-session-judge.plist ~/Library/LaunchAgents/ && launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.uk-session-judge.plist`. First run by hand: `cd ~ && JOB_TIMEOUT=7200 ~/runner/parl-monitor/tools/mini_run.sh uk-session-judge`.

## Paid AI off everywhere (16 October 2026, branch `no-paid-api`)

Chris: "ALL model scoring moves off the paid Claude API onto the free session judge." `src/paid_ai.py` holds one flag per pass; **a pass spends only when its own flag is exactly `1`**, and a key in `config/secrets.yaml`, `~/runner/env` or the environment is never consent. The two transports to the Messages API (`src/triage.py`, `src/stance.py`, the only ones in the repo) refuse outright when no flag is set, so a call site that forgot its check fails closed. No workflow carries the API key any more (GitHub's backup runs are rules-only: rows stay unscored for the Mini), and no job or plist sets a flag (`tests/test_no_paid_api.py`).

| Pass (api_spend) | Flag | Free route now |
|---|---|---|
| triage, stance, devolved-triage (UK) | `UK_PAID_JUDGE` | `uk-session-judge` (#207) |
| de-triage, de-stance, eu-triage | `DE_TRIAGE_PAID`, `DE_STANCE_PAID`, `EU_TRIAGE_PAID` | **`europe-session-judge`** (new) |
| ca-triage | `CA_TRIAGE_PAID` | `prov-session-judge` (Canada federal added after the provinces) |
| us-, ie-, au-, prov-triage | `US_`/`IE_`/`AU_`/`PROV_TRIAGE_PAID` (on top of the repository variables, still off) | their own session judges (9 October) |
| brief-narrative (`make_briefs.py`, `de_briefs.py`; never recorded in api_spend) | `BRIEF_NARRATIVE_PAID` | **`brief-narratives`** (Sundays 18:15, below); until a narrative arrives the brief says "NARRATIVE NOT DRAFTED YET" |
| speech-pick, debate-report, debate-pack, judge-rescore, stance-rescore (hand-run) | `SPEECH_PICK_PAID`, `DEBATE_REPORT_PAID`, `DEBATE_PACK_PAID`, `JUDGE_RESCORE_PAID`, `STANCE_RESCORE_PAID` | none built; the tool says so and sends nothing |

| Job | Mini (launchd, London time) | Cap | `JOB_TIMEOUT` | Heartbeat (ON_DEMAND) |
|---|---|---|---|---|
| `europe-session-judge` | Mondays **14:30**, after the EU weekly (Sat 11:00) and the Germany weekly (Sun 20:00), clear of the Monday publish, the un-weekday 08:30 slot and the 19:00 watches | 200: German judge first (`DE_TRIAGE_MAX` 100, 25 a session), EU judge (`EU_TRIAGE_MAX` 60), German stances (`DE_STANCE_MAX` 60, 20 a session); then the latest DE and EU editions are rewritten in place (no DM) | 7200 | "Europe session judge" |
| `prov-session-judge` (changed) | Wednesdays 16:15, as before | provinces 100, then Canada federal `CA_SESSION_MAX` 60; the latest federal edition is rewritten too | 7200 (was 5400) | "Provinces session judge" |

- **Queues:** `tools/de_triage.py`, `tools/eu_triage.py`, `tools/ca_triage.py` (both Canadian frames in one header) take `--queue-out PATH --limit N` / `--queue-in PATH` in `src/session_queue.py`'s format under their own marker; `tools/de_stance.py` writes a STANCE/WHY queue read by `tools/uk_stance_judge.read_queue` with its own marker. German session verdicts are banked for the German judge evaluation (mode `session`). The EU judge no longer stub-scores when there is no key: rows wait for the session judge, as scores are written once ever.
- **Plan use, steady state** (api_spend and judge_verdicts, Sept to Oct 2026, backfill weeks left out; one 25-item session measured at about 66k input-side tokens, nearly all cached, and 15k output): German judge 30 to 120 rows a week (2 to 5 sessions), EU judge 20 to 60 (1 to 3), German stances 3 to 20 (0 to 1), Canada federal 30 to 50 (2). **About 5 to 11 extra sessions a week, roughly 0.3M to 0.7M input-side and 75k to 165k output tokens**; at the caps, 12 sessions. The German and EU backlogs were empty on 16 October; Canada had 7 rows.
- **Backfills drain at the cap.** The German speeches backfill to 2020 (8,422 stances in a fortnight, 8.5M API input tokens) would take some 140 weeks at 60 a week: for another of that size raise `DE_STANCE_MAX` for a few runs or start extra runs by hand. The existing session judges' own backlogs (16 October: US 888, Ireland 3,163, Australia 668, provinces 329) drain at their caps' surplus over the weekly intake.
- **Install on the Mini** (after the merge, with nothing running): `cp ops/launchd/net.citizengo.parlmonitor.{europe,prov}-session-judge.plist ~/Library/LaunchAgents/`, then `launchctl bootout` (prov only) and `launchctl bootstrap gui/$(id -u)` each.

## Vote briefs for the new countries (10 October 2026, branch `parity-vote-briefs`)

Handover item 1 (docs/country-parity-handover.md): same-day vote briefs, the UK division watch's rules, for the twenty new countries with member votes. Shared code `src/country_vote_brief.py`, daily readers `src/vote_brief_sources.py`, tool `tools/country_vote_briefs.py`. Watched and tier-1 votes only (the edition's own reader and noise rules; a tier-1 vote the session judge read needs 2 or 3), one brief per bill per day in `data/briefs/<cc>-votes-<date>-<key>.md` naming every member who voted against their group's majority (X6 countries name nobody; X5 countries say the positions are derived), ONE DM per run to Chris alone, de-duplicated in `data/vote-briefs/<cc>.json` (the first pass per country seeds silently).

- **After each weekly collection (no new job):** a step in `jobs/<cc>-weekly.sh` for Italy, Switzerland, France, the Netherlands, Belgium, Poland, Croatia, Slovakia, Spain, Brazil, Argentina (Senate), Austria and Portugal (X5, derived), Chile, Peru, Ecuador, the Dominican Republic, El Salvador and Guatemala (GitHub, fortnightly), and `jobs/mx-collect.sh` for Mexico (GitHub, fortnightly): `python3 tools/country_vote_briefs.py --country <cc> --send`, over 14 days, after the collector, never stopping the run. In the Latam jobs it runs before `latam_alerts.py`, which no longer alerts a vote the brief has sent. Poland's step also writes `data/vote-briefs/pl-parents.json` (the processes on our ground and their prints) for the daily reader.
- **Daily, one job:** `jobs/vote-briefs-daily.sh` (`# mini_run: no-store`), **21:40 London Mon-Fri and 06:40 Tue-Sat** (`ops/launchd/net.citizengo.parlmonitor.vote-briefs-daily.plist`, `JOB_TIMEOUT` 1200), clear of every other slot. It reads the Netherlands (Tweede Kamer OData, one request), Poland (Sejm API: index, the sittings in the window, positions for the votes to brief), Switzerland (Nationalrat OData during a session), Brazil (Câmara API v2 and Senado) and Italy (Senate SPARQL, Openpolis) for the last three days into a throwaway store in a temporary folder, briefs, and publishes the raw archive. A reader that fails is a `[gap]` line. **Mini only:** no GitHub workflow (each weekly step is the backstop); heartbeat "Daily vote briefs" (`tools/coverage.py` ON_DEMAND). France is not daily: the Assemblée publishes only a 27 MB nightly zip, and a ranged read of its newest members is unsafe (its CDN served two builds of the file to successive range requests on 10 October).
- **Measured on 10 October 2026 from the laptop:** the daily pass took 30 seconds (the Netherlands' 6 October votes: 18 votes, 9 briefs; Poland's sitting 66: 166 votes, none watched or tier 1; no Swiss session; Brazil in its election recess). `dati.senato.it` answered **403** to the laptop, and the Sejm's print endpoints timed out (hence the store map); both readers fail cleanly. Whether the Mini reaches `dati.senato.it` is the first thing to check in the job's log.
- **Install on the Mini** (after merge): `cd ~/runner/parl-monitor && git pull --ff-only && bash ops/install_country_jobs.sh` (it now lists `vote-briefs-daily`). A dry run by hand, nothing sent or recorded: `python3 tools/country_vote_briefs.py --daily --no-seed --out /tmp/briefs --raw-dir /tmp/raw`; from the store: `python3 tools/country_vote_briefs.py --country pl --since 2026-09-01 --no-seed --out /tmp/briefs`. Samples: `docs/vote-brief-samples/`.

## Daily sweep of new items for the new countries (11 October 2026, branch `ukp-day-sweep`)

The UK day sweep's same-day alert for what is NEW on our ground (bills, motions, questions, agenda points), not only votes. **A step of the daily vote-briefs job above, not a new job:** `jobs/vote-briefs-daily.sh` runs `tools/country_vote_briefs.py --daily --send`, which reads the votes, then the new items, into the same throwaway store and sends **ONE DM** to Chris (the vote briefs first, then the new items; nothing at all when there is nothing). Same slots (21:40 Mon-Fri, 06:40 Tue-Sat London), same lock, same `JOB_TIMEOUT` 1200; no plist, no workflow, no install step beyond the merge (the runner clone picks it up on its next pull). Shared code `src/country_day_sweep.py`, readers `src/day_sweep_sources.py`.

- **What alerts:** kinds new, question and agenda from the edition's own reader (noise rules and mute list applied) plus the reader's own items where the edition lacks the kind (the Dutch motions: the Dutch edition stays votes, speeches and questions, NL3); watched, or tier 1 with the noise rules' minimum evidence; a judged item only at 2 or 3 (the daily job pulls no store, so it judges by evidence, as the vote briefs do).
- **Never twice, never what Chris has seen:** `data/day-sweep/<cc>.json` (committed with `data/`; the first pass per country seeds silently), the country's editions of the last 21 days (`editions/<cc>-monitor-<date>.md`, samples ignored), and the run's own vote briefs (an item on a bill a qualifying vote is on is left to the brief). Every item alerted in a run is written to `data/briefs/day-sweep-<date>.md`; the DM shows at most 20.
- **Countries and cost** (measured 11 October 2026 from the laptop; the whole daily run, votes and sweep, took about 45 s): the Netherlands (new Moties, Amendementen and bills by `GestartOp`, Kamervragen, the agenda: 3 requests), Poland (the newest 150 processes, interpellations and written questions, the proceedings: 4), Switzerland (businesses submitted in the window, German and French, the sessions programme: 3-4), Brazil (the Câmara's PL, PLP, PEC and PDL presented in the window, requests for information, the pauta: 3 + a pauta per deliberative event), Italy (Senate SPARQL bills presented in the window, the Camera's calendar: 4), Austria (the item list for each chamber restricted by `DATUM_VON` to the window, the Termine and their Tagesordnungen: 3 + agendas), France (the Assemblée's Agenda.json.zip only, 8.4 MB, **once a day**, archived only on a day it alerts; bills and questions are weekly-only nightly dumps of 10.7 and 55 MB), Spain (the Congreso's two initiative files and its agenda **from 23 December 2026**; skipped before).
- **More countries (11 October 2026, branch `gaps-day-sweep`):** Belgium (the Chamber's recent-documents listing, FR then NL: 1-2), Portugal (the latest-initiatives page: 1), Croatia ("Novi akti": 1), Slovakia (the term's prints and interpellations: 2), Argentina (the Diputados register on datos.hcdn.gob.ar, never www.hcdn.gob.ar per AR4, **once a day, no retry**, and the Senate's agenda: 1 + 3), France's new dossiers (the AN's dossier list, newest first, 1 page, with the agenda once a day; questions stay weekly), and through the **Latam alerts' path** Chile (Senate tramitación: 1-2), Peru (SPLEY by presentation date: 3), Ecuador (the plenary's votes, tallies: 2), Bolivia (Diputados bill posts: 1), the Dominican Republic (SIL, newest first: 1-5), Panama (segLegis newest 20: 2), Honduras (press, files, sessions, La Gaceta: about 8) and Uruguay (pedidos de informes, **once a day**, only when the file's Last-Modified moved: 1.09 MB, about 20-30 s). Latam items use `tools/latam_alerts.py`'s rule and are de-duplicated against `data/latam-alerts/<cc>.json` both ways (what the daily run alerts is recorded there, so the weekly alert step does not resend it). Every sweep request is retried at most once. Not swept: Mexico (its hosts refuse UK connections), Colombia (no cheap dated list), El Salvador (subjects filed days late), Hungary. **Runtime:** the whole daily run measured 55 s before and about 2 minutes after from the laptop (Uruguay 22 s, Argentina 26 s and Brazil 13 s the largest); the second slot skips the once-a-day readers. `JOB_TIMEOUT` 1200 is ample. Sample: `docs/day-sweep-samples/day-sweep-2026-10-11-more-countries.md`. First Mini runs: each new country's first pass seeds silently.
- **Switches:** `DAY_SWEEP=off` in the job's environment briefs the votes only; by hand, `--no-sweep` or `--sweep-only`. A dry run, nothing sent or recorded: `python3 tools/country_vote_briefs.py --daily --sweep-only --no-seed --out /tmp/briefs --raw-dir /tmp/raw`. Samples: `docs/day-sweep-samples/`.
- **First runs on the Mini:** the first sweep pass per country seeds `data/day-sweep/<cc>.json` silently, so the first DM with new items comes on the second run. Check the log for `[gap]` lines (the Sejm API timed out on the laptop on 10 October; the Mini reads it for the weekly).
- **Parity package 4 (21 October 2026, branch `day-sweep-more`):** the sweep adds Canada (LEGISinfo's session bill list, the House's written questions asked in the window, `src/agendas/ca.py`), the US (Congress.gov's bills updated in the window, kept when introduced in it, with the weekly's own key, `CONGRESS_API_KEY`; the House floor lists, the Majority Leader's weekly schedule, the Clerk's next sitting and the Record's next Senate meeting), Ireland (the Oireachtas API's bills and questions, the detailed schedule and the Dáil order paper app), Australia (OpenAustralia's Hansard day files, a bill read a first time in its own chamber; HouseLive; once a day) and Hungary (the W-API's newest papers and their records; the token is on the Mini alone). Their editions are the older monitors', so the reader's items are the sweep's own and the editions' bill links (LEGISinfo, congress.gov, oireachtas.ie) keep an item a weekly showed from alerting. The daily vote readers add France (the Assemblée's scrutin list and pages, 30 s apart as its robots.txt asks; dossiers joined through `data/vote-briefs/fr-parents.json`), Hungary (the W-API), Croatia (the current session's agenda; sessions through `data/vote-briefs/hr-parents.json`), Belgium (the newest two plenary records), Argentina (the Senate's actas only, never `www.hcdn.gob.ar` or `datos.hcdn.gob.ar`) and Austria (the window's plenary Tagesordnungen, then the history pages of the items on our ground). Both parents files are written by each weekly's vote-brief step (`save_parents`); Hungary's weekly now has that step (`jobs/hu-weekly.sh`). Portugal stays weekly: its same-day record is a PDF per sitting whose votes carry no key the weekly's open-data record shares, so the two would brief one vote twice. Measured from the laptop on 21 October 2026: see `src/vote_brief_sources.py` and `src/day_sweep_sources.py` for each reader's cost; the whole daily run stays inside `JOB_TIMEOUT` 1200.

## Germany in the shared country frameworks (16 October 2026, branch `de-ca-gaps`)

The older German stack joins the frameworks built for the new countries, through a READER adapter (`src/editions/de.py`); the German edition itself is still `tools/de_monitor.py`'s, unchanged when the review window is off. **No new job, no new plist:** new steps in `jobs/de-weekly.sh` (and the same steps, same order, in `.github/workflows/de-weekly.yml`) and in the daily `jobs/vote-briefs-daily.sh`, which the Mini pulls each run.

- **Same-day vote briefs:** daily, the Bundestag's recorded votes from abgeordnetenwatch (its newest votes sorted by date and one request per vote dated in the window, 2.5 s apart; 2 requests on a quiet day; on 16 October the vote of that morning was already listed), and after the Sunday weekly from the store (`tools/country_vote_briefs.py --country de --send`). abgeordnetenwatch's robots.txt disallows `/api/v2/`; the daily reader uses the client under the guard for that host only, under Chris's decision of 13 October (docs/robots-runtime.md). Ledger `data/vote-briefs/de.json`, seeded silently on the first pass.
- **Daily sweep:** DIP's Vorgänge dated in the window (one paged query; 172 in the three days to 16 October, 2 pages), classified on the title with `config/taxonomy-de.yaml`; and the Bundestag's agenda (`src/agendas/de.py`): the plenary "Tagesordnung komplett kommende Woche" PDF and the committees' sittings from the Tagesordnungen RSS with their agenda PDFs, **once a day**. About 5 s from the laptop. Items already in a German edition of the last 21 days (by their DIP link) are not alerted. Ledger `data/day-sweep/de.json`.
- **Weekly steps after the vote page:** `tools/country_agenda.py de` (the shared agenda table), `tools/member_intel.py de` (every Bundestag committee's and sub-body's members from the Bundestag's own committee pages: 41 bodies, about 80 requests, 1,806 seats on 16 October, 96% matched to a store member; robots.txt asked), `tools/member_profiles.py de` (`profiles/de/`, this term's members: 635 profiles on 16 October), then the vote briefs. Each failure is a `[gap]` line. The job commits `profiles` now.
- **Nebentätigkeiten:** the Bundestag publishes them only on each member's biography page, not as data; abgeordnetenwatch has them as data (sidejobs, CC0, 4,677 for this Bundestag on 19 October 2026). Built off on 16 October; **on since 19 October 2026** at Chris's decision, under abgeordnetenwatch's written permission (`robots_guard.PERMISSIONS`, #229), 2.5 s apart (#196), five requests a week. `DE_SIDEJOBS=0` in the job's environment switches it off.
- **Review window:** `de` in `config/edition-review.yaml`, off with the default. Switched on, `tools/de_monitor.py --edition --dm` writes the draft and `reviews/de-review-<date>.md` (a unit per Vorgang, recorded vote and Drucksache) and `jobs/edition-publish.sh` sends it; the Monday Europe session judge's rewrite keeps the draft and the decisions (`tools/de_monitor.rewrite`).

## Editions session judge (10 October 2026, branch `editions-free-judge`)

Chris approved the free session judge for the fifteen country editions and the Latam monitor (docs/country-decisions-2026-10-10.md, "The free session judge"): **Claude Code on the Mini scores their pending items on the plan allowance, not the API.** The paid API judge stays off (X16).

- **Job:** `jobs/editions-session-judge.sh` through `tools/mini_run.sh`, Sundays **16:45 London** (`ops/launchd/net.citizengo.parlmonitor.editions-session-judge.plist`, `JOB_TIMEOUT` 5400): after the week's last country weekly (Honduras, Sundays 14:00; it queues on the runner lock if one is still going), clear of every other slot (the Provinces session judge is Wednesdays 16:15) and done before the German weekly at 20:00. **Mini only:** no GitHub workflow, no `mini-check` gate. Heartbeat "Editions session judge" (`tools/coverage.py` ON_DEMAND).
- **Plan usage, kept lean** (the plan is shared with Chris's other scheduled jobs): one job a week for all sixteen editions, `tools/session_judge.sh tools/edition_judge.py 100 25`: at most 100 items (`SESSION_JUDGE_MAX`), four sessions of 25, in one order across countries: watched, then tier 1, then tier 2, newest first. The same confined `claude -p` command as the provinces judge (Read and Edit only, in a temp folder holding only `queue.md`, no MCP, `ANTHROPIC_API_KEY` unset).
- **Steps:** score; `tools/edition_judge.py --rerender --dm` rewrites in place the latest edition of each country scored today (within its cadence; the Latam edition when under a week old) and sends ONE DM to Chris only if the scores changed what leads an edition already sent; `tools/latam_alerts.py --send` for every Latam country, which sends the tier-1 items held for the judge if it scored them 2 or 3; then the raw archive and the store.
- **Why rewrite and not judge before the DM:** the country weeklies fall on six different days (Slovakia Tuesday, Hungary Wednesday, the Netherlands, Chile and Colombia Thursday, most on Saturday, Poland and five Latam countries on Sunday). Judging before each DM would mean a judge run per weekly, six sessions or more a week, against a plan Chris's other jobs share. One run after them all keeps usage to four short sessions, and the DMs stay on time; the provinces judge does the same (rewrite, no re-DM). The one "scored update" DM covers the case that matters, a different lead.
- **If `claude` is missing, signed out or on an API key:** one `[gap]` line, exit clean, nothing scored or rewritten (only the store is published, for the rule-made vote meanings, below); the editions render as before and the Latam alerts stop holding once the judge has scored nothing for 14 days.
- **Install on the Mini** (after the branch is merged to main): `claude auth status --text` must show Chris's claude.ai account, then `cd ~/runner/parl-monitor && git pull --ff-only && bash ops/install_country_jobs.sh` (it installs this job with the country jobs and prints the claude sign-in state). A first run by hand: `cd ~ && JOB_TIMEOUT=5400 ~/runner/parl-monitor/tools/mini_run.sh editions-session-judge`. To see what is pending without scoring: `python3 tools/edition_judge.py`.

## Vote meanings for the new countries (11 October 2026, branch `ukp-meanings`)

What a Yes and a No actually meant, in plain English, for every watched and tier-1 vote in the new countries with recorded votes (src/vote_meanings.py, tools/vote_meanings.py; the UK's `meaning_aye`/`meaning_no` lines generalised). **No new job and no new plist**: two steps inside `editions-session-judge` (Sundays 16:45).

- **First, offline, seconds:** `tools/vote_meanings.py --rules` stores the rule line of each such vote in the store's `vote_meanings` table (from the vote's own wording, the kind of vote and the bill's English description in the watchlist or `bill_directions`).
- **Then, AFTER the editions' scores and inside the same weekly budget:** the job reads how many items the scores were offered (`session judge: ...; N offered, cap 100`) and gives what is left to `tools/session_judge.sh tools/vote_meanings.py <left> 25`, with the YES/NO prompt (`SESSION_JUDGE_PROMPT`, an additive option of session_judge.sh). So the week never goes over about 100 items in all; when the scores use them all, the meanings wait a week. The judge is offered only votes the rules cannot read and rule lines that quote a source title because no English description is on file, watched first, newest first. `UNCLEAR` is stored and not offered again.
- **If `claude` is signed out:** the rule lines are still stored and the store is published; nothing else changes.
- **A person overrides any line** in `config/vote-meanings-<cc>.yaml` (`meaning_yes`, `meaning_no`, `by`, `"on"`), as the UK does in its stance files; `python3 tools/vote_meanings.py --check` lists problems. The person's line wins everywhere at the next render.
- **Shown in:** the editions and the Latam monitor (under each watched or tier-1 vote), the same-day vote briefs and their DM, member profiles ("their vote meant"), debate packs (labelled in the pack's language, the line in English) and the 5CA readings guides. Rule lines are computed at render time too, so a vote newer than the last Sunday run still shows one.
- **By hand:** `python3 tools/vote_meanings.py` (counts by country and what waits for the judge), `--show pl` (each vote's lines).

## Why-lines for the country editions (19 October 2026, branch `country-whylines`)

The short lines the UK home and edition carry, for the fifteen countdown editions, Germany and Canada (src/country_whylines.py, tools/country_whylines.py): a one-sentence why-line on each big date and countdown row, a two-sentence summary on each key question (from the question's answer where the `pq_answers` table holds one), and a one-line "what they argued" on each speech the edition names (the 5CA card's line). In English, BBC-style plain register, from the item's own text, stored in `country_whylines` keyed `<cc>:<kind>:<key>`. **No new job and no new plist**: one step inside `editions-session-judge` (Sundays 16:45), after the scores and the vote meanings, before the rewrite.

- **Its own budget:** `tools/session_judge.sh tools/country_whylines.py ${COUNTRY_WHYLINES_MAX:-200} 20` with `country_whylines.PROMPT`. Offered in the edition's order: big dates, This week, key questions, Further afield, then speeches. A backlog waits, disclosed by `--pending`; an item whose text changes is offered again.
- **Why 200 a week (20 October 2026, branch `taxonomy-fixes-and-whylines`; it was 60).** Measured on the store published 20 October (sha 75ab9c3204e0): the editions show 155 to 233 items on any Sunday, of which 58 to 77 are new each week (Sundays 27 September to 18 October), and 198 were pending. At 60 the queue grew every week. At 200 one Sunday clears the backlog and a normal week keeps up with room for re-offers (an item whose text changed). Plan use: `session_judge.sh` stops when a round finds nothing pending, so the cap is a ceiling, not a spend: a normal week is three or four sessions of 20 (as at 60), a backlog week at most ten. Beside the other session judges' ceilings (UK 200 items, Europe 200, editions 100, US 150, Ireland 100, Australia 100, provinces 100 and Canada 60, brief narratives 6: about 1,000 items, some 45 sessions, if every queue were full at once), a normal week costs nothing over the old cap and a backlog week at most seven sessions more, each of short one- or two-sentence answers. Lower it in the plist's `EnvironmentVariables` (`COUNTRY_WHYLINES_MAX`) if the plan runs short.
- **Strict on the way back:** a line is refused (and stays pending) for the wrong number of sentences, too many words, an em dash, markdown, an American spelling, an advocacy word, first person or a CitizenGO mention, or any number of two or more digits the item's own text does not hold. `UNCLEAR` is stored and not offered again.
- **Shown in:** the countdown rows (in place of the scoring judge's why-line; still nothing on a row it scored 0 or 1, as the UK), a big date's "Why it matters" line, the key questions table, the speech lines of each edition (Germany's Parliamentarians table, Canada's debates); the country home pages (src/country_site.py) read them from the edition and the countdown rows. Absent, everything renders as before.
- **By hand:** `python3 tools/country_whylines.py --pending`, `--show --cc es`; a laptop dry run is `--queue-out q.md --db <scratch copy>` then `--queue-in q.md --db <scratch copy>`.
- **Australia (20 October 2026, branch `au-whylines`).** The Australian edition (tools/au_monitor.py on the countdown layout) is in the same queue: its countdown rows (the Federal Register's sitting days and disallowance deadlines, the state agendas) through the shared countdown, and every speech on our ground in `au_speeches` from the last 14 days (keyed `au:speech:<speech_key>`, written from the collector's excerpt, since the speech text is never stored). No key questions: the edition has none (written questions are on aph.gov.au, which refuses us; question time is offered as speeches). Shown under each speech in the edition's Debate section (*Argued:*), in the tracker's debate entries (src/editions/au.py) and on the countdown rows and big dates. Because au_monitor renders the edition, not `edition_judge --rerender`, the job rewrites Australia's latest edition (last seven days, no DM) when `tools/country_whylines.py --wrote au` says an Australian line was written today. **The 200 cap stands.** Measured on the store released 20 October (sha 0de35edac113) with Australia in the queue: 58 to 85 new items a week across all countries (Sundays 13 September to 18 October), Australia's share 0 in a non-sitting week and 21 to 63 in a sitting week (no Australian rows yet: the store holds no Australian agenda run until the first Friday weekly on the new layout). A heavy Australian sitting week on top of the heaviest other week is about 150, inside 200. The present backlog (222 pending on 20 October, 21 of them Australian, nothing written yet) takes two Sundays to clear, speeches last and the oldest ageing out after 14 days.

## Automatic vote verdicts (20 October 2026, branch `country-verdicts`)

Which lobby was with CitizenGO on every country vote on our ground, read from our settled positions (Chris: "Apply scores for me based on our settled positions. No human check needed."; src/vote_verdicts.py, tools/vote_verdicts.py, config/settled_positions.yaml). The rules are a step inside `editions-session-judge` (Sundays 16:45); the judge has run **daily in its own job since 20 October 2026** (`vote-verdicts-judge`, below).

- **The positions** are config/settled_positions.yaml: per issue area, the position lines quoted from the repo (the judges' prompts, the UK's signed verdicts), with provenance; `full` (rules and judge), `partial` (judge only, inside the quoted words) or `none` (migration). Change a position at its source first, quote it there, bump `version`.
- **First, offline, seconds:** `tools/vote_verdicts.py --rules`, after the 5CA step, stores the rule verdicts (a drafted unflagged reading; a final or reject vote on a bill with a direction on file) for the 21 country5ca countries, Canada, the US, Ireland, Australia and Germany. A signed reading always wins and is never overwritten.
- **Then the judge** (moved to the daily job below on 20 October 2026; it was a Sunday step with `VOTE_VERDICTS_MAX` 150): `tools/session_judge.sh tools/vote_verdicts.py ${VOTE_VERDICTS_DAILY_MAX:-100} 25` with `vote_verdicts.VERDICT_PROMPT`. The judge gets the vote's wording, its amendment or motion text (amendment_text), its meaning line, the bill direction as context and the positions quoted, and answers YES, NO or UNCLEAR with a confidence, the area applied and a reason. Strict on the way back (a position outside the vote's settled areas is refused). UNCLEAR is stored and not offered again under the same positions version. Backlog on store b6cae1adfaf0: about 3,900 votes, so six months at 150 a week; raise `VOTE_VERDICTS_MAX` in the plist if the plan has room.
- **Shown, always as "automatic, not signed off":** the country vote pages (verdict, with-us / against-us marks and tallies, party lines), member profiles, the new countries' 5CA (+/-1 only, [AUTOMATIC] rows), and `vote_verdicts.issue_votes(conn, cc, area)` for the staff pages.
- **The Mac Mini's suggestions everywhere (23 October 2026).** Chris: "Just go for the Mac Mini suggestions for now. I can't score hundreds, even thousands, of votes. We can always amend logic in the future." Every with-us record, vote verdict, 5CA placement and internal report gated on a signed reading now falls back to the automatic verdict (`vote_verdicts.automatic(conn, cc)`, the one shared helper); a signed reading still wins and the automatic one stays labelled ("AUTOMATIC VERDICT, NOT SIGNED OFF", WITH US* / AGAINST US*). Newly queued to the daily judge: Holyrood (`sp`), the Senedd (`sd`), the NI Assembly (`ni`), the Eerste Kamer (`nlek`) and the Swiss cantons (`chc`, roll calls only): 240 votes on store f71c0c8b0384, three days at 100 items a day, no change to the job. Westminster is read from the 5CA stance judge's lobby scores (`vote_verdicts.uk_combined`), not queued. The public partner trackers (MP, MSP, Senedd, Assembly, EU) stayed signed-only until they were removed the same day (below).
- **The partner vote trackers removed (23 October 2026).** Chris: "Remove the partner vote trackers. The old pages should fall away. Don't send me 5CA canvasses unless requested or built elsewhere." `mp-votes.html`, `msp-votes.html`, `ms-votes.html`, `mla-votes.html` (and their `docs/` copies) and the old `eu-votes.html` are gone with their builders (`tools/make_vote_tracker.py`, `make_msp_votes.py`, `make_devolved_votes.py`, `make_eu_tracker.py`) and templates; their addresses 404 (no redirects, by instruction). Every edition keeps a "How did they vote?" page on the shared template, automatic verdicts as the fallback, labelled: Westminster `uk-votes.html` (Commons and Lords from the ledger, `src/uk_vote_pages.py`), Holyrood `sp-votes.html`, the Senedd `sd-votes.html`, the Assembly `ni-votes.html`, the EU `eu-votes.html` (now built by `tools/make_country_votes.py` from its Spec). 5CA canvases: `tools/country_5ca_post.py` only rewrites canvases that already exist; a new one needs `--create`, by hand, and no job passes it.
- **By hand:** `python3 tools/vote_verdicts.py` (counts), `--show pl`, `--members pl`, `--parties pl`, `--positions`; a laptop dry run is `--queue-out q.md --db <scratch copy>` then `--queue-in q.md --db <scratch copy>`.

### Faster: daily judge, groups, more rules, batches (20 October 2026, branch `verdicts-faster`)

Chris (20 October 2026): the ~3,900 waiting votes should be judged faster. At 150 a week the backlog took six months.

| Job | When (London) | Budget | `JOB_TIMEOUT` | Heartbeat |
|---|---|---|---|---|
| `vote-verdicts-judge` (new, `ops/launchd/net.citizengo.parlmonitor.vote-verdicts-judge.plist`) | **daily 05:05**, after the 04:40 US division watch (Tue-Sat) and before the 05:30 coverage check and the 06:31 edition publish (they queue on the runner lock if it is still going) | `VOTE_VERDICTS_DAILY_MAX` 100 queue items a day, 25 to a session | 5400 | "Vote verdicts judge" |
| `vote-verdicts-apply` (new, by hand, no plist) | when a batch is ready | the whole file | as given | "Vote verdicts apply" |
| `verdict-recheck` (new 22 Dec 2026, by hand, no plist) | until `tools/verdict_recheck.py --status` shows nothing waiting | 2,000 first readings (Haiku) + 600 referee items (Opus 5.6) per run | `JOB_TIMEOUT=21600` | "Vote verdicts recheck" |
| `ca-stance-backfill` (`ops/launchd/net.citizengo.parlmonitor.ca-stance-backfill.plist`, scheduled 9 November 2026: Chris, "Score everything and sign off. This should be automated.") | **daily 23:05**, after the 22:00 day sweep and the 22:40/22:50 division watches, done before 01:40 | chunks of `CA_SB_CHUNK` (240) on `JUDGE_WORKERS` (12) sessions at once while `tools/collector_budget.sh` allows; sitting members' items first; one reading per area; signed off automatically. Since 13 November 2026 the time Canada leaves goes to the other twenty editions' stance pass (`tools/stance_pass.py`, same chunks, `STANCE_SB=0` turns it off), which had 9,393 items waiting at 100 a week | 5400 | "Canada stance backfill" |

- **The Sunday steps:** `editions-session-judge` keeps `tools/vote_verdicts.py --rules` (offline, seconds); its judge step (`VOTE_VERDICTS_MAX`) is gone, moved to the daily job, so the plan allowance is spent once, not twice. The daily job runs the rules first too.
- **Daily job** (`jobs/vote-verdicts-judge.sh`, Mini only, no GitHub workflow, no `mini-check` gate): rules, then `tools/session_judge.sh tools/vote_verdicts.py ${VOTE_VERDICTS_DAILY_MAX:-100} 25`, then the store. Claude signed out: a `[gap]`, exit 0, nothing published. 100 items a day is about 700 votes a week, so the measured backlog clears in five or six weeks; lower `VOTE_VERDICTS_DAILY_MAX` in the plist if the plan is tight.
- **Groups** (`vote_verdicts.group_pending`): votes that are the same decision in substance are one queue item, and the judge's answer applies to every member. Same country, bill, kind of vote, polarity (a Yes that adopts never shares a group with a Yes that rejects), settled areas, and near-identical texts: the same amendment text on the same article, or amendment purposes sharing at least 80% of their content words (90% across articles; author lists ignored). A vote with no text groups only with votes of the SAME full wording on the same bill (the record cannot tell them apart). At most 40 votes a group. Item ids: `cc:<division key>` for one vote, `cc:<leader key>+<others>@<hash>` for a group (the hash names its members).
- **Order:** each country's current term first (`config/legislative_terms.yaml`: the day each chamber was elected or opened; order only, never a verdict), then newer before older, then watched and tier 1. `--current-term-only` and `--since YYYY-MM-DD` narrow `--queue-out` and `--pending`.
- **More rules** (`config/bill_directions.yaml`, quoted provenance only): a bill's direction is read from the stance file's confirmed entry, then the config's `bills:` (assisted-dying and euthanasia bills, each quoting its stance file and the signed area 2 position), then the bill's own signed whole-text readings, then the stance file's draft; signed sources that disagree leave no direction. Whole-text votes, motions to reject, withdraw (sides swapped) or restore follow it, in either chamber; a signed direction is followed on a partial area too. A motion filed under a dossier (the Dutch moties) follows only a direction keyed by its own id, never the dossier's. A DRAFTED reading that contradicts a signed decision (the bill's signed direction, or a signed theme in `themes:`: children online against, religious-symbol bans with, smacking bans against) goes to the judge, not into a verdict. `On the motion to commit` is procedural.
- **Measured** on store b6cae1adfaf0 (laptop scratch copy, 20 October 2026): rule verdicts 43 before, 42 after: 12 new (11 high), 5 Spanish age-verification drafts sent to the judge (children online theme), 8 Dutch moties under the abortion bill 35737 no longer given the bill's direction (one was Van Houwelingen's "abortion only up to 18 weeks" motion, marked "Tegen with us": wrong). Judge queue 3,881 votes before, 3,859 after the rules (23 US motions to commit now procedural), **3,773 queue items after grouping** (58 groups covering 144 votes; about 3,000 of the votes have no amendment or motion text to compare, which is what limits grouping: Slovakia 765, the Netherlands' moties 691). Current term only: 2,769 votes, 2,697 items. France's 400 assisted-dying and other votes: 388 items (each scrutin is a different amendment; identical amendments are already put in one scrutin).
- **A batch** (score the whole queue elsewhere, apply it on the Mini):
  1. `python3 tools/vote_verdicts.py --db <store copy> --queue-out batch.md --all` (optionally `--current-term-only`, `--since`, `--cc fr`).
  2. Score it: fill in each item's four lines in `batch.md`, or write an answers file, one line per item:

     ```
     # vote-verdict-answers v1
     <ID> | <WITH_US> | <CONFIDENCE> | <POSITION> | <WHY>
     ```

     `ID` exactly as on the item's `### item:` line; `WITH_US` YES (the Yes lobby was with CitizenGO), NO, or UNCLEAR; `CONFIDENCE` high or medium (empty with UNCLEAR); `POSITION` the settled area number applied, one of the item's areas (empty with UNCLEAR); `WHY` one sentence, at most 400 characters, British spelling, no em dashes (it may contain `|`). The marker must be the first non-blank line; blank lines and `#` lines are skipped.
  3. Dry run on the copy: `python3 tools/vote_verdicts.py --db <store copy> --queue-in answers.txt`.
  4. On the Mini: copy the file under `~/runner/`, then `VERDICTS_FILE=~/runner/answers.txt JOB_TIMEOUT=1800 ~/runner/parl-monitor/tools/mini_run.sh vote-verdicts-apply`. It runs the rules, applies the file strictly (malformed lines, duplicates, areas outside a vote's settled areas, votes no longer pending and groups changed since the export are refused as `[gap]` lines and stay for the daily judge), and publishes the store only when something was applied. A file outside `~/runner/` is refused.
- **Install on the Mini** (after the merge): `cp ops/launchd/net.citizengo.parlmonitor.vote-verdicts-judge.plist ~/Library/LaunchAgents/ && launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.vote-verdicts-judge.plist`. First run by hand: `cd ~ && JOB_TIMEOUT=5400 ~/runner/parl-monitor/tools/mini_run.sh vote-verdicts-judge`.

## Courts, Bolivian questions, Uruguay's Diario totals and OCR (10 October 2026, branch `parity-phases-b`)

Parity work, set B (docs/country-parity-handover.md, item 6). **No new
scheduled job and no new plist**: each piece is a step inside a country
weekly that already runs on the Mini (and on its GitHub backup), after the
collector and before the alerts or the edition. Each records its own gaps in
the store and never stops its weekly.

| Weekly (existing slot) | New step | What it reads | Added time |
|---|---|---|---|
| `co-weekly` (Thu 09:30) | `tools/co_courts.py` (X8, CO4) | the Corte Constitucional's exhortations file, datos.gov.co `fbtr-7k2r`, whole | one request |
| `ec-weekly` (Sat 15:30) | `tools/ec_courts.py` (X8) | the Corte Constitucional's WordPress API: judgment summaries, bulletins, statements since 30 days before the newest held | 1-2 requests |
| `pe-weekly` (Sat 16:00) | `tools/pe_courts.py` (X8) | the Tribunal Constitucional's press notes, at its robots.txt Crawl-delay of 30 s | about 4 minutes |
| `pe-weekly` | `tools/pe_regions.py` (PE4, 12 October 2026) | the 25 regional governments' and Lima Metropolitana's council acts: one El Peruano Normas Legales POST, then 61 gob.pe pages 3 s apart; budget 300 s | about 4.5 minutes |
| `ar-weekly` | `tools/ar_regions.py` (13 October 2026) | the 24 provinces' laws through SAIJ and normas.gba, and eleven legislatures' bills (Buenos Aires Diputados, CABA, Córdoba, Entre Ríos Senate, Río Negro, Chubut, Jujuy, Corrientes Diputados; Santa Fe Diputados SIEL and Salta Senate and Diputados since 13 October 2026); about 40 requests; budget 420 s | about 4 minutes |
| `pe-weekly` | `tools/pe_ocr.py` (X7) | Tesseract over the scan-only vote records; skips without Tesseract | 0 until installed |
| `pt-weekly` (Sat 15:00) | `tools/pt_courts.py` (X8) | the Tribunal Constitucional's acórdãos: 30 s apart, at most ten read, no retries; a 429 ends it with one gap | about 6 minutes |
| `bo-weekly` (Sun 11:00) | `tools/bo_questions.py` (BO4) | written questions, Senado API and Diputados WordPress, newest three pages each | about 10 s |
| `uy-weekly` (Sun 08:00) | `tools/uy_diario.py` (UY5) | up to four new Diarios de Sesiones (PDF, pypdf), vote totals only | about 1 minute |

The Uruguay workflow now installs `pypdf==6.14.2`, as Peru's does; the
Portugal workflow's timeout is 40 minutes (was 30).
Portugal, Ecuador and Peru share Saturday afternoon (15:00, 15:30, 16:00):
Portugal's few extra minutes can push Ecuador's start back behind the
runner's lock, which queues it; nothing is lost.

**Once, by hand, after the merge and before those weeklies' next runs**, the
backlog (the editions treat what a table holds on its first day as history,
never as news, so this seeds them quietly):

    cd ~ && JOB_TIMEOUT=3600 nohup ~/runner/parl-monitor/tools/mini_run.sh latam-courts-backfill \
      >> ~/runner/logs/latam-courts-backfill.log 2>&1 &

`jobs/latam-courts-backfill.sh`: Colombia's file, Ecuador's Court since
2019, Peru's whole press-note archive (the RSS feed, 4,378 notes, 15 MB, one
request), every Bolivian question (after refreshing the members), and the L
legislature's Diarios (about 80 PDFs). About 25 minutes; heartbeat "Latam
courts backfill" (ON_DEMAND). Portugal's court is not backfilled: it is read
ten rulings a week.

### OCR (Tesseract, X7)

Approved 10 October 2026 (X7): Tesseract, free and local, reads the scans
no text layer covers: Peru's signed vote records (wired: `tools/pe_ocr.py`
in `pe-weekly`), and, once their document layers exist, Croatia's
opposition bills and Colombia's Gazette vote registers. Design and limits:
`src/ocr.py`. **Nothing is installed by the code**, and every step skips
cleanly ("[skip] pe-ocr: tesseract not installed") until this is done.

To install, on the Mini, as the runner's user (Homebrew, no paid service):

    brew install tesseract tesseract-lang
    tesseract --version                       # 5.x
    tesseract --list-langs | grep -E '^(spa|hrv)$'   # both must be listed

`tesseract-lang` brings every language's data (spa for Peru and Colombia,
hrv for Croatia; about 650 MB). If launchd's PATH lacks Homebrew's bin,
`src/ocr.py` also looks in `/opt/homebrew/bin` and `/usr/local/bin`, or set
`TESSERACT_CMD` in the job's environment. Check without reading anything:

    cd ~/runner/parl-monitor && python3 tools/pe_ocr.py --check

**Poppler** (12 November 2026, installed on the Mini: `brew install poppler`,
26.11.0). The NWT Votes and Proceedings are mixed-raster scans (a background
image and text-mask layers), which read as noise layer by layer, so
`src/ocr.rendered_pdf_text` renders each page with `pdftoppm -r 300 -gray`
first. Without `pdftoppm` (or `PDFTOPPM_CMD`) that second record is simply
not asked (`src/ingest/prov_nt_vp.py`).

What it does once installed: up to three scan-only Peru vote records a run
(`pe_vote_files.text_layer = 0`), each page's embedded image through
`tesseract -l spa --psm 6`, the text stored in `pe_vote_ocr` with the
engine's version. **It parses no positions**: a parser for OCR'd vote
sheets, tested against hand-checked sheets, is the next step and is not
built. GitHub's runners have no Tesseract, so the backup skips the step.
## New-country 5CA stance steps and the sign-off digest (10 October 2026, branch `parity-5ca`)

Three offline steps at the head of `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only), after the week's country weeklies and before the judge; no new job, no new slot, no GitHub workflow:

- `python3 tools/country_5ca.py --all-countries --prune-off-ground --draft --resync-directions --fill-directions --auto-confirm --signoff-doc --sheets --shortlist`: first (`--prune-off-ground`, 11 October 2026) removes the unsigned, untouched entries whose vote a reclassification took off our ground (a confirmed or hand-edited one is kept and reported; the shortlist sinks it with the command); then, for each new country with member-level or party-group votes (IT, CH, FR, NL, BE, PL, HR, SK, ES, BR, AR, MX, HU, AT, PT, CL, PE, EC, DO, SV, GT), appends drafts for the week's new watched and tier-1 votes to `config/<cc>_stance.yaml` (rules, no AI; an existing entry is never touched), brings untouched drafts into line with any bill direction a person changed (`--resync-directions`), drafts the untouched `needs_reading` votes whose bill has since been given a direction (`--fill-directions`, 12 October 2026), confirms on Chris's delegation every draft that passes every automatic check (`--auto-confirm`, 11 October 2026; docs/5ca-notes.md "Automatic sign-off and amendments"), rewrites `docs/5ca-<cc>-readings.md` (a box ticked but not yet applied stays ticked), writes `data/5ca/<cc>-5ca-*.csv` from CONFIRMED readings only, and (`--shortlist`, 11 October 2026, src/shortlist5ca.py) rewrites `docs/5ca-<cc>-shortlist.md`, the waiting readings ranked by what to sign first, with each one's exact command (it confirms nothing). Seconds; reads the store, writes no table.
- `python3 tools/make_country_5ca_web.py` (camp-5ca-sheets, 10 October 2026): the new countries' 5CA tracker and partner sheet, one page with a country switcher. `docs/5ca-countries.html` (internal) every week, every country: area sheets from confirmed readings, or "Awaiting sign-off: N readings" and no placement. `partner_site/5ca-countries.html` only for the countries with a confirmed reading that places someone; with none it is not written (and a stale one is removed), and the partner nav links it only while it exists. Monday's deploy ships it. Change since last week: `data/5ca/country-web-state.json`. Seconds; reads the store only for a country with a confirmed reading.
- `python3 tools/country_5ca_post.py --all-countries --refresh` (ukp3-5ca-post, 11 October 2026): the new countries' 5CA for Chris alone. Each chamber and area with a CONFIRMED reading that places someone (the `publishable_sheets` gate) becomes a canvas shared with his user id only (forced, never a channel); a later run rewrites the same canvas in place, and `--refresh` touches only the canvases whose confirmed readings changed (a withdrawn reading rewrites its canvas to "no placement now"). One DM lists the canvases touched. Nothing confirmed or nothing changed: no Slack call, no message. Canvas ids and fingerprints: `data/5ca/country-post-state.json` (committed with data/). By hand: `--cc CC [--area N] [--to canvas|dm|both] [--dry-run]`.
- `python3 tools/stance_digest.py --dm`: one DM to Chris, at most once per ISO week (`data/stance-digest/<year>-W<week>.md` records the send), leading with each country's top 5 readings to sign first (the shortlist's ranking), then one line of counts. Nothing waiting, nothing sent.
- Commit: `# mini_run: commit editions config docs partner_site` (the job writes `config/*_stance.yaml`, `docs/5ca-*-readings.md`, `docs/5ca-countries.html` and, once a reading is confirmed, `partner_site/5ca-countries.html`). A failure in either step is a `[gap]` line; the judge still runs.
- **The Mini confirms only what passes every automatic check** (since 11 October 2026, on Chris's delegation: "Automate the checks and we'll make it so teams can amend as and when errors come up. Like we're doing with Canada."), stamped `confirmed_by: "auto-check on delegation (Chris Joyce, 11 Oct 2026)"`, the date and `auto_checks:` (the checks' version). Everything else is confirmed by a person: `python3 tools/country_5ca.py --cc CC --sign-from-doc --by NAME` (or `--confirm KEY --by NAME`), on a laptop, then pushed; `--by` must be Chris or a name in `config/stance_signers.yaml`. A signer amends any reading with `--amend KEY --yea N --nay N --by NAME --why "..."` (or `--take-out`); the automation never touches an amended entry again. To see what Sunday would confirm: `python3 tools/country_5ca.py --all-countries --auto-confirm --dry-run`.
- Install: nothing new; the next `git pull` on the runner picks the steps up.

## New-country vote pages, vote tracker and bill timelines (11 October 2026, branch `ukp-vote-pages`)

One offline step in `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only), after the judge's rewrite so its scores decide what is on our ground, and also on a judge gap (exit 3), since the pages need no judge; no new job, no new slot, no GitHub workflow:

- `python3 tools/make_country_votes.py`: `partner_site/<cc>-votes.html` for each new country with votes on our ground (a country with none gets no page, a stale one is removed), `partner_site/votes-countries.html` (the tracker) and `partner_site/bill-timelines.html` (watched bills). Reads the store and `config/` only, about a minute; writes no table. Records only: no vote is labelled for or against our side until its reading is CONFIRMED.
- Commit: the job's existing `# mini_run: commit editions config docs partner_site`; Monday's deploy ships the pages behind the partner passphrase. A failure is a `[gap]` line; last week's pages stand.
- Install: nothing new; the next `git pull` on the runner picks the step up.

## New-country campaign brief drafts (10 October 2026, branch `camp-briefs`)

One offline step in each new country's weekly job (`jobs/<cc>-weekly.sh` for the fourteen own editions and the eleven collected Latam countries, `jobs/mx-collect.sh` for Mexico, which collects on GitHub), after the collector and the edition or alerts, before the publish; no new job, no new slot:

- `python3 tools/country_briefs.py --cc CC`: drafts an RF4 Campaigns Brief (`briefs/<cc>-<title>-<key>.md` and `.csv`, plus `-5ca.csv` once CONFIRMED readings place anyone) for each watched or tier-1 bill that moved in the last 90 days, at most eight new ones a run; refreshes the unedited briefs it wrote before (a fingerprint in `data/country-briefs/<cc>.json`), leaves an edited one alone. Campaigner text in the country's language (`config/country-briefs.yaml`), facts from the store only, no AI call. Every brief is **NOT READY** (banner, form Notes line, `brief_log` status `not-ready`) until the bill's direction and every reading of its watched or tier-1 votes in `config/<cc>_stance.yaml` are confirmed by a named person; then `draft`. Seconds; writes `brief_log` rows in the store before it is published.
- Commit: `briefs` added to each job's `# mini_run: commit` line, and `briefs/` to each workflow's `git add`. A failure is a `[gap]` line; the store is still published.
- **It sends nothing**: no DM, no Asana task (the UK and German editions carry no brief line, so the country editions do not either). `not-ready` and `draft` are not statuses the UK Drive publisher picks up; the Sunday Drive step below puts them on Drive (11 October 2026).
- **Nothing on the Mini confirms anything.** A bill's direction is confirmed on a laptop with `python3 tools/country_5ca.py --cc CC --confirm-direction KEY --by NAME` (readings as above), then pushed; the next weekly refreshes the brief.
- Install: nothing new; the next `git pull` on the runner picks the step up.

## Health summary and Drive for the new countries (11 October 2026, branch `ukp-health-drive`)

No new job, no new plist, `ops/install_country_jobs.sh` unchanged: the runner picks both up on its next `git pull`.

- **Health summary** (the 07:30 `health` job, `tools/health_summary.py`, new `src/country_health.py`): one section, "Country editions (new countries)", with one line per region (Europe: the twelve European countries, the `sk-docs-backfill` and `hu-karzat-backfill`; Latam: the fourteen Latin American countries, `latam-monthly` and `latam-courts-backfill`) and one for the shared jobs (`vote-briefs-daily`, `editions-session-judge`). A clean region is one line ("all 12 jobs ok, editions 12/12 current, no step gaps"). Otherwise the headline counts, then: failed jobs (the stage, last good run), unfinished ones, stale ones (no good Mini run within the job's cadence plus a grace: 1 day for daily, 2 for weekly, 3 for fortnightly, 7 for monthly; the cadence from `tools/coverage.py` PIPELINES when the job stamps a heartbeat there, else from its plist), these countries' overdue sources from `coverage.check` (taken out of the general "Overdue sources" list, whose heading says how many moved), step gaps in each job's last run by step (edition, vote briefs, judge, agenda, chamber, courts, backfill, profiles, briefs, drive, alerts), editions older than their cadence (`editions/<cc>-monitor-<date>.md`), jobs with no Mini run yet, and the collectors' own source gaps as one count per country. The Mini list above it no longer names these jobs' failures one by one ("N more on the new countries' jobs"). Reads the Mini's logs and the store only. Try it on a copy of the logs: `python3 tools/health_summary.py --logs DIR --offline`.
- **Drive** (a step of the Sunday 16:45 `editions-session-judge`, after the 5CA steps and before the judge, so a judge gap never skips it; `tools/country_drive.py`, `src/country_drive.py`): the new countries' campaign briefs become Sheets copied from the UK brief template (`publish_briefs_to_drive.publish_one`, with the new `parent` and `title` arguments) and their real debate packs are uploaded (`src/drivepack` helpers), in the Automated Briefs shared drive under `Country editions/<Country>/Campaign briefs/` and `Country editions/<Country>/Debate packs/<date> <title>/`. Folders are found or made by `drivepack.find_or_create_folder` with the existing service account key (`~/runner/parl-monitor/config/google-service-account.json`, present on the Mini; `google-auth` is in `~/runner/venv`). Title `<YYYY-MM> <CC> Brief DRAFT (NOT READY): <subject>`, renamed in place when the brief turns READY; the 5CA tab says "awaiting sign-off" instead of the template's sample rows. Only what exists; samples and `rejected` briefs never (a rejected one's sheet goes to Drive's bin). No duplicates: `data/country-drive.json` (committed with `data/`) records each sheet and the fingerprint it was filled from, unchanged briefs are skipped and refreshed ones rewritten in place, and each sheet carries its slug as a Drive appProperty so a lost ledger adopts the sheets already made. Pack files are matched by name and MD5. At most 30 new sheets a run (63 briefs waited on 11 October, so about three Sundays to catch up). A failure is a `[gap]` line. Preview: `python3 tools/country_drive.py --dry-run` (asks Drive what exists, writes nothing) or `--dry-run --offline`; `--ready-only` leaves NOT READY drafts out.

## The store is published compressed (11 October 2026, branch `store-compress`)

The store reached 1.76 GB on 11 October (1.0 GB on 9 October) against GitHub's 2 GiB limit per release asset. `tools/db_state.py --push` now uploads it gzipped as `parl-monitor.db.gz` on the `db-state` release; nothing in the store changes.

- **Push:** compresses beside the store (`data/parl-monitor.db.gz`, gitignored, removed afterwards) at gzip level 4, proves the .gz decompresses to the store's sha, uploads it through the same keep-the-old-copy-aside swap (`parl-monitor.db.gz.prev` while uploading), then checks GitHub's digest of the upload against ours. Only a verified upload retires the old uncompressed `parl-monitor.db` asset. Measured on the laptop: the 963 MB store of 9 October compresses to 241 MB (4.0x) in about 10 s; 1.76 GB should take about 20 s and come to some 440 MB.
- **Sidecar:** `sha256` and `bytes` are still the UNCOMPRESSED store (what a pull verifies and what the lineage guard compares); `gz_sha256`, `gz_bytes` and `asset_name` describe the asset. `.store-pulled` records both shas, so the live-asset check knows the published .gz as ours.
- **Pull:** takes the form the committed sidecar names (`gz_sha256` present: the .gz; absent: the raw asset), falls back to the other, then to a `.prev`; decompresses beside the working store and installs it only once the uncompressed sha matches. A corrupt or truncated download leaves the working store untouched.
- **The switch:** the Mini runs main's `db_state.py` on every job (the wrapper updates the runner clone before it pulls) and every workflow checks out main, so once this is merged every reader and writer is on the new code. The first compressed push deletes the raw asset; until then pulls take the raw one. A run that started before the merge pulls the raw asset as before; if it then pushes after a compressed publish, the lineage guard refuses it, because the sidecar on main names a store it never held. A branch test (`RUNNER_REF`) or a laptop on a branch without this change cannot pull once the raw asset is gone: merge main first.
- **Size guard:** every push warns (a `::warning::` annotation on GitHub) once the COMPRESSED asset passes 0.75 GB ("plan the split": build Stage 2 of `docs/store-split-plan.md`) or 1.0 GiB ("split now": Stage 3), and refuses outright above 2 GiB compressed rather than fail mid-upload. The 07:30 health DM has a "Store" line with both sizes and the same warnings. (Until 12 October 2026 it warned past 1.6 GB uncompressed, which fired on every push; see the next section.)

## The store is compacted: WITHOUT ROWID vote tables, VACUUM on every push (12 October 2026, branch `store-compact`)

Stage 1 of `docs/store-split-plan.md`. Chris, 12 October 2026: "Yes, build and merge it".

- **Vote tables WITHOUT ROWID.** Every `<cc>_votes` table's `CREATE TABLE` (`src/db.py`, `src/<cc>_store.py`) now ends `WITHOUT ROWID`, as `pl_votes` always did: the row lives inside its primary key, so the duplicate primary-key index goes. `un_votes` keeps its rowid (its `draft` key column may be NULL; tiny, paused). The one piece of code that addressed a vote row by rowid, `src/prov_store.py refresh_party`, now uses `prov_votes`' key (division_key, position, ordinal). A store built from scratch has the new form; the published store is converted ONCE by the job below.
- **`jobs/store-compact.sh`, run once by hand, not scheduled:** `tools/store_compact.py --dry-run`, then `tools/store_compact.py` on `data/parl-monitor.db` (each rowid `_votes` table rebuilt in its own transaction: copy, row counts and a sha256 of every row in key order checked, drop, rename, indexes recreated; then VACUUM), then `db_state.py --push`. Heartbeat "Store compact" (`tools/coverage.py` ON_DEMAND). A store writer under the FIFO lock like any other. Idempotent: a second run rebuilds nothing.

      cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh store-compact \
        >> ~/runner/logs/store-compact.log 2>&1 &

  Measured on a laptop copy of the 12 October store: 36 tables, 8.66 million rows, rebuilt in 34 s, VACUUM 17 s; 1,825 MB to 1,480 MB raw, 447 MB to 308 MB compressed; every table's row count unchanged.
- **VACUUM before every publish** (`tools/db_state.py vacuum_store`, called by `--push` after the heartbeat stamp and before the sha): `VACUUM INTO data/parl-monitor.db.vacuum` (gitignored), the copy's schema checked against the store's, then swapped in with `os.replace`, so the store is never half-written and nothing on the release (the `.prev` keep-aside, the collision checks) is involved. It logs its time ("vacuumed X MB to Y MB in Ns", about 10 to 17 s on the laptop), stops at `VACUUM_MAX_S` (240 s) and publishes the store as it was, and is skipped with a warning when the disk has less than 1.2 times the store plus 500 MB free. Never fatal. `DB_STATE_NO_VACUUM=1` turns it off.
- **Size warnings on the compressed asset** (see the size guard above): 0.75 GB "plan the split", 1.0 GiB "split now", 2 GiB refused.

## A failed upload is retried; a fresh .prev is left alone (11 October 2026)

Twice (pt-weekly 10 October, nl-weekly 11 October, and a prov-backfill on 9 October) a Mini push failed with `gh upload failed: HTTP 404` and then said "ANOTHER PUBLISH LANDED" when nobody else had published. Cause: a GitHub run's `db_state.py --pull` (Member profiles 14:21Z on 10 October, Dominican Republic weekly 17:33Z on 11 October) found only `parl-monitor.db[.gz].prev`, took it for a failed push and renamed it back while the Mini was still uploading. The Mini's upload then failed, its own rename back hit the name clash, and the failure path called the store it found under the name a rival without looking at its digest. It was the Mini's own previous store.

- **Pull:** a `.prev` set aside less than 30 minutes ago (GitHub's `updated_at`), or of unknown age, is downloaded read-only and NOT renamed back: a push may be uploading. An older one is still recovered as before.
- **Push:** after an upload error the release and origin/main's sidecar are read again. The name holding our own upload ("landed") goes to verification; the name holding a store this copy has held (our kept-aside copy), an unfinished asset, or nothing, is "no other publish seen", and the upload is retried, three attempts over about two minutes (30 s, 90 s), with the same check just before each retry. A finished asset with a digest never seen here, or none, or an unseen sha on origin/main is a genuine race and refuses at once as before ("ANOTHER PUBLISH LANDED ... never seen here"). After the last attempt the keep-aside copy is renamed back ("UPLOAD FAILED, no other publish seen ... RESTORED").
- `tools/raw_state.py` does not share this path: it uploads with `gh release upload --clobber` and has no keep-aside swap or race check.

## Actions minutes: deploy on the Mini, no GitHub schedules (22 October 2026, branch `actions-minutes`)

Chris, "go ahead with 1-3": the repo goes private, and the free plan allows 2,000 Actions minutes a month against ~5,500 used.

### Deploy tracker on the Mini

- **`jobs/deploy-tracker.sh`**, run as `tools/mini_run.sh deploy-tracker`: the raw archive pull, the tracker, country and vote pages, **the suite as the gate** (`python3 -m pytest -q -n auto -p no:cacheprovider tests`, after the build), the site's Blob inputs, the packs and briefs pages, the member photos, the sidebar wrap, `npx vercel deploy partner_site --prod`, then `raw_state.py --push`. It reads the store and never publishes it; an APFS clone of the pulled store is put back after the build, so a migration applied by `db.init_db` never reaches mini_run's "changed the store but did not publish it" check. mini_run commits `data/` and the UK's and the EU's vote pages (`uk-`, `sp-`, `sd-`, `ni-`, `eu-votes.html`), as the workflow does; the old `mp-votes.html` pages went on 23 October 2026.
- **No plist.** The Monday publish queues it: `jobs/monday-publish.after.sh` starts a second `mini_run.sh deploy-tracker` in its own session (perl `POSIX::setsid`, so launchd does not reap it with the Monday job's process group), which takes a ticket in the lock queue and runs as soon as the Monday publish lets go. Calling it inline and waiting would deadlock on the Monday job's own lock. Mid-week, by hand on the Mini: `cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh deploy-tracker >> ~/runner/logs/deploy-tracker.log 2>&1 &`.
- **`.github/workflows/deploy-tracker.yml` is the manual fallback**, running the same script. Its `skip_suite` input (default false) skips the gate when the Mini already ran the suite on that commit and only the deploy failed.
- **The raw archive on a GitHub runner** (24 October 2026: Chris, "Apply all these fixes"): no GitHub job pulls the whole archive (7.7 GB that day, growing 3-4 GB a week, against the ~14 GB a hosted runner leaves free). Every workflow pulls `--since-days 1 --include member-photos` (today's and yesterday's folders, and the photos every member card embeds), plus `--feeds <prefixes>` where a step globs a feed across every day folder: the UK history (`hansard_`, `pq_`, `edm_`, `division_`, `hansard-division_`) for the Sunday pull, the Monday publish, stance scoring, the backfill and this deploy; Canada's committee evidence; Slovakia's bill documents on a reclassify. Those older folders are unpacked in part, recorded in `data/.raw-partial.json`, and a push never publishes the part over the published whole. The scripts shared with the Mini (`deploy-tracker`, `day-sweep`, `eu-day-sweep`, `member-photos`) take the narrowing from `RAW_PULL_ARGS`, which only the workflow sets: **the Mini still pulls everything** and keeps the archive. The sidecar's per-folder `feeds` index lets a `--feeds` pull skip folders without those feeds; the Mini's next push writes it for the folders published before it. Chosen over reading the history from the store or pulling folders lazily: every reader globs the archive directly, so naming the feeds needed no reader to change. `tests/test_raw_state.py` (WorkflowPullTests) fails any workflow pull without `--since-days`, without the photos, or without the feeds a step it runs reads.
- **To install, once, on the Mini** (nothing else changes; the runner clone updates itself on the next job):
  1. `~/runner/env`: add `VERCEL_TOKEN=...` (the Vercel token GitHub holds as the `VERCEL_TOKEN` secret, named "parl-monitor-actions" in Vercel; GitHub secrets cannot be read back, so copy it from Vercel or make a new one). Optionally `VERCEL_ORG_ID=team_rpnwoDBcJ5Wz1K5P8UCTGY2k` and `VERCEL_PROJECT_ID=prj_Cv2N8QJyqEKqdtphNT5X79sIVYsq` (the one project, named cgo-political-monitor since 22 December 2026; the old website project prj_S8GX... is deleted); the job falls back to those values, which are not secret. Without the token the job fails at once, saying so.
  2. `brew install node` (npx runs the Vercel CLI and `@vercel/blob`).
  3. `~/runner/venv/bin/pip install pytest==8.4.2 pytest-xdist==3.8.0` (the gate).

### No schedules on GitHub

- Every `schedule:` trigger went, keeping `workflow_dispatch` so each can be started by hand, **except the US division watch's Senate cron** (`50 0,3 * * 2-6`): senate.gov answers only GitHub, and nothing on the Mini starts that half. Its job DMs its own failure now. That cron went too on 6 November 2026 (Chris, "Yes"): senate.gov refused GitHub as well from late October, so the job failed every morning; the Mini now briefs Senate votes from the Congressional Record after the House half (`tools/us_division_brief.py --chamber senate --source record`, a day late, senators named from congress-legislators).
- Mexico and Guatemala are dispatched by their Mini jobs (`from_mini=true`), and the US Senate/states and Santa Catarina halves by `tools/github_half.sh`: the Mini is their clock and waits for them, so GitHub's crons were only backups. The mini-check gates stay: a hand dispatch still runs unless the Mini is writing the store at that moment.
- The Monday publish's `push:` trigger (the old cloud routine's `claude/monday-publish*` branches) and the Costa Rica probe's `push:` trigger went too.
- **`alert.yml` ("Failure alert") is gone.** The Mini's own failure DMs (`mini_run.sh` -> `tools/alert_failure.py`) cover every scheduled job; a dispatched GitHub half that fails makes its Mini job fail (Mexico, Guatemala, the US catch-up) or log a `[gap]` line (the US and Brazil halves); the daily health summary lists every failed GitHub run of the last 24 hours; and a hand dispatch is watched by whoever started it.

## The runner's lock: first in, first out (11 October 2026)

Every job goes through `tools/mini_run.sh`, which lets one job at a time
touch the runner clone and the store. Until 11 October the lock was a bare
`mkdir` poll every 15 seconds, not a queue: whichever waiter happened to look
when the lock came free took it. On 10 October `at-weekly` arrived at 02:00
UTC and waited 7,200 s while `hr-weekly`, `latam-courts-backfill`,
`be-weekly` and `us-division-watch` each took the lock ahead of it; its
failure then named whoever held the lock at that moment, which misled us.

**How it works now:**

- Each waiter writes a ticket in `~/runner/locks/queue/`, named by its
  arrival (microseconds since the epoch, from perl's Time::HiRes) and its
  PID; the file holds the job name. `ls ~/runner/locks/queue` is the queue,
  oldest first; `cat ~/runner/locks/state/job` is the holder.
- Only the oldest LIVE ticket may take the lock (`mkdir ~/runner/locks/state`).
  A ticket whose PID is gone, or whose PID now runs something other than
  `mini_run`, is removed with a log line ("dropped the ticket of pid N").
- The holder removes its ticket as soon as it has the lock, and a failure or
  an exit removes it too.
- A lock whose owner is dead (a crash or a power cut) is stale, and the head
  of the queue takes it over ("stale lock from pid N (job); taking it"), as
  before.
- `LOCK_WAIT` (two hours) is still the cap, counted from the job's own
  arrival. A job that gives up says who was in its way, in queue order,
  for example:

      FAILED at lock: waited 7200s; ahead of us when we gave up: hr-weekly, be-weekly; holder: latam-courts-backfill

  A job that has to wait says so once when it arrives ("queued for the
  lock; ahead of us: ...; holder: ...").
- The self-update is unchanged: when step 2 brings a new wrapper, the run
  re-execs it under the same PID, which still holds the lock, so it takes no
  ticket and never queues a second time.
- The first runs after the merge may still meet an old wrapper waiting with
  a bare poll (no ticket). It can take the lock out of turn once; it cannot
  break anything, because `mkdir` still decides who holds the lock.

Tests: `tests/test_mini_run_lock.py` runs the lock block itself under
`/bin/bash` with several waiters in a temp folder (arrival order, a dead
waiter's ticket, the stale lock, the failure line, the re-exec).

## Judges score outside the lock (14 November 2026)

Chris: "restructure the judge to score outside the lock and then take the
lock briefly to save the results". The judges spent hours of Claude time
holding the writers' lock, so they queued behind the history backfills and
often gave up at LOCK_WAIT, while the backfills had to yield to them. Only
saving the scores touches the store, and that takes seconds.

A job marked `# mini_run: score-outside-lock` now runs in two phases
(tools/mini_run.sh step 0b, tools/judge_stage.py):

1. **Score**, outside the writers' lock: in its own clone
   (`~/runner/judge`) under its own lock (`locks/state-judge`, so judges
   queue behind judges, never behind writers). The published store is pulled
   there as a copy; queues staged but not yet saved are replayed onto it, so
   nothing is scored twice; the job scores as before (12 sessions at once
   where it did), and each scored queue is staged in
   `~/runner/judge-stage/<job>/`. Nothing is committed or published from the
   copy. Clock: `JUDGE_SCORE_TIMEOUT` (default the job's `JOB_TIMEOUT`).
2. **Save**, under the writers' lock like any job, clock
   `JUDGE_SAVE_TIMEOUT` (2700 s): `judge_stage.py apply` applies each staged
   queue to the real store with the tool's own `--queue-in`, which refuses
   any item read, decided or signed meanwhile, and the job then rebuilds its
   sheets or editions and publishes as before. Nothing staged: nothing to
   publish, exit 0.

Marked: ca-stance-backfill (the stance pass), vote-verdicts-judge, the
au, ie, us, prov, europe and uk session judges, and (same day, Chris: "build
both") the Sunday editions-session-judge: its score phase runs only the rule
steps and the judges; the 5CA steps, canvases, digest DM and Drive, the
rewrites, vote pages and Latam alerts all run in the save phase, as before.
A score phase that finds claude signed out leaves a `gap` mark in the
staging folder, so the save runs the gap path (vote pages, store). Not
split: the Monday publish and brief-narratives.

`MINI_JUDGE_SPLIT` aside, a judge started from an up-to-date clone (for
example `~/runner/judge/tools/mini_run.sh`, from a one-off plist) splits even
while `~/runner/parl-monitor` is stale behind a long lock holder (#686).

### The deploy's own lane (14 November 2026)

`jobs/deploy-tracker.sh` says `# mini_run: own-lane deploy`: it publishes no
store, so it runs in `~/runner/lane-deploy` under `locks/state-deploy`
(tools/mini_run.sh step 0a), neither waiting for the writers nor making them
wait for its 10 to 50 minutes. It commits its pages with the same
pull-rebase-push, `-X ours` so that a page a writer committed meanwhile keeps
the writer's copy; `data/raw.json` keeps its own per-folder merge driver.
Its first run clones the repo, starts its raw archive as an APFS clone of
the writers' copy (no extra disk until files differ) and pulls the store's
shards (about 3.5 GB on disk). `MINI_OWN_LANE=0` puts it back in the
writers' lane.

- A save that never happens loses nothing: the queues wait in the staging
  folder for the next save. A queue whose tool fails three times moves to
  `failed/`; applied ones to `done/<day>/`, pruned after 30 days.
- The judge clone keeps its own copy of the store (about 2.5 GB on disk) and
  its own shard cache; its first pull downloads every shard once.
- Start judges with `launchctl kickstart`, as before (SSH cannot read the
  keychain). `MINI_JUDGE_SPLIT=0` in the environment runs a job the old way,
  all under the writers' lock.
- `JUDGE_SCORE_TIMEOUT` can now be longer than the old clock without holding
  anyone up, for example 10800 for the stance pass.

Tests: `tests/test_judge_stage.py`.

## Collectors work outside the lock (14 November 2026)

Chris: "Can we start running jobs simultaneously now. Go through existing
jobs and start doing just that", then "let's focus on the longer term one".
Every job that writes the store held the writers' lock from its first request
to its publish, because it wrote into the one store and then published it: two
at once would each publish their own copy, and the later one would discard
the earlier one's work. That morning a single Brazil speeches step (2019)
held the lock from 06:21 to about 10:15 with the edition publish, the vote
briefs and two weeklies queued behind it.

A job marked `# mini_run: collect-outside-lock` now runs in two phases
(tools/mini_run.sh step 0c, tools/collect_stage.py, src/store_delta.py), the
same shape as the judges above:

1. **Collect**, outside the writers' lock, in a lane of its own:
   `~/runner/lane-collect-N` (`MINI_COLLECT_LANES`, default 2) for scheduled
   jobs, `~/runner/lane-backfill-N` (`MINI_BACKFILL_LANES`, default 16) for
   `*-backfill` jobs, so a scheduled job never waits behind a four-hour
   backfill. Each lane is its own clone and lock; the least busy lane is
   taken. The published store is pulled there as a copy and
   `collect_stage.py begin` turns on change capture: triggers on every table
   note each key the job touches. The job then runs exactly as before; its
   `db_state.py --push` and `raw_state.py --push` see `COLLECT_PHASE=collect`
   and only stamp the heartbeat. Afterwards `collect_stage.py stage` keeps
   what it did in `~/runner/collect-stage/<job>/<id>.*`: the store's net
   change (`.db`, only the rows touched), the raw files it wrote (`.raw/`,
   APFS clones) and the repo files it wrote (`.files/`, under `data/` and its
   `# mini_run: commit` folders). Nothing is committed or published from a
   lane, and `db_state.py --push` refuses to publish a store with capture on.
2. **Save**, under the writers' lock, clock `COLLECT_SAVE_TIMEOUT` (5400 s):
   the latest store is pulled and `tools/collect_save.sh` runs in place of
   the job: it merges every finished stage into that store (one transaction
   per stage), puts the raw and repo files in place, publishes the raw
   archive and then the store, and the wrapper commits as for any job.
   Minutes under the lock, not hours.
   A save's ticket reads `<job> (save)` and goes ahead of every other
   waiter (judges' saves too) except a scheduled job that has waited
   `QUEUE_AGED` seconds (1800), and a backfill holding the lock yields to it:
   on its first run ni-weekly's save queued behind ten whole jobs.

How the merge treats a table (src/store_delta.py):

- **Keyed** (a primary key): the job's final row replaces the row with the
  same key, and a key the job deleted is deleted. Rows it did not touch are
  not touched, so another writer's rows survive. This is what running the job
  after that writer would have done.
- **Vote tables stored as numbers** (src/vote_intern.py) merge as text
  through the latest store's own view, so new strings are numbered by its
  dictionary, never the copy's.
- **No key**: rows the job added are appended; a row it changed or deleted is
  found by its old values and removed first.
- **A table the job rebuilt** (dropped and re-created) replaces the latest
  store's whole. **A new table** is created with its rows. **A table the job
  dropped is kept**: a merge never deletes records the job did not delete.
- A column the job added is added; a column the latest store gained
  meanwhile keeps its values.
- **Refused** (`Conflict`): a table whose id is the store's own number
  (an `INTEGER PRIMARY KEY` beside another UNIQUE key) where the latest store
  gave the same id to another row, or any error in the merge. That stage's
  store change waits in `conflict/` (its raw and repo files still go in, so a
  brief it sent is recorded as sent), the rest is published, and the job is
  queued again the old way (`MINI_COLLECT=0`), under the lock.

Safety:

- A save that never happens loses nothing: the stage waits for the next
  save. A stage is merged at most once (its id goes in the store's
  `_delta_applied` table), so a save that merged but did not publish simply
  runs again on a fresh pull. A stage without its `.json` was never finished
  and is never applied. Saved stages move to `done/<day>/` (record only),
  pruned after 14 days.
- One pace per host across every job (src/http.py `shared_gap`, folder
  `~/runner/hostpace`): two jobs reading one parliament keep the host's gap
  between them, as one job would.
- Disk: each collect run starts its lane's raw archive and shard cache as
  fresh APFS clones of the writers' copies, its store too (kept only if it is
  the published one, else pulled: 2.7 GB real), and, once the work is
  staged, clears all three: an idle lane
  is only its git clone (about 0.6 GB). The first trial (14 November 2026)
  kept them between runs and two lanes cost 16 GB. With less than
  `MINI_COLLECT_MIN_FREE_GB` (default 15) free, a job collects the old way.
- A backfill in its lane does not yield (it holds no lock anyone waits for);
  its save is minutes.
- `MINI_COLLECT=0` in the environment runs a job the old way, all under the
  writers' lock.

Marked first (14 November 2026): `history-backfill` and `ni-weekly`. Second
trial that evening: ni-weekly collected in its lane for 30 minutes, its save
ticket went first, and the save held the writers' lock for 4 minutes. Then
(Chris, "Yes start building both now") every country weekly and backfill
that can: the weeklies of at au be bo ca ch cl co de do ec es eu fr hn hr hu
ie it nl pa pe pl prov pt sd sk sp sv uy, and amendtext- ca- ca-questions-
co-gaceta- govuk- hu-karzat- latam-courts- pb- prov- questions-term-
si-steps- sk-docs- sk-positions- uk-fill-backfill. Check with

    grep -h "collect phase\|save:\|clone\|cleared" ~/runner/logs/*.log | tail -60
    ls ~/runner/collect-stage/*/ ~/runner/collect-stage/*/conflict 2>/dev/null

Not marked (tests/test_collect_marks.py holds it):

- jobs with a GitHub half that publishes the store while the Mini "holds the
  lock" (ar-, br-, us-, gt-weekly, mx-*: tools/github_half.sh, `gh run`), and
  any job that pulls the store mid-run;
- the edition publishers (monday-publish, edition-publish, sunday-pull), the
  chains and their members (evening-chain, overnight-watch, the division
  watches, vote-briefs-daily, day-sweep), un-weekday;
- the judges (step 0b), the deploy (own lane), read-only and no-store jobs;
- table rebuilders and bulk rewrites (store-compact, votes-intern,
  retag-backfill).

A lane's store starts as an APFS clone of the last published store, so a
running lane costs the pages its job changes, not 2.7 GB. Since the second
round (14 November 2026, Chris: "Build all of this") that copy is
`~/runner/cache/store-published/`: the writers' clone refreshes it (an APFS
clone, seconds) after every pull and every publish, when nothing has written
the store since, and every lane, judge and read-only clone starts from it,
so none of them depends on the writers' copy being untouched at that moment.
A clone whose copy no longer matches the published record pulls as before.

**One copy of a backfill.** A `*-backfill` asked for again with the same
settings (job_key) while a copy is queued or running, in a lane or under the
writers' lock, steps aside at once (`already queued or running with the same
settings (pid N)`). A save never steps aside.

**Sixteen backfill lanes** by default since 22 December 2026 (four before;
`MINI_BACKFILL_LANES`), and `MINI_LANE_POOL=NAME` moves one run out of its
job's own lane pool when it reads a different site. So a hand-run
backfill does not wait behind the nightly history drain. Two until 22
November 2026: on 19 November the nightly history drain (lane 1) and the
Brazil speeches drain (lane 2) each held a lane for over three hours, and
us-states-ar-backfill and gt-diario-backfill queued behind them and gave up
at `LOCK_WAIT` (2 h) with nothing collected. A lane wait now names the lane
and when its holder took it (`holder: history-backfill (lane backfill-1,
since 19-20:58Z)`). An idle lane costs only its git clone.

**Waiting for a backfill lane (22 November 2026).** The same night each
failed job's save phase sent a second DM (`save: nothing staged`). Now also:

- a backfill's collect phase waits up to `MINI_BACKFILL_LANE_WAIT` (default
  21600 s, six hours) for a lane, since it holds up no one while it waits;
- a collect waiter moves to another lane of its pool as soon as that lane
  has no live holder and no live queue (`lane backfill-1 is busy and lane
  backfill-2 is free: moving there`), instead of waiting out the lane it
  picked on arrival;
- a collect phase that failed (exit 1, its own DM already sent) with nothing
  staged runs no save phase, so one failure is one DM;
- every failure DM quotes the failure's reason, so a lock failure names the
  holder and the queue (`waited 7204s; ahead of us when we gave up: none;
  holder: history-backfill`).

Tests: `tests/test_store_delta.py`, `tests/test_collect_stage.py`,
`tests/test_host_pace.py`, `tests/test_collect_marks.py`,
`tests/test_mini_run_snapshot.py`, `tests/test_mini_run_lock.py`.

## Backfill "more to do" is not a failure (14 November 2026)

The history backfill exited 3 (gaps) whenever a period ran out of clock:
Brazil's speeches, 17 periods left, sent four failure alerts on 14
November. A period stopped by a clock (the collector's own budget, or the
history backfill stopping it at `HB_MINUTES`) is now recorded `partial` and
redone next run, and the run exits 0. Exit 3 still means a collector failed,
recorded gaps or a host refused us. Test:
`tests/test_history_backfill.py::test_more_to_do_is_not_a_gap`.

## Disk (14 November 2026)

Free disk fell from 27 GB to 8 GB in an afternoon and nothing said so.

- The 07:30 health DM has a line `Mini disk: N GB free of M GB`, with a
  warning under 20 GB.
- Every job starts `tools/disk_check.py --alert` in the background: under
  `DISK_WARN_GB` (20) free it DMs the free space and the largest folders
  under `~/runner` plus `~/.cache` and `~/Library/Caches` (du counts an APFS
  clone in full), at most once in six hours (`DISK_ALERT_EVERY_H`; stamp
  `~/runner/locks/disk-alerted`). Log: `~/runner/logs/disk-check.log`.
  `DISK_CHECK=0` turns it off.
- It deletes nothing. Safe to clear, by hand: an idle lane
  (`~/runner/lane-*`, recreated on its next run), `~/runner/collect-stage/*/done`,
  `~/runner/cache/store-kept`, pip and uv caches. Never the writers' clone
  `~/runner/parl-monitor` or a stage that is not under `done/`.
- Below 15 GB (`MINI_COLLECT_MIN_FREE_GB`) jobs collect the old way, under
  the writers' lock.

Test: `tests/test_disk_check.py`.


## Backfills run on the Mini (9 October 2026)

Dispatching a backfill to GitHub cost 2,604 Actions minutes in one week
(Provinces 2,308, Canada 296), against the 60-a-day bar for making the repo
private (the 07:30 health summary tracks it). They now run here, under the
runner's lock, with the same options as the dispatch forms; each publishes
the raw archive then the store and commits the pointers, and a failure DMs
with the end of its output. Nothing caps the clock here, but give
`mini_run.sh` a `JOB_TIMEOUT` above it.

    cd ~ && PROVINCES="nb on" SINCE=2010-01-01 MINUTES=280 JOB_TIMEOUT=18000 \
      nohup ~/runner/parl-monitor/tools/mini_run.sh prov-backfill \
      >> ~/runner/logs/prov-backfill.log 2>&1 &

    # Hansard speeches instead of votes: SPEECHES_SINCE=2010-01-01

    cd ~ && CA_OLDER_SESSIONS="43-2 43-1" CA_OLDER_PETITIONS=true JOB_TIMEOUT=14400 \
      nohup ~/runner/parl-monitor/tools/mini_run.sh ca-backfill \
      >> ~/runner/logs/ca-backfill.log 2>&1 &

    # also: CA_BACKFILL=true, CA_ROLLCALL_SESSIONS, CA_GAZETTE_SINCE (+CA_GAZETTE_FORGET),
    # CA_FEDERAL_BACKFILL="senate|committees|courts", CA_REFRESH_MEMBERS=true, CA_RETAG=true

    # Canada before 2010 from Zenodo record 21502545 (31 October 2026): the
    # survey downloads 8.7 GB once to ~/runner/cache/zenodo and publishes a
    # file list and samples under data/raw/ca-zenodo/; no store writes yet.
    cd ~ && JOB_TIMEOUT=7200 nohup ~/runner/parl-monitor/tools/mini_run.sh ca-zenodo-backfill \
      >> ~/runner/logs/ca-zenodo-backfill.log 2>&1 &

    # After a taxonomy change: UK, devolved and EU rows (the trust check needs
    # the commit of the PREVIOUS taxonomy), then Canada's.
    cd ~ && RETAG_BASELINE=9437b29d~1 JOB_TIMEOUT=7200 \
      nohup ~/runner/parl-monitor/tools/mini_run.sh retag-backfill \
      >> ~/runner/logs/retag-backfill.log 2>&1 &
    cd ~ && CA_RETAG=true JOB_TIMEOUT=3600 \
      nohup ~/runner/parl-monitor/tools/mini_run.sh ca-backfill \
      >> ~/runner/logs/ca-backfill.log 2>&1 &

    # Latam courts, Bolivian questions, Uruguay's Diarios, once (see "Courts,
    # Bolivian questions, Uruguay's Diario totals and OCR" above).
    cd ~ && JOB_TIMEOUT=3600 nohup ~/runner/parl-monitor/tools/mini_run.sh latam-courts-backfill \
      >> ~/runner/logs/latam-courts-backfill.log 2>&1 &

    # Hungary, once: karzat's open data, 9 May to 28 August 2026 (HU7; see
    # "Hungary: the karzat backfill" above).
    cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh hu-karzat-backfill \
      >> ~/runner/logs/hu-karzat-backfill.log 2>&1 &

    # Slovakia, SK6: the term's backlog of bill documents (about 836 prints,
    # two and a half hours at nrsr.sk's speed); 55 minutes a run, so run it
    # three times, never on a Tuesday morning (the Slovak weekly).
    cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh sk-docs-backfill \
      >> ~/runner/logs/sk-docs-backfill.log 2>&1 &

    # Slovakia, 16 November 2026: the 9th term's speeches December 2024 to
    # January 2026 from the Hugging Face dataset PiotrSty/nrsr-steno-slovak
    # (a one-off; downloads 230 MB once into ~/runner/cache/sk-steno/ and
    # pyarrow into ~/runner/pylib/sk-steno/). Dry run first (SK_STENO_DRY=1),
    # then the same without it.
    cd ~ && SK_STENO_DRY=1 nohup ~/runner/parl-monitor/tools/mini_run.sh sk-steno-backfill \
      >> ~/runner/logs/sk-steno-backfill.log 2>&1 &

    # Slovakia: the 9th term's speeches from Parlament SR's export endpoint
    # (a one-off, 17 November 2026; SK_EXPORT_FROM/SK_EXPORT_TO for a period,
    # SK_EXPORT_DRY=1 to count only). A run the budget stops names the day to
    # resume from (SK_EXPORT_FROM=<that day>).
    cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh sk-export-backfill \
      >> ~/runner/logs/sk-export-backfill.log 2>&1 &

    # Slovakia, P7: every member's position on the term's 4,606 votes (the
    # weekly reads about 440 a week); vote pages only, as long as JOB_TIMEOUT
    # leaves after the publish; rerun until it says no vote is owed.
    # SK_RECLASSIFY=true first re-matches the stored prints' documents from
    # the raw archive (after a taxonomy-sk change; about a minute, no fetching).
    cd ~ && JOB_TIMEOUT=7200 nohup ~/runner/parl-monitor/tools/mini_run.sh \
      sk-positions-backfill >> ~/runner/logs/sk-positions-backfill.log 2>&1 &
    # Since 20 October 2026 the vote pages are closed to programs. To fill the
    # votes still owed from the public mirror (github.com/zltastopa/nrsr-dochadzka,
    # to 20 October; Chris's call, it declares no licence; about a minute):
    #   cd ~ && SK_POSITIONS_MIRROR=true JOB_TIMEOUT=3600 nohup \
    #     ~/runner/parl-monitor/tools/mini_run.sh sk-positions-backfill \
    #     >> ~/runner/logs/sk-positions-backfill.log 2>&1 &
    # docs/slovakia-scope.md, "Positions after the vote pages closed".
    # www.nrsr.sk is ~2.7 s a vote in the small hours and ~19 s in the evening
    # (353 votes in 6,818 s from 22:56 London, 13 October). So on 14 October
    # two ONE-OFF launchd jobs were installed on the Mini (not in ops/launchd):
    # net.citizengo.parlmonitor.sk-positions-once-20261019 and -20261026,
    # Mondays 00:40 London (the only small-hours window clear of every job:
    # eu-day-sweep 00:00 ends by 00:20, monday-publish 04:00), JOB_TIMEOUT
    # 10800, LOCK_WAIT 900. Each deletes its plist and boots itself out after
    # its run; if one is still listed afterwards (launchctl list | grep once),
    # bootout and rm it by hand.

    # The store, once (12 October 2026): vote tables WITHOUT ROWID, VACUUM,
    # publish (see "The store is compacted" above). About a minute plus the push.
    cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh store-compact \
      >> ~/runner/logs/store-compact.log 2>&1 &

    # New Brunswick 56-4 and three corrected days, once (13 October 2026; see
    # "New Brunswick 56-4" below). About 30 minutes at legnb.ca's 10 s crawl-delay.
    cd ~ && ONE_OFF=nb-56-4 MINUTES=60 JOB_TIMEOUT=4800 \
      nohup ~/runner/parl-monitor/tools/mini_run.sh prov-backfill \
      >> ~/runner/logs/prov-backfill.log 2>&1 &

    # New Brunswick Hansard 2009-2016 from the Legislative Library's emailed
    # PDFs (16 November 2026; see "New Brunswick Hansard from the Library"
    # below). About 30 minutes for the 412 days; days read cleanly are skipped.
    cd ~ && ONE_OFF=nb-library MINUTES=60 JOB_TIMEOUT=4800 \
      nohup ~/runner/parl-monitor/tools/mini_run.sh prov-backfill \
      >> ~/runner/logs/prov-backfill.log 2>&1 &

    # Guatemala's Diario de Sesiones from the Congreso's emailed PDFs (19
    # November 2026; see "Guatemala's Diario de Sesiones" below). A few minutes
    # for the 43 sessions; sessions read cleanly are skipped.
    cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh gt-diario-backfill \
      >> ~/runner/logs/gt-diario-backfill.log 2>&1 &

    # The puberty blocker vote audit's backfills (13 October 2026, PR #192),
    # ONE AT A TIME: ONE_OFF= us-118 | au-46 | au-47 | nl-2021 | fr-senat |
    # at-xxvii | cl-2024 (jobs/pb-backfill.sh says what each reads).
    cd ~ && ONE_OFF=nl-2021 JOB_TIMEOUT=7200 \
      nohup ~/runner/parl-monitor/tools/mini_run.sh pb-backfill \
      >> ~/runner/logs/pb-backfill.log 2>&1 &

They record their own heartbeats ("Provinces backfill", "Canada backfill"),
never the weekly's. They hold the lock while they run, so the scheduled jobs
queue behind them (up to two hours): start a long one when the calendar is
quiet (`launchctl list | grep parlmonitor` and the plists list the times).
The GitHub dispatch forms still work, as a fallback.

**Keep hand-run backfills out of the overnight country-weekly window,
00:00 to 05:00 London.** The plists put these jobs there: Italy 01:00,
Croatia 01:30, Belgium 02:30 and Austria 03:00 on Saturdays; the Sunday pull
02:00 and Poland 04:00 on Sundays; the Monday publish 04:00 on Mondays;
Slovakia 02:00 on Tuesdays; Hungary 03:00 on Wednesdays; the Netherlands
03:00 on Thursdays; Australia 02:00 (and its session judge 03:10) on Fridays;
plus the US division watch at 01:40 and 04:40 and the Australian one at
01:20, Tuesday to Saturday. The lock is first in, first out, so a backfill
started there does not jump the queue, but every job that arrives after it
waits for all of it. A backfill should be finished, not just started, before
00:00: start it no later than midnight minus its `JOB_TIMEOUT`. Friday
night is the worst night: on 10 October the hand-run
`latam-courts-backfill` took the lock in the middle of the Saturday weeklies,
and Austria's weekly gave up after 7,200 s.

The scoping probes (`*-probe.yml`, `probe-hosts.yml`) stay on GitHub: they
exist to ask whether a site answers GitHub's runners, which only a runner
can answer. They are one-off; delete each once its collector is built.

### New Brunswick Hansard from the Library (16 November 2026)

legnb.ca publishes Hansard from session 58-3 (November 2016) on. The
Legislative Library emailed everything before that, 17 November 2009 (56-4)
to 2 November 2016 (58-2), as PDFs: 42 emails numbered #1 to #43 (#30 never
arrived), 412 sitting days, about 180 MB. Every session's sitting numbers run
without a break except 57-2 sitting 26 (11 April 2012), asked for again.

The PDFs live on the SSD in `~/runner/nb-library-hansard` (a top-level
`~/runner` folder symlinked to `/Volumes/M6 Mini SSD/runner`), never in
`data/raw` (30-day retention) and never in the repo. `ONE_OFF=nb-library`
runs `tools/nb_library_hansard.py --dir ~/runner/nb-library-hansard`
(`NB_LIBRARY_DIR` to point elsewhere), then New Brunswick's 5CA sheets. Days
are keyed as the weekly keys them (`nb-<legislature>-<session>-<date>`), so a
day is never stored twice; a later email's PDFs are added by copying them in
and running it again.

On 14 December 2026 the Library sent the 89 sitting days the site still
lacked (95 PDFs in nine emails: 2 November 2016 to 16 March 2018, and eight
days from 14 December 2018 to 13 June 2019); they sit in the same folder.
Loading them showed a fault: a one-column record that Word drew in many
pieces was taken for two columns and its lines cut in half, which had also
scrambled pages of days already read from February 2015 on. To read days
again after a reader fix, add `NB_LIBRARY_REREAD="2015-02-13 2016-11-02"`
(first and last day). The same run reads the list of members at the front of
a PDF when a division on that day has votes with no party at the vote (8 and 9
February 2018, and every division of 56-4 and the 57th, 2009 to 2014).

The reader (`src/ingest/prov_nb_library.py`) keeps
each turn in the language it was spoken: 15,372 of the 71,375 turns are
French, stored as `fr` and matched against the French layer. On the full
set 63,562 of the 63,600 member turns (99.9%) resolve to a member.

### Guatemala's Diario de Sesiones (19 November 2026)

congreso.gob.gt's robots.txt disallows `*.pdf`, and the Diario de Sesiones
(the plenary's verbatim record) is published only as PDF. The Congreso's
Unidad de Acceso a la Información Pública answered information request
727-2026 (Resolución 756-2026, 18 November 2026) with 68 SharePoint links to
"Diario Final" PDFs, February 2024 to September 2026. The cloud proxy refuses
SharePoint, so they were downloaded on the Mini on 19 November: 59 PDFs,
about 67 MB, 43 distinct sessions (a session that passed several decrees was
sent once per decree, byte for byte the same file). The 9 links to the
unit's own Documents folder answer with a sign-in page and are not
downloaded: so_46 and so_48 of November 2025, and so_33, so_42, so_45, so_47
and ss_04 of 2026; they need fresh share links from the Congreso.

The PDFs live on the SSD in `~/runner/gt-diarios` (a top-level `~/runner`
folder symlinked to `/Volumes/M6 Mini SSD/runner/gt-diarios`; `links.tsv`
and `results.tsv` beside them), never in `data/raw` and never in the repo.
`jobs/gt-diario-backfill.sh` runs `tools/gt_chamber.py --dir
~/runner/gt-diarios` (`GT_DIARIO_DIR` to point elsewhere) into `gt_speeches`
and `gt_record_reads` (the shared chamber layer, `src/chamber_store.py`), then
publishes the store. Its heartbeat is "Guatemala Diario backfill"
(`ON_DEMAND`). A session is keyed by its file name
(`gt/diario/so-44-2025-11-11`), so a copy is read once and a later batch is
added by copying the PDFs in and running the job again. The Diario prints
each vote's tally only, never the positions (they stay those
`tools/gt_rollcalls.py` reads), but it prints the text voted on: each vote
goes to `gt_diario_votes`, linked to `gt_divisions` by order and tallies
(docs/guatemala-scope.md).

### New Brunswick 56-4 (13 October 2026, branch `nb-56-4-gaps`)

A one-off of `jobs/prov-backfill.sh` (`ONE_OFF=nb-56-4`, no `PROVINCES`;
`MINUTES` at least 30). It runs, in order: `prov_collect.py --prov nb
--session 56-4 --since 2009-11-17 --until 2010-04-16` (the roster from the
Legislative Library's copy of the compiled Journal's members page,
`config/prov-nb-56-4/members.csv`; the 20 sittings of 2009 the 2010 backfill
never read; the sittings stored before 3 October 2026 or with a gap read
again; the Library's index of the 11 recorded votes checked against the
store); `prov_speeches.py --prov nb --session 61-2` for 28 May 2026 (the
Hansard legnb.ca re-uploaded complete on 9 October); `prov_collect.py` and
`prov_speeches.py --prov nl --session 50-1` for 3 October 2022 (complete,
NL Hansard); `prov_speeches.py --prov mb --session 43-1` for 10 May 2024 (no
sitting, Manitoba Hansard); then the 5CA sheets of nb, nl and mb, the raw
archive and the store. Expect in the log "nb roster 56-4: 55 member(s) from
the Legislative Library's copy" and "11 of the 11 recorded vote(s) in the
Legislative Library's index are stored". If the clock runs out first (bill pages
for the 2009 window are read too), run it again: nothing read cleanly is
fetched twice. On a scratch store all 11 divisions
tallied and 493 of 493 votes were attributed. 56-4's votes carry no party
(the existing known gap: no Hansard online for the session). The weekly
needs nothing new: from now on it also re-reads any NB Hansard day stored
unreadable whose file legnb.ca has since replaced
(`prov_nb_hansard.source_changed`). Run it once; a second run only re-checks.

## Later phases, set A (10 October 2026, branch `parity-phases-a`)

No new scheduled job and no new plist: each phase is a step in a weekly the
Mini already runs, so `ops/install_country_jobs.sh` is unchanged. After the
merge the runner picks them up on its next `git pull` (mini_run.sh does it).

| Phase | Where it runs | What the Mini does |
|---|---|---|
| FR5, the Senat | `jobs/fr-weekly.sh`, after `fr_rollcalls.py` (Saturdays) | `tools/fr_senat.py`: one 1-byte request for the Dosleg dump's headers; downloads the 16 MB zip only when it changed and the last download is six or more days old; about 15 seconds to load. Its own heartbeat "FR Senat". |
| NL4, the Eerste Kamer | `jobs/nl-weekly.sh`, after `nl_rollcalls.py` (Thursdays) | `tools/nl_eerstekamer.py`: eerstekamer.nl's vote pages, one a second, back to two weeks before the newest stored vote. The first run reads back to June 2023: 46 pages, about 3 minutes. Heartbeat "NL Eerste Kamer". |
| Australia's states and territories (13 October 2026, branch `states-au`) | `jobs/au-weekly.sh`, after `au_debates.py` (Fridays 02:00) | `tools/au_states.py`: eight sources, a few dozen requests and about two minutes in a sitting week, its own budget, 8 minutes since 13 October 2026 (`collector_budget.sh 480`), when four records sources joined (Victorian, South Australian, Tasmanian and ACT divisions, capped per run, newest first); the NSW Hansard backfill (2025 and 2026, 172 House sitting days, a few seconds each) and the records' backlogs drain over a few Fridays, each a [gap] line until done. Nothing to install. |
| IT3, the regional councils (12 October 2026, branch `regions-it`) | `jobs/it-weekly.sh`, after `it_rollcalls.py` (Saturdays) | `tools/it_regions.py`: about twenty requests, about 40 seconds, its own 5-minute budget. Nothing to install. |
| Belgium's communities and regions (13 October 2026, branch `regions-be`) | `jobs/be-weekly.sh`, after `be_rollcalls.py` (Saturdays) | `tools/be_regions.py`: about 30 requests, about 20 seconds, its own 5-minute budget. Nothing to install. |
| CH7, the cantonal parliaments (13 October 2026, branch `regions-ch`) | `jobs/ch-weekly.sh`, after `ch_rollcalls.py` | `tools/ch_cantons.py`: Zürich, Bern, Vaud, Ticino, Geneva; about 60 requests, three to four minutes (Geneva's search is slow), its own 7-minute budget. Nothing to install. Since 13 October 2026 Basel-Stadt and Thurgau come from data.bs.ch and data.tg.ch with written permission (members' votes included; Thurgau's first run on the Mini reads the legislature's votes, about a minute). |
| Senate amendment texts (12 October 2026, branch `senato-amendments`) | `jobs/it-weekly.sh`, after `it_regions.py` (Saturdays) | `tools/it_senato_amendments.py`: the Senate's AkomaNtosoBulkData repository on GitHub, one trees API request per act due plus new or changed raw files, its own 5-minute budget. Nothing to install; a `GITHUB_TOKEN` in `~/runner/env` is used if present, never required. |
| Polish sejmiki (13 October 2026, branch `regions-pl`) | `jobs/pl-weekly.sh`, after the chamber step (Sundays) | `tools/pl_regions.py`: fifteen voivodeship journals (30 JSON requests) and four sejmiki's registers (about 15 pages, Podkarpackie at its 3 s Crawl-delay), about a minute a week (three on the first run), its own 5-minute budget reserved out of the Sejm collector's. Nothing to install. |
| IT2, the Camera's SPARQL | `jobs/it-weekly.sh`, inside `it_rollcalls.py` | Nothing new to install. `IT_CAMERA_SOURCE=openpolis` or `camera` in `~/runner/env` overrides the default `auto`. |
| CH6, Swiss Italian texts | `jobs/ch-weekly.sh`, inside `ch_rollcalls.py` | A third language pass (22 more pages on a full read, a few on a weekly one). The first weekly after the merge reads every business's Italian record once (about 6,700 have one; Fragestunde questions mostly do not and are marked so). |
| Swiss IVG guard (11 October 2026, branch `ch-ivg-guard`) | `jobs/ch-weekly.sh` once with `CH_RECLASSIFY=true`, then `jobs/editions-session-judge.sh` | taxonomy-fr and taxonomy-it no longer read the Invalidity Insurance Act's "IVG" as abortion for `ch`. After the merge, once on the Mini (never while another job writes the store): `cd ~ && CH_RECLASSIFY=true JOB_TIMEOUT=5400 nohup ~/runner/parl-monitor/tools/mini_run.sh ch-weekly > ~/ch-reclassify.log 2>&1 &` (it re-reads the businesses, about two minutes, re-derives every division, and is otherwise the normal weekly, edition DM included). 14 divisions leave area 1 (22.062, 24.066, 24.078). The next editions-session-judge (Sunday 16:45 London) then prunes their 14 unsigned stance drafts (`--prune-off-ground`); to see it first: `python3 tools/country_5ca.py --cc ch --prune-off-ground --dry-run`. |
| SK6, Slovak bill documents | `jobs/sk-weekly.sh` (Tuesdays): documents get the first 10 minutes of the old 45-minute positions budget | The backlog by hand: `sk-docs-backfill` above, three runs. |
| P7, Slovak positions and document re-match (13 October 2026, branch `sk-positions`) | `jobs/sk-weekly.sh` (Tuesdays) as before; `SK_RECLASSIFY=true` now also re-matches every read print's bill documents from the raw archive (`tools/sk_rollcalls.py --reclassify`, offline; a print whose documents are not all archived on the machine keeps its stored areas) | The positions backlog by hand: `sk-positions-backfill` above. |


## Edition review window and edition publish (11 October 2026, branch `ukp-review-window`)

UK parity for the new country editions: Chris may cut or edit before an edition goes out (`src/edition_review.py`, `tools/edition_review.py`, `config/edition-review.yaml`; on by default for the fifteen own editions and the Latam monthly).

- **The weeklies no longer DM their edition.** `tools/<cc>_monitor.py --edition --dm` (and `tools/latam_monitor.py`) writes the edition as a draft, writes `reviews/<cc>-review-<date>.md` (`latam-review-<date>.md`) and records the window in `data/edition-reviews/<cc>-<date>.json`. Each own-edition weekly now commits `reviews` (`# mini_run: commit ... reviews`; the GitHub backups and Mexico's GitHub run add `reviews/`). A same-day rerun and the Sunday 16:45 session judge rewrite the draft and the review file, keeping every decision. `--no-review` sends at once, as before.
- **Reviewing:** edit the review file on main before the window ends: `DECISION: keep | cut | edit` with `TAKEAWAY:` per item, `NOTE:` for the edition, `PUBLISH: go | hold | now`. Unedited, it goes out unchanged.
- **The window:** 06:30 London the morning after the edition's date by default (Saturday weeklies on Sunday, Poland on Monday, Slovakia on Wednesday, Hungary on Thursday, the Netherlands on Friday, the Latam monthly on the 2nd). Per country in `config/edition-review.yaml` (`publish_at`, `after_days`, `review`).
- **New Mini job `edition-publish`:** `jobs/edition-publish.sh`, **06:31 and 21:10 London daily** (`ops/launchd/net.citizengo.parlmonitor.edition-publish.plist`, `JOB_TIMEOUT` 1800). `# mini_run: no-store`: it checks `data/edition-reviews/` first (`tools/edition_review.py --due`, exit 3 when nothing is due) and pulls the 895 MB store only when an edition is due; it reads the store and never publishes it. It renders each due edition with the review honoured, rewrites `editions/<cc>-monitor-<date>.md`, DMs Chris alone, marks the window sent, then creates or rewrites the week's ONE combined Asana reading task ("Read the country editions - w/c <Monday>", assignee "me" in the workspace, as the UK task; due the Friday). It needs `asana_pat` in `config/secrets.yaml` (or `ASANA_PAT`); without it the task is reported skipped and retried at the next send. A failed DM leaves the edition unsent for the next run. Mini only, no GitHub workflow; "Edition publish" in `tools/coverage.py` ON_DEMAND. Slots: clear of every job; the 06:20 Australia division watch (Tue-Fri) may hold the lock for a few minutes, the 06:40 vote briefs queue behind it for seconds, and 21:10 is before the 21:40 vote briefs and the 22:00 day sweep, more than half an hour from every session judge.
- **Not reviewed, still immediate:** the same-day vote briefs (`country_vote_briefs.py --send`, daily and in each weekly), the Latam instant alerts, the stance digest.
- **Install on the Mini** (after merge): `cd ~/runner/parl-monitor && git pull --ff-only && bash ops/install_country_jobs.sh` (it now lists `edition-publish`). Check: `python3 tools/edition_review.py --status`; a rehearsal that sends nothing: `python3 tools/edition_review.py --publish --dry-run --now 2026-10-12T06:31+01:00`.
- **If the Mini is down:** nothing is lost; the windows wait in `data/edition-reviews/` and the next run sends every edition then due. A weekly run by its GitHub backup opens its review the same way.

## Collector budgets leave room for the publish (11 October 2026, branch `do-sv-fixes`)

- **What broke:** the Dominican Republic's first backfill on the Mini (10 October) spent its fixed 45-minute collector budget, then the vote briefs, alerts, profiles, briefs and the publish ran past `JOB_TIMEOUT` (3600 s) and it was killed before it published. On the Mini the store upload alone takes 13 to 16 minutes (raw archive to store `published_utc` in the sidecars of the Mini's runs on 10 and 11 October: a 1.64 to 1.76 GB store), against about 40 seconds on GitHub.
- **The fix:** every country weekly's collector budget is `tools/collector_budget.sh <cap> "$SECONDS" [later]`: the smaller of the old cap and `JOB_TIMEOUT` less what the job has spent, less its own later budgeted steps, less 20 minutes for the publish and 5 for the unbudgeted steps. Under the hour that is about 35 minutes; a longer plist `JOB_TIMEOUT` gives back up to the cap. On GitHub the cap is unchanged. `tools/mini_run.sh` now exports `JOB_TIMEOUT`, so jobs see the real limit (Ireland's weekly had assumed three hours). The chamber step, Ireland's questions and debates and the US Congressional Record keep the same 20 minutes for the transfers on the Mini.
- **If the store keeps growing** and the upload passes 20 minutes, raise `PUBLISH_S` in `tools/collector_budget.sh` (and the `TRANSFERS` of `jobs/ie-weekly.sh` and `jobs/us-weekly.sh`).

## Words since the last vote for the new countries (11 October 2026, branch `ukp2-since-last-vote`)

No job and no Mini step: `tools/country_since_vote.py --cc nl|ch|at|fr|be` is a hand
command (docs/debate-pack-social.md, "Between votes, new countries"). It opens the store
read-only, so it runs while a weekly holds it, and writes only `data/briefs/<cc>-since-vote*.md`
(with `--write`) and a reads template (`--queue-out`). The optional profile section
(`tools/member_profiles.py <cc> --since-vote`) is not switched on in any weekly.

## Speech clips for the new countries (11 October 2026, branch `ukp-speech-clips`)

No job: `tools/country_clips.py` is a hand command (docs/debate-pack-social.md, "Speech
clips, new countries"). It reads the store read-only and writes only into
`data/clips/<pack>/`, so it is safe while a weekly holds the store, and it never posts.

- **The footage bundle is not installed** (checked over SSH, 11 October 2026: neither
  `/usr/bin/python3` nor `~/runner/venv` imports `faster_whisper`, and there is no
  `ffmpeg`). Step 3 of `tools/macmini_setup.sh` installs it (`pip install --user
  imageio-ffmpeg yt-dlp faster-whisper==1.2.1 av==18.1.0`); the UK's `social_cut.py` and
  `speech_cut.py` need the same. Run it from a session on the Mini, not over SSH by an agent.
- **av is pinned to 18.1.0.** av 19 removed `open(metadata_errors=...)`, which
  faster-whisper 1.2.1's `decode_audio` still passes, so every `[align]` probe printed
  "probe failed: open() got an unexpected keyword argument 'metadata_errors'" and nothing
  was cut (17 November 2026, Immigration and Asylum Bill pack). Don't upgrade av until a
  faster-whisper release drops that argument; step 3's import check fails on av 19+.
- **The multilingual Whisper model** (`small`, about 480 MB) is fetched by faster-whisper
  the first time a cut runs (the UK uses the English-only `small.en`). Run the first cut by
  hand so the download is seen.
- Fetched source footage is deleted after 30 days (`purge`, also run at the start of each
  cut); finished clips stay in the pack.

## Debate report for the new countries (11 October 2026, branch `ukp2-debate-report`)

No job: `tools/country_debate_report.py` is a hand command (docs/debate-pack-social.md,
"Debate report, new countries"). It reads the store read-only and writes only into
`data/debate-reports/<folder>/`. The Mini's part is the TRANSLATIONS, by the free session
judge on the work account's plan (no API key), run by hand in a session on the Mini (not
over SSH: the keychain), when a report is wanted:

    cd ~/runner/parl-monitor
    SESSION_JUDGE_PROMPT="$(python3 tools/country_debate_report.py --prompt)" \
      bash tools/session_judge.sh tools/country_debate_report.py 40 20 --report data/debate-reports/<folder>
    python3 tools/country_debate_report.py --report data/debate-reports/<folder> --render --dm

A report has a few dozen items at most (title, one passage per speaker, each vote's
question): they come out of the week's ~100 session items only when someone runs this.
Without the judge a person writes the translations into `translations.yaml` on any machine.

## France's HATVP declared interests, a monthly step of the France weekly (11 October 2026, branch `fr-hatvp`)

`tools/fr_hatvp.py` (`src/fr_hatvp.py`): the HATVP's declarations of interests and activities of sitting députés and sénateurs, the declarant's own items only, into `mi_interests` (source `fr-hatvp`) before the profiles read them.

- **No new plists, workflows or cron slots.** A step of `jobs/fr-weekly.sh` after member intelligence, only when the collector stored something (exit 0 or 3). A failure is a `[gap] fr-hatvp` line; last month's rows stand and the store is still published.
- **Monthly, and only when changed:** the tool does nothing until four weeks after its last check (`mi_downloads.last_seen`); then one conditional request (If-Modified-Since) on `declarations.xml`. A 304 costs nothing more; a change downloads the 79.5 MB XML and the 3.2 MB CSV and parses them in about two seconds. `--force` checks now.
- **Privacy:** the XML is never written to `data/raw` (it holds spouses' data and the archive is published); only the CSV's parliamentary rows are archived. Spouses', collaborators', free-text and asset sections are skipped at parse time and never logged.
- **Coverage:** `mi_downloads.last_seen` is watched (`tools/coverage.py`, cadence 31, grace 14); the log line `fr-hatvp:` says what was read, or "unchanged" / "not due".

## Spain's regional parliaments (12 October 2026, branch `regions-es`)

A step of the Spain weekly, **not a new job** (`jobs/es-weekly.sh`, Saturdays
08:30): `python3 tools/es_regions.py` after the Congreso collector, budget
300 s from `tools/collector_budget.sh` (the Congreso collector keeps it back).
It reads the BOE's open-data summaries since the last issue read and five
regional parliaments' bill lists (Andalucía, Canarias at its 3 s Crawl-delay,
La Rioja, Cantabria, the Corts Valencianes) into `esr_*`; measured from the
laptop, under a minute for a first run and about 4 s plus the BOE days for a
weekly one. Its gaps are `[gap]` lines; the store is still published. Nothing
to install. Details: `docs/spain-regions-scope.md`.

### Member portraits (12 October 2026)

One step in `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only), just before the vote pages: `tools/fetch_portraits.py` fetches the official photos of the members on each vote page, **only for countries whose photo licence is OK** (`docs/portraits-logos-licences.md`; now Brazil and Croatia), robots.txt obeyed, at most 150 a country a run, shrunk to 96 px with `sips` (macOS, so Mini only; GitHub's backup keeps the thumbnails already published). Cache `data/portraits/<cc>/` (gitignored, stays on the Mini runner clone), manifest `data/portraits/<cc>.json` (committed with data/). `tools/make_country_votes.py` then copies the on-page thumbnails to `partner_site/portraits/<cc>/`. No new job, no new slot, nothing to install beyond the usual `git pull`. First runs: Brazil's 690 members fill in about five Sundays, Croatia's 174 in two.

## Brief narratives: the session judge drafts the Campaigns Briefs (16 October 2026, branch `brief-narratives`)

Chris approved moving the brief narratives to the session judge. `tools/make_briefs.py` (Westminster) and `tools/de_briefs.py` (Germany) drafted twelve to fifteen prose fields per brief with the paid API (campaign name, the BBC-style Background with its bold labelled lines, ask, injustice, arguments, urgency, listen, outcomes, offline actions, TIM picks, image, RF#4/1 and RF#4/2 comments); PR #209 put that behind `BRIEF_NARRATIVE_PAID`. Now `tools/brief_narratives.py` queues them for Claude Code (`src/brief_narratives.py`): each item carries the builder's own `DRAFT_SYSTEM` and the exact payload the API was sent (`make_briefs.narrative_payload`), so the house style is unchanged. Narratives are stored in the `brief_narratives` table (one per slug, ever; `--redraft SLUG` clears one), and the builders use a stored narrative before anything else, exactly where the API reply went.

| Job | Mini (launchd, London time) | Cap | `JOB_TIMEOUT` | Heartbeat (ON_DEMAND) |
|---|---|---|---|---|
| `brief-narratives` | Sundays **18:15**: after the UK session judge (12:30) scores the week's items and the editions session judge (16:45, about 15 minutes); before the German weekly (20:00, builds the German briefs) and the Monday publish (04:00, builds the UK briefs) | `BRIEF_NARRATIVE_MAX` 6 a week, **one brief to a session** (`CLAUDE_ROUND_TIMEOUT` 780 s) | 6000 | "Brief narratives" |

- **Order:** new Westminster subjects, new German subjects, then the **backfill**: live briefs (UK pending review, German drafts) that shipped with placeholders and whose subject is still current. A backfilled brief is re-rendered in place (no new Asana task, status kept); a UK sheet already on Drive is marked `narrative_rewrite = 'due'` and Monday's `publish_briefs_to_drive.py` refills it **only if its last editor is the service account** (otherwise "held", and the narrative waits in `briefs/<slug>.md`). A refused item goes to the back of the next week's queue.
- **Strict on the way back:** one answer per id; marker lines only, each field once, no unknown or empty field; every field but `addressee` and `tim`; length limits; British spelling (unless the record uses the word); no em dashes, no markdown headings; the campaign name opens "Tell ", the Background carries its five labelled lines, RF#4 comments their Score and Backlash lines; a Background quotation of six words or more must be in the record, and TIM ids in the candidate list.
- **Count:** `python3 tools/brief_narratives.py` prints the live briefs, how many show the placeholder (to backfill, or stuck because the subject has closed), and what is pending. On 16 October 2026 (store `12dfcd342515`): 55 live briefs, none showing the placeholder (the gate landed that day, before any brief run), nothing pending.
- **Install on the Mini** (after the merge): `cp ops/launchd/net.citizengo.parlmonitor.brief-narratives.plist ~/Library/LaunchAgents/ && launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.brief-narratives.plist`. First run by hand: `cd ~ && JOB_TIMEOUT=6000 ~/runner/parl-monitor/tools/mini_run.sh brief-narratives`.

## GOV.UK backfill, by hand (18 October 2026, PR #233)

After the GOV.UK collector began reading every department and each publication's text, one longer run puts the weeks before it on the store (the FCDO's 24 September CHOICES press release first). Not scheduled; the Sunday pull is the feed.

    cd ~ && GOVUK_SINCE_DAYS=30 nohup ~/runner/parl-monitor/tools/mini_run.sh govuk-backfill \
      >> ~/runner/logs/govuk-backfill.log 2>&1 &

- **Cost:** about 3,000 Content API reads for 30 days, four at a time, 15 to 20 minutes. Keep it out of the overnight country-weekly window (about 00:00 to 05:00 UTC).
- **Heartbeat name:** "GOV.UK backfill" (`tools/coverage.py` ON_DEMAND), never the Sunday pull's.
- **Rerunning is safe:** upserts; a text already read and unchanged is skipped (`govuk_text_reads`).

## Stall watch: a run that never ends is DMed (20 October 2026, branch `stall-alert`)

`tools/mini_run.sh` DMs only when it reaches a `FAILED at` line. A run that never reaches that line or its `done` line says nothing at all. Examples: a wrapper killed by a reboot, a `git fetch` or store pull hanging on the Mini's Wi-Fi, or a job whose python child outlives the perl alarm and keeps the `tee` pipe open. While that run holds the lock, every later job queues behind it, and for three hours its `MINI_RUN_` marker makes the GitHub backup skip the slot.

- **What it catches** (`tools/stall_check.py`):
  - any job whose latest run has a start line but no `done` or `FAILED` line once it is past `JOB_TIMEOUT` + 30 minutes. The time counts from the start line. A run that logged "queued for the lock" also gets `LOCK_WAIT`, because it may wait that long and then fails loudly. The lock holder's time counts from when it took the lock.
  - any job holding `~/runner/locks/state` past `JOB_TIMEOUT` + 30 minutes. The start time is the pid file's mtime. This is caught whatever the logs say.
- **Timeouts:** `JOB_TIMEOUT` comes from each job's plist in `ops/launchd`, or 3600 if the plist sets none. A job with no plist is a hand-run backfill or one-off, and its `JOB_TIMEOUT` is recorded nowhere, so it gets four hours. The margin is `STALL_MARGIN` (seconds). Each line also says whether the process is still alive (hung) or gone (died without a word).
- **Where it runs:**
  - `tools/stall_watch.sh` runs at :20 and :50 every hour from its own plist. It deliberately bypasses `mini_run.sh`, so it never queues for the lock it watches. It reads logs and the lock and writes nothing but `~/runner/stall-watch.json`, which is outside the clone. It DMs Chris once per stalled run, and again every six hours while the stall lasts, through `tools/alert_failure.send`.
  - The daily health summary lists stalled runs first under "Stalled Mini runs".
- **Replay:** `python3 tools/stall_check.py --logs <copy of ~/runner/logs> --now 2026-10-18T21:00:00Z` reads the logs as they stood at that time. Over 11 to 20 October it finds no stalls. Every run in that window ended with `done` or `FAILED`, including de-weekly on 18 October, which failed at "update clone" behind the stranded fr-weekly files and DMed.
- **Install on the Mini** (after the merge, once the runner clone has pulled main): `cp ops/launchd/net.citizengo.parlmonitor.stall-watch.plist ~/Library/LaunchAgents/ && launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.stall-watch.plist`. Its output goes to `~/runner/logs/stall-watch.log`, one line per look.

## Member photos for the member cards (22 October 2026, branch `member-photos`)

Chris: "Build the same member cards for every country." The card shows each member's official portrait, as the UK card does, but nothing is hotlinked: `src/member_photos.py` downloads each sitting member's photo once, shrinks it to a 120 px JPEG and keeps it in the raw archive; the deploy packs one file per country.

| Job | Mini (launchd, London time) | GitHub backup (UTC) | Gate |
|---|---|---|---|
| `member-photos` | Tuesdays 14:10 (`ops/launchd/net.citizengo.parlmonitor.member-photos.plist`, `JOB_TIMEOUT` 3600) | Tuesdays 13:10 (`.github/workflows/member-photos.yml`) | `MINI_LAST_MEMBER_PHOTOS` |

- **What it runs:** `jobs/member-photos.sh` (one script, two callers): `tools/raw_state.py --pull`, `tools/member_photos.py fetch --budget-seconds` (what `tools/collector_budget.sh` leaves, at most 35 minutes; every country side by side, each on its own hosts' throttle and Crawl-delay), then `tools/raw_state.py --push`. Exit 3 from the fetch (members left for next week, a refusal) is a `[gap]` line and the run is still published.
- **What it writes:** thumbnails under `data/raw/member-photos/<cc>/` (published as one `raw-member-photos.tar` asset), and the manifests `data/member-photos/<cc>.json`, committed with `data/` by `mini_run.sh`. It reads the store and never writes it (no `db_state.py --push`).
- **Only what is due:** new sitting members, a source index naming a different portrait, photos older than 180 days, members without a photo last checked over 30 days ago, and any manifest row whose thumbnail is missing locally. A first read of every country took 30 minutes from the laptop on 22 October 2026 (4,634 photos), so the archive fills in one or two Tuesdays (at most 400 a country a run); after that a run takes minutes.
- **The deploy** (`jobs/deploy-tracker.sh`, "the member photos packed"; on the Mini since 22 October 2026) writes `partner_site/member-photos/<cc>.json` and `partner_site/photo-credits.html` after pulling the raw archive (both gitignored), and prints the deploy's size line.
- **Held, never asked:** the routes with a `hold` in `src/member_photos.ROUTES`, and the hosts in `HELD_HOSTS` (ourcommons.ca, noscommunes.ca, parl.ca, senato.it, aph.gov.au) on any machine; the hcdn.gob.ar hosts except from the Mini's scheduled run.
- **Install on the Mini** (after the merge, once the runner clone has pulled main): `cp ops/launchd/net.citizengo.parlmonitor.member-photos.plist ~/Library/LaunchAgents/ && launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.member-photos.plist`.

## The history backfill to 2010, by hand, a country and a kind at a time (23 October 2026)

Chris, 23 October 2026: "Can we backfill everyone back to 2010?" ... "I mean votes and everything we record". One framework for every country and kind: `tools/history_backfill.py` (`src/history_backfill.py`, the plans in `src/history_plans.py`), run on the Mini through `jobs/history-backfill.sh`. No plist, no workflow: Claude or Chris starts it, repeatedly, until `--status` says nothing is left.

    cd ~ && HB_COUNTRY=pl HB_KIND=votes JOB_TIMEOUT=15600 nohup \
      ~/runner/parl-monitor/tools/mini_run.sh history-backfill \
      >> ~/runner/logs/history-backfill.log 2>&1 &

- **What it runs:** the country's existing collector, one period at a time (a term, a legislature, a session, a year), newest first, with the argument that selects that period (`pl_rollcalls.py --term 8`, `ie_rollcalls.py --dail 32 --seanad 25 --since ...`). The collector's own storage rule stands: only items on our ground where the weekly applies it, every division and the roster where the weekly keeps them.
- **Resumable:** `history_backfill_progress` (a row per country, kind and period). A period is done only when its collector exited 0 and did not say it stopped early ("time budget ... reached", "next run"); every later run skips it. The last line of a run names the periods left.
- **Pacing** (`src/http.Pacing`, set for the collector by environment): 2 s between requests to one host at least; 5 s or more for a host that refused us before (the Bundestag, the Italian Senate) or whose terms say so (abgeordnetenwatch, Crawl-delays); never the Canadian House's hosts or aph.gov.au; at most `--host-cap` (6,000) requests to one host in a run; a 429's Retry-After honoured and retried once; the breaker closes a host at its first or second refusal and the run stops there. One subprocess at a time.
- **What is left, what it costs, what we hold:** `python3 tools/history_backfill.py --status`, `--estimate` (requests, hours at the pace, runs of 240 minutes, days at one a day) and `--inventory` (the store's earliest date and rows per country and kind beside the plan's "source offers from").
- **Heartbeat name:** "History backfill" (`tools/coverage.py` ON_DEMAND), never a weekly's.
- **Written questions and answers** (part b): the collectors store the questions on our ground, as the weeklies do, and the country's answer reader (`tools/pq_answers.py`) runs after the periods in the time left, newest first. The Netherlands and Brazil read a year at a time through `src/chamber_store`'s new `--until` (a past period's end; such a run leaves the weekly step's heartbeat alone). `--estimate` lists the countries that need code first (France, Poland, Italy, Portugal, Belgium, Croatia, Hungary, Slovakia, EU, Spain, Switzerland, Peru: each collector hard-codes its current term).

- **Repairs queued in the plan (29 October 2026).** Australia's votes periods are now `<parl>-<chamber>-r2`: the first pass ran with `--no-members` and stored every 42nd-45th division without the votes of members gone before 2019 (4,822 divisions); r2 pulls every office spell and `--refill` re-reads only the short days. Belgium's `legislature-<N>-names` periods pull each legislature's member list (for `be_member_terms`) and run `be_rollcalls.py --reresolve`, which ties the 25,155 stored votes no member matched, offline. Run them as any period: `HB_COUNTRY=au HB_KIND=votes` and `HB_COUNTRY=be HB_KIND=votes`.

- **Belgium drains nightly (30 October 2026, Chris: "build all three as a PR").** Every sitting of the 52nd-55th legislatures was stored by the first runs; what is left is about 12,200 dossier pages on www.lachambre.be (5 s Crawl-delay; 100 a legislature a run, because the Chamber reset our connections after about 520 requests in 46 minutes on 9 October). Before, a period that stopped at that cap ended the whole run with nearly four hours unused, so each run did one legislature and the names periods never came up. Now: the names periods run first; the plan's `drain_cap` (450) lets the run go on to the next legislature after a capped one, and is the most requests to one host the run sends (a cap reached is a stop, not a refusal: exit 0); `be_rollcalls.py` asks nothing a closed legislature cannot change (no re-read of its last sittings, no recent-documents page, its dossier index once stored; `--reindex` reads it again). About 412 requests and 35 minutes a night. The slot: `ops/launchd/net.citizengo.parlmonitor.be-history-drain.plist`, 02:15 London Sunday to Friday, `HB_SKIP_WHEN_DONE=1` (`tools/history_backfill.py --left` exits 4 when nothing is left: no pull, no publish). Install after merge: `cp ~/runner/parl-monitor/ops/launchd/net.citizengo.parlmonitor.be-history-drain.plist ~/Library/LaunchAgents/` then `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.be-history-drain.plist`. When the log says "nothing left for be votes", bootout and delete it. **Done 13 November 2026**: the log said "nothing left for be votes" every night, so the plist is removed from ops/launchd and booted out on the Mini; `jobs/history-backfill.sh` stays for on-demand runs.

## EU same-day second pass (25 October 2026)

Chris: "Add a same-day second pass for the EU". `jobs/eu-second-pass.sh` runs Saturdays 17:00 London (`ops/launchd/net.citizengo.parlmonitor.eu-second-pass.plist`, time limit 45 minutes), six hours after the EU weekly. It reads that morning's `logs/eu-weekly.last` and does nothing unless the run was refused or failed a read (RobotsRefused / "host skipped this run", HTTP 429 or 5xx, "fetch failed after", a member-intel gap). Then it re-runs the three EU reads a refusal can empty (amendment texts, Commission answers, member intel), re-renders the MEP profiles and publishes the store; no edition, DM or vote briefs. Why: on 24 October data.europarl.europa.eu answered its robots.txt with 429, so 527 amendment texts went unread, and the declarations API's 500s took the intergroups down (#477). Within a run nothing is retried; this asks once more, hours later. No GitHub workflow; listed in `tools/coverage.py` ON_DEMAND (a quiet Saturday publishes nothing). Install on the Mini after merge: `cp ops/launchd/net.citizengo.parlmonitor.eu-second-pass.plist ~/Library/LaunchAgents/` then `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.eu-second-pass.plist`.

## Country biographies, monthly and by hand (9 November 2026, branch `claude/project-thread-2x31tx`)

    ~/runner/parl-monitor/tools/mini_run.sh country-bios

- **What it does:** `jobs/country-bios.sh` runs `tools/fetch_bios.py --countries`: each country edition's members matched to one Wikidata item (`src/country_bios.py`: the member-photo chambers' own matching, Canada's House by riding, and for the other countries the holders of the country's legislative positions by name, only where one item and one member fit), then born, educated at, occupations and the lead of the member's Wikipedia article (English, else the country's own language). Kept in `data/bios-countries.json`, committed by `mini_run.sh` with `data/`; the Biography tab of `/<edition>/politicians/...` shows it at the next deploy.
- **Narrower runs:** `BIOS_ONLY=pl,fr` (country codes), `BIOS_LIMIT=20` (Wikipedia summaries this run).
- **Monthly:** the 5th, 15:00 London (`ops/launchd/net.citizengo.parlmonitor.country-bios.plist`, time limit 2 hours). Install on the Mini after merge: `cp ops/launchd/net.citizengo.parlmonitor.country-bios.plist ~/Library/LaunchAgents/` then `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.country-bios.plist`. The site shows a run's result at the next deploy (the Monday publish).
- **No workflow, no heartbeat:** it reads the store and never writes it. A member's entry is only ever replaced, so a country or chamber whose pull fails keeps last run's entries (`[gap] bios` lines say which).

## Vote tables stored as numbers, once by hand (12 November 2026, branch `claude/project-thread-2rdixy`)

Chris's efficiency list, item 5. `src/vote_intern.py` stores a vote table as
integers pointing into one dictionary of the country's strings
(`<table>_n` and `<cc>_vote_keys`), and keeps the old name as a VIEW with the
old columns, so readers are untouched; INSTEAD OF triggers let the writers'
INSERT / INSERT OR REPLACE / DELETE work as before (an UPDATE fails loudly).
Italy's `it_votes` first. Measured on the 11 November store: it_votes plus its
member index 286 MB -> 110 MB, the "it" shard 22 MB compressed; the
conversion takes about 50 s. A full read of the view is slower (12 s against
3 s for 3.9 million rows); lookups by vote or member are as fast as before.
Publish row checks count the number table, not the view.

- **`jobs/votes-intern.sh`, run once by hand, not scheduled:**
  `tools/votes_intern.py --dry-run`, then `tools/votes_intern.py` (one
  transaction per table, every row read back through the view and compared by
  sha256 in key order, then VACUUM), then `db_state.py --push`. Heartbeat
  "Votes intern" (`tools/coverage.py` ON_DEMAND). Idempotent.

      cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh votes-intern \
        >> ~/runner/logs/votes-intern.log 2>&1 &

- A store built from scratch is already in the new form (`src/it_store.py`).
  Shards carry the view and its triggers in the country's shard
  (`tools/store_shards.py`); the MCP sync copies the view under its old name
  and leaves the number table and dictionary out (`tools/mcp_sync.py`).

## Efficiency round 3 (12 November 2026, Chris: "Do 1, 2, 4 and 5")

- **Every big vote table stored as numbers** (`src/vote_intern.SPECS`):
  it, br, pl, fr, be, au, es, ch, gt, us, cl, nl, eu, sp. Measured on a copy
  of the 11 November store: 1,343 MB to 549 MB, 4 minutes, every row checked.
  `prov_votes` stays a plain table (its writers UPDATE rows in place) and
  `sk_votes` already holds integers. Writes go through the view's triggers:
  about 3 s per 100,000 rows against 0.2 s. On the Mini, run
  `jobs/votes-intern.sh` once more after this change: it converts every table
  still in the old form and skips Italy.
- **Read-only jobs run beside the writers** (`# mini_run: read-only`: health,
  coverage, mcp-sync). They use their own clone, `~/runner/readonly`
  (cloned on the first run), and their own lock and queue
  (`locks/state-readonly`, `locks/queue-readonly`). They pull the published
  store into that clone, about 3 GB of disk. Coverage commits its
  `data/coverage-state.json` from there with the usual pull-rebase-push.
- **The deploy times every step** (`t` in `jobs/deploy-tracker.sh`): each
  line logs `[time] Ns <step>`, and the slowest ten are listed before the
  upload and at the end.
- **The French bulk zips are archived only when their content changed**
  (`tools/fr_rollcalls.get_zip`, table `fr_bulk_seen`): the digest is over
  each member's name, CRC and size, so a zip rebuilt nightly with the same
  files is not archived again.


## Backfills yield the lock (12 November 2026)

Chris: "Do that fix now". A hand-run Nova Scotia backfill (MINUTES=240) held the writers' lock from 10:37 to 13:05, and the deploy and the Sunday pull queued behind it gave up after mini_run's two-hour wait.

- **What yields:** any job named `*-backfill`. mini_run exports `MINI_YIELD_QUEUE` (the writers' queue). Every `src/drain.py` Budget then counts as spent once a job that is **not** a backfill waits there. The check runs every 30 s, and each budget check in a collector sees it. Shell loops can ask too: `python3 tools/mini_yield.py` exits 0 when the job should yield, and prov-backfill checks between days and between provinces.
- **What happens:** the backfill stops as if its clock had run out, so the rest stays owed. It publishes what it read and exits. mini_run then (on any exit, a failed one too) starts it again in a session of its own, with the same environment, so it queues behind the waiting job (step 5c, `yielded to <job>; queued again`). A chain re-queues at most `MINI_YIELD_MAX` (8) times.
- **To hold the lock** (a night run nobody waits on): `MINI_YIELD=0`.
- A waiter script that re-runs a backfill itself (e.g. `~/runner/cache/*_waiter.sh`) is no longer needed for this, because the re-queue is automatic.

## The deploy no longer pulls the UK feeds (12 November 2026)

Chris: "Build 4". The first timed deploy (12 November, 42.5 min) showed:
- the UK `--if-empty` pulls took 1,650 s (judgments 325, councils 226, calls for evidence 218, committees 193, seat results 173, EDMs 138, statements 125, ministers 104, SIs 99);
- all the page building together took under 3 minutes.

The pulls ran only because the Sunday pull had not stored those tables since 25 October. The deploy never publishes the store, so every deploy fetched them again and threw them away.

- **Deploy:** `uk_pull` in jobs/deploy-tracker.sh skips those 11 pulls and says so. `DEPLOY_UK_PULLS=1` brings them back for one run. A page whose table is empty shows what the store holds.
- **Filling the tables:** the Sunday pull, and once by hand `jobs/uk-fill-backfill.sh`. That job runs the Sunday pull's later steps (judgments, committees, councils, elections and SIs with `--if-empty`, then APPGs, interests, division rolls, petitions, GOV.UK and the statistics calendars) and publishes. It is a backfill by name, so it yields the lock.
  `cd ~ && JOB_TIMEOUT=7200 nohup ~/runner/parl-monitor/tools/mini_run.sh uk-fill-backfill >> ~/runner/logs/uk-fill-backfill.log 2>&1 &`
- **The hand Sunday pull of 12 November** stopped after 33 minutes because it ran with mini_run's default `JOB_TIMEOUT` of 3600. The plist gives 5400. When running it by hand, set `JOB_TIMEOUT=5400`.

## More of the lanes: smaller saves, one git copy, chains and GitHub halves (14 November 2026)

Chris: "Build all of this".

- **A save exports only the shards it touched.** `tools/collect_stage.py save`
  writes the tables the merge wrote to `<stage>/.tables`, and
  `tools/collect_save.sh` hands it to `db_state.py --push` as `SAVE_TABLES`.
  The save's store was just pulled as the published one, so only the shards
  holding those tables, and `runs` (the heartbeat, and since this change the
  merge's ledger `_delta_applied`), are exported; every other shard stands
  as published. After the export, a table in an untouched shard whose row
  count differs from the published record means something else wrote the
  store, and every shard is exported after all (`a shard the save did not
  touch changed`). Log line: `save: exporting N of 48 shards (...)`.
- **One git copy.** Every other clone (lanes, judge, read-only, deploy)
  borrows the writers' clone's git objects (`objects/info/alternates`;
  mini_run step 2a) and keeps only what it fetched since. An existing clone
  is converted once on its next run (`git objects now borrowed from the
  writers' clone (N of its own)`); a new one is cloned with `--reference`.
  **Never delete or re-clone `~/runner/parl-monitor` alone**: delete the
  other clones with it (they re-clone on their next run). `MINI_SHARED_GIT=0`
  turns it off for new runs.
- **The evening chain and the overnight watch collect in a lane.** Their
  members' publishes were already deferred to the chain's end; in a lane
  they go to the save. The overnight watch reads no store: in its lane the
  store copy is dropped, and its save publishes the raw archive and its
  briefs, not the store.
- **Argentina, Brazil and US weeklies collect in a lane, GitHub halves
  included.** In a lane, `tools/github_half.sh` dispatches the half with
  `stage_only=true`: GitHub collects on a copy with change capture on
  (`collect_stage.py begin`, `COLLECT_PHASE=collect`), publishes and commits
  nothing, and uploads its change as the artifact `half-stage` (kept 3
  days). The lane downloads it into the job's stage folder, does not pull
  the store, and carries on; the save merges both changes. Under the lock
  (`MINI_COLLECT=0`) the half publishes as before.

Tests: `tests/test_store_shards.py` (save exports), `tests/test_collect_stage.py`,
`tests/test_mini_run_shared_git.py`, `tests/test_collect_marks.py`,
`tests/test_github_half_stage.py`.

## The runner on the external SSD (14 November 2026)

Chris added a 1 TB SSD ("M6 Mini SSD", APFS, on a Satechi dock; about 1 GB/s
writes) and chose to move all of `~/runner` to it: the internal disk had 15
GB free, and APFS clones (lanes, the store copy, raw) only stay free within
one volume, so the runner's data moves whole.

**The layout (15 November 2026).** `~/runner` is a real folder on the
internal disk. `~/runner/logs` is a real internal folder; every other entry
(`parl-monitor`, `judge`, `locks`, `venv`, `env`, `cache`, `collect-stage`,
the lanes, ...) is a symlink into `/Volumes/M6 Mini SSD/runner`, and the
SSD's `logs` links back to the internal one. No plist, `~/runner/env` line or
venv path changes. Two macOS privacy rules decide this shape, both learnt on
15 November, when the move first made `~/runner` one link to the SSD:

- **launchd opens each job's log itself, before bash starts, and macOS
  refuses launchd an external volume.** With the logs on the SSD every slot
  failed at once with `last exit code = 78: EX_CONFIG` ("Unable to open
  stdout path ... Operation not permitted" in the system log) and wrote no
  log line of its own. Hence logs stay internal.
- **bash started by launchd needs Full Disk Access** to read the SSD. Without
  it, its `ls`/`cat` of the lock queue come back empty (the errors go to
  /dev/null), so every job waits in silence for its lock until LOCK_WAIT.
  Granted once, at the Mini: System Settings > Privacy & Security > Full Disk
  Access, +, Cmd-Shift-G: `/bin/bash`, `/bin/zsh`, `/usr/bin/perl`,
  `/Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14`. A
  TCC refusal shows in `log show --last 30m --predicate 'subsystem ==
  "com.apple.TCC"'` as `kTCCServiceSystemPolicyRemovableVolumes`.
- A new top-level folder made in `~/runner` lands on the internal disk. So
  `mini_run.sh` makes a new lane (judge, read-only, deploy, collect,
  backfill) beside the writers' clone's target on the SSD and links it into
  `~/runner` (15 November: `lane-deploy`, made before this, took 13 GB of
  the internal disk). The deploy's pulled-store copy sits in its clone's
  `.git`, beside the store. Anything else new goes on the SSD by hand
  (`mkdir` there, `ln -s` into `~/runner`).
- The lanes' disk floor (`MINI_COLLECT_MIN_FREE_GB`) and `tools/disk_check.py`
  measure the volume of `~/runner/parl-monitor` (the SSD), not of `~/runner`.
  The check also DMs when the internal disk is under 12 GB
  (`DISK_WARN_INTERNAL_GB`).
- **A trial copy of the store (9 GB) goes on the SSD, cloned with `cp -c`,
  never in `~/runner`.** On 15 December 2026 two trial copies in a folder made
  in `~/runner` filled the internal disk, and eight jobs stopped with "no space
  left on device". `tools/raw_state.py` now downloads archives into
  `data/.raw-scratch` beside the raw archive, not `/tmp`.

**Run the whole sequence as one script on the Mini** (`nohup`, log on the
internal disk, `resume` in a trap), never step by step from another machine:
on 14 November the pause took the last lock at 23:28, the Air driving it had
slept, and every job failed at the lock until 07:33.

The move, in a quiet slot (nothing in a lane), after Full Disk Access:

    cd ~ && git -C ~/runner/parl-monitor fetch -q origin main
    for f in mini_pause.sh move_runner_to_ssd.sh; do
      git -C ~/runner/parl-monitor show origin/main:tools/$f > ~/$f; done
    bash ~/mini_pause.sh pause 14400    # waits for running jobs; holds every lock
    bash ~/move_runner_to_ssd.sh check
    bash ~/move_runner_to_ssd.sh go     # copy, verify, keep ~/runner.internal, link
    bash ~/mini_pause.sh resume
    # at the Mini, once (launchd refuses this from Claude):
    launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.ssd-watch.plist

- `tools/mini_pause.sh` holds every lock (writers', judge, read-only,
  deploy, each lane) as it comes free, with a live `sleep` as the holder,
  and never stops a running job. Jobs that start meanwhile queue and run on
  `resume`; one that waits longer than its LOCK_WAIT (2 h) gives up with its
  usual DM.
- `move_runner_to_ssd.sh go` copies with `ditto`, leaving out the lanes and
  the read-only clone (they rebuild on their next run, borrowing the
  writers' git objects; the judge clone is copied, since two plists run its
  own `mini_run.sh`), checks entry counts and the store's sha, makes the
  lane folders on the SSD, renames `~/runner` to `~/runner.internal`
  (nothing is deleted) and builds the internal `~/runner` of links above.
  `back` switches to the internal copy again (the split folder is kept as
  `~/runner.split-<time>`).
- **The SSD watch** (`tools/ssd_watch.py`, plist `ssd-watch`): every ten
  minutes, from `~/Library/Application Support/parl-monitor` on the internal
  disk with its own copy of the DM token, it DMs when `~/runner` is not
  reachable (dock unplugged, SSD not mounted after a restart: every job then
  fails before it can say so), again every six hours, and once when it is
  back. External APFS volumes mount at login: the Mini must log in after a
  restart, as it already must for the launchd jobs.
- Delete `~/runner.internal` only after a day of clean runs, with Chris's go.

Tests: `tests/test_ssd_move.py`.

## Secrets from Proton Pass (22 November 2026, branch `chore/mini-secrets-from-pass`)

Chris: "Yes, as proposed". Proton Pass (the CitizenGO vault) is the source of truth for the
Mini's secrets, as it already is on the laptop (`tools/secrets_from_pass.sh`). The jobs do not
change: they still read `~/runner/parl-monitor/config/secrets.yaml`, `~/runner/env` and
`config/google-service-account.json`. `tools/mini_secrets.sh` rebuilds all three from Pass at
the start of every `tools/mini_run.sh` run, before `~/runner/env` is sourced. It runs only
while the marker `~/runner/secrets-from-pass` exists.

- **Templates (in the repo, no values):** `config/secrets.yaml.tpl` (shared with the laptop),
  `config/runner-env.tpl` (the secret lines of `~/runner/env`, `NAME='{{ pass://... }}'`) and
  `config/google-service-account.json.tpl`. The plain, non-secret lines of `~/runner/env`
  (HC_* heartbeats, RUNNER_REF, IT_CAMERA_SOURCE, VERCEL_ORG_ID, PASS_PAT_EXPIRES, ...) live in
  `~/runner/settings`, written in front of the secrets. **Never edit `~/runner/env` by hand
  again**: change `~/runner/settings`, or the item in Pass, then
  `tools/mini_secrets.sh --force`. A new secret is a Pass item plus a line in
  `config/runner-env.tpl` (merged to main).
- **Unattended login:** a read-only Proton Pass personal access token, scoped to the CitizenGO
  vault, sits in the Mini's login Keychain (service `parl-monitor-pass-pat`). launchd jobs can
  read it; SSH logins cannot, so a hand run over SSH says so. A PAT session lasts 2 hours and
  cannot be locked, so the script logs in again whenever `pass-cli info` fails. The PAT goes
  through `PROTON_PASS_PERSONAL_ACCESS_TOKEN`, never `--pat`, so `ps` cannot show it. The
  runner's pass-cli session lives in `~/runner/pass-session` (700). A copy of the PAT is kept
  in Pass as "Proton Pass PAT – Parl Monitor Mac Mini", and its expiry date is
  `PASS_PAT_EXPIRES=YYYY-MM-DD` in `~/runner/settings`. The 07:30 health DM warns 14 days
  ahead.
- **Pass unreachable** (an outage, an expired or revoked PAT, a missing item): the live files
  stay as they were (the last good copy), a DM goes out once a day ("Mini: secrets from Proton
  Pass", with the reason, which never contains a value), and the job carries on. The health DM
  also warns while the last rebuild has failed or is over a day old. State:
  `~/runner/secrets-state/` (`last-good`, `last-error`, `alerted`).
- **Rebuilt at most every 15 minutes** (`MINI_SECRETS_FRESH`), one rebuild at a time
  (`~/runner/locks/pass`). Writes are atomic, mode 600, through any link to the SSD.
- **The first rebuild** copies the hand-made files to `~/runner/pre-pass-backup/` (700).
  Delete that folder after a clean week.
- **Check without writing:** `tools/mini_secrets.sh --check` renders to a temp folder and
  compares by meaning (YAML and JSON parsed, the env file as the variables it sets). It prints
  key names only, and exits 2 when anything differs.
- **Adding an item from a value already on the Mini**, never printed:
  `python3 tools/pass_item_from_value.py --title "<What> – Parl Monitor" --env-file ~/runner/env --name NAME`
  (or `--yaml-file ... --key ...`, or `--file ... --json`; `--dry-run` reports the length
  only). It needs Chris's own interactive `pass-cli login`, not the read-only PAT.
- **Rollback:** `rm ~/runner/secrets-from-pass`. The files stay as last rendered.

Setup, once, at the Mini's own screen (the Keychain):

    brew install protonpass/tap/pass-cli
    pass-cli login                                   # Chris, interactive, to create items
    read -rs PAT; security add-generic-password -a "$USER" -s parl-monitor-pass-pat -w "$PAT"; unset PAT
    ~/runner/parl-monitor/tools/mini_secrets.sh --check    # must say "identical" three times
    touch ~/runner/secrets-from-pass                 # the switch, between runs

What the Mini held on 22 November 2026, mapped by key name only:

- **Pass items to create** from the Mini's own values (`tools/pass_item_from_value.py`,
  `--env-file ~/runner/env`): "Hungary W-API token – Parl Monitor" (`HU_WAPI_TOKEN`),
  "Slovakia parlamentsr API key – Parl Monitor" (`SK_PARLAMENTSR_KEY`), "Sync database DSN –
  Parl Monitor" (`PM_SYNC_DSN`, the live-sync database for `tools/mcp_sync.py`), and
  "Google service account – Parl Monitor Drive" (`--file config/google-service-account.json --json`).
- **`~/runner/settings`**, the plain lines: `CLAUDE_MODEL`, `DB_STATE_SHARDS`, `RAW_KEEP_DAYS`,
  `VERCEL_API_DEPLOY`, plus `PASS_PAT_EXPIRES`.
- **Not in `~/runner/env`:** `ANTHROPIC_API_KEY` and `SLACK_BOT_TOKEN`. The jobs read both
  from `config/secrets.yaml` (`src/publish.py`), and an API key in the runner's environment
  would bill any `claude` call that does not unset it to the API.
- **`config/secrets.yaml`** gained `congress_api_key` and `openstates_api_key` (the same keys
  as in `~/runner/env`) so that `--check` can say identical.

## The monthly pressure map from Iterable (29 November 2026; weekly from 22 November)

Supporters per Westminster seat (`data/seat-supporters.csv`, read by the target
lists and member briefs) refresh once a month from two Iterable exports Chris
makes by hand, from a monthly Asana task (Chris, 29 November 2026: "let's make
it monthly and just do a monthly snapshot"). There is no Iterable API key. The
first version drove the export in a Chrome profile of the job's own, but
Iterable's sign-in never completed in a browser under automation (22 and 29
November) and it signs out every week, so that route is gone.

| Job | When | What | JOB_TIMEOUT | Heartbeat |
|---|---|---|---|---|
| `pressure-map` | daily **08:10** | looks in `~/Downloads` for the two exports; with both, counts per seat, all and marketable, deletes them, commits the seat file; with neither, nothing | 600 | none (does not publish the store) |

**Each month, at the Mini** (or over Screen Sharing), in Iterable: open the
list 444090 "[INTERNAL] UK supporters, pressure map", Save as, CSV file, tick
only email and geolocations, Export; then 444095 "[INTERNAL] UK marketable,
pressure map", emails only. Chrome saves both to `~/Downloads` as
"list -- MM-DD-YY.csv". The next morning's look tells them apart by their
columns, counts them, deletes both and DMs the result. One without the other
waits, with a DM on its second day. Nothing else in `~/Downloads` is touched:
only files named "list -- ...csv" with those columns. `ITERABLE_DROP` in
`~/runner/settings` points it elsewhere. A launchd job reads `~/Downloads` on
the Mini without a privacy prompt (tested 29 November 2026).

**Retired:** `~/runner/iterable-profile` and the Playwright install in the
runner's venv (`~/runner/venv/bin/pip uninstall playwright`), and
`ITERABLE_LIST_ID` / `ITERABLE_MARKETABLE_LIST_ID` in `~/runner/settings`
(the list IDs are in the Asana task).

**Marketable (22 November 2026).** The UK list holds supporters whether or
not we may still email them. A second export, emails only, of the
dynamic list 444095 "[INTERNAL] UK marketable, pressure map"
(`ITERABLE_MARKETABLE_LIST_ID=444095` in `~/runner/settings`) marks who is
marketable: eligible for EN_GB, in "Master AA" (284047: Active Members less
the welcome pack, the base of the Cluster 3 Master OT and AA send lists), and
in neither "[ALWAYS SELECT - EXCLUSION] Master No Marketable General" (283985:
invalid, Do Not Mail, blocklisted, suspended, bouncing) nor "[EXCLUSION]
Cluster 3 Restrictions" (315687: negative brand affinity), the suppressions
every UK send applies. That gave 93,537 on 22 November 2026, against EN_GB L1
sends of about 60,000 to 70,000 that week. The EN_GB flag alone gave 377,000
and without Master AA 244,605 (Chris: "the average UK audience L1 send is
lower than 300,000", then "closer to 100k"). Emails from both files are compared only as keyed hashes in
memory. `data/seat-supporters.csv` keeps both counts, `supporters` (all) and
`marketable`; the tracker's constituencies map colours seats by either, or by
the not marketable remainder, and each seat's panel shows the split. The
member briefs still rank by all supporters. The first run on the UK list
moves the total by more than the guard allows, so it was run once by hand
with `--force`.

**Projected (23 November 2026).** Supporters with no usable postcode are
still supporters, and many are marketable; we just do not know their seat
(Chris: "Those with no postcode are marketable we just don't know where they
are"). Each run also counts everyone in the UK file, and everyone in it who
is marketable, postcode or not, and writes `supporters_projected` and
`marketable_projected`: the counted seat figures scaled up to those totals,
in proportion, rounded by largest remainder so the seats add up exactly. The
map and its panels show the projected columns, marked as such; the member
briefs and the change guard keep to the counted `supporters`. The DM gives
both totals.

**Privacy.** The export lands in a temporary folder outside the repo and is
deleted in a `finally` block whatever happens. It is never archived. Only the
postcode is read, the email only as an in-memory keyed hash, postcodes go to
postcodes.io bare, and only counts per seat are kept (seats under 5 written as 0).

**Guard.** A total that moves more than 20% in a week, or falls under 100,000,
keeps last week's map and DMs Chris. `--force` accepts a real move once.

## A lane's raw archive: recent days cloned, older days linked (11 December 2026)

A collect lane clones the writers' last two day folders and the undated ones
(member-photos), and links each older day to the writers' own copy, which a
job only reads. Cloning all 1.27 million files took 20 to 50 minutes a run.
`MINI_RAW_LINKS=0` clones them all, as before. Nothing is removed from the
archive: RAW_KEEP_DAYS and the published copy are unchanged.

## Daily sweeps of every parliament (16 December 2026)

Chris: "Build these now" (daily reads of only what's new, regional sweeps,
conditional requests where they pay, four lanes, no empty publishes).

- **Regional daily sweeps**: `jobs/sweep-europe.sh` 05:45, `jobs/sweep-asia-pacific.sh`
  09:45, `jobs/sweep-americas.sh` 12:10 London, every day. Each runs its
  countries' weeklies (`tools/sweep_plan.py`; not on a country's own weekly
  day; not us/mx/gt, whose collection is a GitHub dispatch) as daily runs,
  `SWEEP_PARALLEL` (3) at a time on one lane's store copy, publishes deferred,
  then publishes once. Install:
  `cp ops/launchd/net.citizengo.parlmonitor.sweep-*.plist ~/Library/LaunchAgents/`
  and `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.sweep-<region>.plist`.
  One region by hand: `tools/mini_run.sh sweep-europe`; one country:
  `python3 tools/sweep_region.py europe --only nl-weekly` (inside a job only).
- **Daily runs** (`SWEEP_MODE=daily`, `src/sweep.py`): collectors read back to
  their pipeline's last publish plus two days (at least three, never more than
  the weekly's window); `config/sweep-weekly-only.txt` steps (rosters,
  profiles, courts, petitions, editions, briefs) are skipped through
  `tools/sweep_env.sh` (BASH_ENV), so a daily run sends no DM.
- **Four collect lanes** while no backfill lane is busy, two otherwise
  (`MINI_COLLECT_LANES` still overrides).
- **No empty publishes**: a save whose stages changed only bookkeeping
  (heartbeat, gaps, `*_runs`, `*_tries`) is not merged or published while its
  job's heartbeat is from today or yesterday (`SAVE_SKIP_NOOP=0` turns it off).
- **Fetch timing and conditional requests**: `~/runner/logs/fetch-stats.jsonl`
  (`python3 tools/fetch_stats.py --by job|host`), and
  `~/runner/cache/http-validators.db`; `tools/fetch_stats.py --conditional`
  lists hosts worth adding to `config/conditional-hosts.txt`.
- **Hosts that never answer** (17 December 2026): in a daily sweep a host left
  unanswered two requests in a row (timeouts, connection errors) is closed for
  the run, as a refusing host is (`src/http.py` DOWN_TO_CLOSE_DAILY;
  `PM_DOWN_TO_CLOSE=N`, 0 for off). The weekly still waits them out.
- **Delta shards** (19 December 2026): a changed store shard whose last full
  upload (its base) is on the release goes up as ONE small delta against that
  base (tools/store_shards.py make_delta/apply_delta; tools/db_state.py
  try_delta), proved before upload by rebuilding the shard's exact bytes. A
  pull fetches base + delta. Each publish remakes the delta from the base;
  past 25% of the base, or on a schema change, the shard goes up whole and
  becomes the new base. Measured on the Mini: nl, pl, it, hu changes of a
  day were 26 MB of deltas against 600 MB whole. `SHARD_DELTAS=0` turns it off.

## Where files live (18 December 2026)

Chris, 18 December 2026: the Mac Mini, the NAS and the work Google Drive hold
every file; laptops (the MacBook Air and the personal laptop) hold only
working copies, so a lost or wiped laptop loses nothing. Claude on a laptop
works from those places even when it processes locally.

- **GitHub**: the code, config, docs, editions, reviews, profiles and the
  committed state files.
- **GitHub releases**: the store (`db-state`) and the raw archive
  (`raw-archive`).
- **Mac Mini, "M6 Mini SSD"** (1 TB external): the runner clone, its store and
  raw archive, every scheduled job, and all judge work. Extra judge capacity
  runs on the Mini too, never in a laptop folder (the Air's one-off lanes of
  27 November 2026 are done and deleted).
- **NAS** (`//192.168.1.238/personal_folder`, mounted as
  `/Volumes/personal_folder` on the Mini and the laptops), folder
  `CitizenGO/`: the master copy of the big files. `pack-clips/<pack>/` (the
  debate packs' clips) and `video-studio/` (Blender scenes, assets, renders).
  On a laptop, `data/packs/<pack>/clips` are links to the NAS copies, so the
  pack tools keep their paths; they work only while the NAS is mounted.
  `~/Projects/video-studio` stays a real folder on the laptop (the working
  copy: it holds symlinks, a Python venv and node_modules, which the NAS
  share cannot store), and the backup copies it to the NAS without those.
- **Work Google Drive** (cjoyce@citizengo.net, Drive for desktop), folder
  "Video backup": the off-site copy of the NAS folder, kept under 700 GB.
- **Proton Pass** (CitizenGO vault): every secret.
- **Vercel**: the tracker site and its Blob store.

`tools/drive_backup.sh`, run on a laptop after making clips or renders, moves
any new local clips folder to the NAS and leaves a link, copies video-studio
to the NAS, then copies the NAS folder to the work Drive and trims the oldest
packs' clips from the backup (never from the NAS) once it passes 700 GB
(`DRIVE_BACKUP_CAP_GB`). `--dry-run` shows what it would do.

The Air runs it every Sunday at 19:00 through launchd and a small app,
`~/Applications/Drive Backup.app` (it runs on the next wake if the laptop
slept through it; log in `~/Library/Logs/drive-backup.log`). The app exists
because macOS will not let a background shell job read the NAS: allow the app
once ("access files on a network volume", or System Settings > Privacy &
Security > Files & Folders > Drive Backup > Network Volumes). On another
laptop, run `tools/install_drive_backup.sh` from the clone, then
`launchctl kickstart gui/$(id -u)/net.citizengo.drive-backup` and click Allow.
