# Italy's regional councils (IT3): scope and first build

28 October 2026: Lazio and Toscana are built too (section "Lazio and
Toscana" below), so six councils are read.

10 December 2026: Abruzzo is built too (section "Abruzzo" below): its bills
from the council's bill app, which answers the UK, and its forward agenda
through the Italian in-country route (docs/geo-routes.md), so seven
councils are read. Later the same day: Sardegna too (section "Sardegna"
below), whose real site answers the UK; and on 11 December Piemonte's bills
(section "Piemonte"), so nine, and Puglia, Basilicata, Friuli Venezia
Giulia, Emilia-Romagna and Valle d'Aosta (sections below), so fourteen.

12 October 2026, branch `regions-it`. Live-probed from the laptop (UK) with
`src/http.py`'s user agent (`CitizenGO-ParlMonitor/1.0 (contact:
cjoyce@citizengo.net)`), unreachable hosts retried from the Mac Mini (also
UK). Probes were a handful of requests per council; nothing was solved,
spoofed or forced. Raw replies of the collector's reads are archived under
`data/raw/` by the client.

## In one paragraph

Twenty regional councils (consigli regionali; five with special statute) plus
the two provincial councils of Trento and Bolzano, which hold most of
Trentino-Alto Adige's legislative power. No shared platform publishes their
bills: each council runs its own site, and only a few publish open data.
**Four are read now**: Lombardia (the council's own open data on
dati.lombardia.it, every act of the legislature with its stage dates),
Campania and Marche (clean HTML lists of the legislature's bills) and the
Provincia autonoma di Trento (open-data XML of bills, motions, orders of the
day and petitions). Together they hold 958 acts of the current legislatures;
22 are on our ground under taxonomy-it, among them five regional
assisted-dying bills (the "Liberi Subito" text, tabled in Lombardia, Campania
twice, Marche and Trento), a Lombardia bill on fertility preservation and
gamete freezing, two Marche bills reforming the consultori familiari, two
gender and sexuality education bills, and Trento's "culle per la vita"
motion. Sixteen councils are not read: six did not answer from the UK at all
(very likely geo-blocking), two refuse every agent in robots.txt or behind a
disallowed API, one serves an Akamai refusal, one a self-signed certificate,
and the rest publish only search forms or pages this pass did not reduce to a
list. No council publishes per-member votes in a form we read.

## Shared platforms and aggregators

| What | Finding |
|---|---|
| **dati.gov.it** (the national CKAN catalogue, harvesting every regional portal) | The way in. It found Lombardia's "CRL - ..." datasets (bills, laws, members, groups), Trento's council XML (bills, motions, orders of the day, petitions, questions), Calabria's members and organs CSVs, the Marche laws catalogue and Piemonte's Arianna laws. Campania's council has motions and questions 2003 to 2017 only (last modified 2024). Trap: the "Regione Toscana / Mozioni - Anno 2013-2024" and "Interrogazioni" datasets are the **Comune di Firenze**'s city council (data.comune.fi.it), not the regional council. |
| **Conferenza dei Presidenti delle Assemblee legislative** (parlamentiregionali.it) | WordPress news site (robots allows; `/feed/`), a page of regional electoral laws, no database of bills or motions. Not a source for acts. |
| **Normattiva** (normattiva.it, dati.normattiva.it) | State legislation. Regional laws are in each council's own database (Lombardia's "CRL - Leggi Regionali" dataset, Emilia-Romagna's Demetra, Piemonte's Arianna, Trento's own XML). Laws are the end of a bill's road, so Phase 1 reads bills, not laws. Note: Trento's provincial-law XML sits under `/normattiva/`, which its robots.txt disallows; it is not read. |
| **Video and session platforms** | Emilia-Romagna uses concilium.tv (assemblea-emr.concilium.tv); Lazio and Puglia use digital4democracy's "seduteonline". Video and live streams only; no act data. |
| **Senate / Camera** | No regional data. The Camera's annual "Rapporto sulla legislazione" covers regional laws in aggregate, not a feed. |

## Council by council

Population in millions (ISTAT, rounded). "UK" is reachability on 12 October
2026 from the laptop, and from the Mini where the laptop failed. Ranked by
CitizenGO relevance (size, and recorded activity on our ground: assisted
dying, consultori and abortion, gender and sex education, family policy)
and then by source quality.

| # | Council | Pop. | Source(s) | Format | robots.txt | UK | Status |
|---|---|---|---|---|---|---|---|
| 1 | **Lombardia** | 10.0 | dati.lombardia.it "CRL - Elenco PDL" (8muw-8v6p), Socrata SODA; also members, groups, laws | JSON API | Crawl-delay 1; API paths allowed | yes | **BUILT** |
| 2 | **Lazio** | 5.7 | atticrl.regione.lazio.it ("Atti consiliari", linked from the council's menu), public JSON API | JSON API | atticrl disallows only account, logs, users, management and api-docs paths | yes | **BUILT 28 October 2026** (below) |
| 3 | **Campania** | 5.6 | cr.campania.it/leggi-progetti/proposte (Drupal view, newest first, 10 a page); RSS is news only | HTML | allows | yes | **BUILT** (no status in the list) |
| 4 | Sicilia (ARS) | 4.8 | dati.ars.sicilia.it/home/cerca/221.jsp "Disegni di Legge" search | HTML form, session | not obeyed since 7 December 2026 | yes | Not built: on 11 December 2026 the search page itself said its databases were not available ("Riprovare fra qualche minuto") and answered no results, at three tries in ten minutes and again four hours later ("Il server è stato fermato" from `/icaro/`: the database behind the search is stopped, for everyone). Try again; the Aula sitting pages on www.ars.sicilia.it are read as an agenda |
| 5 | Veneto | 4.85 | consiglioveneto.it | | robots.txt itself refused | **403 Access Denied** (Akamai), laptop and Mini | Blocked: a bot refusal is never worked around |
| 6 | **Emilia-Romagna** | 4.45 | demetra.regione.emilia-romagna.it/al/, the council's database: bills and resolutions twenty a page | HTML | none served (a web page) | yes | **BUILT** 11 December 2026 |
| 7 | **Piemonte** | 4.25 | arianna.cr.piemonte.it, the council's database of laws and bills (linked from cr.piemonte.it): bills of the legislature by year, 50 a page | HTML | Arianna disallows `/allegati/`, `/dwd/` and a few style files; the bill lists are allowed | yes, with connections well apart (11 December 2026); www.cr.piemonte.it mostly does not answer | **BUILT 11 December 2026**, bills only (below) |
| 8 | **Puglia** | 3.9 | giac.consiglio.puglia.it, the council's acts system: bills and motions fifteen a page, convocations | HTML | not obeyed since 7 December 2026 | yes | **BUILT** 11 December 2026 |
| 9 | **Toscana** | 3.65 | iterlegis.consiglio.regione.toscana.it ("Iter legis", linked from the council's "Leggi atti documenti"), public JSON API | JSON API | iterlegis disallows only account, audits, logs, users, management and api-docs paths; the council site has none (404) | yes | **BUILT 28 October 2026** (below). High relevance: Toscana's 2025 regional assisted-dying law (l.r. 16/2025, legislature XI, before this reader's window) |
| 10 | Calabria | 1.84 | consiglioregionale.calabria.it/portale/BancheDati/PL (bill search forms), OpenData CSVs (members, organs) | HTML forms, CSV | allows these paths | yes | Not built: forms; feasible later (members CSV now) |
| 11 | **Sardegna** | 1.57 | www.consregsardegna.it (consiglio.regione.sardegna.it is an old name with a certificate for another host): WordPress, its public REST API `/wp-json/wp/v2/posts` by category | JSON API | disallows only `/wp-admin/` | yes (10 December 2026) | **BUILT 10 December 2026** (below) |
| 12 | Liguria | 1.5 | the council's pages inside regione.liguria.it (Joomla), atom/rss of the council's home page | HTML, feed of news | no robots.txt (404) | yes | Not built: the feed is news; the acts pages were not reduced to a list |
| 13 | **Marche** | 1.48 | consiglio.marche.it iter degli atti, PdL index of the XII legislature (10 a page, with "Esito") | HTML (Latin-1) | no robots.txt (404) | yes | **BUILT** |
| 14 | **Abruzzo** | 1.27 | iter.crabruzzo.it/crabiterfo ("Progetti di legge", linked from the council's site): "Ricerca per Legislatura - Anno", asked by GET per half-year, 25 a page | HTML (Struts) | none (404) | the bill app yes; consiglio.regione.abruzzo.it only through the Italian route (10 December 2026) | **BUILT 10 December 2026** (below) |
| 15 | **Friuli Venezia Giulia** | 1.19 | consiglio.regione.fvg.it/pagineinterne/Portale: bills, motions, convocations | ASP.NET forms | not obeyed since 7 December 2026 | yes | **BUILT** 11 December 2026 |
| 16a | **Provincia autonoma di Trento** | 0.54 | consiglio.provincia.tn.it/open_data/{DDL,MOZ,ODG,PET,INR}_opendata.xml | XML, rebuilt nightly | disallows `/opendata/` (not `/open_data/`) and `/normattiva/` | yes | **BUILT** (DDL, MOZ, ODG, PET; questions not read) |
| 16b | Provincia autonoma di Bolzano (Südtiroler Landtag) | 0.53 | consiglio-bz.org | JavaScript app | allows | yes | Not built: nothing without running its JavaScript; German first |
| 16c | Trentino-Alto Adige (regional council) | 1.08 | consiglio.regione.taa.it | HTML | disallows `/api/` | yes | Not built: few powers (the provinces legislate on our ground) |
| 17 | Umbria | 0.85 | alumbria.it | | | timed out, laptop and Mini | Unreachable |
| 18 | **Basilicata** | 0.53 | atticonsiglio.consiglio.basilicata.it, the council's acts database: bills, motions, convocations | ASP.NET form | not obeyed since 7 December 2026 | yes | **BUILT** 11 December 2026 |
| 19 | Molise | 0.29 | consiglio.regione.molise.it | | | self-signed certificate | Not read: TLS verification is never switched off |
| 20 | Valle d'Aosta | 0.12 | `wdd.consiglio.vda.it/consiglio/ilaweb20.nsf/`, the acts database on another host | XPages form (HTML) | not obeyed since 7 December 2026 | yes | BUILT 11 December 2026, see the section below. consiglio.vda.it itself still times out everywhere |

Votes: none of the four built sources carries a roll call. Lombardia links
each Aula vote's PDF verbale (`link_testo_votazione_aula`, e.g.
`PDL_127_verbale_votazione_22092026.pdf`), which may name how each member
voted: a later phase (PDF) if Chris wants it. Members: Lombardia
("CRL - Consiglieri e Assessori", "Composizione dei Gruppi") and Calabria
publish members as open data; not read in Phase 1.

## As built (Phase 1)

- `tools/it_regions.py`: one collector, four readers, about twenty requests a
  week. Lombardia: one SODA query for the XII legislature's Pdl, Plp, Pda and
  Inp (254 acts), re-read whole. Trento: the four XML files, re-read whole
  (563 acts; keyed on the council's document id, as motions appear before
  they are numbered, and 10 of them have no title yet). Campania: list pages
  until the legislature changes (69). Marche: index pages until a short one
  (72; statutory bills marked `PDLS`, the law parsed from "Legge n. 6 del
  22/06/2026"). `--reclassify`, `--dry-run`, `--region`, a time budget, gaps
  in the `gaps` table and exit 3, as the national collector.
- `it_reg_acts` in `src/it_store.py` (one table, key
  `<region>/<legislature>/<council id>`: `lom/XII/pdl-212`,
  `tn/XVII/at3009929`, `cam/XII/36089`, `mar/XII/pdl-72`). Lombardia dates
  every stage, so its `status_date` is the source's; the others print only
  the current status, so a run that sees a change stamps the day it saw it
  (`status_seen` = 1), and a first sighting is never a change.
- Classification: `config/taxonomy-it.yaml` for `it` on the title (plus
  Trento's subject heading and Campania's categories), and
  `config/watchlist-it.yaml`'s new `regional:` section by act key. Nothing
  hand-classified; no taxonomy file edited.
- **The edition**: `src/editions/it.py` adds a "Regional councils" section
  (`post_render`) before the Watchlist, one sub-heading per council, with the
  usual item lines (key, date, areas, tier; title; who presented it, the
  committee, the status in the council's own words; source link), through
  the edition's noise filters. New = presented in the window; a stage move =
  an older act whose status changed in the window ("status changed on" for
  Lombardia, "status change seen by the weekly run of" elsewhere). National
  counts, the lead and the DM summary stay national; the DM links the full
  edition. The Coverage section names the four councils and points here.
- **Schedule**: a step in `jobs/it-weekly.sh` after `it_rollcalls.py`,
  before the edition (5-minute budget via `tools/collector_budget.sh`; the
  national collector's budget now leaves those 5 minutes). Its failure is a
  `[gap]` line, never the run's. `IT_RECLASSIFY=true` reclassifies regional
  acts too. **No new Mini job and nothing to install**: the runner picks it
  up on its next `git pull`.
- Coverage: `tools/coverage.py` watches `it_reg_acts.last_seen` (7 days plus
  4: the table is re-stamped every run, recess included).
- Tests: `tests/test_it_regions.py` (28 tests, fixtures under
  `tests/fixtures/it_regions/`, no network).

Measured on 12 October 2026, first full run into a scratch store: 958 acts,
22 on our ground (Lombardia 4 of 254, Campania 2 of 69, Marche 4 of 72,
Trento 12 of 563), about 40 seconds.

## Lazio and Toscana (built 28 October 2026)

Chris, 28 October 2026 (the decision `next-councils-order` in
config/decisions-it.yaml): "Lazio, then Toscana". Probed from Chris's laptop
the same day (38 requests through `GuardedClient`, our UA; the cloud
container cannot reach either host). The raw probe pages were trimmed into
`tests/fixtures/it_regions/lazio_*.json` and `toscana_*.json`.

Neither council's own site lists its bills: both link out to a JHipster app
with a public JSON API. No search form, POST or postback is involved.

- **Lazio, `laz`** (atticrl.regione.lazio.it). `GET /api/public/legislaturas/incorso`
  gives the legislature in course (XII is id 5). Then, for each of
  `propostedilegge` (proposte di legge, tipoAtto 1, and di deliberazione
  consiliare, tipoAtto 2), `mozionis`, `risoluzionis`, `odgs` and `odg-grs`
  (ordini del giorno collegati to a bill), its `/count` and the pages
  (`legislaturaId.in=5&page=N&size=100&sort=id,desc`) until the count is
  read. Size 100 is honoured. XII on 28 October 2026: 304 PL, 66 PDC, 407
  mozioni, 3 risoluzioni, 11 ordini del giorno, 367 collegati: about 1,160
  acts in about 21 requests. Keys `laz/XII/pl-304`, `pdc-66`, `moz-407`,
  `ris-3`, `odg-11`, `odggr-367`. Status: the council's "In corso" /
  "Concluso" with the outcome (`approvata`, `ritirata`) and the law
  (`l.r. 18/2026`); dated by the outcome, withdrawal, approval or law date,
  so a conclusion is a stage move on the source's own date. The API has no
  committee stages. A record whose `statoAtto` is not PUBBLICATO is dropped
  (the app shows only those). There is no per-act page: the link is the act's
  PDF where it has one, else the app's list for its kind.
- **Toscana, `tos`** (iterlegis.consiglio.regione.toscana.it).
  `GET /api/public/attos?page=N&size=100&sort=id,desc&type=T&legislaturaSearch=12`
  for each of PDL, PDLS, PDLP, MOZIONE, PDRIS, ODG and PDD, until a short
  page. XII on 28 October 2026: 55 PDL, 1 PDLS, 1 PDLP, 246 mozioni, 24
  proposte di risoluzione, 761 ordini del giorno (numbering restarts each
  legislature) and 121 proposte di deliberazione: about 1,210 acts in about
  17 requests of up to 1 MB each. Keys `tos/XII/pdl-55`, `mozione-243`,
  `pdris-23`, `odg-774`. The current state (`statoCorrente`: Presentato,
  Commissione, Aula, Approvato, Respinto, Ritirato, Decaduto, Inammissibile)
  is dated by the source. The label comes from the title's own head
  ("Mozione n. 243 - ...", stripped from the title). Link:
  `https://iterlegis.consiglio.regione.toscana.it/#/atto/<id>` (the app's
  public `atto-view` state; AngularJS 1.5, so `#/`, not `#!/`). On 28
  October the app itself rendered a blank page for an anonymous visitor
  (its `/api/account` answered 500), the home page too, so the link may show
  nothing until the council fixes it.
- **Personal data (Toscana).** Iter legis serves each proponent's email,
  phone, PEC, address and codice fiscale, and staff accounts in the state
  history. None is stored or archived: the reader fetches with
  `archive=False` and archives `tos_slim()`'s copy (names, role, group,
  states and dates). `tests/test_it_regions.py` checks it.
- Not read yet: Lazio's interpellanze, interrogazioni and nomine (in the
  app's bundle, not probed). Toscana's written answers (`RISPOSTA_SCRITTA`),
  `PDR`, the act documents (`/api/public/documenti/...`) and the sittings
  (`/api/public/sedute`). Neither API carries a roll call.
- A term the new titles suggest (APPLIED 6 November 2026, Chris: "Yes"):
  Toscana's mozione 243 'Istituzione della "Culla per la Vita"' does not
  match, because area 1 tier 2 has only the plural "culle per la vita". The
  singular "culla per la vita" would catch it.

## Abruzzo (built 10 December 2026)

The council's site (`www.consiglio.regione.abruzzo.it`) does not answer UK
addresses; `tools/geo_probe.py` found it behind a country-only block, so it
is routed through an Italian exit (`config/geo_routes.yaml`; no challenge,
CAPTCHA or login on any page read through it). Its bill app is another
host, `iter.crabruzzo.it/crabiterfo`, which answers the UK directly over
HTTPS (the site links it over plain HTTP; the reader asks HTTPS only).

- **Bills** (`tools/it_regions.py`, region `abr`): the app's "Ricerca per
  Legislatura - Anno" is an HTML form, but it answers a GET with the same
  fields (legislature 12 = XII, year, half-year), so each half-year of the
  legislature since its start (27 March 2024) is one request, 25 bills a
  page. The next page is kept in the server's session (`continuaRicerca.do`),
  so `main()` keeps cookies for the run (nothing between runs). Each row is
  the number, the title and the proponents; the label is the council's own
  citation, "Progetto di legge n. 173/2026". The detail page
  (`mostraDettaglio.do?idAtto=N`) of the newest 15 bills dates them
  ("numero: 144 del 09/07/26") and names the committee in charge ("Merito");
  an older bill keeps the date and committee stored when it was new
  (`store_act` keeps a stored `presented` and `committee` when a read has
  none). No status: the detail page lists committee steps only, so no stage
  moves are reported. Key `abr/XII/pdl-<number>`.
- **Forward agenda** (`src/regional_agendas/it.py`, region `abr`): the
  convened Council sittings and each convocation PDF (above).
- Live read of 10 December 2026 (from the laptop, no store written): 179
  bills of the XII legislature (numbers 1 to 180) over six half-years,
  ten list pages and 15 detail pages, newest presented 30 November 2026;
  six on our ground under taxonomy-it: the regional assisted-dying bill
  (PdL 107/2025, "suicidio medicalmente assistito"), two bills reorganising
  the abortion service (96/2025, 111/2026), one on advance treatment
  directives (81/2025, law 219/2017) and two gender and anti-discrimination
  bills (40/2024, 63/2025). The first half-year's search also listed XI's
  last ten bills (389 to 398, February 2024); `abr_this_legislature` drops
  them.
- Committees: no dated agenda found.

## Piemonte (built 11 December 2026, bills only)

- **Source**: Arianna, `arianna.cr.piemonte.it`.
  `/iterlegfo/indiceCronoProgetti.do?numLegislatura=12` links the bill lists
  of each year (`elencoProgetti.do`, fifty bills a page); each bill has its
  number, kind (progetto or disegno), date, title, present stage
  ("Presentato", "Assegnato in Commissione", "Licenziato in Commissione",
  "Approvato dall'Aula", "Fine anomala per ritiro"...) and, where it became
  one, the law. Seven requests. The stage has no date, so a move is dated
  the day a run first sees it. The link is the bill's own "Iter" page,
  which adds the committee; it is not read.
- **The network is the trouble, not a refusal.** Both hosts (CSI Piemonte's)
  simply leave some connections unanswered, more of them when requests come
  close together: no page, no challenge, no status. Eight seconds apart the
  lists all answered. A page that never answers costs only the older pages:
  they are read newest first. The Italian route does worse (the connection
  is dropped), so it is not used.
- **Not read**: the sittings (`www.cr.piemonte.it/cms/prossime-sedute`, a
  list of dates with a PDF of each convocation, server-rendered and allowed)
  because that host answered five requests on 10 December and almost none
  after; and motions, which live in its script-driven document search
  (`/indattiwebfo/`), which never answered. Worth another look from the Mini.
- Live read of 11 December 2026 (laptop, no store written, 58 seconds): 185
  bills, 54 of them laws by now, newest of 1 December 2026. On our ground
  under taxonomy-it: PdL 113 (assisted dying, withdrawn), two on gambling,
  two on economic violence against women, one on pensions for newborns.
  **PdL 176** of 22 September 2026, the popular initiative on assisted
  dying now in committee, names only the two Constitutional Court rulings
  (242/2019 and 135/2024), so no term matches its title.

## Sardegna (built 10 December 2026)

Listed as unreachable, then blocked, until 10 December 2026 because the
probes asked `consiglio.regione.sardegna.it`. The council's site is
`www.consregsardegna.it`, which answers the UK directly. It sends its
certificate without the intermediate (GlobalSign GCC R46 AlphaSSL CA 2025);
GlobalSign's own file is in `config/tls/`, so verification stays on.

- **Bills, motions, orders of the day** (`tools/it_regions.py`, region
  `sar`): the site is WordPress and its public REST API gives the XVII
  legislature's acts by category, 100 a page, six pages (about 3 MB, 25
  seconds): bills (category 1253), statutory bills (1254), popular
  initiatives (1255), proposals to Parliament (1256), motions (1271),
  orders of the day the council approved (1267) and committee resolutions
  (1266). Questions (599) and petitions (which name petitioners by their
  initials) are not read. Key `sar/XVII/<kind>-<number>` (a disegno and a
  proposta di legge share one run of numbers, so both are `pdl-`).
  `presented` is the day the council published the act, which its list
  orders by; the 'iter' on a bill's page gives the committee, the chamber's
  approval and the law it became, and a motion's heading its outcome, each
  dated, so a stage move is the council's own date.
- **Forward agenda** (`src/regional_agendas/it.py`, region `sar`): the
  Assembly's convocations with the order of business, and the committees'
  weekly convocations. A notice that adds to, moves or cancels a sitting is
  applied to the sitting it names, oldest first.
- Live read of 10 December 2026 (from the laptop, no store written): 531
  acts (209 proposte and 38 disegni di legge, 15 statutory, national or
  popular bills, 142 motions, 115 orders of the day, 12 resolutions), 91
  of the bills laws by now; ten on our ground, among them the assisted-dying
  law (PdL 59, l.r. 26/2025), a bill supporting abortion services (PdL 110)
  and one on "educazione affettiva" (PdL 223, in committee). The agenda: 7
  committee sittings, 17 items, to 17 December; no Assembly sitting was
  convened ahead.
- Six posts of late 2024 and early 2025 carry a script from an unrelated
  domain that the council did not write (the site was tampered with at some
  point). The reader strips scripts and runs nothing; open those pages in a
  browser with care.

## Terms the regional titles suggest (APPLIED 12 October 2026, taxonomy-it v0.3)

Chris, 12 October 2026: "Add the Mexico and Italy keyword terms too", and
for gambling "gioco d'azzardo, tier 2 under marriage and family". Applied in
`docs/keyword-taxonomy-it.md` (v0.3) and regenerated; measured on the local
store and on the 958 acts of the 12 October regional archive:

- `educazione relazionale` added at area 6 tier 1 (`educazione
  all'affettività` and `educazione affettiva` were already terms). Trento's
  tn/XVII/at3008268 now matches (it had no area before); nothing else moved.
- `consultorio` (singular) added at area 1 tier 2, vetoed for legal, tax,
  veterinary and labour advice offices: Trento tn/XVII/at1942291 (more
  consultorio services) now matches.
- `gioco d'azzardo` (with `giochi d'azzardo`, TESEO's `giochi d' azzardo`,
  `ludopatia`, `ludopatie`, `azzardopatia`) added at area 9 tier 2, triage
  decides: Marche pdl-68 and Trento at1942284 now match, with 9 national
  bills and 2 Swiss Italian titles.
- No false positives in any of the 15 new matches. The stored `it_reg_acts`
  rows pick the new terms up on the next weekly (every council's list is
  re-read and classified as it is stored), or at once with
  `python3 tools/it_regions.py --reclassify` on the store that holds them;
  the laptop store has no regional rows yet. The 9 national bills need one
  weekly run with `IT_RECLASSIFY=true` (it reclassifies bills, divisions and
  regional acts together).

## Shared files touched

- `src/db.py`: `it_reg_acts` added to `db.TABLES` (one line).
- `tools/coverage.py`: one FEEDS line.
- `src/it_store.py`: the new table, and `watchlist()` reads the `regional`
  section as well as `bills` (Italy's own module).
- `src/editions/it.py`, `jobs/it-weekly.sh`, `config/watchlist-it.yaml`
  (an empty `regional:` section), `docs/italy-scope.md`,
  `docs/country-parity-handover.md`, `docs/mac-mini.md` (one table row).

## Waiting on Chris

## Puglia (built 11 December 2026)

- **Source**: GIAC, `giac.consiglio.puglia.it`, the council's own acts
  system (linked from www.consiglio.puglia.it, whose `Disallow: /` is what
  left it unread until the robots.txt switch of 7 December). Server-rendered
  HTML; a blank `www.consiglio.puglia.it` request answers, the bare host
  times out, GIAC answers at once.
- **Bills and motions**: `/web/progetti-legge` and `/web/mozioni`, fifteen
  acts a page. No list says an act's stage, but each takes `?stato=` (1 In
  itinere, 2 Esaminabile, 3 Concluso), so each is walked three times. A
  "Concluso" act does not say how it ended; only its own page
  (`/web/timeline/N`) does. Those pages also hold the date, so the newest
  fifteen bills' are read; older acts are stored undated. Long titles are
  cut at about 200 characters in the list.
- **Agenda**: `/web/odg` (Assembly) and `/web/comm/odg` (committees), then
  `/doc/N` of each sitting still to come: time, place and every act down
  for it. A hearing's subject is only in the PDF, so it is listed as a
  hearing. Puglia publishes no separate "ordini del giorno" acts (that list
  is empty).
- Live reads of 11 December 2026 (laptop, nothing stored): 319 bills and 123
  motions, newest of 10 December; 7 committee sittings on 14 December, 22
  items (all the 2027 budget).

## Basilicata (built 11 December 2026)

- **Source**: `atticonsiglio.consiglio.basilicata.it`, the acts database the
  council's site links to. (The site itself is a JavaScript shell over
  `/consiglio-api`, which holds its pages and news, no acts.) https answers
  the UK; plain http times out.
- **Bills and motions**: one ASP.NET form. Pressing a type's link with
  "Tutti" results answers the whole legislature at once: number, day
  received, title, stage. The read checks each count against the one the
  form prints. "C.C.P." is a standing committee; "FINE ATTO" says an act is
  over, not how (an opened act says so; it is not stored, since only the
  newest are opened). Titles are cut at about 100 characters: the ten
  newest of each type are opened for the whole one, which later runs keep
  (`keep_full_title`). An older act is judged on its cut title, so a late
  keyword in it is missed. An act has no address, so the link is the
  database's.
- **Agenda**: the Assembly's convocations
  (`?uff=segreteria&tipo=CON&leg=XII`), each one still to come opened for
  its hour and place. The order of the day is an attached PDF, not read;
  committees' convocations are not in the database.
- Live reads of 11 December 2026 (laptop, nothing stored): 182 bills, 99
  government bills and 158 motions, newest of 3 December; no sitting
  convened ahead (the last was 1 December).

## Friuli Venezia Giulia (built 11 December 2026)

- **Source**: `www.consiglio.regione.fvg.it/pagineinterne/Portale/`, which
  answers the UK. (The old `IterLeggiRicerca.aspx` address under `/cms/` is
  a 404; `/cms/leggi/iter.html` leads to the new one.)
- **Bills**: one press of the search answers the legislature, whole titles
  included; the read checks its rows against the count the page prints. A
  list does not say a bill's stage, but the search takes one, so each of
  eighteen stages is asked for. Dates, committees and own addresses are on
  a bill's own page only: the eight newest are opened. Bills for the
  national Parliament have numbers of their own (`fvg/XIII/pln-N`).
- **Motions**: the same kind of search, one per outcome, dated, with titles
  cut at about 100 characters and no address of their own. Orders of the
  day (942) are not read: nearly all hang on a bill.
- **Agenda**: the Assembly's sittings a year at a time (the form wants its
  own session cookie back) and the committees' page, each with its order
  of the day's PDF. Without pypdf a sitting is listed with no business.
- Live reads of 11 December 2026 (laptop, nothing stored): 123 bills and
  245 motions, the counts the council prints, newest of 10 December; one
  committee sitting ahead.

## Valle d'Aosta (built 11 December 2026)

- **Source**: `wdd.consiglio.vda.it/consiglio/ilaweb20.nsf/`, the
  council's own acts database ("Iter leggi ed atti"). `consiglio.vda.it`
  times out from the UK and through the Italian exits; this host answers
  both, without a check of any kind. Found through Common Crawl's index
  of the domain.
- **Acts**: `Atti.xsp` takes its filter in the address (legislature XVII,
  kind, all stages). "Mostra tutti" is pressed once per list to have every
  row, in one browser-like session. Each row has the whole title, proposer,
  date, last sitting and stage. The read checks its count against "Trovati
  N atti". The eight newest bills are opened for their own address and, once
  law, the law's number.
- **A motion's number** is only on its own page, so motions are keyed on
  their day and subject (`moz-20261016-8a0298`); should the council reword
  a subject, the motion would appear twice.
- **Agenda**: `Convocazioni.xsp`, a month at a time, and each meeting's
  order of the day. A sitting of several days prints one order of the day:
  it is listed on the first, the later days bare. Committees are not read.
- **Not read**: questions and interpellations (about 650 this
  legislature), orders of the day, sittings' votes.
- Live read of 11 December 2026 (laptop, nothing stored): 105 acts (36
  bills, 56 motions, 13 resolutions), newest of 27 November; 1 on our
  ground, the 2025 resolution on affective education, rejected. Agenda:
  the Council of 14 to 17 December.

## Emilia-Romagna (built 11 December 2026)

- **Source**: Demetra, `demetra.regione.emilia-romagna.it/al/`, the
  council's database of acts, which answers the UK. Its "oggetti
  assembleari" search is the current one: the separate bill and "atti di
  indirizzo" searches ran a month behind it on 11 December.
- **Bills and resolutions**: the search narrowed to the five types read,
  twenty a page, in one browser-like session (the next page is asked for
  by "next", so the session cookie goes back with each request). Each row
  has the full title, signatories, date, committee and whether it is open,
  or closed with a "positive" or "negative" outcome. A Giunta bill prints no date:
  the day it was entered is used. Numbers are the council's running
  "oggetto" numbers. The read checks its count against the one printed.
- **Not read**: orders of the day (277, nearly all on a bill), questions,
  the vote. The law a bill became is on the act's own page, read for the
  twelve newest adopted bills.
- Live read of 11 December 2026 (laptop, nothing stored): 551 acts (75
  bills, 476 resolutions), newest of 9 December, 29 on our ground. Bill
  2663 on assisted suicide was passed on 23 July 2026 and is regional law
  10 of 28 July.

1. **Order for the next councils.** Feasible with more work: Lazio and
   Toscana (HTML, find the list), Calabria (search form), the Aula
   agendas of Sicilia, Marche and Calabria (a regional week ahead). Each is a
   reader in `tools/it_regions.py`.
2. **The blocked** (Veneto's Akamai refusal; Molise's certificate; Puglia,
   Basilicata and Lombardia's agenda, once on this list for robots.txt, are
   read since 11 December) and **the unreachable four**
   (Piemonte's main site, Umbria: no answer from UK
   addresses): ask the councils' open-data offices, or accept the gap. A
   runner on an Italian address would probably reach the unreachable five;
   that is a new service, so only on your say-so. (10 December 2026: the
   free Italian Tor route, docs/geo-routes.md, reaches Abruzzo, now read;
   Sardegna answers the UK at its real address, now read.)
3. **Lombardia's vote PDFs** as a later phase (per-member votes, if the
   verbale prints them).
4. ~~The proposed terms~~: applied 12 October 2026 (taxonomy-it v0.3, above);
   nothing left proposed after the 13 October round.
5. **Regional watchlist entries**: add acts by key under `regional:` in
   `config/watchlist-it.yaml` (e.g. the Liberi Subito bills, if they should
   lead even when nothing changes).

## Forward agenda (regional_agenda, 16 October 2026)

`src/regional_agendas/it.py`, read by `tools/regional_agenda.py it` into
`regional_agenda` (not wired into a job yet). Probed live from the laptop on
16 October 2026 with the identified UA, a handful of requests per host,
robots.txt asked for every request. Codes follow `tools/it_regions.py`
(lom, cam, mar, tn) and the same three-letter pattern for the rest.

| Code | Council | Route | Format | Reaches | robots.txt | First run (16 Oct) |
|---|---|---|---|---|---|---|
| laz | Lazio | home page agenda box (`/`, next week's committee meetings), each committee's `?vw=homeCommissioni&cid=N` page with its next sittings and the numbered 'ordine del giorno' | HTML (Windows-1252) | about a week | allowed; the Aula's agendas (`?vw=elencolavoriaula`, `/binary/.../tbl_lavori_aula_odg2/`) are disallowed and not read | 9 meetings, 11 items to 22 Oct, 5 booked slots |
| cam | Campania | `/atti-e-documenti/DG-attivita/ordine-del-giorno-prossime-sedute` (convened sittings), the convocation PDF from `/crccmsintegrationservices/rest/services/documentale/prendiDocumento?id=N` | HTML + PDF (pypdf) | as convened (11 November on 16 October) | allowed; Crawl-delay 10 honoured (THROTTLES 10 s) | 1 sitting, 2 items |
| sic | Sicilia (ARS) | `/agenda/lavori-aula` and `/agenda/sedute-commissioni` (the dates with events are in the page's Drupal settings), then `/agenda/aula/YYYYMMDD` and `/agenda/commissione/YYYYMMDD` (JSON with an HTML fragment, what the calendar loads) | HTML + JSON | the published calendar (to 21 October); orders of the day are 'foglio notizie' PDFs, not read | no robots.txt (404): allowed. The bills search `/icaro/` on dati.ars.sicilia.it stays disallowed | 1 meeting (a cancelled one dropped), booked slot |
| emr | Emilia-Romagna | `www.assemblea.emr.it/agenda/ics_view` | iCalendar (Plone) | as published (about a week) | allowed (only search paths disallowed) | 3 events to 22 Oct |
| tos | Toscana | `/aula/prox-sedute.aspx` (the programmed sittings, to January 2027) and `/default.aspx?nome=odg_seduta` (the next sitting's full order of the day, one table per section) | HTML | 3 months of sittings; the order of the day for the next one | no robots.txt (404) | 94 items to 1 Dec, 7 on our ground (niqab ban motion, parental leave, CPR), 6 booked slots |
| mar | Marche | `/attivita/assemblea/sedute/index.php`, the convened sitting's `odg.php?convocazione=N` | HTML (Windows-1252) | the next sitting | no robots.txt (404) | 1 sitting, 42 items |
| tn | Trento | `/attivita/convocazioni/Pages/Convocazioni-per-data.aspx` | HTML (SharePoint) | two weeks | allowed (`/opendata/`, `/normattiva/` disallowed, not used) | 8 convocations, booked slots (the order of the day is loaded by script) |
| cal | Calabria | home page links to each committee's next sitting, `/portale/Istituzione/Commissioni/VisualizzaOdG?Comm=...&DataSeduta=...` | HTML | the next committee sittings | allowed | 4 sittings, 12 items, 2 on our ground |
| abr | Abruzzo (10 December 2026, through the Italian in-country route) | `www.consiglio.regione.abruzzo.it/agenda-sedute-consiliari` ('Calendario sedute', the convened Council sittings) and each one's 'Ordine del giorno' PDF under `/sites/default/files/seduta_consiliare/documenti/` | HTML + PDF (pypdf) | as convened (16 December on 10 December) | `Crawl-delay: 10` honoured (THROTTLES 10 s) | 1 sitting, 7 items (four acts, an election, the Vigilanza report, one resolution) |
| sar | Sardegna (10 December 2026) | `www.consregsardegna.it/xvii-legislatura/lavori/assemblea/convocazioni/` (every convocation of the legislature, newest first) and `/xvii-legislatura/lavori/commissioni/convocazioni/` with the weekly pages it lists (`/convocazione/xvii-legislatura-convocazione-settimanale-14-19-dicembre-2026/`, one panel per committee) | HTML (WordPress) | as convened (to 17 December on 10 December) | allowed (only `/wp-admin/` disallowed) | 7 sittings, 17 items |
| pug | Puglia (11 December 2026) | `giac.consiglio.puglia.it/web/odg` and `/web/comm/odg`, then each sitting's `/doc/N` | HTML | as convened (14 December on 11 December) | not obeyed | 7 sittings, 22 items |
| bas | Basilicata (11 December 2026) | `atticonsiglio.consiglio.basilicata.it/AD_Elenco_Atti_Segreteria_Commissioni?uff=segreteria&tipo=CON&leg=XII`, each convocation to come opened | ASP.NET form | as convened | not obeyed | 0 sittings (1 when read as of 25 November) |
| fvg | Friuli Venezia Giulia (11 December 2026) | `consiglio.regione.fvg.it/pagineinterne/Portale/Attivita/AgendaConsiglio.aspx` (a year's Assembly sittings) and `CalendarioAltriOrgani.aspx` (committees), with each order of the day's PDF | form + PDF | as convened (15 December on 11 December) | not obeyed | 1 sitting, 2 items (8 and 25 as read for 3 December) |
| lom | Lombardia (11 December 2026) | `www.consiglio.regione.lombardia.it/wps/portal/crl/home/attivita/lavori-dell-assemblea/agenda`, then the meeting search that page's calendar asks (its address is in the page, signed by the portal, so built afresh each run); the order of the day's PDF where there is one | JSON + PDF (pypdf) | as convened (17 December on 11 December) | not obeyed | 2 meetings ahead, neither with an order of the day yet; the week of 7 December gave 9. Some listed PDFs answer 404: the meeting is kept without items |
| vda | Valle d'Aosta (11 December 2026) | `wdd.consiglio.vda.it/consiglio/ilaweb20.nsf/Convocazioni.xsp/l:XVII/t:c/m:YYYYMM`, then each meeting's page | HTML | as convened (17 December on 11 December) | not obeyed | 4 sitting days, 6 points |

Not read, with what was tried:

- **ven Veneto: blocked.** Akamai 403 to every request, robots.txt included.
- **pie, lig: no route** (pie: see "Piemonte" above). No answer from the UK (timeouts or
  refused connections on 16 October, as on 12 October). Abruzzo, in this
  list until 10 December 2026, is read through the Italian route (table
  above); its committees publish no dated agenda (the 'Calendario dei
  lavori' is the weekly pattern of slots).
- **umb Umbria: no route.** alumbria.it answers now (it timed out on 12
  October), but 'odg-assemblea' and 'convocazioni-assemblea' are an Angular
  app (acta.alumbria.it) with no server-rendered list, and the home page
  shows only the next four days' events. A later pass could read that
  widget or ask for the app's API.
- **bz Bolzano: no route.** consiglio-bz.org is a 3.6 KB JavaScript shell;
  its data API was not probed (German and Italian; would need
  taxonomy-atch as well as taxonomy-it).
- **taa Trentino-Alto Adige: no route.** Few sittings; `/api/` disallowed.
- **mol Molise: no route.** HTTP 500 (a self-signed certificate on 12
  October).

Notes: Campania's convocation PDF is read with pypdf when installed
(otherwise the sitting is stored with its listed title). A failed committee
page or order of the day is a gap line and the region's window is then not
pruned. Live run (laptop, 16 October): 8 of 22 read, 173 items, 9 on our
ground, 20 booked slots, about 60 seconds (Campania's 10-second crawl
delay is most of it).
