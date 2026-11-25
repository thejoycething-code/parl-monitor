# Country editions: parity plan and handover (updated 13 October 2026)

Written by the personal-account Claude session that built the 30 new
countries and their parity layers (9-13 October 2026), for Chris's
work-account Claude to take over. Everything it built is merged to main
(through #179, 13 October 2026). Read also
`docs/country-decisions-2026-10-11.md` and `docs/country-decisions-2026-10-12.md`.
Read this with `docs/country-decisions-2026-10-10.md` (Chris's signed-off
decisions, the spec) and each `docs/<country>-scope.md` (sources, quirks,
phase lists, "Waiting on Chris"). Regional layers each have their own scope
doc (`docs/<country>-regions-scope.md`, `docs/switzerland-cantons-scope.md`,
`docs/australia-states-scope.md`, `docs/us-states-scope.md`) and a section
near the end of this file. The Mini runbook is `docs/mac-mini.md`.

## Start here: where things stand

**Built and merged (PRs on thejoycething-code/parl-monitor):** collectors and
weekly jobs for 30 countries (#14), Brazil areas 14-15 (#17), Latam monitor
and alerts (#19, noise filters #23), Mini install script (#20), the edition
framework and 14 own editions (#47, #49, #50, #52, fixes #55), Hungary gazette
and karzat backfill (#57, #58), free session judge (#60), 5CA with sign-off
(#65, France scope #77), week ahead (#66), member profiles (#67), 5CA tracker
and partner sheet (#68), campaign targets (#69), constitutional courts, UY5,
BO4, OCR stub (#70), debate packs (#71), later phases set A (#72), debates and
questions (#73), campaign briefs (#74, English per rule 6 #75), same-day vote
briefs (#76), debate today and live read (#78), taxonomy noise round (#79),
small fixes (#80). UK-parity round, 11 October: health summary and Drive
publishing (#82), partner vote pages, vote tracker and bill timelines (#83),
petitions and consultations (#84), collector time budgets and the El Salvador
fallback (#85), member intelligence: committees, groups, declared interests,
Brazil's party line (#86), the review window, built but OFF (#88), store
compression (#89), plain-English vote meanings (#90), daily sweep of new
items (#91), speech clips (#92). UK-parity round 2, 11 October: a
'sign these first' 5CA shortlist per country, leading the weekly digest
(#102); words since the last vote for NL, CH, AT, FR, BE (#103); the Swiss
"IVG" false friend fixed and Switzerland reclassified on the Mini (#104,
14 votes lost a wrong abortion tag); the debate report with approval and a
canvas for Chris alone (#105); attendance: BR and FR committees, CL plenary
roll, NL committee debates, CO, and vote participation where absences are
recorded (#106); members' length of service, with derived positions now only for days a member sat (#107). Round 3: 5CA posting and Slack canvases
(#111): `tools/country_5ca_post.py --cc CC --area N --to canvas|dm|both`
(or `--all-countries`; `--dry-run` shows what would go), from confirmed
readings only, to Chris alone (a canvas shared with his ID, never a channel);
reruns rewrite the same canvas, and a Sunday step refreshes canvases whose
confirmed readings changed. Silent until the first reading is confirmed.
Also the publish-collision fix (#109). Portugal's plenary attendance (#113:
every XVII sitting's roll, absence reasons verbatim) and France's HATVP
declared interests (#114: members' own items only; spouses' and other
third parties' sections are dropped at parse time and never stored). Coverage-gap round, 11
October: week ahead for Belgium, Portugal, Slovakia, Polish committees and
the Spanish plenary PDF (#116); daily sweep for 13 more countries and
France's new dossiers, about 2 minutes a day in all (#117); speeches for
Croatia, Slovakia, Poland (transcripts now answer) and Brazil within a
small budget (#118).

**12 October 2026 round (#120-#151):**
- Judging and readings: the free judge's backlog cleared on Chris's own
  account (#120, jobs `judge-queue-out` / `judge-queue-in`: 400 then 111
  items, none refused); Chris's 11 October decisions and automatic 5CA
  sign-off with team amendments (#122); 126 bill directions decided, the
  `--fill-directions` step, migration readings collated only (#125); every
  amendment read, France's limit lifted (#127, #128: 1,555 readings); the
  seven bills read for a person (#133, #134); lifted holds redraft
  automatically (#135); Quebec laicity flips kept, Bill 9 against (#126).
- Checks against the law: petition thresholds and France's aide a mourir
  implementing texts (#121).
- Regional parliaments: Spain (all 17 via the BOE plus four bill lists,
  #137), Peru (25 regions and Lima, #138), Mexico (13 state congresses, on
  GitHub, #141), Austria (7 Landtage, #142), Italy (4 councils, #143).
- Portraits: licence table for every legislature, Brazil and Croatia first,
  colour chips, no logos (#139); the UK tracker's photo credit line (#144).
- Keyword terms: Spain and Mexico in the shared Spanish list, plus a new
  Catalan/Valencian list (#145); Italy (#146). Stored rows re-tagged by
  reclassify runs of the ES, IT and CH weeklies on 12 October.
- Store: split plan (#136, `docs/store-split-plan.md`, `tools/store_sizes.py`);
  compaction (#140): vote tables WITHOUT ROWID, VACUUM before every publish,
  size warnings on the compressed asset (0.75 GB plan, 1.0 GiB split). Run
  once on the Mini on 12 October: 1,887 MB to 1,532 MB raw, 315 MB
  compressed.
- robots.txt: a 5xx or unreachable robots.txt is Disallow: / (#142); every
  regional collector (#144) and 76 scrapers (#147) check it on each run
  (`src/robots_guard.py`, `docs/robots-runtime.md`); patient reads with
  retries and a 24-hour cache (#149).
- Fixes: es_regions default store path (#148). Canada committee evidence:
  already on main; a time budget and tests added (#150).

**12-13 October 2026 round (#152-#169):**
- 5CA readings: the 313 flagged amendment readings accepted as drafted
  (Chris: "Accept all as drafted", `--accept-flagged-amendments`, #156);
  the 34 Italian Senate readings re-read from the Senate's GitHub repository
  and applied (#159). Dry run: about 1,243 readings confirm at the first real
  automatic sign-off.
- Regional and state layers, all as steps of existing weeklies (no new Mini
  job), robots.txt asked on every run, nothing bypassed. See the parity
  table's regional row and the sections near the end of this file.
- Portraits (#139, #154): enabled for BR, HR, PL, PT, NL, AT, CH (Chris: the
  passphrase-gated partner pages are internal use); the 21 unclear-licence
  countries used on Chris's instruction where a store key maps to a photo;
  the 8 not-allowed stay off; party colour chips, no logos
  (`docs/portraits-logos-licences.md`). First fill-in from Sunday 18 October.
- Canada: Senate committee transcripts and committee reports (#157).
- Taxonomy: atch v0.2 (veto `Imam*` beside İmamoğlu, #153), pl v0.3 (Family
  Charter and ideology-free zones terms, #168), es/ca (#145), it (#146).
- Seeded regional watchlists (#156 and the regional PRs): IT, AT, PE, MX
  states, PL, AR provincial, CH cantons, BE regions, AU states (BR states
  empty). Accepted as seeded 13 October (#179), with Brazil's seeded.
- Fix: `test_it_rollcalls` accepts regional watchlist keys (#160).

**13 October 2026 afternoon round (#172-#179):**
- Australia divisions: Victoria, South Australia, Tasmania and the ACT from
  their official records on hosts that answer us (#172), Queensland from the
  Record of Proceedings PDFs on documents.parliament.qld.gov.au (#177); NSW
  as before. WA and NT: no route (emailed). Page-cap test fix (#175).
- Switzerland: five more cantons (#177), Basel-Stadt, Basel-Landschaft,
  St. Gallen and Thurgau via their parliaments' own business systems, Aargau
  adopted acts only (the AGS). Ten of 26 cantons.

**13 October 2026 evening: written permissions received (branch `permissions-1013`):**
- Basel-Stadt (Statistisches Amt, data.bs.ch) and Thurgau (Amt für Daten und
  Statistik, data.tg.ch) allow our targeted API use although robots.txt there
  disallows `/api/`. Recorded, dated and quoted in `src/robots_guard.PERMISSIONS`
  (dataset-narrow prefixes; everything else on the hosts is still asked) and
  docs/robots-runtime.md "Written permissions". Both cantons are now read from
  the APIs with **every member's vote** (`ch_canton_votes`, new table), shown in
  the Cantons section like the federal votes (tally, Fraktion split, members
  against their Fraktion), each item with a "Source:" link to its dataset as
  Basel-Stadt's CC BY licence asks. The page routes stay as the fallback.
  Details: docs/switzerland-cantons-scope.md, "Written permissions".
- Basel-Stadt, the Grand Council's own exports (branch `bs-gribs`): Peter
  Frankenbach (IT lead, Parlamentsdienst des Grossen Rates) offered the GRIBS
  raw data exports on grosserrat.bs.ch (robots.txt allows `/component/`; no
  exemption). Business (`ges`, 21,197 rows, the whole table, diffed against
  the store), documents (`dok`) and steps (`vor` + `siz`) are now read from
  them first, JSON with CSV fallback, one request per table a run; items link
  to the Grand Council's page. The exporter has no votes table: votes stay on
  data.bs.ch 100186 (the Statistisches Amt's permission stands), which is also
  the business fallback; the Grand Council's pages are last. Waiting on
  Frankenbach for a votes export. Details: docs/switzerland-cantons-scope.md,
  "Basel-Stadt: the Grand Council's own exports".
- Basel-Landschaft, data.bl.ch (branch `ch-bl-ods`): Johannes Hool
  (Statistisches Amt / Office for Data and Statistics) granted written
  permission for the Landrat's open data, votes included, at scale; recorded
  in `src/robots_guard.PERMISSIONS` for datasets 13090 (business), 13140
  (authors), 13130 (documents), 13080 (members' votes since 2018) only.
  The Landrat is now read from them with **every member's vote** (counts
  tallied: the dataset prints none), each item and vote linking its dataset
  (opendata.swiss `terms_by`: source must be cited); `baselland.talus.ch` is
  the fallback, with one gap line. The next weekly run's first read takes the
  2023-2027 legislature's votes (about 1,100 votes, 97,000 member votes, under
  two minutes in the live test). Details: docs/switzerland-cantons-scope.md,
  "Basel-Landschaft: data.bl.ch".
- France, Assemblée nationale (Cellule GILDA, 12 October): plenary clips
  allowed if not distorted or modified, credited « Archives audiovisuelles de
  l'Assemblée nationale ». `config/clip-sources.yaml` fr: `status: allowed`, the
  agreement recorded (date, grantor, conditions), `edits: trim-only`, that
  credit on screen and in the post text, no logo. The clip tool enforces
  trim-only (no speed change, reordering, joining, crop, logo or name plate;
  only the credit and captions). Clips stay files for Chris; nothing is posted.
- Argentina (#173): Santa Fe Diputados' SIEL built (its robots.txt blocks AI
  agents by name and allows our UA; a guard skips the run if any rule ever
  covers our UA); Salta: wrong hostnames, not a missing intermediate, so
  readers on the two hosts that verify, verification fully on. Salta
  Diputados' Asuntos Entrados read from the sitting PDFs (#179).
- Brazil: 16 of 27 assemblies, about 73% of the population (#174), 17 with
  Santa Catarina on the GitHub-side step (#176; Mato Grosso not buildable:
  robots.txt and OAuth); Paraná's bills via ALEP open data under the one
  plain-HTTP exception (#178); LexML has no allowed route and the six states
  it holds are read already, so no email. Watchlist seeded with ten bills
  (#179).
- US states: the GitHub-side step for New Jersey, Massachusetts and
  Michigan (#176), the senate.gov half's store-safety pattern
  (`tools/github_half.sh`), no new cron. New York stays on Open States.
- Keyword terms, measured before and after (#179): English v1.23, French
  v0.3, Dutch v0.3 (Belgium), German additions v0.3, Spanish v0.4. Regional
  watchlists accepted as seeded.
- Access emails sent 13 October to five Swiss cantons, WA, NT and ALMG
  (table under "Blocked, waiting on replies").

**Nothing is published from a 5CA yet.** Every reading is a draft until the
first automatic sign-off, Sunday's `editions-session-judge` (16:45 London,
18 October). From then the drafts that pass every automatic check are
confirmed on Chris's delegation (dry runs: 71 of 1,001 on 11 October; about
1,243 after #156 and #159), the rest wait for a person, and country signers
amend (docs/country-decisions-2026-10-11.md,
docs/country-decisions-2026-10-12.md, docs/5ca-notes.md). Briefs, packs,
targets, the partner sheet and the live read render "awaiting sign-off"
until a reading is confirmed.

**Waiting on Chris (decisions and actions):**

Open:

- OPEN (Mini, hand-run): English taxonomy v1.23 (#179) changes stored UK,
  devolved and EU rows, which only `jobs/retag-backfill.sh` re-tags, run by
  hand on the Mini with `RETAG_BASELINE` set to the v1.22 commit
  (`RETAG_BASELINE=4620a030`, as a one-shot launchd job, see "Reaching the
  Mini"; command in `docs/mac-mini.md`). Canada through `jobs/ca-backfill.sh`
  with `CA_RETAG=true`; US, IE and AU through their weeklies' reclassify
  inputs.
- OPEN (Mexico): the five states unreachable from the UK (Veracruz,
  Guanajuato, Nuevo León, Michoacán, Zacatecas): wait for the next GitHub
  run; the SCJN route (as for Puebla) is ready as a fallback.
- OPEN (HazteOir): confirm Spain's SUMAR free-expression reform
  (15/122/000006). Drafted `with`, flagged, so nothing confirms on it.
- OPEN: the remaining unclear amendment readings (mostly Hungary, the
  Dominican Chamber's unreadable texts, some French Sénat votes): leave, or
  wait on Hungary's W-API reply. Italy's are settled (#159).
- OPEN: update the work account's **debate-day-net** scheduled task from
  `ops/scheduled-tasks/debate-day-net.md` (STEP 1B, debate today for NL, CH,
  FR, BE). It lives on the work account.
- OPEN: when Belgium agrees to short credited clips, set `be.agreement` in
  `config/clip-sources.yaml`. France's agreement is recorded (13 October,
  `status: allowed`, trim-only, credit « Archives audiovisuelles de
  l'Assemblée nationale »).

Done or decided (details in the decisions docs):

- Signers: Chris signs for every country "for now" (11 October,
  `config/stance_signers.yaml`). Sign-off is automatic with team amendments
  (`--auto-confirm`, `--amend`).
- Bill directions: the flagged ones (11 October) and the 126 with none (12
  October: 91 directions, 29 out of play, 6 for a person); the seven read for
  a person (12 October); Quebec's Bill 9 against, laicity flips kept.
- Amendments: every one read (1,555, #127, #128); the 313 flagged accepted
  as drafted (#156); Italy's 34 re-read and a permanent Senate amendment
  texts collector (#159, `tools/it_senato_amendments.py`).
- Law checks: Loi n° 2026-794 implementing texts (nine watched) and the four
  petition thresholds (#121).
- Portraits (#154): internal use for IT, NL, AT, CH; the 21 unclear used;
  colour chips, no logos.
- Regions (12 October): watchlists seeded from what's on our ground; Vienna's
  Gemeinderat read (#152); Peru's regional tier-1 alerts kept; RIS API not
  requested; Puebla, San Luis Potosí and Campeche emailed and alternative
  routes built (#155, #158).
- US states (13 October): no budget for Open States' paid tier; free routes
  built (#161, #166); LegiScan built but dropped by Chris (no key).
- Standing rule (13 October): when a source blocks us, look for legitimate
  alternative routes before recording a gap (Rules to keep).
- Access and routes (13 October): the Swiss open-data cantons and Aargau,
  ALMG, and the QLD, WA and NT parliaments: emailed (WA, NT, five cantons,
  ALMG) and external routes built (#177; Queensland's divisions found a
  route, so no email). Santa Fe SIEL: build (#173). Salta: the legitimate fix
  tried (the right hostnames, #173), and its intake read from the PDFs
  (#179). US GitHub-side step for NJ, MA and MI, NY stays on Open States
  (#176). No paid or local exits for Brazil or Mexico: GitHub and other
  alternatives first. Paraná: the narrow HTTP exception (#178). LexML: no
  email.
- Terms and watchlists (13 October): every seeded regional watchlist
  accepted, the proposed terms applied after measuring (#179); Brazil's state
  watchlist seeded. Poland: Kujawsko-Pomorskie's draft resolutions stay in
  the edition.
- Other: Looker prefixes handed to the work account; Dutch week ahead in its
  DM; rainbow-flag motion watched; member-intel groups approved; no outreach
  to country teams; FIFO run slot (#95); English debate summaries with
  verbatim quotes; the judge's 511 queued items scored on Chris's account
  (#120).

**Watch:**
- Friday 16 October: the first live run of the GitHub-side step (NJ, MA, MI
  at the start of the US weekly, 10:00 London; Santa Catarina at the start
  of Saturday's Brazil weekly).
- Saturday 17 October: the first regional weekly runs (ES, IT, AT, PE and
  the regional steps of the PL, AR, CH, BE, BR, AU and US weeklies), with the
  new readers (Swiss cantons, Australian divisions, Santa Fe, Salta, Paraná,
  the Brazilian alternatives).
- Sunday 18 October 16:45: the first automatic sign-off
  (`editions-session-judge`), about 1,243 readings.
- Mexico's SITL and Gaceta, and the five unreachable states, from the next
  GitHub run.
- Replies to the access emails (table under "Blocked, waiting on replies").
- Panama's bills feed is dark while sistemas.asamblea.gob.pa's robots.txt
  answers HTTP 500 (asked 12 October).

**Still to run on the Mini (store writers, one at a time):**

- New Brunswick 56-4 and three corrected days, once (13 October 2026,
  branch `nb-56-4-gaps`; docs/mac-mini.md, "New Brunswick 56-4"):
  `cd ~ && ONE_OFF=nb-56-4 MINUTES=60 JOB_TIMEOUT=4800 nohup
  ~/runner/parl-monitor/tools/mini_run.sh prov-backfill >>
  ~/runner/logs/prov-backfill.log 2>&1 &`. It stores 56-4's 11 recorded
  divisions with every voter attributed (493 votes, from the Legislative
  Library's copy of the members page, `config/prov-nb-56-4/`), re-reads the
  NB Hansard of 28 May 2026 (re-uploaded complete by legnb.ca on 9 October),
  and re-reads NL 3 October 2022 (complete) and MB 10 May 2024 (no sitting),
  whose known gaps are removed. About 30 minutes; outside 00:00-05:00.
- The v1.23 retag of UK, devolved and EU rows: `jobs/retag-backfill.sh`
  with `RETAG_BASELINE=4620a030` (OPEN above), then `ca-backfill` with
  `CA_RETAG=true`.
- Nothing to install for the regional layers or the GitHub-side step: each
  is a step of an existing weekly (`git pull` of the runner clone is
  enough). `GH_TOKEN` for the GitHub halves comes from `gh auth token` in
  `tools/mini_run.sh`; nothing to add to `~/runner/env`. MX on its next
  fortnightly GitHub run. The NSW and other Australian division backlogs
  drain over a few Fridays with a [gap] line each until done.
- pypdf for Świętokrzyskie's register PDF: already in the Mini's runner
  venv (pypdf 6.14.2, checked 13 October 2026); nothing to install.
- The first Sunday 16:45 run of `editions-session-judge` (Claude Code on the
  Mini is signed in to the work account; over SSH it reports "Not logged in"
  because the keychain is locked for SSH, which is expected). The portrait
  fill-in step runs with it: PT, NL, AT, CH by 25 October, PL by 8 November.
- On-demand jobs kept: `jobs/judge-queue-out.sh` / `jobs/judge-queue-in.sh`
  (score a batch of the free judge's queue off the Mini) and
  `jobs/store-compact.sh`.
- First runs still to come: Guatemala (GitHub, fortnightly) and El Salvador
  (failed 11 October, fixed in #85; next run Sunday 18 October). The
  Dominican Republic's 11 October Mini run timed out before the #85 budget
  fix; check its next run. To run a weekly sooner, kickstart its installed
  job on the Mini
  (`launchctl kickstart gui/$(id -u)/net.citizengo.parlmonitor.<cc>-weekly`),
  outside the overnight window.
- Check the first `vote-briefs-daily` log: can the Mini reach `dati.senato.it`
  (it refuses the laptop)?
- Install Tesseract when wanted (X7; steps in docs/mac-mini.md) to switch on
  the OCR steps.
- Merge main into any branch before testing it on the Mini: the store is
  published gzipped (`parl-monitor.db.gz`), and a branch without that change
  cannot pull.
- Done (kept for the record): `latam-courts-backfill` (10 October),
  `sk-docs-backfill` (11 October), the Austria and Portugal reruns, the NL,
  CL and CO first runs (11 October), speech clip tools installed and tested
  (11 October; clips for CH and AT, NL from a hand-downloaded video, FR and
  BE refuse until agreement), compressed publish verified (11 October), and
  the 12 October one-offs (`judge-queue-in` twice, `store-compact`, the ES,
  IT and CH reclassify runs), their launchd jobs removed.

**The review window (#88) is built but OFF** (Chris, 11 October 2026: the UK
retired its own review loop on 21 August). Editions are DMed straight after
each weekly as before. To switch a country on, set `review: true` on its line
in `config/edition-review.yaml`: the weekly then writes a draft and
`reviews/<cc>-review-<date>.md` (keep / cut / edit, note, hold or now), and
the Mini's `edition-publish` job (installed; 06:31 and 21:10 London, exits at
once when nothing is due) sends it at 06:30 the next morning and keeps one
combined weekly Asana reading task (needs `asana_pat` in the Mini's
`config/secrets.yaml`).

**The store is published compressed (#89).** It had reached 1.76 GB against
GitHub's 2 GiB per-asset limit; gzip cuts it about 4x and the upload from
about 15 minutes to 4 or 5. Pushes warn when the compressed asset passes
0.75 GB ("plan the split") and 1.0 GiB ("split now"), and refuse above 2 GiB
(docs/store-split-plan.md). After the 12 October compaction it was 1,532 MB
raw, 315 MB compressed. The regional layers add to it; watch the warnings.

**Publish collisions fixed (#109).** Three runs lost their store with "gh
upload failed: HTTP 404 ... ANOTHER PUBLISH LANDED" (prov-backfill 9 October,
Portugal 10 October, the Netherlands 11 October). The cause: a GitHub run's
`db_state --pull` found only the keep-aside `.prev` / `.gz.prev` mid-upload and
renamed it back. Pull now leaves a keep-aside younger than 30 minutes
read-only; push retries a failed upload three times when no other publish is
seen, and still refuses a genuine race. Unverified: the 30-minute age comes
from GitHub's `updated_at` on the asset; if a rename does not update it, the
guard can miss an old keep-aside. Watch the logs for "upload failed, no other
publish seen".

**What could come next (not started):**
- Still blocked by the source: Hungary's bills and votes (CAPTCHA; W-API
  token requested, followed up), Italy's Senate website (amendment texts now
  come from its GitHub), Mexico's Senate (robots.txt) and its same-day
  agendas (UK connections refused), Swiss committees (confidential), the
  Dutch and Polish consultation portals (robots.txt), committee attendance in
  PL, CH, AT and IT (not published), Austrian interests (licence), Colombia's
  and El Salvador's daily sweep (no cheap dated source), clips for France and
  Belgium (agreement needed).
- Regional gaps, each listed in its scope doc: Brazil's other 10 assemblies
  (RS, DF, ES, AP, MA unreachable; RR 403; MS captcha; SE no list; BA stale;
  MT robots.txt and OAuth; plus member votes for Paraná, reCAPTCHA),
  Mexico's remaining states, the blocked and unreachable Italian and Spanish
  councils, Switzerland's other 16 cantons and Aargau's Grosser Rat
  business, Belgium's German-speaking Community, COCOF and VGC, WA and NT
  divisions (awaiting replies), Argentina's unbuilt and blocked chambers,
  ALESP committees and the Mexican states that publish them.
- Waiting for time: Spain's agendas, speeches and sweep fill from 23
  December when the XVI sits; Texas' feed from the 90th Legislature (January
  2027).
- Not yet built: Africa (Kenya, Nigeria, Uganda: Chris's aim is Q1 2027); a
  native read of each language's term list.

## What exists now

| Layer | UK | DE | US / IE / AU | CA | New countries |
|---|---|---|---|---|---|
| Collector (bills, votes, members) | yes | yes | yes | yes **Since 21 Oct ourcommons.ca and parl.ca refuse us (403, #354): nothing new from the House until a route is agreed.** | yes, 25 countries (see below) |
| Weekly edition, Slack DM to Chris | yes | yes | yes | yes | 14 own editions + Hungary gazette edition + one monthly Latam edition |
| Weekly review window (edit or cut before the DM, Asana reading task) | yes (Sunday pull review file, Monday publish; the UK editorial loop and its Asana task were retired 21 Aug) | **built, off** 16 Oct (`de-ca-gaps`): `de` in `config/edition-review.yaml` (off with the default); `tools/de_monitor.py --dm` writes the draft and `reviews/de-review-<date>.md` (Vorgänge, recorded votes, Drucksachen), `edition-publish` sends it | no | no | **built** 11 Oct (`src/edition_review.py`, `tools/edition_review.py`, `config/edition-review.yaml`, branch `ukp-review-window`): all 15 own editions and the Latam monthly write `reviews/<cc>-review-<date>.md` (keep / cut / edit, note, hold / now, merge-preserving) and DM at 06:30 London the next morning via the Mini job `edition-publish` (06:31, 21:10); one combined Asana reading task a week; vote briefs and Latam alerts stay immediate |
| Triage | API judge | API judge | API or session judge | session judge (provinces) ; federal items in the session judge too (#352) | free session judge, Sundays 16:45 (`tools/edition_judge.py`) |
| Noise filters, mute lists | yes | partly | yes | yes | yes (`src/noise.py`, `config/edition-noise-<cc>.yaml`) |
| Same-day vote briefs (division watch) | yes | **yes** 16 Oct (`de-ca-gaps`): Bundestag recorded votes through the reader adapter `src/editions/de.py`; daily from abgeordnetenwatch (`vote_brief_sources.DE`) and after the Sunday weekly | yes (`*_division_brief.py`, `src/vote_brief.py`) | **yes** 16 Oct (`ca-gaps`, #217): House divisions daily from the Commons division XML (`vote_brief_sources.CA`) and House and Senate after the Tuesday weekly, through the reader adapter `src/editions/ca.py`; ledger `data/vote-briefs/ca.json` **Since 21 Oct ourcommons.ca and parl.ca refuse us (403, #354): nothing new from the House until a route is agreed.** | yes, 20 countries (`src/country_vote_brief.py`): daily for NL, PL, CH, BR, IT; after the weekly for the rest |
| Daily sweep of new items (bills, motions, questions, agenda) | yes (`tools/day_sweep.py`) | **yes** 16 Oct (`de-ca-gaps`): DIP's Vorgänge dated in the window and the Bundestag's agenda (plenary Tagesordnung, committee sittings; `src/agendas/de.py`), once a day | EU (`tools/eu_day_sweep.py`) | **yes** (#319): LEGISinfo bills and written questions through `src/day_sweep_sources.py`; refused since 21 Oct with the House hosts (#354, recorded as gaps); provinces not swept | **built** 11 Oct (`src/country_day_sweep.py`, readers `src/day_sweep_sources.py`, branch `ukp-day-sweep`): a step of the one daily job (`jobs/vote-briefs-daily.sh`) for NL, PL, CH, BR, IT, AT, FR (agenda only, once a day) and ES (from 23 Dec); tier 1 and watched, the vote briefs' gate; one combined DM with the vote briefs; de-duplicated against the editions, the vote briefs and `data/day-sweep/<cc>.json`; samples `docs/day-sweep-samples/`. **Extended** 11 Oct (branch `gaps-day-sweep`): BE, PT, HR, SK, AR, France's new dossiers, and CL, PE, EC, BO, DO, PA, HN, UY through the Latam alerts' rule and ledger (no double send); MX, CO, SV measured and left out; the daily run about 2 min (55 s before) |
| 5CA (member stance, five columns) | yes | yes | yes | yes | **built** 10 Oct (`tools/country_5ca.py`, branch `parity-5ca`): sheets from confirmed readings only, none confirmed yet; AT/PT/NL rows derived (X5). Tracker and partner sheet built 10 Oct (`tools/make_country_5ca_web.py`, branch `camp-5ca-sheets`): `docs/5ca-countries.html` weekly, "awaiting sign-off: N readings" per country; partner page gated until a country has a confirmed placement. Posting to Chris built 11 Oct (`tools/country_5ca_post.py`, src/country5ca_post.py, branch `ukp3-5ca-post`; the UK `post_5ca.py` and `republish_canvas.py`): per country and area, from confirmed readings only, a canvas shared with Chris alone and/or a DM, never a channel; rewritten in place on a rerun; refreshed in the Sunday judge job only when confirmed readings change; X5 rows labelled DERIVED, non-attached never placed from a group vote (#80); nothing sent while none is confirmed |
| Stance sign-off per vote (`config/*_stance.yaml`) | yes | yes | yes | yes | **built** 10 Oct (#65): 975 readings awaiting sign-off after France was limited to final votes and watched amendments (#77), weekly digest DM; signers per country to name (`config/stance_signers.yaml`) |
| Picking past votes for 5CA (which to sign first) | yes (`find_division_candidates.py`, `review_divisions.py`, `research_shortlist.py`: a review queue, a person adds each vote by hand) | no | no | **not needed** 22 Oct: every division on our ground has a reading (89 federal and 77 provincial confirmed, 205 and 346 procedural, 0 drafted or unread); the edition's 5CA status lists any new unread division each week | **built** 11 Oct (`src/shortlist5ca.py`, `tools/country_5ca.py --shortlist`, branch `ukp2-5ca-candidates`): every waiting reading ranked by rules (decisive votes on watched bills, close margins, split groups, a meaning line ready, campaigns and briefs, recent first; procedural, near-unanimous and amendment votes sink; collated-only areas last); `docs/5ca-<cc>-shortlist.md` per country (top 20 with why, meaning line, proposed values and the exact `--confirm` command, then the best per area), rewritten in the Sunday judge job; the stance digest DM now leads with each country's top 5. Confirms nothing |
| Campaign targets and outcomes (`cgo_campaign.py`, the 5CA Evaluate) | yes | no | no | **yes** 22 Oct (`ca-parity-gaps`): `tools/country_campaign.py --cc ca` (open, targets, find, outcome, score, performance) through `src/ca_country_source.py`, Canada's own stance file and `tools/ca_5ca.py`; federal only | **built** 10 Oct (`tools/country_campaign.py`, branch `camp-targets`): open, targets, add, find, outcome, score; targets from confirmed readings only, candidates by vote record until then; petition numbers none yet (UK only) |
| Member profiles | yes | yes; `profiles/de/` in the shared framework 16 Oct (`de-ca-gaps`): this term's 635 members, votes, committee seats | US yes | **yes** 16 Oct (#217): `profiles/ca/`, House and Senate, party at the vote, bill sponsors; a step of `jobs/ca-weekly.sh` (House data frozen since 21 Oct, #354) | yes, 23 countries (`profiles/<cc>/`, weekly step; X5 derived and X6 as-listed labelled; HR and CL party history sourced), branch `parity-profiles` |
| Public vote pages, vote tracker, bill timelines | yes (`uk-votes.html`, `sp-`, `sd-`, `ni-votes.html` on the shared template since 23 October 2026, when `mp-votes.html` and the devolved trackers were removed; timelines) | yes (`de-votes.html`) | yes (`us-`, `ie-`, `au-votes.html`) | **yes** 16 Oct (#217): `partner_site/ca-votes.html`, Canada's rows in the tracker and bill timelines, behind the passphrase; rebuilt in the Sunday `editions-session-judge`; readings from `config/ca_stance.yaml` only when CONFIRMED, evidence-only labelled | **built** 11 Oct (`tools/make_country_votes.py`, src/country_votes.py, branch `ukp-vote-pages`): `partner_site/<cc>-votes.html` for the 22 countries with member or party-group votes, `votes-countries.html` (tracker) and `bill-timelines.html` (watched bills: stages, agenda slots, votes), behind the partner passphrase, weekly in `editions-session-judge`; records only, no for/against before a reading is CONFIRMED; X5 derived and X6 as-listed labelled, non-attached never counted (#80) |
| Member portraits and party logos | yes (Members API thumbnail on `mp-votes.html`, CC BY 3.0, credit line still to add); logo slot empty by choice | no | no | **partial** (#356): senators from sencanada.ca (88 of 179) on the shared member card; MPs a gap (ourcommons.ca refuses us); provinces initials | **built** 12 Oct (`src/portraits.py`, `tools/fetch_portraits.py`, `docs/portraits-logos-licences.md`, branch `portraits-logos`): licences checked for every monitored legislature (9 OK with attribution, 12 internal-only, 8 not allowed, 21 unclear); portraits on the vote pages' member cards for **BR and HR** only (cached 96 px thumbnails under `partner_site/portraits/<cc>/`, credit line, never hotlinked), a step in `editions-session-judge`; **no party logos** (trademarks): Wikidata colour chips (`config/party-colours.yaml`) |
| Member intelligence (interests, cross-party groups, committees, whip lines) | yes (`pull_interests.py`, `load_appgs.py`, `pull_pbc_attendance.py`, `annotate_whips.py`) | committee seats **built** 16 Oct (`de-ca-gaps`, Bundestag committee pages, 41 bodies, 1,806 seats); Nebentätigkeiten **on** 19 Oct (`country-member-records`, abgeordnetenwatch sidejobs under its written permission, 4,681 for 615 members); co-signed motions and bills (de_authorship) and a party line derived from roll calls in the profiles | IE **built** 19 Oct: Register of Members' Interests (Dáil and Seanad, 705 items, 168 members) on `ie-votes.html`, party line derived per division on the IE, AU and US member pages; AU register: gap (aph.gov.au's WAF refuses us, statements are scanned per-member PDFs with spouse columns); US House financial disclosures **built** 20 Oct (Chris's decision; see 3b-2), Senate eFD a gap | **built** 19 Oct: the Ethics Commissioner's registry (disclosure summaries, sponsored travel, gifts: 2,411 items, 287 MPs) and a party line derived from roll calls in `profiles/ca/`; senators not read | **built** 11 Oct (`tools/member_intel.py`, `src/member_intel.py`, branch `ukp-member-intel`), a step of 7 weeklies before the profiles: BR fronts (frentes parlamentares) and organs, NL committee seats and nevenfuncties, CH committees and Interessenbindungen, PL committees, FR committees, délégations and groupes d'études, IT Camera organs, AT committee functions. Groups on our ground flagged by name (`config/member-intel-groups.yaml`) in each profile and a "Groups on our ground" list in each index. Whip: Brazil's orientação de bancada beside each Câmara position (the only published whip). FR HATVP declared interests **built** 11 Oct (branch `fr-hatvp`, `tools/fr_hatvp.py`, monthly, members' own items only). Not built: AT interests, ES (dissolved), AR, CL (stale service), IT Senate (403) |
| Committee and plenary attendance | yes (`pull_pbc_attendance.py`, bill committees) | no | no | **partial** 22 Oct (`ca-parity-gaps`): the Senate's attendance register (every sitting day: present, excused, leave) and Senate committee minutes (members present) from sencanada.ca, `fetch_ca` in `src/attendance.py`, a step of `jobs/ca-weekly.sh`, backfilling over several weeks; **the House is a gap** (its minutes are on the refused hosts, #354); provinces none | **built** 11 Oct (`src/attendance.py`, `tools/country_attendance.py`, branch `ukp2-attendance`), a step of 5 weeklies before the profiles: BR committee and plenary presence register, FR commission présences, CL plenary and committee rolls, NL committee-debate participants ("took part", not a roll), CO plenary (co_attendance), PT plenary roll (added 11 Oct, branch `pt-attendance`: an HTML roll per sitting, not a PDF; 119 XVII sittings, 27,370 marks, every deputy matched to `pt_members` and the member service; motive of each justified absence verbatim; also beside speakers in PT packs); committee-to-bill referrals for BR, FR, NL; plenary vote participation DERIVED from the votes for IT, CH, PL, ES, AR, PE, DO, HU. Shown in profiles and debate packs. Not built: PL, CH, AT, IT committees (none published), PT committees, ES, PE, PA (PDFs) |

| Length of service (every period each member sat; `tools/pull_service.py`) | yes | no | no | **partial** (#318, #360): House roles and Senate nomination dates, "in our records since"; House roles refused since 21 Oct; provinces none | **built** 11 Oct (`src/member_service.py`, `tools/member_service.py`, branch `ukp2-service`), a step of 18 weeklies before the profiles (weekly or every four weeks by source): shared tables `ms_periods`, `ms_party`, `ms_runs`. Seat dates for CH (since 1848), NL, FR (from 2002), AT, PT (since 1976), IT Camera (since 1948), ES (since 1977), PL (from 1997), BR (sitting members), CL (militancias), HU (every term since 1990 from each member's W-API record, 20 Oct, branch `hu-mandates`, with first elected, terms served and years of service); terms only for SK, HR, BE, AR, PE, DO, MX; nothing for EC, SV, GT, CO, UY. Profiles and vote pages say "serving since" and earlier periods with what the source covers, never more; DERIVED positions (AT, PT, NL) only for days the member sat, by their group on the day (also in the 5CA and campaign positions) |
| Debates / speeches | yes | yes | IE, AU | yes | NL, CH, AT, FR, BE (10 Oct, `tools/<cc>_chamber.py`); **HR, SK, PL, BR (11 Oct, branch `gaps-speeches`)**: Sabor transcripts (chair told by the record's shape), NR SR debate record, Sejm per-statement transcripts (answered on the retry), Câmara speeches pre-filtered on its own summaries; in the editions, profiles' since-vote and the debate report, no live read (none same-day); samples `docs/speech-samples/`; not IT (Senate 403), ES (dissolved), PT (questions only) |
| Parliamentary questions | yes | no | IE | **partial**: written questions, status and answering institution (`ca_chamber`, `src/pq_answers_ca.py`); answer text sits behind a form token (permission asked); House host refused since 21 Oct | NL, PL, FR, PT, BR requests (10 Oct, `tools/<cc>_chamber.py`); already in the editions: SK interpellations, AT J/AB, CH Vorstösse, HU, UY pedidos, HN press, BO written questions: BO4, built 10 Oct, `parity-phases-b` |
| Committees, courts, petitions, consultations | yes | yes | US courts | yes | constitutional courts (X8) built for CO, EC, PE, PT (10 Oct, `parity-phases-b`); GT gap; no committees. **Petitions and consultations built** 11 Oct (`src/petitions.py`, `tools/country_petitions.py`, branch `ukp-petitions-consult`), a step of 11 weeklies and an edition section: FR (AN and Sénat e-petitions), AT (Ministerialentwürfe in Begutachtung, Petitionen, Bürgerinitiativen, Volksbegehren), CH (Vernehmlassungen, Petitionen, Volksinitiativen in collection), IT (firmereferendum initiatives and referendums, ParteciPa), PT (petições), PL (Sejm consultations, citizens' bills), BE (Chamber petitions), NL (petitions handed to the Kamer), BR (e-Cidadania ideas and public vote, Brasil Participativo), AR (consultapublica), CO (SUCOP, in the Latam edition); not NL internetconsultatie or PL legislacja (robots.txt), ES (no central list), CL (403), MX. **Canada federal committee evidence** (House and joint, key nine incl. SDIR; `tools/ca_committees.py`, `ca_committee_meetings`, `ca_testimony`): a step of `jobs/ca-weekly.sh` since 3 Oct, backfilled to 40-3; finished 12 Oct (branch `ca-committee-evidence`): run-time robots.txt via the guard, budget from `tools/collector_budget.sh`, edition section "Committees: witnesses on our ground" tested. Senate committee transcripts and House and Senate committee reports built 12 Oct (#157) |
| Week ahead / agenda | yes | yes; plus the shared `country_agenda` (plenary Tagesordnung and the next week's, committees by sitting date) 16 Oct | yes | **yes** 16 Oct (#217): `src/agendas/ca.py`, House committee notices, Projected Order of Business, sitting calendar, Senate committee schedule and Order Paper bill items (robots.txt asked; not the full House Order Paper); the edition's This week / Further afield (countdown layout) | yes for NL, PL, CH, BR, IT (Camera), FR, AT, ES (fills from 23 Dec), AR (Senate), HR; **11 Oct (branch `gaps-week-ahead`)**: BE (Chamber eMeeting XML, plenary and committees), PT (Agenda Parlamentar, plenary and committees), SK (programme of a convened sitting), PL committee sittings, ES plenary order of the day read from its PDF; committees were already in for NL, FR, AT, BR; samples `docs/week-ahead-samples/`. Not HU (CAPTCHA), MX (hosts refuse UK; orden del día only on the day), CH committees (confidential), Latam (item 4) |
| Debate packs, campaign briefs, campaign targets | yes | yes | no | **yes**: packs and briefs (1399a7eaf); campaign targets and outcomes 22 Oct (`ca-parity-gaps`) | debate packs **built** 10 Oct (`tools/country_debate_pack.py`, manual, 26 countries; placements from confirmed readings only, none yet); campaign briefs **built** 10 Oct (`tools/country_briefs.py`, a weekly step): drafts in English per rulebook rule 6 (#75), NOT READY until stances are confirmed; targets **built** (#69) |
| Speech clips for social (`social_cut`, `speech_cut`, `pick_speeches`) | yes | no | no | **manual** 22 Oct (`ca-clip-links`): `tools/country_clips.py pick ca` writes a `watch:` link and the House clock time beside each chosen speech (Hansard at the intervention, the House's embedded committee player, the Senate sitting); a person downloads the speech and runs `cut --video`. The tool fetches no video: ParlVU's robots.txt disallows it (#351). Automated access asked of the Speaker's Office on 22 Oct (sent via info@parl.gc.ca) | **built** 11 Oct (`tools/country_clips.py`, branch `ukp-speech-clips`, manual, nothing posted): CH and AT open (each speech's own official MP4); NL manual (Debat Direct's archive answers us with a placeholder: a person downloads the speech, `--video`); FR and BE located to the second but the cut refuses until the parliament's written agreement is recorded (`config/clip-sources.yaml`); BR, PL, IT, ES not built (no speeches stored). Not yet run end to end: the Mini lacks the footage bundle |
| Debate today, live read | yes | no | no | **partial** (#351): the Senate's same-day Journals (`src/ca_live.py`); the House has no same-day transcript and is refused | **built** 10 Oct (`tools/country_debate_today.py`, `tools/country_live_debate.py`, branch `camp-live-debate`) for the four countries whose chamber publishes the same day: NL, CH, FR, BE; **BR Senate** 29 Oct (shorthand notes by 4-minute quarto with stage, `src/br_live.py`, previous weekday; delay to be measured at the next sitting); not AT (next day or later) or the question-only countries. Before sign-off the live read names no contradiction ("awaiting sign-off"); debate today is a step of the 16:45 net task |
| Debate report (report and social copy after a debate, DM for approval, canvas) | yes (`tools/debate_report.py`, one paid call) | no | no | **yes** 22 Oct (`ca-parity-gaps`): `tools/country_debate_report.py --country ca` from the Canadian packs, session-qualified bills ('45-1/C-218'), signed only by confirmed readings, each vote's meaning line; no `--live` (the House has no same-day record) | **built** 11 Oct (`tools/country_debate_report.py`, `src/country_debatereport.py`, branch `ukp2-debate-report`, manual) for the five countries whose speeches we store: NL, CH, AT, FR, BE. English report from templates over the record (no paid AI): speakers on our ground with a verbatim source-language passage each, translations by a person or the free session judge (`--queue-out`/`--queue-in` via `tools/session_judge.sh`), the debated bill's votes (found by the reference in the title, `--item` or a debate pack) and the latest on the same ground with tallies, group splits and vote meanings; clip pack linked. AWAITING SIGN-OFF, no verdicts, until the readings shown are confirmed. DM to Chris alone; `--approve --by NAME` records approval against the files; `--publish` makes the canvas with the UK's code, shared with Chris alone (never a channel), rewritten in place on a re-run. Samples `docs/debate-report-samples/` |
| Words since the last vote (`since_last_vote.py`) | yes | no | no | **yes** 22 Oct (`ca-parity-gaps`): `tools/country_since_vote.py --cc ca`, House, Senate and committee speeches against each member's last vote on the area; drift named only after a confirmed reading and a named read; by hand, as for every country | **built** 11 Oct (`tools/country_since_vote.py`, `src/country_since_vote.py`, branch `ukp2-since-last-vote`, manual) for the countries with speeches and votes: NL, CH, AT, FR, BE. Per area, each member's last recorded vote on it (watched or tier 1, procedure never) and their speeches since, with excerpts. Drift is named only once the vote's reading is CONFIRMED and a person or the free session judge has read the words (`--queue-out` / `--reads`, `read_by` required, a read goes stale when new words arrive); before that "awaiting sign-off", ranked by recency and volume. Group votes (NL shows of hands, AT) never name drift. Optional profile section: `tools/member_profiles.py <cc> --since-vote` (off in the weeklies). Samples `docs/since-vote-samples/` (CH, FR, BE; the published store holds no NL votes or speeches and no AT speeches yet) |
| Health summary, Drive | health DM; briefs and debate footage on Drive | health DM | health DM | health DM | **built** 11 Oct (branch `ukp-health-drive`): the 07:30 health DM has one compact section per region (Europe, Latam) plus shared jobs, failed and stale jobs first, step gaps by step, editions behind, the countries' overdue sources (`src/country_health.py`); briefs as Sheets from the UK template and real debate packs on Drive under `Country editions/<Country>/` in the Automated Briefs shared drive, a step of the Sunday `editions-session-judge` (`tools/country_drive.py`, ledger `data/country-drive.json`, at most 30 new sheets a run) |
| Regional / state parliaments | devolved | Länder (part) | US states: Open States free tier (watched and tier-1 bills first) plus direct feeds for KS, CA, TX, PA, MO, AR (#161, #166) and a GitHub-side step for NJ, MA, MI (#176; NY on Open States; LegiScan built, dropped: no key); AU states: bills or Acts for all eight (#167), divisions with every member's vote for NSW, Vic, SA, Tas, ACT and Qld (#172, #177), none for WA or NT (no route) | provinces; Senate committees and committee reports (#157) | All as steps of existing weeklies, robots.txt asked every run. Spain all 17 via the BOE plus four bill lists (#137); Peru 25 regions + Lima (#138); Mexico 13 state congresses plus gazette routes for SLP, Campeche, Durango, Querétaro and Puebla (via the SCJN reform list), about 58% of the population (#141, #155, #158); since 29 October the other 14 states' ADOPTED decrees through the same SCJN list, so all 32 states have a reader (bills for 13, adopted acts for 19); Austria 7 Landtage + Vienna's Gemeinderat (#142, #152); Italy 4 councils + Senate amendment texts from the Senate's GitHub (#143, #159); Poland journals 15/16, registers 13/16, Family Charter terms, watchlist (#162, #168); Argentina SAIJ laws for all 24 + bills from 11 chambers (#163; Santa Fe Diputados and both Salta chambers #173, Salta's intake from PDFs #179); Switzerland 10 of 26 cantons (#164; BS, BL, SG, TG and Aargau's adopted acts #177); Belgium Flemish, Walloon, Brussels and COCOM, FWB in part, Flemish votes by member (#165); Brazil 17 of 27 assemblies (16, about 73% of the population, after #169 and #174; Santa Catarina on GitHub #176; Paraná's bills over the one HTTP exception #178). Gaps and blocks in each regional scope doc **Forward agendas (16 October 2026):** one shared table `regional_agenda` (tools/regional_agenda.py, a step of fourteen weeklies), readers for 174 of 295 regional parliaments (3,400 rows on the first scratch run); see "Regional forward agendas" near the end |
| Vote meanings (what a Yes and a No meant) | yes (`meaning_aye`/`meaning_no`, written by hand) | no | no | **yes** 22 Oct (`ca-parity-gaps`): `src/ca_vote_meanings.py` through `src/vote_meanings.py` (rules for every House and Senate wording, `config/vote-meanings-ca.yaml` overrides, the session judge): 294 of 294 divisions on our ground; shown under each division in the federal edition and in debate reports | **built** 11 Oct (`src/vote_meanings.py`, `tools/vote_meanings.py`, branch `ukp-meanings`): every watched and tier-1 vote in the 21 countries with recorded votes, rules first, then the free session judge after the editions' scores within the same ~100 items a week; stored per division (`vote_meanings`); a person overrides in `config/vote-meanings-<cc>.yaml`; shown in editions, the Latam monitor, vote briefs, profiles, debate packs and the 5CA readings guides |
| Later phases, set A (item 6) | | | | | **built 10 Oct** (branch `parity-phases-a`): FR5 Senat votes and dossiers, NL4 Eerste Kamer votes and bills, IT2 dati.camera.it for the Camera, CH6 Swiss Italian texts, SK6 Slovak bill documents |

New-country collectors and what their vote data supports:

- **Member-level votes** (5CA possible): Italy, Switzerland, France
  (Assemblée), Netherlands (mostly party votes, X5 derived), Belgium, Poland
  (Sejm), Croatia, Slovakia, Spain (Congreso), Brazil, Argentina (Senate),
  Mexico (Chamber), Chile, Peru (partial, scans lost), Ecuador, Dominican
  Republic (Chamber), El Salvador, Guatemala (GitHub only), Hungary
  (karzat, 9 May to 28 Aug only).
- **Party-group votes only** (5CA by party, X5 derived and labelled):
  Austria, Portugal, Netherlands.
- **No member votes**: Colombia (current Congress), Bolivia, Panama,
  Honduras, Uruguay, Venezuela, Nicaragua; Costa Rica and Paraguay blocked.

## The parity work, in priority order

### 1. Same-day vote briefs (cheapest win) -- BUILT 10 October 2026

Branch `parity-vote-briefs`: `src/country_vote_brief.py` (shared, from the
editions' and the Latam monitor's own readers), `src/vote_brief_sources.py`
(the daily direct readers), `tools/country_vote_briefs.py`, a step in each
country's weekly job and one daily Mini job (`jobs/vote-briefs-daily.sh`);
see docs/mac-mini.md, "Vote briefs for the new countries", and the samples
in `docs/vote-brief-samples/`. The plan as written:

Generalise `src/vote_brief.py` (IE/AU/US already share it) to the new
countries with member-level votes, reading from each `<cc>_store` after the
weekly collection, or from the source directly where it is cheap (NL OData,
PL Sejm API, CH OData, BR Câmara API publish same-day). Watched and tier-1
votes only, DM to Chris, de-duplicated like `tools/latam_alerts.py`.
No new decisions needed.

### 1b. Daily sweep of new items -- BUILT 11 October 2026

Branch `ukp-day-sweep`: the UK day sweep's same-day alert, for what is NEW on
our ground and not only votes. `src/country_day_sweep.py` (the rules, the
ledger, the rendering), `src/day_sweep_sources.py` (one reader per country
over its own collector's parsers and classifiers, each through the cheapest
query its source answers), a step of the existing daily job: no second daily
job. `tools/country_vote_briefs.py --daily` reads the votes, then the new
items, into the same throwaway store and sends ONE DM to Chris (vote briefs
first, then new items; nothing when nothing). Tier 1 with the noise rules'
minimum evidence, or watched; a judged item only at 2 or 3. Never what Chris
has seen: `data/day-sweep/<cc>.json` (the first pass seeds silently), the
country's editions of the last three weeks, and the run's vote briefs.

Measured 11 October 2026 (about 45 s for the whole daily run, votes and
sweep): NL 2 requests + agenda 1 (its motions are the sweep's own items:
the Dutch edition stays votes, speeches and questions, NL3); PL 3 + 1; CH 2
+ 1-2; BR 1-2 + a pauta per deliberative event; IT 2 SPARQL + 2; AT 2
(the item list restricted by `DATUM_VON`, found that day) + the
Tagesordnungen; FR the agenda zip only, once a day, archived only on a day
it alerts (bills and questions are 10.7 and 55 MB nightly dumps: weekly
only); ES 3 from 23 December. Not swept: BE, PT, HR, SK, HU, AR, MX and the
Latam countries (not measured for a daily read in this pass; Argentina's
Senate agenda is the likeliest next one; the Latam instant alerts cover
the Latam countries after each collection).

**Extended 11 October 2026 (branch `gaps-day-sweep`).** Measured and added
to the same daily run: Belgium (the Chamber's recent-documents listing),
Portugal (the latest-initiatives page), Croatia ("Novi akti", the sweep's
own items), Slovakia (the term's prints and interpellations), Argentina
(the Diputados register on datos.hcdn.gob.ar once a day with no retry,
never www.hcdn.gob.ar per AR4, and the Senate's agenda), France's new
dossiers (the AN's own list, one page, once a day with the agenda; its
written questions stay weekly: the Journal officiel prints them on
Tuesdays), and, through the Latam alerts' reader, rule and ledger
(`data/latam-alerts/<cc>.json`, both ways, so nothing is sent twice with
`tools/latam_alerts.py`), Chile, Peru, Ecuador (votes, tallies only),
Bolivia, the Dominican Republic, Panama, Honduras and Uruguay (pedidos, once
a day, only when the file changed). Left out: Mexico (refuses UK
connections, and no dated list), Colombia (no cheap dated list; CO3 rules
out votes), El Salvador (a vote's subject is filed days late, 40 s a day).
Each sweep request is retried at most once. The whole daily run took 55 s
before and about 2 minutes after (laptop). Sample:
`docs/day-sweep-samples/day-sweep-2026-10-11-more-countries.md`.

### 2. 5CA and stance sign-off (needs people)
5CA (`docs/5ca-notes.md`) needs CitizenGO's position on each vote that counts
(`config/<cc>_stance.yaml`, signed off by Chris or the country team, as with
Canada's C-218). Build per country: stance drafts generated from the watched
and tier-1 votes, a sign-off flow, then `make_5ca`-style output and the
tracker. Without sign-off the 5CA cannot be published. Ask Chris who signs
off per country (country teams are the natural owners). Start with the
countries with the richest member data and live campaigns: Poland, Italy,
Spain (after 23 December), Croatia, Slovakia, Brazil.

**Built 10 October 2026 (branch `parity-5ca`; docs/5ca-notes.md, "The new
country editions").** `tools/country_5ca.py` drafts readings for every
watched and tier-1 vote by rules (area, the bill's direction from a
`bill_directions` line, the kind of vote; `needs_reading` where unclear),
confirms only with `--by NAME` and a date, and writes sheets from confirmed
readings only. `tools/stance_digest.py` DMs Chris the weekly list of what
waits. Still open: Chris to name the signer per country in
`config/stance_signers.yaml`, and to confirm the first readings.

### 3. Member profiles
One profile per member from the stores already collected (party history,
votes on our ground, watched-bill authorship where the source has it).
Reuse the US/DE profile code. X6 applies: party at the vote needs party
history before member-level claims (HR, CL, GT currently show party as
listed).

**Built 10 October 2026 (branch `parity-profiles`).** `src/member_profiles.py`
(one generic generator, a few SQL statements per country) and
`tools/member_profiles.py <cc>`, a step of every new country's weekly job:
`profiles/<cc>/<member>.md` and `index.md` for AR, AT, BE, BR, CH, CL, CO,
DO, EC, ES, FR, GT, HR, HU, IT, MX, NL, PE, PL, PT, SK, SV, UY. Votes come
from each edition adapter with its noise rules and judge scores (the
framework's `item(division=)` field, additive); positions verbatim; party at
the vote with its basis on every line. X6: Croatia's transcripts
(`tools/hr_party_history.py`, `hr_party_seen`) and Chile's senators from the
BCN (`tools/cl_senate_parties.py`); Guatemala, Ecuador, Colombia and Belgium
labelled "not party at the vote". X5: AT, PT, NL positions DERIVED, labelled.
Authorship where the store links it (PT, AT, FR, BE, CH, AR, PE, CL, CO);
questions for SK, UY, AT. Not built: Bolivia, Panama, Honduras (no member
records on our ground), Mexico authorship (presenter is prose).

### 3b. Member intelligence -- BUILT 11 October 2026 (branch `ukp-member-intel`)

Registers of interests, cross-party groups, committee membership and whip
lines for the new countries, generalising the UK's `tools/pull_interests.py`,
`tools/load_appgs.py` and committee rosters. `src/member_intel.py` (parsers,
fetchers, three shared tables `mi_groups`, `mi_interests`, `mi_runs`) and
`tools/member_intel.py <cc>`, a step of each weekly before
`tools/member_profiles.py`. Probed 11 October; every source is the
parliament's own open data:

| Country | Built | Source and size | Rows (11 Oct) |
|---|---|---|---|
| BR | frentes parlamentares and members; every deputy's open organs (committees, CPIs); whip line | Câmara dadosabertos API and bulk `orgaosDeputados-L57` (one 7.7 MB file); the 8 fronts on our ground every week, the other 312 an eighth a week (3 s each) | 3,147 organ seats; 9,640 front memberships from 47 of 320 fronts (the rest fill over 8 weeks; `--full` reads all, about 15 minutes) |
| NL | committee seats (vast and plv.), nevenfuncties | Tweede Kamer OData v4 (CC0), sitting members | 1,465 seats, 1,213 nevenfuncties |
| CH | committee memberships, Interessenbindungen | ws.parlament.ch OData (MemberCommittee, PersonInterest) | 932 memberships, 1,971 interests |
| PL | every committee and its members | Sejm API, one request | 1,050 memberships |
| FR | committees, délégations, commissions d'enquête, missions, groupes d'études | AN open data AMO10 (Licence Ouverte); friendship groups left out | 6,607 memberships |
| IT | Camera organ memberships (committees, giunte, inquiries) | dati.camera.it SPARQL (CC BY), matched by name | 1,162 (29 not matched) |
| AT | committee functions, Nationalrat XXVIII and current Bundesrat | parlament.gv.at Filter API list 250, two requests | 2,838 functions |

In the profiles (`src/member_profiles.py`, additive): a "Committees and
groups" section and a "Declared interests" table per member; a group or
interest whose NAME matches `config/member-intel-groups.yaml` is flagged
"on our ground" (Brazil's Frente Parlamentar Evangélica, em Defesa da Vida e
da Família, contra o Aborto, Católica, Cristã, the LGBTI+ front; France's
Chrétiens d'Orient, Saint-Siège and LGBTQI study groups; the health, family
and justice committees elsewhere; Swiss pro-life and church interests), a
flagged membership earns a profile, and each index lists "Groups on our
ground" with their members. Membership is never read as a stance. Brazil's
profiles show the Câmara's orientação de bancada beside each position and
count followed, differed and free votes: the only whip line any of these
parliaments publishes. Samples: `docs/samples/member-intel/`.

France's HATVP declarations of interests and activities: **built** 11
October 2026 (branch `fr-hatvp`; `tools/fr_hatvp.py`, `src/fr_hatvp.py`, a
monthly step of `jobs/fr-weekly.sh` before the profiles). The HATVP's open
data (Licence Ouverte; robots.txt allows it): `declarations.xml` (79.5 MB)
downloaded only when it changed (If-Modified-Since, at most every four
weeks; validators in `mi_downloads`) and stream-parsed with the stdlib;
`liste.csv` supplies the parliament ids. Kept: each sitting député's and
sénateur's latest declaration, their OWN items in six sections (activities
of the last five years, consultancy, management roles, shareholdings,
voluntary roles, mandates), into `mi_interests` (source `fr-hatvp`) with the
deposit date and the HATVP page (two new columns, `declared` and `url`).
Spouses', collaborators', free-text and asset sections are cleared at parse
time and never stored, logged or archived; the XML itself is never archived
(a test proves the spouse data never reaches the store or the log). 699
sitting members matched (532 AN, 167 Sénat; 694 by the HATVP's id, 5 by name
and mandate, all hand-checked), 7,337 items; the other 223 sitting members
have no declaration in the open data yet (the HATVP lists 179 senators'
as "En cours" and 38 as lodged, publication to come; 6 with no row): they
fill in as the HATVP publishes. 36 organisations flagged on our ground by
name (OGEC Catholic school bodies, dioceses and parishes, secularist
bodies, women's rights associations, private schools). Profiles show
"From the declaration lodged with the HATVP on <date>" and the HATVP page.
Sample: `docs/samples/member-intel/fr-hatvp.md`.

Not built, and why: Austria's interests (HTML per member;
meineabgeordneten.at needs a licence, AT5); Spain (Cortes dissolved,
declarations are scanned PDFs); Argentina (Senate open data lists
committees without members, Diputados unreachable); Chile (the Cámara's
committee service still lists 2022-26 members); Italy's Senate (SPARQL 403
from the laptop); Poland's parliamentary teams (zespoły, not in the API);
attendance (built separately, 3c below). Not probed: BE, PT, HR, SK, HU and
the rest of Latin America.

### 3b-2. Member-record parity -- BUILT 19 October 2026 (branch `country-member-records`)

The UK's register of interests (`member_interest`), whip lines per division
(`division_whip`), EDM signatures and APPGs, brought to the other editions
where a legitimate published source exists. Measured on the scratch store
(sha 6875186d) on 19 October 2026.

| Feature | Where | Source | Rows |
|---|---|---|---|
| Declared interests, DE | `src/member_intel.fetch_de`, profiles/de | abgeordnetenwatch sidejobs (CC0), written permission (#229), 2.5 s apart (#196), five requests | 4,681 Nebentätigkeiten, 615 of 630 members |
| Declared interests, IE | `src/member_registers.py`, `ie-votes.html` | Register of Members' Interests PDFs, data.oireachtas.ie (Dáil 2025 register of 25 Feb 2026, Seanad of 10 Mar 2026), never archived | 705 items, 168 members (161 matched to a memberCode) |
| Declared interests, CA | `src/member_registers.py`, profiles/ca | Ethics Commissioner's public registry (www.ethicscanada.ca): disclosure summaries, sponsored travel, gifts; about 35 requests, never archived | 1,786 + 348 + 277 items, 287 MPs |
| Declared interests, FR | already built (HATVP, 11 Oct) | | 7,337 |
| Financial disclosures, US House | `src/us_disclosures.py`, `us-votes.html` (Chris's decision of 20 October 2026) | the Clerk's bulk index (`<year>FD.zip`) and each sitting Member's latest annual report PDF (pypdf), within US_FD_BUDGET (900 s weekly; reports already read are not fetched again), never archived; SP, DC and JT entries dropped; every page that shows it carries the 5 U.S.C. 13107(c) notice | see the PR (live counts of 20 Oct) |
| Party line per vote | `src/party_line.py`: member profiles (every Spec country but BR, which keeps its published orientação), IE/AU/US member pages; the vote pages' rebels use the same arithmetic | derived from each roll call: the side most of the party's Yes/No voters took (parties of 3+, ties and the non-attached left out), party at the vote only (DE: the listed Fraktion, labelled) | e.g. PL 201 members against their party at least once on our ground, FR 682, CA 376, DE 31; IE 27, AU 23, US 268 |
| Signature motions | DE: `de_authorship` (co-signed Anträge and Gesetzentwürfe; Anfragen as questions) in profiles/de; US cosponsors already on `us-votes.html` | | DE 511 authored lines, 315 questions |

THE FAMILY RULE. No spouse's, partner's or family member's entry is stored:
Canada's "Spouse's/Common-Law Partner's" and "Dependent's" sections are
skipped whole, and any item in any register that names a relative ("with
spouse", "my late father", "common-law partner") is dropped whole, even a
joint holding of the member's (`member_registers.family_entry`, tested). The
source files are never written to data/raw (`archive=False`). On 19 October
the rule dropped 22 Irish items and every family section of 327 Canadian
summaries; no stored row of any source names a relative (checked on the
scratch store).

NOT BUILT, and why:
  * Australia's registers: aph.gov.au answers our client 403 (its WAF,
    laptop and GitHub alike, docs/australia-scope.md); the statements are
    scanned per-member PDFs whose forms have Spouse/partner and Dependent
    children columns.
  * US Senate financial disclosures: efdsearch.senate.gov requires accepting
    its terms of use every session; we do not click through terms
    automatically. A gap, logged every run.
  * Canadian senators: BUILT 20 October 2026 (branch `gaps-anglo`, below):
    each senator's latest public disclosure summary; the scanned ones (17 of
    75) are not read.
  * Cross-party groups: Bundestag Parlamentariergruppen are bilateral
    friendship groups (none on our ground, as France's GA were left out);
    European Parliament intergroups are not in the EP's open data. Not built.
    (Superseded 21 October 2026, UK-parity package 8, branch
    `groups-registers-more`: the EP's intergroups ARE in the EP Open Data API,
    as WORKING_GROUP bodies 'IG10-..' with each Member's record carrying the
    memberships; built, with Switzerland's registers of parliamentary and
    friendship groups (Art. 63 ParlG), Poland's bilateral groups (Sejm API),
    Austria's bilateral groups, Croatia's friendship groups, the Dutch
    contactgroepen (now cross_party) and Ecuador's friendship groups.
    Registers: Hungary's Part C declarations, Croatia's connected companies
    (own stakes), Chile's InfoProbidad (own activities and companies). Gaps
    with reasons: src/member_intel.py and src/member_registers.py, "NOT
    BUILT in UK-parity package 8".)
  * Whip lines: still only Brazil publishes one. Everywhere else the party
    line is derived, and labelled DERIVED on every line.

### 3c. Attendance -- BUILT 11 October 2026 (branch `ukp2-attendance`)

The UK's `tools/pull_pbc_attendance.py` (who attended each bill committee
sitting) generalised: `src/attendance.py`, `tools/country_attendance.py`, a
step of the BR, FR, CL, NL and CO weeklies after member intelligence and
before the profiles. Four tables: `att_sittings` (one per sitting: body,
date, the kind of roll, the bills its own agenda names), `att_marks` (one per
member per sitting, status verbatim), `att_referrals` (which committee
handled which bill) and `att_runs`.

What each country reads (probed 11 October 2026, all open, no key):

- **BR** Câmara: the year's bulk presence register
  (`eventosPresencaDeputados`, who was present at each committee meeting and
  plenary session; deliberative plenary sessions only), with each event's
  organ and type. The register lists only who was present, so a member's
  sittings count from the day they joined the committee (member
  intelligence's `br-orgaos` start dates); a non-member's attendance is shown
  as attended only. Referrals: each bill on our ground's tramitações. 1,189
  sittings (70 plenary), 58,764 marks in 2026.
- **FR** Assemblée: the Agenda open data's commission présences ("présent",
  "absent", "excusé", per member, as at the foot of each compte rendu) and
  the dossiers on each meeting's agenda (the referrals). 3,403 meetings of
  the 17th legislature (433 of them friendship groups, stored but not
  counted), 181,230 marks, 541 bill-committee links. The séances
  carry no presence list.
- **CL** Cámara: every plenary session's roll ("Asiste" / "No Asiste" with
  the justification verbatim), 98 sessions in 2026, 15,186 marks; the
  committee service knows only two current committees (Salud, which is on
  our ground, and Ética), the same stale service member intelligence hit.
  No referral link.
- **NL** Tweede Kamer: committee debates, wetgevingsoverleggen and
  notaoverleggen this term with their participants ("Deelnemer") and zaken.
  NOT a roll call: usually one spokesperson per fractie takes part, so the
  count says "took part in", labelled on every line. 284 debates, 2,463
  participations, 99 referrals.
- **CO** Cámara plenary: `co_attendance` (datos.gov.co 48i3-vuny), copied
  across so every country renders alike.

Plenary vote participation, DERIVED from the stored votes where the record
lists who did not vote: IT (assente, in missione, presente non votante), CH
(Nicht teilgenommen, Entschuldigt), PL (ABSENT, PRESENT), ES (No vota), AR
(AUSENTE), PE (AUS, the licences), DO (AU, SV), HU (four non-voting codes);
the 365 days to the newest stored vote; excused absences counted apart;
basis stated with every figure. Not for FR, BE, HR, EC or the Câmara's votes:
their records list only those who voted, and an absence is never inferred.

Shown in each member profile ("Attendance": per committee and the plenary,
"attended N of M sittings", with its basis) and in each debate pack (a new
section in the pack's language: the committee(s) handling the bill, each
member's sittings attended and sittings on this bill attended, least
attended first; participation beside the named speakers and the members to
watch). Samples: `docs/samples/attendance/`.

Not built, and why: Poland (committee sittings carry no attendance, scanned
lists); Switzerland and Austria (committee meetings closed; AT votes by
group); Italy (the Camera publishes no committee presence; participation
from votes); Spain (dissolved,
no attendance file); Peru, Panama and the Dominican Senate (PDFs only);
Argentina, Ecuador, Mexico, Belgium, Croatia, Slovakia (no attendance file
found).

### 3c (Portugal). Plenary attendance -- BUILT 11 October 2026 (branch `pt-attendance`)

The attendance round left Portugal out believing the presence was a PDF per
sitting. It is not: the PDF beside each sitting on "Presenças às Reuniões
Plenárias" is the agenda; the roll is an HTML page per sitting
(`DetalheReuniaoPlenaria.aspx?BID=...`), every seated deputy with group and
status, and the motive of a justified absence ("Falta Justificada (FJ):
Doença", "Trabalho Político", "Casamento", ...), stored verbatim. Statuses
seen over the XVII's 119 sittings: Presença (P) 25,049; FJ 1,341; AMP
(missão parlamentar) 759; PNO (presença noutro órgão) 172; Falta 17; Falta
ao Quórum de Votação 19; Falta Injustificada (FI) 9. P counts as present;
FJ, AMP and PNO as excused; the rest as absent. Each deputy links by
DepCadId, so all 27,370 marks matched `pt_members`, and an Efetivo period
and the printed group in the member service on the day (`pt_verify`, logged
each run). Hand-check: 10 random sittings re-read from the raw pages by an
independent text parse agreed on 2,300 of 2,300 rows.

`fetch_pt` in `src/attendance.py`, a step of `jobs/pt-weekly.sh` before the
profiles: at most 40 rolls a run (the first three runs backfill the XVII),
then the new sittings and the last three weeks again. Profiles: "Plenary:
present at N of M sitting(s)". PT debate packs: the plenary roll beside each
named speaker and member to watch (`PLENARY_ROLL_PACKS`, Portugal only; CL
and CO packs unchanged). Sample: `docs/samples/attendance/pt-plenary.md`.
Not built: committee attendance (not published); earlier legislatures (the
index filters by legislature by postback; a later backfill if wanted).

### 3c (Canada). Senate attendance -- BUILT 22 October 2026 (branch `ca-attendance`)

`fetch_ca` in `src/attendance.py`, `tools/country_attendance.py ca`, a step of
`jobs/ca-weekly.sh` (and the backup workflow) before the profiles. Source:
sencanada.ca only (robots.txt empty on 22 October 2026, asked on every run
through `src/robots_guard`; one request a second; at most 300 pages and 10
minutes a run, so the session's backfill spreads over a few weeks).

- **Plenary, a roll** (`ca-senate-register`): the Senators' Attendance
  register kept under the Senators Attendance Policy
  (`/en/attendance/45-1`, then per senator `/en/attendance/month/<id>/<y>/<m>/45-1`).
  Every sitting day the senator held their seat carries one of "Present and
  Attending to Senate Business" (present), "Other Public Business" or
  "Absent Due to Illness" (excused, the record's own reason) or "Leave"
  (absent). Senators by their sencanada id = `ca_senators.person_id`. The
  register runs a month or two behind ("Information as of August 2026" on 22
  October). A senator is read again only when the page's sitting-day count
  exceeds what is stored.
- **Committees, who was present** (`ca-senate-committees`): the minutes of
  each SOCI, LCJC, RIDR and SECD meeting ("Members of the committee present",
  "Other senators present"), surnames resolved to `ca_senators` only when
  unique (province or initial where printed); otherwise kept as printed.
  No absence is printed and no Senate committee membership over time is
  stored, so a senator's line is "attended N sitting(s) as a member
  (absences not recorded)", never a share. Sitting keys are
  `ca_committee_meetings.meeting_key` ('45-1-SOCI-3'). Referrals: studies
  titled "Bill X-N" (a subject-matter pre-study is not a referral).

- **House of Commons committees, who was present** (`ca-house-committees`,
  9 November 2026): www.ourcommons.ca refused us from 21 October 2026
  (#354, never worked around) and answers the Mini again. The Minutes of
  Proceedings of each key committee meeting (JUST, HESA, FEWO, ETHI, SECU,
  HUMA, CHPC, SDIR; the meetings `tools/ca_committees.py` lists in
  `ca_committee_meetings`, in camera included): "Members of the Committee
  present", "Acting Members present" (status "..., for <MP replaced>"),
  "Other Members present". MPs resolve to `ca_members` by a unique full
  name (sitting MPs first, party breaks a tie), else `aff:<affiliationId>`
  with the printed name. A register of who was present, as the Senate's.
  At most 150 minutes pages a run. Joint committees (AMAD, REGS, BILI) are
  on parl.ca: not read.

The House's own sittings publish no roll. A Commons division (`ca_votes`)
is a vote, not attendance, and gives no participation figure.

### 3c. Length of service -- BUILT 11 October 2026 (branch `ukp2-service`)

The UK's `tools/pull_service.py` was built after a member's page said "MP
since 13 Aug 2026" beside votes from years before: a roster's start date is
the start of the current period, not of a member's service. The new
countries had the same trap and a worse one: AT, PT and NL member positions
were DERIVED from the group by the group a member sits in today, so a member
who took their seat last month was given positions on votes taken before it,
and a member who changed group was given the new group's votes for the old
days.

`src/member_service.py` and `tools/member_service.py <cc>` (a step of each
weekly before the profiles; the tool skips a source read within its cadence,
`STALE_DAYS`: a week for one-request sources, four weeks for the rest; AT and BR, a request a member, read the longest-unread first within a time budget and are due again the next week when cut short) store
every period each member sat in `ms_periods` (chamber, term, start, end,
precision `day` or `term`, the party or list and the group for the period,
the seat), every dated party or group spell in `ms_party`, and what each
source covers in `ms_runs`. Sources, all the parliament's own open data:

| Country | Source | Precision | Covers |
|---|---|---|---|
| CH | ws.parlament.ch MemberCouncilHistory | day | every NR and SR period since 1848, party and group |
| NL | gegevensmagazijn FractieZetelPersoon | day | every fractie seat recorded; fractie spells matched by Fractie_Id |
| FR | AMO30 (all acteurs, all mandates) | day (prise de fonction) | ASSEMBLEE mandates from the 12th legislature (2002); GP spells |
| AT | parlament.gv.at biographies (`/person/<PAD>?json=TRUE`) | day | every NR and BR mandate, Klub and Wahlpartei |
| PT | InformacaoBase I to XVII | day | each deputy's Efetivo situations and DepGP spells since 1976 |
| IT | dati.camera.it SPARQL | day | every Camera mandate of the Republic, dated group adhesions; Senate not read (403) |
| ES | Congreso odsDiputados00-14, DiputadosActivos/DeBaja | day | every seat since 1977, dated group |
| PL | Sejm API `/term<N>/MP` | day (oath to expiry) | terms 3 to 10 (from 1997), linked by name and date of birth (never stored) |
| BR | Câmara `historico`, Senado `mandatos` | day | each sitting member's entries and exits (each chamber separately), Senate party filiations |
| CL | the Cámara's militancias in the store | day | deputies only; senators not read |
| HU | karzat (in the store) | day | the current term only; Wikidata's SPARQL is disallowed by robots.txt |
| SK | NRSR MP lists per term | term | terms 1 to 9 |
| HR | sabor.hr member lists | term | the 10th and 11th sazivi |
| BE | lachambre.be member list per legislature | term | from the 48th legislature |
| AR, PE, DO, MX | the store's current term | term | the current term only |
| EC, SV, GT, CO, UY | none | | nothing is said |

What a profile or page says: "Serving since" (the start of the current
unbroken run of day-precision periods in the member's chamber; "at least"
when it starts on the source's first day), the earlier periods with their
dates, or the terms where the source names terms only, and always what the
source covers ("nothing here says whether this is a first term"). The index
gains a Service column; the vote pages a service line on each member card
and a note. DERIVED positions are corrected in the profiles, the vote pages
and `src/country5ca.positions` (so the 5CA candidates and campaign targets
too): a member who did not sit on the vote's day is left out, and a member is
given the vote of the group they belonged to that day ("group's vote on the
day, X5"); a member without dated rows keeps the latest-group derivation and
its label. X6: an as-listed party yields to a dated group spell covering the
day (none of BE, HR, EC, GT, CO has dated spells yet). Samples:
`docs/service-samples/`.

### 4. Week ahead
The framework already renders a week-ahead section when a store holds
agenda data. Add agenda collection where the source has it: NL (OData
Activiteit), PL (Sejm proceedings), CH (sessions), BR (Câmara pauta), IT, FR,
AT (Sitzungen), ES (from 23 December).

**Built 10 October 2026 (branch `parity-week-ahead`).** One table and one
collector for all of them (`src/agenda.py`, `country_agenda`;
`tools/country_agenda.py <cc>`), a source module per country
(`src/agendas/<cc>.py`), run as a step of each country's weekly job after
its collector. Points are matched to the store's bills by number only
(Kamerstuk/zaak, druk/process, Geschäftsnummer, proposição, Atto Camera,
dossier ref, d.B./A(E), expediente); watched and tier-1 points are flagged,
and the edition's Coverage line says how far each agenda reaches and when
the next sitting is. Measured on the live sources that day: NL 661 points
(12 on our ground), PL sitting 67's 41 points (the abortion bill, druk 223,
watched), BR 47, IT 48 (the Camera's October calendar), FR 216, AT 31, CH
none (between sessions), ES 17 (dissolved: the Diputación Permanente),
AR the Senate's committee meetings (cultural events left out).
Not done: the Italian Senate (refuses us), the Spanish plenary's order of
the day (a PDF), committee convocations in IT and CH, the Argentine
Diputados agenda (www.hcdn.gob.ar, AR4: left to a later decision), Belgium
(no open agenda source probed), Portugal, Slovakia, Hungary, Mexico and
the Latam monitor's countries (monthly, no week-ahead section; their
agendas are HTML per day or PDF: Colombia, Peru, the Dominican Republic;
Panama's orden del día is already collected in pa_agenda but not shown).

**Built 11 October 2026 (branch `gaps-week-ahead`).** Belgium
(`src/agendas/be.py`): the Chamber's eMeeting service, plain XML behind
the viewer (`/agenda/api/meetings/week/<y>/<w>/calendar.xml`, then each
meeting's agenda.xml), plenary and committees, one point per item in Dutch
with the French, dossier keys from the links ('56/1338'); 5-second crawl
delay per robots.txt; `bill_rows` now accepts a table with no tier column
(additive). Portugal (`src/agendas/pt.py`): the Agenda Parlamentar's
calendar JSON (Plenário, Comissão Permanente, committees), one point per
numbered or listed item, keys from the printed numbers ('XVII/J/623') and
the linked IniIds through pt_initiatives. Slovakia (`src/agendas/sk.py`):
the open data's Meetings and MeetingProgram, print keys ('9/1324'); empty
until a sitting is convened. Poland: committee and subcommittee sittings
(`/committees/sittings/<date>`), prints as refs. Spain: the plenary row's
order of the day PDF has a text layer; it is split into its numbered items
with their expedientes (fills from 23 December). Steps added to
`jobs/{be,pt,sk}-weekly.sh`. Live reads of 11 October: BE 54 points (the
government's declaration week, nothing on our ground), PT 291 (the PMA
initiatives on 15 October, watched; the gender-procedure hearing in the
Constitutional Affairs committee, watched XVII/J/479), SK none convened, PL
46 with committees. Not built: Mexico (hosts refuse UK addresses; the
orden del día appears on the morning of the sitting), Swiss committee
agendas (confidential; dates only, in a planning PDF), Hungary (CAPTCHA).
NL, FR, AT and BR already read committee meetings.

### 5. Debates, speeches, questions
Per country where the source is open: NL Handelingen, PL transcripts (the
endpoint timed out on 9 October), AT Stenographische Protokolle, CH, FR, IT
Senate, BR. Written questions where cheap (BR, PL interpellations, FR).


**Done, 10 October 2026 (branch `parity-debates`).** One shared module,
`src/chamber_store.py` (tables `<cc>_speeches`, `<cc>_questions`,
`<cc>_record_reads`; per-speech classification; the run loop; the edition
items), and one collector per country, `tools/<cc>_chamber.py`, run as a
step of each country's weekly through `tools/chamber_step.sh` (time-boxed to
what is left of the hour, at most ten minutes, never fatal, skipped on
GitHub). The edition gains "Said in the chamber" (one entry per debate,
speakers with a short excerpt each) and fills "Questions"; a Coverage line
says how many reports and speeches were read. Guard against long transcripts:
a speech is matched passage by passage in its own words (tier 1 in the
passage, or tier 2 when the debate's title is tier 1); a sitting is never
matched whole; the chair is never stored. Built: Netherlands (Handelingen,
Kamervragen), Switzerland (Bulletin, per-language lists), Austria (speeches
from the provisional protocol), France (comptes rendus, QE and QAG), Belgium
(Integraal Verslag), Poland (interpellations, written questions), Portugal
(perguntas and requerimentos), Brazil (requerimentos de informação). Not
built, with the reason in each scope doc's phase list: Polish transcripts,
Brazilian speeches, Italy (the Senate's SPARQL refuses us, 403), Spain
(dissolved until 23 December), Croatia and Slovakia debates, Belgian written
questions. The first Mini run of each step reads from 1 September 2026.

**Remaining speeches built 11 October 2026 (branch `gaps-speeches`):**
Croatia (`tools/hr_chamber.py`), Slovakia (`tools/sk_chamber.py`), Polish
speeches and Brazilian speeches (second feeds of `tools/pl_chamber.py`,
`tools/br_chamber.py`). Details and measured runs in each scope doc.

### 6. Later phases already approved (in each scope doc's phase list)
Set A BUILT 10 October 2026 (branch `parity-phases-a`; each scope doc's
"as built" section): French Senate (FR5), Eerste Kamer via web pages (NL4),
Slovak bill documents (SK6), Swiss Italian texts (CH6), Italy's official
Camera service (IT2). Set B below covers UY5, BO4, X8 and X7. Still to
build: regions and Landtage after national: built 12 October 2026 (Spain,
Peru, Mexico, Austria, Italy; below).

**IT3, Italy's regional councils, BUILT 12 October 2026 (branch
`regions-it`, docs/italy-regions-scope.md).** Covered: Lombardia (the
council's open data on dati.lombardia.it, with stage dates), Campania and
Marche (HTML bill lists) and the Provincia autonoma di Trento (open-data XML
of bills, motions, orders of the day, petitions): 958 acts, 22 on our ground
on the first run, five of them regional assisted-dying bills.
`tools/it_regions.py` into `it_reg_acts`; a "Regional councils" section in
the Italian edition; a step in `jobs/it-weekly.sh` (nothing to install).
Blocked: Veneto (Akamai 403), Puglia, Basilicata and Sicilia's ARS
(robots.txt), Molise (self-signed certificate); unreachable from the UK:
Abruzzo, Piemonte, Sardegna, Umbria, Valle d'Aosta. Not built yet (forms or
no list found): Lazio, Emilia-Romagna, Toscana, Calabria, Liguria, FVG,
Bolzano, the Trentino-Alto Adige regional council. No council publishes
member votes we can read (Lombardia's vote PDFs are a possible later phase).
Taxonomy-it v0.3 (12 October 2026, Chris: "Add the Mexico and Italy keyword
terms too"; gambling "tier 2 under marriage and family"): the proposed
regional terms are applied (`educazione relazionale`, `consultorio`,
`gioco d'azzardo` and its variants); 13 new Italian matches (9 bills, 4
regional acts) and 2 Swiss Italian, no false positives; regional rows
reclassify on the next weekly, the national bills on one Italy weekly run
with `IT_RECLASSIFY=true`.

**Set B, built 10 October 2026 (branch `parity-phases-b`):** X8
constitutional courts for Colombia (the exhortations file; the Court's
press releases are behind a keyed API and are not read), Ecuador (the
Court's WordPress API), Peru (the Tribunal's press notes, at its 30 s
Crawl-delay) and Portugal (acórdãos, 30 s apart, ten a week), into
`<cc>_rulings` (`src/courts.py`) and the Latam edition and the Portuguese
edition; Guatemala's court is a recorded gap (GT5). UY5 Diario vote totals
(`tools/uy_diario.py`), BO4 written questions (`tools/bo_questions.py`),
X7 OCR designed and guarded (`src/ocr.py`, `tools/pe_ocr.py`; install steps in
`docs/mac-mini.md`, nothing installed). One hand-run backfill after merge:
`jobs/latam-courts-backfill.sh`. Samples: `editions/latam-monitor-2026-06-30.md`,
`editions/latam-monitor-2025-08-31.md`, `editions/pt-monitor-2023-02-05.md`.

**AT6, Austria's Landtage, built 12 October 2026 (branch `regions-at`;
`docs/austria-regions-scope.md`).** Seven of nine Landtage (Wien,
Niederösterreich, Oberösterreich, Steiermark, Salzburg, Vorarlberg,
Burgenland; about 85 per cent of the population), each from its own system
(no two share a platform): `tools/at_landtage.py` into `atl_items` /
`atl_reads` (`src/atl_store.py`), titles classified with taxonomy-atch, a
`landtage` watchlist section by key, and a **Landtage** section in the
Austrian edition after the Watchlist (new additive hook
`Country.extra_sections`; other editions unchanged), with Steiermark's and
Oberösterreich's recorded decisions and their Klubs verbatim. A step of
`jobs/at-weekly.sh` (five minutes at most; a week's read is under one); no
new Mini job. Blocked: **Kärnten** (www.ktn.gv.at disallows every robot but
Google and Bing) and **Tirol** (lte.tirol.gv.at disallows every robot);
**RIS Landesrecht**, the only common source for adopted Land laws, is barred
by data.bka.gv.at's robots.txt and www.ris.bka.gv.at's bot check (parser
ready and tested, not read). Waiting on Chris: RIS permission, Wien's
Gemeinderat, Salzburg's unreadable robots.txt (treated as no rules).
**Vienna's Gemeinderat added 12 October 2026 (branch `vienna-gemeinderat`).**
The Wien reader also reads INFODAT with `committees=G` into `atl_items` as
the pseudo-Land `wien-gr` (key `wien-gr/<Id>`; no schema change), first read
a baseline in full, shown in the Landtage section as "Wien, Gemeinderat".
Live smoke read: 455 rows (23 pages, 28 s), 12 on our ground.

### 6a. Regions -- Switzerland's cantons BUILT 13 October 2026 (branch `regions-ch`, CH7)

Five of the 26 cantonal parliaments (`docs/switzerland-cantons-scope.md`),
each from its own system: **Zürich** (the Kantonsrat's CMI service, new
businesses and every business whose index sequence moved), **Bern** (the
Grosser Rat's daily OGD exports in German and French, with the Tagblatt's
votes and tallies), **Geneva** (the Grand Conseil's search, 17 French terms,
last year), **Vaud** (the lists of objects awaiting treatment) and
**Ticino** (the order of the day). `tools/ch_cantons.py` into
`ch_canton_acts` / `ch_canton_divisions` (`src/ch_store.py`), classified in each
canton's language (taxonomy-atch, taxonomy-fr, taxonomy-it for `ch`), a
`cantons` watchlist section by key (five seeded entries for Chris to
review), and a **Cantons** section in the Swiss edition after the Watchlist
(`Country.extra_sections`). 2,752 acts, 81 on our ground in the first reads
(Zürich's conversion-ban initiative, Bern's abortion and gender-reassignment
motions, Geneva's reassignment-for-minors and LIMOIG bills, Vaud's headscarf
postulate). A step of `jobs/ch-weekly.sh` (7-minute budget); no new Mini job.
**Blocked by robots.txt:** Basel-Stadt, Basel-Landschaft (whose open data
includes every member's vote since 2018), St. Gallen and Thurgau (their
Opendatasoft portals disallow `/api/`; Basel-Stadt and Thurgau read from
their APIs with written permission since 13 October 2026, members' votes
included), Aargau (`/grossrat` disallowed);
Ticino's acts search (disallowed; the order of the day is read instead).
**Not built yet:** Lucerne and Valais (undocumented JSON backends), the
smaller cantons. No canton read publishes member positions we can read.
Waiting on Chris: the four Opendatasoft cantons (permission, exemption or
leave), the seeded watchlist and four proposed terms.

### 6a-bis. Regions -- Belgium's communities and regions BUILT 13 October 2026 (branch `regions-be`)

`docs/belgium-regions-scope.md`. Education, youth, family allowances and
health prevention are community matters, so EVRAS, gender in schools and
family policy are decided here. `tools/be_regions.py` into `ber_docs`,
`ber_votes`, `ber_positions`, `ber_members`, `ber_reads`
(`src/be_regions_store.py`). Covered: the **Vlaams Parlement** from its open
data (ws.vlpar.be: 899 documents of the legislature with dated statuses,
recorded votes with every member's vote and fractie for documents on our
ground, 124 members); the **Parlement de Wallonie** from its documented Open
Data (505 documents, 75 members, name, group and constituency only); the
**Brussels Parliament and the COCOM** from the dossier file its site loads
(275 and 65 dossiers, French and Dutch titles); the **FWB** in part (its
newest-documents page and plenary agendas: the full index is an Algolia
search whose key is in the site code, not used). First read: 24 documents on
our ground (Flanders 17: the 18-week abortion resolution, ending intercountry
adoption, the persecution of Christians; Wallonia 2, Brussels 3, COCOM 2);
taxonomy-nl and taxonomy-fr for `be`, each title against its own language.
A "Communities and regions" section in the Belgian edition after the
Watchlist; a step in `jobs/be-weekly.sh` (300 s budget, about 20 s); no new
Mini job. A `regions` watchlist section, seeded with nine documents. Blocked:
the **German-speaking Community** (pdg.be and ostbelgien sites answer a
Cloudflare challenge, robots.txt included); not built: COCOF (script-only
search), the VGC (PDFs), votes outside Flanders (PDF reports). Proposed for
Chris (no taxonomy edited): `Groeipakket*`, `gezinsbijslag*`, `allocations
familiales` (area 9, tier 2), EVRAS spelled out (area 6).

### 6b. Regions -- Peru BUILT 12 October 2026 (branch `regions-pe`, PE4)

Peru's 25 regional governments and Lima Metropolitana, all at once
(`docs/peru-regions-scope.md`): `tools/pe_regions.py` reads El Peruano's
Normas Legales (one form POST a week; the gazette where every ordenanza
regional must be published) and each institution's council-act pages on
gob.pe (61 pages, 3 s apart), into `pe_regional_norms` (keyed
`<region>/<kind>/<n>-<year>`, the two sources merged on one row). Taxonomy-es
over heading and sumilla; 19 of 1,352 norms on our ground in the first read
(child marriage, the Arequipa ESI ordinance, gender-equality plans, violence
against women). Shown in the monthly Latam monitor as a "Regional governments
and Lima Metropolitana" sub-heading under Peru; tier-1 and watched norms also
alert. A step in `jobs/pe-weekly.sh` (budget 300 s); no new Mini job. Blocked
or not built: votes (regional councils publish no roll calls), sittings and
agendas (26 different sites, PDF or video), consejeros, El Peruano's full-text
search (client-side behind a bot-manager script; the Filtro form serves the
same listing in HTML). Cajamarca, Puno, San Martín, Huánuco and Lima
Metropolitana keep stale gob.pe pages and are covered by the gazette alone.

**Spain's regional parliaments, built 12 October 2026 (branch `regions-es`,
`docs/spain-regions-scope.md`):** all seventeen communities' laws and
decree-laws from the BOE's open-data summaries (Spanish for every community;
153 acts from January to 9 October 2026), plus bills in passage from the
lists of Andalucía (RSS), Canarias, La Rioja (government bills) and
Cantabria, classified with `taxonomy-es`; the Corts Valencianes' bills
(Valencian only) are classified with `taxonomy-ca` since 12 October 2026. A "Regional
parliaments" section in the Spanish edition and one DM line; a step in
`jobs/es-weekly.sh` (no new job, nothing to install). Blocked: Madrid,
Navarra and Galicia (Sucuri, Cloudflare and Akamai bot checks, never
bypassed), Murcia and Extremadura (robots.txt disallows all), País Vasco,
Illes Balears and Aragón's tramitación base (no answer from the laptop),
Cataluña (Catalan only, open-data page 500), Castilla y León, Castilla-La
Mancha and Asturias (no machine-readable bill list). Canarias' open-data API
sits under a robots-disallowed `/api/`.

**Spain and Mexico terms, 12 October 2026 (branch `spain-terms`):**
taxonomy-es v0.3 adds "del concebido" (area 1, tier 1) and "apoyo a la
familia" / "medidas de apoyo a la familia" (area 9, tier 2), shared, so
Madrid's Ley 5/2026 on the conceived child now matches (areas 1 and 9); for
the Mexican state congresses, "crímenes de odio" / "crimen de odio" (area 7,
tier 2) and "violencia vicaria" (area 9, tier 2), shared on measurement; the
other proposed Mexican terms were already in the list. New
`docs/keyword-taxonomy-ca.md` (Catalan/Valencian, unmeasured draft, Chris
approved) generates `config/taxonomy-ca.yaml`; `tools/es_regions.py`
classifies the Corts Valencianes' bills with it, so they are no longer an
unclassified gap (the 10 stored: all classified, none on our ground); run
`ES_RECLASSIFY=true` once on the Spain weekly to classify rows already
stored. Counts in the masters' notes.

### 7. Campaign tools
Debate packs, campaign briefs (`docs/brief-builder`), campaign targets: only
once 5CA exists for a country, and only where CitizenGO runs campaigns there.

**Campaign targets and outcomes built 10 October 2026 (branch `camp-targets`;
docs/5ca-notes.md, "Campaign targets and outcomes for the new countries").**
`tools/country_campaign.py` (src/country_campaign.py) is `cgo_campaign.py` for
every country in `src/country5ca.COUNTRIES`: open a campaign on an area in a
chamber (a snapshot of the confirmed-only 5CA), suggest targets (`+`, `-`,
mixed confirmed records), add targets by name (`--by`), find and record the
outcome vote with our side, score it. Before sign-off it suggests nobody and
lists candidates by vote record, each "not a target until the stance is
confirmed". Petition performance joins from `data/looker/<cc>_campaigns.tsv`
(the UK export's shape); no country has one yet, and the command says so.
Manual only, no job. Still open: Chris to pull the first country export from
Looker (the list prefix per country is a guess: `PL`, `IT`, ...).

**Debate packs built 10 October 2026 (branch `camp-debate-packs`).**
`tools/country_debate_pack.py --country cc --date D --find WORDS | --item KEY`
(src/country_debatepack.py) assembles one upcoming or recent debate on our
ground for the 15 own-edition and 11 collected Latam countries: the item and
bill, the agenda slot, the votes on the bill and topic, likely speakers
(`--speakers`), members to watch, every member's record and profile link, and
the campaigner checklist, in the country's language (src/debatepack_i18n.py).
Manual, no job. Placements only from confirmed readings: until a signer
confirms, every pack renders "awaiting sign-off". Usage in each scope doc and
docs/debate-pack-social.md, "New countries".

**Debate today and the live read built 10 October 2026 (branch
`camp-live-debate`).** `tools/country_debate_today.py` and
`tools/country_live_debate.py` (src/country_live.py), the UK pair generalised,
for the countries whose chamber source publishes the day's speeches the same
day, measured on the live sources: the Netherlands (Handelingen, 2.5 to 3
hours behind, re-issued all day), Switzerland (the Bulletin, during the
sitting by the Parliament's account; to confirm in the Wintersession),
France (each sitting's compte rendu the same night) and Belgium (the
Thursday record the same evening). Not Austria (speech files the next day or
later), nor Poland, Brazil, Portugal (questions only) or any country without
a speech collector. The day is read by each country's own collector into an
in-memory store; the real store is only read. The live read sets each
speaker's words beside their votes on the area and names a contradiction
only when the vote's reading is CONFIRMED and the words have been read by a
person or the session judge (`--queue-out` / `--reads`); until then
"awaiting sign-off". Debate today is STEP 1B of the existing 16:45 net task
(`ops/scheduled-tasks/debate-day-net.md`): the task lives on Chris's work
account; update it from the file.
Table and usage: docs/debate-pack-social.md, "New countries".

**Campaign briefs built 10 October 2026 (branch `camp-briefs`).**
`tools/country_briefs.py` (`src/country_briefs.py`, phrases in
`src/brief_phrases.py`, lists and languages in `config/country-briefs.yaml`)
drafts an RF4 brief per watched or tier-1 bill that moved in the last 90 days,
in every new country with a collector (the fourteen own editions and eleven
Latam countries), as a step of its weekly job. Facts from the store only, no
AI call; every cell the record cannot fill is a `[CAMPAIGNER: ...]` line. The
ask, the 5CA, the targets and the segment split come from CONFIRMED stances
only, so every brief is NOT READY until its bill's direction
(`--confirm-direction`, new in `tools/country_5ca.py`) and every reading of
its votes are confirmed. Unedited briefs refresh weekly; edited ones are left
alone. Language: English, per rulebook rule 6 (Chris, 10 October 2026; #75).
Open: the framing glossary, the allies and opponents registers and Bluebook
access.

### 8. Vote meanings (what a Yes and a No meant)

**Built 11 October 2026 (branch `ukp-meanings`).** `src/vote_meanings.py`
and `tools/vote_meanings.py` give each watched and tier-1 vote in the 21
countries of `src/country5ca.COUNTRIES` one plain-English line for each
lobby, stored per division in the store's `vote_meanings` table with its
source. Rules first (the kind of vote from its wording, named forms such as
Poland's re-passage over a veto, Spain's toma en consideración, the Latin
American "en lo general", Switzerland's own Bedeutung lines through a fixed
table, and the bill's English description from the watchlist or
`bill_directions`); then the free session judge, in the Sunday
editions-session-judge job AFTER the editions' scores and only with what is
left of the week's ~100 items, for votes the rules cannot read and lines
that can only quote a source title. A person overrides any line in
`config/vote-meanings-<cc>.yaml` (file-based, like the UK). A meaning says
what a lobby voted for, never whose side it was on: the stance stays a
signed reading. Not covered: Colombia, Bolivia, Panama, Honduras, Uruguay,
Venezuela and Nicaragua (no recorded votes per division to attach a line
to; Uruguay's Diario totals are not divisions of a bill).

### 8. Public vote pages, vote tracker and bill timelines (UK feature parity)

**Built 11 October 2026 (branch `ukp-vote-pages`).** `src/country_votes.py` and
`tools/make_country_votes.py`, one generator for every new country with
member-level or party-group votes (IT, CH, FR, NL, BE, AT, PT, PL, SK, HR,
ES, HU, BR, AR, MX, CL, PE, EC, DO, SV, GT, CO), generalising
`make_au_votes.py`, `make_us_votes.py`, `make_ie_votes.py` and the UK
tracker. Three outputs in `partner_site/`, behind the partner passphrase like
every UK vote page: `<cc>-votes.html` (the votes on our ground as the edition
classifies them, latest 300, with the store's tally and result, the split by
party or group, who voted against their group's majority and every member's
position verbatim, plus a member search; template
`templates/country-votes.html`), `votes-countries.html` (one row per country
and the latest votes across all of them) and `bill-timelines.html` (each
watched bill the store holds: introduced, the stages the store keeps, Spain's
whole procedural history, every `country_agenda` slot, every recorded vote,
its end). Members, parties and party bases come from
`src/member_profiles.py` (X5 DERIVED and X6 as-listed labelled on every
line); tallies and readings from `src/country5ca.py`. "Against their group"
counts recorded positions whose party is the party at the vote only: never
the non-attached (#80), never derived or as-listed parties. A division whose
reading is not CONFIRMED ships with no direction at all ("awaiting
sign-off"); no page places anyone in a 5CA column. The partner nav links the
tracker and the timelines (src/partner.py `VOTE_PAGES`) once they exist.
Weekly: a step of `jobs/editions-session-judge.sh` after the judge (and on a
judge gap), committed with `partner_site`, shipped by Monday's deploy.
Watchlist `why:` lines are never shown (they hold internal reasoning).

## Blocked, waiting on replies

All from cjoyce@citizengo.net.

| Item | Asked of | Status |
|---|---|---|
| Hungary bills and votes (CAPTCHA): W-API token | api-reg2@parlament.hu (follow-up cc kozadat@parlament.hu) | sent 9 Oct, follow-up 12-13 Oct; karzat covers 9 May to 28 Aug meanwhile |
| Spain Senate (403 everywhere): open data | informacion@senado.es | sent 9 Oct |
| Paraguay (SILpy robots.txt disallows) | parlamentoabierto@senado.gov.py, cc silpy@diputados.gov.py | sent 9 Oct |
| meineabgeordneten.at licence | office@meineabgeordneten.at | sent 9 Oct |
| Open States (US) | contact@openstates.org | replied with paid tier pricing. No budget: free tier kept, free routes built 13 Oct (#161, #166). Closed |
| Australia | webmanager@aph.gov.au | sent 9 Oct |
| Guatemala court (bot challenge) | comunicacion@cc.gob.gt, asked to forward to the Unidad de Información Pública | sent 12 Oct |
| El Salvador missing votes (sessions 41-64, 98): LAIP request | transparencia@asamblea.gob.sv | sent 12 Oct |
| France clip agreement | communication@assemblee-nationale.fr | **granted 12 Oct** (Cellule GILDA, Fabien Chauvineau): clips allowed if not distorted or modified, credit « Archives audiovisuelles de l'Assemblée nationale ». Recorded 13 Oct (`config/clip-sources.yaml` fr: allowed, trim-only). Closed |
| Belgium clip agreement | pri@dekamer.be | sent 12 Oct |
| Uruguay main site (403 everywhere): open-data team | datosabiertos@diputados.gub.uy, cc ctip@parlamento.gub.uy | sent 12 Oct |
| Argentina Diputados roll-call votes (open-data set stops Feb 2020) | dtl.dgis@hcdn.gob.ar, cc dip@hcdn.gob.ar | sent 12 Oct (the sites answered the laptop that day) |
| Panama segLegis (robots.txt answers HTTP 500, so not read) | bhislop@asamblea.gob.pa (open-data maintainer), cc wmaster@asamblea.gob.pa | sent 12 Oct |
| San Luis Potosí Congress (Sucuri bot check): access | unidadtransparenciaslp@gmail.com | sent 12-13 Oct; adopted decrees read from the gazette meanwhile (#155) |
| Campeche Congress (robots.txt disallows all): access, and whether legislacion.congresocam.gob.mx may be read | procesoslegislativos@congresocam.gob.mx | sent 12-13 Oct; gazette read meanwhile (#155) |
| Basel-Stadt open data (`/api/` disallowed to all but Googlebot) | opendata@bs.ch, cc parlamentsdienst@bs.ch | **granted 13 Oct** (Orhan Saeedi, Statistisches Amt): use the API under the licence, link the data source; batches if slow. Built 13 Oct (`permissions-1013`): business and members' votes from data.bs.ch, dataset linked on every item. Closed |
| Basel-Landschaft open data (same) | daten@bl.ch, cc landeskanzlei@bl.ch | **granted 13 Oct** (Johannes Hool, Statistisches Amt): the Landrat's open data, votes included, via the API, large-scale fine; the `/api/` rule targets generic crawlers. Built 13 Oct (`ch-bl-ods`): business, authors, documents and members' votes from data.bl.ch, dataset linked on every item; baselland.talus.ch is the fallback. Closed |
| St. Gallen open data (same) | statistik@sg.ch, cc parlamentsdienste@sg.ch | sent 13 Oct; ratsinfo.sg.ch read meanwhile (#177) |
| Thurgau open data (same) | ogd@tg.ch, cc grossrat.sk@tg.ch | **granted 13 Oct** (Felix Lorenz, Amt für Daten und Statistik): targeted API retrieval intended, Grosser Rat datasets about weekly, commercial and non-commercial use. Built 13 Oct (`permissions-1013`): business and members' votes from data.tg.ch. Closed |
| Aargau (robots.txt disallows the parliament section) | parlamentsdienst@ag.ch | sent 13 Oct; adopted acts from the AGS meanwhile (#177) |
| Western Australia Parliament (robots.txt answers 403): allow our UA | receptionservices@parliament.wa.gov.au, cc laquery@parliament.wa.gov.au | sent 13 Oct; Acts as passed only meanwhile |
| Northern Territory Assembly (robots.txt answers 403): allow our UA | LA.Committees@nt.gov.au | sent 13 Oct; bills by session meanwhile |
| Minas Gerais ALMG open-data API (robots.txt disallows) | ouvidoria@almg.gov.br | sent 13 Oct; the website's bill search read meanwhile |
| Costa Rica (refuses foreign connections) | participacion-consultas@asamblea.go.cr takes internal senders only; no external address published | bounced, parked |

## Rules to keep (learned the hard way)

- Never solve or bypass CAPTCHAs or bot checks; respect robots.txt; never use
  credentials found in a site's code (Ecuador portal, DR Senate, Peru's
  encrypted endpoint: PE2 left out).
- When a source blocks us, explore legitimate alternative routes (an official
  gazette, a documented API, open data, a compilation on another official
  host, an email to the source) before recording a gap; never bypass the
  block (Chris, 13 October 2026: "Do this always when AI is blocked").
- Every source over https. **One dated, named exception** (Chris, 13 October
  2026: "Allow the narrow exception"): ALEP's documented open-data API,
  `http://webservices.assembleia.pr.leg.br/api/public/` (its https port has
  a self-signed certificate and answers 403), recorded in one place,
  `src/http.PLAIN_HTTP_EXCEPTIONS`. GET only, our UA, no credentials; every
  item says "(via ALEP open data, unencrypted)"; laws it names are
  cross-checked against the Casa Civil's https list (a mismatch is a gap).
  `tests/test_db_state.PlainHttpTests` fails on any other http:// URL in
  `src/` or `tools/`, and `HttpClient` refuses a POST over HTTP or any
  other path on that host. No new exception without Chris, dated, in that
  dict.
- A robots.txt that names other agents but has no group covering our UA
  (Santa Fe's SIEL) allows us; the reader checks before every run and stops
  if a rule ever covers our UA (`GuardedClient.disallows_for_us`). TLS
  verification stays on everywhere; fix a failing host by finding the
  hostname that verifies (Salta), never by trusting a certificate.
- GitHub-side reads for hosts only GitHub's runners reach go through
  `tools/github_half.sh` at the start of the Mini's weekly (dispatch, wait
  for the pull, refetch the store, exclude those sources); never a new cron
  or a laptop dispatch.
- No paid data tiers, paid proxies or local VPN exits (Brazil, Mexico)
  without Chris; GitHub and other legitimate alternatives first.
- Never hand-edit generated taxonomy YAML; edit `docs/keyword-taxonomy-*.md`
  and regenerate. `taxonomy-qc` stays unchanged for Belgium and Switzerland.
  An English taxonomy change needs the hand-run retag on the Mini
  (`jobs/retag-backfill.sh` with `RETAG_BASELINE`, plus `CA_RETAG`).
- AI judge: the paid API judge stays off (X16); the free session judge runs
  on the Mini under the work account's plan, capped at about 100 items a week.
- Never dispatch store-writing GitHub workflows from the laptop (they lose the
  publish race to Mini jobs). One store-writing Mini job at a time.
- Guatemala and Mexico run on GitHub, fortnightly (alternate ISO weeks), as
  their sites refuse UK connections (the Mini included).
- Member-level claims: non-attached members are never counted as breaking
  from a group (#80); party at the vote needs history (X6) or a label.
- New Mini jobs: add them to `ops/install_country_jobs.sh` and rerun it on the
  Mini (`cd ~/runner/parl-monitor && git pull --ff-only && bash ops/install_country_jobs.sh`).
- Ownership: the 30 new countries and Latam were this session's; US, IE, AU,
  Canada, devolved, EU, DE and UN belong to the Ireland/Australia session.

## Reaching the Mini

The Mini's Claude sessions run on the work account, so a personal-account
session cannot message them. From the laptop the Mini is reachable by SSH
with the `parl_mini` key (Chris approved, 10 October):
`ssh -i ~/.ssh/parl_mini -o IdentitiesOnly=yes christopherjoyce@christophers-mac-mini.local`.

- **Do not start `mini_run.sh` over plain SSH:** `gh` reads its login from
  the keychain, which SSH cannot open, so the job fails at "mark running"
  (HTTP 401). Run hand jobs as a one-shot launchd job instead: write a plist
  to /tmp with `RunAtLoad` true and `KeepAlive` false, `launchctl bootstrap
  gui/$(id -u) <plist>`, then `launchctl bootout` it when done.
- Over SSH, `claude` and `gh` live in `~/.local/bin`.
- Installing a new plist: `ops/install_country_jobs.sh` (idempotent), or copy
  one plist from `git show origin/main:ops/launchd/<label>.plist` and
  bootstrap it, without pulling the runner clone while jobs are running.
- A work-account session on the Mini can run Mini steps directly.

## Regional layer: Mexico's 32 state congresses (12 October 2026)

Scope and build: `docs/mexico-regions-scope.md`. Code: `tools/mxs_collect.py`,
`src/ingest/mxs_<state>.py` (13 readers), `src/mxs_store.py` (`mxs_items`,
`mxs_reads`), `src/mxs_edition.py`, `config/watchlist-mx-states.yaml`,
`tests/test_mxs.py`. A step of `jobs/mx-collect.sh` (the Mexican edition's
fortnightly GitHub job; no new Mini job), on a 15-minute clock.

- **Covered (13):** Estado de México, Ciudad de México, Chiapas, Oaxaca,
  Chihuahua, Tamaulipas, Baja California, Sinaloa, Yucatán,
  Quintana Roo, Tabasco, Aguascalientes, Nayarit: every iniciativa (and
  punto de acuerdo where listed) with date, author, committee and status
  where the source gives them, classified with taxonomy-es (mx). The
  edition has a "State congresses" section and the DM a line.
- **Unreachable from the UK (5):** Veracruz, Guanajuato, Nuevo León,
  Michoacán (https), Zacatecas; the step asks each from the runner every
  run and the edition says if one answers.
- **Blocked (4):** Puebla (Cloudflare challenge; decrees via the SCJN), San Luis Potosí (Sucuri
  challenge; decrees via its gazette), Campeche (robots.txt disallows all), Durango (Wordfence geo
  block). Never bypassed.
- **Not built (10):** Jalisco (77 s a page), Querétaro (plain HTTP only),
  Guerrero, Coahuila (JSF),
  Sonora (thin), Hidalgo, Morelos (late PDFs), Tlaxcala, Colima (undated),
  Baja California Sur.
- **No member votes yet:** Baja California and Estado de México publish
  them in HTML, Tamaulipas, Coahuila and Tabasco in PDFs (phase 2), with
  the SCJN list of recent state reforms for enacted laws across all 32.
- **Alternative routes (12 October 2026, Chris: "prepare alternative
  methods too"):** where a congress's own site is closed, the decrees it
  adopted are read from the state's official gazette, on a separate
  government host, never touching the congress's site or any bot check:
  **San Luis Potosí** (gazette search JSON), **Campeche** (SECCIÓN
  LEGISLATIVA edition PDFs via the gazette's own full-text search),
  **Durango** (each edition's HTML contents) and **Querétaro** (La Sombra
  de Arteaga's annual index PDF, over HTTPS). Adopted acts only, no bills
  in passage; the edition marks them "(from the official gazette)".
  `src/ingest/mxs_{slp,cam,dgo,qro,pue}_gazette.py`, same step and clock.
  **Puebla** (13 October): its gazette refuses UK connections, so its
  decrees are read from the Supreme Court's compilation of the gazette
  (legislacion.scjn.gob.mx, the 50 most recent Puebla reforms, one
  postback of the page's own form; `src/ingest/mxs_pue_gazette.py`, #158).
  Details in `docs/mexico-regions-scope.md`.

## Regional layer: Brazil's state assemblies (13 October 2026)

Scope and build: `docs/brazil-regions-scope.md`. Code: `tools/br_states.py`,
`src/brs_store.py` (`brs_bills`, `brs_votes`, `brs_positions`,
`brs_members`, `brs_reads`), `src/brs_edition.py`,
`config/watchlist-br-states.yaml` (empty), `tests/test_br_states.py`. A step
of `jobs/br-weekly.sh` (600 s; no new Mini job), shown as a "State
assemblies" section of the Brazilian edition and one DM line.

- **Covered (10 of 27):** São Paulo (ALESP open-data files: every PL, PLC,
  PEC and PDL of the legislature, authors with party, current stage, and
  committee votes with each member's vote: 5,236 bills, 224 on our ground,
  115 committee votes on them), Minas Gerais (the website's bill search:
  authors with party, situação; bill pages for bills on our ground), Rio de
  Janeiro (ALERJ's Notes view: author, committees, date), and seven SAPL
  houses through the one Interlegis API (Acre, Alagoas, Amazonas, Paraíba,
  Piauí, Rondônia, Tocantins: bills, plenary vote tallies, the latest
  tramitação for bills on our ground). Roraima and Maranhão's SAPL are
  tried every run.
- **Blocked:** Paraná (bill and vote searches behind reCAPTCHA; never
  bypassed); ALMG's open-data API (robots.txt disallows all; the website is
  read instead).
- **Unreachable from the UK (9):** Rio Grande do Sul, Santa Catarina,
  Bahia, Distrito Federal, Espírito Santo, Rio Grande do Norte, Amapá,
  Maranhão, Mato Grosso.
- **No usable list (6):** Goiás, Ceará, Sergipe, Pará (callback form),
  Mato Grosso do Sul (JavaScript app), Pernambuco (open data without bills).
- **Flaky:** ALMG and ALERJ time out or drop connections for spells; a gap
  each run they fail, resumed the next.
- **Decided 13 October:** ALMG emailed; state watchlist seeded (#179);
  no Brazilian vantage point (GitHub and alternatives first).

### Second pass: alternative routes (13 October 2026, branch `br-states-alt`)

The standing rule (look for a legitimate other route when blocked, never
bypass) applied to the 17 assemblies not covered. Per-assembly table of
routes tried: `docs/brazil-regions-scope.md`, "Alternative routes".

- **Now covered: 16 of 27.** New sources of `tools/br_states.py`, each
  item's edition line ending "(via ...)" (`brs_store.VIA`): Rio Grande do
  Norte (the JSON ALRN's Transparência Legislativa app loads: bills with
  party and stage, plenary results), Ceará (ALECE's www2 proposições
  lists: bills, stage, law number), Pernambuco (ALEPE's open-data host,
  `proposicoes/projetos`: bills with authors), Pará (ALEPA's search as a
  plain form POST: newest ten a type, gaps by number), and **adopted laws
  only** for Paraná (the Casa Civil's Sistema Estadual de Legislação) and
  Goiás (the Casa Civil's legislation API). About a minute a run, inside
  the step's 600 s. ALMG's reader now retries (30 s, 90 s) within the
  budget.
- **GitHub's runners only:** Santa Catarina (e-Legis) and Mato Grosso
  ("Projetos em tramitação" report). **Santa Catarina BUILT 13 October 2026**
  (branch `us-github-states`, source `sc`, read on GitHub: see "The
  GitHub-side step" under US states below). Mato Grosso not buildable: its
  report pages and filters only under `/proposicao?` (disallowed by
  robots.txt) and its API needs OAuth credentials (401).
- **Still not read:** Rio Grande do Sul, Distrito Federal, Espírito Santo,
  Amapá, Maranhão (no answer from the UK or GitHub; DF's SINJ backend is
  disallowed by robots.txt), Roraima (403), Mato Grosso do Sul (proof-of-work
  captcha), Sergipe (no list), Bahia (ALBA's list stops in July 2025;
  LegislaBahia's robots.txt reads as disallowed).
- **LexML Brasil:** robots.txt disallows `/busca/`, where its SRU lives; not
  used.
- **Taxonomy noise:** `religios*` (religious tourism, sanctuaries, festas,
  utilidade pública), `transplante*` (transplant services without organ
  donation), `casamento civil` (community wedding programmes) and the
  endometriosis/infertility awareness weeks are left out of the Brazilian
  edition by `exclude_titles` in `config/edition-noise-br.yaml` (no
  taxonomy change); measured before/after in the scope doc.
- **Decided 13 October:** ALEP's API allowed as the one HTTP exception
  (third pass below); LexML not emailed; SC built on the GitHub-side step.

### Third pass: Paraná's bills over the HTTP exception, LexML (13 October 2026, branch `br-parana-lexml`)

Chris, 13 October: Paraná "Allow the narrow exception"; LexML "Yes, both"
(look for an allowed interface; find the contact).

- **Paraná's bills now read** (`alep`, `tools/br_alep.py`): ALEP's
  documented open-data API over plain HTTP, the repository's single
  exception (Rules to keep). Its bill list is a POST, so it is not used:
  bills are read one by one with the documented `GET /proposicao/{código}`,
  walking up the código sequence from the last one seen (about 125 new
  códigos a week across every document type; 200 GETs a run at most, about
  three minutes, inside the step's 600 s). PL, PLC, PDL and PEC with author,
  received date, the latest substantive tramitação step, plenary results
  ("1º TURNO - APROVADO", result only) and committee decisions ("APROVADO O
  PARECER FAVORÁVEL"). **No member votes**: the API has none, and ALEP's
  "Controle de votações" is reCAPTCHA-gated. Each item: "(via ALEP open
  data, unencrypted)". A law ALEP names is checked against the Casa Civil's
  https list (`pr`, read first in the same run): another title under the
  same number, or the same text under another number, is a gap line and
  ALEP's copy is not trusted. Measured: 22 of 23 sampled 2026 laws match;
  the one mismatch is real (ALEP's PL 493/2026 "Lei 23976/2026" is the Casa
  Civil's Lei 23276/2026).
- **LexML: no allowed interface.** Its robots.txt allows only `/urn` and
  `/sru` (and static files); `/sru` answers 404, and the URN resolver
  needs a known URN. The documented webservice (the Senate's open-data
  catalogue, "Webservice do acervo do Portal LexML") is the SRU under
  `/busca/`, disallowed; the catalogue's own pages sit behind a JavaScript
  bot check (not bypassed). OAI-PMH is LexML's harvesting protocol in the
  other direction (LexML harvests the providers; it exposes none), and
  there are no published dumps (github.com/lexml holds code and schemas
  only). The states LexML holds (SC, AL, RO, AM, MG, SP) are all read
  already. Nothing built.
- **LexML contact for a permission request:** `lexml@senado.leg.br`
  ("Equipe LexML - Senado Federal/Prodasen", tel. (61) 3311-3673), from the
  official LexML toolkit's leiame.txt,
  https://github.com/lexml/lexml-toolkit/blob/master/lexml-toolkit-dist/src/main/doc/leiame.txt
  (projeto.lexml.gov.br/contact-info answers 403). Nothing sent.


## US states: free alternatives beside Open States' free tier (13 October 2026)

Chris: "We can't pay for Open States access so may need to explore
alternatives whilst keeping the current tier we have." Built on branch
`us-states-alt`; details and measurements in `docs/us-states-scope.md`
("Free alternatives beside the free tier").

- **Kept:** the Open States collector as it was (bulk files for the week,
  the free key's 250 a day for the last day), with a smarter top-up:
  watched bills, then tier 1, then the rest; states a direct reader covered
  are skipped, and while LegiScan is active only watched and tier-1 bills
  are topped up (`--topup-all` restores the old behaviour).
- **LegiScan** (`tools/us_states_legiscan.py`): all 50 states, same day, on
  the free public key; CC BY 4.0, credited in the edition. Planned for a
  9,000-query month (the manual says 30,000; one LegiScan page says 10,000).
  **Dropped** by Chris on 13 October (no key; see "Other routes" below).
  Without a key the step skips with one line.
- **State feeds** (`tools/us_states_direct.py`, no key): Kansas KLISS API (1
  request, adds the votes Open States lacks), California's leginfo daily
  change files (floor votes with names), the Texas Legislative Council's FTP
  (from the 90th Legislature, January 2027). Smoke read: KS 68 bills on our
  ground and 92 tallies; CA 35 changed bills in recess; TX 25 files read.
- **No duplicates:** `merge_foreign` adds to Open States' row; a bill it
  does not hold yet is stored under the source's ID and superseded when
  Open States' file catches up (`uss_bill_sources`, `uss_source_ledger`).
- **Steps:** two lines after the Open States step in `jobs/us-weekly.sh`
  (6 minutes on GitHub, 15 on the Mini for the feeds; 5 and 15 for
  LegiScan). No new Mini job.
- **Other routes (13 October 2026, branch `us-states-routes`).** Chris:
  "Where states block find other routes"; then "Legiscan needs an API for
  each state so look for other methods": **LegiScan dropped**, no key
  needed (its step skips). `tools/us_states_routes.py`, no key, robots.txt
  asked every run: **Pennsylvania** (LDPC bill-history export, every bill
  hourly; PA joins `DIRECT_SOURCES`), **Missouri** (House XML exports,
  Crawl-delay 20, capped), **Arkansas** (bill pages and roll calls by name;
  Open States has no AR votes). One more line in `jobs/us-weekly.sh` (15
  minutes on the Mini, 5 on GitHub); heartbeat "US states routes" in
  `tools/coverage.py`. Smoke: PA 5,163 bills, 114 merged, 12 new on our
  ground. Per-state table (NJ, NY, MA, OH, FL, TN, PA, MI, GA, MO, AK, AL)
  in `docs/us-states-scope.md`, "Other routes, state by state". Tennessee's
  robots.txt closes it to all but search engines; Georgia's web services
  time out from the UK and GitHub. **Needs Chris (a decision, not a
  sign-up):** New Jersey (an Access database, 175 MB), Massachusetts' API,
  New York's Senate API (free key) and Michigan answer GitHub's runners but
  not the Mini; a GitHub-side states step would be needed to use them.
- **The GitHub-side step (13 October 2026, branch `us-github-states`).**
  Chris: "Add the GitHub step, skip NY", and the same day: include Brazil's
  Santa Catarina and Mato Grosso. `tools/us_states_github.py` reads
  **New Jersey** (the Legislature's nightly text export DB2026_TEXT.zip,
  1.4 MB, the same tables as the 175 MB Access file, which holds no vote
  tables and so is not downloaded and needs no mdbtools; floor votes with
  every member from `pub.njleg.gov/votes/` A2026.zip and S2026.zip; NJ joins
  `DIRECT_SOURCES`), **Massachusetts** (its documented API: the documents
  list, then histories of the bills on our ground, 80 a run on the half, 40
  inline; House tallies from the history lines, Senate roll calls with
  members) and **Michigan** (under its Automated Data Collection Policy,
  1.5 s apart: the activity search since the last read, bill pages for bills
  on our ground, roll-call totals). New York stays on Open States.
  Brazil: `tools/br_states.py` source `sc` (ALESC's e-Legis list). **Mato
  Grosso is not buildable:** its report pages and filters only under
  `/proposicao?`, which robots.txt disallows, and its API answers 401
  without OAuth credentials. Edition lines say "(via ...)".
  **Store safety and schedule:** no new cron. `tools/github_half.sh` (one
  helper for the Senate half, the US states half and the Brazil half): at
  the START of the Mini's Friday US weekly (10:00 London) and Saturday
  Brazil weekly (09:30 London), before anything is written and while the
  Mini holds its lock, the Mini dispatches the same workflow with
  `states_github=true` (US: together with `senate_only` when senate.gov
  refuses it, one run), waits for its `pull` job to pass, fetches the store
  again and leaves those sources out (`--exclude-states nj,ma,mi`,
  `--exclude-sources sc`). GitHub's run is in the `parl-monitor-state`
  concurrency group and publishes with `db_state.py --push` (lineage check).
  GitHub's own backup crons (US Friday 10:00 UTC, Brazil Saturday 09:30 and
  13:30 UTC) read them inline. Nothing to install on the Mini (`git pull`
  is enough); `GH_TOKEN` comes from `gh auth token` in `tools/mini_run.sh`,
  as for the Senate half (nothing to add to `~/runner/env`). Heartbeat
  "US states GitHub" in `tools/coverage.py`.

## Regional layer: Poland's 16 voivodeship assemblies (13 October 2026)

`tools/pl_regions.py` into `plr_acts` / `plr_reads`
(`src/pl_regions_store.py`), a step of `jobs/pl-weekly.sh` (no new Mini
job), robots.txt asked at run time (`src/robots_guard.py`), classified with
taxonomy-pl plus watchlist-pl's new `regional` section by key. The Polish
edition has a "Regional assemblies" section. Scope:
`docs/poland-regions-scope.md`.

- **Journals, 15 of 16:** fifteen voivodes' official journals run the same
  e-Dziennik platform with a JSON month list: every sejmik's published acts
  (local law, budgets, statutes, programmes) and the voivode's rulings on
  them, two requests a journal a run. Kujawsko-Pomorskie's journal does not
  answer from the UK (listed, `--region kp` tries it).
- **Registers of resolutions, 13 of 16** (4 on the first build, 9 more the
  same day after Chris's "Build all reachable ones"): Mazowieckie and Śląskie
  (the same BIP CMS), Łódzkie (one table of the term), Podkarpackie (sittings
  with their resolutions as attachments), Małopolskie, Pomorskie and
  Dolnośląskie (one platform: a JavaScript application over its own JSON API
  at `/api/` on the same host, which robots.txt allows), Lubelskie (the
  page's own DataTables JSON call), Świętokrzyskie (the term's register PDF,
  read with pypdf: a gap where pypdf is missing), Wielkopolskie (sittings
  with a table each), Warmińsko-Mazurskie (a GET filter of the BIP's act
  list), Lubuskie (the BIP's own filter form, a POST, cookies kept for the
  run) and Kujawsko-Pomorskie (no list of adopted resolutions is published
  and the sejmik's own site answers us 403: the sittings' agendas are read
  and their draft resolutions stored as drafts, shown under "On a sejmik's
  agenda"). Every resolution, binding or not, so stanowiska, apele and
  declarations, which the journals never carry.
- **Not read:** three registers: Zachodniopomorskie (since 2021 a staff
  application, baw2.wzp.pl, whose bundle has no public list endpoint; older
  resolutions are an article), Podlaskie (BIP domain gone), Opolskie (times
  out); councillors' recorded votes and members (PDFs per sitting, phase 2);
  eSesja (`*.esesja.pl`) answers with a Cloudflare challenge: blocked,
  never bypassed.
- **First run (scratch store):** 892 acts with four registers; 3,041 with
  thirteen (2,961 from the registers), 106 s for the first read and 74 s
  for a weekly one, inside the step's five minutes (unchanged). 25 on our
  ground after the watchlist (2 at tier 1, 23 at tier 2); two place or institution names the religion terms
  caught (Gmina Kościelisko, the Catholic University of Lublin) are now in
  `config/edition-noise-pl.yaml`.
- **Taxonomy-pl v0.3** (Chris, "Add both"): "Kart* Praw Rodzin*" (area 9,
  tier 1) and "stref* wolne od ideologii" (area 5, tier 1). National store:
  0 matches for either. Regional: the Family Charter term 1 in the live read
  (Małopolskie's answer to a Family Charter petition, March 2026) and 2 in
  the registers' history (petitions in Lubelskie 2022 and Świętokrzyskie
  2022), no false positive; the zones term 0 (the sejmiki titled their
  declarations "ideologii LGBT", already matched).
- **Regional watchlist seeded** (Chris, "Yes, seed it"): 19 entries in
  `config/watchlist-pl.yaml`'s `regional:`, 5 from the live run and 14 from
  the 2019-20 declarations and their repeals in Lubelskie, Małopolskie and
  Świętokrzyskie, with exact keys as the readers store them. A later act of
  the same voivodeship citing a watched act's number ("uchylenia uchwały nr
  X/125/19") or an entry's `cites:` phrase inherits its areas
  (`src/pl_regions_store.cited`). Łódzkie's Family Charter and Podkarpackie's
  2019 position are listed "to add when first collected" (no register read
  reaches them).

## Regional layer: Argentina's 24 provincial legislatures (13 October 2026)

Scope and build: `docs/argentina-regions-scope.md`. Code:
`tools/ar_regions.py`, `src/ar_regions_store.py` (`arp_laws`, `arp_bills`,
`arp_reads`), a "Provincial legislatures" section in `src/editions/ar.py`,
a 300 s step in `jobs/ar-weekly.sh` (420 s since 13 October; no new Mini job).

- **Laws, all 24:** SAIJ's search (JSON, four pages a week; 118 laws from
  17 provinces in the newest 200, one to three weeks after the Boletín
  Oficial), plus Buenos Aires province's normas.gba.gob.ar.
- **Bills, eight legislatures:** Buenos Aires Diputados (date search POST),
  CABA (the expediente XML service, stage refreshed for 120 days), Córdoba
  (Asuntos Entrados per session), Entre Ríos Senate, Río Negro, Chubut
  (public API; staff logins dropped), Jujuy (REST), Corrientes Diputados.
  First read: 2,579 expedientes, 84 on our ground (CABA's conversion-practice
  ban, ESI floor, IVE programme and the Geneva Consensus pair seed
  `watchlist-ar.yaml` `provincial`).
- **Blocked:** Buenos Aires Senate (reCAPTCHA), Mendoza Senate and Catamarca Senate (403), Santa Cruz
  (robots.txt disallows every page; SILEG login), Santiago del Estero (no
  site). Unreachable from the UK: Santa Fe Senate, Entre Ríos Diputados,
  San Luis, La Pampa. Not built yet: Tucumán, Misiones, Tierra del Fuego,
  Neuquén, San Juan, La Rioja, Chaco, Mendoza Diputados (60 s Crawl-delay),
  Catamarca Diputados, Formosa (laws only).
- **No roll calls** from any province in a readable form.
- **Added 13 October 2026 (branch `ar-santafe-salta`):** Santa Fe Diputados'
  SIEL (`sf-dip`; Chris: "Build it"): the expediente list and the media-sanción
  and sanción lists, all through our identified client; its robots.txt names
  AI agents only, and the reader stops before any request if a rule ever
  covers our user agent (`GuardedClient.disallows_for_us`). Salta: no
  certificate was missing. `senadosalta.gob.ar` and `www.diputadosalta.gob.ar`
  serve complete Let's Encrypt chains that verify; the failures were
  `www.senadosalta.gob.ar` (self-signed proxy certificate) and the bare
  `diputadosalta.gob.ar` (wildcard mismatch), now unused. Built: the Senate
  (`sal-sen`, WordPress REST, new and approved projects) and Diputados
  (`sal-dip`, approved lists only; intake is PDF). Smoke read: 893 rows, 39
  on our ground. Budget of the weekly step 300 s to 420 s; no new Mini job.

## Regional layer: Australia's states and territories (13 October 2026)

Branch `states-au`; everything measured is in
`docs/australia-states-scope.md`. `tools/au_states.py`, a step of the
Australia weekly (`jobs/au-weekly.sh`, after the debates, 5-minute budget),
into the `aus_*` tables (`src/au_states_store.py`); the Australian edition
has a "States and territories" section (`src/au_states_edition.py`) and the
DM a line. English taxonomy plus `config/watchlist-au-states.yaml` by key.
robots.txt asked at run time (`GuardedClient`, no exemptions).

- **Covered (8 of 8, at different depths):** New South Wales in full from
  the Parliament's Hansard API: bills with every stage dated by the sitting,
  every division with each member's vote (708 divisions, 37,744 votes in
  2025 and 2026), the question and result for divisions on our ground,
  members named. Victoria (every bill with its stage, from the legislation
  register's search backend), South Australia (every bill of the session
  with its status, and members, from the Legislative Tracking system's
  backend), the Northern Territory (bills by session with introduced and
  passed dates), Queensland (bills as introduced and Acts, an Act settling
  its bill), Tasmania (bill titles from the Parliament's search engine,
  royal assents), Western Australia (Acts as passed only), the ACT (what
  the register lists each week).
- **Blocked:** the parliaments' own sites of NSW, Tasmania, the ACT and the
  NT (Cloudflare challenge), Queensland and Western Australia (Azure WAF),
  South Australia's Hansard search (Azure WAF challenge), the NSW and SA
  legislation registers (Cloudflare). Never bypassed. So divisions only for
  NSW; WA has no bills in passage; Tasmania's bills carry no stage; the
  ACT's bill lists sit under a robots.txt-disallowed path.
- **Phase 2:** Victorian and Tasmanian divisions from their reachable
  Hansard/Votes search engines; South Australian motions; NSW member
  parties (needed for party splits and 5CA).
- **Decided 13 October:** watchlist accepted, vocabulary applied after
  measuring (v1.23, #179); divisions found for five more states, WA and NT
  emailed.
- **Mini:** nothing to install; the NSW backfill drains over three or four
  Fridays with a [gap] line each until done.

### Australia: divisions beyond NSW, the alternative routes (13 October 2026)

Branch `au-divisions-alt`; every route tried is tabled state by state in
`docs/australia-states-scope.md` ("Divisions: the alternative routes").
Four new sources of `tools/au_states.py` (`vic-votes`, `sa-votes`,
`tas-votes`, `act-votes`; parsers in `src/au_states_votes.py`) read the
official records that list each division with every member's vote, from
hosts that answer us, into the existing `aus_divisions`/`aus_votes`/
`aus_members`/`aus_hansard_days` tables (additively; members keyed by the
printed name, `teller` set). The edition's Divisions block now names the
states.

- **Divisions now read:** Victoria (Votes and Proceedings and Council
  Minutes, Word files from `www.parliament.vic.gov.au`'s House documents
  listing), South Australia (Votes and Proceedings and Council Minutes,
  PDFs from the Parliament's document library backend), Tasmania (each
  House's daily Hansard, Word files, from the Parliament's search engine),
  the ACT (the daily Hansard PDF from `www.hansard.act.gov.au`). First live
  read: 370 divisions, 17,071 votes; on our ground Victoria's Voluntary
  Assisted Dying Amendment Bill 2025 (six divisions, both Houses) and South
  Australia's two late-term abortion bills (three divisions).
- **Still none:** Queensland, Western Australia, the Northern Territory:
  every record is behind Azure WAF or Cloudflare, from GitHub's runners too
  (read-only probe run 38332141239); Territory Stories disallows its PDFs in
  robots.txt. Queensland gained bill passage dates from the register's
  bill-as-passed prints (`PrintType="bill.third"`). They Vote For You covers
  the Commonwealth only (and answers our user agent 403): nothing built,
  no key needed.
- **Budget:** the states step 5 to 8 minutes (`jobs/au-weekly.sh`), the
  federal collector's reserve 900 to 1,080 seconds; records capped per run,
  newest first, big files not archived.
- **Decided 13 October:** Queensland's divisions found a route (#177);
  WA and NT emailed.
- **Mini:** nothing to install; the backlogs drain over a few Fridays.

## Blocked sources: contacts and external routes (13 October 2026, branch `access-routes`)

Chris, 13 October 2026, on the Swiss open-data cantons (Basel-Stadt,
Basel-Landschaft, St. Gallen, Thurgau), Aargau, ALMG's open-data API and the
Queensland, Western Australia and Northern Territory parliaments: "Email all
and explore external ways too". Nothing was sent; nothing was bypassed.

**Built:**
- **Switzerland** (`tools/ch_cantons.py`, five new readers; the edition's
  Cantons section and coverage lines know them): Basel-Stadt via
  grosserrat.bs.ch (new motions and the weekly Grossratsversand),
  Basel-Landschaft via baselland.talus.ch (the Landrat's newest documents),
  St. Gallen via www.ratsinfo.sg.ch (the RIS's own JSON: businesses and vote
  tallies), Thurgau via grgeko.tg.ch (pending business), Aargau via
  gesetzessammlungen.ag.ch (acts published in the AGS; the Grosser Rat's own
  business stays unread). Ten of 26 cantons now. First read: 31 items on our
  ground, among them St. Gallen's assisted-suicide motion, Thurgau's motion
  on gender reassignment for minors and its abortion interpellation,
  Basel-Landschaft's interpellation on the conversion-practices ban and
  Basel-Stadt's anonymous-births Anzug. They run in the existing
  `jobs/ch-weekly.sh` cantons step (about 10 more requests, 9 seconds).
- **Queensland divisions** (`qld-votes` in `tools/au_states.py`,
  `parse_qld` in `src/au_states_votes.py`): each sitting day's Record of
  Proceedings PDF from documents.parliament.qld.gov.au, which serves its
  files to our user agent although www.parliament.qld.gov.au answers an
  Azure WAF 403. 38 divisions (June to September 2026), every member named,
  every tally matched. In the default `jobs/au-weekly.sh` run.

**Not found (no legitimate route):** opendata.swiss only links back to the
cantons' disallowed `/api/` exports; the cantonal gazettes (Kantonsblatt,
amtsblattportal.ch, St. Gallen and Thurgau Amtsblatt) disallow everything;
Western Australia's and the Northern Territory's parliaments answer 403 for
robots.txt itself; Territory Stories disallows the NT records' PDFs and
search; Trove's API disallows all. Brazil's Minas Gerais alternatives are
the branch `br-states-alt`'s (not repeated).

**Emails sent 13 October** from cjoyce@citizengo.net to the five cantons,
WA, NT and ALMG (see "Blocked, waiting on replies"). Queensland was not
emailed (its divisions found a route); webmaster@parliament.qld.gov.au is
kept in `docs/australia-states-scope.md` if ever needed.

## Regional terms round, watchlists and Salta's intake (13 October 2026)

Chris, 13 October 2026: "Accept the watchlists, apply the terms after
measuring". Branch `terms-round`. Every term proposed in the regional scope
docs was measured before and after (the local store opened read-only, plus
scratch reads of the regional layers where the store holds none), then
applied or left out; counts and false positives are in each master's dated
note, and the scope docs say what was applied.

- **English v1.23:** "terminally ill" (tier 2, guarded: bare it filed
  benefits and carers' questions), "end of life choices" (both spellings),
  "Births, Deaths and Marriages Registration" guarded by sex or gender,
  "religious exceptions", "religious educational institution*", "Equal
  Opportunity Amendment" guarded by religio*, and pornography widened to
  `pornograph*` (Canada's C-270 and C-302; 0 false positives in about 160
  matches).
- **Dutch v0.3:** Groeipakket* and gezinsbijslag* (be). **French v0.3:**
  "allocations familiales" (shared after measuring Belgium, France and
  Switzerland), "transition de genre", réassignation*. **German additions
  v0.3:** Geschlechtsänderung*, Genderstern*. **Spanish v0.4:** "salud
  sexual" (ar), "uniones infantiles tempranas forzadas" and Ley 31945 as a
  guarded number (pe).
- **Not added:** the spelled-out EVRAS and the Flemish Erkenningsdecreet
  (both already matched by existing terms). Mexico's, Italy's, Poland's and
  the US states' proposals were applied before this round; Austria's İmamoğlu
  veto in PR #152. taxonomy-qc and taxonomy-de are unchanged.
- **Watchlists accepted** as seeded (Australia's states, the cantons,
  Belgium's regions, Argentina's provinces); **`config/watchlist-br-states.yaml`
  seeded** with ten bills (Alagoas PLO 1275/2025; São Paulo's trans and
  biological-sex toilet bills, the Bible as a school text, pupils'
  conscientious objection, three abortion bills, children at Pride, teacher
  indoctrination).
- **Salta Diputados' intake** (`sal-dip-ae` in `tools/ar_regions.py`): the
  Asuntos Entrados index and at most two new sitting PDFs a run (pypdf,
  layout mode), each project a new bill under the approved lists' key, only
  for keys not stored yet. Live scratch read: 104 projects from the sittings
  of 11 and 25 August, 61 new. Inside the AR step's 420 s budget; no new Mini
  job (pypdf is already on the Mini).

## Minas Gerais from ALMG's API; Basel-Stadt's committees and members (15 October 2026, branch `almg-bs-extra`)

- **Minas Gerais (ALMG):** ALMG rewrote `dadosabertos.almg.gov.br/robots.txt`
  at our written request (protocolo 126599, 14 October 2026): `/api/v2/` is
  allowed, paging and sorting (`p=`, `tp=`, `ord=`, `ordenacao=`) are still
  disallowed. Recorded in `src/robots_guard.PERMISSIONS` with
  `asks_robots=True` (kept on record, never a skip: robots.txt is read every
  run and refuses every paged URL; `AlmgRobotsTests`). `tools/br_states.py`
  now reads MG from the API first: bills (PL, PLC, PEC; ementa, authors with
  party, situação, committee, last action), plenary results per bill and
  the deputies with party. **No paging:** weekly date searches split to
  single days; a day with more than one page (20) is completed bill by bill
  by number (150 a run, the remainder a gap carried to the next run). No
  plenary votações nominais exist in the API (results only). The website
  search stays as the fallback. Open: ALMG's answer on paging.
- **Basel-Stadt:** Peter Frankenbach's further exports (daily download
  allowed): `zuw` gives each business its committee (named from the public
  `gre` export) and completed assignments as steps; `adr` gives first
  authors' and voters' parties (`ch_canton_votes.party`, new column; only
  number, name and party are read from `adr`). data.bs.ch and data.bl.ch
  dataset links now point at `/explore/assets/<id>/` directly (the old
  `/explore/dataset/` form redirects).

## What a vote is ON, not just its title: amendment text for six countries (16 October 2026, branch `country-clausetext`)

UK parity with `src/clausetext.py` (#194, #200). Recorded votes in DE, FR, NL,
IT, PT and ES often carry titles that only NAME what is put ("l'amendement n°
516 de Mme Rousseau à l'article 44 ...", "Emendamento 7-bis.1 ...",
"Amendement van het lid X ter vervanging van nr. 12", "(Änderungsantrag)"),
so their areas came only from the bill, and an amendment putting abortion or
gender into an unrelated bill was invisible. Now each country's weekly reads
the text and matches the country's own taxonomy over it.

- **Design** (`src/amendtext.py`, `tools/amendment_text.py`): one reader per
  country (`src/amendtext_<cc>.py`); the link from vote to text is by the
  source's own identifiers only, a non-unique link is a gap. Store cache
  `amendment_text` (one row per vote read; failures retried; a reader
  `version` bump re-reads). Match source "amendment text". **Ledger gate** as
  the UK's: only a tier-1 term in the text's PURPOSE (the exposé sommaire's
  opening, the "impegna il Governo" / "verzoekt de regering" operative part,
  the Drucksache's title and "wolle beschließen" words, the JUSTIFICACIÓN)
  adds its areas, terms and tier 1 to the division (union, never removes);
  any other match is stored and listed for review only
  (`tools/amendment_text.py --cc XX --report`). Re-applied every week from the
  cache after the collector, so a collector upsert or `--reclassify` never
  drops it. Fail loud: "could not read amendment text (<reason>)" in gaps (25
  rows a run, the rest summed). Fetches go through `robots_guard.guard`.
- **France** (AN): `Amendements.json.zip` on data.assemblee-nationale.fr is
  NOT downloaded whole (327 MB): its central directory (16 MB) and each
  needed amendment are read by HTTP Range, pinned to one ETag because the CDN
  serves several builds at once (measured: three in six requests). Link:
  dossier + séance organe PO838901 + number + day the séance disposed of it
  (`dateSort`), then article and author. `AMENDTEXT_FR_ZIP=<local copy>` for
  a backfill. The Sénat's scrutins are not read (no per-scrutin identifier
  for ameli amendments in our store).
- **Germany**: DIP `/drucksache-text` (src/dip.py key order). The voted paper
  is the poll's linked Drucksache, or for "(Änderungsantrag)" /
  "(Entschließungsantrag)" polls the paper the House's own record of that
  day names (DIP Vorgangsposition, "Namentliche Abstimmung"); polls with no
  paper (before about 2019) are found in that record by date and tally.
  abgeordnetenwatch's API is not read (robots.txt disallows `/api/v2/`).
  Landtag polls are not read.
- **Netherlands**: the zaak's own Amendement/Motie document (OData resource,
  Word or PDF), latest version dated by the vote; applied to `nl_zaken`
  (tier) and every `nl_divisions` row on the zaak.
- **Italy (Camera)**: the Allegato A of the vote's sitting and earlier ones on
  documenti.camera.it (`eme.<n>._ac.<AC>` paragraphs, `si.9_ac...`,
  `si.1-<n>`, `si.6-<n>` blocks; aic/banchedati disallow us and are not
  used). A vote on named commitments ("capoverso settimo della parte
  dispositiva", "CPV 4, 5") reads only those; one on the premises gives no
  purpose. The Senate's amendments stay with `tools/it_senato_amendments.py`.
- **Portugal**: the party's proposals paper (or its "Requerimento de
  Avocação") among the initiative's annexes in the Iniciativas dump, by
  initiative key, vote id and party; the passage on the article named is the
  purpose. Only 54 plenary votes qualify (amendments are voted in committee).
- **Spain**: the BOCG amendments publications of the initiative
  (BOCG-15-B-240-4 ...), "ENMIENDA NÚM. N" by the group named. The XV
  Congreso is dissolved: the stored votes are read once.
- **Weeklies**: a step in `jobs/{fr,nl,it,pt,es}-weekly.sh` after the
  collector, and in `jobs/de-weekly.sh` plus `.github/workflows/de-weekly.yml`
  after `de_amendments.py`. **Backlog**: `jobs/amendtext-backfill.sh` (by hand
  on the Mini, `AMENDTEXT_CC="nl fr it de pt es"`, rerun until nothing is
  left; coverage `ON_DEMAND` "Amendment text backfill"). No reclassify is
  needed: the step applies its own matches.
- **Brazil** (19 October 2026, branch `amendtext-latam`, `src/amendtext_br.py`):
  Câmara emenda and destaque votes through the Câmara's open-data API
  (votação detail -> `objetosPossiveis` -> the EMP/EMC/EMA's signed PDF; an
  MPV's emendas from the Senate's record) and Senate emenda votes through
  `/dadosabertos/processo/emenda`. Live: 332 votes, 320 read, 12 gaps, 3 past
  the gate, none new. The other Latam parliaments were measured; apart from
  Chile (below) none has a legitimate source of the voted text (Guatemala's
  and the Dominican Republic's amendments read aloud, Mexico's reservas
  unnumbered): docs/brazil-scope.md, "Amendment text, the other Latam
  parliaments".
- **Chile** (20 October 2026, same branch, `src/amendtext_cl.py`): the
  Cámara's 600 votes on "Proyecto de Resolución / de Acuerdo N° ..." (no text
  in its open data; www.camara.cl behind Cloudflare) read from the BCN's
  session diaries (datos.bcn.cl SPARQL, 10 s between requests): by sitting
  day and number, the Prosecretario's reading of the title as the purpose.
  Live: 476 read, 54 gaps, 70 not yet published by the BCN, 4 newly flagged.
  docs/chile-scope.md, "Resolutions and agreements".

## Amendment and motion text for Canada, Ireland, Australia and the US (19 October 2026, branch `amendtext-anglo`)

The same design as the six countries above (`src/amendtext.py`, the per-area
ledger gate, the weekly re-apply), with four readers registered in
`tools/amendment_text.py`. Measured on a scratch copy of the store (sha
6875186d5594); "gained" means the gate added an area the vote did not carry.

- **Canada** (`src/amendtext_ca.py`): Commons divisions on an opposition
  motion or its amendments, a report stage motion, a private member's or
  government motion, an Address in Reply or budget amendment, a motion on
  Senate amendments, or a reading vote whose subject ends "(amendment)",
  "(reasoned amendment)", "(hoist)": the "Motion Text" block of the vote's own
  page on ourcommons.ca, else the Journals that page links (the "That ..."
  above "(Division No. N"). Senate amendments and motions: the Journals of the
  Senate the vote page links, the Nth recorded vote of the day matched by
  sencanada.ca vote ID order AND its printed tallies. Purpose: the whole
  motion. Applied to `ca_divisions`. 1,729
  votes name a text (40-3 to 45-1); 1,716 read, 13 gaps (Senate Journals
  whose vote count or tallies do not match the store, a vote page that timed
  out); 100 matched, 9 passed the gate, **6 gained an area**: the Carter v.
  Canada opposition motion (assisted dying, 2015), the laicity motion of 24
  September 2025 (freedom of religion), the Cuba motion and the net
  neutrality motion M-168 (free speech), a C-299 report stage amendment
  ("parental rights", a custody wording: check it) and an illegal border
  crossings motion (migration, hidden). About 2 s a vote (each Commons page
  is about 700 KB), so the backlog is the backfill job's.
- **Ireland** (`src/amendtext_ie.py`): divisions on a motion, and amendment
  votes whose mover `tools/ie_rollcalls.py` did not find (deferred divisions),
  read from the division's own debate section (data.oireachtas.ie XML): the
  mover's "I move:" paragraphs, or the Clerk's reprint in a "(Resumed)"
  section ("The following motion was moved by ...", "Debate resumed on
  amendment No. 1: ..."). "That the motion, as amended" is read as the
  carried amendment (its words alone if it replaced every word after
  "That"). Purpose: the operative words ("calls on", "agrees", "condemns"
  ...), else the opening. Applied to `ie_divisions` areas AND own_areas
  (`src/ie_profiles.py` places through own_areas). 229 votes name a text;
  187 read, 42 gaps (two or more amendments or motions in one section and no
  number to tell them apart; a bill's deferred amendment never reprinted);
  20 matched, 1 passed the gate (area 11, hidden), 0 gained an area.
- **Australia** (`src/amendtext_au.py`): the Chair's question and the motion or
  amendment moved, IN FULL, from the same OpenAustralia day file (the
  collector keeps 600 and 2,500 characters), by the division's own number.
  Purpose: a second reading amendment's or motion's operative words, else its
  opening; a bill amendment's opening. Applied to `au_divisions` areas and
  own_areas. 3,080 divisions name a text; 2,525 read; 555 gaps: 385 whose
  motion or amendment was moved on another day (no mover in the section; not
  joined by heading) and 170 whose sheet is printed only on aph.gov.au, which
  refuses us (APH emailed 9 October 2026, no answer). 244 matched, 34 passed
  the gate, 0 gained: the collector already matched these texts, ungated.
- **United States** (`src/amendtext_us.py`): every roll call with an
  `amendment_key`. The Congress.gov API (the repo's `congress_api_key`, as a
  header) for the description and purpose, the Congressional Record printing
  on www.congress.gov (robots.txt asked, Crawl-delay 2), and for a House en
  bloc the Rules Committee report's "SUMMARY OF THE AMENDMENTS ... MADE IN
  ORDER", item by item (Part A/B as the description names). Purpose:
  description and purpose, unless they name nothing ("To improve the bill.",
  "In the nature of a substitute."). Applied to `us_divisions` areas and
  own_areas. 807 roll calls name an amendment; 802 read, 5 gaps (API 5xx,
  retried next run); 112 matched, 25 passed the gate, 0 gained: the
  collector already matches the same purposes. New: the 22 placeholder and
  substitute amendments' Record text and the en bloc members' summaries,
  for review.
- **Weeklies**: a step in `jobs/{ca,ie,au,us}-weekly.sh` after the collector
  (budgets 600/300/300/600 s through `tools/collector_budget.sh`), and in
  `.github/workflows/ca-weekly.yml` (IE, AU and US workflows run their job
  scripts). `jobs/amendtext-backfill.sh` now defaults to all ten countries.
- **Taxonomy left alone.** "medical assistance in dying" and MAiD are tier 2
  (area 2), so the Senate's C-7 amendments and the Commons' C-62 motions read
  here go to review, not to the vote: a decision for Chris.

## Government consultations and publications: gov_docs (16 October 2026, branch `country-govdocs`)

UK parity for GOV.UK's consultations and publications (tools/govuk_docs.py)
in every country with an edition. One shared table, `gov_docs` (src/db.py:
cc, doc_id, title, doc_type, body, published, closing_date, url, areas,
matched_terms, tier, first_seen, last_seen, plus source, summary, status,
watch_keys), and `gov_doc_runs` (one row per source per run, ok=0 on a gap).
Shared module src/gov_docs.py; one reader per country in
src/gov_doc_sources/<cc>.py; runner tools/country_gov_docs.py; the weekly
step tools/gov_docs_step.sh <cc>, never fatal, inserted before the edition
in the 23 weeklies below (after the petitions step, which the mirrors read;
before the `*_monitor.py --edition` block in us, ie, au, ca; inside the
collector subshell in de; in jobs/mx-collect.sh for Mexico, on GitHub).
`<CC>_RECLASSIFY` jobs that reclassify petitions now reclassify gov_docs too.

Matching: each country's own taxonomies on title + summary. Precision gate
as the UK's: a consultation, call for evidence, draft bill or draft
regulation out for comment is kept on any match; a made regulation, act,
press release or report needs tier 1 or a watchlist key. Only rows on our
ground are stored. Doc types: consultation, call_for_evidence,
regulation_draft, bill_draft (DEADLINE_TYPES), regulation, law,
publication, guidance, statistics, report, press_release,
consultation_outcome.

For the country countdown (another agent renders it): keep these names
stable. `gov_docs.deadline_rows(conn, cc, start, end)` (deadline types on our
ground with a closing date in the window: DEADLINE rows),
`publication_rows(conn, cc, since, until)`, `in_preparation_rows(...)` (draft
bills and regulations with no published deadline, Poland's register), and
`coverage_lines(conn, cc)` (one line naming each source's last run and gaps).

First live run, 16 October 2026, each country into a scratch store (listed
in the window / stored on our ground / open deadline rows):

| cc | Sources | Listed | On ground | Open deadlines |
|---|---|---|---|---|
| de | BMJV procedures and press RSS (deadline from the Referentenentwurf release), BMBFSFJ, BMG, Bundesregierung RSS | 124 | 3 | 1: Schutz bei häuslicher Gewalt, bill_draft, BMJV, 30 Oct |
| at | Begutachtung (mirror), Ministerrat papers, BKA news, Sozialministerium | 203 | 2 | 0 (11 drafts with Frist, none on our ground) |
| ch | Vernehmlassungen (mirror), News Service Bund RSS, AS via fedlex SPARQL | 637 | 2 | 0 |
| fr | JORF (DILA open data), ecology consultations, solidarites.gouv.fr RSS | 551 | 1 | 0 (27 open, all environmental) |
| be | belgium.be news and consultations, FPS Health, FPS Justice, IEFH | 40 | 0 | 0 |
| nl | Kamerbrieven (TK OData), Staatsblad | 900 | 17 | 0 (no consultation source: internetconsultatie refuses) |
| pl | Council of Ministers' register CSV, Dziennik Ustaw and Monitor Polski (ELI), Sejm consultations (mirror) | 392 | 9 | 3 (Sejm, e.g. Kodeks karny, 7 Nov) |
| it | Gazzetta Ufficiale (30 days), ParteciPa (mirror) | 279 | 0 | 0 |
| es | BOE API Section I, Igualdad, Sanidad, Presidencia, Justicia, Educación | 122 | 2 | 2: IVE información previa RD (Igualdad, 19 Oct); RD 1277/2003 and 831/2010 consulta previa (Sanidad, 20 Oct) |
| pt | Diário da República RSS (Série I, II C), ConsultaLEX | 70 | 0 | 0 |
| hr | e-Savjetovanja via data.gov.hr, Narodne novine | 443 | 1 | 0 |
| sk | Slov-Lex eLegislatíva (MPK and preliminary information) | 377 | 7 | 2: LP/2026/531 (26 Oct), LP/2026/511 (2 Nov), MPSVR |
| hu | kormany.hu társadalmi egyeztetés, Magyar Közlöny (mirror) | 604 | 25 | 3, e.g. 518/2020 Korm. rendelet amendment (20 Oct) |
| us | Federal Register (mirror of us_fr_documents) | 1,250 | 8 | 2: Federal Scholarship Tax Credit (1 Dec), Child Welfare reporting (4 Nov) |
| ca | Consulting with Canadians CSV, Canada Gazette (mirror), News Centre | 1,132 | 6 | 1: SDG Voluntary National Review (ESDC, 18 Dec) |
| ie | Irish Statute Book SIs | 3 | 0 | 0 (gov.ie refuses us: consultations are a gap) |
| au | Health Citizen Space API, Federal Register of Legislation | 468 | 0 | 0 |
| ar | Boletín Oficial primera sección, consultapublica (mirror) | 116 | 0 | 0 |
| br | Senado legislation list (DOU refuses us), Brasil Participativo (mirror) | 212 | 3 | 0 |
| mx | DOF via SIDOF web service | 853 | 3 | 0 (8 draft NOMs dated, none on our ground) |
| co | SUCOP (mirror) | 51 | 4 | 3 (press freedom protocols, 30 Oct) |
| cl | Diario Oficial normas generales | 165 | 0 | 0 |
| pe | El Peruano normas legales (drafts dated from their pages) | 1,162 | 0 | 0 |

Not attempted: UY, EC, BO, PY and the rest of Latam. Blocked hosts and the
alternatives tried are in docs/robots-runtime.md ("Government documents:
blocked hosts"); each scope doc has a "Government consultations and
publications (gov_docs, 16 October 2026)" section with its routes and counts.

Decisions taken 16 October 2026 (Chris; branch approvals-1016):
- Portugal: the Diário da República feeds are read DAILY by the daily job
  into the ledger `data/gov-docs-daily/pt.json` (no store; the weekly
  gov_docs step stores the ledger's acts), so no issue is missed.
- Ireland: gov.ie probed from GitHub's runners (probe-hosts.yml): the same
  CloudFront 403 to robots.txt. Blocked everywhere; consultations stay a gap
  (docs/robots-runtime.md).
- Germany: the member-intel committee flags approved and extended
  (health 1, 2, 3, 10; legal affairs 5, 7, 9, 10; family and Kinderkommission
  6, 9; human rights 8).

Open points for Chris:
- DOCUMENTED_APIS candidates (not added): KOOP SRU (repository.overheid.nl,
  robots.txt `Disallow: /`, would open Dutch Staatscourant and consultations
  notices), the RIS OGD API (data.bka.gv.at, `Disallow: /`, Austrian made
  law); allowed anyway and optional: BOE datosabiertos, SIDOF, Narodne
  novine API, open.canada.ca CSV, data.gov.hr CKAN.
- Written-permission routes: Moniteur belge (FPS Justice), RIS (BKA), KOOP.
- The precision gate keeps almost no made acts this week (their matches are
  tier 2); thin Irish and Australian wording in the English taxonomy; the
  Croatian stem `udžbenic*` misses "udžbenika" (`udžbeni*` would match).
- Portugal's Diário RSS carries only the latest issue: a daily read (5 s)
  would catch every issue; the weekly catches one in five.
- Spain's two TLS-failing ministry hosts may read from the Mini if its
  Python has a current OpenSSL.

## The countdown layout on the fifteen editions (16 October 2026, branch `country-countdown`)

Chris asked for the UK weekly's "A · Countdown" layout (PRs #205-#210) on the
fifteen own editions. `src/country_countdown.py` renders it for every country
in `src/country_edition.py` (Country.layout defaults to "countdown";
"classic" keeps the old edition). Order: header and a **sitting-days line**
(only what the country's own agenda says: plenary days per chamber this
week, else committee days, else the next plenary it names; regional
parliaments shown in the tables, from `regional_agenda`); **Big dates** (rows
the free session judge scored 3, 8-week horizon, at most three, nearest
first, never a private or closed sitting, "BIG DATE" label, no star; Context
cites the last recorded vote on the bill the row names, else the judge's
why-line); **This week** (edition day to the Sunday of the coming week) and
**Further afield** (next Monday to 8 weeks on), When | Where | What | Issue,
"Thu 22 Oct"; a committee meeting's points fold into one row; **Key
questions** (three weeks, judge score then recency, tier 1 counts 2 while
unread, one member's same-day questions on one area as one row, max six);
**Petitions** and **Consultations** (country_petitions; a consultation
closing in the horizon is a GOVT row instead); **Government publications**
(`gov_docs`, another agent's table; a coverage line while absent);
**Reference** (Bills we track with Where and Next, then every classic
section demoted one level, post_render sections included). No Week ahead
section (its points are rows), no Latest votes, no "Also announced". The
window's recorded votes stay as the classic "Recorded votes" section under
Reference (they are the edition's record and NL's DM, NL3; not the UK's
cross-legislature "Latest votes" list).

Where tags: TWEEDE KAMER / EERSTE KAMER, NATIONALRAT / BUNDESRAT, NATIONALRAT
/ STÄNDERAT, SEJM / SENAT, CÂMARA / SENADO, CAMERA / SENATO, ASSEMBLÉE
NATIONALE / SÉNAT, CONGRESO / SENADO, CHAMBER, ASSEMBLEIA DA REPÚBLICA,
NÁRODNÁ RADA, SENADO / DIPUTADOS, SABOR, ORSZÁGGYŰLÉS; regional rows LANDTAG
<x>, CANTON <x>, CONSIGLIO <x>, PARLAMENTO <x>, SEJMIK <x>, ASSEMBLEIA <x>,
CONGRESO <x>, LEGISLATURA <x>; GOVT, a regulator's own name, DEADLINE.

The judge: `tools/edition_judge.py` now queues the chamber layer's and
petitions' items and the countdown's forward rows (agenda points over the
horizon, regional agenda rows, consultations, deadlines) as kind "agenda",
each with the watched bill's why-line, so the weekly session judge can
score the big dates. The agenda collector reads 63 days ahead
(`agenda.FETCH_DAYS`; Poland's per-day committee crawl capped at 28 days);
measured 16 October: NL 1,438 points to 17 December (74 on our ground), AT
88 to 22 October (the source publishes that far), BR 23 to 3 November. France
and Croatia add rows through `Country.timeline_extra` (scheduled dossier
acts and Senate sittings; the session's undated agenda as "This session"
rows; the FR4 decrees as a standing row). The DM adds the sitting line, the
big dates and this week's rows in place of the week-ahead line. No new Mini
job; the agenda steps already run in each weekly. Not converted: the Latam
monthly (tools/latam_monitor.py: a monthly digest of thirteen countries;
only Panama's and Honduras's agendas are stored, so most tables would be
empty; left for a decision).

## Regional forward agendas: UK parity for "upcoming regional agendas" (16 October 2026, branch `regional-agenda`)

The devolved forward agendas (sp_agenda / sd_agenda, PR #204) generalised to
every country whose regional parliaments we follow: **one table,
`regional_agenda`** (src/db.py has the columns: cc, region, region_name,
body, dated, item_time, item_order, meeting_id, business, detail, item_type,
reference, url, source, lang, areas, matched_terms, first_seen, last_seen),
plus `regional_agenda_runs` (one row per region per run: read, gap,
no-route, blocked or skipped, with the route or the reason). Built in
`src/regional_agenda.py` (store, classification in each country's or
region's language, item types, "to be announced" rows for booked sittings
with no subject yet, replacement of a re-read window/meeting/day, gap lines)
with one module per country in `src/regional_agendas/<cc>.py`; collector
`tools/regional_agenda.py <cc>`, run by `tools/regional_agenda_step.sh <cc>
"$SECONDS"` in the existing weeklies (DE, AT, CH, BE, ES, IT, PL, AR, PE, BR,
AU, the provinces', Mexico's GitHub collect; US inline). **No new Mini job.**
The countdown layout that renders it is another agent's work. Coverage:
`regional_agenda` heartbeat (excused empty until 31 October).

First run against a scratch store, 16 October 2026 (56 days ahead; US rows
from the US build's live run the same day, not re-asked to spare the Open
States key's day):

| Country | Regions with a reader | Regions with rows | Rows | On our ground | To be announced | Blocked / no route |
|---|---|---|---|---|---|---|
| Germany | 15 of 16 | 15 | 623 | 6 | 413 | SL (host unreachable); SN, BE, ST give sittings only; RP's agenda PDFs refused (below) |
| Austria | 9 of 10 | 9 | 78 | 0 | 34 | Kärnten (robots.txt: Google and Bing only) |
| Switzerland | 21 of 26 | 19 | 875 | 23 | 88 | FR (robots.txt), AG (decision below); NE, JU, SH no route |
| Belgium | 6 of 8 | 4 | 509 | 16 | 0 | PDG (Cloudflare); VGC PDFs only |
| Spain | 7 of 17 | 7 | 249 | 3 | 84 | MD, GA, NC, AS (bot walls); CM, MC, EX (robots.txt); PV, IB (no answer); RI |
| Italy | 8 of 22 | 8 | 173 | 10 | 20 | LOM, PUG (robots.txt), BAS, VEN (Akamai); 10 no route |
| Canada | 10 of 13 | 7 | 278 | 3 | 64 | PEI (Radware CAPTCHA), Yukon (Cloudflare); Nunavut no route |
| Australia | 3 of 8 | 2 | 156 | 8 | 31 | NSW, ACT, NT (Cloudflare), QLD, WA (Azure WAF) |
| United States | 50 of 50 | 16 | 222 | 0 | 84 | none (24 states rotate weekly to spare the free key) |
| Brazil | 14 of 27 | 4 | 37 | 1 | 11 | RR (403); 12 no route (unreachable from outside Brazil, GitHub-only, or nothing published) |
| Mexico | 5 of 32 | 1 | 1 | 0 | 1 | PUE, SLP, DGO, CAM blocked; 23 publish nothing ahead or do not answer the UK |
| Poland | 10 of 16 | 9 | 162 | 0 | 8 | 6 no route; eSesja behind a Cloudflare check |
| Argentina | 3 of 24 | 2 | 37 | 0 | 10 | MZA, CAT, SC blocked; 18 no route |
| Peru | 13 of 26 | 0 | 0 | 0 | 0 | 13 no route (Facebook or nothing) |

On our ground in that first read, for example: Ontario Bills 15 and 137
(children's online safety) and 132 (paediatric palliative care), Tasmania's
Conversion Practices Prohibition Bill (second reading, 27 October), São
Paulo's PL 875/2026 (Estatuto de Defesa da Vida desde a concepção), Zürich's
Standesinitiative against conversion practices, Geneva's initiative for free
contraception, Bavaria's prostitution-ban ordinances, Toscana's motions on
the niqab and parental leave. Routes per region: each regional scope doc's
"Forward agenda (regional_agenda, 16 October 2026)" section and
docs/robots-runtime.md "Regional forward agendas".

Waiting on Chris:

1. **OpenParlData.ch** (a third-party republisher, CC BY 4.0, robots.txt
   allows us) serves fifteen Swiss cantons' agendas. **Decided 16 October
   2026 (Chris): approved for all of them except Aargau**, which stays
   blocked; no courtesy note. The countdown prints the CC BY attribution
   under any table with an OpenParlData row.
2. **Rheinland-Pfalz:** dokumente.landtag.rlp.de's robots.txt answers a 302
   to an HTML page. **Decided 16 October 2026 (Chris):** a robots.txt read
   that ends on a web page is no rules (RFC 9309), for every host; the
   laptop's curl fallback now follows robots.txt redirects (at most 5). RP's
   Einladung PDFs are read (docs/robots-runtime.md).
3. Vocabulary seen in passing: taxonomy-es leaves bare "familia" out (a
   Valencian PNL "sobre el papel de la familia" did not match);
   taxonomy-fr did not match COCOF's resolution on pregnancy, birth and
   parenthood rights.
4. One robots.txt slip during the Spanish probing: a single request to
   datos.comunidad.madrid's CKAN API after probe_refusal said it was
   disallowed; nothing further fetched (recorded in the Spain scope doc).

Notes for the runner: pypdf is needed for agenda PDFs (BY, BW, NI, SH, TH,
MV, HH, Wallonia, Brussels, Campania, Paraná, Yucatán, Buenos Aires);
without it those sittings stay "to be announced" and the run note says so.
Each country's step finished inside five minutes on the laptop (longest:
Brazil 224 s with seven SAPL houses at Crawl-delay 60 in parallel; Germany
177 s; Canada 130 s). São Paulo's ordem do dia lists every pending item (843
on 14 October), so a São Paulo session in the window adds several hundred
rows: the renderer should filter by ground.


## Small fixes approved 16 October 2026 (PRs #225 and the taxonomy follow-up)

- **robots.txt ending on a web page = no rules** (RFC 9309), every host; the
  laptop's curl fallback follows robots.txt redirects (at most 5). Rheinland-
  Pfalz Einladung PDFs now read. docs/robots-runtime.md.
- **OpenParlData.ch** approved for the Swiss cantons it covers except Aargau
  (blocked); the countdown prints the CC BY 4.0 attribution.
- **Taxonomies**: Croatian v0.2 (udžbeni*), Quebec French v0.6 (embryon /
  embryons / guarded embryonnaire*), France v0.4 (abortion words vetoed beside
  assisted-dying words for France only; "aide active à mourir"; "clause de
  conscience" in area 2 with assisted-dying company). Measurements in the
  masters' Notes.
- **To correct stored rows (Chris, on the Mini, after the amendment-text
  backfill finishes):** one France weekly with `FR_RECLASSIFY=true`
  (fr_rollcalls --reclassify resets each division to its title and dossier,
  then the weekly's amendment_text step re-applies every cached match with
  v0.4; the apply is a union, so without the reclassify the abortion area
  already applied to an-17-2065, 2086, 5663, 5674, 5678, 7805-7807 would stay).
  Quebec: 17 speeches keep area 10 from the figurative "embryonnaire" until
  re-read (prov_speeches has no offline reclassify; `--refresh` over those
  days would re-read them). Croatia, Belgium, Switzerland: nothing stored
  changes area (Croatia's 4 textbook rows would only rename their matched
  term; `HR_RECLASSIFY=true` optional).

## Remaining gaps in Australia, Ireland, Canada and the US: legitimate routes (20 October 2026, branch `gaps-anglo`)

Each gap was re-examined for an official or licensed route that answers us,
robots.txt asked through `src/robots_guard` for every candidate (no block
worked around, no key or account). Measured on a scratch copy of the store
(sha cd398c87f1c2) on 20 October 2026. Closed / partly / not:

**Australia** (aph.gov.au and ParlInfo still answer 403 to robots.txt; the
APH request of 9 October is unanswered).

- *Bills dated in the forward agenda*: **partly (House closed, Senate not)**.
  HouseLive, `live.reps.gov.au`, the House of Representatives' own live site
  (the Department of the House's domain; robots.txt a 404), carries the
  House's sitting calendar for the year and, for each sitting day, the Daily
  Program and Notice Paper with ParlInfo bill IDs. `tools/au_schedule.py`
  now stores the calendar's days in `au_sitting_days` (source
  `houselive-calendar`: 8 House days ahead, 26 to 29 October and 23 to 26
  November) and the Daily Program and Notice Paper lines in the new
  `au_house_business` (reader `src/au_houselive.py`); the shared agenda
  module of #264 (`src/agendas/au.py`, `read_store`) maps both into
  `country_agenda`, classified on their own words and by bill ID against
  `au_bills` as well as `au_instruments` (`BILLS` may now name two tables,
  `src/agenda.bill_rows`), so the countdown's sitting-days line reads "House
  sitting (plenary Mon 26 ... Thu 29 Oct)" and its tables carry House
  business on our ground. Nothing for 26 October is published yet (it appears the
  afternoon before); measured on the 14 and 15 October sitting: 113 points,
  79 naming a stored bill, 9 on our ground (the Human Rights Bill, the Sex
  Discrimination Amendment (Sex-based Rights) Bill, the Children Born Alive
  Protection Bill, the Online Safety (Digital Duty of Care) Bill). The
  Senate has no such site (`live.senate.gov.au` does not resolve; Notice
  Paper, Order of Business and Dynamic Red are on aph.gov.au); its days stay
  the disallowance clocks'. The PM&C sitting calendar PDF answers by direct
  link but marks days only by cell colour and its index page is behind an
  Incapsula challenge: not read. data.gov.au's CKAN API is now refused by
  its robots.txt.
- *Amendment votes moved on another day (385)*: **partly, 62 joined**.
  `src/amendtext_au.py` follows the debate by the Parliament's own bill IDs
  (`<bills><bill id>`) through the earlier sections of the same chamber,
  same bill set and stage, on that day and up to 30 sitting days before
  (the mirror's own listing), and takes a text only when ONE remains after
  the mover the question names (the speaker's ID: surname for a senator,
  electorate in `au_offices` for a member) and the kind it names (a second
  reading amendment, an amendment, never the second reading motion); a
  "stand as printed" question needs a request naming its schedule and every
  item. 323 stay gaps, each said precisely: 210 motions with no bill in the
  section (orders for the production of documents, references, notices of
  motion "No. 791 standing in the name of": their text is on the Senate's
  Notice Paper), 71 with no candidate (amendments moved in the Federation
  Chamber, whose proceedings are not in the mirror; guillotined items), 38
  sections with several divisions and no mover named, 3 with two candidates.
  Of the 62, 5 matched the taxonomy (review only), 0 passed the gate. The
  170 sheets printed only on aph.gov.au: **not** (no other host).
- *Registers of interests, Questions on Notice, Senate Disallowance Alert*:
  **not**. OpenAustralia's `members/links-register-of-interests.xml` gives
  only links to aph.gov.au (with a last-updated date per senator); no other
  copy of the registers, the written questions or the Alert was found. The
  Federal Register's `parliamentaryScrutiny` stays the only disallowance
  motion route (its search grammar has `disallowed(Full|Partial)`,
  outcomes only).

**Ireland.**

- *Forward schedule*: **partly**. The Dáil's order paper app
  (`dailbusinessapi.oir.ie/api/v1/dailbusiness/items`, keyless JSON,
  robots.txt a 404) gives about two weeks of days with `isSittingDay`,
  each work item with the Dáil's own bill number ("Bill 92 of 26": key
  2026/92), and the Business Committee's Thursday-evening slots about five
  weeks ahead; its Business Committee report PDF gives the day the Dáil
  resumes. `tools/ie_schedule.py` fills only what the detailed schedule
  leaves empty: live, 13 days (3 sitting), 4 Thursday slots to 26 November
  (titles only, never joined), "Dáil Éireann resumes on Tuesday, 3 November
  2026"; the edition's Coming up gains "Further ahead". Not: the Seanad (no
  app), the sitting calendars (the Dáil's provisional calendar on
  data.oireachtas.ie is a colour grid with no text per day), the Government
  Legislation Programme (gov.ie and merrionstreet.ie answer 403; no copy on
  a host that answers), committee work programmes (none published).
- *SIs laid*: **not** for laying (the Oireachtas Library host
  opac.oireachtas.ie disallows it in robots.txt; the docs-laid page is a
  CAPTCHA; no API endpoint). **Partly** for affirmative instruments: the
  order paper's "Motion re (Referral to Joint Committee of) Proposed
  approval by Dáil Éireann of the ... Regulations 2026" lines are a
  'motion' step (source `orderpaper` in `src/secondary_leg_sources/ie.py`):
  2 this week, none on our ground.
- *Amendment votes with several amendments in a section (42 gaps)*:
  **partly, 19 read**. The division is nested in its debate section, in
  order, so each "Amendment put:" division takes the last amendment moved
  ("I move amendment No. 9", "Tairgim leasú Uimh. 9", "Debate resumed on
  amendment No. 15") that no summary disposed of, when the section's
  nested divisions and the store's votes on it agree in number; the words
  are the mover's, else the numbered amendment list for that bill, House
  and stage (the API's `amendmentLists`, PDF). 23 remain: motions moved on
  another day with no reprint, amendments to amendments put as "Amendment
  put:", Seanad amendments, sections whose divisions do not line up.

**Canada.**

- *Senators' ethics declarations*: **closed (text summaries), not for
  scans**. `src/member_registers.py` reads the Senate Ethics Officer's
  registry list (a keyless GET its page makes) and each senator's latest
  Public Disclosure Summary (source `ca-senate-disclosure`): 75 listed, 58
  read, 17 scanned images not read (no OCR of a form whose family section
  could not then be told apart), 467 items for 56 senators, 51 matched to
  `ca_senators`. THE FAMILY RULE: Part C 3 (family members' contracts) is
  skipped whole, Parts G to J not read, any item naming a relative dropped;
  `family_entry` now knows French ("mon conjoint", "ma fille", "épouse"),
  since senators file in their own language. Never archived; each PDF is
  read once (mi_downloads). Sponsored travel forms (a "guest" field that
  can name a third person) are not read.
- *Scrutiny of Regulations (REGS)*: **closed**. Its minutes on parl.ca name
  every file by SOR/SI number with the committee's decision; the Gazette
  mirror in `src/secondary_leg_sources/ca.py` adds a 'committee' step by
  number: 6 meetings in 45-1, 147 files, 133 registered in the mirror, 1 on
  our ground (SOR/2021-90). Reports: one in 45-1, naming no instrument.
- *Written-question response text*: **not**. Hansard prints only "[For text
  of questions and responses, see Written Questions website]", the Journals
  give the sessional paper number, and the website's response text comes
  from a token-gated call. The House's site search covers response text
  (`text=`) but shows only the question: not used. The emailed request
  stands.

**United States.**

- *House floor days*: **closed where the Majority Leader says**.
  `tools/us_schedule.py` reads majorityleader.gov's weekly schedule
  (robots.txt allows /schedule/): each bill line under "MONDAY, SEPTEMBER
  14" or "TUESDAY, SEPTEMBER 15 AND THE BALANCE OF THE WEEK" dates its
  floor row (`us_schedule.date`, the heading kept in `day_note`); on the
  week of 14 September, 77 of 78 rows dated. The page carries hidden stale
  fragments, dropped. The Clerk's floor XML gives the next sitting
  (`next-legislative-day-convenes`: 22 October, 15:00), a plenary point in
  the shared agenda (`src/agendas/us.py`); the edition's floor rows show
  the day ("Mon 14 Sep", "From Tue 15 Sep") where the schedule gives one,
  else "Week of".
- *Senate schedule without GitHub*: **partly**. senate.gov, the cloakrooms
  and the press galleries answer 403 to the laptop and the Mini. govinfo's
  Congressional Record (RSS, MODS, the Daily Digest granule "Next Meeting of
  the SENATE") gives the next sitting and its program with bill numbers:
  the issue of 15 October names 19 October (past, so not stored); only the
  next sitting, and only once the Record is out.

**Weeklies.** No new step: every route lives in a step the weeklies already
run (`au_schedule.py`, `ie_schedule.py`, `us_schedule.py`, `member_intel.py
ca`, `secondary_leg_step.sh ca/ie`, `amendment_text.py --cc au/ie`); the
job comments say what each now reads, and `ca-weekly.yml`'s comment with
it. Tests: `tests/test_gaps_anglo.py`.

## Latin American gaps: alternative routes (20 October 2026, branch `gaps-latam`)

Every remaining Latin American gap of the amendment-text, secondary
legislation, roll-call and written-question rounds, re-probed for a
legitimate route (official open data, documented or site-own APIs, bulk
files, gazettes, other official bodies), robots.txt asked through
src/robots_guard for every URL and redirect hop, nothing worked around.
Chile's Proyectos de Resolución, Uruguay's IMPO decrees and Argentina's DNU
committee are other branches' and were not touched. Measured against a
scratch copy of the store, sha cd398c87f1c2.

| Gap | Result | Built | Live (20 October 2026) |
|---|---|---|---|
| Ecuador: Registro Oficial | **closed** | `src/gov_doc_sources/ec.py` (the WordPress feeds of the issue categories: each post is the issue's sumario), `src/secondary_leg_sources/ec.py`, steps in `jobs/ec-weekly.sh` | 372 norms in 14 days, 3 on our ground, about 19 s, no gaps |
| Dominican Republic: Gaceta Oficial | **closed** | `src/gov_doc_sources/do.py` (the Consultoría Jurídica's document list, each gazette's índice, its public consultations on draft regulations with closing dates), `src/secondary_leg_sources/do.py`, steps in `jobs/do-weekly.sh` | 4 gazettes, 87 acts, 9 consultations (6 open), 0 on our ground, 14 s |
| Dominican Republic: modificaciones read aloud | **partly** | `src/amendtext_do.py` (the sitting's acta from the SIL, the vote found by its number, tallies checked) in `tools/amendment_text.py`, a step of `jobs/do-weekly.sh` | 75 candidate votes in the store (its do_divisions stop at 8 July 2025): 46 read, 29 gaps (25 whose modifications the parser did not find before the vote, 2 sessions with no acta yet, 1 tally mismatch, 1 numbering); 0 matched our ground: the texts read are corrections of wording and data. The gaps are listed for the next parser pass |
| Panama: Gaceta Oficial | **closed** | `src/gov_doc_sources/pa.py` (the issue PDFs at their predictable address, walked from a committed ledger; the HTML pages answer an Incapsula challenge and are never requested), `src/secondary_leg_sources/pa.py`, steps in `jobs/pa-weekly.sh` | walked from 30630: 22 issues, 97 instruments, 40 probes, no gaps |
| El Salvador: Diario Oficial | **closed, about three weeks late** | `src/gov_doc_sources/sv.py` (the site's own issue list, each issue's SUMARIO; TLS 1.3 and encrypted PDFs: the Mini's runner Python and the workflow's pypdf + cryptography), `src/secondary_leg_sources/sv.py`, steps in `jobs/sv-weekly.sh` | on the Mini: 12 issues (16 September to 1 October, the archive's newest), 112 instruments, no gaps. Not runnable from the laptop (TLS) |
| Panama: no roll calls | **partly** (tallies, never names) | `tools/pa_tallies.py`, table `pa_tallies` (the totals each plenary acta prints, from Legispan, tied to the bill named), Latam edition votes with totals | 101 actas (September 2025 to August 2026), 281 tallies, 132 tied to a stored bill, 5 on our ground |
| Peru: written questions | **closed** | `tools/pe_questions.py` (table `pe_questions`) and `src/pq_answers_pe.py` (the Congreso's pedidos service: requests, documents and answer PDFs), Latam edition questions with the answer's line, steps in `jobs/pe-weekly.sh` | 502 requests, 4 on our ground, all unanswered with due dates, all askers linked |
| Bolivia: written answers (not on the list; bo_questions had the PDFs) | **closed** | `src/pq_answers_bo.py` (the Senate's answer bundles), the answer's line in the Latam edition, a step of `jobs/bo-weekly.sh` | 64 Senate questions on our ground: 49 answered and read (about 985,000 characters), 15 unanswered, none unreadable; 22 answers matched an area the question did not (review only). The bundles are OCR'd scans: some key lines are letterhead, worth a look |
| Mexico: reservas unnumbered | **built, unmeasured** (GitHub side) | `tools/mx_reservas.py`, table `mx_reservas` (the Gaceta's Proyecto de Acta, tied to the vote by date and tally), a step of `jobs/mx-collect.sh` | the hosts time out from the UK; tested on a Wayback copy: 45 reservas tied to dip-66-119 |
| Guatemala: enmiendas | **not closed** | none | the text is only in the diario de sesiones PDF (robots.txt `Disallow: *.pdf`, on a host that refuses the laptop); no other official copy. Request drafted below |
| Guatemala: Diario de Centro América | **not closed** | none (no reader built blind) | refuses the laptop (Cloudflare); robots.txt unread; no other host republishes acuerdos. Needs a runner probe (Chris dispatches) |
| Bolivia: Gaceta Oficial | **not closed** | none | the host times out on 80 and 443 from the laptop and the Mini. Request drafted below |
| Honduras: La Gaceta in full | **not closed** | none | the sumario names instruments with no subject; the PDFs (up to 28 MB) are the only text. Phase 2 |
| Bolivia, Honduras: roll calls | **not closed** | none | neither publishes votes, tallies or actas (Honduras' vote module is empty; Bolivia's Senate sessions total 0) |
| Colombia: written questions | **not closed** | none | one Senate committee's answers only, with no question to attach to (docs/colombia-scope.md) |
| Ecuador: written questions | **not closed** | none | the fiscalización service answers 401 without credentials written into the site's code (never used). Request drafted below |
| El Salvador: written questions | **none exist** | none | no written-question record; interpelaciones are oral |

**Panama's segLegis is now refused**: its robots.txt answers HTTP 500
(17 and 20 October), so pa_bills have not moved since 11 October; the
12 October request to bhislop@asamblea.gob.pa stands, and Legispan also
carries bills (a later alternative).

**Workflows kept in step.** Every step above is in its `jobs/<cc>-weekly.sh`,
which the workflows run. `bo-weekly.yml` and `do-weekly.yml` now install
pypdf, `sv-weekly.yml` pypdf and cryptography; timeouts raised for do (75),
bo (55) and pe (70) minutes. `data/gov-docs-state/pa.json` (Panama's walk)
is committed with data/ by both callers.

### Requests drafted for Chris (Spanish; not sent)

1. **Guatemala, Congreso de la República: the enmiendas.** To the Unidad de
   Información Pública (unidadaccesolibre@congreso.gob.gt, from the
   probe's notes; check the address on the Congreso's LAIP page).

   > Asunto: Solicitud de información pública (Decreto 57-2008): enmiendas votadas en el Pleno
   >
   > Estimados señores de la Unidad de Información Pública:
   >
   > Con fundamento en la Ley de Acceso a la Información Pública (Decreto 57-2008), solicito, en formato electrónico, el texto de las enmiendas (por adición, por sustitución total o parcial y por supresión) sometidas a votación en el Pleno desde el 14 de enero de 2024, con el número de iniciativa, la fecha de la sesión y el número de la votación electrónica a que corresponde cada una.
   >
   > Somos CitizenGO, una organización ciudadana que da seguimiento público al trabajo legislativo. Consultamos las votaciones nominales que el Congreso publica en su sitio web, pero el texto de las enmiendas solo aparece en el Diario de Sesiones en PDF, que el archivo robots.txt del sitio excluye de la lectura automatizada, y que respetamos. Si existiera un conjunto de datos abiertos o una dirección autorizada para consultar esos documentos de forma automatizada, con un volumen moderado (unas decenas de documentos por semana), les agradeceríamos indicárnoslo o autorizarlo por escrito.
   >
   > Quedo a su disposición para cualquier aclaración.
   >
   > Atentamente,
   > Christopher Joyce, CitizenGO

2. **Bolivia, Gaceta Oficial del Estado Plurinacional.** To the Ministerio de
   la Presidencia (minpres@presidencia.gob.bo, listed on its site).

   > Asunto: Acceso a la Gaceta Oficial de Bolivia desde el exterior
   >
   > Estimados señores del Ministerio de la Presidencia:
   >
   > Somos CitizenGO, una organización ciudadana que da seguimiento público a la normativa de varios países de América Latina. Desde el 20 de octubre de 2026 no logramos conectar con gacetaoficialdebolivia.gob.bo desde fuera de Bolivia (el nombre no se resuelve en servidores DNS habituales y el servidor no responde en los puertos 80 y 443).
   >
   > Les agradeceríamos saber si el acceso desde el exterior está restringido y, en ese caso, si existe otra vía oficial (un listado de normas publicadas por edición, un servicio de datos abiertos o un correo de suscripción) para consultar los decretos supremos y resoluciones publicados, con una lectura semanal de volumen moderado.
   >
   > Muchas gracias de antemano.
   >
   > Atentamente,
   > Christopher Joyce, CitizenGO

3. **Ecuador, Asamblea Nacional: the fiscalización service.** To the
   Asamblea's Coordinación General de Tecnologías / Parlamento Abierto
   (address to confirm on asambleanacional.gob.ec; the probe found none).

   > Asunto: Acceso a datos de "Solicitudes de Información Tramitadas" (fiscalizacion.asambleanacional.gob.ec)
   >
   > Estimados señores:
   >
   > Somos CitizenGO, una organización ciudadana que da seguimiento público al trabajo legislativo. Su portal "Solicitudes de Información Tramitadas" publica los pedidos de información de los asambleístas y las respuestas de las instituciones, pero su servicio de datos exige credenciales. No utilizamos credenciales que no se nos hayan otorgado expresamente.
   >
   > ¿Podrían indicarnos si existe un acceso público documentado (un servicio de datos abiertos o un archivo descargable) a esas solicitudes y respuestas, o bien autorizarnos por escrito un acceso de solo lectura, con un volumen moderado (una lectura semanal)?
   >
   > Muchas gracias.
   >
   > Atentamente,
   > Christopher Joyce, CitizenGO

## Europe gaps round: legitimate alternative routes (20 October 2026, branch `gaps-europe`)

Each gap below was researched (official open data, documented APIs, bulk
repositories, other official republishers), every request asked of
robots.txt through `src/robots_guard.guard`, measured live and built or
recorded with the reason. Nothing bypassed. Store tested against: sha
cd398c87f1c2.

| Gap | Result | Route and live count (20 October 2026) |
|---|---|---|
| EU committee agendas | **closed** (to the source's horizon) | eMeeting's agenda route `/emeeting/plmrep/OJ/oj` (robots.txt 404; not documented, so asked every run), every committee's meetings then their points into `eu_cmte_agenda` (src/eu_cmte_agenda.py, tools/eu_committees.py, now a guarded client): 6 meetings, 28 points across 26 committees, 0 on our ground. A meeting is listed only once its draft agenda exists (1-3 weeks ahead), which is why nothing came back after 19 October. EP Open Data has no committee agendas; www.europarl.europa.eu is behind an AWS WAF challenge |
| EU Council agendas | **not** | consilium and its register: Cloudflare challenge (403); data.consilium: placeholder; data.europa.eu search: disallowed |
| EU delegated acts | **closed, with a counted date for Chris to accept** | src/secondary_leg_sources/eu.py: the EP API's DEA/RPS procedures (each read once, cached in `eu_dea_seen`), the Legislative Observatory's transmission date and period for those on our ground; 117 recent procedures read, 0 on our ground. No source PRINTS the end of the objection period (the Observatory and the Register give months), so it is counted by Reg. 1182/71 and every step says so. Implementing acts have no objection period (not collected). Step added to jobs/eu-weekly.sh and its workflow |
| DE Bundesrat plenary | **closed** | src/agendas/de.py: the calendar (to-plenum-node.html) and each sitting's Tagesordnung (/SharedDocs/TO/<n>/, numeric view), Crawl-delay 30 honoured: 20 Nov and 18 Dec 2026 in the window, Tagesordnung of 1070 due 3 Nov (404 until then: a calendar point). Tested on 1069: 61 TOPs, 59 with a BR-Drucksache. DIP has no future Bundesrat sitting |
| BE royal decrees | **not** | Moniteur: every listing path still disallowed; the Council of State lists decrees only after publication, by matter, without titles (36 in 1-19 Oct); no route to drafts. GAPS['be'] reworded. Needs the FPS Justice permission (ask for /eli/arrete/YYYY/MM) |
| NL consultations, draft AMvBs | **partly** | KOOP's bulk repository (robots.txt 404): the Wetgevingskalender's event files and fiches give each consultation's start and, once closed, its end (gov docs 'ic', 'wgk'; 161 fiches changed in a week); the Tweede Kamer OData prints each voorhang's term (gov docs 'vh': 79 in six months, 15 open; one on our ground, the Ontwerpregeling gender- en lhbtiq+-gelijkheid, term 4 Nov, now a dated scrutiny_deadline). Still missing: an OPEN consultation's closing date |
| ES / PT decree clocks | **not (not exact)** | ES: the Congreso's count rests on an unpublished Mesa agreement and each date is fixed case by case (a working rule fits 52 votes but disagrees with the press by a day); PT: suspensions are not published and the request date that counts is unclear. Reasons in es.py / pt.py |
| IT Camera motion texts | **closed** | the four "not printed" misses were misprinted numbers in the vote titles (1-000112, 9/129, 9/77): refs_of reads them right; ODGs on a Doc (177 votes with no ref) now linked; dati.camera.it SPARQL (exempt) as the fallback (607 motions, 308 resolutions, 10,486 ODGs, all with text). 8 part-vote misses remain (numbering) |
| Oral questions | **closed** for NL, DE, AT, HR, CH | NL: VLOS verslag's vragenuur blocks, matched within the zaak's own vragenuur by its Indiener; DE: the Plenarprotokoll XML's contents block + question paragraph + DIP's number (42 of 42 in tests); AT: the Fragestunde fragment linked from the sitting page (10 of 10); HR: the card's fonogram link (a parser bug made every oral question 'none'); CH: SubjectBusiness -> Transcript (82 of 82) |
| SK / HR scanned answers | **HR closed, SK needs jbig2dec** | On the Mini OCR read nothing: no Pillow in the venv, Tesseract's stderr not UTF-8, Leptonica refusing /tmp. src/ocr.py now reads the image streams itself: HR answer 2040411 reads on the Mini. The Národná rada's scans are JBIG2: `brew install jbig2dec` on the Mini (Chris), until then a clear gap reason. Tesseract not installed on the laptop (not installed by this round) |

Waiting on Chris: accept the counted EU objection dates (or say to hide
them); `brew install jbig2dec` on the Mini; the Moniteur permission email
(ask for /eli/arrete/YYYY/MM). KOOP's SRU (repository.overheid.nl/sru) is
documented but `Disallow: /`: list it only if Chris decides to.

## Regional gaps re-sourced (23 October 2026, branch `tier2-regional`)

Chris, 23 October 2026: "Try and source the data where we are short."

- **Swiss cantons' recorded votes from OpenParlData.ch.** `tools/ch_cantons.py`
  gains a last step (`fetch_opd_votes`, one list request a run, a quarter on
  the first read): the votes, totals as published, of every canton with no
  vote source of its own here (`OPD_VOTE_CANTONS`; Bern, both Basels,
  St. Gallen and Thurgau keep their own; Aargau stays refused), into
  `ch_canton_divisions` keyed `<canton>/v/opd-<id>`, `counts_from`
  'OpenParlData.ch', classified on the business's own title. Live read: 484
  votes since 23 July in nine cantons (Lucerne 128, Valais 95, Ticino 89,
  Fribourg 61, Zürich 46, Jura 23, Uri 16, Glarus 13, Schwyz 13), 9 on our
  ground; going back further, Obwalden, Zug, Solothurn, Schaffhausen and
  Appenzell Ausserrhoden have votes too. Cantons with recorded votes: 5 own
  sources + 14 through OpenParlData = 19 of 26. The Swiss edition names the
  new cantons and prints the CC BY 4.0 source line. OpenParlData was approved
  by Chris on 16 October for the cantons it covers except Aargau (agendas);
  this applies the same approval to its votes: flagged for Chris.
- **Re-probed no-route regions** (one robots.txt request each): Sardegna now
  answers 403 (blocked); Bolzano's sitting calendar comes from the CMS's
  delivery API (deliver.kontent.ai), whose robots.txt disallows it
  (blocked); País Vasco, Illes Balears, Piemonte, Abruzzo, Valle d'Aosta
  and Opolskie still time out. Azores: agenda.alra.pt omits its intermediate
  certificate (DigiCert Global G2 TLS RSA SHA256 2020 CA1), which is why the
  Mini failed verification on 21 October; verification is never switched
  off (the Assembly's server config, or Chris approving the intermediate on
  the Mini).
- **San Juan (Argentina)**: the Cámara's orders of the day are published
  (Joomla RSS, a convocation decree and a PDF annex, readable) two days
  before each sitting, so the Saturday weekly never finds one ahead; left
  as no-route with that reason.

## Registers of interests: the short editions (23 October 2026, branch `tier2-registers`)

Chris, 23 October 2026: "Try and source the data where we are short."
Every edition's register cell was checked again against the code (the
21 October audit predates #349, which added HU, HR and CL).

| Edition | Before | After | Source, or why not |
|---|---|---|---|
| AT | blocked ("licence") | **built** | The licence (AT5) was meineabgeordneten.at's. The Parliament prints the register itself: the § 9 BezBegrBVG lists (Unv-Transparenz-G § 6: leading positions in companies, other paid activities, leading honorary positions, yearly income category) for the Nationalrat and the Bundesrat, each one page served as JSON with `?json=TRUE`; two requests a week, `src/member_registers.py fetch_at`, source `at-unvtrans`, a step of `jobs/at-weekly.sh` through `tools/member_intel.py at`. 23 Oct: 1,574 items of 181 NR members, 629 of 60 BR members |
| EU, BE, BR, AR | partial (0 rows: weekly ran before #321) | wired | already steps of their weeklies (`tools/member_intel.py eu/be/br/ar`); rows arrive with the next Mini run |
| HU, HR, CL | none | built (#349) | as #349 |
| ES | none | NA until the new Cortes | dissolved 5 Oct (RD 806/2026); declarations are scanned PDFs; revisit after 23 Dec 2026 |
| IT | none | NA | Camera: declarations are scanned images (no text layer, no OCR of declarations), the patrimonial documents on gdppdf01.camera.it (robots.txt Disallow: /); the Senate refuses us (403) |
| PL | none | NA | Sejm: www.sejm.gov.pl Disallow: / for all but Googlebot, the Sejm API has no declarations; Senate: www.senat.gov.pl answers a Cloudflare challenge (23 Oct). The asset forms mix marital joint property in any case |
| SK | blocked | blocked | www.nrsr.sk behind BunkerWeb; /opendata/ (asked 23 Oct) has no declarations |
| AU | blocked | blocked | aph.gov.au 403; per-member scanned PDFs with spouse columns; OpenAustralia carries links only |
| MX | none | blocked | both chambers' hosts refuse UK connections; the PDN declarations system (S1) has no provider for either chamber |
| Latam (CO, PE, EC, UY, DO, PA, SV, GT, HN, BO, NI) | none | NA | CO: open data is yes/no flags with a spouse flag, declarations behind reCAPTCHA; PE, EC: CAPTCHA; UY, DO: robots 503 / WAF; the rest publish no register we may read (`src/member_registers.py`, package 8 notes) |

## Source the data where we are short: questions and secondary legislation (23 October 2026, branch `tier2-pq-secleg`)

Chris, 23 October 2026: "Try and source the data where we are short." The
UK's "Written questions and government answers", "Questions and answers
page" and "Secondary legislation with scrutiny stages" (with the edition's
block), for every country the leaders' PRs (#386-#390: DE, US, CA, FR, NL,
PL) did not cover. Official open data first; website pages only where
robots.txt allows; nothing bypassed; refusals recorded as gaps. Measured on
a scratch copy of store sha 8a50c1681d20 (the Mini's publish of 04:23Z),
dry runs only, nothing published. "Questions (6 months)" is the questions
page's count, country_home.question_rows over 183 days: rows / answered.

| Country | Questions (6 months): before -> after | Answers: source | Secondary legislation: before -> after | Notes, NA and blocked |
|---|---|---|---|---|
| Scotland (Holyrood) | 124 / 103 (unchanged) | sp_items (parliament.scot) | **none -> 417 SSIs read in the year, 6 on our ground** (Hate Crime Act characteristic of sex, affirmative; trafficking; Equality Act duties), in the UK edition's devolved section | legislation.gov.uk feeds and item XML (documented open data, Crawl-delay 5). Annulment periods exclude recesses no source prints: not dated |
| Wales (Senedd) | 49 / 40 (unchanged) | sd_items | **none -> 168 WSIs, 1 on our ground** (Online Safety Act exemptions, affirmative) | 21 answered Welsh questions have no answer text stored (a backfill for the Senedd reader, not done here) |
| Northern Ireland | 52 / 45 (unchanged) | ni_items, ni_answers | **none -> 212 NI Statutory Rules, 3 on our ground** (baby loss certificates, miscarriage bereavement pay, the 2026 Act's commencement) | |
| Ireland | 375 / 370 (unchanged, at parity) | ie_questions, pq_answers_ie | block **not in the edition -> wired** (0 on our ground this week: the isb, motions and orderpaper sources hold none) | Laying and annulment: www.oireachtas.ie publications are robots-disallowed, Iris Oifigiúil Disallow: / (unchanged gap) |
| Australia | 0 (blocked) | none | block **not in the edition -> wired** (264 open for disallowance, 0 on our ground: only migration) | Questions on Notice and their answers are only on aph.gov.au (403 since 21 October 2026, #354); no other official host republishes them (ParlInfo is aph.gov.au). Blocked, not worked round |
| EU | 11 / 11 -> **57 / 12** | eu_pqs now listed whole (unanswered too); pq_answers_eu drains its backlog weekly | block **not in the edition -> wired** (DEA/RPS: 120 read, 0 on our ground) | |
| Hungary | 0 -> **44 / 30** | **new src/pq_answers_hu.py**: the record's events say how each was answered (offline: 25 answered, 8 unanswered, 7 withdrawn of 51); the written answers' PDFs (-0001.pdf) are read on the Mini (11 waiting; the laptop gets the CAPTCHA, a gap, never worked round) | 32 stored (Magyar Közlöny, drafts), block already in the edition | Decrees go before no parliamentary procedure: no scrutiny stage exists |
| Slovakia | 0 -> **3 / 3** | sk_interpellations now listed; pq_answers_sk unchanged | 1 stored, block in the edition | Nariadenia go before no parliamentary procedure |
| Spain | 0 -> **1 / 0** (the weekly's first read: 75 questions presented since 2 October, 1 on our ground) | **new weekly step** tools/es_history.py --recent 35 (the Congreso's own search, robots.txt allows, 3 s pace) | 1 stored + the RDL convalidation votes | The Government's answers are BOCG Serie D PDFs reached only through each question's record page: not read (a gap) |
| Italy | 0 (collector built 21 October, first Mini run pending) | pq_answers_it ready | 7 atti del Governo with opinion deadlines | Senato SPARQL refused on 21 October (its own gate) |
| Austria | 35 / 35 (at parity) | pq_answers_at | drafts only | Made Verordnungen: RIS is Disallow: / and WAF-challenged (unchanged) |
| Switzerland | 19 / 19 (at parity) | pq_answers_ch | AS acts, Vernehmlassung (0 on our ground) | Ordinances go before no parliamentary procedure |
| Belgium | 1 / 0 (backfill draining) | pq_answers_be | **gap unchanged**: the Moniteur's listings are robots-disallowed, belgiquelex 403 | Royal decrees: no parliamentary scrutiny except confirmation laws, not on our ground in be_dossiers |
| Portugal | 6 / 0 (backfill draining) | pq_answers_pt | 2 stored + apreciações parlamentares (the scrutiny route) | |
| Croatia | 0 (e-Doc walk finds none on our ground) | pq_answers_hr | 1 stored | Uredbe go before no parliamentary procedure |
| Brazil | 7 / 0 | pq_answers_br | 1 stored | DOU is Disallow: / (unchanged) |
| Argentina | 0 (Senate pedidos, first Mini run pending) | Senate only (AR4: hcdn via the Mini's monitor) | DNU and Bicameral dictámenes, block in the edition | **The Jefe de Gabinete's Informes al Congreso** (written answers to both Houses, Const. art. 101) are PDFs on www.argentina.gob.ar, whose robots.txt says `Disallow: /*.pdf$` (asked 23 October 2026): blocked |
| Mexico | 0 | none | 1 stored | Gaceta preguntas on gaceta.diputados.gob.mx refuse UK addresses; senado.gob.mx 403; a runner probe is needed first (no dispatch from a session): blocked |
| Chile | 0 | none | gov docs mirror, no procedure (the Contraloría's toma de razón is not parliamentary) | The Cámara's oficios de fiscalización are on www.camara.cl (Cloudflare 403; access asked by Chris); opendata.camara.cl has no oficios service: blocked |
| Colombia | 0 | none | 5 drafts stored | No general route (probed 20 October): Comisión Quinta answer files only, no question or asker; NA in practice |
| Ecuador | 0 | none | 2 stored; the Asamblea does not review decrees | fiscalizacion.asambleanacional.gob.ec answers 401 (credentials in its code are never used): blocked, permission needed |
| Peru | 4 / 0 -> **4 / 4** | the request's own "ATENDIDO" mark; pq_answers_pe | 1 stored | |
| Uruguay | 23 / 0 -> **23 / 12** (63 on our ground in all: 51 CONTESTADO) | **new src/pq_answers_uy.py**: the answer PDF the Cámara's open data links (documentos.diputados.gub.uy, robots.txt 404): 4 read in the dry run (dates from the reply's own "Montevideo, 18 de agosto de 2026"), 6 answered with no PDF linked, 12 unanswered, 41 more for the Mini's weekly | IMPO decrees (none on our ground) | |
| Bolivia | 13 / 12 (unchanged, at parity for the Senate) | pq_answers_bo; the Senate's answer date now also marks a request answered | **gap unchanged**: the Gaceta Oficial does not answer | |
| Guatemala, Honduras, El Salvador, Dominican Republic, Panama | 0 | none | GT, HN gaps unchanged (DCA Cloudflare; La Gaceta subjects only in PDFs); SV, DO, PA gov docs mirror, no procedure | **NA**: no written-question procedure with published answers. SV: correspondence piezas are initiatives (scope doc). DO: requests for information are Cámara resolutions, already in do_bills as initiatives (42 since 2025, none on our ground), and no answer is published. GT, HN, PA: interpelaciones and citaciones are oral, in plenary (already in the votes and agenda records) |

What changed, by file:
- `src/secondary_leg_sources/_lgu.py`, `sp.py`, `sd.py`, `ni.py`: the devolved instruments; steps made, laid (the body named), approved (undated: affirmative), registered, in force. Run by `bash tools/secondary_leg_step.sh <cc>` in `jobs/{sp,sd,ni}-weekly.sh` and their workflows; shown in the UK edition's "Scotland, Wales and Northern Ireland" section (`run_weekly.devolved_from_store`, `src/digest.render_devolved`).
- `tools/ie_monitor.py`, `au_monitor.py`, `eu_monitor.py`: `secondary_leg_blocks` into the countdown edition (as US and CA).
- `src/country_home.own_questions`: Hungary's papers (K, I, A), Slovakia's interpellations, the EU's written questions and Spain's questions on the questions page and the home's "What ministers were asked"; `LATAM_ANSWERED`: Uruguay's, Peru's and Bolivia's own answered marks.
- `src/pq_answers_hu.py` (run by `tools/chamber_step.sh hu`), `src/pq_answers_uy.py` (a step of `jobs/uy-weekly.sh`).
- `tools/es_history.py --recent`, a step of `jobs/es-weekly.sh`.

Live requests this round (robots.txt included): legislation.gov.uk 17,
www.congreso.es about 11, documentos.diputados.gub.uy 7, www.argentina.gob.ar 3,
www.camara.cl 1. All under 20 a host.

## Cross-party groups, tier 2 (23 October 2026, branch `tier2-groups`)

Chris, 23 October 2026: "Try and source the data where we are short." The
UK-parity audit of 21 October listed 18 editions short on cross-party groups
(the APPG equivalent); package 8 (#349, 22 October) had since built CH, PL,
AT, HR, the EP's intergroups, the Dutch contactgroepen and Ecuador. This
round re-asked every remaining source and built the three that answer, as
sources beside each country's committee seats (src/member_intel.py; the
existing weeklies' `tools/member_intel.py <cc>` step, no job change; a
refusal is a `[gap]` line and leaves last run's rows):

| cc | Source | Rows (live, 23 Oct, laptop scratch store) |
|---|---|---|
| ar | the Senate's Grupos Parlamentarios de Amistad, DPP 42/26 (www.senado.gob.ar/micrositios/RInternacionalesGrupos, `ar-senado-grupos-amistad`): every member, Presidencia and Vicepresidencia | 420 seats in 32 groups, 418 matched to ar_members |
| it | the Italian IPU group's Sezioni bilaterali di amicizia, presidents only (internazionale.camera.it, the PDF of 16 January 2025, `it-uip-sezioni`) | 85 sections, 79 presidents matched (deputies and senators) |
| be | the Belgian IPU group's 74 bilateral sections, president and vice-president (ipu.senate.be, `be-ipu-sections`) | 126 officers of 66 sections (8 vacant), 65 Chamber members matched; senators by printed name |

No on-our-ground flags proposed: every group is a bilateral or regional
friendship group (none named for the Holy See).

Still not built, with the reason (module notes in src/member_intel.py):
IE (the Oireachtas publishes no list or membership of its friendship
groups); AU (aph.gov.au 403, no other publisher); ES (Cortes dissolved;
revisit after 23 December 2026); HU (no W-API service; parlament.hu behind a
CAPTCHA, memberships behind an undocumented widget POST: ask the OGYH to add
the baráti csoportok to the W-API); MX (hosts refuse the UK); CL (camara.cl
Cloudflare; the Senate publishes no list); PE (2026-2031 ligas still being
re-formed; www3.congreso.gob.pe disallowed as the guard reads it); CO, BO,
DO, HN, PA, SV (no list); UY, GT (403); Argentina's Cámara (hcdn, AR4).
CA's associations stay on their last rows (parl.ca refused since 21 October:
never ourcommons.ca/parl.ca).
