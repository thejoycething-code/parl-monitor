# Top three moments after each sitting (James Bot)

Chris, 22 December 2026, after Connecticut Public's Public Meeting Monitor: a
capped Slack alert after each committee or council meeting with the top three
moments on our issues, each with speaker, quote and link, plus a clip where the
clip lane can cut one; what counts as newsworthy written by each country's
campaigners; committees first.

## How it runs

`jobs/day-sweep.sh` (Mini, morning and evening):

1. Evening only: new Westminster evidence transcripts
   (`tools/uk_oral_evidence.py --days 21`) and Oireachtas committee records
   (`tools/ie_debates.py`), both incremental.
2. `tools/session_judge.sh tools/sitting_alerts.py 60 20`: the free judge (plan
   allowance, never the paid API) scores each new moment 0-3 with the
   country's own words. Scores: `data/alerts/sitting-judge.json`.
3. `tools/sitting_alerts.py`: one Slack message per sitting from James Bot,
   at most three moments, one per speaker. Committee moments are handed to
   James Bot's clip inbox with the alert as their thread, so the clips arrive
   under it. Ledger: `data/alerts/sittings-sent.json` (a sitting is alerted
   once).

`channel: dm` (the trial, Chris 22 Dec 2026) posts in James Bot's DM with Chris. While `channel` in `config/sitting-alerts.yaml` is empty nothing posts: each
run writes `data/alerts/sitting-preview/<date>.md`. `--preview` does the same
whatever the config says.

## Sources

| source | what | clip |
| --- | --- | --- |
| `uk-evidence` | Westminster select committee evidence (mp_events `oe:` rows) | yes |
| `ie-committees` | Oireachtas committees (ie_speeches, chamber `committee`) | yes |
| `uk-councils` | UK council meetings (`uk_council_moments`, the councils thread) | no, the link carries the time |

A source reads the store and returns moments with a `sitting` key; add one
to `SOURCES` in `src/sitting_alerts.py`. A source whose table is missing
gives nothing.

## What counts as newsworthy

`config/newsworthy/<country>.md`, the campaigners' own words: "In our words"
goes to the judge; "Always worth a tip", "People to watch" and "Never send"
rank with no AI. The UK and Ireland files are drafts for the campaigners to
rewrite.

Ranking without a judge score: always-list or watch-list hit +4 each, the
speaker's 5CA placement on the issue (either side) +2 per step, tier. A judge
score of 2 or 3 decides when there is one; 0 or 1 drops the moment.

## The weekly review task

Chris, 22 December 2026: a weekly task for him to review the alerts, in the
"🇬🇧 EN GB Weekly Meeting agenda" Asana project (it repeats weekly), and "have
James Bot add the consultations and details into that document". Each
morning sweep (`tools/sitting_alerts.py --asana`, with `asana_pat` from
config/secrets.yaml) finds the open task named "Review James Bot's top-three
committee alerts from the week" and rewrites its description: every alert
sent in the last seven days with each moment in full, then the consultations
and calls for evidence open on our issues (tier 1, soonest closing first). It
never creates, completes or comments on the task.
