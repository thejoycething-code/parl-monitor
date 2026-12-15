# Peru: scoping the Congress monitor

Probed live on 9 October 2026, from the laptop, through `src/http.py` (the
CitizenGO User-Agent, throttled, every response archived under
`data/raw/2026-10-09/`). Every number below was measured, not estimated.
National Congress only; the regional councils are a later decision.

## Decisions already taken (Chris, 9 October 2026)

- **Own edition**, delivered to Chris alone (Slack DM), as the US is.
- **Shared taxonomy concept, Spanish terms.** `config/taxonomy.yaml` and the
  other taxonomy files are not touched. The Spanish term list is PROPOSED
  below; a `config/taxonomy-es.yaml` is generated only after Chris approves
  it. Spain, Argentina, Mexico, Colombia and Chile are being scoped in
  parallel, so the list marks which terms are Peru-specific.
- **National Congress first**, regional councils later.
- **Mac Mini first, GitHub Actions as the backup**, as for Australia. No new
  paid services. Nothing is ever posted publicly.

## The findings that shape everything

1. **The English taxonomy is blind to Spanish.** Run over every proyecto
   title of the 2021-2026 and 2026-2031 Congresses (15,436 titles),
   `config/taxonomy.yaml` placed **one** on our ground: a sterilisation bill
   caught by the English word "coercion" (14761/2025-CR). The Germany lesson
   again: until `taxonomy-es` exists, a Peru monitor collects everything and
   sees nothing.
2. **There is an open, keyless JSON API for proyectos de ley**, the one the
   Congress's own Sistema de Proyectos de Ley front end calls. It covers
   both new chambers and the old single chamber back to 2021 at least.
3. **The signed vote records are scans, but the provisional copies are not.**
   Every signed "visto bueno" record is a Lexmark scan with no text layer.
   The provisional "copia informativa" each chamber uploads first is a
   digital export from the electronic voting system: pypdf reads it, with
   every member's position, bancada, the record's own totals and a unique
   record id. Both chambers' media libraries are open through the WordPress
   REST API, so the provisional copies stay findable after the session page
   has swapped them for the scans.
4. **Peru is bicameral again.** The 2026-2031 Congress, installed on
   27 July 2026, has a Senado of 60 and a Camara de Diputados of 130. Every
   source already reflects it: separate sites (`senado.congreso.gob.pe`,
   `diputados.congreso.gob.pe`), separate proyecto numbering
   (`00013-2026-2031-S`, `00553-2026-2031-CD`) and a third series for the
   Congress as a whole (`00006-2026-2031-CR`, budget and joint matters).
   `www.senado.gob.pe` and `www.diputados.gob.pe` do not resolve.

## Sources

### Proyectos de ley: works today, open, no key

`POST https://api.congreso.gob.pe/spley-portal-service/proyecto-ley/lista-con-filtro`
with a JSON filter body (`perParId`, `codTipoParl`, `pageSize`, `rowStart`,
everything else null). Found in the front end's bundle
(`wb2server.congreso.gob.pe/spley-portal/main-es2015...js`).

| Period, chamber code | Proyectos | Dates presented |
|---|---|---|
| 2026-2031, `D` (Diputados) | 553 | 4 Aug to 7 Oct 2026 |
| 2026-2031, `S` (Senado) | 13 | 11 Aug to 7 Oct 2026 |
| 2026-2031, `C` (Congress as a whole) | 6 | 14 Aug to 2 Oct 2026 |
| 2021-2026, `C` (old single chamber) | 14,864 | 3 Aug 2021 to 22 Jul 2026 |

- Each row: `proyectoLey` (the number string, our key), `pleyNum`,
  `desEstado` (status in the Congress's own words), `fecPresentacion`,
  `titulo`, `desProponente`, `autores` (semicolon list of names).
- **Paging is by row offset** (`rowStart`), and **1,000 rows a page is
  accepted**: the whole old Congress is 15 requests. Members, all three
  current lists and the old Congress together took 59 seconds.
- `GET .../periodo-parlamentario` lists the periods; the 2026-2031 one runs
  27 July 2026 to 26 July 2031.
- **Quirk: re-filed proyectos.** Under the new Reglamento a proyecto of the
  old Congress can be re-filed ("ACTUALIZACION DE CONFORMIDAD CON LA SEGUNDA
  DISPOSICION COMPLEMENTARIA TRANSITORIA ... (ANTES PL 01330/2021-CR)"). It
  is a new proyecto with a new number; the old number sits in its title.
- **Quirk: titles drop accents and carry typos** ("RECONOCIMEINTO"). The
  collector folds accents on both text and terms before matching.
- **Not used: the expediente (detail) endpoint.** `GET .../expediente/{a}/{b}`
  takes the period and number AES-encrypted with a key shipped in the
  public JavaScript. That is an obfuscation the Congress chose; working
  round it is Chris's call (see Waiting on Chris), so phase 1 classifies on
  titles only. The list carries no summary, committee or vote link.
- No rate-limit headers or refusals seen at the default 0.2 s throttle.

### Members: works today, open, no key

Each chamber's WordPress REST API:
`/wp-json/wp/v2/senador?per_page=100` (60 records) and
`/wp-json/wp/v2/diputado?per_page=100&page=1..2` (130; page 3 answers
HTTP 400, which is WordPress's "past the last page"). The bancada, party,
electoral district, period and status ride in each post's `class_list` as
taxonomy slugs (`grupo_parlamentario-fuerza-popular`). Measured:

| Bancada | Senado | Diputados |
|---|---|---|
| Fuerza Popular | 22 | 41 |
| Juntos por el Peru | 14 | 32 |
| Partido del Buen Gobierno | 7 | 18 |
| Renovacion Popular | 8 | 15 |
| Partido Civico Obras | 5 | 14 |
| Ahora Nacion | 4 | 10 |

Status: 55 senators and 127 deputies "en ejercicio", 2 deputies "electo",
6 with no status slug. Names are 'Surname Surname, Given' as the site prints
them; the key is `<chamber>/<slug>`.

### Plenary votes: works, PDF, with caveats

Found through `/wp-json/wp/v2/media?search=votaci` and `?search=asistencia`
on each chamber site (open, no key). Measured on 9 October 2026:

| | Senado | Diputados |
|---|---|---|
| Vote/attendance PDFs in the media library | 31 | 24 |
| with a text layer | 17 | 14 |
| printer scans (Lexmark, no text) | 14 | 10 |
| votes parsed | 34 | 17 |
| votes whose positions add up to the record's totals | 32 | 17 |

- **51 votes, 4,248 member positions**, 5 August to 7 October 2026. 4,227
  positions resolved to a member on the first pass; the bancada-scoped
  fallback added since resolves one more deputy whose site name differs
  from the record's.
- Every vote page carries a **record id** ("41010 - 58450 - 10009 - S"), the
  date and time, the Asunto (subject), each member as bancada code, name
  cut to the column ("JAUREGUI MARTINEZ DE"), and position: SI, NO, Abst.,
  AUS, SinRes, LO/LE/LP/LV (official, sick, personal, travel leave), SUS,
  and *** for the presiding member. Then the totals and a group table.
- **Validation is built in.** The collector checks the parsed positions
  against the printed totals and against the group table, and records a gap
  when neither adds up. Two Senate votes of 30 September fail: pypdf put
  one senator's name lines out of order, so 59 of 60 positions parse. The
  record itself can disagree with itself: the Diputados record of 5 August
  prints "A FAVOR 119" over a group table and 130 rows that both give 121.
- **Sessions with no digital record** (scans only): the installation
  sessions of 24 to 28 July in both chambers, the Diputados of 13 August.
  The Senate's provisional copy of 5 August uses an older layout (a numbered
  two-column table) that the parser does not read. Diputados 17 September
  and 20 August: attendance only.
- **Oral votes are missing from the provisional copy** ("SIN LOS VOTOS
  ORALES"); the signed record adds a note ("deja constancia del voto a favor
  de ..."). The collector keeps the positions as the electronic record
  gives them and strips the note from the subject.
- The Senate's media library holds at least one Diputados record; the
  record id's suffix (S or D), not the site, decides the chamber.
- **Quirk:** the session page links the scan once it exists and drops the
  provisional copy, so the media library, not the page, is the source.

### Agenda: reachable, PDF, not built

Each chamber's "Sesiones del Pleno" page links an agenda PDF per session
(`AGENDA-PLENO-SENADO-30-09-2026-V3.pdf`, `AGENDA-PLENO-DIPUTADOS-6-10-2026-1.pdf`).
Both are Word exports with a text layer (4 and 18 pages). This is the
week-ahead source; phase 2.

### datosabiertos.gob.pe: nothing for Congress

The national open data portal's CKAN API answers 404
(`/api/3/action/package_search`). Its site search for "congreso",
"votaciones pleno" and "proyectos de ley" returns election results (ONPE),
infrastructure projects and meteorology: no proyectos, no votes, no members.

### Old single-chamber votes (2021-2026): not found

`www.congreso.gob.pe` is now a WordPress front for the two chambers; the old
`/AsistenciasVotacionesPleno/` path answers 404. The old Congress's votes are
out of scope for phase 1 (its proyectos are in the API, above).

## How much touches CitizenGO's ground

With the proposed Spanish terms below (a measurement draft, not config),
over proyecto titles:

| Corpus | Titles | On our ground (not migration) | Tier 1 |
|---|---|---|---|
| 2021-2026 Congress | 14,864 | 134 (0.9%) | 77 |
| 2026-2031 so far (10 weeks) | 572 | 8 | 4 |

By area, 2021-2026: marriage and family 28, parental rights and education
20, prostitution and trafficking 18, abortion 17, free speech 14, organ
donation 13, religious freedom 10, sex-based rights 8, surrogacy and
embryology 6, assisted dying 4. Representative hits: 00785/2021-CR (Ley que
reconoce derechos al concebido, now Ley 31935), 13894/2025-CR (removes the
enfoque de genero from law and policy), 09174/2024-CR (removes "educacion
sexual integral" from the curriculum), 05819/2023-CR (matrimonio
igualitario), 02194/2021-CR (Ley de identidad de genero), 13073/2025-CR
(bans surrogacy), 07908/2023-CR (eutanasia), 12475/2025-CR (regulates
"trabajo sexual"). In the new Congress: an age floor for children's social
media accounts (00498-2026-2031-CD), a Saturday rest day for members of a
religious confession (00281-2026-2031-CD), a ban on child "uniones de hecho"
(00143-2026-2031-CD) and three trafficking bills.

**Votes: 0 of 51 on our ground.** The new Congress's first ten weeks were
commission rosters (7), states of emergency (8), special-commission motions
(25) and delegated powers (9). Thirteen votes name a proyecto, which the
collector resolves to its key (00098-2026-2031-CD five times: the
delegation of powers on security), so a vote inherits its proyecto's areas.

Noise measured and removed from the draft: "curriculo nacional" alone (29
hits, nearly all "add subject X to the national curriculum") is now a guarded
tier-2 term; "paridad", "violencia sexual", "clonacion" (licence plates),
"templos" (heritage restoration) and "enfermedad terminal" (pensions) were
dropped.

## Proposed Spanish terms (for Chris's approval)

Written unaccented because the collector folds accents on both sides;
`taxonomy-es` can carry the accents for readability. **PE** marks a term
that is Peru-specific (a Peruvian law, case, institution or movement name);
everything else is shared Spanish for the Spain, Argentina, Mexico,
Colombia and Chile scopes to reuse. `*` is the stem wildcard.

**1 Abortion.** Tier 1: aborto*, interrupcion voluntaria del embarazo,
interrupcion legal del embarazo, interrupcion del embarazo, aborto
terapeutico (PE: the 2014 national protocol; Argentina and Mexico say ILE),
concebido* (PE: Constitution art. 2.1 and Civil Code art. 1, "el concebido
es sujeto de derecho"), derechos del concebido (PE: Ley 31935), por nacer,
no nacido*, nino por nacer (PE and Argentina: 25 March, Dia del Nino por
Nacer), vida desde la concepcion, desde la concepcion, misoprostol,
mifepristona, anticoncepcion oral de emergencia (PE: the AOE litigation),
pildora del dia siguiente, objecion de conciencia. Tier 2: salud sexual y
reproductiva, derechos sexuales y reproductivos, derechos reproductivos,
embarazo adolescente, embarazo infantil, ninas madres (PE: "Ninas, no
madres"), adopcion desde el vientre materno, embarazo* no planead*,
embarazo* no desead*, duelo gestacional, madre gestante, gestantes,
planificacion familiar, anticoncepcion, anticonceptivo* (contraception is a
life issue, as decided for the US).

**2 Assisted dying.** Tier 1: eutanasia, muerte digna, muerte asistida,
suicidio asistido, suicidio medicamente asistido, homicidio piadoso (PE:
Penal Code art. 112), Ana Estrada (PE: the 2021 euthanasia ruling). Tier 2:
cuidados paliativos, voluntades anticipadas, testamento vital, limitacion
del esfuerzo terapeutico.

**3 Gender medicine and children.** Tier 1: bloqueadores de la pubertad,
bloqueadores puberales, hormonizacion, terapia hormonal cruzada, transicion
de genero, reasignacion de sexo, cambio de sexo, afirmacion de genero,
disforia de genero, menores trans. Tier 2: infancias trans, ninez trans.

**4 Conversion practices.** Tier 1: terapia* de conversion, ECOSIEG,
esfuerzos de cambio de orientacion sexual. Tier 2: terapias reparativas.

**5 Sex-based rights and gender ideology.** Tier 1: identidad de genero,
ideologia de genero, enfoque de genero (PE: the centre of the 2017-2019
curriculum and Politica Nacional de Igualdad de Genero fights), ley de
identidad de genero, personas trans, transgenero*, transexual*, lenguaje
inclusivo, LGBT*, LGTB*, LGBTI*, LGTBI*. Tier 2: igualdad de genero,
orientacion sexual, diversidad sexual, politica nacional de igualdad de
genero (PE), transversalizacion del enfoque de genero (PE). "Genero" alone
is not a term: it matches literary genres and the gender pay gap.

**6 Parental rights and education.** Tier 1: Con mis hijos no te metas
(PE: the 2016 movement, since copied in the region), educacion sexual
integral, derecho preferente de los padres, derecho de los padres, patria
potestad, educacion en casa, homeschooling, pin parental (Spain). Tier 2:
curriculo nacional only with sexual*, genero, familia, valores, religio*,
moral* or padres in the same title (PE: the Curriculo Nacional de la
Educacion Basica), padres de familia, APAFA (PE: parents' associations),
textos escolares, materiales educativos, curricul* escolar, libertad de
ensenanza, educacion sexual, lineamientos de educacion sexual.

**7 Free speech and online safety.** Tier 1: libertad de expresion, discurso
de odio, delitos de odio, incitacion al odio, censura previa. Tier 2:
libertad de prensa, libertad de informacion, desinformacion, noticias
falsas, verificacion de edad, proteccion de menores en internet, ciberacoso,
redes sociales (best guarded with ninos/menores/adolescentes).

**8 Freedom of religion.** Tier 1: libertad religiosa, libertad de
conciencia, libertad de culto, Ley de Libertad e Igualdad Religiosa (PE:
Ley 29635), igualdad religiosa, entidades religiosas, confesion* religiosa*,
educacion religiosa, simbolos religiosos. Tier 2: Iglesia Catolica, Santa
Sede, Concordato (PE: the 1980 agreement with the Holy See), lugares de
culto, capellan*.

**9 Marriage and family.** Tier 1: matrimonio igualitario, matrimonio entre
personas del mismo sexo, union civil, uniones civiles, union solidaria (PE:
the 2013 bill), patrimonio compartido (PE), adopcion homoparental,
fortalecimiento de la familia (PE: Ley 28542), Ministerio de la Familia (PE:
the proposals to rename the MIMP). Tier 2: union de hecho, uniones de hecho
(PE: Civil Code art. 326), divorcio, proteccion de la familia, familia
natural, matrimonio.

**10 Surrogacy and embryology.** Tier 1: gestacion subrogada, maternidad
subrogada, vientre* de alquiler, reproduccion humana asistida, tecnicas de
reproduccion asistida, TERAS (PE), fecundacion in vitro, clonacion humana.
Tier 2: reproduccion asistida, embrion*, banco de ovulos, donacion de
gametos.

**11 Migration (collated, never campaigned).** Tier 1: migracion,
migraciones, migrante*, extranjeros, refugiado*, Superintendencia Nacional
de Migraciones (PE). Tier 2: calidad migratoria, expulsion de extranjeros.

**12 Prostitution and trafficking.** Tier 1: trata de personas, prostitucion,
explotacion sexual, proxenetismo, pornografia*, pornografia infantil,
material de abuso sexual infantil, trabajo sexual. Tier 2: explotacion
sexual comercial, turismo sexual.

**13 Organ donation.** Tier 1: donacion de organos, trasplante de organos,
donante* de organos, trafico de organos, donacion presunta. Tier 2:
trasplante*, tejidos humanos.

## What was built (phase 1, 9 October 2026)

- `tools/pe_rollcalls.py`: members, proyectos (current period every week;
  `--period 2021` adds the old Congress), and every vote record PDF not
  read before. `--reclassify` re-derives areas offline. Exit 3 means it
  stored what it could and recorded gaps.
- `src/pe_store.py`: `pe_members`, `pe_bills`, `pe_divisions`, `pe_votes`,
  `pe_vote_files`, declared in `db.TABLES` and created by `db.init_db`.
- `config/watchlist-pe.yaml`: a three-entry draft, applied by proyecto key,
  never by title.
- Classification: `config/taxonomy-es.yaml` when it exists, otherwise the
  English `config/taxonomy.yaml` (blind, so the plumbing runs). When
  `taxonomy-es` lands, dispatch the workflow with "reclassify".
- Tests: `tests/test_pe_rollcalls.py` (25 tests) on fixtures in
  `tests/fixtures/pe/`: pypdf's own text of seven real vote pages, both
  chambers' member lists, a proyecto list page, a media listing, and a
  test-only Spanish term file (not the proposed taxonomy).
- The weekly job, Mac Mini first: `jobs/pe-weekly.sh` (the
  `jobs/au-weekly.sh` pattern, `PE_PUBLISH=false` under GitHub),
  `ops/launchd/net.citizengo.parlmonitor.pe-weekly.plist` (Saturdays 16:00
  London) and `.github/workflows/pe-weekly.yml` (Saturdays 17:00 and 20:00
  UTC, gated by `mini-check.yml` with job `PE_WEEKLY`, grace 330 minutes).
  It needs `pypdf==6.14.2`, pinned as in `prov-weekly.yml`. **It runs on
  GitHub only once merged to main**: GitHub schedules from the default
  branch.

Full suite on 9 October 2026, in this worktree: 3,310 tests, 74 failing,
every one for want of the gitignored raw archive (`data/raw/2026-08-01/` and
other day folders) or a working-copy store, neither of which a fresh worktree
has. With main's frozen 2026-08-01 fixtures linked in, all but the 10 tests
that glob other day folders pass. The Peru tests and the structural tests on
the shared files (`test_coverage`, `test_db`, `test_mini_check`,
`test_vote_tracker_display`) pass: 324 tests.

A first full run (members, both periods' proyectos, all 55 vote files) took
about six minutes from the laptop, into a scratch database, not the store.
Vote files with a text layer are archived; scans (1 to 14 MB each, nothing
to read) are not, and their URL in `pe_vote_files` is the provenance.

### Edits to shared files (for the merge of the country branches)

- `src/db.py`: five `pe_*` names in `TABLES`; two lines in `init_db` calling
  `pe_store.ensure_schema`.
- `tools/coverage.py`: "Peru weekly" in `PIPELINES`, `PIPELINE_FEEDS` and
  `AWAITING_FIRST_RUN`; three `pe_*` rows in `FEEDS`.
- `.github/workflows/alert.yml`: "Peru weekly" in the watched workflow list.

Nothing else outside Peru's own files changed. `docs/mac-mini.md` is not
edited; its job table needs a row for `pe-weekly` (Saturdays 16:00, backup
17:00/20:00 UTC, `MINI_LAST_PE_WEEKLY`, grace 330) when this merges.

## Phase plan

1. **Phase 1 (built):** members, proyectos, plenary votes from the
   provisional records, Spanish classification once approved.
2. **Phase 1b:** proyecto detail (summary, committee, status history,
   linked dictamenes) from the dictamen list (`.../dictamen/lista-con-filtro`,
   not probed). The encrypted expediente endpoint is out (PE2 reversed,
   10 October 2026).
3. **Phase 2:** the week ahead from the agenda PDFs; committee agendas;
   the Senate's older provisional layout (5 August); OCR of scan-only
   sessions only if Chris wants them (it would need a new dependency).
4. **Phase 3:** the Diario de los Debates (debate packs) and the Peru 5CA
   (votes plus authorship: `autores` names every co-signatory).
5. **Later:** the 25 regional councils, by block. BUILT 12 October 2026 as PE4
   (all 25 and Lima Metropolitana at once, through the gazette): see
   `docs/peru-regions-scope.md`.

## Dates that matter

- The first ordinary legislature of 2026-2027 runs to mid-December; the
  Comision Permanente sits in the recess.
- Plenaries are Tuesday to Thursday, often into the early hours (a
  Diputados vote at 21:42 Lima time on 6 October). Hence the Saturday job.

## Waiting on Chris

1. **Approve the Spanish term list** above (and the Peru-specific flags), so
   `config/taxonomy-es.yaml` can be generated. Until then the edition is
   blind. Coordinate with the Spain, Argentina, Mexico, Colombia and Chile
   scopes: one shared `taxonomy-es` or a per-country file?
2. **The expediente endpoint.** Answered: no (PE2 reversed, 10 October
   2026). It stays unbuilt.
3. **Review `config/watchlist-pe.yaml`** (three draft entries): ideally with
   someone who campaigns in Peru.
4. **Install the Mini job**: copy the plist to `~/Library/LaunchAgents` and
   bootstrap it, after the merge to main; add the `docs/mac-mini.md` row.
5. **Merge to main** when ready: the weekly workflow is inert until then.
6. **Scan-only sessions**: accept the loss (installation week, Diputados
   13 August), or approve an OCR step later?
7. **Regional councils**: answered by building all 26 at once from El Peruano
   and gob.pe (PE4, 12 October 2026, `docs/peru-regions-scope.md`).

## Decisions of 10 October 2026 (applied at the countries merge)

Recorded in `docs/country-decisions-2026-10-10.md`. Shared: accents fold and non-ASCII letters are word characters in the filter (X3); member positions are stored for every vote (X15); the AI judge stays off (X16).

Applied on the `countries` branch:

- Term list approved (PE1) and merged into the shared `config/taxonomy-es.yaml` (`docs/keyword-taxonomy-es.md`), loaded for this country's code.

Later phases and items for Chris (not built at the merge):

- Not built: the expediente endpoint (PE2, reversed on 10 October 2026). Its identifiers are AES-encrypted with a key in the public front end; Chris decided to leave it out, so bill detail stays at what the list endpoint gives.
- Phase: regional councils (PE4). BUILT 12 October 2026 (branch `regions-pe`): the 25 regional governments' and Lima Metropolitana's ordenanzas, acuerdos and decretos from El Peruano's Normas Legales and gob.pe (`tools/pe_regions.py`, `pe_regional_norms`), a step in the Peru weekly, a sub-heading in Peru's section of the Latam monitor. No votes (none published). `docs/peru-regions-scope.md`.
- Phase (X7): OCR for scan-only sessions. Designed and wired 10 October 2026 (`tools/pe_ocr.py`, see below); waits for Tesseract on the Mini.
- Member profiles (handover item 3, built 10 October 2026, branch `parity-profiles`): `profiles/pe/` from the store each weekly run (`tools/member_profiles.py pe`, src/member_profiles.py): party, chamber, constituency, every recorded position on a vote on our ground as the edition classifies it, verbatim, with the basis of the party at the vote; no verdicts, no DM.

## Parity work, set B (10 October 2026, branch `parity-phases-b`)

- **X8, built:** `tools/pe_courts.py`, a step in `pe-weekly`: the Tribunal
  Constitucional's press notes (www.tc.gob.pe/institucional/notas-de-prensa/,
  keyless HTML; its REST API exposes no posts), at robots.txt's
  `Crawl-delay: 30`. Weekly: the listing's first page (more only while all
  are new), and a note's own page only when its headline reports a ruling
  or a hearing or its words match our ground, at most six. Kinds: `ruling`,
  `hearing`, or `press` (lectures, book fairs, visits: stored, never shown).
  The RSS feed holds the whole archive (4,378 notes back to 2001, 15 MB): read
  once by the hand-run backfill. Measured on it: 411 ruling notes (41 on our
  ground), 683 hearing notes (14), 3,284 institutional (never shown); the
  rulings on our ground include the crucifix and Bible in courts (2011),
  the minimum-membership rule for religious bodies (2021) and the same-sex
  marriage and surrogacy hearings. The sentencias themselves are not read:
  the Tribunal's jurisprudence search was not probed for an open listing.
- **X7, wired behind a guard:** `tools/pe_ocr.py`, a step in `pe-weekly`
  after the court: with Tesseract on the Mini it reads up to three scan-only
  vote records a run (`pe_vote_files.text_layer = 0`) into `pe_vote_ocr`;
  without it, one "[skip]" line. It parses no positions (src/ocr.py).

## 5CA and stance sign-off (built 10 October 2026, branch `parity-5ca`)

Phase list: **done** (docs/5ca-notes.md, "The new country editions"). `config/pe_stance.yaml` holds 2 bill direction(s) (Claude's drafts from the watchlist) and 0 vote reading(s): 0 with proposed values, 0 procedural, 0 need reading, 0 confirmed. Guide: `docs/5ca-pe-readings.md`; confirm with `python3 tools/country_5ca.py --cc pe --sign-from-doc --by NAME`. Sheets (`data/5ca/pe-5ca-*.csv`) appear only once a reading is confirmed. Waiting on Chris: who signs for Peru (`config/stance_signers.yaml`). No qualifying vote in any store yet (the scans were lost; phase 1 holds few votes on our ground).

Which to sign first (11 October 2026, src/shortlist5ca.py): `docs/5ca-pe-shortlist.md` appears once a reading waits (none on 11 October); the weekly stance digest then leads with its top 5.

Posting to Chris (11 October 2026, src/country5ca_post.py, branch `ukp3-5ca-post`): `python3 tools/country_5ca_post.py --cc pe [--area N] [--to canvas|dm|both] [--dry-run]` renders each chamber and area's 5CA from CONFIRMED readings only and sends it to Chris alone, as a canvas shared with his user id (never a channel) and/or a DM; a rerun rewrites the same canvas in place (`data/5ca/country-post-state.json`). The Sunday judge job refreshes the canvases whose confirmed readings changed (`--refresh`); with none confirmed it sends nothing.


## Debate packs (built 10 October 2026, branch `camp-debate-packs`)

A manual command, like the UK and German packs; no scheduled job:

    python3 tools/country_debate_pack.py --country pe --date YYYY-MM-DD --list
    python3 tools/country_debate_pack.py --country pe --date YYYY-MM-DD --item 00502-2026-2031-CD [--speakers "Name; Name"]
    python3 tools/country_debate_pack.py --country pe --date YYYY-MM-DD --find "<words of the title>"
    python3 tools/country_debate_pack.py --pack data/packs/pe-<date>-<slug> --onside

It writes `data/packs/pe-<date>-<slug>/`: `pack.md` and `checklist.md` in Spanish (the frame is
translated in `src/debatepack_i18n.py`; titles, names and positions stay the source's own words),
`members.csv`, `pack.json`, and an English `README.md`. It reads the store only (the item through
this country's edition classification, votes by ID), fetches nothing and calls no AI. Members: every member's recorded position on the bill's decisive votes (final, rejection) and on the latest watched or tier-1 votes on the same areas, the split by group, and the members who broke with their group's majority (arithmetic on the record, never a stance).
Agenda slot: not collected for this country yet; the pack says so. Likely speakers: no source here publishes a speakers' list ahead, so they are named by
hand with `--speakers` (matched to the member list) once known. Placements come only from
readings confirmed in `config/pe_stance.yaml`; none is confirmed yet, so every pack shows
"pendiente de firma" (awaiting sign-off) and places nobody. See docs/debate-pack-social.md, "New
countries".

- Phase (X7): OCR for scan-only sessions.

## Same-day vote briefs (built 10 October 2026, branch `parity-vote-briefs`)

Handover item 1: a brief for each watched or tier-1 vote, naming the members who voted against their group's majority, one DM to Chris per run, de-duplicated in `data/vote-briefs/pe.json` (`src/country_vote_brief.py`, step in `jobs/pe-weekly.sh`). Briefed after each weekly collection. See docs/mac-mini.md, "Vote briefs for the new countries".

## Vote meanings (built 11 October 2026, branch `ukp-meanings`)

What a Yes and a No meant, in English, for every watched and tier-1 vote (src/vote_meanings.py): rules first, then the free session judge in the Sunday editions-session-judge job after the editions' scores, within the same ~100 items a week; stored per division in `vote_meanings`; a person overrides any line in `config/vote-meanings-pe.yaml`. Shown in the edition, vote briefs, profiles, debate packs and docs/5ca-pe-readings.md. On the store of 11 October 2026 there is no watched or tier-1 vote to attach a line to (the local copy of the store holds none for this country yet); lines appear with the first one.

## Vote page, vote tracker and bill timelines (11 October 2026, branch `ukp-vote-pages`)

- `partner_site/pe-votes.html` (UK feature parity, `tools/make_country_votes.py`, src/country_votes.py), a step of `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only; Monday's deploy ships it, behind the partner passphrase): the votes on our ground as the edition classifies them, latest 300 listed, each with the store's tally and result in the chamber's words, the split by party or group, who voted against their group's majority (recorded positions with the party at the vote only; the non-attached never counted, #80) and every member's position verbatim, with a member search. Party: the party or group the vote record names at each vote.
- Records only: no vote is labelled for or against our side until its reading in `config/pe_stance.yaml` is CONFIRMED; until then the page says "awaiting sign-off" and carries no direction.
- Listed in the multi-country tracker (`partner_site/votes-countries.html`); watched bills in `partner_site/bill-timelines.html` with introduction and the latest stage with its date, as the store keeps them, agenda slots (`country_agenda`) and recorded votes.

Attendance (11 October 2026, branch `ukp2-attendance`): attendance is published only inside the vote and attendance PDFs; the attendance records are not parsed. Plenary vote participation is DERIVED from the stored votes (AUS, the licences LE/LO/LP/LV, SR) with its basis.

Length of service: **built, current period only** 11 October 2026 (`tools/member_service.py pe`, branch `ukp2-service`): the period on the store's roster (2026-2031); no fetch. See docs/country-parity-handover.md, section 3c.

## Daily sweep of new items (built 11 October 2026, branch `gaps-day-sweep`)

Phase list: **done**. A same-day alert for new items on our ground, a step of the daily vote-briefs job (`jobs/vote-briefs-daily.sh`, one DM to Chris), read through the Latam alerts' own reader and rule (`src/latam.py`, `tools/latam_alerts.py`: watched, or tier 1 with the minimum evidence) and de-duplicated against `data/latam-alerts/pe.json` both ways, so nothing is sent twice with the alert step after the weekly collection (`src/country_day_sweep.py`, `src/day_sweep_sources.py`). Read every daily run: the SPLEY list per chamber code with its presentation-date filter (never the expediente endpoint, PE2). Votes stay weekly (PDF records). See docs/mac-mini.md, "Daily sweep of new items for the new countries", and `docs/day-sweep-samples/`.

## Government consultations and publications (gov_docs, 16 October 2026)

Reader: `src/gov_doc_sources/pe.py` (TAXONOMIES taxonomy-es for Peru), tests `tests/test_gov_docs_pe.py`, fixtures `tests/fixtures/gov_docs/pe/`. No key needed.

**Source used: El Peruano, Normas Legales, national issuers.** `POST https://diariooficial.elperuano.pe/Normas/Filtro?dateparam=...` with the page's own form fields (`cddesde`, `cdhasta` day first, `btnBuscar=Filtrar`, `tipo=`) returns every norm published in the range (HTML): issuer heading, title and number, date, sumilla, link to the norm's page on busquedas.elperuano.pe. The same route as `tools/pe_regions.py`; here regional governments, municipalities and "Instituciones educativas" are left out. Each run reads 21 days in one request. doc_type: LEY, DECRETO LEGISLATIVO, DECRETO DE URGENCIA, RESOLUCIÓN LEGISLATIVA are `law`; a sumilla publishing a draft for comment ("Disponen la publicación del proyecto de ...", "consulta pública del proyecto ...") or extending a draft's comment period is `regulation_draft`; errata and conventions `publication`; the rest `regulation`. **Deadlines**: each draft's own page is read (at most 40 a run) and the period it sets ("Establecer el plazo de quince (15) días calendario, contado desde el día siguiente de la publicación") turned into a closing date (publication + N for calendar days from the following day); the generic "no debe ser menor a quince (15) días" quoted in the recitals is skipped; working days are not computed; nor is an extension of an earlier draft's period.

**robots.txt**: diariooficial.elperuano.pe: `Disallow: /NormasElperuano/`, `/EdicionDigital/`, `/PubliEP/`, `/GestionOP/`, `/GespoFiles/`, `/DatosAbiertos/`, `/GESPOBoletinFiles*/`, `/GespoBoletinFiles/`, `/Normas/NLactualizada`: the Filtro path is allowed. busquedas.elperuano.pe: `Allow: /`. www.gob.pe: `Disallow: /admin/`, `/*?sheet=` (not read: the gazette carries every national norm).

**Measured, live run 16 October 2026** (scratch store): 26 September to 16 October, 1,162 national norms listed, 0 on our ground; 24 drafts out for comment (23 draft pages read), 22 with a computed closing date (one period is in working days; one norm extends an earlier draft's period from a date it does not give, so it is left undated rather than dated wrongly). A longer probe (16 July to 25 September, 4,943 norms) found one tier-1 norm on our ground, the appointment of the Director General de Justicia y Libertad Religiosa (14 September, area 8): national output on our ground is rare and mostly appointments.

**Examples (deadline rows, not on our ground)**: R.M. 613-2026-MINEDU, draft supreme decree on discipline in schools (regulation_draft, Educación, published 12 October, closes 27 October); R.M. 369-2026-MINCETUR, draft regulation of the film incentives law (regulation_draft, Comercio Exterior y Turismo, closes 5 November); Resolución D000193-2026-CONADIS-PRE (regulation_draft, Mujer y Poblaciones Vulnerables, 30 working days, no date computed).

## Written requests for information and the answers (built 20 October 2026, branch `gaps-latam`)

The Constitution's art. 96 lets every member ask a minister or public body
for information in writing. The Congreso's Sistema de gestión de pedidos de
información records each request, its reminders and the sector's answer, and
publishes them in a public viewer linked from diputados.congreso.gob.pe. Its
JSON service (api.congreso.gob.pe/visor-pedidos-informacion-service/
reporte-web; robots.txt 404, no rules; asked through the guard) is keyless.

- `tools/pe_questions.py` (new table `pe_questions`): both chambers' requests
  of the current period (POST `/pedidos-diputado`, `/pedidos-senador`),
  classified on the sumilla and the body asked (taxonomy-es, pe), and the
  detail (date, due date, author, committee) of each request on our ground.
  `tipoAtencion` ("ATENDIDO") is not an answered flag and is kept as listed.
- `src/pq_answers_pe.py` (the shared `pq_answers`): the request's documents
  (`-web-documentos/<pedidoId>`), the request's oficio and the answer's PDF
  read with pypdf; an answer document is linked only through the request's
  own document list. A migrated 2021-2024 answer (pedidos.congreso.gob.pe,
  which no longer resolves) is unreadable, never "unanswered".
- In the Latam edition as "question" items with the answer's line
  (`src/latam.items_pe_questions`, `pq_answers.annotate`).
- Steps in `jobs/pe-weekly.sh` (the workflow runs the script; its timeout
  raised to 70 minutes).
- Live on 20 October 2026 (scratch database from store sha cd398c87f1c2):
  502 requests (398 Diputados, 104 Senado) since the bicameral Congress was
  installed; 4 on our ground (two on abortion statistics to the Ministerio de
  Salud, one on trafficking for organs, one on school equipment); all 4
  unanswered, each with its due date; all 4 askers linked to `pe_members`.
  The 2021-2026 Congress's 11,876 requests are not read (nothing after March
  2025 in the register; migrated answers unreachable). Interpelaciones and
  invitaciones are answered orally in the Pleno: not written answers.

## Citizens' legislative initiatives (petitions step, 21 October 2026, branch `petitions-more`)

Reader: `src/petition_sources/pe.py` (`tools/country_petitions.py pe`, a step of `jobs/pe-weekly.sh` before the Latam edition; shown through `src/latam.py` PETITIONS). Kind `initiative`, item id `ic:<proyectoLey>`.

- **Source**: the Congress's bills JSON (api.congreso.gob.pe `spley-portal-service/proyecto-ley/lista-con-filtro`, the call `tools/pe_rollcalls.py` makes; robots.txt 404, no rules). The service returns no proponent id to filter on, so the current period (2026) is listed for the three chamber codes and the citizens' bills kept: a number ending `-IC`, or proponent "Iniciativas Ciudadanas" (backed by signatures of 0.3 per cent of the electorate, verified by RENIEC). Kept two years after filing.
- **Rare**: 1 in 13,000 bills of the 2021-2026 Congress (11821/2024-IC, a constitutional reform barring a constituent assembly).
- **Not covered**: ONPE signature drives still collecting (they name private promoters; no official list found); the Foro Legislativo Virtual (opinions, not petitions).

## The virtual sessions' votes, 2020-21, and three fixes to the SICR reader (11 December 2026)

From April 2020 to February 2021 the plenary sat by video and its votes are typed, ruled sheets ('VOTACIÓN NOMINAL', surnames only, a tick under SI, NO or ABST.), which the reader of the board's printouts read as nothing: about 100 files, 0 votes. `src/pe_nominal.py` finds the table's rules in the pixels, takes each row's tick from its cells, and reads names and totals with Tesseract; the guard is the same (every total must agree). The two sittings tried first read 14 of 14 votes. The member in the chair has no mark (stored as PRES); a President of the Congress with no mark while another chairs is left out.

- CCITT scans at 200 dpi (much of 2021) were never enlarged: pypdf's TIFF lacks a tag macOS needs (`src/ocr._whole_tiff`).
- A vote that does not add up is read at other sizes and the readings put together (`pe_sicr.combine`); the totals still decide.
- One misread total passed whatever the count of cells; it now needs the Congress's full count, or to be one member out. The total is then stored as the cells count it, and impossible ones already stored are mended (`mend_totals`).
- A re-read of a vote that already added up added a member again when it spelt the name another way: 1,015 votes of 2021-26 hold 3,080 such second rows, never with a different position. It no longer does; the rows stand, since vote records are never deleted without Chris's word.

## Speeches, 1992 to July 2026 (14 December 2026, branch `pe-diario-whole`)

The Diario's view answers at most 1,000 rows, headings counted, and the first reader took that for the whole list: it looked as if the record ran from August 2006 to July 2017. Asked again from the last row's position (`ReadViewEntries&start=2.5.3.1.17`), the same view lists **3,268 sittings from December 1992 to 14 July 2026**, the 2021-2026 and 2016-2021 periods filed under "Periodo Parlamentario 2006 - 2011". `tools/pe_chamber.py` now walks the list to its end.

- Most sittings of 1992 to 1997 have an empty page and a PDF with a text layer; the PDF is read then (`pdf_turns`: the dash after the name may be missing, and a name can run on to the next line).
- **Speakers printed with a name** ("La señora MINISTRA DE ECONOMÍA Y FINANZAS, María Antonieta Alva Luperdi.—") were missed by the first reader, which ran their words into the speech before. The 882 sittings it read are read again: a turn it missed takes a number under the one before (`#12.1`), so stored speeches keep their ids, and four of them lose the words that were not theirs.
- The rosters start in July 2006. From 1995 to 2006 a speaker is joined to the authors list of that Congress's bill register (CLProLey1995, 2000 and 2001.nsf, the search form: about 120 names each) when one author alone bears the surnames, and kept in `pe_members` then. The register has nothing for the 1992-1995 Congress (404): its 80 members are listed in `config/pe_ccd_members.yaml` (Wikipedia's table, completed from the roll calls the Diario prints; 15 December 2026).
- **Since 24 July 2026** the Senate (senado.congreso.gob.pe/sesiones_del_pleno) and the Cámara de Diputados (diputados.congreso.gob.pe/sesiones-del-pleno) each list their sittings with the transcript's PDF in the row, up within days; `chamber_speeches` reads them, joined to each chamber's own roster, and jobs/pe-weekly.sh keeps them current (60 days back each week). No speech gap is known after December 1992.
- The same transcripts are also PDFs on www3.congreso.gob.pe/diariodebates (March 2020 on, and the bound volumes), a second route if this host goes.

## Speeches, 2006 to July 2017 (10 December 2026, branch `pe-diario`)

`tools/pe_chamber.py` (shared chamber layer, tables `pe_speeches`, `pe_record_reads`) reads the Diario de los Debates on www2.congreso.gob.pe: one list of 882 sittings (plenary and Comisión Permanente), each page its whole transcript in HTML. A contribution opens "El señor MULDER BEDOYA (GPCP).—"; the chair and the relator are never stored, and a paragraph opening on a dash is the record's own note. A speaker is joined to the roster of the Congress sitting that day when one member alone bears those surnames. The Diario heads no debates, so a speech is classified on its own words. Chris ruled on 7 December that robots.txt may be ignored; the host answers plainly, with no bot check. By hand only: `HB_COUNTRY=pe HB_KIND=speeches` with jobs/history-backfill.sh. (It was thought that no transcript after July 2017 was published there: see the section above.)

## Speeches: not built (21 October 2026, parity package 11, branch `speeches-questions`)

The Diario de los Debates sits on www2.congreso.gob.pe, whose robots.txt is `User-Agent: * / Disallow: /` (only Google is let in), and its view stops at the 2011-2016 period; the bicameral Congress's own transcripts were not found on www.congreso.gob.pe. A gap; a written request to diariodebates@congreso.gob.pe would be the route.

## Plenary votes 2006-2026 from the SICR scans (9 December 2026, branch `pe-sicr-votes`)

The Congress's SICR keeps every plenary vote and attendance record since 2006
as a scanned PDF (Lotus Notes view `Apleno`, by period: 2021 has 341 files,
2016 296, 2011 262, 2006 38). The scans carry no text layer, so
`tools/pe_sicr_votes.py` reads them with Tesseract (`spa`, `--psm 6`, word
boxes as TSV) on the Mac Mini only (`jobs/pe-votes-backfill.sh`, its own
ON_DEMAND heartbeat "Peru SICR votes backfill"). Each PDF is read once and not
archived; a file read is listed in `pe_vote_files` and skipped next time.

- `src/pe_sicr.py` cuts each page into its three columns by the words'
  positions: bancada, name, and the position zone 0.225 of the page width to
  the bancada's right. 1653 px scans are upscaled to at least 3300 px with
  `sips` first; 4960 px ones are read as they are.
- The guard: a vote's positions are stored only when every category counts to
  its printed total (one total that Tesseract misread or lost is checked
  against the member count instead). A record that does not add up keeps its
  totals in `pe_divisions` with `counts_match` 0, untrusted, as Quebec's and the
  Dominican Republic's are; no positions are stored for it.
- A name not matched to a member is a gap, never a guess; so is a cell read as
  nothing.
- The 2026 form (from about March 2026) differs: a wider left margin, so the
  columns are found from where the results table's bancada codes sit; a new
  category, 'Lic. sin goce de haber (L25A)', and no Comisión, CEI, Junta or
  Bancada rows, so the totals are read by their labels, not by order. The first
  run read 14 files of 2026 under the old reader with 0 votes trusted; it was
  stopped before it saved anything.
- Measured after that fix on three sessions (2026, 2023 and 2019): 25 of 41
  votes added up (8 of 10, 14 of 18, 6 of 13), and 26 of 34 attendance records.
- REDO=1 reads again the files with a vote that did not add up, after a reader
  fix; a vote that added up before is never undone. Attendance pages are read and counted
  only; they are not stored (phase 2 if wanted).
- Order: 2021-26 first, then 2016-21; 2006-16 only once those have gone cleanly.

```
cd ~ && PERIOD=2021 JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
  pe-votes-backfill >> ~/runner/logs/pe-votes-backfill.log 2>&1 &
```

### The 2021-2026 Congress's members (10 December 2026, branch `pe-congress-roster`)

The SICR records print names only, and the store held no member of the
single-chamber Congress, so the first 2021-26 run linked none of its 1,296
printed names. `tools/pe_congress_roster.py` takes the period's members from
the Congress's own bill register: every author of a congressional proposal
('NNNN/YYYY-CR') in SPLey for perParId 2021 (14,864 proposals, 140 members,
replacements included). They are stored in pe_members (chamber 'congreso',
period '2021-2026'). Then `--relink` links each stored vote's printed name to
exactly one of them, or leaves it as printed (a gap). The rule:
accent-folded surnames, the printed given names among the member's in order
(the last possibly cut short or an initial), V/W and I/T read alike on both
sides (Tesseract's two confusions here), and a stray leading bancada code
dropped. Measured on the first run's 136,578 positions: 98.9% link, and every
linked variant checked belongs to its member. SPLey holds 2021 onward only;
2016-21 needs another official list before its votes can be linked.
`jobs/pe-votes-backfill.sh` runs it after each 2021 read.

SPLey now answers 400 to pages over 100 rows; `tools/pe_rollcalls.py` pages
by 100 (it asked for 1,000).

### Why two thirds of the 2021-26 votes did not add up (10 December 2026)

A sample of 41 vote pages and 30 attendance pages, from four sessions
(2022-2025), was read again with the failures sorted by cause. Almost every
failure was one or two cells whose mark could not be read. The printed
totals were read well. The marks were misread like this:

- the tail misread: 'SIT +++', 'SI+2+', 'Si HH', 'SE ++';
- only the marks left: 'i++', '+44';
- NO's dashes run on: 'Ny-===', 'MO. --=', 'NI =>';
- AUS's first letter lost: 'us';
- 'AbDSst.' for Abst.

Groups were also printed in lower case ('sP', 'pp'), and the seal's words
were read as a cell ('ARE DE LA REGA,'). With those read, the sample adds up
in 25 of 41 votes (12 before) and 23 of 30 attendance pages (22 before). The
rest are a single illegible mark ('aer', 'Qs', '2.'). They stay flagged:
the guard never fills a cell from what the totals leave over.

### 2016-2021: two Congresses, two rosters (10 December 2026)

SICR's 2016 files hold the votes of two Congresses. The one elected in 2016
was dissolved on 30 September 2019, and the one elected in January 2020 sat
until July 2021. Both rosters come from the 2016-2021 bill register
(CLProLey2016.nsf), which prints a name as "SURNAMES  GIVEN" with two spaces
between, so the split is the Congress's own:

- **2020:** the register's search form lists its 137 authors.
- **2016:** each of the 4,849 proposals presented before 1 October 2019 is
  read for its authors. The register answers each in about 25 s, so the
  roster fills over several runs of pe-votes-backfill (ROSTER_MINUTES), with
  pe_roster_docs remembering what has been read.

A vote is linked against the roster of the Congress sitting on its date.

### Sideways scans, 2022-2023 (10 December 2026)

The 2021 run read many 2022 and 2023 files and found no vote in them: 43 of
45 files dated 2022 and 39 of 78 dated 2023. Their pages are landscape
records scanned on their side, so Tesseract reads only noise. Turned 270
degrees, the 21 December 2022 record's vote page reads 130 cells that add up.
`read_pdf` now turns a page it reads as nothing, 270 degrees first and then
90 (`ocr.rotated`, macOS sips). REDO=1 also reads again every file that gave
no vote.

### One covered cell, proven from the totals (10 December 2026)

From 2025, the seal or the signature often covers the bottom-right cells: the
last names of the list (ZEGARRA SABOYA, ZETA CHUNGA). Their marks read as
noise, and the vote stays flagged even when every other cell adds up.

Chris's rulings cover this. A vote one name short of the Clerk's count is
trusted, with that member flagged. For the Dominican actas: "positions proven
from attendance + totals are scored, flagged; merely probable ones are not
scored". So `pe_sicr.infer_one` proves the one unread cell when all of these
hold:

- exactly one cell is unread;
- every printed total was read;
- the cells number the totals' sum;
- the read positions fall short by exactly one in exactly one category and
  match in every other.

The vote is then trusted (counts_match 1). That member's position is stored
with `pe_votes.inferred = 1`, shown as derived (an asterisk) in member
profiles, and each file's inferred cells are listed in the gaps. Two unread
cells, a lost total, or any other difference stays flagged.

On the 16 April 2025 record, 8 of 36 votes are now trusted (2 before), 7 of
them with one inferred position. ZETA CHUNGA is inferred AUS each time, which
agrees with the attendance page. The other 28 have two to six covered cells
and stay flagged.

### 2006-2016: the older form (10 December 2026)

The 2011-16 (262 files) and 2006-11 (38 files, November 2010 on) records read
very well, but the reader stored nothing from them. Four differences:

- The header is "VOTACION Fecha: ..." with no colon after the word.
- The totals have a "Representación (Rep)" row, and no personal leave.
- The totals leave the presiding member out; later forms count them in SinRes.
  When every other member is read and adds up, and nobody reads as presiding,
  the one mark left unread (often under the seal) is theirs, stored flagged.
- Long names run past their column ('MARÍA SOL PRE', 'FREDDY FERNAN NO---').

On nine sampled vote pages, none was read before and seven now add up.

The rosters come from each Congress's own bill register, as for 2020. The
2006-11 register prints no mark between surnames and given names, so a name is
cut where the vote records print their comma; one they never print stays a gap.

`ORDER=oldest` reads the oldest files first, for a redo's tail.
