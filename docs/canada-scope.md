# Canada: scoping the Parliament of Canada monitor

Probed live on 26 September 2026. Every number below was measured, not
estimated, and is reproducible from `tools/ca_rollcalls.py` and the notes
here. Groundwork only: nothing is scheduled, nothing reads the `ca_*` tables,
and the live run was made into a scratch database, not the store. (That was
the first day. The weekly has run since 26 September, and since 9 October
2026 the Canada federal edition reads the tables: see "The Canada federal
edition" below.)

## The finding that shapes everything

**The English taxonomy works in Canada.** This is the opposite of the German
result. Federal Canada is bilingual, every division subject and bill title
has an English text, and `config/taxonomy.yaml` read it without change:

| Session | Divisions | On our ground | Bills | On our ground |
|---|---|---|---|---|
| 45-1 (May 2025 onwards) | 174 | 12 | 187 | 12 |
| 44-1 (Nov 2021 to Jan 2025) | 928 | 12 | 412 | 17 |

"On our ground" means an area other than 11: migration is classified and
stored but, as everywhere, collated and not campaigned. Counting migration,
the unpatched taxonomy matched 23 of 174 divisions in 45-1.

**What it missed was Canadian naming, not Canadian language.** Each miss
went into `config/watchlist-ca.yaml` with its reason:

- **C-34, the Digital Safety Act.** This is the government's online harms
  bill. The taxonomy knows the UK name, "Online Safety Act", and Canada says
  "Digital Safety". It is the largest single blind spot found.
- **C-9, the Combatting Hate Act**, was filed under area 7 only, on "hate
  crime". Its removal of the religious-text defence in s.319(3)(b) is area 8,
  and the title never mentions it.
- **C-311 (44th), violence against pregnant women.** This was the defining
  pro-life recorded vote of that Parliament, defeated at second reading on
  14 June 2023. Nothing in the taxonomy says "pregnant".
- **C-270 (44th)** says "pornographic" where the term list says
  "pornography". S-210 and C-216 (children online), and C-255 and C-290
  (attacks on places of worship), were missed too.

Consider a taxonomy change: stem "pornograph*" in the English list itself.
The same miss will happen at Westminster. **Done 13 October 2026** (Chris, 13 October 2026: "Accept the watchlists, apply the terms after measuring";
taxonomy v1.23): "pornography" became the stem `pornograph*` (tier 2,
area 7). C-270 and C-302 ("pornographic material") gain area 7, with 78
petitions (9 newly on our ground), 3 provincial bills, 6 Congress and 55 US
state bills, 3 Irish bills; 0 false positives.

## What Canada publishes

### House of Commons: works today, open, no key

- **Divisions, one call per session.**
  `ourcommons.ca/members/en/votes/xml?parlSession=45-1` returns all 174
  divisions (139 KB), each with the House's own result, the Yea/Nay/Paired
  tallies, a document type and the bill number.
- **Every member's position, one call per division.**
  `ourcommons.ca/members/en/votes/45/1/174/xml` (about 250 KB) gives each
  participant with the **caucus they voted in**, so party-at-the-time comes
  free. This lesson cost us in Northern Ireland.
- **Members.** `ourcommons.ca/members/en/search/xml` lists 337 current
  members: Liberal 173, Conservative 137, Bloc 21, NDP 5, Green 1.
  `?parliament=44` returns the previous House.
- **Hansard, one XML per sitting.**
  `ourcommons.ca/Content/House/451/Debates/144/HAN144-E.XML` is 300 KB. It
  has 191 interventions, each speaker tagged with a stable `DbId`, plus
  `Timestamp` elements every five minutes (`Hr`/`Mn`). That is better than
  the Bundestag protocol and close to Westminster, so debate packs are
  buildable. **The `DbId` is not the member**: it identifies a member in a
  role, and none of sitting 144's 191 matched a PersonId (see phase 2).
- **Petitions.** The search form and its XML export carry a **reCAPTCHA
  token**. The form's endpoint (`Petition/SearchAsync`) answers without one,
  but we don't build on a form guarded by bot detection. The route used is
  the public **Details page per petition**, fetched by GET:
  `ourcommons.ca/petitions/en/Petition/Details?Petition=e-7000`. That page
  has the full prayer text, the House's keywords, the dates, the MP's
  PersonId and the government's response. Paper petitions matter here: MPs
  present pro-life and conscience petitions every sitting week, and the
  government must answer each one.

### LEGISinfo (parl.ca): works today, open, no key

- `parl.ca/legisinfo/en/bills/json?parlsession=45-1` returns all 187 bills
  in one call (947 KB). Each carries status, sponsor, government flag, the
  date of every stage and royal assent.
- `parl.ca/legisinfo/en/bill/45-1/c-34/json` is the detail record. **The
  short legislative summary was empty for every bill in the list**, so
  classification runs on titles.
- Bill text is **PDF**:
  `parl.ca/Content/Bills/451/Government/C-34/C-34_1/C-34_1.PDF` (804 KB). The
  obvious `.xml` sibling is a 404. Body matching, as `src/eudoc.py` does it,
  would mean `pypdf`, which the weekly already installs.

### Senate: works today, HTML only

`sencanada.ca/en/in-the-chamber/votes/45-1` is a table of 36 recorded votes,
and each vote has a details page
(`/en/in-the-chamber/votes/details/<id>/45-1`). There is no XML or JSON. The
Senate carried real fights on our ground this session, all of them on C-9:

- **3 June 2026:** the committee report adopting amendments was defeated
  32-41.
- **4 June 2026:** Senator Martin's third-reading amendment was defeated
  21-40, and the bill then passed 45-13.

The Senate recorded 36 votes where the House recorded 174, so most Senate
business passes on voice. A Senate section is worth building, but it is a
scraper.

### Third party: api.openparliament.ca, keyless JSON

Votes, bills, debates and speeches, current to 25 September 2026 (sitting
144). This is useful as a cross-check and as a fallback (built as the
House's fallback on 22 October 2026, and extended the same day to bills,
written questions, MP contacts and committee meetings: see "openparliament.ca
as the House's fallback" and "More of the House from openparliament.ca"
below). **Do not build on it**: it is one volunteer's service, its documentation page sits behind a
Cloudflare challenge, and the House's own feeds already cover everything it
serves.

### Not answering on the day

- **Canada Gazette RSS** (`gazette.gc.ca/rss/p1-eng.xml`, p2): 503 on three
  tries over an hour in the morning. It answered that afternoon, and the
  collector is now built (phase 2 below). A 503 is an outage to record, not
  an empty week.
- **Supreme Court RSS**: the guessed `decisions.scc-csc.ca` path returns 404.
  The case index page answers 200. (Found 1 October: the JSON feeds are
  `…/scc-csc/en/json/rss.do`; the collector is built, see "Supreme Court of
  Canada" below.)
- **Order Paper written questions** were not probed; the `NoticePaper` XML
  path tried was a 404.

### Provinces: reachable, not probed for data

Ontario (ola.org), Alberta (assembly.ab.ca), British Columbia (leg.bc.ca) and
Quebec (assnat.qc.ca) all answered 200 with HTML. None was probed for a data
feed. Two things matter before anyone says yes to provinces:

- **Much of our ground is provincial in Canada.** Education, and so parental
  rights and gender policy in schools, belongs to the provinces. So does
  health care delivery, including MAID provision and conscience rules for
  clinicians. Examples are Alberta's 2024 laws on gender medicine for minors,
  Saskatchewan's use of the notwithstanding clause for its pronoun policy,
  and New Brunswick's Policy 713. A federal-only monitor will miss these.
- **Quebec works in French.** The German lesson applies there in full: a
  French term layer, drafted with a native reader, before Quebec items are
  classified at all.

## Phase 1: built, 26 September 2026

- `tools/ca_rollcalls.py` collects House divisions, member positions and
  LEGISinfo bills into four tables, `ca_members`, `ca_divisions`, `ca_votes`
  and `ca_bills`.
- The schema is in `src/ca_store.py`, not `src/db.py`. That keeps a scoping
  build clear of work in progress on the shared schema. Fold it into
  `init_db` when the monitor is adopted.
- `config/watchlist-ca.yaml` holds the Canadian additions.
- `config/ca_area_corrections.yaml` (8 October 2026) holds reviewed area
  corrections, one bill each, for a bill the taxonomy files under the wrong
  area. The watchlist can only add an area to a bill key, so a wrong one
  could never come off. The first is Roxanne's Law (40-3/C-510, coerced
  abortion), tagged area 2 (assisted dying) on the word "coercion": it is
  now area 1 and not area 2 on the bill and its division (commons-40-3-151).
  `src/ca_store.correct_areas` applies it wherever a Canadian bill or
  division is classified, and `tools/ca_retag.py` writes it to stored rows,
  the one thing the retag ever removes. The bill's debates are corrected
  too (Christopher, 8 October 2026: "Remove the tag."): a speech in the
  bill's session with its bill number, or headed by one of the entry's
  `speech_titles` (1 November 2010 prints only the short title), loses
  `not_areas` and gains nothing (`ca_store.correct_speech_areas`, applied by
  `tools/ca_hansard.py` and the retag). Ten speeches change, four on 1
  November and six on 13 December 2010, each [1, 2] on "coercion" alone; the
  first count, eight, came from a query that missed two of 1 November's.
- `tests/test_ca_rollcalls.py` has 13 tests, and none of them uses the
  network.

Design choices, each with a test:

- **Every division is stored; positions are fetched only on our ground.**
  The list costs one call, and positions cost one call per division. Both
  sessions came to 24 position fetches in total.
- **`positions_fetched` decides the skip, not whether the row exists.** A
  division that gains an area after `--reclassify` is still owed its fetch.
  The German members kept a NULL for ever because the collector skipped any
  row it already had.
- **The House's result is stored, never derived from the tallies.**
- **A paired member is stored as Paired, not Yea.** The House's display name
  says "Yea" for a paired Yea, so the booleans decide.
- **An empty participant list is recorded as a gap**, and the fetch stays
  owed.

**Measured result of the live run into a scratch database:** 1,102
divisions, 24 with positions, 468 members, 7,890 positions and 599 bills,
with no gaps. The C-9 third-reading split (division 93) came out as
Liberal 164 Yea, Bloc 22 Yea, Conservative 131 Nay, NDP 5 Nay, Green 1 Nay,
with 10 paired. That matches the House's tally of 186-137 exactly.

I checked all 24 fetched divisions against their tallies. One does not
match. Division 609 of 44-1 (S-210, 13 December 2023) is tallied at 133 Nays
but has only 132 Nay rows. Nobody has explained the gap yet, and it is
recorded here so a 5CA doesn't read a missing member as an absence. Possible
causes are a member who left before the per-member record was built, or a
correction to the record.

## Phase 2: Hansard, petitions, Senate and Gazette, built 26 September 2026

Two collectors, `tools/ca_hansard.py` and `tools/ca_petitions.py`, write four
new tables in `src/ca_store.py`: `ca_sittings`, `ca_speeches`,
`ca_speaker_roles` and `ca_petitions`. `tests/test_ca_hansard_petitions.py`
has 19 tests. Both collectors were run live into a scratch database only.
Nothing is scheduled.

### Hansard

**Measured on sittings 138-144 (17 June to 25 September 2026):**

- 2,139 interventions read, 228 of them the chair's (counted, not stored).
- 35 speeches on our ground.
- Every one of the 35 attributed to a member. 294 speaker roles learned.

The speeches on our ground covered:

- the C-218 MAID debate (eight members, 23 September);
- MAID petitions presented in Routine Proceedings;
- S-209 age verification;
- a sex-selective abortion speech in the C-22 debate;
- places of worship in an Islamophobia statement.

How it works:

- **The collector resumes at the highest sitting read, plus one.** It stops
  at the first sitting the House hasn't published. That sitting 404s
  through a redirect to the House's error page, and it's recorded as the
  frontier, not a gap.
- **A failed sitting stops the walk**, so no sitting is ever skipped.
- **Every sitting read gets a `ca_sittings` row** with its totals, so "a
  quiet week" and "never read" stay different facts.

**The speaker's `DbId` is a role, not a person.** Kevin Lamoureux speaking
as a parliamentary secretary is DbId 332542, and his PersonId is 30552.
Attribution works like this:

- The **riding** in the label resolves the member ("Gabriel Hardy
  (Montmorency—Charlevoix, CPC)"). Ridings are unique.
- If there is no riding, a **unique name** is the fallback.
- Once resolved, the DbId is **remembered**, so a bare "Gabriel Hardy" or
  "Minister of Finance" resolves later.
- A speaker that resolves by none of these is stored with `person_id`
  NULL and counted. It is never guessed.

**Two structure traps, both fixed and tested:**

- **Petitions lost their subject.** Only the first petition in Routine
  Proceedings carries the title "Petitions"; the rest have only a qualifier
  ("Medical Assistance in Dying"). An untitled subject now inherits the last
  title, so they read "Petitions — Medical Assistance in Dying".
- **Resumed debates lost their bill.** A resumed debate prints only the
  short title ("Protecting Young Persons from Exposure to Pornography Act").
  The bill number now comes from `ca_bills`. The procedural text also writes
  "Bill C‑218" with a non-breaking hyphen, and the parser handles that.

**A recall trap in the shared taxonomy.** "Medical assistance in dying" is
Canada's statutory term, but `config/taxonomy.yaml` holds it at **tier 2**.
Per-passage matching admits only tier 1 or a watchlist hit, so a speech that
said the phrase and never "MAID" was dropped unless its debate title matched.
Adding the phrase to `config/watchlist-ca.yaml` took the seven sittings from
30 speeches to 35. The fix is Canada-only. Whether Westminster wants the same
is Christopher's call. "Pornography" is also tier 2, and the S-209 debates
got in on their title.

### Petitions

**Two number spaces, both walked:**

- **Presented petitions: `451-00001` upwards, with no holes.** These cover
  paper and electronic alike: an e-petition gets a 451- number when an MP
  presents it, and `451-01121` serves the e-7000 page. So the walk finds
  every petition the House has received, and stops after three empty pages
  in a row. On 26 September the highest was 451-01218.
- **Open e-petitions: e- numbers only, and sparse.** e-7810 was live while
  e-7800 to e-7815 around it were empty; they are drafts not yet published.
  An unpublished number answers **200 with an empty body**, so probing a
  window of 190 numbers around the frontier costs almost nothing. This is
  the early-warning layer.

**Refresh:** a petition on our ground is refetched while it is open or
awaiting the government's response.

**Response text:** kept for our petitions only.

**Measured result of the live run:**

- 324 pages fetched: 89 petitions, 235 empty numbers, no gaps.
- 15 petitions on our ground.
- Presented: four paper petitions backing Tamara Jansen's C-218 (MAID
  safeguards), with about 30 signatures each, and two more on MAID.
- Open: e-7738 (EI benefits after stillbirth, 469 signatures), e-7765
  (pregnancy loss), and child-protection and trafficking petitions.

**A bug found live and fixed.** The probe window first followed the highest
e- number **stored**. But the 451- walk stores presented e-petitions, which
are older. The window centred on e-7719 and skipped every open petition above
e-7760, e-7810 included. The measured seed is now a floor, and there's a
test for it.

**Tier 2 needs the judge.** Several matches were noise. Examples are
"misinformation" on a US-tariffs petition, "places of worship" on an IRGC
petition, and "disinformation" on a foreign-affairs petition. All were tier 2.
The Westminster early-warning gate is tier 1 or watchlist, with tier 2 only
past 10,000 signatures. That gate, or the judge, belongs in whatever edition
reads this table. The table itself stores everything, honestly labelled.

### Senate votes

`tools/ca_senate.py` reads two kinds of page on sencanada.ca:

- the session's vote table: 36 votes in 45-1, with date, title, tallies,
  related bill and result;
- one details page per vote, fetched for votes on our ground only.

Votes go into `ca_divisions` with `chamber='senate'`. Senators go into
`ca_senators`, with ids prefixed `senator-` so they can never collide with a
House PersonId.

**Measured on 45-1:**

- 36 votes listed and 4 on our ground: three on C-9 and C-16's third
  reading.
- 95 senators, and no gaps.
- The Martin amendment to C-9 came out Yea 21, Nay 40, Abstention 2, exactly
  the Senate's tally. By group, ISG voted 27 Nay against 2 Yea, and C voted
  8 Yea.

How it works:

- **Every seated senator is listed on a details page, not only those who
  voted.** Sitting 4 June 2025 had 104 rows for a 76-vote division, and the
  other 28 rows carry no mark. They are stored as `Did not vote`, because a
  5CA reads an absence.
- **The source is HTML only, so the tally is the check on the parse.**
  Positions that don't add up to the list page's Yea/Nay/Abstention counts
  are a gap, and the fetch stays owed. So is a list that parses to nothing
  (a redesign).
- **Senate titles use a bill's short title** ("Combatting Hate Act – C-9"),
  so the long title is joined in from `ca_bills`.

### Senate debates (floor speeches), built 2 October 2026

`tools/ca_senate_debates.py` reads the session index
(`/en/in-the-chamber/debates/<P-S>`) and then each sitting page it links. It
is not scheduled yet: it joins `ca-weekly.yml` after `ca_hansard`, and
`coverage.py` needs a `ca_senate_sittings` line (write-once), the day it is.

- **URLs come only from the index.** Its hrefs use backslashes and are
  normalised; the one forward-slash link is the "latest sitting" box and is
  dropped. A made-up URL returns 200 with an empty `<title>`, so a page with
  no `THE SENATE` heading or no speaker labels is a **gap**, recorded and
  retried, never an empty sitting.
- **Speakers.** `Hon. First Last (role)` resolves against `ca_senators` on
  surname plus any given name (the floor says "Margaret Dawn Anderson", the
  vote pages "Anderson, Dawn"), and `Senator [K.] Last` resolves to the Hon.
  label seen in the same sitting. The chair and collective labels are
  counted, not stored. Senators who left before 42-1 (Dec 2015, where the
  vote record starts) are stored with `person_id` NULL and `speaker_key`, the
  folded full name, and no id is ever made from a name. A senator appointed
  since the last recorded vote resolves on the next run after they vote.
- **Ministers and witnesses.** A minister answering in the Senate
  (`..., M.P.`) is stored with the House PersonId only if the name is unique
  in `ca_members`; a witness is stored unattributed. Neither writes a member
  table or reaches a 5CA sheet.
- **Matching.** The title passage is h2 + h3 plus the bill's long title,
  joined on (parliament, session, number). The bill comes from the "On the
  Order" line or the mover's own sentence. A stage heading under the same
  subject (a motion in amendment) inherits it. `ca_store.speech_title` builds
  the passage, so `ca_retag` re-reads exactly what was read.
- **Storage.** Speeches on our ground go into `ca_speeches` with
  `chamber='senate'` and `forum='floor'`, keyed `sen-<PS>-<NNN>-<seq>`. Every
  sitting read gets a `ca_senate_sittings` row. Senate sittings are kept out
  of `ca_sittings`, whose highest number is the House frontier.
- **5CA.** Senate sheets now list senators' floor speeches as evidence,
  "activity, not direction". Commons sheets list only `chamber='commons'`.

**Measured live on 2 October 2026**, against a scratch store holding the
real `ca_senators` and `ca_bills`:

| Sitting | Interventions | Chair / collective | Speakers resolved | On our ground |
|---|---|---|---|---|
| 43-2 / 28, 16 Feb 2021 | 132 | 32 | 42 of 42 | 39 |
| 43-2 / 29, 17 Feb 2021 (C-7 third reading) | 76 | 18 | 22 of 22 | 12 |
| 43-2 / 30, 15 Mar 2021 | 154 | 55 | 28 of 28 | 21 |

Plett and Dean resolve and are stored on C-7. On the saved 4 June 2026 page
(C-9), 89 speeches are on our ground against the scope's 21. The difference
is the motion-in-amendment debates, which now carry C-9's long title. They
are C-9 debate, but many are one-line procedural exchanges.

### The Canada Gazette

`tools/ca_gazette.py` starts from the Part I and Part II RSS feeds. These
list **issues**, not items: 436 and 232 of them, back to December 2019. For
each unread issue in the window (60 days by default) it reads the issue's
index, then reads each item according to where it lives:

- **A regulation, order or supplement has its own page.** That page is read
  whole and matched per passage, with its title as a passage. A Regulatory
  Impact Analysis Statement runs to 80,000 characters, and whole-document
  matching would tag it with every area it touches.
- **A notice is an anchor on a page it shares** (`commis-eng.html#cs9`).
  Each shared page is fetched once and cut at the item anchors. The notice's
  own text is stored and matched.
- **An extra edition's feed link is the document itself**, not an index.
  The first run read it as an index, found nothing, and correctly logged
  two gaps. It is now one item, read whole.

**Notices were title-only at first, and that was wrong.** The Canada Revenue
Agency's "Revocation of registration of charities" names nobody in its
title. The charities (on 8 August, a string of merging Catholic parishes)
appear only in the text. CRA revocations are exactly where the
charitable-status question above would first show in the record. The notice
text is now stored, so a revoked religious or pro-life charity is a query,
not a hope.

**Part I proposed regulations carry their comment deadline.** "Within 30
days after the date of publication" becomes `comment_until`, because the
comment deadline is the whole point of watching Part I. An issue with a
failed item is not marked read, so it is retried whole.

**Measured over the last 60 days:**

- 16 issues read, with 216 items: 167 notices, 41 regulations and 8
  documents or extras.
- No gaps.
- **Three items on our ground, and none of them a real campaign item:**
  - two Ebola travel orders that cite the International Health Regulations,
    which is tier 1 in area 7 by design;
  - an immigration regulation.

That is a quiet summer, not a broken filter; the titles checked by hand
turned up nothing missed. Expect the Gazette to matter in bursts: MAID
monitoring regulations before March 2027, and any regulation under C-34.

**Before the RSS: the yearly archive (built 28 September 2026).** The RSS
stops at December 2019. For a `--since` before 2020 the collector reads the
yearly archive pages (`rp-pr/p1/2014/index-eng.html`), which link each
issue's index. The pre-2020 index pages parse like the current ones. Four
details differ:

- **Coverage.** HTML starts in 2011 for Part I and 2012 for Part II. All
  of 2010 and Part II of 2011 are PDF only: 117 issues (57 Part I, 31 and 29
  Part II; the rest of those years' PDFs are quarterly consolidations, which
  are skipped). Since 29 September 2026 they are read from the PDF (below).
- **Encoding.** The old pages declare utf-8 but are Windows-1252. They are
  decoded leniently, so "Montréal" is not stored mangled.
- **Part II extras.** A Part II extra edition has no index; the year page
  links its regulations directly. They are grouped by folder into one issue.
- **When the archive is read.** Only for a start date before 2020. A weekly
  run never touches the archive.

Size: about 780 issues from 2011 to 2019. At the 3,000-second budget per
run, that takes two or three backfill runs.

**The PDF-only issues (built 29 September 2026).** `src/ca_gazette_pdf.py`
reads them. The steps:

- **English only.** Every page is bilingual in two columns, English left.
  pypdf's layout engine gives each text fragment its position, and only the
  fragments left of where the French column starts are kept. That position is
  read per page, from the commonest left edge in the middle of the page.
- **Where items begin and end.** In Part I, each notice or proposed
  regulation ends with its insertion code (`[23-1-o]`). In Part II, each
  instrument opens with "Registration SOR/2010-110 May 19, 2010".
- **Sections.** A Part I item's section comes from the table of contents,
  matched by page number.
- **Addresses.** Each item's URL is the PDF with a `#page=N` anchor.
  PDFs are not kept in the raw archive.
- **What's stored.** The text is the English column. `matched_on` is `pdf`.

Measured on 12 live issues (2010 and Part II 2011): 182 items, no gaps.
Titles are good. A few are cut at a line wrap. A letter-spaced heading
comes out spaced ("PILO TA GE AC T"). The odd corporate notice keeps a
French word. The layout function is a private pypdf interface, so the
workflow pins pypdf. If the interface moves, an issue becomes a gap
("PDF unreadable"), never an empty issue.

### What a full backfill costs

These are one-off, announced, and run from CI, paced. That is the rule
bought by the Bundestag block of 24 September.

- **Hansard for 45-1:** 144 sittings, about 40 MB.
- **Presented petitions for 45-1:** about 1,220 pages, about 140 MB.
- **The Gazette for 45-1:** about 70 issues, perhaps 350 item pages.
- **The Senate:** nothing. Its whole session is 36 rows and a handful of
  details pages.

The weekly load is about:

- 4 sittings;
- 30 to 60 petition pages, plus 190 near-empty probes;
- 2 Gazette issues;
- the Senate's vote list.

### Committee evidence (House and joint), built 2 October 2026

`tools/ca_committees.py`. A step of the Canada weekly since 3 October 2026
(`jobs/ca-weekly.sh` on the Mini, Tuesdays 11:00 London; `ca-weekly.yml` as
the backup), after Senate debates and before the courts, petitions, Gazette
and the judge. The key nine were backfilled to 40-3 by the workflow's
`federal_backfill: committees` dispatch.

**Production state (12 October 2026).**

- **robots.txt at run time:** the client is wrapped with
  `src/robots_guard.guard()` (feed `ca-committees`), so every page on
  ourcommons.ca and parl.ca asks robots.txt first, read once per host per
  run (`docs/robots-runtime.md`). A refused URL is a gap, never fatal.
- **Identified and polite:** `src/http.HttpClient`'s
  `CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)`, one request
  a second, and a host's Crawl-delay raises that.
- **Budget-aware:** on the Mini its budget is
  `tools/collector_budget.sh 1200 "$SECONDS" 2700` (1200 until the Senate
  committee and report steps joined after it on 12 October 2026): at most
  20 minutes, less if the steps before it overran, keeping the later steps'
  45 minutes and the publish. What is left unread is read next week.
- **Schema:** `ca_committee_meetings` and `ca_testimony` are in
  `src/ca_store.SCHEMA` and `db.TABLES`; `tools/coverage.py` lists both as
  write-once tables (quiet in recess), not heartbeats.
- **Taxonomy:** per passage with the existing English and French lists
  (`ca_hansard`'s), the study titles as title passage; `tools/ca_retag.py`
  re-derives committee speeches and testimony under its trust check.
- **The edition** (`tools/ca_monitor.py`) has a "Committees: witnesses on
  our ground" section: who testified, for whom, with a link to the
  Evidence, never the text; the last 30 days when the week was quiet.
- **Store, 12 October 2026:** 3,887 meetings read (40-3 to 45-1), 849 in
  camera, 12 awaiting evidence; 10,092 committee speeches; 6,799
  testimony rows.

**The source.** Three hops per committee and session, and no search
(robots.txt disallows `/Search/` on ourcommons.ca):

1. The meeting list,
   `ourcommons.ca/Committees/en/<ACR>/Meetings?parl=P&session=S`. Joint
   committees (AMAD, REGS, BILI) are on **parl.ca**; the ourcommons URL
   404s for them. One page holds the whole session: date, number, study
   titles, an In Camera lock, and an Evidence link.
2. The Evidence page (`DocumentViewer/.../meeting-<N>/evidence`). It is
   about 700 KB, and its only use is the link to the XML. It is not
   archived.
3. The XML (`/Content/Committee/<PS>/<ACR>/Evidence/EV<id>/...-E.XML`). It
   uses House Hansard's own schema, so `ca_hansard.parse_sitting` reads it
   unchanged. It is archived. Committee files have no debate title, so the
   meeting's **study titles** are the title passage.

**Who is who comes from the XML's `Affiliation Type`.** The codes were
observed, not documented, so the tests pin them:

- **28 is a witness.** A witness never gets a `person_id` and never goes
  into `ca_speeches`. What a witness says on our ground goes to
  **`ca_testimony`**, with their name, affiliation and organisation. The
  organisation is the last part of the first label, so "Dr. Ramona Coelho
  (Physician, As an Individual)" gives "As an Individual".
- **35 and 36 are the chair, 26 a committee researcher and 27 the clerk.**
  These, and any label starting "The ", are counted and not stored.
- **Everyone else is a member.** An MP resolves by riding, then by a
  unique name, against `ca_members`. A senator on a joint committee
  resolves by a unique name against `ca_senators`. If neither resolves
  uniquely, the speaker stays NULL; nobody is guessed.
  - A first name may be a short form only when the document itself calls
    the speaker a senator: "Stan" and "Stanley" Kutcher are the same man.
  - Committee DbIds are not Hansard DbIds, and one person can have two in
    the same file (Mégie). So identity is learned per document, and
    `ca_speaker_roles` is never touched.

**What is stored.** Only interventions on our ground (per passage, as in
Hansard):

- A member's goes to `ca_speeches` with `forum='committee'`,
  `committee=<ACR>`, `chamber` set to `commons` or `senate`, and a
  speech_id of `cmte-<PS>-<ACR>-<NN>-<intervention id>`, which can never
  collide with a Hansard id.
- Every meeting read gets a **`ca_committee_meetings`** row with its totals.
  Its status is one of:
  - `read`;
  - `in_camera` (no Evidence link, which is not a gap);
  - `no_evidence` (public, but no transcript linked yet; checked again on
    every run).

  A meeting that is `read` or `in_camera` is never fetched again.

**Committees.** By default it reads every public meeting of the key nine:
JUST, HESA, FEWO, ETHI, AMAD, SECU, HUMA, CHPC and, since 2 October 2026
(Christopher: "add SDIR"), the international human rights subcommittee
SDIR. `--all-committees` adds every other committee on the House's
committee page. For those, it fetches a meeting only if its study title
matches the taxonomy.

**Gaps.** These are recorded with `db.record_gaps` and the meeting gets no
row, so it is retried:

- a meeting list that won't load, or that robots.txt refuses;
- an Evidence page with no XML link;
- an XML that won't parse, or that belongs to another meeting.

If five meetings in a row fail, the run stops. `--limit` counts meetings
attempted.

**Measured (smoke run, 2 October 2026, AMAD 44-1 meetings 1-5, scratch
store):**

- 42 meetings listed, 12 in camera.
- 1,123 interventions:
  - 415 by the chair and officers, counted;
  - 312 by witnesses, all on our ground and all in `ca_testimony`;
  - 396 by members and senators. 328 of them were on our ground, and all
    328 were attributed. The other 68 were the election of the joint
    chairs at meeting 1.
- Senators resolved once `ca_senators` was filled from two Senate vote
  pages. With it empty, 70 of the senators' interventions stayed NULL, as
  they should.

**Two limits.**

- **The title gate is strict.** SDIR's 44-1 study titles ("Current Human
  Rights Situation in Nigeria", "Situation of the Hazaras in Afghanistan")
  match no taxonomy term, so none of its 63 meetings passed. Resolved
  2 October 2026: SDIR is a key committee, read in full.
- **The committee page lists only the current committees.** A special
  committee from an older Parliament has to be named with `--committee`.

### Senate committee transcripts, built 12 October 2026

`tools/ca_senate_committees.py` (Christopher, 12 October 2026: "Build
both"). A step of the Canada weekly after the House committees, writing the
SAME tables with `chamber='senate'`: `ca_committee_meetings` (one row per
meeting read, `status` 'read' or 'no_evidence'), `ca_speeches`
(`forum='committee'`, `chamber='senate'`, ids `scmte-<PS>-<ACR>-<NN>-<seq>`)
and `ca_testimony`.

- **Committees:** Social Affairs (SOCI), Legal and Constitutional Affairs
  (LCJC) and Human Rights (RIDR), every meeting with a transcript; National
  Security, Defence and Veterans Affairs (SECD, the match for the House's
  SECU) by study title; `--all-committees` adds every other Senate committee
  by title. Joint committees (AMAD, BCAN, BILI, REGS) are left to
  `tools/ca_committees.py`, so no senator is stored twice.
- **Source:** the committee's Studies table (an ajax HTML partial: studies,
  meetings, witness lists with organisation, transcript links), then one
  transcript page per meeting, archived. robots.txt at run time, the
  identified UA, one request a second.
- **Who is who:** "Senator Batters" resolves by a unique surname (and
  printed initial) in `ca_senators`, or the chair's full name in the opening
  line; two candidates resolve nothing. "Hon. X, sponsor of the bill" is a
  senator; an "Hon. X, M.P., Minister ..." is a witness. Chair, deputy chair,
  collective labels, the clerk and Library of Parliament analysts are
  counted, not stored. Everyone else is a witness: `ca_testimony` only, with
  name, role and organisation as printed (the organisation from the Studies
  table's witness list where the names match), never a person_id.
- **Matching:** the English taxonomy plus `config/watchlist-ca.yaml`, per
  passage, the meeting's study titles as the title passage (a bill study
  carries the long title), as for the House. `tools/ca_retag.py` re-reads
  them the same way.
- **Budget:** `collector_budget.sh 900 "$SECONDS" 1800` on the Mini (900 s on
  GitHub), 40 transcripts a run. The first runs are the 45-1 baseline.

**Smoke read (12 October 2026, laptop, scratch store with `ca_senators`
copied read-only from the store):** LCJC 45-1 meetings 2-7 (Bill S-228,
sterilization; Bill S-209, young persons' online access to pornography) and
RIDR meetings 3-6. 10 transcripts read, 1,378 interventions: 678 by
senators, 517 by witnesses, 183 by the chair and officers. On our ground:
56 senators' interventions, all 56 attributed, and 89 witness interventions
by 31 witnesses (Amy Awad of Canadian Heritage, the Privacy Commissioner,
Lord Bethell, Arcom, Aylo). One meeting (LCJC 53, 1 October 2026) is listed
with no transcript yet. No gaps; the retag reproduced every row.

**Limits:**

- The Senate's table prints no in-camera lock, so a meeting with no
  transcript is 'no_evidence' and re-checked every week, at no cost.
- A senator appointed since the last Senate vote read is not in
  `ca_senators` and stays NULL until they vote.
- Transcripts before 41-2 are not linked from the Studies table.

### Senate committees and reports before the current Parliament (15 December 2026)

The weekly reads 45-1 only. `jobs/ca-backfill.sh` now has two more parts:
`CA_FEDERAL_BACKFILL="senate-committees"` (SOCI, LCJC, RIDR, and SECD by title,
44-1 back to 41-2) and `"reports"` (both chambers, 44-1 back to 40-3), each on
its own clock (`CA_PART_SECONDS`). Before the 43rd Parliament a transcript opens
with "Issue 1 - Evidence - November 21, 2013" and not a bold EVIDENCE; both are
read. Three Senate sittings of 2011-13 (41-1 nos 16, 52, 142) and two of 2016
(42-1 nos 69, 86) were gaps because their THE SENATE heading is an `<h3>` or a
centred "The Senate"; `parse_sitting` reads them.

**Senate votes of 2010-15, the same day.** 71 of the 156 divisions read from the
Journals had no bill, because an amendment's vote names the bill only where the
item opened: `item_bill` reads it there. Two more divisions on Bill C-304 (26 June
2013) and one on C-36 (4 November 2014) now keep their positions. Each senator's
party comes from the dated senators' list in the Debates PDF of the month's
first sitting (`PartyLists`), never from today's affiliation.

### Committee reports, House and Senate, built 12 October 2026

`tools/ca_committee_reports.py`, a step of the Canada weekly after the Senate
committees. One row per report read, ours or not, in `ca_committee_reports`
(`src/ca_store.SCHEMA`, `db.TABLES`, `tools/coverage.py` ONCE_EVER).

- **House (key nine, joint committees on parl.ca):** the committee's Work
  page gives each report's number, title, study, date (presented, or
  concurred in) and link, and its government response with the date
  presented. A new report costs two more fetches: its table of contents and
  its LIST OF RECOMMENDATIONS, parsed into numbered recommendations (count
  and text kept). A one-page report (a bill reported back) is matched on its
  own text.
- **Senate (SOCI, LCJC, RIDR):** the reports partial gives substantive
  reports with their PDF and government response links (administrative
  reports are left out); the report page gives the date and the text.
- **Government responses** are linked in place on a later run, when the list
  shows one. The House prints the response's date; the Senate does not.
- **Matching:** the recommendations (House) or the report text (Senate), per
  passage, with the study and the report's title as the title passage.

**Smoke read (12 October 2026):** JUST, HESA, SOCI and RIDR, 45-1. 30
reports listed and read, no gaps: HESA's Women's Health report with 16
recommendations, 4 with a government response. On our ground: JUST report 3
and Senate RIDR's third report, both on Bill C-9 (hate propaganda and
access to places of worship). JUST's first report (mandatory minimums for
child sexual exploitation) matched no area: the taxonomy decides.

### In the edition

The "Committees: witnesses on our ground" section names Senate committees
("Senate LCJC") beside the House's, and ends with "Committee reports on our
ground": reports presented, or with a government response presented, this
week (else the last 30 days), with a link, the count of recommendations and
the response link. Never the text.

## Phase 3: the Canadian 5CA, built 26 September 2026

`tools/ca_5ca.py` writes one sheet per area and chamber to
`data/5ca/ca-5ca-<chamber>-<area>.csv`. The filenames are stable, so reruns
overwrite rather than pile up in git. It reads the store only. The meanings
come from `config/ca_stance.yaml`, the Canadian mirror of
`config/ni_stance.yaml`.

### The rule, and why nothing is placed yet

A person writes what a Yea on a division meant, and the tool applies it.
**Every one of the 30 entries was drafted by Claude**, so:

- 22 readings carry `draft: true`. Seven of these were `read_first` until
  their texts were pulled the same day (see "The seven texts" below).
- 8 are `placeable: false`: unanimous votes, procedural ones, and C-9's
  concurrence in the Senate's noose.

A draft places nobody, so every sheet today lists evidence and leaves every
column blank. That is the design. Confirming a reading means deleting its
`draft: true` line. A `read_first` entry needs its text read and its yea/nay
values written; deleting its draft flag alone confirms nothing, and the tool
treats it as unread.

**What can place a member once confirmed:**

- a recorded **vote** (weight 5);
- **sponsoring a private member's bill** (weight 3). Sponsors come from
  LEGISinfo's detail record: the bill *list* leaves every sponsor field
  blank, which I measured for all 187 bills of 45-1.

**What places a member below them, unsigned (22 October 2026):**

- a **speech or written-question reading** by the free session judge's stance
  pass (tools/ca_stance.py), by Germany's rule (tools/de_5ca.py), only where
  no confirmed vote or sponsorship reading places the member: a signed reading
  always wins. Such rows say [SPEECH READING] on the sheet and the profile.
  An automatic verdict places only where neither does. tools/ca_5ca.py's
  docstring has the rule.

**What never places anyone:**

- **speeches and questions not yet read**: activity, not direction;
- **petitions**: the House says presenting one doesn't imply endorsement;
- **paired votes and Senate abstentions**: no direction is recorded.

### What the C-9 readings rest on, checked against the bill texts

- **The repeal of s.319(3)(b) was added at committee.** That is the defence
  for good-faith opinions on religious subjects or texts. It is absent at
  first reading, present in "as amended by committee", and in the Royal
  Assent text.
- **The committee also struck "religion"** from the legitimate-purpose
  defence for displaying a hate symbol.
- **The Senate's only substantive change that became law was adding "a
  noose"** to the banned symbols. So every Senate attempt on the religious
  defence failed.
- **A for-greater-certainty clause remains**, protecting "educational,
  religious, political or scientific" statements made without wilfully
  promoting hatred.

**A Nay on C-9's third reading is drafted at +1, not +2.** It opposes the
whole bill, not the clause. The clause-specific votes, below, carry the
full-strength readings.

### The seven texts, pulled 26 September 2026

- **House texts** come from each division's own page
  (`ourcommons.ca/members/en/votes/<parl>/<sess>/<n>`). The page gives the
  motion text, the mover and the sitting number.
- **Senate texts** come from the Journals of the Senate, linked from the
  vote table.
- **The committee report's recommendations** come from its PDF.
- Each entry now carries `text:`, `moved_by:` and `source:`.

| Vote | What it actually was | Proposed (still draft) |
|---|---|---|
| House 640, 14 Feb 2024 | Bloc (Gaudreau) reasoned amendment: decline C-62 because it does not also allow advance requests | Yea −2; a Nay places nobody (the whole House outside the Bloc) |
| House 874, 31 Oct 2024 | Bloc (Thériault): concur in the joint committee report of Feb 2023, which recommends MAID for mature minors (rec. 16) and advance requests (rec. 21) | Yea −2, Nay +1 (the report also recommends palliative care) |
| House 92, 25 Mar 2026 | Conservative (Brock): send C-9 back to committee with the sole purpose of **restoring s.319(3)(b) and (3.1)(b)** | Yea +2, Nay −2: *the* clause-specific C-9 vote |
| House 167, 17 Jun 2026 | Conservative (Lawton): discharge the order and withdraw C-9 | Yea +1, Nay −1 |
| House 168, 17 Jun 2026 | Government: concur in the Senate's one amendment, which added "a noose" | Never places: not our ground |
| Senate 700344, 4 Jun 2026 | Martin/Batters: rewrite C-9's safe-harbour clause 11.1(1). It adds "in good faith" and deletes "if they do not wilfully promote hatred against an identifiable group", so good-faith religious and public-interest statements are protected outright | Yea +2, Nay −1 |
| Senate 699935, 3 Jun 2026 | Human Rights committee report. It creates a **new offence** of promoting hatred against Indigenous Peoples by "condoning, denying or downplaying" the residential school system; it also adds the noose and widens an exception at places of worship | Yea −1, Nay +1: the most sensitive reading in the file |

Three things the texts overturned:

- **The Martin amendment does not restore s.319(3)(b).** An earlier draft
  assumed it did. It rewrites the bill's own clarification clause into
  something close to the repealed defence, which is why the Nay is −1: a
  senator can object to the drafting without opposing religious expression.
- **The Senate made one amendment, not several.** Senator Bernard's noose
  motion, adopted on 4 June after the committee report carrying the same
  line was defeated the day before.
- **The committee report was not ours.** Its substance was a new
  "denialism" speech offence, and the Conservatives voted against it. Who
  voted how would have suggested the opposite reading.

**A crash, found here and fixed.** C-62's reasoned amendment scores only
the Yea side. A *confirmed* entry with one side blank raised a KeyError, and
it would have done so the moment Christopher confirmed it. The tool now
renders that side as "carries no value", and a test covers it.

**Preview with every reading confirmed as drafted:**

| Sheet | ++ | + | 0 | - | -- | Check |
|---|---|---|---|---|---|---|
| Commons, freedom of religion | 121 | 19 | 4 | 5 | 188 | ++ 121 against 123 on House 92 (two of the 123 have left, including the mover) |
| Commons, free speech | 122 | 19 | 3 | 5 | 188 | 13 capped for missing House 92 |
| Commons, assisted dying | 94 | 3 | 124 | 0 | 116 | ++ 94 against 150 on C-314 |
| Senate, freedom of religion | 21 | 11 | 17 | 9 | 37 | ++ 21 against 21 who backed Martin |

### Three rules carried over from Westminster, each with a test

- **The absence cap.** A member at ++ is capped at + if they missed the
  area's latest *decisive* signed division, having voted elsewhere in that
  session. "Decisive" means our side scores +2. The first version counted
  C-62, whose Nay scores −2 but whose Yea is only +1. It capped 14 C-314 Yea
  voters, Chris Warkentin among them, for missing a delay vote.
- **The lobby check.** Sitting ++ against the size of our lobby on that
  division. It applies only when our side scores +2. The first preview
  raised a false alarm on C-9's third reading, where our side scores +1 and
  ++ rests on older votes.
- **Everyone who voted is listed; the totals count sitting members only.**
  - Former members are labelled, and not counted.
  - `ca_members.sitting` comes from the House's *current* roster. The
    parliament roster (`?parliament=45`) returned 349 for a 343-seat House,
    because it keeps members who have left.
  - Cathay Wagantall, C-311's sponsor, spoke on 17 June 2026 and is not on
    today's roster. Her seat, Yorkton—Melville, has no member at all.

### Preview: what confirming every draft as written would produce

Scratch data, not the store; `--stance` points at a copy with the drafts
removed.

| Sheet (Commons) | ++ | + | 0 | - | -- | Check |
|---|---|---|---|---|---|---|
| Abortion (C-311 only) | 88 | 0 | 134 | 0 | 115 | ++ 88 against a lobby of 113 |
| Assisted dying | 104 | 8 | 125 | 0 | 100 | ++ 104 against a lobby of 150 on C-314 |
| Parental rights / education | 124 | 0 | 134 | 79 | 0 | ++ 124 against a lobby of 189 on S-210 |
| Freedom of religion (C-9 only) | 0 | 143 | 10 | 0 | 184 | C-9 scores our side +1 |

The Senate sheets on free speech and religion come out 0 / 13 / 37 / 0 / 45:
the 13 who voted against C-9 at third reading, and the 45 who voted for it.

### Also fixed on the way: the Canadian tables were never declared

Since phase 1, `tests/test_db.py` had been failing its check that every table
written is declared. The Canadian tables lived in `src/ca_store.py`, outside
the shared schema, and so outside `db.TABLES`. That check runs inside the
**Deploy tracker** workflow. It had not been dispatched since, so nothing was
blocked, but the next deploy would have been.

- `db.init_db` now calls `ca_store.ensure_schema`, and the eleven tables are
  in `db.TABLES`.
- `tools/coverage.py` exempts the five Canadian tables that have a sighting
  column, with the reason that nothing schedules them. They must move into
  FEEDS the day a Canadian weekly runs.
- The full suite passes: 2,273 tests.

### What Christopher decides

1. **Confirm or correct the 16 drafts.** The C-9 lines, and the −1 on an
   S-210 Nay (privacy, not hostility), are the ones most worth a second
   look.
2. **Check the seven readings made from texts pulled on 26 September**,
   especially the Senate committee report. Is CitizenGO's line against a
   residential-school "denialism" offence settled?
3. **Decide whether C-16 (the Protecting Victims Act) is ours at all.** Its
   eight divisions are evidence only until then.
4. **Say whether the sheets go anywhere.** They are written locally and
   posted nowhere, like every other 5CA.

## Supreme Court of Canada, built 2 October 2026

`tools/ca_courts.py`, from section (5) of the federal-sources scope. Not
scheduled yet: it joins `ca-weekly.yml` after `ca_hansard` in its own try,
and `ca_judgments` needs a `tools/coverage.py` FEEDS line the same day
(`tests/test_coverage.py` fails until it has one, by design).

- **Sources.** Lexum's JSON feeds for judgments and for leave to appeal (100
  items each), and the year index (`<YYYY>/nav_date.do`, 25 a page) for
  `--backfill --since 2010`. The judgments feed re-lists *updated* old
  documents (Ford v. Quebec, 1988, beside 2026 SCC 31), so each Lexum id is
  read once and only re-seen after that.
- **What is matched.** The headnote, from "Indexed as" to "Cases Cited", with
  the subjects and the case name as title passages. Never the full text, which
  drags in every precedent it cites (Carter picks up abortion that way), and
  never the style of cause, whose intervener names are not what the Court
  decided. Titles alone match nothing. Carter is area 2, Bedford 7 and 12,
  Trinity Western 7 and 8 (and 2, via "coercion": the judge's to separate).
- **Interveners** are stored as a JSON list (`NULL` = could not be read,
  `[]` = none): Carter has 26, Trinity Western 24. This is the ally and
  opponent map per case.
- **Leave.** Every leave decision is stored by docket. A *granted* one is
  classified on the Registrar's case summary from the docket page on
  scc-csc.ca, which is the early warning; a dismissed one carries no summary.
- **The judge.** `tools/ca_triage.py` now scores `ca_judgments` on our ground
  under its own frame (a judgment, judged on its holding). Not run yet.
- **Context only.** A judgment never places anyone and never enters a 5CA
  sheet; a stance file may cite one in a reading's `why`.
- **Norma.** Lexum's platform served a CAPTCHA (403) after about 200 pages at
  one a second, on both the SCC and Federal Court instances. The JSON feeds
  kept answering 200; every HTML page (items, year index) was still 403 more
  than five hours later. It is never answered: the run stops with one gap and
  carries on next time. Whether the block lifts by itself, and after how long,
  is not yet known: until it does, the collector cannot read a page. The
  collector paces at one request per 3 s and caps a run at 60 pages
  (`--limit`), so the first run and the backfill (about 1,000 pages) drain
  over several dispatches.
- **Federal Court** (`--federal-court`): three in four items are immigration
  (area 11, hidden) and are skipped unread; the rest are matched on their
  reasons with the two-passage rule. Low yield, off by default.
- **Not covered: provincial courts.** CanLII is the only uniform route and
  answers 401 without a key (free for non-commercial use, on request). The
  Saskatchewan pronoun case and Alberta's gender laws sit there. Applying is
  Christopher's call.

## The weekly schedule, 26 September 2026

`.github/workflows/ca-weekly.yml` ("Canada weekly") runs Tuesday at 10:00
UTC, with a retry at 12:00. The retry is gated off if the first run
succeeded.

**Why Tuesday.** Fifteen workflows share the `parl-monitor-state`
concurrency group, and GitHub keeps only one run waiting per group, so a
second arrival cancels the one queued. Tuesday between the 07:00 day sweep
and the 18:00 division watch is the widest clear window, even with the 3–5
hours of cron drift this repo has measured. It also comes after the whole
sitting week and after both Gazette parts.

**What it runs, in order:**

1. `ca_rollcalls` (divisions, positions on our ground, bills, sponsors);
2. `ca_senate`;
3. `ca_hansard`;
4. `ca_petitions --limit 300`;
5. `ca_gazette`.

Each collector runs whatever the one before did. A gap still fails the job,
so the alert fires, but a Gazette 503 does not cost the week's Hansard.

**No Slack, no posting.** It collects into the store and publishes the
store. Since 27 September 2026 it makes ONE kind of API call: the petitions
judge (`tools/ca_triage.py`), a 0-3 score and a why-line for each petition
on our ground, newest first, on a 20-minute clock, recorded in `api_spend`
as `ca-triage`. Migration-only petitions are not judged.

**The empty-store problem, and the seeds.** On a store that has read nothing,
Hansard and the presented-petitions walk would start at sitting 1 and
451-00001. A capped weekly would then spend months in 2025 and never reach
the present. So an empty store starts at a measured seed: sitting 138
(`SEED_SITTING`) and petition 451-01190 (`PRESENTED_SEED`).

**Everything before the seeds is the backfill.** It runs only when the
workflow is dispatched by hand with `backfill: true`, and it is announced
first, under the Bundestag rule. It covers:

- 45-1 sittings 1–137, about 40 MB;
- presented petitions 451-00001 to 01189, about 140 MB;
- the 44th Parliament's divisions and bills;
- the Gazette since 26 May 2025.

**The backfill reads what is missing, not a range.** Both `--backfill` modes
work from what is missing below the highest item held. A run cut short by its
budget therefore resumes at the hole when dispatched again. Walking forward
from 1 would, the second time, start at the frontier and never see the gap.

**Watching:**

- `tools/coverage.py` carries a "Canada weekly" heartbeat.
- **Cadence-checked:** divisions, bills and members, which are re-stamped
  every run even in recess, and petitions, with a week's extra grace.
- **Clobber check:** divisions, bills and members only.
- **Write-once:** senators, sittings and Gazette issues.
- "Canada weekly" is on the failure alert.
- The dormant exemption added in phase 3 is gone.

**First run.** The first run creates nothing new in the store's schema;
`init_db` has created the eleven Canadian tables since phase 3. It fills
them from the seeds forward.

## The Canada federal edition, built 9 October 2026

Christopher asked for a Canada federal edition on 9 October 2026. It is
`tools/ca_monitor.py`, modelled on the US and Irish editions, and it goes to
him alone as a DM (U05LJP0BT61); nothing posts to a channel.

    python3 tools/ca_monitor.py --edition --dm     # editions/ca-monitor-<date>.md + DM
    python3 tools/ca_monitor.py --print --date 2026-10-09 --db /tmp/scratch.db

**Where it runs.** Both callers of the Canada weekly, after every collector
and the judge and before the store is published: `jobs/ca-weekly.sh` on the
Mac Mini (`# mini_run: commit editions`) and the workflow's backup run
(`git add data/ editions/`). It speaks once a day, as the US weekly does: if
today's edition is already committed, it is rewritten and the DM is not
sent again. `tests/test_ca_monitor.py` holds the wiring.

**Sections**, each from what the weekly already collects:

1. **Top lines**: the week's divisions on our ground, bills that moved, new
   bills, the most-presented petition text, judgments, and any division of
   the week that has no signed 5CA reading.
2. **Dates that matter**: 17 March 2027 (MAID for mental illness alone), the
   fixed election date of 15 October 2029 (Canada Elections Act s.56.1;
   earlier on a dissolution), open Gazette Part I comment periods, and the
   last House and Senate sittings read. The sitting calendar is not
   collected. The prorogation rule is stated: a bill of an earlier session
   without Royal Assent is treated as fallen whatever its status says.
3. **Divisions** (House and Senate): the chamber's own result, the tally,
   the party split by caucus at the vote, and whether the areas came from
   the division's **own text** or only its **bill** (re-read from the
   subject alone). Repeats on one bill with one result fold into one line.
   A quiet week falls back to the last 30 days, then to the latest held.
4. **Bills**: moved this week (a stage completed, Royal Assent, or a
   division on the bill), new, live, Royal Assent this session, fallen
   (defeated, or of an earlier session; that list shows for 60 days after a
   new session opens).
5. **Debate on our ground** (House Hansard and the Senate floor): one line
   per debate and day, the speakers and a link to the day's record, never
   the text.
6. **Committees**: witnesses on our ground (`ca_testimony`), one line per
   meeting with the witnesses, their organisations and the evidence link.
7. **Petitions**: one line per distinct text (a drive presented by many
   members is one line), the judge's why-line as the takeaway, and the link.
8. **Canada Gazette**: items on our ground on a tier-1 term, and comment
   periods still open.
9. **Supreme Court**: judgments on our ground with the judge's score, and
   leave granted in the last 90 days.
10. **5CA status**: counts of signed, draft, unread and never-placeable
    readings in `config/ca_stance.yaml`, the drafts listed, divisions on our
    ground with no reading at all, and private members' bills with no
    sponsorship reading. It never states a direction, signed or not.
11. **Coverage**: what is held, what is read with a lag, what is not
    collected, and what is unscored.

**Scores.** `tools/ca_triage.py` scores petitions and Supreme Court
judgments. Those are shown at 2 or more, or unscored on a tier-1 term only;
the rest are counted as held back. Divisions, bills, speeches, testimony and
the Gazette are unscored and say so. With no judge run at all the edition
still renders whole.

**A collector fix it needed.** The LEGISinfo list's
`LatestBillEventDateTime` is the placeholder `0001-01-01T00:00:00` for every
bill, and `IsGovernmentBill` is False for every bill, C-9 included (measured
on all 191 bills of 45-1, 9 October 2026). So `ca_bills.latest_event_at`
never said when a bill moved. `tools/ca_rollcalls.py` now stores
`bill_type` (the document type, which also sets `is_government`),
`introduced_at` (first reading in the originating chamber), `last_stage` and
`last_stage_at` from the list's real stage dates, with no extra call. The
next weekly fills them for the whole session.

**The first render** (9 October 2026, from a scratch copy of the store with
the 45-1 bill list re-read): one House division on our ground, C-218's
second reading on 7 October, negatived 141-187 (Lib 2-166, CPC 133-0, BQ
0-21, NDP 5-0, GP 1-0), which has no 5CA reading yet; 9 live bills; 16
speeches in 6 debates; 17 petitions in 8 texts, 7 shown (six C-218 MAID
texts and e-7005); 2 Gazette items; one leave granted (Alberta v. Wirring).

## The free judge and the stance pass for federal items, 22 October 2026 (branch `ca-judge-stance`)

UK parity for 'judge' and 'stance'. Until now the federal edition scored
only petitions and Supreme Court judgments (`tools/ca_triage.py`), and the
5CA read votes alone.

- **Judge.** `src/editions/ca.judge_items` hands the Sunday free session
  judge (`tools/edition_judge.py`, `jobs/editions-session-judge.sh`) the
  divisions, bills, debates (one item per debate and day, the edition's own
  line) and written questions of the edition's window. They share the job's
  cap (SESSION_JUDGE_MAX, 100) in its fair order. Measured on store
  6abe55149797: 8, 0, 14, 8 and 2 items in the Sundays 27 September to 25
  October 2026, about 8 a week. `tools/ca_monitor.py` shows "Judge n/3: why"
  under each; a debate or question scored 0 is held back and counted; a
  division or bill never is. The Sunday job rewrites the latest Canada
  edition when it scored any (`edition_judge.py --scored-today ca`).
- **Stance.** `tools/ca_stance.py` reads members' and senators' speeches
  (floor and committee, attributed) and written questions on our ground onto
  the -2..+2 gradient, with Westminster's frame adapted for Canada, through
  the same session judge (`uk_stance_judge.STANCE_PROMPT`), stored in the
  `stance` table as 'ca-speech:<id>' and 'ca-question:<id>'. It runs after
  the why-lines on what they leave of COUNTRY_WHYLINES_MAX, at most
  CA_STANCE_MAX (40) a week, newest first: a sitting week brings about 30
  (27 speeches in each of the weeks of 14 September and 5 October). The
  24,780 older speeches are not reached this way. The 5CA sheets show each
  reading on the speech or question line and still place nobody: whether a
  speech reading may place a Canadian member, as Germany's does, is
  Christopher's decision.

## Same-day debate feed, 22 October 2026 (branch `ca-live`)

Canada's debate-today feed reads the **Senate**: `src/ca_live.py`, through
`src/country_live.py` and the 16:45 task's `tools/country_debate_today.py
--all --write`. The Senate's unrevised Journals are out the same evening in
Ottawa (21 October's, for a sitting that rose at 15:25, were linked by 20:06),
and its Debates once published replace them. Nothing of the House qualifies:
the same-day "blues" are not public, ParlVu disallows every robot, and since
21 October 2026 www.ourcommons.ca and www.parl.ca answer 403 (Azure
Application Gateway) to the laptop and the Mini alike, robots.txt included.
That 403 also stops the weekly's House readers (divisions, Hansard, written
questions, petitions, committees, LEGISinfo) until it lifts; the daily vote
reader logged it first at 21:51 London time on 21 October. Because the 16:45
read is at 11:45 in Ottawa, before the Senate sits, Canada is read for the
previous weekday. docs/debate-pack-social.md has the measurements.

## openparliament.ca as the House's fallback, 22 October 2026 (branch `ca-openparl`)

Chris approved (22 October 2026) reading openparliament.ca as a FALLBACK for
House of Commons data while the House's hosts refuse us. `tools/ca_openparliament.py`
reads its JSON API (https://openparliament.ca/api/) into the tables the
House's own collectors write, so the 5CA, the judge and the vote pages work
unchanged:

| Part | Endpoint | Into | Mapping |
|---|---|---|---|
| Roster | `/politicians/` (current MPs, `limit=500`); `/politicians/<slug>/` only for an MP who does not match | `ca_members`, `ca_openparl_politicians` | matched to a stored member by name AND riding, else a unique name (a riding alone never: a by-election winner sits in a departed member's riding); an unmatched MP is keyed by `other_info.parl_mp_id`, the House's own PersonId, else `openparliament:<slug>`. Stored sitting members not listed are marked departed (`sitting=0`), only when the list holds at least 300 MPs |
| Divisions | `/votes/?session=45-1&number__gt=<last stored>` | `ca_divisions` | `number`, `date`, `description.en` (subject), `yea_total`/`nay_total`/`paired_total`, bill from `bill_url`; `result` Passed/Failed/Tie relabelled back to the House's own Agreed To/Negatived/Tie (one to one, never from the tallies); no document type |
| Ballots | `/votes/ballots/?vote=/votes/45-1/<n>/`, on our ground only (as `tools/ca_rollcalls.py`) | `ca_votes` | Yes/No/Paired to Yea/Nay/Paired ("Didn't vote" is not a participant); party = the caucus of the membership the ballot was cast in (`politician_membership_url`, from the politician's detail record when we hold it), else the current party |
| Speeches | `/debates/?session=45-1&date__gt=<last sitting read>`, `/speeches/?document=/debates/Y/M/D/` | `ca_sittings`, `ca_speeches` via `tools/ca_hansard.store_sitting` | sitting number = `number`; `source_id` is the House's Intervention id, so the speech row is the one the House's XML would write; `h1` rubric, `h2 — h3` subject, `attribution.en` label (the House's own), `content.en` text, `time` HH:MM; the person from `politician_url` |

Every row it writes carries `source='openparliament'` (new column on
`ca_divisions`, `ca_members`, `ca_sittings`, `ca_speeches`; NULL is the
House's own), and the edition (`tools/ca_monitor.py`) and the shared edition
adapter (`src/editions/ca.py`) credit "openparliament.ca (republishing House
of Commons data)" on such a division or debate.

**When it runs.** `jobs/ca-weekly.sh` (and the workflow's backup) runs it after
`tools/ca_hansard.py` with `--if-refused`: each part reads only if the House
refused its own collector TODAY, a House host closed in the job's breaker
file (`PM_HOST_BREAKER`) or a 401/403/429 gap from `ca-rollcalls` (divisions)
or `ca-hansard` (speeches; either for the roster). It never asks the House.
When the House answers again, the official collectors resume after the last
division and sitting stored, whichever source wrote them.

**Its terms.** The shared HttpClient and its User-Agent as they are (the
project's contact address, Chris, 22 October 2026); `?version=v1` on every
request; one request at a time, a second apart on the API host; a 429 is a
refusal to the breaker; never `/search`.

**A DOCUMENTED API, BY CHRIS'S DECISION.** `api.openparliament.ca/robots.txt`
is `User-agent: * / Disallow: /` (read 22 October 2026; the main site's
`openparliament.ca/robots.txt` disallows only `/search`), but the API's page
invites programs on the terms above. Offered a written permission request or
a documented-API listing, Chris chose the listing (22 October 2026: "Treat it
as a documented API"): the API host is in `src/robots_guard.DOCUMENTED_APIS`
and fetched without a robots.txt read. openparliament.ca has NOT been contacted, and the API's
low-traffic mailing list for breaking changes has NOT been joined, pending
Chris's OK. The site also offers a full database download for bulk use, an
alternative route not taken here. The fixtures
(`tests/fixtures/ca_openparliament/`) are the API's shapes built from its
published source code, not captured responses.

### More of the House from openparliament.ca, 22 October 2026 (branch `ca-openparl-more`)

Chris approved (22 October 2026) extending the fallback to what else the
House's block took away. Same tool (`tools/ca_openparliament.py`, parts 4 to
7), same terms, same `--if-refused` trigger, each part only when its own
House source refused us that day:

| Part | Trigger (refused today) | Endpoint | Into | Mapping |
|---|---|---|---|---|
| Bills | `www.parl.ca` (LEGISinfo) in a `ca-rollcalls` gap or the breaker file; ourcommons.ca alone does not | `/bills/?session=45-1` (one request, 194 bills on 22 October); `/bills/45-1/<number>/` for every bill on our ground and every bill new to us | `ca_bills` | a new bill: `name.en` long title, `short_title.en`, `introduced` (introduced_at), `legisinfo_id`, classified on both titles; status: `status_code` mapped to LEGISinfo's own words where the pair was seen beside a stored LEGISinfo row (RoyalAssentGiven, HouseAt2ndReading, SenateAt2ndReading, SenateInCommittee, OutsideOrderPrecedence, BillDefeated; `STATUSES`), else `status.en` verbatim; type from `home_chamber` + `private_member_bill` (a Senate non-government bill gets none: public or private is not said); sponsor from `sponsor_politician_url`, the MP's House PersonId through `ca_openparl_politicians`, never a name; `vote_urls` give a stored division with no bill its bill. LEGISinfo's short title, type and dates are never overwritten. C-1 and S-1 (pro forma) are skipped |
| Written questions | rides on the speeches part (no extra request) | the sitting's `/speeches/` already read | `ca_questions`, `pq_answers` | h2 "Questions on the Order Paper" / "Questions Passed as Orders for Returns", h3 "Question No.NNNN—": first statement = the asker (`attribution`, politician link to PersonId) and the question text; later statements = the answerer (`attribution`) and the answer; "(Return tabled)" = a return. Kept when on our ground (classified on the question's own words as `tools/ca_chamber.py` does), key `<parl>-<sess>/q-<n>` (the House's), dated the sitting, `source='openparliament'`; pq_answers `reader_version='openparliament-1'`. The Parliamentary Secretary's lists ("answered today: Nos. …", "Questions Nos. … could be made orders for returns") mark a STORED question of ours answered that day, nothing else; a row the House's own pages wrote keeps its words, date and NULL source |
| MP contacts | an ourcommons.ca refusal (`ca-rollcalls` or `ca-hansard`) | `/politicians/<slug>/` | `mi_contacts`, source `ca-openparliament-contacts`; `mi_runs` | `email`, `voice` (phone), the ourcommons.ca page from `links` (web); sitting MPs only, one a second, each at most every 7 days (`ca_openparl_politicians.contacts_read_at`); a member with none keeps no row. Constituency offices, social accounts and the photo are not read (photos: licence question with Chris). Never credited to openparliament.ca (Chris, 22 October 2026) |
| House committees | an ourcommons.ca refusal | `/committees/?limit=100` (31 committees), `/committees/<slug>/` once for its acronyms (monthly at most), `/committees/meetings/?date__gte=<14 days back>` (65 meetings on 22 October, 27 ahead) | `ca_openparl_committees`, `ca_openparl_meetings` | meeting key `<session>-<ACR>-<n>` as the House keys it; `in_camera`, `has_evidence` as listed. The week ahead (`src/agendas/ca.fill_from_store`) adds the meetings ahead, read this week, when the House's own notices refuse us: "Meeting <n>", House committee: <name>, in camera as listed, linked to the House's notice. The API gives no study titles, so such a point is never on our ground by its own words; the Coverage line credits openparliament.ca |

**What the written questions give, measured (22 October 2026).** The House's
Hansard XML history in the store holds NO written questions: `ca_speeches`
keeps only Interventions on our ground, and the House prints written answers
outside Interventions, so none was ever stored (one query over 10,077 House
floor speeches, 2010 to 2026: no subject "Questions on the Order Paper" or
"Questions Passed as Orders for Returns"). There is nothing to backfill
offline. In the 45th Parliament the Hansard prints no questions or answers
("For text of questions and responses, see Written Questions website"):
the sittings of 9, 20 and 21 October 2026 on openparliament.ca hold only "I
would ask that all questions be allowed to stand", so in 45-1 the reader can
at most mark stored questions answered from the Parliamentary Secretary's
lists. Older Hansard is rich: the 18 September 2023 sitting's first 500
statements held 129 questions printed with their answers or returns, 18 on
our ground (two on MAID statistics). Backfilling 44-1 and earlier would cost
about one request per sitting and is NOT done; a decision for Chris. (Chris
decided the same day: backfill it; see "Written-question backfill" below.)

**Not built.** Bill stages and their dates (the API gives none, so "moved
this week" still comes from LEGISinfo's stage dates); Royal Assent's date
(only `law: true`); committee evidence (openparliament.ca had evidence for 5
of the 65 meetings since 8 October; `/speeches/?document=<meeting>` could
feed `tools/ca_committees.store_meeting`); MP photos, associations and the
Projected Order of Business (out of scope).

**Live requests while building:** 58, paced a second apart through the
shared client, to confirm the shapes: the bill list and 18 bill records,
the committee list (twice) and 27 committee records, the meeting list
(three filters) and one meeting record, one politician, five sittings'
speeches. The fixtures follow those shapes with invented names and words.

### Written-question backfill, contacts credit, committee subjects, 22 October 2026 (branch `ca-openparl-3`)

Chris's decisions of 22 October 2026:

**A. Written questions and answers from earlier Parliaments.**
`tools/ca_openparliament.py --backfill-questions --since 2010-01-01 --minutes 300`
(part 8; the Mini job `jobs/ca-questions-backfill.sh`, by hand, no plist,
rerun until it says every sitting is done; exit 3 on gaps; publishes the
store at the end). It lists each session before 45-1 from 44-1 back to 40-3
(`/debates/?session=&date__gte=`, one request a session) and, newest sitting
first, reads each sitting's statements (`/speeches/?document=`, 500 a page).
The API has no heading filter for speeches (its filters are `document`,
`procedural`, `politician`, `time`, `mentioned_*`, `bill_debated`: checked
in openparliament's `parliament/hansards/views.py`), so the reader pages in
the Hansard's order and stops at the end of the rubric (Routine Proceedings)
that holds "Questions on the Order Paper" and "Questions Passed as Orders for
Returns"; a sitting with none is read to its end. Storage is the weekly's
(`store_written`): `ca_questions` source `openparliament`, `pq_answers`
reader_version `openparliament-1`, on our ground only; a question the
House's own pages stored, whose answer the House's reader holds, keeps that
answer (only 45-1 has House rows today, 12 of them). Each finished sitting is
a row of `ca_openparl_qbackfill` (sitting_date, session, url, done_at, found,
ours, pages); `ca_openparl_qsessions` says how many sittings a session
listed, so a finished session is never listed again. The clock is checked
between sittings.

Measured on a scratch copy of the store (66 live requests: 44-1's list and
the 61 newest sittings, 65 pages, in 91 seconds): 1.07 pages a sitting,
about 1.4 s a request, 563 questions printed, 44 on our ground. Our store's
House Hansard holds 1,654 sittings from 40-3 to 44-1, so the whole backfill
is about 1,780 requests (7 lists and some 1,770 pages of up to 1.5 MB), about
45 minutes at that pace and well inside one 300-minute run; budget two runs
in case older sittings run longer.

**B. MP contact details are never credited to openparliament.ca.** They are
freely available official information. The `mi_runs` note no longer names
openparliament.ca; no page or DM shows a source for contacts
(`src/member_cards.contacts` never did). The source key
`ca-openparliament-contacts` stays as internal provenance.

**C. Committee meetings' subjects: none to be had.** openparliament's model
links a meeting to its studies (`CommitteeMeeting.activities` ->
`CommitteeActivity.name_en`), but the API never serialises them:
`CommitteeMeeting.to_api_dict` gives date, number, in camera, evidence,
times, the House's notice/minutes links and session; `Committee.to_api_dict`
gives names, acronyms by session and subcommittees; the activity pages
(`/committees/activities/<id>/`) are HTML views of the main site, which we
never request. Read live on 22 October: the 27 meetings ahead and one meeting
record carry no subject. So none of the 27 got a title and none is on our
ground; nothing is guessed (never the committee's name). The week ahead
keeps "Meeting <n>" until the House's notices answer again.

## Four more alternatives to the refused House hosts, 22 October 2026 (branch `ca-alt-sources`)

Chris approved (22 October 2026, "Build all 4") four more sources for what the
House of Commons' block (www.ourcommons.ca, www.noscommunes.ca, www.parl.ca,
since 21 October) took away. None of them asks those hosts, and none works
round a refusal.

| # | Source | Tool | Into | Status |
|---|---|---|---|---|
| 1 | Library of Parliament, ParlInfo (lop.parl.ca) | `tools/ca_parlinfo.py` (ca-weekly, before member intel and service) | `ca_parlinfo_ids` (each MP's ParlInfo person ID, from Wikidata P6616) | **Blocked by a bot check.** robots.txt answers 200 and allows `/sites/ParlInfo/default/en_CA/People/Profile?*`, but the profile page and the web API behind it (`/ParlinfoWebAPI/Person/GetPersonWebProfile/<id>`) answer 403 with Cloudflare's "Just a moment..." challenge (`cf-mitigated: challenge`), as on 21 October. One profile request a run (3 s pace), recorded as a gap; nothing parsed, no parser built (its shape has never been seen). The day it answers, the page is archived and the gap says to build the parser from it, into `ms_periods` / `mi_groups` with source `parlinfo` and the credit "Library of Parliament, ParlInfo". The ParlInfo sitting calendar is on the same host: not read |
| 2 | openparliament.ca's main site, House committee meeting pages | `tools/ca_openparliament.py` part 9 (`studies`) | `ca_openparl_meeting_studies`, `ca_openparl_meetings.studies_read_at`, `.time` | Built. robots.txt read at run time (disallows only `/search`). Each meeting ahead (14 days) has a page (`/committees/<committee>/<session>/<n>/`) whose "On the agenda" names its studies, linked to `/committees/activities/<id>/`, and "scheduled for 3:30 p.m."; read once a day at most, 2 s apart, 40 a run. The committee pages' "Recent studies" are not needed (the meeting page names its own). The week ahead titles each meeting with its studies and classifies them; a bill named in a study is a ref |
| 3 | The Thursday "Business of the House" (the Hansard, via openparliament.ca's API) | `tools/ca_openparliament.py` part 10 (`business`), `src/agendas/ca.py` (`business_points`) | `ca_house_business`, `ca_house_business_read` | Built. The speeches part already reads every statement of a sitting (it stores only those on our ground in `ca_speeches`), so the h2 "Business of the House" exchange is stored from there with no extra request; part 10 reads `/speeches/?document=` once for a Thursday of the last fortnight read before. The Government House Leader's answer (attribution "Leader of the Government in the House", or the parliamentary secretary's) is parsed while the Projected Order of Business refuses us: each bill named for a day ("tomorrow", "Monday", "Thursday, October 22"), for "next week" or for when the House returns (the Monday after, a week later after a constituency week; the point says the day was not given), each allotted day with its date, each Ways and Means motion; "has now passed" is not business ahead; a bill linked to an earlier Parliament is left out. While the sitting calendar refuses us, the sitting days are the days the statement names and the sittings held (`ca_sittings`, from `/debates/`) |
| 4 | Wikimedia Commons photos via Wikidata | `src/member_photos.py` (the House of Commons route), `src/ca_wikidata.py`; the weekly member-photos job | `data/member-photos/ca.json` (manifest), `data/raw/member-photos/ca/` | Built. Wikidata has no property for the House's PersonId (checked 22 October), so the MPs are the items with P39 Q15964890 (member of the House of Commons of Canada) qualified P2937 Q134270611 (45th Canadian Parliament) and no end time, matched by riding and name (or the same surname in the same riding; a unique name otherwise; never a riding alone). Each P18 file's licence, author and 240 px thumbnail from the Commons API's imageinfo/extmetadata (50 files a request, `maxlag=5`); only CC0, public domain, CC BY and CC BY-SA (any version), no restriction other than personality rights, an author where attribution is required. Each photo carries its own credit ("<author>, <licence>, via Wikimedia Commons"): on the card (`phc`), in the pack (`photo_credits`) and on photo-credits.html with the licence and file links. A file that loses its free licence loses the photo at the next run. Never openparliament.ca's or the House's portraits |

**Measured on a copy of the store (22 October 2026, sha e322f1a06547, the
Mini's latest publish; nothing published).**

* ParlInfo: Wikidata lists 342 open 45th-Parliament statements; 331 matched to
  a sitting MP, 329 of them with a ParlInfo id (`ca_parlinfo_ids`). The one
  profile asked answered Cloudflare's challenge (403): **0 MPs with ParlInfo
  service history or associations**.
* Committees: 35 House committee meetings ahead to 5 November; 24 meeting
  pages read in the dry run (capped to keep within the 30 requests allowed
  for building; the weekly reads up to 40), all 24 titled (32 study titles).
  **0 of the 24 titled meetings is on our ground** this fortnight (the bills
  studied, C-223, C-226, C-236, C-266, C-267 and C-37, carry no area of ours;
  the rest are trade, defence, AI, fisheries and committee business).
* Business of the House: the latest Thursday sitting read is 8 October (the
  House rose for Thanksgiving week; the 22 October statement is not yet
  published). Its answer gives **5 points**: Bill C-37 second reading on 9
  October, Bills C-40, C-38 and C-34 for when the House returns (19 October),
  and an allotted day on 22 October; C-34 (the safe social media act) is on our
  ground (watched). As of 22 October none is ahead (the statement is 14 days
  old, past the 10-day freshness), so the week ahead says so.
* Photos: of 331 matched MPs, 194 name a Commons image and **192 are freely
  licensed: 192 MPs gain a photo** over the next member-photos runs (400 a
  country a run). Two thumbnails were fetched in the dry run.

**Live requests while building:** lop.parl.ca 6 (robots.txt, two profile
reads, the web API, a headers check, robots.txt in the dry run); openparliament.ca's main
site 29 (robots.txt twice, the health committee page, 26 meeting pages); its
API 8; Wikidata and Commons 21 (7 SPARQL, Commons robots.txt, 9 imageinfo
batches, upload/thumb robots.txt and 2 thumbnails). All through the shared
client, paced.

**Open questions for Chris.** (a) The Commons API sits under
`commons.wikimedia.org/w/`, which its robots.txt disallows to crawlers; it is
listed as a documented API on his instruction to read extmetadata (only that
path). (b) ParlInfo: ask the Library of Parliament for access (the challenge
is not ours to pass), or accept Wikidata's P39 terms as a service-history
source instead (not built). (c) The 5CA page shows the Commons photos without
a per-photo line; the sidebar's "Photo credits" page carries every credit.

## Ministers and departments page, 28 October 2026 (branch `ca-ministers`)

`/ca/ministers.html`, the UK's Ministers page (src/ministers_page.py) for the
federal edition, linked in the sidebar's Parliament & Government group
between Statements & publications and Courts & judgments, as in the UK.
The UK page's shell is split out as `ministers_page.page_html` (the UK page
is byte for byte unchanged, checked against the 27 October store).

**Collector** `tools/pull_ca_ministers.py` (logic in `src/ca_ministers.py`),
a step of the Canada weekly (`jobs/ca-weekly.sh` and its workflow, after the
Gazette). Six requests a run, robots.txt asked at run time, the project's
User-Agent, at least 2 s apart per host:

| Source | What | Table |
|---|---|---|
| www.ourcommons.ca/members/en/ministry/xml | the Ministry (38: Cabinet and Secretaries of State), PersonId, precedence, title, province, the House's From/To dates | `ca_gov_posts` kind `ministry` |
| www.ourcommons.ca/Members/en/parliamentary-secretaries/xml | 39 parliamentary secretaries, PersonId, title, riding, caucus; no dates | `ca_gov_posts` kind `parliamentary_secretary` |
| www.pm.gc.ca/en/cabinet, /en/secretaries-state, /en/parliamentary-secretaries | fuller titles, who sits in Cabinet (Crown copyright, non-commercial reproduction); matched to PersonIds by name | `ca_gov_pm_roles` |
| www.conservative.ca/team/shadow-cabinet/ | the Official Opposition's shadow cabinet (86 entries), approved by Chris on 28 October 2026; the riding is read from the page's commented-out markup, its doubly encoded UTF-8 undone | `ca_shadow_posts` |

The Ministry XML is `/members/en/ministry/xml` (the link on the Ministries
page), not `/ministries/xml`, which redirects to a 404 page.

**Rules.** A refused, challenged or unparseable list is a `[gap]` (feed
`ca-ministers`) that keeps its stored rows and marks nobody gone; exit 3.
A list shorter than half of what was last listed marks nobody gone either.
Shadow cabinet entries are matched to `ca_members` with
`src/ca_wikidata.match` (riding and name, unique or nothing); an unmatched
entry is a gap and is not stored. Dates: the Ministry's are the House's;
parliamentary secretaries and the shadow cabinet have none, so their changes
are the weekly read's first_seen / gone_seen (the first read is the
baseline, not a change). Data health watches the three tables (7 days plus
a week's grace).

**The page.** Tabs: Cabinet (precedence order; the PMO's fuller title with
the House's beside it where they differ; province; date of appointment; the
parliamentary secretaries whose title names the minister), Secretaries of
State, Parliamentary secretaries, Recent changes (120 days), Official
Opposition (the shadow cabinet, credited to the party). The one mandate
letter (21 May 2025) and the Cabinet committees page are linked. A holder
only the PMO lists is shown as "listed by the Prime Minister's Office".

**Scratch run on the Mini, 28 October 2026** (scratch store holding only
`ca_members` from the laptop's 27 October store): every source answered;
38 Ministry posts, 39 parliamentary secretaries, 77 PMO roles (all 77
matched), 86 shadow cabinet roles (all 86 matched), exit 0.

**Not built.** A "By issue" tab like the UK's: the store has no responding
institution for Canada's written questions in the 45th Parliament
(`pq_answers.ministry` is empty for `ca`), so there is nothing to count yet.

## Constituencies: riding map and seat histories, 28 October 2026 (branch `ca-constituencies`)

`/ca/constituencies.html` and `/ca/constituencies/<name>-<number>.html`, the
UK's Constituencies page (src/constituencies.py) for the federal edition
(`src/ca_constituencies.py`, built by `country_site.build_edition`), linked
in the sidebar's Tools group after Member profiles, as the UK's sits after
Politician Profiles. It reuses the UK page's styles, hemicycle, panel, table
and seat-page chart.

**The index.** Region tabs (All Canada, Atlantic, Quebec, Ontario, Prairies,
Alberta, British Columbia, North) zoom the map and filter the table; Party
or Majority colouring (majorities under 1,000 in red); the sitting House by
party as dots (a riding with no sitting MP in `ca_members` is shown Vacant,
never as its last winner's); a side panel per riding (MP and photo, the
latest result, majority and turnout, a by-election or a 2025 gain on the
2021 notional result, who won the last elections); search by riding (English
or French name) or MP; the sortable table. No postal-code lookup: there is
no free open one.

**A riding's page.** The vote-share chart of general elections (2015-2025
where the riding kept its name, else the 2021 notional result and 2025),
At a glance (province, district number, French name, former names, electors,
turnout, majority, held by, what is on record), Where it is (a small map),
Who represents it (the sitting MP, profile link; earlier MPs for a riding of
that name in `ca_members`, from 2010, labelled as our records, not the
House's), every result by decade with each one's source and how it was
linked, and the MPs elected.

**Boundaries.** `python3 tools/fetch_boundaries.py --ca` reads Elections
Canada's Federal Electoral Districts 2023 shapefile (open.canada.ca dataset
18bf3ea7, OGL-Canada) in pure Python (no GDAL/pyproj/shapely on the Mini):
the .prj's Lambert conformal conic inverted, holes assigned, a
topology-aware simplification (arcs cut at every node and simplified once,
so neighbours share one border and no slivers open; 350 m), rounded to 4
places and cut at 84 N (the Nunavut district runs to the Pole, which Web
Mercator cannot draw). `data/geo/ca-fed.geojson`: 343 districts, 777 KB
(westminster.geojson is 759 KB), properties `cd` (district number), `n`,
`nf`, `x`/`y` (a label point: the centroid of the district's most detailed
ring, as an offshore box such as Sable Island in Halifax can be the largest).
The districts reach out over the water, as Elections Canada draws them. Run
by hand at a redistribution; the zip is not kept. www12.statcan.gc.ca is not
used (Cloudflare challenge).

**Results.** `tools/pull_ca_seat_results.py` -> `ca_seat_results` (in
`src/ca_store.py`; one row per candidate, keyed on the 2023 district
number). Elections Canada's Official Voting Results only: each general
election's Table 12 (candidates) and Table 11 (electors, valid ballots) for
2025, 2021, 2019 and 2015; the Transposition of the 44th General Election to
the 2023 Representation Order (stored as `2021 notional`, one row per party);
and every by-election since 2016, found on the results index
(`content.aspx?section=res&dir=rep/off&document=index`), dated by the
heading over its link. Linking: by number for 2025, the notional result and
by-elections since 28 April 2025; for the 2013 order, the riding of the same
name in the same province (today's English or French name, or the name it had
at the 2025 election: 17 were renamed after it). An older riding whose name
matches no district (or two) is listed by the run and left out, never
guessed: 238 of the 338 ridings of 2015-2021 carry over; renamed and redrawn
ones show 2021 notional and 2025 only. Party labels are read from the
candidate cell ("Name ** Party/Parti"; `**` is the sitting member); a label
not in `PARTY_EN` is split by word count and reported. `change` is points on
the same party at the previous general election on the same boundaries (the
notional result before 2025). Robots: elections.ca allows us; open.canada.ca
asks a 20 s Crawl-delay, honoured (one request). 2.5 s between requests.

**Schedule.** A Canada weekly step (`jobs/ca-weekly.sh` and its workflow,
after the Ministers step): a full read when the table is empty (about 45
requests, 90 s), then one index read a week, reading everything again only
when a by-election newer than any held is listed. The deploy runs it with
`--if-empty` before the country pages. Data health lists the table
(`tools/coverage.py` ONCE_EVER: quiet between elections).

**Scratch run on the Mini, 28 October 2026** (scratch store with only
`ca_members` from the laptop's 27 October store): 9,094 rows for 343
ridings: 2025 343, 2021 notional 343, 2021/2019/2015 238 each, 18
by-elections; exit 0; the second run read the index only. Halifax: Shannon
Miedema (Liberal) 32,886, 63.0%, majority 22,947; 2021 notional Liberal
20,087, NDP 19,160. Malpeque: Heath MacDonald (Liberal) 15,485, 57.6%.
Terrebonne: won by one vote in 2025, then by Tatiana Auguste (Liberal) by 668
at the 13 April 2026 by-election. 337 ridings joined to a sitting MP, all 337 with a profile
link; 6 shown Vacant because `ca_members` has nobody sitting for them
(Laurier—Sainte-Marie, Rosemont—La Petite-Patrie, Saint-Hyacinthe—Bagot—Acton,
Brantford—Brant South, Scarborough North, Yorkton—Melville): worth checking
against the roster.

**Results before 2004 from Wikipedia** (approved by Chris on 28 October
2026; branch `ca-constituencies-wiki`). `tools/pull_ca_wiki_history.py`
reads each 2023 riding's English article through the MediaWiki Action API
only (action=query, prop=revisions: wikitext and revision ids; maxlag=5,
waiting and asking again when lagged; the project's User-Agent; one request
at a time, 2 s apart; `en.wikipedia.org/w/api.php` joins the documented APIs
in `src/robots_guard.py`, as the Dutch Wikipedia's and Commons' did).
Found under "<name> (federal electoral district)", then "<name> (electoral
district)", then the bare name, and used only when its Canada electoral
district infobox names the riding's province and its short description says
federal (a provincial riding of the same name is not taken). Most general elections sit in transcluded templates
(`{{1997 Canadian federal election/Halifax}}`), read 50 to a request.
Parsed: `{{Canadian election result/top}}` / `{{CANelec/top}}` (year or
polling day; `by=yes`), `{{CANelec|CA|party|candidate|votes|%|change}}`
("acclaimed"), the valid-votes and eligible-voters totals. The same-name
rule of the official linking: a section headed by another riding's name (a
predecessor's results, "Grand Falls—White Bay—Labrador" in Labrador's
article), a top template naming another riding, and Student Vote Canada's
mock results (by section or by their source line) are left out. A general
election's templates rarely mark winners: the most votes won, or, before
1968, the top two where two parties each ran two candidates (the two-member
ridings, Halifax until 1968). Stored: elections before 2004 only, source `wikipedia`, `rev` the
revision id, `url` the page at that revision, `INSERT OR IGNORE` so an
official row is never overwritten. Where the article also gives 2015-2025
results we hold officially, winner and votes are compared; a disagreement
is a gap (feed `ca-seat-wiki`). A riding with no federal article under its
name is listed and one gap row records them; it has no earlier history.
Run once (`--if-empty`) by the Canada weekly. The chart now runs back
through the riding's unbroken run of single-member general elections (the
ladder of every general election held, as the UK's); Conservative includes
the Progressive Conservatives and the historical Conservatives, NDP the
CCF, Reform / Alliance its own family. Pages with these rows say "Results
before 2004: Wikipedia, CC BY-SA 4.0." and link each result to its page and
revision.

Scratch run on the Mini, 28 October 2026 (the scratch store above): 343
ridings asked, 341 articles found (no federal article under the name:
Carleton, a disambiguation page, and Swift Current—Grasslands—Kindersley), 70
ridings with results before 2004 (the rest have names new since 2004), 3,391
rows, back to 1867. 30 disagreements with Elections Canada's 2015-2025 figures
recorded as gaps, nearly all a few votes (Wikipedia's preliminary counts:
Housefather 2021, 23,292 against 23,284), one a candidate name the parser
could not read (Saint-Maurice—Champlain 2015). Halifax now runs from 1867:
two members each until 1968 (McCleave and Morris, PC, 1962), the chart from
1968.

**General elections 2004-2011 and by-elections 2005-2014** (28 October 2026,
branch `ca-results-0411`; `tools/pull_ca_seat_results.py`). Elections
Canada's official results again, from the 38th-41st general elections' "raw
data" pages: Table 12 and Table 11 under `/scripts/OVR2004/23/data/`,
`/scripts/OVR2006/25/data_donnees/`, `/scripts/OVR2008/31/data/` and
`/scripts/OVR2011/34/data_donnees/` (Latin-1; read by header, not position).
All four were fought on the 2003 Representation Order (308 districts). The
2004 and 2006 files carry no district number: each district is numbered by
its name and province in the 2008/2011 files, else by its place among its
province's districts (the files run in number order; the 36 ridings the
2004 Act renamed, e.g. Bonavista—Exploits is 10002). Checked: of the
linked ridings, every 2004 winner who stood again is the 2006 file's
sitting member under the same number (8 differ only in spelling, and
Labrador's 2005 by-election). By-elections 2005-2014: each report's "List
of candidates and individual results" (2005-2012, three page layouts), else
its poll-by-poll pages' Totals with each candidate's party (2012-2014, three
layouts). The May 2013 Labrador by-election is published only as a
poll-by-poll CSV without parties: a gap, not read. Elections Canada
publishes no transposition of 2004-2011 to later boundaries, so they link to
2023 districts by the same name in the same province (as 2015-2021 do), and
`change` is computed within one representation order only.

The pull reads everything again when a store lacks any of 2004, 2006, 2008
or 2011, and otherwise reads only the index weekly, as before. The pages'
chart, "held since" and gains now run continuously from 2004 wherever the
chain links; the 2004-2011 caveat shows only for a store without them.

Scratch run on the Mini, 28 October 2026: 12,205 official rows for 343
ridings. Linked rows: 2004 743 (131 ridings), 2006 769 (142), 2008 750
(142), 2011 744 (142); by-elections May 2005 to June 2014, 10 read, 18
ridings linked; 997 older results (all orders) name no 2023 riding and are
left out. 127 ridings have an unbroken general-election chain 2004-2025.
Halifax: McDonough (NDP) 2004 18,341, 2006; Leslie (NDP) 2008, 2011 23,746.
Malpeque: Wayne Easter (Liberal) 2004-2011, held by the Liberals since 1988.
North York (York Centre at the 2025 election): Dryden 2004-2008, Adler
(Conservative) 2011, Levitt 2015-2019, Saks 2020-2021, Baber 2025.
The Wikipedia pass run again on the same store: still no Wikipedia row
from 2004 on; its 2004-2011 figures, now comparable with official ones, add
10 disagreement gaps (a few votes each, e.g. Rob Moore, Fundy Royal 2008:
17,220 against Elections Canada's 17,211).

Contains information licensed under the Open Government Licence – Canada
(said on both pages).

## Proposed phasing

1. **Phase 1 (done, scheduled): House divisions, positions, bills.**
2. **Phase 2 (done, scheduled): Hansard, petitions, Senate votes, the
   Canada Gazette.** Collected weekly; the edition reads them (below).
3. **Phase 3 (built, awaiting sign-off): the Canadian 5CA.** See below.
   Every reading is a draft, so every sheet is an evidence list until
   Christopher confirms readings in `config/ca_stance.yaml`.
3a. **Committees (done, scheduled):** House and joint committee evidence
   (2 October 2026), Senate committee transcripts and committee reports,
   House and Senate, with government responses (12 October 2026).
3b. **Shared frameworks (done, 16 October 2026, branch `ca-gaps`):** a
   reader adapter (`src/editions/ca.py`) gives the country frameworks the
   House and Senate divisions and bills: member profiles (`profiles/ca/`),
   the partner vote page `ca-votes.html` with Canada's rows in the tracker
   and bill timelines (readings shown only once confirmed in
   `config/ca_stance.yaml`), same-day vote briefs (after the weekly, and
   daily for House divisions from the House's XML), and the week ahead
   (`src/agendas/ca.py`: House committee notices, the Projected Order of
   Business and sitting calendar; the Senate's committee schedule and Order
   Paper) rendered in the edition as This week and Further afield. Not
   read: the full House Order Paper (only the next sitting's projected
   business), Senate sitting calendar (the Order Paper's date stands in).
4. **Phase 4, if wanted: provinces.** Alberta, Saskatchewan and Ontario come
   first on our ground. Quebec comes only with a French term layer.

## Dates that matter

- **17 March 2027: MAID for mental illness as the sole underlying condition
  comes into force**, under the delay C-62 enacted in 2024, unless Parliament
  acts again. This is the dominant federal date on our ground for the next
  six months. C-218, C-260 and S-231 are all live MAID bills now.
- **C-34 (Digital Safety Act)** has been at second reading since June 2026.
- **The charitable-status question.** VERIFIED 28 October 2026 (Chris asked
  that it be checked before anyone campaigns on it). The report is real but
  the date in the record was wrong: it is the Finance Committee's *Report on
  the Pre-Budget Consultations in Advance of the 2025 Budget*, tabled 13
  December 2024 (44th Parliament), not December 2025. Recommendation 429:
  "no longer provide charitable status to anti-abortion organizations".
  Recommendation 430: amend the Income Tax Act to "remove the privileged
  status of 'advancement of religion' as a charitable purpose". Parliament was
  prorogued on 6 January 2025 and dissolved for the April 2025 election, so
  the report's committee is gone. Budget 2025 (4 November 2025) left both
  untouched, and the Department of Finance said the government was "not
  considering amending the Income Tax Act to remove the advancement of
  religion as a qualifying charitable purpose". Recommendation 429 has had
  no government answer (Christian Legal Fellowship, 1 June 2026). Live
  ground: the committee's 2026 pre-budget consultation (briefs closed 30
  April 2026) has not reported yet, and could repeat either recommendation;
  and Québec, where a 2025 National Assembly committee report recommended
  dropping advancement of religion provincially. Sources: Carters
  (carters.ca, "Pre-Budget Report Recommends Removal of Advancement of
  Religion as a Charitable Purpose"); Diocese of Saskatoon news, 7 November
  2025; Evangelical Fellowship of Canada, 20 October 2025; Christian Legal
  Fellowship, 2026 charity update. The watchlist keeps the phrase so any
  division or bill using it is caught.

## Open questions for Christopher

1. **Who reads it?** Answered 9 October 2026: Christopher, by DM, as the
   US and Irish editions (see "The Canada federal edition" above). Whether a
   Canadian campaigner or channel gets it later is still open.
2. **Federal only, or provinces too?** If provinces, which ones, and is
   Quebec in, given it needs a French term layer?
3. **The watchlist is a groundwork draft.** Someone who campaigns in Canada
   should confirm the areas, especially C-9 as area 8 and whether S-228
   (sterilization procedures) belongs to us. S-228 was left out.
4. ~~**Stem "pornograph*" in the shared taxonomy?**~~ Done 13 October 2026
   (taxonomy v1.23).
5. **The Senate and petitions are scrapers**, not feeds. Are they worth the
   upkeep for a section, or should they wait until the House coverage has
   earned it?

**The decisions log (22 October 2026, Chris: "draft the decisions log").**
`config/decisions-ca.yaml`, Germany's schema (`config/decisions-de.yaml`,
`src/decisions.py`), is where these questions and Chris's answers now live:
7 open (6 awaiting Chris, 1 unassigned) and 15 decided, each citing its
source. It is a DRAFT for Chris to confirm. The federal edition renders it as
"Decisions needed" (under Top lines in the classic layout; just before
Reference in the countdown layout, as Germany's), and the staff site shows it
on the Canada edition page; no home page carries the card (Christopher, 20
October 2026). Question 5 above is not logged: both have been collected
weekly since 26 September and Chris asked for more Senate coverage on 12
October ("Build both"), so it reads as overtaken rather than open.

## Government consultations and publications (gov_docs, 16 October 2026)

UK parity for "government consultations and publications": the Canadian
reader is `src/gov_doc_sources/ca.py`, run by `tools/country_gov_docs.py ca`
into the shared `gov_docs` table (`src/gov_docs.py`). Classified with the
English shared taxonomy (`config/taxonomy.yaml`), as every federal Canadian
tool classifies; `config/taxonomy-ca.yaml` is the Catalan list and
`config/taxonomy-qc.yaml` the Quebec French one, and no French text is read
here. No key is needed for any source.

### Sources

| Code | Source | Format | doc_type |
|---|---|---|---|
| `cwc` | Consulting with Canadians: the open-data register "Government of Canada - Consultations" (CKAN id `7c03f039-3753-4093-af60-74b0f7b2385d`), resource "Consultations - Last two years", `https://open.canada.ca/static/current_consultations_open.csv` | CSV, regenerated daily | `consultation`, closing date = `end_date` |
| `gazette` | Canada Gazette, MIRRORED from `ca_gazette_items` (filled weekly by `tools/ca_gazette.py`) | store rows | Part I proposed regulations `regulation_draft` (closing = `comment_until`); Part I government notices `consultation` when their text asks for comments "within N days after publication" (closing worked out), else `publication`; Part I orders in council and all Part II items `regulation` |
| `news` | Canada.ca News Centre, news releases: `https://api.io.canada.ca/io-server/gc/news/en/v2?type=newsreleases&...&format=atom` (the documented feed listed on canada.ca's news feeds page) | Atom, the window in one request | `press_release` (tier 1 needed) |

The register CSV carries the registration number, owning department,
English and French title and description, start and end dates, status (O
open, P planned, C closed) and the consultation's page. Some rows link
canada.ca's authoring preview host (`canada-preview.adobecqms.net`) or an
Outlook safelinks wrapper; the reader rewrites the first to `www.canada.ca`
and replaces the second with the dataset page.

The Gazette mirror keeps the collector's scope: commission notices (charity
revocations and the like), Parliament notices, miscellaneous notices and
supplements are left out. The collector matches a regulation's text per
passage and keeps one passage as its excerpt, so the summary filed here is
that excerpt led by the collector's matched terms; without them the gov_docs
pass would see one passage and drop the Immigration and Refugee Protection
Regulations proposal. Titles stored as UTF-8 read as Windows-1252
("Companiesâ€™") are repaired.

### robots.txt

- `open.canada.ca`: `User-agent: *` disallows Drupal paths (`/core/`,
  `/modules/` ...), `/search/` and user pages; `/static/` and
  `/data/api/` are allowed. `Crawl-delay: 20`, honoured (one request a run;
  about 25 s).
- `api.io.canada.ca`: robots.txt answers 404, so no rules.
- `gazette.gc.ca`: not fetched by this reader (mirror).

### Routes tried

- CKAN `package_search?q="Consulting with Canadians"` finds unrelated
  datasets; the register is `package_show?id=7c03f039-...`, whose
  resources are the full CSV (all years) and the two-year CSV used here.
- The News Centre feed also offers media advisories, speeches and
  statements; only news releases are asked for (media advisories are
  logistics).

### Live run, 16 October 2026 (scratch store)

| Source | Listed in the window | On our ground | Deadline rows with a closing date |
|---|---|---|---|
| `cwc` | 157 | 1 | 1 |
| `gazette` | 128 | 5 | 1 (closed 14 September) |
| `news` | 847 | 0 | n/a |

Examples:

- "Public Consultation on Sustainable Development Goals for Canada's 2027
  Voluntary National Review", `consultation`, Employment and Social
  Development Canada, closes 18 December 2026 (area 7).
- "Regulations Amending the Immigration and Refugee Protection
  Regulations", `regulation_draft`, Canada Border Services Agency, Gazette
  Part I of 15 August 2026, comments closed 14 September 2026 (areas 2, 7,
  12; 11 stored).
- "Minimizing the Risk of Exposure to Ebola Disease in Canada Order, 2026,
  No. 3", `regulation`, Public Health Agency of Canada, 10 October 2026.

Of the 847 news releases, 11 match the taxonomy at tier 2 (online safety,
gender-based violence, human trafficking) and none at tier 1, so the
precision gate keeps none. Of the 157 consultations in the window only one
is on our ground: the register is mostly regulatory, environmental and
Indigenous engagement.

## Parity for the leaders: the secondary legislation block, REGS never asked, the questions page (23 October 2026, branch `leaders-pq-secleg-ca`)

Chris, 23 October 2026: bring Canada to the UK's "Written questions and government answers" (and its Q&A page) and "Secondary legislation with scrutiny stages" (and the edition's block), per the UK Parity audit of 21 October. The House of Commons' hosts (www.ourcommons.ca, www.parl.ca) refuse our address and are never asked.

- **The edition's block.** `tools/ca_monitor.render_edition` passes `secondary_leg_blocks()` to the countdown assembly, so the edition prints the UK-style "Secondary legislation" table from `sec_leg` (Gazette Part I proposals with their comment period, Part II registrations). Measured on store f71c0c8b0384: 2 rows (SOR/2026-195, registered 7 October; the IRPR proposal whose comment period closed 14 September).
- **The Scrutiny of Regulations committee: never asked.** `src/secondary_leg_sources/ca.py` read the REGS meetings and minutes from www.parl.ca; with `REGS_BLOCKED` set it no longer asks at all and records the missing committee steps as a gap in so many words. The procedure now names the permanent referral itself (Statutory Instruments Act, s. 19). The Gazette prints no committee step and Part II's text (registration date, coming into force) is kept only for the PDF-era issues (799 of 6,535 Part II items), so nothing more can come from it.
- **The questions page.** `src/country_pages.questions_page` adds "Answered earlier": the 100 most recent answered questions on our ground before the six months (`earlier_rows`), so Canada's page shows the earlier Parliaments' answers read from openparliament.ca's Hansard (PRs #374/#376) under the 45th Parliament's four unanswered questions. Every country with older answers gets the same section (Germany 100, the Netherlands 5).
- **Still a gap: the 45th Parliament's answers.** Since the 45th Parliament the Hansard prints no written questions or answers ("see Written Questions website"), and that site is the House's own (refused). openparliament.ca republishes the Hansard, so it has none either; the Parliamentary Secretary's lists can only mark a stored question answered. No other official route publishes them (the sessional papers are listed on the same refused hosts). Recorded, not worked round.

## The Elections page, 28 October 2026 (branch `ca-elections`)

`/ca/elections.html` (src/country_elections_page.py), in the UK Elections
page's layout and CSS (src/elections_page.py, unchanged). Canada has no
council layer, so the three sections are **Coming up** (federal vacancies and
by-elections, the federal and every provincial and territorial general
election, provincial by-elections), **Recent results** (federal by-elections
since the 28 April 2025 general election, with hold or gain; provincial
general elections of the last 12 months, dates only) and **Provinces and
territories at a glance** (last and next general election, statute, whether
the date was found on the agency's page). Sidebar: "Elections", in the UK's
place before 5CA (src/country_site.edition).

**Collector**: tools/ca_elections.py, a step of the Canada weekly (Mini job and
workflow), into `ca_elections` and `ca_election_results` (src/ca_store.py).
About 13 requests a week once the first run has read the results:

| Source | What | Read |
|---|---|---|
| elections.ca news releases index (+ last year's archive January to June) | "A federal seat is vacant in X" (seat, notice date, call window, earliest polling day); "by-elections now under way" (polling day) | each vacancy release once; under-way releases of the last 120 days |
| elections.ca elections index (`section=ele`) | by-elections called or just held, by district number | weekly |
| elections.ca Official Voting Results index, results home pages, table 12 CSV | every candidate's votes: the 45th general election (each seat's last result, the defending party) and each by-election day since | each table once |
| config/ca_elections.yaml (by hand) | federal and provincial fixed dates with rule and statute; provincial by-elections | weekly, each date looked for on its agency's page |

robots.txt is asked at run time (elections.ca disallows only
/pol/can/sof/efr/); Crawl-delay is honoured (Élections Québec and Elections
NWT ask 10 s); two seconds a host at least. Results are Open Government
Licence - Canada, credited on the page. parl.ca and lop.parl.ca are not used.

**Defending party**: the seat's last winner in `ca_election_results` before
the vacancy. Where `ca_members` (the House's own record, caucus as of the
member's last vote) has the departed member in another caucus, the card says
so ("sat as Independent in the House's last record of them (17 Jun 2026)").

**Rules verified, 28 October 2026** (each read from the Mac Mini, robots.txt
obeyed, two seconds a host at least; config/ca_elections.yaml carries the
URLs, `statute_note` where a statute could not be read and `shift` where the
statute moves the date). Every jurisdiction keeps the Crown's power to
dissolve early, so every date is "on or before".

| Jurisdiction | Act and section | Rule | Last GE | Next GE | Verified from | Status |
|---|---|---|---|---|---|---|
| Canada | Canada Elections Act s. 56.1(2); s. 56.2 alternate day | 3rd Monday of October, 4th calendar year | 2025-04-28 | 2029-10-15 | laws-lois.justice.gc.ca/eng/acts/E-2.01/section-56.1.html | statute read |
| Alberta | Election Act s. 38.1(2) | 3rd Monday in October, 4th calendar year | 2023-05-29 | 2027-10-18 | elections.ab.ca/elections/albertas-next-election/ (quotes s. 38.1) | statute (as quoted) + agency |
| Saskatchewan | Legislative Assembly Act, 2007 s. 8.1(2); 8.1(3) federal clash -> 1st Monday of April next year | last Monday of October, 4th calendar year | 2024-10-28 | 2028-10-30 | publications.saskatchewan.ca (L-11.3 PDF); elections.sk.ca maps page | statute + agency |
| Manitoba | Elections Act s. 49.1(2)(b); 49.1(3) federal clash -> 3rd Tuesday of April next year | 1st Tuesday in October, 4th calendar year | 2023-10-03 | 2027-10-05 | web2.gov.mb.ca/laws/statutes/ccsm/e030.php | statute read |
| Newfoundland and Labrador | House of Assembly Act s. 3(2); 3(4)-(5) federal overlap -> last Monday in November; 3.1 new Premier | 2nd Tuesday in October, 4th calendar year | 2025-10-14 | 2029-10-09 (or 2029-11-26: the federal date is 2029-10-15) | assembly.nl.ca/legislation/sr/statutes/h10.htm | statute read |
| Northwest Territories | Elections and Plebiscites Act | 1st Tuesday in October (2027-10-05) | 2023-11-14 | 2027-10-05 | electionsnwt.ca (countdown "October 5th, 2027") | agency only; statute not reached (justice.gov.nt.ca robots.txt 504, Act not in its search) |
| British Columbia | Election Act s. 23 | 3rd Saturday in October, 4th calendar year (not read) | **2026-10-24** (snap: dissolved 22 Sep 2026) | 2030-10-19 | leg.bc.ca (the dissolution and polling day) | check by hand: BC Laws and Elections BC disallow all crawling |
| Ontario | Election Act s. 9 | 1st Thursday in June (not read) | 2025-02-27 | 2029-06-07 | none | check by hand: e-Laws is a JavaScript app; Elections Ontario prints no next date |
| Quebec | Election Act s. 129 | 1st Monday of October (not read) | 2026-10-05 | 2030-10-07 | electionsquebec.qc.ca (2026 results news, 6 Oct 2026) for the last GE | check by hand: LégisQuébec answers 403 |
| New Brunswick | Legislative Assembly Act s. 2 | 3rd Monday in October (not read) | 2024-10-21 | 2028-10-16 | none | check by hand: laws.gnb.ca and electionsnb.ca answer 403 |
| Nova Scotia | Elections Act | 3rd Tuesday in July (not read) | 2024-11-26 | 2028-07-18 | none | check by hand: nslegislature.ca robots.txt timed out three times |
| Prince Edward Island | Election Act | 1st Monday in October (not read) | 2023-04-03 | 2027-10-04 | none | check by hand: bot checks on princeedwardisland.ca and electionspei.ca |
| Yukon | Elections Act | 1st Monday in November (not read) | 2025-11-03 | 2029-11-05 | none | check by hand: Cloudflare on laws.yukon.ca, 403 elsewhere |
| Nunavut | Nunavut Elections Act | last Monday in October (not read) | 2025-10-27 | 2029-10-29 | none | check by hand: nunavutlegislation.ca answers 403 |

Changed by the check: British Columbia's last general election is 24 October
2026, not 19 October 2024, so its next is 2030-10-19 (was 2028-10-21); the
Northwest Territories' next is 5 October 2027 (was 4 October); section numbers
not read are dropped from the Nova Scotia, PEI, Yukon, NWT and Nunavut
citations. Wikidata agrees with every last-election date it holds; it has no
2026 British Columbia or 2025 Nunavut election. The British Columbia result is
not published by any source we may read yet (certified results 18 November
2026, per the Legislative Assembly).

**Provincial by-elections, 28 October 2026**: only the Northwest Territories'
Inuvik Twin Lakes (24 November 2026, Elections NWT's notice) is to come on
the pages we may read. Past: Manitoba's The Pas-Kameesak (21 July), Ontario's
of 3 September, Nunavut's Hudson Bay (28 September). Elections Alberta's menu
links a "2026 By-election" page that answers 404. Not readable: New
Brunswick, PEI, Yukon, BC.

Tests: tests/test_ca_elections.py, tests/test_country_elections_page.py
(fixtures in tests/fixtures/ca_elections/, read on the Mini on 28 October 2026).

### Federal bills of earlier sessions: types, dates and stages (15 December 2026)

The 2,709 bills of 40-3 to 44-1 were stored before `ca_bills` had its type, first-reading and stage columns, so none carried a date.
`tools/ca_rollcalls.py --session 41-2 --bills-only` (on the Mini: `CA_BILL_SESSIONS="44-1 43-2 ..."` with `ca-backfill`) reads LEGISinfo's
session list, one request a session. LEGISinfo prints no first-reading date for a bill carried over from the session before (about
270 each in 41-2 and 40-3, all reinstated private members' bills in the sample read); they stay undated here and the earlier
session's row holds the date. The list names no sponsor for any session now, so a stored sponsor is never overwritten by a blank.
