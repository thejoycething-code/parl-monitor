# Poland: scoping the Sejm monitor

Probed live on 9 October 2026 from Christopher's laptop with the repo's own
client (`src/http.py`: the CitizenGO User-Agent, one request a second for
bulk reads, retry with backoff). Every number below was measured, not
estimated. Raw replies are archived under `data/raw/2026-10-09/`
(`pl-probe_*` for the scoping probes); the collector's own test run went to
a scratch store and scratch archive, never the published ones.

## Decisions already taken (Chris)

- Poland is its own edition, delivered to Chris alone by Slack DM, like the US.
- Shared taxonomy concept, but no existing taxonomy file is edited. The Polish
  terms below are a PROPOSAL; `config/taxonomy-pl.yaml` is generated only
  after Chris approves them.
- National parliament first (the Sejm); the Senate and the regions are listed
  for later.
- The Mac Mini runs the job; GitHub Actions is the backup. No paid services.
  Nothing is ever posted publicly.

## Is an edition worth it? Yes

Poland is a working parliamentary democracy with a real opposition, close
votes and a President who vetoes. The ground CitizenGO cares about is
contested in the Sejm itself, in recorded votes, almost every sitting:
abortion decriminalisation failed by three votes on 12 July 2024 (215 to
218); the cohabitation-status law ("status osoby najbliższej") passed 230 to
198 on 29 May 2026 and went back to the Sejm at the President's request;
religion lessons, health education, hate-speech law and the EU migration pact
all reached the floor this term. And the data is the best of any parliament
scoped so far: one open JSON API, keyless, with every deputy's position on
every vote.

## Phase 1: built, 9 October 2026

`tools/pl_rollcalls.py` into `pl_members`, `pl_prints`, `pl_processes`,
`pl_divisions` and `pl_votes` (`src/pl_store.py`), weekly on the Mini
(`jobs/pl-weekly.sh`, Sundays 04:00 London) with GitHub as the backup
(`.github/workflows/pl-weekly.yml`, Sundays 04:00 and 07:00 UTC, gated by
`mini-check` with `PL_WEEKLY`). Tests: `tests/test_pl_rollcalls.py`, 25
tests on real replies trimmed into `tests/fixtures/pl/`.

What one run does, in order:

1. The term list (`/sejm/term`): which term is current and how many prints it
   declares.
2. Every deputy of the term (`/sejm/term10/MP`, one reply): 499 records for
   460 seats, 39 of them inactive (mandates given up for the European
   Parliament, the President's office and so on).
3. Every print (`/sejm/term10/prints`, one reply, 1.8 MB): 3,415, each with
   the process it belongs to.
4. Every legislative process (`/sejm/term10/processes`, four pages of 500):
   1,739, with title, the Sejm's own one-paragraph summary, type, start and
   closure dates, `passed`, and the ELI reference once published.
5. The stage list of every classified process whose `changeDate` moved
   (27 on the first run: the watchlist).
6. Vote headers for every sitting short of its count in the index, plus the
   newest two sittings always: title, topic, totals, majority, the prints it
   cites and, through them, its processes.
7. Every deputy's position on every vote not yet held, newest first, until
   the 45-minute budget runs out.

**First live run (scratch store, 9 October 2026, `--limit 40`):** 499
deputies, 3,415 prints, 1,739 processes, 27 process details, 4,875 vote
headers from 64 sittings, positions for the 40 newest votes (18,400 rows),
**2 gaps**: sittings 9 and 10 failed four times each with a TLS handshake
timeout, then answered in 0.2 seconds a few minutes later. Both are re-read
on the next run, because their stored count falls short of the index. 165
votes were classified with no taxonomy at all, through the 27 watched
processes. The run took 12.6 minutes, most of it in those retries.

**The backfill is spread over runs.** 4,941 vote details at a second each
plus latency is roughly 1.5 to 2 hours; the 45-minute budget cuts it, newest
first, so the whole term is held after two or three weekly runs. After that a
normal week is one sitting: about 150 vote details and a dozen other
requests.

**Store cost (measured).** The vote table is the big one: 460 rows a vote,
about 2.3 million for the term so far. As `WITHOUT ROWID` with a member index
it costs about 60 bytes a position on a scratch store (a rowid table cost
about 100): **some 135 MB for the 10th term, then about 50 MB a year**. The
raw archive adds about 5 KB gzipped per vote detail, some 25 MB for the
backfill. See "Waiting on Chris".

## The finding that shapes everything

**The English taxonomy is blind to Polish**, exactly as it was to German.
Run over the whole 10th term:

| Text matched | Rows | English taxonomy | Proposed Polish terms | of which tier 1 |
|---|---|---|---|---|
| Process titles and summaries (all) | 1,739 | 1 (`Frontex`) | 172 (9.9%) | 39 |
| of which bills (`BILL`) | 992 | 1 | 101 (10.2%) | 25 |
| Processes opened since 9 October 2025 | 627 | 1 | 55 (8.8%) | 11 |
| Vote titles and topics (all) | 4,941 | 0 | 377 (7.6%) | 78 |
| Votes since 9 October 2025 | 2,382 | 0 | 193 (8.1%) | 56 |
| Interpellation titles (latest 2,000, 3 July to 8 October 2026) | 2,000 | 2 (`SoHO`, `Digital Services Act`) | 112 (5.6%) | 28 |
| Print titles (all) | 3,415 | 0 | 240 (7.0%) | 37 |

By area, process titles and summaries (a row can carry two): abortion 13,
assisted dying 1, conversion practices 1, sex-based rights and gender 5,
parental rights and education 48, free speech 36, religion 10, marriage and
family 21, surrogacy and embryology 3, migration 43, prostitution 1.

**Read by hand, all 172 process hits:** 9 are plainly off our ground
(a road-transport bill matched on human trafficking, a tax bill matched on
"digital platforms", an environment bill matched on churches, a hunting bill
on parental consent, a shipping bill on citizenship, a VAT bill on the school
system, a capital-markets bill on equal treatment, a historical deportation
commemoration, an EU tax-reporting bill). About 20 more are routine tier-2
items a triage pass would drop (every bill that amends the education act in
passing, appointments to the state commission on child sexual abuse,
annual reports of the broadcasting council). That is the same shape as the
other languages: tier 1 is precise, tier 2 needs the judge.

**Votes inherit their process's areas.** A vote's own title is often only
"Pkt. 5 Sprawozdanie Komisji o rządowym projekcie ustawy o ..." and its topic
"poprawka 1". So the collector classifies the PROCESS (title plus the Sejm's
summary, which is where the subject is) and gives its areas to every vote
that cites one of its prints. 4,527 of the term's 4,941 votes cite at least
one print, and every cited print resolved to a process.

Until the taxonomy is approved, areas come only from `config/watchlist-pl.yaml`
(27 processes, keyed `10/<number>`), and every other row has `areas` NULL,
meaning "not classified". `--reclassify` fills them offline the day
`config/taxonomy-pl.yaml` lands.

## What the Sejm publishes

### api.sejm.gov.pl: works today, open, no key

JSON over HTTPS, no key, no account, no stated rate limit, no CAPTCHA, CORS
open. Our User-Agent is answered normally. Replies take 0.2 to 1.5 seconds;
the full print list takes 4 to 8.

| Endpoint | What | Measured |
|---|---|---|
| `/sejm/term` | every term, the current flag, print counts | 10 terms; 10th current since 13 November 2023 |
| `/sejm/term10/MP` | every deputy: club, district, voivodeship, active, inactive cause | 499 records, 460 active |
| `/sejm/term10/clubs` | clubs and circles with members and functions | 40 KB |
| `/sejm/term10/prints` | every print with `processPrint` | 3,415 in one reply; `limit`/`offset` ignored |
| `/sejm/term10/prints/{n}` | one print | |
| `/sejm/term10/processes` | processes, 50 a page by default | 1,739 with `limit=500` and offsets; `sort_by` ignored |
| `/sejm/term10/processes/{n}` | one process with every stage (committee referrals, readings, reports, Senate position, President) | |
| `/sejm/term10/proceedings` | every sitting with its days and agenda as HTML, including PLANNED sittings | 89 entries, 67 numbered; sitting 67 (20 to 23 October 2026) already has its agenda |
| `/sejm/term10/votings` | vote count per sitting day | 166 days, 4,941 votes |
| `/sejm/term10/votings/{sitting}` | every vote of a sitting with totals, title, topic | up to about 170 a sitting |
| `/sejm/term10/votings/{s}/{n}` | one vote with every deputy's position AND club | 460 positions, 45 KB |
| `/sejm/term10/interpellations`, `/writtenQuestions` | questions with `limit`, `offset`, `sort_by` honoured | 20,265 interpellations and 4,061 written questions this term |
| `/eli/acts/DU/{year}`, `/eli/acts/search` | the Journal of Laws (ELI) | 1,304 acts in Dz.U. 2026 so far |

### Quirks (observed, not documented)

- **A vote names prints, not a process.** Parse "druk nr 3162", "druku 3156",
  "druki nr 3030, 3080 i 3080-A" from title, topic and description; the
  print list maps each print to its process. Letter suffixes ("3080-A") are
  additional committee reports.
- **"Tak" is not always "for the bill".** Many votes are on a motion to
  reject ("wniosek o odrzucenie projektu w pierwszym czytaniu", "wniosek o
  odrzucenie w całości projektu"): YES there means AGAINST the bill. On the
  cohabitation bill, vote 58/54 (reject) went 197 to 230 and vote 58/62 (the
  whole bill) 230 to 198, the same split mirrored. Any stance or scorecard
  reading must read the topic. Amendment votes ("poprawka 1", "wnioski
  mniejszości nr 4-6") need the committee report to know what was changed.
- **Two kinds of vote.** `ELECTRONIC` (4,932 this term) gives YES, NO,
  ABSTAIN or ABSENT per deputy. `ON_LIST` (9 this term: Marshal, KRS
  members, data protection ombudsman and similar) gives `VOTE_VALID` and a
  `listVotes` map per candidate; the collector keeps that map. Quorum calls
  ("Głosowanie kworum") count in `present`, not in yes or no.
- **The club comes with each position**, so a deputy's club at the time of
  the vote is in the record itself. Clubs moved mid-term (Centrum and
  RozwojPlus formed in 2026); `pl_members.club` is only the latest.
- **Process list paging** is 50 by default; `limit` up to at least 500 works;
  `sort_by` is ignored on processes and prints but honoured on questions.
- **Planned sittings** appear in `/proceedings` with `number` 0 and dates
  through September 2027: a free week-ahead calendar.
- **Transient TLS handshake timeouts.** Two of 66 sitting requests failed
  four times running on 9 October 2026 and answered moments later; one
  later probe also stalled. Recorded as gaps and retried by the next run.
- **Debate transcripts did not answer.** `/sejm/term10/proceedings/66/2026-10-08/transcripts`
  gave no reply within 30 seconds on two tries (9 October 2026); not used in
  phase 1.
- **Citizens' bills carry over between terms** (numbered afresh): 10/25 and
  10/26 began in the 9th term. Other bills fall at the end of a term. Every
  key carries the term.

### The Senate (senat.gov.pl): blocked

Every page tried (`/`, `/prace/posiedzenia/`, `robots.txt`) answered **403
with a Cloudflare challenge** (`cf-mitigated: challenge`, "Just a moment...")
to our User-Agent. Under the house rule we neither solve nor spoof it. The
loss is small for phase 1: the Sejm's process stages already record the
Senate's position on every bill and the Sejm's votes on Senate amendments
("Sprawozdanie Komisji o uchwale Senatu", 2 votes in sitting 66 alone). The
Senate's own recorded votes are the gap. Whether senat.gov.pl answers the
Mini or GitHub's runners has not been tried.

### Courts, referendums, regions

- **The Constitutional Tribunal** (Trybunał Konstytucyjny) is a major channel:
  its 22 October 2020 ruling made the current abortion law, and its status is
  itself disputed. Not monitored in phase 1.
- **Citizens' legislative initiatives** (100,000 signatures) are frequent on
  our ground and arrive as ordinary processes ("Obywatelski projekt ustawy"):
  seven of the 27 watched processes are citizens' bills. Referendums are rare
  and not a channel.
- **Regions, later:** the 16 voivodeship assemblies (sejmiki województw) passed
  the 2019-20 "LGBT-free" and Family Charter resolutions that the EU later
  tied to funding; Warsaw city hall's 2024 order removing crosses from its
  offices is the municipal analogue. **Built 13 October 2026**
  (`tools/pl_regions.py`, `docs/poland-regions-scope.md`): fifteen
  voivodeship journals and four sejmiki's registers of resolutions, in the
  edition's "Regional assemblies" section; roll calls are phase 2.

## Proposed Polish terms (for Chris to approve)

Conventions as the other languages: `*` is a stem wildcard, an internal `*`
inflects a word inside a phrase, matching is case-insensitive, and a term in
braces is guarded (`with`) or vetoed (`without`). **Polish is heavily
inflected and several stems alternate**, so a single stem is not always
enough: płeć / płci, Kościół / Kościoła, związek / związku, zarodek /
zarodka, ciąża / ciąży. Where the stem changes, both forms are listed.

Markers: **[PL]** is Polish law, institutions or politics, specific to this
edition. Unmarked terms are general Polish and can be shared with any other
Polish-language list.

### 1. Abortion (aborcja)

- Tier 1: aborcj\*, aborcyjn\*, przerywani\* ciąży, przerwani\* ciąży,
  przerywaniu ciąży, dopuszczalnoś\* przerywania ciąży, ochron\* płodu,
  ochron\* życia poczętego, dzieci\* poczęt\*, dziecka poczętego, życi\* poczęt\*,
  pigułk\* poronn\*, "planowaniu rodziny, ochronie płodu ludzkiego" **[PL]** (the
  1993 act's title), kompromis\* aborcyjn\* **[PL]**, "Trybunał\* Konstytucyjn\*
  z 22 października 2020" **[PL]**
- Tier 2: praw\* reprodukcyjn\*, zdrowi\* reprodukcyjn\*, zdrowi\* prokreacyjn\*,
  klauzul\* sumienia, antykoncepcj\*, pigułk\* dzień po, ellaOne, badani\*
  prenataln\*, diagnostyk\* prenataln\*, wad\* letaln\*, letalnie chor\*,
  poronieni\*, martw\* urodzeni\*, hospicj\* perinataln\*, okienk\* życia **[PL]**
- Dropped after measuring: bare ciąż\* (it tagged a pregnant workers' benefit
  bill and two unrelated bills).

### 2. Assisted dying

- Tier 1: eutanazj\*, wspomagan\* samobójstw\*, samobójstw\* wspomagan\*,
  pomoc\* w samobójstwie, pomoc\* w umieraniu, zabójstw\* eutanatyczn\*
- Tier 2: opiek\* paliatywn\*, hospicj\*, uporczyw\* terapi\*, oświadczeni\* pro
  futuro, testament\* biologiczn\*, medycyn\* paliatywn\*

### 3. Gender medicine and children

- Tier 1: bloker\* dojrzewania, blokowani\* dojrzewania, hormon\* płciow\*,
  tranzycj\*, dysfori\* płciow\*, zmian\* płci, korekt\* płci, uzgodnieni\*
  płci **[PL]** (the vetoed 2015 "ustawa o uzgodnieniu płci"), uzgadnianiu
  płci, terapi\* afirmując\*, chirurgi\* zmiany płci
- Tier 2: detranzycj\*, transpłciow\*, niebinarn\*, tożsamoś\* płciow\*

### 4. Conversion practices

- Tier 1: terapi\* konwersyjn\*, praktyk\* konwersyjn\*, terapi\* reparatywn\*
- Tier 2: {orientacj\* seksualn\*, with: terapi\*, zakaz\*, zmian\*}

### 5. Sex-based rights and gender ideology

- Tier 1: ideologi\* gender **[PL]**, ideologi\* LGBT **[PL]**, gender (in Polish
  political usage the bare English word is the ideology debate), LGBT\*,
  konwencj\* stambulsk\*, "Konwencj\* Rady Europy o zapobieganiu i zwalczaniu
  przemocy wobec kobiet", tożsamoś\* płciow\*, ekspresj\* płciow\*, płe\*
  kulturow\* and płc\* kulturow\*, płe\* biologiczn\* and płc\* biologiczn\*,
  płe\* metrykaln\* and płc\* metrykaln\*, strefy wolne od LGBT **[PL]**,
  kobiet\* trans\*, sport\* kobiet\*, neutralnoś\* pod względem płci **[PL]**
  (gender-neutral job adverts, Kodeks pracy), feminatyw\* **[PL]**
- Tier 2: orientacj\* seksualn\*, osob\* LGBT\*, mniejszoś\* seksualn\*, równoś\*
  płci, równego traktowania, przemoc\* ze względu na płeć, przemoc\* wobec
  kobiet, przemoc\* domow\*, parytet\*, homofobi\*, transfobi\*, pełnomocni\*
  rządu do spraw równego traktowania **[PL]**, pełnomocni\* rządu do spraw
  równości **[PL]**

### 6. Parental rights and education

- Tier 1: edukacj\* seksualn\*, edukacj\* zdrowotn\* **[PL]** (the 2025 school
  subject), wychowani\* do życia w rodzinie **[PL]** (the existing subject),
  religi\* w szkol\*, lekcj\* religii, nauczani\* religii, nauk\* religii,
  katechez\*, katechet\*, etyk\* w szkol\*, praw\* rodziców, prawa rodziców do
  wychowania, władz\* rodzicielsk\*, edukacj\* domow\*, lex Czarnek **[PL]**
- Tier 2: podstaw\* programow\*, organizacj\* w szkole, zgod\* rodzica, zgod\*
  rodziców, wykorzystani\* seksualn\* małoletnich, wykorzystaniu seksualnemu
  małoletnich, Rzecznik\* Praw Dziecka **[PL]**, praw\* dziecka, pieczy
  zastępcz\*, piecz\* zastępcz\*, kurator\* oświaty **[PL]**, prawo oświatowe
  **[PL]**, system\* oświaty **[PL]**, szkoł\* niepubliczn\*, ochron\*
  małoletnich, ochronie małoletnich, Standard\* Ochrony Małoletnich **[PL]**,
  smartfon\* w szkoł\*, telefon\* komórkow\* w szkoł\*, wychowani\*
  patriotyczn\*
- Noted: "prawo oświatowe" is the noisiest tier-2 term (15 bills, many
  amending the education act in passing). It stays at tier 2 for triage
  rather than out, because parental-rights fights do run through that act.

### 7. Free speech and online safety

- Tier 1: mow\* nienawiści, przestępstw\* z nienawiści, przestępstw\*
  motywowan\* uprzedzeniami, wolnoś\* słowa, wolnoś\* wypowiedzi, swobod\*
  wypowiedzi, cenzur\*, akt\* o usługach cyfrowych, usługach cyfrowych,
  weryfikacj\* wieku, {art. 256, with: Kodeks\* karn\*} **[PL]**, {art. 257,
  with: Kodeks\* karn\*} **[PL]**, znieważeni\* grupy, nawoływani\* do
  nienawiści, pandemi\* traktat\*, porozumieni\* pandemiczn\*, Międzynarodow\*
  Przepis\* Zdrowotn\*
- Tier 2: dezinformacj\*, pornograf\*, treści szkodliw\*, treści nielegaln\*,
  platform\* internetow\*, platform\* cyfrow\*, media społecznościow\*, mediów
  społecznościowych, szyfrowani\*, inwigilacj\*, Pegasus\* **[PL]**, kontrol\*
  operacyjn\* **[PL]**, radiofonii i telewizji, Krajow\* Rad\* Radiofonii
  **[PL]**, zniesławieni\*, Światow\* Organizacj\* Zdrowia, Europejsk\*
  Konwencj\* Praw Człowieka

### 8. Freedom of religion

- Tier 1: obraz\* uczuć religijnych, obrażani\* uczuć religijnych, {art. 196,
  with: Kodeks\* karn\*} **[PL]**, wolnoś\* religi\*, wolnoś\* sumienia,
  wolnoś\* wyznania, prześladowa\* chrześcijan, prześladowa\* religijn\*,
  Fundusz\* Kościeln\* **[PL]**, konkordat\* **[PL]**, symbol\* religijn\*,
  krzyż\* w urzęd\*, krzyż\* w szkol\*, krzyż\* w Sejmie **[PL]**,
  bluźnierstw\*, złośliwe przeszkadzanie, aktów religijnych, wyznawan\*
  religi\*
- Tier 2: Kościół, Kościoł\*, Kościel\* (not "Kości\*", which is also "bones"),
  związk\* wyznaniow\*, związków wyznaniowych, stosunku Państwa do **[PL]**,
  duchown\*, kapelan\*, miejsc\* kultu, chrześcijan\*, katolick\*, religijn\*,
  niedziel\* wolne od handlu **[PL]**, zakaz\* handlu w niedziel\* **[PL]**,
  handlu w niedziele **[PL]**, klauzul\* sumienia

### 9. Marriage and family

- Tier 1: małżeństw\* jednopłciow\*, związ\* jednopłciow\*, pary jednopłciow\*,
  par\* jednopłciow\*, związ\* partnersk\*, status\* osoby najbliższej **[PL]**,
  osob\* najbliższ\* **[PL]**, umow\* o wspólnym pożyciu **[PL]**, równoś\*
  małżeńsk\*, art. 18 Konstytucji **[PL]** (marriage as a man and a woman),
  definicj\* małżeństwa, rozwod\* pozasądow\* **[PL]**, rozwiązani\*
  małżeństwa
- Tier 2: rozwod\*, Kodeks\* rodzinn\* **[PL]**, utrudniani\* kontaktu,
  babciow\* **[PL]**, Aktywn\* rodzic\* **[PL]**, małżeńst\*, małżeńsk\*, rodzin\*
  wielodzietn\*, Karta Dużej Rodziny **[PL]**, Karty Dużej Rodziny **[PL]**,
  świadczeni\* wychowawcz\* **[PL]**, 800 plus **[PL]**, 800+ **[PL]**, Rodzin\*
  800 **[PL]**, rodzicielstw\*, macierzyńsk\*, ojcostw\*, dzietnoś\*,
  demograf\*, polityk\* rodzinn\*, alimen\*, urlop\* rodzicielsk\*, becikow\*
  **[PL]**, przemoc\* ekonomiczn\*

### 10. Surrogacy and embryology

- Tier 1: macierzyństw\* zastępcz\*, surogac\*, matk\* zastępcz\*, in vitro,
  zapłodnieni\* pozaustrojow\*, leczeni\* niepłodności, leczeniu niepłodności,
  embrion\*, zarodk\*, zarodek, adopcj\* zarodków, dawstw\* komórek
  rozrodczych, komórek rozrodczych
- Tier 2: niepłodnoś\*, naprotechnologi\*, medycznie wspomagan\* prokreacj\*,
  wspomagan\* rozrod\*, edycj\* genom\*, substancj\* pochodzenia ludzkiego,
  badani\* genetyczn\*

### 11. Migration (collated, never campaigned)

- Tier 1: pakt\* o migracji, pakt\* migracyjn\*, polityk\* migracyjn\*,
  zabezpieczeni\* granicy, zakaz\* wjazdu, relokacj\* migrant\*, nielegaln\*
  migracj\*, nielegaln\* imigrac\*, przekraczani\* granicy, granic\* z
  Białorusią **[PL]**, zawieszeni\* prawa do azylu **[PL]**, prawa do azylu,
  strefy buforowej **[PL]**, stref\* buforow\* **[PL]**, zobowiązani\* do
  powrotu, pushback\*
- Tier 2: deportac\*, migrac\* (not "migracj\*", which misses "migracyjn-"),
  obywateli państw trzecich, migrant\*, imigra\*, cudzoziem\*, {azyl\*,
  without: zwierząt} (the Central Animal Shelter is "Centralny Azyl dla
  Zwierząt"), uchodźc\*, ochron\* międzynarodow\*, {Straż\* Granicz\*, with:
  migra\*, cudzoziem\*, azyl\*, Białoru\*, nielegaln\*, uchodźc\*, granic\*
  państwow\*} **[PL]** (unguarded it tagged every uniformed-services pension
  bill), Frontex, obywatelstw\*, repatria\*, wizow\*, zezwoleni\* na pobyt,
  integracj\* cudzoziemców

### 12. Prostitution and trafficking

- Tier 1: prostytucj\*, nierząd\*, kupowani\* usług seksualnych, zakup\* usług
  seksualnych, sutener\*, stręczyc\*, kuplerstw\*, domów publicznych, dom\*
  publiczn\*, handl\* ludźmi w celu wykorzystania seksualnego, model\*
  nordyck\*
- Tier 2: handl\* ludźmi, handlu ludźmi, praca seksualn\*, pracy seksualnej,
  prac\* przymusow\*, niewolnictw\*

### 13. Organ donation

- Tier 1: przeszczep\*, transplantac\*, transplantolog\*, pobierani\*
  narządów, "pobieraniu, przechowywaniu i przeszczepianiu" **[PL]** (the act's
  title), pobranie narządów, dawc\* narządów, dawstw\* narządów, sprzeciw\*
  na pobranie, Centraln\* Rejestr\* Sprzeciwów **[PL]**, śmier\* mózg\*,
  handl\* narządami
- Tier 2: "komórek, tkanek i narządów", tkanek i narządów, krwiodawstw\*,
  dawc\* szpiku

### Global exclusions (never terms on their own)

rodzina, życie, prawo, dziecko, płeć, szkoła, ochrona, edukacja, przemoc,
wolność, migracja, kościół.

### One matcher caveat for when the file is generated

`src/filter.py` bounds a term with `[a-z0-9]`, so Polish letters (ą, ć, ę, ł,
ń, ó, ś, ź, ż) count as word boundaries. In practice this almost never
matters (a stem would have to follow a Polish letter inside a word), and no
false match was seen in the measurements above. The tidy fix is to add those
letters to the boundary class in `src/filter.py`, a shared file, so it is
Chris's call and is NOT made here.

## The watchlist (`config/watchlist-pl.yaml`)

27 processes, found by the proposed terms and read by hand, each with its
reason: the five abortion bills of this term (10/176, 10/177, 10/223,
10/224, 10/611); "Tak dla rodziny, nie dla gender" (10/25) and "Stop LGBT"
(10/26), both rejected at first reading on 22 February 2024; the hate-speech
amendment to the Criminal Code (10/876, passed); gender-neutral job adverts
(10/2623); civil partnerships (10/1457, 10/1458); the cohabitation-status
law and its implementing act (10/2110, 10/2111); parental contact (10/2212);
compulsory religion or ethics (10/1603, citizens'); child removal (10/1892);
online age verification (10/1006 citizens', 10/2697 government); the two DSA
implementation bills (10/1757, 10/2694); anti-SLAPP (10/2488); WHO withdrawal
(10/1114); protecting religious expression (10/29, citizens'); desecration of
a religious symbol (10/2145); state-funded IVF (10/31); and the migration
pact (10/1043, 10/2602). Keys must be redone when the 11th Sejm convenes
after the 2027 election.

## Phase plan

**Committee agendas (11 October 2026, branch `gaps-week-ahead`): built.** `/committees/sittings/<date>` for each day of the window (planned sittings included), with the committee names from `/committees`; prints as refs, so a committee's reading of a watched bill (druk 223 on 8 October) is found by number.

1. **Phase 1, built:** Sejm deputies, prints, processes, recorded votes with
   every position; watchlist classification; weekly on the Mini.
2. **Phase 1b, on approval:** generate `docs/keyword-taxonomy-pl.md` and
   `config/taxonomy-pl.yaml` from the list above, run `--reclassify`, then
   build the edition (`tools/pl_monitor.py` on the US pattern: the week's
   votes and new processes on our ground, Slack DM to Chris only), with the
   reject-motion reading of YES built in.
3. **Phase 2:** week ahead from `/proceedings` (planned sittings with their
   agendas, already published for 20 to 23 October; **Week ahead built 10 October 2026** (branch `parity-week-ahead`, `src/agendas/pl.py`, a step of the weekly job): sitting 67's 41 points, the druk 223 abortion bill among the possible additions, watched); interpellations and
   written questions (about 600 interpellations a month, 5.6% on our ground by
   title); process stages for the board (committee, readings, Senate,
   President, veto, ELI publication).
4. **Later:** the Senate's own votes if senat.gov.pl ever answers a runner
   without a challenge; Constitutional Tribunal rulings; the 16 voivodeship
   assemblies.

## Files touched outside Poland's own

- `src/db.py`: five table names in `TABLES`, and `pl_store.ensure_schema`
  called from `init_db` (9 lines).
- `tools/coverage.py`: the "Poland weekly" pipeline, four feeds (`pl_members`,
  `pl_prints`, `pl_processes`, `pl_divisions`), its `PIPELINE_FEEDS` entry and
  its `AWAITING_FIRST_RUN` entry.
- `.github/workflows/alert.yml`: "Poland weekly" in the watched workflows.
- `docs/mac-mini.md` is NOT edited (to keep the merge small); the install
  steps are in the plist's own header and below.

Poland's own: `tools/pl_rollcalls.py`, `src/pl_store.py`,
`config/watchlist-pl.yaml`, `tests/test_pl_rollcalls.py`,
`tests/fixtures/pl/`, `jobs/pl-weekly.sh`,
`ops/launchd/net.citizengo.parlmonitor.pl-weekly.plist`,
`.github/workflows/pl-weekly.yml`, this file.

**Install on the Mini** (after the branch is merged to main, because
`mini_run.sh` records the slot only for main): `cp
ops/launchd/net.citizengo.parlmonitor.pl-weekly.plist ~/Library/LaunchAgents/`
then `launchctl bootstrap gui/$(id -u)
~/Library/LaunchAgents/net.citizengo.parlmonitor.pl-weekly.plist`. The repo
variable `MINI_LAST_PL_WEEKLY` is written by the Mini's first clean run.

### Chamber layer: debates, speeches and questions (parity layer 5, 10 October 2026)

Built: interpellations and written questions (`/interpellations`, `/writtenQuestions`, newest first), `tools/pl_chamber.py`, a step of the Polish weekly; the asker's club from pl_members. 212 interpellations and 38 written questions from 26 September to 9 October 2026, 7 on our ground. NOT built: debate transcripts. `/proceedings/66/2026-10-08/transcripts` gave no reply in 30 seconds twice on 9 October and in 45 seconds twice on 10 October (the proceedings list answered 502 that day); given up cleanly, to retry by hand.

**Speeches BUILT 11 October 2026 (branch `gaps-speeches`).** Retried politely on 11 October, the endpoint answered at once: a day's statement list (`/proceedings/66/2026-10-08/transcripts`, 282 statements) and each statement as HTML (`.../transcripts/<num>`, under a second), with the agenda point, the speaker and the House's interjections in brackets (cut before matching). The chair's day record (statement 0) and the secretaries are never fetched; an undelivered statement is marked in the role. Speeches are a second feed of `tools/pl_chamber.py`, after the questions, draining newest day first and remembering each statement read. Measured: 7 and 8 October, 639 statements, 22 on our ground (the DSA implementation bill, the 2027 budget's IVF line, an abortion-pill statement); 9 October's list was still empty on 11 October (not marked read). Not measured as same-day: no live read. Sample: `docs/speech-samples/pl.md`. Since-vote and the debate report include Poland; clips wait for video reuse terms.

## Waiting on Chris

1. **Approve, cut or extend the Polish terms above.** Nothing is classified
   by taxonomy until `config/taxonomy-pl.yaml` exists; the watchlist carries
   the edition until then.
2. **Store every position, or only on-ground votes?** Every position costs
   about 135 MB for the 10th term and 50 MB a year (measured). The
   alternative is positions only for votes on our ground, a few per cent of
   that, at the price of a second backfill whenever the taxonomy changes. As
   built: every position, like Spain and the US.
3. **The Senate is behind a Cloudflare challenge.** Accept the gap (the
   Sejm records the Senate's positions and the votes on its amendments), or
   ask for a one-off test of whether senat.gov.pl answers the Mini.
4. **The boundary fix in `src/filter.py`** for Polish letters, when the
   taxonomy is generated (a shared file).
5. **Review the 27-entry watchlist**, ideally with someone who campaigns in
   Poland: it was drafted from the Sejm's own summaries, not from campaign
   knowledge.
6. **Merge and install** the Mini job when ready; the first two or three
   runs are the backfill.

## Decisions of 10 October 2026 (applied at the countries merge)

Recorded in `docs/country-decisions-2026-10-10.md`. Shared: accents fold and non-ASCII letters are word characters in the filter (X3); member positions are stored for every vote (X15); the AI judge stays off (X16).

Applied on the `countries` branch:

- Term list approved (PL1); `config/taxonomy-pl.yaml` generated.
- The Senate gap is accepted (PL2).

## Member profiles (10 October 2026)

- Member profiles (handover item 3, built 10 October 2026, branch `parity-profiles`): `profiles/pl/` from the store each weekly run (`tools/member_profiles.py pl`, src/member_profiles.py): party, chamber, constituency, every recorded position on a vote on our ground as the edition classifies it, verbatim, with the basis of the party at the vote; no verdicts, no DM.
## 5CA and stance sign-off (built 10 October 2026, branch `parity-5ca`)

Phase list: **done** (docs/5ca-notes.md, "The new country editions"). `config/pl_stance.yaml` holds 21 bill direction(s) (Claude's drafts from the watchlist) and 185 vote reading(s): 24 with proposed values, 4 procedural, 157 need reading, 0 confirmed. Guide: `docs/5ca-pl-readings.md`; confirm with `python3 tools/country_5ca.py --cc pl --sign-from-doc --by NAME`. Sheets (`data/5ca/pl-5ca-*.csv`) appear only once a reading is confirmed. Waiting on Chris: who signs for Poland (`config/stance_signers.yaml`).

Which to sign first (11 October 2026, src/shortlist5ca.py): `docs/5ca-pl-shortlist.md` ranks the 185 waiting readings (decisive votes on watched bills, close or split votes, a meaning line ready, campaigns and briefs, recent first; procedural, near-unanimous and amendment votes sink) with each one's exact sign-off command, rewritten every Sunday; the weekly stance digest leads with its top 5. Top on 11 October: `pl-10-65-10` (2026-09-17, a vote on the whole text; the decisive one; close-ish: 232-199). It confirms nothing.

Posting to Chris (11 October 2026, src/country5ca_post.py, branch `ukp3-5ca-post`): `python3 tools/country_5ca_post.py --cc pl [--area N] [--to canvas|dm|both] [--dry-run]` renders each chamber and area's 5CA from CONFIRMED readings only and sends it to Chris alone, as a canvas shared with his user id (never a channel) and/or a DM; a rerun rewrites the same canvas in place (`data/5ca/country-post-state.json`). The Sunday judge job refreshes the canvases whose confirmed readings changed (`--refresh`); with none confirmed it sends nothing.

## Debate packs (built 10 October 2026, branch `camp-debate-packs`)

A manual command, like the UK and German packs; no scheduled job:

    python3 tools/country_debate_pack.py --country pl --date YYYY-MM-DD --list
    python3 tools/country_debate_pack.py --country pl --date YYYY-MM-DD --item 10/176 [--speakers "Name; Name"]
    python3 tools/country_debate_pack.py --country pl --date YYYY-MM-DD --find "<words of the title>"
    python3 tools/country_debate_pack.py --pack data/packs/pl-<date>-<slug> --onside

It writes `data/packs/pl-<date>-<slug>/`: `pack.md` and `checklist.md` in Polish (the frame is
translated in `src/debatepack_i18n.py`; titles, names and positions stay the source's own words),
`members.csv`, `pack.json`, and an English `README.md`. It reads the store only (the item through
this country's edition classification, votes by ID), fetches nothing and calls no AI. Members: every member's recorded position on the bill's decisive votes (final, rejection) and on the latest watched or tier-1 votes on the same areas, the split by group, and the members who broke with their group's majority (arithmetic on the record, never a stance).
Agenda slot: read by bill key from the `country_agenda` table (the week-ahead layer, src/agenda.py) once the country's weekly step has read the agenda; until then the pack says the agenda is not collected. Likely speakers: no source here publishes a speakers' list ahead, so they are named by
hand with `--speakers` (matched to the member list) once known. Placements come only from
readings confirmed in `config/pl_stance.yaml`; none is confirmed yet, so every pack shows
"czeka na zatwierdzenie" (awaiting sign-off) and places nobody. See docs/debate-pack-social.md, "New
countries".

## Same-day vote briefs (built 10 October 2026, branch `parity-vote-briefs`)

Handover item 1: a brief for each watched or tier-1 vote, naming the members who voted against their group's majority, one DM to Chris per run, de-duplicated in `data/vote-briefs/pl.json` (`src/country_vote_brief.py`, step in `jobs/pl-weekly.sh`). Read daily as well (jobs/vote-briefs-daily.sh, 21:40 Mon-Fri and 06:40 Tue-Sat London): the Sejm API, with the bills' areas from data/vote-briefs/pl-parents.json, which the weekly writes from the store (the print endpoints timed out on 10 October). See docs/mac-mini.md, "Vote briefs for the new countries".

## Vote meanings (built 11 October 2026, branch `ukp-meanings`)

What a Yes and a No meant, in English, for every watched and tier-1 vote (src/vote_meanings.py): rules first, then the free session judge in the Sunday editions-session-judge job after the editions' scores, within the same ~100 items a week; stored per division in `vote_meanings`; a person overrides any line in `config/vote-meanings-pl.yaml`. Shown in the edition, vote briefs, profiles, debate packs and docs/5ca-pl-readings.md. On the store of 11 October 2026: 192 watched or tier-1 votes, 167 with an English rule line, 23 whose rule line quotes the source (offered to the session judge), 2 the rules cannot read. Sample: [docs/vote-meaning-samples/pl.md](vote-meaning-samples/pl.md).

## Daily sweep of new items (built 11 October 2026, branch `ukp-day-sweep`)

Phase list: **done**. A same-day alert for new bills, motions, questions and agenda points on our ground, watched or tier 1 with the minimum evidence, a step of the daily vote-briefs job (`jobs/vote-briefs-daily.sh`) with one DM to Chris for the vote briefs and the new items together, de-duplicated against the weekly editions, the vote briefs and `data/day-sweep/pl.json` (`src/country_day_sweep.py`, `src/day_sweep_sources.py`). Read every daily run: the term's newest 150 processes (sorted by number; every process started since June in one page), interpellations and written questions received in the window, and the Sejm's proceedings for the agenda. See docs/mac-mini.md, "Daily sweep of new items for the new countries", and `docs/day-sweep-samples/`.

## Vote page, vote tracker and bill timelines (11 October 2026, branch `ukp-vote-pages`)

- `partner_site/pl-votes.html` (UK feature parity, `tools/make_country_votes.py`, src/country_votes.py), a step of `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only; Monday's deploy ships it, behind the partner passphrase): the votes on our ground as the edition classifies them, latest 300 listed, each with the store's tally and result in the chamber's words, the split by party or group, who voted against their group's majority (recorded positions with the party at the vote only; the non-attached never counted, #80) and every member's position verbatim, with a member search. Party: the party or group the vote record names at each vote.
- Records only: no vote is labelled for or against our side until its reading in `config/pl_stance.yaml` is CONFIRMED; until then the page says "awaiting sign-off" and carries no direction.
- Listed in the multi-country tracker (`partner_site/votes-countries.html`); watched bills in `partner_site/bill-timelines.html` with introduction and the latest stage with its date, as the store keeps them, agenda slots (`country_agenda`) and recorded votes.

Member intelligence: **built** 11 October 2026 (`tools/member_intel.py pl`, a step of `jobs/pl-weekly.sh`, branch `ukp-member-intel`): every committee of the 10th term with its members, functions and join dates, one Sejm API request. The family, health, justice and education committees are flagged on our ground. Parliamentary teams (zespoły parlamentarne) and the asset declarations are not in the API; not built.

Attendance (11 October 2026, branch `ukp2-attendance`): the Sejm API's committee sittings (`/committees/<code>/sittings`) carry no attendance; the attendance lists are scans. Plenary vote participation is DERIVED from the stored votes (ABSENT, PRESENT) and shown in profiles and debate packs with its basis.

## Petitions and consultations, as built (11 October 2026, branch `ukp-petitions-consult`)

- **Sejm public consultations on bills: built**, from the Sejm API's bills list (publicConsultationStartDate/EndDate); **citizens' bills** (applicantType CITIZENS) from the same list.
- First read: 4 consultations on our ground (education law, the Penal Code among them).
- Not covered: www.sejm.gov.pl's petitions, legislacja.gov.pl and legislacja.rcl.gov.pl disallow every crawler in robots.txt; senat.gov.pl answers 403.

Shared machinery: `src/petitions.py` (one table, `country_petitions`, with signature snapshots and a run log), `src/petition_sources/pl.py`, `tools/country_petitions.py pl` as a step of `jobs/pl-weekly.sh` before the edition. The edition's "Petitions and consultations" section shows items on our ground that are new (the first run is the baseline), crossed a threshold, gained 10,000 signatures or votes in the week, or close within a fortnight, with a "For campaigns" line when an open item is near a threshold, closing or taking responses. `--report` lists every open item on our ground.

## Speech clips (not built, 11 October 2026, branch `ukp-speech-clips`)

No reuse terms for the Sejm's transmissions were found on 11 October 2026, and no Polish speeches are stored (the transcript endpoint never answered). Nothing to align to. Recorded in `config/clip-sources.yaml` (status not-built); `tools/country_clips.py pick` refuses with this reason.

Length of service: **built** 11 October 2026 (`tools/member_service.py pl`, branch `ukp2-service`): each sitting MP's mandates in every term the Sejm API lists (terms 3 to 10, from 1997), oath date to mandate expiry, with the club at the end of each term; terms are linked by name and date of birth, which is used as a link key and never stored (1,337 periods). Every four weeks. See docs/country-parity-handover.md, section 3c.

## Government consultations and publications (gov_docs, 16 October 2026)

Reader: `src/gov_doc_sources/pl.py`, run by `tools/country_gov_docs.py pl` (src/gov_docs.py) after the petitions step. Tests: `tests/test_gov_docs_pl.py` on fixtures captured live on 16 October (`tests/fixtures/gov_docs/pl/`).

**Sources used** (no key for any):

- **Wykaz prac legislacyjnych i programowych Rady Ministrów** (`wplip`): the Chancellery of the Prime Minister's register on `www.gov.pl/web/premier/wplip-rm`, whose page offers its whole content as one CSV (`/register-file/Rejestr_20874195.csv`, semicolon-separated, 10.5 MB, 1,493 entries since 21 December 2023). Each entry has the project number (UD, UC, RD, ID...), title, kind, the body responsible, purpose and substance (classified with the title), planned adoption date, status and the date it was entered ("Data publikacji", the window's date). A draft law is a 'bill_draft', a draft regulation a 'regulation_draft', a programme or strategy a 'publication'. No closing date: the consultation stage is published only on the refused legislacja.gov.pl. The CSV link is read from the page each run; the CSV is not archived (re-fetchable, 10 MB a week in the raw tree). The register names ministries by short forms; "ME" stands for both the Ministry of Education and the Ministry of Energy in 2026, so the person responsible is given beside it.
- **Dziennik Ustaw** (`du`): the Sejm's ELI API, `api.sejm.gov.pl/eli/acts/search?publisher=DU&dateFrom=<window start>`, JSON, one request. Kept: Ustawa ('law') and Rozporządzenie ('regulation'), with the issuing body (releasedBy) and keywords; Obwieszczenie (consolidated texts), treaties and others are dropped. Documented API (DOCUMENTED_APIS).
- **Monitor Polski** (`mp`): the same API, publisher MP; only the Council of Ministers' resolutions (Uchwała, RADA MINISTRÓW) and the Prime Minister's orders (Zarządzenie, PREZ. RADY MINISTRÓW), as 'publication'.
- **Sejm public consultations** (`sejm`): a mirror of `country_petitions` rows of kind 'consultation' (src/petition_sources/pl.py, read from the Sejm API's bills list in the petitions step): bills put to public consultation, as 'bill_draft' with the consultation end date as closing date. These are the deadline rows.

**robots.txt, per host (read 16 October 2026):**

- `www.gov.pl`: `User-Agent: *` / `Allow: /`. The register page and its CSV are allowed.
- `api.sejm.gov.pl`: documented API (no robots.txt read).
- `legislacja.gov.pl`: `User-agent: *` / `Disallow: /`. **Not fetched**: government drafts in consultation and their deadlines are a gap (legislacja.rcl.gov.pl likewise, recorded 11 October).
- `isap.sejm.gov.pl`: `User-agent: *` / `Disallow: /` (Googlebot and Nekstbot allowed). Not fetched.
- `dziennikustaw.gov.pl`, `monitorpolski.gov.pl`: `User-agent: *` / `Disallow: /` (Googlebot allowed). Used only as links for the reader; never fetched.
- `api.dane.gov.pl`: no robots.txt (404). Probed (search API); not used by the reader.

**Routes tried that failed, and why:**

- dane.gov.pl: the only legislative datasets are 301 "Wykaz prac legislacyjnych i programowych Rady Ministrów" and 2194 "Wykaz prac legislacyjnych Prezesa Rady Ministrów", each one HTML resource dated 14 February 2022 pointing to the gov.pl register pages. The register itself is the source; dane.gov.pl carries no copy of RCL's data and no consultation deadlines.
- The Prime Minister's own register (`/web/premier/wpl-prm`, CSV `Rejestr_20874196.csv`, 111 entries): has no date column, so a window cannot be drawn; not read.
- Ministries' own lists of ministerial regulations (wykaz prac legislacyjnych ministra) on gov.pl: allowed by robots.txt but one page per ministry with differing layouts; not built (a later addition).

**Measured, live run of 16 October 2026** (scratch store): Wykaz prac 122 entries in the window, 5 on our ground; Dziennik Ustaw 227 laws and regulations in the window, 0 on our ground (a gazette act needs tier 1; 12 matched at tier 2 only, among them the Minister of Education's regulation on home schooling and a law on judicial oversight of operational surveillance); Monitor Polski 18, 0 on our ground; Sejm consultations 25 in the window, 4 on our ground, all with closing dates, 3 still open. About 40 seconds (the CSV is most of it).

Examples:

- "Projekt ustawy o zmianie ustawy - Prawo oświatowe oraz niektórych innych ustaw" (UD452), bill_draft, ME (Izabela Ziętka, Podsekretarz Stanu: education), entered 12 August 2026, no closing date published.
- "Projekt rozporządzenia Rady Ministrów w sprawie określenia Programu Bonu Senioralnego" (RD324), regulation_draft, Pełnomocnik Rządu do spraw Polityki Senioralnej, entered 3 August 2026.
- "Poselski projekt ustawy o zmianie ustawy - Kodeks karny" (RPW/33663/2026), bill_draft, Sejm, consultation closes 7 November 2026.

## Parity for the leaders: interpellations and written questions back to the term's start (23 October 2026, branch `leaders-pq-secleg-pl`)

Chris, 23 October 2026: bring Poland to the UK's "Written questions and government answers", per the UK Parity audit of 21 October. `src/chamber_store.QUESTIONS_TERM_FROM` takes Poland's questions back to the 10th term's start (13 November 2023), once, by the questions' backfill rule; `tools/pl_chamber.py` may read up to `BACKFILL_PAGES` (150) pages a list for it, about 125 needed (about four minutes at 1.9 s a page). The answers drain newest first five minutes a week, or sooner with the by-hand Mini job `jobs/questions-term-backfill.sh`.

**Measured (dry run, 45 Sejm API pages, nothing stored):** since 23 October 2025, 7,490 interpellations and 1,276 written questions, **451 on our ground** (47 were stored, from September); the whole term is about two and a half times that (an estimate from the year's rate, not a read).

Secondary legislation is unchanged: rozporządzenia go before no parliamentary procedure, the Dziennik Ustaw (the Sejm's ELI API) and the government's register of draft regulations are already read, and the edition prints the block; on 21 October one draft regulation was on our ground (the made ones matched at tier 2 only).
