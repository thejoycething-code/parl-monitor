# Spain: the seventeen autonomous-community parliaments

Probed and built on 12 October 2026 (branch `regions-es`), from the laptop,
with the honest user agent (`CitizenGO-ParlMonitor/1.0 (contact:
cjoyce@citizengo.net)`) through `src/http.py`, robots.txt read first, raw
replies archived under `data/raw/2026-10-12/` (feeds `esreg-probe` and
`es-regions`). Live runs went into a scratch database inside the worktree,
never the store. Every number below was measured unless it says otherwise.

The national edition (the Congreso, `docs/spain-scope.md`) stays as it is;
this is the regional layer that the Spanish edition now carries in a section
of its own.

## The finding that shapes everything: one platform serves all seventeen

**The BOE publishes every community's laws, in Spanish.** Each regional law
and decree-law appears in section I of the Boletín Oficial del Estado
("Disposiciones generales") under its community's department, weeks after
its own regional bulletin, and always in Spanish, including the laws of
Cataluña, the Comunitat Valenciana, Galicia, the País Vasco, Navarra and the
Illes Balears that their parliaments pass in (or alongside) a co-official
language. The BOE's open-data API serves each day's summary as JSON:

    GET https://www.boe.es/datosabiertos/api/boe/sumario/YYYYMMDD
    Accept: application/json

- One request per issue, keyless, no rate-limit headers; a Sunday answers
  404 (no issue). About 340 KB per issue.
- robots.txt disallows `/diario_boe/xml.php?` and the PDF mirror
  `/datos/pdfs/`, which are never read; `/datosabiertos/` is not disallowed.
- Each item carries the BOE identifier (`BOE-A-2026-20746`, the key), the
  title, the subject heading (`Derechos y prestaciones vitales`), and HTML
  and PDF links.

**Measured, 1 January to 9 October 2026 (246 issues read): 153 community acts
in section I.** By month: January 21, February 18, March 17, April 19, May
19, June 15, July 27, August 9, September 5, October (to the 9th) 3. By rank:
104 laws, 24 decree-laws, 7 decrees, 6 corrections, 12 other (traffic
resolutions, university statutes, two Corts Valencianes rules reforms). By
community: Cataluña 25, Navarra 24, Comunitat Valenciana 12, Andalucía 11,
País Vasco 11, Cantabria 10, Canarias 8, Madrid 8, Galicia 8, Asturias 7, La
Rioja 6, Extremadura 6, Aragón 5, Illes Balears 5, Castilla y León 3,
Murcia 3, Castilla-La Mancha 1.

**The lag is real:** Asturias' Ley 6/2026 of 10 September reached the BOE on
6 October; Madrid's Ley 5/2026 of 7 July on 29 August. The layer reports a
law when it is enacted and published, not while it is debated. For bills in
passage the regional parliaments' own sites are the only source, and only
some of them can be read.

## Region by region

Ranked by population (INE estimates, rounded, not measured here) and then by
what we can read. "Bills" means a machine-readable list of bills in passage.

| # | Community and parliament | Pop. (m) | Bills source | Format | robots.txt | From the laptop | Built |
|---|---|---|---|---|---|---|---|
| 1 | Andalucía, Parlamento de Andalucía | 8.6 | "Iniciativas en tramitación" RSS (`/webdinamica/portal-web-parlamento/utilidades/sindicacionrss.do?contenido=Iniciativas`) | RSS 2.0, ISO-8859-1 | allows all | 200; 3 items (the XIII legislature began in 2026) | **yes** (`an`) |
| 2 | Cataluña, Parlament de Catalunya | 8.1 | home page lists the latest bills; open-data page `/web/actualitat/dades-obertes/` | HTML, Catalan only | allows `/web` | home 200, open-data page **500** | no: open data down (the Catalan list exists since 12 October 2026) |
| 3 | Madrid, Asamblea de Madrid | 7.1 | none reachable | | 403 | **Sucuri JavaScript challenge** (307 "Javascript is required") on every path, robots.txt included | no: bot check, never bypassed |
| 4 | Comunitat Valenciana, Corts Valencianes | 5.3 | `/ca-va/activitat/iniciative` (newest first, BOC number and date) | HTML (Drupal), titles in **Valencian** only; `/es/` paths 404 | allows | 200; 10 bills on page 1 | **yes** (`vc`, lang `ca`, classified with taxonomy-ca since 12 October 2026) |
| 5 | Galicia, Parlamento de Galicia | 2.7 | none reachable | | 403 | **Akamai 403** on every path | no |
| 6 | Castilla y León, Cortes de Castilla y León | 2.4 | `/Participa/ParticipaIniciativasLegislativas` (bills open to comment) | HTML; entries are HTML comments while none are open | allows (except agendas, RSS) | 200; "no hay ningún Proyecto de Ley en tramitación" | no: no list while none are open (XII legislature new) |
| 7 | País Vasco, Parlamento Vasco (legebiltzarra.eus) | 2.2 | its Open Data page, `/portal/es/transparencia/open-data`: one XML file per type of initiative of the legislature | XML (ISO-8859-1), titles in Spanish | `Disallow: /` but for five named crawlers (read 10 December 2026; robots.txt is not obeyed in this project since 7 December, docs/robots-runtime.md) | **no answer**; full pages through the Spanish in-country route | **yes** (`pv`, 11 December 2026) |
| 8 | Canarias, Parlamento de Canarias | 2.3 | `/leyes/` ("Leyes en tramitación"), one list per type | HTML | **Crawl-delay 3**; disallows `/api/`, `/api2/` | 200; 12 bills (1 decree-law, 4 government, 7 members') | **yes** (`cn`), 3 s apart |
| 9 | Castilla-La Mancha, Cortes de Castilla-La Mancha | 2.1 | `/index.php/iniciativas` | HTML, no bill list found | allows | 200 | no: no list to read |
| 10 | Murcia, Asamblea Regional | 1.6 | | | **`Disallow: /`** ("bloqueo total de rastreadores") | 200 | no: robots.txt |
| 11 | Aragón, Cortes de Aragón | 1.35 | `bases.cortesaragon.es/bases/tramitacion.nsf` (Domino views) | HTML | main site allows; bases host unknown | main 200, **bases host no answer** | no |
| 12 | Illes Balears, Parlament | 1.2 | CEPC's monthly bulletin (BOPARL); the agenda from its own YouTube channel | PDF; Atom XML | unknown | parlamentib.es: **no answer**, nor through the Spanish route (10 and 11 December 2026) | **Built 11 December 2026** through BOPARL (section below) |
| 13 | Extremadura, Asamblea | 1.05 | | | **`Disallow: /`**, Crawl-delay 60 | 200 | no: robots.txt |
| 14 | Asturias, Junta General | 1.0 | "Leyes en trámite" (rendered by script, empty in the HTML); `WSAgora.xml` (6.4 MB, members and groups only); bulletins RSS (PDFs) | | allows (blocks ClaudeBot, not us; we never use that agent) | 200 | no: no bill list in the HTML |
| 15 | Navarra, Parlamento de Navarra | 0.68 | none reachable | | 403 | **Cloudflare challenge** ("Just a moment...") | no: bot check |
| 16 | Cantabria, Parlamento de Cantabria | 0.59 | `/actividad/dossieres-legislativos` (one numbered dossier per bill, dated) | HTML (Drupal) | allows | 200; 20 dossiers on page 1 | **yes** (`cb`) |
| 17 | La Rioja, Parlamento de La Rioja | 0.32 | `/actividad-parlamentaria/proyectos-de-ley` (government bills, status and entry date) | HTML (Plone) | allows | 200; 20 bills (2 in passage); the proposiciones page is empty and `/iniciativas/ppl` is 404 | **yes** (`ri`), government bills only |

**All seventeen** get their laws and decree-laws from the BOE layer.
**Six** add bills in passage (five classified in Spanish, the Corts
Valencianes in Catalan/Valencian with `config/taxonomy-ca.yaml`). Votes: Andalucía offers a "Sentido del voto" RSS, which
answered with an HTML page, not a feed; no regional parliament reached gives
per-member roll calls in a machine-readable form. Members: Asturias'
`WSAgora.xml` and Canarias' open-data portal list deputies (not collected:
no vote to join them to).

### The Parlamento Vasco (11 December 2026)

www.legebiltzarra.eus gives the UK no answer at all; through a Spanish exit
it serves ordinary pages with no challenge, so it is in
`config/geo_routes.yaml`. Some exits are dropped mid-handshake (three of nine
tries), which the usual retries mostly absorb (one read of the four files on 11
December needed several); a run without `GEO_PROXY_ES` set
gets its gap line as before.

- **Bills:** four XML files (proyectos de ley, the budgets, proposiciones de
  ley, popular initiatives), 28 bills since 2024: 6 in passage, 17 laws, 5
  rejected. None is on our ground by title today.
- **Agenda:** `/agenda/c_agenda_enadelante.html` lists every sitting
  convened and the plenary days programmed to March, with a page per sitting
  that has an order of the day. On 11 December: 11 sittings and 22 items to 4
  February, read in two and a half minutes. A few points are written in Basque
  only and cannot be classified.
- The same Open Data page has proposiciones no de ley, questions and the
  plenary and committee records. Not read.

### Canarias' open data (not read)

`datos.parcan.es` is a CKAN portal (4,621 datasets; `api/3/action/package_list`
answers, keyless): initiatives by type, year and legislature, plenary
sessions, deputies. **Every resource URL points at `www.parcan.es/api/...`,
which that host's robots.txt disallows.** The list page `/leyes/` gives what
the edition needs, so the API is not read; the portal's own contact is
opendata@parcan.es (Waiting on Chris).

### Co-official languages

- **Classified with the Spanish list:** every BOE item (Spanish for all
  seventeen) and the Andalucía, Canarias, La Rioja and Cantabria lists.
- **Classified with the Catalan/Valencian list (12 October 2026):** the
  Corts Valencianes' titles are in Valencian only on its site (`lang = 'ca'`).
  Until 12 October they were stored with `areas` NULL and counted as a gap,
  because the Spanish list is blind to Valencian ("Proposició de llei",
  "avortament", "família"). Since then `tools/es_regions.py` classifies every
  `ca` title with `config/taxonomy-ca.yaml` (master
  `docs/keyword-taxonomy-ca.md`, an unmeasured draft Chris approved), and
  Spanish titles keep `taxonomy-es`; a title in a language with no list
  (Basque, Galician) is still stored unclassified and counted. The edition
  shows a Valencian bill on our ground like any other, and its coverage says
  how many Valencian bills were classified with the draft list. Measured on
  the 10 Valencian bills stored by the build (land, forests, civil protection
  twice, budgets, fiscal measures, tourism taxes twice, a Down syndrome care
  unit, cultural heritage): all 10 classified, 0 on our ground.
- **Not reached at all:** Cataluña (Catalan; site reachable, list in Catalan
  and the open-data page failing), the Illes Balears (no
  answer), Galicia (Akamai). Their laws arrive in Spanish through the BOE.
- The Catalan/Valencian term list (proposal below, applied 12 October 2026)
  will serve Cataluña's and the Illes Balears' lists too once they can be
  read.

## Relevance to CitizenGO

What the measured data already shows on our ground or close to it:

- **Cataluña, Ley 13/2025** "de los derechos de las personas LGBTI y la
  erradicación de la LGBTI-fobia" (BOE 11 April 2026): the one 2026 act the
  Spanish list puts on our ground (sex-based rights, tier 1).
- **Madrid, Ley 5/2026** "de reconocimiento del concebido en la aplicación de
  las medidas de apoyo a la familia" (BOE 29 August 2026): plainly life and
  family, and the Spanish list missed it (no term matched). Since taxonomy-es
  v0.3 (12 October 2026) it matches "del concebido", "apoyo a la familia" and
  "medidas de apoyo a la familia": areas 1 and 9, tier 1.
- **Cantabria**: a government bill creating a Consejo LGTBI (dossier 176/XI,
  11 June 2026, on our ground) and one on teachers' authority and school
  life (175/XI, education).
- **Andalucía**: a members' bill on bullying and cyberbullying in schools
  (13-26/PPL-000002, 8 September 2026, matched "ciberacoso").
- **La Rioja**: the 2024 palliative-care law (11L/PL-0008, closed; matched
  "paliativ*").
- Illes Balears repealed its democratic-memory law (Ley 1/2026); Galicia
  passed a law on minors' health and addictive behaviour (Ley 6/2025). Neither
  is on our ground under the current list; noted for Chris's judgement.

Ranking for further work, combining population, activity on our areas and
source quality: Madrid (largest blocked, most active on life and family),
Andalucía (built), Cataluña (needs a Catalan list and a working source),
Comunitat Valenciana (built, needs a Valencian list), Castilla y León
(re-check when bills open), Galicia, the País Vasco, Murcia (robots.txt).

## The Spanish taxonomy on the 153 acts

When the layer was built, `config/taxonomy-es.yaml` put **1 of the 153
acts** on our ground. Reading all 128 laws and decree-laws by hand, one more
clearly belongs (Madrid's Ley 5/2026, above). The additions below were
proposed for Chris's approval and **APPLIED on 12 October 2026** (Chris: "Add
the Spain keyword terms"), in `docs/keyword-taxonomy-es.md` v0.3, generated,
not hand-edited. As applied: `"del concebido"` (area 1, tier 1, shared; bare
`concebido` left out because it also means "designed", and `"concebido* no
nacido*"` and `nasciturus` were already there), `"apoyo a la familia"` and
`"medidas de apoyo a la familia"` (area 9, tier 2, shared). Measured: on the
local store's 54,529 national rows of the Spanish-language countries they add
no area to any row (2 Peruvian court items match "del concebido", both
already area 1); of the layer's 209 rows only Madrid's Ley 5/2026 changes, now
2 of the 153 acts on our ground. "autoridad del profesorado" was NOT added.
The proposal as it stood:

| Term | Area | Why |
|---|---|---|
| `concebido`, `concebido no nacido`, `nasciturus` (shared) | life | Madrid Ley 5/2026 |
| `apoyo a la familia`, `medidas de apoyo a la familia` (shared) | family | same law; regional family-support laws |
| `consejo LGTBI` (already matched through `LGTBI*`) | sex-based rights | no change needed |
| `autoridad del profesorado` | education | Cantabria 175/XI, Canarias 11L/PPL-0007 (if Chris wants teachers' authority laws) |

A Catalan/Valencian list (for the Corts Valencianes now and Cataluña later),
**applied on 12 October 2026** as `docs/keyword-taxonomy-ca.md` (v0.1,
unmeasured draft, Chris approved; generated to `config/taxonomy-ca.yaml`),
the proposal below plus the natural Catalan forms of the Spanish list's core
terms per area. The proposal: `avortament`, `interrupció voluntària de l'embaràs`,
`eutanàsia`, `mort digna`, `gestació subrogada`, `LGTBI*` (shared),
`identitat de gènere`, `família`, `escola concertada`, `llibertat religiosa`,
`prostitució`, `discurs d'odi`.

## What was built

- `src/es_regions_store.py`: tables `esr_laws` (key: BOE identifier),
  `esr_bills` (key: `<region>:<the parliament's expediente>`), `esr_reads`
  (one row per source: last read, status, items), declared in `db.TABLES` and
  created by `db.init_db`.
- `tools/es_regions.py`: the collector. BOE summaries from the day after the
  newest issue read (less two days, for late corrections; a first run reads
  two weeks, at most 62 days), and the five lists (`an`, `cn`, `ri`, `cb`,
  `vc`). Classification with `config/taxonomy-es.yaml` (country `es`) on the
  title plus the BOE's subject heading, and (since 12 October 2026) with
  `config/taxonomy-ca.yaml` for Catalan/Valencian titles. A list's **first read is a seed**:
  bills already in passage count as new only by their own presentation date,
  so the first edition is not a flood. A refused page, a list that parses to
  nothing (a dissolution, or the page changing shape) or a failed BOE day is
  a gaps row and a `[gap]` line; exit 3 then, and the weekly carries on.
  `--reclassify` re-derives every row offline (and so classifies the
  Valencian rows stored before taxonomy-ca; it prints how many, and how many
  are on our ground). Measured: a first run (14 days
  of BOE, five lists) in under a minute; a weekly run about 4 seconds plus
  the BOE days since the last read.
- **The Spanish edition's "Regional parliaments" section**
  (`src/editions/es.py`, through the framework's `post_render` hook): regional
  laws and decree-laws in the BOE in the edition's window on our ground, then
  new regional bills on our ground (Spanish titles only), each with its
  community and parliament, through the same noise filters
  (`config/edition-noise-es.yaml`, `config/edition-mute-es.yaml`) and stub
  ordering; then the section's coverage lines (BOE read to, lists read or
  failed, co-official-language bills counted, the regions not read and why).
  It sits after the Congreso's sections, before the Watchlist, or at the end
  of a quiet week's form, so the Congreso's counts, lead and quiet-week test
  are unchanged. The DM gets one line ("Regional parliaments: N regional
  law(s) in the BOE and M new regional bill(s) on our ground"). Watchlist
  entries can name a BOE identifier or a regional bill key in
  `config/watchlist-es.yaml` (any mapping section). The session judge and the
  review window do not read the regional items yet.
- `jobs/es-weekly.sh`: a step after the Congreso collector (budget 300 s from
  `tools/collector_budget.sh`; the Congreso collector now keeps that back);
  `ES_RECLASSIFY=true` reclassifies the regional rows too. **No new job, no
  Mini install.**
- `tools/coverage.py`: `esr_reads` and `esr_bills` (7 days, 4 grace),
  `esr_laws` (31, 31); all three excused while empty until 18 October (the
  first Saturday run).
- Tests: `tests/test_es_regions.py` (22 tests) on trimmed real replies in
  `tests/fixtures/es_regions/`.

Shared files touched: `src/db.py` (three table names and one
`ensure_schema` call), `tools/coverage.py` (entries above),
`src/editions/es.py`, `jobs/es-weekly.sh`, `docs/country-parity-handover.md`,
`docs/mac-mini.md`.

## Phase list

1. **Built**: BOE laws for all seventeen; bills in passage for Andalucía,
   Canarias, La Rioja (government bills), Cantabria; Valencian bills
   (classified with taxonomy-ca since 12 October 2026).
2. Constitutional Court items in BOE section I that name a regional law
   (recursos and cuestiones de inconstitucionalidad): same API, a filter on
   the TRIBUNAL CONSTITUCIONAL department.
3. **Done 12 October 2026**: the Catalan/Valencian term list, and `vc`
   classified with it (the stored rows by one `--reclassify` run, which
   `ES_RECLASSIFY=true` on the weekly does). Next: Cataluña's list once its
   open-data page answers, and a native reader's pass over taxonomy-ca.
4. Castilla y León's open-comment list when bills open; Asturias' bulletins
   (PDF) if a list never appears.
5. Re-probe from GitHub's runners the hosts that did not answer the laptop
   (Illes Balears, Aragón's tramitación base): a `probe-hosts`
   run, not a collector.

## Waiting on Chris

- Approved and applied on 12 October 2026: the Spanish terms (without
  `autoridad del profesorado`) and the Catalan/Valencian list. Open: a native
  Catalan/Valencian reader for `docs/keyword-taxonomy-ca.md`.
- **Canarias' open data:** its catalogue links files under `/api/`, which
  robots.txt disallows. Ask opendata@parcan.es whether the API may be read;
  until then the `/leyes/` list is enough.
- **Madrid, Navarra, Galicia:** bot checks (Sucuri, Cloudflare, Akamai). Never
  bypassed. Ask each parliament for an open feed or an allow-listed agent if
  bills in passage there matter before their laws reach the BOE.
- **Extremadura:** robots.txt disallows everything (robots.txt is ignored project-wide since 7 December 2026).
- **Murcia: a firewall, not robots.txt** (checked from the Mini with our own user agent, 13 December 2026).
  www.asambleamurcia.es answers 400 "Request Rejected" (`server: volt-adc`, F5) to the home page, the Diario page and
  robots.txt itself; hermes. (the PDFs) and novena. do not answer. Not bypassed. The Wayback Machine has 26,805 of its
  pages since June 2023, but for the XI no Diario de Sesiones, 7 numbers of the BOAR (21 September to 31 October 2023)
  and 27 pages of questions and appearances. All 34 were read: one question on our ground (oral, September 2023, the
  waiting time to register parejas de hecho, María Marín Martínez, Grupo Mixto). No reader built.
- **Illes Balears, Aragón's base:** no answer from the laptop; a
  GitHub probe run would tell whether they refuse UK connections.

## BOPARL: all seventeen, monthly (built 11 December 2026)

**"Actividad Parlamentaria de las Comunidades Autónomas"**, the monthly
bulletin of the Centro de Estudios Políticos y Constitucionales, a state
body: the bills, and a selection of the motions, of every regional
parliament, in Spanish, with each step and its date. Found while looking for
a way round parlamentib.es; it also covers the parliaments whose own sites
refuse us (Madrid, Galicia, Navarra, Murcia, Extremadura, Asturias) or give
no list (Cataluña, both Castillas, Aragón), without going near those sites.

- **Route:** `www.cepc.gob.es/biblioteca-y-documentacion/documentacion/boletines/actividad-parlamentaria-de-las-comunidades-autonomas`
  lists the PDFs (`BOPARL_noviembre_2026.pdf`, about 45 pages, 1.5 MB, in the
  first days of the next month). The host is slow (20 to 60 seconds a file).
- **Collector:** `tools/es_regions.py`, source `boparl`, each weekly run; an
  issue is read once. Acts go in `esr_bills` keyed on their title
  (`ib:boparl-d72632138c`: the bulletin prints no expediente), so a title
  reworded from one month to the next shows twice. Motions carry the new
  kind `proposición no de ley`. Where a parliament's own list is read (an,
  cn, ri, cb, vc, pv) only its motions are taken. An act counts as new the
  week its issue is read; its link is the issue's page.
- **History, once:** `tools/es_regions.py --sources boparl --boparl-months 24`
  (about half a minute each; January 2025 reads, but May 2023 and May 2024
  print the parliaments' names as pictures, so those issues are logged gaps; rows marked `seed`, dated
  by their own steps, so never new to an edition).
- **Limits:** a selection, above all of motions; "Otros" (agreements,
  declarations, questions) is not read; up to a month behind.
- Read of 11 December 2026 (scratch store): November 2026, 211 acts, 17 on
  our ground. Checked against the Balearic bulletin for October 2025: all
  five bills it published are in the issue.

**Illes Balears.** `parlamentib.es`, `web.` and `contingutsweb.` time out from
the UK and through the Spanish route; BOPARL reads its bulletin for us, to
27 November 2026 on 11 December. Also tried that day: `seu.parlamentib.es`
answers but is the administrative seat, `rtcpa.` refuses (403); the Govern's
catalogue, the BOIB and datos.gob.es hold no bills; Common Crawl last reached
the site in July 2026 (five bulletins). The Wayback Machine has every BOPIB
of the legislature, 2023 to no. 141 of 5 June 2026 (Catalan PDFs): old, so a
fill only, and not built: BOPARL's back issues cover 2025 on, leaving the
Balearic bills of 2023 and 2024 unread.

## Forward agenda (regional_agenda, 16 October 2026)

What each parliament has booked, from today as far ahead as it publishes:
`src/regional_agendas/es.py` (interface `src/regional_agenda.py`, collector
`tools/regional_agenda.py es`, tests `tests/test_regional_agenda_es.py` on
trimmed live captures in `tests/fixtures/regional_agenda/es/`). Probed and
run live from the laptop on 16 October 2026 with the honest user agent,
every request through the robots guard, into a scratch database. Region
codes are the past layer's (`an`, `ct`, ... from `src/es_regions_store.py`).
Not wired into any job yet.

**Live run (56 days asked, to 11 December): 7 of 17 read, 183 items (85
"to be announced" placeholders for booked sittings), 1 on our ground, no
gaps, 56 requests, 83 seconds** (Canarias' 3 s crawl delay is a third of it).

| Code | Parliament | Route | Format | Reaches | robots.txt | Live run |
|---|---|---|---|---|---|---|
| an | Andalucía | `agendasemanal.do` (index of weekly agendas, then `?id=N&numsemana=N`), `calendariodesesiones.do?fec=<mes> <año>` | HTML, ISO-8859-1 | agenda: the current week (next week's appears late in the week); calendar: the Mesa's programme to December | allows all | 29 items (23 placeholders), named business to 17 Nov (calendar subjects), dates to 10 Dec |
| ct | Cataluña | `/web/actualitat/agenda/index.html?p_categoria=SESSIO&p_mode=M&p_data=01MMYYYY`, each sitting's `/web/actualitat/ordre-dia/index.html?p_od0=N`, `/web/composicio/ple-parlament/calendari-anual/` ("previst" days) | HTML, ISO-8859-1, Catalan only | agenda about 10 days; planned plenaries to 17 December | allows `/web`; disallows `/apl`, `/ext` (never read) | 29 items (9), named to 26 Oct, dates to 3 Dec; classified with `taxonomy-ca.yaml` |
| vc | Comunitat Valenciana | `/es/actividad/actualidad/agenda?field_taxon_type_target_id=6` (the parliamentary calendar, Spanish version), each sitting's page (convocation with its numbered order of the day) | HTML (Drupal) | convened sittings, about a week | allows | 7 items, to 21 Oct |
| cl | Castilla y León | `/Agenda/Semana?Fecha=DD-MM-YYYY`, `/Agenda/Evento?NumeroSerieId=N` ("Orden del día"), `/Actividad/PlenosPrevistos` (red cells) | HTML | agenda: the current week; plenary calendar to December | disallows `/*agenda.do*`, `/*agenda.html*`, `/*.rss$`; these paths allowed | 13 items (8), named to 16 Oct, plenaries to 2 Dec |
| cn | Canarias | `/actividad/calendario/` (plenaries and committees for the period to 31 Dec), `/reuniones/futuras.py`, `/reuniones/asuntos.py?ID_SESION=N` | HTML | calendar to 31 December; orders of the day about two weeks | Crawl-delay 3 (honoured); disallows `/api/` | 51 items (36), named to 30 Oct, dates to 10 Dec |
| ar | Aragón | `/Semana-actual.2237.0.html`, `/Proxima-semana.2335.0.html`, `/Acto-programado.2319.0.html?...uid=N`, `/fileadmin/_DMZMedia/comunicacion/web/varios/calendario.csv` (the CSV the plenary-calendar page loads) | HTML, CSV | agenda: this and next week; plenary CSV to 18 December | disallows `/*?id=*` (so never `index.php?id=`; the realurl paths answer the same pages) | 18 items (8), named to 19 Oct, plenaries to 4 Dec |
| cb | Cantabria | `/agenda-semana?date=YYYY-MM-DD` (orders of the day inline) | HTML (Drupal) | the sittings convened, about a week | allows | 36 items (1), to 20 Oct |
| md | Madrid | none | | | Sucuri firewall on every path, robots.txt included | blocked |
| ga | Galicia | none | | | Akamai 403 on `.gal` and `.es`, robots.txt included | blocked |
| nc | Navarra | none | | | Cloudflare "Just a moment..." on parlamentodenavarra.es; parlamentonavarra.es no answer | blocked |
| as | Asturias | none | | | **new since 12 October:** every path, robots.txt included, answers a "Voight-Kampff Browser Test" bot challenge (403) | blocked |
| cm | Castilla-La Mancha | the agenda tab is an iframe of `/web2/paginas/calendario.php` | | | `Disallow: /web2/paginas/` | blocked |
| mc | Murcia | | | | `Disallow: /` | blocked |
| ex | Extremadura | | | | `Disallow: /` (Crawl-delay 60) | blocked |
| pv | País Vasco (11 December 2026) | `/agenda/c_agenda_enadelante.html` and each sitting's page, through the Spanish route | HTML | the sittings convened, plenary days to March | `Disallow: /` (not obeyed since 7 December) | 11 sittings, 22 items |
| ib | Illes Balears (11 December 2026) | the public feed of the Parlament's own YouTube channel, `/feeds/videos.xml?channel_id=UCpLm25L3R1VVOQDFiSCCmDA` | Atom XML, Catalan | the sittings booked, about a week, each with its order of the day as the description; the fifteen latest entries only | not obeyed since 7 December 2026 | 10 items, to 16 Dec; classified with `taxonomy-ca.yaml` |
| ri | La Rioja | plenary calendar `.../calendario-de-sesiones-plenarias-...-2026` is an encrypted PDF; the sessions iCal export (`ics_view`) answers 500; session pages list attendance only; `/agenda/RSS` mixes past sessions and institutional events | | | allows | no route |

How the readers work. One item per point of an order of the day, with the
parliament's expediente as the reference (`13-26/PNLC-000012`,
`357-01509/15`, `PNL/000047`, `11L/AGSC-0001`, `11L/4300-0453`). A sitting
in a calendar with no order of the day yet is one placeholder (stored as
"to be announced"); when its order of the day appears the placeholder goes
(same `meeting_id`, `<date>:<body slug>`). Plenaries are stored as body
"Pleno" everywhere (Catalonia's "Ple del Parlament" too); committees keep
their published name. The Mesa, the Junta de Portavoces, press
conferences, intergroups and institutional events are left out. Point texts
drop the proponents' names and the bulletin reference into `detail` (the
business reads "Proposición No de Ley, PNL/000030, instando a la Junta
...") so a deputy's name list never becomes the headline. Units: each
reader declares `window(today, end)` up to the last page it read in full
(a later week or month that fails is a gap line and shortens the window,
it does not fail the region).

What was tried for the regions not read:

- **Madrid:** `www.asambleamadrid.es` (Sucuri 403 on robots.txt and every
  page); the regional open-data portal datos.comunidad.madrid (its CKAN API
  is disallowed by robots.txt: one search request was sent from a probe
  before that check came back; nothing further). No other official copy of
  the agenda found.
- **Galicia:** `www.parlamentodegalicia.gal` and `.es`, `/Actividade/Axenda`:
  Akamai 403.
- **Navarra:** `parlamentodenavarra.es` (Cloudflare challenge),
  `parlamentonavarra.es` and `parlamento.navarra.es` (no answer).
- **Asturias:** `www.jgpa.es` now serves a JavaScript bot test on every
  path. The 12 October build read its robots.txt; a re-probe from GitHub's
  runners would tell whether the wall is general.
- **Castilla-La Mancha:** `/index.php/actividad` loads the agenda (and the
  Mesa, plenary and committee tabs) from `/web2/paginas/calendario.php`,
  which robots.txt disallows. The BOCCLM bulletins publish convocations
  only after the fact.
- **Extremadura:** robots.txt disallows everything. **Murcia:** a firewall (above).
- **Illes Balears:** the agenda is read (above); their bills, below.
- **La Rioja:** routes above; worth a re-check of `ics_view` (a 500 may be
  transient) and of whether future sittings ever appear in the sessions
  list before the day.

Classification notes from the run. Only 1 of 98 named items is on our
ground (Cantabria's plenary of 19 October: a Vox PNL on repatriating people
who entered illegally, migration, area 11). The Corts Valencianes' family
committee of 21 October takes "a PNL on the role of the family" (Vox): the
Spanish list excludes bare "familia" on purpose, so it is not matched;
Andalucía's family-policy hearings and a question on an LGTBI congress sat
on 13 October, before the window. Catalan items are classified with the
draft Catalan list; the core's item types do not know Catalan words yet
("Compareixença", "Proposició de llei"), so they come out as "committee
business".

## Members, votes, speeches and questions (scoped 11 December 2026)

Scoped from the Air (UK connection) on the night of 10 to 11 December 2026,
honest user agent only, through `src/http.py`, raw replies archived in the
scoping worktree (feed `es-regions-scope`, not published). robots.txt was not
consulted (Chris, 7 December 2026). No challenge, firewall page or login was
worked around. Samples, trimmed to under 200 KB: `tests/fixtures/es_regions_scope/`;
those named `-votes.txt` and `-speeches.txt` are text extracted from PDFs.

**No parliament that answered publishes a machine-readable vote by member.**
One transcript was read for each of eight parliaments: seven print totals (for,
against, abstaining), Cantabria's sample contained no vote, and Catalonia's could
not be opened. So the
regional layer can hold rosters, speeches and questions now, and vote totals;
it cannot place a regional deputy by vote. A group's position is not inferred
anywhere here. Roll calls read out by name (investitures) were not searched for.

Nine answered and are readable to some degree. Seven did not: Madrid, Galicia,
Navarra, Asturias and Murcia refuse with a firewall or challenge; País Vasco and
Illes Balears time out. **The Corts Valencianes, read in October, timed out on
every request tonight**, so it is an eighth for now.

| Code | Roster | Votes by member | Transcripts | Questions and initiatives |
|---|---|---|---|---|
| an | HTML `.../composicionyfuncionamiento/diputadosysenadores.do`, ids `codmie`; 115 distinct ids in XIII against 109 seats, so replaced members must be dropped | no; totals in the Diario. "Sentido del voto" (`resultadosvotaciones.do`) is a search form and one search of Oct to Dec 2026 listed none | PDF: `.../diariosdesesiones/plenos.do` lists them, `pdf.do?tipodoc=diario&id=N`; speaker-tagged, to 26 Nov 2026 | HTML `.../tramitacionencurso/decontrol.do`; search by type `.../todaslasiniciativas/portipo.do` (result pages not read) |
| ar | HTML `/Quienes-somos.2250.0.html?...numleg=12`, name, group, date; the page counts 67 | no; totals spoken, often in words | PDF from `/Diario-de-Sesiones.2244.0.html` (XII; the newest listed is 11-12 June 2026); speaker-tagged | Domino HTML `bases.cortesaragon.es/bases/tramitacion.nsf/ALegislaturaW?OpenView&Start=1&Count=60&Expand=6.1`; 1,515 questions in XII |
| as | refused: bot test | not reached | not reached | not reached |
| cb | HTML `/informacion-general/composicion/pleno-del-parlamento-de-cantabria?page=0..2`, 12 a page | none seen in the one item read | HTML list, then one PDF per item of business; speaker-tagged | HTML `/actividad/tramitacion-parlamentaria`, `/actividad/tramitacion/expediente-no-11l5100-1903`; names the proposer |
| cl | HTML `/Organizacion/DetalleGrupo?Legislatura=12&CodigoGrupoParlamentario=G`, four groups, 82 ids `CodigoPersona` | no; totals spoken, in words | **HTML** `/Publicaciones/TextoEntradaDiario?Legislatura=12&SeriePublicacion=DS(P)&NumeroPublicacion=N`; speaker-tagged, best text of the HTML sites; newest 12 Nov 2026 | one by one: `/Publicaciones/PublicacionesIniciativa?Legislatura=12&CodigoIniciativa=POP&NumeroExpediente=N`; no list page found, so count upwards |
| cm | HTML `/web2/paginas/resul_diputados.php?legislatura=11`, 33, with joiners and leavers | no; totals | PDF `/web2/paginas/publicaciones/diario/pleno/pleno11/pdf/NNN.pdf`, to 075 listed; speakers are tagged in a form not characterised | not found: `/kiniciativas` is a script application, its data calls not traced |
| cn | **JSON** `www.parcan.es/api/diputados/por_legislatura/11/?format=json`, 80 rows, 70 sitting | no; totals (644 paragraphs) | **JSON** `www.parcan.es/api/pub/11/ds/texto/?format=json`: the whole legislature, 118 sittings, 50 MB in one reply; speaker named at the start of a turn. **Newest is 12 May 2026** | **JSON** `www.parcan.es/api/iniciativas/2026/11/PE?format=json` (579 written questions); no proposer field |
| ct | HTML `/web/composicio/ple-parlament/circumscripcio-electoral/index.html`, 135 | none found | the Diari search (`/ext/r/pcat_portal/siap-cerca/`) is a script application; the one direct PDF tried answered 400 | none current: the open-data set `4zau-4u5s` stops at XIII. `7chp-hkce` has the **government's** interventions in XV to 2 Dec 2026 (1,456 rows), not deputies' |
| ex | HTML `/dipslegis`, 21 a page (`dipslegis-12-ALTA-21` is the next) | no; totals in the summary | **HTML** `/publicacionesxii/?cat=21`, each `?p=N`; to 19 Nov 2026. Speaker turns in the body not checked | HTML `/gentramite`, then `gverentramite-<base64>` by type |
| ga | refused: Akamai 403 on four hosts | not reached | archive only, below | not reached |
| ib | no answer | not reached | not reached | not reached |
| md | refused: Sucuri | not reached | not reached | not reached |
| mu | refused: firewall | not reached | not reached | not reached |
| nc | refused: Cloudflare challenge | not reached | not reached | not reached |
| pv | no answer | not reached | not reached | not reached |
| ri | HTML `/composicion-y-organos/diputados`, 33 | no; totals | PDF `/recursos-de-informacion/publicaciones-oficiales/diarios-de-sesiones/dspr-11-NN`; speaker-tagged | HTML `/actividad-parlamentaria/iniciativas?b_start:int=N`, ten a page, about 2,516 pages over all legislatures; Atom feed of the newest |
| vc | no answer tonight | not reached | not reached | not reached |

Suggested order: Canarias (JSON throughout, but check why transcripts stop in
May), Castilla y León and Extremadura (HTML transcripts), then La Rioja,
Andalucía, Aragón, Cantabria, Castilla-La Mancha (PDF). Catalonia gives a roster only.

### The Senado and Galicia: other routes tried

- **The Senado's open-data servlet answers our honest user agent.**
  `www.senado.es/web/ficopendataservlet?tipoFich=9&legis=15` (274 legislative
  initiatives), `tipoFich=4` (groups and parties), `tipoFich=10` (every senator
  since 1977), `tipoFich=3&tipoEx=600&numEx=000001` (one initiative) and
  `tipoFich=12&tipoEx=600&numEx=000001` (its votes: titles and links, no names)
  all returned real XML. `tipoFich=1`, `11` and `12` without their further
  parameters return an empty 200.
- **The votes by senator are still refused there:** `/legis15/votaciones/ses_1.xml`
  is an Akamai 403, with and without `www`. `videoservlet.senado.es` answers 400.
  The browser user agent that `src/http.py` keeps for www.senado.es was switched
  off for this work.
- **The Internet Archive holds some of them.** 77 captures of 71 distinct files
  under `legis15/votaciones/`, May 2024 to April 2026. Most are `ses_N.xml`
  (a sitting); 15 name a single vote. One was opened, `ses_74_14602.xml`
  (22 April 2026): real XML, 266 senators each with group and vote. Partial, and
  nothing after April 2026. The legis14 list could not be read (503, timeout).
- **Galicia's transcripts are in the Archive too:** 93 of the XII's issues up to
  number 105 (`BibliotecaDiarioSesions/D12NNNN.pdf`). One was opened: a real
  90-page PDF. Deputy pages for 89 ids were captured since April 2024.
- **Not settled:** Common Crawl's index timed out (504) on all six queries.
  rOpenSpain/senadoRES holds code only: no data files, no releases. No Spanish
  Tor exit could be had (the three so labelled share a range, the one checked is
  in Bucharest), so what a Spanish address is served is unknown.

### Valencia and Balears questions (13 December 2026)

Read by tools/esr_questions.py. Both answer our own user agent with no challenge **from a Spanish address**, and
time out from the Mini (UK). The Air tested them while its VPN was on in Barcelona; that route is ruled out (Chris,
10 December: no VPNs). Tor's Spanish exits time out too (five circuits, two exits, 13 December). So both are a gap until a free
route exists: a run notes one gap each and moves on.

- **vc:** the search page (`/es/consulta_iniciativas`) is a script over a JSON service: POST
  `https://www.cortsvalencianes.es/IniciativasCV/mostrarLista` with `f_legislatura="XI"`, the types, an opening-date
  window and `rpp` (3,000 rows come in about a second). The asker and group are in `mostrarDetalle` (`clave`).
  No address for one question: the stored link is the search page.
- **ib:** webGTP (`web.parlamentib.es/webgtp/scripts/cexptran.asp`), a Latin-1 form, ten rows a page with asker,
  first group, date and title. The next page is reached with the fields the page's own link carries, sent back
  unchanged. 34,000 written questions in the XI, so the backfill asks for those by word (`IB_WORDS`: the search
  ignores accents and matches inside words); oral ones are read whole. The weekly reads the last 14 days of all.
  Many written titles are only a topic and a number ("Habitatge i territori (11)"): those cannot be classified.

**Balearic questions from the bulletins (13 December 2026).** The Wayback Machine holds all 141 numbers of the BOPIB
from June 2023 to 5 June 2026, and each prints every question admitted whole: register number, asker, group, subject,
the question and its date. `ib-bopib` reads each number once (some copies are cut at 1 MB: an older one is tried).
Ids are the register's, which webGTP appears to use too (not confirmed: no date is in both samples). After June 2026
the gap stays until newer numbers are archived; the weekly asks the index again.

**Valencian questions to the president from the archive (13 December 2026).** The Wayback Machine holds some 80 copies
(September 2023 to October 2026) of the Corts' lists of "preguntas de interés general", the group leaders' questions
to the president: question, group, number and the plenary that answered it. `vc-archive` reads each copy once. The
written questions and the other oral ones are only in the search form, which is not archived: that gap stays. The
number is the list's own; whether the search form uses the same one for these is not known.

**Galician questions from the bulletins (13 December 2026).** The parliament refuses us, but the Wayback Machine holds
648 fascicles of the XII's BOPG (378 of 446 numbers, March 2024 to 15 October 2026; numbers 378 to 438 mostly
missing). Each fascicle opens with a summary of every initiative: register number, the question's own number, group,
deputies and subject. `ga` reads the summary only, newest first, and keeps the subject as the title. A question is
listed again when answered: one first met that way is kept without a date until its admission is read. The PDFs are
not put in our raw archive (over 3 GB); each row links its archived copy.

**Madrid questions from the bulletins (13 December 2026).** The same way, `md`: the Wayback Machine holds 68 numbers of
the XIII's BOAM (1 to 138, January 2026 the latest; about half are missing). The summary gives number, deputy, group
and subject of every written (PE), plenary (PCOP) and committee (PCOC) question; requests for information (PI) are
not questions and are left out.

**Bulletins cut short in the archive (14 December 2026).** The archive keeps some large bulletins only to their first
1 or 5 MB, and we asked only for the first copy of each: 22 Galician and 2 Madrid numbers could not be opened. Now up
to three copies of each are tried, the fullest first; when all are cut, `src/cut_pdf.py` rebuilds a PDF from the pages
that arrived (the summary is at the front) and the read is marked `partial`.

**Navarra questions from the bulletins (13 December 2026).** The same way, `nc-b`: 112 numbers of the bulletin from
January 2023 to early 2025 (the XI begins in June 2023). Number, subject and asker of every question; an answered one
is listed without asker or date. A question already read from its own archived page keeps that date and link.

### Navarra questions (13 December 2026)

The site answers us with a browser check, so it is never asked. The Wayback Machine holds 165 of the 11th
legislature's written and oral questions (`/es/expedientes/11-YYpes|por-NNNNN`, June 2023 to June 2025), each with its
title, asker and date. `nc` reads each copy once. It is a sample of the legislature, not the list. Petitions for
information (`pei`) are not questions and are left out. Madrid's archived lists are 47 pages of single deputies'
questions, nearly all from 2023, and are not read.

### País Vasco questions (13 December 2026)

The open-data page that gives the bills has a file per type of question too: `_17` oral in plenary (480), `_18` oral
in committee (23), `_19` written (1,132, 9 MB), the whole legislature from May 2024, updated daily, with asker,
group, addressee and the parliament's own subject words, which are classified with the title. Read by `pv` in
tools/esr_questions.py through the free Spanish route. A long file is cut off about every other time, so one without
its closing tag is asked again. The sessions' business in these files links to minutes (`acta`) and to verbatim
committee transcripts with "NAME SURNAME:" heads.

### País Vasco speeches (13 December 2026)

The plenary sittings' report (`/ords/f?p=120:7:...P7_LEGISLATURA,...,P7_FECHA_DESDE,P7_FECHA_HASTA:13,,01.07.2026,31.12.2026`)
answers a plain GET, 50 rows a page; 118 sittings of the XIII from May 2024, every one with a verbatim transcript in
PDF (last column), up to nine days old. `pv` in tools/esr_chamber.py reads each once through the Spanish route.
Heads are whole names in capitals, the chair and the government by their office in Basque. The debate is the item the
chair reads out, usually in Basque. Turns in Basque have no word list and are never found; the gap is the same as for
Basque bill titles. Committees have transcripts too (`/ultimos/c_ultimos_com.html`), not read.

The Corts Valencianes' heads are in ordinary case, alone on their line, so the archived Diaris gave no turns before;
`esr_diario.valencian_turns` cuts them and the few the archive holds are read once more.

### Catalonia in parts

The site is slow (up to a minute and a half a page of 50 on 13 December), and each run starts from the newest.
`ESRQ_CT_FROM="314:120,310"` with `ESRQ_ONLY=ct` reads on from a page. `ESRQ_PAGES` and `ESRC_DOCS` set how many list pages and Diarios a run reads (1,500 and 200 by default); a catch-up between weeklies uses `ESRQ_PAGES=3 ESRC_DOCS=10`.

**Cantabria's debates go back to June 2023 (14 December 2026).** The reader took the first 6 pages of the
Diarios list, which reached only December 2025. The legislature starts on page 22. It now reads until the first
page that holds only the legislature before. Committee sittings printed in parts (`-b-fasc211`) are left out, and
the three Diarios of plenary 36, whose links spell "nº" instead of "no", are read. The lists of Aragón, Castilla y León and
Extremadura were checked the same evening and do not stop short; Andalucía's did (below).

**Common Crawl (14 December 2026): no plenary debate or bulletin we lack.** Each parliament's document folders
were looked up in the 2026 crawls that answered (the index gives many 504s, so a "nothing" is not complete):
Madrid, Navarra and Murcia have no files in any crawl that answered. Galicia has 22 bulletins and Diarios from
mid-April, all held, most of the bulletins cut at 5 MB. The Balearics have 13 plenary Diarios of the XI (2025 and 2026 crawls) and its
bulletins to June 2026, all held; the only files not held are 7 Diarios of the standing committee that sits between
sessions (`diper/DP-11-001` to `007`), which no reader covers. Valencia let the crawler in: its pages are the
leaders' questions to the president, which the Wayback Machine already gives (seven lists opened, 20 questions of the
XI, none on our ground), and no plenary Diario of this legislature. Murcia's, Madrid's, Navarra's and Galicia's live sites answer
the crawler with the same refusals they give us.

**Castilla-La Mancha's weekly questions (14 December 2026).** The question search has no order, so the weekly
run's two pages could miss a new question. It now reads every page of the current year (89 pages in December
2026, about three minutes), and last year's too in January. All 2,225 of the 2026 questions were compared with the
store that evening: none on our ground was missing. The newest questions have no date until the bulletin prints
them (19 that evening); they are asked again until they have one.

**Canarias (14 December 2026).** The parliament has published no plenary transcript after number 118 (12 May
2026): its API, its index page and its home page all stop there. Its file store goes one further: number 119 (13 May) was put at the
usual address on 30 September and is listed nowhere (found 15 December 2026); 120 and ten of the numbers to 135 are 404. The weekly run
now tries the numbers after the API's last. On number 118, which has both, the PDF gave all 103 deputies' turns the API gives.

**Andalucía's debates (14 December 2026).** The Diarios page
shows only the last four, so 5 of the XIII's 16 had been read. Its search by legislature and number range,
with `sinpaginacion=1`, lists them all on one page: 16 for the XIII, 153 for the XII (2022 to March 2026).
`--only an-12` reads the XII. It is not in the weekly run. Aragón's page for earlier legislatures lists no Diarios, and Extremadura's
XI site answered 404 at the address tried (`/publicacionesxi/`).

**Castilla y León's speakers (14 December 2026).** The chair and the Junta speak under their office
(`EL PRESIDENTE (SEÑOR POLLÁN FERNÁNDEZ):`), which the common reader did not know, so their words were added to the
deputy before. `castilla_leon_turns` cuts them apart. On three Diarios every deputy's turn kept its number, so
reading a transcript again corrects the stored speech in place. A stored speech whose own words are not on our
ground keeps its row, with the corrected text and no area. `--only cl-11` reads the XI (2022 to 2026), whose PDFs keep
their numbered addresses; it is not in the weekly run.

**Officers' heads in La Rioja, Navarra and Aragón (14 December 2026).** The same fault, less often: a head whose
brackets run on to the next line, or whose office is in ordinary case, was not known, so a vice-president in the chair
or a minister was added to the deputy before. `officer_turns` cuts them apart. On 18 Diarios of La Rioja, 17 of Navarra
and all 6 of Aragón every turn already known kept its number. All three are read again (`REREAD`).

**Headings still missed (14 December 2026).** A deputy or minister whose office in brackets runs on to the next line
(`EL SEÑOR DOMÍNGUEZ SIMÓN (consejero de Hacienda, ... y / Portavocía del Gobierno):`) is not a turn of their own in
La Rioja. One stored speech was affected that evening.

**The legislature before, back to January 2022 (15 December 2026).** `--only` reads it for `cm-10`, `as-11`, `ri-10`,
`cn-10` (their own sites, same addresses with the older number), `pv-12` (through the Spanish route) and, from the
Wayback Machine's copies, `ib-10` (178 files for 2019-23), `md-12` (144), `ga-11` (150) and `nc-10` (71). Aragón lists
its X and XI on pages of their own (`X-Legislatura.2824`, `XI-Legislatura.3151`: `ar-10`, `ar-11`), and Extremadura's are PDFs by number on
its publications application (`imagen2pub.php?pub=11DSAE5.PDF`: `ex-10`, `ex-11`). Valencia's archive holds five plenary Diarios of 2021-23. These Diarios break many
ministers' heads over two lines, so they are put back together first (`esr_diario.join_heads`). Some Galician PDFs come
out with their letters spaced apart in pypdf; those go through `pdftotext`.

**Balears: sittings of several days (15 December 2026).** The archive holds them as a file a day (`PL-11-002-01.pdf`),
which the reader passed over: sittings 2, 22 and 47 of the XI, ten files.

**Broken heads in this legislature too (15 December 2026).** The same two-line heads were missed in the current Diarios of
the Balears (388 turns in 80), Asturias (253 in 129), Madrid (145 in 25) and Castilla-La Mancha (26 in a sample of 19),
nearly all ministers. `esr_diario.joined_turns` puts them back and keeps every stored turn's number; those four are read once more (`HEADS`).

**Catalonia's XIV (15 December 2026).** The public search lists plenary Diaris of earlier legislatures too
(`cerca-de-documents`, type `PUB_DSPCP`; the XIII and XIV share the value 13). The 110 from January 2022 to March 2024 are in
`config/esr-ct-diaris-14.json` with their deputies' names; `--only ct-14` reads them.

**Questions of the legislature before (15 December 2026).** `tools/esr_questions.py --only` takes `ri-10`, `cn-10`, `cn-10-oral`,
`ex-11`, `ex-10`, `cl-11`, `cm-10`, `as-11`, `cb-10`, `ct-14`, `an-12` and `pv-12`: the same lists asked for the earlier
legislature, keeping what was tabled from 1 January 2022. Castilla y León and Extremadura voted again in 2026, so their XI
also fills 2023 to 2025. Catalonia's search holds the XIII and XIV together (value 13). Extremadura's numbers start again in
each legislature, so the older ones are stored as `ex:11-PREE-3486`. No weekly run reads any of these.
From the Wayback Machine's bulletins: `ib-bopib-10`, `md-12`, `nc-b-10`, `ga-11`. Navarre's X gives no number in its summary,
so a question is stored under its own words (`nc:10/` and a hash of the title), which also matches it to its answer. Galicia's
XI is read with pdftotext, as pypdf spaces the letters of many 2022 files apart.
Aragon (`bases.cortesaragon.es`) put up a certificate on 14 December 2026 from FNMT's new root, "AC RAIZ FNMT-RCM SERVIDORES
SEGUROS G2R", which neither macOS nor Python's list trusts yet: every request fails, and the check is not turned off.
Andalusia's XII is too long for one page (28,906 written questions), so `an-12` asks the same form for what was published in
one month at a time, January 2022 to June 2026.
Extremadura's firewall put a browser check in place of page 71 of its XI's written questions (15 December 2026), after some 70
list pages and their items. It is not answered: `ex:11-PREE` 1 to about 2,100 (July 2023 to February 2025) are unread, and a
check is now a gap that ends the region's run, not the end of a list.
Aragon answers again (15 December 2026, later): FNMT publishes a copy of its new root signed by the AC RAIZ FNMT-RCM already
trusted, now in `config/tls`. Verification stays on. `--only ar-11` reads the X from January 2022 and the XI, from the view
`LegislaturaW`, which lists every legislature's initiatives. `--only an-12-rest` reads the rest of Andalusia's written
questions of December 2023 (the one long page breaks off at 1,574 of 7,296), five at a time.

**Questions without a date (16 December 2026).** 463 were stored without one. Asturias words an urgent question's first step
'entrada iniciativa', which the reader missed; Castilla-La Mancha adds the date to a question's page when its bulletin prints it;
many of Aragon's pages print no signing date, so the date there is now that of the number of the BOCA that published the question.
`--only dates` asks those three again for each question without a date and changes nothing else. Galicia's, Madrid's and Navarre's
are questions known from their answers alone: the bulletin's date there is the answer's, not the question's.
For Galicia `--only ga-dates` finds the day: every item a bulletin admits is listed with its register number, and its text ends with
the register's stamp, in the same order. A question's own register number is in its answer's bulletin, so when the items registered
just before and after it were stamped on one day, that day is its date; otherwise it keeps none. Some kinds of item carry no
stamp, so the items of a run of kinds are counted, and where no count agrees a text is matched by its subject's words (66 of 67
right on three bulletins whose count does agree). Bulletins printed as images give nothing. These are register days; the other Galician dates are the
bulletin's, some two weeks later.
Navarre's answers name the bulletin that first printed the question, with its date: `--only nc-dates` reads that. Madrid's print none.

**Committees, the weekly, and what is left (22 December 2026).**
- **Castilla-La Mancha.** Its committee Diarios are listed in order on `cdiario.php?crono=1&tipo=comisiones` (95 of the XI, July
  2023 to December 2026, each with its date). `cm-com` reads new ones each week and `cm-com-11` the whole legislature; all 95 are held.
- **The Balearic Diputació Permanent.** Its seven Diarios of the XI (`DP-11-001` to `007`) are in no Wayback copy, but Common
  Crawl's CC-MAIN-2026-21 kept them. `ib-diper-11` reads each from its WARC record by byte range (`config/esr-ib-diper.json`).
  No crawl after May 2026 holds any parlamentib.es file.
- **No committee transcripts at all:** Aragón (its Diario page's committee list holds one item, a mislinked bulletin; the XI
  page has plenaries only) and La Rioja (only `dspr-` plenaries).
- **The weekly run read only part of Spain.**
  - The bills step read Valencia sixth of eight, and Valencia's timeouts (371 s on 19 December) spent its 300-second budget
    before the Basque bills and BOPARL. Valencia now goes last.
  - The questions step's 10 minutes reach about eight of its 21 lists, and it always read the same eight. Each list read to its
    end is now noted in `esr_reads` as `q-<key>`, and the next run starts with the one read longest ago.
  - The Diarios step meets the same limit, but the Saturday `esr-chamber-backfill` reads every parliament.
- **Not linked, and why:**
  - Deputies of Galicia's XI who came in after the election (PUY FRAGA, OTERO LAGO) are only in Wikidata's thin list, which never
    takes a speaker named by surnames alone. The Parliament's composition page as the Wayback Machine kept it would give them; the
    Archive was offline.
  - Most of the rest are ministers who are not deputies (Pablo Rubio Medrano in La Rioja), officials and guests, or two people
    with the same surnames (PÉREZ LÓPEZ in Galicia, MORENO GARCÍA in Madrid).
