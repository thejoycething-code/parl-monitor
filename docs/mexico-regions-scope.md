# Mexico: the 32 state congresses

Probed and built on 12 October 2026, from the laptop in London, at low
volume (curl and `src/http.py`, the honest CitizenGO User-Agent with contact,
at least 1.5 s between requests to a host, robots.txt read first). No
CAPTCHA, Cloudflare, Sucuri, Wordfence or Imperva check was solved or
bypassed, no browser User-Agent was used, and no credential found in any
site's code was used. Live runs went into a scratch store, never
`data/parl-monitor.db`. "Measured" means fetched and parsed today;
"reported" means press or search results, not verified on the official site.

Built: `src/mxs_store.py` (tables `mxs_items`, `mxs_reads`, declared in
`db.TABLES`), `tools/mxs_collect.py` (the runner), one reader per state in
`src/ingest/mxs_<state>.py` with shared helpers in `src/ingest/mxs_common.py`,
`src/mxs_edition.py` (a **State congresses** section in the Mexican
edition, through `Country.post_render`, and a DM line through
`Country.notice`), `config/watchlist-mx-states.yaml` (by item key), a step
in `jobs/mx-collect.sh` (the Mexican edition's GitHub job), entries in
`tools/coverage.py`, and `tests/test_mxs.py` on trimmed real pages
(`tests/fixtures/mxs/`).

## Why the states matter

Most of CitizenGO's ground in Mexico moves in the states, not in Congress:
abortion is state criminal law, decriminalised state by state since Mexico
City in 2007 and pushed along by the Supreme Court (2021, Coahuila; 2023,
the federal code); gender-identity recognition, conversion-practice (ECOSIG)
bans, civil unions and equal marriage, advance directives (voluntad
anticipada, the door to euthanasia bills) are state laws. Items found on
our ground in the probe, 2024 to 2026 (measured unless marked):

| State | Items on our ground found in the probe |
|---|---|
| Ciudad de México | abortion decriminalisation and ILE access (Sep, Oct 2024); sex education and pupils' gender identity (Mar, May 2025); hormone treatment in prison (Apr 2025); diversidad sexual budget annex (8 Oct 2026) |
| Jalisco | ILE chapter (11 Sep 2025); repeal of Código Penal arts. 228 ter, 229 (25 Sep 2025); a Ley de Eutanasia y de Muerte Asistida (4 Jun 2026) |
| Chiapas | Ley de ILE de Niñas y Adolescentes (28 Oct 2025); conversion-therapy offence (28 May 2025); self-perceived gender identity (9 Jun 2026); voluntad anticipada (20 Aug 2025) |
| Chihuahua | ECOSIG penal chapter (5 Nov 2024); "Ley para Prevenir el Aborto" and aborto articles (PAN, Apr 2025); voluntad anticipada (Oct 2025) |
| Querétaro | ILE in Código Penal and Ley de Salud; LGBTTTIQ+ law; self-perceived gender identity and the Governor's veto of it |
| Yucatán | two abortion decriminalisation bills (5 Feb 2025); gender identity (Feb 2026); diversidad sexual law (Oct 2025) |
| Sinaloa | Ley de los Derechos de las Personas Trans (6 Mar 2026); voluntad anticipada (Jun 2025); LGBTTTI law approved (May 2025) |
| Oaxaca | hate crimes on gender identity (Aug 2026); ILE punto de acuerdo (Oct 2025); libertad religiosa (Nov 2025) |
| Baja California | voluntad anticipada with Código Penal art. 154 (May 2025); LGBTTTQ+ recognition law (Aug 2026) |
| Tamaulipas | LGBTTTI+ recognition law (Feb 2025, reformed Mar 2026); voluntad anticipada (Feb 2025, Apr 2026) |
| Nayarit | Código Penal on interrupción del embarazo (Jan 2025) |
| Estado de México | voluntad anticipada (Oct 2025); Día de la Libertad Religiosa (Jul 2026) |
| Guanajuato (reported) | abortion decriminalisation rejected again (Jun 2025); equal marriage and an ECOSIG ban approved (4 Dec 2025); bishops' warning on removing "derecho a la vida" from the constitution (Mar 2026) |
| Nuevo León (reported) | Código Penal: abortion not punishable (1 Oct 2025) |
| Puebla (reported) | surrogacy bill (Jul 2025); Supreme Court order on trans minors (Jun 2026) |
| San Luis Potosí, Michoacán (reported) | abortion decriminalised to 12 weeks (Nov 2024; Michoacán's date conflicts) |
| Durango (reported) | abortion decriminalisation pending (Mar 2025); equal marriage sent back to committee |

## The finding that shapes everything: 32 sites, no shared feed

There is no Open States for Mexico. Each congress has its own site, built
by its own contractor: JSON APIs behind JavaScript apps (Sinaloa,
Aguascalientes, Nayarit, Sonora), one big HTML table (Baja California,
Yucatán, Tabasco, Chiapas, Oaxaca, Estado de México, Querétaro), paged
listings (Chihuahua, Quintana Roo, Ciudad de México), JSF or ASP.NET
postbacks (Coahuila, Colima), or PDFs only (Durango, Morelos, Guerrero's
tracker). So the layer is one small reader per state on a shared runner,
store and edition section, as for the Canadian provinces.

**The shared national sources do not replace them** (measured):

- **SIL (sil.gobernacion.gob.mx, Segob).** robots.txt disallows only three
  legislator-profile scripts. The new portal (nsil.gobernacion.gob.mx)
  refuses connections from the UK; the legacy search works (current to 7
  October 2026) but needs a session and SID, and holds only what state
  congresses send to the federal Congress (iniciativas, notifications) and
  federal constitutional declaratorias. No state bills, no per-state count
  of constitutional ratifications. Not read.
- **Orden Jurídico Nacional (ordenjuridico.gob.mx).** Per-state law lists
  with publication and last-reform dates (`despliegaedo2.php?edo=<n>`), but
  stale: the newest last-reform dates were October 2024 (Quintana Roo,
  Nayarit) and January 2025 (Aguascalientes). Not usable weekly.
- **SCJN legislation (legislacion.scjn.gob.mx).** The 403 at the root is
  an IIS directory refusal, not a bot block. The "50 most recent reforms"
  list (`buscador/paginas/wfReformasResultados.aspx`) covers federal and
  state reforms published in the periódicos oficiales, current to 8-9
  October 2026, with decree numbers and extracts; ten to a page, more only
  by ASP.NET postback. **The best cross-state source for ENACTED reforms**;
  not built (phase 2 below). **Re-measured 12 October 2026, evening:** the
  page renders its search form but no results grid, and a search postback
  (Entidad = Puebla, 50 a page) answers "Object reference not set to an
  instance of an object" from `ReformasRecientes.ActualizarGrid`: a fault
  on the Court's side, not a block. **13 October 2026:** the fault came
  from posting without the `q` token the Court's home page puts on the
  link (`wfReformasResultados.aspx?q=78tXSP4D9DqLbEkEfwPY3A==`); with it,
  the Entidad search answers 50 rows. Puebla is read this way (below). bj.scjn.gob.mx (the Buscador Jurídico) loops
  through an Imperva JavaScript check: blocked, not bypassed, and no
  documented public API was found.
- **State periódicos oficiales**: 32 separate gazettes; reached through the
  SCJN list above rather than one by one.
- **datos.gob.mx**: Akamai refuses our User-Agent (403, even robots.txt).
  No dataset of state legislative activity was found by search.
- **Civil society**: GIRE's state abortion tracker sits behind a Cloudflare
  challenge (not bypassed); no live cross-state bill tracker (IMCO,
  Congreso Abierto, Intersecta) was found. INEGI's Censo Nacional de
  Poderes Legislativos Estatales is annual.

**Reachability.** Five hosts do not answer UK addresses at all (Veracruz,
Nuevo León, Guanajuato, Zacatecas, and Michoacán's https site), like the
federal Chamber's. Durango's Wordfence answers "access from your area has
been limited". The Mexican edition already runs on GitHub's (US) runners for
that reason, so the state step runs there too, and asks each unreachable
host's home page once a run (one try, 20 s, robots.txt honoured): the day a
runner reaches one, the edition's coverage line says so and a reader can be
written. **Whether GitHub's runners reach these five is not yet known**
(the store-writing workflow was not dispatched from here).

## State by state

Ranked by CitizenGO relevance (population and activity on our ground) and
source quality. Status: **read** (a reader is built and runs in the job),
**not built** (feasible, deferred, with why), **unreachable** (from the UK;
asked from the runner each run), **blocked** (robots.txt or a bot check).

| # | State | Pop. (m) | Source read (or found) | Format | Fields | Votes per member | robots.txt | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | Estado de México | 17.0 | legislacion.congresoedomex.gob.mx/asuntosparlamentarios/iniciativas, the page's own XHR reply | one HTML list, 4.7 MB, 1,363 items | No., author and group, title, date, committees, status | HTML per decree (votaciondecretos), not read | none (404); legislacion host allows all | **read** |
| 2 | Ciudad de México | 9.2 | ciudadana.congresocdmx.gob.mx/Iniciativa/iniciativas?page=N (the official list stopped 7 Nov 2025) | paged cards, 20 a page; JSON to our Accept header | id, date, title, author, group, committee | none current (one XLSX for 2018-20) | portal: none (404) | **read** |
| 3 | Jalisco | 8.3 | infolej.congresojal.gob.mx: a two-step session search (result_busqueda.php, paginados.php) | HTML fragments | INFOLEJ number, title, date; detail with every step | "Cédula de votación" PDFs (reported) | www: Crawl-delay 10; infolej: none | not built: about 77 s a results page, 17 pages a fortnight; **adopted decrees read through the SCJN** (29 Oct) |
| 4 | Veracruz | 8.1 | www.legisver.gob.mx | unknown | | | could not be read | unreachable; **adopted decrees read through the SCJN** (29 Oct) |
| 5 | Puebla | 6.6 | congresopuebla.gob.mx | Cloudflare managed challenge on every HTML page | | | none | blocked; **decrees read from the gazette, as compiled by the SCJN** (the gazette itself refuses UK connections) |
| 6 | Guanajuato | 6.2 | www.congresogto.gob.mx | unknown | | | could not be read | unreachable; **adopted decrees read through the SCJN** (29 Oct) |
| 7 | Nuevo León | 5.8 | www.hcnl.gob.mx (lists per filer, from search) | HTML lists, gaceta PDFs (reported) | Exp., subject, committee, date, status (reported) | totals in actas (reported) | could not be read | unreachable; **adopted decrees read through the SCJN** (29 Oct) |
| 8 | Chiapas | 5.5 | web.congresochiapas.gob.mx/trabajo-legislativo/trabajo-legislativo | one HTML page, 1.8 MB, a table per legislature | file number, title (author inside), date, stage documents, "Aprobado" | per-sitting PDFs, not read | Joomla system paths only | **read** |
| 9 | Michoacán | 4.7 | congresomich.gob.mx (https times out; the http copy stopped June 2025) | WordPress lists | date, summary, gaceta PDF | | /cem/wp-admin/ only | unreachable; **adopted decrees read through the SCJN** (29 Oct) |
| 10 | Oaxaca | 4.1 | congresooaxaca.gob.mx/iniciativas-acuerdos/segundo.html (a table per year) | HTML table, 1.4 MB | No., date, type, proponent, party, text, committee, status | none found | none (404) | **read** |
| 11 | Chihuahua | 3.7 | www.congresochihuahua.gob.mx/biblioteca/procesoLegislativo.php?pag=N | paged HTML, 10 a page, newest first | Asunto, text, promoventes (party), date, committee, status | none found | names AI and SEO bots only | **read** |
| 12 | Guerrero | 3.5 | sialgro.dcrsoft.com.mx gacetas; a 420-page tracker PDF | HTML per sitting (third-party host) | type, description with author | none found | none / empty | not built; **adopted decrees read through the SCJN** (29 Oct) |
| 13 | Tamaulipas | 3.5 | congresotamaulipas.gob.mx Iniciativas.asp, then ListadoIniciativas.asp per period | HTML table per period | folio, date, title, promoventes (party), committees, status | per-member PDFs per session, not read | Cloudflare preamble, no rules, no signal set | **read** |
| 14 | Baja California | 3.8 | www.congresobc.gob.mx/TrabajoLegislativo/Iniciativas | one HTML table, 3.9 MB | session and doc number, group, type, presenter, outcome, date, text | **HTML per member** (Edocvotacion.aspx, ASP.NET session), not read | none (404) | **read** |
| 15 | Coahuila | 3.1 | /estadistica/iniciativa (PrimeFaces JSF) | 5 rows a page, stateful postbacks | date, origin, ponente (party), subject | per-member PDFs by date (votaciones/dd_mm_yyyy.pdf) | none (404) | not built; **adopted decrees read through the SCJN** (29 Oct) |
| 16 | Sonora | 2.9 | votacion-electronica.api.congresoson.gob.mx/publico/iniciativa | JSON | folio inside the text; no committee or status; only 413 items | no public endpoint | APIs allow all | not built: thin, nothing on our ground found; **adopted decrees read through the SCJN** (29 Oct) |
| 17 | Hidalgo | 3.1 | congresohidalgo.gob.mx/acervo/public/gaceta/<n> | HTML per sitting | label, date, title; author and committee only in PDFs | attendance only | Yoast defaults | not built; **adopted decrees read through the SCJN** (29 Oct) |
| 18 | San Luis Potosí | 2.8 | congresosanluis.gob.mx | Sucuri JavaScript challenge | | | Drupal, Crawl-delay 10 | blocked; **decrees read from the gazette** |
| 19 | Sinaloa | 3.0 | gaceta.congresosinaloa.gob.mx/api/obtenerIniciativas (POST, the page's own JSON) | JSON, one reply, 3.2 MB | id, date, author, committee, both resolutions, approval and publication dates, totals | totals only | gaceta host: none | **read** |
| 20 | Querétaro | 2.4 | legislaturaqueretaro.gob.mx/iniciativas/ over plain HTTP only (the https port refuses connections) | one HTML table | No., title, presenter, PDF; **no date, committee or status** | none found | /wp/wp-admin/ only | congress list not built (plain HTTP); **laws, decrees, acuerdos read from the gazette's index** |
| 21 | Yucatán | 2.3 | congresoyucatan.gob.mx/gaceta/iniciativas | one HTML table since 2015, 1.5 MB | date, presenter (group), turn date, committee; no number | none (acta PDFs) | allows all | **read** |
| 22 | Morelos | 2.0 | congresomorelos.gob.mx documentos-legislativos | Gaceta DOCX/PDF, about four months late | | | /wp-admin/ only | not built; **adopted decrees read through the SCJN** (29 Oct) |
| 23 | Quintana Roo | 1.9 | congresoqroo.gob.mx/iniciativas/?legislatura=XVIII&page=N | paged HTML, newest first | sitting date, status, title, committee, promoters | per-item PDFs, not read | none (404) | **read** |
| 24 | Durango | 1.8 | congresodurango.gob.mx | Wordfence geo block (503) from the UK; answers through the Mexican in-country route (10 December 2026); Gaceta Parlamentaria PDFs | | | CONTRALORIA paths only | bills not built; **decrees read from the gazette**; **forward agenda read through the route** (10 December 2026) |
| 25 | Tabasco | 2.4 | congresotabasco.gob.mx/iniciativas/ | one WordPress table | number, title, committee, presenter, date | per-member PDFs (monthly VOTACIONES files), not read | /wp-admin/ and a cache path | **read** |
| 26 | Aguascalientes | 1.4 | congresoags.gob.mx/LegislativeAgenda/GetPagedData | JSON, paged | agenda number, text, date, committees, resolution | none found | none (404) | **read** |
| 27 | Zacatecas | 1.6 | www.congresozac.gob.mx | unknown | | | could not be read | unreachable; **adopted decrees read through the SCJN** (29 Oct) |
| 28 | Tlaxcala | 1.3 | wp-json/wp/v2/pages?slug=trabajo-legislativo65 | one 1.5 MB WordPress page of tabbed tables | Núm., date, asunto, proponente, expediente | session PDFs | REST allowed | not built; **adopted decrees read through the SCJN** (29 Oct) |
| 29 | Nayarit | 1.2 | utics.congresonayarit.gob.mx/iniciativas/tabla/XXXIV (the app's own JSON) | JSON, one reply | number, text, date, author, committee, status, updated | per-decree PDFs | none (404) | **read** |
| 30 | Campeche | 0.9 | www.congresocam.gob.mx | robots.txt: `User-agent: *` `Disallow: /` | | | everything disallowed | blocked; **decrees and acuerdos read from the gazette** |
| 31 | Colima | 0.7 | /web/www/gaceta/plantilla_datos.php?v=tiniciativas (POST) | HTML fragment | number, text, author (party), committee, status; no date | none found | none (404) | not built; **adopted decrees read through the SCJN** (29 Oct) |
| 32 | Baja California Sur | 0.8 | orden del día RSS only | RSS | | none found | none (404) | not built; **adopted decrees read through the SCJN** (29 Oct) |

**Read from the official gazette instead (adopted acts only): 5 states**
(San Luis Potosí, Campeche, Durango, Querétaro, 12 October 2026; Puebla,
through the Supreme Court's compilation of the gazette, 13 October), see
"Alternative routes" below; with them the layer covers about 58% of
Mexico's population (73 of 126 million), bills for 47% and adopted
decrees for another 11%.

**Read: 13 states** (Estado de México, Ciudad de México, Chiapas, Oaxaca,
Chihuahua, Tamaulipas, Baja California, Sinaloa, Yucatán, Quintana Roo,
Tabasco, Aguascalientes, Nayarit), about 47% of Mexico's population (59 of 126 million). **Unreachable from the UK: 5** (Veracruz, Guanajuato, Nuevo
León, Michoacán, Zacatecas). **Blocked: 4** (Puebla and San Luis Potosí by
bot checks, Campeche by robots.txt, Durango by a geo block). **Not built:
10** (Jalisco, Querétaro, Guerrero, Coahuila, Sonora, Hidalgo, Morelos,
Tlaxcala, Colima, Baja California Sur).

**Every state now has a reader (29 October 2026).** The 14 states with no
congress reader (the five unreachable and the nine not built) are read
through the Supreme Court's compilation of their gazettes, the Puebla route
(`src/ingest/mxs_scjn_gazette.py`, below): **adopted decrees only, never
bills**. So the layer reads bills for 13 states and adopted acts for the
other 19 (the five gazette readers above plus these 14), all 126 million.

Notes on particular readers:

- **Sinaloa, Nayarit, Aguascalientes, Estado de México** read the JSON or
  HTML that each site's own page asks for, with no key; Estado de México's
  page asks with `X-Requested-With: XMLHttpRequest` and we send the same.
  Sinaloa's page loads a reCAPTCHA v3 script, but its API answered without
  any token: nothing was solved or bypassed. If any of them ever demands a
  token, the reader records a gap and stops.
- **Ciudad de México**: the portal answers our client's JSON-first Accept
  header with its own JSON view (behind a CakePHP deprecation notice),
  which also names the committee; the reader reads JSON or HTML.
- **Querétaro** answers only over plain HTTP (its https port refuses
  connections, measured 12 October 2026), and the pipeline fetches nothing
  in the clear (Christopher's audit of 29 August 2026, enforced by
  tests/test_db_state.py). A reader was written and dropped; if the
  Legislature turns https on, it is a one-table reader (with no dates: new
  items would be dated the day first listed).
- **Oaxaca**: on 12 October 2026 `tercero.html` still held the LXV's third
  year (2023); rows whose document is on another legislature's host are
  skipped.
- **Statuses** are the source's own words. Where a source prints a status
  without a date (Chiapas, Tamaulipas, Chihuahua, Oaxaca), a change is dated
  the day a run first sees it. Routine handling (a turn to committee, "se
  toma en consideración") is not shown as a stage move.

## Votes per member

No state reader stores member positions yet. Five states publish them:
**Baja California** (HTML per vote, behind an ASP.NET session cookie),
**Estado de México** (HTML per decree), **Tamaulipas** (per-session PDFs,
page 2 per deputy by party), **Coahuila** (per-session PDFs by date) and
**Tabasco** (monthly VOTACIONES PDFs; the ticks may be glyphs). Chiapas,
Quintana Roo, Tlaxcala and Nayarit publish vote PDFs whose per-member
content was not checked. That is phase 2.

## Taxonomy

The readers classify with the existing `config/taxonomy-es.yaml` for
country `mx` (the federal collector's accent fold, `tools/mx_rollcalls.
classify`), on the title plus the committee. The build itself added no
terms (the terms of 12 October 2026 are below). State titles are mostly descriptive Spanish
("en materia de interrupción legal del embarazo", "identidad de género
autopercibida", "Ley de Voluntad Anticipada"), so the federal list catches
them; **voluntad anticipada** is already there (area 2) and catches the
advance-directive bills. Terms worth proposing for state work: **ECOSIG**
and **esfuerzos para corregir la orientación sexual**, **personas trans**,
**infancias trans**, **diversidad sexual y de género**, **Ley Agnes**,
**crímenes de odio**, **violencia vicaria**. **Applied 12 October 2026**
(Chris: "Add the Mexico and Italy keyword terms too", then "violencia
vicaria" after all) in `docs/keyword-taxonomy-es.md` v0.3: ECOSIG, the
"esfuerzos para corregir" forms, "personas trans", "infancias trans" and
"Ley Agnes" were already in the list (tagged mx or shared), so nothing was
duplicated; "diversidad sexual y de género" is already filed at tier 2 by the
shared "diversidad sexual" (all 9 state items carrying it) and was not
promoted; "crímenes de odio" and "crimen de odio" joined area 7 at tier 2
(2 state items gain area 7) and "violencia vicaria" area 9 at tier 2 (11
state items gain area 9, 0 false positives), both shared on measurement.
`tools/mxs_collect.py` reads `config/taxonomy-es.yaml` through
`tools/mx_rollcalls.classify` (the accent fold), so it picks the terms up
with no code change; `--reclassify` re-derives stored rows offline.

## Edition

The Mexican edition (fortnightly, `src/editions/mx.py`) gains a **State
congresses** section before the Watchlist: items on our ground new in the
fortnight, older items with a dated stage, and decrees, each headed with its
state and key, with the source's status in its own words, under the same
noise rules (`config/edition-noise-mx.yaml`). A line under it says which
states were read cleanly, which with gaps, and which not and why. The DM
gains one line when there are state items. A watched item is keyed in
`config/watchlist-mx-states.yaml` ('<state>/<source id>').

## Shared files touched

`src/db.py` (two names in `TABLES`, one `ensure_schema` call),
`src/editions/mx.py` (post_render, notice, coverage line),
`jobs/mx-collect.sh` (one step), `jobs/mx-weekly.sh` (a comment),
`.github/workflows/mx-weekly.yml` (timeout 75 to 95 minutes, summary grep),
`tools/coverage.py` (two feeds, one step heartbeat "MX states"),
`docs/country-parity-handover.md` (the regional row).

## Phase plan

1. **Done (12 October 2026):** 13 readers, the store, the edition section,
   the job step, tests.
2. **Next:** ~~the SCJN "recent reforms" list for enacted state reforms~~
   (done 29 October 2026 for the 14 states with no reader, below; the other
   18 could use it as a cross-check); Baja California's and Estado de
   México's per-member HTML votes; Chihuahua's full export for stage moves;
   Jalisco (INFOLEJ, run on its own clock, perhaps every fourth week).
3. **Then:** the vote PDFs (Tamaulipas, Coahuila, Tabasco), Tlaxcala and
   Colima, Guerrero's gacetas.
4. **If a runner reaches them:** Veracruz, Guanajuato, Nuevo León,
   Michoacán, Zacatecas, Durango (the step asks each run and says so).

## Waiting on Chris

1. **Blocked states.** Puebla (Cloudflare) and San Luis Potosí (Sucuri)
   answer bot checks; Campeche's robots.txt forbids every crawler. Chris
   asked (12 October) to email all three, handled separately, and to
   prepare alternative routes: San Luis Potosí and Campeche now come from
   their gazettes (adopted decrees), and Puebla (13 October) from the
   SCJN's compilation of its gazette (below).
   Durango's block is by region; its gazette is read meanwhile, and since
   10 December 2026 its Congress's gacetas through the Mexican in-country
   route (docs/geo-routes.md; "Forward agenda" below).
5. **Campeche's legislation portal.** legislacion.congresocam.gob.mx is a
   separate Joomla host of the Congress whose robots.txt allows everything
   but /administrator/, /bin/, /cache/ ... (read once, 12 October). It was
   NOT read: it belongs to the Congress whose main site disallows all
   crawlers, and the access request should ask whether the Disallow is
   meant to cover it. If the Congress says it may be read, it is a likely
   source of the laws and their reform history.
2. **Whether to run from a Mexican address** (a VPN exit on the Mini) for
   the five unreachable states, if GitHub's runners cannot reach them
   either. Not done: a decision for Christopher.
3. ~~The proposed state terms~~: applied 12 October 2026 (taxonomy-es v0.3,
   above), "crímenes de odio" and "violencia vicaria" included; nothing left
   proposed after the 13 October round.
4. **Tamaulipas' robots.txt** carries Cloudflare's content-signal preamble
   reserving "ai-input" where a signal says no; no signal is set today.
   Our use is a keyword filter, with the free session judge reading titles
   later; flagging it in case a signal is ever set.

## Alternative routes for the closed congresses (12 October 2026)

Chris, 12 October 2026, on Puebla, San Luis Potosí and Campeche: "Email all
three and prepare alternative methods too". The emails are handled
separately. This section is the alternative routes: official sources on
**other hosts** that carry the congresses' output, probed from the laptop
with the honest User-Agent, robots.txt read first, at least 1.5 s between
requests, at low volume. **No request went to a blocked congress site**
(the one exception, below, is a single robots.txt read of a separate
Campeche host, which was then left alone), and no bot check was solved or
bypassed. A gazette carries what a congress **adopted** (decrees, laws,
acuerdos), not bills in passage: the edition's State congresses section
shows these items with "(from the official gazette)" in their line, and the
coverage line names the state the same way.

### Built: five gazette readers (same step, store, taxonomy and clock)

| State | Source (official gazette) | robots.txt | Method | Measured 12 October 2026 |
|---|---|---|---|---|
| San Luis Potosí | periodicooficial.slp.gob.mx (Dirección del Periódico Oficial, Secretaría General de Gobierno) | `User-agent: *` / `Disallow:` (all allowed) | the consulta page's own JSON: `/api/publicacion/busqueda/filtro/gt` with the date window and `autoridadId=287` ("Congreso del Estado"); one request a run; no key or token (the page loads reCAPTCHA's script, the API asks for no token) | 34 decrees 10 Aug to 9 Oct 2026; 381 since Sep 2025, among them Decreto 0548 "Día de la Libertad Religiosa" (4 Jun 2026) and Código Familiar reforms. Live run: 26 decrees from 7 Sep |
| Campeche | periodicooficial.campeche.gob.mx/sipoec/public (SIPOEC, Secretaría de Gobierno) | none (404) | the site's own full-text search (`documentos_avanzada?inicio&fin&contenido`) for "Palacio Legislativo" and "SECCIÓN LEGISLATIVA" (about 30 s each), then each edition's PDF (`getDocumento/<id>` gives the path), kept only when its masthead says SECCIÓN LEGISLATIVA, split into DECRETO / ACUERDO blocks with their number and first operative words; at most 35 days and 12 PDFs a run (300 KB to 2 MB each) | 11 legislative editions 1 Aug to 12 Oct, e.g. Decreto 285 (constitutional reform of arts. 30, 32, 102, 104, 121, 4 Sep 2026). Live run: 4 acuerdos from 7 Sep, about 90 s |
| Durango | periodicooficial.durango.gob.mx (Secretaría General de Gobierno) | none (404) | the home page lists the 12 newest editions; each edition page prints its contents as an HTML table (Asunto, Número, Contiene, page); the DECRETO rows are kept | Decretos 442 to 446, 17 Sep to 8 Oct 2026 (session opening and closing, municipal revenue laws). Reachable from the UK, unlike the Congress |
| Puebla (13 October) | legislacion.scjn.gob.mx, the Supreme Court's "Sistema de Consulta de Ordenamientos" (Centro de Documentación y Análisis, Archivos y Compilación de Leyes), which compiles the Periódico Oficial del Estado de Puebla | none (an IIS 404); the honest UA is answered, no challenge | "Búsqueda de las 50 reformas más recientes" (`wfReformasResultados.aspx?q=78tXSP4D9DqLbEkEfwPY3A==`, the token its home page links), then one postback of the page's own form with Ámbito ESTATAL, Entidad PUEBLA, 50 a page; no cookie needed. DECRETO and DECLARATORIA rows are kept, less reglamento decrees (save the Congress's own Reglamento Interior), municipal acts and the Executive's own decrees | 50 rows 2 Jul to 2 Oct 2026; 38 kept as the Congress's, 3 on our ground (Ley para el Acceso de las Mujeres a una Vida Libre de Violencia, 10 Aug); also the constitutional declaratoria of 15 Jul. Runs a few weeks behind the gazette. Live run 13 Oct: 38 listed, 0 gaps |
| Querétaro | lasombradearteaga.segobqueretaro.gob.mx ("La Sombra de Arteaga", Secretaría de Gobierno), **over HTTPS** | none (404) | the annual index PDF (`getfile.php?p1=indice-2026.pdf`, 1.4 MB, one request a run) lists every edition's acts by issuing authority; the acts under PODER LEGISLATIVO are kept (laws, decrees, acuerdos and exhortos) | 84 legislative acts in 2026 to P. O. No. 80 (2 Oct), e.g. "Ley que reforma el artículo 43 de la Ley de los Derechos de Niñas, Niños y Adolescentes" (28 Aug) |

Keys sit under `po/` (`slp/po/20020`, `cam/po/LXV/decreto/285`,
`dgo/po/decreto/445`, `qro/po/2026/66/4`, `pue/po/scjn/<12 hex>`, a hash of
ordinance, date and operative words since the Court numbers no reform), so gazette items never collide
with congress items if a congress later lets us in, and the edition knows
them by `mxs_store.GAZETTE_PREFIX`. Classification is taxonomy-es (mx) on
the title, as for every state; status is "Publicado en el Periódico
Oficial", dated by the edition. Tests: `tests/test_mxs.py` GazetteTests,
on trimmed real replies (`tests/fixtures/mxs/slp_gazette.json`,
`cam_search.html`, `cam_po2731ss.txt`, `cam_po2748ss.txt`, `dgo_home.html`,
`dgo_periodico.html`, `qro_indice.txt`, `pue_scjn_form.html`,
`pue_scjn_reformas.html`).

### Puebla: read through the Supreme Court (13 October 2026)

Chris, 12 October 2026: "Find an alternate method" for Puebla. Probed
politely from the laptop (honest UA, robots.txt first, 1.6 s between
requests); no request to congresopuebla.gob.mx's pages, no bot check
touched:

| Rank | Candidate | Gives | Fresh | robots / terms | UK | Runner (likely) | Result |
|---|---|---|---|---|---|---|---|
| 1 | **SCJN, 50 most recent reforms, Entidad PUEBLA** (legislacion.scjn.gob.mx) | adopted decrees and declaratorias: ordinance, gazette date, category, edition, operative words | to 2 Oct 2026 (acuerdos), 10 Aug (decrees): weeks behind | no robots.txt (404); public, no login | yes | yes, if Imperva in front does not challenge datacentre addresses; a refusal is a recorded gap | **BUILT** (`src/ingest/mxs_pue_gazette.py`). The 12 October server fault came from posting the form without the page's `q` token; with it the Puebla search answers |
| 2 | Congress's own gacetas (www.congresopuebla.gob.mx/docs/LXII/GACETAS/...) | the order of business, i.e. bills | monthly | same host as the Cloudflare challenge | not tried | not tried | **not used**: the host the Congress chose to put behind a bot check; whether its PDFs may be fetched is a question for the access request, not for us to test |
| 3 | micrositios.congresopuebla.gob.mx | answers (an 11-byte page, robots 404), no challenge | | the Congress's own host | yes | ? | **not used**: no listing of legislative work found on it (one committee PDF by web search); also the Congress's host |
| 4 | Periódico Oficial, Orden Jurídico Poblano, puebla.gob.mx, datos.puebla.gob.mx (52.185.229.130) | the gazette itself | | | refused | unknown | the step no longer probes the gazette (Puebla has a reader); re-measure by hand if the SCJN route fails |
| 5 | Wayback Machine (archive.org availability API) | delayed copies of the gazette | | allowed for low volume | yes | yes | **empty**: no capture of periodicooficial.puebla.gob.mx at all |
| 6 | plataformadigital.congresopuebla.gob.mx | | | | Cloudflare 522 (origin down) | | dead |
| 7 | ITAIPUE (itaipue.org.mx) | transparency obligations | | | refused | unknown | dead from the UK |
| 8 | PNT / SIPOT; datos.gob.mx | | | Cloudflare / Akamai refuse | | | as on 12 October |
| 9 | Orden Jurídico Nacional | per-state lists | stale (2024-25) | | | | not weekly |

Official X / Facebook / YouTube / Telegram accounts were not used (no API
we hold; a YouTube feed gives session videos, not decrees).

The SCJN route also answers for every other state (Entidad 1 to 32): a
cross-state source of enacted reforms for phase 2, and a cross-check for
the four direct gazette readers.

### Other probes

- **datos.slp.gob.mx**: a CKAN portal; robots.txt disallows /api/ (and
  asks Crawl-delay 10). The gazette's JSON is better and allowed; the
  portal was not searched further.
- **datos.campeche.gob.mx**: a Tomcat error page; no portal.
- **datos.gob.mx**: Akamai refuses our User-Agent (as measured earlier).
- **Jalisco** (slow INFOLEJ, not built): its gazette
  (periodicooficial.jalisco.gob.mx) does not answer UK connections; the
  step now asks its home page from the runner each run.
- **Durango**: the Congress's geo block is unchanged; the old probe of the
  Congress's home page is replaced by the gazette reader.
- **Querétaro**: the Legislature's own list is still plain HTTP only; the
  gazette index covers adopted acts over HTTPS.

### Contacts for the access requests (found by web search, 12 October 2026;
the congress sites themselves were not opened, so these are as reported)

- **San Luis Potosí**: the Congress's "Solicitud de Información" page
  (congresosanluis.gob.mx/contacto/solicitud-de-informacion) gives the
  Unidad de Información Pública at Vallejo 200, Edificio Juárez, tel. (444)
  144-1500 ext. 1534, and the address unidadtransparenciaslp@gmail.com.
- **Campeche**: no transparency address found; the legislation portal
  names procesoslegislativos@congresocam.gob.mx (Dirección de Control de
  Procesos Legislativos), and archivo@congresocam.gob.mx (historical
  archive) also appears.
- **Puebla**: no verified address; an old transparency directory
  (micrositios.congresopuebla.gob.mx/old_site/Transparencia/
  directorio_transparencia.php) gives a "transparencia@" address whose
  domain was cut off in the search snippet; staff addresses use
  @congresodepuebla.mx. Switchboard (222) 372-1100; the PNT is the formal
  route.

## Forward agenda (regional_agenda, 16 October 2026)

`src/regional_agendas/mx.py` reads what each congress has BOOKED (the next
sesión and its orden del día, committee meetings and their subjects) into
`regional_agenda`, through the shared collector
(`python3 tools/regional_agenda.py mx`). Region codes are
`src/mxs_store.STATES`'s. Every route was probed live from the laptop on 16
October 2026, robots.txt read first, honest User-Agent. Not wired into any
job (and no GitHub workflow was touched).

Mexican congresses rarely publish anything ahead: the orden del día appears
a day or two before a sesión (often only on the day), and few have a
calendar. Expect a handful of rows a week.

| State | Route | Format | Reaches | robots.txt | First run (16 Oct) |
|---|---|---|---|---|---|
| Yucatán | `congresoyucatan.gob.mx/` "Agenda de actividades" table (plenary and committee sesiones with a link to each gaceta page), then the gaceta page's "Orden del Día" PDF | HTML + PDF (pypdf; roman points, lettered "asuntos en cartera") | sesiones are listed from about the day before | allows all (`Disallow:` empty) | nothing after 15 October (that day's orden held "Código Mariposa", on our ground: perinatal loss) |
| Jalisco | `www.congresojal.gob.mx/agenda-parlamentaria/mes/YYYY-MM` (Drupal calendar), one page a month in the window | HTML | entries posted a day or two ahead; no subjects (booked slots only) | `Crawl-delay: 10` (honoured) | nothing after 16 October bar press events, which are left out |
| Chihuahua | `www.congresochihuahua.gob.mx/sesiones.php` ("Próxima Sesión": date, time, title) and `ordenDia.php` | HTML | the next sesión | names AI and search bots only; others allowed | 1 booked sesión (20 October, 11:00); its orden del día holds only the standard headings, so it is "to be announced" |
| Quintana Roo | `www.congresoqroo.gob.mx/agenda/` (weekly committee agenda: date, time, committees, subjects) and the newest `/ordenesdia/<id>` linked from the home page | HTML | the current week; the orden del día on the day | none found (404) | nothing after 13 October |
| Baja California Sur | `www.cbcs.gob.mx`: the period's "Orden del Día" category (linked from the home page; one Joomla article a sesión) and each article in the window | HTML | the article is posted before the sesión | none found (404) | nothing after 15 October |
| Durango (10 December 2026, through the Mexican in-country route) | `congresodurango.gob.mx/gacetas-de-la-lxx-legislatura/` and `/comision-permanente/` (TablePress tables: number, date, PDF), then each gaceta in the window: its "CONTENIDO" page (the orden del día's points with their pages; the orden del día page itself is an image) | HTML + PDF (pypdf) | a gaceta is posted on the day of its sesión, so a sesión shows from that day only | CONTRALORIA paths only | 10 December: nothing from that day (newest gacetas 259 to 262, 9 December); read as on 8 December, five gacetas (258 to 262), 59 points (gaceta 258: 21, among them a children's protection bill; 262: 4) |

Not read, and what was tried (each region's note says it every run):

- **Ciudad de México**: `www.congresocdmx.gob.mx` presents a certificate for
  another name, so its robots.txt cannot be read and nothing there is
  fetched; the citizen portal (`ciudadana.`) answered 500 and has no
  sesiones view.
- **Estado de México**: `asuntosparlamentarios/sesiones` and
  `reuniones/legislatura` list sesiones and committee meetings only once held
  (newest 8 October, with votes); the Gaceta follows the sitting.
- **Veracruz, Guanajuato, Nuevo León, Michoacán, Zacatecas**: no answer to
  UK addresses. jobs/mx-collect.sh runs on GitHub's runners, where they may
  answer, but no capture could be obtained legitimately to verify a parser,
  so no reader.
- **Puebla** (Cloudflare challenge), **San Luis Potosí** (Sucuri challenge),
  **Campeche** (robots.txt Disallow: /): blocked, never bypassed. **Durango**
  (Wordfence's country block) is read through the Mexican in-country route
  since 10 December 2026 (table above): a geographic block may be routed;
  a challenge never is. No page read through the route showed one. Its
  `calendario-de-actividades` is the legislative years only, and the
  Congress's `events/?ical=1` feed answered empty.
- **Querétaro**: plain HTTP only.
- **Sinaloa**: `/orden-del-dia/` is an iframe of the gaceta app
  (`gaceta.congresosinaloa.gob.mx/#/hoy`, AngularJS with socket.io); its
  public endpoint for the day's orden was not identified (the services found
  are the app's admin ones, never called).
- **Chiapas**: the sesiones page (1.8 MB) lists a sesión with its orden del
  día only from the day it is held.
- **Tamaulipas, Baja California, Nayarit** (TLS timeouts, robots.txt
  unread), **Colima** (certificate does not verify), **Sonora**
  (`congresoson.gob.mx` does not resolve), **Coahuila** (the www host is a
  parked domain): nothing fetched.
- **Tlaxcala**: the sesiones page carries injected gambling spam and lists
  past sesiones only; not read.
- **Oaxaca, Tabasco, Hidalgo, Guerrero, Morelos, Aguascalientes**: their
  pages list sesiones, actas or gacetas after the sitting; Aguascalientes'
  "agenda legislativa" is the list of iniciativas (its home page is 17 MB).

Live run (16 October 2026, scratch store): 5 of 32 states read, 1 item (to
be announced), no gaps; 54 s wall time. THROTTLES: Jalisco 10 s (its
Crawl-delay), the others 2 s.

## The other 14 states through the Supreme Court (29 October 2026)

Chris, 29 October 2026: "fill all gaps we can including exploring
alternative methods". The Puebla reader's route, generalised:
`src/ingest/mxs_scjn_gazette.py` posts the same page's own form (the page's
hidden ASP.NET fields, Ámbito ESTATAL, 50 a page) with the state's Entidad
value from the form's own option list, and keeps the same rows (DECRETO and
DECLARATORIA, less reglamentos, municipal acts and the Executive's own
decrees), keyed `<state>/po/scjn/<12 hex>`. Nothing the Puebla reader does
not already do: two requests a state (the page, then its postback), no
cookie, no paging. The legislature is left empty (the Court does not print
it). States, in run order after every other reader (so a spent clock costs
these first): Veracruz, Guanajuato, Nuevo León, Michoacán, Zacatecas (the
five unreachable congresses), then Jalisco, Coahuila, Sonora, Hidalgo,
Morelos, Guerrero, Tlaxcala, Colima, Baja California Sur.

**What these rows are.** What each Congress ADOPTED and the gazette
published, weeks after the vote (the Court's compilation runs a few weeks
behind the gazette). Never a bill in passage. The edition marks them "(from
the official gazette)", as for Puebla, and the coverage line names each
state that way.

**Measured from the Mini, 29 October 2026** (robots.txt 404 re-read; the
honest User-Agent; at least 2.5 s between requests to the Court, set by the
reader on the run's client, Puebla included; a scratch store, never the
published one): 14 of 14 states read, 0 gaps, **342 adopted decrees**
listed since 1 September 2025 (the 50 newest reforms a state, less the
non-legislative rows), **18 on our ground** by taxonomy-es (mx): Coahuila 8
(chiefly the Ley de Acceso de las Mujeres a una Vida Libre de Violencia and
the Ley de Protección a la Maternidad), Morelos 2 (Código Penal on acoso
sexual; lactancia materna), Guerrero 2, and one each in Michoacán, Jalisco,
Sonora, Hidalgo and Tlaxcala. Per state: Veracruz 26, Guanajuato 4, Nuevo
León 10, Michoacán 16, Zacatecas 34, Jalisco 44, Coahuila 32, Sonora 10,
Hidalgo 15, Morelos 36, Guerrero 43, Tlaxcala 15, Colima 32, BCS 25; newest
publication dates 1 September (Coahuila, Tlaxcala) to 23 October 2026
(Guerrero). **Run time: 193 s** for the 14 (about 14 s a state, the Court
answering 0.5 MB a reply), inside the step's own 15-minute clock
(`tools/collector_budget.sh 900`).

**Where it runs.** In the existing step of `jobs/mx-collect.sh`, on GitHub's
runner, with Puebla. The Court answers both the Mini (29 October) and
GitHub's runner (Puebla read cleanly there on 24 October: "2 listed, 0
gaps"). The Mini would be the better home in principle (a UK address the
Court is known to answer), but Mexico's Mini job (`jobs/mx-weekly.sh`) is a
no-store clock that dispatches the GitHub run and the edition renders there,
so moving the step would mean a store-writing Mini job for Mexico: left to
Christopher. If GitHub's runner is ever refused, the step records a gap per
state and the Mini is the fallback.

**The probes stop for these states.** `PROBE` asks an unreachable
congress's home page only while the state has no reader; the five now have
one. GitHub's runner reached Nuevo León's and Zacatecas' congresses and
Jalisco's gazette on 24 October 2026 (the reasons are kept in
`tools/mxs_collect.CONGRESS_NOT_READ`): a congress reader for bills there
is still a next step, and would replace the gazette route for that state.

Tests: `tests/test_mxs.py` (the form's Entidad options, the Veracruz
postback on a trimmed, gzipped real reply `ver_scjn_reformas.html.gz`,
wiring, a missing grid as a gap).
