# Australia: scoping the Federal Parliament monitor

Probed live on 9 October 2026, from the laptop. Every number below was
measured, not estimated; where a sentence rests on background knowledge
rather than a measurement, it says so. Federal Parliament only (House of
Representatives and Senate); the states and territories are scoped briefly at
the end. Phase 1, the edition and the judge are on main and scheduled
(Fridays; "The weekly schedule"); the week ahead is built on the
`au-week-ahead` branch and has run once into a scratch database.

## Decisions (Christopher, 9 October 2026)

Proposed on the US pattern and confirmed by Christopher on 9 October 2026.

- **Own edition.** Australia gets its own edition, not a section of another,
  and it **goes to Christopher alone** until it is good.
- **Shared English taxonomy.** `docs/keyword-taxonomy.md` and
  `config/taxonomy.yaml` are unchanged. Australian vocabulary the taxonomy
  lacks is proposed below for Christopher to approve; it has not been added.
  Named bills whose titles would miss are in `config/watchlist-au.yaml`,
  applied by bill ID.
- **Federal first.** House and Senate now; the six states and two territories
  later, where much of our ground actually sits (assisted dying, abortion,
  conversion practices, gender).

## Phase 1: built, 9 October 2026

`tools/au_rollcalls.py` into `au_members`, `au_offices`, `au_bills`,
`au_divisions`, `au_votes` and `au_hansard_files` (schema in
`src/au_store.py`, declared in `db.TABLES`, created by `db.init_db`). A live
run into a scratch database (`--db /tmp/au.db --raw-dir /tmp/au-raw`), the
whole of the 48th Parliament from its first sitting day, 22 July 2025, to
the last sitting before the probe, 17 September 2026:

| | Read | On our ground |
|---|---|---|
| Hansard day files (86 House, 72 Senate) | 158 | |
| Divisions (289 House, 996 Senate) | 1,285 | 73 (43 before the watchlist) |
| Member votes (41,540 Aye, 44,715 No, 8,496 Paired) | 94,751 | |
| Bills of the 48th named in the Hansard or the Register | 269 | 19 (6 before the watchlist) |
| Of those, became Acts (Federal Register of Legislation) | 144 | |
| Members of the 48th (150 House and 76 Senate sitting, 4 departed) | 230 | |

6.4 minutes, 31 MB of gzipped raw payloads, no gaps. Area 11 (migration) is
collated, never campaigned, and is not counted as our ground, as in the US.

- **Every vote is stored**, Aye, No or Paired, with the party of the office
  spell it was cast under. The positions come in the same file as the
  division, so there is no per-division fetch to save.
- **Votes inherit their bills' areas**; `own_areas` keeps the division's own
  match apart. 42 divisions on our ground matched on their own words only, 30
  only through a bill, and 1 both.
- **The APH's own member ID (PHID)** sits beside ours for 219 of the 226
  sitting members: the Parliamentary Handbook gave exactly one match on
  surname and electorate or state. The other 7 are left blank, never guessed.
- **The edition and the judge are built too** (below), and everything is
  scheduled: `jobs/au-weekly.sh`, the Mini-gated
  `.github/workflows/au-weekly.yml` and the launchd plist are on main (see
  "The weekly schedule").

## The finding that shapes everything

**The Parliament's own website refuses the laptop, and the Hansard carries
everything phase 1 needs anyway.**

www.aph.gov.au and parlinfo.aph.gov.au answer every request, `robots.txt`
included, with an **Azure WAF block page (403)**, with our honest UA and with
curl's default alike. That is where Bills Search, the bills digests, the
explanatory memoranda, Votes and Proceedings, the Journals of the Senate,
committee inquiries and submissions, the e-petitions and the sitting calendar
all live. It was not worked around: bot detection is never worked around in
this repo. GitHub's runners are refused too (run 37887925082, 9 October
2026; below); the Mac Mini probe is pending (docs/mac-mini.md), and the APH
Web Manager was emailed on 9 October asking for access.

The route that works is the **OpenAustralia Foundation's parse of the
official Hansard** (`data.openaustralia.org.au`, open, keyless, one XML file
per chamber per sitting day). It has three things the official Hansard XML
does not:

1. **Every division with every member's identity.** The official XML lists
   names only ("Aldred, M. R. (Teller)"); OpenAustralia resolves each to an
   office ID, each office to a person, and each office carries its party, so
   party at the vote comes free, as in Canada and the US.
2. **The Parliament's own bill ID on the debate** (`<bill id="r7532">`), so
   a division joins its bill by ID, never by title.
3. **Pairs**, which the Senate uses heavily (8,496 paired votes). The pairs
   list does not say which side each senator was on, so both are stored as
   Paired and no side is guessed.

### The taxonomy on Australian titles: it mostly misses

Bills are matched on their **titles only**: the explanatory memoranda and
bills digests are on the blocked site, and Australia has nothing like the
US CRS subject terms. `config/taxonomy.yaml`, unchanged, over the 269 bills
of the 48th Parliament: **6 on our ground** (area 11 aside). Every bill title
was then searched for some forty stems (sex, gender, relig, online, child,
hate, abort, surroga, dying, and so on) and every hit read by hand. That
found 13 more that are plainly ours and that no taxonomy term caught. They
are the watchlist:

| Bill | ID | Why the title missed |
|---|---|---|
| Human Rights (Children Born Alive Protection) Bill 2026 | r7511 | the term is the hyphenated "born-alive", on purpose |
| Sex Discrimination Amendment (Sex-based Rights) Bill 2026 | r7479 | "sex-based rights" names the area but is not a term |
| Sex Discrimination Amendment (Restoring Biological Definitions) Bill 2025 | s1463 | "biological definitions" |
| Anti-Discrimination Legislation Amendment (Sexual Orientation, Gender Identity and Sex Characteristics Discrimination Commissioner) Bill 2026 | s1499 | "gender identity" is not a term |
| Online Safety Amendment (Strengthening Enforcement for the Social Media Minimum Age) Bill 2026 | r7512 | "social media" is guarded and "minimum age" is not company |
| Social Media Minimum Age Repeal Bill 2025 | s1480 | as above |
| Criminal Code Amendment (Using Technology to Generate Child Abuse Material) Bill 2025 | r7347 | "child abuse material" is the Criminal Code's name for CSAM |
| Combatting Antisemitism, Hate and Extremism Bill 2026 | r7420 | "hate and extremism" |
| Combatting Antisemitism, Hate and Extremism (Criminal and Migration Laws) Bill 2026 | r7422 | matched only "migration" |
| Human Rights Bill 2026 | r7488 | a federal charter of rights |
| Online Safety Amendment (Broadening Adult Cyber Abuse Protections) Bill 2026 | s1487 | "Online Safety Amendment" |
| Online Safety Amendment (Fix Our Feeds) Bill 2026 | s1491 | as above |
| Online Safety and Other Legislation Amendment (My Face, My Rights) Bill 2025 | s1471 | as above |

Watchlist applied, the 19 bills on our ground by area (a bill can carry
two): free speech 9, sex-based rights 6, parental rights and children 4,
abortion 1, assisted dying 1, religion 1, organ donation 1.

The six the taxonomy did catch: the two National Higher Education Code
gender-based violence bills (s1459, s1460; area 5 on "gender-based
violence", tier 2, probably triage's to drop), Crimes Amendment (Mandatory
Minimum Sentences for Child Sexual Abuse) Bill 2025 (r7387), Sex
Discrimination Amendment (Restoring Common Sense and Recognising Biological
Sex) Bill 2026 (s1500), Criminal Code Amendment (Equal Access to Voluntary
Assisted Dying) Bill 2026 (s1505), and Migration Amendment (Overseas Organ
Transplant Disclosure) Bill 2026 (s1511).

### The names in the brief, checked

- **Religious Discrimination Bill**: no bill of that name in the 48th
  Parliament's Hansard. "Religious" appears in the motion text of 2
  divisions only.
- **Sex Discrimination amendments**: three in the 48th (s1463, s1500,
  r7479), plus the Commissioner bill s1499. Only s1500 matched, on
  "biological sex".
- **Online Safety (Social Media Minimum Age)**: that Act is the 47th
  Parliament's (background, not measured here). In the 48th the live bills
  are the enforcement bill r7512 (11 divisions, House 1 July and 10
  September, Senate 9 and 10 September 2026; one matched, on its motion
  text) and the repeal bill s1480.
- **Misinformation**: no bill title in the 48th. The word matched the motion
  text of 2 Senate divisions (an order for documents on internet content, and
  a motion on 15 September 2026).
- **Hate crimes / Criminal Code Amendment (Hate Crimes)**: no bill of that
  name in the 48th. The hate law of this Parliament is the Combatting
  Antisemitism, Hate and Extremism package, introduced at the recall sitting
  of 19 and 20 January 2026: three bills, 32 divisions on 20 January, 4
  March and 23 March 2026. The two that are ours (r7420, r7422) carried 20
  of them; the firearms bill (r7421, 14 divisions) is not our ground.
  Antisemitism is out of scope in the US decision; hate speech law is area
  7, so the package is in on that ground. Whether area 8 also applies (who
  may preach what) needs the bill's text, which is on the blocked site.
- **Surrogacy**: no bill title and no division text in the 48th.
- **Voluntary assisted dying**: s1505 (the carriage service offence that
  stops telehealth for VAD). Matched. No division on it yet.
- **Territories' right to legislate on VAD**: nothing in the 48th. (The
  Restoring Territory Rights Act is the 47th's, 2022: background.)
- **Abortion**: no division text in the 48th contains "abortion" or
  "unborn". The one abortion bill is r7511 (Born Alive), with no division.

### Proposed Australian vocabulary (for Christopher; NOT added)

Each would have caught a measured miss above. Tiers are suggestions:

- Area 1: "Born Alive Protection" (tier 1; the open "born alive" is
  obstetrics, as the taxonomy's own note says).
- Area 5: "sex-based rights" (tier 1); "Sex Discrimination Act" and "Sex
  Discrimination Amendment" (tier 2: most amendments are about harassment,
  some about the definition of sex); "gender identity" (tier 2);
  "sex characteristics" (tier 2).
- Area 6: "child abuse material" (tier 1; the Australian statutory term);
  "social media minimum age" (tier 1); "under-16 ban" (tier 2).
- Area 7: "Online Safety Amendment" (tier 2: every one touches the eSafety
  Commissioner's powers); "eSafety Commissioner" (tier 2); "vilification"
  (tier 2: the Australian legal word for hate speech, state and federal);
  "hate and extremism" (tier 2); "Human Rights Bill" / "Human Rights Act"
  (tier 2, guarded, because "human rights" alone is everywhere).
- Area 8: "Religious Discrimination" (tier 1).
- Area 4 (for the states): "change or suppression" practices, Victoria's
  statutory name for conversion practices (background).

**Adopted at taxonomy v1.20** (Christopher, 9 October 2026: "Add the state
keyword and other candidates to the taxonomy"), each measured against v1.19
on the Australian scratch store and on every other stored corpus
(docs/keyword-taxonomy.md has the per-term counts). In Australia no bill
changes area (the 13 named misses already carry watchlist keys, which stay)
and 10 divisions gain one, 9 of them newly on our ground: three orders for
documents on the eSafety Commissioner, four on online safety (the Prime
Minister's department and the Grok chatbot), the cybersafety order of 15
September 2026 (area 6), one division on the criminal-law bill of the hate
package, and one "Consideration of Legislation" naming a Sex Discrimination
Amendment bill. Five bills become tier 1.

- **As proposed:** "Born Alive Protection" (area 1, tier 1), "sex-based
  rights" (5, tier 1), "Sex Discrimination Amendment" (5, tier 2), "child
  abuse material" (6, tier 1), "social media minimum age" (6, tier 1),
  "eSafety Commissioner" (7, tier 2), "vilification" (7, tier 2), "change or
  suppression" (4, tier 1).
- **Narrowed:** "hate and extremism" (7, tier 2) is vetoed by firearm\*:
  bare, it put the package's firearms bill (r7421) and its 14 divisions in
  area 7, and this document already says that bill is not our ground.
  "Online Safety Amendment" is covered by "online safety" (tier 2, adopted
  from the Irish list). "Religious Discrimination" joined area 8 only as
  "Religious Discrimination Bill" and "Religious Discrimination Act" (tier
  1): bare, it is a Federal Register index term on 36 unrelated US rules.
- **Rejected:** bare "gender identity" (232 US state bills, 25 Congress bills
  and 124 Westminster ledger rows would gain area 5, nearly all
  anti-discrimination boilerplate; the guarded form of v1.19 stays),
  "sex characteristics" (the same boilerplate), bare "Sex Discrimination Act"
  (two Holyrood anniversary motions), "under-16 ban" (no row anywhere), and
  "Human Rights Bill" / "Human Rights Act" (Scotland's Human Rights Bill
  pulled in environment and child-poverty debates; r7488 keeps its key).
- Stored rows pick it up only when the Australian weekly runs with
  `AU_RECLASSIFY=true` (`tools/au_rollcalls.py --reclassify`).

### What it caught that it should not have

Of the 43 divisions that matched on their own words, about a dozen are
noise a triage pass would drop:

- **"coercion" (area 2)**: 4 divisions on the Select Committee on Corruption
  in the Construction Industry, whose terms of reference list "intimidation,
  coercion and misconduct".
- **"gender-based violence" (area 5)**: 6 divisions on Senate second reading
  amendments to the Draught Beer excise bills (1 April 2026), about alcohol
  and violence against women.
- **"Down syndrome" (area 1)**: 1 division on the NDIS bill.
- **Area 7 on terrorism and Islamophobia motions** ("Islamis*",
  "Islamophobia", "hate crime"): real area 7 vocabulary, but most are
  condolence and counter-terrorism business. Triage's call.

What own-text matching gets right is the Senate's business that carries no
bill, or none yet:

- the proposed referral of **gender dysphoria guidelines for minors** to the
  Community Affairs References Committee (31 March 2026, area 3; negatived
  19 to 41);
- Senator Babet's urgency motion on **age assurance** for search engines
  (29 July 2025; 38 to 25);
- orders for documents on the age assurance trial and on "cybersafety";
- Senator Cash's motion to introduce the **Biological Sex bill** (s1500,
  1 July 2026; negatived 21 to 30, so the Senate refused the bill a first
  reading) and her motion to restore it to the Notice Paper (15 September
  2026; negatived 22 to 32).

## How divisions join to bills

- **By the debate's bill tag.** 583 of the 1,285 divisions (210 House, 373
  Senate) carry at least one bill ID. The rest are motions, committee
  references, orders for documents, suspensions of standing orders and
  procedure, classified on their own words: the debate's headings, the
  Chair's question ("The question is that ...") and the nearest motion
  ("I move ..."), never the debate speeches, because a speech that mentions
  abortion in passing is not a vote on it.
- **Cognate debates tag several bills** (133 divisions). A division then
  inherits every tagged bill's areas: the hate package's 23 March vote
  carries r7420's area 7 even where the question was the firearms bill.
  The edition must say which bill a division was on, from the question.
- **Amendments: the US omnibus lesson, in a milder form.** Australia has no
  appropriations riders on our ground, but amendment votes are where the
  fight is, and their own text is thin:
  - Senate **second reading amendments** carry their full text in the
    Hansard ("At the end of the motion, add ', but the Senate calls on the
    Government to ...'"): 57 divisions, classifiable on their own words.
  - **Committee-stage amendments** (Senate "In Committee", 86 divisions;
    House consideration in detail) are moved by sheet number ("amendment
    (1) on sheet 4109") or put as "that item 65 of schedule 5 stand as
    printed". 258 divisions name a sheet or "stand as printed". The sheets'
    text is on ParlInfo, which refuses the laptop, so these inherit the
    bill's areas and say nothing of their own. This is phase 1b.
- **Procedure is a quarter of it.** 203 divisions are closures ("that the
  question be now put"), suspensions of standing orders or limitations of
  debate. The edition should fold them under the question they enabled.
- **The House question is sometimes missing.** 57 of 289 House divisions
  have no "The question is" sentence before them in the parse (the Chair's
  words were said earlier, or not transcribed).

### A bill ID trap: OpenAustralia tags some bills by title

The Parliament's bill IDs are a running series, not per Parliament (r7333 is
the 48th's first House bill, introduced on 23 July 2025). OpenAustralia
resolves some of its bill tags by title, and so pins **the lapsed bill of the
previous Parliament on the new one's debate**: the 48th's Appropriation Bill
(No. 1) 2025-2026 is r7354, and its debates also carry r7327, the 47th's
bill of the same name, which lapsed when the House was dissolved on 28 March
2025. Measured: **16 such IDs in 28 tags**, every one of the eight House IDs
from r7292 to r7329 with a 48th twin of the same title, plus three older
House IDs and five Senate IDs whose own title year (2018 to 2024) proves an
earlier Parliament. So
`FIRST_BILL_IDS` (below r7330 or s1431) stores such an ID under the earlier
Parliament and records each tag as a gap. The hard rule holds: the key is
the ID, and the title is only how the trap was found.

**Coverage of the bill series.** 207 of the 217 House IDs from r7333 to
r7549 and 62 of the 73 Senate IDs from s1446 to s1518 were named in the
Hansard. The other 21 were never named on a sitting day (or are not bills);
which, needs the blocked Bills Search.

## How bills lapse

When the House of Representatives is dissolved for an election, **every
bill before either House lapses**; a bill that comes back is a new bill with
a new ID (r7327 became r7354). The 48th first met on 22 July 2025, and the
House expires three years from its first meeting unless dissolved sooner
(background: section 28 of the Constitution), so the next mass lapse is due
by mid-2028. Between elections, a prorogation also lapses bills, and the Senate can
restore business to its Notice Paper by motion (background; the one attempt
measured here, for the Biological Sex bill on 15 September 2026, was
negatived). So `au_bills.parliament` is
what a board must read, as `us_bills.congress` is in the US, and the
watchlist must be re-keyed after every election.

## What Australia publishes

### Hansard with divisions: works today, open, no key

- `data.openaustralia.org.au/scrapedxml/{representatives,senate}_debates/<date>.xml`,
  one file per chamber per sitting day, 0.4 to 1.2 MB each; an Apache index
  lists every file with its last-modified stamp. 1,253 House and 1,042
  Senate days since February 2006; 86 and 72 in the 48th.
- **OpenAustralia re-parses old days**: all of June 2026 was rewritten on
  25 August. The collector keeps each file's listing stamp
  (`au_hansard_files`) and reads a day again only when its stamp moves.
- **Timing**: the parser runs daily at 09:05 Canberra time (the server's
  clock, measured against UTC); a sitting day appears the next morning.
- It is a volunteer service, as the US congress-legislators crosswalk is,
  but the words and the votes are the Parliament's own. Its listing pages
  carry a Cloudflare script but are served (200); `www.openaustralia.org.au`
  itself answers with a Cloudflare challenge, so only the data host is used.
- `origxml/` mirrors the official Hansard XML: names only in divisions, and
  a zero-byte file with status 200 for every non-sitting weekday (the trap
  the US Clerk's 200 error page was). Not used.

### Members: works today, open, no key

- OpenAustralia `members/people.xml`, `representatives.xml`, `senators.xml`:
  persons and office spells, one spell per party, so a floor-crosser has two
  (Barnaby Joyce: Independent from 27 November 2025, One Nation from 8
  December 2025). The chairs' spells carry the **role in the party field**
  ("PRES", "DPRES", "SPK"): 805 Senate votes were first stored under PRES. The
  collector resolves each to the person's last real party and keeps the role.
- **Parliamentary Handbook API** (`handbookapi.aph.gov.au/api/individuals`,
  OData, official, keyless): it answers, unlike the rest of aph.gov.au. 226
  current members, with PHID, party, electorate or state, service history.
  **It refuses `$top` over 100** (400, naming the limit), so it is paged.

### Acts: works today, open, no key

**Federal Register of Legislation API** (`api.prod.legislation.gov.au/v1`,
OData). Every Act carries `originatingBillUri`, a ParlInfo link holding the
bill ID: 144 Acts made in the 48th, all 144 with a bill ID, 143 joined to a
bill the Hansard named. Gotchas: `$top` is capped at 500; `year ge 2025`
fails with a 400 whose `text/text` body is "Exception has been thrown by the
target of an invocation" (`year eq` works, so the collector asks year by
year). No explanatory memorandum is attached to an Act (measured on
C2026A00005: the Act's own text only).

### Blocked from the laptop (Azure WAF), not worked around

Bills Search and bill homepages, bills digests, explanatory memoranda,
Votes and Proceedings, Journals of the Senate, the Senate's division
records, committee inquiries and submissions, Senate estimates, House and
Senate e-petitions, the sitting calendar, the House and Senate Notice Papers
and Daily Programs, and every ParlInfo search and download. All on
www.aph.gov.au or parlinfo.aph.gov.au. None of it was found mirrored on a
host that answers (below, "The week ahead").

### Keyed, not needed for phase 1

- **TheyVoteForYou API**: 401, "You need a valid api key. Sign up for an
  account on They Vote For You to get one." The site itself answers with a
  Cloudflare challenge. It is built on the same OpenAustralia data; its
  value would be its policy groupings, not new votes.
- **OpenAustralia API** (`getDivisions` etc.): "No API key provided."
- Both keys are free and tied to an account. Christopher would have to
  create them; neither is needed while the open data host answers.

### High Court: unreachable from the laptop

`www.hcourt.gov.au` failed at the TLS layer (HTTP/2 stream error) and timed
out over plain HTTP; `eresources.hcourt.gov.au` answers with a redirect. Not
probed further.

## What an Australian edition would look like (proposal)

Westminster's sections map as follows: **bills** (Hansard-named bills and
their stages, Acts from the Register), **divisions** (House and Senate, with
pairs), **Senate motions and references** (the Senate's business on our
ground is often a motion or a committee referral with no bill: gender
dysphoria guidelines, age assurance, documents orders), and **debates**
(the same Hansard files; built 9 October 2026, see "Debates"). No PQ equivalent is reachable
(questions on notice are on aph.gov.au); petitions likewise.

**Questions on notice re-checked, 19 October 2026 (country PQ answers).**
Still no legitimate route. www.aph.gov.au and parlinfo.aph.gov.au still
answer robots.txt itself with 403 (the WAF), so nothing on either host may
be read. The Hansard the repo already reads (OpenAustralia's scrapedxml, and
the official XML it mirrors under data.openaustralia.org.au/origxml/) no
longer carries the answers: House "QUESTIONS IN WRITING" sections appear in
2013 and 2019 sitting files and in none of the 2023 to October 2026 files
sampled (2023-11-30, 2026-08-12, 2026-08-18, 2026-09-07, 2026-09-15,
2026-10-15); the Senate files carry only "QUESTIONS WITHOUT NOTICE" and its
additional answers, and "Senate Estimates: Questions on Notice" as a
heading of debate, not the answers. The Handbook API has no questions. A
gap until the Parliament grants written permission (draft request in the
lead's report) or publishes an open-data route.

**The 5CA translates.** Every vote carries the member and the party of the
spell, Senate pairs are recorded, and second reading amendments name their
movers. Private senators' bills and motions are a strong signal in the Senate
(Cash's s1500 and its two divisions), much as US cosponsorship is.

## The edition (built 9 October 2026)

`tools/au_monitor.py --edition --dm` writes `editions/au-monitor-<date>.md`
and DMs a short summary to Christopher alone (U05LJP0BT61), modelled on the
US edition. Sections: top lines, dates that matter, divisions this week
(folded where the same question was put again; tally, pairs and the party
split, Paired shown by party; the last 30 days when Parliament did not sit),
bills that moved (a new stage in the Hansard, or assent), new bills, bills
before Parliament, Acts of this Parliament, and coverage, which says plainly
what aph.gov.au blocks. No verdicts: "agreed to" and "negatived" are ayes
against noes. Each division says whether its own words matched or only its
bill did. It renders with no scores at all. Speaks once a day: an edition
already committed for today is rewritten, not resent (as the US weekly).

Rendered from the scratch database for 9 October 2026: no sitting since 17
September, so the top line says so and the divisions section shows the last
30 days (13 divisions on our ground, nine of them the social media minimum
age enforcement bill's passage on 10 September); 15 bills before Parliament
and 4 Acts on our ground.

## The judge (the free session judge is the default, 9 October 2026)

**The free session judge is the default route** (Christopher, 9 October
2026: "Switch US, Ireland and Australia scoring to the free route"):
`jobs/au-session-judge.sh` on the Mac Mini, **Fridays 03:10 London** after
the weekly, has Claude Code on the work subscription score up to **100**
pending items (bills, divisions and speeches on their own words), 25 to a
session, newest first, through `tools/au_triage.py --queue-out / --queue-in`
(plan allowance, no API spend), then rewrites the week's edition with the
scores (no DM). See docs/mac-mini.md, "Session judges". **`AU_JUDGE`, the
paid API judge below, is the alternative and is off.**

**Why 100.** The published store of 9 October 2026 had nothing pending (97
bills and divisions, all scored by the API judge). Speeches are not yet in
it: the debates backfill holds about 690 on their own words and arrives over
the weekly's first three runs; after that a sitting week adds about 30 items
(some 25 speeches, a few divisions and bills). 100 covers the week, newest
first, and drains the backfill at some 70 a week.

The paid API judge:

`tools/au_triage.py`, modelled on `tools/us_triage.py`: the same judge and
rubric with an Australian frame (voluntary assisted dying, the Sex
Discrimination Act, "child abuse material", the eSafety Commissioner,
vilification; bills are given by title only, and the judge is told not to
invent contents). It judges bills of the current Parliament on our ground and
divisions whose own words matched. It runs only when the repository
variable `AU_JUDGE` is `on`. Christopher turned it on on 9 October 2026 and
moved scoring to the session judge the same day; **it is off**. Measured by `--dry-run` on the scratch database before that: **62
items (19 bills, 43 divisions), about 16 calls, roughly $0.15** for the whole
backlog, then only new items each sitting week.

## The aph.gov.au probe: GitHub's runners are refused too (9 October 2026)

Christopher: "run the probe". `au-probe.yml` cannot be dispatched until it is
on main, so the same targets went through the existing read-only
`probe-hosts.yml` (run 37887925082, same rules: robots.txt honoured, a 403 or
challenge stops the host, nothing worked around):

| Host | From a GitHub runner | From the Mac Mini (29 October 2026) |
|---|---|---|
| www.aph.gov.au | robots.txt answered **403** (411 bytes): host stopped | robots.txt answered **403** (411 bytes): host stopped |
| parlinfo.aph.gov.au | robots.txt answered **403** (7,963 bytes, the WAF page): host stopped | robots.txt answered **403** (7,868 bytes, the WAF page): host stopped |
| www.hcourt.gov.au | robots.txt **timed out**: host stopped | robots.txt **timed out**: host stopped |
| eresources.hcourt.gov.au | 301 to www.hcourt.gov.au, which timed out | 301 to www.hcourt.gov.au, which timed out |

**APH refuses the Mini too** (`tools/au_probe.py --out /tmp/au-probe`, run by
hand on 29 October 2026 from the Mini's development clone, 68 s; every APH
target unasked once its host stopped). So no network we have is answered:
send the APH draft. aph.gov.au does not become a Mini-only source.

So the block is not the laptop's network: APH refuses GitHub's runners as
well, and the High Court does not answer them. **The open route
(OpenAustralia + the Handbook API + the Federal Register of Legislation) is
the collector's route, not a stopgap.** Two things were in hand: the **Mac Mini probe** by hand (`python3 tools/au_probe.py --out
/tmp/au-probe`; run 29 October 2026, refused: the column above), and the **APH Web
Manager was emailed on 9 October 2026** asking for access, as was done for
PEI. Phase 1b (committee-stage amendment sheets), bill digests, the Notice
Papers and the full sitting calendar wait on one of those. `au-probe.yml`
stays for a later re-test.

## Debates (built 9 October 2026)

Christopher, 9 October 2026: "build Australian debates". `tools/au_debates.py`,
modelled on `tools/us_record.py`, reads **the same OpenAustralia day files**
as the divisions (not archived a second time: `tools/au_rollcalls.py`
archives each one) and stores, in `au_speeches`, every speech or Senate
motion **on our ground**: speaker (OpenAustralia person ID, the APH PHID
where `au_members` has one, the name and the party of the office spell at
the time), chamber, date, debate headings, the bill IDs the debate is ON
(its `<bills>` tags), kind (`speech`, `motion` when the speaker opens by
moving one that is not a bill's routine reading or the closure, `notice`
under the Senate's NOTICES heading), word count, an excerpt of **at most 400
characters** (the speech itself is never stored), the OpenAustralia page and
the ParlInfo page the parse names. `au_debate_days` tracks each day file's
listing stamp, so a re-parsed day is read again (and its unscored speeches
replaced).

**A speech is everything one person said in one section of the day** (a
minor heading and what follows), interjections aside, as the US takes
everything one member said in one granule. A segment OpenAustralia could not
attribute ("Honourable senators interjecting", 'unknown') is counted, never
given to anyone.

**The rule** (copied from `tools/us_record.py`, one place:
`classify_speech`):

- `own_areas`: the speaker's own words, passage by passage, a passage
  counting only on a tier-1 term. The debate's minor heading counts as a
  passage only for a speech of 150 words or more: in the Australian Hansard a
  bill debate's minor heading IS the bill's title.
- A bill lends its areas in two narrow cases only (`areas_from`): **watch**,
  the debate is on a bill on `config/watchlist-au.yaml` (by key) and the
  speaker said at least 40 words (the one departure from the US rule: an
  Australian section holds the whips' and the chair's one-line procedure
  on the bill, which a US granule rarely does); **bill**, the speech matched
  nothing itself, the debate is on a bill whose own title (taxonomy only)
  is on our ground, and the speaker said at least 150 words.

**Measured** (live, into a scratch database, 9 October 2026): the whole
48th Parliament, **158 day files (86 House, 72 Senate) in 20.6 minutes**,
about 8 s a file, most of it the per-passage matching (5 s for a 760 KB
Senate day). **22,892 speeches read** (House 14,189, Senate 8,703), **758
on our ground stored** (House 372, Senate 386) from 183 members; 396
segments with no identifiable speaker. By kind and source: 635 speeches on
their own words, 34 by a watched bill, 24 by a bill's title; 61 motions (51
own words, 10 watched bill); 4 notices. 737 of the 758 carry a PHID.
Noise the shared taxonomy brings, for the judge to drop: "Down syndrome"
(23, mostly the NDIS), "Islamophobia" (35, condolence and social cohesion
debates) and procedural chairs reading a watched bill's title in committee.

**In the job**: after the collector (so `au_offices` knows every speaker),
newest days first under a **10-minute budget**, so the backfill drains over
three weekly runs and a sitting week then costs about a minute. A gap-free
run stamps the step heartbeat "AU debates"; coverage watches
`au_debate_days` weekly (every listed day is re-stamped each run) and
`au_speeches` a month plus two months' recess grace.

**In the edition**: a "Debate" section after the divisions, one line per
speech (speaker, party, kind, debate and bill, a quoted line of at most 200
characters, the Hansard link, the areas and what they matched on), the
week's or the last 30 days', 20 at most; the DM gets a count.

**The judge** (the session judge, or `AU_JUDGE` when on) takes speeches whose OWN words matched, on
the stored excerpt, as for US floor speeches; one that only takes its
bill's areas is the bill's story. `--dry-run` on the scratch store: **690
speeches, about 173 calls, roughly $1.64** for the backlog (the 62 bills
and divisions are already scored in the real store), then only new speeches
each sitting week. Because the backfill drains newest first over three
runs, the backlog's spend lands over those three weeks.

## The week ahead (built 9 October 2026)

**The calendar is blocked, so what is reachable was measured.** Every probe
below was made from the laptop on 9 October 2026 with the honest UA; nothing
was worked around.

| Source | Answers? | Forward-looking? |
|---|---|---|
| Parliamentary Handbook API (`handbookapi.aph.gov.au/api`) | yes (OData, 16 entity sets) | **No sitting days or calendar.** Its sets are Parliaments, individuals, records of service, parties, states, electorates, committees and members, ministries. `parliaments` gives each Parliament's opening and **dissolution date** (empty for the 48th): the one forward signal, an election called. Committees carry no inquiries or deadlines. The bare host answers 403 (an IIS directory listing refused), not the WAF. |
| OpenAustralia (`data.openaustralia.org.au`) | yes | **Nothing.** The index holds `members/`, `scrapedxml/` (the two debates folders), `origxml/`, `rewritexml/` and the parser log: all after the fact. |
| Federal Register of Legislation (`api.prod.legislation.gov.au/v1`) | yes | **Yes: disallowance.** No bills (Acts only, after assent). Its search grammar (read from the website's own code) has `openfordisallowance(n)`: **277 legislative instruments open for disallowance**, one request, 4 s, 138 KB, each with the **last day the House and the Senate can disallow it** and the Acts it is made under. Per instrument, `parliamentaryScrutiny` gives tabling dates and any **notice of a disallowance motion** with its sponsor: reading all 277 took 262 s and found **1** (Senator Price, Senate, 16 September 2026, on the VET Regulator charges determination, F2026L00816). A `$filter` on the scrutiny events is refused (400, an untranslatable query), so motions cannot be listed in one request. |
| data.gov.au (CKAN search: "sitting calendar parliament", "notice paper") | yes | **No federal calendar or Notice Paper**: 391 and 1,930 hits, NSW annual reports and consultations. |
| Notice Papers, Daily Programs, committee inquiry deadlines on any other host | not found | All on aph.gov.au / ParlInfo (403). |

**The sitting days hidden in the disallowance clock.** A last day for
disallowance is the fifteenth sitting day after the instrument was tabled in
that House, counted on the Register's own copy of the sitting calendar. So
**every last day still ahead is a day that House is due to sit.** On 9
October 2026 the 277 instruments gave 24 such days: **House** 12 to 15
October, 26 to 29 October, 23 to 26 November; **Senate** 12 to 15 October, 16
to 19 November, 23 to 26 November (the Senate's absence in the week of 26
October is consistent with supplementary estimates, background only). It is a
lower bound: a sitting day on which no instrument's clock ends is missing,
and estimates are not shown. A last day of 9999-12-31 means no clock is
running in that House (not yet tabled there, or a disallowance motion is
pending: F2026L00816's Senate day is 9999 since Senator Price's notice).

**What is built.** `tools/au_schedule.py`, run by `jobs/au-weekly.sh` after
the collector (about 20 seconds; live into a scratch database on 9 October
2026: 277 open, 0 on our ground, 24 sitting days ahead, 2 Parliaments, no
gaps). Three tables in `src/au_store.py`:

- `au_instruments`, keyed on the Register's title ID (`F2026L00968`): name,
  last day per House (NULL when no clock runs), the enabling Acts, `bill_id`
  where an enabling Act is one this Parliament passed (`au_bills.act_id`: the
  r7512-style key; 4 of the 277 on 9 October), areas and where they came
  from (`own`: its name; `act`: a principal Act on the new `acts:` list in
  `config/watchlist-au.yaml`, by Register ID; `bill`: the enabling bill, only
  when that bill is on our ground), the scrutiny events (read only for
  instruments on our ground), and `open`.
- `au_sitting_days` (chamber, date): every last day still ahead, with how
  many clocks end on it.
- `au_parliaments`: the Handbook's Parliaments, for a dissolution.

Instruments on our ground on 9 October 2026: **none** (two migration
instruments matched, area 11, collated and hidden). The `acts:` list is
groundwork for Christopher (Online Safety Act 2021, Sex Discrimination Act
1984, Marriage Act 1961, the Classification Act 1995, the two 2002 embryo and
cloning Acts): an eSafety industry code or standard laid under the Online
Safety Act would show here with its disallowance window.

**In the edition**: "Coming up" after "Dates that matter": the next sitting
day of each House and the days due in the next 60, the instruments on our
ground open for disallowance with each House's last day and any motion, a
dissolution if the Handbook records one, and a plain statement that the
calendar, Notice Papers and Daily Programs are blocked so which bill comes
up cannot be said. "Dates that matter" gains the next sitting day. The DM
gets one line. Watched by `tools/coverage.py` (instruments and Parliaments
weekly; sitting days a month plus two months' grace for the summer recess),
excused until the step's own heartbeat ("AU week ahead") first lands.

## The weekly schedule

`.github/workflows/au-weekly.yml`: **Friday 02:00 UTC, retry 04:00 UTC**,
gated by `mini-check.yml` with job `AU_WEEKLY`; the Mac Mini runs it first,
Fridays 02:00 London (`ops/launchd/net.citizengo.parlmonitor.au-weekly.plist`,
`jobs/au-weekly.sh`, which collects, runs the judge when it is on, writes the
edition and sends the DM; its `# mini_run: commit editions` line makes the
Mini commit `editions/` beside `data/`). Canberra sits Monday to Thursday; 02:00 UTC Friday is
13:00 in Canberra (AEDT), after OpenAustralia's 09:05 parse has picked up
Thursday. The slot collides with no other workflow (every file in
`.github/workflows` was checked, and a test checks it) and stays clear of
Friday 06:00 to 14:00 UTC, which is kept for the Ireland weekly. The Mini runs
once for both slots, so the gate allows 200 minutes rather than 75: 02:00
London is 01:00 UTC in summer, three hours before the retry. Watched by the
failure alert and `tools/coverage.py` (members and bills weekly, because the
member lists and the Register's Acts are re-read every run; divisions a
month plus a month's grace, because Canberra sits in blocks). The session judge follows on Fridays
at 03:10 London (Mini only, `ops/launchd/net.citizengo.parlmonitor.au-session-judge.plist`).

## The next-morning vote brief (built 9 October 2026, branch `vote-briefs`)

Parity with the UK Division watch (Christopher: "start the same-day vote briefs"). `tools/au_division_brief.py` (rules and rendering in `src/vote_brief.py`), `jobs/au-division-watch.sh`, `.github/workflows/au-division-watch.yml` (`AU_DIVISION_WATCH`), `ops/launchd/net.citizengo.parlmonitor.au-division-watch.plist`. No store.

- **Read directly from OpenAustralia**: both chambers' indexes, then every day file STAMPED within the window (two days; "since the last check" is the index's own stamp, so a re-parse of a recent day is read again and an old one is not), parsed and classified exactly as `au_rollcalls` does (`parse_day`, `classify_bill`, `classify_division`), with parties from the members files (chairs resolved by `resolve_roles`). Day files are archived.
- **What it says.** Chamber and division number, date, headings, the Chair's question, Agreed to / Negatived (arithmetic, as in the edition), the tally with pairs, the party split, what matched (`own text` or `bill only`), the bills and the nearest motion, name lists, and the 5CA reading's STATUS in `config/au_stance.yaml`. Pairs are listed without a side, as Hansard publishes them.
- **Schedule, from measurement.** The index stamped every sitting day of 14-17 September 2026 at 09:05 the next morning, Canberra time: 22:05 to 00:05 London depending on both clocks. Canberra sits Monday to Thursday, so 01:20 and 06:20 London, Tuesday to Friday: overnight for a London reader.
- Dry run of 9 October 2026 (files posted 15-18 September): 69 divisions, 4 on our ground, among them `senate-2026-09-15-8` (Senator Cash's biological-sex bill), "reading awaiting sign-off".

## Proposed phasing

1. **Phase 1 (built): divisions, bills, members** from the Hansard, the
   Handbook and the Register, as above.
2. **Phase 1b: amendment sheets and bill texts.** Needs ParlInfo or the
   APH bill homepages, which refuse the laptop and GitHub's runners (9
   October 2026). Waiting on the Mini probe (pending) and the APH Web
   Manager, emailed 9 October 2026.
3. **Phase 2: debates and Senate motions** (built, above: speeches and
   motions on our ground from the same Hansard files), and the full
   **sitting calendar**, Notice Papers and Senate estimates (blocked today;
   the sitting days the Register's disallowance clock reveals are built,
   above).
4. **Phase 3: the Australian 5CA** (votes, pairs, private bills, second
   reading amendments).
5. **Phase 4: states and territories**: BUILT 13 October 2026
   (`docs/australia-states-scope.md`); divisions beyond NSW are its phase 2.

## Dates that matter

- **No sitting day between 17 September and 9 October 2026** (measured: the
  OpenAustralia mirror's daily files are empty for every weekday since).
- **Sitting days ahead, from the Register's disallowance clock** (9 October
  2026; a lower bound, see "The week ahead"): House 12 to 15 October, 26 to
  29 October, 23 to 26 November; Senate 12 to 15 October, 16 to 19 November,
  23 to 26 November.
- **The full sitting calendar and the dates of Senate estimates could not be
  read**: both are on aph.gov.au. Background only: supplementary budget
  estimates are normally held in late October or early November.
- **Mid-2028 at the latest: the next election**, and with it every pending
  bill lapses at once (see "How bills lapse").

## States and territories (built 13 October 2026: docs/australia-states-scope.md)

**Built** on branch `states-au`: `tools/au_states.py`, a step of the
Australia weekly, reads each state's own open channel (the NSW Hansard API
with every division and member vote; the Victorian, Queensland, Western
Australian, Tasmanian, ACT and Northern Territory legislation registers;
South Australia's Legislative Tracking system) into the `aus_*` tables, and
the edition carries a "States and territories" section. Everything measured
is in `docs/australia-states-scope.md`; the paragraphs below are the first
scoping of 9 October, kept for the record.


Much of our ground is state law. Background, not measured here: voluntary
assisted dying is legal in all six states and the ACT's law has passed;
abortion is state criminal law; conversion practices bans exist in
Victoria, Queensland, the ACT and NSW (Victoria calls them "change or
suppression practices"); birth certificate sex markers and puberty blockers
(Queensland's 2025 pause) are state matters.

Measured on 9 October 2026, homepage only, honest UA:

| Parliament | Answers the laptop? |
|---|---|
| Victoria (parliament.vic.gov.au) | yes (200); legislation.vic.gov.au too |
| South Australia (parliament.sa.gov.au) | yes (200) |
| New South Wales | no: Cloudflare challenge; legislation.nsw.gov.au 403 |
| Queensland | no: Azure WAF (legislation.qld.gov.au answers, 200) |
| Western Australia | no: Azure WAF |
| Tasmania, ACT, Northern Territory | no: Cloudflare challenge |

So Victoria and South Australia are the only two whose parliaments can be
probed from here; the rest need a CI or Mini probe first, and OpenAustralia
covers none of them. Which state has open division data with names was not
probed.

## Open questions for Christopher

Settled on 9 October 2026, kept for the record: the assumed decisions
(confirmed); the vocabulary (adopted at taxonomy v1.20, narrowed or rejected
term by term, above); the judge (the free session judge by default; `AU_JUDGE` the paid alternative, off, since 9 October); the
aph.gov.au probe (GitHub's runners refused, run 37887925082; the Mini
refused too, 29 October 2026; the APH Web Manager was emailed asking for
access). On the vocabulary, one loose end: "Human Rights Bill" was rejected
at v1.20 for noise (Scotland's Human Rights Bill pulled in environment and
child-poverty debates), so the federal one is ours only by key: r7488 is on
`config/watchlist-au.yaml` now, and any successor bill could go there by key
too if Christopher wants it.

Still open:

1. **Area 8 for the hate package.** The Combatting Antisemitism, Hate and
   Extremism package is in on area 7 (hate speech law) while antisemitism
   itself is out in the US decision. Should area 8 (who may preach what)
   apply too? The bill text is on the blocked site.
2. **The adult Online Safety bills** (adult cyber abuse s1487, feeds s1491,
   likeness s1471): ours, or only the children's ones?
3. **The Human Rights Bill** (r7488, on the watchlist by key for areas 7
   and 8): is it ours?
4. **Which states first**, once you have decided; Victoria and South
   Australia are the only two that answer the laptop.
5. **Keys**: TheyVoteForYou and OpenAustralia keys are free but need an
   account in your name or the team's. Not needed now.
6. **The principal Acts list** (`acts:` in `config/watchlist-au.yaml`, new
   with the week ahead): groundwork, not reviewed. Add or drop Acts by their
   Register ID.

## Elections page, 29 October 2026 (branch `au-elections`)

`/au/elections.html`, Canada's Elections page (#513) for the federal edition,
in the UK page's layout (`src/elections_page.py`'s CSS and script), drawn by
`src/country_elections_page.au_page_html` and linked under Tools, before
5CA, wherever the file exists. Chris approved the build on 29 October 2026.

**Collector** `tools/pull_au_elections.py` (logic in `src/au_elections.py`),
an Australia weekly step after the week ahead, 2.5 s apart per host, through
`src/robots_guard`:

| Source | What | Table |
|---|---|---|
| results.aec.gov.au/ (the Tally Room's index; robots.txt disallows only some polling-place pages) | 9 federal elections 2001-2025 and 25 House by-elections 2005-2026, each with its AEC event ID | `au_elections` |
| handbookapi.aph.gov.au/api/parliaments | each general election's polling day (DateElection) | `au_elections.poll_date` |
| handbookapi.aph.gov.au/api/recordsofservice, ROSTypeID 9 containing 'by-election' | each by-election's polling day: the winner's record 'Elected ... for Farrer, New South Wales at by-election 2026' and its DateStart1 (9 May 2026) | `au_elections.poll_date`, `winner` |
| the event's downloads menu and HouseMembersElectedDownload-<event>.csv (2004-2025) | one row per division, the party that won it | `au_election_results` |
| the by-election's division page, HouseDivisionPage-<event>-<division>.htm (2017 on) | the two-candidate-preferred votes and shares and who was elected | `au_election_results` |
| HouseTcpByCandidateByPollingPlaceDownload-<event>.csv (2008-2015 by-elections) | who was elected, for which party (ordinary votes only, so no share kept) | `au_election_results` |

Each run asks the index and the two Handbook lists (three requests); an
event's results are read once (a final result does not move), about 70
requests the first time, under a five-minute budget. Live, from the Mini on
29 October 2026 into a scratch store: 34 events, 33 dated by the Handbook,
results for 30 (1,246 rows), in 2 minutes 50 seconds.

**What the AEC does not give, and how the page says so.** The Tally Room's
pages carry no polling day, so the Handbook's are used; Lyne 2008 has no
Handbook record and shows its year only. 2001 has no CSV downloads (its seats
are not counted). Werriwa 2005 publishes no download at all; the downloads
of Higgins 2009 and Lyne 2008 are their same-day twins' (Bradfield's,
Mayo's), so their party is "not read" and the winner is the Handbook's.
These are marked once, not asked every week.

**The latest possible polling day** (`config/au_elections.yaml`, by hand; the
rules, not a forecast): the current House's first meeting (`au_parliaments`,
the Handbook's, read by tools/au_schedule.py) + 3 years less a day
(Constitution s. 28) = expiry 21 July 2028; writs within 10 days (s. 32), 31
July; nominations at most 27 days later (Commonwealth Electoral Act s. 156),
27 August; polling at most 31 days after that and a Saturday (ss. 157-158):
**Saturday 23 September 2028**. The same rule gives 27 September 2025 for
the 47th Parliament, the date the AEC gave. Once the House is dissolved the
page works from the dissolution instead. The half-Senate election is shown as
its window (s. 13): 1 July 2027 to 30 June 2028, `senate.places_vacant` to
move on by hand after each half-Senate election.

**The page.** Coming up (the House election on or before 23 September 2028,
step by step; the half-Senate window; a vacancy not yet called is not shown,
the vacancy notices being on aph.gov.au, which refuses us), Recent results
(by-elections since the last general election with TCP, runner-up and hold
or gain against the division's winner at that general election, matched by
division name; the 2025 seat totals), Federal elections at a glance (every
general election's seats by party; every by-election since 2005). Results
credited "© Commonwealth of Australia (Australian Electoral Commission)",
CC BY 4.0. Party tags: `src/au_parties.py` (the Nick Xenophon Team counted
as Centre Alliance, its name since April 2018).

## Government consultations and publications (gov_docs, 16 October 2026)

UK parity for "government consultations and publications": the Australian
reader is `src/gov_doc_sources/au.py`, run by `tools/country_gov_docs.py au`
into the shared `gov_docs` table. Classified with the English shared
taxonomy (`config/taxonomy.yaml`), as `tools/au_monitor.py` classifies. No
key is needed.

### Sources

| Code | Source | Format | doc_type |
|---|---|---|---|
| `health` | Department of Health, Disability and Ageing consultation hub, a Citizen Space instance: `https://consultations.health.gov.au/api/2.4/json_search_results?fields=extended&st=open` and `&st=closed` | JSON | `consultation`, closing date = `enddate` |
| `frl` | Federal Register of Legislation API: `https://api.prod.legislation.gov.au/v1/titles/search(criteria='and(collection(LegislativeInstrument),registrationdate(<start>,<today>))')?$select=...&$expand=administeringDepartments&$orderby=id&$top=500&$skip=N` | OData JSON | `regulation` (made instruments) |

The hub covers the department's own teams, including the Disability and
Carers Group's NDIS consultations; the body is the department with the
team in brackets. It also hosts permanently open administrative forms
(hearing-services accreditation, weekly bed availability returns); they
never match the taxonomy.

The Register search returns every instrument registered in the window,
compilations of old titles included, one row per matching registration (a
title can come twice; the count, 760 for 92 days, counts rows). The reader
orders by id (without `$orderby` the `$skip` pages overlap: measured),
de-duplicates, and keeps a title whose AS-MADE registration falls in the
window. Plain `$filter` on `makingDate` or `asMadeRegisteredAt` answers
400, and `year` is empty for instruments. `au_instruments`
(`tools/au_schedule.py`) holds only instruments still open for
disallowance, so it is not mirrored.

### robots.txt

- `consultations.health.gov.au`: `User-agent: *`,
  `Disallow: /*view_respondent`, `Crawl-delay: 5` (honoured). The API path
  is allowed.
- `api.prod.legislation.gov.au`: documented API, already in
  `src/robots_guard.DOCUMENTED_APIS` (no robots read).

### Routes tried that failed

- `www.ag.gov.au` (Attorney-General's consultations), `www.dss.gov.au`,
  `www.infrastructure.gov.au`, `www.esafety.gov.au`: robots.txt did not
  answer in three attempts (read timed out), so the guard treats each host
  as `Disallow: /`. Not worked around.
- `consult.industry.gov.au`, `consult.dcceew.gov.au`,
  `consultations.education.gov.au`: Converlens "Open Point", a JavaScript
  application with no server-rendered list and no documented API (robots.txt
  on `consult.industry.gov.au` disallows only `/*/admin/`). Its backend
  JSON is undocumented; left alone.
- `consult.dss.gov.au`, `consult.ag.gov.au`, `consult.education.gov.au`,
  `consultation.infrastructure.gov.au`: do not resolve.
  `engage.dss.gov.au` has no Citizen Space API (404).
- `www.australia.gov.au` (including `/have-your-say`) now serves myGov's
  services page.

### Live run, 16 October 2026 (scratch store)

| Source | Listed in the window | On our ground | Deadline rows with a closing date |
|---|---|---|---|
| `health` | 61 | 0 | 0 |
| `frl` | 407 | 0 | n/a |

Nothing was kept. The made instruments that match at all are migration
instruments (area 11, stored, never counted), and none of the hub's 61
activities in the window matches: "Disability Safeguards Consultation",
"NDIS Access Changes Consultation", "Private Health Reforms - Consultation
Paper 1" and "In-home aged care consultations" (closes 14 December 2026)
are all outside the taxonomy as it stands. As the phase 1 finding said,
the shared taxonomy mostly misses Australian wording; the proposed
Australian vocabulary above is the lever.

## Constituencies page and seat histories, 29 October 2026 (branch `au-constituencies`)

`/au/constituencies.html` (a map of the 150 House divisions with their
members, state tabs, Party or Margin colouring, the House by party, the
sortable table) and `/au/constituencies/<division>.html` (a page per
division: first-preference chart since 2004, at a glance, the small map, the
member, every result by decade, members elected), as Canada's (#514, #518),
in `src/au_constituencies.py`, linked under Tools after Member profiles
wherever the file exists. Chris approved the build on 29 October 2026.

**Boundaries.** `data/geo/au-fed.geojson` (1.09 MB, 150 divisions) from the
AEC's `AUS-March-2025-esri.zip` (www.aec.gov.au/Electorates/files/2025/,
22.7 MB; robots.txt does not disallow /Electorates/files/), the boundaries of
the 3 May 2025 election, by `tools/fetch_boundaries.py --au` in pure Python
as Canada's: the shapefile is GDA94 degrees, simplified topology-aware at
250 m on the sinusoidal projection (exactly invertible), islands under 2 km2
dropped. Divisions that carry external territories (Bean: Norfolk Island;
Lingiari: Christmas and Cocos Islands; Fenner: Jervis Bay) keep them; the
map frames the mainland. Run by hand; downloaded once from the Mini on 29
October 2026. **The South Australian, Tasmanian and ACT redistributions
determined in October 2026 apply from the next general election**: not drawn;
the index, the panel and those divisions' pages say so. Re-run with the
AEC's next national file.

**Results.** `tools/pull_au_seat_results.py` into `au_seat_results` (one row
per candidate) and `au_seat_events` (each event read once): an Australia
weekly step, and `--if-empty` in `jobs/deploy-tracker.sh` (as Canada's) so
the pages appear before the next weekly. From the Tally Room's index, each
general election 2004-2025's HouseFirstPrefsByCandidateByVoteTypeDownload
and HouseTcpByCandidateByVoteTypeDownload (all vote types), each by-election
from 2017's division page (its first-preference and TCP tables), and before
2017 the TCP-by-polling-place download (who was elected and the party; its
votes are ordinary votes only, so none kept). 2004's download leaves Elected
blank: the TCP winner is the member elected. Werriwa 2005 publishes no
download; Higgins 2009's and Lyne 2008's menus list only their twins' files:
marked once. Live from the Mini into a scratch store on 29 October 2026: 30
events read, 8,738 rows, 3 minutes; the next run read the index only.

**Same-name histories (said on the pages).** A division's history is every
result under its name, on the boundaries of each election: no notional
results (the AEC publishes them per redistribution, not as a series), so a
renamed division (Batman -> Cooper, 2019) starts again under its new name.
By-elections are labelled by month where the Elections page's store
(`au_elections`, tools/pull_au_elections.py) has the Handbook's polling day,
else by year. Party colours and families: `src/au_parties.py` (identical in
the Ministers and Elections branches). The pages total about 10.7 MB (the
index 149 KB, a division page about 68 KB).

## Routes around the APH block (20 October 2026, branch `gaps-anglo`)

- **The House's own calendar and business: HouseLive** (`live.reps.gov.au`,
  robots.txt a 404): the year's sitting days into `au_sitting_days`
  (`houselive-calendar`), the Daily Program and Notice Paper into
  `au_house_business` (`src/au_houselive.py`), read by
  `tools/au_schedule.py` and mapped into `country_agenda` by
  `src/agendas/au.py`. The Senate has no equivalent: its days remain the
  disallowance clocks'.
- **Amendments moved on another day**: joined by bill ID and the named
  mover (`src/amendtext_au.py`): 62 of 385.
- Not found anywhere else: the registers of interests, Questions on Notice,
  the Senate Disallowance Alert, the Senate Notice Paper. Details:
  docs/country-parity-handover.md, last section.

## The edition's secondary legislation block; questions still blocked (23 October 2026: Chris, "source the data where we are short"; branch `tier2-pq-secleg`)

tools/au_monitor.py now carries the UK-style "Secondary legislation" block (`secondary_leg_blocks`). The Register's 264 instruments open for disallowance hold none on our ground (only migration), so no block this week. Questions on Notice and their answers are published only on aph.gov.au (ParlInfo included), which refuses us (403 since 21 October 2026): blocked, never worked round; no other official host republishes them. See docs/country-parity-handover.md, "Source the data where we are short".

## Committees and the Senate's agenda from the Handbook and the Hansard, 29 October 2026 (branch `au-committees`)

Chris, 29 October 2026: "fill all gaps we can including exploring alternative
methods". Inquiries, hearings, submissions, evidence and reports are on
www.aph.gov.au (403, the Azure WAF): not worked around. Two open sources:

**The Parliamentary Handbook API** (`handbookapi.aph.gov.au/api/`, documented,
keyless): `committees?$filter=Current eq true` (70 on 29 October 2026: House
18, Senate 29, Joint 23, with chamber, type, start and ParliamentList) and
`committeemembers('<CID>')` (every service: PHID, role, dates; only the key
form answers). **Stale membership**: CH105 (House Agriculture) is marked
current but lists only the 47th Parliament, its seven services still open. A
committee whose ParliamentList lacks the 48th is stale; a House or joint
committee's open service that began before the 48th first met (22 July 2025)
is stale (the House's dissolution ends them); a member au_members has as gone
is stale. Each stale row says why (`stale`) and is never counted as a seat. A
seat is a Member, Chair or Deputy Chair (not a substitute or participating
member).

**The Hansard's COMMITTEES sections** (the scrapedxml day files the divisions
read; a file fetched in the same run is read from today's archive): each
"<committee>; <event>" item becomes an `au_committee_events` row: `report`,
`response` (government response), `reference` (a matter or bill referred "for
inquiry and report by <date>", with whether the Senate agreed, from "Question
agreed to" or the division's count), `referral` (each bill the Selection of
Bills Committee's report recommends referring, to which committee and by
when), `reporting_date` (an extension), `appointment` (a select committee),
`membership`, `other` (kept only on our ground). Bills come from the section's
`<bills>` tags and the titles named, joined to `au_bills` by title; areas from
the words said (passage by passage, tier 1 counts) and the bills' stored
areas.

**Collector** `tools/au_committees.py` (parser `src/au_committees.py`), a step
of the Australia weekly after the Ministers step, at most seven minutes: the
Handbook first (71 requests, 2.5 s apart, longest-read committees first),
then the Hansard newest first.

**Committees page** (`/au/committees.html`, `src/country_committees_page.py`):
House, Senate and Joint tabs; a card per inquiry or bill on our issues
(references, referrals, reporting dates, reports, government responses; a
reporting date still ahead in Coming up) and the committees panel with each
committee's seats by party and its chair. **Agenda** (`src/agendas/au.py`):
committees' reporting dates (kind `committee`, the latest set; a negatived
motion sets none) and the Senate's notices of motion given aloud (au_speeches
kind `notice`), dated to the next sitting day the store knows within three
weeks, never guessed. It reaches one sitting day ahead plus reporting dates;
notices given in writing are on the Notice Paper alone. **Not collected:**
hearings, witnesses, submissions, evidence, full terms of reference and the
reports' text.

## Ministers and departments page, 29 October 2026 (branch `au-ministers`)

`/au/ministers.html`, the UK's Ministers page (src/ministers_page.py) for the
federal edition, as Canada's (#512): the same shell (`ministers_page.page_html`),
drawn by `src/country_ministers_page.py` (`BUILDERS["au"]`), linked in the
sidebar's Parliament & Government group wherever the file exists
(`country_site._has`). Chris approved the build on 29 October 2026.

**Collector** `tools/pull_au_ministers.py` (logic in `src/au_ministers.py`), a
step of the Australia weekly (`jobs/au-weekly.sh`, after the week ahead). Four
requests a run to one documented API, through `src/robots_guard` and the
project's User-Agent, 2.5 s apart:

| Request | What (measured from the Mini, 29 October 2026) | Table |
|---|---|---|
| handbookapi.aph.gov.au/api/ministries | 75 Ministries since 1901; the 75th, Albanese Ministry (2nd), from 13 May 2025, no end | `au_ministries` kind `ministry` |
| /api/ministryrecords?$filter=MID eq 75 | 101 records: 23 'Cabinet Minister', 45 'Minister', 25 'Assistant Minister' and 8 named posts (Prime Minister, Treasurer ...), each with PHID, Role, Prep, Entity and its own start date; 42 people | `au_gov_posts` kind `ministry` |
| /api/shadowministries | 48; the 48th, Taylor Shadow Ministry, from 13 February 2026 | `au_ministries` kind `shadow` |
| /api/shadowministryrecords?$filter=SMID eq 48 | 167 records, 108 open; 53 people | `au_gov_posts` kind `shadow` |

People join `au_members` by the Handbook's PHID (`au_members.phid`, kept only
where unambiguous): 41 of the Ministry's 42 and 51 of the shadow ministry's
53 on the 29 October laptop store. One without a match is shown under the
Handbook's own name ('THISTLETHWAITE, the Hon. Matthew (Matt) James' ->
Matt Thistlethwaite), unlinked, never guessed.

**Rules.** Who sits in Cabinet is the 'Cabinet Minister' (or 'Shadow Cabinet
Minister') record, plus the Prime Minister, Leader of the Opposition and their
deputies; an assistant minister is one whose every post is an assistant
minister's (or Assistant Treasurer). A refused or unreadable answer is a
`[gap]` (feed `au-ministers`) that keeps the stored rows and marks nobody
gone; exit 3, never the run's. A read shorter than half the open posts last
listed marks nobody gone either. Data health watches `au_gov_posts` (7 days
plus a week's grace).

**Dates, as the Handbook records them (for Chris).** Every record of the 75th
Ministry starts on or before 13 May 2025 and none has an end date, so the
Handbook may not date a change made mid-term: the page says "as the Handbook
records them" and a post it drops without an end date is dated by the
weekly read ("the day our weekly read noticed"). The shadow ministry's
records do carry mid-term dates (16 March 2026). The first read is the
baseline, not a change.

**The page.** Tabs: Cabinet (the PM and Deputy first, then by surname; every
post, chamber and electorate, earliest start), Outer ministry, Assistant
ministers, Recent changes (120 days), Opposition (shadow Cabinet, shadow
ministers, shadow assistant ministers, Leader and Deputy first). Not used:
www.aph.gov.au (403 to us), pmc.gov.au (Incapsula challenge), data.gov.au
(robots.txt Disallow: /).

## Petitions from the Hansard, 29 October 2026 (branch `au-petitions`)

Chris, 29 October 2026: "fill all gaps we can including exploring alternative
methods". The House's e-petitions site and the Senate's petitions pages are on
www.aph.gov.au (403, the Azure WAF): not worked around. The petitions the
Parliament **presents** are printed in its Hansard, and the OpenAustralia
Foundation mirrors the official Hansard XML next to the parse the divisions
read: `data.openaustralia.org.au/origxml/<chamber>_debates/<date>.xml`. The
parse (scrapedxml) keeps only the chair's opening sentence of the House's
PETITIONS section; the official XML keeps every petition.

**What a day gives** (measured from the Mini): the House's Petitions Committee
presents petitions on some sitting Mondays (191 on 17 August, 82 on 14
September, 68 on 12 October 2026), each with its number (`EN10389`; titled by
number or by subject), its own words and "from 1,064 citizens (Petition No.
EN10389)"; the same Mondays it presents the ministers' responses (41 on 12
October), each a letter with its subject and minister, 39 of the 41 citing the
petition number they answer. The Senate's PETITIONS section lists petitions
lodged with the Clerk ("by Senator McKenzie (from 1,969 citizens)") and any a
senator tables by leave as non-conforming ("with more than 10,500
signatures"). The principal petitioner's name is never stored.

**Collector** `tools/au_petitions.py` (parser `src/au_petitions.py`), a step of
the Australia weekly after the debates. Sitting days are the scrapedxml
listing's; a day fetched by `tools/au_rollcalls.py` in the same run is read
from today's archive, and only a day with a PETITIONS heading costs an origxml
fetch (1-2 MB, unarchived, 2.5 s apart); the backfill reads origxml directly.
Only the last six months are read (older petitions are on no page and in no
edition). An empty origxml body (its non-sitting-day trap) is a gap.

**Stored** as `country_petitions` rows (cc `au`, source `hr` / `sen`, the shared
shape and classification with the Australian edition's taxonomies), the
responses in `au_petition_responses`, the days in `au_petition_days`. A House
petition whose number a response cites says so in its status.

**Shown** on `/au/petitions.html` (the shared page, `src/country_pages.py`, six
months, with a note on what is not collected) and in the edition's
"Petitions presented" block (the week's, else 30 days', and the responses on
our ground). **Not collected:** petitions still open for signature, their
running counts and closing dates, and anything else on aph.gov.au.

First scratch read (Mini, 29 October 2026, a fresh store): see the PR.
