# Austria: scoping the Nationalrat and Bundesrat monitor

Probed live on 9 October 2026, from the laptop, through `src/http.py` (honest
UA, one request a second to the Parliament's host). Every number below was
measured, not estimated. Raw replies are archived under
`data/raw/2026-10-09/` (`at_probe_*` for the probes, `at-rollcalls_*` for the
collector's first run); the archive is gitignored and was NOT pushed to the
`raw-archive` release from this branch. National Parliament only; the nine
Landtage are listed at the end and are a later decision.

## Decisions already taken (Christopher, before this work)

- **Own edition**, delivered to Christopher alone (Slack DM), like the US.
- **Shared taxonomy.** `config/taxonomy-de.yaml` is used unchanged. No
  taxonomy file was edited. Austria-specific terms are PROPOSED below for
  Christopher to accept or refuse; Switzerland is being scoped in parallel
  and also reads German, so whatever is accepted should suit both.
- **National Parliament first**, Landtage later.
- **Mac Mini first, GitHub Actions as backup**, no new paid services, never
  post publicly anywhere.

## The finding that shapes everything

**Austria publishes its whole parliamentary record as keyless open data, but
it records votes by Klub, not by member.** The Nationalrat and the Bundesrat
vote by standing up. The record says which Klubs (Fraktionen in the
Bundesrat) were for and against: "Dafür: FPÖ, dagegen: ÖVP, SPÖ, NEOS,
GRÜNE". Members' names appear only in a *namentliche Abstimmung*, and there
were **5 in the Nationalrat in the whole XXVIII. Gesetzgebungsperiode** (24
October 2024 to date): the Waffengesetz, party financing, the Preisgesetz,
the Günstiger-Strom-Gesetz and the state-protection law. None of the five is
on our ground.

So the Austrian equivalent of a member's voting record is the Klub's record,
plus the rare named vote. Party discipline is close to total, so for 5CA
purposes the Klub position is the member's position unless a namentliche
Abstimmung says otherwise. That is a design decision for Christopher (see
"Waiting on Chris").

**The second finding: taxonomy-de catches about half of Austria's ground.**
Run on titles, it found 43 Nationalrat bills and motions on our ground in
XXVIII; with the Austrian terms proposed below, 90. The misses are Austrian
words for things the German list knows in German German: *Sterbeverfügung*
(Austria's assisted-suicide law), *LGBTIQ* (Germany writes LSBTIQ),
*intergeschlechtlich*, *eingetragene Partnerschaft*, *Gesichtsverhüllung*,
*Hass im Netz*. Details under "Taxonomy".

## What Austria publishes

Everything below is on `www.parlament.gv.at`, served by nginx, licensed
**CC BY 4.0** (25 datasets; statements on draft bills, *Stellungnahmen*, are
expressly excluded from the licence). **No key, no login, no rate-limit
headers, no Crawl-delay for our UA in robots.txt.** data.gv.at lists the
same 25 datasets and points back here (731 hits for "parlament" on its hub
search API; the old CKAN endpoint `/katalog/api/3/...` now returns 404).

### Gegenstände (bills, motions, questions, reports): WORKS TODAY

`POST https://www.parlament.gv.at/Filter/api/filter/data/101?js=eval&showAll=true`
with a JSON body of dimensions, e.g. `{"NRBR": ["NR"], "GP_CODE": ["XXVIII"]}`.

- **One request returns every item of a period for one chamber.** Nationalrat
  XXVIII: **24,735 rows in 15.4 s**, 1.6 MB gzipped. Bundesrat XXVIII: 1,319
  rows in 2.6 s. Nationalrat XXVII (2019 to 2024): 70,953 rows in 106 s,
  4.4 MB gzipped. No paging needed; `showAll=true` returns everything.
- Each row: period, type (`ITYP`, `Art`), number, title (`Betreff`),
  citation, status 1 to 5, date of the latest step, date received, introducers
  (PAD IDs) and their Klubs, the Parliament's Themen, Schlagworte and EuroVoc,
  and **for laws the third-reading vote by Klub**: `"Dafür: F, V, S, N,
  Dagegen: G"` (195 items in XXVIII carry one; the 5 named votes carry the
  totals, "abgegebene Stimmen: 171; davon Ja-Stimmen: 121, Nein-Stimmen: 50").
- What the 24,735 Nationalrat rows are: 7,202 written questions (J), 6,465 EU
  documents, 6,173 answers (AB), 881 selbständige Entschließungsanträge,
  484 committee reports, 223 unselbständige Entschließungsanträge, 211
  Beschlüsse, 174 Gesetzesanträge, 127 Regierungsvorlagen, and procedure.
- **Quirks.** The body must name the chamber (`NRBR`) or it returns nothing
  useful. The column labels arrive in a `header` array; the collector checks
  them and records a gap if one is renamed, rather than reading by position.
  Bundesrat items live under `/gegenstand/BR/...` although the row says
  `XXVIII`. The Nationalrat's Beschluss (`BNR`) appears in BOTH lists under
  the Nationalrat's key: one item, not two. Dates come as `dd.mm.yyyy`.

### History pages, where every vote is: WORKS TODAY

`GET https://www.parlament.gv.at/gegenstand/XXVIII/I/525?json=TRUE` (any
item path plus `?json=TRUE`). 1 to 8 KB gzipped each.

- **Every vote taken on the item is a stage**, in committee and in both
  plenaries, with the Klubs for and against:
  `"81. Sitzung des Nationalrates: Abstimmung: Antrag, den ablehnenden
  Ausschussbericht zur Kenntnis zu nehmen: <b>angenommen</b><br>Dafür: ÖVP,
  SPÖ, NEOS, GRÜNE, dagegen: FPÖ"`. Plenary votes carry a link to the exact
  passage of the Stenographisches Protokoll (`#121.2`), a stable anchor.
- **Two shapes.** Items with a procedure carry `content.phase[].stages`; an
  unselbständiger Entschließungsantrag carries `content.stages` directly. A
  parser that knows only one sees no votes on the other.
- Committee votes are recorded too (Justizausschuss, Gleichbehandlungs-
  ausschuss, Ausschuss für Arbeit und Soziales), but with no protocol anchor.
- Long title (`description`), names with PAD and Klub, documents, the
  Parlamentskorrespondenz, and for Regierungsvorlagen since XXVI a summary
  (`shortinfo`).
- **robots.txt disallows a few hundred individual pages** by path (privacy
  takedowns: `/gegenstand/XXVIII/SN/501`, `/person/30969`, ...). The
  collector checks each path and skips a disallowed one; none on our ground
  were disallowed on 9 October.

### Members: WORKS TODAY

- Nationalrat: `POST .../Filter/api/json/post?jsMode=EVAL&FBEZ=WFW_002&listeId=10002&showAll=true`,
  **183 rows** (the full house).
- Bundesrat: `...FBEZ=WFW_005&listeId=10005...`, **60 rows**: ÖVP 22,
  SPÖ 18, FPÖ 16, ohne Fraktion 4.
- **Quirk:** both return nothing for an empty body or `{"FR": ["ALLE"]}`;
  `{"M": ["M"], "W": ["W"]}` (both sexes) returns everyone.
- PAD, name, Klub (inside a `<span>` tooltip), Wahlkreis, Bundesland.
- Every parliamentarian since 1918: `FBEZ=WFW_008&listeId=10008` (documented,
  not probed).

### Sittings, agenda, protocols: WORKS TODAY

- Plenarsitzungen (`FBEZ=WFP_007&listeId=11070`): **108 Nationalrat sittings
  listed for XXVIII** (to the 104th on 15 October 2026, scheduled ones
  included), **74 Bundesrat sittings** since the 971st on 3 October 2024.
- Termine (`/Filter/api/filter/data/600`, body
  `{"GREMIUM": ["Nationalrat"], "DATERANGE": ["2026-10-01", "2026-10-31"]}`):
  **44 entries for October 2026** (plenaries and committee meetings, each
  with its agenda link). This is the week-ahead source.
- Stenographische Protokolle (`/Filter/api/filter/data/211`): 100 rows for
  XXVIII (possibly a cap; not checked). Each protocol is one HTML file: the
  41st sitting is 2.0 MB, 3.3 s.
- Sitting history page (`/gegenstand/XXVIII/NRSITZ/41?json=TRUE`): the
  debates and timeline of the day.

### Namentliche Abstimmungen: member names in the protocol only

The history page says a named vote happened and gives the totals. The names
are in the protocol at the vote's anchor, by surname, with a first name only
where two members share one: *"Mit „Ja" stimmten die Abgeordneten: Auer,
Auinger-Oberzaucher; Baumann, ..."*. Mapping those to PADs means matching
surnames against the sitting members (183, so feasible, with the
first-name disambiguation the protocol already prints). Phase 1b; rare
enough (5 in two years) that it can wait.

### Parliamentary questions: WORKS TODAY

Written questions (J, 7,202 in XXVIII) and answers (AB, 6,173) are in the
same Gegenstände list, with the asker's PAD and Klub. Taxonomy-de puts 104
questions on our ground; with the proposed terms, 265. Answers are linked
from the question ("beantwortet durch 595/AB"). The collector stores them
but reads no history page for them (they are never voted on).

### Ministerialentwürfe (consultation drafts): history pages only

Government drafts sent out for Begutachtung live at `/gegenstand/XXVIII/ME/<n>`
and their history pages answer (`1/ME`, `50/ME` probed). **The Open Data list
does not return them** with any body tried (`VHG: ME`, `DOKTYP: MEG`); the web
filter at `/recherchieren/gegenstaende/ministerialentwuerfe/` must use another
list ID, readable from its Export dialog in a browser. Worth finding: the
Begutachtung is when CitizenGO can still submit a Stellungnahme, before a
bill reaches the Nationalrat. Note that Stellungnahmen themselves are
excluded from the CC BY licence.

### Not probed

Parlamentskorrespondenz (the Parliament's press service, a dataset since
1997), Petitionen and Bürgerinitiativen details, Ausschüsse and their
memberships, the EU committee statements, and the RIS (`ris.bka.gv.at`,
the federal law gazette, which has its own OGD API).

### meineabgeordneten.at: profiles, no votes, licence needed

The Austrian counterpart of abgeordnetenwatch (which covers only Germany and
the EU Parliament: 18 parliaments, none Austrian, measured). **No API**, no
votes; 830 dossiers on politicians' side jobs, company and association
roles and income bands, each fact sourced. robots.txt allows everything, but
the site states that use of its data needs a licence agreement
(office@meineabgeordneten.at). Useful context for member profiles later; not
to be scraped without that agreement.

## Phase 1: built, 9 October 2026

`tools/at_rollcalls.py` into `at_members`, `at_items`, `at_divisions` and
`at_votes` (schema in `src/at_store.py`, declared in `db.TABLES`). Live run
into a scratch database, not the store:

| | Read | On our ground |
|---|---|---|
| Nationalrat items, XXVIII (EU documents dropped) | 18,055 of 24,735 | 259 |
| Bundesrat items, XXVIII | 1,319 | 15 |
| Items stored (BNR shared by both lists) | 19,176 | 271 |
| ... of which bills and motions (not questions or answers) | | 85 |
| History pages read | 85 | |
| Votes found on those pages | 49 | 49 |
| Klub positions | 240 | |
| Members (Nationalrat 183, Bundesrat 60) | 243 | |

Two minutes forty seconds, no gaps. 17 items carry a
`config/watchlist-at.yaml` entry; taxonomy-de matched none of them.

- **One list request per chamber, every week**, re-reads everything; an
  item's history page is read again only when the list's date for it moves.
- **What a vote is.** A stage with "angenommen" or "abgelehnt" AND Klub
  positions, "Einstimmig", or a namentliche Abstimmung. "Antrag auf Einholung
  einer Stellungnahme ... angenommen", with no Klubs named, is procedure and
  is left out.
- **Division keys.** A plenary vote is keyed on its protocol anchor:
  `XXVIII/I/525@XXVIII/NRSITZ/87#210`. Second and third readings can share an
  anchor, so the second is `#210+2`, in page order. A committee vote has no
  anchor: `XXVIII/I/567@Justizausschuss/2026-06-30#1`.
- **One floor vote can sit on several items.** The Sterbeverfügung amendment
  vote appears on the Regierungsvorlage, on its committee report and on the
  Abänderungsantrag, because each item's page records it. An edition should
  fold them by (sitting, anchor).
- **Votes carry their item's areas.** The vote stages carry no subject text
  of their own beyond the item.
- **Classification is on titles only**, with taxonomy-de unchanged plus the
  watchlist by key. The Parliament's Schlagworte are stored but not matched:
  its tag "Familienpolitik" is a tier-1 taxonomy-de term and put 49 bills
  and motions into area 9 where titles put 3 (measured).
- **Scheduled** by `jobs/at-weekly.sh` on the Mac Mini (Saturdays 03:00
  London, `ops/launchd/net.citizengo.parlmonitor.at-weekly.plist`) with
  `.github/workflows/at-weekly.yml` as backup (Saturdays 03:00 and 05:00 UTC,
  gated by `mini-check.yml` with job `AT_WEEKLY`). Nothing is live until the
  branch is merged and the plist installed.
- **Tests:** `tests/test_at_rollcalls.py`, 23 tests on real replies trimmed
  into `tests/fixtures/at/`.

### What it found on our ground (samples)

- **Sterbeverfügungsgesetz-Novelle 2026** (XXVIII/I/525): passed on 7 July
  2026, Dafür FPÖ, ÖVP, SPÖ, NEOS; dagegen GRÜNE. No Bundesrat objection on
  15 July. Invisible to taxonomy-de; on our ground through the watchlist.
- **Schutz des Frauensports** (XXVIII/UEA/139, A/506, A/507): FPÖ motions,
  rejected by all other Klubs.
- **Wirksame Schutzzonen vor Abtreibungsgegner:innen** (XXVIII/UEA/177),
  rejected on 26 March 2026.
- **Konversionsmaßnahmen-Schutz-Gesetz** (XXVIII/A/295, 296, 923): a Greens
  motion to set the committee a deadline was rejected on 11 June 2026.
- **Schluss mit Gender-Ideologie an Schulen!** (XXVIII/A/504): the committee's
  rejection was noted on 7 July 2026, FPÖ against.
- Telemedical abortion (A/449, A/526), abortion out of the criminal code
  (A/452), abortion as an EU fundamental right (A/516), the Kopftuchverbot
  motions, chat control, the Fortpflanzungsmedizingesetz (A/496, A/497).

## Taxonomy: how well taxonomy-de reads Austria

`config/taxonomy-de.yaml` (v0.6), unchanged, on item titles. "On our ground"
means any area other than 11 (migration is collated, never campaigned).

| Text matched | Items | On our ground |
|---|---|---|
| XXVIII bills and motions*, titles | 2,000 | 43 |
| XXVIII bills and motions, titles + Schlagworte + EuroVoc | 1,789** | 85 (49 of them area 9 via "Familienpolitik") |
| XXVIII written questions, titles | 7,228 | 104 |
| XXVII bills and motions, titles | 8,446 | 143 |
| XXVII written questions, titles | 19,611 | 189 |

\* RV, A, A(E), UEA, AEA, BUA, BRA, AA, E, BI, PET, AUA, BNR. \*\* the first
cut, without AA and BNR.

On our ground by area (XXVIII bills and motions, titles): abortion 7, sex-based
rights 7, free speech 8, religion 8, conversion practices 4, marriage and
family 3, parental rights 2, surrogacy 2, organ donation 2. **Assisted dying
0**, although Austria amended its assisted-suicide law this year.

### What it misses: Austrian words, measured

Searched in Nationalrat XXVIII titles and Schlagworte (EU documents
excluded); "missed" means taxonomy-de matched nothing on the title.

| Word | Items | Missed |
|---|---|---|
| Sterbeverfügung | 6 | 6 |
| LGBT(IQ) | 84 | 83 |
| Gender | 67 | 67 |
| Pride | 63 | 63 |
| Personenstand | 50 | 42 |
| Kinderschutz | 32 | 32 |
| Gesichtsverhüllung / Verhüllung | 12 | 12 |
| Obsorge | 12 | 12 |
| Eingetragene Partnerschaft / Ehe | 6 | 6 |
| intergeschlechtlich | 4 | 4 |
| Hass im Netz | 1 | 1 |
| Fristenlösung | 0 | 0 |

Austria never wrote "Fristenlösung" in a title in either period; abortion
items say "Schwangerschaftsabbruch", which taxonomy-de catches (31 of 31).

### Proposed Austrian additions (for Christopher; NOT applied)

Tried in a scratch copy of the taxonomy, never in the repo. Each count is
items newly on our ground on titles, as
[XXVIII bills and motions / XXVIII questions / XXVII bills and motions /
XXVII questions]. Where a row names several terms the counts are summed, so
an item matching two of them counts twice; the totals after the table are
counted by item.

| Area | Tier | Term | Gain | Note |
|---|---|---|---|---|
| 1 | 1 | `Fristenlösung*` | 0/0/0/0 | the statutory name; expected in speeches and long titles, not in Betreffs |
| 2 | 1 | `Sterbeverfügung*` | 4/0/3/1 | the law itself (2021) and its 2026 amendment |
| 2 | 1 | `StVfG` | 3/0/0/0 | its abbreviation, all-caps, case-sensitive |
| 3 | 1 | `Geschlechtsumwandlung*` | 0/4/0/2 | FPÖ wording on minors |
| 3 | 2 | `intergeschlechtlich*`, guarded (Kind, Jugendliche, Behandlung, medizinisch) | in the 5 row | operations on intersex children |
| 5 | 1 | `Genderideologie*`, `Gender-Ideologie*` | 2/0/1/0 | |
| 5 | 1 | `biologische* Geschlecht*` | 1/6/2/2 | taxonomy-de has the singular only; Austria writes "zwei biologischen Geschlechter" |
| 5 | 1 | `Transgender*` | 0/1/2/4 | |
| 5 | 2 | `LGBTIQ*`, `LGBTQ*` | 4/39/31/131 | Austria's spelling; taxonomy-de has LSBTIQ |
| 5 | 2 | `intergeschlechtlich*` | 2/1/15/18 | |
| 5 | 2 | `queer*` | 0/35/1/0 | mostly FPÖ questions on queer funding |
| 5 | 2 | `Pride*`, guarded (Parade, Flagge, LGBT, queer, Kosten, Förderung) | 0/29/2/0 | questions on Pride spending; triage will want most of these low |
| 5 | 2 | `Binnen-I`, `Regenbogen*` guarded (Flagge, Parade, Fahne) | 0/1/0/2 | gendered spelling; rainbow flags on public buildings |
| 6 | 2 | `Kinderschutz*`, guarded (digital, online, Internet, Social Media, Plattform) | 2/0/1/0 | children online |
| 6 | 2 | `Ethikunterricht*` | 0/0/6/4 | Austria's compulsory ethics class beside religious education |
| 6 | 2 | `Altersverifikation*` | 0/1/0/0 | |
| 7 | 1 | `Hass im Netz` | 1/0/2/10 | Austria's 2021 online-hate package, its NetzDG |
| 7 | 1 | `Kommunikationsplattformen-Gesetz*`, `KoPl-G` | 0/0/4/1 | the law itself |
| 7 | 1 | `Bundestrojaner*`; `Messenger-Überwachung*` | 4/1/0/4; 4/3/0/0 | the state-spyware fight; the two mostly hit the same four motions |
| 7 | 2 | `Verhetzung*` | 0/3/1/0 | § 283 StGB, Austria's Volksverhetzung |
| 8 | 1 | `Gesichtsverhüllung*`, `Islamgesetz*` | 2/9/2/0 | the 2017 face-covering ban; the 2015 Islam Act |
| 8 | 2 | `politische* Islam*`, `Dokumentationsstelle Politischer Islam`, `Zwangsverschleierung*`, `Kopftuchtrend*` | 6/6/3/7 | |
| 9 | 2 | `eingetragene* Partnerschaft*` | 2/2/1/3 | Austria's civil partnership |
| 9 | 2 | `Obsorge*` | 4/3/1/6 | Austria's word for Sorgerecht (taxonomy-de has Sorgerecht) |
| 9 | 2 | `Kinderbetreuungsgeld*`, `Familienbeihilfe*`, `Familienbonus*` | 15/20/56/161 | Austria's Elterngeld, Kindergeld and child tax credit; NOISY (benefit administration), and taxonomy-de already carries the German equivalents, so it is a parity question |

Together (XXVIII bills and motions, titles): **43 to 90 on our ground**;
XXVIII questions 104 to 265; XXVII bills and motions 143 to 275; XXVII
questions 189 to 538. The largest single gains are LGBTIQ (area 5) and the
family benefits (area 9). Dropped after measuring 0 in titles across both
periods: `§ 96 StGB`, `§ 97 StGB` (abortion), `§ 78 StGB` and "Mitwirkung am
Selbstmord" (assisted suicide), `Hospiz- und Palliativfonds*`,
`Sexualdienstleist*`, `Social-Media-Verbot*`. Germany's `Trans*`
problem (taxonomy-de area 3 note) recurs: Austria writes "Trans*-Personen"
with a literal star, which no term above catches.

Until Christopher decides, `config/watchlist-at.yaml` puts the 17 most
important misses on our ground by item key (all six Sterbeverfügung items,
the two-sexes bills, intersex children, civil partnership, face covering,
Hass im Netz).

## Phases

1. **Done (this branch):** members, every item of both chambers, Klub votes
   on items on our ground, weekly on the Mini with a GitHub backup.
2. **1b:** namentliche Abstimmungen, member by member, from the protocol;
   Ministerialentwürfe (find the list ID) so drafts in Begutachtung are seen
   before they reach the Nationalrat (**built 11 October 2026**, Filter list 81; see the end of this file); the week ahead from Termine. **Week ahead built 10 October 2026** (branch `parity-week-ahead`, `src/agendas/at.py`, a step of the weekly job): Termine and each Tagesordnung, d.B. and A(E) numbers as item keys, robots.txt checked per document.
3. **2:** an edition (Slack DM to Christopher, as the US), the triage judge
   on Austrian items (German prompt, as Germany's), Klub-level 5CA, speeches
   from the protocols (the debate entries on each history page already name
   speaker and Klub, with protocol anchors), the Parlamentskorrespondenz.
4. **Later:** the nine Landtage (below; built 12 October 2026 as AT6, seven
   of nine, see `docs/austria-regions-scope.md`), meineabgeordneten.at only
   with a licence.

### The Landtage (listed, not probed)

Burgenland, Kärnten, Niederösterreich, Oberösterreich, Salzburg, Steiermark,
Tirol, Vorarlberg, Wien (the Wiener Landtag is also the Gemeinderat). Each
publishes on its own site; none was checked for open data. (12 October 2026:
probed and built for seven, Kärnten and Tirol closed to robots, RIS
Landesrecht too: `docs/austria-regions-scope.md`.)

## Shared files touched (13 branches will merge)

Every edit outside Austria's own files, all additions, none rewriting a line:

- `src/db.py`: 4 table names in `TABLES` (+ comment) and 2 lines in
  `init_db` calling `at_store.ensure_schema`. +8 lines.
- `tools/coverage.py`: "Austria weekly" in `PIPELINES`, three `FEEDS` rows
  (`at_items`, `at_members` 7/4; `at_divisions` 31/31), `PIPELINE_FEEDS`,
  `AWAITING_FIRST_RUN`. +16 lines.
- `.github/workflows/alert.yml`: "Austria weekly" in the watched workflows.
  +1 line.

Austria's own files: `docs/austria-scope.md`, `src/at_store.py`,
`tools/at_rollcalls.py`, `config/watchlist-at.yaml`,
`tests/test_at_rollcalls.py`, `tests/fixtures/at/`, `jobs/at-weekly.sh`,
`ops/launchd/net.citizengo.parlmonitor.at-weekly.plist`,
`.github/workflows/at-weekly.yml`.

## Test suite, 9 October 2026

3,308 tests: all pass except 11 (10 errors, 1 failure) in `test_holyrood`,
`test_senedd` and `test_db_state`. The same 11 fail on a clean copy of
`origin/main` in the same environment: they need raw-archive folders and a
local store that a fresh worktree does not carry. The frozen
`data/raw/2026-08-01` fixtures were copied in from the main checkout to run
the rest; without them a further 63 fail for the same reason.

### Chamber layer: debates, speeches and questions (parity layer 5, 10 October 2026)

Built: debate speeches from each sitting's history page and the provisional protocol, one speech file at a time (the full Stenographisches Protokoll lags months), `tools/at_chamber.py`, a step of the Austrian weekly, budget-drained, interjections cut before matching. Speech files listed before they are published (404) are read when they appear, not counted as gaps. Questions are not collected here: the edition already carries J and AB. Measured 22 September to 9 October 2026: 285 speeches read, 24 on our ground.

## Waiting on Chris

1. **Klub votes as the record.** Accept that an Austrian member's position is
   their Klub's (party discipline is near total), overridden by a namentliche
   Abstimmung where one exists? Without it there is no member-level 5CA in
   Austria at all.
2. **The proposed taxonomy terms** above, term by term, with Switzerland in
   mind; in particular whether the family benefits (Kinderbetreuungsgeld,
   Familienbeihilfe, Familienbonus) belong in area 9, and whether Pride and
   queer funding questions are our ground.
3. **The watchlist** (`config/watchlist-at.yaml`, 17 entries): review, or
   retire it once the terms are accepted.
4. **Merge and install.** Merge `austria` into main (the GitHub cron only
   runs from the default branch), then on the Mini
   `cp ops/launchd/net.citizengo.parlmonitor.at-weekly.plist ~/Library/LaunchAgents/`
   and `launchctl bootstrap`. Optionally an `HC_AT_WEEKLY` heartbeat URL in
   `~/runner/env`.
5. **Edition shape**: same as the US (Slack DM, own edition), and which
   phase 1b items first (named votes, Ministerialentwürfe, week ahead).
6. **meineabgeordneten.at**: ask them for a licence, or leave it.
7. **Landtage**: which first, when national is settled.

## Decisions of 10 October 2026 (applied at the countries merge)

Recorded in `docs/country-decisions-2026-10-10.md`. Shared: accents fold and non-ASCII letters are word characters in the filter (X3); member positions are stored for every vote (X15); the AI judge stays off (X16).

Applied on the `countries` branch:

- Additions approved (AT1, AT2 family benefits area 9, AT3 Pride and queer funding) and generated as the addendum `config/taxonomy-atch.yaml` (taxonomy-de plus Austria and Switzerland); the collector loads it for `at`.
- X5: `at_store.derived_member_positions()` gives each member their Klub's position, labelled derived (Klub at the latest sighting).

Later phases and items for Chris (not built at the merge):

- meineabgeordneten.at licence (AT5): a request in Chris's name.
- Phase: the Landtage after national (AT6). Built 12 October 2026 (branch `regions-at`): seven of nine Landtage into `atl_*`, a Landtage section in the edition; `docs/austria-regions-scope.md`.
- Member profiles (handover item 3, built 10 October 2026, branch `parity-profiles`): `profiles/at/` from the store each weekly run (`tools/member_profiles.py at`, src/member_profiles.py): party, chamber, constituency, every recorded position on a vote on our ground as the edition classifies it, verbatim, with the basis of the party at the vote; no verdicts, no DM. Member positions are DERIVED from the Klub votes (X5) and labelled on every line; Anträge and Anfragen naming the member (`at_items.persons`) are listed.

## 5CA and stance sign-off (built 10 October 2026, branch `parity-5ca`)

Phase list: **done** (docs/5ca-notes.md, "The new country editions"). `config/at_stance.yaml` holds 9 bill direction(s) (Claude's drafts from the watchlist) and 19 vote reading(s): 3 with proposed values, 1 procedural, 15 need reading, 0 confirmed. Guide: `docs/5ca-at-readings.md`; confirm with `python3 tools/country_5ca.py --cc at --sign-from-doc --by NAME`. Sheets (`data/5ca/at-5ca-*.csv`) appear only once a reading is confirmed. Waiting on Chris: who signs for Austria (`config/stance_signers.yaml`). Only the Klub's vote is recorded, so every member row is DERIVED from it (X5) and labelled; committee votes are not sheeted (no membership list).

Which to sign first (11 October 2026, src/shortlist5ca.py): `docs/5ca-at-shortlist.md` ranks the 19 waiting readings (decisive votes on watched bills, close or split votes, a meaning line ready, campaigns and briefs, recent first; procedural, near-unanimous and amendment votes sink) with each one's exact sign-off command, rewritten every Sunday; the weekly stance digest leads with its top 5. Top on 11 October: `XXVIII/A/504@XXVIII/NRSITZ/87#106` (2026-07-07, a motion to reject the text; the decisive one; this year). It confirms nothing.

Posting to Chris (11 October 2026, src/country5ca_post.py, branch `ukp3-5ca-post`): `python3 tools/country_5ca_post.py --cc at [--area N] [--to canvas|dm|both] [--dry-run]` renders each chamber and area's 5CA from CONFIRMED readings only and sends it to Chris alone, as a canvas shared with his user id (never a channel) and/or a DM; a rerun rewrites the same canvas in place (`data/5ca/country-post-state.json`). The Sunday judge job refreshes the canvases whose confirmed readings changed (`--refresh`); with none confirmed it sends nothing.

## Debate packs (built 10 October 2026, branch `camp-debate-packs`)

A manual command, like the UK and German packs; no scheduled job:

    python3 tools/country_debate_pack.py --country at --date YYYY-MM-DD --list
    python3 tools/country_debate_pack.py --country at --date YYYY-MM-DD --item XXVIII/I/525 [--speakers "Name; Name"]
    python3 tools/country_debate_pack.py --country at --date YYYY-MM-DD --find "<words of the title>"
    python3 tools/country_debate_pack.py --pack data/packs/at-<date>-<slug> --onside

It writes `data/packs/at-<date>-<slug>/`: `pack.md` and `checklist.md` in German (the frame is
translated in `src/debatepack_i18n.py`; titles, names and positions stay the source's own words),
`members.csv`, `pack.json`, and an English `README.md`. It reads the store only (the item through
this country's edition classification, votes by ID), fetches nothing and calls no AI. Members: the group's vote is the record, so every member row is DERIVED (X5), marked `*`, and never counts as a member's own position or as breaking with the group.
Agenda slot: read by bill key from the `country_agenda` table (the week-ahead layer, src/agenda.py) once the country's weekly step has read the agenda; until then the pack says the agenda is not collected. Likely speakers: no source here publishes a speakers' list ahead, so they are named by
hand with `--speakers` (matched to the member list) once known. Placements come only from
readings confirmed in `config/at_stance.yaml`; none is confirmed yet, so every pack shows
"Freigabe ausstehend" (awaiting sign-off) and places nobody. See docs/debate-pack-social.md, "New
countries".

## Same-day vote briefs (built 10 October 2026, branch `parity-vote-briefs`)

Handover item 1: a brief for each watched or tier-1 vote, naming the members who voted against their group's majority, one DM to Chris per run, de-duplicated in `data/vote-briefs/at.json` (`src/country_vote_brief.py`, step in `jobs/at-weekly.sh`). Briefed after each weekly collection. Klub votes: member positions are derived (X5), so no member is named. See docs/mac-mini.md, "Vote briefs for the new countries".

## Vote meanings (built 11 October 2026, branch `ukp-meanings`)

What a Yes and a No meant, in English, for every watched and tier-1 vote (src/vote_meanings.py): rules first, then the free session judge in the Sunday editions-session-judge job after the editions' scores, within the same ~100 items a week; stored per division in `vote_meanings`; a person overrides any line in `config/vote-meanings-at.yaml`. Shown in the edition, vote briefs, profiles, debate packs and docs/5ca-at-readings.md. On the store of 11 October 2026: 21 watched or tier-1 votes, 7 with an English rule line, 10 whose rule line quotes the source (offered to the session judge), 4 the rules cannot read. Sample: [docs/vote-meaning-samples/at.md](vote-meaning-samples/at.md).

## Daily sweep of new items (built 11 October 2026, branch `ukp-day-sweep`)

Phase list: **done**. A same-day alert for new bills, motions, questions and agenda points on our ground, watched or tier 1 with the minimum evidence, a step of the daily vote-briefs job (`jobs/vote-briefs-daily.sh`) with one DM to Chris for the vote briefs and the new items together, de-duplicated against the weekly editions, the vote briefs and `data/day-sweep/at.json` (`src/country_day_sweep.py`, `src/day_sweep_sources.py`). Read every daily run: the item list for each chamber restricted to items received in the window (filter 101 with a `DATUM_VON` range, found 11 October 2026: 204 rows for the Nationalrat's week in under a second, against 17 MB and a minute for the weekly's whole-period list), and the Termine with their Tagesordnungen. See docs/mac-mini.md, "Daily sweep of new items for the new countries", and `docs/day-sweep-samples/`.

## Vote page, vote tracker and bill timelines (11 October 2026, branch `ukp-vote-pages`)

- `partner_site/at-votes.html` (UK feature parity, `tools/make_country_votes.py`, src/country_votes.py), a step of `jobs/editions-session-judge.sh` (Sundays 16:45 London, Mini only; Monday's deploy ships it, behind the partner passphrase): the votes on our ground as the edition classifies them, latest 300 listed, each with the store's tally and result in the chamber's words, the split by party or group, who voted against their group's majority (recorded positions with the party at the vote only; the non-attached never counted, #80) and every member's position verbatim, with a member search. Party: every member position is DERIVED from the Klub's vote (X5) and labelled so; nobody is ever counted against their group.
- Records only: no vote is labelled for or against our side until its reading in `config/at_stance.yaml` is CONFIRMED; until then the page says "awaiting sign-off" and carries no direction.
- Listed in the multi-country tracker (`partner_site/votes-countries.html`); watched bills in `partner_site/bill-timelines.html` with the item's last activity date (the stage text is not kept), agenda slots (`country_agenda`) and recorded votes.

Member intelligence: **built** 11 October 2026 (`tools/member_intel.py at`, a step of `jobs/at-weekly.sh`, branch `ukp-member-intel`): every committee function of the Nationalrat's XXVIII period and the Bundesrat's current ones (list 250 of the parlament.gv.at Filter API, two requests), with role and start date. Committee votes now have a membership list to read against. Interests: the Unvereinbarkeits declarations are HTML per member and meineabgeordneten.at needs a licence (AT5); not built. **Built 23 October 2026** (branch `tier2-registers`; Chris, 'source the data where we are short'): the Parliament's own § 9 BezBegrBVG lists of both chambers, as JSON (`?json=TRUE`), two requests a week, source `at-unvtrans`; AT5 is no longer needed for the register.

Attendance (11 October 2026, branch `ukp2-attendance`): **not built**: committee meetings are not public and votes are by group, so there is neither attendance nor a participation figure.

## Petitions and consultations, as built (11 October 2026, branch `ukp-petitions-consult`)

- **Ministerialentwürfe: built.** The list ID was found: Filter list 81 (POST `{"GP_CODE":["XXVIII"]}`), with the Begutachtungsfrist and the count of Stellungnahmen; drafts in Begutachtung (10 on 11 October) are stored as consultations with their deadline.
- **Petitionen and Bürgerinitiativen: built**, from Filter list 143 (the /beteiligen page; `{"AKTIV":["J"],"ITYP":["BI","PET"]}`), with the online support count. No closing date.
- **Volksbegehren: built**, the BMI's registered list (www.bmi.gv.at/411/): title and registration date only; 8,969 declarations ask for a signing week, no counts published.
- First read: two Bürgerinitiativen and three Volksbegehren on our ground ("Mut zeigen!" on pregnancy loss, "Abtreibungs-Strafgesetz-Paragraphen streichen", "Abtreibungspille rezeptfrei").

Shared machinery: `src/petitions.py` (one table, `country_petitions`, with signature snapshots and a run log), `src/petition_sources/at.py`, `tools/country_petitions.py at` as a step of `jobs/at-weekly.sh` before the edition. The edition's "Petitions and consultations" section shows items on our ground that are new (the first run is the baseline), crossed a threshold, gained 10,000 signatures or votes in the week, or close within a fortnight, with a "For campaigns" line when an open item is near a threshold, closing or taking responses. `--report` lists every open item on our ground.

## Speech clips (built 11 October 2026, branch `ukp-speech-clips`)

`tools/country_clips.py` (src/country_clips.py; docs/debate-pack-social.md, "Speech clips, new countries"): `pick at` ranks the speeches on our ground in `at_speeches` (or the day read live with `--live`) and writes a pack with a passage per speaker; `cut` fetches only each speech's span of official video, aligns the passage with Whisper and renders captioned 9:16 and 16:9 clips with the source credit. Manual, no job, nothing posted. Source, terms and status in `config/clip-sources.yaml`.

**Status: open.** The sitting's Mediathek page lists each speech with its protocol number (the end of our speech_id) and a uuid; the Mediathek's own 'Rede herunterladen' returns that speech's 1080p MP4. robots.txt's /aktuelles/mediathek/XXVIII/NRSITZ/19 rule is honoured. Terms: political reporting, political education, private non-commercial use only, credit '(c) Parlamentsdirektion', no advertising. Sample pack (locate only): NR sitting 96, 23 September 2026, Dringlicher Antrag zum Kinderschutz, four speeches located.

## Debate report (built 11 October 2026, branch `ukp2-debate-report`)

`tools/country_debate_report.py` (src/country_debatereport.py; docs/debate-pack-social.md, "Debate report, new countries"): after a debate, an English report from templates over the record (each speaker on our ground with a verbatim passage in the language spoken and its translation, by a person or the free session judge on the Mini; the bill's votes and the latest on the same ground, with tallies, group splits and vote meanings) and draft social copy; a DM to Chris alone for approval; after `--approve --by NAME`, `--publish` makes the Slack canvas shared with Chris alone. Manual, no job, no paid AI, nothing posted to a channel or a social network. AWAITING SIGN-OFF, with no verdicts, until the readings of the votes shown are confirmed.

## Words since the last vote (built 11 October 2026, branch `ukp2-since-last-vote`)

`tools/country_since_vote.py --cc at` (src/country_since_vote.py; docs/debate-pack-social.md, "Between votes, new countries"): per area, each member's last recorded vote on it and their speeches since, with excerpts. Drift is named only once the vote's reading is confirmed and a person or the free session judge has read the words (`--queue-out` / `--reads`); until then "awaiting sign-off", ranked by recency and volume. Manual, no job; `tools/member_profiles.py at --since-vote` adds it to the profiles. Only the Klub's vote is recorded: every row is the group's vote (X5), listed and never named as drift. The published store of 11 October held no Austrian speeches yet, so no sample.

Length of service: **built** 11 October 2026 (`tools/member_service.py at`, branch `ukp2-service`): every Nationalrat and Bundesrat mandate with its dates, Klub and Wahlpartei from each member's biography (`/person/<PAD>?json=TRUE`, 242 of 243 read; one is disallowed by robots.txt and skipped). The Klub's full name is matched to the vote record's abbreviation through the sitting members. DERIVED positions (X5) are now given only for a day the member sat, by the Klub they were in that day: on the 11 October sample this left out 179 positions the latest-Klub derivation gave (members who took their seat later), and gave Veit Valentin Dengler NEOS's votes up to 10 July 2026 (ohne Klub since). Every four weeks. See docs/country-parity-handover.md, section 3c.

## Government consultations and publications (gov_docs, 16 October 2026)

UK parity for "government consultations and publications": `src/gov_doc_sources/at.py`, run by `tools/country_gov_docs.py at` into `gov_docs`. The edition adapter supplies the taxonomy (taxonomy-atch). No key anywhere.

Sources used:

- **Ministerialentwürfe in Begutachtung (mirror).** `src/petition_sources/at.py` already reads the Parliament's Filter list 81 (`www.parlament.gv.at/Filter/api/filter/data/81`, a documented Open Data API) into `country_petitions` (cc 'at', source 'me', kind 'consultation') each week. The gov_docs step re-files those rows rather than fetching twice: a draft law is a `bill_draft`, a draft Verordnung a `regulation_draft`, `closing_date` the Begutachtungsfrist, `body` the ministry. The step must run after the petitions step (it does in the weekly job's order).
- **Ministerrat papers** (www.bundeskanzleramt.gv.at). `/medien/ministerraete.html` names the current government's index (`/medien/ministerraete/ministerraete-seit-maerz-2025.html`), which lists each Council of Ministers sitting and circular resolution (Umlaufbeschluss); each sitting's page lists the Ministerratsvorträge as PDFs ("Titel; 66/5"). Every paper of a sitting in the window is a `publication` (body "Bundesregierung (Ministerrat)"), annexes, Vorblätter and Erläuterungen left out. At most 16 sitting pages a run.
- **Nachrichten der Bundesregierung** (`/bundeskanzleramt/nachrichten-der-bundesregierung/<year>.html?currentPage=N`): the Chancellery's news, including the family, youth and integration minister's, card listings with date, title and teaser; pages read back to the window start. `press_release`.
- **Sozialministerium (BMASGPK) Aktuelles** (www.sozialministerium.gv.at `/Services/Aktuelles/archiv-<year>.html`): the social, health and care ministry's news, one page per year (50 items back to April). `press_release`.

robots.txt, read 16 October 2026:

- www.bundeskanzleramt.gv.at: `User-agent: *`, `Disallow: /401`, `Disallow: /401.html` only.
- www.sozialministerium.gv.at: `Disallow: /.search/`, `/Portal.Node/`, the test folders and `/.syndication/`. `/.syndication/` is the ministry's RSS route, so its feeds are not used; `/Services/Aktuelles/` is allowed.
- www.parlament.gv.at `/Filter/api/`: documented API (already in DOCUMENTED_APIS), read by the petitions step, not by this one.

Blocked, and the routes tried:

- **RIS OGD API**: refused by robots.txt (`User-agent: *` / `Disallow: /`) until October 2026. **Read since 23 October 2026** under RIS-IT Support's written permission: see "RIS: the Bundesgesetzblatt and the Begutachtungsentwürfe" below.
- **RIS website** (www.ris.bka.gv.at): answers 503 with a "Security Check" page (a Myra WAF challenge) to our identified agent, robots.txt included. Never bypassed.
- **Sozialministerium RSS** (`/.syndication/`): disallowed by robots.txt; the Aktuelles listing is read instead. Its press releases page sends readers to APA-OTS (www.ots.at; robots.txt allows the article pages, the OTS API needs a key): not used.
- **Justiz press releases** (www.justiz.gv.at, `Allow: *`): read once; it lists court and prosecution office notices, not the ministry's drafts, so it is not a source.

Measured, live run of 16 October 2026 against a scratch store (`.probe/scratch-at.db`, the pulled store's `country_petitions` copied read-only; about 25 s): Begutachtung mirror 11 listed in the window, all 11 with a Frist (12 October to 12 November), 0 on our ground (as the petitions layer also found). Ministerrat 97 papers from 13 sittings, 1 on our ground. Chancellery news 66 listed, 1 on our ground. Sozialministerium 29 listed, 0. In all 203 listed, 2 on our ground, no gaps; no open deadline row on our ground this week.

Examples:

- "Nationaler Verweisungsmechanismus (NVM) zur Bekämpfung von Menschenhandel – Umsetzung der Richtlinie (EU) 2024/1712; Kenntnisnahme" (paper 64/13), `publication`, Bundesregierung (Ministerrat), 64. Ministerrat am 30. September 2026 (area 12).
- "Integrationsministerin Bauer: "Dürfen beim Religionsunterricht nicht auf einem Auge blind sein"", `press_release`, Bundeskanzleramt, 28 September 2026 (area 8).
- Mirrored, off our ground: "Zivildienstgesetz, Änderung", `bill_draft`, Büro der Bundesministerin für Europa, Integration und Familie, closes 12 November 2026.

## RIS: the Bundesgesetzblatt and the Begutachtungsentwürfe (23 October 2026)

(23 October 2026: RIS-IT Support / Cámara Unidad de Informática replies.) RIS-IT Support (Bundeskanzleramt, ris.it@bka.gv.at) replied on 23 October 2026 to our request of 16 October: the OGD RIS API (JSON, `https://data.bka.gv.at/ris/api/v2.6/`) and the OGD RIS SERVICE (XML, `https://data.bka.gv.at/ris/ogd/v2.6/ogdrisservice.asmx`) are public, with no registration; documentation in the OGD catalogue (https://www.data.gv.at/datasets/0fb9ae1a-92cb-4ab8-a589-470c16d4fe21?locale=de: the OGD-RIS API Handbuch V2_6 and Service Handbuch V2_6) and the FAQ (https://www.ris.bka.gv.at/UI/Ogd.aspx). "Unsere robots.txt wurde überarbeitet, sodass ein Zugriff durch Ihre Anwendung nun möglich sein sollte." Their conditions, verbatim:

> Höchstens 0,5 Requests pro Sekunde (d.h. eine Pause von mindestens zwei Sekunden zwischen den Abfragen); keine parallelen Verbindungen; Durchführung der Abfragen nur außerhalb der Bürozeiten (d.h. zwischen 20:00 und 05:00 Uhr; Sommerzeit: UTC+2, Winterzeit: UTC+1) oder an Wochenenden bzw. österreichischen Feiertagen

and: no bulk downloads; the History query for changes; documents only through the ContentUrl addresses the API returns (`ogd.ris.bka.gv.at/Dokumente/...`). Licence CC BY 4.0.

**Confirmed to RIS-IT Support on 23 October 2026** (Chris approved; the coordinator sent it): our address, 31.51.160.254 (the Mac Mini), our User-Agent, and that we follow every rule above, for a weekly read of the Bundesgesetzblatt and the Begutachtungsentwürfe, with attribution. Recorded in `src/robots_guard.PERMISSIONS` and docs/robots-runtime.md ("Written permissions").

**How each rule is kept** (`src/ris_ogd.py`, `RisClient`, wrapped around the client of every RIS reader; `tests/test_ris_ogd.py`):

| Rule | In code |
|---|---|
| ≤ 0.5 requests a second, ≥ 2 s between queries | 2.0 s from the end of one RIS request to the start of the next, in the process, across RIS's hosts; the HTTP client's host throttle set to 2 s as well; retries back off 2, 8 and 20 s |
| no parallel connections | a process-wide lock: one RIS request at a time |
| only 20:00 to 05:00 Vienna, weekends or Austrian holidays | asked before **every** request, in Europe/Vienna time (summer and winter time follow on their own); the 13 statutory holidays (Neujahr, Heilige Drei Könige, Ostermontag, Staatsfeiertag, Christi Himmelfahrt, Pfingstmontag, Fronleichnam, Mariä Himmelfahrt, Nationalfeiertag, Allerheiligen, Mariä Empfängnis, Christtag, Stefanitag; Easter computed; Karfreitag is not one since 2019). Outside: no request; the gov docs readers `bgbl` and `begut` and the secondary-legislation source log a skip ("outside the RIS window ... next window ..."), no gap and no run row (27 October 2026, Chris approved); other RIS readers record it as a gap |
| from the address we gave | never from GitHub's runners (`GITHUB_ACTIONS=true` refuses): the Mini only |
| no bulk downloads | at most 60 RIS requests a process, at most 10 pages of 100 a query; the rest wait a week |
| the History query for changes | each reader's weekly read is `History?Anwendung=<BgblAuth|Begut>&AenderungenVon=<last ok run − 1 day>&AenderungenBis=<today>`; a date search only on a reader's first run (its 92-day window) and in the history backfill |
| documents only via returned ContentUrls | a `ogd.ris.bka.gv.at/Dokumente/` URL is refused unless a reply of the same process returned it; nothing else on data.bka.gv.at but the listed interfaces and robots.txt; www.ris.bka.gv.at (the website, a Myra WAF) never. No reader fetches documents today: the listing is the record |
| attribution | every RIS row's status says "RIS, CC BY 4.0"; every run's note ends "Quelle: RIS (Rechtsinformationssystem des Bundes, Bundeskanzleramt), data.bka.gv.at, CC BY 4.0" |

**Readers** (`src/gov_doc_sources/at.py`, gov docs sources `bgbl` and `begut`, both `read_text=False`):

- **`bgbl`**: the Bundesgesetzblatt authentisch (`Applikation=BgblAuth`), Teile I, II and III, keyed by RIS's ID (`BGBLA_2026_II_901`), the BGBl number in refs. A Verordnung is a `regulation`, a Bundesgesetz or BVG a `law`, a Kundmachung or anything else a `publication`; published = Ausgabedatum; the URL the ELI (www.ris.bka.gv.at/eli/..., a link for people, not fetched). On our ground under the gov docs precision gate (a made law or regulation needs a tier-1 term or a watched key in its title).
- **`begut`**: the Begutachtungsentwürfe (`Applikation=Begut`), every ministry's draft law or Verordnung out for comment, a `bill_draft` or `regulation_draft` with the Begutachtungsfrist as its closing date (a countdown deadline). The Parliament's Filter list 81 (`me`) has only the drafts sent to Parliament; a RIS draft that is the same draft as an `me` one is left to `me` (`settle_begut`: the same Begutachtungsfrist, the same kind, law or Verordnung, and a shared distinctive title word, since the two lists never word a title the same way). **Shape confirmed live** on 23 October 2026: `Bundesrecht/Begut` carries `EinbringendeStelle`, `BeginnBegutachtungsfrist`, `EndeBegutachtungsfrist`, `Schlagworte` and `Abkuerzung` (the handbooks print no Begut result); the Schlagworte go into the summary, so they are classified too. A reply with drafts but no Frist at all is a gap naming the fields it saw.

**Secondary legislation** (`src/secondary_leg_sources/at.py`): drafts mirrored from gov docs (`gd`): a draft Verordnung is `proposed` with its Frist a `comment_closes` deadline. Since 27 October 2026 (Chris: "Austria build") the made Verordnungen of **BGBl Teil II** are read from RIS by the adapter itself (source `bgbl`): the BgblAuth History since its last ok run (a 92-day search on its first run), Teil II references whose Typ is a Verordnung, and each one's **text**, once, through the HTML ContentUrl the reply returned (at most 40 a run; the backlog drains week by week, a run that leaves texts unread is a gap). On our ground under the gov docs rule, on the title or a tier-1 term in a passage of the text (gov docs kept these on the title only: 0 of the year's 404 Verordnungen). Stages: `registered` on the Ausgabedatum, `in_force` on the date the Inkrafttreten clause gives ("tritt mit 1. Jänner 2027 in Kraft"; "mit dem der Kundmachung folgenden Tag" and "mit Ablauf des Tages der Kundmachung" are the day after); a made Verordnung whose title equals a draft's closes the draft (`final`). **No scrutiny stage**: a federal Verordnung goes before no parliamentary procedure (Art. 18 B-VG; review is the VfGH's, Art. 139), so the procedure is none, except a Verordnung whose text says it is made in agreement with the Nationalrat's Hauptausschuss (Art. 55 Abs. 2 B-VG), which is named as its procedure (the consent's date is not published). Outside RIS's hours the source is a logged skip (no run row, no gap). Landesgesetzblätter (LgblAuth) are not read.

**Schedule.** The Austrian weekly runs on Saturdays at 03:00 London, 04:00 Vienna (ops/launchd/net.citizengo.parlmonitor.at-weekly.plist): inside RIS's window on two counts, so no separate night step is needed. A run outside the window (the GitHub fallback, a manual run in office hours) asks nothing and logs a skip for the RIS readers (no gap, no run row; 27 October 2026, Chris approved); since each weekly read is a History query from the last ok run, the next run in the window catches up what was skipped.

**Also under the permission, also gated:** the VfGH reader (`src/court_sources/at.py`, Judikatur; outside the window the Court's own press feed only) and `tools/at_landtage.py --ris` (RIS Landesrecht, on request only: not in the weekly read we confirmed).

**History backfill** (`src/history_plans.py`, at:secondary): the BGBl by Kundmachung date, a year a period, 2010 to now, through the same reader (`tools/country_gov_docs.py at --sources bgbl --date <31 Dec> --window-days 366`, a date search under PM_BACKFILL), about 8 requests a year, only between 19:00 and 04:00 London, then the secondary-legislation mirror back to 2010. RisClient's gate applies there too. This is more than the weekly read we confirmed: about 130 requests in all, paced and in the window, not a dump; if RIS-IT Support would rather be told first, hold the plan.

**Live dry run, 23 October 2026, 20:05 Vienna** (inside the window: a Friday after 20:00; from 31.51.160.254, the address given to RIS-IT Support; 5 requests in all through `RisClient`, 2 s apart, nothing stored): robots.txt now holds only the `DG_JUSTICE_CRAWLER` group and sitemaps (no rule for us). **Begutachtungsentwürfe** (`ImRisSeit=DreiMonaten`): 37 drafts (24 laws, 13 Verordnungen), every one with a Frist, 21 still open; 12 are the same drafts as the Parliament's `me` list and are left to it, 25 new to us; 0 on our ground this week. **Bundesgesetzblatt** since 23 July 2026: 164 documents in two pages (89 Verordnungen in BGBl II, 32 Bundesgesetze in BGBl I, 39 Kundmachungen, 4 'Sonstiges' in BGBl III), **1 on our ground**: the Sterbeverfügungsgesetz-Novelle 2026 (BGBl I, Ausgabedatum 29 July 2026; area 2, Sterbeverfügung). Three more matched tier 2 only (a Kinderbetreuungsgeld amendment, the Budgetbegleitgesetz 2027-2028, the Eltern-Kind-Pass programme) and stay out under the gov docs precision gate; the Vertriebenen-Verordnung matched area 11 (migration) only, never on our ground. **History** for BgblAuth 16 to 23 October: 11 changes. Trimmed replies are the test fixtures `tests/fixtures/ris/*-live-2026-10-23.json`.
