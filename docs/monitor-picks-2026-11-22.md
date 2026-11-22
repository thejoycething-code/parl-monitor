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
