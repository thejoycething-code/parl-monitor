# United States: scoping the Congress monitor

Probed live on 9 October 2026, from the laptop. Every number below was
measured, not estimated. Groundwork only: nothing is built, scheduled or
stored, and the probe data sits outside the repo. Congress only; the state
legislatures are a later decision, taken in blocks (see the end).

## Decisions (Christopher, 9 October 2026)

- **Own edition.** The US gets its own edition, not a section.
- **Shared keyword list, no addendum.** American terms sit in the main area
  lists of docs/keyword-taxonomy.md (v1.17) beside the British ones:
  mifepristone is not an American issue. (A first cut on 9 October kept them
  in a separate addendum section; Christopher had them merged the same day.)
  Named bills whose titles would collide go in `config/watchlist-us.yaml`,
  applied by bill key.
- **All 50 state legislatures**, after Congress.
- **Contraception is a life issue** (area 1). **Antisemitism is out.** **DEI**
  is not a term of its own: it is caught where it meets the areas already
  watched (gender, sex-based rights, schools).
- **The US edition goes to Christopher alone** until it is good.
- **Executive actions: yes** (9 October 2026). A section of the US edition
  from the Federal Register: executive orders, proclamations and memoranda,
  final and proposed rules, with comment-period close dates. Classified
  through the shared taxonomy, noise guarded and measured. Built the same
  day (below).
- **Supreme Court: yes** (9 October 2026). A section of its own: the term's
  opinions, the certiorari grants from the order lists, and the docket
  (caption and question presented) for each grant. Built the same day.
- **A US guard on area 12: yes** (9 October 2026). Immigration and
  border-enforcement bills must not land in area 12 on "human trafficking"
  alone. Taxonomy v1.18; measured below.

## Phase 1: built, 9 October 2026

`tools/us_rollcalls.py` into `us_members`, `us_bills`, `us_cosponsors`,
`us_divisions` and `us_votes` (schema in `src/us_store.py`, declared in
`db.TABLES`). Live run into a scratch database, not the store:

| | Read | On our ground |
|---|---|---|
| Bills and resolutions, 119th Congress | 19,596 | 715 |
| House roll calls | 676 | 121 |
| Member positions | 292,248 | |
| Cosponsorships | 182,211 | |
| Members (crosswalk + former members from bills and votes) | 556 | |

Five and a half minutes, no gaps. The American terms took bills on our ground
from 650 to 715 and caught votes the unchanged taxonomy missed: the
Stopping Indoctrination and Protecting Kids Act, the Do No Harm in Medicaid
Act, the Protect Children's Innocence Act.

- **Every position is stored.** The positions come in the same file as the
  vote, so there is no per-division fetch to save, unlike Canada.
- **Votes inherit their bill's areas**; `own_areas` keeps the vote's own
  match apart. The cost was visible at once: every FY2027 NDAA amendment
  vote carried area 8 because the bill's summary mentions chaplains. Phase 1b
  (below) stops that for every House amendment vote whose purpose is known.
- **Not scheduled.** The three sighting tables are exempt in
  `tools/coverage.py` until a US weekly workflow exists; that exemption must
  move to FEEDS when it does.

## Phase 1b: amendment purposes, built 9 October 2026 (two sources)

A House amendment vote's `amendment_key` ('119/hamdt/242'),
`amendment_text` ("description | purpose"), `amendment_checked` and
`purpose_source` on `us_divisions` are filled from two sources, in order:

1. **BILLSTATUS, keyless, first.** The purpose was already in a file we
   download: the BILLSTATUS bulk record of a bill lists every House
   amendment to it, with its description ("An amendment numbered 1 printed
   in Part A of House Report 119-755 to strike section 1213..."), its
   purpose and the roll calls it was voted on. Read with the bills, at no
   extra request (`link_amendments`, `purpose_source='billstatus'`).
2. **Congress.gov API, keyed, for what BILLSTATUS has not explained.**
   BILLSTATUS lags the floor by days. With `CONGRESS_API_KEY` (an
   X-Api-Key header, never in a URL, log or gap row), `fill_amendments`
   maps each remaining roll call to its amendment (`house-vote`, then
   `amendment`) and marks it `purpose_source='congress-api'`. A later
   BILLSTATUS run never overwrites what the API gave. No key: the step
   says so and the vote waits for BILLSTATUS.

Keyless sources probed live on 9 October 2026:

| Source | Answers | Gives |
|---|---|---|
| BILLSTATUS bulk (GovInfo) | yes | every House amendment, its purpose, its roll calls. **The route.** |
| rules.house.gov bill pages | yes (920 KB for H.R. 8800) | all 1,400 submitted NDAA amendments with one-line summaries and status; links to the Rules reports |
| Rules Committee reports (GovInfo CRPT HTML) | yes | the made-in-order summaries numbered as the Clerk numbers them ("Part A Amendment No. 1"). A fallback, not needed |
| Clerk roll-call XML | yes | the amendment's sponsor-or-designee and its floor sequence number only; no purpose |
| congress.gov amendment pages | **403** | not worked around |

Two traps the Clerk sets: the "Amendment No." in its author line is the
**Rules report's** number, not the floor sequence (`amendment-num`); and
the member named may be a designee (Boebert offered Roy's amendments Nos.
1 to 4 to H.R. 8800). The BILLSTATUS route joins on the roll number, so
neither matters; where two amendment records claim one roll, the one whose
sponsor the Clerk names wins. An **en bloc** amendment's description is a
list of numbers, not a purpose: it is stored with no purpose and keeps
inheriting.

**The rule** (documented once, in `tools/us_rollcalls.py`; the en bloc
test is `us_store.has_own_purpose`, shared with the edition): `own_areas`
is always what the vote's own text matched, now including the amendment
text. A vote, House or Senate (Senate since 9 October 2026, below), whose
amendment text is a real purpose takes `own_areas` **alone**; every other
vote (passage, recommit, rules, cloture on a bill, en bloc, a substitute,
an amendment no source has explained yet) still adds its bill's areas. The edition prints the purpose
under the vote and says "matched on amendment purpose".

**Measured on the 119th Congress, BILLSTATUS alone, no key** (676 House
roll calls, scratch store):

- **90 House amendment votes; all 90 matched to a BILLSTATUS amendment,
  89 with a purpose** (the 90th is an en bloc on H.R. 3944). Six more votes
  concur in a Senate amendment; they are not House amendments and are left
  alone.
- **House roll calls on our ground: 132 before, 83 after.** Every one of
  the 49 that left was an amendment vote that had only inherited.
- **NDAA FY2027 (H.R. 8800): 19 amendment votes, all 19 inherited area 8
  before; 2 kept an area on their own purpose, 17 lost it.** Kept: roll
  266 (Boebert No. 18, codify the ban on transgender service members: sex
  based rights) and roll 273 (Self No. 28, protections for chaplains:
  freedom of religion).
- **NDAA FY2026 (H.R. 3838): 17 amendment votes, all inherited; 2 kept,
  15 lost.**
- **Appropriations (H.R. 3944, 4016, 4553, 7006, 7148, 8469, 8595): 29
  amendment votes, 18 inherited before; 1 kept (the H.R. 3944 en bloc,
  still inheriting), 17 lost.** None of the 17 is on our ground on a
  reading (Ukraine, Taiwan, Israel, the UN, Fulbright, two judges' pay).

**What the strict rule now misses: American wording, again.** Five of the
votes that lost their inherited area are on our ground, and the taxonomy
does not match their purposes: H.R. 8800 rolls 267 ("gender related medical
care under TRICARE") and 268 ("male participation in female sports at
DoDEA schools"); H.R. 3838 rolls 246 ("gender-related medical treatment"),
247 (male cadets in women's athletics) and 248 (a survey on "gender
identity"). Before, they showed only as noise under "freedom of religion";
now they do not show at all. The fix is terms in docs/keyword-taxonomy.md
(Christopher's call, then regenerate `config/taxonomy.yaml`), not a return
to inheritance.

**Done at taxonomy v1.19** (Christopher approved the terms, 9 October 2026):
"gender-related medical*" (and unhyphenated) in area 3; "male participation
in female sport*", "designated exclusively for females" guarded by sport
company, and "gender identity" guarded by survey-and-form wording in area 5.
All five votes regain an area (rolls 246 and 267 area 3; 247, 248 and 268
area 5): House roll calls on our ground 79 to 84. Four US bills gain an
area, all on our ground (H.R. 1015, H.R. 5592, H.R. 10127 area 3; H.R. 4138
area 5); no UK, devolved, EU, Canadian, Federal Register or Supreme Court
row gains.

**Taxonomy v1.20** (Christopher, 9 October 2026: "Add the state keyword and
other candidates to the taxonomy"; the state, Irish and Australian
candidates, and the misses above not yet added). Measured against v1.19:
18 US bills gain an area (13 newly on our ground), 4 Federal Register
documents and 3 Supreme Court grants; no roll call changes. From this
document: "trafficking in persons" (area 12, tier 2, with the "human
trafficking" border vetoes) now catches the Trafficking in Persons
determination and four bills (SAVE Girls Act, S. 48; Orphanage Trafficking
Prevention, H.R. 4732; No Escaping Justice, H.R. 7857; Countering Russian
Trafficking, H.R. 9450), at the cost of two Standards of Conduct rules for
the judge to drop; "Faith Office" (area 8, tier 2) the White House Faith
Office order; "Equality Act" guarded by sexual-orientation or gender-identity
company and vetoed by "Equality Act 2010" (area 5, tier 2), which adds the
Veterans Healthcare Equality Act (H.R. 5635) and four Hawaii resolutions
while H.R. 15 and S. 1503 keep their watchlist keys. From the other lists,
in Congress: "abortions" (the plural never matched: the Protecting Life in
Health Savings Accounts Acts, the Defense of Conscience in Health Care Act,
the Preventing Forced Abortions Act), "gender transition*" (the Empower
Parents to Protect their Kids Acts, the Right to Treat Act, the Protecting
Our Kids from Harmful Research Act; Mahmoud, Chiles and International
Partners v. Ferguson), "Riley Gaines" (the Riley Gaines Act, H.R. 7368),
"shield law*" (the D.C. Shield Law Repeal Act, H.R. 6372 and S. 3327) and
"online safety". Still not terms: DEI, antisemitism (scope decisions), and
"Fostering the Future" ("foster care" stays the term). Stored rows pick it
up only when the US weekly runs with `US_RECLASSIFY=true`.

## Executive actions and the Supreme Court: built, 9 October 2026

Both run in the US weekly (`jobs/us-weekly.sh`) after the roll calls and
before the judge; a refused source is a [gap] line, never a stopped
edition. Live runs went into a scratch copy of the store, not the store.

### Federal Register (`tools/us_federal_register.py`, `us_fr_documents`)

`federalregister.gov/api/v1/documents.json`, keyless. Types PRESDOCU, RULE
and PRORULE; agency notices (about 10,000 since January 2025, nearly all
permits, meetings and information collections) are not read. Keyed on the
FR document number; first backfill from 20 January 2025, then incremental
by publication date with a fourteen-day overlap, so corrections and
reopened comment periods are re-seen. Matched on title, abstract, action
line and CFR index terms; never the body.

| 20 Jan 2025 to 9 Oct 2026 | Read | On our ground |
|---|---|---|
| Presidential documents | 650 | 13 |
| Final rules | 4,522 | 22 |
| Proposed rules | 2,800 | 19 |
| **All** | **7,972** | **54** |

A first run takes under two minutes (8 pages of 1,000).

**Noise, measured.** "Euthanasia" never reaches the matched text: the 13
documents carrying it are animal welfare and carry it in the body. Seven
documents were noise and are now guarded: two EPA air-toxics rules (a
pollutant "surrogate"), one EPA wildlife-contraceptive pesticide tolerance,
one Livestock Indemnity rule ("unborn" livestock), all three vetoed in
taxonomy v1.18; and three USCIS rules carrying the CFR index term "Adoption
and foster care", which is printed on every 8 CFR rule and is dropped in
the collector where "Aliens" or "Immigration" sits beside it. Left in on
purpose: CMS hospice and home-health payment rules (tier 2, area 2's
positive flank; the FY2027 hospice rule discusses medical aid in dying)
and a CFPB coerced-debt rule (tier 2 "coercion"), for the judge to weigh.

**What it finds.** The January and February 2025 orders on gender ideology,
the Hyde Amendment, the Mexico City Policy, chemical and surgical
mutilation, K-12 indoctrination, women's sports, anti-Christian bias and
IVF; the Religious Liberty Commission; State's two foreign-assistance rules
(Protecting Life, Combating Gender Ideology); the Title IX recodification;
the HHS disability rule on gender dysphoria. **Misses on the title alone:**
the White House Faith Office order, "Fostering the Future for American
Children and Families", the annual Trafficking in Persons determinations
("trafficking in persons" is not a term), and the DEI orders (DEI is not a
term by decision).

**The section.** New on our ground this week, and every proposed rule on
our ground still open for comment with its close date and regulations.gov
link, bold when it closes within fourteen days and named in the top lines.
On 9 October 2026 one is open: ACF's "Reforming Federal Reporting and
Assessments in Child Welfare", closing 4 November 2026.

### Supreme Court (`tools/us_courts.py`, `us_court_cases`, `us_court_orders`)

All on supremecourt.gov, keyless, one request a second (robots.txt:
Crawl-delay 1; /rss/, /images/ and /cdn/ disallowed and not used). Nothing
refused us; one docket page timed out and is a gap.

- **Opinions:** `opinions/slipopinion/<term>`, re-read whole each run. The
  link's title attribute carries the Court's one-sentence holding, which is
  what is matched (case names are party names).
- **Grants:** every order list and miscellaneous order PDF of the term,
  read once (`us_court_orders`); plenary certiorari grants are taken out,
  grant-vacate-remand orders and stays left out. For each grant the docket
  page gives the caption and the questions-presented PDF, which is what is
  matched.
- First run reads from October Term 2024 (about eighteen minutes, 275
  PDFs); later runs read the current term and the last.

| OT2024 to 9 Oct 2026 | Read | On our ground |
|---|---|---|
| Opinions (OT2024, OT2025) | 140 | 7 |
| Certiorari grants | 114 | 13 |

On our ground: Skrmetti, Mahmoud v. Taylor, Medina v. Planned Parenthood,
Free Speech Coalition v. Paxton, Catholic Charities, Chiles v. Salazar,
West Virginia v. B. P. J.; grants including Little v. Hecox, St. Isidore,
First Choice Women's Resource Centers, Landor, and Crowther v. Board of
Regents. **Missed:** the First Choice opinion (its holding speaks of a
subpoena and donors, not pregnancy centres); the grant is caught.
The docket's JSON (under /RSS/) is not used; the granted/noted list page
was empty when probed.

### Area 12 guard (taxonomy v1.18)

`"human trafficking" [without: "border security", "unlawful immigration",
"illegal immigration", "illegal alien*"]`. The first two are the words of
the CRS subject term "Border security and unlawful immigration".

- **US bills in area 12: 90 before, 74 after.** The 16 that left: Kayla
  Hamilton Act (H.R. 4371), Secure America Act (S. 2), both FY2026 NDAA
  texts (S. 1071, S. 2296), Stopping Border Surges, Expedited Removal of
  Criminal Aliens, Shadow Wolves, SHIELD Against CCP, the Mexico security
  and drug-trafficking bills, and seven appropriations and reconciliation
  vehicles (H.R. 1, H.R. 7148, H.R. 4213, H.R. 7006, H.R. 1968, H.R. 5371).
- **Roll calls in area 12: 160 before, 15 after**, almost all NDAA and
  appropriations amendment votes that inherited it (measured before phase
  1b's purpose rule, which stops most of that inheritance on its own).
- **Stay:** H.R. 1503 (Stop Forced Organ Harvesting), the Trafficking
  Survivors Relief Acts, the Human Trafficking Survivor Tax Relief Acts,
  the trafficking victims protection reauthorizations, the WISE Act, and
  the Stop Human Trafficking of Unaccompanied Migrant Children Act (it
  carries none of the vetoes; a judgement call worth a look).
- **UK and elsewhere:** re-derived across 203,662 Holyrood, Senedd, NI
  and EU rows, none changed; no Westminster item is in area 12, and none
  of the 1,010 Westminster member events in area 12 carries the company in
  its stored excerpt. Canada would move on re-derivation: 7 Commons
  speeches (Bill C-12, border management), 2 committee testimonies and 4
  provincial speeches from 12 to 11. That is the rule working as meant;
  Canada's retag is additive, so stored rows keep their tags until
  re-derived.

## Phase 3a: the Congressional Record, built 9 October 2026

`tools/us_record.py` into `us_record_days`, `us_record_speeches` and
`us_record_bills` (schema in `src/us_store.py`, declared in `db.TABLES`).
The Hansard of Congress: both chambers and the Extensions of Remarks. The
rule and the parsing are documented once, in the tool's docstring.

**Sources, probed live with the key:**

| Source | Key | Gives | Rate limit (response headers) |
|---|---|---|---|
| `api.govinfo.gov/published/<from>/<to>?collection=CREC` | yes | every day's package with GovInfo's lastModified; one request lists the whole Congress (376 packages since 3 January 2025). The end date is EXCLUSIVE | 36,000 an hour |
| `www.govinfo.gov/metadata/pkg/<package>/mods.xml` | no | every granule of the day at once: heading, class, members speaking (Bioguide, party and state at the time, the printed label), bills cited with GovInfo's context (TITLE, HEADERLINE, FIRSTPARAGRAPH, OTHER). 1 to 4 MB | none sent |
| `www.govinfo.gov/content/pkg/<package>/html/<granule>.htm` | no | one granule's text, 0.4 to 4 seconds each | none sent |
| `api.congress.gov/v3/daily-congressional-record` | yes | the same issues by volume and number, pointing back to GovInfo | 20,000 an hour |

The package zip (33 MB a day, mostly PDFs) and per-granule summary calls
were not needed. **The key in `config/secrets.yaml` was wrapped in
backticks** (pasted from Markdown), and every keyed request answered 401
(GovInfo) or 403 (Congress.gov) until `us_store.clean_key` stripped them;
phase 1b's Congress.gov fill had the same problem locally. The GitHub
secret may be clean; check it.

**What is stored.** A speech is one member's turns in one granule (key
`<granule>/<bioguide>`), from granules with a member speaking that are not
procedure (prayer, adjournment, orders, cloture signatories, amendment
texts, vote explanations). Turns are cut at the chair and clerk lines; a
label is resolved from the granule's metadata, then the day's other
granules, then `us_members` by unique surname (Mr. VAN EPPS spoke in five
granules on 16 September whose metadata did not name him). Only speeches
on our ground are kept, with an excerpt (best passage, 400 characters)
and a word count, never the text. Every speech granule's bills go to
`us_record_bills`, ours or not.

**The rule.** `own_areas` is the member's own words, passage by passage
(a passage counts only on a tier-1 term), plus the granule's heading as a
passage. `areas` adds a bill's areas only (a) for a watched bill KEY the
granule is about, or (b) when the speech's own words match nothing, it is
150 words or more, and the granule is about a bill whose OWN titles (the
display and official titles, never the CRS summary, never the short title
of an Act folded into it) are on our ground. The first backfill showed why
the last clause matters: the FY2027 NDAA lists "Military Chaplains
Modernization Act of 2026" among its short titles and lent "freedom of
religion" to 97 speeches on the defence bill; with the clause, none.

**Measured, the whole 119th Congress to 9 October 2026** (live, into a
scratch store with the bills; 89 minutes, no gaps):

| | Count |
|---|---|
| Days of the Record (3 January 2025 to 6 October 2026) | 375 (362 with a member speaking) |
| Granules | 55,456 |
| Speech granules (pages fetched) | 20,015 |
| Member speeches read | 29,524 |
| Labels resolved to nobody | 17 |
| **Speeches on our ground, stored** | **1,192** (by 346 members; 4 with no Bioguide) |
| on their own words / lent by their bill | 1,083 / 109 |
| House / Senate / Extensions of Remarks | 682 / 407 / 103 |
| Bills cited by speech granules | 2,797 (5,421 rows) |
| Raw archive (every day's metadata, and pages of stored speeches) | 39 MB |

By area: free speech 435, abortion 408, sex-based rights 169, parental
rights 109, freedom of religion 74, gender medicine 62, marriage 52, organ
donation 51, trafficking 23, assisted dying 20, surrogacy 15, conversion
practices 2 (a speech can carry several). The 16 September 2026 special
order on the Hyde Amendment's fiftieth anniversary (Chris Smith and eight
others) lands whole, on its own words.

**Lent by a bill, and worth a look:** the Digital Asset Market Clarity Act
(H.R. 3633, 41 speeches) is on our ground by its title's "central bank
digital currency" (area 7), the CBDC noise this document already notes;
the Do No Harm in Medicaid Act (H.R. 498, 21) is the rule working as
meant. The judge sees only speeches on their own words; a lent speech
takes its bill's score.

**Most often on our ground:** Schumer 37, Durbin 34, Thune 26, Grassley
17, Grothman 14, Merkley 14, Roy 13, Wyden 13. Leaders lead because they
speak most; it is a count, not a stance (5CA groundwork only).

**In the weekly.** `jobs/us-weekly.sh` runs it after every other collector
and before the judge and the edition, on whatever the job has left: at most
10 minutes on GitHub and 15 on the Mini, always keeping 30 for the judge
and 10 for the edition and transfers, so it cannot push either past its
limit (120 minutes, three hours). The backfill drains newest first at
three or four pages a second, so in production it takes some ten weeks at
10 minutes a week; a hand run with `--budget-seconds 6000` drains it at
once. Weekly upkeep is a sitting week's 300 to 400 pages, about two minutes.
`tools/coverage.py` watches `us_record_days` weekly (every run re-stamps
the days it lists; pro forma days keep coming in recess) and
`us_record_speeches` a month plus a month's grace.

**The edition** has a Floor debate section: this week's speeches on our
ground (member, party-state, day, bill, one line of the member's words or
the judge's why-line, the granule's link), the latest when the week was
quiet, and the members most often on our ground. A bill line says
"floor N": the Record's segments about or opening on that bill.

## The finding that shapes everything

**The English taxonomy mostly works in the US, but only if a vote is joined
to its bill.** `config/taxonomy.yaml`, unchanged, run over all 19,596 bills
and resolutions of the 119th Congress:

| Text matched | Bills with any area | On our ground (not 11) |
|---|---|---|
| Titles only | 1,006 | 468 |
| Titles + CRS subject terms + CRS summary | 1,321 | 650 |

On our ground by area (full text): abortion 175, free speech 124, parental
rights 122, prostitution and trafficking 90, freedom of religion 56, sex-based
rights 52, assisted dying 38, surrogacy and embryology 20, organ donation 15,
marriage 12, gender medicine 9, conversion practices 4.

**House roll calls are the trap.** The Clerk's vote record carries a
description line, but it is blank for most amendment and procedural votes.
Matched on its own text, the taxonomy found **9 of 676** House roll calls in
the 119th Congress. Joined to the bill record by bill number, it found **116
roll calls on 38 measures**. That is the Westminster hard rule again: key on
the bill ID, never the title. Here the vote often has no title at all.

**Recall, checked against Congress's own subject index.** The Congressional
Research Service tags every bill with subject terms. Against those tags:

- **Abortion: 72 of 72 caught. Human trafficking: 68 of 68. Pornography: 25 of 25.**
- **Sex, gender, sexual orientation discrimination: 29 of 66.** The misses are
  American names for things the taxonomy knows in British English.

### What it missed: American naming, not American issues

Each needs a US watchlist entry or a taxonomy decision (Christopher's call,
as with "pornograph*" in Canada):

- **Equality Act (H.R. 15, 218 cosponsors; S. 1503).** The US Equality Act
  adds sexual orientation and gender identity to the Civil Rights Act. It is
  the largest single miss. The UK term is "Equality Act 2010",
  so the US bill passes through.
- **Stop Comstock Act (H.R. 2029, 146 cosponsors; S. 951).** Comstock is the
  1873 law on mailing abortion drugs. Neither "Comstock" nor "mifepristone"
  is in the taxonomy, although "chemical abortion" bills matched on their
  summaries.
- **End Taxpayer Funding of Gender Experimentation Act (H.R. 2202, S. 977).**
  "Gender experimentation" and "gender transition" are not terms.
- **Children online:** Children and Teens' Online Privacy Protection Act
  (COPPA 2.0, S. 836), Kids Off Social Media Act (S. 278), Sunset Section 230
  Act (S. 3546). KOSA (S. 1748) and the SCREEN Act did match.
- **Girls' sports:** Fair Play for Girls Act (S. 74), Protection of Women in
  Olympic and Amateur Sports Act (S. 405). The flagship Protection of Women
  and Girls in Sports Act (H.R. 28, S. 9) did match.
- **Schools:** Say No to Indoctrination Act (S. 2251), Dismantle DEI Act.
  Whether DEI is our ground is a scope question, not a vocabulary one.
- **Life at Conception Act of 2026 (S. 3667)** missed while the House version
  (H.R. 722) hit. The House bill has a CRS summary and the Senate bill does
  not yet; the title alone carries no term. "Life at conception" and
  "personhood" belong in the term list.
- **Antisemitism Awareness Act (H.R. 1007, S. 558).** Not in scope today. The
  UK taxonomy carries anti-Muslim hostility under area 7; whether antisemitism
  sits beside it is a scope decision.
- Contraception bills (Right to Contraception Act and others) miss. Probably
  correct, but say so explicitly.

### What it caught that it should not have

Area 12 (trafficking) was noisy in the US: "human trafficking" appears in
almost every border and immigration bill (Kayla Hamilton Act, Secure America
Act, the FY2026 NDAA), so those landed in 12 when they are really area 11.
Guarded at taxonomy v1.18 (above). The
CBDC and encryption terms pull in crypto-market and telecoms bills (CLARITY
Act, a housing bill, a mobile-networks bill). Triage would score these low,
but area 12 needs a US guard.

## The omnibus problem (no Westminster equivalent)

**Most of the US fight on our ground happens as riders inside must-pass
bills**, not as standalone bills. Of the 38 voted measures, the heaviest are:

- **NDAA FY2027 (H.R. 8800): 21 roll calls**, almost all amendment votes, matched only
  on "chaplain*" in the bill's summary.
- **Appropriations and continuing resolutions:** H.R. 7148 (Consolidated
  Appropriations Act, 2026), H.R. 5371, H.R. 6500, H.R. 9770 (CR for FY2027),
  H.R. 1968, H.R. 8595, H.R. 7006, all matched on "abortion" (the Hyde
  Amendment language) or "religious freedom" in a 100-page summary.
- **H.R. 1, the reconciliation bill**, which carried the Planned Parenthood
  defunding provision. It matched on abortion and unborn, which is right, but
  it would match those words in any year.

So the bill-level match says "this omnibus touches abortion", which is
always true and never news. **What matters is which amendment was voted
on.** The roll-call XML names the amendment and its author ("Roy of Texas
Amendment No. 1") but not its purpose. The purpose text lives in the
BILLSTATUS amendment records (keyless), the Congress.gov API `amendment`
endpoint (keyed) and the House Rules Committee's amendment lists and
reports (rules.house.gov, keyless). Phase 1b above uses the first two.

This is the US equivalent of the EU lesson: match the division on its own
text, inherit from the parent bill only with care. Amendment-level matching
is a phase 1 requirement, not a refinement.

## What the US publishes

### House roll calls: works today, open, no key

- `clerk.house.gov/evs/<year>/roll<NNN>.xml`, one file per vote, about 95 KB.
  2025: 362 votes. 2026: 314 votes, the last on 16 September 2026.
  676 in all, which matches Congress.gov's count.
- **Every member's position in the same file**, with party and state at the
  time and the member's **Bioguide ID** (`name-id="A000370"`), the stable
  key across every US source. Party-at-the-time comes free, as in Canada.
- **Gotcha:** a roll number that does not exist returns **HTTP 200** with an
  error body (`Error sanitizing file "roll363.xml"`), not a 404. A collector
  that trusts the status code runs on for ever and stores error pages.
  Validate on `<vote-metadata>`.
- Also on Congress.gov as `/v3/house-vote/119` (beta), keyed, pointing back
  to the Clerk's XML. The Clerk is the primary source.

### Senate roll calls: built 9 October 2026, runs from CI only

**Resolved.** senate.gov refuses the laptop on every page with Proton VPN
OFF too (traffic straight through the home router), with curl and with
Python's urllib alike: an address block, not a VPN or UA one. GitHub's
runners get everything (the one-off `us-senate-probe.yml`). So the Senate
half of `tools/us_rollcalls.py` runs in the US weekly workflow; locally it
logs one gap per session and carries on. Its tests use real files that probe
saved (`tests/fixtures/us_senate/`).

What the Senate publishes, measured from CI: a menu per session (659 votes
in 2025, 256 in 2026 to 30 September) and one XML per vote with every
senator's position, party and LIS ID. Of the 915: **445 are nominations**
(judges, cabinet, en bloc packages) which only the Senate votes on; **190
link to a bill on our ground**, but about twenty of those are the same
shutdown-CR cloture vote taken again and again, which the edition must
fold. Unlike the House, a Senate amendment vote carries the amendment's
**purpose** ("To prohibit the use of funds..."), and the vote file carries
the bill's long title, so Senate votes classify on their own text before
the bill lends anything; an amendment vote stands on its purpose alone, as
a House one does (next section).

Positions are keyed on LIS IDs and mapped to Bioguide: sitting senators from
the crosswalk (all 100 carry one), former senators from the historical
crosswalk, fetched only when an unknown ID appears. An ID nobody knows is
dropped and recorded as a gap, never stored under a guess.

### Senate roll calls from the Congressional Record (30 October 2026)

senate.gov now answers GitHub's runners with a bot challenge as well (probe
of 30 October: a challenge at `vote_menu_119_2.xml`; GovTrack challenges
too), so the Senate half the Mini asks GitHub for has failed daily since 24
October and the store's last Senate vote was roll 256 of 30 September.
Never worked around.

`tools/us_senate_record.py` reads the same roll calls from the Congressional
Record on www.govinfo.gov, keyless and readable from the Mini. Each roll
call is printed in full in the granule where it happened ("[Rollcall Vote
No. 253 Leg.]", YEAS--53 and the surnames, NAYS--47 and the surnames), and
the Daily Digest's Senate section says how many were taken that day, the
last one's number and their pages ("Record Votes: Four record votes were
taken today. (Total--256) Pages S5199-S5200, S5241"). So a day costs the
MODS and the Digest, plus the granules on those pages when a vote is
missing. A roll call is stored only when every list holds the number its
heading gives and the yeas and nays match the clerk's tally; each surname
must match one senator (the state is printed where two share it, "Scott
(FL)"), else that name is a gap. Rows carry `record_source = 'crec'`, the
same division key as senate.gov's, and the Record's own words for the
question and result; `pull_senate` replaces them with senate.gov's file
when that answers again. Runs in `jobs/us-weekly.sh` every week after the
Congress step. Fixtures: `tests/fixtures/us_senate_record/`.

**Second fallback: watch.vote (31 October 2026).** Roll calls of the current
session that neither senate.gov nor the Record gave are read from
watch.vote's documented public API (`/api/public/v1/votes`, newest first,
then `/votes/{id}/positions`), keyless at 100 requests per 15 minutes and
paced at one per 10 s, at most 8 list pages and 25 roll calls a run. Its
positions carry Bioguide IDs, so nothing is matched by name; a roll call is
stored only when every position is Yea/Nay/Present/Not Voting and their
count is the total given. Rows carry `record_source = 'watchvote'`; senate.gov
replaces them like the Record's. watch.vote's terms (section 4) bar
systematic scraping and redistribution, so it is a narrow last resort, not a
bulk source: if it is ever needed for more than a few votes a week, ask for
an API key and their permission first.

### Senate amendment purposes: the House rule, both chambers (9 October 2026)

A Senate amendment vote names its amendment's purpose in the vote file
itself (`<amendment_purpose>`, repeated as the vote's document text), so it
needs no second source: `parse_senate_vote` stores it in the same fields as
the House (`amendment_text`, `amendment_key` '119/samdt/4236',
`purpose_source` **'senate-vote'**), which the edition, the judge and the
5CA readings already read. The vote on the amendment, a motion to table it,
to waive the Budget Act against it, cloture on it and a point of order on
it all carry the amendment's purpose and stand on it. `--reclassify` fills
the rows stored before this from their stored description (title |
purpose | purpose); a description that is not that shape gives no text.

Still inheriting, in both chambers (`us_store.has_own_purpose`): an en
bloc or multi-amendment vote ("Amdts. Nos."), and a purpose that names no
subject: **"In the nature of a substitute."** (the whole bill, rewritten:
the One Big Beautiful Bill's, every appropriations substitute), the
Senate's tree-filling placeholder **"To improve the bill."** and a bare
**"To strike section 2019."** No House row carries one of these, so no
House vote changes. Cloture on a bill (the shutdown CR's thirteen cloture
votes on H.R. 5371, the seven on H.R. 7147) has no amendment and inherits
as before; folding the repeats is the edition's job.

**Measured on a scratch copy of the store** (the 915 stored Senate votes of
the 119th, reclassified at taxonomy v1.20 before and after; no fetch):

- **171 Senate amendment votes; 170 carry a purpose** (one waiver vote has
  "No Statement of Purpose on File."); **148 now stand on it**, 22 are
  substitutes or placeholders and keep inheriting.
- **Senate votes on our ground: 188 before, 112 after.** All 76 that left
  were amendment votes that had only inherited: S. 2, the Secure America Act (22), H.R. 1 (19),
  S. 2296, the NDAA FY2026 (9), H.R. 4, the rescissions package (8),
  H.R. 3944 (7), H.R. 7148 (6), H.R. 1968 (4), H.R. 5371 (1).
- **Areas that stop being inherited** (vote-area pairs): parental rights
  and education 61, abortion 54, sex-based rights 19, civil liberties 16,
  assisted dying 5, surrogacy 1. Two amendment votes keep an area on their
  own purpose: Duckworth's IVF reserve fund (S.Con.Res. 7, surrogacy and
  embryology) and the reserve fund extending the ban on Medicaid payments
  to abortion providers (S.Con.Res. 33, abortion). House roll calls
  unchanged (84).

**Real votes that drop out because the taxonomy misses the Senate's
wording** (listed, the taxonomy not edited; Christopher's call):

- Senate 2025 vote 356 (H.R. 1): "a deduction for expenses of **home
  educators**" (parental rights and education).
- Senate 2025 vote 358 (H.R. 1): "eliminate a program of qualified
  elementary and secondary education **scholarships for public, private,
  or religious schools**" (parental rights and education; school choice).
- Senate 2025 vote 402 (H.R. 4): "strike the rescission of funds
  appropriated for Global Health programs, including **family planning and
  reproductive health**" (abortion: the overseas family planning money).
- Borderline, for a reading: 2025 vote 512 (S. 2296), the Epstein
  documents (trafficking?), and 2026 vote 148 (S. 2), limits on
  contributions to Super PACs (free speech?). The two voter-ID votes
  (2026 votes 144 and 151) and the migration-only votes are not ours.

**Done at taxonomy v1.21** (Christopher, 9 October 2026: "add the three
terms"): "home educator*" (tier 1) and "secondary education scholarship*"
(tier 2) in area 6, "family planning" (tier 2) in area 1, with home school,
school choice, the scholarship granting organizations and "reproductive
health service*" beside them (docs/keyword-taxonomy.md has each term's
measured effect; bare "reproductive health" and "religious school*" were
rejected as noise). All three votes stand on their own purpose again: vote
356 area 6, vote 358 area 6, vote 402 area 1. Measured on a read-only copy
of the published store with each Senate purpose filled as `--reclassify`
fills it: Senate votes on our ground 112 to 115; House roll calls 84 to 85
(2026 roll 269, the NDAA amendment for a military school-choice pilot);
US bills on our ground 759 to 782; 6 Federal Register documents gain an
area (the IRS scholarship tax credit rules, the National School Choice Week
proclamations, a TANF clean-up rule naming family planning). The borderline
votes above are untouched.

### (Superseded) Senate roll calls: blocked from the laptop

`senate.gov` returned **403 Access Denied on every page, including the
homepage**, with our honest UA and with curl's default. It is a network
block, not a UA filter. The Canada probes ran through Christopher's Proton
VPN, which is the likeliest cause. **Re-test from GitHub Actions** before
deciding anything. The source, when reachable, is
`senate.gov/legislative/LIS/roll_call_lists/vote_menu_119_<session>.xml`
(every vote of a session in one call) plus one XML per vote. Congress.gov
has no Senate vote endpoint (`/v3/senate-vote` is 404).

The Senate matters: the Born-Alive Act (S. 6) and the girls' sports bill
(S. 9) both died there on cloture this Congress.

### Bills: works today, open, no key (bulk) or keyed (API)

- **GovInfo BILLSTATUS bulk XML**, one zip per bill type:
  `govinfo.gov/bulkdata/BILLSTATUS/119/hr/BILLSTATUS-119-hr.zip`
  (32 MB for House bills; all eight types are about 54 MB). Each record has
  titles (official, short, popular), **CRS subject terms**, **CRS
  summaries**, sponsor, cosponsors, actions and committees. That is much
  richer than LEGISinfo, whose summaries were empty.
- **Congress.gov API** (`api.congress.gov/v3`): bills, amendments, committee
  meetings, nominations. 19,602 bills in the 119th. Needs an api.data.gov
  key. `DEMO_KEY` answers but allows **10 requests an hour**, so a real key
  is needed. It is free and issued instantly by email; Christopher should
  request it himself.
- **Bill text:** GovInfo BILLS collection, XML. Body matching as
  `src/eudoc.py` does it would work directly, with no PDF step.

### Members: works today, open, no key

`unitedstates.github.io/congress-legislators/legislators-current.json`:
539 current members (House 221 R, 217 D, 1 I; Senate 53 R, 45 D, 2 I), each
with Bioguide, LIS (Senate vote ID), GovTrack, OpenSecrets, Wikidata and
other IDs. It is a volunteer project, but it is the standard crosswalk and
the Bioguide IDs come from Congress. Use it for identity, not for votes.

### Floor schedule and committee meetings: built 9 October 2026, no key

The What's On equivalent. `tools/us_schedule.py` reads what is SCHEDULED
from today to the Sunday after the coming Monday (a Friday run: ten days)
into `us_schedule` (one bill at one event, keyed on the bill key and joined
to `us_bills` for areas and scores), `us_meetings` (every committee meeting,
with or without a bill) and `us_schedule_weeks` (what each source answered
for each week asked). The edition prints it as **Coming up**, after the
dates that matter. Run from `jobs/us-weekly.sh` after the bills and before
the edition. Sources, all keyless:

- **House floor:** `docs.house.gov/billsthisweek/<yyyymmdd>/<yyyymmdd>.xml`,
  the Majority Leader's list for the week, by WEEK only (it never says which
  day). A week the House is out answers **404**, read as "no list", not a
  failure. `docs.house.gov/floor/` names the latest week posted; when no
  week ahead is listed, that list is read again so the edition can say when
  the House last scheduled business, and the table keeps moving in recess.
- **House committees:** the repository's day pages
  (`Committee/Calendar/ByDay.aspx?DayID=<mmddyyyy>`), then each meeting's
  page for its kind, its status (rescheduled, postponed, cancelled) and its
  "Text of Legislation". The week view is NOT complete (14 meetings for the
  week of 14 September against 17 on the 16th alone). The "Meeting XML" is a
  postback, and on the one markup tried its `<legis-num>` dropped the bill
  type on half the bills ("10355" for H.R. 10355), so the page is read.
- **Senate committees:** `senate.gov/general/committee_schedules/hearings.xml`,
  with the bills each meeting takes as `<AssociatedDocument>` (`PN`, a
  nomination, is left out).
- **Senate floor:** `senate.gov/legislative/schedule/floor_schedule.htm`, the
  next sitting only ("Convene at 3:00 p.m."), rarely with a bill.

**senate.gov refuses the laptop** (403, as for the roll calls) and answered
the `probe-hosts` workflow from GitHub on 9 October. So the Senate half runs
in the Senate-only GitHub run the Mini asks for (`--senate-only`, in the
same branch of `jobs/us-weekly.sh` as the Senate votes); locally it logs one
`[gap]`, marks the weeks `refused`, and the edition says the Senate was not
read. A refusal never overwrites a week an earlier run read. The Senate
fixtures of the week of 14 September are senate.gov's own files as the
Internet Archive saved them that morning; the recess ones came from the
probe workflow.

Each scheduled bill is classified on its OWN line too (`own_areas`): the
floor item's text, the House legislation entry, the Senate document
description. Never the meeting's title, which would lend one bill's words to
every other bill on the agenda (the first build gave all ten bills of a
Senate Commerce markup "free speech" because one of them was the JAWBONE
Act).

**Measured, week of 14 to 18 September 2026** (the last the House sat; live
for the House, fixtures for the Senate, joined to the real store):

| | Listed | Bill rows | On our ground |
|---|---|---|---|
| House floor list | 78 items (3 categories), every one naming a bill | 78 | 2: H.R. 7834 Safe Cloud Storage Act, H.R. 9086 Foreign Service Modernization Act |
| House committee meetings | 41 (30 hearings, 9 markups, 2 meetings) | 118 | 0 |
| Senate committee meetings | 17 (13 hearings, 4 business meetings) | 39 | 1: the Commerce markup taking S. 4749, the JAWBONE Act |

Every one of the 235 bill rows joined a bill already in `us_bills`. The
week took 47 requests and 11 seconds. **Live, 9 October 2026** (into a
scratch copy of the store): no list for the weeks of 5 and 12 October (404),
no House committee meeting on any of the ten days, the 14 September list
read again, and the House committee week of 14 September read once as a
seed (a first run in recess would otherwise leave `us_meetings` empty for
weeks, which the coverage watch reads as a wipe); Senate one gap.

Watched by `tools/coverage.py`: `us_schedule_weeks` weekly (a row per week
asked, every run), `us_schedule` weekly with a week's grace, `us_meetings` a
month plus a month's grace (the House posts no meeting in recess). The step
stamps its own heartbeat, `US schedule`, which excuses the empty tables
until its first run.

### Congressional Record (debates): built, keyed (phase 3a, above)

GovInfo `CREC` collection: one package per day (35 issues since
1 September 2026), split into granules per speech segment, with speakers
tagged. It is the Hansard equivalent for debate packs. Its listing needs the
api.data.gov key; the day metadata and the pages do not.

### Federal Register: works today, open, no key

`federalregister.gov/api/v1/documents.json`. This is the executive side
(rules, proposed rules, executive orders, comment periods), the equivalent
of gov.uk consultations. Phrase counts since 20 January 2025: "religious
liberty" 31, "abortion" 28, "gender-affirming" 9, "parental rights" 11,
"pornography" 12. "Euthanasia" (13) is animal welfare and noise. In the US,
much of our ground moves by executive order and agency rule, not statute.

Regulations.gov (comment dockets) needs the same key. It answered with
`DEMO_KEY`.

### Supreme Court: reachable, HTML

`supremecourt.gov/opinions/slipopinion/25` lists the term's opinions as PDF
links (75 on the page). It is a scraper, as the SCC collector is.

### Not available

- **Petitions:** none. The White House's We the People site is gone and
  Congress has no petition system. No equivalent of the e-petitions section.
- **Written questions:** none. Members write letters, which are not
  published centrally. No equivalent of PQs or WMS.

## What a US edition would look like (proposal)

Westminster's sections map as follows: bills (BILLSTATUS), divisions (House
roll calls, Senate when unblocked), debates (Congressional Record), What's
On (floor schedule plus committee meetings), consultations (Federal Register
comment periods). No PQs, no EDMs, no petitions. Add an **executive actions**
section (executive orders and agency rules), which Westminster does not need. (Built 9 October 2026, with a Supreme Court section.)

**The 5CA translates.** Every member has a Bioguide ID, every House vote
carries positions and party-at-the-time, and cosponsorship is a strong
signal Westminster lacks: H.R. 7 (No Taxpayer Funding for Abortion) has 128
cosponsors, H.R. 15 (Equality Act) 218. Cosponsoring is a public, recorded
position, so it can sit just under a vote in the evidence hierarchy.

## The judge: the session judge by default (9 October 2026)

**The free session judge is the default route** (Christopher, 9 October
2026: "Switch US, Ireland and Australia scoring to the free route"):
`jobs/us-session-judge.sh` on the Mac Mini, **Fridays 19:30 London** after
the weekly, has Claude Code on the work subscription score up to **150**
pending items, 25 to a session, newest first, through
`tools/us_triage.py --queue-out / --queue-in` (plan allowance, no API spend),
then rewrites the week's edition with the scores (no DM). It takes exactly
what the API judge would: bills, roll calls on their own text (with the
amendment's purpose), Federal Register documents, the Court, Record speeches
on their own words and state bills that moved in the last 30 days, in the US
frame. See docs/mac-mini.md, "Session judges".

**`US_JUDGE`, the paid API judge inside the weekly, is the alternative and
is off** (it scored the first backlog, 845 items, on 9 October 2026). The
weekly keeps its gated step. `US_RESCORE` (the weekly's `rescore` input)
stays with the paid path: it runs only when `US_JUDGE` is on.

**Why 150.** Measured on the published store of 9 October 2026: nothing
pending (the API judge had scored all 845 items on our ground: 746 bills,
25 roll calls, 54 Federal Register documents, 20 Court items); by date, some
5 new bills, 1 to 2 executive actions and a vote or two a week. The new
sources are not yet in the published store: the Record's backfill holds
1,083 speeches on their own words (about 12 a week across the Congress, 20
to 25 in a sitting week) and lands over its first ten weeks at about 100 a
week; state bills that moved in 30 days were 107 on 9 October (about 25 a
week out of session, far more from January). So a week is 50 to 65 items,
and 150 covers it with room for the Record's backfill. In the states'
session the newest 150 go first and the rest wait, disclosed; raise
`SESSION_JUDGE_MAX` in the plist then.

## The weekly schedule

`.github/workflows/us-weekly.yml`: Friday 10:00 UTC, retry 12:00 (06:00 in
Washington, after Thursday's votes). Members, all bills (the BILLSTATUS zips
are re-read whole), new House roll calls, new Senate votes, the week ahead. Watched by the
failure alert and `tools/coverage.py` (bills and members weekly; votes a
month plus a month's grace, because the House cast no vote between
16 September and the midterms). A hand dispatch can reclassify first.
**It runs only once merged to main**: GitHub schedules from the default branch.

## The same-day vote brief (built 9 October 2026, branch `vote-briefs`)

Parity with the UK Division watch (Christopher: "start the same-day vote briefs"). `tools/us_division_brief.py` (rules and rendering in `src/vote_brief.py`), `jobs/us-division-watch.sh`, `.github/workflows/us-division-watch.yml` (`US_DIVISION_WATCH`), `ops/launchd/net.citizengo.parlmonitor.us-division-watch.plist`. No store.

- **House.** The Clerk has no index and answers 200 for a roll that does not exist, so the newest roll is found by bisection (about ten small requests) and the walk goes down from it to the start of the window (two days). Each roll in the window is archived. A vote is classified exactly as `us_rollcalls.classify_division` does, with the bill's areas from that bill's own BILLSTATUS file on GovInfo (`bulkdata/BILLSTATUS/<c>/<type>/BILLSTATUS-<c><type><n>.xml`, keyless, a few KB), which also carries the House amendments and the rolls they were voted on. BILLSTATUS lags the floor by days, so a same-day amendment vote's purpose comes from Congress.gov when `CONGRESS_API_KEY` is set; otherwise the brief says the purpose is not published yet and the vote keeps its bill's areas.
- **What it says.** Chamber and roll, date, measure, question, the Clerk's result word, the tally, the party split, what matched (`amendment`, `own text` or `bill only`, with the areas and terms), the amendment's purpose, the full name lists by position, links, and the 5CA reading's STATUS for that key in `config/us_stance.yaml` ("reading awaiting sign-off" while it is a draft). Never a direction, never a verdict.
- **Schedule, from measurement.** The 314 House roll calls of 2026 (to 16 September): votes Monday evening to Friday; the last vote of a sitting day fell 00:00-01:00 London on 17 days, 21:00-24:00 on 28, 15:00-16:00 on 9 getaway days, 02:00-04:00 on 5. The Wayback Machine caught rolls 243 and 293 live 42 and 54 minutes after the gavel (the crawler is the limit, not the Clerk). Slots: 22:40 London Mon-Fri, 01:40 and 04:40 London Tue-Sat, the Mac Mini first, GitHub the gated backup.
- **The Senate: its half runs on GitHub only.** senate.gov refuses the Mini's network (403 on 9 October 2026, as the laptop) and answers GitHub's runners, and the Mini's gate would skip a GitHub backup it did not need, so the Senate half is its own UNGATED job in the same workflow (`senate`, crons `50 0,3 * * 2-6`, 00:50 and 03:50 UTC Tue-Sat, after the Senate's evening votes). One menu request per session dates every vote; each vote in the window is read from its own file, whose amendment purpose is part of its own text. About ten Actions minutes a week. The weekly still collects every Senate vote for the edition; the watch only adds the same-day brief. If senate.gov ever refuses GitHub too, the job fails loudly (alert) and the weekly remains the record. **It did** (late October 2026; the job failed daily from 27 October), so on 6 November 2026 (Chris, "Yes") the cron went and the Mini briefs Senate votes from the Congressional Record after the House half: `tools/us_division_brief.py --chamber senate --source record`, the Record parser of `tools/us_senate_record.py`, a five-day window (the Record prints a day's votes the next day), surnames matched to congress-legislators' sitting senators, a vote whose lists do not add up never briefed. The `senate` job stays for a hand dispatch.
- Dry run of 9 October 2026 (House not sitting since 16 September, so a window from 14 July): 79 roll calls read, 10 on our ground, among them the three NDAA amendment votes the 5CA drafts name (266, 267, 268), each matched on its amendment purpose and shown as "reading awaiting sign-off".

## Proposed phasing

1. **Phase 1: House roll calls, bills, members.** `tools/us_rollcalls.py`
   into `us_members`, `us_bills`, `us_divisions`, `us_votes`, with the schema in
   `src/us_store.py` (the Canada pattern, kept out of `src/db.py`). Bills from
   BILLSTATUS bulk, matched on titles + CRS subjects + summary. Divisions keyed
   to bill IDs (`119/hr/28`), never titles. A `config/watchlist-us.yaml` with the
   misses above.
2. **Phase 1b: amendment purposes (built 9 October):** BILLSTATUS first,
   keyless; the Congress.gov key, when present, fills the lag.
3. **Phase 2: Senate votes and the week ahead (floor lists, committee
   meetings; both built 9 October)**, then the **Federal Register**.
4. **Phase 3: Congressional Record** (3a, floor speeches on our ground:
   built 9 October) and the US 5CA (votes, cosponsorships, and the
   per-member speech count 3a already keeps).
5. **Phase 4: state legislatures, in blocks.** See below.

## The Elections page (29 October 2026, branch `us-elections`)

Chris, 29 October 2026: the US gets the Elections page Canada got on 28 October (PR #513), in the UK's layout (`src/us_elections_page.py`, dispatched from `src/country_elections_page.write`; the sidebar's "Elections" entry appears when the page exists). Five days before the midterms.

- **Sources** (`tools/us_elections.py`, a US weekly step, two requests): the House Clerk's vacancies page (`clerk.house.gov/Members/ViewVacancies`; robots.txt answers 404, so no rules): every seat vacated in the current Congress with the reason and day, the member who left, and either the successor ("Succeeded August 25, 2026" is the special election's day; "Oath of Office on September 01, 2026") or the special election to come ("Date TBD", or its date). congress-legislators' `legislators-current.json`: every sitting member, each senator's class and term end, and appointees' `end-type: special-election` (Ohio and Florida in 2026). `config/us_elections.yaml` (by hand): the statutory rule (2 U.S.C. 7; 2 U.S.C. 1 for the Senate), 5 November 2024, 3 November 2026 and 7 November 2028, the Senate class each elects and the day each new Congress meets (the Twentieth Amendment). uscode.house.gov answered 404 to the section URLs tried from the Mini, so the statute was not re-read; the dates were checked against the rule.
- **Stored in `us_elections`**: kind `general`, `house-vacancy`, `senate-seat`, `house-seat` (the seats replaced whole by each complete read).
- **The page**: Coming up (the general election, the 435 House seats and the Senate seats up; each vacant House seat with its special election's day or the Clerk's "Date TBD" and the party that last held it, from `us_members`); the Senate seats up, class by class, appointees' specials marked; Recent results (the Congress's special elections, successor against predecessor, hold or gain where the store has both parties, the oath); the House and the Senate at a glance (each class's next election and seats by party now).
- **When the polling day passes**: the general election moves to Recent results as "held", with "Results are not yet certified ... this page reports no winner" until the new Congress meets (3 January 2027); the next general election (7 November 2028) becomes the one coming up. No winner is ever stored from this step: the members elected reach the store through the Clerk's roll and congress-legislators.
- **Measured from the Mac Mini, 29 October 2026**, into a scratch store: 13 vacancies in the 119th Congress (11 filled by special elections, 2 awaiting one: Florida's 20th and Texas's 23rd, both "Date TBD"), 100 Senate seats (35 up on 3 November 2026: class 2's 33 and the Ohio and Florida specials), 439 House seats held (433 voting and 6 non-voting), 3 general elections, no gap. The page is 52 KB.

## Dates that matter

- **3 November 2026: midterm elections.** Every House seat and a third of the
  Senate. The House has not voted since 16 September.
- **Lame duck, mid-November to December 2026.** FY2027 funding (the CR,
  H.R. 9770, is the vehicle) and the FY2027 NDAA (H.R. 8800) are the
  must-pass bills where riders on our ground will be fought.
- **3 January 2027: the 119th Congress ends and every pending bill dies.**
  All 19,596 bills and resolutions fall at once. This is a prorogation fall
  on a two-year cycle: a bill is dead when its Congress ends, whatever its
  last action says (built: see the rollover below).
  Bills are re-introduced in the 120th under new numbers, so the watchlist
  must be keyed per Congress, with the short title as the link between
  versions.

### The rollover (built 9 October 2026)

- **The current Congress is a date.** `us_store.congress_on(day)`: Congress
  n sits from 3 January of 1789 + 2(n - 1), so the 120th from 3 January
  2027; session 1 in the odd year, 2 in the even. 1 and 2 January 2027 are
  still the 119th. Nothing hard-codes 119 any more: `us_rollcalls.py`
  defaults to it, and `jobs/us-weekly.sh` reads
  `us_rollcalls.py --print-congress` ("119 2 -") for the Congress, the
  session and the Senate menu (`vote_menu_<congress>_<session>.xml`).
  `tools/us_schedule.py` derives the Congress the same way for the bill
  numbers it reads off the week-ahead pages.
- **The old Congress is finished off.** For the first 45 days of a new
  Congress `--print-congress` names the previous one ("120 1 119") and the
  job collects it first, every week: its bills' final statuses in
  BILLSTATUS (a bill presented before 3 January can be signed after it),
  any late roll calls, and their amendment purposes. A gap there does not
  stop the current Congress's run.
- **The edition shows the fall.** Once a Congress has ended, its bills not
  enacted are "Fell with the 119th Congress", never pending: they leave
  the live and committee lists, the header and the countdown move to the
  120th, and for 60 days a top line and a "Fell with the 119th Congress"
  section (most-backed 15) count them; the DM says so too. A simple
  resolution agreed to in its chamber is finished business, not a fall,
  and no longer counts as pending either (740 pending on 9 October became
  727 that can actually fall).

## The Constituencies pages (29 October 2026, branch `us-constituencies`)

Chris, 29 October 2026: the US gets the Constituencies pages Canada got on 28 October (PRs #514, #518): `/us/constituencies.html` (map, hemicycle, panel, table; Party or Margin colouring; the Census regions as tabs) and a page per district (`/us/constituencies/florida-20.html`), built by `src/us_constituencies.py` from the UK page's parts.

- **Boundaries**: the Census Bureau's cartographic boundary file of the 119th Congress's districts, 1:500,000 (`cb_2024_us_cd119_500k.zip`, public domain, fetched from the Mini), read in pure Python by `tools/fetch_boundaries.py --us` (already longitude and latitude; simplified topology-aware as Canada's, about 1 km; the Aleutians moved west of -180) into `data/geo/us-cd.geojson`: 441 areas (435 districts and the six delegates), 1.06 MB. The 1:20,000,000 file was too coarse for city districts.
- **Sources** (`tools/pull_us_seat_results.py`, a US weekly step, and once at deploy while the store has none): the House Clerk's `MemberData.xml` (each seat's member or vacancy; the Clerk codes American Samoa AQ, stored as AS) into `us_house_roll`; congress-legislators' current (weekly) and historical (once) files, every House term since 1789 by state and district number, into `us_seat_terms`; the FEC's "Federal Elections" spreadsheets into `us_seat_results`, read once per cycle (2016, 2018, 2020, 2022 have an .xlsx; 2024 has only a candidate list on 29 October 2026, so the step looks for it on the FEC's index each run; older cycles are .xls or print layouts and are not read). www.fec.gov's Crawl-delay 10 is honoured. MIT Election Lab (WAF challenge) and Wikipedia are not used. A candidate on several party lines is one row (the FEC's combined total, under the major party).
- **A district number is not a place**: every page says the results and members for a number are for the ground it covered then (the 2010s lines to 2020, the 2020s lines from 2022, some redrawn since).
- **Measured from the Mac Mini, 29 October 2026**, into a scratch store: 441 seats on the roll (2 vacant), 41,545 House terms (2,523 current, 39,022 historical), 5,332 FEC results (2016: 1,359; 2018: 1,343; 2020: 1,351; 2022: 1,279), no gap, 75 seconds. Pages: the index 328 KB, a district page about 56 KB (441 pages, 24 MB in all), plus the 1.06 MB boundary file.

## State legislatures: all 50 (decided 9 October 2026, built the same day)

**Built: see docs/us-states-scope.md** for the measured numbers (the key's
tier is the default 10 a minute and 250 a day; the per-session bulk files
turned out to be open and keyless, so a first read of all fifty is two keyed
requests and about 16 minutes; a weekly read 65 requests in recess). What
follows is the note written before the key existed.

Christopher wants all 50. That rules out one scraper per state as a first
step: fifty sites, most part-time, each with its own format. The route is an
aggregator, probed 9 October 2026:

- **Open States / Plural Policy** covers all 50 (plus DC and Puerto Rico)
  in one schema: bills, actions, sponsors, votes, people.
  - People: `data.openstates.org/people/current/<state>.csv`, **open, no
    key** (Texas: 117 KB).
  - Bills and votes: API v3 (`v3.openstates.org`) **needs a free API key**
    (403 without one), tied to an account.
  - Bulk per-session downloads (`open.pluralpolicy.com/data/`) sit **behind
    a login**.
  - So Christopher (or the team) needs to create the account. Claude cannot.
- **LegiScan**: the API needs a key, and the site answered our probe with a
  Cloudflare bot challenge. Not built on, per the Canada rule on bot
  detection.

Open questions before building: the API key's rate limit (to be read from the
account page, not guessed) decides whether one weekly run can cover 50
states or has to rotate through them in blocks; and the vote coverage of
part-time legislatures needs measuring per state. The original idea of
blocks still applies to the build order, if not to the scope:



As in Canada, much of the ground is state-level: abortion law since Dobbs,
gender medicine for minors, school policy, assisted dying (legal in about a dozen
jurisdictions). Possible build orders:

- **By issue salience:** states with live fights on our ground first.
- **By session calendar:** most legislatures sit January to spring; Texas
  meets in odd years only. A block that sits in 2027 is worth doing first.

## Open questions for Christopher

1. ~~Who reads it?~~ Own edition, to Christopher alone for now (decided
   9 October): a Slack DM, and he owns the Asana task.
2. **The Congress.gov / api.data.gov key.** Free and immediate, but it should
   be requested in his name or the team's. Phase 1b no longer needs it (it
   only closes BILLSTATUS's lag); the Congressional Record (built) and
   Regulations.gov still do. It is in config/secrets.yaml, wrapped in
   backticks: the code now strips them, but the file and the GitHub and
   Mini copies are worth checking.
3. ~~Taxonomy~~: shared list, merged into the areas (decided 9 October; v1.17).
4. **Scope:** DEI, antisemitism, contraception. In or out?
5. ~~Executive actions~~: yes, with the Supreme Court (decided and built
   9 October 2026).
6. ~~Senate~~: built 9 October; collected from CI, where senate.gov answers.
7. ~~Which state block first?~~ All 50 (decided 9 October), via Open
   States; built 9 October (docs/us-states-scope.md, which has its own open
   questions).

## The day, not only the week (20 October 2026, branch `gaps-anglo`)

`tools/us_schedule.py` dates House floor items by the Majority Leader's
weekly schedule (majorityleader.gov), reads the Clerk's next sitting
(clerk.house.gov/floor/<date>.xml), and the Senate's next sitting and
program from govinfo's Congressional Record Daily Digest, which answers the
Mini where senate.gov does not. Details: docs/country-parity-handover.md,
last section.

## The Congressional Record without a key (21 October 2026, branch `speeches-questions`)

`us_record_speeches` was empty because the Mac Mini has no congress_api_key (it is a GitHub secret and a laptop secret only): every Mini run logged "no congress_api_key: the Congressional Record step skipped". Without a key the days are now listed from GovInfo's keyless CREC sitemap (`www.govinfo.gov/sitemap/CREC_<year>_sitemap.xml`, named in its robots.txt; one <url> per day with its lastmod); the metadata and pages were always keyless. **Measured live** on a scratch copy of store sha 4432bac27535: 25 days from 1 September to 19 October, 1,547 speech granules, 2,043 member speeches, **62 on our ground** by 49 members, 0 gaps.

## Parity for the leaders: the secondary legislation block and CRA receipts (23 October 2026, branch `leaders-pq-secleg-us`)

Chris, 23 October 2026: bring the US to the UK's "Secondary legislation with scrutiny stages" and its edition block, per the UK Parity audit of 21 October.

- **The edition's block.** `tools/us_monitor.render_edition` passes `secondary_leg_blocks()` to the countdown assembly (`src/monitor_countdown.assemble(extra=...)`), so the US edition prints the UK-style "Secondary legislation" table (`src/country_countdown.secondary_leg_block`): the rules on our ground that moved in the week, then those still live (a comment period running, or a step in 92 days), each with its procedure and status from its recorded steps. Measured on store f71c0c8b0384: 8 rows (child welfare reporting and the scholarship tax credit with comment periods open to 4 November and 1 December, the hospice wage index, the Title IX recodification, ...).
- **Received by each House (the CRA window's start).** `src/us_cra.py`, run by `tools/us_record.py` after the speeches: each Record day's "EXECUTIVE COMMUNICATIONS, ETC." (House) and "EXECUTIVE AND OTHER COMMUNICATIONS" (Senate) granules (keyless GovInfo; three requests a day, 30 days a run, each day once: `us_cra_days`) are parsed into `us_cra_receipts` (EC number, title, date received, sender, committee). `src/secondary_leg_sources/us.py` adds a `laid` step for that House to a stored rule whose title matches exactly (folded), never before the rule's first step. The CRA's own clock (days of continuous session, Senate session days) is still not printed anywhere we read, so no deadline is invented. Measured on a copy of the store: 14 Record days (21 September to 19 October, 42 requests), 299 rule communications (92 House, 207 Senate; 297 with a title and date), 190 joined to stored rules, 1 of them on our ground (the Title IX recodification, received in the Senate on 30 September). The rest of the 119th Congress is read 30 days a run.
- **Written questions: not applicable.** Congress has no written-question procedure: members write letters to agencies, which are not published by either House, and questions for the record are printed (if at all) months later inside hearing transcripts with no answer date or index. Nothing is built; the US has no questions page.

## The Ministers page: the Cabinet and the party leadership (29 October 2026, branch `us-ministers`)

Chris, 29 October 2026: the US gets the Ministers page Canada got on 28 October (PR #512), in the UK's layout (`src/country_ministers_page.py`, `BUILDERS['us']`, drawn by `src/us_ministers.sections`), linked in the sidebar as "Ministers & departments" when the page exists.

- **Sources** (`tools/pull_us_ministers.py`, a US weekly step, three requests): the White House's Cabinet page (`www.whitehouse.gov/administration/cabinet/`; robots.txt disallows only `?s=` searches), read for each card's name and title headings only: the cards' biographies name spouses and children and are never read. congress-legislators (public domain, a documented source): `executive.json` for the President and the Vice President in office, with their term's dates, and `legislators-current.json` for each chamber's `leadership_roles` (Speaker, President pro tempore, the leaders and whips, the conference and caucus officers), with their start dates. Stored in `us_gov_posts` (kind `executive`, `cabinet`, `leadership`); the White House gives no dates, so its changes are snapshot diffs (first_seen / gone_seen, the first read the baseline), as the UK's gov_posts and Canada's parliamentary secretaries.
- **No shadow cabinet.** The United States has none; each chamber's tab shows the majority and the minority party's leadership as party leadership, a role grouped by the party its title names (Bernie Sanders, an Independent, holds a Senate Democratic post and sits with the Democrats' leadership).
- **Senate confirmation dates: the hook, waiting for the key.** Congress.gov's `/v3/nomination/{congress}` lists each nomination's description ("Marco Rubio, of Florida, to be Secretary of State.") and latest action ("Confirmed by the Senate by Yea-Nay Vote. 99 - 0."). With `congress_api_key` / `CONGRESS_API_KEY` (read as `tools/us_rollcalls.congress_key` reads it; an X-Api-Key header, never in a URL, a log or a gap row) the step reads this Congress's and the last one's civilian nominations, 250 a page, and `us_ministers.match_confirmations` dates each Cabinet holder where one confirmed nominee has the holder's surname and the holder's title (a "Deputy Attorney General" is not the "Attorney General"). The Mini has no key yet: the step prints one line, records no gap, and the page says the dates will be added. Built and tested against the API's documented reply shape, not a recorded reply: check the first keyed run's log.
- **Measured from the Mac Mini, 29 October 2026**, into a scratch store: 2 executive, 21 Cabinet, 28 leadership posts, no gap. The page is 48 KB without member photos and 228 KB with the 28 leaders' photos embedded (the deploy's photo pack; Cabinet members outside Congress show initials).

## Congress back to 2010, both chambers (18 November 2026)

Chris, 18 November 2026: "get data on the federal level for all 50 states".
The store then held the current Congress in full (all 535 seats, every House
and Senate roll call of the 119th with positions, bills from the 118th) but
nothing older: House roll calls began in January 2023, Senate roll calls in
January 2025, floor speeches in July 2025.

- **House votes, 111th to 117th Congresses, and speeches since 2010**: the
  history plans `us:votes` (periods `congress-<n>`) and `us:speeches` were
  already built and READY, but the nightly drain had never reached them:
  `auto_keys` takes AUTO_LIMIT (12) plans a night, votes first and then by
  country code, and on 15 November it picked `br ch do ec es eu hr hu ie it nl
  pl`. They run by hand on the Mini (`HB_PLANS="us:votes us:speeches"`).
- **Senate votes, 2009 to 2024**: new periods `senate-<year>` of the same
  `us:votes` plan, `tools/us_senate_record.py --history`, from the
  Congressional Record on www.govinfo.gov (senate.gov refuses the Mini and
  GitHub). Names are matched against the senators in office on the day
  (`TermRoster`, from the congress-legislators current and historical files),
  with the term's party and state; a name that matches none or two is a gap,
  never a guess.
