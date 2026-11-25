# Jobs status feed (`data/status.json`)

Chris, 22 November 2026: "Build 7 and make it part of my COS." The chief-of-staff setup lives on the work account, so this repo publishes the Mac Mini's job health as one JSON file and the COS reads it. Nothing here pushes to the COS. It pulls.

## Where it is

- **File:** `data/status.json` on `main` of `thejoycething-code/parl-monitor`.
- **Written by:** `tools/status_feed.py`, run by the 07:30 London health job (`jobs/health.sh`) every day, and committed by the Mini.
- **Fresh when:** `generated_at` is under about 26 hours old. An older file is itself the signal: the Mini or its health job is down.

## How the COS reads it

Read the file with the GitHub connector on the work account (repository above, path `data/status.json`, ref `main`), or with `gh api repos/thejoycething-code/parl-monitor/contents/data/status.json -H "Accept: application/vnd.github.raw"`. Suggested COS instruction:

> Each morning, read parl-monitor's `data/status.json`. If `generated_at` is over 26 hours old, say "parl-monitor has not reported since <time>". Otherwise give `summary.headline`, then every line of `attention` (they are worst first). Say nothing more when it is "All clear".

## Schema (version 1)

```json
{
  "schema": 1,
  "system": "parl-monitor",
  "generated_at": "2026-11-23T07:30:04+00:00",
  "summary": {
    "jobs": 71,
    "by_status": {"ok": 66, "failed": 1, "missed": 2, "running": 1, "never_run": 1},
    "overdue_sources": 3,
    "attention": 6,
    "headline": "6 item(s) need attention"
  },
  "attention": ["sunday-pull failed: FAILED at collect: ...", "ar-weekly missed its slot at ...", "overdue source (new): ..."],
  "jobs": [
    {"job": "alerts", "scheduled": true, "status": "ok",
     "last_run": "...", "last_outcome": "ok", "last_gaps": 0,
     "last_ok": "...", "expected_since": "..."}
  ],
  "overdue_sources": [{"source": "...", "new": true}],
  "errors": []
}
```

- **`status`** is one of these:
  - `ok`
  - `failed`: the last run failed. `last_outcome` says at which stage and why.
  - `missed`: no run started since the last launchd slot (`expected_since`), 90 minutes' grace.
  - `running`
  - `never_run`
- **`attention`** lists failures first, then missed slots, then runs still going after 6 hours, then overdue sources.
- **`errors`** lists the parts of the feed that could not be read (no logs, an unreadable store). A non-empty `errors` means the feed is incomplete, not clear.
- **Times** are UTC, ISO 8601.

A change that breaks a reader bumps `schema`.
