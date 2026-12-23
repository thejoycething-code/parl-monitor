# Canadian Provinces Monitor
### Week ending 2026-12-23 | Edition 14 | 17 December 2026 to 23 December 2026

_Weekly, after the Provinces weekly collection; to Christopher by DM._

> **How to read this edition.** Areas come from the shared taxonomy (v1.32) and the provincial watchlist, matched on each bill's TEXT passage by passage (provincial titles name a statute, not a subject), on each division's question and debate, and on each speech's own words; Quebec is read in French (taxonomy-qc). A division takes its bill's areas, so a procedural vote on a bill on our ground is listed under it. Results and tallies are the legislature's own; party splits are the party at the vote where the source dates it. **Whether a vote helped or hurt is a human call**: a direction is printed only where a signed reading in config/prov_stance.yaml covers that division, and the 5CA lines count members placed by signed readings alone. Scores [0-3] and the italic why-lines come from the provincial judge (tools/prov_triage.py, provincial frame): the session judge, Claude Code on the Mac Mini on the plan allowance, or the paid API judge (PROV_JUDGE). Migration is matched and stored but not shown.

## Top lines

- **Nothing on our ground in any province this week.** Most legislatures sit again from mid-October.

**Quiet this week** (nothing on our ground): Alberta, Saskatchewan, British Columbia, Manitoba, Ontario, Quebec, New Brunswick, Newfoundland and Labrador, Nova Scotia, Yukon, Northwest Territories, Nunavut.

**Out of reach:** Prince Edward Island (every page behind a CAPTCHA, from CI too); the territories are not collected.

## Coverage

- **Alberta:** store last read 23 December 2026; latest division 2 December 2026, latest Hansard day 2 December 2026.
- **Saskatchewan:** store last read 23 December 2026; latest division 8 December 2026, latest Hansard day 10 December 2026.
- **British Columbia:** store last read 23 December 2026; latest division 28 May 2026, latest Hansard day 28 May 2026.
- **Manitoba:** store last read 23 December 2026; latest division 3 December 2026, latest Hansard day 3 December 2026.
- **Ontario:** store last read 16 December 2026; latest division 10 December 2026, latest Hansard day 10 December 2026.
- **Quebec:** store last read 23 December 2026; latest division 11 December 2026, latest Hansard day 11 December 2026.
- **New Brunswick:** store last read 23 December 2026; latest division 11 December 2026, latest Hansard day 30 October 2026.
- **Newfoundland and Labrador:** store last read 23 December 2026; latest division 26 November 2026, latest Hansard day 26 November 2026.
- **Nova Scotia:** store last read 23 December 2026; latest division 18 September 2026, latest Hansard day 18 September 2026.
- **Yukon:** store last read 15 December 2026; latest division 25 November 2026, latest Hansard day 25 November 2026.
- **Northwest Territories:** store last read 23 December 2026; latest division 6 November 2026, latest Hansard day 6 November 2026.
- **Nunavut:** store last read 23 December 2026; latest division 26 October 2023, latest Hansard day 5 November 2026.
- **Prince Edward Island:** not collected (Radware CAPTCHA on every inner page, from CI too). The Northwest Territories and Nunavut are not collected.
- **Bill stages:** Manitoba, Ontario and Saskatchewan bill pages give the store no dated stages, so their bills show here only through a division; Nova Scotia's are dated for the bills read since its build.
- **Yukon** (from 9 November 2026) has its roster and divisions; no bills or Hansard speeches yet.
- **Fallen bills** are shown the week a province's next session first appears in the store; a dissolution with no new session yet (Quebec's, for the 5 October 2026 election) shows when the new legislature's first session is collected.
- **Judge:** 589 item(s) scored so far (tools/prov_triage.py; the session judge, jobs/prov-session-judge.sh, is the free default).
- **Noise filter** (config/prov-noise.yaml): nothing muted this week. It takes measured false positives off an item's areas, never a watched item or one a signed reading covers.
- **5CA sheets** are rebuilt every week (data/5ca/prov-5ca-*.csv); only confirmed readings in config/prov_stance.yaml place anyone.
- **Migration** is matched and stored but not shown, as in every edition here.
- Specification and decisions: [docs/canada-provinces-scope.md](https://github.com/thejoycething-code/parl-monitor/blob/main/docs/canada-provinces-scope.md).

