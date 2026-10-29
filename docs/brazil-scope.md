# Brazil: scoping the National Congress monitor

Probed live on 9 October 2026, from the laptop, through `src/http.py` (the
CitizenGO User-Agent, a one-second throttle, retries) or, for three large
files, curl with the same User-Agent. Every number below was measured, not
estimated. Raw responses are archived under `data/raw/2026-10-09/`
(`br-probe_*`, about 24 MB, gitignored like the rest of the raw tree).
National Congress first (Câmara dos Deputados and Senado Federal); the state
assemblies are listed at the end and are a later decision.

## Decisions already taken (Christopher, before this scope)

- **Own edition**, delivered to Christopher alone (Slack DM), as the US is.
- **Shared taxonomy concept, separate term file.** The areas are CitizenGO's
  and do not change; the Portuguese terms are proposed below and become
  `config/taxonomy-pt.yaml` only after Christopher approves them. No existing
  taxonomy file is touched.
- **Congress first**, state assemblies later.
- **Mac Mini first, GitHub Actions as backup**, as the Australia weekly does.
  No new paid services. Nothing is ever posted publicly.

## The finding that shapes everything

**The English taxonomy is blind to Portuguese**, exactly as it was to German.
`config/taxonomy.yaml`, unchanged, run over the Câmara's own records:

| Corpus | English taxonomy | Draft Portuguese list (below) |
|---|---|---|
| Câmara bills of 2025-26 (PL, PEC, PLP, PDL, MPV, PRC: 14,443) | 20 | 705 (366 at tier 1) |
| Câmara nominal votes, 2023 to 2026 (1,597) | 0 | 48, on 28 measures |
| Senado bills of 2025-26 (PL, PEC, PLP, PDL: 1,990) | 1 | 43 |
| Senado nominal votes, 2025-26 (187) | 0 | 1 |

So the expected "high volume" is real on the **bill** side (about 5% of all
Câmara bills, some 30 a month), and thin on the **vote** side. Of the 1,125
plenary nominal votes in the Câmara since February 2023, the draft list finds
17; of the 1,597 nominal votes in plenary and committee together, 48. Most of
the Câmara's fight on our ground happens in committees (CCJC, the family
committee CPASF, the human rights committee CDHMIR) and in bills that are
filed and never voted.

The vote side is thin for a structural reason, not a vocabulary one:
**both houses decide almost everything by symbolic vote**, which records no
member's position. Measured:

| | Votações (all) | Nominal | Of which plenary |
|---|---|---|---|
| Câmara 2023 | 10,851 | 447 | 300 |
| Câmara 2024 | 10,373 | 448 | 273 |
| Câmara 2025 | 13,827 | 550 | 429 |
| Câmara 2026 (to 3 September) | 7,360 | 152 | 123 |
| Senado 2025 | | 128 | 128 (72 secret ballots) |
| Senado 2026 (to 8 October) | | 59 | 59 (40 secret ballots) |

A Senate secret ballot (authorities: ambassadors, judges, agency heads) says
only who voted (`Votou`), not how. Of the Senate's 187 nominal votes in
2025-26, 86 are nominations (MSF) and 24 are external-credit authorisations
(OFS); 7 are on a PL.

**And the vote's own text is useless on its own.** Matched on the vote's
description alone, the draft list finds 0 of 1,597 Câmara votes: descriptions
read "Aprovado o Parecer" or "Rejeitado o Requerimento de Retirada de Pauta".
A vote means something only when joined to the proposição it is about, and
the bill's **keywords** carry what its ementa leaves out (PL 1904/2024 cites
only "arts. 124 to 128 of the Penal Code"; its Câmara keywords say "aborto
provocado, aborto legal, estupro"). That is the Westminster rule again: key
on the bill, never on the title, and here the vote often has no title at all.

## What Brazil publishes

### Câmara dos Deputados: Dados Abertos API v2 (open, no key) -- WORKS TODAY

`https://dadosabertos.camara.leg.br/api/v2`, JSON (XML on request). No key,
no registration. Every response carries `retry-after: 30` and
`cache-control: max-age=1800`; 250 consecutive requests at one a second (the
vote-to-bill join below) drew no refusal, about 1.1 s each.

- **Votações** `/votacoes?dataInicio&dataFim&itens&pagina`. `itens` is
  capped at **100 silently** (asking for 200 gives 100). The date window is
  limited: four months answered, six months gave **HTTP 400**. Pages beyond
  the last return an empty list, not an error. The list has no totals, so it
  cannot tell a nominal vote from a symbolic one without a request per vote.
- **Votos** `/votacoes/<id>/votos`: every deputy's position on one vote,
  with **party and state at the vote** and the deputy's ID. Only deputies
  who registered appear (396 rows on a 513-seat vote; absence is implicit).
  Positions as printed: Sim, Não, Abstenção, Obstrução, Artigo 17 (the
  presiding officer), and a null `tipoVoto` for a registered deputy who cast
  none. A symbolic vote returns an empty list.
- **Orientações** `/votacoes/<id>/orientacoes`: how each party leader, the
  Government and the Opposition told their bench to vote. Leaders' blank
  orientations are common; bloc names are truncated by the Câmara itself
  ("Solidaried"). This is a whip signal Westminster publishes nowhere.
- **Proposições** `/proposicoes`, `/proposicoes/<id>`,
  `/proposicoes/<id>/tramitacoes` (PL 1904/2024: 15 steps),
  `/proposicoes/<id>/votacoes`, `/proposicoes/<id>/temas` (the Câmara's
  own 40-odd topic vocabulary). The detail record carries `ementa`,
  `ementaDetalhada`, `keywords` (indexing terms), status and full-text URL.
  A `keywords=` search exists but is loose (18 hits for "aborto" since 2025).
- **Deputados** `/deputados?itens=1000`: the 513 in office in one call
  (PL 98, PT 65, União 52, PSD 48, PP 46, Republicanos 42, MDB 38, ...).
  `idLegislatura=57` lists everyone who sat this legislature (9 pages).
- **Agenda** `/eventos?dataInicio&dataFim` and `/eventos/<id>/pauta` (36
  events in the sitting week of 31 August 2026; each pauta lists the
  proposições to be taken, with rapporteur and a link to the vote). Only 4
  events are listed for 5-16 October 2026: the House is in its election
  recess.

### Câmara bulk files (open, no key) -- WORKS TODAY, the better route for votes

`https://dadosabertos.camara.leg.br/arquivos/<set>/json/<set>-<year>.json`,
rebuilt **daily** (Last-Modified between 04:00 and 07:20 UTC on 8 October).

| File (2026) | Size | Rows |
|---|---|---|
| votacoes | 8.2 MB | 7,360 votações, **with yes/no/other totals** |
| votacoesVotos | 31.8 MB | 51,832 positions |
| votacoesProposicoes | 4.3 MB | 5,677 vote-to-bill links |
| votacoesOrientacoes | 0.7 MB | 1,859 orientations |
| proposicoes | 71.3 MB | 45,413 records of every type (2025: 165 MB, 107,587) |
| proposicoesTemas | 6.3 MB | 25,133 |
| proposicoesAutores | 30.2 MB | |
| deputados | 3.6 MB | 7,889 (every deputy since 1826) |

**Quirk: the server drops large uncompressed downloads.** `proposicoes-2026`
failed four times with `IncompleteRead` after about 18 MB through
`src/http.py`; `votacoesVotos` (32 MB) took 120 s. The same server honours
`Accept-Encoding: gzip`: `proposicoes-2026` then came as 6.0 MB in 10 s.
`src/http.py` does not ask for gzip, and this edition does not change a
shared module, so the collector uses the small files (votacoes,
votacoesProposicoes, votacoesOrientacoes) and asks the API for the
positions of each nominal vote (one request per vote, 450-550 a year).
Adding gzip to `src/http.py` would make the bill layer cheap; see Waiting on
Chris.

**Quirk: the yearly proposições file mixes years.** `proposicoes-2026`
holds PL 1051/2026, presented in 2005: an old bill that took a new number
(see the renumbering quirk below).

### Senado Federal: Dados Abertos (open, no key) -- WORKS TODAY

`https://legis.senado.leg.br/dadosabertos`. Old services answer XML by
default and JSON with a `.json` suffix; the newer ones answer JSON.
`cache-control: max-age=900`. No key.

- **Votações** `/votacao?dataInicio&dataFim` (new service, JSON list):
  **every nominal vote with every senator's position in one call**, plus the
  matter (`sigla`, `numero`, `ano`, `ementa`, `codigoMateria`) and the
  session record. A whole year in one request (2025: 128 votes, 10,368
  positions, 34 s); **two years gave HTTP 400**. Totals are null in the
  Senate's own record and must be counted. Position codes as printed: Sim,
  Não, Abstenção, P-NRV (present, did not vote), AP, LS, LP, MIS, NCom, NA,
  "Presidente (art. 51 RISF)", and Votou on secret ballots.
- The older `/plenario/lista/votacao/<from>/<to>.json` answers the same
  ground in the v2 XML-shaped JSON (137 KB for August-October 2026).
- **Senadores** `/senador/lista/atual.json`: 81 in office, with party, state
  and bloc (4.6 s).
- **Processos** `/processo?sigla=PL&ano=2026` (JSON; 502 PLs of 2026 in the
  Senate, 10.9 s) and `/processo/<id>` (situation, autuações, the deliberation
  record, the originating Câmara process). No indexing terms in the list.
  The older `/materia/pesquisa/lista.json` still answers; **`/materia/tramitando.json`
  took 98 s**, so avoid it in a schedule.
- **Agenda** `/plenario/agenda/mes/<yyyymmdd>.json`: the month's plenary
  sessions with their pauta and speakers (5 October 2026: "Sessão não
  realizada", the election week).

### Keys, and the renumbering quirk

- **Since 2019 both houses share one numbering**: a bill keeps its number
  (PL 2630/2020, PLP 124/2022) as it crosses. Before 2019 they numbered
  separately, so pre-2019 Senate matters are keyed `SF ...` here.
- **An older Câmara bill takes a NEW number when it reaches the Senate, and
  the Câmara's own record then shows the new one.** Measured:
  `proposicoes?siglaTipo=PL&numero=3179&ano=2012` (the 2022 homeschooling
  bill) returns nothing; its Câmara ID 534328 now reads **PL 1338/2022**.
  The Câmara ID does not change, so the collector keys on the printed
  number, stores the Câmara ID beside it, and renames a bill in place when
  the same ID turns up under a new number. The watchlist must be re-keyed by
  hand when that happens (the collector logs every rename).
- A vote's ID (`2611313-31`) is the ID of the proposição it was registered
  under plus a sequence. That proposição is often an urgency request (REQ),
  not the bill: 25 of 152 nominal votes in 2026 were registered under
  something other than their linked bill. The collector takes the bill from
  `votacoesProposicoes`, preferring PEC, PLP, PL, MPV, PDL over a REQ.

## How many items touch CitizenGO's ground

With the draft Portuguese list below (measured on the Câmara's bills
presented in 2025 and 2026, matched on ementa + ementaDetalhada + keywords):

| Area | Bills, 2025-26 |
|---|---|
| 1 Abortion | 38 |
| 2 Assisted dying | 7 |
| 3 Gender medicine (children) | 5 |
| 4 Conversion practices | 1 |
| 5 Sex-based rights / gender ideology | 139 |
| 6 Parental rights and education | 151 |
| 7 Free speech and online safety | 228 |
| 8 Freedom of religion | 51 |
| 9 Marriage and family | 43 |
| 10 Surrogacy and embryology | 10 |
| 12 Prostitution, trafficking, pornography | 151 |
| 13 Organ donation | 20 |
| **Bills on our ground (one bill can carry several areas)** | **705 of 14,443** |

The nominal votes on our ground (48 since 2023) fall on 28 measures, led by
PEC 5/2023 (tax immunity for religious organisations, 8 votes), PL 7292/2017
and PL 3224/2024 (4 each), PL 1329/2024 (3), PL 580/2007 (same-sex unions),
PEC 164/2012 (life from conception, CCJC 2024) and PL 4322/2024.

Two terms were measured, found noisy and already tightened in the proposal:
"inteligência artificial" (190 bills, almost none ours: dropped) and
"plataformas digitais" (141, mostly gig-economy labour law: now guarded to
content, children or moderation, 62). "união estável" (30, mostly inheritance
and divorce) is guarded to same-sex and polyamorous unions.

## Proposed Portuguese terms (for Christopher's approval)

An AI first draft, to be read by a Brazilian campaigner before anything is
scored against it, exactly as the German list was. Conventions are the
English file's: `*` is a stem (inside a phrase it means "this word
inflects"), `{term, with: [...]}` needs a guard word in the same text,
all-caps acronyms match case-sensitively. **The filter does not fold
accents**: "gênero" and "genero" are different strings. The Câmara and
Senate write correct accents, so the terms carry them; a source that
strips accents (some state assemblies do) would need folding first.

Once approved, the list goes into `docs/keyword-taxonomy-pt.md` and
`tools/generate_taxonomy.py --lang pt` (one line added to its MASTERS)
generates `config/taxonomy-pt.yaml`. The collector reads that file the day
it exists, with no code change; then `--reclassify` (or the workflow's
reclassify input) re-derives every stored row.

**1 Abortion.** Tier 1: aborto\*, abortamento\*, abortiv\*, nascituro\*,
interrupção voluntária da gravidez, interrupção da gravidez, interrupção da
gestação, interrupção de gravidez, interrupção de gestação, desde a
concepção, assistolia fetal, mifepristona, misoprostol, Cytotec, ADPF 442,
bolsa estupro, anencefal\*. Tier 2: direitos reprodutivos, saúde
reprodutiva, direitos sexuais e reprodutivos, {vida intrauterina, with:
proteção, direito}, feto\*, fetal, nidação, pílula do dia seguinte,
contracepção de emergência, gestação/gravidez decorrente de estupro, Dia do
Nascituro. (ADPF 442 is the Supreme Court case on decriminalisation to 12
weeks; "bolsa estupro" is the campaigners' name for the Estatuto do
Nascituro's support payment.)

**2 Assisted dying.** Tier 1: eutanásia\*, suicídio assistido, morte
assistida, morte digna, distanásia, ortotanásia. Tier 2: cuidados
paliativos, diretivas antecipadas de vontade, testamento vital,
terminalidade da vida, prevenção do suicídio.

**3 Gender medicine (children).** Tier 1: bloqueador\* de puberdade,
bloqueador\* puberais, bloqueio puberal, bloqueio da puberdade, hormonização
cruzada, terapia hormonal cruzada, redesignação sexual, redesignação de
sexo, cirurgia\* de transgenitalização, transgenitalização, disforia de
gênero, incongruência de gênero, crianças trans, crianças transgênero,
adolescentes trans, processo transexualizador, afirmação de gênero,
detransição, destransição. Tier 2, guarded to criança/adolescente/menor:
hormonização, transição de gênero, bloqueadores hormonais. (The "processo
transexualizador" is the SUS programme; the CFM resolution of 2025 on minors
is the Brazilian Cass moment and needs its number added once confirmed.)

**4 Conversion practices.** Tier 1: terapia\* de conversão, terapia\* de
reversão, cura gay, reorientação sexual, reversão sexual, conversão sexual.
Tier 2: {orientação sexual, with: terapia, tratamento, psicólogo(s),
reversão}.

**5 Sex-based rights and gender ideology.** Tier 1: ideologia de gênero,
identidade de gênero, linguagem neutra, linguagem não binária, pronome
neutro, nome social, sexo biológico, transgênero\*, transexua\*, travesti\*,
mulher\* trans, atleta\* trans, LGBT\* (case-sensitive; catches LGBTQIA+ and
LGBTfobia), não binári\*, homotransfobia, transfobia, LGBTfobia, homofobia.
Tier 2: {banheiro\*, with: sexo, gênero, trans, unissex, biológico},
{vestiário\*, with: sexo, gênero, trans, biológico}, orientação sexual,
diversidade sexual, igualdade/perspectiva/equidade/questões de gênero,
{esporte\* feminino\*, with: sexo, trans, biológico, gênero}, misoginia,
Convenção de Belém do Pará. ("Ideologia de gênero" is the single most used
phrase on our side of the Brazilian debate, and "misoginia" carries the
2026 bills criminalising misogyny, which our free-speech reading may want
under area 7 instead.)

**6 Parental rights and education.** Tier 1: Escola sem Partido, educação
domiciliar, ensino domiciliar, homeschooling, doutrinação, educação sexual,
direito(s) dos pais, direito das famílias na educação, adultização, ECA
Digital, erotização infantil, erotização de crianças, sexualização infantil,
sexualização de crianças. Tier 2: {redes sociais, with: criança(s),
adolescente(s), menor(es)}, {celular\*, with: escola(s), sala de aula,
ensino}, {smartphone\*, with: escola(s), sala de aula}, {Base Nacional Comum
Curricular, with: gênero, sexual, sexualidade}, {Plano Nacional de Educação,
with: gênero, sexual, sexualidade}, poder familiar, educação para a
sexualidade, verificação de idade, {ambiente digital, with: criança(s),
adolescente(s)}. ("Adultização" became a political term in August 2025 and
carries 76 bills since; the ECA Digital is Lei 15.211/2025.)

**7 Free speech and online safety.** Tier 1: liberdade de expressão, PL das
Fake News, Lei das Fake News, regulação/regulamentação das redes,
regulação/regulamentação das plataformas, censura, crime de opinião, delito
de opinião. Tier 2: Marco Civil da Internet, fake news, desinformação,
discurso de ódio, moderação de conteúdo, {plataformas digitais, with:
conteúdo(s), moderação, remoção, criança(s), adolescente(s), redes sociais,
desinformação}, remoção de conteúdo, liberdade de imprensa, liberdade de
manifestação, notícias fraudulentas. (Marco Civil sits at tier 2 because it
is amended by every online-fraud bill: 112 hits.)

**8 Freedom of religion.** Tier 1: liberdade religiosa, liberdade de culto,
liberdade de crença, liberdade de consciência e de crença, intolerância
religiosa, perseguição religiosa, perseguição a cristãos, cristãos
perseguidos, objeção de consciência, ensino religioso, templos de qualquer
culto, cultos religiosos. Tier 2: {imunidade tributária, with: templo(s),
igreja(s), religios\*, culto}, capelania\*, capelão, Bíblia, estado laico,
laicidade, organizações religiosas, entidades religiosas, {igreja\*, with:
fechamento, liberdade, proibição, perseguição}, racismo religioso, religiões
de matriz africana.

**9 Marriage and family.** Tier 1: casamento homoafetivo, união/uniões
homoafetiva(s), casamento (civil) entre pessoas do mesmo sexo, Estatuto da
Família, entidade familiar, união poliafetiva, poliamor, casamento infantil,
casamento de menores, adoção homoafetiva. Tier 2: {união estável, with:
homoafetiv\*, mesmo sexo, poliafetiv\*}, licença-paternidade (both
spellings), licença-maternidade, planejamento familiar, família natural,
multiparentalidade, parentalidade socioafetiva.

**10 Surrogacy and embryology.** Tier 1: barriga de aluguel, barriga
solidária, gestação de substituição, útero de substituição, cessão
temporária de útero, maternidade de substituição, reprodução (humana)
assistida, células-tronco embrionárias, clonagem humana, embriões humanos,
embriões excedentários. Tier 2: fertilização in vitro, inseminação
artificial, embrião, embriões, edição genética, doação de gametas, Lei de
Biossegurança.

**11 Migration (collated, never campaigned).** imigração, imigrante\*,
migrante\*, refugiad\*, Lei de Migração, deportação; tier 2 asilo,
apátrida\*, acolhida humanitária, visto humanitário.

**12 Prostitution, trafficking and pornography.** Tier 1: prostituição,
tráfico de pessoas, tráfico humano, exploração sexual, pornografia\*,
pornográfic\*, casa de prostituição, profissionais do sexo, trabalho
sexual, Lei Gabriela Leite. Tier 2: abuso sexual infantil, abuso sexual de
crianças, conteúdo sexual, turismo sexual, nudez, deepfake\*, imagens
íntimas.

**13 Organ donation.** Tier 1: doação de órgãos, doação presumida, doador
presumido, consentimento presumido, tráfico de órgãos. Tier 2:
transplante\*, morte encefálica, doador(es) de órgãos.

**Global exclusions** (never terms alone): vida, família, gênero, criança,
mulher, saúde, educação, escola, religião, direitos.

**Bill numbers** go in `config/watchlist-br.yaml`, keyed by proposição,
never in the term list (12 entries, each checked against the Câmara's record
on 9 October 2026; most were chosen because their ementa never names the
issue: PEC 164/2012 is "new wording for the head of art. 5").

## Phase 1: built, 9 October 2026

`tools/br_rollcalls.py` into `br_members`, `br_bills`, `br_divisions`,
`br_votes` and `br_orientations` (schema in `src/br_store.py`, declared in
`db.TABLES`). No key anywhere.

- **Câmara**: the year's `votacoes` file picks out the nominal votes (yes +
  no + other > 0); `votacoesProposicoes` gives each vote its bills;
  `votacoesOrientacoes` the leaders' orientations; then one
  `/votacoes/<id>/votos` request per nominal vote, newest first, and one
  `/proposicoes/<id>` request per voted bill (for its keywords). Positions
  and bill records are fetched once ever; a run cut short by its budget
  resumes where it stopped.
- **Senado**: one `/votacao` request per year, positions included.
- **Members**: both houses' lists of those in office; former members are
  filled from the positions they cast.
- **Classification**: `config/watchlist-br.yaml` by key, plus
  `config/taxonomy-pt.yaml` the day it exists. A vote's areas are its own
  text's plus those of every bill it is linked to; `own_areas` keeps the
  first apart. Without the Portuguese list, only watched bills give areas,
  and that is deliberate: classifying with the English list would look like
  a strict filter while seeing nothing.
- **Years read**: the current one; the previous one too in January and
  February; and, on the first run, every year back to 2023 (the 57th
  legislature). `--from-year` overrides.
- **Exit 3** when it stored what it could and recorded gaps, as the
  Australia collector does; the job script publishes that run.

Live run into a scratch database, 2026 only (`--from-year 2026`):
two runs, the first cut by the default 600 s
budget and resumed by the second, as designed.

| | Measured |
|---|---|
| Members in office | 594 (513 deputies, 81 senators); 659 with former members filled from votes |
| Câmara nominal votes 2026 | 152, all with positions (56,611 positions across both houses) |
| Senate nominal votes 2026 | 59, all with positions |
| Câmara orientations | 1,377 |
| Proposições linked to the votes | 156; 97 Câmara records read for keywords |
| Time | positions for 152 votes in about 8.5 minutes (about 3.3 s per vote: the responses are large); 97 bill records in about 2 minutes |
| Gaps | none |
| On our ground (watchlist only) | 7 votes, all plenary votes on PEC 5/2023 (religious tax immunity), 1 bill |

At about 3.3 s per vote, the first backfill to 2023 (1,597 Câmara votes)
needs about 90 minutes of positions, so it spreads over two or three weekly
runs at the job's 2,700 s budget. Every later week reads only what is new.

Tests: `tests/test_br_rollcalls.py` (27 tests) on real responses of
9 October 2026, trimmed, in `tests/fixtures/br/`.

### The weekly job (Mini first)

- `jobs/br-weekly.sh`: the collector with a 2,700 s budget, then
  `raw_state.py --push` and `db_state.py --push`.
- `ops/launchd/net.citizengo.parlmonitor.br-weekly.plist`: Saturdays 09:30
  London on the Mini, via `tools/mini_run.sh br-weekly` (which records
  `MINI_LAST_BR_WEEKLY`).
- `.github/workflows/br-weekly.yml`: Saturday 09:30 and 13:30 UTC (half an hour later than first built) as the
  backup, behind `mini-check` with job `BR_WEEKLY` and a 300-minute grace
  (09:30 London is 08:30 UTC in summer, five hours before the retry), then
  the same-day retry gate. Saturday was chosen because Brasília sits
  Tuesday to Thursday and the Câmara rebuilds its files by about 07:20 UTC;
  Saturday's other crons are 06:00, 07:00, 10:00, 14:00 and 18:00.
- **It runs only once merged to main**: GitHub schedules from the default
  branch, and the Mini runs `main` unless `RUNNER_REF` says otherwise.

### Shared files touched (for the 13-branch merge)

Kept to registration lines only, each a pure addition:

- `src/db.py`: five `br_*` names in `TABLES`; `br_store.ensure_schema(conn)`
  in `init_db`.
- `tools/coverage.py`: `"Brazil weekly"` in `PIPELINES`; `br_members`,
  `br_bills`, `br_divisions` in `FEEDS`; `"Brazil weekly": ["br_members"]`
  in `PIPELINE_FEEDS`; `"Brazil weekly"` in `AWAITING_FIRST_RUN`.
- `.github/workflows/alert.yml`: `"Brazil weekly"` in the watched workflows.

Everything else is new and Brazil's own: `src/br_store.py`,
`tools/br_rollcalls.py`, `config/watchlist-br.yaml`, `tests/test_br_rollcalls.py`,
`tests/fixtures/br/`, `jobs/br-weekly.sh`, the plist, `br-weekly.yml`, this
document. No taxonomy file, no `src/http.py` change.

## Proposed phasing

1. **Phase 1 (built): nominal votes and positions, both houses**, with the
   bills they are about, members and orientations. Thin but exact: the 5CA
   layer, complete, for the votes that exist.
2. **Phase 2 (needs Christopher's term approval): the Portuguese taxonomy**,
   then the **bill layer**: every Câmara proposição of the main types
   (PL, PEC, PLP, PDL, MPV, PRC; about 8,000 a year) matched on ementa and
   keywords, and the Senate's processos. This is where the weekly volume is
   (about 30 bills a month on our ground). Best done from the bulk
   `proposicoes-<year>.json`, which needs gzip in `src/http.py` (see below),
   or from the paged API by date and type (about 80 requests a year).
3. **Phase 3: agenda and tramitação**: the Câmara's `eventos` + `pauta` and
   the Senate's monthly agenda as the What's On equivalent, and tramitação
   steps for watched bills (committee, rapporteur, urgency). **Week ahead built 10 October 2026** (branch `parity-week-ahead`, `src/agendas/br.py`, a step of the weekly job): both agendas, matched to bills by number; tramitação steps not yet.
4. **Phase 4: edition and 5CA**: a Portuguese-language or English-language
   edition (Christopher's call), triage, and a Brazilian 5CA from positions
   plus orientations. Divisions are signed by hand, as everywhere.
5. **Phase 5: state assemblies** (below). BUILT 13 October 2026 for ten of
   27 (`docs/brazil-regions-scope.md`).

## Dates that matter

- **4 October 2026: general election, first round** (done); **25 October:
  run-off**. Every deputy and two-thirds of the Senate (54 seats) were up.
  Congress has been in its election recess since early September: the last
  Câmara nominal vote was on 3 September, the last Senate one on 3 September.
- **Lame duck, November-December 2026**: the budget (PLOA 2027) and whatever
  the outgoing majority wants through before February.
- **1 February 2027: the 58th legislature opens.** Under the Câmara's rules
  (RICD art. 105) proposições are archived at the end of a legislature
  unless an author asks within 180 days to revive them: Brazil's version of
  a prorogation fall. The Senate's rule (RISF art. 332) differs. Both need
  confirming before the board treats any bill as dead.
- **Party-switch windows** (the "janela partidária", 30 days in March-April
  of an election year, when deputies may change party without losing the
  seat) are why party is stored per vote.

## State assemblies (later; listed, not probed)

**BUILT 13 October 2026 (branch `states-br`): `docs/brazil-regions-scope.md`.**
`tools/br_states.py` reads ALESP (open-data files: bills, stages, committee
votes with each member's vote), ALMG (its bill search), ALERJ (its Notes
view) and seven SAPL houses (Acre, Alagoas, Amazonas, Paraíba, Piauí,
Rondônia, Tocantins) into `brs_*`, a step of the Brazilian weekly, shown as
a "State assemblies" section of the edition. Paraná is behind reCAPTCHA;
nine assemblies do not answer from the UK; the rest publish no usable list.

26 Assembleias Legislativas plus the Câmara Legislativa do Distrito Federal.
Open-data quality varies widely and there is no aggregator like Open States.
Likely order by salience and data (to be probed): São Paulo (ALESP), Minas
Gerais (ALMG), Rio de Janeiro (ALERJ), Rio Grande do
Sul (ALRS), Paraná (ALEP), Santa Catarina (ALESC), Bahia (ALBA), Goiás
(ALEGO), Pernambuco (ALEPE), Distrito Federal (CLDF), then the rest: Acre,
Alagoas, Amapá, Amazonas, Ceará, Espírito Santo, Maranhão, Mato Grosso, Mato
Grosso do Sul, Pará, Paraíba, Piauí, Rio Grande do Norte, Rondônia, Roraima,
Sergipe, Tocantins. Much of the school-policy fight (Escola sem Partido,
"linguagem neutra" bans, gender in curricula) and many municipal laws sit
here, as Germany's Länder carry part of its ground.

### Chamber layer: debates, speeches and questions (parity layer 5, 10 October 2026)

Built: the Câmara's requerimentos de informação (siglaTipo RIC), classified on the ementa, author and party asked for only when on our ground, `tools/br_chamber.py`, a step of the Brazilian weekly. 449 since 1 August 2026, 15 on our ground. NOT built: speeches. The API gives discursos only per deputy (513 requests a week at about five seconds each, measured 10 October 2026): a Mini-only job of its own if wanted.

**Speeches BUILT 11 October 2026 (branch `gaps-speeches`), within a small budget.** Instead of 513 per-deputy requests: the Câmara's own speech search by date, SitCamaraWS `ListarDiscursosPlenario` (one request for the window: session, phase, speaker with party and UF, the Câmara's index terms and summary), used as a PRE-FILTER; a speech whose summary or index is on our ground is read whole from its page (`internet/sitaqweb/TextoHTML.asp`, one request) and stored only if its own words match (other speakers' interventions and stage notes cut). robots.txt disallows neither path. Measured, 1 August to 11 October 2026: 517 speeches in 10 sessions, 43 pre-filtered, 13 on our ground in their own words (misogyny criminalisation PL 896/2023, the fake-news bill PL 2630/2020, press freedom). 1 to 9 October listed nothing (election). The summaries follow the sitting by days: no live read. Speeches are a second feed of `tools/br_chamber.py`. Sample: `docs/speech-samples/br.md`. A speech whose summary misses our ground is missed.

## Waiting on Chris

1. **Approve, cut or correct the Portuguese terms above**, ideally with a
   Brazilian campaigner's read (the "wrong side of the debate" errors only a
   native reader catches). Nothing is classified by term until then.
2. **Scope questions the terms raise**: is misogyny criminalisation area 7
   (speech) or out? Do **gambling ("bets", casinos, jogos de azar)** and
   **drug decriminalisation (cannabis, STF RE 635659)** belong in the
   Brazilian edition? Both are likely ground for CitizenGO Brazil, and
   neither has an area in the shared taxonomy. Contraception ("pílula do dia seguinte")
   sits at tier 2 in area 1, as the US decision did.
3. **Gzip in `src/http.py`** (an opt-in `Accept-Encoding: gzip` and
   decompression): a shared-module change, so not made here. It turns the
   Câmara's 71 MB bill file into 6 MB and makes phase 2 one download.
4. **Merge and schedule**: the weekly runs only from `main`. Install the
   plist on the Mini once merged; create `HC_BR_WEEKLY` (healthchecks) if
   wanted.
5. **Edition language** for phase 4: Portuguese source text with English
   takeaways (as Germany), or English throughout?
6. **Watchlist review** (`config/watchlist-br.yaml`, 12 bills): add the
   bills CitizenGO Brazil is actually campaigning on.

## Decisions of 10 October 2026 (applied at the countries merge)

Recorded in `docs/country-decisions-2026-10-10.md`. Shared: accents fold and non-ASCII letters are word characters in the filter (X3); member positions are stored for every vote (X15); the AI judge stays off (X16).

Applied on the `countries` branch:

- Term list approved (BR1, BR2 misogyny area 7) and merged into the shared `config/taxonomy-pt.yaml` (`docs/keyword-taxonomy-pt.md`), loaded for this country's code.
- Weekly moved to Saturday 09:30/13:30 UTC (Switzerland and France hold 09:00/13:00).

Later phases and items for Chris (not built at the merge):

- BR3 (gambling) and BR4 (drug decriminalisation) are in scope but the scope proposed no terms or area: they need terms before they match.
- Portuguese source text with English takeaways (BR5): the edition phase.
- Member profiles (handover item 3, built 10 October 2026, branch `parity-profiles`): `profiles/br/` from the store each weekly run (`tools/member_profiles.py br`, src/member_profiles.py): party, chamber, constituency, every recorded position on a vote on our ground as the edition classifies it, verbatim, with the basis of the party at the vote; no verdicts, no DM.

## 5CA and stance sign-off (built 10 October 2026, branch `parity-5ca`)

Phase list: **done** (docs/5ca-notes.md, "The new country editions"). `config/br_stance.yaml` holds 11 bill direction(s) (Claude's drafts from the watchlist) and 7 vote reading(s): 2 with proposed values, 2 procedural, 3 need reading, 0 confirmed. Guide: `docs/5ca-br-readings.md`; confirm with `python3 tools/country_5ca.py --cc br --sign-from-doc --by NAME`. Sheets (`data/5ca/br-5ca-*.csv`) appear only once a reading is confirmed. Waiting on Chris: who signs for Brazil (`config/stance_signers.yaml`).

Which to sign first (11 October 2026, src/shortlist5ca.py): `docs/5ca-br-shortlist.md` ranks the 7 waiting readings (decisive votes on watched bills, close or split votes, a meaning line ready, campaigns and briefs, recent first; procedural, near-unanimous and amendment votes sink) with each one's exact sign-off command, rewritten every Sunday; the weekly stance digest leads with its top 5. Top on 11 October: `camara-2351506-122` (2026-05-28, a vote on the whole text; the decisive one; split MDB, PCdoB, PDT, PP and 5 more (17 against their group)). It confirms nothing.

Posting to Chris (11 October 2026, src/country5ca_post.py, branch `ukp3-5ca-post`): `python3 tools/country_5ca_post.py --cc br [--area N] [--to canvas|dm|both] [--dry-run]` renders each chamber and area's 5CA from CONFIRMED readings only and sends it to Chris alone, as a canvas shared with his user id (never a channel) and/or a DM; a rerun rewrites the same canvas in place (`data/5ca/country-post-state.json`). The Sunday judge job refreshes the canvases whose confirmed readings changed (`--refresh`); with none confirmed it sends nothing.

## Debate packs (built 10 October 2026, branch `camp-debate-packs`)

A manual command, like the UK and German packs; no scheduled job:

    python3 tools/country_debate_pack.py --country br --date YYYY-MM-DD --list
    python3 tools/country_debate_pack.py --country br --date YYYY-MM-DD --item "PL 1904/2024" [--speakers "Name; Name"]
    python3 tools/country_debate_pack.py --country br --date YYYY-MM-DD --find "<words of the title>"
    python3 tools/country_debate_pack.py --pack data/packs/br-<date>-<slug> --onside

It writes `data/packs/br-<date>-<slug>/`: `pack.md` and `checklist.md` in Portuguese (the frame is
translated in `src/debatepack_i18n.py`; titles, names and positions stay the source's own words),
`members.csv`, `pack.json`, and an English `README.md`. It reads the store only (the item through
this country's edition classification, votes by ID), fetches nothing and calls no AI. Members: every member's recorded position on the bill's decisive votes (final, rejection) and on the latest watched or tier-1 votes on the same areas, the split by group, and the members who broke with their group's majority (arithmetic on the record, never a stance).
Agenda slot: read by bill key from the `country_agenda` table (the week-ahead layer, src/agenda.py) once the country's weekly step has read the agenda; until then the pack says the agenda is not collected. Likely speakers: no source here publishes a speakers' list ahead, so they are named by
hand with `--speakers` (matched to the member list) once known. Placements come only from
readings confirmed in `config/br_stance.yaml`; none is confirmed yet, so every pack shows
"a aguardar validação" (awaiting sign-off) and places nobody. See docs/debate-pack-social.md, "New
countries".

## Same-day vote briefs (built 10 October 2026, branch `parity-vote-briefs`)

Handover item 1: a brief for each watched or tier-1 vote, naming the members who voted against their group's majority, one DM to Chris per run, de-duplicated in `data/vote-briefs/br.json` (`src/country_vote_brief.py`, step in `jobs/br-weekly.sh`). Read daily as well (jobs/vote-briefs-daily.sh, 21:40 Mon-Fri and 06:40 Tue-Sat London): the Câmara's API v2 (nominal votes told by the count in their description) and the Senado's vote API. See docs/mac-mini.md, "Vote briefs for the new countries".

## Vote meanings (built 11 October 2026, branch `ukp-meanings`)

What a Yes and a No meant, in English, for every watched and tier-1 vote (src/vote_meanings.py): rules first, then the free session judge in the Sunday editions-session-judge job after the editions' scores, within the same ~100 items a week; stored per division in `vote_meanings`; a person overrides any line in `config/vote-meanings-br.yaml`. Shown in the edition, vote briefs, profiles, debate packs and docs/5ca-br-readings.md. On the store of 11 October 2026: 13 watched or tier-1 votes, 10 with an English rule line, 1 whose rule line quotes the source (offered to the session judge), 2 the rules cannot read. Sample: [docs/vote-meaning-samples/br.md](vote-meaning-samples/br.md).

## Daily sweep of new items (built 11 October 2026, branch `ukp-day-sweep`)

Phase list: **done**. A same-day alert for new bills, motions, questions and agenda points on our ground, watched or tier 1 with the minimum evidence, a step of the daily vote-briefs job (`jobs/vote-briefs-daily.sh`) with one DM to Chris for the vote briefs and the new items together, de-duplicated against the weekly editions, the vote briefs and `data/day-sweep/br.json` (`src/country_day_sweep.py`, `src/day_sweep_sources.py`). Read every daily run: the Câmara's PL, PLP, PEC and PDL presented in the window (API v2, classified on the ementa as the weekly does before a bill's record is read), requests for information, and both houses' pauta. See docs/mac-mini.md, "Daily sweep of new items for the new countries", and `docs/day-sweep-samples/`.

## Vote page, vote tracker and bill timelines (11 October 2026, branch `ukp-vote-pages`)

- `partner_site/br-votes.html` (UK feature parity, `tools/make_country_votes.py`, src/country_votes.py), a step of `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only; Monday's deploy ships it, behind the partner passphrase): the votes on our ground as the edition classifies them, latest 300 listed, each with the store's tally and result in the chamber's words, the split by party or group, who voted against their group's majority (recorded positions with the party at the vote only; the non-attached never counted, #80) and every member's position verbatim, with a member search. Party: the party or group the vote record names at each vote.
- Records only: no vote is labelled for or against our side until its reading in `config/br_stance.yaml` is CONFIRMED; until then the page says "awaiting sign-off" and carries no direction.
- Listed in the multi-country tracker (`partner_site/votes-countries.html`); watched bills in `partner_site/bill-timelines.html` with introduction and the latest stage with its date, as the store keeps them, agenda slots (`country_agenda`) and recorded votes.

Member intelligence: **built** 11 October 2026 (`tools/member_intel.py br`, a step of `jobs/br-weekly.sh`, branch `ukp-member-intel`). The 57th legislature's 320 frentes parlamentares and their members (the 8 on our ground every week, including the Frente Parlamentar Evangélica, em Defesa da Vida e da Família, contra o Aborto e em Defesa da Vida, Católica, Cristã and the LGBTI+ front; the rest an eighth a week), and every deputy's open organ seats from the bulk file `orgaosDeputados-L57` (committees, CPIs, the Mesa). Profiles flag the fronts and committees on our ground (`config/member-intel-groups.yaml`) and show, beside each Câmara position, the orientação de bancada the Câmara published for the deputy's party or federation (`br_orientations`), with followed, differed and free-vote counts. Senators' committees and fronts are not read (the fronts' member lists are the Câmara's).

Attendance: **built** (11 October 2026, branch `ukp2-attendance`) (`tools/country_attendance.py br`, a step of `jobs/br-weekly.sh` after member intelligence): the Câmara's presence register for the year (`eventosPresencaDeputados-<year>.csv`, 9 MB, with `eventosOrgaos` and `eventos`): every committee meeting with presence registered and the plenary's deliberative sessions (solemn and non-deliberative sessions left out); 1,189 sittings and 58,764 marks in 2026, cross-checked against `/eventos/80956/deputados` (64 of 64). The register lists only who was present, so a member's sittings count from the day they joined the committee (`br-orgaos` start dates) and a substitute's are labelled; the plenary counts from the deputy's first recorded presence. Referrals: the tramitações of each bill on our ground (38 bills, 76 links). Shown in profiles and debate packs. The Senate is not read.

## Petitions and consultations, as built (11 October 2026, branch `ukp-petitions-consult`)

- **e-Cidadania ideas: built**, the 500 best-supported open ideas (5 pages; 20,000 supports in four months make a Sugestão Legislativa), with each matching idea's page for its deadline.
- **e-Cidadania public vote on bills: built**, the 300 most-voted bills with SIM and NÃO; shown when a bill on our ground gains 10,000 votes in a week.
- **Brasil Participativo consultations: built** (Decidim GraphQL), standing agency containers left out.
- Pages take 20 to 60 seconds: the step reads at most 15 idea pages a run (`--detail-limit 15`).
- Not covered: the Câmara's enquetes (no listing), Participa+Brasil (closed).

Shared machinery: `src/petitions.py` (one table, `country_petitions`, with signature snapshots and a run log), `src/petition_sources/br.py`, `tools/country_petitions.py br` as a step of `jobs/br-weekly.sh` before the edition. The edition's "Petitions and consultations" section shows items on our ground that are new (the first run is the baseline), crossed a threshold, gained 10,000 signatures or votes in the week, or close within a fortnight, with a "For campaigns" line when an open item is near a threshold, closing or taking responses. `--report` lists every open item on our ground.

## Speech clips (not built, 11 October 2026, branch `ukp-speech-clips`)

The Câmara's videos of legislative activity are CC BY 4.0 (its watermark must stay), so reuse is open, but no Brazilian speeches are stored (speeches not collected: per-deputy cost), so there is nothing to align a clip to. Build when speeches are collected. Recorded in `config/clip-sources.yaml` (status not-built); `tools/country_clips.py pick` refuses with this reason.

Length of service: **built** 11 October 2026 (`tools/member_service.py br`, branch `ukp2-service`): each sitting deputy's entries and exits from the Câmara's `historico`, and each sitting senator's exercises and dated party filiations from the Senado's `mandatos`; each chamber is read separately (a deputy's Senate years are not linked). One request a member, every four weeks, a 25-minute budget (members not reached keep last month's rows). See docs/country-parity-handover.md, section 3c.

## Government consultations and publications (gov_docs, 16 October 2026)

Reader: `src/gov_doc_sources/br.py`, tests `tests/test_gov_docs_br.py`, fixtures `tests/fixtures/gov_docs/br/`. No key needed.

**The Diário Oficial da União is not read.** www.in.gov.br's robots.txt is `User-agent: *` / `Disallow: /` (the guard refuses even its own robots.txt URL). INLABS (inlabs.in.gov.br, the Imprensa Nacional's XML dumps of the DOU) answers "Request Rejected" (a WAF page, support ID quoted in the probe) and needs an account besides. Neither is touched; a GitHub runner would not change a robots.txt refusal.

**Sources used**

- **Federal legislation, Senado Dados Abertos** (`https://legis.senado.leg.br/dadosabertos/legislacao/lista.json?ano=YYYY&tipo=T`, JSON, documented at legis.senado.leg.br/dadosabertos/docs/, already in `src/robots_guard.DOCUMENTED_APIS`): every federal norm with its ementa (the official one-sentence summary) and signature date. Types read: LEI (204 so far in 2026), LCP (13), MPV (64), EMC (1), DEC (numbered decrees). One request per type and year; the previous year too in the first months of a year. doc_type: laws, complementary laws, constitutional amendments and medidas provisórias are `law` (an MP has the force of law from signature; the status says "Medida Provisória"), decrees `regulation`. Not covered: ministries' portarias and resoluções, which only the DOU carries.
- **Brasil Participativo** consultations: mirrored from `country_petitions` (source `bp`, read by the petitions step through the Decidim GraphQL API).

**robots.txt**: legis.senado.leg.br/dadosabertos/ is a documented API (not asked). The norm pages linked (`https://legis.senado.leg.br/norma/<id>`) are not fetched. www.gov.br: `Disallow: /economia/pt-br/internet/*` and form views only.

**Measured, live run 16 October 2026** (scratch store; the laptop store held no `bp` rows, so the petitions step's `bp` source was run into the scratch store first): legislation 151 listed in the window, 3 on our ground, all area 14 (gambling); Brasil Participativo 61 listed, 0 on our ground. About 30 s.

**Examples (on our ground)**: Medida Provisória nº 1.394 de 25/09/2026, "Proíbe a exploração, a oferta, a intermediação e a publicidade de loterias de apostas de quota fixa..." (law, Presidência da República); Decreto nº 13.128 de 28/09/2026, the committee policing illegal fixed-odds betting (regulation); Lei nº 15.480 de 30/07/2026 (law; betting receipts for the Federal Police fund).

## Amendment text: what an emenda vote is ON (19 October 2026, branch `amendtext-latam`)

The country amendment-text design (`src/amendtext.py`, `tools/amendment_text.py`;
see docs/country-parity-handover.md, "What a vote is ON") extended to Brazil,
the first Latin American reader: `src/amendtext_br.py`, a step of
`jobs/br-weekly.sh` after the collector (the GitHub backup runs the same
script), `tools/amendment_text.py --cc br`.

**What it reads.** A Câmara vote whose description names an emenda ("Rejeitada
a Emenda de Plenário nº 85") or is a destaque ("Mantido o texto.", "Rejeitado o
Destaque."), and a Senate vote on "Emenda nº N" to the bill it is recorded
under. The link is by the chambers' own identifiers only: the votação detail
(`/api/v2/votacoes/<id>`: the chair's opening words, `descUltimaAberturaVotacao`,
and `objetosPossiveis`, the proposições that could be put at that sitting) gives
the one EMP / EMC / EMA / EMS of that number, whose `urlInteiroTeor` PDF is read;
a Câmara vote on an emenda to a medida provisória falls back to the Congress's
emendas in the Senate's record of the MPV; a Senate vote uses
`/dadosabertos/processo/emenda?codigoMateria=` (the code stored on the bill, or
`/processo?sigla&numero&ano`). A destaque keeps the chair's words as a text,
whose purpose is only what they quote ("da expressão "..."").

**Not read** (whole texts or blocks, read with the bill): Subemenda Substitutiva
Global, Substitutivo, a Senate "Emenda nº N (Substitutivo)", "Emendas ...
ressalvados os destaques", Proposta de Emenda à Constituição votes.

**Purpose for the ledger gate:** the emenda's operative words, from its LAST
heading before the JUSTIFICAÇÃO (a Câmara paper prints a cover with the bill's
ementa first), 350 characters, plus the JUSTIFICAÇÃO's opening, 300 (the
Spanish reader's rule). Taxonomy-pt for `br`, the collector's own.

**Measured live on the scratch store (sha 6875186d5594, 19 October 2026).**
357 stored votes named a text at first; after excluding the substitutes and a
request that only cited an emenda, 332: 302 Câmara (about 110 emenda votes,
193 destaques) and 30 Senate. All were fetched in one 16-minute run (the
Câmara's API answers slowly: about 3 s a vote, handshake timeouts retried):
**320 read, 12 gaps**, every gap a real one: Emendas do Senado Federal voted in
the Câmara (EMS are not among the Câmara's objects and the Senate's own list
numbers its amendments differently), "Emenda nº N" with no kind and no match,
and a committee emenda to an MPV whose number appears twice in the Congress's
list. Of the 133 emendas read, 122 have a purpose; of the 193 destaques, 42
quote words. No paper was image-only.

**Result: 24 matched in the text, 3 passed the gate, none gained an area it
lacked** (Senate emendas 139 and 147 and Câmara EMP 34 to PL 3626/2023, the
betting law, already area 14). Brazil's nominal emenda votes in this
legislature are mostly fiscal, and the bill already lends the area where an
emenda is on our ground. The 21 gated to review only include the honest
borderline cases the gate is for: EMP 1 to PL 6256/2019 (simple language in
public administration, 2023-12-05) bans "new forms of gender inflection" in
its operative words and names "linguagem neutra" only deep in the
justification, so it stays review only; "censura" in EMP 1 to PRC 86/2025 is
the Chamber's disciplinary "censura escrita"; "inseminação artificial" in EMP
7 to PL 5809/2025 is cattle husbandry. `tools/amendment_text.py --cc br
--report` lists them.

**Cost each week:** the new votes only (a vote is read once; gaps are retried),
within 300 s. The backlog: run `jobs/amendtext-backfill.sh` once with
`AMENDTEXT_CC=br` (about 16 minutes).

## Amendment text, the other Latam parliaments (19 October 2026)

Measured on the same store, for every Latam country whose roll calls are
stored (Bolivia, Honduras and Panama store none):

| Country | Votes naming a separate text | Legitimate machine-readable source of it? |
|---|---|---|
| Chile | Cámara indicaciones (about 1,400 votes) already carry the indicación's own words in the open data (`cl_divisions.text`), and the collector matches them. 544 Proyectos de Resolución and 56 Proyectos de Acuerdo carry only their number | **Read since 20 October 2026, by the legitimate alternative route.** www.camara.cl refuses us (Cloudflare) and opendata.camara.cl has no resolutions, but the BCN's session diaries (datos.bcn.cl SPARQL) read each one's title in full: `src/amendtext_cl.py`, docs/chile-scope.md, "Resolutions and agreements". 476 read, 4 newly flagged |
| Guatemala | 610 of 2,667 votes are "APROBACIÓN DE ENMIENDA POR ADICIÓN ..." | **Gap.** The Congreso publishes no amendment documents; the only record is the session diary, a PDF (robots.txt disallows *.pdf) on a host that refuses the laptop (Incapsula). Re-probed 20 October 2026: no other official copy; a request to the Unidad de Información Pública is drafted (docs/guatemala-scope.md) |
| Dominican Republic | 182 "modificaciones, leídas por Secretaría, propuestas por los diputados ..." | **Built 20 October 2026** (branch `gaps-latam`, `src/amendtext_do.py`): the sitting's acta in the SIL prints the modifications read out before each "Votación NNN"; linked by the session id and the vote number, tallies checked. Actas come two to nine months late (docs/country-parity-handover.md, "Latin American gaps") |
| Mexico | "en lo particular los artículos reservados": the reservas are named by no number | **Built 20 October 2026, GitHub side, unmeasured** (branch `gaps-latam`, `tools/mx_reservas.py`): the Gaceta's Proyecto de Acta narrates each reserva and the reserved-articles vote with its counts; tied by date and tally (docs/mexico-scope.md) |
| Argentina | Senate "EN PARTICULAR" votes on a Título or Artículo of the bill | Not an amendment: the bill's own words, which the bill's classification already reads |
| Peru | about 25 of 51 votes are on mociones (admission, texto sustitutorio) | Not built: the vote's subject is the motion's own summary ("QUE PROPONE CONFORMAR LA COMISIÓN ...") |
| Colombia, Ecuador, El Salvador, Uruguay | Colombia's questions name only the bill; Ecuador's `proposal` already describes the motion or resolution in its own words; El Salvador's votes are on dictámenes and piezas already linked; Uruguay's Diario votes carry no member positions | Nothing to read |

## Constituencies page, 29 October 2026 (branch `br-constituencies`)

`/br/constituencies.html` and `/br/constituencies/<uf>.html`, the UK's
Constituencies page (src/constituencies.py) for the federal edition, as
Canada's (#514) and Australia's (#524): the same styles, hemicycle, side
panel, table and seat-page chart, drawn by `src/br_constituencies.py` and
linked in the sidebar wherever the file exists (`country_site._has`). Chris
asked on 29 October 2026 to "fill all gaps we can".

**The state is the constituency.** The 513 federal deputies are elected by
open-list proportional representation, each of the 27 federative units one
constituency of 8 to 70 seats (Constitution art. 45, Lei Complementar
78/1993). So a state's history is seats per party at each election and the
deputies elected, never a single member's seat: both pages say so. The
senators, the governor and the President's result in the state are majority
races, shown with every candidate (both rounds where there was a second).

**Boundaries** `data/geo/br-uf.geojson` (219 KB, 27 states), from the IBGE's
Malha Municipal 2024 state file (geoftp.ibge.gov.br/organizacao_do_territorio/
malhas_territoriais/malhas_municipais/municipio_2024/Brasil/BR_UF_2024.zip,
14.7 MB, SIRGAS 2000 degrees; robots.txt a 404), by `tools/fetch_boundaries.py
--br`: the pure-Python reader, sinusoidal metres, the topology-aware
simplification at 1,200 m. Run by hand from the Mini (through robots_guard);
the result is byte-identical to the offline `--br-zip` run.

**Collector** `tools/pull_br_seat_results.py` (logic in
`src/br_seat_results.py`, the TSE files' shape in `src/br_tse.py`), a step of
the Brazil weekly after the debate packs. Three zips a year from
cdn.tse.jus.br (robots.txt a 404), 2.5 s apart, not archived, each read into
memory and its all-states CSV streamed:

| File | 2026 (measured from the Mini, 29 October 2026) | Used for |
|---|---|---|
| consulta_cand | 3 MB | the outcome (ELEITO POR QP / POR MÉDIA, SUPLENTE, 2º TURNO), federation |
| votacao_partido_munzona | 23 MB | each party's nominal and list votes for federal deputy |
| votacao_candidato_munzona | 455 MB (6.4 GB of CSV) | each candidate's votes |

summed over every municipality and zone into `br_seat_results` (every
candidate for President, governor and senator; the elected federal deputies
only), `br_seat_parties` (votes, share and seats per party and state) and
`br_seat_events` (one row a year read). Only the ballot name, party,
federation, office, state, votes and outcome are kept: never the CPF, title,
birth date, e-mail or the rest of consulta_cand.

**Counts** (one-off on the Mini into a scratch store): 2026 1,399 result rows
and 611 party rows; 2022 1,327 and 725; 2018 1,461 and 877; 513 federal
deputies each year, the seat sums per state matching LC 78/1993 (SP 70 ... the
eight-seat states). Seats 2026: PL 121, PT 70, União 46, PSD 43,
Republicanos 41, PP 41, MDB 36, Podemos 27. 2022 reads PL 98 (99 on election
night): the TSE's current file, as later rulings left it. 2018: PT 56, PSL 52.

**Cost.** The first run reads three years: 5 min 21 s, 1.15 GB of memory at
most, about 1.5 GB downloaded. 2018 and 2022 are then never read again; 2026
is re-read every run until `SETTLE` (5 January 2027, the President's
inauguration under EC 111/2021, after the diplomas by 19 December), because
the TSE rewrites its files as candidacies are judged: about 480 MB and 105 s
a run until then, nothing after. A refused or unreadable file is a `[gap]`
(feed `br-seat-results`) that keeps the year's rows (exit 3, never the
run's); a year whose files elect fewer than 500 deputies is stored and a gap.
Data health watches `br_seat_events` (re-stamped every run the step
completes); the results tables are exempt (quiet between elections).
`jobs/deploy-tracker.sh` runs it `--if-empty`.

**The pages.** Index: region tabs (Brazil, Norte, Nordeste, Centro-Oeste,
Sudeste, Sul), the map coloured by the party with the most federal deputies
elected in each state (ties marked) or by the governor's party, the 513
seats by party, a panel per state (seats by party, most-voted deputies,
governor, senators, President in the state, the largest party at each
election) and a sortable table. State page: federal-deputy vote share by
party since 2018 (the UK chart), seats per party at each election, the
deputies elected in 2026 by votes, the party votes, and the governor,
Senate and President races. Parties show under the sigla of their day (PSL
and DEM in 2018; 'PC do B' and 'PCDOB' are one party), merged and renamed
parties footnoted (src/br_parties.FORMER). An elected deputy links to their
profile where one sitting Câmara member of that state has the same name
(274 of 513 on the 24 October laptop store; never guessed). The 2026
deputies take their seats on 1 February 2027. About 65 KB for the index and
70-90 KB a state page (2 MB in all). Not used: resultados.tse.jus.br (down
since the 24-25 October outage), the TSE portal's /api/.

## Elections page, 29 October 2026 (branch `br-elections`)

`/br/elections.html`, the UK's Elections page layout for the Brazil edition,
as Canada's (#513) and Australia's (#523): drawn by
`src/country_elections_page.py` (`br_page_html`), linked under Tools before
5CA wherever the file exists (`country_site._has`). Chris asked on 29 October
2026 to "fill all gaps we can".

**Collector** `tools/pull_br_elections.py` (logic in `src/br_elections.py`,
the TSE files' shape in `src/br_tse.py`), a step of the Brazil weekly
(`jobs/br-weekly.sh`, after secondary legislation, at most five minutes).
Three files a year from the TSE's CDN (robots.txt a 404), through
`src/robots_guard` and the project's User-Agent, 2.5 s apart, not archived
(the URL is the provenance; only aggregates are stored):

| File (cdn.tse.jus.br/estatistica/sead/odsele/...) | 2026 size | What we keep | Table |
|---|---|---|---|
| consulta_cand_<year>.zip | 3 MB | each candidacy's ballot name, number, party, office, state and outcome (DS_SIT_TOT_TURNO); never CPF, title, birth date, e-mail, gender, race, education, occupation | seats counted into `br_election_results` |
| votacao_partido_munzona_<year>.zip | 23 MB | votes per party, office, state and round, summed over municipalities and zones (the Chamber's: nominal plus list votes) | `br_election_results` |
| detalhe_votacao_munzona_<year>.zip | 4 MB | electorate, turnout, abstentions, valid, blank and null votes per office, state and round | `br_election_totals` |

Measured on the Mac Mini into a scratch store (29 October 2026): 2026, 2022
and 2018 read in 35 s (102 MB), 5,006 result rows and 461 total rows; a
second run reads 2026 only (30 MB, 12 s). The page is 73 KB. The 2026 files
(rewritten 29 October) carry the second round of 25 October: the President
and six governors (AC, AM, DF, ES, RN, TO). 513 federal deputies elected in
each year; 54 senators in 2026, 27 in 2022, 53 in 2018 (Mato Grosso's
second 2018 seat: Selma Arruda's mandate was annulled and the TSE's file no
longer counts her elected).

**Rules.** A past year is read once; the current cycle every run until
`reread_until` in config/br_elections.yaml (2 January 2027: the diplomação
plus two weeks), then once more, then never. A year's rows are replaced
whole, only when all three files parsed and at least 400 federal deputies
are elected in them (a truncated file is a `[gap]`, feed `br-elections`,
and keeps the rows). Only the ordinary election is counted
(CD_TIPO_ELEICAO 2): the 2022 files also carry a June 2026 supplementary
election. A presidential or gubernatorial candidate's votes are their
party's in votacao_partido (the ballot number is the party's; one candidate
per party in a race); senators are stored by party (two seats a state in
2026, so a party may run two). Data health watches `br_elections` (7 days,
a week's grace); the results and totals are exempt (read once).

**The page.** Coming up: the 2026 cycle's milestones still ahead (the
diplomação, mid-December; the President on 5 January and governors on 6
January 2027 under EC 111/2021; the 58th Legislature from 1 February 2027,
CF art. 57), then the 2028 municipal (1 and 29 October) and 2030 general
elections (6 and 27 October), worked out from the first-Sunday and
last-Sunday rule (`br_tse.polling_days`). Congress has no by-elections
(suplentes fill vacancies): the page says so. Recent results: the
President's two rounds nationally and by state (and abroad), the Chamber's
513 seats and the Senate's seats filled by party, each state's governor with
the run-offs marked. At a glance: 2018, 2022, 2026.

**For Chris: not read in the text this week.** www.planalto.gov.br reset
our connection, the Câmara's LegIn answered 403, and www.tse.jus.br (with its
2026 election calendar) answered 403 Access Denied, so the milestones are
the rules as we know them, marked "check by hand" on the page
(`checked: false` in the config): especially the diplomação date (not
confirmed) and EC 111/2021's 5 and 6 January inaugurations. Not used:
dadosabertos.tse.jus.br at run time (its dataset page was read once, by hand,
for the file paths; /api/ and ?q= are disallowed, Crawl-delay 10),
resultados.tse.jus.br (down, 503).

## Ministers and departments page, 29 October 2026 (branch `br-ministers`)

`/br/ministers.html`, the UK's Ministers page (src/ministers_page.py) for the
federal edition, as Canada's (#512) and Australia's (#522): the same shell,
drawn by `src/country_ministers_page.py` (`BUILDERS["br"]`), linked in the
sidebar's Parliament & Government group wherever the file exists. Chris asked
on 29 October 2026 to "fill all gaps we can".

**Collector** `tools/pull_br_ministers.py` (logic in `src/br_ministers.py`), a
step of the Brazil weekly (`jobs/br-weekly.sh`, after the court rulings). One
request a run, through `src/robots_guard` and the project's User-Agent:

| Request | What (measured from the Mini, 29 October 2026) | Table |
|---|---|---|
| www.gov.br/planalto/pt-br/conheca-a-presidencia/ministros-e-ministras/ministros-1 (robots.txt allows; 138 KB) | 38 posts, each a bold title and the holder's full civil name, in the Planalto's order: 5 ministers of the Presidency, the AGU and the CGU, 31 ministries; "Atualizado em 05/05/2026" | `br_gov_posts` |

**No dates.** The page gives no date of appointment, so a holder first listed
or no longer listed is dated by the weekly read ("the day our weekly read
noticed"), as Canada's parliamentary secretaries; the first read is the
baseline. The Diário Oficial da União would date them, but in.gov.br's
robots.txt is `Disallow: /`: not used. Wikidata is not an approved source.

**Members of Congress.** A minister is joined to `br_members` only when one
person's parliamentary name fits the full civil name (its words in order,
sharing the first or last name, Filho/Júnior/Neto aside): 'Alexandre Padilha'
in 'Alexandre Rocha Santos Padilha'. The page then shows the party and state
the Câmara or the Senate last listed, the profile link and photo. Two
different names that fit are no match, never a guess.

**Rules.** A refused, challenged or unreadable page (or one with under ten
posts) is a `[gap]` (feed `br-ministers`) that keeps the stored rows and marks
nobody gone; exit 3, never the run's. A read shorter than half the open posts
last listed marks nobody gone either. Data health watches `br_gov_posts` (7
days plus a week's grace).

**The page.** Tabs: Presidency, Ministries (AGU and CGU first, as the Planalto
orders them), Recent changes (120 days). Brazil has no shadow cabinet, and
none is shown. The Câmara's and the Senate's government and opposition
leaders are not in the store (the Câmara's `/legislaturas/{id}/lideres` would
give them, with dates): a possible later tab, not built. The President and
Vice-President are not on the Planalto's list and are not shown.
