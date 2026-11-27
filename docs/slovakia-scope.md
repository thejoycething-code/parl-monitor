# Slovakia: scoping the Národná rada monitor

Probed live on 9 October 2026, from the laptop, through `src/http.py` (the
honest CitizenGO User-Agent, throttled, every response archived under
`data/raw/2026-10-09/`). Every number below was measured, not estimated.
National parliament only: the Národná rada Slovenskej republiky (NR SR) is
unicameral, 150 seats, now in its 9th electoral term (volebné obdobie),
which began on 25 October 2023.

## Decisions already taken (Christopher)

- **Own edition**, delivered to Christopher alone by Slack DM, like the US.
- **Shared taxonomy concept, separate term list.** `config/taxonomy.yaml`
  is never edited. The Slovak terms are PROPOSED below; `config/taxonomy-sk.yaml`
  is generated only after Christopher approves them.
- **National parliament first.**
- **Mac Mini first, GitHub Actions as backup**, as for the Australia weekly.
  No new paid services. Nothing is ever posted publicly.

## The finding that shapes everything

**The English taxonomy is blind to Slovak, and Slovak titles hide the
subject behind a law number.** Run over all 1,551 parliamentary prints
(tlače) of the 9th term, `config/taxonomy.yaml` matched **one**: a
resolution on the European Citizens' Initiative "My Voice, My Choice",
caught only because the English campaign name sits in its Slovak title.
Over 4,606 recorded votes it matched one; over 358 interpellations, none.
Germany's lesson again, more sharply.

A Slovak print is titled by the act it amends, not by what it does:

> Návrh poslancov ... na vydanie zákona, ktorým sa mení zákon č. 73/1986 Zb.
> o umelom prerušení tehotenstva v znení neskorších predpisov

So the term list has to know two things: the words, as **stems** (Slovak
inflects: *prerušenie, prerušenia, prerušení*), and the **numbers of the
laws** that carry our ground (73/1986 on abortion, 36/2005 the Family Act,
308/1991 on religious freedom and the churches). Eleven of the prints on our
ground were found only by a law number.

The first draft wrote `umel* prerušeni* tehotenstva` and missed both
abortion bills of the term: *prerušení* ends in í, not i. A stem must stop
before the case ending (`preruš*`). The test suite now holds that case.

**And some prints say nothing at all.** The government's constitutional
amendment of 2025 (tlač 733: two sexes only, sovereignty on cultural and
ethical questions, parental consent for sex education, adoption for married
couples, a surrogacy ban; adopted 26 September 2025 by 90 votes to 7) is
titled only "Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava
Slovenskej republiky", like 20 other prints this term. No term can find it.
That is what `config/watchlist-sk.yaml` is for, applied by print key, never
by title. Reading the bill documents (phase 2) is the lasting fix.

### How much touches CitizenGO ground (measured with the proposed terms)

Titles and vote labels only, 9th term to 9 October 2026, area 11
(migration) excluded as everywhere else:

| | Read | Any area | On our ground | Tier 1 on our ground |
|---|---|---|---|---|
| Prints (tlače), every type | 1,551 | 64 | 50 (+1 watchlist: 733) | 19 |
| Recorded votes | 4,606 | 180 | 144 (+13 on tlač 733) | 31 |
| Interpellations | 358 | 16 | 15 | 3 |

Votes on our ground fall on **36 prints**; joined to their print by number,
every one of the 145 is found (a vote's label nearly always repeats the
print's title, so the join adds little here, unlike the US).

By area, prints on our ground: parental rights and education 21, marriage
and family 11, abortion 6, sex-based rights 6, freedom of religion 5, free
speech 4 (migration 14, collated only). Votes: free speech 54 (almost all
on the 2025 NGO law, 213/1997, see "Waiting on Chris"), parental rights and
education 50, marriage and family 23, sex-based rights 8, freedom of
religion 7, abortion 4.

What it found, for flavour: both abortion bills (tlač 234, Bittó Cigániková
and Szalay; tlač 593, Záborská and Vašečka, rejected at first reading on
15 April 2025, 25 for, 41 against, 74 abstaining), two resolutions against
the European Parliament's push for an EU right to abortion (266, 285), the
"My Voice, My Choice" resolution (845), eight amendments to the Family Act,
the church-financing bills (370/2019), a resolution on opening a Holy See
mission (1363), a bill on protecting minors in the digital environment
(1367), and an interpellation on the administrative change of sex in the
civil registers.

The tier-2 net is loose on purpose (it goes to triage): "školský zákon"
(the Education Act) alone brings in 14 prints, most of them about school
meals, funding or calendars.

## What Slovakia publishes

### NR SR open data: works today, open, no key, JSON

`https://www.nrsr.sk/opendata/1/sk/<Controller>/<Action>?termNr=9`. It is
listed in the national open-data catalogue (data.slovensko.sk, publisher
"Kancelária Národnej rady SR", 14 datasets, found through the catalogue's
SPARQL endpoint `data.slovensko.sk/api/sparql`), but documented nowhere:
there is no help page, no Swagger, and `/opendata/` is a 404. The catalogue
lists members, meetings, programmes and prints; the vote and interpellation
endpoints were found by probing. Measured:

| Endpoint | Returns (term 9) | Size | Time |
|---|---|---|---|
| `General/ParliamentaryTerms` | 9 terms since 1994 | 1 KB | 0.3 s |
| `General/Meetings?termNr=9` | 64 meetings (schôdze), the latest the 63rd from 16 September 2026 | 10 KB | 0.6 s |
| `General/MeetingProgram?termNr=9&meetingNr=61` | the agenda, point by point, with print numbers | 173 KB | 0.7 s |
| `MP/MembersOfParliament?termNr=9` | 194 members (150 seats plus substitutes), with PoslanecID, list party, latest club | 153 KB | 0.6 s |
| `MP/Clubs?termNr=9` | 7 clubs, with member counts | 4 KB | 1.3 s |
| `Bill/Bills?termNr=9` | **1,551 prints, every type, in one call** | 387 KB | 0.6 s |
| `Bill/BillsOfType?termNr=9&typeId=1` | the same, one type (926 bills) | | 0.5 s |
| `Bill/BillTypes` | 6 types: bill, information, report, other, treaty, petition | | 0.2 s |
| `Voting/Votings?termNr=9` | **4,606 votes with totals, in one call**, newest 6 October 2026 | 3.0 MB | 1.5 to 6.5 s |
| `Interpellation/Interpellations?termNr=9` | 358 interpellations, with addressee, answer date, verdict | | 2.8 s |

Not found (404): any per-vote positions endpoint (twelve names tried, among
them `Voting/VotingResult`, `Voting/Votes`, `Voting/MPVotes`), a bill detail
endpoint, and `MP/Interpellations`. `Voting/Votings` ignores a `meetingNr`
parameter and always returns the whole term. No rate limiting seen across
about 30 calls; no `robots.txt` (404).

**Quirks, all measured:**

- **No positions.** The vote list carries totals only. Who voted how is on
  the web pages below.
- **`countNotPresent` is wrong on 568 of 4,570 open votes** (12%): present
  plus absent comes to 152, 149 or 148 seats instead of 150. Present always
  equals for + against + abstained + not voting, so those four are the check
  against the per-member page, never the absent count. On the 2025
  constitutional amendment the open data says 53 absent; the page shows 51.
- **`isConstitutionalLaw` is false on every vote of the term**, including the
  final vote on the constitutional amendment. Stored as published, never
  relied on.
- **Prints' open-data `id` is not the web MasterID** (tlač 1178 is id 11088
  in the open data and MasterID 10646 on the web). Link to a print by its
  number instead: `Default.aspx?sid=zakony/cpt&ZakZborID=13&CisObdobia=9&ID=<tlač>`.
- **Vote IDs are global** (51,426 to 58,451 in this term, not dense) and so
  make a safe key. 804 votes carry no print (procedure, elections, the
  roll-call "prezentácia"); 36 are secret ballots with no positions.
- Dates come as `2023-10-25T00:00:00`; votes carry a real time.

### NR SR web pages: works today, open, no key, HTML, SLOW

- **Positions:** `www.nrsr.sk/web/Default.aspx?sid=schodze/hlasovanie/hlasklub&ID=<vote id>`.
  One page per vote, about 93 KB, every member's position as a code
  (`[Z]` za, `[P]` proti, `[?]` zdržal sa, `[N]` nehlasoval, `[0]`
  neprítomný) with their PoslanecID, grouped by club. Club at the time of
  the vote comes free, as party does in Canada. Parsed and checked against
  the open-data totals: 150 positions on each fixture, totals agree.
- **Speed is the constraint.** The same kind of page took 10.8, 96, 63, 49,
  1.7 and 2.0 seconds at different times of the same morning; the print
  detail page took 70 seconds. During the live run (05:14 to 05:39 London)
  141 pages came in 1,500 seconds: median 3 seconds a page, one in ten over
  32 seconds, the slowest 183. It is the server, not throttling: no 429s, no
  errors, just slow first bytes. So the collector reads positions only for votes on our
  ground and stops at a clock budget; a full term (4,570 pages) is
  possible with `--positions all` but would take days and is not proposed.
- **Print detail:** `Default.aspx?sid=zakony/zakon&MasterID=<id>` gives the
  stage of the legislative process, the proposer, committees and the
  attached documents (`Dynamic/Download.aspx?DocID=<n>`: the bill text and
  the explanatory memorandum, PDF or Word). Phase 2.
- **Vote list per meeting:** `sid=schodze/hlasovanie/vyhladavanie_vysledok&...&CisSchodze=<n>`,
  paged by ASP.NET postback. Not needed: the open data has every vote.

### data.slovensko.sk (national catalogue)

The old CKAN API at data.gov.sk is gone (the host now serves a JavaScript
app). The catalogue's SPARQL endpoint works and is how the NR SR datasets
were found. Everything else NR SR-related in it is election results from the
Statistical Office. Nothing there that the parliament's own API lacks.

### Not probed yet

Debates (`sid=schodze/rozprava`, video and stenographic records), committee
pages (`sid=vybory/schodze`), the Question Time records, and EUROVOC tags on
prints (the site offers a EUROVOC search, `sid=zakony/eurovoc_search`; if
each print carries descriptors, they would play the part the CRS subject
terms play in the US). Phase 2.

## Phase 1: built, 9 October 2026

`tools/sk_rollcalls.py` into `sk_members`, `sk_bills`, `sk_divisions`,
`sk_votes` and `sk_interpellations` (schema in `src/sk_store.py`, declared in
`db.TABLES`). Keys: a member is the PoslanecID; a print is `'<term>/<tlač>'`
(`'9/733'`), because print numbers restart each term; a vote is the
parliament's own voting ID.

- **Five open-data calls** read every member, print, vote and
  interpellation of the term and re-stamp them, so all four tables move
  every week, recess included (coverage watches all four).
- **Votes inherit their print's areas**; `own_areas` keeps the vote's own
  match apart, as in the US.
- **Positions only on our ground**, newest first, until a 45-minute budget
  runs out; `positions_at` records what has been read, so the next run
  resumes. A reclassification that brings a vote onto our ground queues it.
- **Checked, not trusted:** a page whose positions disagree with the totals
  is stored and recorded as a gap; a page with no positions stores nothing
  and is a gap; a secret ballot is never fetched.
- **No taxonomy until approved.** Without `config/taxonomy-sk.yaml` the
  collector runs with no terms at all (never the English list): everything
  is stored, only watchlisted prints (tlač 733) are on our ground, and only
  their 13 votes get positions. `--taxonomy <file>` points it at a draft.
  After approval, a `--reclassify` (or the workflow's reclassify input)
  re-derives every area offline and the next run reads the new votes'
  positions.
- Exit code 3 means "stored what it could, recorded gaps"; the job still
  publishes on the Mini.

Live run into a scratch database with the proposed terms, 9 October 2026:


| | Stored | On our ground |
|---|---|---|
| Members | 194 | |
| Prints | 1,551 | 51 (50 by terms, 1 by watchlist) |
| Votes | 4,606 | 157 |
| Vote pages read | 141 of 157 in a 25-minute budget | |
| Positions | 21,150 | |
| Interpellations | 358 | 15 |

The five open-data calls took under 20 seconds together; everything else
was vote pages. **No gaps**: every page's positions agreed with the
open-data totals for, against, abstained and not voting. The remaining 16
pages drain on the next run. One example of what the club breakdown shows:
on the constitutional amendment's final vote, all 33 PS members were
recorded absent and SaS cast the only seven votes against.

Tests: `tests/test_sk_rollcalls.py`, 36 tests on real responses saved under
`tests/fixtures/sk/` (the open-data lists, cut to a few records each, and
two vote pages: the constitutional amendment's final vote and the 2025
abortion bill's first reading). A test-only term list sits beside them;
it is not the proposed taxonomy.

### The weekly job (Mini first)

| Job | Mini (launchd, London) | GitHub backup (UTC) | Gate |
|---|---|---|---|
| `sk-weekly` | Tuesdays 02:00 | Tuesdays 02:00, retry 04:00 | `MINI_LAST_SK_WEEKLY`, grace 200 minutes |

`jobs/sk-weekly.sh` (one script, two callers), `ops/launchd/net.citizengo.parlmonitor.sk-weekly.plist`,
`.github/workflows/sk-weekly.yml`, gated by `mini-check.yml` with
`SK_WEEKLY`. Copied from the Australia weekly, including its newer split:
on GitHub the script only collects (`SK_PUBLISH=false`) and the workflow
publishes in its own guarded steps. The Národná rada sits Tuesday to Friday
in its session weeks, so Tuesday before dawn reads a complete week. Tuesday
02:00 and 04:00 UTC collide with no workflow on main or on the other
country branches.

## Proposed Slovak term list (for approval)

Same thirteen areas and the same tier rules as `config/taxonomy.yaml`:
tier 1 auto-includes, tier 2 goes to triage. `*` ends a stem (`potrat*`
matches potrat, potratu, potratov, potratová); inside a phrase it means that
word inflects. Law numbers match as written in titles. Generated into
`config/taxonomy-sk.yaml` only after sign-off. Every term was run over the
term's prints, votes and interpellations; the counts above are this list.

**1. Abortion.** Tier 1: potrat\*, umel\* preruš\* tehotenstva, 73/1986
(the Abortion Act), interrupci\*, nenaroden\*, ochran\* nenaroden\*,
počat\* život\*, od počatia, potratov\* tabletk\*, mifepriston\*, Medabon,
ochran\* života od počatia, Pochod za život. Tier 2: reprodukčn\* zdravi\*,
reprodukčn\* práv\*, výhrad\* vo svedomí, výhrad\* svedomia, antikoncepci\*,
mŕtvo naroden\*, Down\* syndróm\*, tehotn\* žen\*, prenatáln\* diagnosti\*,
anonymn\* pôrod\*, hniezd\* záchrany (baby boxes).

**2. Assisted dying.** Tier 1: eutanázi\*, asistovan\* samovražd\*,
asistovan\* smr\*, asistovan\* umieran\*, dôstojn\* smr\*. Tier 2:
paliatív\*, hospic\*, nevyliečiteľn\* chor\*, konc\* život\*.

**3. Gender medicine and children.** Tier 1: blokátor\* puberty, zmen\*
pohlav\* (change of sex), rodov\* dysfóri\*, pohlavn\* dysfóri\*, prechod\*
pohlav\*, tranzíci\* pohlav\*. Tier 2: hormonáln\* liečb\*, tranzíci\*,
detranzíci\*, rodov\* tranzíci\*.

**4. Conversion practices.** Tier 1: konverzn\* terapi\*, konverzn\*
praktik\*, reparatívn\* terapi\*.

**5. Sex-based rights and gender ideology.** Tier 1: rodov\* ideológi\*,
genderov\* ideológi\*, Istanbulsk\* dohovor\*, rodov\* identit\*,
biologick\* pohlav\*, dv\* pohlav\* (the 2025 amendment's "two sexes"),
mužské a ženské, LGBT\* (case-sensitive), Stratégi\* rovnosti LGBTIQ.
Tier 2: rodov\* rovnos\*, rodov\* stereotyp\*, transrodov\*, transsexu\*,
násili\* na ženách, rodovo podmienen\* násili\*, genderov\*, sexuáln\*
orientáci\*, homosex\*, antidiskriminačn\* zákon\*, rovnak\* zaobchádzan\*,
154/1994 (civil registers, where a change of sex is recorded), 301/1995
(the birth number, which encodes sex), 365/2004 (the Anti-discrimination Act).

**6. Parental rights and education.** Tier 1: sexuáln\* výchov\*, výchov\*
k manželstvu a rodičovstvu, práv\* rodičov, informovan\* súhlas\* rodič\*,
súhlas\* zákonn\* zástupc\*, domác\* vzdelávan\*, nábožensk\* výchov\*,
telesn\* tresta\*. Tier 2: individuáln\* vzdelávan\*, etick\* výchov\*,
školsk\* zákon\*, obsah\* vzdelávania, vzdelávac\* program\*, ochran\* detí,
ochran\* maloletých, sociáln\* siet\*, sexuáln\* zneužívan\*, mimoškolsk\*
vzdelávan\*, cirkevn\* škol\*, sociálnoprávn\* ochran\*, 245/2008 (the
Education Act), 305/2005 (child protection).

**7. Free speech, online safety, health sovereignty.** Tier 1: slobod\*
prejavu, cenzúr\*, nenávistn\* prejav\*, overovan\* veku, overeni\* veku,
pandemick\* zmluv\*, pandemick\* dohod\*, Medzinárodn\* zdravotn\* predpis\*,
digitáln\* identit\*, digitáln\* eur\*, zahraničn\* agent\*. Tier 2:
dezinformáci\*, hoax\*, extrémizm\*, digitáln\* služb\*, pornografi\*,
Svetov\* zdravotníck\* organizáci\*, WHO, mimovládn\* neziskov\*
organizáci\*, slobod\* zhromažďovania, hanobeni\*, 213/1997 (the NGO Act).

**8. Freedom of religion.** Tier 1: slobod\* náboženstva, slobod\*
vierovyznania, nábožensk\* slobod\*, prenasledovan\* kresťanov, registráci\*
cirkví, financovan\* cirkví, Svät\* stolic\* (the Holy See), slobod\*
svedomia, postaveni\* cirkví, 308/1991 (religious freedom and the churches),
370/2019 (church financing). Tier 2: cirkv\*, cirkevn\*, nábožensk\*
spoločnos\*, duchovn\* služb\*, náboženstv\*, vierovyznan\*, kresťan\*.

**9. Marriage and family.** Tier 1: zväz\* muža a ženy, zväzok medzi mužom a
ženou, registrovan\* partnerstv\*, životn\* partnerstv\*, partnersk\* zväz\*,
36/2005 Z. z. (the Family Act), rovnakého pohlavia, spolužitie osôb. Tier 2:
manželstv\*, osvojeni\*, rozvod\*, rodinn\* politik\*, demografi\*,
pôrodnos\*, natalit\*, rodičovsk\* dôchod\*, rodičovsk\* príspev\*,
náhradn\* starostlivos\*, pestúnsk\*, o rodine.

**10. Surrogacy and embryology.** Tier 1: náhradn\* materstv\*, surogát\*,
umel\* oplodn\*, asistovan\* reprodukci\*, ľudsk\* embry\*, embryonáln\*
kmeňov\*, výskum\* na embryách. Tier 2: embry\*, darcovstv\* vajíčok,
darcovstv\* spermi\*, IVF, neplodnos\*, reprodukčn\* medicín\*.

**11. Migration (collated, never campaigned).** Tier 1: nelegáln\*
migráci\*, migračn\* pakt\*, Pakt o migrácii, nelegáln\* prisťahovalectv\*.
Tier 2: migráci\*, azyl\*, utečen\*, pobyt\* cudzincov, štátn\*
občianstv\*, prisťahovalectv\*.

**12. Prostitution and trafficking.** Tier 1: kupliarstv\*, nevestin\*,
sexuáln\* vykorisťovan\*, kúp\* sexuáln\* služ\*, nákup\* sexuáln\* služ\*,
obchodovan\* so ženami. Tier 2: prostitúci\*, obchodovan\* s ľuďmi,
sexuáln\* služ\*.

**13. Organ donation.** Tier 1: darcovstv\* orgánov, transplantáci\*,
darc\* orgánov, obchodovan\* s orgánmi, odber\* orgánov. Tier 2:
predpokladan\* súhlas\*, ľudsk\* tkan\*.

The machine-readable draft used for every count above is the same list in
the taxonomy YAML format; it will become `docs/keyword-taxonomy-sk.md` and
`config/taxonomy-sk.yaml` (through `tools/generate_taxonomy.py --lang sk`,
as for German) once approved.

## Phase plan

**Week ahead (11 October 2026, branch `gaps-week-ahead`): built.** The programme of each convened sitting from `General/Meetings` and `General/MeetingProgram` (`src/agendas/sk.py`, a step of `jobs/sk-weekly.sh`), print keys ('9/1324'); empty between sittings, as a sitting is convened about a week ahead.

1. **Phase 1 (built):** members, prints, votes, positions on our ground,
   interpellations; weekly on the Mini. Waits only on the term list.
2. **Phase 1b:** generate `taxonomy-sk` after approval, reclassify, read the
   positions it queues (about 160 vote pages, one or two weekly runs at the
   speeds measured); a Slovak triage pass on the judge, as Germany has.
3. **Phase 2: bill documents.** Fetch the attached texts of prints on our
   ground and of prints whose title is only "amends the Constitution / Act
   No. X" (body matching as `src/eudoc.py` does), plus the legislative stage
   from the print detail page, so the board knows a print's status. Also
   probe EUROVOC descriptors.
4. **Phase 3: the edition.** A Slovak section in Christopher's DM edition:
   votes on our ground with club breakdowns, new prints, interpellations,
   and the week ahead from `General/MeetingProgram`.
5. Later: debates (rozprava) for quotes; committees.

### Chamber layer: debates, speeches and questions (parity layer 5, 10 October 2026)

NOT built in this pass. The edition already carries the interpellations (sk_interpellations). The debates (rozprava, stenographic records) were not probed; a `tools/sk_chamber.py` on `src/chamber_store.py` is the route once they are.

**BUILT 11 October 2026 (branch `gaps-speeches`): speeches, `tools/sk_chamber.py`.** The debate record ("Textový prepis rozpravy") answers a plain GET, `www.nrsr.sk/web/Default.aspx?sid=schodze/rozprava/vyhladavanie&CisObdobia=9` (no robots.txt), newest first, twenty rows a page; later pages are the form's own ASP.NET postback (Page$2, ...). Each row: time, meeting and day, the print debated (Tlač), speaker, office, kind of contribution, the text and the speech's own video (tv.nrsr.sk, whose id is the key; a speech under several prints is one row per print, stored once). The chair ("Vstup predsedajúceho" or no kind) is never stored; the club comes from sk_members. The text lags: on 11 October Friday 9 October's afternoon speeches had none yet, so a row without text waits for the next run and Slovakia gets no live read. About ten pages a sitting day at 5 s each; each run walks from the newest page back to --since, the time budget, or the first day read whole that is over four days old. Measured run, 20 September to 9 October 2026: 88 pages, 510 speeches with text, 9 on our ground (the radicalisation bill, Tlač 1448, and the medicines bill, Tlač 1335). A step of the Slovak weekly (`bash tools/chamber_step.sh sk`), before the edition. Sample: `docs/speech-samples/sk.md`. Words since the last vote (profiles) and the debate report now include Slovakia; clips not built.

## Waiting on Chris

1. **Approve, cut or extend the proposed term list** above, so
   `taxonomy-sk` can be generated. Specific calls:
   - **The NGO Act (213/1997, "mimovládne neziskové organizácie")**: the
     2025 amendment that brought 54 votes into area 7. Free speech and civil
     society, or out of scope?
   - **Contraception (antikoncepci\*)**: tier 2 in area 1, as for the US?
   - **The Education Act (245/2008) and "školský zákon"**: tier 2 brings in
     every school bill (14 prints). Keep as a net for triage, or drop and
     rely on the specific terms?
   - **Parental allowance and parental pension (rodičovsk\* príspev\*,
     rodičovsk\* dôchod\*)**: family policy for area 9, or benefits noise?
2. **Confirm the watchlist entry** for tlač 733 (the 2025 constitutional
   amendment, areas 5, 6, 9, 10) and name any other prints you know of whose
   titles hide our ground.
3. **Phase 2 go-ahead** for reading bill documents (the only way past
   "amends Act No. X" titles).
4. **Merge and install**, when you are ready: the branch adds one launchd
   job; it needs the plist copied on the Mini after the merge to main (see
   `docs/mac-mini.md`), and an `MINI_LAST_SK_WEEKLY` variable appears by
   itself after the first Mini run.
5. Nothing here needs a key, an account or a payment.

## Shared files touched (for the merge of the country branches)

Every edit outside Slovakia's own files, kept to added lines only:

- `src/db.py`: five `sk_*` names added to `TABLES`, and two lines in
  `init_db` calling `sk_store.ensure_schema`.
- `tools/coverage.py`: a "Slovakia weekly" entry in `PIPELINES`, four
  `sk_*` rows in `FEEDS`, one entry in `PIPELINE_FEEDS`, one in
  `AWAITING_FIRST_RUN`.
- `.github/workflows/alert.yml`: "Slovakia weekly" added to the watched
  workflows.
- `docs/mac-mini.md`: a "Slovakia weekly" section at the end (the runner
  migration list, `docs/mac-mini-runner.md`, is not on this branch).

Slovakia's own files: `docs/slovakia-scope.md`, `src/sk_store.py`,
`tools/sk_rollcalls.py`, `config/watchlist-sk.yaml`, `tests/test_sk_rollcalls.py`,
`tests/fixtures/sk/`, `jobs/sk-weekly.sh`,
`ops/launchd/net.citizengo.parlmonitor.sk-weekly.plist`,
`.github/workflows/sk-weekly.yml`.

## Decisions of 10 October 2026 (applied at the countries merge)

Recorded in `docs/country-decisions-2026-10-10.md`. Shared: accents fold and non-ASCII letters are word characters in the filter (X3); member positions are stored for every vote (X15); the AI judge stays off (X16).

Applied on the `countries` branch:

- Term list approved (SK1, SK2 NGO Act, SK3 Education Act net, SK4 parental allowance area 9); `config/taxonomy-sk.yaml` generated.
- X15: `--positions all` is now the default, our ground first.

Later phases and items for Chris (not built at the merge):

- Phase 2: bill documents (SK6). BUILT 10 October 2026 (branch `parity-phases-a`): see "SK6, as built" below.
- Member profiles (handover item 3, built 10 October 2026, branch `parity-profiles`): `profiles/sk/` from the store each weekly run (`tools/member_profiles.py sk`, src/member_profiles.py): party, chamber, constituency, every recorded position on a vote on our ground as the edition classifies it, verbatim, with the basis of the party at the vote; no verdicts, no DM. Interpellations the member asked are listed.

## SK6, as built (10 October 2026, branch `parity-phases-a`)

`tools/sk_rollcalls.py` reads, for every amending or constitutional bill
and every print already on our ground (836 on 10 October 2026), the print's
page (`sid=zakony/cpt`, keyed by term and print number) and its two
documents that say what a bill does: the bill text ("Návrh zákona") and the
explanatory memorandum ("Dôvodová správa"), Word or PDF, stdlib only. They
are matched passage by passage with taxonomy-sk (tier-1 passages only, as
the EU's documents are). New columns on `sk_bills`: `docs_read`, `doc_ids`,
`doc_areas`, `doc_terms`, `doc_excerpt`; a print's areas keep its document
areas through every re-read of its title, its votes inherit them, and their
positions are queued like any vote on our ground.

- **Weekly**: the documents take the first 10 minutes of the job's old
  45-minute positions budget (new prints, a few a week). **Backlog**: by
  hand on the Mini, `jobs/sk-docs-backfill.sh` (55 minutes a run, about
  three runs: 3 to 11 seconds a print at the speeds measured).
- **Measured** on the first 25 prints (ours first): 7 gained an area the
  title did not give, among them tlač 1218 (amends the Family Act; the
  memorandum is about banning corporal punishment, area 6), 1140 (registry
  law; the unborn child and parental rights), 1367 (online protection of
  minors: age verification, sexual exploitation), 1397 (hate speech and the
  registration of churches).
- **Then 120 more** (10 October 2026, 399 seconds, about 3 seconds a print
  at that hour): of the amending bills off our ground, 17 came onto it by
  their documents, mostly real (Family Act amendments, child protection
  online, foster care, freedom of expression, a bill on gender identity and
  the Istanbul Convention). Noise to fix in the next term-list round:
  "eutanázi*" caught a veterinary bill (animal euthanasia; Italy's list
  guards the same word), and police omnibus bills (1439, 1445) list the
  crimes they cover (child pornography, trafficking) and take four or five
  areas from one passage each.
- **Edition**: a print on our ground by its documents alone says so, with
  the passage that matched. Sample: `docs/parity-samples/sk-documents-2026-03-30.md`.
- **Not built**: the legislative stage from the print's process page, and
  EUROVOC descriptors.

## 5CA and stance sign-off (built 10 October 2026, branch `parity-5ca`)

Phase list: **done** (docs/5ca-notes.md, "The new country editions"). `config/sk_stance.yaml` holds 1 bill direction(s) (Claude's drafts from the watchlist) and 43 vote reading(s): 3 with proposed values, 10 procedural, 30 need reading, 0 confirmed. Guide: `docs/5ca-sk-readings.md`; confirm with `python3 tools/country_5ca.py --cc sk --sign-from-doc --by NAME`. Sheets (`data/5ca/sk-5ca-*.csv`) appear only once a reading is confirmed. Waiting on Chris: who signs for Slovakia (`config/stance_signers.yaml`).

Which to sign first (11 October 2026, src/shortlist5ca.py): `docs/5ca-sk-shortlist.md` ranks the 43 waiting readings (decisive votes on watched bills, close or split votes, a meaning line ready, campaigns and briefs, recent first; procedural, near-unanimous and amendment votes sink) with each one's exact sign-off command, rewritten every Sunday; the weekly stance digest leads with its top 5. Top on 11 October: `56965` (2025-09-26, a vote on the whole text; the decisive one). It confirms nothing.

Posting to Chris (11 October 2026, src/country5ca_post.py, branch `ukp3-5ca-post`): `python3 tools/country_5ca_post.py --cc sk [--area N] [--to canvas|dm|both] [--dry-run]` renders each chamber and area's 5CA from CONFIRMED readings only and sends it to Chris alone, as a canvas shared with his user id (never a channel) and/or a DM; a rerun rewrites the same canvas in place (`data/5ca/country-post-state.json`). The Sunday judge job refreshes the canvases whose confirmed readings changed (`--refresh`); with none confirmed it sends nothing.


## Debate packs (built 10 October 2026, branch `camp-debate-packs`)

A manual command, like the UK and German packs; no scheduled job:

    python3 tools/country_debate_pack.py --country sk --date YYYY-MM-DD --list
    python3 tools/country_debate_pack.py --country sk --date YYYY-MM-DD --item 9/733 [--speakers "Name; Name"]
    python3 tools/country_debate_pack.py --country sk --date YYYY-MM-DD --find "<words of the title>"
    python3 tools/country_debate_pack.py --pack data/packs/sk-<date>-<slug> --onside

It writes `data/packs/sk-<date>-<slug>/`: `pack.md` and `checklist.md` in Slovak (the frame is
translated in `src/debatepack_i18n.py`; titles, names and positions stay the source's own words),
`members.csv`, `pack.json`, and an English `README.md`. It reads the store only (the item through
this country's edition classification, votes by ID), fetches nothing and calls no AI. Members: every member's recorded position on the bill's decisive votes (final, rejection) and on the latest watched or tier-1 votes on the same areas, the split by group, and the members who broke with their group's majority (arithmetic on the record, never a stance).
Agenda slot: from the week ahead (`country_agenda`, built 11 October 2026); the pack says when the agenda names no slot. Likely speakers: no source here publishes a speakers' list ahead, so they are named by
hand with `--speakers` (matched to the member list) once known. Placements come only from
readings confirmed in `config/sk_stance.yaml`; none is confirmed yet, so every pack shows
"čaká na schválenie" (awaiting sign-off) and places nobody. See docs/debate-pack-social.md, "New
countries".

## Same-day vote briefs (built 10 October 2026, branch `parity-vote-briefs`)

Handover item 1: a brief for each watched or tier-1 vote, naming the members who voted against their group's majority, one DM to Chris per run, de-duplicated in `data/vote-briefs/sk.json` (`src/country_vote_brief.py`, step in `jobs/sk-weekly.sh`). Briefed after each weekly collection. See docs/mac-mini.md, "Vote briefs for the new countries".

## Vote meanings (built 11 October 2026, branch `ukp-meanings`)

What a Yes and a No meant, in English, for every watched and tier-1 vote (src/vote_meanings.py): rules first, then the free session judge in the Sunday editions-session-judge job after the editions' scores, within the same ~100 items a week; stored per division in `vote_meanings`; a person overrides any line in `config/vote-meanings-sk.yaml`. Shown in the edition, vote briefs, profiles, debate packs and docs/5ca-sk-readings.md. On the store of 11 October 2026 there is no watched or tier-1 vote to attach a line to (the local copy of the store holds none for this country yet); lines appear with the first one.

## Vote page, vote tracker and bill timelines (11 October 2026, branch `ukp-vote-pages`)

- `partner_site/sk-votes.html` (UK feature parity, `tools/make_country_votes.py`, src/country_votes.py), a step of `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only; Monday's deploy ships it, behind the partner passphrase): the votes on our ground as the edition classifies them, latest 300 listed, each with the store's tally and result in the chamber's words, the split by party or group, who voted against their group's majority (recorded positions with the party at the vote only; the non-attached never counted, #80) and every member's position verbatim, with a member search. Party: the party or group the vote record names at each vote.
- Records only: no vote is labelled for or against our side until its reading in `config/sk_stance.yaml` is CONFIRMED; until then the page says "awaiting sign-off" and carries no direction.
- Listed in the multi-country tracker (`partner_site/votes-countries.html`); watched bills in `partner_site/bill-timelines.html` with introduction and the latest stage with its date, as the store keeps them, agenda slots (`country_agenda`) and recorded votes.

Length of service: **built, terms only** 11 October 2026 (`tools/member_service.py sk`, branch `ukp2-service`): which electoral terms each member sat in (NRSR open data `MP/MembersOfParliament?termNr=N`, terms 1 to 9) with the club at the end of each; the source gives no seat dates, so profiles name the terms and never say "since". Every four weeks. See docs/country-parity-handover.md, section 3c.

## Daily sweep of new items (built 11 October 2026, branch `gaps-day-sweep`)

Phase list: **done**. A same-day alert for new items on our ground, watched or tier 1 with the minimum evidence, a step of the daily vote-briefs job (`jobs/vote-briefs-daily.sh`) with one DM to Chris for the vote briefs and the new items together, de-duplicated against the weekly editions, the vote briefs and `data/day-sweep/sk.json` (`src/country_day_sweep.py`, `src/day_sweep_sources.py`). Read every daily run: the term's prints and interpellations from the NR SR open data (two requests, filtered to the window). See docs/mac-mini.md, "Daily sweep of new items for the new countries", and `docs/day-sweep-samples/`.

## P7: positions and the document re-match (13 October 2026, branch `sk-positions`)

The puberty blocker vote audit read Slovakia's positions as never filled (positions_at NULL on all 4,606 votes, sk_votes empty). That was the laptop's copy of the store, downloaded on 12 October at 07:25 London, twenty minutes before the Mini's first Slovak weekly with `--positions all` published. The drain works: the Mini's runs of 12 and 13 October read 450 and 439 vote pages in their 20-minute budgets (about 2.7 seconds a vote with the 1-second throttle; no timeouts, no gaps), every vote committed as it is read, our ground first (all 880 votes on our ground were filled on the first two runs, vote 56965 among them on 12 October), then newest first. Faster routes checked again on 13 October: the open data still has no per-vote positions endpoint (six more names, all 404), the `hlasovanie` and `hlasovanie_tlac` page variants are no faster than `hlasklub` (15 and 9 seconds against 11 for vote 56965, and the print variant carries no member links), and www.nrsr.sk has no robots.txt (`/robots.txt` redirects to plain-http `/web/robots.txt`, a 404). So `jobs/sk-positions-backfill.sh` reads the rest by hand on the Mini, vote pages only, for as long as JOB_TIMEOUT allows.

A print's documents are read once (docs_read), so a taxonomy change never reached the stored doc_areas: v0.3's guarded "zmen\* pohlav\*" left area 3 on prints 733, 44 and 400 and their 33 votes. `--reclassify` (and `SK_RECLASSIFY=true` on the weekly or the positions backfill) now matches every read print's documents again from the raw archive (data/raw/<date>/sk-rollcalls_doc-<id>.json.gz), fetching nothing; a print whose documents are not all archived on the machine (the GitHub runner keeps none) keeps its stored areas. On the Mini: 837 prints in about a minute, 3 changed, 33 votes.

## Government consultations and publications (gov_docs, 16 October 2026)

Reader: `src/gov_doc_sources/sk.py`, run by `tools/country_gov_docs.py sk` (framework `src/gov_docs.py`). Tests: `tests/test_gov_docs_sk.py` on fixtures captured live (`tests/fixtures/gov_docs/sk/`). No key, no account.

**Source used: Slov-Lex eLegislatíva** (`lp`). Slov-Lex was relaunched as a single-page application: www.slov-lex.sk serves a shell, and its eLegislatíva module (`/elegislativa-fe/`) loads JSON from `https://api-gateway.slov-lex.sk/internal/elegislativa`, the same calls the public list and process pages make:

- `POST /legislativne-materialy/filter?page=1&size=1000` with `{"datumZmenyOd": "<window start>"}`: every material whose record changed since the date, with type, number (`LP/2026/541`), title, current stage and the closing date of the inter-ministerial comment procedure (`datumUkonceniaPkMpk`). Pages start at 1 (page 0 answers 422). 585 materials for 92 days: 276 legislative processes (`LP`) and 309 EU acts (`LPEU`, not filed).
- The same call with `{"typKod": "PredbeznaInfo", ...}`: the preliminary information notices (`PI/2026/245`), on which anyone may comment before drafting starts; `datumUkonceniaPkMpk` is the deadline for statements. 116 in the window.
- `GET /legislativne-materialy/{LP|PI}/{year}/{n}`: one process, with the responsible institution, subject areas and MPK dates. Read only for processes still open for comment (stage MPK or VYJADRENIA, deadline today or later; 37 on 16 October, capped at 40), to name the body. For the rest the ministry is read off the title when it names one, and an MP's bill is filed under the MPs.

Doc types: draft acts (Zákon, Ústavný zákon, Poslanecký návrh zákona) are `bill_draft` until published in the Collection (`law` from stage VYHLASENE_V_ZBIERKE); government regulations, decrees and measures (Nariadenie vlády, Vyhláška, Výnos, Opatrenie) `regulation_draft`, then `regulation`; non-legislative materials sent to comment (strategies, reports, Legislatívny zámer) `consultation`, otherwise `publication`; information papers for the government `report`; preliminary information `consultation`. `closing_date` is the MPK or PI deadline at any stage, so the countdown shows only those still to come. EU acts, international treaties and personnel proposals are not filed. URL: `https://www.slov-lex.sk/elegislativa/legislativne-procesy/SK/LP/2026/541`.

The pripomienkové konanie is public: anyone may submit a comment, and when a collective comment (hromadná pripomienka) backed by at least 500 people is not accepted, the ministry must hold a dispute meeting (rozporové konanie) with its representative. That makes these deadlines the Slovak equivalent of a UK consultation closing date.

**robots.txt**

- `www.slov-lex.sk`: `User-agent: *` / `Disallow:` (nothing disallowed), with sitemaps on static.slov-lex.sk.
- `api-gateway.slov-lex.sk`: no robots.txt (404), so allowed.
- `static.slov-lex.sk`: no robots.txt (404).

**Routes tried that failed**

- The HTML pages (`/elegislativa/legislativne-procesy`, `/elegislativa/predbezne-informacie`): application shells with no content in the served HTML.
- `api-gateway.slov-lex.sk/vyhladavanie/indexer-procesy`, `/vyhladavanie/v3/api-docs`, `/vyhladavanie/swagger-ui/index.html`: 404.
- Each process has its own RSS (`/internal/elegislativa/legislativne-materialy/LP/2026/500/rss`: title, ministry, stages with dates) but there is no list-wide feed, and it has no deadline; the filter call is better.
- `/legislativne-materialy/LP/2026/500/mpk`: 500.

**Measured, live run 16 October 2026** (scratch store): 703 materials read (585 LP and LPEU plus 116 PI, two duplicates), 379 filed, 377 in the window, 7 on our ground, all of a deadline type with a closing date, 2 still open; 37 detail calls; no gaps. Two filter calls plus the details: 40 s on the first run, 120 s on a second (the gateway was slower).

Examples:
- "Stratégia rozvoja ľudských zdrojov v nových demografických, technologických a environmentálnych podmienkach ...", `consultation`, Ministerstvo práce, sociálnych vecí a rodiny Slovenskej republiky, closes 26 October 2026 (LP/2026/531).
- "Návrh Opatrenia Ministerstva práce, sociálnych vecí a rodiny Slovenskej republiky o ustanovení ...", `regulation_draft`, the same ministry, closes 2 November 2026 (LP/2026/511).
- "Návrh zákona, ktorým sa mení a dopĺňa zákon č. 305/2005 Z. z. o sociálnoprávnej ochrane detí ...", `bill_draft`, comment closed 10 July 2026, now before the government (LP/2026/357).

## Routes around nrsr.sk's bot check (21 October 2026, branch `sk-alt-routes`, parity package 17)

Since 20 October 2026 www.nrsr.sk, open data included, answers with a BunkerWeb bot check and a robots.txt that disallows `/`. It is never worked around. We looked for any official route to the Národná rada's record that does not go through nrsr.sk. Nothing was fetched from nrsr.sk for this.

| Route | What it carries | Usable? |
|---|---|---|
| data.slovensko.sk (data.gov.sk redirects there; robots.txt `Allow: /`; CKAN replaced by a JSON search, `POST /datasets/search`) | The Kancelária NR SR publishes 14 datasets: programmes of sittings, MPs, sittings and prints for terms 7 to 9, terms and legislatures. | **No.** Every distribution, about 200, is a link to `www.nrsr.sk/opendata/1/sk/...`, and the catalogue keeps no copy (`isHarvested: false`), so it is the same blocked host. Last updated between September 2023 and February 2024. No votes or interpellations dataset. The publisher record has no contact. |
| Slov-Lex eLegislatíva (`api-gateway.slov-lex.sk/internal/elegislativa`, the JSON its own pages load; robots.txt: none) | Every government bill's stage into and through the Národná rada (`ROKOVANIE_NRSR`, then promulgated or ended), the Národná rada's result (`vysledokNrSr`) and the Collection of Laws number. Also each MP's bill the government gives its opinion on (§ 70(2)), with the print number in the title. | **Partly. Built:** `tools/sk_slovlex.py`, table `sk_slovlex`. |
| rokovania.gov.sk (Government Office; robots.txt 404) | Cabinet materials, agendas and resolutions, including the government's opinions on MP bills. | Not built. It holds the government's side only, and its RSS is sparse. |
| www.vlada.gov.sk | Not checked. Its WAF resets our honest user agent, robots.txt included. | No. |
| IPEX, volby.statistics.sk | EU-document scrutiny only; the MPs elected at the 2023 election only. | No. |

**Still gaps, with no legitimate route:** recorded votes by member, readings and committee stages, interpellations and questions, the plenary agenda, the current roster and seat changes, registers and groups. A request to the Kancelária NR SR for an allow-listed route to the open data (as Hungary's Országgyűlés Hivatala gave a W-API token) is drafted for Chris. It has not been sent.

**What `tools/sk_slovlex.py` does.** One `POST /legislativne-materialy/filter` per Národná rada stage, with body `{"stadium": "<code>"}`. Then the newest two pages of the whole list, keeping MP bills. Then `GET /legislativne-materialy/LP/<year>/<n>` for each stored material not yet promulgated or ended. One request every 2 seconds, within a 5-minute budget, and the first failure is one gap. A print number in the title links the row to `sk_bills` (`bill_key` '9/<tlač>'). Areas come from the Slovak taxonomy over the title. Weekly step in `jobs/sk-weekly.sh`, after the collector.

**Measured, live, 21 October 2026** (scratch store, sha 4432bac27535):

- 51 materials listed and 47 details read, with no gaps:
  - 37 government bills in "Rokovanie Národnej rady SR";
  - the rest MP bills in the government's opinion round or with their process ended.
- 13 rows name their print, and all 13 match a stored `sk_bills` row.
- 2 rows are on our ground: Paula Puškárová's bills amending the Family Act 36/2005, prints 1252 and 1254.
- No row had the Národná rada's result yet. Results appear as the stored bills leave the Národná rada.

The path says "internal" and is undocumented, so it may change without notice. A change shows up as a gap line, not as silence.

## Slov-Lex stages in the edition and on the staff pages (21 October 2026, branch `sk-slovlex-edition`)

`sk_slovlex` (above) had no reader. Now three do, and each names the source, because the stage is the Ministry of Justice's record and not the Národná rada's:

- **The edition** (`src/editions/sk.py`):
  - a **stage move** for each bill on our ground whose Slov-Lex stage began in the window, and a **law** once it is promulgated, with the Collection of Laws number and the Národná rada's result as Slov-Lex records it;
  - a **standing notice** under the subtitle while nrsr.sk is closed to us: that it is, and the bills on our ground Slov-Lex follows with their stage and its date (government bills at the Národná rada; MP bills whose government opinion moved in the last 120 days; at most 8; the DM's second line gives the count);
  - a coverage note in place of "the legislative stage is not collected yet".
- **Bill timelines and the tracker** (`src/country_votes.py`, `sk_slovlex()`): Slov-Lex's stage and date are laid over the print's row ("…, per Slov-Lex"), a promulgation or an ended process is the bill's end, and every Slov-Lex bill on our ground joins the timelines (the tracker sidecar reads them), keyed by its print where the title names one, else by Slov-Lex's number (`LP/2026/326`) and linked to Slov-Lex.
- **On our ground** means the Slov-Lex row's own areas (its title with taxonomy-sk), or the areas of its print in `sk_bills` (title, documents and watchlist), or a watched print. A government bill has no print number on Slov-Lex, so it stands on its own title.

- **An MP's bill is not a government bill.** Its Slov-Lex process is the government's opinion on it (§ 70(2)). Its "Proces ukončený" means the opinion round is over, not that the bill has ended. On the live rows of 21 October, Puškárová's Family Act prints 1252 and 1254 are "Proces ukončený" while the bills stay before the House. So an MP's bill is always worded "The government's opinion (§ 70(2)): …" and is never ended or promulgated by its Slov-Lex row.

The reader is `sk_store.slovlex_rows()`. It returns nothing on a store without the table. Tests: `tests/test_sk_slovlex_edition.py`.

## Petitions: the public's collective comments on Slov-Lex (21 October 2026, branch `petitions-more`)

Reader: `src/petition_sources/sk.py` (`tools/country_petitions.py sk`, a step of `jobs/sk-weekly.sh` before the edition, run whatever the nrsr.sk collector's exit code; `SK_RECLASSIFY=true` re-derives the rows offline). Tests in `tests/test_country_petitions.py` (SlovakiaParsers), fixtures `tests/fixtures/petitions/sk_slovlex_*.json` (live replies of 21 October with the public representatives' names replaced).

- **What it reads**: every hromadná pripomienka (a comment from the public that, with 500 supporters, obliges the ministry to hold a dispute meeting if it does not accept it) on the 'LP' processes whose comment procedure is open or closed within 30 days. Two Slov-Lex JSON calls (api-gateway.slov-lex.sk, robots.txt 404, the JSON the public "Pripomienky" pages load): the processes changed in 120 days (`/internal/elegislativa/legislativne-materialy/filter`), then each process's collective comments (`/internal/sprava-pripomienok/HROMADNA_PRIPOMIENKA/LP/{year}/{n}/filter?page=1&size=50`, the public page's default filter in the body).
- **Stored** in `country_petitions` (kind `petition`, id `hp:<uuid>`): the process's title and number, the comment's own text (for classification) without the lines naming or reaching the public's representative or a contact, the supporter count as signatures against the threshold of 500, the MPK closing date, the filing organisation (none for "Verejnosť", the public). Not the consultations themselves: those are `src/gov_doc_sources/sk.py`'s.
- **Measured, live run 21 October 2026** (scratch store, sidecar sha256 4432bac2...): 79 processes asked, 4 collective comments listed (the e-Government bill twice, the health insurance bill, the population register act), 0 on our ground, 0 to 4 supporters on the portal. A "test" row is skipped. About 90 seconds a run at the client's one request a second.
- **Not covered**: the Národná rada's petitions and petition committee (www.nrsr.sk bot check since 20 October); referendum petitions to the President (www.prezident.sk answers an F5 "Request Rejected" page to every request); the Government Office's petition-outcome notices under the Petition Act (www.vlada.gov.sk resets the connection on robots.txt from the UK laptop; worth one retry from the Mini before writing to the Úrad vlády).

## The open data after the bot check (21 October 2026, branch `sk-opendata`)

On 21 October 2026 Radim Fajkus, ICT director of the Kancelária NR SR, wrote that programs may read www.nrsr.sk's `/opendata/` section only. The Mini's weekly that day read the open data in full (194 members, 1,558 prints, 4,654 votes, 366 interpellations, 224 agenda points) and then asked for **792 vote pages under `/web/`**, getting the bot check's page back each time ("page carried no positions"); the interpellation pages and committees' joint reports went the same way. So the scope is now enforced in code: `src/robots_guard.OWNER_SCOPES` refuses every www.nrsr.sk URL outside `/opendata/` before it is asked, for every guarded collector, every redirect hop and the probes (docs/robots-runtime.md, "Owner scopes").

**What the open data carries, probed from the Mini on 21 October 2026** (honest user agent, read-only, 3 seconds apart, no `/web/` page):

| Endpoint | Term 9 | Notes |
|---|---|---|
| `General/ParliamentaryTerms` | 9 terms | |
| `General/Meetings?termNr=9` | 64 sittings | |
| `General/MeetingProgram?termNr=9&meetingNr=<n>` | the programme | read by the weekly (224 points on 21 October) |
| `MP/MembersOfParliament?termNr=9` | 194 members | mpId, personKey, list party, latest club, region |
| `MP/Clubs?termNr=9` | 7 clubs | |
| `Committee/Committees?termNr=9` | **19 committees** (new to us) | name, shortcut, member counts, validity; no members, no sittings |
| `Bill/Bills?termNr=9` | 1,558 prints | |
| `Bill/Documents?id=<print's open-data id>` | **a print's documents** (new to us) | name, type, file name, size; **no file**: the download is `/web/Dynamic/Download.aspx`, outside the scope |
| `Voting/Votings?termNr=9` | 4,654 votes, newest 15 October 2026 (36 secret) | **totals only**; 3.2 MB, 48 s |
| `Interpellation/Interpellations?termNr=9` | 366 interpellations, 296 answered | the answer's date, registration number, print (`answerBillNr`, 345), the sitting and vote on it, and whether the House found it satisfactory; no text |

**Not in the open data:** who voted how. No endpoint answers for per-member or per-club positions: about forty names tried since 9 October (this time `Voting/Voting`, `VotingDetail`, `VotingMembers`, `MembersVotings`, `VotingsOfMP`, `MP/Votings`, `ClubVotings`, `Results`, `Members`, `MPs`, `Clubs`, `Positions`, `VotingResults`, `Documents`), all 404. Nor any document file (bill texts, explanatory memoranda, joint reports, interpellation and answer scans), committee members or sittings, debate records, or a bill's stages.

**BunkerWeb banned the address for guessing.** After about 25 404s in four minutes the next seven requests, and a known-good one fifteen minutes later, got BunkerWeb's 403 "Your Client Forbidden" page: its bad-behaviour rule bans an address that collects many 4xx answers. The laptop and the Mini share an address, so the ban covers the Mini's open-data reads until it lapses (BunkerWeb's default is a day). **Never probe nrsr.sk by guessing endpoint names again**: ask the Kancelária.

**What changed:**

- `tools/sk_rollcalls.py` reads members, prints, votes (totals) and interpellations from the open data as before, same keys and shapes. The vote pages and the print documents are not asked: each is ONE gap line with the count owed (`positions of N vote(s) not read (M on our ground): the open data has no per-member positions and www.nrsr.sk lets programs read /opendata/ only ...`). `positions_at` and `docs_read` stay NULL, so the drain resumes, our ground first, the day a route opens. The 346,945 positions stored up to 20 October (2,313 votes) stand.
- `src/pq_answers_sk.py` answers from the open data alone (`from_open_data`): an answered interpellation is stored as answered, with the date, the ministry and the minister, and the answer's registration number and print in refs, with no text (pq_answers re-checks such a row weekly); an unanswered one is unanswered with its due date. On 21 October each of the 13 answered on our ground was a gap blaming "no answer document on the page", which was the bot check's page.
- Everything else that asks `/web/` (the committees' joint reports, `src/amendtext_sk.py`; the debate record, `tools/sk_chamber.py`; the backfill jobs `jobs/sk-positions-backfill.sh` and `jobs/sk-docs-backfill.sh`) is refused by the guard before any request and records its gap as for any refusal.

**Asked of the Kancelária (draft for Chris, not sent):** whether the vote results pages (`sid=schodze/hlasovanie/hlasklub`) could be allowed too, or the per-member results published in the open data; and the same for the documents (`Dynamic/Download.aspx`). Tests: `tests/test_sk_open_data_only.py`.

**Measured offline, 21 October 2026** (scratch store sha 1bb53b0adf4d, the readers fed the open data fetched from the Mini that day, through the real guard): 194 members, 4,654 votes (881 on our ground), 366 interpellations (15 on our ground); positions owed on 2,305 votes, none on our ground (all 881 were filled before 20 October), recorded as one gap; no print documents owed; the 15 interpellations on our ground read as 14 answered (date, ministry, minister) and 1 unanswered, with no gap; no URL outside `/opendata/` asked.

## Positions after the vote pages closed (22 October 2026, branch `sk-votes-alt`)

Chris (22 October): don't write to the Kancelária; find an alternative. We looked for any source of per-member (or per-club) results for the 9th term that is not www.nrsr.sk. Nothing was sent to nrsr.sk, open data included (the laptop's IP is still under BunkerWeb's temporary ban).

**What exists.** Every per-member dataset we found is a copy of the same `hlasklub` vote pages, read before 20 October. None has a vote after 20 October, and none will while the pages stay closed: the two live mirrors' own runs of 21 October got nothing.

| Rank | Source | Positions | Coverage, 9th term | Licence; robots | Verdict |
|---|---|---|---|---|---|
| 1 | **Žltá stopa, github.com/zltastopa/nrsr-dochadzka**, `data` branch, `data/processed/mp_votes/term=9/meeting=<n>.jsonl` (JSON Lines; the project publishes an attendance tracker from it) | per member: PoslanecID, code Z P ? N 0, club at the vote, vote ID, meeting, number | 4,234 votes, last 58499 (20 October 2026). Scrapy obeying robots.txt; its run of 21 October read robots.txt and crawled nothing. | No licence declared. Read via api.github.com and raw.githubusercontent.com, both documented routes the guard allows. | **Built** (below): checked against our own pages, exact. |
| 2 | Michal Škop (KohoVolit.eu), github.com/michalskop/sk-nrsr-data-2023-202x | per member, 706,398 rows | 4,710 vote events, last 58499. Its run of 21 October read the bot check's page (0 current MPs) and its analysis step failed. | No licence. The data is in a Backblaze B2 bucket whose host (f000.backblazeb2.com) answers robots.txt `Disallow: /`; the pointer committed in git names a snapshot that was deleted on 21 October. | Not usable: robots refuses the host. The repo's analyses are per-member aggregates only. |
| 3 | Otvorený parlament (github.com/OtvorenyParlament, otvorenyparlament.info) | per member, in its time | Repos last pushed June 2021. | | Dead. |
| 4 | SloPal (Hugging Face, NaiveNeuron/SloPal), SVKCorp (Zenodo 7020474) | none: debate transcripts, totals read aloud | SVKCorp to the 8th term | | Speeches only. |
| 5 | Joint Czech-Slovak digital library, psp.cz/eknih/2020nr | none | The "NR SR, 2020-" section is an empty shell; the Slovak records live on nrsr.sk/dl, the same blocked host. | psp.cz robots.txt allows /eknih/ | No. |
| 6 | data.slovensko.sk | none | Every distribution links back to www.nrsr.sk/opendata (above, "Routes around nrsr.sk's bot check"). | | No. |
| — | Media (Denník N, SME, Aktuality) | pictures of the board on a few votes | ad hoc | | Not a feed. |

**Checked against our own pages before anything was written** (store sha 6abe55149797, pulled 22 October 2026): on the 1,951 votes both the mirror and our stored pages hold, all 292,645 positions and all 292,645 clubs agree, none differ; every mirror member ID is a stored member; on the 2,283 owed votes it holds, the yes, no, abstain and not-voting counts equal the open data's totals on every one. The 22 owed votes it lacks are all block votes (`hromadné hlasovanie`).

**Built: `tools/sk_positions_mirror.py`.** Pins the mirror's `data` branch to one commit (one GitHub API call), then reads one file per meeting with owed votes from raw.githubusercontent.com at that commit, one a second, within `--budget-seconds` (default 20 minutes; the whole backlog takes about a minute). A vote is stored only when every row's vote ID, term, meeting and vote number agree with the open data's vote, every member ID is a stored member and appears once, every code and club is read exactly, and the four totals agree; otherwise nothing of it is stored and it is a gap line naming why. Only votes still owed (`positions_at` NULL, open ballots) are written; a vote read from nrsr.sk is never touched. New column `sk_divisions.positions_src`: NULL for our own reading of the page, `github:zltastopa/nrsr-dochadzka@<sha12>` for the mirror. Votes the mirror lacks are one gap line with the count. `--dry-run` reads and checks, storing nothing.

**Run it (Chris's call: the repository declares no licence).** `jobs/sk-positions-backfill.sh` uses the mirror only with `SK_POSITIONS_MIRROR=true`; otherwise it does what it did (the guard refuses the vote pages; one gap). Not in the weekly: the mirror has nothing after 20 October. Measured on the scratch store, live, 22 October 2026: 2,305 votes owed, 2,283 filled in 64 seconds (62 meeting files, 7.5 MB archived gzipped), 22 block votes one gap, exit 3; the store then held 4,596 of the 4,618 open votes' positions (689,298 rows).

**Still a gap: every vote from 20 October 2026 on.** No source of any kind publishes who voted how on them. Only the Kancelária NR SR can open a route (the per-member results in the open data, or the `hlasklub` pages allow-listed).


## Speeches from the joint digital library? No: SloPal for 2001-2024 (23 October 2026: Chris, 'Try everything here now'; branch `sk-mx`)

**The library.** SloPal's README says its transcripts are the .docx files of the "Spoločná česko-slovenská digitálna parlamentná knižnica"; its paper (arXiv 2509.19270) gives the address as **www.nrsr.sk/dl/**. That is the owner's host, outside `/opendata/` (OWNER_SCOPES), and was not asked. The Czech side of the same library, **www.psp.cz/eknih/** (robots.txt allows `/eknih/`; asked by hand, 9 requests), lists the NR SR's terms but holds only the stenoprotocols of terms 2 to 4 (1998-2010, `/eknih/1998nr/stenprot/`, `2002nr`, `2006nr`); for terms 1 and 5 to 8 and for the current 9th (no `2023nr` entry at all) it links to `www.nrsr.sk/dl/Browser/Default?legId=13&termNr=N`. So the library is on nrsr.sk for everything after 2010 and for the current term: **no current-term reader** (stopped, as asked). The 9th term's speeches stay a gap until the Kancelária NR SR opens a route (the drafted request).

**SloPal for history** (`tools/sk_slopal.py`, plan `sk speeches` in `src/history_plans.py`, now `ready`). The corpus is published on Hugging Face under CC BY 4.0 (card and repository tags, checked on every run: a run reads nothing if the licence changes). It is read from Hugging Face's documented dataset-viewer API (`datasets-server.huggingface.co/rows`, 100 rows a request, robots.txt none; huggingface.co `Allow: /`), never from nrsr.sk. 330,183 speeches, 2001-2024 (its date statistics give 2002 to 2024 in the rows sampled), in 3,302 pages stored in no date order, so a run reads pages in order, keeps the speeches dated in the window (the plan: 2010 to 2024), and resumes by page (`sk_record_reads`, feed `slopal`, `slopal/<offset>`, version the dataset revision). The parquet files (2 x 144 MB) are not read: no parquet reader in a stdlib-first repo.

**Stored**: speeches on our ground only (taxonomy-sk), in `sk_speeches` (the table the stance pass and the edition read), speech_id `slopal/<SloPal id>`, the debate label ending "[SloPal / NaiveNeuron, CC BY 4.0]" and the url the dataset's page. The chair's procedural lines ((pod)predseda NR SR under 600 characters) are left out, as `tools/sk_chamber.py` leaves out "Vstup predsedajúceho". Speakers are matched to `sk_members` on surname and first name (PoslanecID as person_id), the club in that term from `ms_periods` ('sk-terms'); a minister who never sat keeps no id.

**Measured live, 23 October 2026** (scratch store; 6 requests to datasets-server, 4 to huggingface.co while building): 3 pages, 300 speeches, 146 dated 2010-2024, **6 on our ground** (Kuffa on abortion, 2013; Žiak on interrupcie, 2021; Ďuriš Nicholsonová on the Istanbul Convention, 2019; Dostál on prostitution, 2019; Matovič and Farkašovský, discrimination and religious freedom), about 5 seconds a page at the 3-second pace. The whole corpus is about four and a half hours: the history backfill drains it over several runs. Extrapolated (6 of 146 in the window): some 160,000 speeches dated 2010-2024 and on the order of 6,000 on our ground.


## History from Zenodo: votes 2010-2024 and speeches 2010-2023 (27 October 2026: Chris, "build the Zenodo readers"; branch `sk-zenodo-readers`)

Two CC BY 4.0 datasets on Zenodo, read through `src/zenodo.py` (robots.txt asked through the guard: `Disallow: /api` but `Allow: /api/records/*/files`, `Crawl-delay: 10`; so the record's metadata and licence come from `/records/<id>/export/json`, the files listing and each file from `/api/records/<id>/files[/<key>/content]`; zenodo.org is NOT listed as a documented API). The licence is checked on every run (not CC BY 4.0: nothing read). Each file is downloaded once, its md5 checked against the listing, and archived gzipped under `data/raw/zenodo/` (an undated folder); a later run whose listing gives the same md5 requests no file. Never nrsr.sk's /web/.

**Votes: Vladimír Müller, "National Council of Slovak Republic Parliamentary Voting Dataset (2002 – 2024)"**, record 18818472, doi:10.5281/zenodo.18818472, published 28 February 2026. Terms 3 to 9 (the 9th to December 2024), two CSVs a term: `SK_<t>parl_voted_docs.csv` (voteID = the parliament's voting ID, url, title, sessionNo, votingNo, date_time, final_vote, result, cpt, cpt_url, lawNo) and `SK_<t>parl_scraped_votings.csv` (one row a member, `name` as 'Surname, First', a `vote<ID>` column per vote holding '<Z|P|?|0|N> - <club>', 'NA' or '- - <club>' when not a member). 1 to 27 MB a file, 0.1 to 0.4 MB gzipped. `tools/sk_zenodo_votes.py --term <t>` matches each name to the term's open-data roster (`MP/MembersOfParliament?termNr=<t>`: exact after NFC, spaces and case; one member or a gap) and fills `sk_votes` only for votes in `sk_divisions` (the open data's row) whose positions are still owed, open, every position matched, and whose for/against/abstain/not-voting counts equal the open data's totals. `positions_src` = `zenodo:18818472/<file>@<md5 12>`. Plan `sk votes`: each term's open-data period, then its `zenodo-<t>` period; `zenodo-9` fills only the 9th term's still-owed votes to December 2024.

**Speeches: Michal Mochtak, "SVKCorp: Corpus of Debates in the National Council of the Slovak Republic"**, concept record 7020474 (doi:10.5281/zenodo.7020474), v2.0.1 of 9 February 2026 = record 18543598. 437,624 speeches of terms 1 to 8 (1994-2023), one TSV a term (67 to 256 MB; 18 to 72 MB gzipped; 27 columns per its codebook, among them `mp_id`, the PoslanecID, `moderator`, `type`, `fullname`, `party_short`, `transcript_link`, `speech`, `agenda`). `tools/sk_svkcorp.py --term <t>` leaves out the chair (moderator 1 or "Vstup predsedajúceho"), classifies each speech with taxonomy-sk (`chamber_store.classify_speech`) and stores those on our ground in `sk_speeches` (`svkcorp/<term>/<row>`, the debate label ending "[SVKCorp / Mochtak, Zenodo doi:10.5281/zenodo.7020474, CC BY 4.0]"); person_id is the `mp_id` when it is in `sk_members` (the term's roster is read from the open data and stored first), else a gap, never a name match. Resumable by row (`sk_record_reads`, feed `svkcorp`). Plan `sk speeches`: `svkcorp-8` to `svkcorp-4`, then SloPal.

**SloPal and SVKCorp are mostly the same speeches.** Of 225 SloPal speeches dated 2010-2023 (three pages), 156 had a SVKCorp speech of the same day with the same words and 58 one starting with them. Both readers now ask `src/sk_store.stored_copy` (same day; same words, or one's first 200 inside the other's) and store a speech once.

**Measured on a scratch store, 27 October 2026** (open data terms 4 to 8 read first as the votes plan does: 925 members, 25,948 votes; then both readers on the downloaded files):
* Names: 167 to 188 a term, **every one matched** in terms 4 to 9 (no gap). Checked against the 9th term's positions read from nrsr.sk (laptop store): 570 votes in both, 85,496 positions, **none differ**, clubs included.
* Votes filled: **20,119 of 20,203** open votes of 2010-2023 (3.0 million positions; 580 votes on our ground). By year: 2010 1,352; 2011 1,448; 2012 1,354; 2013 1,728; 2014 1,363; 2015 1,755; 2016 856; 2017 1,296; 2018 1,396; 2019 1,619; 2020 1,133; 2021 1,698; 2022 1,796; 2023 1,325. Not stored: 483 votes the open data does not list (gaps), 74 with no positions in the dataset, 10 whose totals disagree; 219 secret ballots have none.
* Speeches: 105,689 dated 2010-2023 outside the chair; **3,245 on our ground stored** (2010 36; 2011 56; 2012 140; 2013 136; 2014 197; 2015 216; 2016 145; 2017 119; 2018 346; 2019 398; 2020 387; 2021 448; 2022 365; 2023 256), 3,151 with a member id. 6 speaker ids (7 term-id pairs) are not NR SR members of the stored terms (earlier-term MPs speaking as guests): gaps. About 13 minutes of classifying for the five terms on the laptop.

## The 791 votes owed positions, and the debate record (13 November 2026, thread "Fix Slovakia vote positions and debates")

**The owed votes are mostly old, not new.** Measured on the published store of 13 November 2026: 791 open votes of the 9th term have no positions. 787 are from 15 February 2024 to 17 June 2026 (777 of them from 9 December 2024 to 23 September 2025, between the end of Müller's Zenodo dataset and the votes our own page reads reached before 20 October); 4 are from 3 November 2026. None is on our ground. The 36 secret ballots have none by nature.

**The mirror holds 765 of them.** github.com/zltastopa/nrsr-dochadzka's `data` branch at e733142 (13 November 2026; one orphan commit rewritten daily) has 4,234 votes of the 9th term, last 58499 (15 October 2026); its own vote reader has found nothing new since (its `_state.json`: votes last updated 15 October). Of the 791, it has 765; the 26 it lacks are 22 block votes (hromadné hlasovanie, 2024 to June 2026) and the 4 of 3 November. It still declares no licence (no LICENSE file on `main`), and the request of 7 November (its issue #1) has had no reply.

**Licence watch.** The Slovak weekly now runs `tools/sk_positions_mirror.py --if-licensed`: one request to GitHub's licence endpoint for the repository; unless it declares an open licence (`OPEN_LICENCES`: CC BY 4.0, CC0, ODC-By, PDDL, MIT, Apache 2.0, BSD, ISC, Unlicense) nothing more is asked and it is one gap line. The week one appears, the 765 fill there (about a minute, every check of the backfill applying). A share-alike or unrecognised licence is Chris's call; consent by a reply on the issue is `SK_POSITIONS_MIRROR=true` on `jobs/sk-positions-backfill.sh`.

**Chris's decision, 13 November 2026:** use the mirror now, with credit (each vote's `positions_src` names the commit read). The 765 were filled the same afternoon by `SK_POSITIONS_MIRROR=true tools/mini_run.sh sk-positions-backfill` on the Mini (mirror commit e733142125de; 765 stored, 26 not in the mirror, none on our ground; store d110924e36ff, commit 4f6f68276). The weekly's licence watch stays: if the mirror's own reader ever resumes, its later votes still wait for a licence or a fresh decision.

**The debate record.** Our own reads end on 16 October 2026 (40 speeches of the term stored from `sid=schodze/rozprava`). The record is under `/web/`, outside the Kancelária's scope of 21 October, and no other source carries the 9th term: SloPal ends in 2024, SVKCorp at the 8th term, the joint library links back to nrsr.sk, and the mirror's `data/raw/transcripts/` is empty. tv.nrsr.sk is the same owner's video site; not tried, because reading it to get round the owner's stated scope would be working around them. The only route is the Kancelária allowing the debate record and the vote result pages (the request drafted on 21 October, not sent: Chris said on 22 October not to write).

## Speeches after 16 October 2026 from Parlament SR (15 November 2026)

Alternatives searched on 15 November: every per-member vote source (Stačilo by Ultio s.r.o., Parlament SR, Žltá stopa) ends on 15 October 2026, and the open data lists only 4 votes since (3 November), so the vote gap is those 4 for now; Stačilo has paused its own NR SR reading pending the Kancelária's answer. For speeches, **Parlament SR** (parlamentsr.sk, Civis Actum) carries the MPs' speeches up to the last sitting day, with the PoslanecID, as automatic transcripts of the session video (they start and end mid-sentence, lag the sitting by a day or two, and name no print). A reuse request went to kontakt@parlamentsr.sk on 15 November; Chris asked for collection to start meanwhile.

`tools/sk_parlamentsr.py` reads the site's public JSON (`/api/apps/<app>/entities/MPSpeech/v2/list`, the calls its pages make; no login; robots.txt allows it), the last 21 days each run, newest text refreshed in place, and stores speeches on our ground as `parlamentsr/<tv.nrsr.sk id>`, credited "[Parlament SR / Civis Actum, automatický prepis]". A speech our own debate-record reader stored is not stored again. A step of the Slovak weekly after the chamber step (Mini only).

Also found, not built: the Hugging Face dataset PiotrSty/nrsr-steno-slovak (162,692 speeches, 1998 to 28 January 2026; licence "other", its author's reading that official records are public domain under s. 5 of Act 185/2015, "not counsel-verified"; one 174 MB parquet, the dataset-viewer rows API answers an error). The official YouTube channel @NarodnaradaSR carries the recordings; transcribing them would mean downloading the videos, which YouTube's terms do not allow.

**History of the term from Parlament SR (15 November 2026).** Our 9th-term speeches ran to 2024 (SloPal) and resumed in September 2026 (the debate record). `tools/sk_parlamentsr.py` now reads the term once from 25 October 2023, resuming by day across runs (`sk_record_reads` doc_id `parlamentsr/history`), inside the Slovak weekly's five-minute step; once read to the list's end it falls back to the three-week window.

**Parlament SR's own API, 200 records a week (16 November 2026).** Kristián Zgibor, Parlament SR's founder, granted reuse of the speech transcripts through his app's keyed function (`parlamentny-monitor-d6d7f53f.base44.app/functions/speechesApi`, header `x-api-key`, key `SK_PARLAMENTSR_KEY` in `~/runner/env`) with **a limit of 200 records a week**; Chris had us confirm the limit and the credit "Parlament SR, Civis Actum" the same day (written permission in `src/robots_guard.PERMISSIONS`, docs/robots-runtime.md). `tools/sk_parlamentsr.py` now reads only that API; the public list above is no longer read. The limits, as probed from the Mini on 16 November: the API lists **newest first** and ignores `q`, `sort` and `since`, so going back means paging by `next_cursor` and every record spends the allowance; the newest speeches carry no text for a day or more (`speech_text` null); there are no rate-limit headers; Zgibor cannot guarantee an uninterrupted feed (his own sources are sometimes blocked). In code: a rolling seven-day ledger (`sk_record_reads` doc_ids `parlamentsr/api/<day>`) counts every record returned, a run asks at most 190 less what the week used (10 kept for hand probes), reads back to the newest day it has read text for less three days (never more than 21), and records a gap when the allowance runs out first. **The term's history cannot be read this way** (tens of thousands of speeches at 200 a week): what the 15 November history read stored stands, and the rest of the gap is recorded, not chased.

**December 2024 to January 2026 from a published dataset (16 November 2026).** The store held almost no 9th-term speeches between December 2024 and August 2026 (Parlament SR's history read had reached November 2024 when its public list was given up for the keyed API). The Hugging Face dataset PiotrSty/nrsr-steno-slovak (robots.txt allows /) splits the NR SR's stenographic day transcripts from the Digital Library into speeches, 17 December 1998 to 28 January 2026; licence "other" (the builder's reading of s.5 of the Copyright Act 185/2015: official transcripts carry no copyright; not counsel-verified). Speeches under 500 characters were dropped. `tools/sk_steno_hf.py` (run once by `jobs/sk-steno-backfill.sh` on the Mini) stores the window's speeches on our ground as `nrsr-steno-hf/<id>`, credited "NR SR, stenografická správa; dataset PiotrSty/nrsr-steno-slovak", linked to the Digital Library document, skipping a member's day another source already holds. **February to August 2026 is still open**: the dataset ends in January, Parlament SR's API reads newest first at 200 a week, and the Digital Library is under www.nrsr.sk, outside the Kancelária's /opendata/ scope. A one-off export from Parlament SR was asked for (draft in Chris's Gmail, 16 November).

**The whole term from Parlament SR's export (17 November 2026).** Kristián Zgibor answered the request the same afternoon with a separate read-only export function (`/functions/speechesExport`: from_date, to_date, updated_since, cursor pages of 500, ascending by date, no weekly limit; ~171,600 speeches). `tools/sk_parlamentsr_export.py` reads it: once for the 9th term (`jobs/sk-export-backfill.sh`, from 2023-10-25), then in sk-weekly with `updated_since` the last completed sync (the capped speeches function only runs if the export reads nothing). It stores with the speeches reader's record (`parlamentsr/<nrsr_speech_id>`, credit "Parlament SR / Civis Actum"), skipping a speech the debate record holds and one another source (SloPal, the steno dataset) holds for the same member and day with the same opening words. The Kancelária NR SR refused any exception for votes, debates and documents on 17 November 2026; it plans to widen its open data in Q1 2027.


## Daily in sitting weeks (26 November 2026)

Chris chose "Daily in sitting weeks" so CitizenGO Slovakia hears of a vote or programme change on a watched print (9/1439, the surrogacy-related Trestný poriadok bill) the next morning, not the next Tuesday. Both readers run in the existing daily job (`jobs/vote-briefs-daily.sh`, `tools/country_vote_briefs.py --daily`), read only `/opendata/`, and write nothing to the store:

- **Votes** (`src/vote_brief_sources.SK`): `General/Meetings` (small) every run; `Voting/Votings` (about 3.2 MB, totals only, not archived) only when a sitting sat in the window. Prints' areas come from `data/vote-briefs/sk-parents.json`, which the weekly's brief step writes from the store; a watched print missing from it gets its watchlist areas. No member positions exist since 20 October, so Slovakia left `POSITIONS_LATER`: a vote is briefed at once, saying no positions are in the record.
- **Programme** (`src/day_sweep_sources.SK.AGENDA = True`): `src/agendas/sk.py`, so a watched print newly on a sitting's programme is alerted once.
