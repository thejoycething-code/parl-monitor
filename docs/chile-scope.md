# Chile: scoping the National Congress monitor

Probed live on 9 October 2026, from the laptop, with the honest CitizenGO UA
and `src/http.py`'s throttle. Every number below was measured, not
estimated. Raw responses are archived under `data/raw/2026-10-09/`
(`cl-rollcalls_*`), which is gitignored and travels with the raw archive
release like every other feed. National Congress only (the Cámara de
Diputadas y Diputados and the Senado); the regional councils are a later
decision.

## Decisions (Christopher, before this probe)

- **Own edition**, delivered to Christopher alone (Slack DM), like the US.
- **Shared taxonomy concept, Spanish terms proposed here.** No existing
  taxonomy file is edited. A `config/taxonomy-es.yaml` is generated only
  after Christopher approves the list below. Spain, Argentina, Mexico,
  Colombia and Peru are being scoped in parallel in Spanish, so the list
  marks which terms are Chile-specific.
- **National Congress first**; regional councils later.
- **Mac Mini first, GitHub Actions as backup**; no new paid services; never
  post publicly.

## Headline

**Everything phase 1 needs is open, keyless and machine-readable, and it is
built.** Both chambers publish recorded votes with every member's position,
bills keyed by boletín, and member lists with parties. No key, no account,
no rate limit observed.

**The English taxonomy is completely blind to Chile.** Run over the 1,399
bills introduced in 2025 and 2026, `config/taxonomy.yaml` matched **0**.
The proposed Spanish list matched **77** (59 on our
ground, migration aside). Until Christopher approves the Spanish list, the
collector stores everything but classifies with the English list, says so
on every run, and a `--reclassify` puts it right offline the day the
Spanish file lands.

## Phase 1: built, 9 October 2026

`tools/cl_rollcalls.py` into `cl_members`, `cl_party_spells`, `cl_bills`,
`cl_divisions` and `cl_votes` (schema in `src/cl_store.py`, declared in
`db.TABLES`). Live run into a scratch database (not the store), with the
PROPOSED Spanish terms passed by `--taxonomy`:

| | Read | On our ground (proposed terms, migration aside) |
|---|---|---|
| Bills (boletines) | 1,471 | 64 |
| of which introduced 2025-2026 | 1,399 | 59 |
| Cámara votes since 11 March 2026 | 716 | 4 |
| Senate votes (bills with movement since 25 September, watched bills, backfill) | 44 | 1 |
| Member positions | 112,330 | |
| Members (155 deputies, 50 senators, 20 former senators by printed name) | 225 | |

Fifty-three minutes in all: the first pass stopped itself after 489 Cámara
votes when one detail call timed out four times (a gap, logged), and the
second pass resumed from the store and finished the other 227 with no gap.
Of 110,980 Cámara positions, 716 (0.6%) carry no party: the deputy's
militancias do not cover that date. Every Senate position since 11 March
2026 (919 of 919) resolved to a sitting senator; the 178 unresolved are
2023-2025 votes by senators who left in March 2026, kept by printed name.

- **Every position is stored.** The Cámara needs one detail call per vote
  (2-7 s each, measured); the Senate's positions come inside the bill
  record. The first run reads the whole period since 11 March 2026
  (53 minutes from the laptop); later weeks read 20-60 votes.
- **Votes inherit their bill's areas**; `own_areas` keeps the vote's own
  match apart, as in the US. The Cámara vote list says only "Boletín N°
  15805-07"; the text put to the vote ("Articulo") comes from the bill
  record, one call per boletín.
- **Party at the vote.** The Cámara gives each deputy's dated party spells
  (militancias), so `cl_votes.party` is the party on the day. The Senate
  gives only the current party, so a Senate vote carries the party at
  collection. Weaker; said here so nobody reads it as more.
- **Watched bills are read every run** from the Senate's per-bill record,
  because a watched bill can sit for years without appearing in any weekly
  window (the euthanasia bill has waited in the Senate since 2021).
- **Tests:** `tests/test_cl_rollcalls.py`, 29 tests on real responses
  trimmed into `tests/fixtures/cl/`, no network.
- **Not scheduled until merged.** `jobs/cl-weekly.sh`, the launchd plist and
  `.github/workflows/cl-weekly.yml` exist on the branch; GitHub schedules
  only from main.

## What Chile publishes

### Cámara de Diputadas y Diputados: works today, open, no key

`opendata.camara.cl` hosts ASMX web services (`WSLegislativo`,
`WSDiputado`, `WSComision`, and the older `wscamaradiputados.asmx`). They
are documented as SOAP, but **every operation also answers plain HTTP GET**
(`/WSLegislativo.asmx/retornarVotacionesXAnno?prmAnno=2026`), returning
XML. No SOAP envelope is needed.

| Operation | What it gives | Measured |
|---|---|---|
| `retornarVotacionesXAnno?prmAnno=` | every vote of a year: date, counts, quorum, result, type | 2026: 1,028 votes to 7 October (632 on bills, 163 resolutions, 33 agreements, 200 other), 431 KB, 13 s. 2025: 1,340 votes |
| `retornarVotacionDetalle?prmVotacionId=` | one vote with every deputy's position, by Cámara deputy Id | 155 positions, 43 KB, 2-7 s |
| `retornarProyectoLey?prmNumeroBoletin=` | a bill and every Cámara vote on it, with the text voted and the trámite | 39 KB to 148 KB, 5-7 s |
| `retornarMocionesXAnno` / `retornarMensajesXAnno` | every bill introduced in a year, titled | 2025: 642 motions + 65 messages; 2026: 627 + 65. 300 KB, 24-44 s |
| `WSDiputado.asmx/retornarDiputadosPeriodoActual` | the 155 deputies, with dated party spells | 180 KB, 8 s |
| `wscamaradiputados.asmx/getSesiones?prmLegislaturaID=58` | sessions of the current legislatura | 81 (80 held, 1 called for 19 October) |
| `retornarLegislaturaActual` | legislatura 374, 11 March 2026 to 10 March 2030 | |

Of the 1,028 votes in 2026, 716 fall since the new period began on
11 March 2026, on 155 distinct boletines; 67 of those boletines were
introduced before 2025, so the bill record is fetched per boletín rather
than taken from the yearly lists.

Quirks, each handled in the parser:

- **"Not found" is HTTP 200.** An unknown boletín or vote returns an element
  with `xsi:nil="true"` (219 bytes). Parsers validate the root and nil flag.
- **Vote IDs are not contiguous** (89687, 89689, 89690 exist; 88800-88803 do
  not), so the collector walks the yearly list, never the ID range.
- **"Unánime" on a split vote.** Vote 82260 (12 May 2025, 59-67-4) carries
  `Resultado Valor="2">Unánime`. The result is stored in the source's words
  and must never be read without the counts.
- **Period dates are mislabelled**: every current deputy's `FechaInicio` is
  2030-03-10 (the period's end). The militancia dates are right and are
  what the collector uses.
- **Bill subjects are empty**: `Materias` is blank on every bill probed.
  The Senate's record carries them (below).
- **No districts, no attendance**: `retornarDiputadosPeriodoActual` has no
  district; `getSesionDetalle` returns an empty `Asistencia`;
  `getSesionBoletinXML` returned nothing for held sessions.
- `WSSesion.asmx` and `WSCamara.asmx` redirect to a maintenance page.
- **www.camara.cl refuses the laptop** (Cloudflare challenge, 403). Not
  worked around (bot detection is never worked around in this repo). The
  Cámara's tabla (order paper) lives only there.

### Senado: works today, open, no key

`tramitacion.senado.cl/wspublico/` serves XML over plain GET:

| Endpoint | What it gives | Measured |
|---|---|---|
| `tramitacion.php?fecha=dd%2Fmm%2Fyyyy` | every bill with movement since the date, both chambers: title, stage, status, urgency, authors, Senate subject terms (materias), full tramitación, AND every Senate vote with each senator's position | since 1 October: 121 bills, 1.5 MB, 18 s. Since 25 September: 177, 1.9 MB, 20 s. Since 15 September: 234, 2.5 MB, 30 s |
| `tramitacion.php?boletin=7736` | one bill, same record | under 1 s |
| `votaciones.php?boletin=15805` | the Senate votes on one bill, with positions | 4 votes, 16 KB, 0.7 s |
| `senadores_vigentes.php` | senators with PARLID and party | **31 of 50** (stale) |
| `sesiones.php?legislatura=374` | Senate sittings with the IDs of their tabla, cuenta and diario | 72 sittings, 69 with a tabla ID; next sitting 20 October |

Quirks:

- **The date must be percent-encoded** (`01%2F10%2F2026`). Raw slashes get
  an HTML "No existe el número de boletín" page at 200.
- **A month at most**: a date over a month back gets "La fecha no puede
  exceder de un mes"; 8 September (31 days) timed out into the "No existe"
  page after 31 s. The collector reads 14 days (capped at 28).
- **The boletín is the number only**: `votaciones.php?boletin=15805-07` gets
  "No existe el boletín solicitado"; an unknown number gets an empty
  `<votaciones>`.
- **No vote ID.** A Senate vote is identified by session, date, stage, kind
  and text; the collector hashes those into `senado-<number>-<12 hex>`.
- **Senators are named, not numbered**, in vote records: "Gatica B., María
  José" (first surname, second-surname initial, given names). The collector
  resolves them against the senator list and requires every printed part to
  agree; a former senator who shares a surname with a sitting one ("Castro
  P., Juan" against "Castro G., Juan Luis") is kept as printed, never
  guessed.
- **`senadores_vigentes.php` is stale**: 31 senators, none of those who took
  their seats in March 2026 (Cicardini, Flores, Celis ...). The senado.cl
  listing page (`/senadoras-y-senadores/listado-de-senadoras-y-senadores`)
  embeds all **50** with PARLID and party in its page JSON; the collector
  reads that and falls back to the stale service, recording a gap.
- `diariosesion.php` returned a JPEG labelled `application/xml`; the tabla
  document link (`getDocto`) returned 0 bytes. The Senate tabla needs
  another route (phase 2).
- Merged bills (refundidos) are named in each record ("9644-11 / 11745-11 /
  11577-11 / 7736-11 *matriz*"). Not stored in phase 1.

### BCN (Biblioteca del Congreso Nacional): reachable, reference only

- `datos.bcn.cl/sparql` answers SPARQL with JSON: 19,458 `ProyectoDeLey`
  resources. Linked-data descriptions of bills, laws and members; useful
  later for history and for laws in force, not needed for weekly votes.
- LeyChile (`leychile.cl/Consulta/obtxml?opt=7&idNorma=`) returns enacted
  law text as XML (2.8 KB header probed). Useful for "the law as amended"
  (Ley 21.030 on abortion, 21.120 gender identity, 21.400 equal marriage).

### Rate limits and politeness

No rate-limit headers, no 429s, no blocks on any open-data host over the
whole probe and the live run (about 1,000 requests). Responses are slow
rather than limited (1-30 s); the collector runs one request at a time with
the shared throttle. robots.txt: opendata.camara.cl serves an HTML page
(no rules); tramitacion.senado.cl redirects; www.senado.cl allows all but
`/proyecto-365`.

## How much touches CitizenGO ground

**Bills: plenty. Floor votes: almost none, this year.** With the proposed
terms, 64 of 1,471 bills are on our ground (27 at tier 1, 13 by watchlist),
by area: abortion 9, assisted dying 5, gender medicine and children 4,
sex-based rights 5, parental rights and education 15, free speech 5,
religion 3, marriage and family 6, surrogacy and embryology 5, prostitution
and trafficking 8, organ donation 3. Migration (hidden) 25. The English
taxonomy, run over the same store, matched **no bill on its terms at all**:
its 9 hits were all watchlist entries.

What is live, by name: an elective abortion bill (17564-11, "interrupción
voluntaria del embarazo en el plazo que indica", first trámite in the
Cámara), a bill removing the rape ground from the 2017 three-grounds law
(17728-11), a constitutional amendment protecting "la vida del ser humano
en gestación" (17494-07), "eutanasia en tres causales" (17732-11, 2025),
the euthanasia matrix 7736-11 (passed the Cámara in 2021, waiting in the
Senate), four bills against gender interventions for minors, three on the
parents' preferential right to educate, five banning social media under 14
or 16, a ban on surrogacy (17337-07) and a bill to regulate altruistic
surrogacy (18546-34), and a negationism offence
(17708-17, free speech).

The floor is another matter. Of 716 Cámara votes since 11 March, **4** touch
our ground: an amendment by Emilia Schneider on school demand estimates
(16743-04, matched on "tasa de natalidad", a false positive), a vote on
16709-11 (amends Ley 20.418 on fertility information, to promote education
about infertility: on our ground only loosely), an amendment exempting
protest and "libertad de expresión" from a new offence of blocking
transport (18584-25), and an amendment on smuggling migrants (16948-07,
area 12 beside 11). The Senate's one is 16709-11 in January
2025. The 2026 floor has been dominated by the reconstruction omnibus
(18216-05, 117 votes alone), school discipline and energy prices. Two
cautions: **171 votes carry no boletín** (resolutions, agreements,
procedure), and the open data gives no text for them, so a resolution on
our ground would pass unseen; and **the omnibus problem** the US found
applies to 18216-05, whose amendment texts are stored and matched on their
own words.

## Proposed Spanish terms (for Christopher's approval)

Written **without accents**: the Chile collector folds accents out of the
text before matching (the Senate writes "Abstencion", titles drop accents
inconsistently, materias are upper case). `src/filter.py` itself does not
fold accents, so **every Spanish-language collector must fold the same way
or the terms must carry accents**; this is a cross-country decision (see
Waiting on Chris). Areas and keys are identical to the English taxonomy.
Terms marked **(CL)** are Chilean law numbers, programmes or phrasing; the
rest should hold across the Spanish-speaking editions, subject to each
country's own probe.

**1. Abortion** `{#1_abortion}`

- Tier 1: "aborto*"; "interrupcion voluntaria del embarazo"; "interrupcion del embarazo"; "tres causales" **(CL)**; "21.030" **(CL)**; "aborto libre"; "objecion de conciencia"; "Ley Dominga" **(CL)**; misoprostol; mifepristona; "ser humano en gestacion" **(CL)**; "vida del que esta por nacer" **(CL)**
- Tier 2: "derechos sexuales y reproductivos"; "derechos reproductivos"; "salud reproductiva"; "salud sexual y reproductiva"; "planificacion familiar"; "nonato*"; "no nacido*"; "que esta por nacer" **(CL)**; nasciturus; "pildora del dia despues"; "anticoncep*"; "muerte gestacional"; "perdida gestacional"; "duelo gestacional"; "mortinato*"; "embarazo no deseado"; "despenaliz*" [with: aborto*, embarazo]

**2. Assisted dying** `{#2_assisted_dying}`

- Tier 1: eutanasia; "muerte digna"; "muerte medicamente asistida"; "muerte asistida"; "suicidio asistido"; "asistencia medica para morir"; "ayuda medica para morir"; "buen morir" **(CL)**
- Tier 2: "cuidados paliativos"; "enfermedad terminal"; "enfermo* terminal*"; "voluntad anticipada"; "directrices anticipadas"; "21.375" **(CL)**; "fin de vida"; "final de la vida"

**3. Gender medicine and children** `{#3_gender_medicine_children}`

- Tier 1: "bloqueadores de la pubertad"; "bloqueadores puberales"; "bloqueo puberal"; "hormonas cruzadas"; "disforia de genero"; "infancias trans"; "ninez trans"; "ninos trans"; "ninas trans"; "menores trans"; PAIG **(CL)**; "acompanamiento para la identidad de genero" **(CL)**; "Crece con Orgullo" **(CL)**; "transicion de genero"; "reasignacion de sexo"; "reasignacion de genero"; "cambio de sexo" [with: menores, ninos, ninas, adolescentes]
- Tier 2: "afirmacion de genero"; "detransicion*"; hormonizacion; "terapia hormonal" [with: menores, ninos, ninas, adolescentes]

**4. Conversion practices** `{#4_conversion_practices}`

- Tier 1: "terapias de conversion"; "terapia de conversion"; "terapias de reconversion"; "terapias reparativas"; ECOSIEG; "esfuerzos de cambio de orientacion sexual"

**5. Sex-based rights** `{#5_sex_based_rights}`

- Tier 1: "identidad de genero"; "expresion de genero"; "21.120" **(CL)**; "Ley Zamudio" **(CL)**; "20.609" **(CL)**; "ley antidiscriminacion"; "rectificacion de sexo"; "sexo registral"; "cambio de sexo"; "deporte femenino"; "categoria femenina"; "Belem do Para"
- Tier 2: transgenero; "transexual*"; "personas trans"; "no binari*"; "diversidad sexual"; "diversidades sexuales"; "disidencias sexuales"; "LGBT*"; "orientacion sexual"; "perspectiva de genero"; "enfoque de genero"; "violencia de genero"; "igualdad de genero"; "lenguaje inclusivo"

**6. Parental rights and education** `{#6_parental_rights_education}`

- Tier 1: "educacion sexual integral"; "educacion sexual"; "educacion en sexualidad"; "sexualidad, afectividad y genero" **(CL)**; "afectividad y genero" **(CL)**; "20.418" **(CL)**; "derecho preferente de los padres" **(CL)**; "derecho preferente" **(CL)**; "deber preferente" **(CL)**; "derechos de los padres"; "libertad de ensenanza"; "educacion en el hogar"; homeschooling; "clases de religion"; "educacion religiosa"; "ensenanza religiosa"
- Tier 2: "ESI" [with: educacion, sexual*, escuela*, colegio*]; "control parental"; "consentimiento de los padres"; "autorizacion de los padres"; "padres y apoderados" [with: sexual*, genero, afectividad]; "redes sociales" [with: menores, ninos, ninas, adolescentes]; "telefonos celulares" [with: establecimientos educacionales, colegio*, escuela*]; "dispositivos moviles" [with: establecimientos educacionales, colegio*, escuela*]

**7. Free speech and online safety** `{#7_free_speech_online_safety}`

- Tier 1: "libertad de expresion"; "discurso de odio"; "discursos de odio"; "incitacion al odio"; "incitacion publica al odio"; "delitos de odio"; censura; "verificacion de edad"; "tratado de pandemias"; "acuerdo sobre pandemias"; "Reglamento Sanitario Internacional"
- Tier 2: "pornograf*"; desinformacion; "noticias falsas"; negacionismo; "libertad de prensa"; "contenido danino"; "contenidos daninos"; "plataformas digitales" [with: contenido*, menores, odio]; "Organizacion Mundial de la Salud" [with: pandemia*, tratado, reglamento]

**8. Freedom of religion** `{#8_freedom_of_religion}`

- Tier 1: "libertad religiosa"; "libertad de culto"; "libertad de cultos"; "libertad de conciencia"; "libertades de conciencia"; "religiosa y de culto"; "ley de cultos" **(CL)**; "19.638" **(CL)**; "entidades religiosas"; "secreto de confesion"; "sigilo sacramental"; "persecucion religiosa"; "quema de iglesias" **(CL)**; "ataques a iglesias"; "lugares de culto"
- Tier 2: "capellan*"; iglesia; "iglesias" [with: religios*, culto*, evangelic*, catolic*, templo*]; laicidad; "Estado laico"; "confesiones religiosas"; "culto religioso"; "templo*"

**9. Marriage and family** `{#9_marriage_family}`

- Tier 1: "matrimonio igualitario"; "matrimonio entre personas del mismo sexo"; "21.400" **(CL)**; "acuerdo de union civil" **(CL)**; "invierno demografico"; "crisis demografica"; "tasa de natalidad"; natalidad; "matrimonio infantil"; poligamia
- Tier 2: "union civil"; divorcio; filiacion; "proteccion de la familia"; fecundidad; "corresponsabilidad parental"; "homoparental*"; copaternidad; comaternidad

**10. Surrogacy and embryology** `{#10_surrogacy_embryology}`

- Tier 1: "maternidad subrogada"; "gestacion subrogada"; "vientre de alquiler"; "vientres de alquiler"; "subrogacion gestacional"; "gestacion por subrogacion"; "subrogacion altruista"; "gestora subrogante" **(CL)**; "embrion*"; "donacion de gametos"; "donacion de ovulos"
- Tier 2: "reproduccion asistida"; "reproduccion humana asistida"; "fecundacion in vitro"; "criopreserv*"; "edicion genetica"; TRHA

**11. Migration (hidden, as in the US)** `{#11_migration}`

- Tier 1: "ley de migraciones"; "expulsion de extranjeros"; "ingreso clandestino"; "migracion irregular"; "migrantes irregulares"
- Tier 2: migracion; "migrante*"; inmigracion; "inmigrante*"; "refugiado*"; asilo; extranjeros

**12. Prostitution and trafficking** `{#12_prostitution}`

- Tier 1: prostitucion; "comercio sexual"; "explotacion sexual comercial"; ESCNNA **(CL)**; "proxeneti*"; "favorecimiento de la prostitucion"; "trabajo sexual"; "trabajadoras sexuales"; "servicios sexuales"
- Tier 2: "explotacion sexual"; "trata de personas"; "trafico de personas"; "trafico de migrantes"

**13. Organ donation** `{#13_organ_donation}`

- Tier 1: "donacion de organos"; "donante* de organos"; "trasplante* de organos"; "donante universal" **(CL)**; "19.451" **(CL)**; "20.413" **(CL)**; "trafico de organos"
- Tier 2: "trasplante*"; "procuramiento de organos"

### What the list deliberately leaves out, or keeps guarded

- **"iglesia*"** matched a surname ("Alejandra Iglesias", 17803-06), so the
  plural needs company (religious words) and the singular has no stem.
- **"subrogacion"** alone is a civil-law term (substitution of a creditor);
  only the surrogacy phrases are listed.
- **"cambio de sexo"** is area 5 on its own and area 3 only with minors in
  the same text.
- **"redes sociales"** is area 6 only with minors in the text; five
  2025-2026 bills ban social media under 14 or 16.
- **"union civil"** (tier 2) pulls in migration-fraud bills (sham marriages
  and civil unions for residence). Triage should score them low; said here
  so it is not a surprise.
- **"violencia de genero"** (tier 2) is common and mostly about domestic
  violence. Kept at tier 2 for the gender-ideology framing it sometimes
  carries; Christopher may prefer to drop it.

### Watched by boletín (`config/watchlist-cl.yaml`)

Bills whose titles hide their subject, found in the probe: the euthanasia
matrix 7736-11 and the three bills merged into it (9644-11, 11745-11,
11577-11; passed by the Cámara in 2021, in the Senate since); four bills on
gender interventions for minors (17571-18, 17586-18, 17636-18, 17798-11);
the elective abortion bill 17564-11, the constitutional protection of the
unborn 17494-07 and the removal of the rape ground 17728-11; parental rights
17930-04; the religious-freedom amparo 17967-07.

## Phase plan

1. **Phase 1 (built): votes, bills, members.** Both chambers, positions,
   party at the vote, bills by boletín, weekly. Needs only the taxonomy
   decision to become useful.
2. **Phase 1b: the Spanish taxonomy.** Generate `config/taxonomy-es.yaml`
   from an approved `docs/keyword-taxonomy-es.md` (the German pattern:
   `tools/generate_taxonomy.py --lang es`), then dispatch Chile weekly with
   "reclassify". Shared with the other Spanish-speaking editions.
3. **Phase 2: the agenda and urgencies.** Senate sittings and their tabla,
   Cámara sessions (dates only today), and the executive's urgencies
   ("Suma", "Discusión inmediata"), which are the Chilean signal that a
   bill is about to move. Urgency history is already in the Senate record.
4. **Phase 3: triage, edition and 5CA.** A Chile judge (Spanish), the
   edition to Christopher's DM, and deputies' and senators' records from
   `cl_votes` and bill authorship (authors are in the Senate record).
5. **Phase 4: the regional councils (consejos regionales)**, then the BCN
   history if wanted.

## Files touched outside Chile's own

Kept minimal for the merge of 16 country branches:

- `src/db.py`: five table names added to `TABLES` and two lines in
  `init_db` calling `cl_store.ensure_schema` (9 lines).
- `tools/coverage.py`: "Chile weekly" in `PIPELINES`, three `FEEDS` rows
  (`cl_members`, `cl_bills`, `cl_divisions`), one `PIPELINE_FEEDS` entry,
  one `AWAITING_FIRST_RUN` entry.
- `.github/workflows/alert.yml`: one line, `"Chile weekly"`.

Chile's own files: `src/cl_store.py`, `tools/cl_rollcalls.py`,
`config/watchlist-cl.yaml`, `tests/test_cl_rollcalls.py`,
`tests/fixtures/cl/`, `jobs/cl-weekly.sh`,
`ops/launchd/net.citizengo.parlmonitor.cl-weekly.plist`,
`.github/workflows/cl-weekly.yml`, and this file.

## Waiting on Chris

1. **Approve (or edit) the Spanish terms above.** Nothing is generated until
   you do. Then `docs/keyword-taxonomy-es.md` and `config/taxonomy-es.yaml`,
   shared with Spain, Argentina, Mexico, Colombia and Peru.
2. **Accents, across all Spanish editions:** fold the text in each collector
   and write terms without accents (what Chile does now), or teach
   `src/filter.py` to fold accents for everyone (a shared change, which
   would also touch French and German matching).
3. **Merge to main** when you are happy: only then do the Thursday crons
   exist. Then on the Mini: copy the plist to `~/Library/LaunchAgents` and
   `launchctl bootstrap`, and optionally create `HC_CL_WEEKLY` (healthchecks)
   as for the other Mini jobs.
4. **Scope calls:** is area 11 (migration) watched but hidden for Chile, as
   in the US? Chile's 2025-2026 bills are heavy with migration (25
   titles). And is "violencia de genero" in or out?
5. **The Senate's party at the vote** is the party at collection. Acceptable
   for phase 1, or should senators' party history be sourced (the BCN has
   it) before any 5CA?

## Decisions of 10 October 2026 (applied at the countries merge)

Recorded in `docs/country-decisions-2026-10-10.md`. Shared: accents fold and non-ASCII letters are word characters in the filter (X3); member positions are stored for every vote (X15); the AI judge stays off (X16).

Applied on the `countries` branch:

- Term list approved (CL1; CL2 migration watched but hidden, as area 11 is everywhere) and merged into the shared `config/taxonomy-es.yaml` (`docs/keyword-taxonomy-es.md`), loaded for this country's code.

Later phases and items for Chris (not built at the merge):

- X6: source party history before relying on party at the vote.
- The Senate-vote backfill still reads bills on our ground only; X15 would widen it.
- Member profiles (handover item 3, built 10 October 2026, branch `parity-profiles`): `profiles/cl/` from the store each weekly run (`tools/member_profiles.py cl`, src/member_profiles.py): party, chamber, constituency, every recorded position on a vote on our ground as the edition classifies it, verbatim, with the basis of the party at the vote; no verdicts, no DM. Party history (X6): deputies from the Cámara's militancias (already stored); senators from the BCN's open data (`tools/cl_senate_parties.py`, one SPARQL query a week, `cl_party_spells` rows for S- members), so a Senate vote shows the party on the day where the BCN covers it.

## 5CA and stance sign-off (built 10 October 2026, branch `parity-5ca`)

Phase list: **done** (docs/5ca-notes.md, "The new country editions"). `config/cl_stance.yaml` holds 13 bill direction(s) (Claude's drafts from the watchlist) and 5 vote reading(s): 0 with proposed values, 0 procedural, 5 need reading, 0 confirmed. Guide: `docs/5ca-cl-readings.md`; confirm with `python3 tools/country_5ca.py --cc cl --sign-from-doc --by NAME`. Sheets (`data/5ca/cl-5ca-*.csv`) appear only once a reading is confirmed. Waiting on Chris: who signs for Chile (`config/stance_signers.yaml`).

Which to sign first (11 October 2026, src/shortlist5ca.py): `docs/5ca-cl-shortlist.md` ranks the 5 waiting readings (decisive votes on watched bills, close or split votes, a meaning line ready, campaigns and briefs, recent first; procedural, near-unanimous and amendment votes sink) with each one's exact sign-off command, rewritten every Sunday; the weekly stance digest leads with its top 5. Top on 11 October: `camara-88946` (2026-05-20, amendment-level (lower); tier 1; close-ish: 80-69). It confirms nothing.

Posting to Chris (11 October 2026, src/country5ca_post.py, branch `ukp3-5ca-post`): `python3 tools/country_5ca_post.py --cc cl [--area N] [--to canvas|dm|both] [--dry-run]` renders each chamber and area's 5CA from CONFIRMED readings only and sends it to Chris alone, as a canvas shared with his user id (never a channel) and/or a DM; a rerun rewrites the same canvas in place (`data/5ca/country-post-state.json`). The Sunday judge job refreshes the canvases whose confirmed readings changed (`--refresh`); with none confirmed it sends nothing.


## Debate packs (built 10 October 2026, branch `camp-debate-packs`)

A manual command, like the UK and German packs; no scheduled job:

    python3 tools/country_debate_pack.py --country cl --date YYYY-MM-DD --list
    python3 tools/country_debate_pack.py --country cl --date YYYY-MM-DD --item 7736-11 [--speakers "Name; Name"]
    python3 tools/country_debate_pack.py --country cl --date YYYY-MM-DD --find "<words of the title>"
    python3 tools/country_debate_pack.py --pack data/packs/cl-<date>-<slug> --onside

It writes `data/packs/cl-<date>-<slug>/`: `pack.md` and `checklist.md` in Spanish (the frame is
translated in `src/debatepack_i18n.py`; titles, names and positions stay the source's own words),
`members.csv`, `pack.json`, and an English `README.md`. It reads the store only (the item through
this country's edition classification, votes by ID), fetches nothing and calls no AI. Members: every member's recorded position on the bill's decisive votes (final, rejection) and on the latest watched or tier-1 votes on the same areas, the split by group, and the members who broke with their group's majority (arithmetic on the record, never a stance). Groups are as the member list gives them (X6), not party at the vote.
Agenda slot: not collected for this country yet; the pack says so. Likely speakers: no source here publishes a speakers' list ahead, so they are named by
hand with `--speakers` (matched to the member list) once known. Placements come only from
readings confirmed in `config/cl_stance.yaml`; none is confirmed yet, so every pack shows
"pendiente de firma" (awaiting sign-off) and places nobody. See docs/debate-pack-social.md, "New
countries".

## Same-day vote briefs (built 10 October 2026, branch `parity-vote-briefs`)

Handover item 1: a brief for each watched or tier-1 vote, naming the members who voted against their group's majority, one DM to Chris per run, de-duplicated in `data/vote-briefs/cl.json` (`src/country_vote_brief.py`, step in `jobs/cl-weekly.sh`). Briefed after each weekly collection. Nobody is named against their party until party history is sourced (X6). See docs/mac-mini.md, "Vote briefs for the new countries".

## Vote meanings (built 11 October 2026, branch `ukp-meanings`)

What a Yes and a No meant, in English, for every watched and tier-1 vote (src/vote_meanings.py): rules first, then the free session judge in the Sunday editions-session-judge job after the editions' scores, within the same ~100 items a week; stored per division in `vote_meanings`; a person overrides any line in `config/vote-meanings-cl.yaml`. Shown in the edition, vote briefs, profiles, debate packs and docs/5ca-cl-readings.md. On the store of 11 October 2026 there is no watched or tier-1 vote to attach a line to (the local copy of the store holds none for this country yet); lines appear with the first one.

## Vote page, vote tracker and bill timelines (11 October 2026, branch `ukp-vote-pages`)

- `partner_site/cl-votes.html` (UK feature parity, `tools/make_country_votes.py`, src/country_votes.py), a step of `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only; Monday's deploy ships it, behind the partner passphrase): the votes on our ground as the edition classifies them, latest 300 listed, each with the store's tally and result in the chamber's words, the split by party or group, who voted against their group's majority (recorded positions with the party at the vote only; the non-attached never counted, #80) and every member's position verbatim, with a member search. Party: deputies on the day from the militancias, senators from the BCN where it covers the vote (X6), otherwise as listed.
- Records only: no vote is labelled for or against our side until its reading in `config/cl_stance.yaml` is CONFIRMED; until then the page says "awaiting sign-off" and carries no direction.
- Listed in the multi-country tracker (`partner_site/votes-countries.html`); watched bills in `partner_site/bill-timelines.html` with introduction and the latest stage with its date, as the store keeps them, agenda slots (`country_agenda`) and recorded votes.

Member intelligence: **not built** (11 October 2026, branch `ukp-member-intel`). The Cámara's committee service (`WSComision.asmx/retornarComisionesVigentes`) lists two committees with their 2022-26 members, stale since the legislature that began in March 2026; worth a recheck. The Senate's committees were not probed.

Attendance: **built** (11 October 2026, branch `ukp2-attendance`) (`tools/country_attendance.py cl`, a step of `jobs/cl-weekly.sh`): every plenary session's roll (`WSSala.asmx/retornarSesionAsistencia`, "Asiste" / "No Asiste" with the justification verbatim: licencia médica, impedimento grave, desafuero, misión oficial), 98 sessions and 15,186 marks in 2026, one request per new session. Committees: the same stale `WSComision` service as member intelligence, two committees (Salud, Ética) and sessions only to 3 March 2026. No referral link. The Senate is not read.

## Petitions and consultations, as built (11 October 2026, branch `ukp-petitions-consult`)

- **Not built.** congresovirtual.cl (the chambers' consultations) answers 403 to robots.txt and its home page; government consultations are spread over ministry sites with no central list.

Length of service: **built** 11 October 2026 (`tools/member_service.py cl`, branch `ukp2-service`): deputies' periods from the Cámara's militancias already in the store (dated party spells for each deputy's time in the chamber), joined end to end; no fetch. Senators: not read (the BCN's spells are party history, not seats). See docs/country-parity-handover.md, section 3c.

## Daily sweep of new items (built 11 October 2026, branch `gaps-day-sweep`)

Phase list: **done**. A same-day alert for new items on our ground, a step of the daily vote-briefs job (`jobs/vote-briefs-daily.sh`, one DM to Chris), read through the Latam alerts' own reader and rule (`src/latam.py`, `tools/latam_alerts.py`: watched, or tier 1 with the minimum evidence) and de-duplicated against `data/latam-alerts/cl.json` both ways, so nothing is sent twice with the alert step after the weekly collection (`src/country_day_sweep.py`, `src/day_sweep_sources.py`). Read every daily run: the Senate's tramitación since the window (both chambers' new bills, the Senate's votes). Cámara votes stay weekly. See docs/mac-mini.md, "Daily sweep of new items for the new countries", and `docs/day-sweep-samples/`.

## Government consultations and publications (gov_docs, 16 October 2026)

Reader: `src/gov_doc_sources/cl.py` (TAXONOMIES taxonomy-es for Chile), tests `tests/test_gov_docs_cl.py`, fixtures `tests/fixtures/gov_docs/cl/`. No key needed.

**Source used: the Diario Oficial's Normas Generales summary** (www.diariooficial.interior.gob.cl, HTML). `/edicionelectronica/index.php` (no query) is today's edition: the Normas Generales under PODER LEGISLATIVO / PODER EJECUTIVO / other headings, by ministry and service, one row per norm with its official summary line ("Resolución exenta número 668, de 2026.- Determina ...") and its PDF (CVE number). `index.php?date=DD-MM-YYYY&edition=N` is an earlier edition; a wrong date for a number answers an empty page, and asking by date alone redirects to `select_edition.php`, which robots.txt disallows (the guard refuses the hop). So the reader walks back from today's number, trying each earlier number against the preceding four dates and then the same date (no edition on Sundays and holidays). Each run reads 14 days. The PDFs are not read. doc_type: "Ley núm." and "Decreto con fuerza de ley" are `law`; a norm putting something to public or citizen consultation ("Somete a consulta pública", "consulta ciudadana") `regulation_draft` (period in the PDF: no closing date); every other row `regulation`.

**robots.txt** (www.diariooficial.interior.gob.cl): `User-agent: *` / `Disallow: /publicaciones/`, `/edicionelectronica/`, `/media/`, then `Allow: /publicaciones/*/*/*/*/01/` and `Allow: /edicionelectronica/index.php`; and `User-agent: node-XMLHttpRequest` / `Disallow: /`. Only index.php is read.

**Routes not used**: ministries' consultas ciudadanas (one page per ministry, no national listing found).

**Measured, live run 16 October 2026** (scratch store): 12 editions back to 2 October (16 pages asked, about 90 s: the host is slow), 165 norms listed, 0 on our ground; 3 laws and one consultation among them.

**Examples (listed, not on our ground)**: "Resolución exenta número 545, de 2026.- Dispone efectuar consulta ciudadana en el marco de la elaboración de..." (regulation_draft, Ministerio de las Culturas, las Artes y el Patrimonio, 15 October); "Resolución exenta número 668, de 2026.- Determina tasas de interés de referencia..." (regulation, Ministerio de Hacienda, 16 October).

## Resolutions and agreements: what the vote is ON (20 October 2026, branch `amendtext-latam`)

The Cámara's open data records a vote on a resolution as "Proyecto de Resolución
N° 72" and nothing else. On store sha 6875186d5594 that covers 544 such votes and
56 "Proyecto de Acuerdo" votes, none of them with an area. The text is published
on www.camara.cl, which answers us with a Cloudflare 403. That is never worked
around, and Chris is asking the Cámara for access. opendata.camara.cl offers no
resolutions operation: WSLegislativo, WSSala, WSComun, WSDiputado and WSComision
were probed, and guessed service names answer an error page.

**The legitimate alternative route: the BCN's session diaries.** The
Biblioteca del Congreso Nacional publishes every Cámara session diary as linked
data at datos.bcn.cl/sparql, a documented machine API. datos.bcn.cl's
robots.txt allows us everything with a Crawl-delay of 10 s, and that delay is
kept. Each diary is cut into Akoma Ntoso sections:
- each resolution or agreement has its own section, titled with what it asks and
  the Cámara's number, e.g. "... (SOLICITUD DE RESOLUCIÓN N° 22)";
- the Prosecretario reads the title in full, a passage that states what the
  Cámara resolves or asks;
- the debate's speeches follow the reading.

`src/amendtext_cl.py` reads all of this in one SPARQL query per sitting day, a
step of `jobs/cl-weekly.sh` (the GitHub backup runs the same script).

**The link** uses the vote's sitting date plus its kind and number. Exactly one
top-level section that day must match. An item put without debate has no section
of its own, so its one reading by number that day is used instead. Since 2026 the
Cámara calls these items "solicitudes"; its open data still says "Proyecto de".

**The BCN lags weeks behind.** The latest Cámara diary was of 21 July 2026, so a
vote after the BCN's latest diary waits quietly and is never a gap.

**The purpose** is the reading, from the ask onwards ("en virtud de la cual ...",
"solicita ..."), with the authors' names skipped. When no reading is found, the
diary's own heading for the item is used. The speeches are body and only ever
reach review.

**Mask:** the name of the Comisión de Gobierno Interior, Nacionalidad, Ciudadanía
y Regionalización is taken out, because its "Nacionalidad" is not about
nationality (resolution 1.424).

**Measured live on 20 October 2026 (scratch store sha 6875186d5594):**

| Outcome | Votes |
|---|---|
| Read | 476 |
| Gaps | 54: 46 with no section or reading of that number on that day, 8 on days with no Cámara diary at the BCN |
| Not yet published by the BCN (after 21 July 2026) | 70 |
| Matched in the text | 79 |
| Passed the gate, each gaining an area the vote lacked | 4 |

The four newly flagged votes:
- N° 1.167 (24 July 2024): backs "libertad de expresión" against the censorship
  of Isabel Allende's books in the US. Area 7.
- N° 1.363 (4 March 2025): asks for urgency on the bill amending Ley 19.638 on
  churches and religious organisations. Area 8.
- N° 1.571 (3 December 2025): asks for an auditorium for religious bands "como
  expresión del derecho a la libertad de culto". Area 8.
- N° 1.328 (17 December 2024): asks to close the northern border over
  "migración irregular". Area 11, hidden.

75 more matches are review only, mostly terms that appear in the speeches.

The full backlog takes about 30 minutes at 10 s a request; the weekly step
reads what 300 s allow. `jobs/amendtext-backfill.sh` with `AMENDTEXT_CC=cl`
clears it in one run.

## Resolutions from the Cámara's Open Data (23 October 2026)

(23 October 2026: RIS-IT Support / Cámara Unidad de Informática replies.) The Cámara's
Unidad de Informática (reply from ofciudad@congreso.cl, 23 October 2026)
answered Chris's request of 20 October: the website is not for automated
use; use the Open Data instead. **www.camara.cl is therefore an owner scope
that admits nothing** (`src/robots_guard.OWNER_SCOPES`): no collector may ask
it, by any path, on any redirect hop. Its addresses stay in the store as
links for people.

The Open Data has a resolutions service after all (`WSProyectosResolucion.asmx`,
not among the services probed on 19 October):

- `retornarProyectosResolucionXAnno?prmAnno=YYYY`: every resolution entered
  that year, with `Id`, `Numero`, `FechaIngreso`, `Estado` (En trámite,
  Aprobado, Rechazado, Retirado, Inadmisible), `Materia` and `Periodo` (Id and
  Nombre). 309 in 2026 on 23 October (numbers 1 to about 200 of 2026-2030 and
  up to 1.691 of 2022-2026).
- `retornarProyectoResolucion?prmProyectoResolucionId=N`: one resolution, adding
  `Autores` (each deputy's Cámara Id, the key of `cl_members` as 'D-<Id>', and
  their order) and `RespuestasRecibidas` (the oficios answered).

**Numbers are unique per legislative period** (the Cámara's periods run from
11 March: 2022-2026, 2026-2030), so `cl_resolutions` (src/cl_store.py) keys
each '<period>:<number>' and a vote finds its resolution by the period of its
own date (`cl_store.period_for`, `resolution_key`).

**The reader** (`tools/cl_resolutions.py`, a step of jobs/cl-weekly.sh after
the collector): this year's and last year's lists (two requests), plus up to
two older years that stored votes still need (a resolution is listed by the
year it was entered, often the year before its vote), every
resolution stored with its areas from taxonomy-es (cl) on the materia;
then the details of those the stored votes name (newest vote first), then
the newest, at most 40 a run within 180 s; a detail is read again when the
status changes. 2 s between requests (the client's throttle and the host's).
`--year` reads an older year.

**For the judge** (`src/vote_context.py`): a Cámara vote on "Proyecto de
Resolución N° 76" now carries the resolution's materia (a core line, so an
UNCLEAR answer is offered again under the re-offer rule), its status and its
authors as the mover. The BCN's diary reading (`src/amendtext_cl.py`) stays
as the amendment text; it lags weeks behind, the Open Data does not.

**Dry run, 23 October 2026** (store sha 170caa6b833e, read-only; 4 live
requests in all, of the 20 allowed: the 2026, 2025 and 2024 lists and
resolution 8875): Chile had 98 UNCLEAR vote verdicts. Only **1** is a vote on a
numbered resolution (camara-52745, N° 1.363 of 2022-2026, 4 March 2025:
"Solicita a S. E. el Presidente de la República hacer presente la urgencia en
la discusión del proyecto de ley que modifica ..." the Ley 19.638 on
churches); it now gains the materia as a core line and is re-offered. The
other 97 are bill votes ("Boletín N° ...", 94; a comisión investigadora, an
"Otros" line, one Senate bill line), which this source does not touch. Of all
547 stored Cámara resolution votes, the 2024 to 2026 lists find 520 (all of
2025 and 2026; 136 of 163 in 2024, the rest entered in 2023). 499 resolutions
listed, 22 with areas on the materia.


## Speeches from the session diaries (13 December 2026, branch `cl-speeches`)

`tools/cl_chamber.py` (shared chamber layer, tables `cl_speeches`, `cl_record_reads`) reads both chambers' Diarios de Sesión from the Congress library's open data (`datos.bcn.cl`): its SPARQL endpoint lists them by date, and each has an Akoma Ntoso XML file. 1990 to 5 August 2026, some 230 a year. Weekly, up to 15 new diaries; the years before by the history-backfill plan `cl speeches`, one period a year, newest first.

The reading of 21 October left this source because its 2026 files mark up no speeches and lag eleven weeks. The markup is not needed: in every year tried (2008, 2015, 2021, 2026) a contribution opens with "El señor X.-" on its own paragraph, under a section heading that names the debate and usually the boletín. The lag stands, so these are for the record and the member profiles, not for alerts.

- **Who spoke** is joined to a member who voted in that chamber within three months of the sitting, when exactly one fits (surname, given name where printed, then "El señor" / "La señora"). Otherwise the diary's name stands with no party. No votes are held before January 2010 (Cámara) or May 2007 (Senate), so earlier speakers are never joined.
- **Not stored:** the Presidency, the secretaries, and the documents printed after the sitting.
- A few diaries are listed with no text file yet; they are counted in the log and tried again.
- Some files the library cannot serve (HTTP 500; 17 of 2024 to 2026 on 15 December 2026, 16 of them the Cámara's). The same XML sits section by section in its SPARQL database (`bcn:descripcionXML`), so the diary is put together from there (`from_sections`), in the order of the paragraphs' running numbers, when the pieces hold 70% of them or more. Tried: 249 of a good Cámara sitting's 249 turns; 97 to 99.9% of the paragraphs of three broken ones.
- www.camara.cl still refuses us and is not touched.

## Written requests (oficios de fiscalización): blocked (23 October 2026, branch `tier2-pq-secleg`)

The Cámara's oficios de fiscalización and their answers are on www.camara.cl, which answers us with a Cloudflare challenge (403 to the pages; its robots.txt is Cloudflare's managed file); opendata.camara.cl offers no oficios service. Not worked round; Chris's access request to the Cámara covers it. See docs/country-parity-handover.md, "Source the data where we are short".

## Past deputies' names and parties (13 December 2026, branch `cl-names`)

64 of the 463 deputies with stored votes stood under another deputy's name: D-972, Gabriel Boric, as "Ximena Vidal Lázaro", who is D-916. They were stored in mid-November from vote details that then gave those names; the same details give the right ones now. The votes themselves are right: 16,214 positions in 130 votes of 2010 to 2026, read again, match the store exactly.

`tools/cl_rollcalls.py` now reads `WSDiputado.asmx/retornarDiputados` (every deputy since 1990, with dated parties, one request of 600 KB) each week and replaces a name only when it is another person's. The same list gives the party held on the day: on a copy of the store it put a party on 1,783,892 Cámara positions that had none, taking the share with a party from 31% to 99%. The stored votes are filled once by the history plan `cl members`; no position is changed.

Left as they are: 155 rows of deputies under ids 1487 to 1641 (stored 19 November 2026, no votes), which repeat members held under their own ids.
