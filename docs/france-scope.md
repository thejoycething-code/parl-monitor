# France: scoping the Parlement monitor

Probed live on 9 October 2026, from the laptop, through `src/http.py`
(CitizenGO UA, one request a second per host). Every number below was
measured, not estimated. Raw probe responses are archived under
`data/raw/2026-10-09/fr-probe_*` (local only; data/raw is published by
`tools/raw_state.py`, never committed). National parliament first; the
regions are listed at the end and not scoped.

## Decisions already taken (Christopher, applied here)

- **Own edition**, delivered to Christopher alone (Slack DM), as for the US.
- **Shared taxonomy concept, no edits to any existing taxonomy file.**
  France-specific terms are PROPOSED below and wait for his approval before
  any `taxonomy-fr` file is generated. Belgium and Switzerland are being
  scoped in parallel and also use French; each proposed term says whether
  it is France-only.
- **National parliament first**; regions later.
- **Mac Mini first, GitHub Actions as the backup**, as in the Australia
  branch. No new paid services. Nothing is ever posted publicly.

## The finding that shapes everything

**France publishes everything we need, keyless, in bulk, refreshed every
night.** The Assemblee nationale's open data gives every scrutin public of
the 17th legislature with every deputy's position and group, every dossier
legislatif with its documents, every deputy, the agenda, written and oral
questions and every amendment. Phase 1 is built on it and runs in under a
minute.

**The English taxonomy is blind to French, as it was to German.** Over the
same 3,248 dossiers and 8,621 scrutins:

| Classifier (no watchlist) | Dossiers on our ground | Scrutins on our ground | of which on the scrutin's own title |
|---|---|---|---|
| English (`taxonomy.yaml`) | 13 | 0 | 0 |
| Quebec French (`taxonomy-qc.yaml`) | 78 | 1,170 | 236 |
| Quebec + `watchlist-fr.yaml` (what phase 1 runs) | 83 | 1,208 | 236 |
| Draft France list (proposed below) | 115 | 1,226 | 1,223 |

"On our ground" means any area except 11 (migration, collated not
campaigned). The Quebec list gets most of the volume because one law
dominates it (below), but it misses the French legal vocabulary: **"aide a
mourir" is not a Quebec term** ("aide medicale a mourir" is), nor are
"assistance medicale a la procreation", "instruction en famille",
"questionnement de genre" or "reconnaissance du genre a l'etat civil". The
draft France list closes those, and lets a scrutin classify on its own
title (1,223 of 1,226) instead of leaning on the join to its dossier.

Written questions tell the same story. Of the 6,745 questions ecrites dated
2026, matched on their AN index heading (rubrique and analyse): English 12,
Quebec 58, draft France 93. On heading and full text: English 53, Quebec
317, draft France 404.

### The aide a mourir law: the ground has moved to implementation

The end-of-life bill is the single largest item on our ground, and the
AN's own dossier (`DLR5L17N51670`, "Fin de vie", Senat `ppl24-661`) shows
it is now law:

| Stage | Date | Outcome |
|---|---|---|
| AN first reading | 27 May 2025 | adopted (305 for, 199 against, 57 abstentions) |
| Senat first reading | 28 January 2026 | rejected |
| AN second reading | 25 February 2026 | adopted (299, 226, 37) |
| Senat second reading | 12 May 2026 | rejected |
| Commission mixte paritaire | 3 June 2026 | no agreement |
| AN nouvelle lecture | 30 June 2026 | adopted (295, 232, 35) |
| Senat nouvelle lecture | 7 July 2026 | rejected |
| AN lecture definitive | 15 July 2026 | adopted (291, 241, 29) |
| Conseil constitutionnel | 14 August 2026 | conforme |
| Promulgation | 18 August 2026 | |

931 scrutin titles say "aide a mourir"; 380 name the dossier directly. On
the final vote the groups split: EPR 64 for, 18 against; RN 12 for, 106
against; DR 5 for, 41 against; DEM 20 for, 16 against; HOR 16 for, 18
against; the left groups almost wholly for. Every position is in the store
with the group at the vote, so a France 5CA on this law needs no new data.
The companion bill on soins palliatifs (`DLR5L17N51672`) was promulgated on
26 May 2026. **What happens next is regulatory** (the decrees applying the
law, published in the Journal officiel) and in the courts, neither of which
is in phase 1. See "Waiting on Chris".

Other live items on our ground found by the probe: a bill to remove the
specific conscience clause on IVG (`DLR5L17N54992`, sent to committee 6
October 2026); the under-15 social media bill (`DLR5L17N53187`, Senat vote
21 July 2026); the Senate-adopted bill on medical practice for minors "en
questionnement de genre" (`DLR5L16N49654`, pending at the AN since the 16th
legislature); bills to restore instruction en famille (five dossiers); a
string of bills and resolutions on laicite, religious neutrality and
"entrisme islamiste"; and resolutions on prostitution and the sexual
exploitation of minors.

## What France publishes

### Assemblee nationale: data.assemblee-nationale.fr (works today, open, no key)

All under `https://data.assemblee-nationale.fr/static/openData/repository/17/`.
Licence Ouverte. No key, no account, no rate limit published, no robots.txt
(404). Every zip below answered HEAD with `Last-Modified` between 22:27 on
8 October and 02:06 UTC on 9 October 2026, `ETag`, `Accept-Ranges` and
`Cache-Control: max-age=14400`: they are rebuilt nightly and replaced in
place. Each is offered as JSON and XML; the JSON is the XML converted, which
is the source of most quirks.

| Dataset | Path | Zip | Records (9 Oct 2026) | Notes |
|---|---|---|---|---|
| Scrutins | `loi/scrutins/Scrutins.json.zip` | 26.9 MB (176 MB unzipped) | 8,621 (8 Oct 2024 to 8 Oct 2026) | every position, by group |
| Dossiers legislatifs | `loi/dossiers_legislatifs/Dossiers_Legislatifs.json.zip` | 10.7 MB | 3,248 dossiers, 7,304 documents | full timeline of acts |
| Amendements | `loi/amendements_div_legis/Amendements.json.zip` | 315 MB | not downloaded | exposes sommaires; phase 1b |
| Sitting deputies (AMO10) | `amo/deputes_actifs_mandats_actifs_organes/...json.zip` | 4.9 MB | 574 deputies, 7,116 organs | groups are organs of type GP (12) |
| All deputies since 2002 (AMO30) | `amo/tous_acteurs_mandats_organes_xi_legislature/...json.zip` | 13.7 MB | named 78 departed voters | read only when needed |
| Agenda (reunions) | `vp/reunions/Agenda.json.zip` | 8.4 MB | 8,024 meetings | points carry dossier refs |
| Questions ecrites | `questions/questions_ecrites/Questions_ecrites.json.zip` | 49.3 MB | 18,853 (6,745 dated 2026) | indexed: rubrique + analyse |
| Questions au gouvernement | `questions/questions_gouvernement/Questions_gouvernement.json.zip` | 5.4 MB | 1,800 | |
| Debates (Syceron) | `vp/syceronbrut/syseron.xml.zip` | 57.0 MB | not unpacked | the compte rendu, XML only |

Downloads from the laptop: scrutins 11.7 s, dossiers 6.3 s, AMO10 1.3 s,
agenda 3.4 s, questions ecrites 13.3 s, QAG 1.1 s.

**Scrutins.** One file per scrutin (`VTANR5L17V<n>.json`): date, type
(8,526 SPO ordinaire, 72 SPS solennel, 23 MOC motion de censure), result
(`sort.code`: adopte / rejete), title, the counts, and every deputy under
their group as `pours` / `contres` / `abstentions` / `nonVotants`, with
`acteurRef` (the AN's stable deputy ID, `PA1008`), `parDelegation` (15.4%
of all positions cast were by proxy) and, for non-votes, a cause (`PAN`
President of the Assembly, `PSE` presiding, `MG` member of the government).
By year: 525 in late 2024, 4,422 in 2025, 3,674 in 2026 so far.

Quirks, all handled in `tools/fr_rollcalls.py` and tested:

- **Two scrutins in three do not name their dossier.** Only 2,795 of 8,621
  carry `objet.dossierLegislatif.dossierRef`. The rest are amendment and
  article votes whose title names the text in full. Matching that name
  against every document title joins 3,940 more; 1,331 are ambiguous (the
  2025 and 2026 budget bills carry their titles in several dossiers) and
  are left unjoined, which costs nothing because a budget lends no area;
  522 match nothing, mostly because the text was renamed in committee (the
  soins palliatifs bill was debated as "relative a l'accompagnement et aux
  soins palliatifs" and filed under three other titles). 151 scrutins on
  our ground are unjoined; every one is classified on its own title.
- **XML-to-JSON shapes.** A single voter is an object, several are a
  list; an empty position is `null`; the `miseAuPoint` blocks are lists
  with nulls in them; some uids are `{"#text": "PA1008"}`.
- **Mises au point.** 1,267 scrutins carry at least one deputy saying
  afterwards that they meant to vote otherwise. The official result never
  changes; the store keeps both (`position` and `intended`).
- **Scrutin numbers run across the whole legislature** (1 to 8,621), not
  per session, so `an-17-<n>` is a stable key.
- **Recess.** The AN voted 695 times in June 2026, 531 in July (to 22
  July), none in August or September, and 187 times from 1 to 8 October.

**Dossiers.** Each dossier (`DLR5L17N<n>`) has a short title ("Fin de
vie"), the procedure (2,207 propositions de loi ordinaires, 75 projets de
loi, 253 resolutions, 204 article 34-1 resolutions, 92 constitutional, 66
organic, and others), the initiator, the Senat's dossier URL when the text
has been there, and a nested timeline of acts with codes (`AN1-DEPOT`,
`SN1-DEBATS-DEC`, `CMP-DEC`, `CC-CONCLUSION`, `PROM-PUB`). The documents
(bills, reports, adopted texts, including the Senat's) carry the long
titles. Dossiers from the 16th legislature that are still live (texts the
Senat adopted before the 2024 dissolution) keep their `DLR5L16` key.

### Senat: data.senat.fr (works today, open, no key, harder to use)

Licence Ouverte; `robots.txt` allows everything. Refreshed nightly
(`Last-Modified` 01:47 to 03:24 UTC on 9 October 2026).

| Dataset | URL | Size | Notes |
|---|---|---|---|
| Dosleg (dossiers, texts, **scrutins**) | `/data/dosleg/dosleg.zip` | 16.0 MB zip, 126.5 MB SQL | PostgreSQL 8.4 dump |
| Dossiers list | `/data/dosleg/dossiers-legislatifs.csv` | 3.6 MB | |
| Amendments (Ameli) | `/data/ameli/ameli.zip` | 154 MB | PostgreSQL dump |
| Senators | `/data/senateurs/ODSEN_GENERAL.json` | 1.1 MB | 2,012 records, 348 current |
| Questions | `/data/questions/questions.zip` | 283 MB | also a one-year CSV, 1.7 MB |
| Debates | `/data/debats/cri.zip` | 545 MB | |

**Senat votes are in the Dosleg dump**, not a dataset of their own: table
`scr` (4,764 scrutins; 359 in the 2024-25 session, 337 in 2025-26 to 21
July 2026) and `votsen` (1,657,344 positions, keyed by the senator's
`senmat` matricule, with a position code and a status such as "Excuse" or
"President de seance"). 29 Senat scrutins of the last two sessions name
the aide a mourir text, 10 soins palliatifs.

Quirks that make the Senat phase 2, not phase 1:

- It is a SQL dump: parseable with the stdlib (the `COPY ... FROM stdin`
  blocks are tab-separated), but it is 126 MB to read for a few hundred
  rows.
- **The vote-to-dossier link is sparse.** `scr.code` joins
  `date_seance.code`, then `lecture`, then `loi`; only 16 of the 696
  scrutins of the last two sessions reach a dossier that way. Like the AN,
  the scrutin's own text (`scrint`) names the text, so title matching is
  the route.
- **Broken encoding.** 343 of those 696 `scrint` values carry a Windows-1252
  apostrophe or have lost it ("lordre", "lensemble"), which breaks exact
  title matching until it is repaired.
- `loi.signet` (`ppl24-661`) and `loi.url_an` give a clean crosswalk to the
  AN's dossiers (the AN side carries `senatChemin`).
- Senate elections took place in late September 2026 (data.senat.fr has an
  `elections-senatoriales-2026` page); the senators' file must be re-read
  after them.
- `www.senat.fr/scrutin-public/<year>/scr<year>-<n>.html` answers 200 (215
  KB per page) if the dump ever proves unusable.

### Other sources, probed or noted

- **NosDeputes.fr / NosSenateurs.fr** (Regards Citoyens, volunteer):
  `nosdeputes.fr/deputes/json` answered 200 (814 KB). Not needed: the AN's
  own data is complete, and the AN is the primary source.
- **Legifrance / Journal officiel** (decrees applying the aide a mourir law,
  laws as promulgated): not probed. DILA publishes the JO in bulk
  (echanges.dila.gouv.fr) and the PISTE API needs an account. Phase 3.
- **Conseil constitutionnel decisions**: not probed. The AN dossier already
  records the referral and the conclusion (`CC-SAISIE-*`, `CC-CONCLUSION`).
- **Petitions**: the AN and the Senat both run petition platforms; not
  probed.

## Proposed taxonomy (for Christopher's approval; nothing generated)

The areas and keys stay CitizenGO's. The proposal is a France file,
`docs/keyword-taxonomy-fr.md` generating `config/taxonomy-fr.yaml`, built
on the Quebec list (which is good French and caught 78 dossiers on its own)
with the additions and guards below. `tools/generate_taxonomy.py` already
says "a France or EU French layer would be a different file"; adding `fr`
to its `MASTERS` is a one-line change. The collector switches to it with
no code change. Every term was measured on the AN's 2024-2026 data; the
counts are scrutin titles / dossiers / written questions (all 18,853).

"FR only" marks terms specific to French law or debate; "shared" terms are
likely useful in Belgium and Switzerland too (worth comparing with their
scope docs).

| Area | Proposed term | Tier | Measured | Scope |
|---|---|---|---|---|
| 1 Abortion | `liberte garantie a la femme` (art. 34 of the Constitution, 2024) | 1 | 0 / 0 / 1 | FR only |
| 1 | `clause de conscience` with IVG / interruption volontaire / avortement | 1 | caught `DLR5L17N54992` | shared |
| 1 | `delit d'entrave` with IVG / interruption volontaire / avortement | 1 | 0 / 0 / 5 | FR only |
| 1 | `Planning familial` | 2 | | FR only |
| 2 Assisted dying | `aide a mourir` | 1 | 931 / 1 / 7 | FR only (Quebec: "aide medicale a mourir"; Belgium: "euthanasie") |
| 2 | `assistance au suicide` | 1 | 0 / 0 / 0 | shared (Swiss usage) |
| 2 | `Claeys-Leonetti`, `sedation profonde et continue` | 1 | 0 / 0 / 4, 0 / 0 / 1 | FR only |
| 2 | `soins d'accompagnement`, `directives anticipees` | 2 | 0 / 0 / 3, 0 / 0 / 4 | FR only |
| 2 | guard: `euthanasie` without animaux / animal | | removes 1 false dossier | shared |
| 3 Gender medicine | `questionnement de genre` | 1 | caught `DLR5L16N49654` | FR only |
| 3 | `transidentite*` with mineur* / enfant* / jeune* / eleve*; bare at tier 2 | 1 / 2 | 0 / 0 / 5 | shared |
| 5 Sex-based rights | `reconnaissance du genre`, `changement de sexe a l'etat civil` | 1 | 2 dossiers | FR only |
| 5 | `LGBT*` | 2 | | shared |
| 6 Parental rights, education | `instruction en famille` | 1 | 0 / 7 / 33 | FR only |
| 6 | `education a la vie affective` (EVARS), `EVARS` | 1 | 0 / 0 / 33, 0 / 0 / 24 | FR only |
| 6 | `etablissement* hors contrat`, `ecole* hors contrat` | 1 | 0 / 2 / 14 | FR only |
| 6 | `autorite parentale`, `controle parental` | 2 | 0 / 0 / 37 | shared |
| 7 Free speech, online safety | `majorite numerique`, `haine en ligne`, `contenus haineux` | 1 | 0 / 0 / 1-4 | FR only |
| 7 | `reseaux sociaux` with mineur* / moins de quinze ans / moins de 15 ans / age | 1 | 39 / 12 / 216 (bare) | shared |
| 7 | `pornograph*` with mineur* / enfant* / age (Quebec has it only as a guard) | 1 | 0 / 0 / 18 (bare) | shared |
| 7 | `Arcom` | 2 | 0 / 0 / 24 | FR only |
| 7 | guard: `censure` without "motion(s) de censure" | | removes 23 MOC scrutins and about 20 dossiers | FR only |
| 8 Freedom of religion | `separatisme`, `loi de 1905`, `christianophobie`, `antichretien*` | 1 | 0 / 1 / 29, ..., 0 / 0 / 9 | FR only |
| 8 | `principes de la Republique` with culte* / religi* / association* / laicite | 1 | 0 / 6 / 35 | FR only |
| 8 | `entrisme` with islamis* / religi* / communautari* | 1 | 0 / 5 / 31 | FR only |
| 8 | `profanation*` with eglise* / lieu de culte / cimetiere* / tombe* | 1 | 0 / 1 / 8 | shared |
| 8 | `islamisme`, `islamiste*`, `proselytisme`, `port du voile`, `abaya*`, `Freres musulmans` | 2 | Freres musulmans 17 / 1 / 21 | FR only (needs a scope call: is political Islam area 8?) |
| 9 Marriage, family | `mariage pour tous` | 1 | 0 / 0 / 0 | FR only |
| 9 | `conge de naissance` | 2 | 0 / 0 / 11 | FR only |
| 10 Surrogacy, embryology | `assistance medicale a la procreation`, `PMA`, `GPA`, `bioethique`, `autoconservation des ovocytes` | 1 | AMP 0 / 1 / 10; PMA 0 / 0 / 17; bioethique 0 / 1 / 19 | PMA, GPA shared; AMP and bioethique law FR only |
| 12 Prostitution, trafficking | `systeme prostitutionnel`, `achat d'actes sexuels`, `achat d'un acte sexuel` | 1 | 0 / 0 / 3 | FR only (the 2016 law) |
| 12 | `traite des etres humains` (Quebec says "traite des personnes") | 1 | 0 / 4 / 11 | shared |
| 12 | `pedocriminalite`, `pedopornograph*` | 1 | 1 / 3 / 11 | shared |
| 13 Organ donation | `prelevement* d'organes` | 1 | | shared |

(Accents are dropped in this table for search; the terms themselves keep
them: "aide à mourir", "laïcité", "séparatisme".)

Known noise the proposal does not yet fix, for Christopher's call:

- Area 9 carries 42 scrutins on a bill against "mariages simules ou
  arranges" (sham marriages), which is immigration fraud rather than our
  ground. A guard (`mariage` without "simule*" / "arrange*") would drop it.
- "inceste" (17 written questions, 5 dossiers) is child protection and
  criminal law; left out.
- Political Islam ("entrisme islamiste", "Freres musulmans") is a large
  French theme (5 dossiers, 17 scrutins, 50 questions). Whether it sits in
  area 8 is a scope decision, like antisemitism in the US.

## Phase 1: built, 9 October 2026

`tools/fr_rollcalls.py` into `fr_members`, `fr_groups`, `fr_dossiers`,
`fr_divisions` and `fr_votes` (schema in `src/fr_store.py`, declared in
`db.TABLES`). Live run into a scratch database, not the store, on 9
October 2026:

| | Read | On our ground |
|---|---|---|
| Dossiers legislatifs | 3,248 | 83 |
| Scrutins | 8,621 | 1,208 (718 in 2026) |
| Positions | 1,294,136 | |
| Deputies (574 sitting + 78 departed, from AMO30) | 652 | |

24 seconds end to end from cached zips; the downloads add about 30
seconds. No gaps.

- **Keys.** Deputies on the AN's `acteurRef`; dossiers on their uid
  (`DLR5L17N51670`); divisions on `an-17-<numero>`. Never titles.
- **Every position is stored**, with the group at the vote, the proxy flag,
  the non-vote cause and the mise au point.
- **Votes classify on their own title, then inherit their dossier's
  areas** (`own_areas` keeps the first apart), joined by `dossierRef` or a
  unique title match (`dossier_via` says which).
- **Classifier**: `config/taxonomy-qc.yaml`, read-only, until a France
  list is approved; `config/taxonomy-fr.yaml` is picked up automatically
  when it exists. Plus `config/watchlist-fr.yaml` (seven dossiers, by key)
  for the Quebec list's measured misses, and two masked false friends
  ("motion de censure", "euthanasie des animaux") documented in the tool.
- **Resume.** A later run stores new scrutins and re-reads the last 30
  days' (mises au point arrive after the vote); dossiers and deputies are
  re-read whole every run. `--reclassify` re-derives areas offline.
- **Raw archive.** The bulk zips are not archived (`archive=False`), as
  with the US BILLSTATUS zips. See "Waiting on Chris".
- **Tests.** `tests/test_fr_rollcalls.py` (25 tests) on real AN files
  trimmed into `tests/fixtures/fr/` (176 KB): the aide a mourir final and
  first-reading votes, an amendment joined by title, a budget amendment left
  unjoined, a motion de censure, a scrutin with mises au point, a defence
  article, the dossiers and documents behind them, three deputies, all
  groups and one departed deputy.

### The weekly job

- `jobs/fr-weekly.sh`: the collector, then `tools/raw_state.py --push` and
  `tools/db_state.py --push`; exit 3 from the collector (gaps) still
  publishes.
- Mac Mini first: `ops/launchd/net.citizengo.parlmonitor.fr-weekly.plist`,
  Saturdays 13:00 London, through `tools/mini_run.sh fr-weekly` (which
  records `MINI_LAST_FR_WEEKLY`).
- GitHub backup: `.github/workflows/fr-weekly.yml`, Saturdays 13:00 and
  15:00 UTC (moved from 03:00 and 05:00 at the countries merge, where
  Austria and Belgium hold the early slots), behind `mini-check` with job `FR_WEEKLY` and a 200-minute
  grace, then the same-day retry gate copied from the US and Australia.
  The slots are clear of every cron on main and on the country branches
  seen on 9 October (Saturday holds 06:00, 08:00, 10:00, 11:00, 14:00,
  18:00).
- It runs only once merged to main: GitHub schedules from the default
  branch, and the Mini runs from its runner clone of main.

### Shared files touched (for the merge of the country branches)

| File | Change |
|---|---|
| `src/db.py` | five `fr_*` names added to `TABLES` after the US block; `fr_store.ensure_schema(conn)` added to `init_db` after `us_store` |
| `tools/coverage.py` | `"France weekly"` in `PIPELINES`; `fr_dossiers`, `fr_members`, `fr_divisions` in `FEEDS`; `"France weekly"` in `PIPELINE_FEEDS` and `AWAITING_FIRST_RUN` |
| `.github/workflows/alert.yml` | `"France weekly"` added to the watched workflow names |

All three are insertions next to the US entries, the same places the
Australia branch inserts its own, so the merges are textual neighbours,
not conflicts of meaning. Everything else is new and France-only:
`src/fr_store.py`, `tools/fr_rollcalls.py`, `config/watchlist-fr.yaml`,
`tests/test_fr_rollcalls.py`, `tests/fixtures/fr/`, `jobs/fr-weekly.sh`,
the plist, `.github/workflows/fr-weekly.yml` and this document.

One wiring lesson for the other branches: `tests/test_raw_state.py` and
`tests/test_workflow_guards.py` search workflow and job text for the
literal strings `db_state.py --push` and `raw_state.py --push`, comments
included. A comment that names `db_state.py --push` before the script
publishes the archive fails the suite. The Australia branch's
`au-weekly.yml` and `jobs/au-weekly.sh` carry both comments as of 9
October.

## Phase plan

1. **Phase 1 (built): AN scrutins, dossiers, deputies.** Above.
2. **Phase 1b: the France taxonomy.** On approval: `docs/keyword-taxonomy-fr.md`,
   `fr` in `tools/generate_taxonomy.py`, generate, `FR_RECLASSIFY=true`
   once. The watchlist then shrinks to what no term can carry.
3. **Phase 2: the Senat.** Scrutins and positions from the Dosleg dump,
   senators from `ODSEN_GENERAL.json`, joined to AN dossiers through
   `loi.signet` / `senatChemin` and by repaired title. Then AN amendments
   (315 MB; the exposes sommaires say what an amendment does, which the
   scrutin title does not).
4. **Phase 3: the agenda and the regulatory side.** The AN agenda (dossier
   refs on every point) as the week ahead (**Week ahead built 10 October 2026** (branch `parity-week-ahead`, `src/agendas/fr.py`, a step of the weekly job): Agenda.json.zip, archived as FR3; 216 points on 10 October); written questions on our ground
   (the measure above: 93 a year on headings alone); the Journal officiel
   for the decrees applying the aide a mourir law.
5. **Phase 4: edition and 5CA.** A France edition to Christopher by Slack
   DM; a 5CA from positions, groups and authorship.
6. **Later: regions** (below).

## Regions (listed, not scoped)

France's regions have no legislative power over our areas (criminal law,
health, civil status, education content and religion are national). Their
councils vote budgets and subsidies (family planning centres, school
buildings, associations), so they matter for campaigns rather than law.

- 13 metropolitan regions: Auvergne-Rhone-Alpes, Bourgogne-Franche-Comte,
  Bretagne, Centre-Val de Loire, Corse (Collectivite de Corse, its own
  Assembly), Grand Est, Hauts-de-France, Ile-de-France, Normandie,
  Nouvelle-Aquitaine, Occitanie, Pays de la Loire, Provence-Alpes-Cote
  d'Azur.
- 5 overseas regions or single authorities: Guadeloupe, Martinique, Guyane,
  La Reunion, Mayotte.
- Overseas collectivities with their own law-making (lois du pays): the
  Congress of New Caledonia and the Assembly of French Polynesia.

### Chamber layer: debates, speeches and questions (parity layer 5, 10 October 2026)

Built: the compte rendu intégral of every sitting (`/dyn/opendata/CRSANR5L17S2027O1N012.xml`, walked by number from the last read, a session never read entered by a binary search on the date) and the questions écrites and questions au gouvernement (the nightly dumps, classified on the Assemblée's own index, never the full text), `tools/fr_chamber.py`, a step of the French weekly. The two question dumps (55 MB) are not archived (rebuilt nightly, re-fetchable). Measured 20 September to 9 October 2026: 17 sittings, 4,448 speeches, 118 on our ground (99 in the bill on sexual and sexist violence); 643 written questions, 15 on our ground.

## Waiting on Chris

1. **Approve, amend or reject the proposed France term list** (the table
   above), including the two scope calls inside it: political Islam
   ("entrisme islamiste", "Freres musulmans") in area 8 or not, and a guard
   for "mariages simules". Nothing is generated until he says so.
2. **The raw archive for France.** The AN overwrites its zips nightly, so a
   week-old copy cannot be re-fetched. Archiving the three weekly zips
   costs about 43 MB a week in the raw-archive release; not archiving keeps
   only the parsed store. Phase 1 does not archive. His call.
3. **The aide a mourir law is promulgated.** Is the France edition's first
   job to follow its application decrees and any repeal attempts (which
   means the Journal officiel, phase 3, sooner), or the remaining
   parliamentary ground?
4. **Merge and schedule.** The weekly runs only once the `france` branch is
   merged to main, and the Mini needs the plist installed
   (`launchctl bootstrap`) and, if heartbeats are wanted, an
   `HC_FR_WEEKLY` check created. No `FR_WEEKLY` repository variable needs
   creating by hand: `mini_run.sh` sets `MINI_LAST_FR_WEEKLY` itself.
5. **A French reader.** As with Quebec and Germany, the terms are measured
   but not read by someone who campaigns in France. Worth one pass before
   the edition goes beyond Christopher.
6. **Senat phase 2** (answered: FR5, go ahead; built 10 October 2026): confirm it is wanted before the 126 MB dump is read
   weekly (about 16 MB to download).

## Decisions of 10 October 2026 (applied at the countries merge)

Recorded in `docs/country-decisions-2026-10-10.md`. Shared: accents fold and non-ASCII letters are word characters in the filter (X3); member positions are stored for every vote (X15); the AI judge stays off (X16).

Applied on the `countries` branch:

- French additions approved (FR1, FR2 political Islam in area 8) and generated as the addendum `config/taxonomy-fr.yaml` (taxonomy-qc plus France, Belgium, Switzerland); the collector loads it for `fr`.
- FR3: the AN weekly zips are now archived to data/raw.
- Weekly moved to Saturday 13:00/15:00 UTC (Austria and Belgium hold the early slots).

Later phases and items for Chris (not built at the merge):

- Phase: follow the aide a mourir decrees first (FR4): a watch on the Journal officiel's implementing decrees once the law passes.
- Phase: the Senat (FR5, go ahead): votes and dossiers from senat.fr open data. BUILT 10 October 2026 (branch `parity-phases-a`): see "FR5, as built" below.
- Member profiles (handover item 3, built 10 October 2026, branch `parity-profiles`): `profiles/fr/` from the store each weekly run (`tools/member_profiles.py fr`, src/member_profiles.py): party, chamber, constituency, every recorded position on a vote on our ground as the edition classifies it, verbatim, with the basis of the party at the vote; no verdicts, no DM.

## FR5, as built (10 October 2026, branch `parity-phases-a`)

`tools/fr_senat.py`, a step of `jobs/fr-weekly.sh` after the Assemblee's
collector. It reads data.senat.fr's Dosleg dump at most weekly and only when
it changed (a one-byte request reads Last-Modified, ETag and size first;
`fr_senat_dump` remembers them), plus `ODSEN_GENERAL.json` and
`ODSEN_HISTOGROUPES.json` for senators and their dated group spells.

- **Same tables as the Assemblee**, `chamber = 'senat'`: senators keyed by
  matricule, groups `senat:<code>` shown by the name the senators' file
  prints ("Les Républicains" for the internal code UMP), scrutins
  `senat-<session>-<number>` with every position and the group at the vote,
  and `fr_senat_dossiers` for the Senate's dossiers since 2024-25. Schema in
  `src/fr_store.py`.
- **The encoding**: every C1 character is read back as Windows-1252. The
  apostrophes the scope thought lost ("lensemble") were U+0092 all along
  (docs/api-notes.md).
- **Joined to the Assemblee**: 593 of the 696 scrutins since the 2024-25
  session reach a dossier (16 by the Senate's own chain, 577 by a unique
  title); 756 of 865 Senate dossiers are linked to the Assemblee's (the
  Senate's `url_an`, by uid or path slug, or the Assemblee's `senat_url`),
  so the aide a mourir law's 28 Senate scrutins sit in the Assemblee's
  dossier `DLR5L17N51670`, watched.
- **No result word**: the dump has none, so `result` is NULL and the
  edition prints the counts and the absolute majority of votes cast.
- **Measured** (scratch store, 10 October 2026): 865 dossiers, 696
  scrutins, 64 on our ground, 2,012 senators, 242,058 positions, about 15
  seconds to load.
- **Sample**: `docs/parity-samples/fr-senat-2026-01-28.md` (SAMPLE, never
  sent), 19 to 28 January 2026: the Senate's first-reading votes on the
  aide a mourir law (rejected 122 to 181 on 28 January, as the Senate
  recorded it) and on the palliative care bill, group by group.
- **Not built**: AN amendments (315 MB), Senate amendments (Ameli), Senate
  questions and debates.

## 5CA and stance sign-off (built 10 October 2026, branch `parity-5ca`)

Phase list: **done** (docs/5ca-notes.md, "The new country editions"). `config/fr_stance.yaml` holds 7 bill direction(s) (Claude's drafts from the watchlist) and 13 vote reading(s): 10 with proposed values, 0 procedural, 3 need reading, 0 confirmed. Guide: `docs/5ca-fr-readings.md`; confirm with `python3 tools/country_5ca.py --cc fr --sign-from-doc --by NAME`. Sheets (`data/5ca/fr-5ca-*.csv`) appear only once a reading is confirmed. Waiting on Chris: who signs for France (`config/stance_signers.yaml`).

Which to sign first (11 October 2026, src/shortlist5ca.py): `docs/5ca-fr-shortlist.md` ranks the 13 waiting readings (decisive votes on watched bills, close or split votes, a meaning line ready, campaigns and briefs, recent first; procedural, near-unanimous and amendment votes sink) with each one's exact sign-off command, rewritten every Sunday; the weekly stance digest leads with its top 5. Top on 11 October: `an-17-8280` (2026-07-15, a vote on the whole text; the decisive one; close-ish: 291-241). It confirms nothing.

Posting to Chris (11 October 2026, src/country5ca_post.py, branch `ukp3-5ca-post`): `python3 tools/country_5ca_post.py --cc fr [--area N] [--to canvas|dm|both] [--dry-run]` renders each chamber and area's 5CA from CONFIRMED readings only and sends it to Chris alone, as a canvas shared with his user id (never a channel) and/or a DM; a rerun rewrites the same canvas in place (`data/5ca/country-post-state.json`). The Sunday judge job refreshes the canvases whose confirmed readings changed (`--refresh`); with none confirmed it sends nothing.

**Sign-off scope (Chris, 10 October 2026): final votes and watched amendments only.** France's sign-off covers votes on the whole text and motions to reject it (and procedure about the whole text); an amendment or article vote is drafted only when listed under its dossier's `amendments:` in `config/watchlist-fr.yaml`, by division key (`an-17-1773`) or amendment number (`"n° 3"`, any vote in that dossier on that number). The first drafts had held 1,050 readings, 1,037 of them amendments and articles of the aide a mourir law; `tools/country_5ca.py --cc fr --prune-out-of-scope` removed those 1,037 (all unsigned and untouched; a confirmed or hand-edited entry is never removed). No amendment is watched yet. Branch `fr-signoff-scope`. **Reversed 12 October 2026** (Chris: "score all amendments and reverse France's decision"): France has no sign-off scope, every amendment and article vote on our ground is drafted and read, and no prune removes an amendment entry; 1,083 French entries were drafted that day (docs/country-decisions-2026-10-12.md, docs/5ca-notes.md "Every amendment read and scored"). Branch `amendments-all`.

## Debate packs (built 10 October 2026, branch `camp-debate-packs`)

A manual command, like the UK and German packs; no scheduled job:

    python3 tools/country_debate_pack.py --country fr --date YYYY-MM-DD --list
    python3 tools/country_debate_pack.py --country fr --date YYYY-MM-DD --item DLR5L17N51670 [--speakers "Name; Name"]
    python3 tools/country_debate_pack.py --country fr --date YYYY-MM-DD --find "<words of the title>"
    python3 tools/country_debate_pack.py --pack data/packs/fr-<date>-<slug> --onside

It writes `data/packs/fr-<date>-<slug>/`: `pack.md` and `checklist.md` in French (the frame is
translated in `src/debatepack_i18n.py`; titles, names and positions stay the source's own words),
`members.csv`, `pack.json`, and an English `README.md`. It reads the store only (the item through
this country's edition classification, votes by ID), fetches nothing and calls no AI. Members: every member's recorded position on the bill's decisive votes (final, rejection) and on the latest watched or tier-1 votes on the same areas, the split by group, and the members who broke with their group's majority (arithmetic on the record, never a stance).
Agenda slot: read by bill key from the `country_agenda` table (the week-ahead layer, src/agenda.py) once the weekly step has read the agenda; until then, the edition's own week ahead (scheduled acts on the dossier). Likely speakers: no source here publishes a speakers' list ahead, so they are named by
hand with `--speakers` (matched to the member list) once known. Placements come only from
readings confirmed in `config/fr_stance.yaml`; none is confirmed yet, so every pack shows
"en attente de validation" (awaiting sign-off) and places nobody. See docs/debate-pack-social.md, "New
countries".

## Same-day vote briefs (built 10 October 2026, branch `parity-vote-briefs`)

Handover item 1: a brief for each watched or tier-1 vote, naming the members who voted against their group's majority, one DM to Chris per run, de-duplicated in `data/vote-briefs/fr.json` (`src/country_vote_brief.py`, step in `jobs/fr-weekly.sh`). Briefed after each weekly collection. Not daily: the Assemblée publishes its scrutins only as one 27 MB nightly zip, and reading only its newest members by HTTP range is unsafe (on 10 October its CDN served two builds of the file, 26,987,736 and 26,960,828 bytes, to successive range requests). See docs/mac-mini.md, "Vote briefs for the new countries".

## Vote meanings (built 11 October 2026, branch `ukp-meanings`)

What a Yes and a No meant, in English, for every watched and tier-1 vote (src/vote_meanings.py): rules first, then the free session judge in the Sunday editions-session-judge job after the editions' scores, within the same ~100 items a week; stored per division in `vote_meanings`; a person overrides any line in `config/vote-meanings-fr.yaml`. Shown in the edition, vote briefs, profiles, debate packs and docs/5ca-fr-readings.md. On the store of 11 October 2026: 1106 watched or tier-1 votes, 1080 with an English rule line, 26 whose rule line quotes the source (offered to the session judge), 0 the rules cannot read. Sample: [docs/vote-meaning-samples/fr.md](vote-meaning-samples/fr.md).

## Daily sweep of new items (built 11 October 2026, branch `ukp-day-sweep`)

Phase list: **done**. A same-day alert for new bills, motions, questions and agenda points on our ground, watched or tier 1 with the minimum evidence, a step of the daily vote-briefs job (`jobs/vote-briefs-daily.sh`) with one DM to Chris for the vote briefs and the new items together, de-duplicated against the weekly editions, the vote briefs and `data/day-sweep/fr.json` (`src/country_day_sweep.py`, `src/day_sweep_sources.py`). France is swept for its agenda only: the Assemblée's Agenda.json.zip (8.4 MB), at most once a day, fetched unarchived and archived on a day it yields an alert (the Saturday collection archives it every week, FR3). New dossiers and questions stay weekly: Dossiers_Legislatifs.json.zip is 10.7 MB and the question dumps 55 MB, rebuilt nightly. See docs/mac-mini.md, "Daily sweep of new items for the new countries", and `docs/day-sweep-samples/`.

## Vote page, vote tracker and bill timelines (11 October 2026, branch `ukp-vote-pages`)

- `partner_site/fr-votes.html` (UK feature parity, `tools/make_country_votes.py`, src/country_votes.py), a step of `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only; Monday's deploy ships it, behind the partner passphrase): the votes on our ground as the edition classifies them, latest 300 listed, each with the store's tally and result in the chamber's words, the split by party or group, who voted against their group's majority (recorded positions with the party at the vote only; the non-attached never counted, #80) and every member's position verbatim, with a member search. Party: the party or group the vote record names at each vote.
- Records only: no vote is labelled for or against our side until its reading in `config/fr_stance.yaml` is CONFIRMED; until then the page says "awaiting sign-off" and carries no direction.
- Listed in the multi-country tracker (`partner_site/votes-countries.html`); watched bills in `partner_site/bill-timelines.html` with introduction and the latest stage with its date, as the store keeps them, agenda slots (`country_agenda`) and recorded votes.

Member intelligence: **built** 11 October 2026 (`tools/member_intel.py fr`, a step of `jobs/fr-weekly.sh`, branch `ukp-member-intel`): from AMO10, every sitting deputy's committees, délégations, commissions d'enquête, missions, external bodies and groupes d'études (the cross-party study groups); friendship groups (GA, 4,900 memberships) left out. Flagged on our ground: the social affairs and law committees, the women's and children's rights délégations, the special committees on sexual violence and child protection, and the study groups on Christians in the East, the Holy See, LGBTQI discrimination, prostitution, independent schools and religious discrimination. HATVP déclarations d'intérêts et d'activités: **built** 11 October 2026 (`tools/fr_hatvp.py`, `src/fr_hatvp.py`, a monthly step of `jobs/fr-weekly.sh`, branch `fr-hatvp`): the HATVP's open data (Licence Ouverte, "librement réutilisables" under the 11 October 2013 laws; robots.txt disallows only /wordpress/wp-admin/), declarations.xml downloaded only when it changed and stream-parsed; every sitting député's and sénateur's latest declaration, their OWN items only (activities of the last five years, consultancy, management roles, shareholdings, voluntary roles, mandates), with the deposit date and the HATVP page, into mi_interests and the profiles' "Declared interests". Spouses' (activProfConjointDto) and collaborators' activities, free-text observations and assets are skipped at parse time and never stored, shown, logged or archived. 699 sitting members, 7,337 items (11 October 2026).

Attendance: **built** (11 October 2026, branch `ukp2-attendance`) (`tools/country_attendance.py fr`, a step of `jobs/fr-weekly.sh`): each commission meeting's présences ("présent", "absent", "excusé") from the Agenda open data (`Agenda.json.zip`, 8.4 MB, Licence Ouverte) with the dossiers on its agenda (the referrals: 541 dossier-committee links); organs no sitting deputy belongs to any more are named once from AMO30. 3,403 meetings of the 17th legislature (433 of them friendship groups, GA, stored but not counted), 181,230 marks; hand-checked (Jean-Philippe Nilor at the social affairs committee: 35 present, 117 excused, 7 absent of 159). The séances carry no presence list, and the scrutins list no absences, so there is no plenary figure.

## Petitions and consultations, as built (11 October 2026, branch `ukp-petitions-consult`)

- **Assemblée nationale and Sénat e-petitions: built.** Both are Decidim sites whose GraphQL API answers 500, so the open listing is read (AN about 1,930 open, 20 pages of 100; Sénat 89). Item pages give the closing date and full text: every new Sénat petition, AN petitions only when their listed words match (60 a run). Thresholds: AN 100,000 (Conférence des présidents) and 500,000 from 30 departments; Sénat 100,000 in six months.
- First read: 68 AN and 2 Sénat petitions on our ground (aide à mourir, a fœtus as a person, gender on identity cards, social media for minors). One AN petition on police tactics has passed 100,000 (not on our ground).
- Not covered: the government's consultations (no central list probed).

Shared machinery: `src/petitions.py` (one table, `country_petitions`, with signature snapshots and a run log), `src/petition_sources/fr.py`, `tools/country_petitions.py fr` as a step of `jobs/fr-weekly.sh` before the edition. The edition's "Petitions and consultations" section shows items on our ground that are new (the first run is the baseline), crossed a threshold, gained 10,000 signatures or votes in the week, or close within a fortnight, with a "For campaigns" line when an open item is near a threshold, closing or taking responses. `--report` lists every open item on our ground.

## Speech clips (built 11 October 2026, branch `ukp-speech-clips`)

`tools/country_clips.py` (src/country_clips.py; docs/debate-pack-social.md, "Speech clips, new countries"): `pick fr` ranks the speeches on our ground in `fr_speeches` (or the day read live with `--live`) and writes a pack with a passage per speaker; `cut` fetches only each speech's span of official video, aligns the passage with Whisper and renders captioned 9:16 and 16:9 clips with the source credit. Manual, no job, nothing posted. Source, terms and status in `config/clip-sources.yaml`.

**Status: allowed, trim-only (13 October 2026).** The Assemblée's Cellule GILDA (Fabien Chauvineau) agreed in writing on 12 October 2026: clips of the plenary video are allowed on condition they are not distorted or modified, credited « Archives audiovisuelles de l'Assemblée nationale ». `config/clip-sources.yaml` records it (`status: allowed`, `agreement:` date, grantor and conditions, `edits: trim-only`, that credit on screen and in the post text, no logo), and the cut enforces trim-only: one continuous span cut at its start and end, no speed change, reordering, joining, crop, logo or name plate, only the credit and captions (docs/debate-pack-social.md). Clips stay files for Chris; nothing is posted.

**Before the agreement (11 October 2026): needs agreement.** Each paragraph of the compte rendu carries `stime`, seconds into the sitting's video (`tools/fr_chamber.parse_sitting_timed`, additive), and the sitting's MP4 on anorigin.vodalys.com answers byte ranges, so only the speech is fetched. But the Assemblée's information page says 'les ressources multimédias ne peuvent être reproduits sans accord préalable': the cut step refuses until `fr.agreement` is filled in (ask communication@assemblee-nationale.fr). Sample pack (locate only): 9 October 2026, violences sexuelles, four speeches located to the second.

## Debate report (built 11 October 2026, branch `ukp2-debate-report`)

`tools/country_debate_report.py` (src/country_debatereport.py; docs/debate-pack-social.md, "Debate report, new countries"): after a debate, an English report from templates over the record (each speaker on our ground with a verbatim passage in the language spoken and its translation, by a person or the free session judge on the Mini; the bill's votes and the latest on the same ground, with tallies, group splits and vote meanings) and draft social copy; a DM to Chris alone for approval; after `--approve --by NAME`, `--publish` makes the Slack canvas shared with Chris alone. Manual, no job, no paid AI, nothing posted to a channel or a social network. AWAITING SIGN-OFF, with no verdicts, until the readings of the votes shown are confirmed.

## Words since the last vote (built 11 October 2026, branch `ukp2-since-last-vote`)

`tools/country_since_vote.py --cc fr` (src/country_since_vote.py; docs/debate-pack-social.md, "Between votes, new countries"): per area, each member's last recorded vote on it and their speeches since, with excerpts. Drift is named only once the vote's reading is confirmed and a person or the free session judge has read the words (`--queue-out` / `--reads`); until then "awaiting sign-off", ranked by recency and volume. Manual, no job; `tools/member_profiles.py fr --since-vote` adds it to the profiles. Every deputy's vote is recorded; on one day the vote on the whole text is taken before its articles. Sample: `docs/since-vote-samples/fr-2026-10-11.md`.

Length of service: **built** 11 October 2026 (`tools/member_service.py fr`, branch `ukp2-service`): every Assemblée nationale mandate from the 12th legislature (June 2002) in AMO30, the seat taken on its `datePriseFonction` (so a minister's return to the Assemblée starts a new period), and the dated political-group (GP) mandates (1,421 periods and 3,035 group spells for the store's deputies). Every four weeks (13 MB). See docs/country-parity-handover.md, section 3c.

## Daily sweep of new items (built 11 October 2026, branch `gaps-day-sweep`)

Phase list: **done (bills); questions weekly**. A same-day alert for new items on our ground, watched or tier 1 with the minimum evidence, a step of the daily vote-briefs job (`jobs/vote-briefs-daily.sh`) with one DM to Chris for the vote briefs and the new items together, de-duplicated against the weekly editions, the vote briefs and `data/day-sweep/fr.json` (`src/country_day_sweep.py`, `src/day_sweep_sources.py`). Read once a day: the Assemblée's agenda zip and, since branch `gaps-day-sweep`, the dossiers deposited in the window from the AN's own dossier list (one page of 50, newest first). Written questions stay with the Saturday collection: the Journal officiel publishes them weekly and the dumps are 49-55 MB. See docs/mac-mini.md, "Daily sweep of new items for the new countries", and `docs/day-sweep-samples/`.

## Government consultations and publications (gov_docs, 16 October 2026)

Reader: `src/gov_doc_sources/fr.py`, run by `tools/country_gov_docs.py fr` into `gov_docs` (tests: `tests/test_gov_docs_fr.py`, fixtures captured live in `tests/fixtures/gov_docs/fr/`). No key, no account anywhere.

Sources used:

- **Journal officiel (code `jorf`)**: DILA's documented open data, `https://echanges.dila.gouv.fr/OPENDATA/JORF/` (an Apache index of tar.gz increments, Licence Ouverte). The small night increment (60 to 220 KB, written around 00:30) carries that day's JO; only its sommaire (the `conteneur` XML: each text's JORFTEXT id, title, section and ministry) is read, in memory. The large evening increments (2 to 6 MB) re-deliver consolidated older texts and are skipped by size. Kept: LOIS (`law`), the Textes généraux of "Décrets, arrêtés, circulaires" and the Présidence de la République (ordonnances, décrets, arrêtés: `regulation`, the ministry as body), and the CNCDH's and CESE's opinions (`publication`). Delegations of signature, nominations, collective agreements, competition notices and the independent authorities' decisions are left out. The last 21 days of increments are read each run (weekly job keeps the table current). Links go to `https://www.legifrance.gouv.fr/jorf/id/<JORFTEXT>`.
- **Environment ministry consultations (code `dd`)**: `https://www.consultations-publiques.developpement-durable.gouv.fr/spip.php?page=liste-consultations&lang=fr`, the paged listing (11 a page, ordered by last change). Each card prints "Consultation du 16/10/2026 au 06/11/2026", so every open consultation has its closing date without reading item pages. A draft décret or arrêté is a `regulation_draft`, a draft ordonnance or law a `bill_draft`, a "Synthèse des observations" a `consultation_outcome`, anything else a `consultation`. The reader stops after two pages in a row with nothing in the window. The site's RSS (`spip.php?page=backend`) has only 12 items and no dates of closure, so the listing is used.
- **Social affairs ministries (code `solidarites`)**: `https://solidarites.gouv.fr/rss.xml` (official RSS, 50 items): `press_release`, kept on tier 1 only; a "consultation citoyenne" is a `consultation`.

robots.txt per host:

- echanges.dila.gouv.fr: robots.txt answers 404, so no rules (RFC 9309).
- www.consultations-publiques.developpement-durable.gouv.fr: "User-Agent: * / Disallow: /ecrire/ / Crawl-Delay: 1"; the listing is allowed.
- solidarites.gouv.fr: Drupal defaults ("Disallow: /core/", "/profiles/", "/admin/" ...); /rss.xml is allowed.

Routes tried that failed:

- vie-publique.fr (the government's consultations listing and RSS): every URL, robots.txt included, answers a JavaScript redirect with "This website requires JS enabled and cookies" (a bot check). Not bypassed.
- www.legifrance.gouv.fr (the "consultations publiques" page under Autour de la loi, and its RSS): HTTP 403 to our user agent, robots.txt included. The JORF comes from DILA's open data instead. The PISTE Legifrance API is documented but needs an account and OAuth credentials: not signed up for, by rule.
- www.info.gouv.fr (Conseil des ministres reports, sitemaps): robots.txt allows the sitemaps, but every page answers 403 (Incapsula). Not bypassed.
- sante.gouv.fr: robots.txt and /rss.xml both return an F5 bot-check page. Not bypassed.
- www.education.gouv.fr: robots.txt read (Crawl-delay 10), /rss answers 403.
- www.justice.gouv.fr: a maintenance page in place of robots.txt on 16 October.

Measured on 16 October 2026 (scratch store): JORF 21 increments, 466 texts listed in the window, 0 on our ground (one décret on asylum matched only area 11, migration, which is never counted as on our ground, and only at tier 2); consultations 35 listed in the window (27 still open, 30 with a closing date), 0 on our ground (all environmental); social affairs RSS 50 listed, 1 on our ground. Under 35 seconds in all.

Examples: "Lutte contre la sextorsion : lancement de la campagne de sensibilisation" (press_release, Ministères chargés des solidarités et des familles, areas 6 and 7); "Projet de décret relatif à la protection des captages d'eau potable ..." (regulation_draft, Ministère chargé de la transition écologique, closes 6 November 2026, off our ground); "LOI n° 2026-668 du 27 juillet 2026 visant à doter la France d'une stratégie nationale ..." (law, JO of 1 August 2026).

## Parity for the leaders: the whole legislature and the Sénat's questions (23 October 2026, branch `leaders-pq-secleg-fr`)

Chris, 23 October 2026: bring France to the UK's "Written questions and government answers" and the questions page, per the UK Parity audit of 21 October.

- **The whole legislature, every week.** `tools/fr_chamber.py`'s questions step keeps every question écrite and question au gouvernement on our ground since the 17th legislature opened (`LEGISLATURE_START`, 18 July 2024), not only those of the three-week window: the dumps hold it all, so it costs nothing, and an answer published this week to an older question updates its row.
- **The Sénat.** data.senat.fr's `questions-depuis-un-an.csv` (one request, 1.8 MB, Windows-1252) gives every QE, QOSD and QG of the last year with the Sénat's reference, title, senator, group, ministry and dates; classified on the title and the Sénat's themes; kinds `senate written`, `senate oral`, `senate government` ("Written question (Sénat)" in the edition). `src/pq_answers_fr.py` reads each question's page on www.senat.fr (robots.txt allows it; asked through the guarded client) for the question and the answer (`section#question`, `section#answer`: the ministry and the date from the answer's heading; "retirée" is withdrawn). The 283 MB SQL dump is not read.
- **Secondary legislation: unchanged, and why.** Décrets and arrêtés go before no parliamentary procedure, so the block can only show the Journal officiel's made acts and the environment ministry's consultations; the JORF read (DILA open data, 92 days caught up) found nothing on our ground under the made-regulation gate. Légifrance's API (PISTE) needs a registered OAuth client: not used.

**Measured on a copy of store f71c0c8b0384 (dry runs; six requests to the Assemblée's open data, 1 to data.senat.fr, 45 Sénat pages).** Questions on our ground: 22 became 574 (446 QE and 56 QG of the Assemblée since July 2024, 72 of the Sénat in the year). Answers: 21 unanswered became 327 answered (247 QE, 50 QG, 30 Sénat), 137 unanswered, 10 withdrawn, 23 Sénat pages left for the next run. The questions page (six months): 21 rows with no answer became 136 rows, 59 with the government's key line.

## Constituencies (built 29 October 2026, branch `fr-constituencies`)

`/fr/constituencies.html` and a page per circonscription (`/fr/constituencies/<dd-nn>.html`, 577 of them), the UK's Constituencies page for the France edition, built as Australia's (#524) and Brazil's (#536): the seats as a hemicycle by the Ministry's nuance of the deputy elected in 2024 or by the Assemblée group of the deputy who sits now, a map (see Boundaries), a sortable table, and per seat both rounds of the 2017, 2022 and 2024 general elections (candidates, nuance, votes, share of the votes cast, elected; registered, turnout, blank and spoilt), the deputies elected, the first-round share by bloc and who sits now.

- **data.gouv.fr's robots.txt disallows `/resources` and `/datasets/r/`**, on www.data.gouv.fr and on static.data.gouv.fr (which serves the same file), so the Ministry's files are never downloaded by our robots. The results come instead through **data.gouv.fr's tabular API** (tabular-api.data.gouv.fr, robots.txt a 404, no rules), 2.5 s apart: 2024 is the Ministry's own "par circonscription législative" file for each round, read row by row with its "élu"; 2022 and 2017 are data.gouv.fr's "Données des élections agrégées" (6481e741…, the Ministry's polling-station results) summed by the API per seat and per candidate, a candidate put in the seat whose first polling station is the candidate's, the winner decided by the rules of L.126 (first round: over half the votes cast and a quarter of the registered; second: the most votes). Checked against the proclaimed results: 577 elected each year, the same nuance totals (2017 REM 308, LR 112 ...; 2022 ENS 245, NUP 131, RN 89 ...; 2024 UG 178, ENS 150, RN 125 ...); every seat's candidate votes add up to its votes cast. Polling-station sums can differ by a vote or two from the proclaimed totals, and the pages say so. About 100 requests, 4.5 minutes on the Mac Mini, once.
- **Tables**: `fr_seat_results`, `fr_seat_totals`, `fr_seat_events` (`tools/pull_fr_seat_results.py`, logic in `src/fr_seat_results.py`): 21,564 candidate rows and 3,377 seat-round rows. Only the candidate's name, nuance, votes and outcome are kept; the sex column is not. Licence Ouverte / Open Licence.
- **Boundaries**: none committed. The only open circonscription file (data.gouv.fr 666b1890…, "Contours géographiques des circonscriptions législatives", Licence Ouverte 2.0) is under `/resources`, disallowed to robots; the INSEE's simplified file is a `.zip`, which www.insee.fr's robots.txt disallows; the Ministry's results site answers 403. `tools/fetch_boundaries.py --fr --fr-file <p10.geojson>` makes `data/geo/fr-circ.geojson` (1.3 MB, 559 seats, 300 m topology-aware simplification) from a copy a person downloads in a browser; until then the index says the map is not drawn and why, and everything else works. The file would have no shape for the 11 seats of the French abroad nor for New Caledonia (2), French Polynesia (3), Wallis and Futuna and Saint-Martin/Saint-Barthélemy. The seats are the 2010 redistricting's, used at every election from 2012 to 2024.
- **Who sits now**: `fr_members` (current = 1) joined by department name and number; about 67 seats' sitting deputy is not the 2024 winner (substitutes of ministers, by-elections), and the pages say so. By-elections are not in the Ministry's general-election results and are not shown.
- **When**: each year is read once by the France weekly; after that the step only re-stamps `fr_seat_events` (Data health watches it; the results tables are EXEMPT). `jobs/deploy-tracker.sh` reads them `--if-empty`. A new general election needs its resources added to `src/fr_seat_results.py`.
- **Nuances and blocs**: `src/fr_parties.py`. Nuances are the Ministry's for each election (FN and REM in 2017, NUP in 2022, UG and UXD in 2024), never relabelled; the seat page's chart groups them into six blocs, our grouping, not the Ministry's.

## The 14th legislature's speeches, from its sitting pages (10 December 2026)

The open-data comptes rendus (/dyn/opendata/CRSANR5L..) start with the 15th;
the 14th's (2012-2017) answer 404. Every sitting of the 14th has its compte
rendu intégral as a page, www.assemblee-nationale.fr/14/cri/<session>/<page>.asp,
listed by its session's index (17 sessions, ordinary and extraordinary).
`tools/fr_chamber.py --only speeches --term 14` reads them through
`src/fr_cri14.py`, which handles both layouts (2012-2016 iso-8859-1, 2016-17
XHTML). The rules are the later legislatures':

- consecutive paragraphs by one speaker are one speech;
- the chair's turns and stage directions are left out;
- the debate is the level-1 point, or "Questions au Gouvernement: <question>";
- a deputy's fiche number is their acteur id (PA<n>).

Stored like any speech, with doc ids `CRI14-<session>-<page>`, the page as
the url, and each sitting read once. The site's robots.txt Crawl-delay of
30 s is honoured, so the roughly 1,800 sittings take several nightly runs of
the history backfill (fr speeches, period leg-14). A live check read three
sittings of 1-2 October 2012: 1,418 speeches, 2 on our ground.

**Sittings where only the chair spoke (10 December 2026).** Five of the
14th's sittings have no member's speech:
- the opening of the 2013-14, 2014-15 and 2015-16 sessions;
- the close of the July 2016 extraordinary session;
- 6 December 2016, adjourned when a new government was named.

The parser leaves the chair out, so they read as empty. They were recorded
as gaps, which kept leg-14 from ever showing as done. Such a page is now read
with no speech to keep. A page with neither a member's speech nor the chair
is still a gap.
