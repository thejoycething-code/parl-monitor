# Italy: scoping the Parliament monitor

Probed live on 9 October 2026, from the laptop, with the repo's honest UA
and throttle (`src/http.py`); raw responses are in `data/raw/2026-10-09/`
(feeds `it_probe_*` and `it-rollcalls`). Every number below was measured,
not estimated. National Parliament first: the Senato della Repubblica and
the Camera dei Deputati, 19th legislature (from 13 October 2022; it must end
by October 2027). The twenty regional councils are listed at the end, not
probed.

## Decisions (Christopher, 9 October 2026, applied here)

- **Own edition**, to Christopher alone (Slack DM), as the US.
- **Shared taxonomy concept, native terms.** No existing taxonomy file is
  touched. The Italian term list is PROPOSED below; `config/taxonomy-it.yaml`
  is generated only after Christopher approves it. Switzerland is being
  scoped in parallel and shares the language: the list marks which terms are
  Italy-only.
- **National Parliament first**, regions later.
- **Mac Mini first, GitHub Actions as backup.** No new paid services. Nothing
  is ever posted publicly.

## Phase 1: built, 9 October 2026

`tools/it_rollcalls.py` into `it_members`, `it_bills`, `it_divisions` and
`it_votes` (schema in `src/it_store.py`, declared in `db.TABLES`). Both
sources are open and keyless. A full live run into a scratch database, not
the store:

| | Read | On our ground: English taxonomy + watchlist (as shipped) | On our ground: proposed Italian terms + watchlist |
|---|---|---|---|
| Bill readings, both chambers | 5,251 | 23 | 299 |
| Senate votes | 8,338 | 40 | 80 (on 8 bills) |
| Camera votes | 19,812 | 88 | 281 (on 12 bills) |
| Senators (with group spells) | 212 | | |

Bills and votes took **86 seconds**. Positions are a second pass, only for
the votes on our ground: a test pass fetched **377 votes' positions in 17
minutes** (127,175 positions, one gap: an Openpolis TLS timeout), about 2.7
seconds a vote. The weekly job's 45-minute budget stops the first run
cleanly and the next one carries on.

- **Positions only for votes on our ground.** The 19th legislature holds
  about 1.57 million Senate positions (counted by SPARQL) and 9.57 million
  Camera positions (Openpolis's own count). Storing them all would add tens
  of MB to an 895 MB store for votes nobody reads. A division on our ground
  with `positions_fetched = 0` is fetched on the next run, so when the
  Italian terms land and `--reclassify` brings older votes onto our ground,
  their positions follow by themselves.
- **Group per vote.** Italian members change group often; `it_votes.grp` is
  the group at the vote (Senate: from dated group spells; Camera: as
  Openpolis gives it on the vote).
- **Keyed on the chambers' own numbers.** Bills by reading (`19/C.887`,
  `19/S.824`; one bill, two readings, linked by the Senate's `id_ddl`),
  votes by the chambers' own IDs (`senato-19-232-24`,
  `camera-vs19_147_041`). Never titles: a dozen bills are titled "Modifica
  all'articolo 12 della legge 19 febbraio 2004, n. 40".
- **Scheduled Mini-first** (see "The weekly job"). Not yet running: GitHub
  schedules only from main, and the Mini records its slot only for main.

## The finding that shapes everything

**The English taxonomy is blind to Italian, exactly as it was to German.**
`config/taxonomy.yaml` v1.17, unchanged, over the whole 19th legislature:

| Text | Items | English matches |
|---|---|---|
| Bill titles, both chambers | 8,411 (3,160 Camera + 5,251 Senate records) | **0** |
| Bill titles + TESEO subject terms | 5,251 readings | 6, every one a false cognate: "Islamis*" matching the TESEO term ISLAMISMO, which means Islam |
| Senate votes (with their bill) | 8,338 | **0** |
| Camera votes (with their bill) | 19,812 | **0** |

So nothing reaches our ground today except through
`config/watchlist-it.yaml`, which carries 17 flagship bill readings by key
until the Italian terms are approved (it is what the 23 bills and 128 votes
in the "as shipped" column are).

**The proposed Italian terms** (below), run over the same data:

- **Bills: 299 of 5,251 readings** on titles + TESEO general terms. By
  area: abortion 18, assisted dying 21, gender medicine 1, conversion
  practices 1, sex-based rights 92, parental rights 27, free speech 10,
  religion 35, marriage and family 66, surrogacy and embryology 30,
  prostitution and trafficking 23, organ donation 5. The terms alone catch
  every one of the 17 watchlist bills.
- **Votes: 281 Camera votes on 12 bills and 80 Senate votes on 8 bills.**
  The voted bills on our ground are the surrogacy universal-crime law
  (C.887 voted 26 July 2023; S.824 with S.163, S.245 and S.475, voted
  16 October 2024), parents' consent to sex education in schools (C.2423,
  S.1735), violence against women and the femicide offence (C.1294,
  C.2528, S.92, S.1433), the femicide inquiry (C.640, S.93), minors in
  care (C.1866), three Church agreements (C.2307, C.2759, C.2775) and the
  Romanian Orthodox intesa (C.2396), the sexual-violence offence
  (article 609-bis, C.1693), the antisemitism bills (S.1004 and six examined with it), one
  assisted-dying vote (S.104) and a maternity and paternity bill (C.2228).
- **Precision**, a random sample of 40 bill hits read by hand: about 30 are
  plainly ours. The misses come from omnibus decrees and loose words, and
  four were fixed in the draft before these counts: "edifici di culto" (a
  reconstruction law), "scuole autorizzate" (a school decree), "cellulari"
  (it means cell cultures too: it put the lab-grown meat ban, 111 votes,
  on our ground) and "caporalato" (farm-labour exploitation, 152 votes on
  two decrees). Triage sees every tier-2 hit, as everywhere else.
- **One honest miss found and fixed in the draft**: "teorie del gender"
  (C.1885) and "aiuto medico alla morte volontaria" (S.1597) matched nothing
  in the first cut.

### Why TESEO matters, and why only half of it

The Senate's library indexes every bill of BOTH chambers with TESEO, a
controlled thesaurus, at two levels: the bill as a whole ("Generale", 15,574
terms in the 19th) and article by article ("Articoli", 61,104). The general
terms add real recall: ABORTO, EUTANASIA, FECONDAZIONE ARTIFICIALE, SESSO
DELLE PERSONE E SESSUALITA', EDUCAZIONE SESSUALE, LIBERTA' RELIGIOSA,
PORNOGRAFIA, TRAPIANTI E PRELIEVI DI ORGANI. **The article terms are the
omnibus trap**: with them, a single budget law (C.1627) put 243 Camera votes
on our ground, and decree after decree followed on "confessioni religiose"
or "Santa Sede" in one article. Phase 1 reads the general level only. The
same lesson as the US NDAA: the vote that matters is the amendment, not the
bill.

## What Italy publishes

### Senato: dati.senato.it/sparql. Works today, open, no key

- **Virtuoso SPARQL endpoint**, JSON results, answers in 1 to 4 seconds.
  No rate-limit headers seen; we throttle to one request per 0.2 s as
  everywhere. The data is current: the newest sitting is 8 October 2026,
  the newest vote 7 October.
- **Bills (osr:Ddl): every reading of the legislature in both chambers**,
  5,251 records (3,159 Camera "C." readings, 2,092 Senate "S." readings),
  with title, short title, nature, presenters, status and date, law number,
  and the bill's ID across readings (`idDdl`: C.887 and S.824 are 52307).
  This is the bill layer for the Camera too.
- **Votes (osr:Votazione): 8,338** in the 19th, each with result, totals,
  sitting and date, the bill it was on (`osr:oggetto` to `osr:relativoA`,
  7,753 votes; 504 have no object: procedure), and **every senator's
  position** as separate predicates (favorevole, contrario, astenuto,
  presenteNonVotante, richiedenteNonVotante, inCongedoMissione). Absent
  senators are on no list. 5,522 of the votes are amendments ("Em. 1.1").
- **Senators**: 212 in the 19th, with dated group spells and the group's
  short name.
- **Questions (osr:SindacatoIspettivo)**: 6,840 in the 19th, the newest
  8 October 2026; each record has type, number, date, presenters and a
  link to the text on senato.it, no text itself. Not built.
- **Speeches (osr:Intervento)**: 304,487 across all legislatures, linked
  from each senator. Not built.
- **Quirks**: a result is capped at **10,000 rows**, and an ORDER BY with an
  OFFSET past that cap returns **HTTP 500**, so the collector cuts every
  large query into ranges of a numeric field (bill ID, sitting number) and
  treats a full answer as a gap. Some titles carry raw control characters
  that strict JSON refuses. The same resource is often typed twice, which
  doubles any non-DISTINCT join. TESEO writes accents as apostrophes
  (LIBERTA'), which the collector folds back (libertà) before matching.
- **www.senato.it** itself answered **HTTP 202 with an empty body**: a bot
  challenge. Not used, and not needed.

### Camera: dati.camera.it/sparql. Official, but unreliable today

- **HTTP 502 from 03:54 to at least 05:00** London time, on every query
  including the trivial one, with our UA, with curl's default and by POST.
  The linked-data pages (LodView) returned 500 in the same window. It was
  **back at 05:59**.
- When up, it has **19,673 votes** in the 19th (DISTINCT; 40,091 without,
  because every resource is typed twice), newest **6 October 2026**, two
  days behind Openpolis. Each vote has totals, final or not, secret or
  not, a link to the act voted (`rif_aic`, so an order of the day points at
  its bill), and per-member votes as `ocd:voto` records with the deputy's
  persistent Camera ID (`d302422_19`), group and position.
- **The download portal** (`dati.camera.it/it/download`) sits behind a
  **reCAPTCHA** ("One More Step"). We do not pass bot checks.
  `documenti.camera.it` answered 403.

### Openpolis: the Camera's votes. Works today, open, no key

- `service.opdm.openpolis.io/api-openparlamento/v1/19/`, the API behind
  parlamento19.openpolis.it (Fondazione Openpolis, a civic-tech
  foundation). Found in the site's own JavaScript; not advertised as a
  public API, no key, no rate-limit headers.
- `votings/?branch=C`: **19,812 Camera votes**, newest 8 October 2026,
  500 a page in 0.7 s. Identifiers are the Camera's own (`vs19_723_001`),
  so a later switch to dati.camera.it re-keys nothing.
- `votings/<id>/`: one vote with **every deputy's position** (AYE, NO,
  ABST, ABSE, MIS, PRES, SEC), group per vote, totals; 2 to 4 s a call.
- Also bills (5,252, titles only, 500 a page in 17 s), memberships (627),
  persons (682), government decrees (146), key-vote events (888).
- **Quirks**: a vote is listed the next morning with its totals but every
  member at "SEC" (secret) until the Camera's record arrives (vs19_723_001,
  a public final vote): the collector holds those back and retries.
  Member slugs carry the birth date and read "...-none" when it is unknown,
  so members are keyed on the numeric membership ID. A bill's
  `date_presenting` differs between the list and the detail (C.2628).
  Openpolis's Senate votes (8,034) are fewer than the Senate's own 8,338;
  the Senate is read from its own endpoint.
- **Since 2025 the Camera's amendment titles name no bill** ("EM 19.7 -
  Votazione"). The collector takes the bill from the nearest titled vote
  of the same sitting (forward for amendments and articles, backward for a
  final vote) and flags it `bill_inferred`: 12,670 Camera votes name their
  bill, 3,963 are inferred, 3,179 (motions, resolutions) have none.

### Not probed or not available

- **Agenda**: neither SPARQL endpoint carries the forward agenda.
  Openpolis has `events` (key votes, after the fact). The chambers'
  weekly calendars are HTML on camera.it and senato.it (senato.it refuses
  us). Phase 2.
- **Petitions**: Parliament receives petitions (Senate "petizioni"), and
  citizens' initiative bills are in the bill data (S.1597 is one);
  no e-petition system to probe.
- **Committees**: Senate committee sittings are in SPARQL (74,944
  SedutaCommissione). Not built.

## Proposed Italian terms (awaiting Christopher)

A first draft by Claude, measured above, not read by an Italian campaigner.
Convention as in the other files: tier 1 auto-includes, tier 2 goes to
triage; `*` is a stem; all-caps terms match case-sensitively; "with" needs
company in the same text, "without" is a veto. **[IT]** marks an
Italy-only term (a statute, institution or Italian label); unmarked terms
are plain Italian and should merge with a Swiss Italian list. Area 11 is
collated, never campaigned.

Italian matching traps: elisions ("dell'aborto", "l'eutanasia") are
handled by the filter's word boundaries; accented endings must be spelled
with the accent (identità, libertà); bare numbers ("194", "40") are never
terms, only "legge 194" and the full citation; the verb "si tratta" means
"tratta" alone can never be a trafficking term; "adozione" alone means
adoption of a measure; "concordato preventivo" is insolvency law, so
"Concordato" needs church company.

**1. Abortion.** Tier 1: aborto, aborti, abortiv\*, interruzione volontaria
di/della gravidanza, interruzioni volontarie di gravidanza, IVG, legge 194
[IT], legge n. 194 [IT], legge 22 maggio 1978, n. 194 [IT], 194 del 1978
[IT], 194/1978 [IT], RU486, RU 486, mifepristone, tutela della vita
nascente, vita nascente, diritti del concepito, capacità giuridica del
concepito, riconoscimento del concepito, nascituro, nascituri, Movimento
per la vita [IT], centri di aiuto alla vita [IT], battito cardiaco fetale,
vita umana, sepoltura dei feti. Tier 2: obiezione di coscienza (with
gravidanza, aborto, 194, ginecolog\*, interruzione), consultori familiari,
consultorio familiare, salute riproduttiva, diritti riproduttivi, salute
sessuale e riproduttiva, sepoltura (with feti, prodotti abortivi, prodotti
del concepimento), diagnosi prenatale, aborto spontaneo, parto in
anonimato, culle per la vita.

**2. Assisted dying.** Tier 1: suicidio assistito, suicidio medicalmente
assistito, morte volontaria medicalmente assistita, morte medicalmente
assistita, morte volontaria, aiuto al suicidio, eutanasia (without
animali, animale, animali di affezione, equini, cani, gatti: TESEO files
animal euthanasia under the same word), fine vita, fine della vita,
trattamenti di fine vita, disposizioni anticipate di trattamento,
testamento biologico, legge 219/2017 [IT], legge 22 dicembre 2017, n. 219
[IT], articolo 580 del codice penale [IT], art. 580 c.p. [IT], sedazione
palliativa profonda, suicidio (with assistito, medicalmente, 580, aiuto,
eutanasi\*). Tier 2: cure palliative, terapia del dolore, hospice,
accanimento terapeutico, consenso informato (without scolastic\*, scuola,
scuole, studenti, alunni), dignità del morente, prevenzione del suicidio.

**3. Gender medicine and children.** Tier 1: triptorelina, bloccanti della
pubertà, bloccanti puberali, blocco puberale, disforia di genere,
incongruenza di genere, transizione di genere (with minori, minorenni,
adolescenti, bambini, età evolutiva), percorsi di affermazione di genere
(with minori, minorenni, adolescenti), detransizione. Tier 2: identità di
genere (with minori, minorenni, adolescenti, bambini, età evolutiva,
farmac\*), terapia ormonale and trattamenti ormonali (with minori,
adolescenti, genere).

**4. Conversion practices.** Tier 1: terapie/terapia di conversione,
terapie/terapia riparativa/e, pratiche di conversione, pratiche volte a
modificare l'orientamento sessuale, terapie volte alla conversione,
conversione dell'orientamento sessuale. Tier 2: orientamento sessuale
(with conversione, riparativ\*, modificare, reprimere).

**5. Sex-based rights.** Tier 1: identità di genere, omotransfobia,
omobitransfobia, omolesbobitransfobia, rettificazione di/dell'attribuzione
di sesso [IT], legge 164/1982 [IT], legge 14 aprile 1982, n. 164 [IT],
carriera alias [IT], transgender, transessual\*, non binari\*, Convenzione
di Istanbul, ddl Zan [IT], atlete transgender, sesso biologico, sesso delle
persone e sessualità [IT, TESEO]. Tier 2: femminicidio, femminicidi,
violenza di genere, linguaggio di genere, linguaggio inclusivo, schwa,
LGBT\*, LGBTQ\*, orientamento sessuale, parità di genere, quote rosa, sport
femminile, Pride, relazioni di genere [TESEO], parità tra sessi [TESEO].

**6. Parental rights and education.** Tier 1: educazione sessuale,
educazione sessuo-affettiva, educazione all'affettività, educazione
affettiva, educazione sentimentale, educazione alle relazioni, ideologia
gender, ideologia di genere, teorie del gender, teoria del gender, teorie
gender, gender nelle scuole, istruzione parentale, scuola parentale,
scuole parentali, homeschooling, libertà di scelta educativa, libertà
educativa, consenso informato preventivo, primato educativo. Tier 2:
consenso informato (with scuola, scuole, studenti, alunni, genitori,
famiglie), scuole paritarie [IT], parità scolastica [IT], buono scuola,
patto educativo di corresponsabilità [IT], smartphone (with scuola, scuole,
minori, alunni, divieto), cellulari (with scuola, scuole, classe, studenti,
alunni; without colture),
social network (with minori, minorenni, anni, età, scuola), verifica
dell'età (with minori, pornografi\*, online, piattaform\*), age
verification, parental control, potestà genitoriale, responsabilità
genitoriale, diritto dei genitori, scuole private.

**7. Free speech, privacy and civil liberties.** Tier 1: libertà di
espressione, libertà di manifestazione del pensiero, libertà di pensiero,
libertà di stampa, reati/reato di opinione, Digital Services Act,
regolamento sui servizi digitali, chat control, legge Mancino [IT],
crittografia end-to-end, trattato pandemico, accordo pandemico,
Regolamento sanitario internazionale. Tier 2: censura (with web, internet,
online, piattaform\*, social, opinion\*, espressione), hate speech,
discorso/discorsi d'odio, incitamento all'odio, disinformazione, fake news,
fact-checking, riconoscimento facciale, data retention, conservazione dei
dati di traffico, identità digitale, euro digitale, OMS (with pandemi\*,
sanitario internazionale, sovranità), deepfake.

**8. Freedom of religion.** Tier 1: libertà religiosa, libertà di
religione, libertà di culto, cristiani perseguitati, persecuzione dei
cristiani, persecuzione/i religiosa/e, minoranze religiose, minoranze
cristiane, crocifisso, insegnamento della religione cattolica [IT], ora di
religione [IT], vilipendio della religione, offese a una confessione
religiosa [IT], intese con le confessioni [IT]. Tier 2: otto per mille
[IT], 8 per mille [IT], luoghi di culto, confessioni religiose, Santa Sede,
Concordato (with Santa Sede, Chiesa, Stato e Chiesa, Vaticano) [IT], Patti
lateranensi [IT], moschee, moschea, antisemitismo, islamofobia,
cristianofobia, obiezione di coscienza, enti ecclesiastici, simboli
religiosi, velo integrale, burqa, macellazione rituale, rapporti tra Stato
e Chiesa, minoranze etniche e religiose [TESEO], insegnamento della
religione nelle scuole [TESEO], ecclesiastici e ministri del culto
[TESEO]. (Antisemitism is tier 2 pending the US scope decision: seven
Senate antisemitism bills are examined together.)

**9. Marriage and family.** Tier 1: unioni civili, unione civile, legge
Cirinnà [IT], matrimonio egualitario, matrimonio tra persone dello stesso
sesso, matrimonio omosessuale, stepchild adoption, adozione del figlio del
partner, famiglia naturale, famiglia fondata sul matrimonio, natalità,
denatalità, inverno demografico, quoziente familiare, assegno unico
universale [IT], matrimoni/o forzati/o, matrimoni precoci, poligamia.
Tier 2: adozioni internazionali, adozione di/dei minori, affido (with
minori, familiare, figli, minorenni), affidamento di minori, affidamento
condiviso, alienazione parentale, congedo/i parentale/i, bonus bebè [IT],
genitorialità, potestà dei genitori, diritto di famiglia, cessazione del
matrimonio, matrimonio religioso, politiche familiari, politiche per la
famiglia, genitore 1, divorzio, separazione personale dei coniugi,
famiglie numerose, conciliazione vita-lavoro.

**10. Surrogacy and embryology.** Tier 1: maternità surrogata,
surrogazione di maternità, gestazione per altri, GPA, utero in affitto,
reato universale [IT], procreazione medicalmente assistita, PMA, legge n.
40 [IT], legge 19 febbraio 2004, n. 40 [IT], fecondazione eterologa,
fecondazione assistita, fecondazione artificiale, embrioni, embrione,
crioconservazione, editing genetico, clonazione. Tier 2: legge 40 [IT],
trascrizione (with nascita, figli, coppie omogenitoriali, due madri, due
padri, estero), coppie omogenitoriali, riconoscimento dei figli, diagnosi
preimpianto, gameti, donazione di ovociti, cellule staminali embrionali.

**11. Migration (collated).** Tier 1: immigrazione, immigrazione
clandestina, protezione internazionale, richiedenti asilo, centri di
permanenza per il rimpatrio [IT], Protocollo Italia-Albania [IT], flussi
migratori, cittadinanza. Tier 2: CPR [IT], rimpatri, sbarchi, ius scholae,
ius soli, permesso di soggiorno, ONG.

**12. Prostitution, trafficking and sexual exploitation.** Tier 1:
prostituzione, legge Merlin [IT], sfruttamento sessuale, tratta di/degli
esseri umani, pornografia (without tutela degli animali, reati contro gli
animali), pornografic\*, pedopornografi\*, materiale pedopornografico, abusi
sessuali su minori, adescamento di minori, revenge porn, diffusione
illecita di immagini o video sessualmente espliciti [IT, art. 612-ter],
sextortion, turismo sessuale, case chiuse [IT], modello nordico. Tier 2:
lavoro sessuale, sex worker, violenza sessuale, riduzione in schiavitù,
deepfake (with sessual\*, nud\*, pornografi\*). Not "caporalato": it is
farm-labour exploitation, and it put two labour decrees on our ground.

**13. Organ donation.** Tier 1: donazione di/degli organi, trapianto/i di
organi, prelievo di organi, silenzio-assenso and silenzio assenso (with
organi, donazione, trapiant\*: alone it is administrative law), donazione
del corpo, commercio di organi, traffico di organi. Tier 2: trapianti,
trapianto, Centro nazionale trapianti [IT], morte cerebrale, accertamento
della morte, donatori (with organi, tessuti, trapiant\*: alone it is blood
donors), donatori di organi.

**Global exclusions** (never terms alone): genere, famiglia, scuola, vita,
salute, minori, religione.

**For the Swiss Italian list**: the unmarked terms carry over; the Swiss
statutes differ (abortion is article 119 of the Swiss Criminal Code, not
Law 194; same-sex marriage passed by referendum in 2021, "matrimonio per
tutti"; registered partnership is "unione domestica registrata"; assisted
suicide is article 115 CP), so every [IT] term needs a Swiss counterpart,
not a copy.

## Phase plan

1. **Phase 1 (built, this branch)**: bills of both chambers with TESEO
   general terms, Senate votes and Camera votes, positions on our ground,
   senators with group spells, watchlist by key. Runs with the English
   taxonomy plus the watchlist until the Italian file exists.
2. **Phase 1b (after Christopher's yes)**: generate `config/taxonomy-it.yaml`
   from the approved list (a `docs/keyword-taxonomy-it.md` source and
   `tools/generate_taxonomy.py --lang it`, as Germany), dispatch the weekly
   with reclassify, prune the watchlist. Then the **Italy edition**
   (`tools/it_monitor.py --edition --dm`, as the US and Australia) and the
   judge (spend needs a yes).
3. **Phase 1c: amendments and orders of the day.** 5,522 Senate votes and
   most Camera votes are amendments or orders of the day whose text says
   what they do; the Senate's osr:Emendamento (770,950 across all
   legislatures) and the Camera's `rif_aic` acts are where a vote's own
   subject lives. This, not the bill title, separates the abortion amendment
   from the rest of a decree (the omnibus problem above).
4. **Phase 2**: questions (6,840 Senate questions in the 19th; Camera via
   SPARQL when it answers), committee sittings, the agenda. **Week ahead built 10 October 2026** (branch `parity-week-ahead`, `src/agendas/it.py`, a step of the weekly job): the Camera's monthly Assembly calendar (Accept: text/html, which camera.it needs); the Senate refuses us, and committee convocations are not read.
5. **Phase 3**: the Italian 5CA (positions are already stored per group per
   vote; first signers and co-signers are in both sources).
6. **Phase 4: the twenty regional councils** (below).

## The weekly job

`jobs/it-weekly.sh` runs `tools/it_rollcalls.py --budget-seconds 2700`
(exit 3 means "stored what it could, with gaps": still published). Two
callers:

- **Mac Mini, first**: Saturdays 01:00 London,
  `ops/launchd/net.citizengo.parlmonitor.it-weekly.plist` calling
  `tools/mini_run.sh it-weekly`; the script publishes the raw archive and
  the store itself, as `mini_run.sh` requires. Install after merge to main:
  `cp ops/launchd/net.citizengo.parlmonitor.it-weekly.plist ~/Library/LaunchAgents/`
  then `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.it-weekly.plist`.
- **GitHub Actions, backup**: `.github/workflows/it-weekly.yml`, Saturdays
  01:00 and 02:00 UTC, behind `mini-check` with `job: IT_WEEKLY` and a
  200-minute grace (01:00 London is 00:00 UTC in summer), then the
  same-day retry gate. There the script runs with `IT_PUBLISH=false` and
  the workflow publishes in its own "Publish the raw archive" and "Publish
  the store" steps, as the repo's guard tests require. A hand dispatch can
  reclassify first (`IT_RECLASSIFY`).
- Watched by the failure alert (`alert.yml`) and `tools/coverage.py`: bills
  and members weekly (both are re-read whole), divisions a month plus a
  month's grace (recesses).

Since 12 October 2026 the job also reads the Senate's amendment texts
(`tools/it_senato_amendments.py`, its own 5-minute budget, after the
regional councils): see "Senate amendment texts" below.

## Shared files touched (for the merge of the 13 country branches)

- `src/db.py`: four names added to `TABLES` (`it_members`, `it_bills`,
  `it_divisions`, `it_votes`) and two lines in `init_db` calling
  `it_store.ensure_schema`.
- `tools/coverage.py`: one `PIPELINES` entry ("Italy weekly"), three `FEEDS`
  rows, one `PIPELINE_FEEDS` entry, one `AWAITING_FIRST_RUN` entry.
- `.github/workflows/alert.yml`: one line, `"Italy weekly"`.
- `tests/test_db_state.py`: the plain-HTTP lint now also skips a URL
  inside SPARQL's angle brackets (`<http://dati.senato.it/osr/>`), as it
  already skipped XML namespaces in braces. The Senate's IRIs are
  identifiers in the http scheme; the endpoint itself is fetched over
  https.

Everything else is Italy's own: `src/it_store.py`, `tools/it_rollcalls.py`,
`config/watchlist-it.yaml`, `tests/test_it_rollcalls.py`,
`tests/fixtures/it/`, `jobs/it-weekly.sh`, the plist,
`.github/workflows/it-weekly.yml` and this file. `docs/mac-mini.md` is not
edited; the job table there can take its line at merge time.

## Regions (later, not probed)

Twenty regional councils (consigli regionali), five with special statute:
Abruzzo, Basilicata, Calabria, Campania, Emilia-Romagna, Friuli Venezia
Giulia (special), Lazio, Liguria, Lombardia, Marche, Molise, Piemonte,
Puglia, Sardegna (special), Sicilia (special: the Assemblea regionale
siciliana), Toscana, Trentino-Alto Adige/Südtirol (special: the regional
council plus the two provincial councils of Trento and Bolzano, the latter
partly in German), Umbria, Valle d'Aosta (special, partly French), Veneto.
Regional law matters on our ground (background, not probed): assisted
dying (Toscana's 2025 regional law), the consultori and the pro-life
associations admitted to them, school and family policy. Each council publishes its
own way; no aggregator was probed.

**IT3 BUILT 12 October 2026 (branch `regions-it`)**: see
[italy-regions-scope.md](italy-regions-scope.md). Lombardia, Campania, Marche
and the Provincia autonoma di Trento are read weekly (`tools/it_regions.py`,
`it_reg_acts`) into a "Regional councils" section of the Italian edition;
the other sixteen councils are listed there with the reason each is not.
Lazio and Toscana added 28 October 2026 (their councils' public JSON APIs),
so six councils are read and fourteen are not.

### Chamber layer: debates, speeches and questions (parity layer 5, 10 October 2026)

NOT built. The Senate's SPARQL endpoint (questions as osr:SindacatoIspettivo, speeches as osr:Intervento) answered 403 to every query from the laptop and from the Mac Mini on 10 October 2026, simple ones included; the Italy weekly's own Senate position queries were refused the same way in its last run (gaps in its log). Adding queries to a host that is refusing us would make it worse: ask the Senate's open-data office, or wait for the 403s to clear, before building questions or speeches. (22 October 2026: the Senate's webmaster replied that our address was never blocked, their bot control having refused many connections from Google's subnets; keep the rate low. See "The Senate as the primary source again" below.)

## Waiting on Chris

1. **Approve, cut or correct the Italian term list** above (ideally with an
   Italian campaigner's eye on the [IT] terms and the guards). Nothing is
   generated until then; the collector reads `config/taxonomy-it.yaml` the
   moment it exists.
2. **Openpolis as the Camera source.** It is a third party's undocumented
   API (the one its own site uses), keyless and current, but with no
   published terms of use for automated reading. Options: keep it, ask
   Openpolis, or switch the Camera to dati.camera.it/sparql, which was down
   for at least an hour this morning, runs two days behind, but is official
   and carries the deputies' persistent IDs. A switch keeps every vote key;
   Camera member keys would change.
3. **Scope questions carried over from the US**: antisemitism (seven
   Senate bills examined together), and whether the femicide and gender-violence bills
   (area 5, tier 2, the largest single group of hits) belong on our ground.
4. **Merge to main** when ready (this branch is pushed, not merged), then
   install the plist on the Mini.
5. **The edition and the judge** (phase 1b): the judge spends money, so it
   needs your yes as the US one did.
6. **Regions**: when, and in what order. Four built 12 October 2026 (IT3);
   the order for the rest is in docs/italy-regions-scope.md.

## Decisions of 10 October 2026 (applied at the countries merge)

Recorded in `docs/country-decisions-2026-10-10.md`. Shared: accents fold and non-ASCII letters are word characters in the filter (X3); member positions are stored for every vote (X15); the AI judge stays off (X16).

Applied on the `countries` branch:

- Term list approved (IT1); `config/taxonomy-it.yaml` generated and loaded for `it`.
- X15: positions now read for every vote, our ground first.

Later phases and items for Chris (not built at the merge):

- Phase: dati.camera.it SPARQL as the Camera's backup source, or main when quicker (IT2). BUILT 10 October 2026 (branch `parity-phases-a`): see "IT2, as built" below.
- Phase: regional councils after national (IT3). BUILT 12 October 2026 (branch `regions-it`) for four councils: see docs/italy-regions-scope.md.
- Member profiles (handover item 3, built 10 October 2026, branch `parity-profiles`): `profiles/it/` from the store each weekly run (`tools/member_profiles.py it`, src/member_profiles.py): party, chamber, constituency, every recorded position on a vote on our ground as the edition classifies it, verbatim, with the basis of the party at the vote; no verdicts, no DM.

## IT2, as built (10 October 2026, branch `parity-phases-a`)

Inside `tools/it_rollcalls.py`; `IT_CAMERA_SOURCE` chooses `auto` (default),
`openpolis` or `camera`.

- **Vote keys never change**: both sources carry the Camera's own vote ID
  (`camera-vs19_723_001`), and dati.camera.it's description and title give
  Openpolis's title, so the bill inference reads the same text. A vote
  already stored keeps its stored title.
- **The list**: Openpolis first; if it refuses its first page, the same
  window from dati.camera.it, month by month (two FILTERs: the Camera's
  firewall rejects `&&` with `<`).
- **Positions, "main when quicker"**: dati.camera.it answers a vote's
  positions in about 0.3 s against Openpolis's 2 to 4, but records the
  absent and those on mission alike. So votes on our ground read Openpolis
  first (it keeps mission apart), and the X15 backlog off our ground reads
  dati.camera.it first; each falls back to the other, and a vote Openpolis
  still shows all 'SEC' is taken from the Camera. `positions_source`
  records which.
- **Members**: the Camera's deputies are matched to the Openpolis keys by
  name, then by surname within the group (all 399 of vs19_147_041 matched;
  the two disagreed on one position, the sitting's president), and the
  Camera's ID is kept in `it_members.camera_id`; an unmatched deputy is
  keyed `CD:<Camera ID>`, never guessed.
- **Measured live**: the list for 16 September to 8 October 2026, 157
  votes, in one second; five votes' positions in five seconds.

## 5CA and stance sign-off (built 10 October 2026, branch `parity-5ca`)

Phase list: **done** (docs/5ca-notes.md, "The new country editions"). `config/it_stance.yaml` holds 15 bill direction(s) (Claude's drafts from the watchlist) and 137 vote reading(s): 9 with proposed values, 1 procedural, 127 need reading, 0 confirmed. Guide: `docs/5ca-it-readings.md`; confirm with `python3 tools/country_5ca.py --cc it --sign-from-doc --by NAME`. Sheets (`data/5ca/it-5ca-*.csv`) appear only once a reading is confirmed. Waiting on Chris: who signs for Italy (`config/stance_signers.yaml`).

Which to sign first (11 October 2026, src/shortlist5ca.py): `docs/5ca-it-shortlist.md` ranks the 137 waiting readings (decisive votes on watched bills, close or split votes, a meaning line ready, campaigns and briefs, recent first; procedural, near-unanimous and amendment votes sink) with each one's exact sign-off command, rewritten every Sunday; the weekly stance digest leads with its top 5. Top on 11 October: `senato-19-423-1` (2026-06-03, a motion to reject the text; the decisive one; contested: 88-59). It confirms nothing.

Posting to Chris (11 October 2026, src/country5ca_post.py, branch `ukp3-5ca-post`): `python3 tools/country_5ca_post.py --cc it [--area N] [--to canvas|dm|both] [--dry-run]` renders each chamber and area's 5CA from CONFIRMED readings only and sends it to Chris alone, as a canvas shared with his user id (never a channel) and/or a DM; a rerun rewrites the same canvas in place (`data/5ca/country-post-state.json`). The Sunday judge job refreshes the canvases whose confirmed readings changed (`--refresh`); with none confirmed it sends nothing.

## Senate amendment texts (built 12 October 2026, branch `senato-amendments`)

Chris, 12 October 2026: "Yes, build it". senato.it refuses us with a bot
check, so the 34 Senate amendment votes on our ground were read 'unclear'
on 12 October. The Senate publishes the same texts, updated daily and with
no bot check, in its own GitHub repository
`SenatoDellaRepubblica/AkomaNtosoBulkData`: one Akoma Ntoso XML file per
amendment or order of the day, under `Leg19/Atto<idFase, 8 digits>/emend`
(Assembly) and `emendc` (committee). In each file FRBRWork/FRBRnumber is
the number the vote wording uses ("1.23", "2.0.2", "G1.104",
"7.0.100/151"), FRBRname the type (Emendamento, Ordine del giorno),
FRBRthis the act and the sede (`.../19/Emend/S/1735/A/1.23`), docProponent
the proposers and amendmentBody the operative text. The act's idFase comes
from dati.senato.it SPARQL (`osr:fase "S.1735"` -> `osr:idFase 59761`;
S.824 -> 57364).

- **Readings applied (12 October 2026):** the 34 were re-read from these
  files (`/Users/chrisjoyce/parl-judge/amendments/senato-rereads.json`) and
  applied with `tools/country_5ca.py --apply-amendments`: 29 against, 3 not
  scored, 2 unclear; then `--accept-flagged-amendments` accepted the 8
  flagged ones as drafted. They replaced untouched 'unclear' readings, which
  `--apply-amendments` already allows, so no new option was needed.
- **The collector:** `tools/it_senato_amendments.py` (pure parts in
  `src/it_amendments.py`), a step of `jobs/it-weekly.sh` after the regional
  councils, 5-minute budget (`tools/collector_budget.sh`). For every Senate
  act named by a Senate vote on our ground (watched, or tier 1 with an
  area) whose wording names an amendment: the idFase (one SPARQL query for
  the unmapped acts), ONE git trees API request per act due, and each new
  or changed file from raw.githubusercontent.com, its git blob sha checked.
  An unchanged tree is done; a stored sha is never fetched again. An act is
  read when new, when it has a vote on our ground in the last 90 days, or
  every 28 days. Caps: 30 API requests a run, never below 5 left on
  GitHub's counter (anonymous limit 60 an hour), 2,500 raw files; what is
  left is a [gap] line and read next run. A `GITHUB_TOKEN` already in the
  runner's environment is used for the API only, in a header; nothing is
  committed. The odd empty file the Senate publishes is kept as a row with
  no number so it is not fetched again.
- **Tables (`src/it_store.py`):** `it_senate_amendments` (one row per file:
  act, sede, number, kind, proposers, text, file sha, GitHub URL),
  `it_senate_amendment_votes` (each vote's numbers: linked / split /
  not_found / ambiguous / not_read) and `it_senate_amend_acts` (per act:
  idFase, tree sha, last read). Coverage: `tools/coverage.py`, a month plus
  a fortnight's grace.
- **The link:** the numbers are read from the vote wording ("Em. 1.23 (1a
  parte) , D'Elia e altri", "Emm. 3.1 e 3.2", "ODG G1.1", "Em. 1.5 (testo
  2)"), matched to an ASSEMBLY text of any act the vote names
  (`bill_key` and `bill_keys`: a joint examination files its amendments
  under the base text, so the surrogacy votes recorded as S.163 match
  S.824's folder). A committee 1.13 is never taken for the Assembly's. A
  split vote ("1a parte") links the whole text and is FLAGGED: which words
  the part was is never guessed.
- **Who uses the text:** the 5CA drafter (`src/country5ca.py`,
  `amendment_text`: a new Senate amendment entry's `read_first` quotes the
  text and its URL instead of "the store does not hold"), the amendment
  worklist (`tools/amendment_worklist.py`: `amendment_texts`, `split_vote`
  and the file URL, `sure: true`) and the session judge's vote-meaning queue
  (`src/vote_meanings.py` `pending`, `tools/vote_meanings.py`).
- **Robots:** dati.senato.it/sparql, api.github.com and
  raw.githubusercontent.com are documented machine endpoints
  (`src/robots_guard.DOCUMENTED_APIS`); github.com's robots.txt points
  programs to its API and both GitHub hosts answer 404 for robots.txt
  (checked 12 October 2026). Identified UA; downloaded content is parsed as
  data only.
- **Smoke read (12 October 2026, a scratch copy of the store's Senate
  votes, never the real store):** S.1735 153 Assembly texts (147
  amendments, 6 orders of the day) and 126 committee texts, plus one empty
  file; S.824 29 Assembly (19 amendments, 10 orders of the day) and 25
  committee. Two API requests. All 38 numbers voted on our ground on the
  two bills linked: 36 linked, 2 split (Em. 1.23 and 2.0.2, "1a parte").

## Debate packs (built 10 October 2026, branch `camp-debate-packs`)

A manual command, like the UK and German packs; no scheduled job:

    python3 tools/country_debate_pack.py --country it --date YYYY-MM-DD --list
    python3 tools/country_debate_pack.py --country it --date YYYY-MM-DD --item 19/C.72 [--speakers "Name; Name"]
    python3 tools/country_debate_pack.py --country it --date YYYY-MM-DD --find "<words of the title>"
    python3 tools/country_debate_pack.py --pack data/packs/it-<date>-<slug> --onside

It writes `data/packs/it-<date>-<slug>/`: `pack.md` and `checklist.md` in Italian (the frame is
translated in `src/debatepack_i18n.py`; titles, names and positions stay the source's own words),
`members.csv`, `pack.json`, and an English `README.md`. It reads the store only (the item through
this country's edition classification, votes by ID), fetches nothing and calls no AI. Members: every member's recorded position on the bill's decisive votes (final, rejection) and on the latest watched or tier-1 votes on the same areas, the split by group, and the members who broke with their group's majority (arithmetic on the record, never a stance).
Agenda slot: read by bill key from the `country_agenda` table (the week-ahead layer, src/agenda.py) once the country's weekly step has read the agenda; until then the pack says the agenda is not collected. Likely speakers: no source here publishes a speakers' list ahead, so they are named by
hand with `--speakers` (matched to the member list) once known. Placements come only from
readings confirmed in `config/it_stance.yaml`; none is confirmed yet, so every pack shows
"in attesa di firma" (awaiting sign-off) and places nobody. See docs/debate-pack-social.md, "New
countries".

## Same-day vote briefs (built 10 October 2026, branch `parity-vote-briefs`)

Handover item 1: a brief for each watched or tier-1 vote, naming the members who voted against their group's majority, one DM to Chris per run, de-duplicated in `data/vote-briefs/it.json` (`src/country_vote_brief.py`, step in `jobs/it-weekly.sh`). Read daily as well (jobs/vote-briefs-daily.sh, 21:40 Mon-Fri and 06:40 Tue-Sat London): the Senate's SPARQL endpoint and Openpolis for the Camera (positions held while Openpolis shows 'SEC'); dati.senato.it answered 403 to the laptop on 10 October, to be checked from the Mini. See docs/mac-mini.md, "Vote briefs for the new countries".

## Vote meanings (built 11 October 2026, branch `ukp-meanings`)

What a Yes and a No meant, in English, for every watched and tier-1 vote (src/vote_meanings.py): rules first, then the free session judge in the Sunday editions-session-judge job after the editions' scores, within the same ~100 items a week; stored per division in `vote_meanings`; a person overrides any line in `config/vote-meanings-it.yaml`. Shown in the edition, vote briefs, profiles, debate packs and docs/5ca-it-readings.md. On the store of 11 October 2026: 137 watched or tier-1 votes, 87 with an English rule line, 48 whose rule line quotes the source (offered to the session judge), 2 the rules cannot read. Sample: [docs/vote-meaning-samples/it.md](vote-meaning-samples/it.md).

## Daily sweep of new items (built 11 October 2026, branch `ukp-day-sweep`)

Phase list: **done**. A same-day alert for new bills, motions, questions and agenda points on our ground, watched or tier 1 with the minimum evidence, a step of the daily vote-briefs job (`jobs/vote-briefs-daily.sh`) with one DM to Chris for the vote briefs and the new items together, de-duplicated against the weekly editions, the vote briefs and `data/day-sweep/it.json` (`src/country_day_sweep.py`, `src/day_sweep_sources.py`). Read every daily run: every bill reading presented in the window, both chambers, from the Senate's SPARQL endpoint with its TESEO subjects (two queries), and the Camera's calendar. If the Mini, like the laptop on 10 October, is refused by dati.senato.it, the bills step is a [gap] line and the agenda still runs. See docs/mac-mini.md, "Daily sweep of new items for the new countries", and `docs/day-sweep-samples/`.

## Vote page, vote tracker and bill timelines (11 October 2026, branch `ukp-vote-pages`)

- `partner_site/it-votes.html` (UK feature parity, `tools/make_country_votes.py`, src/country_votes.py), a step of `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only; Monday's deploy ships it, behind the partner passphrase): the votes on our ground as the edition classifies them, latest 300 listed, each with the store's tally and result in the chamber's words, the split by party or group, who voted against their group's majority (recorded positions with the party at the vote only; the non-attached never counted, #80) and every member's position verbatim, with a member search. Party: the party or group the vote record names at each vote.
- Records only: no vote is labelled for or against our side until its reading in `config/it_stance.yaml` is CONFIRMED; until then the page says "awaiting sign-off" and carries no direction.
- Listed in the multi-country tracker (`partner_site/votes-countries.html`); watched bills in `partner_site/bill-timelines.html` with introduction and the latest stage with its date, as the store keeps them, agenda slots (`country_agenda`) and recorded votes.

Member intelligence: **built** 11 October 2026 (`tools/member_intel.py it`, a step of `jobs/it-weekly.sh`, branch `ukp-member-intel`): the Camera's current organ memberships (committees, giunte, inquiries) from dati.camera.it SPARQL, matched to the store's members by name (29 of 1,162 rows matched no one and are not shown). The Affari sociali and Giustizia committees, the children's committee and the femicide inquiry are flagged on our ground. The Senate's SPARQL answered 403 to the laptop; not read. Intergruppi are not published as data.

Attendance (11 October 2026, branch `ukp2-attendance`): no committee presence is published (the Camera's open data has none; the Senate's SPARQL refuses us). Plenary vote participation is DERIVED from the stored votes, which list 'assente', 'in missione' and 'presente non votante', and shown in each profile and beside the speakers and members to watch in a debate pack, with its basis.

## Petitions and consultations, as built (11 October 2026, branch `ukp-petitions-consult`)

- **Popular initiatives and referendums: built**, firmereferendum.giustizia.it's public JSON (87 initiatives, collection dates, signature counts, quorum 50,000 or 500,000).
- **Government consultations: built**, ParteciPa (partecipa.gov.it, Decidim GraphQL).
- First read: 12 initiatives on our ground, among them "PMA per tutte" at 88% of its 50,000 (closes 8 December 2026) and a referendum on sex education in schools.
- Not covered: the Camera's and the Senato's petitions (503 and 403 from here).

Shared machinery: `src/petitions.py` (one table, `country_petitions`, with signature snapshots and a run log), `src/petition_sources/it.py`, `tools/country_petitions.py it` as a step of `jobs/it-weekly.sh` before the edition. The edition's "Petitions and consultations" section shows items on our ground that are new (the first run is the baseline), crossed a threshold, gained 10,000 signatures or votes in the week, or close within a fortnight, with a "For campaigns" line when an open item is near a threshold, closing or taking responses. `--report` lists every open item on our ground.

## Speech clips (not built, 11 October 2026, branch `ukp-speech-clips`)

The Camera's legal notice reserves its multimedia under Law 633/1941 (original content reproducible with the source, video not clearly covered), and no Italian speeches are stored (the Senate refuses us; the Camera's debates are not collected). Recorded in `config/clip-sources.yaml` (status not-built); `tools/country_clips.py pick` refuses with this reason.

Length of service: **built** 11 October 2026 (`tools/member_service.py it`, branch `ukp2-service`): every Camera mandate of the Republic (legislatures 1 to 19) of each sitting deputy and the dated group adhesions, from dati.camera.it SPARQL (752 periods, 900 group spells), matched to the store's members by name (a longer printed name matches only one listed member). The Senate's SPARQL refuses us: senators' profiles say the source does not cover them. Every four weeks. See docs/country-parity-handover.md, section 3c.

## Government consultations and publications (gov_docs, 16 October 2026)

Reader: `src/gov_doc_sources/it.py` (run by `tools/country_gov_docs.py it`), tests `tests/test_gov_docs_it.py`, fixtures `tests/fixtures/gov_docs/it/`. No keys.

**Sources used**

| Code | Source | Format | What it gives |
|---|---|---|---|
| gu | `https://www.gazzettaufficiale.it/30giorni/serie_generale`, then each issue's sommario `/gazzetta/serie_generale/caricaDettaglio/home?dataPubblicazioneGazzetta=YYYY-MM-DD&numeroGazzetta=N` | HTML | every act of the last 30 days' Serie Generale (25 issues) under its rubrica and emettitore. LEGGI ED ALTRI ATTI NORMATIVI (legge, decreto-legge, decreto legislativo = 'law'), DECRETI PRESIDENZIALI, DECRETI, DELIBERE E ORDINANZE MINISTERIALI, DECRETI E DELIBERE DI ALTRE AUTORITA' ('regulation'), CIRCOLARI ('guidance'). ESTRATTI, SUNTI E COMUNICATI (medicine authorisations, exchange rates) and the supplements are not read. The link is the act's ELI address (`/eli/id/YYYY/MM/DD/<codice>/sg`). |
| partecipa | mirror of `country_petitions` (cc 'it', source 'partecipa', kind 'consultation'), written by `src/petition_sources/it.py` from partecipa.gov.it's GraphQL | table | the government's open consultations with their end dates, as 'consultation' rows; no second fetch |

**robots.txt**: www.gazzettaufficiale.it answers 404 for /robots.txt (no rules). partecipa.gov.it: robots.txt is empty (petitions scope, 11 October). www.normattiva.it: `Allow: /` with `/ricerca/` and `/mfr/ricerca/` disallowed.

**Routes tried**: the official RSS (`/rss/SG`, linked from the home page) is clean XML but carries only the latest issue (19 acts on 16 October), so the 30-day list is used instead; it reaches back 30 days, not the framework's 92, which the weekly cadence covers. Normattiva: no documented open-data API found; its search pages are disallowed and it duplicates the Gazzetta for new acts, so it is not read.

**Live run, 16 October 2026** (`.probe/scratch-it.db`, 28 s): 279 listed in the window (276 Gazzetta acts from 25 issues, 3 ParteciPa consultations), 0 on our ground, 0 gaps. One tier-2 hit only (a Ministry of Economy decree on the state share of the otto per mille, area 8), held back by the precision gate. The three open ParteciPa consultations (Istat public value, biomass heat generators, the air quality directive) are not on our ground. Example rows as parsed: "DECRETO LEGISLATIVO 25 settembre 2026, n. 184: Recepimento della direttiva (UE) 2023/2864 ...", law, Governo (Consiglio dei Ministri), 15 October 2026; "DECRETO 17 settembre 2026: Termini e modalita' per la determinazione del contributo dei comuni italiani di frontiera", regulation, Ministero dell'Economia e delle Finanze.

## Speeches, questions and answers (21 October 2026, parity packages 10 and 11, branch `speeches-questions`)

Built: `tools/it_chamber.py` on the shared chamber layer (`src/chamber_store.py`, tables `it_speeches`, `it_questions`, `it_record_reads`) and `src/pq_answers_it.py`, one step of `jobs/it-weekly.sh` (`tools/chamber_step.sh it`). The Camera only: the Senate's site refuses us (403).

- **Speeches**: the sittings come from dati.camera.it's SPARQL (the votes' `ocd:rif_seduta`; its own debate index, `ocd:discussione`/`ocd:intervento`, stopped at 17 June 2026 when measured), and the text from the stenografico, `www.camera.it/leg19/410?idSeduta=NNNN&tipo=stenografico` (robots.txt allows all). camera.it answers "format json not implemented yet" to a JSON-first Accept, so the pages are asked for as HTML. The record of a sitting is up the same evening (Tuesday 20 October's on the 21st). One speech per contribution, the chair, the secretaries and the House's bracketed reactions left out; question time keeps each question as its own debate.
- **Questions**: `ocd:aic` of the Camera (the Senate's acts, IRI ending `_S`, share the dataset and the numbers and are left out), written, oral and in-committee interrogazioni and interpellanze, classified on the title and the opening of their own words.
- **Answers**: the act's sicross page on documenti.camera.it (`testoAtto`, `testoRisposta`, `autoreRisposta`, "Attuale delegato a rispondere"); an oral question answered in the chamber is 'answered' with no text.
- **Measured live** on a scratch copy of store sha 4432bac27535, 21 October 2026, from 1 September: 25 stenografici read (sittings 706 to 730), 1,401 contributions, **105 speeches on our ground**; 791 Camera questions and interpellations, **75 on our ground**; 38 of those outside the hidden area read for answers, **8 answered** (all 38 read, none unreadable).

## The Senate refusing us (21 October 2026, branch `it-senato-fix`)

Chris: "fix Italy's Senate". The it-weekly of 21 October read 399 Senate votes' positions from
dati.senato.it/sparql between 09:40 and 09:50 UTC (about 40 requests a minute), then every
request was refused: HTTP 403 from CloudFront with the Senate's "Pagina non accessibile" page,
481 times, one [gap] line each, and the atti del Governo query after it. Hours later every path
of dati.senato.it and www.senato.it, robots.txt included, still answered 403 to our address
(the laptop and the Mini share one), with our honest User-Agent and with curl's own: an address
refusal, most likely a rate rule tripped by the burst (runs at 22 to 31 a minute on 10, 12 and
19 October were never refused). Not bypassed. What changed:

- **Pace:** dati.senato.it at most once every 2.5 s (24 a minute), in the weekly and the daily briefs.
- **Stop:** three refusals in a row close the Senate's endpoint for the rest of the run, with one
  [gap] line; the positions loop (either chamber) stops after five failures in a row with one gap.
- **Openpolis for the Senate:** its open API carries every Senate vote under the Senate's own
  identifiers (`19-284-89`), with every senator's vote and the bills voted on. While the Senate
  refuses, new Senate votes and owed positions come from there (`positions_source` 'openpolis';
  'senato' when the Senate answered). Senators are matched to the Senate's keys by name (registry
  names such as 'Sebastiano Musumeci' by family name); one that matches no single senator is
  'SO:<Openpolis ID>'. On 19-232-24 all 190 rows equalled the Senate's own, and on 16 more
  stored votes drawn at random all 3,045 rows did. Openpolis does not carry every Senate vote
  (8,089 against the store's 8,400): it leaves out annulled votes and counter-checks (404), and
  some others (sitting 453, 14 September 2026); those stay owed for the Senate's own endpoint,
  logged but not a gap.
- **Live, 21 October 2026, scratch store 952481f70a3a, 900 s, Senate only:** the endpoint was
  asked 3 times (all 403) and never again; 836 Senate votes' positions (11 December 2024 to
  12 March 2025, all off our ground: the 77 Senate votes on our ground already had theirs) read
  from Openpolis, 156,679 rows; 6,088 older votes still owed, about 800 per quarter hour.
- **Still a gap while the Senate refuses:** the bill readings of both chambers and their TESEO
  subjects (only the Senate's endpoint has them), the senators list (the stored one is used),
  the Senate's 'laid' step of an atto del Governo (one request a run, one short gap line).

## The Senate as the primary source again (22 October 2026, branch `it-nl-sources`)

Chris, 22 October 2026 ("Action 1"). **The Senate's webmaster replied** (email to
cjoyce@citizengo.net, 22 October 2026): our address was **never blocked**; their bot control
had for a while refused many connections from Google's subnets, which is what we met from
21 October 09:50 UTC. Their advice: **keep a low request rate** (we do: one request every
2.5 s at most) and **call from our own public address** (we do: the Mini and the laptop share
one, not a cloud range). One check on 22 October: `https://dati.senato.it/robots.txt` answered
303, not 403.

What changed:

- **Order:** the Senate's own open data (dati.senato.it/sparql) is asked first again for
  everything it carries: the senators, the vote list, each vote's positions, the bill readings
  of both chambers with TESEO, the atti del Governo, the day sweep's new readings. It always was
  asked first in code (#329 fell back per request); what changes is how little a refusal costs.
- **Pace:** unchanged, at most one request every 2.5 s, and now applied by
  `tools/it_rollcalls.sparql` itself, so the daily briefs and the day sweep are paced too.
- **Stop at the first refusal** (was three in a row): `SENATO_REFUSALS_TO_STOP = 1`. The gate
  also closes `dati.senato.it` in `src/http`'s breaker, so the run's other Senate readers and,
  in a Mini job (`PM_HOST_BREAKER`), the job's later steps send it nothing more. One [gap] line.
- **Openpolis only after a refusal**, as before (`positions_source` 'openpolis'; 'senato' when
  the Senate answered). The flags "while the Senate refuses" above describe that fallback; the
  Senate is not treated as refusing by default anywhere (no stored flag, no job switch).

## Constituencies page, 29 October 2026 (branch `it-constituencies`)

`/it/constituencies.html` and `/it/constituencies/<chamber>-<collegio>.html`
(221 collegio pages), the UK's Constituencies page (src/constituencies.py)
for the Italy edition, as Australia's (#524) and Brazil's (#536): the same
styles, hemicycle, side panel and table, drawn by `src/it_constituencies.py`
and linked in the sidebar wherever the file exists (`country_site._has`).
Chris asked on 29 October 2026 to "fill all gaps we can".

**The Rosatellum, said on every page.** Law 165/2017, as cut to 400 deputies
and 200 senators (Constitutional Law 1/2020) and redrawn by Legislative
Decree 177/2020: 147 Camera and 74 Senato seats are single-member collegi
uninominali, first past the post; 245 and 122 go to lists by PR in collegi
plurinominali; 8 and 4 abroad. One vote counts for both, so each candidate is
shown with the lists backing them and coloured by coalition
(`src/it_parties.py`), and each collegio page also shows the list result of
its collegio plurinominale. A Camera / Senato switch, area tabs (Nord-ovest,
Nord-est, Centro, Sud, Isole), Coalition or Margin colouring.

**One election on these lines.** The collegi date from the 2020 redraw; 25
September 2022 is the only election held on them, so there is no seat
history, and the pages say so. The 2018 zips are on the same server, but on
the old 232 / 116 collegi; they are not matched to these and not read.

**Boundaries** `data/geo/it-camera.geojson` (312 KB, 147) and
`it-senato.geojson` (221 KB, 74), from ISTAT's Basi geografiche dei collegi
elettorali 2020 (www.istat.it/storage/Basi Geografiche 2022/
Collegi_Elettorali_BasiGeografiche.zip, 90 MB; robots.txt has no rules; CC BY
4.0) by `tools/fetch_boundaries.py --it`: the pure-Python reader, the
topology-aware simplification at 450 m in ISTAT's own UTM 32N metres, then a
pure-Python inverse transverse Mercator. Run by hand from the Mini.

**Collector** `tools/pull_it_seat_results.py` (logic in
`src/it_seat_results.py`), an Italy weekly step after the debate packs, and
an `--if-empty` line in jobs/deploy-tracker.sh. Two zips, about 1.2 MB each,
from dait.interno.gov.it/documenti/opendata/{camera,senato}/
{camera,senato}-20220925.zip (the Eligendo archive's open-data page,
elezionistorico.interno.gov.it/eligendo/opendata.php, lists them and
redirects there; the live results site elezioni.interno.gov.it refused us
with a 403 and is not used; dati.gov.it refused robots.txt with a 403 and is
not used). Read once; later runs only re-stamp `it_seat_events`. Measured on
the Mini, 29 October 2026: both chambers in under 10 s.

| Read | Camera | Senato |
|---|---|---|
| collegi uninominali | 147 (121 centre-right, 12 centre-left, 10 M5S, 2 SVP-PATT, 1 Valdostan autonomists, 1 Sud chiama Nord) | 74 (59, 7, 5, 2 SVP-PATT, 1 Sud chiama Nord) |
| candidate rows | 1,310 | 693 |
| list seats flagged elected | 244 of 245 (one M5S seat is not flagged in the file) | 122 of 122 |

Valle d'Aosta (both chambers) and Trentino-Alto Adige's six Senate collegi
come from their own files (one candidate, one mark). Not shown: the Estero
constituency (xlsx at national level only, no collegi) and Trentino-Alto
Adige's seventh senator. Only the candidate's name, lists, votes and outcome
are stored, never the birth date, birthplace or sex the files carry. A
winner links to their profile where one member of that chamber in
`it_members` has the same name (213 of 221 on the laptop store). The files
print no licence; the pages credit the Ministero dell'Interno (DAIT) and
cite CAD art. 52 (public data published without a licence are open data).

## The Camera's questions from the Allegato B (13 December 2026)

dati.camera.it's SPARQL has answered 503 since 6 December 2026, so the weekly
read no question after 5 November, and the history periods of 2021 and 2022
failed. Every question is also printed in the Allegato B of the sitting it was
announced at, an HTML page on documenti.camera.it (robots.txt allows it;
aic.camera.it disallows everything and is never asked). `tools/it_allegato_b.py`
(parsing in `src/it_allegato_b.py`) reads them from 2008 to now, under the
same keys.

- **Checked against the store:** of the 116 questions the SPARQL gave for 9
  September to 5 November 2026, all 116 are found, with the same kind and date.
  It finds 7 more in those weeks (question time, mostly) and 61 after them.
- **Not given:** the signatory's parliamentary group. Co-signatories are those
  printed that day; the SPARQL also counts later ones. A row the SPARQL gave
  is never overwritten.
- **Answers:** a written answer received is printed under its question's
  number; its date fills `answered`.
- **The weekly** (`tools/it_chamber.py`) still asks the SPARQL first and reads
  here when it does not answer. `jobs/it-allegato-b-backfill.sh` reads the past
  by hand; `src/history_plans.py` has it as allegato-16 to allegato-19.

## The Senate's votes of 2008 to 2018 (13 December 2026)

dati.senato.it refuses us, and Openpolis holds no Senate vote of the 16th or
17th legislature. The Senate's IT service publishes the same dataset as files:
github.com/SenatoDellaRepubblica/OpenData (CC BY 3.0, last changed 8 May 2024),
a folder a legislature, RDF in zips. `tools/it_senato_dump.py` (reading in
`src/it_senato_dump.py`) takes five files of each: sittings, composition,
bills, what was debated, votes. Credit: Senato della Repubblica, CC BY 3.0.

- **Keys are the SPARQL collector's**: the files use the same identifiers
  ('senato-16-183-1', 'S:1121', '16/S.10'), so nothing re-keys.
- **Counts of the trial run:** 16th: 9,572 bill readings, 6,740 votes, 497 on
  our ground, 142,776 positions. 17th: 8,004, 16,713, 914 and 255,142. Every
  senator is named and has a group. Known result checked: the living wills
  bill, 26 March 2009, 150 to 123.
- **Trust:** names listed must be as many as the totals printed; 12 votes on our
  ground are not, and keep the totals only. An open vote up to 12 names short,
  and short only, stores the names listed and says so. A secret ballot stores
  who voted, never how. Quorum checks (911) are not votes and are left out.
- **Holes:** the files have no vote of January to September 2017, and none
  taken by calling the roll (confidence votes, such as the one that passed the
  civil unions bill on 25 February 2016): only the electronic votes are there.
- **Subjects:** TESEO terms are numbers in the files. `config/it-teseo-labels.json`
  names 2,375 of them, told by comparing 9,056 bills of the 18th and 19th in the
  files with the labels the store already held (26,798 of 26,826 agreed). It
  covers over 90% of the terms on the bills of 2008 to 2018.
- The bills of both chambers come with it, so more of the Camera's votes are on
  our ground; run `it-stenografici-backfill` after it for the positions owed.

## The Camera's votes of 2008 to 2018 (11 December 2026)

dati.camera.it answers 503 and Openpolis holds no vote of the 16th or 17th
legislature, so `tools/it_stenografici.py` (parsing in
`src/it_stenografici.py`) reads them from the sitting records on
documenti.camera.it, whose last pages are the electronic votes: an index of
each vote with its totals, and a grid of 629 deputies by 13 votes (the
Speaker is not listed). `jobs/it-stenografici-backfill.sh` runs it by hand;
`src/history_plans.py` gives it the periods camera-16 and camera-17.

- The grid is read by word position (`pdftotext -bbox`), because an empty cell
  (did not vote) prints nothing.
- Every vote's column is checked against its printed totals. One that does not
  add up keeps the totals and no positions (`positions_source`
  "stenografico: totals differ"). From 2017 some lists lose their last few
  names; where that alone explains the difference the printed rows are stored
  ("stenografico: N name(s) not printed") and the sitting is a gap.
- Positions are stored for votes on our ground only (`--positions all` for
  every vote, some 25 million rows). Votes off our ground keep their totals;
  if a bill's title later puts one on our ground its sitting is read again.
- The names are matched to `config/it-camera-deputies.json`, the deputies of
  both legislatures with their Camera IDs from Wikidata (CC0). A name that
  fits nobody, or two, is left out and named as a gap. Deputies not in the
  store are `CD:<Camera ID>`, dated to the end of their mandate, and never
  count as sitting. The record prints no parliamentary group.
- A secret ballot stores who took part ("secret"), never how.
- The archive keeps the text read from each record, not the PDF (1.3 GB in
  all); the URL and SHA-256 are kept.
