# Ireland: the judgments.courts.ie reader

Built 23 December 2026, **switched off**. Conor O'Reilly (Courts Service, Org
ICT) wrote that day: "If you could hold off until I confirm in writing, I'd
appreciate it", and our reply promised not to start without his written yes.
Until then nothing in the project makes a request to any courts.ie host, from
any machine.

## What it does once on

- `jobs/ie-judgments.sh` -> `tools/ie_judgments.py` -> `src/court_sources/ie_official.py`.
- Once a day (table `ie_official_reads`; a second run that day asks nothing).
- The Supreme Court, Court of Appeal and High Court lists, then each **new**
  judgment's page and its summary. Never a full-text PDF, a search, a second
  listing page or another host (`ie_official.in_scope`).
- 10 seconds between requests; from the Mac Mini only (`MINI_JOB`, set by
  `tools/mini_run.sh`; public address 31.51.160.217); User-Agent
  `CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)`, checked before
  the first request.
- Rows go into `ie_rulings` on the stopgap's keys (`ie:2026_IESC_44`), with
  source "Courts Service of Ireland, judgments.courts.ie". The stopgap (BAILII
  recent decisions and Irish Legal News, `src/court_sources/ie.py`, Friday
  ie-weekly) keeps running as it is and never writes over those rows.

## What is not verified

Nobody on the project has seen the site's markup. `LIST_URLS` are guesses,
and the parsers (keyed on the neutral citation, `<h1>`, `<time>`, labelled
fields) are tested only on synthetic pages in
`tests/fixtures/ie_official_SYNTHETIC/`. Before switch-on, settle both from
pages saved by hand in a browser (or from the API Conor plans):

    python3 tools/ie_judgments.py --fixtures <folder of saved pages> --db /tmp/ie-test.db

File names: `list-IESC.html`, `list-IECA.html`, `list-IEHC.html`, and each
other page named after its URL path with `/` as `__`.

## Switching it on (one PR, after the written yes)

1. `src/court_sources/ie_official.py`: `ENABLED = 1`; correct `LIST_URLS`.
2. `src/robots_guard.py`: the Courts Service `Scope` names the allowed paths
   on judgments.courts.ie (lists, judgment pages, summaries) and quotes the
   written yes; the other courts.ie hosts stay at no path.
3. A daily plist `ops/launchd/net.citizengo.parlmonitor.ie-judgments.plist`;
   move "IE judgments daily" from `coverage.ON_DEMAND` to `coverage.PIPELINES`.
4. Replace the synthetic fixtures with real pages; update the tests.
5. Tell Conor the day it starts.
