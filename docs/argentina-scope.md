# Argentina: scoping the National Congress monitor

Probed live on 9 October 2026 from the laptop (BT broadband, London), with
two checks from a GitHub runner (the read-only `probe-hosts.yml`). Every
number below was measured, not estimated. Raw responses are archived under
`data/raw/2026-10-09/` (`ar-rollcalls_*` from the collector, `ar-probe_*`
from the hand probes). National Congress only; the provincial legislatures
are listed at the end for later.

## Decisions already taken (Christopher)

- **Own edition**, delivered to Christopher alone (Slack DM), as the US is.
- **Shared taxonomy concept, separate Spanish file.** `config/taxonomy.yaml`
  and every existing taxonomy file stay untouched. The Spanish term list is
  PROPOSED below; `config/taxonomy-es.yaml` is generated only after
  Christopher approves it. Spain and Mexico are being scoped in parallel, so
  the list marks which terms are Argentina's own.
- **Congress first** (Diputados and Senado); provincial legislatures later.
- **Mac Mini first**, GitHub Actions as the backup. No new paid services.
  Nothing is posted publicly anywhere.

## The finding that shapes everything

**Two things are true at once, and both point the same way as Germany.**

1. **The English taxonomy is blind to Argentine Spanish.** Run unchanged over
   every Senate roll call of 2024, 2025 and 2026 (327 actas, each with the
   extracto of the expediente it voted on), `config/taxonomy.yaml` matched
   **0**. Over the 2,000 most recent Diputados expedientes (5 June to
   6 October 2026) it matched **3**, every one on the acronym `LGBTIQ`.
2. **Roll calls are almost never on our ground.** With the proposed Spanish
   terms, 2 of the 327 Senate actas matched at tier 1, both on one bill (the
   Penal Code offence of abducting or selling children, July and August
   2024, area 12). Read by hand, the 165 distinct subjects voted on in three
   years are the economy (Ley de Bases, the labour reform, the budget),
   decrees, nominations, treaties, the juvenile justice regime and university
   funding. **Nothing on abortion, gender, euthanasia, ESI or religious
   freedom reached a recorded Senate vote in 2024-2026.**

So, as in the Bundestag, the issues we campaign on move through the
**expedientes** (bills, resolutions and declarations filed by members, most
of which never reach the floor), not through the roll calls. The register is
where the Spanish terms find things: **32 of those 2,000 Diputados
expedientes matched a tier-1 term (59 at any tier)**, and read by hand about
29 of the 32 are on our ground: two euthanasia bills, six expedientes on
Argentina's adherence to the Geneva Consensus Declaration, ESI, conversion
therapy, trafficking and the sex-work fight, children on social media.
Roll calls still matter for the 5CA (who voted how, when something does
reach the floor), and the Senate's are complete and free.

## What Argentina publishes

### Senate roll calls: works today, open, no key

- `www.senado.gob.ar/votaciones/actas`: every roll call of a calendar year on
  one page. The default is the current year; a plain form POST
  (`busqueda_actas[anio]=2025`, no token, no cookie) picks another. Measured:
  **2024: 91 actas over 9 sitting days; 2025: 97 (95 with a detail page)
  over 10; 2026: 139 over 13 sitting days, the last on 24 September.** Each
  row gives the date, the acta number (it restarts every session), the title,
  the expedientes and Orden del Día voted on (as links), the vote type (`EN
  GENERAL`, `EN PARTICULAR`, ...), the result in the Senate's own words
  (`AFIRMATIVO` 281, `NEGATIVO` 35, `EMPATE` 5, `CANCELADA LEV.VOT.` 4,
  `CANCELADA` 2 across the three years), the majority required, a PDF and a
  video link. The page is 0.5 to 0.9 MB and takes 7 to 21 seconds.
- `/votaciones/detalleActa/<id>`: **every senator's position on one page**:
  name, bloc, province and `AFIRMATIVO` / `NEGATIVO` / `ABSTENCIÓN` /
  `AUSENTE`, plus the four totals and the time of the vote. 147 to 167 KB,
  2 to 6 seconds. 23,400 positions stored for the 327 actas (72 each; 262 of
  them blank, 261 on cancelled votes and one on an ordinary one, stored
  as NULL rather than invented).
- **Sitting senators carry a link with the Senate's own ID**
  (`/senadores/senador/540`); **former senators are printed without one**
  (21 of 72 on a June 2024 acta). They are resolved by exact name, accents
  folded, against the Senate's historic roster
  (`/micrositios/DatosAbiertos/ExportarListadoSenadoresHistorico/json`,
  1,380 terms back to 1924, 960 KB, the same IDs), narrowed by the term that
  covers the vote's date when a name has several IDs. **All 94 senators who
  voted in 2024-2026 resolved; none was dropped.** A name that matches no
  single ID would be dropped and recorded as a gap, never stored under a
  guess.
- **The two rows without a detail page** (28 November 2025, the swearing-in
  of the senators elected in October) are stored with their totals unknown
  and `has_detail = 0`, pointing at the PDF.
- Quirk: **the Senate resets connections now and then.** 10 of about 450
  requests in the backfill got `Connection reset by peer` (4 detail pages, 6
  expediente pages); every one answered on the next run. The collector
  records a gap, stores nothing for a refused acta, and re-reads it next time.
- `www.senado.gob.ar/robots.txt` disallows only the archive.org bots.

### Senate expedientes: the voted ones work; the full list needs phase 2

- `/parlamentario/comisiones/verExp/<n>.<yy>/<origin>/<type>`, linked from
  every acta: the extracto (the summary), the origin, the type, the
  **Diputados number when the bill came from there** (`Exp. HCD: 10-PE-24`),
  committees, the Orden del Día and **the law number once sanctioned**.
  102 expedientes behind the 327 actas: 40 `PE/AC` (executive nominations),
  27 `S/PL` (senators' bills), 9 `CD/PL` (bills from Diputados), 8 `PE/PL`,
  8 `PE/DC` (decrees), and 10 others; 9 carry the Diputados crosswalk and 19
  a law number. The page's summary table never closes its cells.
- **The full list of Senate expedientes is a session-bound search.**
  `/parlamentario/parlamentaria/fechaMesa` (POST with a Symfony CSRF token
  and a session cookie, 10 rows a page, paged by `?page=N` within the
  session) answered for September 2026: the newest senators' expediente
  on 30 September 2026 was **S-1725/26**, so about 1,700 had entered in
  2026 by then. Each row: number, type (PL, PC, PR, PD ...),
  origin, entry date and the extracto with the author's name. It works with
  curl and a cookie jar; `src/http.py` has no cookie support, so it is phase
  2 (a small cookie-aware POST, not a workaround: the form is public and
  the token is in the page).
- The Senate's open-data page (`/micrositios/DatosAbiertos/`) has **no votes
  and no expedientes dataset**: senators (current, 72, JSON; historic),
  committees, the asuntos entrados (one PDF link per session), the bulletin
  (whose JSON has trailing commas and does not parse) and administrative
  data.

### Diputados register of expedientes: works today, open, no key, rationed

- `datos.hcdn.gob.ar` is a CKAN portal with 31 datasets. **"Proyectos
  Parlamentarios"** is updated daily (last on 7 October 2026): **114,869
  expedientes from 2008 to the Trámite Parlamentario of 6 October 2026**
  (period 144, TP no. 150), each with HCDN's own ID, the title (a full
  sentence that IS the summary), the date, the Diputados number
  (`5346-D-2026`), the Senate number when it came from there, the type (LEY,
  RESOLUCION, DECLARACION, MENSAJE) and the first author. September 2026
  alone: 652 (320 resolutions, 164 bills, 163 declarations, 5 executive
  messages).
- Read through CKAN's datastore SQL endpoint
  (`/api/3/action/datastore_search_sql`), JSON, no key. The resource
  downloads (`.../download/proyectos_parlamentarios2.6.csv`) timed out four
  times out of four and are not used.
- **The host turns clients away.** It stopped accepting connections from
  the laptop five times on 9 October (04:11-04:21, 04:23-04:40, 04:55 to
  about 05:55, 06:00 to about 06:50, and again at 06:53 UTC) while a GitHub
  runner was answered.
  The first four blocks came straight after a request that hung past a
  minute: the CSV download, two aggregate queries, a sorted query over two
  and a half years, and a 2,000-row page with an OFFSET. But between blocks
  fewer and fewer requests got through (four, then two, then one each time),
  and the fifth came on the SECOND request of a retest at 06:50: October 2026
  (73 rows) answered, then September 2026 hung, the same one-month query
  that had answered in 2.9 seconds at 04:09. So it is not query weight alone:
  after a morning of probing, the laptop's address got about one request
  per block. A fresh address got about twenty-five before its first block.
  None of this is documented anywhere.
- So the collector reads the register **one calendar month per request, no
  ORDER BY, no OFFSET, at most 7 months a run (8 requests with the members),
  one every 20 seconds, newest month first, and stops at the first
  refusal**. The weekly re-reads the last 45 days (three months) and then
  walks the backfill a month further back with each spare request: March
  2024 is reached after about eight Saturdays. Measured: 2,000 expedientes
  (5 June to 6 October 2026) read in the one page that answered before the
  fourth block, and October 2026 (73) by the month query before the fifth.
  The month-window code is tested offline; live it has read one month. The
  first Saturday's run, from the Mini's address, is the real test: it asks
  for up to seven months and then the roster, and a normal week afterwards
  needs four requests (three months and the roster). Superseded on 21
  October 2026: the Mini is answered ONE request a run, so the run makes
  one (the roster when due, else a missing watched expediente, else a
  month of the register); see "The Diputados roster first" at the end.
- Members: dataset "Legisladores", resource "Diputados": 2,168 rows, one per
  bloc spell, with HCDN's ID (`HCDN3166`), district, mandate and bloc dates.
  **257 sitting diputados** (one open bloc spell each), in one request.
  Quirk: **the datastore drops accented capitals from bloc names**
  ("UNIN POR LA PATRIA", "INNOVACIN FEDERAL"); the "Composición Actual"
  resource spells them right but carries no ID. Stored as served; a bloc
  name is display text, never a key.
- No `robots.txt` (CKAN answers 500).

### Diputados roll calls: BLOCKED

- **`votaciones.hcdn.gob.ar`**, the only place HCDN has published nominal
  votes since 2019, **never completed a TLS handshake**: from the laptop
  (TCP connects, then nothing for 60 seconds, on 443 and on 80) and from a
  GitHub runner (`_ssl.c:999: The handshake operation timed out`, twice).
  `www.hcdn.gob.ar`, on the same network, answers at once. Whether it is a
  geographic restriction or simply down is not known from here.
- The CKAN datasets "Votaciones Nominales" stop at **período 137 (2019)**;
  a third ("votaciones-nominales") refuses anonymous reads
  (`Authorization Error`).
- The collector knocks once a run (20 seconds) and logs the result in one
  line. A refusal is the known state and **not a gap**, so the weekly does
  not go red every Saturday for a block we already know of. If it ever
  answers, the log says so in capitals.

### Agendas: work, plain HTML (phase 3)

- Senate: `/parlamentario/Agenda/AgendaWeb/<d>,<m>,<yyyy>`, one day per page
  (113 KB), every event (committee meetings, sessions, cultural events).
- Diputados: `www.hcdn.gob.ar/comisiones/agenda/` lists the week's committee
  meetings (11 on 9 October), each with a page giving the room, the
  committee and the subject ("Presupuesto e Inversión destinada a Familias,
  Niñez y Juventudes proyectado para el año 2027").
- **`www.hcdn.gob.ar/robots.txt` disallows a long list of AI crawlers by
  name, including `Claude-Code`, `ClaudeBot` and `anthropic-ai`.** Our
  User-Agent (`CitizenGO-ParlMonitor/1.0`) is not on it and `*` is allowed,
  so reading the agenda would be within the rules as written. Phase 1 does
  not touch that host. Flagged for Christopher (see the list at the end).

## Phase 1: built, 9 October 2026

`tools/ar_rollcalls.py` into `ar_members`, `ar_bills`, `ar_divisions` and
`ar_votes` (schema in `src/ar_store.py`, declared in `db.TABLES`), with
`config/watchlist-ar.yaml` keyed by expediente. Live runs into a scratch
database, not the store:

| | Read | On our ground (watchlist only) |
|---|---|---|
| Senate actas, 2024 to 24 Sept 2026 | 327 | 0 |
| Senate positions | 23,400 | |
| Senate expedientes behind those actas | 102 | |
| Diputados expedientes, 5 June to 6 October 2026 (the rest of the window was refused) | 2,000 | 14 |
| Members: sitting senators / diputados | 72 / 257 | |
| Senators who voted in 2024-2026 (current and former) | 94 | |

The Senate backfill took three runs (a ten-minute time budget stopped the
first after 111 actas; the second read 212 and recorded 10 resets; the third
read the 4 refused actas and nothing else, in 92 seconds; a fourth re-read
the 4 expediente pages still missing a title). A run with nothing new reads
the year's listing, knocks on votaciones and stops.

- **Keys.** An expediente is `<chamber>/<number>-<origin>-<year>` in that
  chamber's own numbering (`dip/5346-D-2026`, `sen/159-PE-2025`). The prefix
  matters: each chamber numbers incoming items itself, so the executive's
  message 159/25 in the Senate and 159/25 in Diputados are different
  documents, and a bill that passes one chamber gets a new number in the
  other. A Senate division is `sen-acta-<id>`, the Senate's own acta ID. A
  member is `sen/<Senate ID>` or `dip/<HCDN ID>`. Titles are never keys.
- **Bloc is stored per vote**, as party is in Canada and the US: 14 blocs in
  the current Senate, and they split and rename often.
- **Classification.** Until `config/taxonomy-es.yaml` exists, the only areas
  stored are the watchlist's. When the file appears it is used
  automatically, and `--reclassify` re-derives every stored row. Text is
  folded (accents and ñ removed) before matching, because HCDN prints older
  titles in capitals without accents ("IDENTIDAD DE GENERO") and newer ones
  with them; the Spanish terms are therefore written unaccented.
- **Votes inherit their expedientes' areas**; `own_areas` keeps the acta
  title's own match apart.
- **Scheduled Mini-first, not yet installed.** `jobs/ar-weekly.sh` (one
  script, two callers), `ops/launchd/net.citizengo.parlmonitor.ar-weekly.plist`
  (Saturdays 18:30 London) and `.github/workflows/ar-weekly.yml` (Saturdays
  18:30 and 20:30 UTC, gated by `mini-check.yml` with job `AR_WEEKLY` and a
  200-minute grace, as Australia's). Moved from 03:00 and 05:00 at the
  countries merge (10 October 2026), where Austria kept those slots; 18:30
  UTC is mid-afternoon in Buenos Aires, after the Wednesday and Thursday
  sessions. The 2024-2025
  Senate backfill is a one-off (`--years 2024 2025 2026`), not part of the
  weekly.
- **Tests:** `tests/test_ar_rollcalls.py`, 28 tests on trimmed real
  fixtures in `tests/fixtures/ar/`, no network.

## Proposed Spanish terms (for approval; NOT generated)

Measured as a scratch list over the data above. Written unaccented and
lower-case (the collector folds the text); all-caps acronyms match
case-sensitively, as in every taxonomy file here. **AR** marks a term that is
Argentina's own (a law number, an Argentine institution or an Argentine
usage) and does not belong in a list shared with Spain and Mexico. Unmarked
terms are general Spanish and should serve all three, subject to a native
reader in each country.

### 1 Abortion
- Tier 1: `aborto*`, `interrupcion voluntaria del embarazo`, `interrupcion
  legal del embarazo`, `IVE` (also Spain), `ILE` (also Mexico), `ley 27.610`
  / `27.610` **AR** (the 2020 abortion law), `por nacer`, `nino por nacer`,
  `persona por nacer`, `derecho a la vida`, `misoprostol`, `mifepristona`,
  `objecion de conciencia`, `consenso de ginebra` (the 2020 Geneva Consensus
  Declaration, which Argentina joined in 2026; six expedientes in four
  months), `provida`, `pro vida`, `dos vidas` and
  `salvemos las dos vidas` **AR** (the movement's own slogan),
  `ley de los 1000 dias`, `plan 1000 dias`, `ley 27.611` **AR**.
- Tier 2: `salud sexual y reproductiva`, `derechos sexuales y reproductivos`,
  `salud reproductiva`, `embarazo no intencional`, `embarazo adolescente`,
  `anticoncep*`, `procreacion responsable`, `muerte perinatal`,
  `duelo perinatal`, `gestante*`.

### 2 Assisted dying
- Tier 1: `eutanasia*`, `suicidio asistido`, `muerte digna`,
  `muerte voluntaria`, `asistencia medica para morir`,
  `prestacion de ayuda para morir` (Spain's statutory phrase), `buena muerte`,
  `terminar con la propia vida` (the title of a 2026 bill).
- Tier 2: `cuidados paliativos`, `directivas anticipadas`, `final de la vida`,
  `fin de vida`, `prevencion del suicidio` (the positive flank, as
  `Suizidprävention` is in German), `derechos del paciente` guarded by morir /
  muerte / eutanasia / propia vida (unguarded it matched the "Día del
  paciente trasplantado").
- Measured and dropped: `paliativ*` (16 false hits, every one the 2024
  "Medidas Fiscales Paliativas" tax package).

### 3 Gender medicine and children
- Tier 1: `bloqueadores de la pubertad`, `bloqueador* puberal*`,
  `bloqueo puberal`, `hormonizacion`, `cirugia* de reasignacion`,
  `reasignacion de sexo`, `reasignacion genital`, `disforia de genero`,
  `destransicion`, `transicion de genero`, `infancias trans`, `ninez trans`,
  `ninas trans`, `ninos trans`, `adolescencias trans`, `decreto 62/2025` **AR**
  (the February 2025 decree restricting treatment of minors under the
  gender identity law).
- Tier 2: `identidad de genero` guarded by menor / nino / infancia /
  adolescent; `tratamiento* hormonal*` guarded the same way.

### 4 Conversion practices
- Tier 1: `terapia* de conversion`, `terapias de reconversion`,
  `practicas de conversion`, `ECOSIEG`.
- Tier 2: `orientacion sexual` guarded by conversion / corregir / terapia.

### 5 Sex-based rights
- Tier 1: `identidad de genero`, `ley 26.743` **AR** (gender identity, 2012),
  `cupo laboral trans`, `cupo travesti` and `travesti*` **AR** (an
  Argentine legal and political usage: Ley 27.636 is the "cupo laboral
  travesti trans"), `transgenero*`, `ley micaela` / `ley 27.499` **AR**
  (compulsory gender training for officials), `lenguaje inclusivo`,
  `lenguaje no sexista`, `lenguaje no binario`, `no binari*`,
  `dni no binario` **AR**, `perspectiva de genero`, `ideologia de genero`,
  `diversidad sexual`, `lgbt*`, `lgtb*`, `disidencias sexuales`.
- Tier 2: `violencia de genero`, `femicidio*`, `feminicidio*` (Mexico's
  usual form), `ley brisa` **AR**, `paridad de genero`,
  `ministerio de las mujeres` **AR**, `igualdad de genero`,
  `transfemicidio*`, `travesticidio*` **AR**, `razones de genero`, `crimen de odio`,
  `crimenes de odio`, `orientacion sexual`, `diversidades`.

### 6 Parental rights and education
- Tier 1: `educacion sexual integral`, `ESI` **AR** (Ley 26.150, the
  compulsory sex-education programme: the single most important Argentine
  term in this area), `ley 26.150` **AR**, `educacion sexual`,
  `patria potestad` (Spain and Mexico; Argentina replaced it in 2015 with)
  `responsabilidad parental` **AR**, `derecho de los padres`,
  `derechos de los padres`, `libertad de ensenanza`,
  `educacion en el hogar`, `homeschooling`, `adoctrinamiento`.
- Tier 2: `contenidos curriculares` guarded by genero / sexual / padres;
  `consentimiento informado`; `redes sociales` guarded by menores / ninos /
  adolescentes / edad; `grooming`; `celulares en las escuelas`;
  `uso de celulares`; `verificacion de edad`; `mayoria digital` (the
  proposed minimum age for social media); `entornos digitales` guarded by
  ninos / adolescentes / menores.

### 7 Free speech and online safety
- Tier 1: `libertad de expresion`, `libertad de prensa`, `censura*` with a
  veto on `mocion de censura` (a no-confidence motion),
  `discurso de odio`, `discursos de odio`, `desinformacion`,
  `noticias falsas`, `fake news`, `negacionismo`, `nodio` **AR** (the 2020
  state disinformation observatory).
- Tier 2: `delitos de odio`, `plataformas digitales` guarded by contenidos /
  menores / odio / desinformacion / moderacion / censura, `ciberpatrullaje`,
  `INADI` **AR** (the anti-discrimination institute, dissolved in 2024),
  `moderacion de contenidos`. Measured and dropped: `inteligencia
  artificial` (12 register hits) and `datos personales` (5), none ours.

### 8 Freedom of religion
- Tier 1: `libertad religiosa`, `libertad de culto`, `libertad de cultos`,
  `libertad de conciencia`, `objecion de conciencia`, `ley de cultos`,
  `registro nacional de cultos` **AR**, `sostenimiento del culto` and
  `ley 21.950` **AR**, `iglesia catolica`, `culto catolico`,
  `persecucion religiosa`, `cristianos perseguidos`.
- Tier 2: `entidades religiosas`, `confesiones religiosas`, `iglesia`,
  `iglesias evangelicas`, `iglesias cristianas`, `evangelic*`,
  `antisemitismo`, `islamofobia`, `interreligios*`, `capellan*`, `laicidad`, `estado laico`.
- Measured and changed: `iglesia*` as a stem matched **Fernando Iglesias**,
  a deputy nominated as ambassador to the EU (acta of 2026). `Iglesias` is a
  common surname; the stem is out, the singular and two phrases are in.

### 9 Marriage and family
- Tier 1: `matrimonio igualitario`, `matrimonio entre personas del mismo
  sexo`, `ley 26.618` **AR**, `union convivencial` and
  `uniones convivenciales` **AR** (the 2015 Civil Code's cohabitation
  status), `ley de familia`, `politica familiar`, `proteccion de la familia`,
  `familia numerosa`, `familias numerosas`, `matrimonio infantil`,
  `matrimonio de menores`.
- Tier 2: `asignacion universal por hijo` **AR**, `licencia por maternidad`,
  `licencia por paternidad`, `licencias parentales`, `adopcion` guarded by
  nino / menores / hijos / adoptantes / guarda (unguarded it is "adopción de
  medidas"), `divorcio`, `cuota alimentaria` **AR**, `impedimento de
  contacto`, `falsas denuncias`.

### 10 Surrogacy and embryology
- Tier 1: `gestacion por sustitucion`, `gestacion subrogada`,
  `maternidad subrogada`, `subrogacion de vientre`, `alquiler de vientre*`,
  `vientre de alquiler`, `vientres de alquiler`,
  `reproduccion medicamente asistida`, `fertilizacion asistida`,
  `ley 26.862` **AR**, `embrion*`, `criopreserv*`, `clonacion`.
- Tier 2: `fertilizacion in vitro`, `reproduccion asistida`,
  `donacion de gametos`, `donacion de ovulos`, `banco de semen`,
  `edicion genetica`, `celulas madre`.

### 11 Migration (collated, never campaigned)
- Tier 1: `ley de migraciones`, `ley 25.871` **AR**, `decreto 366/2025` **AR**,
  `expulsion de extranjeros`. Tier 2: `migrante*`, `inmigra*`, `refugiad*`,
  `asilo`.

### 12 Prostitution and trafficking
- Tier 1: `trata de personas`, `explotacion sexual`, `prostitucion`,
  `proxenetismo`, `trabajo sexual`, `trabajadoras sexuales`,
  `abolicion de la prostitucion`, `ley 26.364` / `ley 26.842` **AR**,
  `pornografia*`, `abuso sexual infantil`, `comercializacion de menores`,
  `venta de ninos`, `compraventa de ninos`, `compraventa de ninas`,
  `trata de ninos`, `grooming`.
- Tier 2: `oferta sexual`, `rufianismo`, `integridad sexual` (the Penal
  Code's chapter on sexual offences), `acoso sexual`, `abuso sexual`,
  `violencia sexual`, `contenido sexual`.
- Measured and added: `comercializacion de menores`, the only tier-1 match
  in three years of Senate roll calls (the 2024 Penal Code offence of
  abducting or selling children). Measured and dropped: bare `trata` ("se
  trata de", in every other title).

### 13 Organ donation
- Tier 1: `donacion de organos`, `trasplante de organos`, `ley justina` /
  `ley 27.447` **AR**, `INCUCAI` **AR**, `donante presunto`,
  `donante presunta`. Tier 2: `trasplante*`, `ablacion de organos`,
  `donacion de sangre`, `donacion de medula`.

### What the terms found in the Diputados register

The 2,000 most recent Diputados expedientes (5 June to 6 October 2026: 959
resolutions, 621 bills, 408 declarations, 12 executive messages), with the
list as printed above:

| Area | Any tier | Tier 1 | What it found |
|---|---|---|---|
| 1 Abortion | 8 | 8 | 6 on the Geneva Consensus Declaration (5 against, 1 for); 2 on adoption declared during pregnancy |
| 2 Assisted dying | 8 | 2 | 2 euthanasia bills (2721 and 2907-D-2026); 6 on suicide prevention (tier 2, the positive flank) |
| 4 Conversion practices | 1 | 1 | an ecumenical statement against conversion therapy |
| 5 Sex-based rights | 8 | 5 | LGBTIQ+ pride and violence, gender-violence plans |
| 6 Parental rights, education | 11 | 4 | ESI (3), responsabilidad parental, children on social media and "entornos digitales" (6) |
| 7 Free speech | 5 | 5 | press freedom at the Casa Rosada (3), a researcher's censorship, the free-expression committee |
| 8 Religion | 5 | 0 | antisemitism (3), Evangelical holidays, the Vatican's interreligious envoy |
| 9 Marriage, family | 1 | 1 | the anniversary of the same-sex marriage law |
| 12 Trafficking, prostitution | 13 | 7 | trafficking penalties, the sale of children, banning sexual-exploitation venues, a sex-workers' day; sexual-offence prescription (tier 2) |
| **Expedientes on our ground** | **59** | **32** | |

Bills (LEY) only: 28 of 621 at any tier, 11 at tier 1. The English taxonomy
found 3 of the 2,000 (all `LGBTIQ`), and 0 of the 621 bills.

Measured and changed on the register: `moción de censura` (a no-confidence
motion against the Chief of Cabinet, three expedientes) is vetoed from
`censura*`; `inteligencia artificial` and `datos personales` (12 and 5 hits,
none ours) are out of area 7, and `plataformas digitales` is guarded;
`derechos del paciente` is guarded (it matched the "Día del paciente
trasplantado"); `consenso de ginebra`, `terminar con la propia vida`,
`compraventa de ninos/ninas`, `mayoria digital`, `entornos digitales` and
`razones de genero` were added after reading what the list missed. Some
register titles carry HTML entities (`20&deg; ANIVERSARIO`); the collector
unescapes them.

## Phase plan

1. **Phase 1 (built, this branch).** Senate roll calls and positions,
   the Senate expedientes they name, the Diputados register, both rosters.
   Watchlist-only areas until the Spanish file is approved.
2. **Phase 2 (after approval).** Generate `config/taxonomy-es.yaml` from an
   approved `docs/keyword-taxonomy-es.md`, shared with Spain and Mexico
   (Argentine terms in their own marked block), and `--reclassify`. Add the
   full Senate register through the `fechaMesa` search (cookie-aware POST).
   A US-style judge (`ar_triage`) once there is something to score.
3. **Phase 3.** Agendas of both chambers (the What's On equivalent; **Week ahead built 10 October 2026** (branch `parity-week-ahead`, `src/agendas/ar.py`, a step of the weekly job): the Senate's agenda of activities only; the Diputados agenda on www.hcdn.gob.ar is not read), the
   Diputados movimientos and dictámenes datasets (committee stage, already
   on CKAN), and an edition, `tools/ar_monitor.py`, DMed to Christopher.
4. **Diputados roll calls** whenever `votaciones.hcdn.gob.ar` can be reached
   (see the list below). Until then Diputados has a register but no 5CA.
5. **Provincial legislatures, later.** 24 jurisdictions: 8 bicameral
   (Buenos Aires, Catamarca, Corrientes, Entre Ríos, Mendoza, Salta,
   San Luis, Santa Fe) and 16 unicameral (Ciudad Autónoma de Buenos Aires,
   Chaco, Chubut, Córdoba, Formosa, Jujuy, La Pampa, La Rioja, Misiones,
   Neuquén, Río Negro, San Juan, Santa Cruz, Santiago del Estero,
   Tierra del Fuego, Tucumán). **Built 13 October 2026** (branch
   `regions-ar`, `docs/argentina-regions-scope.md`): all 24 jurisdictions'
   laws through SAIJ, and bills from eight legislatures, as a "Provincial
   legislatures" section of the edition.

## Shared files touched (for the merge of the 13 country branches)

- `src/db.py`: four `ar_*` names in `TABLES` and two lines in `init_db`
  calling `ar_store.ensure_schema` (8 lines).
- `tools/coverage.py`: `Argentina weekly` in `PIPELINES`, three `ar_*` rows in
  `FEEDS`, one `PIPELINE_FEEDS` entry and one `AWAITING_FIRST_RUN` entry.
- `.github/workflows/alert.yml`: one line, `"Argentina weekly"`.
- Nothing else shared. `config/taxonomy.yaml`, `src/http.py`,
  `src/filter.py` and `docs/mac-mini.md` are untouched (the Mini job is
  recorded here instead; move it into the runner's job list when the
  branches meet).

## Waiting on Chris

1. **Approve, cut or extend the proposed Spanish terms** above, ideally with
   an Argentine reader, and say whether the unaccented convention suits
   Spain and Mexico too. Nothing is generated until then.
2. **Diputados roll calls.** `votaciones.hcdn.gob.ar` refuses London and
   GitHub alike. Options, your call: (a) try it once from the Mac Mini;
   (b) ask a CitizenGO contact in Argentina to open it, which tells us
   whether it is geographic; (c) write to HCDN's open-data office asking
   them to resume the "Votaciones Nominales" dataset (it stopped in 2019).
   Nothing has been routed through another country's network.
3. **datos.hcdn.gob.ar turns clients away** after a hanging query (or past
   some undocumented rate). The collector is built to ask little and stop at
   the first refusal. If you would rather ask HCDN for a documented limit or
   a working bulk file, that is a letter, not code.
4. **The `www.hcdn.gob.ar` robots.txt** names AI crawlers (including
   Claude-Code) and disallows them. Our monitor's UA is not on the list and
   phase 1 does not use that host; phase 3's Diputados agenda would. Say
   whether you are content for the monitor to read it.
5. **The watchlist** (`config/watchlist-ar.yaml`) carries 14 Diputados
   expedientes found while scoping (euthanasia, the Geneva Consensus,
   conversion therapy, ESI, children online, trafficking and sex work);
   please check them. Until the Spanish list is approved they are the only
   areas the Argentine store holds.
6. **The slot** (Saturdays 18:30 London on the Mini, 18:30 and 20:30 UTC on
   GitHub, since the countries merge) and, after the merge, installing the plist on the Mini; set no
   `MINI_LAST_AR_WEEKLY` until then.
7. **The first run's Senate window.** The weekly reads the current year. The
   2024 and 2025 actas (188, none on our ground) are a one-off; say if you
   want them in the store.
8. **Ley 13.640 lapse rule** (bills lapse after two parliamentary years):
   to be confirmed by an Argentine contact before any board relies on it.

## Decisions of 10 October 2026 (applied at the countries merge)

Recorded in `docs/country-decisions-2026-10-10.md`. Shared: accents fold and non-ASCII letters are word characters in the filter (X3); member positions are stored for every vote (X15); the AI judge stays off (X16).

Applied on the `countries` branch:

- Term list approved (AR1) and merged into the shared `config/taxonomy-es.yaml` (`docs/keyword-taxonomy-es.md`), loaded for this country's code.
- AR6: the weekly workflow takes a `senate_backfill` dispatch input that reads the 2024 and 2025 Senate actas once.
- Weekly moved to Saturday 18:30/20:30 UTC (Austria holds 03:00/05:00).

Later phases and items for Chris (not built at the merge):

- AR2-AR4: Diputados votes tried from the Mini, the register read gently, and www.hcdn.gob.ar read only by the scheduled monitor script, never by a Claude session.
- AR7: the Ley 13.640 lapse rule confirmed.
- Member profiles (handover item 3, built 10 October 2026, branch `parity-profiles`): `profiles/ar/` from the store each weekly run (`tools/member_profiles.py ar`, src/member_profiles.py): party, chamber, constituency, every recorded position on a vote on our ground as the edition classifies it, verbatim, with the basis of the party at the vote; no verdicts, no DM.

## 5CA and stance sign-off (built 10 October 2026, branch `parity-5ca`)

Phase list: **done** (docs/5ca-notes.md, "The new country editions"). `config/ar_stance.yaml` holds 7 bill direction(s) (Claude's drafts from the watchlist) and 2 vote reading(s): 0 with proposed values, 0 procedural, 2 need reading, 0 confirmed. Guide: `docs/5ca-ar-readings.md`; confirm with `python3 tools/country_5ca.py --cc ar --sign-from-doc --by NAME`. Sheets (`data/5ca/ar-5ca-*.csv`) appear only once a reading is confirmed. Waiting on Chris: who signs for Argentina (`config/stance_signers.yaml`).

Which to sign first (11 October 2026, src/shortlist5ca.py): `docs/5ca-ar-shortlist.md` ranks the 2 waiting readings (decisive votes on watched bills, close or split votes, a meaning line ready, campaigns and briefs, recent first; procedural, near-unanimous and amendment votes sink) with each one's exact sign-off command, rewritten every Sunday; the weekly stance digest leads with its top 5. Top on 11 October: `sen-acta-2486` (2024-08-22, a vote on the whole text; the decisive one; tier 1). It confirms nothing.

Posting to Chris (11 October 2026, src/country5ca_post.py, branch `ukp3-5ca-post`): `python3 tools/country_5ca_post.py --cc ar [--area N] [--to canvas|dm|both] [--dry-run]` renders each chamber and area's 5CA from CONFIRMED readings only and sends it to Chris alone, as a canvas shared with his user id (never a channel) and/or a DM; a rerun rewrites the same canvas in place (`data/5ca/country-post-state.json`). The Sunday judge job refreshes the canvases whose confirmed readings changed (`--refresh`); with none confirmed it sends nothing.


## Debate packs (built 10 October 2026, branch `camp-debate-packs`)

A manual command, like the UK and German packs; no scheduled job:

    python3 tools/country_debate_pack.py --country ar --date YYYY-MM-DD --list
    python3 tools/country_debate_pack.py --country ar --date YYYY-MM-DD --item dip/4139-D-2026 [--speakers "Name; Name"]
    python3 tools/country_debate_pack.py --country ar --date YYYY-MM-DD --find "<words of the title>"
    python3 tools/country_debate_pack.py --pack data/packs/ar-<date>-<slug> --onside

It writes `data/packs/ar-<date>-<slug>/`: `pack.md` and `checklist.md` in Spanish (the frame is
translated in `src/debatepack_i18n.py`; titles, names and positions stay the source's own words),
`members.csv`, `pack.json`, and an English `README.md`. It reads the store only (the item through
this country's edition classification, votes by ID), fetches nothing and calls no AI. Members: every member's recorded position on the bill's decisive votes (final, rejection) and on the latest watched or tier-1 votes on the same areas, the split by group, and the members who broke with their group's majority (arithmetic on the record, never a stance).
Agenda slot: read by bill key from the `country_agenda` table (the week-ahead layer, src/agenda.py) once the country's weekly step has read the agenda; until then the pack says the agenda is not collected. Likely speakers: no source here publishes a speakers' list ahead, so they are named by
hand with `--speakers` (matched to the member list) once known. Placements come only from
readings confirmed in `config/ar_stance.yaml`; none is confirmed yet, so every pack shows
"pendiente de firma" (awaiting sign-off) and places nobody. See docs/debate-pack-social.md, "New
countries".

## Same-day vote briefs (built 10 October 2026, branch `parity-vote-briefs`)

Handover item 1: a brief for each watched or tier-1 vote, naming the members who voted against their group's majority, one DM to Chris per run, de-duplicated in `data/vote-briefs/ar.json` (`src/country_vote_brief.py`, step in `jobs/ar-weekly.sh`). Briefed after each weekly collection. The Senate only (Diputados votes are blocked, AR2). See docs/mac-mini.md, "Vote briefs for the new countries".

## Vote meanings (built 11 October 2026, branch `ukp-meanings`)

What a Yes and a No meant, in English, for every watched and tier-1 vote (src/vote_meanings.py): rules first, then the free session judge in the Sunday editions-session-judge job after the editions' scores, within the same ~100 items a week; stored per division in `vote_meanings`; a person overrides any line in `config/vote-meanings-ar.yaml`. Shown in the edition, vote briefs, profiles, debate packs and docs/5ca-ar-readings.md. On the store of 11 October 2026 there is no watched or tier-1 vote to attach a line to (the local copy of the store holds none for this country yet); lines appear with the first one.

## Vote page, vote tracker and bill timelines (11 October 2026, branch `ukp-vote-pages`)

- `partner_site/ar-votes.html` (UK feature parity, `tools/make_country_votes.py`, src/country_votes.py), a step of `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only; Monday's deploy ships it, behind the partner passphrase): the votes on our ground as the edition classifies them, latest 300 listed, each with the store's tally and result in the chamber's words, the split by party or group, who voted against their group's majority (recorded positions with the party at the vote only; the non-attached never counted, #80) and every member's position verbatim, with a member search. Party: the bloc the Senate's acta names; Diputados votes are not collected.
- Records only: no vote is labelled for or against our side until its reading in `config/ar_stance.yaml` is CONFIRMED; until then the page says "awaiting sign-off" and carries no direction.
- Listed in the multi-country tracker (`partner_site/votes-countries.html`); watched bills in `partner_site/bill-timelines.html` with introduction and the latest stage with its date, as the store keeps them, agenda slots (`country_agenda`) and recorded votes.

Member intelligence: **not built** (11 October 2026, branch `ukp-member-intel`). The Senate's open data lists its committees (`ExportarListadoComisiones/json/todas`) without members; members are only on each committee's HTML page. Diputados is unreachable from everywhere we run.

Attendance (11 October 2026, branch `ukp2-attendance`): no attendance file found. The Senate's plenary vote participation is DERIVED from the stored votes (AUSENTE) and shown with its basis.

## Petitions and consultations, as built (11 October 2026, branch `ukp-petitions-consult`)

- **National public consultations: built**, consultapublica.argentina.gob.ar (/api/forum/all): few a year, none open on 11 October.
- Not covered: neither chamber publishes petitions.

Shared machinery: `src/petitions.py` (one table, `country_petitions`, with signature snapshots and a run log), `src/petition_sources/ar.py`, `tools/country_petitions.py ar` as a step of `jobs/ar-weekly.sh` before the edition. The edition's "Petitions and consultations" section shows items on our ground that are new (the first run is the baseline), crossed a threshold, gained 10,000 signatures or votes in the week, or close within a fortnight, with a "For campaigns" line when an open item is near a threshold, closing or taking responses. `--report` lists every open item on our ground.

Length of service: **built, current term only** 11 October 2026 (`tools/member_service.py ar`, branch `ukp2-service`): senators' mandate terms already on the store's roster; no fetch, and the term's dates are not the member's own seat dates. See docs/country-parity-handover.md, section 3c.

## Daily sweep of new items (built 11 October 2026, branch `gaps-day-sweep`)

Phase list: **done**. A same-day alert for new items on our ground, watched or tier 1 with the minimum evidence, a step of the daily vote-briefs job (`jobs/vote-briefs-daily.sh`) with one DM to Chris for the vote briefs and the new items together, de-duplicated against the weekly editions, the vote briefs and `data/day-sweep/ar.json` (`src/country_day_sweep.py`, `src/day_sweep_sources.py`). Read once a day: the Diputados register on datos.hcdn.gob.ar restricted to the window, one request with no retry (never www.hcdn.gob.ar, AR4), and the Senate's agenda. See docs/mac-mini.md, "Daily sweep of new items for the new countries", and `docs/day-sweep-samples/`.

## Government consultations and publications (gov_docs, 16 October 2026)

Reader: `src/gov_doc_sources/ar.py` (run by `tools/country_gov_docs.py ar`), tests `tests/test_gov_docs_ar.py`, fixtures `tests/fixtures/gov_docs/ar/`. No key needed for anything.

**Sources used**

- **Boletín Oficial, primera sección** (www.boletinoficial.gob.ar, HTML). `GET /seccion/primera/YYYYMMDD` lists one edition under its rubros, with the issuing body and number only (laws, decrees and administrative decisions under their subject instead, such as "RÉGIMEN DE ZONA FRÍA"). There is no summary in the listing, so the aviso's own page (`/detalleAviso/primera/<id>/<date>`) is read for its words: every law, decree and decision first, then resolutions and dispositions of bodies whose output touches our ground (health, Capital Humano, justice and human rights, children and family, women and gender, ANMAT, ENACOM, disability, SEDRONAR, RENAPER), at most 40 pages a run. The stored summary is the operative part (from "DECRETA:", "RESUELVE:", "DISPONE:" or "sancionan con fuerza de Ley:"). Avisos oficiales, union and collective-agreement notices are not listed. Each weekly run reads the last seven days. A resolution opening the "Elaboración Participativa de Normas" procedure becomes a `regulation_draft` (its period runs in working days, so no closing date).
- **National public consultations** (consultapublica.argentina.gob.ar): mirrored from `country_petitions` (source `cp`, read by the petitions step), closing dates and all. No second fetch.

**robots.txt**: www.boletinoficial.gob.ar: `User-agent: *` / `Disallow: /detalleAviso/segunda/*`, `/seccion/segunda/*`, `/seccion/segunda`: the first section and its avisos are allowed. consultapublica: no robots.txt (as found on 11 October).

**Routes tried that failed**: InfoLEG's open data (datos.jus.gob.ar): robots.txt disallows `/api/` and asks `Crawl-Delay: 10`; the dataset page `/dataset/base-infoleg-normativa-nacional` answered 404. servicios.infoleg.gob.ar has no robots.txt (404) but no listing of recent norms was found quickly. Not pursued further: the gazette itself is the better source.

**Measured, live run 16 October 2026** (scratch store): 5 editions (12 to 16 October), 114 first-section avisos listed, 31 of 31 wanted aviso pages read, 0 on our ground (the week's laws were on the gas subsidy for cold areas, tax procedure and official holidays; the decrees mostly appeals, loans and appointments); consultations: 2 listed (both on Jujuy bus services, closed 19 September and 3 October), 0 on our ground. About 70 s.

**Examples (listed, not on our ground)**: Ley 27828: Régimen de Zona Fría (law, Congreso de la Nación, 13 October); Resolución 297/2026 (regulation, ANSES, 15 October: the automatic proof of health checks for the pregnancy allowance).

**Not attempted**: provincial gazettes (see `docs/argentina-regions-scope.md`).

## Diputados roll calls re-tried; Senate backfill, bill links and false hits (21 October 2026, branch `ar-co-votes`)

### Diputados roll calls: still no legitimate route

Every route was tried again, one request at a time:

| Route | From | Result |
|---|---|---|
| `votaciones.hcdn.gob.ar` (robots.txt first, through `src/robots_guard`) | laptop (London) | TLS handshake timed out, three patient attempts (150 s) |
| the same | Mac Mini (read-only probe in /tmp, removed after) | TLS handshake timed out, three attempts |
| the same | GitHub runner (the 17 October weekly's own log) | TLS handshake timed out |
| `datos.hcdn.gob.ar` CKAN `package_search?q=votaciones` | laptop, one request | two datasets: "Votaciones Nominales" (resources last modified 3 February 2020, período 137) and "Expedientes" (2019); nothing newer |
| third-party: the legislAr R package (La Década Votada) | GitHub API | last pushed January 2022 |
| HCDN's own "actas de votación" | not tried | linked from `www.hcdn.gob.ar`, which AR4 keeps away from Claude sessions |

So Diputados roll calls stay a known gap. The collector's weekly knock is
unchanged (not a gap). No Diputados path was built: there is nothing
reachable to build it on, from the UK or from GitHub. One slip to record:
while checking routes, this session read `www.hcdn.gob.ar/robots.txt` once
(through the monitor's client and UA) before re-reading AR4; nothing else on
that host was requested.

The 12 October request to HCDN's open-data office is unanswered. A
follow-up, drafted for Chris to send himself (not sent):

**To:** dtl.dgis@hcdn.gob.ar  **Cc:** dip@hcdn.gob.ar
**Subject:** Seguimiento: datos abiertos de votaciones nominales de la Cámara de Diputados (consulta del 12 de octubre)

Estimados/as:

Les escribo para dar seguimiento a mi consulta del 12 de octubre sobre las
votaciones nominales de la Honorable Cámara de Diputados de la Nación.

Soy Chris Joyce, de CitizenGO. Mantenemos un monitor parlamentario sin fines
comerciales que sigue la actividad legislativa a partir de fuentes oficiales
y abiertas. Del Senado de la Nación ya leemos las actas de votación
publicadas en su sitio; de la Cámara de Diputados leemos el registro de
Proyectos Parlamentarios y la nómina de diputados en datos.hcdn.gob.ar, con
una sola consulta por ejecución.

Nos falta el voto de cada diputado en las votaciones nominales:

1. El conjunto "Votaciones Nominales" de datos.hcdn.gob.ar llega hasta el
   período 137 (sus recursos se actualizaron por última vez el 3 de febrero
   de 2020). ¿Tienen previsto actualizarlo, o existe otro conjunto o archivo
   descargable con las votaciones desde el período 141 (diciembre de 2023)
   en adelante, con el voto y el bloque de cada diputado?
2. El sitio votaciones.hcdn.gob.ar no completa la conexión segura desde
   nuestros servidores (Reino Unido) ni desde servidores en Estados Unidos;
   el sitio principal www.hcdn.gob.ar sí responde. ¿Se trata de una
   restricción de acceso desde el exterior? De ser así, ¿existe una vía
   autorizada para consultar esos datos, o podrían habilitar el acceso a
   nuestro cliente, que se identifica como "CitizenGO-ParlMonitor/1.0"?
3. Para no sobrecargar sus servidores: ¿hay un límite de consultas
   documentado para la API de datos.hcdn.gob.ar que debamos respetar?

Usaremos los datos tal como los publica la Cámara, citando la fuente
("Fuente: Honorable Cámara de Diputados de la Nación"), y respetaremos
cualquier condición que nos indiquen.

Muchas gracias por su atención.

Saludos cordiales,

Chris Joyce
CitizenGO


### Senate: why 138 of 139 actas had no area, and what changed

The 2026 roll calls are not on our ground: the labour reform (26 actas),
the Banco Central charter (20), biofuels (10), Inocencia Fiscal II,
property rights, the juvenile penal regime, trade and tax treaties,
glaciers, nominations. The one acta with an area was a false hit: "culto*"
(taxonomy-es area 8, tier 2) on the diplomats' promotions, which name the
"Ministerio de Relaciones Exteriores, Comercio Internacional y Culto". The
2023-2025 backfill found two more of the same kind: the ministry's older
name "Relaciones Exteriores y Culto" on 34 consular expedientes, and Ley
27.743's "Medidas Fiscales Paliativas" read as palliative care on 16 actas
(area 2's notes say `paliativ*` was measured and dropped for Argentina, but
the generated `config/taxonomy-es.yaml` still carries it untagged: a
taxonomy fix for Chris to approve, not made here). The collector now strips
those names before matching (`NEUTRAL_PHRASES`); the taxonomy is untouched.

Bill linkage: 54 of the 139 stored 2026 actas named only an Orden del Día,
never an expediente, so they could not inherit a bill's areas. The Orden's
page lists its expedientes; it is now read once per Orden (`ar_reads`) and
the actas linked.

Backfill: the weekly now walks back to 2023 (AR6, which had never been
run) a year at a time within its budget, and stops asking for a year once
every acta on it is stored.

**Measured, 21 October 2026** (scratch copy of store 309fb0a88efe; one live
run, `--no-members --no-proyectos`, so no datos.hcdn.gob.ar request; 29.5
minutes, 0 gaps): 354 actas listed for 2023-2026, 215 new (2023: 27, 2024:
91, 2025: 97), 15,264 positions, 0 senators dropped; 330 expedientes and 212
Ordenes del Día read; 42 stored actas linked to their bills; actas linked to
at least one expediente 259 of 354 (2026: 117 of 139, from 75). After the
false hits were removed: **8 actas on our ground, all 8 kept by the
edition** (`member_profiles.vote_items`), every one on the vote page with
its bloc split:

| Date | Acta | Areas | Why |
|---|---|---|---|
| 2024-07-04, 2024-08-22 | Penal Code art. 139: abduction and sale of children | 12 | "comercialización de menores" (tier 1) |
| 2024-09-26 (two) | Registro Nacional de Datos Genéticos widened (sexual offences) | 12 | its bill, "integridad sexual" |
| 2023-09-28 | Ley Olimpia: digital violence against women | 5 | its bill, "violencia contra las mujeres" |
| 2023-09-28 | health bills, including care after perinatal death | 1 | its bill, "muerte perinatal" |
| 2024-04-18 | international agreements, with the Day of the Evangelical and Protestant Churches | 8 | "iglesias evangélicas" |
| 2025-08-21 | DNU 340/25, the merchant navy's "régimen de excepción" | 7 | its bill, "régimen de excepción": a false hit (the term is El Salvador's state of exception), left to the judge |

Verdicts (`src/vote_verdicts.plan`, read-only): 2 by the rules (the two
Penal Code votes, from the drafted readings in `config/ar_stance.yaml`), 2
procedural, 4 offered to the session judge. Nothing in 2026 is on our
ground, which matches the scope's 9 October reading.

## Diputados: HCDN's own actas, probed by the scheduled weekly (21 October 2026, branch `ar-hcdn-actas`)

Chris agreed on 21 October 2026 that the **scheduled** Argentina weekly may
probe the Cámara de Diputados' own "actas de votación" on www.hcdn.gob.ar.
AR4 still holds: that host is read by the monitor script on the Mac Mini
and never by a Claude session, so **nothing on www.hcdn.gob.ar was fetched
to build this** (not a page, not robots.txt). The step is built blind and
its reader is **unmeasured**.

What it rests on: this doc (www.hcdn.gob.ar answers at once; its robots.txt,
as read on 9 October, names AI crawlers including Claude-Code and ClaudeBot
and allows `*`, and our UA is not on its list), and public search-engine
listings of HCDN's acta PDFs. Every acta those listings show is on
votaciones.hcdn.gob.ar (`/pdf/acta/<n>`, `/assets/actas-historicas/<year>/
<período><type><session>_<meeting>_R<n>.pdf`), each a "Votación Nominal"
with the expediente, date, majority, totals and every diputado's name,
bloc, district and vote. So the likeliest first finding is that the www
section only links to votaciones.hcdn.gob.ar, the known block.

`tools/ar_hcdn_actas.py`, a step of `jobs/ar-weekly.sh` after the collector,
skipped on GitHub's backup run (one log line):

- robots.txt through `src/robots_guard` (every redirect hop asked; an
  unreadable robots.txt is a refusal), the honest UA, no retries, a 30 s
  timeout, 10 s between requests or robots.txt's Crawl-delay if longer, at
  most five minutes;
- the listing: remembered from the last run, or (first run) found once on
  the home page by its link text ("actas de votación", "votaciones"); a link
  to votaciones.hcdn.gob.ar is recorded and not followed (the collector's
  weekly knock covers that host);
- what the listing holds: actas linked, the newest date, formats (PDF, HTML,
  CSV, spreadsheet) and the hosts serving them;
- only if the listing is allowed, answered and links actas on an hcdn host
  other than votaciones: at most three of the newest documents. An acta
  whose member-by-member positions resolve to at least 100 diputados of the
  HCDN roster in `ar_members` is stored as the Senate's are
  (`ar_divisions`/`ar_votes`, key `dip-acta-<id>`, chamber `diputados`, bloc
  per vote); a name that matches no single roster entry is dropped and
  named in a gap, never guessed. The edition labels such a vote "Chamber of
  Deputies".
- Any refusal, timeout or bot page: a `[gap]` line and a gaps row (feed
  `ar-hcdn-actas`), and the step stops for the run.

It writes `data/ar-hcdn-actas-probe.json` (the latest probe in full, twelve
runs of history) and a `ar-hcdn-actas: VERDICT ...` line: `reader-live`,
`reader-possible`, `no-member-votes`, `actas-on-votaciones`,
`listing-unparsed`, `blocked` or `not-found`.

Prerequisite for storing anything: the HCDN roster. The published store
(sha 6b80007812c7, pulled 21 October 2026) holds **no diputados in
`ar_members`** (72 senators only): the roster comes from datos.hcdn.gob.ar
and is skipped whenever that portal refuses the register. Until it lands,
a good acta reads as `reader-possible` and nothing is stored. (Fixed the
same day: next section.)

## The Diputados roster first (21 October 2026, branch `ar-roster`)

Chris, 21 October: fix the roster. From the Mac Mini, datos.hcdn.gob.ar has
answered one request a run (the 10 and 17 October weeklies each read
October's register and were refused September), and the roster was asked
last, after a refused register, so it was never asked. Now
`tools/ar_rollcalls.py` makes **one datos.hcdn.gob.ar request a run, never
more, with no retry** (its own client, `max_retries=0`; a refusal is one
gap), to the first of:

1. **the Diputados roster**, when it is due: fewer than 200 sitting
   diputados stored, the last reading older than 30 days, or a new chamber
   since it was read (half the seats renew on 10 December of odd years;
   mandates end on the 9th);
2. **the watched expedientes**, while one is missing from `ar_bills`;
3. **the register**, one calendar month, the newest (since the same day,
   the month of the rotation: next section).

So the roster costs the register one week in five, and the register now
moves one month a week (it was getting no further on the Mini anyway).

**Measured** with one read-only request from the Mac Mini on 21 October 2026
(the weekly's own roster query, into a scratch database in /tmp, removed
afterwards; the store untouched): 382 bloc spells answered, **257 sitting
diputados** stored, 21 blocs, all 24 districts, mandates ending 9 December
2027 or 2029. The rows are the Senate's shape (`dip/HCDN3166`,
`diputados`, `AGUERO, GUILLERMO CESAR`, bloc, district, term dates,
`current=1`). The whole answer is the test fixture
(`tests/fixtures/ar/hcdn_diputados.json`).

Name spelling, for `tools/ar_hcdn_actas.py`'s matching: the datastore
serves names in capitals without vowel accents, but **drops Ñ and Ü**
(`IBAEZ`, `MUOZ`, `NUEZ`, `BRGGE`), as it drops accented capitals in bloc
names, and prints a nickname in quotes (`ALI, ERNESTO "PIPI"`). Names are
stored as served; the actas reader also tries an acta's line with Ñ and Ü
removed and indexes a nicknamed member with and without the nickname.

## The register's month rotates (21 October 2026, branch `ar-register-rotate`)

Chris approved, 21 October. With one request a run, the register's turn
always went to the current month, so the filings HCDN publishes in a
month's last days (a Trámite Parlamentario appears a few days after entry,
and corrections are back-dated) were never read once the month turned, and
the backfill to March 2024 never moved. Now `register_turn` picks the one
month of each register turn, the first that applies:

1. **the month just ended, once more**, 7 to 20 days after it closed (one
   to two weeks for the late filings; the third week only makes up a turn
   the roster or a watched key took);
2. **one older month**, every third register turn (`BACKFILL_EVERY`), a
   cursor walking back from the month before last to March 2024
   (`FIRST_PROYECTOS_DATE`); nothing once the floor is read;
3. **the current month**, otherwise.

Still exactly one datos.hcdn.gob.ar request a run, no retry, and a refusal
is one gap that moves nothing (the same month is asked next time). The
state is two kinds of `ar_reads` row: `register/rotation`
(`{"since_backfill": n, "cursor": "YYYY-MM-01"}`) and one
`register/month/YYYY-MM` per month read (rows, which turn, the day). The
first backfill month is the month before last; at one month in three the
thirty months back to March 2024 take about ninety register turns, so the
backfill is a slow background walk, as agreed: the current month and the
late re-read come first. `--since` still forces the old windowed re-read.

Simulated over weekly runs from nothing recorded (roster fresh, watched
keys stored): 24 October reads October, 31 October October, 7 November
the backfill's first month (September 2026, which the Mini was refused on
the 10th and 17th), 14 November October once more (late), 21 November
November, 28 November August (backfill), 5 December December, 12 December
November (late), 19 December July (backfill), and so on.
Tested offline (`tests/test_ar_rollcalls.py`, `RegisterRotationTests`);
nothing was fetched from datos.hcdn.gob.ar for this change.

## The Diputados roster: a second route (21 October 2026, branch `ar-roster-alt`)

Chris, 21 October: find another route for the roster. That morning's
weekly on the Mini (01:08 UTC) gave the roster its one datos.hcdn.gob.ar
request, and the portal accepted the connection and never answered: the
gap row reads `members diputados: fetch failed after 1 attempt(s) ...
(The read operation timed out)`. (The one-request measurement from the
Mini the same day had been answered; the portal's rationing of an address
is undocumented, see above.) AR4 stands: no Claude session fetched
datos.hcdn.gob.ar or www.hcdn.gob.ar for this, from anywhere.

Routes checked, every request through `src/robots_guard`:

| Route | Finding |
|---|---|
| datos.gob.ar (national CKAN) | robots.txt disallows `/api/` (and asks Crawl-delay 10), so the CKAN API was not used. Its public search pages (allowed) for "diputados", "legisladores", "congreso" and "cámara de diputados" find no HCDN dataset: the only Congress dataset is the Jefatura de Gabinete's questions. HCDN's datasets are not federated there. `/data.json` answers 404. |
| Cámara Nacional Electoral (electoral.gob.ar) | publishes candidacy and parity statistics per election (`/nuevo/paginas/datos/`), not who sits; the bloc is a chamber construct no electoral source has. |
| Dirección Nacional Electoral, Boletín Oficial | results by list and decrees; no roster by name. |
| Wikidata (P39 = Q18229570, "diputado de Argentina") | 760 statements without an end before today, but 579 carry no dates at all and only 2 start on 10 December 2025, 36 carry a parliamentary group: it cannot say who sits today. |
| GitHub copies of HCDN data | third-party projects (some scrape www.hcdn.gob.ar); not used. |
| **es.wikipedia.org, "Anexo:Diputados nacionales de Argentina (2025-2027)"** | robots.txt allows `/wiki/`. One page names **all 257 sitting diputados** with district, bloc, legal mandate and the date each took the seat. Used. |

Built (`tools/ar_rollcalls.py`, `pull_diputados_fallback`): when the HCDN
roster is due and refused, the refusal is still a gap (the weekly exits 3)
and then the run reads that page once with the collector's guarded client.
datos.hcdn.gob.ar stays the preferred route: it is asked first whenever the
roster is due (the same rule as #314: fewer than 200 sitting, older than 30
days, or a new Cámara). Rows keep #314's shape (`diputados`, `APELLIDO,
NOMBRES` in capitals with vowel accents folded, district in HCDN's form,
term dates, `current=1`); **Ñ and Ü are kept** (`IBAÑEZ, MARIA CECILIA`),
which `tools/ar_hcdn_actas.py` folds to N/U and also matches against an
acta printed without them. Keys: a member the store already holds under an
HCDN ID keeps that key and HCDN's spelling and bloc; anyone else is
`dip/wp-<folded name>`, and the next HCDN roster read hands each such row's
votes to its HCDN key and removes it (`retire_fallback_keys`). Matching
never guesses: the same folded name, else the same district with one
surname inside the other and a given name in common, and only when exactly
one HCDN member fits.

**Measured live** on 21 October 2026 against a scratch copy of store sha
952481f70a3a (which held 72 senators, 0 diputados): one request to
es.wikipedia.org, **257 sitting diputados stored**, 24 districts, 19 blocs,
130 mandates ending 9 December 2027 and 127 on 9 December 2029. Compared
with the HCDN roster the Mini read the same day
(`tests/fixtures/ar/hcdn_diputados.json`): **256 of 257 are the same
member** (236 by identical name, the rest by the looser rule: HCDN prints
`LEMOINE, LILIA` for Bolukalo Lemoine, `VELAZQUEZ, M. ELENA`, `CHICA,
JORGE` for Chica Muñoz), with district and mandate end agreeing for all
256. The one left over is HCDN's `BENEGAS LYNCH, BERTIE` (the page:
Alberto), stored under his own Wikipedia key.

Caveats:

- **Not official.** Wikipedia is maintained by volunteers. The seats
  matched HCDN's on the day; the **blocs are the page's own, dated by its
  note ("actualizada al 14/05/2026")**: it still prints Innovación Federal
  for the nine HCDN lists as Argentina Federal, and one Frente de Izquierda
  for HCDN's three. The edition's per-vote bloc comes from each acta, not
  from this roster.
- **Licence.** CC BY-SA 4.0. The roster is used to identify members, not
  republished; if a page ever shows the roster's blocs, credit "Wikipedia
  contributors, CC BY-SA 4.0".
- **Names.** 21 of 257 are printed longer than HCDN prints them; an HCDN
  acta naming one of those (`VELAZQUEZ, M. ELENA`) will not resolve until
  the HCDN roster lands. The actas reader's threshold of 100 resolved names
  is unaffected.
- The page is found by the Cámara's dates (`chamber_period`): from 10
  December 2027 it asks for "(2027-2029)"; a page not yet created, or one
  listing fewer than 200 sitting, is a second gap and nothing is stored.

## Petitions and initiatives: second look (21 October 2026, branch `petitions-more`)

Nothing new built. The national consultations reader (`src/petition_sources/ar.py`) stands.

- **Iniciativa popular** (Law 24.747) is filed in the Chamber of Deputies, whose hosts we never read (AR4: never www.hcdn.gob.ar or datos.hcdn.gob.ar).
- **The Senate** (www.senado.gob.ar, robots.txt allows all) files citizens' communications as "asuntos particulares" inside the Asuntos Entrados of each session; its open data (`/micrositios/DatosAbiertos/ExportarListadoAsuntosEntrados/json`, 457 rows) only links each session's PDF. Those entries name private petitioners and carry no signatures or deadlines: not collected.
- No national e-petition platform.


## Senate speeches and pedidos de informes (21 October 2026, parity packages 10 and 11, branch `speeches-questions`)

Built: `tools/ar_chamber.py` (tables `ar_speeches`, `ar_questions`, `ar_record_reads`), a step of `jobs/ar-weekly.sh`. **The Senate only**: under AR4 the Cámara's hosts (www.hcdn.gob.ar, datos.hcdn.gob.ar) are read only by the Mini's own steps, once a run, and never by this collector, so Diputados' speeches and pedidos de informes are a recorded gap.

- **Speeches**: the Senate's open data lists every versión taquigráfica (`ExportarListadoVersionesTac/json`, whose "JSON" has trailing commas, stripped before parsing); each is a PDF with a text layer, its ÍNDICE giving the agenda items and each contribution opening "Sr. Apellido.-". The chair and the Secretaries are left out; a senator is joined to `ar_members` only when one sitting senator carries the surname (and given names where printed). The newest on 21 October 2026 was of 24 September. **25 October 2026:** the weekly of 24 October stored nothing ("0 Senate sitting(s) since 2026-10-03"): the record is published weeks late, so the speeches step now reads `SPEECH_LOOKBACK_DAYS` (60) back; the older layout (SUMARIO, an item's number on its own line, "Sr. Senador Pichetto. –") is read too (`VT_READER` 'vt-2' re-reads older reads); the history backfill's period is relabelled `since-2010-vt2` (the first was recorded done after the weekly's six-record cap). Scratch run from 26 August: 3 records, 377 contributions, 5 speeches on our ground.
- **Pedidos de informes**: the Asuntos Entrados of each sitting (`ExportarListadoAsuntosEntrados/json`, a PDF each): every "De Comunicación / De Resolución del Senador X, que solicita informe ..." entry, keyed by its S. number. `answered` stays 'untracked' in `ar_questions`; **since 25 October 2026 the replies are read into `pq_answers`** by `src/pq_answers_ar.py` (run by tools/chamber_step.sh): each pedido's expediente page lists them (table PRESIDENCIA/OFICIALES VARIOS, `PE RP 468/18 10-01-2019` for S-1801/17), the reply's own page (`verExp/468.18/PE/RP`) links its PDF (often a scan: OCR on the Mini; the ministry's reply is often an embedded attachment, read too).
- **Measured live** on a scratch copy of store sha 4432bac27535, from 1 September: 2 versiones taquigráficas (17 and 24 September), 298 contributions, **2 speeches on our ground**; 32 pedidos de informes in 2 Asuntos Entrados, **0 on our ground**.

## The Jefe de Gabinete's written answers: blocked by robots.txt (23 October 2026, branch `tier2-pq-secleg`)

The closest analogue of the UK's written answers is the Jefatura de Gabinete's Informe de Gestión to each House (Constitución art. 101: the members' written questions and the Government's answers). It is published as PDFs on www.argentina.gob.ar, whose robots.txt (asked 23 October 2026) says `Disallow: /*.pdf$` with Crawl-delay 10. Not read: a gap until the Jefatura gives permission or publishes them as data. The Senate's pedidos de informes (tools/ar_chamber.py) await their first Mini run. See docs/country-parity-handover.md, "Source the data where we are short".

## Diputados committee agenda (29 October 2026: Chris, "Extend ... the Argentina Diputados agenda")

The week ahead, the sittings page and the forward agenda showed the Senate only.
`tools/ar_hcdn_actas.py`, the scheduled Mac Mini monitor (AR4), now reads
`https://www.hcdn.gob.ar/comisiones/agenda/` ("Agenda Parlamentaria", linked from the
home page the monitor read on 24 October) before the actas: robots.txt first (the
24 October read allows `/comisiones/`), the 10 s floor or Crawl-delay, no retry; then
at most 12 meeting pages it links that no earlier run read (their subjects are cached).
Each meeting: date, time, committee, room, subject and the expedientes it names
(`1234-D-2026` -> `dip/1234-D-2026`, as the Senate agenda's). Written to
`data/ar-hcdn-agenda.json` (committed with data/); `tools/country_agenda.py ar`, later
in the same job, adds the meetings dated from today to the window's end to the Senate's
points (`src/agendas/ar.py` `fill_from_store`), so both chambers are classified (a
committee on its subject, never its name) and stored under cc `ar` in one step. A cache
older than 8 days is not shown. The GitHub backup never asks the host; it shows the
Mini's last read.

**Built blind** (`src/agendas/ar_hcdn.py`, hand-written fixtures
`tests/fixtures/ar/hcdn/agenda-fixture-*.html.gz`): no Claude session may fetch the
host, and no copy of the agenda page was in the Mini's raw archive. The parser reads the
page's text (day headings, a committee line, a time, the lines after it), blocks or table
rows alike. The first scheduled run is the sample: its log line `ar-hcdn-actas: committee
agenda: N meeting(s) ...` and the probe file's `agenda` entry say what was read, and the
page itself is in the Mini's raw archive (`data/raw/<date>/ar-hcdn-actas_agenda.json.gz`).
A page that parses to nothing is a gap (`agenda-unparsed`), never a crash; fit the parser
on that copy. Cost: 2 to 14 requests a week on the Mini, about 20 s to 2.5 minutes at the
10 s floor; no Actions minutes.


## Bills stale, Boletín blocked, two speeches (13 November 2026, the all-countries audit)

**What the store showed.** No Diputados expediente published after 6 October 2026 (212 stored); the Boletín Oficial unread since at least 19 October; 2 Senate speeches.

- **The register.** The Mini's one datos.hcdn.gob.ar request a run was answered twice in five weekly runs (29 October, the watched keys; 31 October, the decrees' join). The turns that were answered went to the roster, the watched keys and the decrees, and the register's turns (17 October, 7 November) were refused. So the register was last read on 10 October. The Bicameral's dictámenes step was also making four attempts (the client's retry ladder) where its docstring promised one. It now makes one (`src/secondary_leg_sources/ar.py`).
- **The Boletín Oficial.** `www.boletinoficial.gob.ar/robots.txt` timed out from the Mini on every weekly from 24 October (gaps `ar-govdocs-bo`). A GitHub runner read it, and `/seccion/primera`, on 13 November (probe-hosts run 43447151110). So it blocks the Mini, not GitHub.
- **The GitHub half** (`jobs/ar-weekly.sh`, `tools/github_half.sh`, input `github_half` on `ar-weekly.yml`). The Mini asks for the half when the Boletín does not answer it, or when the newest stored Diputados expediente is older than 14 days (`tools/ar_register_age.py`, `AR_REGISTER_STALE_DAYS`). The half reads the Boletín Oficial's week and takes one datos.hcdn.gob.ar turn from GitHub's address (`ar_rollcalls.py --no-senate --no-members`). The Mini then takes its own one turn, and reads only the consultations when GitHub had the Boletín. That makes one request a run from each address. www.hcdn.gob.ar is never read from GitHub (AR4).
- **Speeches.** The weekly's 60-day window started with the reader in late October, so the 2026 sittings before mid-September were never read, and the history backfill walks forward from 2010. The weekly now reaches back to 1 January of the year before, newest first, six records a run (`tools/ar_chamber.py`, `SPEECH_YEARS_BACK`). History before that stays with the nightly drain.
- **HCDN.** A chaser to the Dirección de Información Parlamentaria (TE 516) asks about the datos.hcdn.gob.ar refusals as well as votaciones.hcdn.gob.ar. It is drafted in Chris's Gmail and has not been sent.

### Follow-up, same day (Chris: "find solutions for all the remaining gaps")

- **Senate amendment texts from scanned Órdenes del Día** (64 votes unreadable): a page with no text layer is now read by OCR (Tesseract 'spa' on the Mini, `src/amendtext_ar.ocr_text`). A page with a text layer keeps it. Without Spanish OCR data it stays a gap. Unreadable reads are not cached, so the next weekly retries them.
- **Diputados roll calls and speeches**: the Mini's probe now also asks `/sesiones/` (PR #648) and records its links to votes, actas and versiones taquigráficas.
- **The register's second route**: the probe reads the newest Trámite Parlamentario linked from the home page once a run, as a measurement: expediente numbers named and how many ar_bills lacks (`tramite` in `data/ar-hcdn-actas-probe.json`), with the page in the raw archive. Nothing is stored from it until a reader is fitted to the real page.
- **Third-party mirrors checked**: FFA-Argentina/HCDN-votaciones (GitHub) holds roll calls from 10 December 2025, last updated 13 March 2026, with no licence. It is stale and not used. No other maintained mirror was found.
- **Jefatura de Gabinete written answers**: still blocked by argentina.gob.ar's robots.txt (`Disallow: /*.pdf$`). Reading them needs the Jefatura's permission.

### Second follow-up, same evening (Chris: "build the mini reader and explore all other options")

- **The Jefe de Gabinete's written answers** (`tools/ar_jgm_informes.py`, Mac Mini only under AR4). The Cámara's Dirección de Información Parlamentaria keeps every Informe de Gestión: an index at `www.hcdn.gob.ar/secparl/dgral_info_parlamentaria/informes/index.html` and the PDFs on www3.hcdn.gob.ar (`.../dip/informes/informe_142.pdf`). Both were found through a search engine and neither was fetched by a Claude session. Each weekly reads the index, then at most two informes not yet read, newest first, back to N° 77 (2010). Questions on our ground ("PREGUNTA N° n" ... "RESPUESTA", under their "BLOQUE ..." heading) go to `ar_questions` (kind `jgm-informe`, key `JGM-<informe>-<n>`), with the answer in `pq_answers`. The reader was built blind. `data/ar-jgm-informes.json` records what each run saw, and an informe that parses to no question is a gap and is not marked read. The permission email to the Jefatura is drafted. No public address was found: the Jefatura's pages obfuscate theirs.
- **The register from the daily bulletins** (`Probe.fill_tramites` in `tools/ar_hcdn_actas.py`). The newest Trámite Parlamentario, already read as a measurement, now fills `ar_bills`, as do up to five earlier bulletins while they still name expedientes the store lacks. Each entry's text up to the next expediente number is its extracto, stored through `ar_rollcalls.store_bill` with the bulletin's date and `HCDN<periodo>TP<numero>`. The register's own title overwrites it when datos.hcdn.gob.ar answers. This was built blind too: the probe file's `tramite` carries counts and a sample.
- **Leads not built yet.** (1) The Diputados Diario de Sesiones PDFs on www4.hcdn.gob.ar (`/dependencias/dtaquigrafos/diarios/periodo-NNN/diario_YYYYMMDDNN.pdf`): Diputados speeches, and possibly the inserted roll-call actas. (2) The press office's transcripts of the Jefe de Gabinete's sessions (`www3.hcdn.gob.ar/dependencias/prensa/archivos/InformedeGestion<ddmmyyyy>.pdf`). (3) Per-bill pages (`hcdn.gob.ar/proyectos/proyecto.jsp?exp=NNNN-D-YYYY`) for authors and committee referrals. The Mini's `/sesiones/` links (`sesiones_links` in the probe file) after Saturday's run show which of these the chamber links.

## While the Cámara's sites are down (19 November 2026, Chris: "News watch and YouTube")

**Why nothing from Diputados since 13 November.** Every hcdn.gob.ar host we read (www, www3, datos, votaciones) fails the TLS handshake from the Mini and from GitHub. The Cámara put its websites into "mantenimiento preventivo" because of "la ola global de ciberataques" (Parlamentario.com and Urgente24, 13 November), with no date for their return. It is not a block on us: the register, the bulletins, the actas and the informes readers resume on their own when the hosts answer.

- **Congress in the news** (`tools/ar_news.py`, table `ar_news`, a step of the Argentina weekly on both runners). Parlamentario.com's WordPress RSS (`/feed/?paged=N`; robots.txt allows everything; about two days a page), read back to the newest stored headline less two days, at most twelve pages. The site's terms (clause 12(b)) forbid copying its content without authorisation, so only what a feed reader shows is kept: headline, link, date, the site's categories and the feed's own summary, clipped to 400 characters. The article (`content:encoded`) is never stored. Headlines are classified with taxonomy-es for `ar` on headline and summary (`areas`) and on the headline alone (`title_areas`). The edition's "Congress in the news" section lists only headline matches, as a date, areas and a linked headline. First live read (MacBook Air, 19 November 2026): page 1 is `/feed/` (`?paged=1` is a 301 the client's curl fallback does not follow); 279 headlines from 5 to 19 November, 20 on our ground with the summary, among them opinion pieces on the Pope matched only through "Iglesia" in the summary. Every clear hit (the "Latidos" abortion bill, the ESI anniversary, suicide prevention, the UN gender-violence abstention) matched on its headline, hence the edition's rule. The site's Diputados category feed stopped in 2024/25, so the main feed is read and the categories are kept as labels, not used as a filter.
- **Speeches from the Cámara's YouTube channel: not built.** youtube.com's robots.txt disallows `/feeds/videos.xml` and `/api/` (the caption track endpoint) for every crawler, and the YouTube Data API's `captions.download` needs the channel owner's authorisation. Reading the captions automatically would break our robots rule. The routes left are the Cámara's own Diario de Sesiones PDFs on www4.hcdn.gob.ar (the lead above) once the hosts return, or asking the Cámara for the caption files.

## Diputados 2019-20 from Wayback copies of the vote pages (6 December 2026)

Chris, 5 December 2026 (decision card, then in his own words): "fetch Wayback
copies of HCDN vote pages". `tools/ar_wayback_votes.py`
(`jobs/ar-wayback-votes-backfill.sh`, Mac Mini, by hand) asks web.archive.org
only, never an hcdn.gob.ar host (AR4 stands for the Chamber's own hosts). It
lists every archived `votaciones.hcdn.gob.ar/votacion/<id>` capture, reads each
id no route holds (newest capture that serves), and stores it as
votaciones-ar-datasets does (`dip-vot-<id>`), skipping a vote another route
holds at the same time. The listing of 5 December holds 1,783 vote ids, 115 of
them in the 3892-4030 gap (15 May 2019 to late 2020); each page has the title,
date, result, majority, totals and every deputy's name, bloc, province and vote.

## Diputados actas emailed by the Chamber (10 December 2026)

The Chamber answered our access request (Trabajo Especial 584, ex 516) on 9
December 2026 by emailing all 95 roll-call actas of 2019 as the PDFs
votaciones.hcdn.gob.ar publishes, and offered the later years once we confirm.
The actas no other route held (15: 20 Nov 2019 and 20 Dec 2019, Ley de
Solidaridad Social) are committed under `data/ar/hcdn-supplied/2019/`.
`tools/ar_hcdn_supplied.py` stores them (key `dip-acta-<file stem>`, source_url
the Chamber's acta URL) when `jobs/ar-wayback-votes-backfill.sh` runs on the
Mini. Nothing is fetched from any hcdn.gob.ar host (AR4).

- A vote is held when another route stored the same acta number at a time
  within 3 minutes, as printed or three hours out. A time window alone is too
  coarse, because a long sitting votes every few minutes.
- The actas print both surnames and every given name ('SAND GIORASI, Nancy
  Aracely'), where the roster has one of each ('SAND, NANCY'). When the usual
  matcher finds no one, `loose_match` takes the one roster name whose surname is
  the printed surname or its first word and which shares a given name. Where two
  names fit, the acta's province decides; otherwise the name is left out
  (matcher 2, 10 December 2026; files read under matcher 1 are read again).
  Each December 2019 vote then holds 255 of 256 seats, the other seat being
  vacant.
- Later years: drop each emailed batch into `data/ar/hcdn-supplied/<year>/`,
  keeping only files no route holds, list every received file in
  `received.txt`, and run the job again.
