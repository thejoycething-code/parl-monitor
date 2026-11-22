# Canadian Provinces Monitor
### Week ending 2026-10-28 | Edition 5 | 24 October 2026 to 28 October 2026

_Weekly, after the Provinces weekly collection; to Christopher by DM._

> **How to read this edition.** Areas come from the shared taxonomy (v1.32) and the provincial watchlist, matched on each bill's TEXT passage by passage (provincial titles name a statute, not a subject), on each division's question and debate, and on each speech's own words; Quebec is read in French (taxonomy-qc). A division takes its bill's areas, so a procedural vote on a bill on our ground is listed under it. Results and tallies are the legislature's own; party splits are the party at the vote where the source dates it. **Whether a vote helped or hurt is a human call**: a direction is printed only where a signed reading in config/prov_stance.yaml covers that division, and the 5CA lines count members placed by signed readings alone. Scores [0-3] and the italic why-lines come from the provincial judge (tools/prov_triage.py, provincial frame): the session judge, Claude Code on the Mac Mini on the plan allowance, or the paid API judge (PROV_JUDGE). Migration is matched and stored but not shown.

## Top lines

- **Activity on our ground in 2 of 9 provinces**: Manitoba (1 speaker-debate in Hansard); Ontario (1 speaker-debate in Hansard).

**Quiet this week** (nothing on our ground): Alberta, Saskatchewan, British Columbia, Quebec, New Brunswick, Newfoundland and Labrador, Nova Scotia.

**Out of reach:** Prince Edward Island (every page behind a CAPTCHA, from CI too); the territories are not collected.

## Manitoba

_Legislative Assembly of Manitoba. 1 speaker-debate in Hansard. Latest division in the store 15 Oct; latest Hansard day read 26 Oct._

**Hansard on our ground (1 speaker-debate(s); one line each, never the speech)**

- **[1]** **Nahanni Fontaine** (NDP) · 26 Oct · Room 255: “What's also really good is that again, you know, families-mom, dad, caregivers-they get to keep their-they retain their parental rights. And so the member shou…” (Parental rights education) [Hansard](https://www.gov.mb.ca/legislature/hansard/43rd_3rd/vol_74/h74.html)
  _Parental rights are mentioned in a committee-room exchange with no visible link to schools or gender policy. Likely child-welfare context, so keep it as background and check the full debate before escalating._

**5CA, signed readings only:** 6 confirmed division reading(s).
- Abortion: ++ 18 · + 0 · 0 (not placed) 8 · - 0 · -- 31 (of 57 sitting)
- Gender medicine children: ++ 0 · + 4 · 0 (not placed) 16 · - 37 · -- 0 (of 57 sitting)
- Sex based rights: ++ 16 · + 0 · 0 (not placed) 4 · - 5 · -- 32 (of 57 sitting)

## Ontario

_Legislative Assembly of Ontario. 1 speaker-debate in Hansard. Latest division in the store 27 Oct; latest Hansard day read 27 Oct._

**Hansard on our ground (1 speaker-debate(s); one line each, never the speech)**

- **[1]** **Aislinn Clancy** (Green) · 27 Oct · Education funding: “I challenge any MPP in this place to spend a day in their shoes. If we did that, we would fund special education, we would protect kids from online harms, we w…” (Free speech, privacy and civil liberties) [Hansard](https://www.ola.org/en/legislative-business/house-documents/parliament-44/session-1/2026-10-27/hansard)
  _A brief members' statement on school funding with a passing mention of online harms. No bill or policy is proposed, so it is background on how Ontario's opposition frames online safety._

**5CA, signed readings only:** 7 confirmed division reading(s).
- Abortion: ++ 0 · + 0 · 0 (not placed) 106 · - 1 · -- 17 (of 124 sitting)
- Assisted dying: ++ 0 · + 10 · 0 (not placed) 107 · - 0 · -- 7 (of 124 sitting)
- Parental rights education: ++ 0 · + 9 · 0 (not placed) 107 · - 0 · -- 8 (of 124 sitting)
- Freedom of religion: ++ 0 · + 9 · 0 (not placed) 107 · - 0 · -- 8 (of 124 sitting)

## Coverage

- **Alberta:** store last read 28 October 2026; latest division 27 October 2026, latest Hansard day 27 October 2026.
- **Saskatchewan:** store last read 28 October 2026; latest division 12 May 2026, latest Hansard day 27 October 2026.
- **British Columbia:** store last read 28 October 2026; latest division 28 May 2026, latest Hansard day 28 May 2026.
- **Manitoba:** store last read 28 October 2026; latest division 15 October 2026, latest Hansard day 26 October 2026.
- **Ontario:** store last read 28 October 2026; latest division 27 October 2026, latest Hansard day 27 October 2026.
- **Quebec:** store last read 28 October 2026; latest division 12 June 2026, latest Hansard day 12 June 2026.
- **New Brunswick:** store last read 28 October 2026; latest division 11 June 2026, latest Hansard day 20 October 2026.
- **Newfoundland and Labrador:** store last read 28 October 2026; latest division 27 October 2026, latest Hansard day 27 October 2026.
- **Nova Scotia:** store last read 21 October 2026; latest division 18 September 2026, latest Hansard day none (no Hansard reader).
- **Prince Edward Island:** not collected (Radware CAPTCHA on every inner page, from CI too). Yukon, the Northwest Territories and Nunavut are not collected.
- **Bill stages:** Manitoba, Ontario and Saskatchewan bill pages give the store no dated stages, so their bills show here only through a division; Nova Scotia's are dated for the bills read since its build.
- **Nova Scotia** has divisions and bills but no Hansard speeches reader.
- **Fallen bills** are shown the week a province's next session first appears in the store; a dissolution with no new session yet (Quebec's, for the 5 October 2026 election) shows when the new legislature's first session is collected.
- **Judge:** 381 item(s) scored so far (tools/prov_triage.py; the session judge, jobs/prov-session-judge.sh, is the free default).
- **Noise filter** (config/prov-noise.yaml): 2 item(s) on our ground muted from this edition (Alberta 1 bill, 1 division); 0 item(s) shown with a noise area taken off. Muted items stay in the store; a watched item, or one a signed reading covers, is never muted.
- **5CA sheets** are rebuilt every week (data/5ca/prov-5ca-*.csv); only confirmed readings in config/prov_stance.yaml place anyone.
- **Migration** is matched and stored but not shown, as in every edition here.
- Specification and decisions: [docs/canada-provinces-scope.md](https://github.com/thejoycething-code/parl-monitor/blob/main/docs/canada-provinces-scope.md).

