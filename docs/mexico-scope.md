# Mexico: scoping the Congress monitor

Probed live on 9 October 2026, from the laptop in London and from GitHub's
runners. Every number below was measured, not estimated; where something
was not measured, it says so. Federal Congress first; the 32 state
congresses are listed at the end for later.

Raw responses: `data/raw/2026-10-09/mx-probe_*.json.gz` (126 files,
gitignored like the rest of the raw archive; the same files were uploaded
as the probe workflow's artifacts). The probes ran through `src/http.py`
(honest UA, retries, throttle), with robots.txt read first and at least two
seconds between requests to a host (`tools/mx_probe.py`).

## Decisions already taken (Christopher, 9 October 2026)

- **Own edition**, delivered to Christopher alone (Slack DM), as the US.
- **Shared taxonomy concept**, but no existing taxonomy file is edited. The
  Spanish terms below are a PROPOSAL; Christopher approves before a
  `config/taxonomy-es.yaml` is generated. Spain and Argentina are scoped in
  parallel in Spanish, so each term is marked Mexico-only or general.
- **Federal Congress first** (Cámara de Diputados and Senado); the state
  congresses later.
- **Mac Mini is the default runtime, GitHub Actions the backup.** No new
  paid services. Nothing is ever posted publicly.

## The three findings that shape everything

### 1. Mexico's federal hosts refuse the UK

| Host | From the laptop (BT, London) | From a GitHub runner |
|---|---|---|
| gaceta.diputados.gob.mx | TCP timeout | **200** |
| sitl.diputados.gob.mx | TCP timeout | **200** once the TLS chain is completed (below) |
| www/web.diputados.gob.mx | TCP timeout | 200 (web needs the same TLS fix) |
| www.senado.gob.mx | **403, Imperva/Incapsula challenge** | not requested: robots.txt (below) |
| sil.gobernacion.gob.mx | 200, but a stub portal | 200 with the TLS fix; still the stub |
| nsil.gobernacion.gob.mx (the new SIL) | connection refused | **connection refused** |
| datos.gob.mx (national open data) | 403 (Akamai) | **403** |
| gaceta.diputados.gob.mx:8080 (eXist XML database linked from SITL) | not tried | timed out |

All of diputados.gob.mx sits on one block (201.147.98.x) that drops UK
connections; it answers US addresses. **The Mac Mini is on Christopher's UK
network, so it almost certainly cannot reach the Chamber either** (not
measured from the Mini itself: the laptop cannot reach the Mini). Hence the
runtime decision below: the Mini keeps the clock and dispatches the job;
a GitHub runner does the work.

### 2. The English taxonomy is blind to Spanish, as it was to German

`config/taxonomy.yaml`, unchanged, run over the LXVI Legislature:

| Corpus | Items | Matched on our ground (not area 11) |
|---|---|---|
| Iniciativa titles (Gaceta lists) | 8,247 | **3** (two "LGBTIQ", one "Agenda 2030") |
| Recorded-vote titles (SITL) | 285 | **0** |

### 3. Votes are rarely on our ground; iniciativas are where it is

The draft Spanish terms below, run over the same corpora:

| Corpus | Items | Tier-1 on our ground | Any tier on our ground |
|---|---|---|---|
| Iniciativas, LXVI (since 29 Aug 2024) | 8,247 | **161** | 426 |
| Iniciativas presented since 1 Sep 2026 | 912 | **22** (about four a week) | |
| Recorded votes, LXVI | 285 | **0** | 4 |

The four votes are two on trafficking (Ley General de Turismo, 3 March
2026; Código Penal Federal articles 199 Octies and Nonies, 29 April 2026),
one on femicide (constitutional article 73, 21 April 2026) and one on
children's online protection (29 April 2026). None is abortion, euthanasia, marriage, gender or
religion. This is the German shape again: the Chamber votes on what the
majority has agreed, and our issues live in iniciativas that are presented,
sent to committee and given extensions ("prórroga": 3,628 of 8,247 entries)
without ever reaching the floor. **A monitor built on votes alone would be
accurate and almost always empty.** Votes are still collected in full,
because the day one of these reaches the floor is the day the 5CA matters.

Iniciativas on our ground found by the draft terms, by area (tier 1 / any
tier): abortion 8 / 18, assisted dying 16 / 20, gender medicine 0 / 1,
conversion practices 0 / 0, sex-based rights 13 / 129, parental rights and
education 6 / 61, free speech 8 / 76, religious freedom 12 / 13, marriage
and family 9 / 30, surrogacy and embryology 11 / 11, prostitution and
trafficking 65 / 67, organ donation 15 / 15. The tier-2 totals for areas 5,
6 and 7 are mostly noise from "feminicidio" (47), "redes sociales" (32),
"paridad de género" (22), "lenguaje incluyente" (21) and "violencia
política" (16); see the term notes.

Examples, read by hand: 66/1130 and 66/1244 (interrupción legal del
embarazo, Código Penal Federal articles 329 to 332, both PT), 66/1956
(decriminalisation of abortion, Morena), 66/6709 (euthanasia, Morena),
66/3543 (muerte asistida), 66/774 (conscientious objection, PAN), 66/7722
and 66/7629 (surrogacy, for and against), 66/3273 (child marriage, PAN).
They seed `config/watchlist-mx.yaml`.

## What the Chamber of Deputies publishes

### Gaceta Parlamentaria (gaceta.diputados.gob.mx): works from a runner, open, no key

Static HTML, ISO-8859-1, one Apache server, no robots.txt (404).

- **Iniciativas, one list per period**:
  `/Gaceta/Iniciativas/66/gp66_a<year><period>.html`, period one of
  `primero`, `segundo`, `perma1`, `perma2` (the Comisión Permanente in
  recess), `extra1`. Indexed from `/gp_iniciativas.html`. Nine lists exist
  for the LXVI (19 KB to 1.17 MB, about 4.9 MB in all); the rest 404 until
  their period starts. **8,247 entries.** Each entry carries the title, the
  presenter and party ("Presentada por la diputada ..., Morena."), the
  committee ("Turnada a la Comisión de Justicia."), every later step
  (prórroga, dictaminada, aprobada with the vote counts, desechada,
  retirada, publicado en el DOF), a link to the Gaceta issue, and the
  entry's **sequence number** in brackets: "(7223)". That number is the
  key. Origin, measured: deputies 7,664, Senate 296 (121 of them minutas),
  state congresses 197, the Executive 59, citizens 1. Statuses: prórroga
  3,628, turnada 3,515, retirada 270, publicada 212, aprobada 173,
  desechada 48, none yet 401.
- **Quirk: provisional numbers.** The newest 410 entries carry "(783X)"
  style placeholders until the Gaceta numbers them. Stored under
  `66/p/<gaceta anchor>` and re-keyed in place when the number appears.
- **Quirk: the list's own dates can be wrong.** The LXVI's first vote is
  printed "el jueves 29 de agosto de 2021" under the session heading 29 de
  agosto de 2024. The session heading is used.
- **387 "Votación" links** inside iniciativa entries point at the vote that
  decided them: this is the only machine link between an iniciativa and a
  vote anywhere in Mexico's federal data.
- **Votes, one list per period**: `/Gaceta/Votaciones/66/vot66_a<year><period>.html`
  (7 lists, **307 vote tables** in the LXVI). Each table,
  `/Gaceta/Votaciones/66/tabla<y>or<p>-<n>.php3` (about 5.7 KB), gives
  totals by group (Favor, Contra, Abstención, Quórum, Ausente). 73 of the
  307 list entries (votes "en lo particular") print no counts; the table has
  them. Per-deputy names come from a POST form on the table
  (`/voto66/ordi22/lanordi22.php3`, `evento`, `lola[<group><sense>]`):
  names only, no ids, inconsistent capitals ("AGUILERA CLARO ZARIA").
  SITL is better for positions.
- **The iniciativas search** (`base/inis/66/gp66_b_encuentra.php3`) returns
  nothing: its database says "actualizada el 31 de julio de 2024".
- Quirk: page titles are stale templates ("segundo periodo ordinario del
  primer año" on the second year's page).

### SITL / INFOPAL (sitl.diputados.gob.mx/LXVI_leg/): works from a runner, open, no key

The Chamber's information system. HTML, UTF-8, robots.txt answers 403 (no
rules served; RFC 9309 treats an unavailable robots.txt as no restriction).

- `votaciones_por_periodonplxvi.php`: the periods with votes. Seven:
  pert 1, 3, 5, 6, 8, 10, 11.
- `votacionesxperiodonplxvi.php?pert=<n>`: the votes of a period, under
  date headings. **285 votes in the LXVI to 7 October 2026**: 52, 47, 21,
  77, 72, 5 and 11 by period. Vote ids (`votaciont`) run 2 to 307 with gaps.
- `estadistico_votacionnplxvi.php?votaciont=<n>`: totals by group (a
  favor, en contra, abstención, solo asistencia, ausente, total) and a link
  per group.
- `listados_votacionesnplxvi.php?partidot=<g>&votaciont=<n>`: every
  deputy of that group with **their SITL id (`iddipt`) and position**. One
  page per group per vote, so about nine pages a vote. Party at the vote
  comes from the group the list is filed under.
- `listado_diputados_gpnp.php?tipot=TOTAL`: the 500 sitting deputies with
  SITL id, state and district or list seat (Morena 254, PAN 69, PVEM 61,
  PT 49, PRI 37, MC 29, independent 1). The group is named only by a logo.
- `condiciones_iniminpropolxvi.php`: a POST query form over iniciativas,
  minutas and proposiciones ("Con datos al 02 de octubre 2026"). Not used:
  the Gaceta lists carry the same entries with their progress.
- **Quirk: TLS.** sitl and web send only their leaf certificate, so urllib
  and curl both refuse them (`unable to get local issuer certificate`).
  The missing intermediate (DigiCert's RapidSSL TLS RSA CA G1, the same one
  gaceta sends) is in `config/mx-ca-intermediates.pem` with its SHA-256;
  verification stays on. It expires 2 November 2027.
- **Quirk: mixed encodings.** The vote lists are UTF-8 with one Latin-1
  byte in a CSS comment, so a whole-page fallback garbles every name. The
  collector decodes line by line.

**Matching SITL to the Gaceta.** A SITL vote finds its Gaceta table by
date and counts (favor, contra, abstención). On the 14 votes probed, 10
matched from the list alone; the other four were "en lo particular" votes,
whose counts come from the table page. In the live run, 228 of 250 votes
matched (91%); SITL lists 285 votes and the Gaceta 307 tables, so some
tables have no SITL vote (the Mesa Directiva election, for one).

### Rate limits

None published, none met. The probes and the live run ran at one request
a second per host (`HOST_DELAY`): 2,105 requests in 35 minutes without a
single 429, 5xx or timeout. Not measured: whether a faster rate is
tolerated. Do not test it.

## What the Senate publishes: blocked

- **www.senado.gob.mx sits behind Imperva (Incapsula)** and served the
  laptop a bot challenge on every page, homepage included. Per the Canada
  rule, a challenge is recorded, never solved.
- **Its robots.txt reads `User-agent: *` / `Disallow: /#test`.** Under the
  robots standard `#` starts a comment, so this is `Disallow: /`, the whole
  site. It is probably a mistake for a harmless test path, but read as
  written it forbids everything, so nothing on senado.gob.mx was requested
  from the runner. Christopher's call (Waiting on Chris).
- What the Senate's activity looks like from the Chamber's side: 296
  iniciativas by senators or the Senate (121 minutas) are in the Gaceta
  lists with their progress, because they reach the Chamber. **Senate votes
  and per-senator positions are not available from any open source
  measured.**
- **SIL (Secretaría de Gobernación)**, which historically compiled both
  chambers (iniciativas, votes, legislators): the old portal
  (sil.gobernacion.gob.mx) is now a shell pointing to nsil.gobernacion.gob.mx,
  which **refuses connections from the UK and from GitHub's runners**
  alike. Its robots.txt disallows only the legislator-profile scripts.

## Keys (never titles)

- Deputy: `66/<SITL dipt>`, per legislature.
- Iniciativa: `66/<Gaceta number>`; provisional entries `66/p/<anchor>`.
  Titles are formulaic ("Que reforma el artículo 4o. de la Constitución
  ..."): hundreds share their first twenty words.
- Vote: `dip-66-<votaciont>`.
- `config/watchlist-mx.yaml` is keyed by iniciativa number. A vote has no
  iniciativa number, so a watchlist entry may list the SITL votes that
  decided it (`votaciones: [...]`); matched Gaceta tables do the same
  automatically.

## Proposed Spanish terms (NOT APPROVED; for Christopher)

The areas are the English taxonomy's, unchanged. Only the words differ.
**MX** = Mexico-specific (legal or political vocabulary of Mexico); **ES** =
general Spanish, likely shared with Spain and Argentina. Counts are LXVI
iniciativa titles (of 8,247) and vote titles (of 285), measured with the
terms accent-folded. A term with 0 is still proposed where its absence is
the news (conversion practices: the federal ban passed in the LXV, in 2024).

**Matching notes for whoever generates `taxonomy-es`:**
- SITL prints titles in capitals, often unaccented ("INTERRUPCION"). The
  shared filter does not fold accents, so the collector matches the text
  and an accent-free copy against accent-free terms, without touching
  `src/filter.py`. Guard words (`with:`/`without:`) are not folded: write
  accented guard words twice.
- Spanish inflects for gender and number: use stems (`abort*`, `no nacid*`).
- `matrimonio`, `iglesia`, `religios*`, `familia` are far too common bare.

| Area | Tier 1 | Tier 2 |
|---|---|---|
| 1 Abortion | aborto* (5/0) ES; abortiv* ES; **interrupción legal del embarazo** (2) MX (the CDMX and federal legal term, "ILE"); interrupción voluntaria del embarazo ES (Spain, Argentina); interrupción del embarazo (1) ES; ILE MX (capitals only); despenalización del aborto (1) ES; no nacid* ES; desde la concepción ES (the state constitutional "protección de la vida desde la concepción" clauses); misoprostol, mifepristona ES; **NOM-046** MX (the federal health norm on sexual violence that obliges abortion after rape) | derechos sexuales y reproductivos (2), derechos reproductivos (3), salud sexual y reproductiva (1) ES; embarazo adolescente/infantil (4) ES; derecho a decidir (1) ES; provida, pro vida ES; muerte materna ES |
| 2 Assisted dying | eutanasia* (11) ES; muerte digna (10) ES; muerte asistida (2) ES; suicidio asistido ES; muerte médicamente asistida ES | **voluntad anticipada** (1) MX (the Ley de Voluntad Anticipada of CDMX and other states); cuidados paliativos (4) ES; obstinación terapéutica, ensañamiento terapéutico ES |
| 3 Gender medicine (children) | bloqueadores de la pubertad / puberales ES; reasignación de sexo ES; **infancias trans**, **adolescencias trans** MX (the Mexican and Argentine activist terms); niñez trans ES; disforia de género ES; detransición ES | hormonización ES; tratamientos hormonales (1) ES; transición de género ES |
| 4 Conversion practices | terapias de conversión (0) ES; **ECOSIG** (0) MX ("esfuerzos para corregir la orientación sexual y la identidad de género", the statutory name in the 2024 federal reform and in state codes); esfuerzos para corregir la orientación sexual MX; terapias reparativas ES | |
| 5 Sex-based rights | identidad de género (11) ES; identidad autopercibida, autopercepción ES (Argentina's Ley de Identidad de Género vocabulary); personas trans (3), mujeres trans ES; no binari* ES; transgénero*, transexual* ES; **Ley Agnes** MX (gender-identity recognition, Puebla and copies); rectificación de sexo, sexo registral ES | lenguaje incluyente (21) MX / lenguaje inclusivo (14) ES; diversidad sexual (7), orientación sexual (11), LGBT* (4) ES; crímenes de odio ES. **Proposed OUT, measured:** feminicidio (47 titles; violence against women, not the sex-based-rights fight) and paridad de género (22, MX: electoral gender parity). Germany carries Femizid; Christopher decides whether Mexico does. |
| 6 Parental rights, education | ideología de género ES; educación sexual (5) ES; educación sexual integral ES (Argentina's ESI); **educación integral en sexualidad** (1) MX (the SEP's term); pin parental ES (Spain); **derecho preferente de los padres** MX (the phrase in Mexican family law and treaties); derechos de los padres ES; educación en casa, homeschooling ES | **libros de texto gratuitos** (2) MX (the 2023 textbook fight); **Nueva Escuela Mexicana** (1) MX; patria potestad (13) ES; padres de familia (2) ES; control parental (7) ES; redes sociales (32) ES, which needs a guard (menores, niñas, niños, adolescentes) as English "social media" did |
| 7 Free speech, online safety | libertad de expresión (6) ES; censura ES (guard); **bloqueo de plataformas** MX (the 2025 telecoms-law fight over the power to block platforms); moderación de contenido* ES; verificación de edad (2) ES | discurso de odio (3), desinformación (2), noticias falsas ES; **violencia digital** (38) MX and **Ley Olimpia** MX (online sexual violence: mostly area 12 or out); **violencia política** (16) MX (used to sanction speech about women politicians; contested, read by triage); pornografía (6) ES; ciberacoso (7) ES |
| 8 Freedom of religion | libertad religiosa, libertad de culto*, libertad de creencia* ES; **asociaciones religiosas** (9), **culto público** (8), **ministros de culto** (2) MX (the Ley de Asociaciones Religiosas y Culto Público and article 130); objeción de conciencia (1) ES; intolerancia religiosa ES (MX: expulsions in Chiapas and Oaxaca); persecución religiosa ES | Estado laico (1), laicidad (1) ES; símbolos religiosos ES. Not bare: iglesia, religioso |
| 9 Marriage, family | matrimonio igualitario (1) ES; matrimonio entre personas del mismo sexo ES; matrimonio infantil (8) ES; matrimonio forzado ES; adopción homoparental ES | **sociedades de convivencia** MX (CDMX civil unions); concubinato (15) ES (mostly pensions: guard or drop); familias diversas ES; licencias parentales, licencia de paternidad (1) ES |
| 10 Surrogacy, embryology | gestación subrogada (2), maternidad subrogada (1) ES; vientre* de alquiler ES; gestación por sustitución ES (Spain, Argentina); reproducción asistida (6), reproducción humana asistida (2) ES; fecundación in vitro ES; embrión*, clonación ES; donación de óvulos/gametos ES | edición genética, células madre ES |
| 11 Migration (collated, never campaigned) | **Ley de Migración** (76) MX; **estaciones migratorias** (4) MX; condición de refugiado ES | migrante*, migración, asilo, refugiad* ES |
| 12 Prostitution, trafficking | trata de personas (55; 2 votes) ES; explotación sexual (10) ES; prostitución, lenocinio ES; trabajo sexual (1) ES; pornografía infantil (3) ES; turismo sexual ES | abuso sexual infantil (2) ES; abolicionis* ES |
| 13 Organ donation | donación de órganos (10) ES; trasplante* (6) ES; consentimiento presunto ES; donantes de órganos ES; tráfico de órganos ES | |

Mexico-specific terms carried 14 of the 161 tier-1 hits on their own; the
rest would be found by a shared Spanish list. The Mexico-only words that do
real work are **interrupción legal del embarazo**, **asociaciones
religiosas / culto público / ministros de culto** and, for state work,
**ECOSIG** and **Ley Agnes**.

## Phase 1: built, 9 October 2026

`tools/mx_rollcalls.py` into `mx_members`, `mx_iniciativas`,
`mx_divisions` and `mx_votes` (schema in `src/mx_store.py`, declared in
`db.TABLES`). Each run:

1. the 500 sitting deputies (1 page);
2. every Gaceta iniciativas list of the LXVI, re-read whole (10 pages,
   about 5 MB), because old entries gain their dictamen, vote and
   publication lines in place;
3. every Gaceta vote list (8 pages), plus each vote table whose counts the
   list does not print and that no stored vote has matched yet;
4. every SITL period page, then totals and every group's list for each
   vote that has no positions yet, oldest first, under a 40-minute budget.
   A vote whose lists do not add up to its totals is a gap, kept without
   positions, and retried next week.

**Classification waits for Christopher.** Until `config/taxonomy-es.yaml`
exists, areas come only from `config/watchlist-mx.yaml` (12 iniciativas,
groundwork draft). A vote takes the areas of its iniciativas (via the
matched Gaceta table) and of any watchlist entry naming it.
`--reclassify` fills everything in once the file lands.

**Live run on a GitHub runner, 9 October 2026** (into a scratch store,
never the real one; the one-off probe workflow, run 37885974449):

| | Read | Notes |
|---|---|---|
| Deputies | 560 | 500 sitting, plus 60 former deputies and substitutes met in vote lists |
| Iniciativas, LXVI | 8,247 | 410 provisional; 385 link a vote table; 12 on our ground (the watchlist, as designed) |
| Votes indexed | 285 | every vote SITL lists |
| Votes read with every position | 250 | the 35-minute budget stopped it; the other 35 drain next run |
| Positions | 124,949 | equal to the sum of the votes' own totals: nothing lost |
| Votes matched to a Gaceta table | 228 of 250 (91%) | 139 of them tie to at least one iniciativa |
| Gaps | 0 | 2,105 requests, no 429, no 5xx, no timeout |

Positions: a favor 99,195, en contra 12,703, ausente 12,181, abstención
870. Raw archive for a first run: 2,105 files, 11.7 MB gzipped; a later
week re-reads the Gaceta lists (0.7 MB gzipped) and only the new votes.
Speed: about one vote every 8.4 seconds at one request a second.

Tests: `tests/test_mx_rollcalls.py`, 32 tests on real pages saved by the
probe (`tests/fixtures/mx/`, trimmed; the trimming is described at the top
of the test file).

## Runtime: the Mini is the clock, a GitHub runner does the work

The Chamber refuses UK addresses, so "Mini first" cannot mean "the Mini
collects". It means the Mini keeps time:

- `ops/launchd/net.citizengo.parlmonitor.mx-weekly.plist`: Saturdays 15:30
  London, `tools/mini_run.sh mx-weekly` (moved from 04:00 at the countries
  merge of 10 October 2026, when Austria kept Saturday 03:00 and 05:00 UTC).
- `jobs/mx-weekly.sh` (`# mini_run: no-store`, so the Mini skips the
  895 MB store pull): asks the Gaceta once and logs whether this host can
  reach it (if the answer ever becomes yes, that is worth knowing), checks
  nothing already ran today, then `gh workflow run mx-weekly.yml`. mini_run
  then stamps `MINI_LAST_MX_WEEKLY`.
- `.github/workflows/mx-weekly.yml` ("Mexico weekly"): crons Saturday
  14:30 and 16:30 UTC as the backup, gated by `mini-check` with
  `job: MX_WEEKLY` and 150 minutes' grace; a dispatch always runs. Fetches
  the store and raw archive, runs `jobs/mx-collect.sh`, publishes the raw
  archive then the store, commits the sidecars. Timeout 75 minutes.
- **It runs only once merged to main** (GitHub schedules from the default
  branch, and `gh workflow run` needs the file on the ref). The Mini needs
  the plist installed by hand (copy to `~/Library/LaunchAgents`, then
  `launchctl bootstrap`).

- **Fortnightly (X9, Chris, 10 October 2026)**: Guatemala and Mexico run on
  GitHub Actions every second week to save Actions minutes. Mexico takes the
  odd ISO weeks: the workflow's gate passes a scheduled run only in an odd
  week, and `jobs/mx-weekly.sh` dispatches only in an odd week
  (`MX_FORCE=true` overrides). The coverage watch expects a 14-day cadence.
  Backfill budgets are unchanged.

## Files touched outside Mexico's own

Kept to the minimum, for the merge of the country branches:

| File | Change |
|---|---|
| `src/db.py` | 4 table names in `TABLES`; 2 lines in `init_db` calling `mx_store.ensure_schema` |
| `tools/coverage.py` | `PIPELINES` "Mexico weekly"; 3 `FEEDS` rows; `PIPELINE_FEEDS` and `AWAITING_FIRST_RUN` entries |
| `.github/workflows/alert.yml` | "Mexico weekly" in the watched list |

Everything else is new and Mexico's own: `tools/mx_rollcalls.py`,
`tools/mx_probe.py`, `src/mx_store.py`, `config/watchlist-mx.yaml`,
`config/mx-ca-intermediates.pem`, `tests/test_mx_rollcalls.py`,
`tests/fixtures/mx/`, `jobs/mx-weekly.sh`, `jobs/mx-collect.sh`, the plist,
`.github/workflows/mx-weekly.yml` and this document. The one-off probe
workflow (`mx-probe.yml`) was removed once the collector had run live on a
runner, as the US Senate probe was.

## Phase plan

**Week ahead (11 October 2026): not built.** (Built 23 October 2026: see "The GitHub half widened" below.) The Chamber's hosts refuse UK addresses (X9), so the Gaceta's orden del día could not be probed from the laptop, and it is printed on the morning of the sitting, never a week ahead. A GitHub-side reader of the day's orden del día is left to a later decision.

1. **Phase 1 (built):** deputies, iniciativas with progress, every vote
   with every position, linked to iniciativas through the Gaceta.
2. **Phase 1b (needs Christopher):** `taxonomy-es` from the table above;
   then `--reclassify`, an edition (the US renderer is the model) and the
   DM to Christopher.
3. **Phase 2: the Senate**, if Christopher accepts the robots.txt reading
   or the Senate gives permission: its votes, its iniciativas and its
   Gaceta. Until then the Senate is visible only where it reaches the
   Chamber.
4. **Phase 3: debates and committee work.** The Diario de los Debates
   (cronica.diputados.gob.mx, also UK-blocked; not probed from a runner)
   and committee dictámenes; the Gaceta's daily issue (`/Gaceta/66/<yyyy>/
   <mon>/<yyyymmdd>-<part>.html`) carries the full text of each iniciativa,
   which body matching could read as `src/eudoc.py` does.
5. **Phase 4: the Supreme Court (SCJN) and the states** (below).

## The 32 state congresses (later; not probed)

Aguascalientes, Baja California, Baja California Sur, Campeche, Chiapas,
Chihuahua, Ciudad de México, Coahuila, Colima, Durango, Estado de México,
Guanajuato, Guerrero, Hidalgo, Jalisco, Michoacán, Morelos, Nayarit, Nuevo
León, Oaxaca, Puebla, Querétaro, Quintana Roo, San Luis Potosí, Sinaloa,
Sonora, Tabasco, Tamaulipas, Tlaxcala, Veracruz, Yucatán, Zacatecas.

Much of our ground moves there, not in Congress: abortion is a state
criminal-law matter, decriminalised state by state since Mexico City in
2007, and pushed along by the Supreme Court (its 2021 ruling against
Coahuila's ban, and its 2023 ruling against the federal penal code's,
which is why federal iniciativas 66/1130 and 66/1244 now rewrite Código
Penal Federal articles 329 to 332). Gender-identity recognition (the Ley
Agnes family), conversion-practice bans (ECOSIG) and civil unions are state
laws too. Which states have done what was not measured here; that is the
first job of a state phase, together with whether any state congress
publishes votes per member at all, and whether their hosts answer a runner.
Each of the 32 has its own site; there is no Open States for Mexico.

## Waiting on Chris

1. **Approve, cut or change the Spanish terms** above, and decide two
   scope questions inside them: is **feminicidio** ours (Germany carries
   Femizid) and is **violencia política en razón de género** area 7? Then
   `taxonomy-es` is generated and `--reclassify` run. Coordinate with the
   Spain and Argentina lists: one shared `taxonomy-es` plus country notes,
   or one file each?
2. **The Senate's robots.txt** (`Disallow: /#test`, which reads as
   "disallow everything"): treat it as written (Senate stays out), ask the
   Senate (comunicación social) for permission, or decide it is a typo for a
   test path. Separately, it serves a bot challenge to UK addresses, which
   we never work around.
3. **Runtime.** Accept that Mexico runs on GitHub with the Mini as clock,
   since the Chamber refuses UK addresses. No paid proxy is proposed. If you
   want the Mini's own reachability confirmed, run
   `curl -m 20 -sI https://gaceta.diputados.gob.mx/` on it once
   (`jobs/mx-weekly.sh` logs the answer every week anyway).
4. **Merge and install**: merge `mexico` to main when happy (the workflow
   only runs from main), then install the plist on the Mini.
5. **Review `config/watchlist-mx.yaml`** (12 entries, groundwork draft).
6. **A Mexican reader.** As with German, terms that are correct Spanish but
   not the words the Chamber uses will only be caught by someone who reads
   Mexican legislation; CitizenGO Mexico is the obvious reviewer.

## Decisions of 10 October 2026 (applied at the countries merge)

Recorded in `docs/country-decisions-2026-10-10.md`. Shared: accents fold and non-ASCII letters are word characters in the filter (X3); member positions are stored for every vote (X15); the AI judge stays off (X16).

Applied on the `countries` branch:

- Term list approved (MX1, MX2 feminicide, MX3 political gender violence area 7) and merged into the shared `config/taxonomy-es.yaml` (`docs/keyword-taxonomy-es.md`), loaded for this country's code.
- X9: fortnightly on GitHub Actions, odd ISO weeks; moved to Saturday 14:30/16:30 UTC.

Later phases and items for Chris (not built at the merge):

- The Senate stays out per its robots.txt (MX4).
- Member profiles (handover item 3, built 10 October 2026, branch `parity-profiles`): `profiles/mx/` from the store each weekly run (`tools/member_profiles.py mx`, src/member_profiles.py): party, chamber, constituency, every recorded position on a vote on our ground as the edition classifies it, verbatim, with the basis of the party at the vote; no verdicts, no DM. Initiatives name their presenter in a sentence, not linked to a member, so authorship is not shown.

## 5CA and stance sign-off (built 10 October 2026, branch `parity-5ca`)

Phase list: **done** (docs/5ca-notes.md, "The new country editions"). `config/mx_stance.yaml` holds 11 bill direction(s) (Claude's drafts from the watchlist) and 3 vote reading(s): 0 with proposed values, 0 procedural, 3 need reading, 0 confirmed. Guide: `docs/5ca-mx-readings.md`; confirm with `python3 tools/country_5ca.py --cc mx --sign-from-doc --by NAME`. Sheets (`data/5ca/mx-5ca-*.csv`) appear only once a reading is confirmed. Waiting on Chris: who signs for Mexico (`config/stance_signers.yaml`).

Which to sign first (11 October 2026, src/shortlist5ca.py): `docs/5ca-mx-shortlist.md` ranks the 3 waiting readings (decisive votes on watched bills, close or split votes, a meaning line ready, campaigns and briefs, recent first; procedural, near-unanimous and amendment votes sink) with each one's exact sign-off command, rewritten every Sunday; the weekly stance digest leads with its top 5. Top on 11 October: `dip-66-234` (2026-03-03, a vote on the whole text; tier 1; near-unanimous (463-0, lower)). It confirms nothing.

Posting to Chris (11 October 2026, src/country5ca_post.py, branch `ukp3-5ca-post`): `python3 tools/country_5ca_post.py --cc mx [--area N] [--to canvas|dm|both] [--dry-run]` renders each chamber and area's 5CA from CONFIRMED readings only and sends it to Chris alone, as a canvas shared with his user id (never a channel) and/or a DM; a rerun rewrites the same canvas in place (`data/5ca/country-post-state.json`). The Sunday judge job refreshes the canvases whose confirmed readings changed (`--refresh`); with none confirmed it sends nothing.


## Debate packs (built 10 October 2026, branch `camp-debate-packs`)

A manual command, like the UK and German packs; no scheduled job:

    python3 tools/country_debate_pack.py --country mx --date YYYY-MM-DD --list
    python3 tools/country_debate_pack.py --country mx --date YYYY-MM-DD --item 66/62 [--speakers "Name; Name"]
    python3 tools/country_debate_pack.py --country mx --date YYYY-MM-DD --find "<words of the title>"
    python3 tools/country_debate_pack.py --pack data/packs/mx-<date>-<slug> --onside

It writes `data/packs/mx-<date>-<slug>/`: `pack.md` and `checklist.md` in Spanish (the frame is
translated in `src/debatepack_i18n.py`; titles, names and positions stay the source's own words),
`members.csv`, `pack.json`, and an English `README.md`. It reads the store only (the item through
this country's edition classification, votes by ID), fetches nothing and calls no AI. Members: every member's recorded position on the bill's decisive votes (final, rejection) and on the latest watched or tier-1 votes on the same areas, the split by group, and the members who broke with their group's majority (arithmetic on the record, never a stance).
Agenda slot: not collected for this country yet; the pack says so. Likely speakers: no source here publishes a speakers' list ahead, so they are named by
hand with `--speakers` (matched to the member list) once known. Placements come only from
readings confirmed in `config/mx_stance.yaml`; none is confirmed yet, so every pack shows
"pendiente de firma" (awaiting sign-off) and places nobody. See docs/debate-pack-social.md, "New
countries".

## Same-day vote briefs (built 10 October 2026, branch `parity-vote-briefs`)

Handover item 1: a brief for each watched or tier-1 vote, naming the members who voted against their group's majority, one DM to Chris per run, de-duplicated in `data/vote-briefs/mx.json` (`src/country_vote_brief.py`, step in `jobs/mx-collect.sh`). Briefed after each fortnightly collection. Fortnightly, on GitHub (X9), after jobs/mx-collect.sh. See docs/mac-mini.md, "Vote briefs for the new countries".

## Vote meanings (built 11 October 2026, branch `ukp-meanings`)

What a Yes and a No meant, in English, for every watched and tier-1 vote (src/vote_meanings.py): rules first, then the free session judge in the Sunday editions-session-judge job after the editions' scores, within the same ~100 items a week; stored per division in `vote_meanings`; a person overrides any line in `config/vote-meanings-mx.yaml`. Shown in the edition, vote briefs, profiles, debate packs and docs/5ca-mx-readings.md. On the store of 11 October 2026 there is no watched or tier-1 vote to attach a line to (the local copy of the store holds none for this country yet); lines appear with the first one.

## Vote page, vote tracker and bill timelines (11 October 2026, branch `ukp-vote-pages`)

- `partner_site/mx-votes.html` (UK feature parity, `tools/make_country_votes.py`, src/country_votes.py), a step of `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only; Monday's deploy ships it, behind the partner passphrase): the votes on our ground as the edition classifies them, latest 300 listed, each with the store's tally and result in the chamber's words, the split by party or group, who voted against their group's majority (recorded positions with the party at the vote only; the non-attached never counted, #80) and every member's position verbatim, with a member search. Party: the party or group the vote record names at each vote.
- Records only: no vote is labelled for or against our side until its reading in `config/mx_stance.yaml` is CONFIRMED; until then the page says "awaiting sign-off" and carries no direction.
- Listed in the multi-country tracker (`partner_site/votes-countries.html`); watched bills in `partner_site/bill-timelines.html` with introduction and the latest stage with its date, as the store keeps them, agenda slots (`country_agenda`) and recorded votes.

## Petitions and consultations, as built (11 October 2026, branch `ukp-petitions-consult`)

- **Not built.** No listable source found (the CONAMER consultation host did not resolve).

Length of service: **built, legislatures only** 11 October 2026 (`tools/member_service.py mx`, a step of `jobs/mx-collect.sh`, branch `ukp2-service`): the SITL legislatures already in the store, matched by name; no fetch, no seat dates. See docs/country-parity-handover.md, section 3c.

## Daily sweep of new items (measured 11 October 2026, branch `gaps-day-sweep`)

Phase list: **not built**. Measured and left out: the Cámara's hosts refuse UK connections (the Mini's too), and the Gaceta lists iniciativas only per period, with no date filter. The Senate stays out (MX4). See docs/mac-mini.md, "Daily sweep of new items for the new countries", and `docs/day-sweep-samples/`.

## Government consultations and publications (gov_docs, 16 October 2026)

Reader: `src/gov_doc_sources/mx.py`, tests `tests/test_gov_docs_mx.py`, fixtures `tests/fixtures/gov_docs/mx/`. No key needed. **This works from the UK laptop**, unlike the Chamber's hosts.

**Source used: the Diario Oficial de la Federación through SIDOF's documented web service.** sidof.segob.gob.mx publishes a "Datos abiertos" page (`/datos_abiertos`, "Consumo de WebServices"; the "Notas" manual is `/datos_abiertos/getPDF/57`, sample JSON `/datos_abiertos/getJSON/57`):

- `GET https://sidof.segob.gob.mx/dof/sidof/notas/{dd-mm-yyyy}` (JSON): every note of every edition of that day: codNota, titulo, the issuing branch (codOrgaUno: PE, OD, OA, PL, PJ; CV/AV are tenders and notices) and secretariat (codOrgaDos). 60 to 175 notes a weekday, none at weekends.
- `GET https://sidof.segob.gob.mx/dof/sidof/notas/nota/{codNota}` (JSON): one note with its full HTML text.

Kept: titled notes of the executive, decentralised and autonomous bodies, legislature and judiciary (tenders and notices out). doc_type: a decree issuing or amending a law, code or the Constitution is `law`; "Aviso de consulta pública del Proyecto de Norma Oficial Mexicana" (and any "Proyecto de ...") is `regulation_draft`; agreements, regulations, guidelines and NOMs `regulation`; the rest `publication`. Each run reads 62 days (one request a day, about 85 s), so every draft NOM still open (60 natural days) is listed every run. **Deadlines**: each draft's own note is read (at most 40 a run) and the closing date computed from the period it states ("dentro de los 60 días naturales contados a partir del día de su publicación": publication + 59; "a partir del día siguiente": publication + 60); a period in working days is not computed.

**robots.txt** (sidof.segob.gob.mx): `User-agent: *`, `Disallow: /CopiasCert?` and about 100 single `/notas/<id>` and `/notas/docFuente/<id>` pages (presumably withdrawn notes); `/dof/sidof/` is not disallowed. Checked by the guard each run (not a DOCUMENTED_APIS entry; candidate below).

**Routes tried that failed**: www.dof.gob.mx: TLS certificate for another host (hostname mismatch), not read. CONAMER's consultation of draft regulations: cofemersimir.gob.mx and www.cofemersimir.gob.mx do not resolve from the UK; conamer.gob.mx serves a certificate for another host; www.gob.mx/conamer (robots.txt allows all) links no consultation listing. A February 2026 law-firm note says the old portal became an archive and drafts moved to a new federal platform, whose address was not found. Worth retrying from a GitHub runner later (not built).

**Measured, live run 16 October 2026** (scratch store): 62 days read (16 August to 16 October), 853 notes listed in the window, 3 on our ground; 8 draft NOMs out for comment, every one with a computed closing date (2 to 29 November), none on our ground.

**Examples**: on our ground: "Decreto de entornos digitales seguros para niñas, niños y adolescentes" (regulation, Presidencia de la República, 14 October; areas 6 and 7). Deadline rows (listed, not on our ground): PROY-NOM-027-SSA-2026, prevention and elimination of leprosy (regulation_draft, Secretaría de Salud, published 1 October, closes 29 November); NOM-003-SSPC-2011 modification, civil protection signs (regulation_draft, Seguridad y Protección Ciudadana, closes 23 November).

## Reservas from the Gaceta's Proyecto de Acta (built 20 October 2026, branch `gaps-latam`; GitHub side, unmeasured)

A vote "EN LO PARTICULAR LOS ARTÍCULOS RESERVADOS" names no reserva (151 of
the store's 285 votes mention reserved articles, sha cd398c87f1c2). Every
day issue of the Gaceta Parlamentaria prints the "Proyecto de Acta" of the
previous sitting, which narrates, per dictamen: the articles reserved, each
reserva (presenter, group, fate: desechada, aceptada, retirada) and the
nominal votes with their counts. `tools/mx_reservas.py` (new table
`mx_reservas`) reads the issues of D+1 to D+7 for each reserved-articles vote
of day D without reservas, and ties a block to the vote only when its
nominal vote on the reserved articles has exactly that vote's favor and
contra; anything else is a gap. Classified with taxonomy-es (mx) for review
only; the division's areas are not changed. The reservas' own DICE / DEBE
DECIR texts (Anexos R<L>, one PDF per group) are not read.

Built for the GitHub runner (a step of `jobs/mx-collect.sh`): the Chamber's
hosts time out from the UK (TCP connect, 20 October 2026), so robots.txt is
asked on the runner through the guard, and **nothing has been measured
live**. Tested on the Wayback Machine's copy of the issue of 25 June 2025
(fetched through the guard): the Guardia Nacional law of 24 June 2025, 45
reservas (30 desechadas, 12 retiradas, 3 aceptadas), tied to dip-66-119
(351-124). The Senate's Gaceta stays closed (robots.txt and Imperva).

## Petitions, citizens' and referendum initiatives (21 October 2026, branch `petitions-more`)

**Not built: no reachable official listing.** Checked through the guarded client from the UK laptop:

- **Consulta popular and iniciativa ciudadana at the INE** (www.ine.mx; robots.txt allows the site): the page `/consulta-popular/` answers with an empty body and `x-amzn-waf-action: challenge` (AWS WAF bot check), so nothing there was read; a challenge is recorded, never solved. `centralelectoral.ine.mx` is the INE's newsroom (WordPress), not a list of initiatives.
- **The Senate** (www.senado.gob.mx): Chris chose "treat it as a typo" for `Disallow: /#test` (config/decisions-mx.yaml senate-robots, 28 October 2026). tools/probe_hosts.py reads it so only while the file reads exactly so (ROBOTS_RULINGS). The Imperva challenge question is open until a runner probe (25 November 2026).
- **The Chamber's Gaceta** lists the rare iniciativas ciudadanas among its iniciativas, which the GitHub-run collector already stores as bills; its hosts refuse UK connections, so no petitions reader could be verified from here.
- Government consultations (CONAMER, DOF draft NOMs) are consultations, already in `src/gov_doc_sources/mx.py`.

## Written questions (21 October 2026, parity package 10; proposiciones built 23 October 2026, below; on the Mini through the in-country route since 10 December 2026)

The Chamber has no written-question instrument in the Gaceta's day issues: what asks the Executive for information is the proposición con punto de acuerdo, read by `tools/mx_gaceta.py` (Anexo III, below) into `mx_questions`. Built blind for GitHub's runners on 23 October; since 10 December 2026 the Gaceta is reached through the Mexican in-country route (config/geo_routes.yaml, docs/geo-routes.md), so the Mini's `mx-collect` reads it too. Checked through the route on 10 December: the day issue's Anexo I (comunicaciones oficiales) carries deputies' withdrawals of proposiciones and ministries' reports, and answers to approved puntos de acuerdo are still named by title only, with no number tying them to a proposición, so answers stay untracked. www.senado.gob.mx answers a challenge on every route and stays out.


## The GitHub half widened (23 October 2026: Chris, 'Try everything here now'; branch `sk-mx`)

`tools/mx_gaceta.py`, a step of `jobs/mx-collect.sh` after the reservas and before length of service, inside the existing fortnightly `mx-weekly.yml` run (no new schedule, no new workflow). One walk of the Gaceta's day issues (`/Gaceta/66/<yyyy>/<mon>/<yyyymmdd>.html`, a 404 is a day without one) from tomorrow back ten days; every issue read is shared by the four readers:

| Reader | Source | Stored | Notes |
|---|---|---|---|
| Agenda (`src/agendas/mx.py`) | each issue's **Anexo O / OV** (the plenary's orden del día; the Gaceta posts it "la noche previa a la sesión") and its **Convocatorias / Citatorios** (committee meetings with their own orden del día) | `country_agenda` (cc `mx`), the edition's week ahead (`src/editions/mx.py` now has `week_ahead`) | convocatorias reach one to seven days ahead (issues of 7-13 October 2026); a Saturday run sees the last sitting's orden del día (past) and next week's committee meetings. Orden del día points are keyed by section and words, not by sitting, because the pending iniciativas are reprinted at every sitting (383 on 2 December 2025); no refs (the orden del día prints no iniciativa numbers; bills are matched by key only) |
| Proposiciones (`read_proposiciones`) | each issue's **Anexo III** index and its group pages **III-1 ... III-n** | `mx_questions`, kind `proposicion`, on our ground only (taxonomy-es for mx over the title and text); answer `untracked` | `src/chamber_store.COUNTRIES` gains `mx: (questions,)`, so the edition's "asked" section, coverage's `mx_record_reads` (one row per issue, `prop/<date>`) and the `MX chamber` heartbeat follow |
| Seat changes (`seat_events`) | each issue's **Proyecto de Acta**: "rinde protesta de ley y entra en funciones" (a deputy taking the seat mid-term), "solicita licencia ... a partir del ...", "informa(n) su reincorporación ... a partir del ..." (days spelt out or in figures) | `mx_seat_events` (member_key when the words of the name match one deputy, in any order) | measured on the 211 day issues archived by the 21 October run: 13 oaths, 8 leaves, 9 returns since October 2024. `src/member_service.from_mx_store` dates a mid-term deputy's period from the oath (DAY precision); the others keep the legislature (TERM) |
| Profiles (`--profiles`, every 28 days) | SITL `curricula.php?dipt=N`, one per sitting deputy | `mx_profiles`: principio de elección, entidad, distrito, curul, suplente, commissions with the post held | 499 requests at SITL's one a second, its own ten-minute budget, oldest-read first; three unreadable or field-less pages stop it (a changed layout). SITL prints no seat dates: those come from the actas above. Birth date, telephone and e-mail are not stored |

**Unmeasured live.** The hosts refuse UK addresses (and Anthropic's fetcher: connection refused on 23 October 2026), so the readers were built on the day issues in the raw archive of the 21 October run and on Wayback copies (orden del día of 2 December 2025, Anexo III and III-2, curricula of dipt 102 from February 2026). The first runner run's `mx-gaceta:` and `mx-agenda:` lines (now in the run summary) say what was read.

**Actions minutes.** About 15 Gaceta requests for the walk and the ordenes del día plus about 25 for the proposiciones (a sitting day has one Anexo III of four to seven group pages) at one a second: about two minutes a run, so about 4 minutes a month at two runs a month (X9). The curricula add up to ten minutes once every 28 days. With job overhead, about **15 minutes a month** more, on top of the current 300-400; the pull job's 95-minute timeout is unchanged (the 21 October run took 28 minutes).

## Speeches and the sample fetch (29 October 2026: Chris, "Extend Mexico"; branch `mx-chamber-runner`)

Inside the existing fortnightly `mx-weekly.yml` run (X9; no new schedule, no new workflow), after `tools/mx_gaceta.py`:

| Feature (priority) | State |
|---|---|
| a. **Debates** | **Built, blind**: `tools/mx_chamber.py` reads the Crónica Parlamentaria (cronica.diputados.gob.mx). Robots.txt asked on the runner through the guard (an unreachable robots.txt is Disallow). It finds the versión estenográfica / Diario de los Debates indexes on the home page (remembered in `data/mx-chamber-state.json`), takes every dated sitting document they link, and reads each sitting once (`mx_record_reads`, doc `cronica/<path>`), at most 8 a run, oldest first, from 1 September 2026 on the first run and 21 days back after. Speaker turns ("La diputada X (Morena): ..."), the chair and secretaries never stored, debate = nearest heading, each speech classified on its own passages (`chamber_store.classify_speech`), stored in `mx_speeches` (`chamber_store.COUNTRIES["mx"]` now has speeches, so the edition's speeches section, stance and why-lines read them). Party at the speech: the record's brackets, else the chair's call ("del Grupo Parlamentario de Morena"), else the stored party. A long page with no turn recognised is a gap, read again next run. |
| b. **Questions and answers** | Proposiciones con punto de acuerdo were built 23 October (above). Answers: measured on the 211 day issues of the 21 October run, the actas name "contestaciones a puntos de acuerdo aprobados" by title only (8 mentions in 2 issues), with no number tying them to a proposición; title matching is not used, so not built. |
| c. **Committees** | Agendas: the Gaceta's convocatorias already reach `country_agenda` (mx_gaceta, 23 October), which the committees page draws. Members: each deputy's commissions with the post are in `mx_profiles` (SITL curricula, every 28 days). The committee pages on web.diputados.gob.mx (`/inicio/comisiones`, `/inicio/comision/<uuid>`) are in the sample fetch below; no reader until their shape is known. |
| d. **Sitting and agenda** | Built 23 October (the orden del día, Anexo O/OV). |
| e. **Grupos de amistad, declaraciones** | Sample fetch only, robots.txt first. Declarations pages are kept as links and headings only (a declaration may list relatives, never stored). |

**The sample fetch.** No page of the Crónica or of web.diputados.gob.mx could be obtained legitimately (UK addresses refused, archive copies and mirrors not used), so the parsers follow the record's published shape and hand-written fixtures (`tests/fixtures/mx/cronica/`). `mx-weekly.yml` has a `samples_only` input: run by hand `gh workflow run mx-weekly.yml --ref <branch> -f samples_only=true`. Its one job asks robots.txt and at most 20 pages (`tools/mx_chamber.py --samples`) and uploads them as the `mx-samples` artifact (3 days); no store is fetched, nothing is published or committed. About 2 minutes of runner time.

**Actions minutes.** The weekly step: about 5 index requests plus at most 8 sitting pages at one a second, under a minute a run, inside its own 5-minute budget; the first run's backfill (September and October) drains over two or three runs. About **2 minutes a month** at two runs a month; the pull job's 95-minute timeout is unchanged.

**First sample (29 October 2026, run 40945804392).** Five pages, none with content: the Crónica's home is a shell of two iframes (`/indice.html` the index, `/hoy.html` the day's record), and web.diputados.gob.mx answers every path with the same Angular shell (`<app-root>`, `main.<hash>.js`), its data from a JSON API; www.diputados.gob.mx is a meta refresh to web. Discovery now walks the frames and the index pages they link (six pages at most, breadth first) and remembers the pages that listed sittings. The sample fetch now takes the frames, their index pages and three recent sittings, and the main bundle the shell names, the API URLs in it (`api-candidates.json`) and one response each for committees, members, agenda, grupos de amistad and declaraciones where robots.txt allows (declarations: field names only). Second sample: `gh workflow run mx-weekly.yml -R thejoycething-code/parl-monitor --ref mx-chamber-runner -f samples_only=true`.

**Second sample (29 October 2026, run 40957297719).** The Crónica, read: `/indice.html` (the index frame) links Versiones estenográficas, Congreso General, the Diario de los Debates (HTML and PDF, one index per legislature back to the XXVII); `/hoy.html` (the main frame, 247 KB) lists 564 sittings back to 2014 as `/Ve<dd><mon><yyyy>.html` (newest `Ve28oct2026.html`; `-V` the evening sitting, `-Foro` forums left out). The three sitting records sampled were older Congreso General ones (the walk had not yet understood the `Ve` names): a turn is `<p><b>La diputada ...:</b> ...`, the presidency and secretaries named by role, the record's own index (`<a href="#pri">Diputada María Alemán Muñoz Castillo, PRI</a>`) anchoring each part. The reader is fitted to this (`tests/fixtures/mx/cronica/real-*.html.gz`, trimmed copies). **web.diputados.gob.mx**: the main bundle calls one API, Apollo GraphQL at `https://micrositios.diputados.gob.mx:4001/graphql` (POST), with no key, token or authorization header in the bundle. Operations for committees exist (`getAllComisiones(Legislacion)`, `getIntComision(Oid)`: members with party and role, `getReunionComision(Oid)`: meetings with convocatoria, orden del día, acta and versión estenográfica links); none for grupos de amistad or declaraciones (no such word in the bundle). **Not built**: an undocumented POST API (the house rule, as parlament.hu's widget API), and its robots.txt is unknown (port 4001, unreachable from the UK). The third sample asks that robots.txt (only) and fetches three LXVI records from `/hoy.html`. Chris decides whether the GraphQL endpoint may be read.


**Third sample (29 October 2026, run 40971710008) and Chris's decision.** Three LXVI records (`Ve29oct2026-SEP`, a comparecencia; `Ve28oct2026`; `Ve27oct2026-V`, 316 KB) checked the reader: the bold often closes inside the speaker's name (`<b>La diputada Gloria Elizabeth</b> Núñez Sánchez:`), so the lead and its words are read together; ministers and the Mesa's secretary named by office (`La secretaria Laura Itzel Castillo Juárez:`) are their own turns, never a deputy's; index entries now read `Claudia Ruiz Massieu Salinas, PMC` (no "Diputada"); the chair's calls give the party in more forms (`Tiene ahora el uso de la palabra el diputado X, de Morena`; a call by a shorter form of the name). On the three records, 162 deputies' turns, 141 with a party from the record itself, the rest from `mx_members`. Fixtures: `real-ve*.html.gz` (trimmed). robots.txt allows `https://micrositios.diputados.gob.mx:4001/graphql`; **Chris approved its use ("Yes", 29 October 2026)**.

**Committees via the GraphQL API: approved, refused, not used (30 October 2026).** The bundle's queries, for a future permission: `{ getAllComisiones(Legislacion: "<leg>") { Oid Nombre NombreCorto AcronimoComision IdComision } }`, `{ getIntComision(Oid: "<committee Oid>") { Oid OidDiputado DiputadoNombre Partido OidComision NombreComision Estado OrdenRol Rol Licencia OcultarNombre } }` (the bundle also selects Ubicacion and Extencion, an office location and telephone extension, which we would not ask for), `{ getReunionComision(Oid: "<committee Oid>") { Oid NombreReunion Comision NombreComision Fecha UrlConvocatoria UrlOrdenDia UrlListaAsistencia UrlActa UrlVersionEstenografica ... } }`, by POST to `https://micrositios.diputados.gob.mx:4001/graphql` (Apollo, no key or token in the bundle; the committee Oid is the uuid in `/inicio/comision/<uuid>`; the Legislacion value the site sends is in a lazily loaded chunk, not read). Chris approved its use on 29 October 2026 ("Yes"), robots.txt allowing it. **On 30 October 2026 the endpoint answered HTTP 403 Forbidden to the runner** (fourth sample, run 40979391548: both committee-list queries, LXVI and 66; the guard then stopped the rest). A refusal is a gap, never worked around (no browser headers, Origin or Referer), so the reader built for it was removed before merge and nothing asks the endpoint; the sample step only records robots.txt's verdict on it. **The route is a permission request to the Chamber** (its Dirección General de Tecnologías de Información) for programmatic read access. Meanwhile committee agendas come from the Gaceta's convocatorias and seats from the SITL curricula (`mx_profiles`).
## The Senate's roll calls from Gobernación's SIL (25 November 2026)

Chris, 25 November 2026: "keep looking for alternates". www.senado.gob.mx
refuses the cloud, the Mini and GitHub's runners (Imperva, 403 even on
robots.txt). OpenCodice's CC0 dataset (github.com/OpenCodice/congreso-mexicano)
showed that the old SIL (sil.gobernacion.gob.mx) still serves the Senate's
sessions and per-senator votes; only its home page is a stub. A probe from the
MacBook Air (guarded client, 25 November 2026) read robots.txt (it disallows
only three legislator-profile scripts), a vote detail, its senator list and
an asunto's trámites, then the LXI's session list (189 sessions, 31 August
2009 to 30 April 2012) and one session: no challenge anywhere.

`tools/mx_senate.py` (jobs/mx-senate-backfill.sh, by hand on the Mini) walks
sessions -> asuntos -> DetalleVotacion -> LegisladoresVotacionAsunto, asks
only dictámenes that were taken up, and stores a roll call only when the list
adds up to SIL's tally (tables mx_sen_*, src/mx_store.py). SIL itemises one
roll call per asunto; the others keep only their tallies in the trámites.
Not yet wired into profiles, 5CA or the editions.

**SIL refuses a fast reader.** The Air's dry run (25 November 2026, one
request a second) read 31 LXVI sessions (40 dictámenes asked, 25 roll calls
that added up, 0 gaps; 15 asuntos had a tally but no itemised list), then
every page, session lists included, came back as a 730-byte "This page can't
be displayed ... The incident ID is" page after about 290 requests. The
reader now stops at the first such page (a gap; the session stays owed) and
keeps one request every five seconds. The Air and the Mini share one home
address, so the first Mini run waits until SIL answers the Air again. The
reader asks SIL over https (its missing intermediate completed from
config/mx-ca-intermediates.pem); the Air probe used http, so the first run
confirms https serves the same pages.

**One senator short (2 December 2026).** Run 2 (27 to 28 November) held back
34 LXVI votes whose name list fell one short of SIL's own tally ("A favor 126
listed, 127 counted"). The monitor's one-member-unknown rule (Chris, 12
November 2026; src/prov_store.PARTIAL) now applies: a list exactly one
senator short, with no side over its count, is stored with the printed names
trusted, that senator's vote left out, and mx_sen_divisions.tally_note
starting "*" so every place that shows it can asterisk it. Two or more short
stays a gap; such a session is marked 'short' in mx_sen_reads. Sessions whose
votes were held back before this rule are read once more by the next run.

**In the 5CA sheets and profiles (5 December 2026).** Senate votes are
classified on SIL's own title (taxonomy-es, as a Chamber vote's own_areas;
mx_sen_divisions.areas/matched_terms/tier, re-derived offline by
`tools/mx_senate.py --reclassify` at the start of every backfill run) and read
by the Mexico 5CA spec (src/country5ca.py, chamber 'senado') and the member
profiles (src/member_profiles.py) beside the Chamber's. A one-short vote shows
" *" after its question; the spec's note says what it means. A senator is a
new key each legislature (SIL's lists carry no id). An older store without the
areas columns reads the Chamber alone (Spec.div_fallback) rather than nothing.

## Speeches and proposiciones back to 2018 (5 December 2026)

History probe (tools/mx_history_probe.py, run 47498237596, GitHub runner):

- **Speeches.** The Crónica's /hoy.html lists 583 sittings, from mid-2021 on
  (60 in 2021, 90 to 120 a year after), in the same Ve<dd><mon><yyyy> form the
  reader already parses. mx_chamber now reads back to HISTORY_FROM, 1
  September 2021 (the LXV), matching each speaker to the deputies of the
  sitting's own legislature. The LXIV's sittings (2018-21) are not in that
  list: they sit under /Estenografia/index.html and /DDebates/index.html, and
  an eXist search on port 8080 over plain HTTP (not used). Since 5 December
  2026 mx_chamber walks those two indexes once (LXIV_INDEXES, at most 12 pages
  each), remembers the dated LXIV documents in data/mx-chamber-state.json, and
  reads them after the LXV, newest first. A layout it does not know shows as a
  'layout not recognised' gap.
- **Proposiciones.** Every Gaceta issue since 2018 is filed under its own
  legislature (/Gaceta/64/..., src/agendas/mx.day_url via leg_of). Before 2024
  the Anexo III is often the Iniciativas (2018-10-02, 2020-03-03, 2021-10-05,
  2022-04-05, 2023-10-03), and some 2019 issues put dictámenes in a PDF III.
  mx_gaceta now takes the anexo titled proposiciones / puntos de acuerdo, else
  the III; a day whose only candidate is titled Iniciativas is recorded read
  with version "no proposiciones anexo", so a later reader can ask those days
  again. The backlog reads back to HISTORY_FROM, 1 September 2018.
