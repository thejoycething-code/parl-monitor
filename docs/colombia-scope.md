# Colombia: scoping the Congress monitor

Probed live on 9 October 2026, from the laptop, through `src/http.py` (the
CitizenGO User-Agent, one request a second per host). Every number below was
measured, not estimated. Raw responses are archived under
`data/raw/2026-10-09/` (`co_*`, `co-rollcalls_*`; the probe-only ones are
`co_probe_*`). Congress first, both chambers; the Constitutional Court is
scoped as a channel; departmental assemblies are later.

## Decisions (Chris, 9 October 2026)

- **Own edition**, delivered to Chris alone (Slack DM), like the US.
- **Shared taxonomy concept, Spanish terms proposed here.** No existing
  taxonomy file is edited. `config/taxonomy-es.yaml` is generated only after
  Chris approves the list below. Spain, Argentina, Mexico, Chile and Peru are
  being scoped in parallel in Spanish, so Colombia-specific terms are marked.
- **National Congress first** (Cámara de Representantes and Senado). The
  Constitutional Court is a major channel. Departmental assemblies later.
- **Mac Mini first, GitHub Actions as backup.** No new paid services. Never
  post publicly anywhere.

## The two findings that shape everything

**1. The English taxonomy is blind to Colombia.** `config/taxonomy.yaml`,
unchanged, over every bill of the last five legislaturas (2022-2023 to
2026-2027):

| Corpus | Bills | English: any area | English: useful |
|---|---|---|---|
| Cámara open data (title + nickname + objeto) | 2,405 | 2 | 0 |
| Senate register (titles) | 1,919 | 0 | 0 |
| Cámara register, 2026-2027 | 402 | 0 | 0 |

The two hits are "Agenda 2030" in two sustainability bills. As in Germany:
nothing else matters until there is a Spanish term list.

**2. There are no structured roll calls for the current Congress.** Neither
chamber publishes per-member votes of the 2026-2030 Congress in any
machine-readable form. The only public record is the plenary *acta* in the
Gaceta del Congreso, published months later, and there the electronic vote
register is printed **as an image**. Details under "Votes" below. A 5CA for
Colombia cannot be built on votes today; it can be built on authorship
(every bill names its authors) and, for the Cámara, plenary attendance.

## Phase 1: built, 9 October 2026

`tools/co_rollcalls.py` into `co_bills`, `co_members`, `co_attendance`,
`co_divisions` and `co_votes` (schema in `src/co_store.py`, declared in
`db.TABLES`). Live run into a scratch database, not the store:

| | Read | On our ground (watchlist-co only) |
|---|---|---|
| Cámara bills, 2025-2026 and 2026-2027 | 981 | 7 |
| Senate bills and actos legislativos, same | 702 | 3 |
| Cámara representatives (attendance roster) | 181 | |
| Cámara plenary sittings with attendance | 9 (1,629 marks) | |
| Senate roll calls, 2017-2024 (the published file) | 241 divisions | 0 |
| Senate positions | 16,587 | |

28 requests, about 40 seconds, no gaps. Exit 3 when a source fails (stored
what it could, gap recorded), as the other collectors do.

- **Keys are chamber numbers, never titles:** `camara/2026/426`,
  `senado/2026/289`. The Cámara register holds two bills called "TARIFA
  ESPECIAL PARA ENTIDADES RELIGIOSAS" (058/2026C withdrawn, 361/2026C live).
  A bill that crosses chambers has a number in each; `other_key` links them.
- **The Senate numbers actos legislativos in a series of its own.** In
  2026-2027 its proyecto de ley 01/26 and its acto legislativo 01/26 are
  different bills, so a Senate acto is keyed `senado/2026/AL1`. The Cámara
  numbers both kinds in one series (402 numbers, 402 bills), so no prefix.
- **Two legislaturas are read, not one.** A proyecto may be considered in at
  most two legislaturas (Constitution, art. 162), so the live set is the
  current one and the one before.
- **Areas are empty until taxonomy-es exists**, except what
  `config/watchlist-co.yaml` gives by key (ten bills, all found by reading
  every 2026-2027 title in both registers). The classifier already folds
  accents on both sides and switches on by itself when the file appears;
  `--reclassify` (or the workflow's reclassify input) applies it to the store.
- **Scheduled** as `co-weekly` (Thursday; details under "The weekly
  schedule"). It runs only once merged to main.

## What Colombia publishes

### Cámara: bill register, works today, open, no key

- `POST www.camara.gov.co/wp-admin/admin-ajax.php`,
  `action=get_proyectos_ley_page`, with the nonce printed in the
  `/proyectos-de-ley/` page (`PL_NONCE`). The nonce is the same for every
  anonymous visitor and is read fresh each run. JSON: number in each chamber,
  title, nickname ("LEY LOS PADRES EDUCAN"), type, status, origin,
  committee, authors, legislatura, page slug.
- **6,708 bills** all time; **402** in 2026-2027 (newest 426/2026C, filed
  1 October 2026, listed on the 9th); 579 in 2025-2026.
- `per_page` is capped at **100** (asked for 500, got 100).
- The page per bill (`camara.gov.co/<slug>/`) adds the *objeto* and filing
  dates as HTML. Not needed: the open data below carries the objeto.
- An XLSX download exists (`download_proyectos_ley_xlsx`); not used.
- `robots.txt` disallows only `/wp-admin/` but **explicitly allows
  `admin-ajax.php`**.

### Cámara: open data on datos.gov.co, works today, open, no key

Socrata (`www.datos.gov.co/resource/<id>.json`, SoQL filters):

- **`kcxp-nxum` Proyectos de Ley** (attribution: Cámara): 6,606 rows,
  refreshed 17 September 2026. Adds `objeto_del_proyecto`, which the
  register lacks. **Lags the site by about three weeks**: 302 rows for
  2026-2027 against the site's 402. The collector lists from the site and
  merges the objeto in (881 of 981 bills got one).
- **`48i3-vuny` Asistencia plenarias** (Cámara): 181 representatives, one
  column per sitting, nine sittings 20 July to 25 August 2026, refreshed
  18 September. Party and department per member. Two joint sittings on
  20 July have separate columns (`..._cp_20_07_2026` and `..._1`).
- `7w3p-s9ve` (UTL staff, refreshed 18 September) and `5pt5-nxdp`
  (representatives 2024-2025, stale) exist; not used.
- **Rate limits:** without an app token Socrata throttles by IP from a
  shared pool; a free app token raises it but needs an account. Not needed
  at this volume (four requests a week).

### Senate: bill register, works today, open, no key

- `POST leyes.senado.gov.co/api/search_pdly.php` (proyectos de ley) and
  `search_pal.php` (actos legislativos), form field `legislatura=2026-2027`.
  JSON: id, Senate and Cámara numbers, title, authors, committee, status.
  No summary. `get_detalle_pdly.php?id=` returns an HTML fragment with dates,
  ponentes and publication links.
- 2026-2027: **289** proyectos (newest 289/26, filed 6 October 2026) and
  **20** actos legislativos. 2025-2026: 380 and 14. Earlier legislaturas
  back to 2013-2014 are selectable.
- **Quirk:** the server dropped the connection on one of eleven POSTs on
  9 October; the collector tries each POST four times.
- **Quirk:** titles are in capitals and often without accents ("GENERO",
  "PROTECCION"); matching must fold accents.
- `feim-cysj` on datos.gov.co (Senate bills) is stale (December 2023).

### Votes: the gap

What exists, measured:

| Source | Coverage | Per member? | Current? |
|---|---|---|---|
| datos.gov.co `ucmr-52df` (Senate plenary) | 16,733 rows, 14 Feb 2017 to **25 Sep 2024**, 111 sitting days, 233 questions | yes: Sí 16,096, No 637, nothing else | **no**, refreshed 29 Oct 2024 |
| Congreso Visible `getVotaciones` | 4,846 votes, 2006 to **14 Dec 2022**; 18 since 2018 | **no**: `votacion_congresista` is empty on all 4,846 | no |
| Gaceta del Congreso, plenary *actas* | every recorded vote | yes, but **as an image** | months late |
| Cámara or Senate website | nothing found | | |

- **The Senate file is stored** (241 divisions, 16,587 positions, every
  senator of 2017-2024 by name) because it is the only per-member record
  there is, it costs one request, and reading it weekly is how we notice if
  the Senate resumes publishing. Its quirks: no abstentions or absences;
  146 rows repeat a senator on the same question and day (folded to one
  position); members are names only, no IDs. 233 of 241 questions name a
  bill (`senado/2016/2`, `senado/2017/AL2`); 0 are on our ground under
  the watchlist, as expected for 2017-2024 bills.
- **The Gaceta:** the Cámara's plenary of **20 May 2026** (Acta 316) was
  published in **Gaceta 1200 on 4 September 2026**, 107 days later. Its
  "PUBLICACIÓN REGISTRO DE VOTACIÓN" pages are embedded pictures; only
  members who voted by hand appear as text ("Por el SÍ han votado
  manualmente: ..."). Reading it would need OCR of a screenshot table,
  months after the vote. Not proposed for now.
- **"Mi Senado"**, the Senate's app, shows live attendance and votes during
  a plenary. No public API is documented; not probed (it would mean
  reverse-engineering an app).

### Gaceta del Congreso: reachable, keyless, awkward

- `svrpubindc.imprenta.gov.co/senado/index.xhtml` (Imprenta Nacional): a
  JSF/PrimeFaces table of **31,765** gacetas, newest **1508 of 8 October
  2026**. Number, chamber, date; the "Documento" column is empty, so the
  index does not say what a gaceta contains.
- A PDF comes only from a form postback with the page's `ViewState` and a
  session cookie (no stable link). Measured: 0.3 MB to 32 MB each; one of
  the ten newest (1475) is a 20 MB scan with no text layer. Text extracts
  cleanly from the rest, but some editions carry a second, stale text layer
  (Gaceta 1508's first page also reads as a 2016 issue).
- Filtering by number works through the table's AJAX filter.
- This is the source for ponencias, approved texts and actas. A phase 2
  "document layer" (body matching, as `src/eudoc.py` does) would read the
  gacetas that Congreso Visible or the Senate detail page links to a watched
  bill, rather than the whole stream.

### Congreso Visible (Universidad de los Andes): open API, use with care

- `apicongresovisible.uniandes.edu.co/apicliente/` (Laravel, keyless,
  JSON), found in the site's JavaScript. `proyectoley?cuatrienio=10&...`
  lists bills with *sinopsis*, themes, authors as member records, and
  `proyecto_ley_estado` (every step with its Gaceta number and a PDF link
  on their own server).
- 15,549 bills; 3,018 in 2022-2026; **691 in 2026-2030, the newest filed
  8 September 2026**: about a month behind the chambers.
- **Heavy:** about 130 KB per bill (each author's full biography is
  embedded): 500 bills were 65 MB and took 45 s.
- **The API runs in debug mode**: a malformed query returns the full
  Laravel stack trace and the SQL. The member listing returned 0 rows with
  the filter values the site uses and an SQL error with empty values. We did
  not probe further. Chris may want to tell Uniandes; either way it is not a
  source to build on until it is maintained.
- Useful later for its themes (a recall check for taxonomy-es, as the CRS
  subjects were for the US) and its Gaceta links per bill.

### Agenda (orden del día): reachable, HTML

- Cámara: `camara.gov.co/agenda-consolidada/` (754 KB, WordPress) and
  `/secretaria-general/orden-del-dia-secretaria-general/`.
- Senate: `secretariasenado.gov.co/index.php/orden-del-dia-senado`
  (100 KB, Joomla). Both answered; neither was parsed. Phase 2.

### Members

No source shared by both chambers carries a stable member ID. The Cámara
roster comes from the attendance file (181 names with party and
department); senators come from the 2017-2024 roll-call file (by name).
Congreso Visible has member IDs on every bill author, which is the best
crosswalk once its API is trustworthy. `sjwx-dr6n` (senators) is 2018-2022.

### The Constitutional Court: the channel that moves our issues

Abortion (C-355 of 2006, **C-055 of 2022**: decriminalised to 24 weeks),
euthanasia (C-239 of 1997, T-970 of 2014, C-233 of 2021, C-164 of 2022:
assisted suicide), surrogacy (T-968 of 2009, T-127 of 2024) and gender
identity (T-099 of 2015, T-033 of 2022) were all decided by the Court, which
then **exhorts Congress to legislate**.

- **datos.gov.co `fbtr-7k2r`** (attribution: Corte Constitucional): every
  judgment containing an exhortation to Congress. **203 rows, newest
  SU-313/26 of 23 September 2026**, each with the order's text and a link
  to the judgment. With the proposed Spanish terms, **37 of 203 are on our
  ground**: C-055/22, SU-096/18 (IVE), eleven euthanasia judgments
  reiterating the call to regulate *muerte digna* (the latest T-438/25),
  T-127/24 and T-232/24 (surrogacy), T-033/22 and its reiterations to 2025
  (non-binary identity), T-241/26 (free expression and social media).
- Judgments are open HTML at `corteconstitucional.gov.co/relatoria/<year>/`
  (C-055-22.htm is 4.8 MB); `robots.txt` allows `/relatoria/` and
  `/comunicados/`. One fetch timed out at 45 s, the retry took 3 s.
- **Proposed for phase 2:** the exhortations file weekly (one request), and
  the Court's press releases (*comunicados*) for new rulings.

## How much touches CitizenGO's ground (proposed Spanish terms)

The proposed list below, run over the same corpora (accents folded, area 11
left out):

| Corpus | Bills | On our ground | Share |
|---|---|---|---|
| Cámara open data, 2022-2027 (title + objeto) | 2,405 | 115 | 4.8% |
| Senate register, 2022-2027 (titles only) | 1,919 | 61 | 3.2% |
| **Both registers, 2026-2027** | **711** | **23 (12 with a tier-1 term)** | 3.2% |
| Court exhortations to Congress | 203 | 37 | 18% |

The 23 bills of 2026-2027 include, besides the ten in the watchlist: the
social-media bills for minors (Niños sin redes, 184/26, 180/26, 054/26),
commercial sexual exploitation of children (163/26), and noise from tier-2
terms (*divorcio*, *unión marital de hecho* in a gender-violence bill,
*redes sociales* in an AI-in-schools bill). Triage is what separates them.

**What the titles do not say.** No bill in four legislaturas has *aborto* in
its title or objeto, in either chamber. The pro-life bills of 2026-2027
speak of *vida desde la fecundación* and *vida en gestación* (114/2026C,
053/2026C); the euthanasia bills of *muerte digna* and *muerte médicamente
asistida*. 120 of the 202 terms measured matched nothing in any bill title
or objeto of four years (107 matched nothing in the Court's file either);
most will matter in body text (Gaceta, Court). The Court's file alone hit
13 terms the bills never use (IVE, *morir dignamente*, *componente sexo*,
*parejas del mismo sexo*). C-164 was added to the list after the
measurement.

### Proposed term list (for approval; not yet a file)

`[CO]` marks a Colombia-specific term (a ruling, statute, institution or
local usage); unmarked terms are general Spanish and could be shared with
the Spain, Argentina, Mexico, Chile and Peru editions. `*` is a stem
wildcard. All matching folds accents on both sides. Acronyms in capitals
match case-sensitively. Global exclusions proposed: *vida, familia, género,
mujer, niños, salud, educación, libertad* (never terms on their own).

**1. Abortion.** Tier 1: aborto\*, interrupción voluntaria del embarazo,
interrupción del embarazo, IVE, C-055 `[CO]`, C-355 `[CO]`, no nacido\*, por
nacer, nasciturus, vida desde la concepción, desde la concepción, desde la
fecundación, vida en gestación, vida humana desde, provida, pro vida,
misoprostol, mifepristona, feticidio, causales de aborto `[CO]`, escucha su
latido `[CO]`, latido fetal, latido del corazón fetal. Tier 2: salud sexual
y reproductiva, derechos sexuales y reproductivos, derechos reproductivos,
embarazo no deseado, embarazo adolescente, anticoncep\* (contraception is a
life issue, as decided for the US), gestante\*, mujer gestante, maternidad,
muerte fetal, duelo gestacional, duelo perinatal.

**2. Assisted dying.** Tier 1: eutanasia\*, muerte digna, morir dignamente,
muerte médicamente asistida `[CO]`, suicidio asistido, suicidio médicamente
asistido, T-970 `[CO]`, C-239 `[CO]`, C-233 `[CO]`, C-164 `[CO]`. Tier 2:
cuidados paliativos, voluntad anticipada, documento de voluntad anticipada,
adecuación del esfuerzo terapéutico, enfermo terminal, enfermedad terminal.

**3. Gender medicine and children.** Tier 1: bloqueador\* de la pubertad,
bloqueador\* puberal\*, bloqueo puberal, tránsito de género, transición de
género, reasignación de sexo, afirmación de género, hormonización, menores
trans, niñez trans, infancias trans, niños trans, disforia de género.
Tier 2: cambio de sexo, terapia hormonal, cirugía de reasignación.

**4. Conversion practices.** Tier 1: terapia\* de conversión, terapias de
conversión, ECOSIEG, esfuerzos de cambio de orientación sexual, esfuerzos
para corregir, Inconvertibles `[CO]`, Nada que curar `[CO]` (both names
used for Colombian bills; to verify). Tier 2: cura gay, terapias
reparativas.

**5. Sex-based rights.** Tier 1: identidad de género, ideología de género,
enfoque de género, personas trans, transgénero\*, no binari\*, LGBTI\*,
LGBTIQ\*, LGTBI\*, ley integral trans `[CO]`, componente sexo `[CO]` (the
civil-registry field), marcador de sexo, mujer\* trans. Tier 2: perspectiva
de género, orientación sexual, diversidad sexual, orientaciones sexuales,
expresión de género, sexo biológico, deporte femenino, categoría femenina.
*Enfoque de género* is in tier 1 at Chris's suggestion; measured, it is
frequent (6 Cámara bills) and often incidental, so it may belong in tier 2.

**6. Parental rights and education.** Tier 1: educación sexual, educación
sexual integral, derecho preferente de los padres, derechos de los padres,
derechos parentales, los padres educan `[CO]`, manuales de convivencia
`[CO]`, manual de convivencia `[CO]`, cartillas `[CO]` (the 2016 schools
guidance dispute), educación en casa, homeschooling. Tier 2: patria
potestad, padres de familia, consentimiento de los padres, convivencia
escolar, Ley 1620 `[CO]` (school coexistence), objeción de conciencia
educativa.

**7. Free speech and online safety.** Tier 1: libertad de expresión,
discurso\* de odio, pornografía\*, material de abuso sexual infantil,
explotación sexual en línea, verificación de edad, libertad de prensa.
Tier 2: entornos digitales, plataformas digitales, noticias falsas,
desinformación, censura, ciberacoso, grooming, redes sociales, difamación,
injuria y calumnia.

**8. Freedom of religion and conscience.** Tier 1: libertad religiosa,
libertad de cultos, libertad de conciencia, objeción de conciencia,
entidades religiosas, confesiones religiosas, Ley 133 de 1994 `[CO]`,
persecución religiosa, Concordato `[CO]`, sector religioso `[CO]`, hecho
religioso. Tier 2: iglesia\*, culto\*, capellan\*, comunidades de fe,
organizaciones basadas en la fe.

**9. Marriage and family.** Tier 1: matrimonio igualitario, matrimonio
entre personas del mismo sexo, parejas del mismo sexo, matrimonio infantil,
matrimonio de menores, uniones tempranas, Son niñas, no esposas `[CO]`,
adopción por parejas del mismo sexo, núcleo fundamental de la sociedad
`[CO]` (art. 42 of the Constitution). Tier 2: unión marital de hecho
`[CO]`, divorcio, custodia, familia diversa, familias diversas, poliamor.

**10. Surrogacy and embryology.** Tier 1: gestación subrogada, maternidad
subrogada, alquiler de vientre\*, vientre\* de alquiler, gestación por
sustitución, subrogación uterina, T-968 `[CO]`, T-127 `[CO]`. Tier 2:
reproducción asistida, fecundación in vitro, embrion\*, células madre,
clonación, edición genética.

**11. Migration** (collated, never campaigned). Tier 1: migrante\*,
refugiad\*, Estatuto Temporal de Protección `[CO]`, apatrid\*. Tier 2:
migratori\*, venezolan\* `[CO]`.

**12. Prostitution and trafficking.** Tier 1: trata de personas,
explotación sexual, prostitución, trabajo sexual, proxenetismo, ESCNNA
`[CO]`, turismo sexual, matrimonio servil. Tier 2: matrimonio forzado,
abolicionis\*, edad de consentimiento, consentimiento sexual.

**13. Organ donation.** Tier 1: donación de órganos, trasplante\* de
órganos, donante\* de órganos, Ley 1805 `[CO]` (presumed consent, 2016),
presunción legal de donación `[CO]`, tráfico de órganos. Tier 2: donación
de tejidos, trasplante\*.

Noise found and already removed from the draft: *Semana Santa* (8 Senate
and 9 Cámara bills, all heritage declarations) and *Ley 115 de 1994* (the
general education law, cited by most school bills).

**Shared-code note for the taxonomy-es file.** `src/filter.py` matches
accents literally. The Colombian collector folds accents itself (on the
text and on each term) so no shared file changed; the other Spanish
editions will need the same, and it may be worth doing once in
`src/filter.py` when the branches meet.

## Proposed phasing

1. **Phase 1 (built, keyless):** both chambers' bill registers, Cámara
   attendance, the Senate's 2017-2024 roll calls; watchlist-co by key.
2. **Phase 1b (needs only Chris's yes):** generate `config/taxonomy-es.yaml`
   from the approved list (through a `docs/keyword-taxonomy-es.md` master
   and `tools/generate_taxonomy.py --lang es`, as for German), then
   `--reclassify`. Recall check against Congreso Visible's themes.
3. **Phase 2 (keyless):** the Court's exhortations file and press releases;
   the two chambers' agendas; Senate detail pages for bills on our ground
   (ponentes, dates, Gaceta numbers).
4. **Phase 3:** a document layer: the Gacetas (ponencias, approved texts)
   for bills on our ground, body-matched. The Imprenta portal needs a
   postback per PDF and some PDFs are scans.
5. **Phase 4:** an edition and a Colombian 5CA built on authorship,
   ponencias and attendance, with votes only where a source appears.
   Departmental assemblies after that.

## The weekly schedule

`.github/workflows/co-weekly.yml`: Thursday 09:30 UTC, retry 11:30 UTC (half an hour later than first built; Chile holds 09:00 and 11:00)
(04:00 in Bogotá, after the Tuesday and Wednesday plenaries), gated by
`mini-check` with `job: CO_WEEKLY` (repo variable `MINI_LAST_CO_WEEKLY`,
grace 200 minutes). The Mini runs `jobs/co-weekly.sh` from
`ops/launchd/net.citizengo.parlmonitor.co-weekly.plist` at 09:30 London on
Thursdays. Watched by the failure alert and `tools/coverage.py` (bills,
members and divisions weekly; all three are re-read whole each run, so they
move in recess too). Other country branches may choose the same slot:
check the crons when they meet. It runs only once merged to main.

## Shared files touched (for the merge of the country branches)

| File | Change |
|---|---|
| `src/db.py` | five `co_*` names in `TABLES`; `co_store.ensure_schema` in `init_db` (9 lines) |
| `tools/coverage.py` | "Colombia weekly" in `PIPELINES`, `PIPELINE_FEEDS` and `AWAITING_FIRST_RUN`; three `FEEDS` rows |
| `.github/workflows/alert.yml` | "Colombia weekly" in the watched list (1 line) |
| `docs/mac-mini.md` | a "Colombia weekly" section (the runner's job list is not on this branch) |

Everything else is new and Colombia's own: `src/co_store.py`,
`tools/co_rollcalls.py`, `config/watchlist-co.yaml`, `tests/test_co_rollcalls.py`,
`tests/fixtures/co/`, `jobs/co-weekly.sh`, the plist, `co-weekly.yml` and
this document. `config/taxonomy.yaml` and every other taxonomy file are
untouched.

## Waiting on Chris

1. **Approve, edit or cut the Spanish term list** above, in particular:
   tier for *enfoque de género*; whether contraception (*anticoncep\**)
   belongs in area 1 here as in the US; the two conversion-bill names to
   verify; and which unmarked terms the other Spanish editions should share.
   Only then is `config/taxonomy-es.yaml` generated.
2. **Review `config/watchlist-co.yaml`** (ten bills of 2026-2027). It is
   the only thing giving Colombian bills an area until item 1 is done.
3. **Votes:** accept that the 2026-2030 Congress has no per-member vote
   source, and that the edition will say so; or approve one of: OCR of the
   Gaceta vote images (months late), or asking the Senate and Cámara
   (Secretaría General, or the transparency office under Ley 1712 of 2014)
   for their electronic vote exports. A request should come from Chris or
   the Colombia team, not from Claude.
4. **The Court as a section:** yes or no to the exhortations file and
   press releases in phase 2.
5. **Congreso Visible's API runs in debug mode** (stack traces and SQL in
   error replies). Whether to tell Uniandes is Chris's call.
6. **Install on the Mini** after merge: copy the plist and bootstrap it
   (`docs/mac-mini.md`). Merging is Chris's decision; nothing here was
   pushed to main.

## Decisions of 10 October 2026 (applied at the countries merge)

Recorded in `docs/country-decisions-2026-10-10.md`. Shared: accents fold and non-ASCII letters are word characters in the filter (X3); member positions are stored for every vote (X15); the AI judge stays off (X16).

Applied on the `countries` branch:

- Term list approved (CO1, CO2 enfoque de genero tier 1) and merged into the shared `config/taxonomy-es.yaml` (`docs/keyword-taxonomy-es.md`), loaded for this country's code.
- Weekly moved to Thursday 09:30/11:30 UTC (Chile holds 09:00/11:00).

Later phases and items for Chris (not built at the merge):

- No votes for now (CO3).
- Phase (X8): the Constitutional Court section (CO4). Built 10 October 2026 (exhortations file; see below).
- Phase (X7): OCR for scanned records. Designed 10 October 2026 (`src/ocr.py`); the Gaceta is not collected yet, so nothing calls it for Colombia.
- Member profiles (handover item 3, built 10 October 2026, branch `parity-profiles`): `profiles/co/` from the store each weekly run (`tools/member_profiles.py co`, src/member_profiles.py): party, chamber, constituency, every recorded position on a vote on our ground as the edition classifies it, verbatim, with the basis of the party at the vote; no verdicts, no DM. The vote files print no party: the party shown is the member list's latest, labelled; bills by author are listed.

## Parity work, set B (10 October 2026, branch `parity-phases-b`)

- **X8/CO4, built:** `tools/co_courts.py`, a step in `co-weekly`: the
  Corte Constitucional's exhortations file (datos.gov.co `fbtr-7k2r`), one
  request, read whole weekly into `co_rulings` (kind `exhortation`, keyed on
  the judgment, 'C-055/22'), classified on the exhortation's own text with
  taxonomy-es for `co`. Measured live on 10 October 2026: 203 rows, 54 on our
  ground (the scope's draft list found 37; the approved list is broader,
  area 5 especially). They reach the Latam edition and the alerts as
  "Constitutional court" items: decided in the window, or first seen in it
  when decided at most 120 days before (src/courts.py); the first day's
  load is history, never news.
- **Every ruling (13 December 2026):** `tools/co_rulings.py`, a step in
  `co-weekly`, and `jobs/co-rulings-backfill.sh` for 2010 on. The Court's open
  list of all rulings (datos.gov.co `v2k4-2t8s`; 11,930 since 2010, the newest
  of 30 October) names no subject, so the first 256 KB of each ruling's page
  under /relatoria/ is read for the Relatoría's own headings, and only those
  are classified (src/co_relatoria.py). Kind `ruling`, keyed
  'sentencia:C-055/22' beside the exhortation's 'C-055/22'. Checked on 80-odd pages
  of 2010 to 2026 (the newest rulings have no page for some weeks). A source's first day is history, never news (src/courts.py).
- **The press releases (comunicados) are NOT read.** The Court's site lists
  them through an API that wants a key held in the site's own code
  (`X-APIWEB-KEY`; /API/ is also disallowed by robots.txt), which our rules
  forbid using. The PDFs sit under /comunicados/ (allowed), but their names
  carry the sitting dates in prose ("comunicado-28-septiembre-9-y-10-de-2026.pdf")
  and cannot be found without the list. Route: ask the Court to publish
  the list as open data (a request from Chris).
- **X7:** designed only (`src/ocr.py`, install steps in docs/mac-mini.md);
  the Gaceta vote images wait for the Gaceta document layer (phase 3).

- Phase (X8): the Constitutional Court section (CO4).
- Phase (X7): OCR for scanned records.


## Debate packs (built 10 October 2026, branch `camp-debate-packs`)

A manual command, like the UK and German packs; no scheduled job:

    python3 tools/country_debate_pack.py --country co --date YYYY-MM-DD --list
    python3 tools/country_debate_pack.py --country co --date YYYY-MM-DD --item camara/2026/114 [--speakers "Name; Name"]
    python3 tools/country_debate_pack.py --country co --date YYYY-MM-DD --find "<words of the title>"
    python3 tools/country_debate_pack.py --pack data/packs/co-<date>-<slug> --onside

It writes `data/packs/co-<date>-<slug>/`: `pack.md` and `checklist.md` in Spanish (the frame is
translated in `src/debatepack_i18n.py`; titles, names and positions stay the source's own words),
`members.csv`, `pack.json`, and an English `README.md`. It reads the store only (the item through
this country's edition classification, votes by ID), fetches nothing and calls no AI. No member-level votes are collected here, so a pack holds the item and the agenda slot only, and says so.
Agenda slot: not collected for this country yet; the pack says so. Likely speakers: no source here publishes a speakers' list ahead, so they are named by
hand with `--speakers` (matched to the member list) once known. Placements come only from
readings confirmed in `config/co_stance.yaml`; none is confirmed yet, so every pack shows
"pendiente de firma" (awaiting sign-off) and places nobody. See docs/debate-pack-social.md, "New
countries".

## Vote page, vote tracker and bill timelines (11 October 2026, branch `ukp-vote-pages`)

- `partner_site/co-votes.html` (UK feature parity, `tools/make_country_votes.py`, src/country_votes.py), a step of `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only; Monday's deploy ships it, behind the partner passphrase): the votes on our ground as the edition classifies them, latest 300 listed, each with the store's tally and result in the chamber's words, the split by party or group, who voted against their group's majority (recorded positions with the party at the vote only; the non-attached never counted, #80) and every member's position verbatim, with a member search. Party: no party in the record: the member list's latest, as listed (X6); never counted against a group.
- Records only: no vote is labelled for or against our side until its reading in `config/co_stance.yaml` is CONFIRMED; until then the page says "awaiting sign-off" and carries no direction.
- Listed in the multi-country tracker (`partner_site/votes-countries.html`); watched bills in `partner_site/bill-timelines.html` with introduction and the latest stage with its date, as the store keeps them, agenda slots (`country_agenda`) and recorded votes.

## Petitions and consultations, as built (11 October 2026, branch `ukp-petitions-consult`)

- **SUCOP draft regulations: built**, the SharePoint REST list (newest 600 rows), drafts whose comment window is open or closed under a month; shown in the monthly Latam edition (src/latam.py PETITIONS).
- First read: 46 drafts, 4 on our ground (protocols on press freedom and on women and LGBTIQ+ people, a regulation of Ley 2137 de 2021).

Shared machinery: `src/petitions.py` (one table, `country_petitions`, with signature snapshots and a run log), `src/petition_sources/co.py`, `tools/country_petitions.py co` as a step of `jobs/co-weekly.sh` before the edition. The edition's "Petitions and consultations" section shows items on our ground that are new (the first run is the baseline), crossed a threshold, gained 10,000 signatures or votes in the week, or close within a fortnight, with a "For campaigns" line when an open item is near a threshold, closing or taking responses. `--report` lists every open item on our ground.

Attendance: **shown** (11 October 2026, branch `ukp2-attendance`): the Cámara's plenary attendance already collected (`co_attendance`, datos.gov.co 48i3-vuny) is copied into the shared attendance tables by `tools/country_attendance.py co` (a step of `jobs/co-weekly.sh`, no fetch) and shown in the profiles. Note: the published store of 11 October held no `co_*` rows.

Length of service: **not built** (11 October 2026, branch `ukp2-service`): no source we reach gives a member's service; the profiles say nothing about it. See docs/country-parity-handover.md, section 3c.

## Daily sweep of new items (measured 11 October 2026, branch `gaps-day-sweep`)

Phase list: **not built**. Measured and left out: no cheap list carries a filing date (each bill's page is 750 KB), and CO3 rules out votes. See docs/mac-mini.md, "Daily sweep of new items for the new countries", and `docs/day-sweep-samples/`.

## Government consultations and publications (gov_docs, 16 October 2026)

Reader: `src/gov_doc_sources/co.py` (TAXONOMIES taxonomy-es for Colombia), tests `tests/test_gov_docs_co.py`, fixture `tests/fixtures/gov_docs/co/country_petitions-sucop.json`. No key needed.

**Source used**: SUCOP draft decrees and resolutions (www.sucop.gov.co, SharePoint REST), **mirrored** from `country_petitions` (source `sucop`, read weekly by the petitions step). Each is filed as a `regulation_draft`, the comment window's end (Bogotá date) as the closing date, the entity from the draft's own path as the body. No second fetch.

**robots.txt**: www.sucop.gov.co disallows only SharePoint's internals (as found on 11 October).

**Routes tried that failed**: the Diario Oficial: www.diariooficial.gov.co does not resolve; the Imprenta Nacional's svrpubindc.imprenta.gov.co has no robots.txt (404) but no listing of the day's acts that answers without a script was found. The Presidency's decrees (dapre.presidencia.gov.co/normativa/...): robots.txt and the listing both answered 0 bytes. Función Pública's Gestor Normativo (robots.txt `Disallow:` empty, allows all): its search (`/dafpIndexerBGN/norma/index`) answers a 4 KB shell filled by script.

**Measured, live run 16 October 2026** (scratch store, `country_petitions` copied read-only from the laptop store, SUCOP last read 15 October): 51 drafts listed, 4 on our ground, 3 open (closing 30 October).

**Examples (deadline rows)**: "Protocolo y/o guía para la protección de la libertad de prensa frente a actos de censura..." (regulation_draft, gobernacionboyaca, closes 30 October; area 7); "Protocolo y/o guía para la protección de mujeres y personas LGBTIQ+ periodistas..." (regulation_draft, gobernacionboyaca, closes 30 October; areas 5 and 7); the Justice Ministry's draft regulating Ley 2137 of 2021 (regulation_draft, minjusticia, closed 14 October; areas 5 and 12).

## Written questions and answers: probed 20 October 2026 (branch `gaps-latam`), not built

No general route. The Senate's Comisión Quinta publishes the answers to its
control-político questionnaires as an RSS docman folder (www.senado.gov.co,
Joomla, allowed): 20 answer files for the three debates of September 2026,
on agriculture, environment, energy and mines, with no structured question
or asking senator, so nothing for `pq_answers` to attach an answer to. The
other Senate committees keep no current folder; the Cámara scatters
questionnaires and "RTA" PDFs in its WordPress media library with no link
between them; Congreso Visible's curated control-político records are an
undocumented, slow API (the scope doc already rules it out); datos.gov.co
holds no such dataset. A member's derecho de petición is not published.

## Senate roll calls classified by their bill (21 October 2026, branch `ar-co-votes`)

**Why no Colombian vote reached our ground.** The Senate's file (datos.gov.co
`ucmr-52df`) names each question's bill by number only ("Proyecto de Ley
número 152 de 2016 Senado, 262 de 2017 Cámara"). A division took its areas
from `co_bills` by key, and `co_bills` holds only the live legislaturas
(2025-2027), while the file runs from February 2017 to September 2024. So
not one of the 241 divisions could inherit an area, whatever the taxonomy
said.

**The fix.** `tools/co_rollcalls.py` now looks each division's bill up once:

- the Cámara's open register (`kcxp-nxum`, every legislatura since 2010, with
  the nickname, title and objeto), one request for the legislaturas the
  unlooked-up questions name, matched on the Senate number or the Cámara
  number the question gives. The register repeats a Cámara number now and
  then (004/2016C is both a card-fees bill and the Ley Orgánica on the FARC
  spokesmen); the row whose kind the question names is taken, and two
  different bills are never guessed between;
- the Senate's own register (`search_pdly` / `search_pal`) for bills that
  never reached the Cámara, at most eight searches a run.

The title and objeto are stored on the division (`bill_title`,
`bill_objeto`, `bill_source`; `''` means asked and found in neither), and
the division is classified on them with taxonomy-es (`co` terms) and the
watchlist by either number (`own_areas`, `matched_terms`, `tier`), plus any
`co_bills` row's areas. `CO_RECLASSIFY=true` re-derives it offline. The
Latam adapter shows the bill's title beside the question's number.

**Measured, 21 October 2026** (scratch copy of store 309fb0a88efe, two live
runs, 42 s and 16 s): 241 divisions; 219 titled from the Cámara register
(one request), 15 from the Senate register (9 searches over two runs), 7 in
neither. **10 divisions on our ground** before the edition's rules, and all
10 pass them (`member_profiles.vote_items`):

| Date | Bill | Areas | Terms |
|---|---|---|---|
| 2023-11-22 | 064/2023S, divorce by the sole will of either spouse | 9 | divorcio |
| 2021-07-09 | 314/2020S, 220/2019C, early-warning system against sexual violence on children | 5, 12 | violencia sexual |
| 2021-04-29 | 173/2020S, 618/2021C, protection of children in special vulnerability | 2 | enfermedad terminal |
| 2021-04-14 | 129/2019S, breastfeeding (Ley Gloria Ochoa Parra) | 1, 9 | gestantes, lactancia materna |
| 2021-04-14 | 012/2020S, 587/2021C, housing priority for women victims of gender violence | 5 | violencia de género |
| 2019-07-09 | 231/2018S, 025/2017C, women's equity committees in councils | 5 | igualdad de género |
| 2018-04-04, 05 | 58/2017S, the Budapest cybercrime convention | 7 | ciberdelincuencia |
| 2018-03-20 | 123/2016S, 082/2015C, infertility as a disease | 10 | infertilidad |
| 2017-06-14 | 044/2015S, 180/2015C, organ-donor consent on ID cards | 13 | donante* de órganos |

All are tier 2 except the organ-donation bill (tier 1). Several are thin
(the cybercrime convention, the child-protection bill matched on "enfermedad
terminal"): the session judge reads them as it reads every tier-2 item.
None is recent, so neither the monthly Latam edition nor the 14-day alerts
see them; they reach the vote page, the profiles and the party line.

**Is collection stale? No, the source is.** `ucmr-52df` was last updated on
29 October 2024 (Socrata's `data_updated_at`), newest vote 25 September 2024
(re-measured 21 October 2026). A datos.gov.co catalogue search for
"votaciones" (23 results) holds no other chamber vote dataset. The weekly
reads the file whole, so the day it moves the log's "latest" moves. The
2026-2030 Congress's votes stay in the Gaceta as images (above, "Votes: the
gap"); CO3 ("no votes for now") is unchanged for current votes.

## Committee seats and the sittings ahead (21 October 2026, branch `co-committees`)

UK-parity package 7 for Colombia: who sits on which committee, in both
chambers, and what each chamber's plenary and committees sit on in the coming
weeks. Every request goes through `src/robots_guard` (robots.txt asked at run
time, every redirect hop checked); no key, no account, no bot check.

**Committee seats** (`tools/member_intel.py co`, `src/member_intel.fetch_co`,
into `mi_groups` as `co-camara-comisiones` and `co-senado-comisiones`):

- **Cámara**: each committee's "Integrantes" page on www.camara.gov.co (found
  through the site's WordPress search and pages API, `/wp-json/wp/v2/`)
  loads its seats from `admin-ajax.php` (`action=cargar_contenido_legislatura`,
  the page's `comision_id` and the legislatura it selects, 2026-2027). The
  robots.txt disallows `/wp-admin/` but allows `admin-ajax.php` by name, the
  route the bill register already uses. The reply carries each seat as
  GeoJSON: name, cargo (Presidente, Vicepresidente, Integrante) and whether
  the person is the committee's staff (left out). Telephones, e-mails and
  offices are in the reply and are not read.
- **Senate**: www.senado.gov.co's committee pages (`/index.php/comisiones/...`,
  27 linked from the committee menu), the Mesa Directiva and the members as
  each page prints them (five layouts; the bicameral committees print
  "Honorable Representante a la Cámara" or "H.R." before the Cámara's
  members, and those seats are matched to the Cámara's roster).
- **Not used**: datos.gov.co's member files are stale (`sjwx-dr6n` senators
  2018-2022 with their committees, `5pt5-nxdp` representatives 2024-2025 with
  shifted columns); Congreso Visible is not built on (above).
- **Member keys**: `co_members` keys a member by chamber and folded name. A
  seat takes the key when exactly one member of that chamber has the name
  (folded, the same words in any order, or every word of a printed name of
  two words or more, `src/member_profiles.Roster`), otherwise `member_key`
  is NULL and the printed name stands (the Cámara's seats also carry its
  profile slug as `member_ref`).

**Sittings ahead** (`tools/country_agenda.py co`, `src/agendas/co.py`, into
`country_agenda`; the Latam monitor's countdown reads it, `src/latam_countdown.py`):

- **Cámara**: the website's events calendar through WordPress REST
  (`/wp-json/wp/v2/evento`, newest 100 to 300 events): each sitting's date and
  time, committee or plenary, state (postponed and cancelled sittings left
  out) and its attached order of the day (a PDF, read with pypdf for the
  bills it lists and their quoted titles). Room bookings, ceremonies and
  caucus meetings ('Eventos') are left out. Some orders of the day are scans
  with no text layer: those points carry the event's title only.
- **Senate**: the press office's weekly "Agenda Legislativa" PDF (one a week,
  published by the Monday; www.senado.gov.co, `/index.php/documentos/
  senado-prensa/agenda-legislativa-actual/<id>-.../file`), each sitting
  under its day heading with its time and business. It reaches the end of
  its week only, so the Thursday weekly sees the Senate's Thursday and
  Friday sittings (and the next week's when the PDF is already out); the
  Cámara posts its sittings a few days to a week ahead.
- **Not read**: secretariasenado.gov.co (the plenary's orden del día linked in
  the scoping): its robots.txt timed out on four tries for both host names
  from the laptop on 21 October 2026, which the guard reads as Disallow: /,
  so it is never fetched. The Senate's weekly agenda carries the plenary.
  The Senate's committee pages list orders of the day from 2023 only.
- **Refs**: '296 de 2026 Senado', '041/26 Cámara', 'P.L. 216-2026C' become
  `co_bills` keys (`senado/2026/296`, `camara/2026/41`), matched by key and
  against `config/watchlist-co.yaml`; a Gaceta number is never a bill. A
  point is classified with taxonomy-es (`co`) on its title and the quoted
  titles of the bills it lists.

**Weekly** (`jobs/co-weekly.sh`, Thursdays 09:30 London on the Mini, GitHub
as the backup, which now installs pypdf): both steps after the collector,
which keeps five minutes back for them; each is skipped with a `[gap]` line
when a minute or less is left, and a failure is a `[gap]` line (the agenda's
also a `co-agenda` gaps row). Last week's rows stand.

**Measured live, 21 October 2026** (laptop, scratch copy of store
f02f7d518941: its `co_members` and `co_bills`):

| | Read | Matched |
|---|---|---|
| Cámara committee seats | 317 on 17 of 21 committees (195 people) | 287 seats to a `co_members` key (173 members) |
| Senate committee seats | 224 on 16 of 27 pages (189 people; 52 of them representatives' seats on bicameral committees) | 102 (57 senators' seats, 45 representatives') |
| Sittings ahead, 21 to 29 October | 14 (Cámara 10, Senate 4; 11 committee, 3 hearings) | 6 name a bill found in `co_bills` |
| On our ground or watched | 0 | |

About 50 requests for the seats (two minutes) and 15 for the agenda (45
seconds). Most of the 2026-2030 senators have no `co_members` key: its
senators come from the 2017-2024 roll-call file, so their seats keep the
printed name until a current Senate roster is collected. Eleven Senate pages
and four Cámara committees list nobody this week (the member-intel
docstring names them). No sitting on our ground was on either chamber's paper
for 21 to 29 October; the classification was checked on fixtures (a
watchlisted bill's key, "eutanasia" in a bill's title).

## Senate roll calls since September 2024, from the Gaceta (13 November 2026)

The audit of 13 November found Colombia's votes ending on 25 September 2024,
where the Senate's open-data file (`ucmr-52df`) stops. Re-checked the same
day: that file's newest vote is still 2024-09-25 (data last updated 29
October 2024); the datos.gov.co catalogue lists no other Congress vote set;
the Senate's open-data pages (Documentos, Analítica) carry no votes; the
Cámara's site has no votes section; Congreso Visible shows chamber totals
only, newest 2022. The plenary actas in the Gaceta del Congreso are the only
per-member record.

| | Senate plenary actas | Cámara plenary actas |
|---|---|---|
| Format of the vote | **text**: "Votación nominal a ..." + "Por el Sí" / "Por el No", one senator per line, surname first (same form as `ucmr-52df`) | the electronic register is a **scanned 1-bit picture** (about 1700x2800 px a page); text has only the hand votes and the totals |
| Measured | Gaceta 769 of 2026 (Acta 74, 3 June 2025): 15 headings, 10 votes; Gaceta 815 (Acta 48, 7 April 2026): 1 vote | Gacetas 366, 464, 738 of 2026: 4 to 9 registers each |
| Lag | 3 to 13 months (3 June 2025 printed 22 June 2026) | about 3 to 4 months |
| Read by | `tools/co_gaceta.py` | `tools/co_camara_ocr.py` (OCR, on the Mini only; below) |

**Source.** redjurista.com keeps every issue keyless at
`/Compilaciones2018/gacetasCongreso/<year>/gc_<NNNN>_<year>.pdf` (robots.txt
allows it; the 2026 folder was current to 12 November). The Imprenta's own
index timed out from the home line. Years run to about 2,300 to 2,400 issues
(2024: 2,269; 2025: 2,389). No index says what an issue holds, so each new
number is classified from page 1, read from the first 256 KB and last 512 KB
(two Range requests; pypdf needs the tail for the page tree). Only Senate
actas are then fetched whole (15 to 130 MB) and their extracted text
archived.

**Rules.** Each side of a two-sided vote is printed as its own block under
the same heading; the reader joins them. A vote is stored when its names add
up to the Secretaría's totals, or fall exactly one short (the
one-member-unknown rule, `tally_note` starting `*`: Gaceta 769 prints 82
names under a total of 83). Anything else is a [gap] line. Sittings on or
before 25 September 2024 are skipped (the open data holds them).

**Running.** Measured on the Mini: classifying an issue takes 2.5 to 3.5 s
(about 15 a minute); a Senate acta downloads at about 250 KB/s (25 MB in 100
s, 98 MB in about 400 s). So the weekly (`jobs/co-weekly.sh`) only
classifies the week's new issues (five minutes), and
`jobs/co-gaceta-backfill.sh` runs nightly at 20:45 on the Mini (plist in
`ops/launchd/`, to install by hand): it reads the owed Senate actas and,
while it lasts, works through the backlog from September 2024 (about 5,000
issues: some six hours of classifying plus the downloads, so a few nights),
three hours a night. A night with nothing to do publishes nothing. A 404
below a number that exists is asked again a week later (60 a run, the open
years only): on 13 November 2026 the 21 numbers missing between 1748 and
1782 of 2026 were the newest issues, not yet uploaded.

**Measured on five actas (13 November 2026, Gacetas 769, 776, 778, 782,
815 of 2026):** 22 nominal votes; 21 stored (3 under the asterisk rule: one
name short, or one senator printed twice on a side), 1 refused (a senator
printed on both sides). Two layout quirks handled: totals printed with or
without a colon ("Por el Sí 28" in Acta 55), and "Honorables Senadores"
repeated before the No list.

**Names.** Senators are matched to the keys already stored: the office
words the open-data file put in two keys ("2do Vicepresidente ...") are
ignored, and a printed name matches a stored one when both surnames are
within one letter and the first given names agree, provided exactly one
stored senator fits. Measured on four actas: 89 of 109 printed names matched
exactly; 14 of the other 20 were spelling variants of a stored senator.
Senators seated after September 2024 (Muñoz Lopera, Andrade Serrano, Bitar
Castilla, Ortega Narváez, ...) get keys of their own.

## Cámara roll calls since September 2024, by OCR of the Gaceta (13 November 2026)

The Cámara's plenary actas print each electronic register as a picture:
"Nombre de la votación: PL.510/25 SUBSIDIO DE VIVIENDA ... / Inicio de la
votación: 18/03/2026 14:05:45 / Resultados de la Votación: No 65 74,31% / Si
22 25,29%", then one row per representative, "1 ACOSTA INFANTE YENICA SUGEIN
Si", surnames first, alphabetical. `tools/co_camara_ocr.py` reads them with
Tesseract (spa) on the Mini, through `tools/co_gaceta.py`: the nightly
backfill downloads each Cámara acta it has classified and OCRs every
picture in it (a machine without Tesseract leaves them owed and says so).

**OCR.** Three readings a picture (psm 6 and psm 4 at native size, psm 4
at twice the size by macOS `sips`), keeping the one with the most rows that
end in a readable vote. Measured on the Mini: the shaded sheets (Gaceta
738) read best at native size and lose rows when enlarged; a clean sheet
(464) read 41 rows of about 45 enlarged against 34 native. About a second a
picture. Hand-kept sheets ("TEMA A VOTAR", X marks in columns) are never
stored: the OCR loses which column a mark is in.

**Nothing is guessed.** A register is stored only when the totals are read
(a count the OCR broke, "Si 2 25,29%", is restored from the other side's
count and the percentages only when the result gives the printed percentage
to the hundredth), every row read resolves to exactly one representative, no
one appears twice, and the rows' tally equals the totals, or is exactly one
short (stored with an asterisk note, as for the Senate). A unanimous register
("si 109 100%") needs only the names. Everything else stays in
`co_registers` with its reason, and every run settles the open ones again
(no download) as the roster grows.

**Who is who.** The store's Cámara roster (`co_members`, from the attendance
file 48i3-vuny) is the 2026-2030 Cámara only, and no open list of the
2022-2026 Cámara was found (datos.gov.co, camara.gov.co, 13 November 2026).
So representatives are learned from the registers: a name printed
identically in three registers is a representative, unless it is a stored
member spelled another way ("John"/"Jhon") or a near spelling of a name
printed three times as often. A row is matched by spelling similarity and
must beat the next candidate clearly. A learned member gets a key of its own
(`co_members.source = 'gaceta-ocr'`).

**Assembly.** A register runs over several pictures (two columns, often
continued on the next page). It is cut off by the next heading, a hand-kept
sheet's heading (also as the OCR breaks it, "REGISTROMANYAL"), an attendance
report (rows stamped with a time), or, after its footer
("[734be843-...]"), a picture with no rows. pypdf lists a page's pictures by
name as text (Im13 before Im2); they are read in drawing order.

**Totals.** Read as printed when a count agrees with its percentage; a count
the OCR broke is restored from the other count only when the result gives
its printed percentage to the hundredth; with one side read, the total is
the one whole number that gives that percentage to the hundredth, or the
register's last row number when it agrees within 0.6 points; a 100% line
with its side unreadable takes the side every readable vote cell shows.

**Vote cells the OCR loses** (the shaded rows) are settled only when the
totals leave no choice: 98 Sí and 2 No printed, 96 Sí and 2 No read, two
names left, so both Sí. Otherwise the register is not stored.

**Who is who.** The attendance report printed in every acta ("Reporte de
la sesión ... Presentes ... Ausentes", rows stamped with the time) reads
almost perfectly and is the main source of the 2022-2026 names; register
rows count too. A name is matched on the stretch of the row that lines up
with it (junk off the shading and a garbled row number cost nothing), which
must start and end at a word break, and it must beat the next member by
0.05. A printed name that is a stored name with a given name more or less
("MOSQUERA TORRES JAMES") is that member. Known limit: a member printed
differently in the 2026 attendance file and in the registers ("RODRIGUEZ
BELTRAN CANCHIMBO EDISON" / "RODRIGUEZ CANCHIMBO EDINSON") gets two keys.

**Measured on 14 actas (13 November 2026, Gacetas 309 to 1712 of 2026,
readings in `tests/fixtures/co/gaceta/ocr-issues/`).** 62 electronic
registers: **15 stored** (3 unanimous, 12 split; 7 with an asterisk; 22 vote
cells settled by the totals). Of the rest, 22 lack a total or a date the
OCR could read, and 25 lose too many vote cells on shaded rows (both
sides open) or too many rows. Hand-checked: Gaceta 1712, PL.348/24 (98-2),
both No votes; Gaceta 793, the order of the day of 26 March 2026 (40-50).
Also 75 hand-kept sheets, never stored. About 2.5 minutes of OCR an acta.

## Speeches from the plenary actas (13 December 2026, branch `co-speeches`)

`tools/co_chamber.py` (shared chamber layer, tables `co_speeches`, `co_record_reads`) reads what was said in both chambers' plenaries from the same Gaceta issues `tools/co_gaceta.py` takes the votes from: 149 Senate and 146 Cámara actas since September 2024 in `co_gacetas`. The Senate's text is already in our raw archive, so those need no download; a Cámara issue is fetched from redjurista.com. Weekly, up to six; the rest by the history-backfill plan `co speeches`, one period a year of Gacetas.

Tried on all 149 Senate issues: about 6,760 contributions, 96% of them joined to a roster member, 288 on our ground (second reading, with the headings of those who interrupt a speaker or take the floor again). Not read: guests who are neither member nor minister, and headings that lost their closing colon in print.

- **No debate titles.** The acta heads no debates, so a speech is classified on its own words.
- **Dates** come from the acta heading, or from its opening words ("a los treinta (30) días del mes de julio ...") where the heading has no year.
- **The lag is the Gaceta's**: 3 to 13 months after the sitting.
- **Before September 2024.** redjurista.com holds the Gacetas back to 2013 (2012 and earlier are 404s). The history plan's periods 2023 to 2013 list a year's issues in `co_gacetas`, then read its actas' speeches. The votes printed in those actas are not read (`tools/co_gaceta.py` owes none before 2024).
- **Two fixes to reading page 1** (`tools/co_gaceta.py`). An issue of 256 to 768 KB was joined from two overlapping pieces and read as no text, so a small acta could be listed as 'other'. And some issues of about 2016 and 2017 print glyph numbers for letters ('6(1$'2' for 'SENADO'); lines that read as Spanish once put back are put back, though some lose the spaces between words.
- **January to August 2024** (Gacetas 1 to 1,499) was never listed: a period of its own.

## Cámara registers: the votes set aside by date (13 December 2026, branch `co-registers`)

`tools/co_camara_ocr.py` marked every register on or before 25 September 2024 'covered', but the open-data file that date comes from is the Senate's: the Cámara's votes of April to September 2024 are nowhere else. They are now settled like the rest. A register whose start date the OCR lost, or read as an impossible year (one vote was stored as 16 June 7025), takes the date of its issue's other registers when those agree. Tried on the published store: 22 more votes with names stored, one date put right, three repeated sheets set aside.

Most registers still unread are hand-kept sheets (633 of about 1,300, marks in columns the OCR does not keep) or have no readable totals (about 330).

## Senate votes with a senator on both sides, and votes before 26 September 2024 (13 December 2026, branch `co-both`)

**On both sides.** In 31 Senate votes the Gaceta prints one or more senators under both "Por el Sí" and "Por el No", and each side's names still add up to the total read out. Chris, 13 December 2026: look for where they stood elsewhere; otherwise store the vote with those senators unknown. So the vote is stored, they have no row in `co_votes`, and `tally_note` names them and gives the Secretaría's totals. `yes` and `no` count the senators whose side is known. One of the 31 is settled: the open data has Sandra Jaimes Cruz voting No on PL 172/2023 (13 June 2024).

Looked at for the rest, without a result: the senators' own words in the same actas; scanned pictures in the issues (amendment texts, no registers); the same acta printed twice; Congreso Visible (no senator's vote); the press (totals only); the Secretaría's site, http://www.secretariasenado.gov.co, whose "Votaciones" section stops in 2012-2013 and whose folders for each sitting hold proposals, impedimentos and statements, not registers.

**Before 26 September 2024.** `ucmr-52df` was taken to hold every vote up to its last day, so the Gaceta's were skipped. It does not: of 217 printed for March to September 2024, 142 fell on days it has nothing for, and on the other days it has one vote a bill. Those are now stored, except where the open data has the same bill on the same day, the same side winning and the losing side within three.

**Read again.** A vote read a second time could store a senator under another spelling's key beside the first (69 votes). It now keeps the first reading's keys. The 122 extra rows already stored (71 votes) move to `co_votes_set_aside`, kept and restorable, as Chris approved the same day (`CC=co`, `jobs/votes-set-aside.sh`; the list is `src/co_votes_set_aside.tsv`).

**One question, two ballots** (branch `co-twice`). A question tied or challenged is put again in the same sitting (19 June 2024: 29-29, then 38-21). Both had one key, so the second ballot's totals stood over a mixture of the two lists. The last ballot keeps the key; an earlier one is its own vote, its question ending "(votación repetida después)". Three so far.

**The rest of 2022 (15 December 2026).** The copy of the Gaceta at redjurista.com lacks numbers 639 to 664 of 2022, and 25 misses in a row were taken for the end of the year: some thousand issues were never listed. `scan_year` now asks further on (`LOOK_AHEAD`) before it ends a year. 2023 to 2026 do end where we stopped.
