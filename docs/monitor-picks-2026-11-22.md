# Monitor ideas board picks (22 November 2026)

Chris's picks from the monitor ideas board (44 ideas, A1 to H5): A1, B1-B5,
C1, C2, C3, C5, C7, D2, D3, D4, E2, E4, E5, F1, F4, G1-G6, H1-H5. Built in
batches; this file says what each one does and how to switch it off.

## Batch 1: editions and DMs

| Pick | What it does | Where | Off switch |
|---|---|---|---|
| A1 One morning page | On the Mini, a DM that is not urgent is written to `data/today/` instead of Slack; the weekday 06:45 deploy builds `/today.html` (the week's messages, newest first, seen ticks kept in the browser, the jobs status feed on top). Still DMed: job failures, disk and SSD warnings, stalls, live debates, same-day alerts due within a day (`src/alerts.py due_within_a_day`), DMs to anyone but Chris, and the 07:30 health DM when the status feed lists anything. | `src/today_feed.py`, `src/publish.py slack_dm`, `tools/make_today.py`, `run_alerts.py`, `tools/health_summary.py`, `tools/mini_run.sh` | `TODAY_PAGE=0` in `~/runner/settings` |
| B1 Fold the "no change" rows | A country edition's "Bills we track" keeps the rows with something next or some movement; three or more quiet ones become one line linking the full table on the site. | `src/country_countdown.py render_board` | `FOLD_MIN` |
| B2 "Do this week" | Up to three actions at the top of the UK and country editions, from the week's big dates (brief members the day before) and deadlines (send our response), each with an owner and a date. Owners: `action_owners` in `config/settings.yaml` (by area number, else `default`). | `src/countdown.py render_do_this_week` | remove the call in `digest.render` / `country_countdown.render` |
| B3 Rate items in place | Thumbs up and down beside every item on the site's edition. Marks are saved in the site's Blob store (`/api/marks`), pulled by the deploy into `data/marks/marks.json`, and label the judge's verdicts at the Monday publish (`human_source = 'site'`; a filled sample always wins). | `partner_site/api/marks.js`, `src/edition_marks.py`, `tools/pull_marks.mjs`, `src/evalbank.py ingest_site_marks` | the deploy step `make_edition_marks.py` |
| B4 Wins and losses | A box after Further afield: last week's signed-off divisions by our side (`our_side` in `config/vote_tracker.yaml`), bills that fell or got Royal Assent, and petitions the Government answered (the last two for a person to call). | `src/countdown.py render_wins_losses` | |
| B5 Short recess editions | A recess week's UK edition is the week ahead (two weeks, five rows) and what moved in government (five lines), with the reference left on the site. | `src/digest.py render_short_recess` | `short_recess_editions: false` |
| F1 "Why this item" | On the site's edition, "Why?" shows the matched words and the judge's score and reason; "Wrong" saves a thumbs down. | `src/edition_marks.py` | as B3 |
| F4 Five-minute monthly check | `/check.html`: 20 of the judge's verdicts from the last 35 days, the same 20 all month, Right / Wrong, with the score by month. The first deploy of a month puts a line on the Today page. | `src/judge_check.py`, `tools/make_judge_check.py` | the deploy step |

## Batch 2: staff site and running costs

| Pick | What it does | Where | Off switch |
|---|---|---|---|
| C1 Phone pass | At 390px the menu button and the opened sidebar now sit above the search bar (they were hidden under it on wrapped pages). Checked with no sideways scroll: home, today, edition, bills, a bill page, a debate pack, questions, 5CA, UK votes, politicians, an MP page, petitions. | `src/home_page.py SIDEBAR_MOBILE` | |
| C2 Amendment scoreboard | On a bill page, four counts above Our amendments: won, lost, dropped (withdrawn, not called, not moved, not selected), waiting. The table under it already gave each amendment's outcome, tally and next chance. | `src/bills_page.py scoreboard` | |
| C3 Search filters | The search bar's results gain chips: type, past month or year, and This edition / All countries (loads each country's `search.json` on demand). | `src/home_page.py GBAR_JS`, `src/site_search.py` (row date `d`) | |
| C5 Copy as a message | Bill, vote brief, campaign brief, debate pack, politician, constituency and petition pages get a "Copy as a message" button after the title (bold title, then the link); the site's edition has Copy on every item. | `src/home_page.py COPY_SCRIPT`, `src/edition_marks.py` | |
| C7 What changed | A bill page's "What changed" panel: past week, past month or since a chosen date; sittings, votes, debate packs, vote briefs, and our amendments as the sweep first saw them tabled and decided (others counted per day). | `src/bills_page.py changes` | |
| H1 Job grid | `/jobs.html`: every Mini job as a green, amber (missed its slot or never run) or red (last run failed) tile, with its last run, next slot, and runs and failures in the past seven days. | `src/jobs_page.py`, `tools/make_jobs_page.py`, `tools/status_feed.py` (`next_slot`, `runs_7d`, `failed_7d`) | the deploy step |
| H4 Monthly running costs | Once a month (first health DM of the month, about the month before) the health DM adds: GitHub Actions minutes, Supabase database size, Vercel deployments, the Meta token's expiry, X posts read. Each line is skipped when its key is missing. | `tools/health_summary.py monthly_cost_lines` (marker `data/health/costs-YYYY-MM.sent`) | delete the marker logic |
| H5 Effort and yield | On `/jobs.html`, each edition's Mini job hours in the past 28 days beside its lines (rows, bullets and big dates) in those weeks' editions, lowest lines per hour first. | `src/jobs_page.py effort_rows` | |

## Batch 3: campaign kits

| Pick | What it does | Where | Off switch |
|---|---|---|---|
| D2 Vote-day sheet | When a live board bill sits at a stage that usually divides (second or third reading, report, consideration of amendments) in the next four days, the weekday deploy builds `/vote-day/<date>-<bill>.html`: the persuadable members from the target list, their own words on the bill, our supporters in the seat and any drafted ask, then the allies to call. One line on the Today page the first time. | `src/vote_kits.py upcoming, sheet, build`, `tools/make_vote_day.py` (deploy step after the profiles) | the deploy step |
| D3 After-the-vote kit | The division watch, for a division on a live board bill with a target list, writes `data/vote-kits/division-<id>.md` beside the brief: each persuadable and ally on the list with their lobby and how that compares with the forecast, a thank-you line and a disappointed line for supporters, and the links. Our lobby is read from the allies (three in four of those who voted); when they split, the kit gives lobbies only and the lines carry a [CHECK]. That run's DM goes straight away (urgent under A1). Nothing is sent to supporters. | `src/vote_kits.py after_vote, write_kit`, `tools/division_brief.py` | `kit_dir` / remove the call |
| D4 Supporter guide to consultations | For every open consultation or call for evidence with a drafted response, a staff page `/consultations/guide/<key>.html`: what it is, when it closes, three points to make in your own words, how to respond, and the link. The session judge now writes the three points with each new response (a GUIDE block in the queue, kept in `response_guides`); older drafts use their first three headings. Listed on the consultations page; one Today line per guide. Staff only: nothing is sent. | `src/supporter_guides.py`, `tools/response_drafts.py`, `src/consultations_page.py` | |

## Batch 4: new sources (G1 to G6)

| Pick | What it does | Where | Off switch |
|---|---|---|---|
| G1 APPG officers | Already on every profile ("Committees and APPGs", from data/appg via tools/load_appgs.py in the Sunday pull). The register's site sits behind a Cloudflare check, so the refresh file is read as published; nothing new built. | `src/politicians.py`, `tools/load_appgs.py` | |
| G2 Ministers' meetings | Each Sunday, every department's quarterly GOV.UK "ministers' gifts, hospitality, travel and meetings" release is found by the Search API, its meetings CSV read once, and the meetings naming a group on our issues (either side) or with a purpose on our ground kept. `/meetings.html` lists them, the other side flagged; new meetings with the other side put one line on the Today page. | `tools/ministers_meetings.py`, `src/meetings_page.py`, `src/issue_orgs.py`, deploy step | the Sunday pull line |
| G3 Written evidence | Who submitted written evidence to inquiries on our issues, the other side tagged, on the committees page. | `tools/pull_committees.py`, `src/committees_page.py` | |
| G4 Donations to MPs | Electoral Commission donations to MPs (and other regulated donees) from each group on our issues, one query per group name each Sunday, joined to the member by name; with the Register of Members' Financial Interests entries that name a group, they are listed on the profile's "Interests and money" card. | `tools/pull_ec_donations.py`, `src/politicians.py donations_from_groups` | the Sunday pull line |
| G5 NHS England hub | NHS England's consultation hub (draft service specifications) joins the consultations page. | `tools/dg_consultations.py --nation nhse` | the Sunday pull line |
| G6 Lobbyist register | **Dropped.** registerofconsultantlobbyists.org.uk did not answer GitHub's runners (robots.txt timed out, probe-hosts.yml run 79), and a host that does not answer is stopped, never worked around. Its clients are partly visible anyway in G2 (meetings name the lobbying firm and client). | | |

## Batch 5: the desk (citizengo-meta-reports PR #196 and this side)

| Pick | What it does | Where | Off switch |
|---|---|---|---|
| E2 "How your MPs voted" drafts | The division watch writes `data/briefs/division-<id>.json` beside each brief (count, link, party split, the board bill and whether it reaches Scotland). On the same Mini the desk's hourly job turns each into a Review draft for the UK team (and Scotland when the bill reaches it), once. No meaning is attached: the reviewer reads the question. | `tools/division_brief.py write_json`; desk `scripts/parl-vote-drafts.js` | the desk's stories job line |
| E4 Big dates on the desk Calendar | The nightly MCP copy adds `pm._moments` (the campaigns calendar, `src/moments.py`); the desk Calendar shows bill stages, votes expected, consultations closing and anniversaries as red Parliament markers. | `tools/mcp_sync.py moments_rows`; desk `lib/parl.js bigDates` | |
| E5 Petition push drafts | The desk's morning run gets Westminster petitions on our issues between 75,000 and 100,000 signatures and drafts a push (ours) or an answer (against us), once each. | desk `engine_sources` | |
