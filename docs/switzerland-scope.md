# Switzerland: scoping the Federal Assembly monitor

Probed live on 9 October 2026, from the laptop, through `src/http.py` (the
honest CitizenGO UA, 0.2 s throttle, retry with backoff). Every number below
was measured, not estimated; raw responses are archived under
`data/raw/2026-10-09/` (`ch-probe_*` and `ch-rollcalls_*`). Federal Assembly
only; the 26 cantonal parliaments are a later decision (listed at the end).

## Decisions already taken (Christopher)

- **Own edition**, delivered to Christopher alone (Slack DM), like the US.
- **Shared taxonomy, no edits to any existing taxonomy file.** German text is
  matched with `config/taxonomy-de.yaml`, French text with
  `config/taxonomy-qc.yaml`; Swiss-specific additions are PROPOSED below,
  not made.
- **Federal Assembly first**, cantons later. Federal popular initiatives and
  referendums are noted as a channel.
- **Mac Mini first, GitHub Actions as backup.** No new paid services. Never
  post publicly anywhere.

## Phase 1: built, 9 October 2026

`tools/ch_rollcalls.py` into `ch_members`, `ch_sessions`, `ch_businesses`,
`ch_divisions` and `ch_votes` (schema in `src/ch_store.py`, declared in
`db.TABLES`), with `config/watchlist-ch.yaml` applied by Geschaeftsnummer.
Weekly job: `jobs/ch-weekly.sh`, the launchd plist
`ops/launchd/net.citizengo.parlmonitor.ch-weekly.plist` (Saturday 08:00
London) and `.github/workflows/ch-weekly.yml` (Saturday 09:00 and 11:00 UTC,
gated by `mini-check` with job `CH_WEEKLY`). Tests:
`tests/test_ch_rollcalls.py` on real files under `tests/fixtures/ch/`.

First live run into a scratch database (not the store), 52nd legislature
(Wintersession 2023 to Herbstsession 2026):

| | Read | On our ground |
|---|---|---|
| Businesses submitted in the 52nd legislature (DE and FR) | 10,178 | 453 |
| Older businesses a vote named, fetched by ID | 773 | 39 |
| Nationalrat votes (15 sessions, 3 of them special) | 4,201 | 151, on 71 businesses |
| Staenderat votes (12 sessions, spreadsheets) | 2,101 | 80, on 20 businesses |
| Members sitting since 4 December 2023 | 277 | |
| Positions stored (divisions on our ground only) | 33,862 | NR 30,189, SR 3,673 |

**Four minutes (236 seconds) from an empty database**, about 245 requests (22 business pages, 15 vote lists, 12 sheets, 40 batched business reads, 151 position reads);
the second run, a day's changes plus the open session, took **19 seconds**.
Zero gaps, once the procedural-vote quirk below was handled. Every
Staenderat name in all 12 sheets resolved to a member. The 453 businesses on
our ground split taxonomy-de 340, taxonomy-qc 256, both 147, plus the
watchlist; on title plus submitted text, the two lists again agree on well
under half of what either finds.

What the divisions on our ground are: area 9 dominates (90 NR, 68 SR
votes), because three long bills were voted article by article: the
childcare-funding initiative 21.403 (59 votes in both councils, matched on
"Vereinbarkeit von Familie und Beruf"), the individual-taxation initiative
and counter-proposal BRG 24.026 (28, from the provisional watchlist entry),
and double surnames on marriage 17.523 (25). Then abortion 22 and 2,
sex-based rights 21 and 10, freedom of religion 12 and 1. Single votes
include the cantonal initiative to ban conversion therapies (22.310), the
evaluation of the Fristenregelung (23.3762), the Sarco suicide pod
(24.4093), protection of unborn children late in pregnancy (24.4492), the
child-marriage bill (23.057, 6 votes) and the assisted-suicide framework
motions (25.3944 and 25.3945).

Noise worth knowing before triage sees it, all from a vote's own text being
matched in both languages: the Quebec list's tier-1 "IVG" (interruption
volontaire de grossesse) also spells the German abbreviation of the
Invalidity Insurance Act, and tagged 5 votes on autism early intervention
(BRG 24.066) as abortion; "euthanasie" caught a motion on killing healthy
pets; "Sterbehilfe" caught a motion that uses it figuratively ("aktive
Sterbehilfe für Hausbrennereien", home distilleries). The fix for the first
is a Swiss veto on "IVG" ("Invalidenversicherung"), proposed below.

- **Divisions inherit their business's areas**; `own_areas` keeps the vote's
  own match apart, as in the US.
- **Positions are stored only for divisions on our ground** (the Canada
  rule). The Nationalrat alone cast 4,201 votes this legislature, 840,200
  positions. A division that gains an area later has its positions fetched
  on the next run.
- **The Nationalrat publishes no totals and no result** in the OData
  service. A stored division's counts are tallied from its positions
  (`counts_from = 'tallied'`); `result` stays NULL rather than being
  derived. The Staenderat's spreadsheets publish both (`'published'`).
- **Not yet merged, so not yet scheduled.** GitHub schedules only from the
  default branch; the Mini needs the plist installed (see Waiting on Chris).

## The finding that shapes everything

**Switzerland needs both languages at once, and still misses Swiss
vocabulary.** Every business is published in German and French (and
Italian); the 10,178 businesses submitted in the 52nd legislature are all
translated (3 of 10,178 titles are identical in DE and FR, all proper
names; no submitted text is). Matched on titles, with the unchanged
taxonomies:

| Text matched | taxonomy-de on DE | taxonomy-qc on FR | Both agree | DE only | FR only | Union | English list on DE |
|---|---|---|---|---|---|---|---|
| Titles | 163 | 109 | 57 | 106 | 52 | **215** | 41 |
| Titles + full texts (incl. reasons) | 472 | 352 | 212 | 260 | 140 | 612 | 164 |

Areas 11 (migration, collated not campaigned) excluded throughout. The two
lists agree on barely a third of what either finds. Neither language alone
is enough: German misses the Swiss legal term "medizinisch unterstützte
Fortpflanzung" (French "procréation médicalement assistée" catches it, 8
titles), French misses "traite des êtres humains" and "féminicide" (German
catches "Menschenhandel", 20 titles, and "Femizid", 11). So phase 1 matches
both and takes the union.

Title precision is good: of 25 title hits sampled at random, about 22 are
plainly ours (abortion statistics, assisted suicide for healthy people,
surrogacy, persecuted Christians, confidential birth). Matching the long
reasoning texts as well triples the count but only about half the extra
hits are ours (Desinformation in defence motions, "mariage" in tax
administration). **The collector matches title plus submitted text** (the
motion's wording, the question asked) and leaves the reasons and the
Federal Council's background out.

On our ground by area (titles, union of DE and FR): freedom of religion 38,
free speech 34, sex-based rights 30, prostitution and trafficking 30, marriage
and family 23, abortion 20, assisted dying 16, surrogacy and embryology 14,
organ donation 6, parental rights 3, gender medicine 2, conversion 1.

By business type (titles): interpellations 67, Fragestunde questions 54,
motions 47, postulates 20, parliamentary initiatives 10, petitions 6,
cantonal initiatives 4, Anfragen 4, Federal Council businesses 3. Most of
the ground is **Vorstoesse** (members' motions and questions), not bills.

### What both lists missed (measured)

Counts are titles in the 52nd legislature containing the word, and how many
of those neither list put on our ground:

| German | titles | missed | French | titles | missed |
|---|---|---|---|---|---|
| Individualbesteuerung | 12 | 12 | imposition individuelle | 13 | 12 |
| Familienzulage | 11 | 11 | congé parental | 7 | 7 |
| Jugendschutz | 10 | 9 | protection de la jeunesse | 2 | 2 |
| häusliche Gewalt | 9 | 9 | violence domestique | 14 | 14 |
| Moschee | 8 | 8 | mosquée | 8 | 6 |
| LGBT / LGBTIQ | 7 | 6 | LGBT | 7 | 7 |
| Christen | 7 | 6 | chrétien | 7 | 5 |
| Smartphone | 6 | 6 | réseaux sociaux | 14 | 13 |
| Palliativ (Palliative Care) | 5 | 5 | assistance au suicide | 5 | 5 |
| Pornografie | 5 | 5 | pornographie | 3 | 3 |
| Pädokriminalität | 4 | 3 | pédocriminalité | 4 | 3 |
| Verhüllungsverbot | 3 | 3 | voile | 10 | 10 |
| E-ID | 22 | 21 | identité électronique / e-ID | 8 / 15 | 8 / 14 |
| Sarco (suicide pod) | 2 | 2 | antisémitisme | 10 | 10 |
| Konversion | 1 | 1 | féminicide | 11 | 9 |
| nonbinär | 1 | 1 | traite des êtres humains | 6 | 5 |

Two grammatical misses are worth singling out: "Rahmenregulierung im Bereich
des assistierten Suizids" (Mo. 25.3944) is missed because the German term is
the nominative "assistierter Suizid", and its French title says "assistance
au suicide" where the list has "suicide assisté" and "aide au suicide". And
"Stopp der Gender-Ideologie ... Geschlechtsumwandlung" (Mo. 23.4408) has no
term in either list. Both are in `config/watchlist-ch.yaml`.

**Swiss orthography has no ß.** Swiss Standard German writes "ss"
("geschäftsmässig", "Massnahme"), so the two taxonomy-de terms spelled with
ß ("geschäftsmäßige Förderung der Selbsttötung", "Konversionsmaßnahme*")
can never match a Swiss text. 55 of the 10,178 German records contain a ß
at all, nearly all quoting German or EU law.

### Proposed Swiss additions (for Christopher; nothing has been edited)

Kept out of the shared files as instructed. The cleanest home is either a
Swiss section in each source markdown (`docs/keyword-taxonomy-de.md`,
`docs/keyword-taxonomy-qc.md`) or a small Swiss addendum file the collector
loads beside them. Proposed terms, by area:

- **1 abortion**: DE "Fristenlösung" (the Swiss name, 1 title, already hit by
  "Abtreibung"), "Art. 118 StGB", "Art. 119 StGB" (the Swiss sections);
  FR "interruption de grossesse" is already tier 2.
- **2 assisted dying**: DE stems "assistiert* Suizid*" (replacing the
  nominative), "Sarco", "Suizidkapsel*", "Sterbekapsel*", "Suizidhilfeorganisation*",
  "Palliative Care" (tier 2), "geschäftsmässig*" spelling; FR "assistance au
  suicide", "organisation* d'aide au suicide", "capsule* de suicide".
- **3 gender medicine**: DE "Geschlechtsumwandlung*", "Gender-Ideologie",
  "Transgender" (tier 2); FR "changement de sexe".
- **4 conversion**: DE "Konversionsmassnahme*" (Swiss spelling),
  "Konversionstherapien" is caught already.
- **5 sex-based rights**: DE "LGBTIQ*", "LGBT*" (Swiss acronym; the file has
  LSBTIQ), "nonbinär*", "non-binär*", "häusliche Gewalt" (tier 2);
  FR "féminicide*", "non binaire*", "LGBT*", "violence* domestique*" (tier 2).
- **6 parental rights and education**: DE "Pornografie" with a minors guard,
  "Altersverifikation", "Jugendschutz in den Bereichen Film und Videospiele",
  "Smartphone" and "Social Media" guarded to Kinder/Jugendliche/Schule,
  "Lehrplan 21" guarded to Sexual/Gender; FR "pornographie", "réseaux
  sociaux" guarded the same way, "protection de la jeunesse".
- **7 free speech**: DE "Art. 261bis", "Diskriminierungsstrafnorm",
  "Rassismusstrafnorm"; FR "norme pénale antiraciste", "261bis". Whether the
  **E-ID** (electronic identity, approved by referendum on 28 September 2025
  and the subject of 22 titles) is our ground is a scope question, not a
  vocabulary one: the French list already carries "identité numérique" in
  area 7.
- **8 freedom of religion**: DE "verfolgte* Christen", "Christen in
  Nigeria", "Verhüllungsverbot", "Moschee*" (tier 2), "Imam*" (tier 2),
  "Landeskirche*" (tier 2); FR "antisémitisme", "islamisme", "voile"
  guarded to école/enfant, "mosquée*" (tier 2), "chrétien* persécuté*".
- **9 marriage and family**: DE "Individualbesteuerung", "Heiratsstrafe",
  "Ehepaarbesteuerung", "Elternurlaub", "Familienzulage*" (tier 2),
  "Kinderbetreuung" (tier 2); FR "imposition individuelle", "pénalisation du
  mariage", "congé parental". **Christopher to decide** whether individual
  taxation (the marriage-penalty fight, 12 titles and a popular initiative)
  is our ground; the watchlist carries BRG 24.026 provisionally.
- **10 surrogacy and embryology**: DE "medizinisch unterstützte Fortpflanzung"
  (the Swiss legal term, Fortpflanzungsmedizingesetz), "Embryonenforschung".
- **Across lists**: a Swiss veto on the Quebec tier-1 "IVG", without
  "Invalidenversicherung" (see the noise above); "euthanasie" guarded to
  people, not animals.
- **12 trafficking**: FR "traite des êtres humains" (the Swiss and French form;
  the Quebec list has "traite des personnes"), DE "Pädokriminalität",
  FR "pédocriminalité".

An Italian list does not exist; Italy is being scoped in parallel. Italian
texts are published for every business (10,178 in the 52nd legislature),
so a future taxonomy-it would apply here unchanged.

## What Switzerland publishes

### Parliament Webservices (OData): works today, open, no key

`https://ws.parlament.ch/odata.svc/`, OData v2 (DataServiceVersion 1.0),
JSON with `$format=json`. 48 entity types in `$metadata` (130 KB). No key,
no login, CORS open. Akamai in front; no rate limit is documented and none
was hit at our throttle (several hundred requests on 9 October). No
robots.txt on this host (404).

| Entity | Rows (DE) | What it is |
|---|---|---|
| `Business` | 68,813 | Geschaefte / objets: every business since 1995 or so; 10,178 submitted in the 52nd legislature |
| `Vote` | 24,515 | **Nationalrat** recorded votes since the Wintersession 2003; 4,201 in the 52nd legislature, 328 in the Herbstsession 2026 |
| `Voting` | 4,900,834 | one row per member per vote: 200 for each Nationalrat vote |
| `MemberCouncil` | 3,705 | members since 1848; 254 active (200 NR, 46 SR, 7 Federal Council, 1 other) |
| `Session` | 185 | 15 in the 52nd legislature (12 ordinary, 3 Nationalrat special sessions) |
| `Transcript` | 47,005 in LP52 | the Amtliches Bulletin, speech by speech (4,336 in the Herbstsession 2026) |

Every entity is keyed `(ID, Language)` and exists in DE, FR, IT, EN and RM:
the same 24,515 votes in each.

Quirks, all measured:

- **The Staenderat is not in Vote or Voting.** Every vote has 200 positions;
  Pierre-Yves Maillard (Staenderat since December 2023) has his last Voting
  row in September 2023, when he left the Nationalrat; Hannes Germann
  (Staenderat throughout) has none at all. The Parliament's own page says
  so: individual votes via web services "ab Wintersession 2003" for the
  Nationalrat, nothing for the Staenderat.
- **Two JSON shapes.** A short answer is `{"d": [...]}`; a paged one is
  `{"d": {"results": [...], "__next": ...}}`. Business pages at 1,000 rows
  with a `$skiptoken`; the `__next` link drops `$format`, which must be put
  back. Voting is NOT paged: one session (`IdSession eq 5215`) returns all
  65,600 rows in one 19.7 MB answer in 9 seconds. The collector asks for
  positions vote by vote instead (200 rows, `$select`ed), and only for
  divisions on our ground.
- **Vote texts are not translated.** `Subject`, `MeaningYes` and
  `MeaningNo` read the same in every language; for the Herbstsession 2026
  they are French in all five ("Proposition de la majorité (ne pas donner
  suite)"). Business titles ARE translated. So a vote's own text is matched
  with both lists.
- **Decision codes** (`Voting.Decision`, against `DecisionText`): 1 Ja,
  2 Nein, 3 Enthaltung, 4 Anwesend (older sessions only), 5 Hat nicht
  teilgenommen, 6 Entschuldigt gemäss Art. 57 Abs. 4, 7 Die Präsidentin/der
  Präsident stimmt nicht.
- **Dates** are `/Date(ms)/` or `/Date(ms+0120)/`, the offset in MINUTES.
- **A procedural vote has business number 1**: an Ordnungsantrag carries
  `BusinessNumber` 1 and `BusinessShortNumber` "00.000" (23 of 4,201). The
  first run looked up "business 1" and recorded a gap; the collector now
  stores such votes with no business.
- **`$count`** answers plain text, not JSON; **errors** come back as JSON
  with a full .NET stack trace.
- **Vote has no totals and no result.** Only positions.
- `BusinessNumber` on Vote is the Business `ID` (20250059 for 25.059), the
  Geschaeftsnummer every source shares; the watchlist keys on it.

### Staenderat votes: works today, open, no key, one spreadsheet per session

`https://www.parlament.ch/centers/documents/de/Abstimmungen_SR_<session>_DE.xlsx`,
listed (incompletely) on `parlament.ch/de/ratsbetrieb/abstimmungen/abstimmung-nr-xls`.
The Staenderat has voted electronically since spring 2014 (protocols in the
Amtliches Bulletin) and publishes spreadsheets **from the Fruehjahrssession
2022**. All 12 ordinary sessions of the 52nd legislature were found: 2,101
votes, 135 to 226 a session, every member's position, the council's own
result and published totals.

Quirks, all measured:

- **File names are not regular.** `2026HS`, `2025WS`, but `2024Frühjahr`
  (2024FS is a 404), and on the Nationalrat side `2023Sommer`,
  `2025SonderMai`, `2026SonderApril`. The listing page links only six of
  the Staenderat files and carries one malformed link. The collector tries
  each spelling in turn and records a gap only when none answers 21 days
  after the session ends (the Herbstsession 2026 file was up seven days
  after the session closed).
- **Two layouts.** To the Sommersession 2024 the member block carries a
  "Ratsmitglied (Nr)" row of PersonNumbers, cantons as "AG" and a header
  starting "Abstimmungsdatum"; from the Herbstsession 2024 the number row is
  gone, cantons are German names ("Appenzell A.-Rh.") and the header starts
  "Geschäftsnummer". Columns shift between sessions of one layout. The
  parser finds everything by its label.
- **No PersonNumber in the newer files**, so a position is matched to a
  member by surname, first name and then canton; an unmatched name is
  dropped and recorded as a gap, never guessed. All 46 names of every
  newer sheet matched the 277 members sitting since December 2023.
- **Spellings vary**: "Ja"/"ja", "Hat nicht teilgenommen"/"hat nicht
  teilgenommen", "Entschuldigt gem. Art. 57 Abs. 4"/"entschuldigt", one
  "anwesend".
- **A vote with no business**: sr-7875 (8 December 2025) has no
  Geschaeftsnummer and 0 yes, 0 no, 45 absent; the older sheets pad each
  meaning with " | * | *".

### Curia Vista (web): works, HTML

`parlament.ch/de/ratsbetrieb/suche-curia-vista/geschaeft?AffairId=<ID>`
answers 200 (240 KB, a SharePoint page that loads its data by script). It
is the human view of the same Business records; the OData service is the
machine one, so the collector never scrapes Curia Vista. Links in an
edition should point here.

### Federal popular votes: works today, open, no key

opendata.swiss, dataset "Echtzeitdaten am Abstimmungstag zu eidgenössischen
Abstimmungsvorlagen" (Federal Statistical Office):
`ogd-static.voteinfo-app.ch/v1/ogd/sd-t-17-02-<yyyymmdd>-eidgAbstimmung.json`,
one file per voting day with every proposal's title in four languages and
national, cantonal and communal results. 27 September 2026: the Neutrality
initiative (29.8% yes) and the food-security initiative (27.5%); 14 June
2026: the "Keine 10-Millionen-Schweiz" initiative (45.2%) and the civilian
service act (52.5%, accepted).

Popular initiatives also reach Parliament as Federal Council businesses:
25 of the 241 BRG businesses of the 52nd legislature are "Volksinitiative"
messages, so the collector already sees each initiative when Parliament
debates it (BRG 24.026 individual taxation, 25.018 and 25.035 the
marriage-penalty initiatives). The **Federal Chancellery's chronologies**
of initiatives in signature collection and of referendums
(`bk.admin.ch/ch/d/pore/vi/vis_2_2_5_1.html`, `.../rf/ref_2_2_3_1.html`)
answer 200 but are a script-rendered shell with no data in the HTML; their
data source was not found on 9 October and needs a second probe. That is
where an initiative appears months before Parliament sees it, which is the
channel that matters most to CitizenGO.

### Not available

- **Staenderat positions before spring 2014** (the council voted by show of
  hands). From spring 2014 to winter 2021 the name-list votes are read from
  the Bulletin's PDF protocols since 13 November 2026 (src/ch_sr_bulletin.py,
  tests/fixtures/ch/sr_bulletin/PROBE.md): about 1,800 votes, the final
  votes, votes on the whole, spending-brake votes and votes on request; the
  other ~2,300 have totals only and are not stored.
- **Petitions to Parliament** exist only as businesses (153 in the 52nd
  legislature, type "Pet."); there is no e-petition site with signature
  counts.

## Phase plan

**Committee agendas (11 October 2026): not built.** Committee meetings are confidential; each committee publishes only a planning PDF of meeting dates (Sitzungsplanung), and the Webservices' Preconsultation records carry no forward dates. The week ahead stays the sessions programme.

1. **Phase 1 (built):** members, sessions, businesses in DE and FR, both
   councils' votes, positions on our ground, the watchlist by number.
2. **Phase 1b: the Swiss terms.** Christopher's decision on the proposals
   above, then a re-run with `--reclassify`.
3. **Phase 2: the edition.** A Swiss monitor and triage on the US pattern
   (`tools/us_monitor.py`, `tools/us_triage.py`), to Christopher by Slack DM.
   Session-driven: four three-week sessions a year plus a special session,
   so most weeks are quiet and four are full. **Week ahead built 10 October 2026** (branch `parity-week-ahead`, `src/agendas/ch.py`, a step of the weekly job): the councils' `Meeting` and `Subject` records by business number; none ahead until the Wintersession programme is in the open data.
4. **Phase 3: initiatives and referendums.** The voteinfo results, and the
   Chancellery's signature-collection chronology once its data source is
   found. Consultations (Vernehmlassungen, fedlex.admin.ch, answers 200) and
   the Amtliches Bulletin (`Transcript`) for debate packs.
5. **Phase 4: cantonal parliaments.** CH7a BUILT 13 October 2026 (branch
   `regions-ch`): Zürich, Bern, Geneva, Vaud and Ticino, a Cantons section
   in the edition; Basel-Stadt, Basel-Landschaft, St. Gallen, Thurgau and
   Aargau refused by robots.txt. See docs/switzerland-cantons-scope.md.

## Cantonal parliaments (probed and partly built: docs/switzerland-cantons-scope.md)

26 cantons, each with its own parliament (Grosser Rat, Kantonsrat, Landrat,
Grand Conseil, Gran Consiglio), most with their own business databases, and
no aggregator comparable to Open States. Zürich (Kantonsrat), Bern (Grosser
Rat), Luzern, Uri, Schwyz, Obwalden, Nidwalden, Glarus (Landrat; the
Landsgemeinde legislates), Zug, Fribourg/Freiburg (bilingual), Solothurn,
Basel-Stadt, Basel-Landschaft, Schaffhausen, Appenzell Ausserrhoden,
Appenzell Innerrhoden (Landsgemeinde), St. Gallen, Graubünden (trilingual),
Aargau, Thurgau, Ticino (Italian), Vaud, Valais/Wallis (bilingual),
Neuchâtel, Genève, Jura. Much of our ground is cantonal (schools and sex
education, cantonal assisted-suicide rules in Vaud, Neuchâtel and Valais,
the burqa bans of Ticino and St. Gallen before the federal one), so a block
by salience (Genève, Vaud, Zürich, Bern, Ticino) is the likely start.

## Shared files touched (13 branches will merge)

- `src/db.py`: five `ch_*` names in `TABLES`; `ch_store.ensure_schema` in
  `init_db`. 9 lines.
- `tools/coverage.py`: "Switzerland weekly" in `PIPELINES`,
  `PIPELINE_FEEDS` and `AWAITING_FIRST_RUN`; four `ch_*` rows in `FEEDS`.
  18 lines.
- `.github/workflows/alert.yml`: "Switzerland weekly" in the watched list.
  1 line.

Nothing else outside the Swiss files: no taxonomy, no `src/http.py`
change, no change to `tools/mini_run.sh` (it runs `jobs/ch-weekly.sh` by
name).

### Chamber layer: debates, speeches and questions (parity layer 5, 10 October 2026)

Built: the Amtliches Bulletin speech by speech (OData `Transcript`, Language DE, Type 1; business titles from `SubjectBusiness`), `tools/ch_chamber.py`, a step of the Swiss weekly. Each speech is read with the list of its own language (function words decide; `LanguageOfText` is empty for a third of speeches), and 'IVG' outside an abortion paragraph is masked as the disability-insurance law (measured: ten false abortion hits on the 26.029 inclusion bill). Questions are not collected here: the edition already carries the Vorstösse. Herbstsession 2026 (7 September to 2 October): 2,399 speeches read, 70 on our ground.

## Waiting on Chris

1. **The Swiss terms** above: which go into the shared lists, and where (a
   Swiss section in each source markdown, or a Swiss addendum file).
2. **Scope calls**: individual taxation and the marriage penalty (area 9?);
   the E-ID; the burqa ban (Verhüllungsverbot); antisemitism (as in the US
   question); domestic violence and femicide (area 5 tier 2, or out).
3. **Review `config/watchlist-ch.yaml`** (ten businesses, drafted by Claude).
4. **Merge the `switzerland` branch** when ready: GitHub schedules only from
   main, and the shared-file edits above need merging with the other
   country branches.
5. **On the Mac Mini**: copy the plist to `~/Library/LaunchAgents` and
   `launchctl bootstrap` it (the line is in the plist), after the merge.
   Optionally an `HC_CH_WEEKLY` heartbeat URL in `~/runner/env`.
6. **Italian**: whether the Italy scoping's list should also run on the
   Italian texts here (every business has one).
7. **A Swiss reader**: none of the German or French proposals has been read
   by someone who campaigns in Switzerland.

## Decisions of 10 October 2026 (applied at the countries merge)

Recorded in `docs/country-decisions-2026-10-10.md`. Shared: accents fold and non-ASCII letters are word characters in the filter (X3); member positions are stored for every vote (X15); the AI judge stays off (X16).

Applied on the `countries` branch:

- German additions (CH2 individual taxation area 9, CH3 E-ID, CH4 burqa ban) in `config/taxonomy-atch.yaml`, French in `config/taxonomy-fr.yaml`; both loaded for `ch`.
- X15: positions now read for every division, our ground first.

Later phases and items for Chris (not built at the merge):

- Phase: the Italian texts (CH6). BUILT 10 October 2026 (branch `parity-phases-a`): see "CH6, as built" below.
- The scope's veto on the Quebec IVG term and guard on euthanasie change base terms, so they are not in the addendum. BUILT for IVG on 11 October 2026 (branch `ch-ivg-guard`): the addendum's `- **Replaces:** IVG` line (tools/generate_taxonomy.py) swaps Quebec's bare IVG for `IVG [only: fr, be]` and, for `ch`, IVG guarded by abortion or pregnancy words (French, German, Italian); taxonomy-it does the same. It applies to every Swiss path that loads the lists (votes, businesses, chamber, petitions, agenda, sweep). Measured on the store of 11 October 2026: 14 divisions lose area 1 (22.062 x5, 24.066 x5, 24.078 x4), no business or speech changes, and France and Belgium are unchanged. After it lands, run the Swiss weekly once with `CH_RECLASSIFY=true` (docs/mac-mini.md), then `tools/country_5ca.py --cc ch --prune-off-ground`.
- Member profiles (handover item 3, built 10 October 2026, branch `parity-profiles`): `profiles/ch/` from the store each weekly run (`tools/member_profiles.py ch`, src/member_profiles.py): party, chamber, constituency, every recorded position on a vote on our ground as the edition classifies it, verbatim, with the basis of the party at the vote; no verdicts, no DM.

## CH6, as built (10 October 2026, branch `parity-phases-a`)

`tools/ch_rollcalls.py` reads a third language: every business's Italian
record (`Language eq 'IT'`) alongside the German and French, and matches
`config/taxonomy-it.yaml` for `ch` (its `[only: it]` terms dropped) on the
Italian title and submitted text. New columns on `ch_businesses`:
`title_it`, `areas_it`, `terms_it`, `tier_it`; `areas` is now the union of
all three languages and the watchlist. A business refreshed in German and
French only keeps its stored Italian result; one with no Italian record is
marked (`title_it = ''`) and not asked again. The Italian list is never run
on a vote's own text (written in German or French, where Italian terms are
false friends: "IVG").

Measured over the 52nd legislature (10,178 businesses, 10 October 2026):
6,739 have an Italian record (3,416 of the 3,564 Fragestunde questions do
not); the Italian list matches 431; **56 businesses are on our ground by
the Italian text alone**, mostly WHO and International Health Regulations
motions (area 7: "OMS", "Regolamento sanitario internazionale", 25), then
sexual violence, smartphones in schools, international adoption,
deepfakes. Noise to watch in the next term-list round: tier-1 "vita umana"
caught three biodiversity and health-insurance titles, "accanimento
terapeutico" one used figuratively (the Energy Charter Treaty). The Swiss
edition's coverage note says the Italian texts are read.

## 5CA and stance sign-off (built 10 October 2026, branch `parity-5ca`)

Phase list: **done** (docs/5ca-notes.md, "The new country editions"). `config/ch_stance.yaml` holds 3 bill direction(s) (Claude's drafts from the watchlist) and 82 vote reading(s): 1 with proposed values, 0 procedural, 81 need reading, 0 confirmed. Guide: `docs/5ca-ch-readings.md`; confirm with `python3 tools/country_5ca.py --cc ch --sign-from-doc --by NAME`. Sheets (`data/5ca/ch-5ca-*.csv`) appear only once a reading is confirmed. Waiting on Chris: who signs for Switzerland (`config/stance_signers.yaml`). 24.026 (individual taxation) has no direction until Chris confirms it is our ground (the watchlist's own note).

Which to sign first (11 October 2026, src/shortlist5ca.py): `docs/5ca-ch-shortlist.md` ranks the 82 waiting readings (decisive votes on watched bills, close or split votes, a meaning line ready, campaigns and briefs, recent first; procedural, near-unanimous and amendment votes sink) with each one's exact sign-off command, rewritten every Sunday; the weekly stance digest leads with its top 5. Top on 11 October: `nr-36076` (2026-04-29, a vote on the whole text; the decisive one; this year). It confirms nothing.

Posting to Chris (11 October 2026, src/country5ca_post.py, branch `ukp3-5ca-post`): `python3 tools/country_5ca_post.py --cc ch [--area N] [--to canvas|dm|both] [--dry-run]` renders each chamber and area's 5CA from CONFIRMED readings only and sends it to Chris alone, as a canvas shared with his user id (never a channel) and/or a DM; a rerun rewrites the same canvas in place (`data/5ca/country-post-state.json`). The Sunday judge job refreshes the canvases whose confirmed readings changed (`--refresh`); with none confirmed it sends nothing.

## Debate packs (built 10 October 2026, branch `camp-debate-packs`)

A manual command, like the UK and German packs; no scheduled job:

    python3 tools/country_debate_pack.py --country ch --date YYYY-MM-DD --list
    python3 tools/country_debate_pack.py --country ch --date YYYY-MM-DD --item 25.3944 [--speakers "Name; Name"]
    python3 tools/country_debate_pack.py --country ch --date YYYY-MM-DD --find "<words of the title>"
    python3 tools/country_debate_pack.py --pack data/packs/ch-<date>-<slug> --onside

It writes `data/packs/ch-<date>-<slug>/`: `pack.md` and `checklist.md` in German (the frame is
translated in `src/debatepack_i18n.py`; titles, names and positions stay the source's own words),
`members.csv`, `pack.json`, and an English `README.md`. It reads the store only (the item through
this country's edition classification, votes by ID), fetches nothing and calls no AI. Members: every member's recorded position on the bill's decisive votes (final, rejection) and on the latest watched or tier-1 votes on the same areas, the split by group, and the members who broke with their group's majority (arithmetic on the record, never a stance).
Agenda slot: read by bill key from the `country_agenda` table (the week-ahead layer, src/agenda.py) once the country's weekly step has read the agenda; until then the pack says the agenda is not collected. Likely speakers: no source here publishes a speakers' list ahead, so they are named by
hand with `--speakers` (matched to the member list) once known. Placements come only from
readings confirmed in `config/ch_stance.yaml`; none is confirmed yet, so every pack shows
"Freigabe ausstehend" (awaiting sign-off) and places nobody. See docs/debate-pack-social.md, "New
countries".

## Same-day vote briefs (built 10 October 2026, branch `parity-vote-briefs`)

Handover item 1: a brief for each watched or tier-1 vote, naming the members who voted against their group's majority, one DM to Chris per run, de-duplicated in `data/vote-briefs/ch.json` (`src/country_vote_brief.py`, step in `jobs/ch-weekly.sh`). Read daily as well (jobs/vote-briefs-daily.sh, 21:40 Mon-Fri and 06:40 Tue-Sat London): the Nationalrat's votes during a session (OData); the Ständerat's come with the weekly, as its spreadsheets do. See docs/mac-mini.md, "Vote briefs for the new countries".

## Vote meanings (built 11 October 2026, branch `ukp-meanings`)

What a Yes and a No meant, in English, for every watched and tier-1 vote (src/vote_meanings.py): rules first, then the free session judge in the Sunday editions-session-judge job after the editions' scores, within the same ~100 items a week; stored per division in `vote_meanings`; a person overrides any line in `config/vote-meanings-ch.yaml`. Shown in the edition, vote briefs, profiles, debate packs and docs/5ca-ch-readings.md. On the store of 11 October 2026: 82 watched or tier-1 votes, 32 with an English rule line, 50 whose rule line quotes the source (offered to the session judge), 0 the rules cannot read. Sample: [docs/vote-meaning-samples/ch.md](vote-meaning-samples/ch.md).

## Daily sweep of new items (built 11 October 2026, branch `ukp-day-sweep`)

Phase list: **done**. A same-day alert for new bills, motions, questions and agenda points on our ground, watched or tier 1 with the minimum evidence, a step of the daily vote-briefs job (`jobs/vote-briefs-daily.sh`) with one DM to Chris for the vote briefs and the new items together, de-duplicated against the weekly editions, the vote briefs and `data/day-sweep/ch.json` (`src/country_day_sweep.py`, `src/day_sweep_sources.py`). Read every daily run: businesses submitted in the window (Curia Vista through OData, German and French; motions and postulates are new items, interpellations and questions are questions) and the sessions programme. Between sessions there is little to read and nothing ahead. See docs/mac-mini.md, "Daily sweep of new items for the new countries", and `docs/day-sweep-samples/`.

## Vote page, vote tracker and bill timelines (11 October 2026, branch `ukp-vote-pages`)

- `partner_site/ch-votes.html` (UK feature parity, `tools/make_country_votes.py`, src/country_votes.py), a step of `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only; Monday's deploy ships it, behind the partner passphrase): the votes on our ground as the edition classifies them, latest 300 listed, each with the store's tally and result in the chamber's words, the split by party or group, who voted against their group's majority (recorded positions with the party at the vote only; the non-attached never counted, #80) and every member's position verbatim, with a member search. Party: the party or group the vote record names at each vote.
- Records only: no vote is labelled for or against our side until its reading in `config/ch_stance.yaml` is CONFIRMED; until then the page says "awaiting sign-off" and carries no direction.
- Listed in the multi-country tracker (`partner_site/votes-countries.html`); watched bills in `partner_site/bill-timelines.html` with introduction and the latest stage with its date, as the store keeps them, agenda slots (`country_agenda`) and recorded votes.

Member intelligence: **built** 11 October 2026 (`tools/member_intel.py ch`, a step of `jobs/ch-weekly.sh`, branch `ukp-member-intel`): committee memberships (`MemberCommittee`) and the register of interests (`PersonInterest`, the Interessenbindungen: organisation, type, function, paid or honorary) from ws.parlament.ch, sitting members only. SGK, WBK and RK, and pro-life, church, assisted-dying and LGBT organisations among the interests, are flagged on our ground (by name). The parliamentary groups (parlamentarische Gruppen) are not in the OData.

Attendance (11 October 2026, branch `ukp2-attendance`): committee meetings are confidential, so no committee attendance. Plenary vote participation is DERIVED from the stored votes ('Nicht teilgenommen', 'Entschuldigt'; the presiding member left out) and shown in profiles and debate packs with its basis.

## Petitions and consultations, as built (11 October 2026, branch `ukp-petitions-consult`)

- **Vernehmlassungen: built**, from the fedlex SPARQL endpoint (status 2, running; the ConsultationPhase end date is the deadline). 28 running on 11 October.
- **Petitionen: built**, Curia Vista OData, BusinessType 10, the last year's submissions. No counts.
- **Volksinitiativen in collection: built** from the Federal Gazette notices (Vorprüfung without a Zustandekommen, Rückzug or Fristablauf notice); the deadline is computed as 18 months after the Vorprüfung (Art. 71 BPR), and labelled so. The Bundeskanzlei's own list is a chart whose data API robots.txt disallows.

Shared machinery: `src/petitions.py` (one table, `country_petitions`, with signature snapshots and a run log), `src/petition_sources/ch.py`, `tools/country_petitions.py ch` as a step of `jobs/ch-weekly.sh` before the edition. The edition's "Petitions and consultations" section shows items on our ground that are new (the first run is the baseline), crossed a threshold, gained 10,000 signatures or votes in the week, or close within a fortnight, with a "For campaigns" line when an open item is near a threshold, closing or taking responses. `--report` lists every open item on our ground.

## Speech clips (built 11 October 2026, branch `ukp-speech-clips`)

`tools/country_clips.py` (src/country_clips.py; docs/debate-pack-social.md, "Speech clips, new countries"): `pick ch` ranks the speeches on our ground in `ch_speeches` (or the day read live with `--live`) and writes a pack with a passage per speaker; `cut` fetches only each speech's span of official video, aligns the passage with Whisper and renders captioned 9:16 and 16:9 clips with the source credit. Manual, no job, nothing posted. Source, terms and status in `config/clip-sources.yaml`.

**Status: open.** Each Bulletin speech (`transcript:<ID>`) has its own MP4, the Bulletin's own download (`par-pcache.simplex.tv/content/simvid_1.mp4?externalid=<ID>`). The terms allow non-commercial use with '(c) ParlCH' and no added graphic elements that change the meaning, so the clips carry captions, name plate and credit but no CitizenGO logo. Sample pack (locate only; no ffmpeg on the laptop): 25.455 Feministische Verfassungsrevision, Ständerat 29 September 2026, four speakers located.

## Debate report (built 11 October 2026, branch `ukp2-debate-report`)

`tools/country_debate_report.py` (src/country_debatereport.py; docs/debate-pack-social.md, "Debate report, new countries"): after a debate, an English report from templates over the record (each speaker on our ground with a verbatim passage in the language spoken and its translation, by a person or the free session judge on the Mini; the bill's votes and the latest on the same ground, with tallies, group splits and vote meanings) and draft social copy; a DM to Chris alone for approval; after `--approve --by NAME`, `--publish` makes the Slack canvas shared with Chris alone. Manual, no job, no paid AI, nothing posted to a channel or a social network. AWAITING SIGN-OFF, with no verdicts, until the readings of the votes shown are confirmed.

## Words since the last vote (built 11 October 2026, branch `ukp2-since-last-vote`)

`tools/country_since_vote.py --cc ch` (src/country_since_vote.py; docs/debate-pack-social.md, "Between votes, new countries"): per area, each member's last recorded vote on it and their speeches since, with excerpts. Drift is named only once the vote's reading is confirmed and a person or the free session judge has read the words (`--queue-out` / `--reads`); until then "awaiting sign-off", ranked by recency and volume. Manual, no job; `tools/member_profiles.py ch --since-vote` adds it to the profiles. Every member's vote is recorded, so drift can be named once a reading is confirmed and the words read. Sample: `docs/since-vote-samples/ch-2026-10-11.md`. Found while hand-checking: the French taxonomy's `IVG` (abortion) also matches the German `IVG` (Invalidenversicherungsgesetz), so the AHV survivors' pension votes of 24 September 2025 (24.078) are tier 1, area 1; reported to Chris.

Length of service: **built** 11 October 2026 (`tools/member_service.py ch`, a step of `jobs/ch-weekly.sh`, branch `ukp2-service`): every Nationalrat and Ständerat period since 1848 from ws.parlament.ch's MemberCouncilHistory, with party and Fraktion per period (726 periods and 1,450 dated spells for the 277 listed members, one OData request a week). Profiles say "serving since" (the current unbroken run in the member's council) and the earlier periods; the vote pages a service line per member. See docs/country-parity-handover.md, section 3c.

## Government consultations and publications (gov_docs, 16 October 2026)

UK parity for "government consultations and publications": `src/gov_doc_sources/ch.py`, run by `tools/country_gov_docs.py ch` into `gov_docs`. The edition adapter supplies the taxonomies (taxonomy-atch for German, taxonomy-fr for French). No key anywhere.

Sources used:

- **Vernehmlassungen (mirror).** `src/petition_sources/ch.py` already reads the running consultations from the fedlex SPARQL endpoint into `country_petitions` (cc 'ch', source 'vl', kind 'consultation') each week, with the consultation phase's end date. The gov_docs step re-files those rows: a draft Verordnung is a `regulation_draft`, anything else (a law, a constitutional amendment, a treaty) a `bill_draft`; `closing_date` is the deadline. The petition rows name no department ("Bundesverwaltung"), so neither does the mirror.
- **News Service Bund** (`https://www.newsd.admin.ch/newsd/feeds/rss?lang=de&org-nr=1&offer-nr=`): the federal administration's own RSS of its press releases, in German, about 500 items or two months, each naming its office in `<author>` (the Federal Council, departments, offices). `press_release`; the Federal Statistical Office's items are `statistics`.
- **Official Compilation (AS)** through the fedlex SPARQL endpoint (`https://fedlex.data.admin.ch/sparqlendpoint`, documented and keyless, already in DOCUMENTED_APIS): every act published in the AS in the window (`eli/oc/...`) with its `jolux:typeDocument`. Bundesgesetz (resource-type 21) and Bundesbeschluss subject to referendum (36) are `law` (body Bundesversammlung); Verordnung des Bundesrates (29), Departementsverordnung (26) and Amtsverordnung (27) are `regulation`. Corrections (17), treaty scope notices (11) and international texts (31, 32) are left out.

robots.txt, read 16 October 2026:

- www.newsd.admin.ch: `/robots.txt` answers 404, so no rules apply (RFC 9309).
- www.admin.ch and www.news.admin.ch (the item links): `User-agent: *` / `Disallow:` (empty). The item pages are not read; the feed carries title, date, office and lead.
- fedlex.data.admin.ch `/sparqlendpoint`: documented API (exempt).

Routes tried that were not used: www.admin.ch's press release listing and www.news.admin.ch are Nuxt JavaScript applications (the HTML carries no items); the News Service Bund feed is the same content as RSS.

Measured, live run of 16 October 2026 against a scratch store (`.probe/scratch-ch.db`, the pulled store's `country_petitions` copied read-only; under 10 s): Vernehmlassungen mirror 28 listed, all with a deadline (12 October 2026 to 19 January 2027), 0 on our ground (as the petitions layer also found). News Service Bund 499 listed (12 August to 16 October), 2 on our ground. AS 110 acts and ordinances in the window (161 publications), 0 on our ground (amendments in the AS carry the base act's title, so few match). In all 637 listed, 2 on our ground, no gaps; no open deadline row on our ground this week.

Examples:

- "Konversionsmassnahmen: Bundesrat offen für gesetzliche Regelung auf Bundesebene", `press_release`, Der Schweizerische Bundesrat, 2 September 2026 (areas 4, 5).
- "Individualbesteuerung tritt 2032 in Kraft", `press_release`, Der Schweizerische Bundesrat, 19 August 2026 (area 9).
- Mirrored, off our ground: "Änderung der Verordnung über die Schweizerische Nationalbibliothek (Dépôt légal numérique)", `regulation_draft`, Bundesverwaltung, closed 12 October 2026.

## Committees: the committees' published decisions (29 October 2026, branch `ch-committee-releases`)

Committee meetings stay confidential (Art. 47 ParlG): no agenda, minutes or
evidence. What each committee publishes after a meeting is a press release
with its decisions (`/press-releases/Pages/mm-<committee>-<n|s>-<date>.aspx`).
`tools/ch_committee_releases.py` reads them in German into
`ch_committee_releases` / `ch_committee_decisions` (one decision per section,
or per business where a section cites several), classified per passage with
taxonomy-atch (IVG masked, #104) plus watchlist-ch; a step of the Swiss
weekly, at most ten minutes. Found through parlament.ch's sitemap (recent
releases only), the links between releases, and, for the backfill to
December 2023, the Internet Archive's CDX index of the folder (discovery
only, approved by Chris on 29 October 2026: "Yes it can"; the site's own news search runs through /_vti_bin/, which robots.txt
disallows). `/ch/committees.html`: a card per business on our issues, each
meeting's decision a line linked to its release, and the committees with
their seats (mi_groups). Partial by nature: decisions only, as the
committee words them.

## Constituencies (29 October 2026)

`/ch/constituencies.html` and a page per canton (`/ch/constituencies/<cd>.html`), the UK's Constituencies page for the federal edition, built like Brazil's (#536): the canton is the constituency, the Nationalrat is elected there by list PR (the six one-seat cantons by plurality), so each canton's record is seats and party strength per party at each election, the members elected, and the Ständerat's races.

- **Results** (`tools/pull_ch_seat_results.py`, `src/ch_seat_results.py`): five BFS files on `dam-api.bfs.admin.ch` (robots.txt 404), listed by opendata.swiss's BFS datasets: the Nationalrat time series by canton and party 1991-2023 (asset 28845369), the 2023 candidates (28845350, 103 MB, only the 200 elected kept, never birth date, profession, residence or sex), the Ständerat's two 2023 rounds (28845370, 30010704) and the party names (28845355). All under opendata.swiss `terms_by` (open use, the source named). Each is read once (about a minute, measured on the Mini), then re-stamped weekly; Data health watches `ch_seat_events`.
- **Not used**: `ogd-static.voteinfo-app.ch` (robots.txt answered 403); the 2019 candidate and Ständerat files (`terms_by_ask`: commercial use needs permission). 2019 is on the pages through the time series (seats and shares).
- **Boundaries**: swisstopo swissBOUNDARIES3D 2026-01, the canton layer, by `tools/fetch_boundaries.py --ch` (LV95 simplified in metres, then swisstopo's approximate formulas to WGS84; 109 KB). Free geodata, © swisstopo. Moutier is in Jura on the 2026 map; it voted in Bern in 2023.
- **2027**: the election of 24 October 2027 will be new BFS assets; add them to `src/ch_seat_results.FILES`.
