# API and environment notes

Divergences between the handoff/spec and observed reality. Per CLAUDE.md:
"Observed API behaviour beats documentation. Record divergences here and continue."

## Repo / fixtures (recorded 2026-08-01, build start)

- **Fixtures absent.** `data/raw/2026-08-01/` did not exist at build start, and no
  pilot edition (`docs/pilot-2026-08-03.md`) was present. Section 9 acceptance and
  Checkpoint 1's "four board transitions tested against 4157 and 3774 from fixtures"
  cannot be run against fixtures until these are supplied or regenerated. Awaiting a
  decision on how to source them (live probe + archive, reconstruct from spec, or
  supply the pilot pack). See the build summary.
- **Repo layout** was four loose markdown files at top level; created the section 2
  layout and moved the docs into `docs/`.

## Environment

- **Python 3.9.6** on this machine; spec requires 3.11+. Source is written to run on
  3.9 (no `match`, no PEP 604 runtime unions) while targeting 3.11. Flag for the real
  runtime.
- `pyyaml` and `httpx` not installed. `http.py`/`db.py` use stdlib `urllib`/`sqlite3`
  only; `pyyaml` will be needed once config parsing lands (step 4).

## Scottish Parliament (observed 2026-08-01)

- **The bills API did NOT time out.** `data.parliament.scot/api/bills` returned 473
  rows in ~5s; the pilot recorded a 60s timeout. The 90s timeout and 30-day cache
  from handoff 4.11 are retained as insurance, but the endpoint is currently healthy.
- **The API carries no status.** Rows are identity only: `ID, Reference, ShortName,
  FullName, BillTypeID, PersonID, ThirdPartyOrganisation`. It cannot tell you whether
  a bill fell or passed, so the page scrape is not a fallback for the API, it is the
  only route to status. The API is still useful for id/title lookup.
- **Status-parsing trap:** the bill page contains "Current status:" lines belonging to
  *motions* on that page (e.g. "Taken in the Chamber on Tuesday, 13 May 2025"), not to
  the bill. Keying on that string yields a motion date. The bill's own status is the
  sentence "The Bill fell on {date} at {stage}"; `scotland.parse_status()` matches that
  shape and a test asserts the motion date is not returned.
- Holyrood board rows are namespaced with a **negative bill_id** derived from the
  Scottish ID (e.g. -445), because `bills_board.bill_id` is a shared integer PK.
  Their board link uses parliament.scot, via `BoardRow.link`.

## Single continuous store (fixed 2026-08-02)

Early builds gave each week its own SQLite file (`parl-monitor-<week>.db`), a
testing convenience that silently broke every week-on-week feature: movement
snapshots, the one-closing-entry guard, and EDM signature deltas all diff this
edition against the last, which requires one continuous `data/parl-monitor.db`
(as the handoff section 5 schema always assumed -- `editions`, `edm_signatures`
and `board_snapshot` are keyed by edition within one store). The 2026-08-03
edition's state was migrated in as the seed. Per-week db files are dead.

Also fixed the same day: `board.apply_snapshots()` now persists per-bill
movement snapshots at render (previously nothing wrote `board_snapshot`, so
every edition rendered every bill as NEW forever). Snapshot JSON keeps
`{edition, current, previous}` so re-rendering an edition is idempotent.

## Closing-entry guard bug (found and fixed 2026-08-01)

`run_weekly.build_board_rows()` passed a hardcoded `closed_bill_ids=set()`, a leftover
from the cold-start demo, so Westminster closing entries re-emitted on every edition
while Holyrood (which consulted the DB) did not. Now the closed set is loaded from
`bills_board` for both. Verified: edition 1 emits 4 closing entries, edition 2 emits 0.
Regression test in `tests/test_board.py`.

## What's On StartTime (observed 2026-08-01)

`StartTime` is **never null**: it is `HH:MM` for diarised business (103/167 rows in
w/c 2026-07-06, mostly committee oral evidence) and an **empty string** for chamber
business that runs in Order Paper sequence rather than at a clock time: oral
questions, orders and regulations, ministerial statements, urgent questions,
adjournment debates (64/167).

An empty StartTime therefore means "sequenced", not "time to be announced".
`whatson.event_label()` renders **"after other business"** in that position
(Christopher's call, 2026-08-01) so readers can tell order-paper business from a
missing time. Times are formatted to the digest-template style (`11:30` ->
`11.30am`). `EventActivities[].StartTime` uses a different format again
(`'10:00 am'`) and can differ from the row-level time; not currently used.

Source descriptions occasionally carry double spaces; `event_label()` collapses
whitespace.

## Config generation (step 4)

- `config/taxonomy.yaml` and `config/watchlist.yaml` were created verbatim from
  handoff section 6 (the authoritative "generated config"). The handoff yaml is
  **v0.2** (four pilot patches) but `docs/keyword-taxonomy.md` is still **v0.1**,
  so a true md->yaml regenerator plus a v0.2 update of the md is outstanding
  (handoff step 8 / phase 2). Until then, taxonomy.yaml is the source of truth for
  matching and must not be hand-edited for content.
- `config/watchlist.yaml` keeps the Holyrood block but `filter.py` does NOT load
  it (Westminster-only for now).

## Spec corrections to apply later

- **Triage model id.** Handoff section 7 pins `claude-sonnet-4-6`, which is not a
  valid current model id (current line is the Claude 5 family; Sonnet is
  `claude-sonnet-5`). Phase 1 runs `TRIAGE=stub`, so non-blocking now; correct before
  the live triage pass.
- **Seed-list divergence.** `docs/keyword-taxonomy.md` and handoff section 6
  `watchlist.yaml` list different parliamentarians. Acceptance 9.5 depends on Andrew
  Snowden and Baroness Maclean, present only in the handoff watchlist, so
  `config/watchlist.yaml` (handoff section 6) is authoritative for matching.

## Royal Assent date divergence (live probe, 2026-08-01)

Live-probed the keyless Bills API and archived real fixtures into
`data/raw/2026-08-01/`. Board dates for 4157 and 3774 matched acceptance 9.1/9.2
exactly (4157 next date 2026-09-11; 3774 frozen at Lords Committee, 14 sittings
2025-11-14 -> 2026-04-24, session 39 excluded from current session 40 so fallen
with `isDefeated=false`). BUT:

- **Both Acts' Royal Assent *stage sitting* date is 2026-04-29** (bill 3938 Crime
  and Policing Act 2026; bill 3909 Children's Wellbeing and Schools Act 2026).
  Acceptance 9.2 expects **2026-05-11** (CPA) and **2026-06-26** (CWSA), and 9.3
  says s.241 CPA is "in force at Royal Assent" on 11 May 2026.
- The bills-api RA-*stage* date and the legislation.gov.uk *commencement/in-force*
  date are different events. `board.py` reads the feed's RA-stage date (correct for
  the board feed). Reconciling the closing-entry date against the acceptance values
  belongs to the legislation.gov.uk ingester (step 3) and Checkpoint 2.
- **DECIDED (Christopher, 2026-08-01):** the board closing entry shows the
  **parliamentary RA-stage date** (bills-api), i.e. 2026-04-29 here. `board.py`
  already reads this. Consequence: acceptance 9.2's stated values (2026-05-11 /
  2026-06-26) will NOT be reproduced by the board.
- **Follow-up from step 3:** legislation.gov.uk confirms ukpga/2026/20 **s.241**
  "Removal of women from the criminal law related to abortion" and **s.242**, both
  "in force at Royal Assent" (acceptance 9.3 holds as written). The section HTML
  carries no explicit "11 May 2026" date, so that specific date from the taxonomy
  note is not in live data; the RA-stage date remains 2026-04-29.
- **Correction:** an earlier probe of mine used a positional zip of separate
  ContentsNumber/ContentsTitle lists and mis-reported the abortion clause as s.22.
  The real XML (ContentRef="section-241") and the adjacency parser both give
  **s.241**. No s.22 divergence exists; the spec was right.

## Cold-start closing entries — RESOLVED (Option B, Westminster-only)

Acceptance 9.2 expects four closing entries on the first-ever edition, but a
relational transition ("close a bill that was live last edition") can never fire
on a cold board with no prior snapshot and no live rows for the terminal bills.

**DECIDED (Christopher, 2026-08-01):** Option B — terminal state is detected
**absolutely**, not relationally. `board.discover_closures()` evaluates candidate
bills (watchlist + acts_watch short-title searches) each run and emits a closing
entry for any that is terminal (Act, or session-excluded) and has no
`closed_edition` yet; the guard makes it fire once ever. Implemented + tested
(`load_closed_bill_ids` / `record_closure`, idempotency proven end-to-end).

**Scope:** Westminster only for now. Holyrood fall detection (the assisted-dying
bill, acceptance 9.2's fourth close) is deferred to the Scotland ingester
(section 4.11) and is NOT in this discovery path yet. So the cold run currently
surfaces three closures (3774, 3938, 3909), not four.

## Spec deviation: area 11 (migration), 2026-08-03

Christopher's decision: migration is a standing campaign area. The handoff
section 7 system prompt (spec says verbatim) is extended with a migration
clause so triage scores the new area rather than discarding its items; the
taxonomy master gains area 11 (bare migration/immigration/asylum at tier 2,
triage-gated); bill 4254 (Immigration and Asylum Bill) joins the board; the
Border Security, Asylum and Immigration Act 2025 joins acts_watch for SI
implementation tracking (no bill_id on purpose: its 2025 assent predates the
monitor, so no closing entry).

## Format deviation: section order (owner decision, 2026-08-03)

The digest-template's original order (board as section 2) is superseded:
Top lines lead, the week's diary (Week ahead) comes second, and the Active
bills board renders as section 10, before MP intelligence notes. Rationale:
the briefing should open with what is happening and close with standing
reference material. Renderer, tests, sample reference and both published
editions updated; docs/digest-template.md left as the historical spec.

## Northern Ireland Assembly (probed 2026-08-18)

The handoff (§8, phase 2) lists `aims.niassembly.gov.uk` as "research needed".
That host is NOT the open data service and will waste time: `/api/` there
301s to https and then 404s. The service is **`data.niassembly.gov.uk`**, five
.asmx endpoints each offering XML, JSON and JSONP variants. Keyless, no
registration, HTTP (not HTTPS-only). `aims.niassembly.gov.uk` is still useful
as the human-facing page for a question by document id.

Services: `questions`, `plenary`, `members`, `hansard`, `organisations`.

What was probed and works:

| Call | Params | Notes |
| --- | --- | --- |
| `questions.asmx/GetQuestionsBySearchText_JSON` | `searchText` (3+ chars) | 242 rows for "abortion", 2008-03-07 to 2026-06-04 |
| `plenary.asmx/GetNoDayNamedMotions_JSON` | none | tablers WITH party in one field |
| `plenary.asmx/GetBusinessDiary_JSON` | `startDate`, `endDate` | forward sittings + committee meetings |

Three traps, all of which shaped `src/ingest/niassembly.py`:

1. **No date parameter and no paging on the question search.** It returns the
   entire history in one response every time. The window is therefore applied
   client-side after the fetch. This is not waste -- it is the only cheap way
   to ask what the Assembly has said about an issue over eighteen years.
2. **A one-row result collapses to a bare object, not a list of one.** Every
   envelope is doubly nested (`{"QuestionsList": {"Question": ...}}`) and the
   inner value is a list for 2+ rows and an object for exactly 1. Code that
   assumes a list silently sees nothing on single-hit terms.
3. **Search results carry no member name.** Only DocumentId, Reference,
   TabledDate, QuestionText. Attributing a question to an MLA costs one
   `GetQuestionDetails` call each, so no MLA ledger is built.

Not built: `plenary.asmx/GetDivisionMemberVoting_JSON` and
`GetVotesOnDivision_JSON`. These are the high-value 5CA-equivalent evidence (a
vote outranks a question 5:1) and are the obvious next step.

**Kept out of the digest deliberately** (Christopher, 2026-08-18). NI is a
watching brief, so it is stored in its own `ni_items` table and read through
`tools/ni_monitor.py`. The published edition is built by `SELECT ... FROM
items`, so a separate table -- not a flag on a row -- is what makes it
structurally impossible for NI to reach Slack. `tests/test_niassembly.py`
asserts `tools/ni_pull.py` contains no write to `items`.

## NI Assembly: attribution and divisions (probed 2026-08-18)

**Attribution route chosen by measurement, not preference.** Two ways exist to
put a member's name on a question:

| Route | Cost for our use | Extra data |
| --- | --- | --- |
| `GetQuestionDetails_JSON?documentId=` | 1 request per MATCHED question (20) at 1.3KB | minister, department, **full answer text**, answered date |
| `GetQuestionsByMember_JSON?personId=` | 90 requests, ~36MB (670 questions / 399KB for one member) | no answer text |

Detail-per-match wins on both count and richness, because we classify first
and enrich only what matched. `TablerPersonId` joins to
`members.asmx/GetAllCurrentMembers_JSON` (90 MLAs) for party and constituency
-- no question or division payload carries a party.

**Divisions.** `plenary.asmx/GetVotesOnDivision_JSON?startDate=&endDate=`
enumerates them (139 in the twelve months to 2026-08-18: 132 Simple Majority,
7 Cross-Community). `GetDivisionMemberVoting_JSON?documentId=` gives per-MLA
positions with `Designation` (Unionist/Nationalist/Other), which is
load-bearing: a cross-community vote needs a majority in BOTH designations, so
a bare aye/no tally misreads it.

Three traps:

1. **`DivisionSubject` is truncated at 100 characters** -- 49 of 139 rows sit
   exactly on the cap. The proposer's closing `]` is therefore often missing
   ("... (Day 4) [Minister of Justice - D"). Any tidy-up regex that requires a
   closing bracket leaves a different fake suffix on each amendment and the
   grouping shatters: "Justice Bill" split into five variants before this was
   handled in `bill_of()`.
2. **Their own field name is misspelled `DivisonType`** (no second "i").
   `parse_divisions` reads both spellings so an upstream fix cannot silently
   blank the column and hide cross-community votes.
3. **The subject names an amendment NUMBER, never its content.** 0 of 139
   divisions matched the taxonomy on their subject line. This is not a broken
   filter -- "Amendment 97 - Consideration Stage: Justice Bill" simply does not
   say what amendment 97 does.

Consequence for design: the unit of interest is the BILL, derived by
`bill_of()`, and which bills matter is a human judgement recorded in
`config/ni_watch.yaml` with a `why` line. This is deliberately the same
discipline as `config/vote_tracker.yaml` on the Westminster side, where a
division only becomes trackable once somebody writes down what it means.
`tools/ni_divisions.py --review` prints the ranked candidate list and fetches
nothing per-member.

Still not built: no NI equivalent of the 5CA. Attribution and votes are stored,
but nothing estimates a stance -- same rule as RF4 never being auto-filled.

### NI bill-name matching: prefix, not equality (fixed 2026-08-18)

The 100-character cap cuts the bill NAME, not only the trailing furniture, so
one Act arrives under several spellings:

    Inquiry (Mother and Baby Institutions, Magdalene Laundrie
    Inquiry (Mother and Baby Institutions, Magdalene Laundries and W

An exact-match watch list found NEITHER, and did so silently. Two fixes:

  * `bill_matches()` compares by PREFIX (truncation only removes a suffix, so
    prefix matching is its inverse) and ALSO accepts 50 identical leading
    characters, because truncation can land mid-name and leave two strings
    diverging rather than nesting. Thresholds: 12-char stem for a clean prefix,
    50 chars for a divergent pair. Verified against near-miss real pairs
    ("The Executive's Approach to Hate" vs "The Executive's Multi-Year Budget")
    which correctly do NOT match.
  * `tools/ni_divisions.py` now WARNS when a watch entry matches no division in
    the window. A silently-ignored watch line is a bill you believe you are
    monitoring and are not. This is what surfaced the error above: the config
    name had been written "...Magdalene Laundries) Bill" from memory, when the
    Act is "...Magdalene Laundries and Workhouses) Bill".

Recovered 3 divisions (34 -> 37) and 198 member positions.

A follow-on mistake worth keeping, because the shape of it recurs. Having
learned that an unclosed trailing `]` is truncation furniture, I generalised
to "an unclosed trailing `(` is too". It is not: "Inquiry (Mother and Baby
Institutions, Magdalene Laundrie" carries an unclosed paren that is part of
the NAME, and the blanket rule cut it to "Inquiry", quietly dropping the two
divisions the prefix fix had just recovered (37 -> 35). Only the bill
REFERENCE is furniture when unclosed, so the pattern is `\(NIA[^)]*$` -- "NIA"
rather than the full "NIA Bill" because the cap can fall mid-word ("(NIA Bil").
Caught only because the unmatched-watch WARNING fired; without that print the
count would have slid from 37 to 35 in silence. Covered by a regression test.

Canonical naming, same fix: when a division matches a watch entry, the stored
`bill` becomes the ni_watch.yaml name rather than the derived one. Otherwise
one Act sits in three groups, since every amendment truncates at a different
point.

**Do not run ni_pull.py and ni_divisions.py concurrently.** Both write the same
SQLite file; doing so cost the roster fetch with "database is locked". It was
reported as a gap rather than swallowed, which is how it was caught, but the
roster is the join table party attribution depends on.

### NI question series: trust the reference prefix (fixed 2026-08-18)

`category` was derived from `QOralAnswerRequested`, which disagreed with the
reference prefix on 2 of 20 matched questions (AQO 2937/22-27 and AQO
3230/22-27, both flagged false while carrying an AQO reference). AQO **is** the
oral series and AQW the written one, so the prefix is authoritative and the
flag is now only a fallback for an unreadable reference. `Question.series`
replaces the inline ternary; two stored rows were corrected from the archived
responses rather than re-fetched.

### NI party per-date: WIRED IN (2026-08-18)

`GetAllCurrentMembers_JSON` is current members only, so the party on a question
or vote was the member's party NOW. Doug Beattie asked as UUP leader and read
"Independent". Now resolved via
`members.asmx/GetAllMembersByGivenDate_JSON?specificDate=YYYY-MM-DD`.

  * **Identical payload shape** to GetAllCurrentMembers (same 14 keys), so
    `parse_members` serves both -- no second parser.
  * **Confirmed on the real case:** Beattie returns "Ulster Unionist Party" for
    2025-09-19 and 2026-02-26, against "Independent" on the current roster.
  * **One request per distinct date, cached.** Measured 25 for the current
    store: 18 question dates, 9 watched-division dates, 2 shared. Each response
    carries all 90 members, so the whole roster is stored per date and "who was
    in which party when" becomes answerable generally.

`src/ni_store.py` holds the resolution (mirroring `src/un_store.py`).
`party_at()` returns a SOURCE alongside the party -- `as-at`, `current` or
`unknown` -- and `label()` renders a `current` fallback as "(party today)".
The source is returned rather than optional on purpose: an unmarked party is
exactly what filed Beattie's UUP questions under Independent, so a caller
cannot reintroduce the bug by forgetting to ask. A test asserts ni_monitor.py
contains no `JOIN ni_members` for party.

### NI Hansard: classifying a division by its amendment's wording (2026-08-18)

`hansard.asmx/GetHansardComponentsByPlenaryDate_JSON?plenaryDate=YYYY-MM-DD`.
~700KB mean, 806KB max, 182KB gzipped, one request per sitting date, keyless.
An ordered component tree, not rows of records.

**TWO EXACT KEYS. Neither is a string match, and that is why this is reliable.**

  * `ComponentType == "Division"` carries `RelatedItemId` == the division's
    `DocumentID`. Verified 7 of 7 on 2026-06-30 and 139 of 139 across every
    division date. This IDENTIFIES the division -- no amendment-number regex is
    needed for that job.
  * That component's `ParentComponentId` is the `ComponentId` of its enclosing
    `Header`. This SCOPES the window.

Three traps, each of which produced a wrong answer before being fixed:

1. **Do not scan backwards for the nearest Header.** A division can sit hundreds
   of components after its own header. On 2026-04-20, nearest-preceding-header
   attributed division 477724 ("Final Stage: Hospital Parking Charges Bill") to a
   Marriage and Civil Partnership Bill motion and classified it **area 9** on
   `civil partnership`. The parent pointer resolves it.
2. **Do not gate on a name comparison.** Hansard inverts word order -- header
   "Hate: Executive Approach" against subject "The Executive's Approach to Hate"
   -- so `bill_matches(bill_of(subject), header)` rejected 23 of 139 CORRECT
   windows. A name mismatch is worth reporting, never worth acting on.
3. **`ComponentHeader` is not a scope key.** It is header DEPTH: "level 1",
   "level 2", "level 3" and a time. The scope is the component whose
   `ComponentType` is `Header`, a different field. `ParentComponentId` and
   `RelatedItemId` are also ABSENT (key omitted, not null) on most components.

**FOUR amendment openers, all needed.** Finding only the first two left 25 of 83
amendment votes unexplained; all four together leave 4.

| Opener | Component | Wording carrier |
| --- | --- | --- |
| `Amendment No 97 proposed:` (or `... proposed on 15 June 2026:`) | Procedure Line | `Bill Text` |
| `Which amendments were:` / `Which amendment was:` | Procedure Line | `Plenary Item Text`, `No 1:`-prefixed |
| `I beg to move amendment No 1:` | **Spoken Text** | `Plenary Item Text` |
| `I beg to move the following amendment:` (UNNUMBERED) | **Spoken Text** | `Plenary Item Text` |

The `Question put...` line states what was actually voted on and disagrees with
the subject (83 amendment votes either way, but not the same 83). Where it is
unnumbered ("That the amendment be made") the subject's number is the fallback
-- and a single unnumbered candidate wins even when a subject hint exists, since
requiring the hint to be absent disqualified the very case it was meant to help.

**Classify with `filter_item`, NOT `match_passages`.** The passage gate keeps only
tier-1-or-watchlist passages, which is right for one stray term in a 3,000-word
speech and wrong here: an amendment IS the whole document and it is short.
Measured -- the gate drops amendment 97 (area 5, tier 2, `Equality Act 2010`) and
amendment 73 (area 7, `blasphemy`), precisely the interesting ones.
`split_passages`/`aggregate_passages` are still used, but only for the excerpt.

**Never label an empty amendment body as amendment text.** Doing so left
`classify_fields` returning the MOTION under an amendment label: division 476834
classified area 5 off its motion while reporting `source=amendment-text`. This is
the same unmarked-fallback bug as `ni_store.party_at`, and it recurred here in a
new place. Regression test in `tests/test_ni_hansard.py`.

**Yield, 139 divisions over 54 dates:** 139 scoped, 83 on an amendment, 79 with
amendment text, 55 item-text-only, 5 no text, 4 gaps, and **4 divisions carry an
issue area against a baseline of 0** -- Justice Bill amendment 97 (area 5,
accommodation of women prisoners), Justice Bill amendment 73 (area 7, blasphemy),
Deaths/Still-Births/Baby Loss amendment 5 (area 1, termination of pregnancy) and
one unwatched motion (area 5). Three of the four are on bills already in
`config/ni_watch.yaml`: classification corroborates the hand-picked list rather
than replacing it.

`HttpClient` is WRITE-ONLY -- it archives every response and never reads one
back -- so `ni_hansard.load_sitting` reads `data/raw` directly, the same offline
route as `stance.build_text_map`. Without it the classifier re-fetched all 54
sittings on every run. Column ownership is written on the table in `src/db.py`:
`ni_divisions.py` owns identity and `watched`, `ni_classify.py` owns everything
derived. The harvester was changed from `INSERT OR REPLACE` to a named upsert
because the former blanked classified areas on every harvest.

### NI vocabulary (taxonomy v0.5) and the hyphen bug (2026-08-18)

**Every hyphenated sweep term returned ZERO from the NI question search.** The
endpoint is a literal substring match: "puberty-blockers" 0 against "puberty
blockers" 32; "assisted-dying" 0 against "assisted dying" 4; "gender-dysphoria"
0 against "gender dysphoria" 4. The 20 questions stored before this fix had all
come from single-word terms. `ni_pull.sweep_terms` now passes every term
through `hansard.spoken_form` -- the helper that exists because the same
hyphens were quietly costing hits in Westminster Hansard.

**Taxonomy v0.5** adds NI vocabulary, every term measured against a year of
plenary Hansard (54 archived sittings, 20.7M chars) and the 18-year question
index before earning a place. Headlines: "relationships and sexuality
education" is the NI statutory term (47 questions, 28 since 2024 -- the
existing GB wording "relationships and sex education" matched none of them);
"Knowing Our Identity" and "Brackenburn" are NI's youth and adult gender
services (the Tavistock/GIDS vocabulary misses both entirely). NI-only terms
are swept via a separate `ni_sweep_terms` list in settings.yaml so the
Westminster PQ sweep is untouched.

Probed and deliberately NOT added: **CEDAW** -- zero hits in a year of plenary
and zero questions in eighteen years. The framework Westminster cited to
impose the 2019 abortion law is never named in NIA discourse, which is itself
a finding: the argument there is not conducted on the UN's terms. Also "both
lives" (1 plenary + 0 questions).

### NI 5CA (2026-08-18): placement only from human-confirmed meaning lines

`tools/ni_5ca.py` builds a make_5ca.py-shaped CSV (same header, plus a
DESIGNATION column -- a cross-community vote needs majorities in both
designations, so "48 of 90" can still lose). The Westminster engine places
members from the Claude-scored `stance` table; NI forbids estimated stances,
so the transferable mechanism is the human-authored `overrides` pattern:
`config/ni_stance.yaml` records what an aye MEANS per division, and the tool
merely applies it. An entry carrying `draft: true` places NOBODY -- the three
seeded entries are Claude drafts awaiting Christopher's review, and until each
flag is removed the sheet is evidence-only. Questions never place anyone
(activity, not direction). Conflicts are flagged, never averaged. The sheet is
never posted anywhere.

YAML trap in ni_stance.yaml: an unquoted `no:` key parses as boolean False
(YAML 1.1), so `ni_5ca.load_stance` normalises both spellings -- covered by a
test, because an edit that drops the quotes would otherwise silently lose the
no-lobby meaning.

### NI forward Order Paper (probed 2026-08-18)

`plenary.asmx/GetPlenaryItemsPlenaryDate_JSON?startDate=&endDate=` accepts
FUTURE ranges and returns the scheduled plenary business by sitting date:
DocumentID, Title, PlenaryType, PlenaryDate (the sitting), TabledDate (the
announcement). This is the NI equivalent of Westminster's What's On, and it is
what the business diary is not -- the diary names committees and rooms, this
names the business. Measured: one sitting week (2026-06-29) carried 31 titled
items (18 motions, 6 petitions of concern, oral and written statements);
during recess only WMSs are tabled ahead, with motions arriving roughly four
weeks out per TabledDate.

The parameter is a RANGE (startDate/endDate), not the single plenaryDate the
operation name suggests -- probing `?plenaryDate=` returns 500 "Missing
parameter: startDate".

Petitions of concern appear as their own PlenaryType and are flagged in the
monitor: a petition of concern turns the affected vote cross-community, so a
simple majority stops being enough. Seeing one COMING is worth more than
reading it in the aftermath.

Stored as ni_items kind='plenary' by tools/ni_pull.py, whole window (an Order
Paper is small and "what is the Assembly doing next week" wants the whole
answer), classified on title for the OURS mark.

### GetAllCurrentMembers is BROKEN upstream, and the fallback lags (2026-08-19)

Found by rehearsing the weekly workflow, which is exactly what a rehearsal is
for: the run printed "0 sitting MLAs stored" and then "no gaps".

`members.asmx/GetAllCurrentMembers_JSON` answers **HTTP 200 with
`{"AllMembersList": null}`** -- a success carrying nothing, three times in a
row. It is that one operation, not the service: `GetAllMembers_JSON` (161KB),
`GetAllConstituencies_JSON` and `GetAllMembersByGivenDate_JSON` all still
return data. This is the "block disguised as success" class already recorded
for the UN sources, and it is the most dangerous shape of failure because
nothing raises.

`GetAllMembersByGivenDate_JSON` for today is the same payload shape, so
`parse_members` serves it unchanged -- but it **LAGS**:

| specificDate | members |
| --- | --- |
| 2026-08-19 (today) | **0** |
| 2026-08-18 | 90 |
| 2026-08-17 | 90 |
| 2026-08-15 | 90 |
| 2026-08-12 | 90 |

So a fallback that asked only for today would ALSO have come back empty, and
the Saturday 06:00 run would never have refreshed the roster -- the join table
every attribution depends on -- while reporting no gaps. `fetch_members` now
steps back up to `MEMBER_FALLBACK_DAYS = 7`, stops at the first populated day,
and returns its SOURCE ("by-date fallback (2026-08-18)") so a fallback roster
can never read as the primary. Verified live: 90 members, correct party split.

Two rules restated, because this broke both:
  * An empty-but-errorless reply is a GAP, not a zero. `resolve_dates` already
    applied this to the by-date roster; the current roster was the
    inconsistent one, and `ni_pull` now records a gap for an empty roster AND
    for a successful-but-fallback one.
  * An empty fallback is not a successful fallback. The first version of the
    fix returned `([], "by-date fallback (...)")` when the fallback was also
    empty -- the same trap one level down, caught by a test.

Also fixed in the same rehearsal: an ANSWERED question is final, so its
GetQuestionDetails call is made once. 203 of 217 stored questions (94%)
already held an answer and were being re-fetched every week to learn nothing;
the enrichment loop was 8 of the run's 10.5 minutes. Unanswered questions are
still re-fetched -- the answer arrives later and that is the one case a row can
change. A `carry` helper keeps a skipped fetch from blanking a column a
previous run filled. Measured: ni_pull 509s -> 285s.

### NI motion text: GetPlenaryDetails closes the motions zero (2026-08-19)

`plenary.asmx/GetPlenaryDetails_JSON?documentid=` returns a plenary item's
operative **Text**. `GetNoDayNamedMotions_JSON` gives only DocumentID,
MotionCategory, Title, TabledDate and MotionTablers -- a three-to-six-word
title and no body -- which is why 0 of 33 motions classified for as long as the
feed existed. The monitor's own honesty text named this: "the endpoint gives no
motion body... the fix is the motion text."

Measured after the fix: **3 of 33 match on their wording, 0 of 33 matched on
their title.** The best find is the case for the whole exercise:

  "Women's Rights in Northern Ireland Prisons" (Independent, unscheduled)
  -> area 5 on single-sex space*, For Women Scotland, transgender,
     women's prison*

The title alone misses it because "women's prison" is not contiguous in
"Northern Ireland Prisons"; the body cites the For Women Scotland judgment
directly. It is also the same subject as Justice Bill amendment 97
(accommodation of women prisoners) -- one issue, two vehicles, which is the
kind of thread a watching brief exists to see. Also caught: "Modernising
Divorce Laws" -> area 9 (no-fault divorce) and "Standing up to Racism" ->
areas 7, 11.

The fetch CANNOT be gated on a prior match the way question enrichment is: the
title is the thing that fails to classify, so there is nothing to gate on. It
is 33 requests, and a motion already holding its `body` is skipped -- a tabled
text does not change, and a scheduled motion leaves the no-day-named list
rather than being rewritten in place. Stored in the new `ni_items.body` column
whole, so re-classification after a taxonomy regeneration is offline.

Classified with `filter_item` on (title, body), not `match_passages`: a motion
is a whole short document, the same reasoning as an amendment in ni_classify.

Still unclassifiable from this route: nothing. The remaining motions genuinely
are not ours -- rural transport, childhood cancer awareness, waiting lists.

### NI committee agendas: the subject, not just the room (2026-08-19)

`plenary.asmx/GetCommitteeAgendaItemsCommitteeMeetingId?eventId=` returns a
committee meeting's agenda, keyed on the event id the business diary already
stores. This closes the gap the monitor named: the diary gives a committee NAME
and a room, so an OURS mark on it meant the committee was ours, never the
agenda.

**XML ONLY.** This operation has no `_JSON` sibling -- asking for one returns
500 "Web Service method name is not valid". The three `GetCommitteeAgendaItems*`
operations are the only ones on plenary.asmx without JSON variants, so this is
the one NI feed parsed with ElementTree.

**The key is (event_id, ItemOrder), NOT ItemId.** One subject occupies several
slots because a committee commonly runs an item in public and then again in
closed session: the 20 August meeting listed three EU regulations in public and
the same three closed, so ItemId repeated and keying on it collapsed nine slots
to four -- taking the public/closed distinction with them. `AgendaItem.closed`
surfaces that, because a closed session cannot be observed and that changes what
a campaign can do about it.

Measured across the stored 60-day diary: **80 slots over 11 meetings, 1 on our
ground, 6 meetings with no agenda published yet** (correctly reported as such
rather than as an empty agenda -- a meeting weeks out often has none).

The one hit is the argument for the feature:

  2026-09-09  Committee for FINANCE
  -> "Marriage and Civil Partnership Bill - Committee Deliberation"  area 9

Nobody would think to look for a marriage bill at the Finance committee, and
"Committee for Finance" classifies to nothing. Three weeks' notice of a
committee deliberation on it is exactly what a forward view is for.

An empty agenda is NOT a gap; a fetch error is. Yield will be low most weeks --
committee business is overwhelmingly budgets, EU regulations and departmental
briefings -- which is an argument for the OURS filter, not against the feed.

Motions are stored WHETHER OR NOT they match, like the business diary. Storing
only matches meant the body cache held only matches, so the 30 non-matching
motions were re-fetched every week -- the second run reported "30 newly
fetched" -- and a taxonomy regeneration could not re-test a motion whose
wording had been discarded. The monitor filters on `areas` at display time and
prints how many of the tabled motions matched, so a small hit count reads as
the filter working rather than as a thin feed.

### NI motion sponsorship: the 5CA's missing middle (2026-08-19)

`plenary.asmx/GetPlenaryTablers_JSON?documentId=` gives who tabled a plenary
item, with `TablerPersonID` and -- the part that matters -- a
**`TablerSequence`**. Sequence 1 is the PROPOSER; 2+ are co-signatories, which
is the same distinction Westminster draws between sponsoring an EDM (weight 3)
and signing one (weight 2). NI previously had votes (which need a human meaning
line) and questions (activity, never direction) and nothing in between.

The motion list's own `MotionTablers` string cannot do this job, twice over:

  * It carries no PersonId, so it cannot be joined to the roster or to
    ni_affiliations for party-as-at-date.
  * **Its order after the first name is NOT the tabling sequence.** Measured on
    motion 448545: the string reads Armstrong / Donnelly / McReynolds /
    McMurray, where the real sequence is Armstrong(1) / McMurray(2) /
    McReynolds(3) / Donnelly(4). The proposer happens to come first in both, so
    inferring sequence from the string looks right and is wrong from position 2.

Fetched only for motions already classified into an area -- genuinely gateable
here, unlike the motion body, because classification has happened by that point.

THE FINDING THAT JUSTIFIES IT. The women's-prisons motion (491925) was PROPOSED
by Mr Doug Beattie MC on 2026-06-22, and Beattie then voted AYE on Justice Bill
amendment 97 (accommodation of women prisoners) on 2026-06-30. Two independent
acts on one subject, eight days apart, in two different vehicles -- and the
as-at party resolution shows he had left the UUP a fortnight earlier (UUP on
2026-06-08, Independent by 2026-06-22). A vote alone is one data point; a vote
plus the motion the member authored is a pattern, which is what a 5CA column is
supposed to rest on.

Sponsorship enters the 5CA through `motions:` in config/ni_stance.yaml, on the
same terms as divisions: a human writes what sponsoring the text MEANS, and a
`draft: true` entry places nobody. The SEQUENCE changes the evidence weight,
never the direction -- a co-signatory advances the same text as the proposer,
just less prominently -- so `NI_KIND_WEIGHT` is vote 5 > motion 3 >
motion-signed 2 > question 1, and a recorded vote outranks a signature of equal
magnitude because it is the only act with a recorded direction.

Two of the three classified motions are deliberately left WITHOUT a reading:
"Standing up to Racism" (areas 7, 11) and "Modernising Divorce Laws" (area 9)
are neither ours nor against us on their text, and inventing a direction to
fill a cell is what that file exists to prevent. They appear as evidence with
no placement.

Fixture correction found while doing this: tests/test_ni_store.py used person id
5340 for Beattie under a docstring claiming "his real person id". His real id is
5786. The tests passed because they were self-consistent, but the docstring was
false; corrected and verified against the live roster.

### NI ministerial answers: read the refusals (2026-08-19)

203 of 217 stored questions already hold their answer, so reading them costs no
fetches. What that is worth is NOT what it first looks like.

**Area discovery is nearly worthless here.** Classifying the answer text finds
7 of 203 answers carrying an area the question lacked -- one per area, spread
evenly, i.e. noise. Measured before building, and it is why this feature is not
"classify the answers".

**The SHAPE of the answer is the value.** 28 of 203 (14%) decline: the data is
not held, no guidance was issued, the matter is not Northern Ireland's, or no
position has settled. No answer matches two shapes, so 28 pattern hits means 28
distinct answers -- checked, because the first version of this module scored
only 14 and the gap turned out to be two phrases dropped when the patterns were
rewritten from the measuring probe: `responsibility of/rests with/lies with`
(8 answers, "not a policy or legislative responsibility of my Department") and
`in due course` (6). Both restored, both now carrying a regression test. The
lesson is the one this repo keeps relearning: a rewrite that narrows a pattern
looks identical until you compare its count against the measurement it came
from. Those are the quotable ones, and the phrasings recur, so
they are matched structurally -- the same approach as emerging.rights_claims,
a pattern over how government answers rather than a list of subjects:

| shape | count | real example |
| --- | --- | --- |
| not our remit | 10 | EHRC guidance is from "a body which does not have functions in Northern Ireland" |
| no settled position | 8 | a draft report's contents "do not represent the Department's settled position" |
| no policy issued | 5 | "My Department has not issued standalone guidance" (chaplaincy + safe access zones) |
| data not held | 4 | "does not hold information on the indication for which drugs have been prescribed" (puberty blockers) |
| passed to another body | 1 | responsibility "transferred ... to local councils in 2015" |

175 answers carry no shape at all, which is the correct result: they are
substantive. `shape()` returning '' is a real answer, not an unclassified one.

Ordered most-specific first, so an answer that declines BOTH the remit and the
data reads as the remit refusal -- the harder wall.

`quote()` returns the SENTENCE carrying the refusal rather than a slice: an
answer averages 980 characters and runs to 4,733, and the opening sentence is
usually a pleasantry ("I recognise the valuable role that chaplaincy services
play...") while the refusal is two sentences later.

**answer_areas / answer_terms / answer_shape are stored SEPARATELY from
`areas`**, and must stay that way. `areas` is the MLA's evidence and feeds the
5CA; a Minister's reply is not the asker's position, and merging them would
credit a member with ground they never took. A test asserts tools/ni_5ca.py
contains neither answer_areas nor answer_shape.

Known limitation, recorded rather than papered over: only answers to questions
that ALREADY matched the taxonomy are held, because detail is fetched only for
matches. An answer on our ground to a question that is not would be missed.
Catching that would mean a detail fetch for every swept question -- thousands --
and since the sweep terms ARE our vocabulary, a swept question that fails the
taxonomy but whose answer passes it is a narrow case. Not built.

Classification happens at store time in ni_pull, so it backfills with no fetch:
every matched question is re-stored on each run.

## Written Questions sweep terms for area 7 (2026-08-20)

Measured with `tools/check_sweep_terms.py` when area 7 was widened to civil
liberties. **Read the tool's `state` with care: it reflects the total only.**
Every term below was judged on its newest headings, and two that the tool
called "good" were rejected on topicality.

| term | total | newest headings | verdict |
|---|---|---|---|
| `pandemic-treaty` | 5 | Disease Control: International Cooperation | keep |
| `pandemic-accord` | 7 | Development Aid: Health | keep, marginal but tiny |
| `digital-ID` | 430 | Digital ID Advisory Group | keep |
| `digital-identity` | 194 | Proof of Identity: Digital Technology | keep |
| `CBDC` | 34 | Central Bank Digital Currencies | keep |
| `IHR` | 95 | **Antisemitism**, Antisemitism | REJECT |
| `health-regulations` | 234 | **Health Hazards: Chemicals** | REJECT |
| `international-health-regulations` | — | HTTP 500 | cannot serve |
| `international health regulations` | — | HTTP 500 | cannot serve |
| `international` (bare) | — | HTTP 500 | cannot serve |

Two findings worth keeping.

**`IHR` matches IHRA in the search.** 95 results whose newest are about
antisemitism: the API matches loosely and picks up the International Holocaust
Remembrance Alliance definition. Our own taxonomy term `IHR` does NOT have this
problem — it is ALL-CAPS so it matches case-sensitively, and it is
word-anchored, tested directly against "the IHRA definition of antisemitism"
and three variants, all correctly rejected. The looseness is the API's, not the
regex's.

**Anything containing "international" answers HTTP 500.** The hyphenated form,
the spaced form and the bare word all fail, so there is no phrasing that
reaches the International Health Regulations through this endpoint. The gap is
recorded in `config/settings.yaml` rather than left to look like coverage;
`pandemic-treaty` and `pandemic-accord` overlap the same material, and the
taxonomy still classifies IHR correctly in anything another term fetches.

**Cost shape of a sweep term.** `pqs.fetch_questions(client, term, take=6)`
takes six per term per run whatever the total, so a term with 430 matches costs
the same as one with 5 — six items into the paid triage pass. Adding five terms
adds at most 30 items a week. This is why a high total is a *precision* problem
(the six you get are the newest of mostly-irrelevant matches), not a cost one.

### What the first real run taught (w/c 2026-08-24)

The pull ran clean and produced **0 items awaiting review**, which is correct
and worth understanding.

`run_weekly` keeps only questions answered within **7 days** of the week start
(`since = week_start - 7`, then `pqs.since()` filters client-side). Every new
term's newest answer predates that window:

| term | lifetime total | newest ANSWERED | verdict |
|---|---|---|---|
| `digital-ID` | 430 | 2026-07-17 | live |
| `digital-identity` | 194 | 2026-07 era | live |
| `CBDC` | 34 | 2025-07-24 | dormant |
| `pandemic-treaty` | 5 | **2023-04-24** | dormant |
| `pandemic-accord` | 7 | 2023 era | dormant |

**`check_sweep_terms.py` measures the wrong thing for this purpose.** It reports
a lifetime total and the newest headings, so it catches an imprecise term — but
it cannot tell a live term from a dormant one, and the weekly only ever sees a
7-day window. "5 matches, all on topic" read as a good term; in fact Parliament
stopped asking written questions about the pandemic treaty in 2023, so that
term will essentially never contribute. Judge a candidate on **the date of its
newest answer**, not its total. The dormant terms are kept and labelled: they
cost at most six items in the week they finally fire.

Combined with summer recess (no questions answered since 17 August on any of
the 44 terms), the run cost effectively nothing — no items reached the paid
triage pass at all.

### The Hansard sweep returning zero: RESOLVED, it was recess

All 44 archives read `TotalResultCount: 0`, including `assisted-suicide` and
`age-verification`, and the previous run was the same. **Not a bug.** The
weekly asks Hansard for the EDITION WEEK only:

```python
hansard.search_contributions(client, hansard.spoken_form(term),
                             week_start.isoformat(), week_end.isoformat())
```

Probed live to confirm, rather than reasoned about:

| term | range | total | newest |
|---|---|---|---|
| assisted dying | 2026-08-24..30 | 0 | — |
| assisted dying | 2026-08-17..23 | 0 | — |
| assisted dying | June 2026 | 47 | 2026-06-23 |
| assisted dying | all 2026 | 522 | 2026-07-03 |
| digital ID | all 2026 | 1189 | 2026-07-23 |

The last sitting contributions are late July; the House is in summer recess.
Zero is the correct answer for both weeks pulled.

**What misled me was our own archive filename.** The slug was
`search-{term}-{start[:4]}-s{skip}`, so a one-week request was filed as
`hansard_search-digital-id-2026-s0.json.gz` — which reads as a whole-year
search, making 44 legitimate zeroes look like a broken sweep. The slug now
carries the full range (`...-2026-08-24-to-2026-08-30-s0`), with a test that two
weeks in one year cannot share a slug.

### Hansard splits a phrase into words, and the taxonomy catches it

`SearchTerms` in the response for "digital ID" comes back as
`['digital', 'id']` — the API searches the words separately, which is why the
term reports 1189 contributions for 2026. The pipeline is self-correcting:
every contribution is re-filtered through the taxonomy, which wants the exact
phrase. **Of the first 100 fetched, 11 passed and 89 were dropped.** So the real
ledger yield for `digital-ID` is roughly 5-6 rows per sitting week, not 50.

Corrected per-term picture for the five new terms, 2026:

| term | Hansard 2026 | newest | written questions |
|---|---|---|---|
| `digital-ID` | 1189 raw (~11% survive) | 2026-07-23 | live, 2026-07-17 |
| `digital-identity` | 72 | 2026-07-23 | live |
| `pandemic-treaty` | **3** | **2026-07-14** | dormant since 2023 |
| `pandemic-accord` | **1** | **2026-07-16** | dormant since 2023 |
| `CBDC` | 0 | — | dormant, 2025-07-24 |

**This corrects the "DORMANT" labels recorded above.** `pandemic-treaty` and
`pandemic-accord` are dormant only in WRITTEN QUESTIONS; they are live in
DEBATES as recently as July 2026. A sweep term feeds both APIs, so judging it on
one of them was measuring half the picture. Only `CBDC` is dormant in both.

**And it corrects the cost claim.** Hansard contributions do NOT go through the
paid triage pass — `_hansard()` calls `intel.record_event` into the MP ledger,
never `store_item` — so the "at most 30 items a week" figure for triage stands.
But it covered only the PQ side: Hansard also adds ledger rows, and those feed
MP intelligence and area 7's 5CA.

## What publishes on a Monday, and two guards worth knowing (2026-08-20)

Audited after clearing a `brief_log` rejection nearly caused an unrequested
Drive upload. `run_monday.py` has five outward-facing steps and each has its own
gate:

| step | gate | state on 2026-08-20 |
|---|---|---|
| Slack edition + canvas | a `publish_log` row for the week | w/c 08-24 absent -> **will post** |
| Asana reading task | same as above | will be created |
| partner site deploy | none (always) | will deploy |
| new briefs (each creates an Asana approval task) | slug absent from `brief_log` | "nothing new" -> none |
| `check_brief_approvals` | `status='pending' AND asana_gid IS NOT NULL` | empty |
| `publish_briefs_to_drive` | `status='pending' AND drive_file_id IS NULL` | empty |

All six briefs are `rejected`, so the two brief-publishing queues are inert.

**`rejected` is load-bearing in two places, not one.** `make_briefs` refuses to
regenerate it, AND the Drive publisher refuses to publish it. Clearing a
`brief_log` row to rebuild a brief for inspection re-arms a scheduled
outward-facing job. Restore the row, or set `drive_file_id` to a sentinel,
before the next Monday run.

**A manual pull silently disables the scheduled one.** `pull()` guards on
`pull_log`, and the Sunday workflow runs `run_weekly.py --pull "$WEEK"` with no
`--force`. On a Sunday `$WEEK` is tomorrow's Monday, so pulling the NEXT week by
hand mid-week writes the row that Sunday's run then trips over: it prints
"already pulled", collects nothing, and Monday publishes an edition built from
the older data. Found here because the next week had been pulled on the Thursday
to exercise new sweep terms; the row was deleted so Sunday runs normally.

If a mid-week pull of the coming week is ever wanted deliberately, delete its
`pull_log` row afterwards or expect the Sunday run to no-op.

Other scheduled workflows, checked at the same time: `ni-weekly` (Sat 06:00 and
14:00 UTC) is a pull with no publish attached, so NI still cannot reach Slack;
`un-calls-weekly` has its cron **commented out** and is dispatch-only, so nothing
UN publishes (unpaused 13 October 2026: every weekday, a DM to Chris only, Mac
Mini first); `upr-monthly` is the 3rd of the month. Only `monday-publish`
publishes.

## The WHO name needed the same guard as the acronym (v0.8, 2026-08-20)

Found by reading the full NI monitor after widening area 7. The motion
**"Addressing the Mental Health Crisis"** was showing at area 7, matched on
`World Health Organisation` — and its text only says its recommendations

> align with recent calls from the World Health Organisation and the United
> Nations for systematic mental health reform

WHO as a research citation, not health sovereignty. At v0.6 the acronym `WHO`
was carefully protected — all-caps for case-sensitivity, plus a `[with:
pandemic, treaty, "health regulations", accord]` guard — and the **spelled-out
name was left unguarded**, which is the same term with none of the protection.
Any health motion citing WHO would have matched.

Both spellings now carry the same guard. Blast radius when found: one stored row
in `ni_items`, none in `mp_events`. NI matched motions went 4 to 3, and the
remaining three are right: Modernising Divorce Laws [9], Standing up to Racism
[7, 11], Women's Rights in Northern Ireland Prisons [5].

**The lesson is about guarding a concept, not a string.** Guarding `WHO` while
leaving `World Health Organisation` open protected the spelling, not the
meaning. When a term needs company, every way of writing that term needs the
same company.

## Holyrood open data, probed 2026-08-20 (phase 1 of the watching brief)

`data.parliament.scot/api/*`, keyless. The full endpoint index is at
`/api/apilist` (209 entries). Traps found by probing, not reading:

* **The API list lies about votes.** It advertises `Votesmotions` (plural),
  which 404s for every year. The real endpoint is singular lowercase
  `votesmotion?year=N` (19MB / 19,473 per-MSP rows for 2026).
* **The motions endpoint ignores `?year=`.** It accepts the parameter and
  serves the full 110MB / 84,751-row dump since 1999 either way. Check sizes,
  not status codes.
* **No search API exists** -- questions come as whole-year dumps
  (`Motionsquestionsanswersquestions?year=N`, 7MB / 4,717 rows for 2026). So
  the Holyrood brief has NO sweep terms: the taxonomy classifies every row,
  and the entire NI/Westminster family of search-term traps (loose matching,
  hyphen sensitivity, dormant terms) does not exist here.
* **Answers arrive inline** on the question row (`AnswerText`), so there is no
  per-answer fetch to guard -- the thing NI spent 8 minutes a week on until
  guarded.
* **Party history is native date ranges** (`/api/memberparties`,
  `ValidFromDate`/`ValidUntilDate`, null = current; 976 rows, and exactly 129
  current = the chamber). Party-as-at-date needs no reconstruction.
* **Year dumps are fetched with `archive=False`** (new HttpClient option):
  data/raw is committed to git weekly and the API serves these canonically by
  year, re-fetchable at will. `sp_items.body` stores the text whole, so
  offline re-classification (`sp_pull.py --reclassify`) never re-fetches.
* Text carries HTML entities (`&rsquo;`, `&pound;`) -- unescape before
  classifying or phrase terms fail on the entity.
* The Official Report is `orsplenarymeeting?year=N` (65MB for 2026) --
  phase 3, offline classification like NI Hansard. Committee reports are
  `Orscommitteemeeting?year=N` and the apilist stops advertising it after
  2024; unverified whether later years exist.

First pull: 15,297 rows (4,717 questions 2026 + 10,580 motions since
2024-01-01), 146 questions and 113 tier-1 motions on our ground. The chamber is
session 7 (post-May-2026 election): S7W references, Reform UK MSPs on the
roster.

### Two taxonomy bugs Holyrood exposed, one of them Westminster's

* **`RSE` is also the Royal Society of Edinburgh.** 3 of the first 5 Scottish
  rows matching the term were the Society. Guarded with education company at
  v0.9; measured first -- all 4 real Westminster excerpts keep company.
* **`Law Commission` was a Westminster false-positive factory.** 141 ledger
  lines match it and only 6 keep marriage/family company -- the rest are
  leasehold, digital wills, self-harm internet regulation, quietly inflating
  area 9 evidence in the Westminster 5CA all along. Guarded at v0.9. The
  STORED mp_events areas are stale until the next ledger backfill re-runs;
  recorded here so the inflation is known before it is fixed.

### The tier gate

Holyrood tables thousands of congratulatory motions a year, and tier-2
vocabulary alone filed a dental-charity fundraiser under assisted dying
("hospice") and a stoma-friendly airport under sex-based rights ("changing
room*"). `sp_items.tier` records the match tier; the monitor shows tier 1
(113 motions, genuinely ours) and counts tier-2-only rows as held. Westminster
gates tier 2 behind paid triage; the watching brief gates it behind a column,
for free.

## Holyrood phase 2: divisions (2026-08-20)

`votesmotion?year=N` ingested for 2024-2026: **656 divisions, 84,567 vote
positions**, 58 classified by their own motion's wording (24 tier-1), zero
unlinked references. The headline record arrived whole: the Assisted Dying
(Scotland) Bill's Stage 3 defeat on 2026-03-17, 57-69, with all 129 MSPs'
positions -- alongside its Stage 1 (70-56) and the financial resolution
(70-31), so the trajectory is queryable.

Findings that shaped the code:

* **Two Detail schemas coexist in one dump.** Most rows carry
  `MotionAgendaItemID`; 1,419 of 19,473 rows in 2026 -- 11 whole divisions --
  carry `BackupAgendaItemID` instead. Keying on the first alone silently
  dropped those 11, caught only by cross-checking the division count against
  an independent (reference, time) grouping. The stored key is prefixed
  (`m<id>` / `b<id>`) so the two ID spaces cannot collide. Regression-tested
  with one fixture division per schema.
* **Classification is an exact-key join, not text matching.** A division's
  reference `S7M-00469.5` IS amendment 5 to motion S7M-00469, and both are
  rows in the motions dump with their own full text, already in sp_items.
  The thing NI needed a Hansard amendment parser for arrives here as a
  foreign key. A division whose reference is absent from sp_items is stored
  unclassified and counted, never guessed.
* **Every MSP appears in every division** (129/128 rows), with `Not Voted`
  and `Abstain` as first-class values -- absence is data. The API also stamps
  each vote row with the voter's party at the time AND `MSPSharesParty`, its
  own whip-agreement flag, which the 5CA phase can use directly.

## Holyrood phase 4: stance file, 5CA, weekly workflow (2026-08-20)

* **config/sp_stance.yaml** -- same contract as NI: a human writes what a vote
  means, `draft: true` places nobody, sign conflicts flagged never averaged.
  Seeded with THREE drafts, texts quoted from the words voted on: the Stage 3
  passage vote (S6M-21005, aye -2 / no +2 -- the vote that killed the Bill),
  Stage 1 general principles (S6M-17416, aye -1 / no +1, weaker by the
  allow-scrutiny convention: 13 more ayes than Stage 3), and the wrecking
  amendment to Protecting Single-sex Spaces (S6M-16755.3, aye -1 / no +1,
  with a confirmation caution: its Equality Act citation reads differently
  post-For Women Scotland than it did in March 2025). Two candidates were
  deliberately NOT seeded -- their stored texts truncate before the operative
  words, and a meaning line must be drafted from what was voted on.
* **tools/sp_5ca.py** -- 129 current MSPs, placement only from confirmed
  meaning lines; questions are activity, not direction. Holyrood adds a
  REBELLED marker on evidence lines from the API's own MSPSharesParty flag --
  a chosen act against the party line, free with the data. All-draft run
  verified: 67 of 129 with evidence, 0 placed. (67 not 129: the assisted
  dying votes are session-6 divisions, so only re-elected MSPs carry them.)
* **Motionsquestionsanswerssupports answered 503** twice on 2026-08-20, so
  co-signatories are not held; proposer sponsorship works via the motion's own
  msp_id. Retry when adding motion meaning lines.
* **.github/workflows/sp-weekly.yml** -- Friday 06:00 UTC + 14:00 retry
  (Holyrood sits Tue-Thu; clear of NI Sat, Sunday pull, Monday publish), same
  parl-monitor-state concurrency group, NO publish step, separation-tested.
* Fixed in passing: a stray Arabic character in the Vote dataclass field name
  (`party_abbر`) -- Python accepts unicode identifiers, so it compiled and
  passed tests while being untypeable.

## The corrective ledger backfill (2026-08-21)

The two documented defects in stored Westminster data are fixed, and the
numbers are large enough to matter.

**The hyphen under-collection was a third of the debate ledger.** Re-running
backfill_hansard (now via `spoken_form`) over all 44 terms, 2020->today, grew
debate events from **15,199 to 20,632** -- 5,433 speeches (+36%) that the
hyphenated searches never returned. The single biggest recoveries were
home-education (~1,470) and the migration family; abortion-clinics, the term
that exposed the bug (0 hyphenated vs 3 spaced), recovered ~140.

**The Law Commission / RSE inflation is gone.** retag_passages re-derived
every pq and debate row offline from data/raw (full text coverage, zero
rows without archived text). Rows carrying area 9 fell from **368 to 133**
(debate 342->115, pq 26->18) -- nearly two-thirds of the marriage-and-family
evidence was leasehold, digital wills, hate-crime and elections material
admitted by the unguarded "Law Commission". The regenerated area 9 sheet
reads ++2 +9 0x629 -7 --3 on 54 MPs with evidence: a much smaller, much more
honest sheet.

Order of operations that worked: re-fetch first (refreshes areas at store
time AND recovers missing speeches, since record_event upserts on conflict),
then retag as the offline sweep for anything the re-fetch did not touch.
The PQ side needed retag alone -- its raw archives held full text for all
3,846 rows.

## Holyrood has TWO vote classes, and votesmotion carries only one (2026-08-21)

Christopher asked why not all votes were included; he was right that they were
not. `votesmotion` carries MOTION decisions (final passage, amendments to
motions) with per-MSP votes. **Bill AMENDMENT divisions -- Stage 2/3 amendment
votes -- exist only in the Official Report, as prose aggregates**: "The result
of the division is: For 47, Against 67, Abstentions 0. Amendment 6 disagreed
to." In 2026 that second class was **530 of 672** division results, including
all **215** of the Assisted Dying Bill's Stage 3 amendment fight on 13 March.

Now harvested into sp_divisions with `source='official-report'` and the
amendment number and outcome parsed from the same row (measured first: exactly
one result per contribution row, and the outcome always sits in the same
text). Rows citing a motion reference (142 in 2026) are skipped as duplicates
of votesmotion. 1,348 stored for 2024-2026, 217 on our ground by bill heading.

**No per-member roll-call exists anywhere in the open data** for this class --
the OR prints aggregates only -- so these divisions are record and context and
can never place anyone in a 5CA.

CLOSED as not-published (probed 2026-08-21, so nobody chases it again): the
website route does not exist either. parliament.scot's votes-and-motions app
(a Sitecore search at /api/sitecore/VotesMotionsSearch/SearchVotes) serves
MOTION references only -- the same class votesmotion already covers with
per-MSP votes. The assisted dying bill page's Stage 3 documents are marshalled
lists and groupings, with no results-of-divisions document; the old
votes-and-divisions URL now redirects to the National Records web archive
behind a bot challenge. The rolls for bill amendment divisions are simply not
published: the chamber's electronic voting records them, but only the
aggregate reaches any public surface. Aggregate context is the ceiling.

Also confirmed today: S6M-17416 (Stage 1 general principles, aye -1 / no +1 --
weights stand, Stage 1 ayes include allow-scrutiny votes). Two of three
meaning lines are now confirmed; the assisted-dying 5CA places from both.

## Holyrood phase 3: Official Report speeches (2026-08-21)

Speeches now ride the SAME 65MB-per-year OR fetch as the bill-amendment
divisions -- `fetch_or_payload` serves both parsers, so the weekly transfer
did not grow. 3,516 speech events stored for 2025-2026 in `sp_events`,
passage-matched (the whole-contribution match rate is ~0.5%; median
contribution is 393 chars), every speaker joining sp_members by Person.ID
(193 of 193 in 2026).

Speeches are ACTIVITY evidence in the SP 5CA, never direction: the watching
brief has no Claude stance scoring, so a speech contributes a dated, quotable
excerpt to an MSP's Comments and can never place them. This is deliberately
WEAKER than Westminster, where speeches feed the paid stance pass -- the
watching-brief rule (nothing estimates a stance) outranks evidence richness.

Learned the hard way in the same hour: running this harvest while the
Westminster stance catch-up was writing crashed the catch-up with "database
is locked" -- one SQLite file, two writers. The catch-up is idempotent per
batch so nothing paid for was lost, but the rule is now explicit: ONE WRITER
AT A TIME against data/parl-monitor.db; long-running scoring gets the store
to itself.

## Forward view and new-bill flagging for the devolved briefs (2026-08-21)

Christopher asked whether Holyrood and NI have a what's-coming and new-bill
flag like Westminster's. They do now, each shaped by what its sources offer.

**Holyrood.** `/api/events` is NOT a forward diary -- it is sponsored
exhibitions history, zero future rows (probed). The real forward diary is the
weekly BUSINESS PROGRAMME MOTION, whose full text we already store; the
monitor prints the newest one, its taxonomy matches, and says STALE honestly
when the chamber is not sitting. Bills: `/api/bills` (identity only) joined to
`/api/BillStages` gives every bill's latest stage machine-readably -- the
thing scotland.py had to scrape a status sentence for. sp_bills holds all 473
(8 on our ground by title), and the weekly pull prints NEW BILL lines for
anything absent the previous run. No auto-watching: a human adds the watch.

**NI.** The Order Paper (kind='plenary', already ingested) IS the forward
diary and already renders. Bills have NO machine route: the open-data host
serves no legislation feed (probed: only hansard/members/organisations/
plenary/questions exist) and AIMS renders via JavaScript. So the earliest
machine-visible signal of a new bill is its first appearance in forward
business, and ni_monitor now flags any Bill named there that is not in
config/ni_watch.yaml -- for a human watch decision, never auto-added.

## Senedd, probed 2026-08-21 (phase 0 + phase 1: written questions)

The messiest of the four estates. What exists and what does not:

* **No data API.** No open-data portal answers; senedd.wales/api 404s; the
  ModernGov XML exports (`?XML=1`) serve HTML shells; the Record's
  `/Search/?q=` IGNORES its query server-side -- three different terms
  returned byte-identical pages with the same 8 links. Do not build on it.
* **What works: the Record's per-id pages.**
  `record.senedd.wales/WrittenQuestion/<id>`: dense sequential integers
  (~93000 = May 2024 -> ~100230 = Aug 2026, ~60/week). A nonexistent id
  serves the 167KB site shell WITHOUT a "Tabled on" line -- that absence is
  the miss signature. Discovery is therefore ID-WALKING: forward until 40
  straight misses, backward until tabled dates pass the floor. No search
  means no sweep terms; the taxonomy classifies every question (Holyrood's
  property, by the opposite route).
* **Answered pages carry the answer inline** ("Answered by <minister> |
  Answered on <date>" + full text); a "(w)" marker means tabled in Welsh.
* **The WAF and the honest User-Agent.** record.senedd.wales accepts the
  project's CitizenGO UA. business.senedd.wales (ModernGov: member pages
  with PARTY, committees, meetings) rejects it with 403 and answers only to
  browser UAs. So phase 1 holds NO PARTY -- name and constituency only --
  because impersonating a browser to route around a WAF is a decision for
  Christopher, not a quiet default. The ModernGov SOAP WSDL exists
  (mgWebService.asmx: GetCommittees, GetMeetings, GetAllMeetingsByDate...)
  behind the same wall.
* **Votes**: plenary votes live inside Record meeting pages -- unprobed;
  phase 2.
* Shell PATH note: this machine's shell lost its PATH mid-session; the
  Senedd probes ran with absolute paths. Unrelated to the estate.

Phase 1 shipped: `src/ingest/senedd.py` (positional parser anchored on the WQ
reference and Tabled line, tested on answered/pending/miss fixtures),
`sd_items` (body stored whole; answers kept for matched rows only),
`tools/sd_pull.py` (ID-walker, batch commits per 100 -- the one-writer
lesson pre-applied), `tools/sd_monitor.py`. Backfill to 2024-01-01 walks
~8,000 pages at the client's throttle.

## Senedd phase 2: plenary divisions via the undocumented XMLExport (2026-08-21)

The route came from reading mySociety's parlparse scraper (pyscraper/wa), not
from any Senedd documentation: `record.senedd.wales/XMLExport/?committee=P&page=N`
indexes sittings per PARLIAMENT (the parameter is misnamed: 700 = Sixth
Senedd, 908 = Seventh), each linking transcript XMLs and -- where divisions
happened -- a Votes XML of PER-MEMBER rows: division titles in both languages,
totals, result, and each MS's For/Against/Abstain. It accepts our honest
User-Agent.

Harvested 2024-01-01 onward: **941 divisions, 58,698 vote positions**, 17 on
our ground by debate title -- including the assisted dying member debate
(defeated 19-26, Oct 2024), all four Terminally Ill Adults Bill LCM divisions
(Feb 2026), and the Cass review debate quartet (May 2024) that mirrors
Holyrood's.

Two parser traps, both regression-tested:

* **The row wrapper embeds the parliament name** in older exports:
  `<XML_Plenary_Vote>` (Seventh) but `<XML_Plenary-SixthSenedd_Vote>`
  (Sixth). The exact-tag regex silently parsed the Sixth's two years to ZERO
  -- the same silent-suppression class as Holyrood's BackupAgendaItemID.
* **The division key is Contribution_ID.** `<ID>` is unique per ROW
  (member-level); grouping on it produced 480 one-voter "divisions" from a
  sitting that held 5 of 96 voters each.

Classification is by DEBATE TITLE -- coarser than Holyrood's motion-text
join; the vote names carry the subject but not the operative words. Phase 3
(transcript XMLs from the same index) sharpens it. No sd_stance.yaml yet:
every division is evidence, none places.

## Senedd shortlist probes under the authorised browser UA (2026-08-21)

Christopher authorised a browser User-Agent for business.senedd.wales ONLY
(the WAF rejects tool UAs generically; public data, no login; requests stay
throttled). Implemented as HttpClient.host_user_agents -- a per-host override
with the honest CitizenGO UA remaining the rule everywhere else.

What the probes then established:

* **Statements of Opinion: not found, possibly discontinued.** No route on
  the Record, no nav entry under senedd.wales/senedd-business/, no recent
  items in mgWhatsNew, and the site search returns only passing mentions.
  They existed under Standing Order 10.10 in earlier Senedds; the Seventh may
  simply not use them. Do not build against a guessed route; revisit if one
  ever appears in mgWhatsNew.
* **Bills: route found, buildable.** senedd.wales/senedd-business/legislation/
  (honest UA!) links per-bill ModernGov tracking pages
  (business.senedd.wales/mgIssueHistoryHome.aspx?IId=N). The landing page
  lists recently completed Acts; current bills need the listing one level
  deeper. Stage history lives on the per-bill pages. This is the Holyrood-
  style register + latest-stage build.
* **Committees: mgListCommittees.aspx answers** under the browser UA --
  the committee layer is unblocked when wanted.

## Senedd 5CA: name join and the placeable-vote record (2026-08-22)

`tools/sd_5ca.py` + `config/sd_stance.yaml` built. Findings that will bite
again if forgotten:

* **The Record vs parlparse name mismatch has three shapes**: diacritics
  (`Sian Gwenllian` vs `Siân Gwenllian` — NFKD strip fixes it), inserted
  middle names (`Benjamin Hodge Mckenna` vs `Benjamin McKenna`,
  `Dafydd Trystan Davies` vs `Dafydd Davies` — first+last-token fallback,
  refused when the pairing is ambiguous among sitting Members), and two
  names with **no roster row at all**: `Y Llywydd / The Llywydd` (the chair,
  recorded by office) and `Eluned Morgan`, whom parlparse stores as
  **"Mair Eluned"** with the surname missing entirely (end_date 2026-04-08,
  so a former Member either way — but the parlparse record itself is
  malformed, worth remembering if she reappears).
* **Most unmatched voters are former Members**, not join failures: area 2's
  divisions predate the May 2026 election (the AD member debate is Oct 2024,
  the LCM family Feb 2026 — both Sixth Senedd), so 31 of 61 AD voters no
  longer sit. The sheet reports the two buckets separately.
* **The one placeable division is 623756** (member debate on assisted dying,
  2024-10-23, rejected 19-26-9). Direction verified from meeting 14144's
  transcript: Julie Morgan moved the PRO-assisted-dying motion jointly with
  James Evans, Heledd Fychan and Adam Price, explicitly tied to the
  Leadbeater Bill. Cross-check that confirms the sheet: the − column comes
  out as exactly the surviving co-sponsors plus known supporters; the +
  column includes all Conservatives (0 For on the day).
* **The four TIA Bill LCM divisions are NOT PLACEABLE** (751826/751832/
  751837/751866): Mabon ap Gwynfor disclaimed the moral question in terms
  ("It does not involve deciding whether assisted dying is right or wrong"),
  and the splits are constitutional coalitions — amendment 1 carried by
  Plaid + Con against a Labour whip, while the substantive AD vote split
  every party. Mabon himself voted AGAINST assisted dying in Oct 2024 and
  moved the LCM amendments in 2026: the same member on "opposite" sides is
  the proof the LCM votes cannot discriminate on our issue.

## Holyrood committee scrutiny (2026-08-22, shortlist item 4)

* `data/api/committees` is IDENTITY ONLY (169 rows, half historical) and
  `events` is receptions and exhibitions, not business. The real committee
  surface is **`Orscommitteemeeting?year=N`**, which WORKS for 2025 and 2026
  even though the apilist stops advertising it at 2024 (42MB for 2026) --
  same row shape as the plenary OR plus a `Committee` block. Check the
  data, not the advertised list (the Votesmotions lesson again).
* The API **intermittently interleaves error strings in the row list** --
  one run saw a non-dict row where a re-probe saw 65,012 clean dicts.
  Parsers skip non-dict rows.
* Witnesses and officials carry a NULL Person block (names only in
  `Detail.SpeakerDisplayName`); of 157,365 contributions 2024-2026, 53,278
  are witness/official rows. The ledger keeps MSP rows only.
* Classification runs on the ITEM heading, never the committee's own name
  ('Equalities, Human Rights and Civil Justice Committee' must not area-tag
  every word said in that room -- the NI 'Committee for Finance' lesson,
  inverted). Stored heading is "Committee -- item" for display; keys are
  `occ<ContributionID>` to stay out of the plenary `orc` keyspace.
* Backfill 2024-2026: 2,606 matched MSP contributions across 14 committees.
  The signal is real: 1,598 are the Health, Social Care and Sport
  Committee's scrutiny of the Assisted Dying for Terminally Ill Adults
  (Scotland) Bill; safe access zones (583) and the Crime and Policing Bill
  LCM at Criminal Justice (a watched Westminster vehicle) follow. Weekly
  runs fetch the current year only; upserts make re-runs safe.

## Devolved government consultations (2026-08-22, shortlist item 5)

Three EXECUTIVE sources, one table (dg_consultations), one tool
(tools/dg_consultations.py), each nation pulled by its own weekly:

* **consult.gov.scot is Citizen Space with the JSON API DISABLED** -- every
  /api/<version>/consultations 404s (2.3, 2.4, 2.5, 3). The source is the
  finder page (`consultation_finder/?st=open`), which serves our honest UA.
* **consultations.nidirect.gov.uk** is the same Citizen Space markup and
  also serves the honest UA. Caveat: NI departments use the instance for
  EVERYTHING (staff surveys, job-fair registrations, "Crochet Club Feedback
  Form"), so the open list is 30 items of which most are not policy
  consultations -- classification does the sifting, nothing is suppressed.
* **www.gov.wales blocks every non-browser UA at CloudFront** (honest UA
  and bare curl both 403; browser UA 200). Christopher authorised the
  browser UA for this ONE host on 2026-08-22 (second entry in
  src/http.py's host_user_agents, same terms as business.senedd.wales).
* **gov.wales's ?status=open is SILENTLY IGNORED** -- the listing mixes
  open and closed either way. The form's real radio param is
  `field_consultation_status=1` (open), which also includes "Open call for
  evidence" items. Filter by the rendered type label, not the URL you
  wish worked.
* **No listing shows a closing date on any of the three.** Detail pages do
  ("Closes 29 Oct 2026" in Citizen Space's sidebar; "Consultation ends:"
  on gov.wales), so each NEW consultation costs one detail fetch; keys
  already holding a date are never refetched. Everything fetches
  archive=False -- gov.wales detail pages are 240KB each and data/raw is
  committed weekly.
* First pull: 63 open (11 Scotland, 22 Wales, 30 NI), 1 on our ground
  (NI refugee/asylum attitudes survey). Two known TAXONOMY gaps surfaced,
  flagged not silently added: "Religious Education" is not a term (NI's RE
  Core Syllabus consultation missed) and VAWG/justice vocabulary is not
  either (Scotland's "Protections in the justice system for women and
  girls" missed).

## Taxonomy v1.0: "religious education" (2026-08-22)

One term, measured first (24 devolved rows + 4 Westminster, all on-topic),
and it uncovered a bill the monitor was blind to: **SP Bill 66, Children
(Withdrawal from Religious Education and Amendment of UNCRC Compatibility
Duty) (Scotland) Bill -- PASSED Stage 3 66-51 on 2026-02-17**, with a
per-MSP roll call on all three stage votes (S6M-19866, S6M-20099,
S6M-20813) plus 24 amendment divisions, 491 committee scrutiny
contributions, and 13 motions/questions. All reclassified offline; the
divisions carry NO meaning lines (read-first before any -- the bill's
direction on parental rights needs the text, not the title). Westminster
ledger rows never captured under old vocabulary stay uncaptured until a
backfill re-run; the weekly applies v1.0 going forward. The NI RE Core
Syllabus consultation (the prompt for the term) closes 2026-09-30.

## Taxonomy v1.1: VAWG vocabulary at tier 2 (2026-08-22)

"violence against women and girls" + VAWG + VAWDASV, area 5 tier 2 --
measured first: 72 devolved + 103 Westminster rows, MOSTLY strategy
administration and awareness weeks, so the Equality Act treatment (triage
gates; the definition-of-woman / single-sex-services slice scores).
VAWDASV is the Welsh statutory frame the English phrase never matches.
Reclassify marked the Scottish "Protections in the justice system for
women and girls" consultation (the prompt) and surfaced TWO tier-2
divisions, held from display by the tier gate but stored: S6M-19970.2
(Conservative amendment to the VAWG motion, defeated 31-71, bundling
Supreme Court sex-definition compliance + Pam Gosal's Domestic Abuse Bill
+ grooming gangs -- a meaning-line candidate needing a read; possibly the
S7M-00446.2 omnibus shape, possibly the S6M-18016.1 placeable shape) and
S7M-00356.5 (third-sector funding, VAWG incidental). The earlier 10-minute
"hang" on the combined reclassify heredoc did not reproduce -- the same
pass ran in 0.6s standalone; wedged shell, not a code path.

## Senedd committees and the forward look (2026-08-24, shortlist items 4+5)

* **Plenary IS ModernGov committee 908.** `mgListCommittees.aspx` names every
  current body, and the XMLExport index accepts those SAME ids -- which is
  why the votes exporter's `committee=908` parameter worked all along. It was
  never a "parliament id": 700 and 908 are the Sixth and Seventh Senedd
  PLENARY committee ids. Committee sittings expose the identical English
  transcript XML.
* **The transcript wrapper embeds the VENUE, and the Plenary-only pattern
  silently returned ZERO for every committee.** Plenary says
  `XML_Plenary-SixthSenedd_English`, committees say
  `XML_HealthAndSocialCareCommittee_English`. Fixed with a backreferenced
  pattern (`<(XML_[^>\s]*_English)>...</\1>`) so an unseen venue still
  parses. Same trap as the votes XML, third time in this codebase -- when a
  Senedd wrapper name appears in a regex, assume it varies.
* **The forward look is the committee DETAIL page, in prose**: "The Committee
  will next meet on Thursday 17 September", with a `MId` link to that
  sitting. Often no year, so the year is inferred forward and never
  backwards. The AGENDA for a future sitting is published later ("The Agenda
  will be displayed as soon as it is available"), so a forward row carries a
  date and NO subject -- the taxonomy cannot say whether it is ours yet.
* **The ModernGov CALENDAR is a dead end.** All three views (month, week,
  agenda) hold exhibitions only -- 63 links, every one an EXHIBITION -- and
  `Month=`/`Year=` are SILENTLY IGNORED (asking for September served
  August). Exactly Holyrood's `/api/events` shape. There is no plenary
  forward diary; committee dates are the whole forward look.
* **Agenda pages carry no parseable item list**, past or future. Agenda items
  come from the transcript's `Agenda_item_english` field instead, which is
  also what the scrutiny ledger classifies on -- never the committee's own
  name (the NI "Committee for Finance" lesson).
* First pull: 19 committees (Plenary and the Welsh Youth Parliament excluded
  -- WYP members are not MSs and never join the roster), 22 sittings, 7 with
  announced September dates. ONE passage-matched contribution, and it is a
  real find: **Petitions Committee, 9 July 2026, petition P-07-1564 "Restore
  parental consent for Religion, Values and Ethics (RVE) lessons in the
  Curriculum for Wales"** -- under the Curriculum and Assessment (Wales) Act
  2021 Welsh parents LOST the right to withdraw children from RVE, including
  at faith schools. The ledger is thin BY AGE: the Seventh Senedd's
  committees were only established in mid-2026.

## Why data/raw stays in git (2026-08-24)

Asked and answered, so nobody re-derives it: the raw archive is NOT the
problem the store was, and moving it to a release asset was rejected.

* **Largest single file is 1.5MB.** GitHub's 100MiB per-file limit -- the
  thing that forced the store out -- is nowhere near in play.
* **It is APPEND-ONLY.** A run adds today's dated directory and never
  rewrites an older one, so git stores each file exactly once. The store was
  the opposite: 88MB rewritten every run, 161 times.
* **Normal growth is under 1MB/week** (~50MB a year). The 210MB total is
  almost entirely one-off backfill sprints (2026-08-21 = 78MB, 08-04 = 55MB).
* **A release asset cannot be appended to.** Only replaced wholesale, so
  every stateful run would download AND re-upload the full archive to add a
  megabyte -- roughly 17GB of transfer a month across ~40 runs, minutes added
  per run, for a repo that is not in danger. The store earns that round-trip
  because every run mutates it; raw does not.
* **The offline re-derivation tools depend on the historic dirs**:
  retag_passages, annotate_whips, enrich_lords_divisions,
  clean_buffer_zone_noise, rescore_blind_speeches. They exist to re-derive
  areas, excerpts and whip flags for FREE rather than re-fetching, and that
  capability has already paid for itself twice. Moving raw makes them
  "download 210MB first".
* Runtime readers, for the record: stance scoring reads only the last 14 days
  (`since_days=14`, written by the same run), and make_vote_tracker globs
  `division_cdetail-*` (121 files, 2.4MB) but self-heals via `fetch_missing()`.

## Historic re-capture for a new taxonomy term (2026-08-24)

Adding a term does NOT retro-capture anything: rows that never matched the
old vocabulary were never fetched. Two separate lists are involved and
confusing them wastes a day -- `config/taxonomy.yaml` CLASSIFIES, while
`settings.yaml`'s `pq_sweep_terms` decides what is SEARCHED.

* Measured first with `tools/check_sweep_terms.py` (free): `religious-education`
  is good (286 matches, newest on "Religion: Teachers");
  `violence-against-women-and-girls` **500s hyphenated**; bare `VAWG` answers
  (816 matches, on-topic headings).
* **But VAWG cannot be historically re-captured, by design.** Both backfills
  gate on `r.tier == 1 or r.watchlist_hits` -- "tier-2-only matches are
  untriaged noise here" -- and the VAWG vocabulary is deliberately tier 2
  (most mentions are strategy administration and awareness weeks). A VAWG
  sweep would fetch hundreds and ledger none. The weekly path DOES capture
  them going forward, because it has a triage pass the backfill lacks.
* `backfill_mp_ledger.py` gained `--terms` (it previously swept all 44 terms
  across seven years to add one). Unknown names are an error, never a silent
  empty sweep.
* religious-education re-capture: **156 PQ + 482 Hansard events**, ledger
  130,993 -> 131,424, area 6 rows 1,578 -> 1,905. Range 2020-02-12 to
  2026-06-26; most active Jim Shannon (22), Luke Pollard (16), Kim
  Leadbeater (10). One capture cites the NI Supreme Court case JR87 on
  religious education -- the same ground as NI's open syllabus consultation.
* **New rows are UNSCORED** (257 refs): stance scoring costs money and is a
  decision, not a step. They render as evidence and place nobody until then.
* **`.github/workflows/backfill.yml` (manual only) exists because the store
  is a release asset**: a laptop backfill cannot publish its result without a
  PAT, so it would be stranded locally and the next weekly would overwrite
  the shared asset without it. Run backfills where the store lives.

### The tee trap (found 2026-08-24, applies to every workflow)

Every workflow pipes its tools through `tee` so the health summary can grep
the log. A shell pipeline's exit status is the LAST command's, and GitHub's
default `run:` shell is `bash -e` WITHOUT pipefail -- so `python3 tool.py |
tee log` reports SUCCESS when the tool dies. The first Historic backfill run
went green with its questions sweep crashed on a bad argument; only the empty
`ledger` block in the run summary gave it away, and a less careful reader
would have banked a backfill that never happened.

Fixed with `defaults: run: shell: bash -eo pipefail {0}` on every workflow
that pipes (backfill, ni-weekly, sd-weekly, sp-weekly), and a test asserts
any workflow containing `| tee` also sets pipefail. If a step ever needs to
tolerate a failure, say so with `continue-on-error`, which is visible in the
run, rather than relying on a pipe to hide it.

### Stance scoring after a backfill (2026-08-24)

425 refs scored via `.github/workflows/score-stance.yml` (257 from the
religious-education re-capture, the rest pre-existing backlog). First run
scored 402 and lost one batch of 20 to a truncated JSON response -- the
known `_salvage_objects` failure class; the scorer is idempotent, so a
re-run picked up exactly the 23 outstanding and paid nothing twice. Final
ledger distribution: ++ 3,130 / + 4,934 / 0 11,288 / - 4,292 / -- 1,652.

The lesson worth keeping: "scored N; M batch(es) failed" is not an error to
chase, it is an instruction to re-run. The tool says so itself.

## The sitting-week rehearsal (2026-08-24) and what it caught

Every edition to that date had been RECESS mode -- four of them -- and the
items store held zero rows for divisions, statements, EDMs or week-ahead. So
four sections had never rendered from real data even once, and the first
sitting edition was seven days away (Parliament returns Tue 1 September,
inside w/c 31 August).

Rehearsed by pulling real sitting weeks into a COPY of the store
(`PARL_DB=rehearsal.db`) with `TRIAGE=stub NO_STANCE=1`, so it cost nothing
and could not touch the published asset. Both switches are now permanent.

**The defect it found, one week before it would have shipped.** A Monday
06:30 edition REPORTS the week just ended and PREVIEWS the week starting.
PQs and EDMs already swept `[week-7, ...)`, but divisions and written
statements were fetched for the EDITION WEEK -- which, on publication
morning, has not happened. Both sections would have rendered empty every
sitting week while the data sat one week out of reach. Divisions and WMS now
use `[week-7, week-1]`; What's On still previews the edition week, which is
correct for a forward diary.

Proof: w/c 2026-07-20 now renders the two Immigration and Asylum Bill
divisions (reasoned amendment lost 97-358, second reading carried 264-90),
EDM 603 on the Amnesty anti-rights report, and a Written Statement on Tying
the Knot -- a live campaign of ours that would have gone unmentioned.

## HUDOC refuses GitHub Actions (8 October 2026)

The EU weekly catch-up run (37828564972) got `HTTP Error 403: Forbidden` on all
11 HUDOC searches in tools/eu_courts.py; the same query, from the Mac Mini on
a home connection, answers 200 with results. The 26 September run had no HUDOC
gaps, so the block is new and looks like the runner IP range (as the Senedd
WAF, see the Senedd notes). Each refusal is recorded as a gap, so nothing is
lost silently. Next check: the 10 October Saturday slots. If it holds, the
choices are a local harvest from the Mini or dropping the source.
BUILT the same evening (Christopher: "Run the HUDOC search from the Mini"): the Mini
relays the searches through data/hudoc-relay/ daily, and tools/eu_courts.py reads the
relay when refused, live first (docs/mac-mini.md).
CAUSE FOUND, same evening: the 403 is a Cloudflare bot CHALLENGE on the JSON API
(`cf-mitigated: challenge`), and our Python client gets it from the Mini too (curl does
not; switching client to dodge a bot check was ruled out). HUDOC's own RSS search feed,
`/app/transform/rss?library=echreng&query=...`, answers our client with the same query
grammar but no conclusion text. Order now: JSON API, RSS feed, Mini relay. The 10 Oct
EU weekly shows whether the RSS feed also answers GitHub Actions.

## Devolved division publication times (9 October 2026)

Measured for the devolved watch (tools/devolved_brief.py), probing live on Friday 9 October at 21:30.

* **Holyrood** `votesmotion?year=N` rows carry `UpdatedElasticDate`, a per-row publication stamp. Rows of the old Parliament were all re-stamped in bulk (8 April and 30 July 2026), so only the new Parliament's 27 sitting days (21 May to 8 October) measure anything. Same evening on 17: 16:08-18:00 UTC, i.e. 17:08-19:00 London, after Decision Time at about 17:00 (the latest: 23 June, 18:00 UTC). Next morning on 7: 08:10-11:22 UTC (09:10-12:22 London). Two to six days late on 3 (8 Sept published the 10th; 10 Sept the 16th; 11 June the 16th). `Time.Start` is the start of the business slot, not the decision.
* **Holyrood motion text.** The motions dump (`/api/Motionsquestionsanswersmotions`, 85,494 rows, 37 seconds) is current to the hour: the amendments lodged on 7 October for the 8 October debate were in it. No per-id motion endpoint exists (`/Motionsquestionsanswersmotions/<id>`, `/motions/<id>` and `?id=` all 404). The public motion page answers for a base motion (`/chamber-and-committees/votes-and-motions/S7M-01517`) and lists its amendments with results but not their text; an AMENDMENT's own page (`.../S7M-01517.3`) returns a MirrorWeb "Verifying your browser" bot check, which we do not get past.
* **Senedd** XMLExport carries no publication stamp: neither the index (`MeetingDate` is the sitting's start, 13:30) nor the Votes XML, and the download answers a HEAD with a 302. The 6 and 7 October sittings' votes were present by the Friday.
* **Assembly** `GetVotesOnDivision_JSON` carries the division's own time (`DivisionDate`, to the second: 21:40 on 28 September, the latest of the session so far) and no publication stamp. `GetDivisionResult_JSON` gives the untruncated title, the outcome as announced, and tallies by designation (501653: 70 ayes = 29 Nationalist + 26 Unionist + 15 Other). The 5 and 6 October divisions and that week's Hansard were all present by the Friday. The list's `endDate` is EXCLUSIVE of a division later in the day: 28 September to 28 September omitted the 21:40 division.
* Every brief records when the watch first saw its division ("First seen by the devolved watch ..."), so the Senedd's and the Assembly's lag measures itself from the first sitting week; tighten the slots from those stamps.

## Later phases, set A: what the sources did (10 October 2026)

Probed live from the laptop through `src/http.py` on 10 October 2026.

* **dati.camera.it/sparql (IT2)** answered every query in about 0.3 s (it
  was down for two hours on 9 October). Its web firewall answers a query
  holding both `&&` and `<` with an HTML "Request Rejected" page (HTTP 200):
  a date range must be two `FILTER`s. Votes key exactly as Openpolis's
  (`vs19_723_001`); a vote's `dc:description` then `dc:title` give
  Openpolis's title. Positions are `ocd:voto` records with the deputy's
  Camera ID and `dc:type` ("Favorevole", "Contrario", "Astensione", "Non ha
  votato", "Ha votato" on a secret ballot); "Non ha votato" covers both the
  absent and those on mission, which Openpolis tells apart. The Camera's
  names are the names in use ("CUPERLO GIANNI"), Openpolis's the registry
  names ("Giovanni Cuperlo"): 379 of 399 matched whole, all 399 with the
  surname within the group.
* **data.senat.fr Dosleg (FR5)**: the scope's "lost apostrophes"
  ("lensemble", "lannee") are U+0092 characters a terminal does not show:
  923 titles carry U+0092, 38 U+009C, 30 U+0096, and none has truly lost
  its apostrophe. `scr` has no outcome word (`soslib` and `scrbaspag` are
  NULL on all 696 recent scrutins). 11 scrutins of the 2024-25 session have
  positions in `votsen` (3,821) but no row in `scr`. The Senate's
  `loi.url_an` names the Assemblee's path slug (`fin_de_vie_17e.asp`) more
  often than its uid. The dump's Last-Modified was 9 October 01:47 UTC on
  10 October at 00:31: it is not regenerated every night.
* **eerstekamer.nl (NL4)**: robots.txt disallows only search, print, sort,
  comment and doubled start parameters. "Stemmingen per vergaderdag" pages
  25 votes at a time (`start_006=<n>&dlastinprev=<date>`), 46 pages back to
  June 2023, 0.7 to 1 s each. Methods printed: "Stemming bij zitten en
  opstaan", "Hoofdelijke stemming", "Hamerstuk", "Algemene stemmen",
  "Zonder stemmen"; a result "staken" (a tie) once.
* **ws.parlament.ch (CH6)**: the Italian Business records exist for 6,739
  of the 52nd legislature's 10,178 businesses; 3,416 of the 3,564
  Fragestunde questions have none (published in the language asked).
* **nrsr.sk print pages (SK6)**: `sid=zakony/cpt&ZakZborID=13&CisObdobia=9&ID=<tlač>`
  lists the documents, keyed by term and print number, so no ID mapping is
  needed (its all-documents ZIP link carries `MasterId=10308` for tlač 418,
  the open data's `id`; the legislative-process page's MasterID is another
  number, as the scope found). The page took 2 to
  270 seconds; `Dynamic/Download.aspx?DocID=<n>` serves the .docx or PDF in
  under a second. 25 prints' documents took 281 seconds (about 11 a print).
  No robots.txt (404).

* **asamblea.gob.sv vote list (11 October 2026)**: the Mini's
  `sesion-plenaria/votaciones-ajax?...&length=500` failed four times on 11
  October while the site root answered 200. Probed from the laptop that
  afternoon through src/http.py (honest UA; robots.txt disallows only Drupal's
  admin and user paths): the Votaciones page's own script is unchanged (GET,
  DataTables `serverSide`, no CSRF token or extra header, default page size
  10), and 10, 100 and 500 rows all answered (1, 1 and 6 s; still 6,710 votes).
  No challenge was seen. The collector now asks again at 100 rows (the
  page's largest length) when a 500-row page fails, and a list that answers
  neither is a gap: the run stops cleanly and publishes (tools/sv_rollcalls.py).

## The store as a gzipped release asset (11 October 2026)

GitHub caps each release asset at 2 GiB. The store was 1.76 GB on 11 October
(sqlite dbstat), up from about 1.0 GB on 9 October, so `tools/db_state.py`
now publishes `parl-monitor.db.gz` instead of the raw `parl-monitor.db`.

* **Level 4, stdlib gzip, streamed.** On the 963 MB store of 9 October:
  level 1 3.6x in 6 s, level 3 3.8x in 8 s, level 4 4.0x in 8 s, level 6
  4.3x in 17 s. On a generated 1.9 GB store of high-entropy text: level 1
  2.5x in 14 s, level 4 2.85x in 24 s, level 6 2.9x in 103 s. Decompressing
  and hashing takes about 2 s a GB at any level.
* **The sidecar keeps the uncompressed sha256 and bytes**, which is what a
  pull verifies after decompressing and what the lineage guard compares, so a
  sidecar written by either version means the same store. `gz_sha256` is the
  asset's own digest: GitHub's `digest` on the asset equals it, and the
  live-asset check, the push's upload check and `tools/merge_sidecar.py`
  read it.
* **Both assets exist only during the switch.** Where they do, the newer by
  `created_at` is the live one (a rename keeps `created_at`).
* **Still to come:** past 0.75 GB compressed every push warns "plan the
  split", past 1.0 GiB "split now" (12 October 2026; until then 1.6 GB
  uncompressed and 1.5 GB compressed). Gzip buys roughly 4x on today's data, but the store doubled in
  three days of backfills; the lasting fix is splitting it into several
  assets (one per region, say), each under the limit.

## Sitting days (16 October 2026, src/sitting_days.py)

- Westminster: `whatson-api.parliament.uk/calendar/events/nonsitting.json` (startDate/endDate) lists Commons and Lords recesses, non-sitting Fridays and bank holidays. EndDate is inclusive (the September 2026 recess ends Sun 11 Oct; both Houses sat Mon 12 Oct). whatson-api has no robots.txt rules (404).
- Holyrood: no recess list on a machine route except the Parliamentary Bureau's "Parliamentary Recess Dates" motions in `data.parliament.scot/api/MotionsQuestionsAnswersMotionsBusiness?motionfilter=recess` (S7M-00153 for 2026, S7M-01014 for 2027). The parliament.scot recess page was still stale on 16 October 2026.
- Senedd: the recess dates sit on business.senedd.wales calendar pages, which the Azure WAF refuses (403); `mgWebService.asmx/GetCalendarEvents` returns no events. The line therefore states the Plenary meetings (`GetMeetings?lCommitteeId=908`), which the web service serves to our own UA.
- NI Assembly: the "Recess Dates" page (niassembly.gov.uk/about-the-assembly/general-information/) lists the Business Committee's agreed recesses; robots.txt allows it. "to dissolution" (Easter 2027) has no date and is not stated.

## The ECI register's details record (20 October 2026, tools/eu_eci.py)

The register's search (`core/api/register/search/<STATUS>/EN/0/200`) carries
an initiative's id, title, status, supporter count and support link, but no
dates. Probed live on 20 October 2026: the details record the register's
own pages read, `core/api/register/details/<year>/<number>` (the search
entry's `year` and `number`), answers our client (robots.txt allows it,
through src/robots_guard) with `registrationDate`, `startCollectionDate`
and `deadline` as 'dd/mm/yyyy' strings, plus the progress history and the
statements-of-support report. The collector reads it only for an ONGOING
initiative on our ground (one on 20 October 2026: ECI(2026)000011, "Stop
Killing The Internet", collecting 25 August 2026 to 25 August 2027) and
stores `collection_start` and `deadline` on eu_ecis.

## Official statistics release calendars (22 October 2026, tools/stats_watch.py)

- GOV.UK's release calendar is the Search API with `filter_format=statistics_announcement`; `content_store_document_type` is `official_statistics_announcement` or `national_statistics_announcement`. `filter_release_timestamp=from:YYYY-MM-DD,to:YYYY-MM-DD` works (1,766 announcements dated from 23 October 2026 on). Fields `release_timestamp` (London offset, e.g. `+00:00`/`+01:00`) and `statistics_announcement_state` (provisional / confirmed / cancelled). It carries every UK department and body, the ONS, NISRA and the Northern Ireland departments; Scotland's producers (Scottish Government, NRS, PHS) no longer announce there (their newest entries are 2016).
- Public Health Scotland's forthcoming publications page embeds its whole list in the HTML as `var data = {"records": [...]}` (fields Title, DatePublished, Synopsis, NotSet; NotSet "1" means only the month is fixed), read by /scripts/forthcoming-search.js. robots.txt disallows /media/ (the PDFs), not /publications/. Termination of pregnancy appears as "Abortions Statistics" (month only, May 2027, on 22 October 2026).
- National Records of Scotland's upcoming publications page (/statistics-and-data/upcoming-publications/) is one HTML table, date then title, some titles linked; dates are "27&nbsp;October 2026", "November 2026" or "Winter 2026/27".
- gov.scot answered 202 with an empty body (a bot challenge) to every request on 22 October 2026, including its feeds; not read.

## www.senado.es: browser UA authorised (2026-10-28)

Akamai answered 403 to every URL on www.senado.es for our honest UA and bare
curl, from the laptop and from a GitHub runner (docs/spain-scope.md, 9
October). The open-data office (informacion@senado.es) has not replied. Chris
authorised the browser UA for this ONE host on 2026-10-28 (third entry in
src/http.py's host_user_agents, same terms as business.senedd.wales and
www.gov.wales). Whether Akamai lets the browser UA through is not yet
observed: the cloud sandbox's proxy refuses the host, so the Mini's first
request is the probe. Record what it answers here.

**16 November 2026: the Senado's answer, and what the Mini saw.** The
Departamento de Información (Humberto Moro, informacion@senado.es) replied on
15 November that access to the vote files "ha estado temporalmente
deshabilitado por motivos técnicos" and is enabled again, and gave the pattern
of the plenary vote files: `https://www.senado.es/legis[N]/votaciones/ses_[S].xml`
(N the legislature, S the plenary session; example `legis15/votaciones/ses_78.xml`).
Thanked the same day (Chris approved). Probed from the Mini (31.51.160.193) on
16 November with our honest UA: `robots.txt` and `legis15/votaciones/ses_78.xml`
both **403 Access Denied (Akamai, errors.edgesuite.net)**. So access is not back
for an identified client from our address. The browser-UA probe was not run.
No Senado collector exists yet (docs/spain-scope.md); when one is built it reads
that pattern, one session per request, weekly. Next step is Chris's: tell the
Senado it is still refused and ask them to allow our address or UA.

## The Belgian Senate's site refuses programs (28 October 2026, tools/be_senators.py)

- www.senate.be and senate.be answer every request, robots.txt included, with a Cloudflare challenge: HTTP 403, `Server: cloudflare`, `Cf-Mitigated: challenge`. Read from the laptop on 28 October 2026 with our honest user agent (3 requests) and then with the browser user agent Chris authorised for this host that day (2 requests): the same challenge, so the browser user agent was not kept (src/http.py has no entry for the host). A challenge needs a browser to run its script, and none is ever passed. The cloud sandbox's proxy refuses the host outright.
- Wikidata does not know the current Senate. "Senator of Belgium" is Q17619252 (the only Belgian Senate position item); its P39 statements mostly carry no qualifiers: of 1,581 holders, 1,580 have no end date, 25 a term (P2937; the 2024-2029 term, Q126869796, on 2), and the 41 that look current (term 2024-2029, or a start on or after 2024-01-01, often a 1 January 2024 placeholder) include 8 who have left and miss 27 of the 60 sitting senators. The Belgian Senate person ID is P3298 (152 items; formatter `https://www.senate.be/www/?MIval=showSenator&ID=$1&LANG=nl`).
- The roster is therefore the Dutch Wikipedia's "Samenstelling Belgische Senaat 2024-2029" (section "Lijst van de senatoren": Senator, Partij, Taalgroep, Aanduiding, Opmerkingen; names as `{{SortNaam|First|Last|article}}`), read through the Action API: 60 rows, every one linked to an article with a wikibase_item. A senator who left has no row; the successor's remarks name them ("Vervangt vanaf ..."). The French page ("Liste des sénateurs belges (législature 2024-2029)") also has 60 rows but 17 red links, so it is not used.

## senate.gov and GovTrack challenge GitHub's runners (30 October 2026, tools/us_senate_record.py)

Probe of 30 October (probe-hosts.yml): `www.senate.gov` answers a bot
challenge at `vote_menu_119_2.xml` and `www.govtrack.us` a challenge too,
from GitHub's runners; senate.gov already refused the Mini. Neither is
worked around. `www.govinfo.gov` answers 200 to both, and its Congressional
Record prints every Senate roll call with each senator's vote, so Senate
votes now come from there (docs/us-scope.md). `api.govinfo.gov` answered 500
to robots.txt on the same probe; the Record reader uses only www.govinfo.gov
(the sitemap, MODS and granule pages). The Digest's text carries runs of
NUL bytes after some lines; the reader strips them.

## watch.vote public API (31 October 2026, tools/us_senate_record.py)

Documented at watch.vote/docs/api-reference. `GET /api/public/v1/votes?congress=&chamber=senate&limit=&offset=`
returns `{votes, count, offset, limit}`, newest first, limit at most 100;
no session or date filter. `GET /votes/{id}/positions?page=` takes the
numeric id or a key such as `119-2026-s244` and returns `{vote, positions,
count, total, page, pageSize, pageCount}`; a position is `{bioguideId, name,
party, state, position}`. Keyless limit 100 requests per 15 minutes (1,000
an hour with `X-API-Key`). Not reachable from the cloud session's proxy;
first live read will be the Mini's US weekly.

## Canada, 7 November 2026 (ship-readiness audit)

- **ParlInfo profile pages are a script shell.** The page lop.parl.ca
  answered on 3 November 2026 (raw-2026-11-03, `ca-parlinfo_profile-20117`,
  31 KB) carries only the section headings (Federal Political Experience,
  Committee, Electoral History ...) with no data in them; the site's own
  script fills them from `/ParlinfoWebAPI/Person/GetPersonWebProfile/<id>`.
  tools/ca_parlinfo.py now asks that web API once, right after a page that
  answers, and archives it; the parser is built from that response.
- **British Columbia is dissolved, not missing.** LIMS `allSessions` (raw
  2026-11-04, `prov-bc_sessions`) ends the 43rd Parliament's 2nd session on
  22 September 2026, so no BC sitting since 28 May 2026 is the record, not
  a gap. The 44th Parliament's first session is read when LIMS lists it.
- **Saskatchewan 30-3.** The Progress of Bills names the 3rd session of the
  30th Legislature; src/ingest/prov_sk.py CURRENT_SESSION is 30-3.

## Ontario Votes and Proceedings, header cell (8 November 2026)

From 28 October 2026 each division's "Ayes/pour (N)" h5 sits in its own
plain table (`<table class="table"><tbody><tr><td><h5 class="divisionHeader">
... </h5></td></tr></tbody></table>`) before the `table votesList` of names,
where before it stood bare. The reader read 0 names for the divisions of 28
and 29 October and refused them on the tally check; it now steps over the
closing tags. Read from a GitHub runner (probe-hosts.yml with `grep`, run
42503245653): ola.org answers it, and the page is one 138 KB line.

## Canada: the House answers again, and its member paths are case-sensitive (8 November 2026)

Checked from the Mac Mini (31.51.160.193) on 8 November 2026 with the repo's UA:
`www.ourcommons.ca/en/sitting-calendar/2026` answers 200, so the IP refusal of
21 October has lifted. `members/en/votes/xml?parlSession=45-1` (lower-case m)
now answers 302 to `/ErrorPage/Default.aspx?...&StatusCode=404`, while
`/Members/en/votes/xml?parlSession=45-1` answers 200. Every ourcommons.ca
`/members/` URL in src/ and tools/ now uses `/Members/`. The 3 November "ErrorPage
redirect" gaps were this, not the block.

## Statutory Instruments API down from 11 November 2026

statutoryinstruments-api.parliament.uk answered 503 ("Service temporarily
unavailable", Cloudflare, Retry-After 600) on every request, v1 and v2, from
11 November 2026; the tracker site (statutoryinstruments.parliament.uk) gave
a Cloudflare 403 bot check. legislation.gov.uk's Atom feed still answers. The
last full SI reads are in data/raw/2026-11-10 (67 detail + 67 business-item
payloads; the list pages are never archived). tools/pull_sis.py now replays
the newest archived day's reads when the list cannot be read at all
(`--from-raw <day dir>` does it by hand), so uk_sis keeps the instruments as
of that day instead of nothing.

## Panama: segLegis robots.txt still 500; Legispan has no bills (13 November 2026)

Probed from a GitHub runner (probe-hosts.yml on branch claude/project-thread-7ekb4m):

- `sistemas.asamblea.gob.pa/robots.txt` still answers HTTP 500, as since 12
  October 2026; two emails to the Asamblea (12 and 27 October) have had no
  reply. On 9 October the file had no rules (404 or the app shell). From 13
  November the robots guard reads a robots.txt unreachable for 30 days as
  unavailable, no rules (RFC 9309 2.3.1.4), so segLegis is read again.
- Legispan (`legispan.asamblea.gob.pa/api`, answers GitHub's runners and the
  Mini) has three sections only: norms (laws), gazettes and actas. Its
  endpoint map (`/record`, `/commission`, `/type-commission`, `/type-norm`,
  `/norm-status`, `/gazette`, ...) has no bill or anteproyecto list. The
  record search takes `type=PLENARY` (7,141 actas) or `type=COMMISSION`
  (6,307; newest 21 October 2026); any other type answers an empty list.
  Committee actas carry the committees' counts ("Con 7 votos a favor, 0 en
  contra, 0 abstenciones"), now read by tools/pa_tallies.py.
- `www.asamblea.gob.pa` fails TLS verification from GitHub's runners (an
  incomplete certificate chain); the Mini reads it.
- The open-data portal's CKAN API (`www.datosabiertos.gob.pa/api/`) is
  disallowed by its robots.txt; its "Anteproyectos y Proyectos de Ley" set
  stops in March 2025 anyway.

## The Belgian Chamber's plenary record: three layouts the readers missed (13 November 2026)

Measured on the archived records of the 52nd to 56th legislatures (950 files
from the published raw archive):

- The PROVISIONAL record (Voorlopig Verslag) opens with a table of contents
  that names the annex, "DETAIL VAN DE NAAMSTEMMINGEN 107 DÉTAIL DES VOTES
  NOMINATIFS 107", before any business. tools/be_rollcalls.py split the record
  at the first such heading, so the body was empty and every vote of sittings
  56/144 to 56/148 was "in the annex but not the body" (no outcome, no
  dossier). The annex now starts at the first heading no vote mark follows.
- When the chair speaks French the vote mark is printed the other way round,
  "(Vote/stemming 5)", and its counts French first, "Oui 110 Ja Non 0 Nee";
  "(Stemming/vote (2)" and "(Stemming/vote 25 F Tot." (a language-group table
  with no closing bracket) occur too, and a count can be cancelled, "Le
  comptage est annulé (n° 6)". With these, 260 of the 273 "annex but not the
  body" votes are read; the 13 left are named in the annex only.
- From 2024 the Word export opens with a style sheet longer than 200,000
  characters, so tools/be_chamber.py, which looked for the date only before
  it, read 55/284 and 55/295 as "no record" and the 55th's speeches stopped
  at the first sitting. A few 52nd records break the French month ("13 d É
  cembre 2007"); the Dutch heading is read then (51 divisions had no date).
- The QRVA search for legislature 55 answered "Pas de résultat" to every
  45-day slice asked with "(accepted)<in>STATUS_SL", the filter the current
  legislature is asked with. NOT PROBED (this cloud machine is refused
  www.lachambre.be): an earlier legislature's empty slice is now asked again
  without the filter, and the archived "-any" replies say whether that works.
  Probed from the MacBook Air the same afternoon: 1 March to 15 April 2024
  with the filter, "Pas de résultat"; without it, 514 questions (764 KB, no
  paging link). An earlier legislature is now asked without it from the
  start. The bulletin index (qrvaList.cfm?legislat=55) links only PDFs.
- The Chamber's firewall answered "Request Rejected" (HTTP 403) at about
  15:58Z on 13 November 2026, when probes from the Air and the Mini's
  history run (same home IP) were both reading the site 5 seconds apart.
  Never read www.lachambre.be from two machines at once.
## Argentina: the Boletín Oficial refuses the Mini, answers GitHub (13 November 2026)

`www.boletinoficial.gob.ar` timed out at robots.txt from the Mac Mini on every Argentina weekly from 24 October 2026 (`<urlopen error timed out>`). A GitHub runner read robots.txt (200, 103 bytes) and `/seccion/primera` (200, 151 KB) on 13 November. `www.saij.gob.ar` answered the runner too, although it timed out once from the Mini on 31 October. datos.hcdn.gob.ar answered the Mini's one request a run on 29 and 31 October and refused it on 17 October and 7 November. The Argentina weekly now asks GitHub for a half (docs/argentina-scope.md, "Bills stale, Boletín blocked, two speeches").

## Colombia: the Gaceta del Congreso on redjurista.com (13 November 2026)

- `https://www.redjurista.com/Compilaciones2018/gacetasCongreso/<year>/gc_<NNNN>_<year>.pdf`:
  IIS 10, keyless. HEAD gives Content-Length, Last-Modified, `Accept-Ranges: bytes`;
  a missing number is a clean 404; the year folder's listing is 403. Range works
  (`bytes=0-262143` and `bytes=-524288` both answer 206).
- pypdf cannot read page 1 from the first 256 KB alone ("Invalid object in /Pages"):
  the page tree and xref are at the end. Head plus the last 512 KB, concatenated,
  read page 1 on all five issues tried (0.3 to 130 MB).
- The Senate masthead is letter-spaced ("S E N A D O D E L A R E P Ú B L I C A");
  running heads read "G aceta del Congreso" on even pages; "V otos" and
  "Epiey ú" are pypdf's kerning splits.
- `svrpubindc.imprenta.gov.co/senado/index.xhtml` timed out (http and https) from
  the home line, 13 November 2026.

## Italy: how the Camera's Allegato A prints amendments (13 November 2026)

Read live from the MacBook Air through `src/http.py` on 13 November 2026 (sittings 371, 499, 503, 527, 625, 634 and 668 of the 19th legislature), for the 69 Camera votes the amendment-text reader could not link.

* **No ids on some pages.** Sitting 527's Allegato A has no `eme.*` id at all. Its amendments sit in each article's `PROPOSTE EMENDATIVE` section (`<p id="ac.1451-A.eme_art_3" class="tipologia">`), text first, then the number in bold (`<strong>3.201. (da votare ai sensi dell'articolo 86, comma 4-bis, del Regolamento)</strong>`), then the outcome (`<p class="right">(Approvato)</p>`). Sitting 634 has id'd amendments for some acts and id-less sections for A.C. 2429.
* **Bold numbers carry markup and stars.** `<strong>13-<em>bis</em>.01.</strong>`, `<strong>*3.2.</strong>` and `<strong>**17.06.</strong>` (the stars mark identical amendments).
* **Added and replacement articles print a centred heading inside the amendment** (`<p class="center">Art. 13-<em>bis</em>.1.</p>`), the same markup as the bill's own article headings (`ART. 4.`) that separate amendments. Only a centred paragraph after the amendment's bold number ends it.
* **Vote titles misprint amendment numbers.** "EM 1.100" (sitting 625) and "EM 5.100" (668) are the committee's 1.1000 and 5.1000, the only ones printed: the title drops a trailing zero.
* **The act a vote is recorded under can be another act of the sitting.** Sitting 625's "EM 2.1" to "EM 2.5" and "ART AGG 2.01" sit under A.C. 2067 and are printed under A.C. 2304. The same happens in sitting 499 (A.C. 1049 votes, printed under 1298), 371 (107 under 976) and 634 (2592 under 2429). The reader takes the number under another act only when exactly one act on the vote's own page has it.
* **Added-article titles drop the leading zero.** "Articolo aggiuntivo 13-bis.1 SIMIANI" (sitting 503) is the printed 13-bis.01, the one Simiani signs. The reader tries the zero only for a title that names an added article.

## Hungary: W-API 401 since 4 November 2026; the public site answers the Mini (13 November 2026)

- The Office exempted the Mac Mini's new address (31.51.160.193) from the CAPTCHA on 2 November. Since the 4 November weekly every W-API service answers **HTTP 401 with an empty body** to our access code (checked again from the Mini on 13 November: one `kepviselok.cgi` call, the code set and well formed). The cause is the Office's to name (code revoked, or still tied to the old address 31.51.160.254); asked on 13 November.
- The rest of www.parlament.hu answers the Mini without a CAPTCHA (13 November): robots.txt is `User-Agent: *` / `Disallow:`, and the papers' PDFs (`/irom43/...`) download. The old per-member vote pages (`/internet/cplsql/ogy_szav.szav_lap_egy`, `ogy_szav.szav_lap`) answer 404. `/web/guest/szavazasok` is a shell filled by script from a JSON service under `/felicitas/api/` (not yet asked).
- The breaker: three W-API 401s closed the whole host on 11 November, so the amendment PDFs were skipped too. `src/http.BREAKER_SCOPES` now gives `/cgi-bin/web-api-pub/` a breaker of its own.
- Earlier legislatures' speeches no longer ask the Chamber at all: every
  sitting record of the 52nd to 55th is already in the raw archive (read by
  be_rollcalls in October), so tools/be_chamber.py reads them from data/raw
  or from ~/runner/cache/be-criv, filled once from the published archive.

### data.lachambre.be answers in the first type the Accept names (14 November 2026)

The Belgian open-data service (`/v0/qrva`) honours the first media type in
the request's Accept header. `src/http.py` sends
`application/json, text/xml, ...` by default, so the history backfill's first
run of `leg-55-od` got JSON (`{"start","total","items":[...]}`, values
untrimmed) and the XML reader saw "no total". Asked with
`Accept: application/xml` the same URL answers `Content-Type: application/xml`
(probed from the Mini). Every open-data request now sends
`pq_answers_be.OD_ACCEPT`, and a JSON reply is recorded as a gap. A plain
curl (`*/*`) gets XML, which is why the 13 November probes did not show it.

## Canada: the House answers the Mini; the division list moved (17 November 2026)

A report on 17 November 2026 that www.ourcommons.ca and www.parl.ca refused
the Mac Mini since 16 November was checked and is NOT so. From the Mini
(31.51.160.193) and the MacBook Air (another address) both robots.txt files
answered 200 that evening (ourcommons: Kestrel; parl.ca: IIS; no WAF or CDN
headers), and the Mini's logs hold no House 403 after 27 October 2026 (the
block of 21 October ran to 27 October in the logs). That day's ca-weekly read
191 divisions, Hansard and the committees with no House refusal, and
tools/ca_openparliament.py stood down ("the House answered today").

Read from a GitHub runner that day with the repo's UA (probe-hosts.yml, runs
44154226507, 44154678989, 44154959257, 44155213053): the LEGISinfo bills
list answers 200, and `www.ourcommons.ca/Members/en/votes/xml` with NO query
answers 200 (current session, divisions to 16 November), while
`/Members/en/votes/xml?parlSession=45-1` (either case of "members") and
`/Members/en/votes?parlSession=45-1` answered 302 to
`/ErrorPage/Default.aspx?...StatusCode=404`. The votes page's own Export link
is the bare `/members/en/votes/xml`, so tools/ca_rollcalls.divisions_url()
reads that for the current session. The same weekly met ErrorPage redirects
on /Members/en and one SECU minutes page in the morning; /Members/en
answered GitHub 200 in the evening.

src/secondary_leg_sources/ca.REGS_BLOCKED is cleared: the Scrutiny of
Regulations committee's minutes on www.parl.ca are asked again. The daily
vote briefs fall back to openparliament.ca (src/vote_brief_sources.CA) only
if the House refuses the division list, as the weekly does.

## Croatia: an empty "Novi akti" list is not a changed page (17 November 2026)

The day sweep's Croatian reader (src/day_sweep_sources.HR) failed on 13 and
17 November with "the new-acts page has changed: no rows found". The page had
not changed: www.sabor.hr/hr/sjednice/novi-akti printed its usual layout with
the list's container (`<div class="views-listing-items export-items ...">`)
empty, every act received having gone onto a plenary agenda. That empty
container now reads as 0 acts; a page with neither rows nor the container
still fails as a changed page. Fixture: tests/fixtures/day-sweep/hr-novi-akti-empty.html.gz.

## Austria: the Termine list can link a Tagesordnung at the wrong path (17 November 2026)

The Bundesrat's Enquete of 23 November (`/gegenstand/BR/VER-BR/80`) is listed
in the Termine reply with `/dokument/BR/BRSITZ/80/TO_17003728.html`, which
answers 404 (asked from the Mini through src/http.py, 17 November). Its
Gegenstand page links the document at `/dokument/BR/VER-BR/80/TO_17003728.html`,
which answers 200. src/agendas/at.to_paths now tries the listed path, then the
same file under the entry's own Gegenstand when that differs; a gap names the
HTTP status rather than a truncated URL.

## publications.parliament.uk: bill text refused (22 November 2026)

The Bills API (`/api/v1/Bills/{id}`) carries no territorial extent, and the bill
and explanatory-notes PDFs its Publications endpoint links to, on
publications.parliament.uk, answer our reader with HTTP 403. Extent is kept by
hand in `config/bill-extent.yaml` (or read from a title that names it) for the
target lists and drafted asks (src/mp_brief.py `bill_extent`).

## Senate eFD answers GitHub's runners (25 November 2026, tools/us_senate_efd.py)

efdsearch.senate.gov refuses the laptop and (like every senate.gov host) the
Mini with an Akamai 403, honest UA or curl's alike. From GitHub's runners
(probe-hosts.yml run 83) `/search/home/` answers 200 and robots.txt 404 (no
rules). The home page is the terms form (`agreement_form`: a
`prohibition_agreement` checkbox, value 1, and a `csrfmiddlewaretoken`),
posted to itself. Chris, 25 November 2026: "Accept then", so the reader
posts it in code. The prohibitions are 5 U.S.C. 13107(c): no unlawful or
commercial use (news aside), no credit rating, no soliciting money for any
political, charitable or other purpose. Senate disclosure data is never
used in a donation ask. The search listing (`/search/report/data/`, a
DataTables POST) and the report pages were not yet seen when the reader was
written; efd-probe.yml prints their shape (form options, listing rows, each
Part's title and columns, never a report row) and is deleted once the
weekly's Senate half has run the reader.

## legis.senado.leg.br: no plenary speech list for 2015 and 2016 (2026-11-25)

`/dadosabertos/plenario/lista/discursos/{ymd}/{ymd}.json` answers 200 with
`Sessoes: null` for every 2015 and 2016 window, even a single day on which
senators spoke (probed from the Mini, 10 March 2015); 2014 and 2017 answer.
Each senator's own list, `/dadosabertos/senador/{codigo}/discursos.json?dataInicio=&dataFim=`
(DiscursosParlamentar v5), has the speeches with TextoResumo and Indexacao but no
session code, and `/discurso/texto-integral/{id}` gives the text with the usual
label. tools/br_chamber.py reads those two years one senator at a time
(senators from `/senador/lista/legislatura/{n}.json`; 250 in the 55th).
## Mexico Gaceta: a PDF Anexo III is not the proposiciones (25 November 2026)

On 21 days from 1 June to 23 October 2026 the day issue's Anexo III links a
PDF (`/PDF/66/<yyyy>/<mon>/<yyyymmdd>-III.pdf`), not a page. The one-off
mx-annex-probe read three of them on GitHub's runners (run 45541179995): a
committee's acuerdo on the format of hearings (23 October, 10 pages), a
committee's work programme (17 September, 26 pages) and the iniciativas
received by the Comisión Permanente on 15 July (22 July, 216 pages; each is
already in mx_iniciativas, gaceta_ref `...-III.pdf#page=N`). None holds a
proposición con punto de acuerdo. tools/mx_gaceta.py now records such a day as
read ("Anexo III is not proposiciones") when the anexo's title names neither
proposiciones nor a punto de acuerdo, and keeps a gap only for a PDF whose
title does. Recess proposiciones are presented to the Comisión Permanente
and published in its own Gaceta, which this reader does not cover (unmeasured).

## Lords Votes API: the division search pages at 25 (29 November 2026)

`lordsvotes-api.parliament.uk/data/Divisions/search?StartDate=&EndDate=` with
no `take` returns 25 divisions and nothing to say there are more: 1 to 31
March 2026 held 76 and the unpaged call returned 25. The weekly asked for one
week unpaged; its busiest weeks so far held 22 (4 April 2022) and 21
(23 March 2026), so nothing was lost yet, but a report-stage or ping-pong week
can pass 25. `fetch_lords_divisions` now pages with `skip`/`take=100`
(`take=100` is honoured). The API holds Lords divisions back to at least
2006 (division 981, 12 May 2006); 2010 to 29 November 2026 is 1,924
divisions.

## Oireachtas TV video (1 December 2026)

Measured from the laptop for `src/oireachtas_tv.py` (Dáil and Seanad clips).

- The old video archive's modal endpoint (`/en/video/<id>/`, used by the
  "Play Video" buttons on `/en/oireachtas-tv/video-archive/dail-videos/`)
  answered 200 with an EMPTY body, so the archive player no longer loads from
  it. Since September 2025 the video lives on the video-on-demand day pages
  (`/en/oireachtas-tv/video-on-demand/<dail|seanad>/<date>/`), whose items
  carry `data-hls` and `data-mp4` on video.oireachtas.ie.
- Each item's media playlist carries `EXT-X-PROGRAM-DATE-TIME` on every
  segment (10 s, 720p/480p/360p, audio muxed in). Leaders' Questions on
  26 November 2026 began at 12:02:51.381Z, segment 107437.
- The live origin (`https://dail.oireachtas.ie/hls.m3u8`) honours
  `start`/`end` (ISO, "Z" or "+00:00") for about a week: 26 November answered
  on 1 December, 21 October came back as the bare master. Its media sequence
  numbers are the archive's (start=12:02:00Z gave 107431, which the archive
  dates 12:01:51.381Z), but its windowed playlists carry no PROGRAM-DATE-TIME,
  so a live window is taken to start at `start` (up to 10 s late).
- Rendition names differ by House (the Dáil's 720p is `hls_1.m3u8`, the
  Seanad's `hls_3.m3u8`): always read the master.
- `dail.oireachtas.ie/robots.txt` answers the master playlist (no rules);
  `video.oireachtas.ie/robots.txt` 403 AccessDenied (S3: no rules);
  `www.oireachtas.ie` `Disallow: /*?`; `api.oireachtas.ie` allows all.
- The "now on" feed behind the live pages: `api.oireachtas.ie/api/schedule?type=dailNow`
  (the Dáil) and `?type=seanad` (the Seanad; `seanadNow` answers 500 "The ID
  must be set."), `{title, time, isLive}`.
- The Akoma Ntoso record's `recordedTime` is to the minute and repeats
  through a section (the 26 November Oral Questions sections carry 08:47 on
  speech after speech), so it locates a window, not a cut point.

## Parliament TV archive: separate audio and video renditions, and yt-dlp's sections (3 December 2026)

The archive's HLS has video-only renditions (180p to 1080p) and one audio-only
rendition, in 5.76 s TS segments; their own clocks differ by about 40 ms
(video first PTS 63683.747, audio 63683.707 on the Lords sitting of 20
November). `yt-dlp --download-sections` seeks the two renditions as separate
ffmpeg inputs: it re-encodes the video from the exact second but copies the
audio from the start of the segment holding it, so the cut's sound runs late by
however far the cut fell into a segment (measured 2,279 ms on the first speaker
of a supercut; anything from 0 to 5.8 s). Chris: "lips and voice aren't synced
too well". Archive cuts now go through src/hlsfetch.cut_window: both
renditions' segments muxed on their own timestamps, trimmed once by the decoded
clock. Measured against a reference built from the raw segments: 20 ms, the
measure's own floor. The live window (`?start=&end=`) returns whole segments of
both renditions with matching sequence numbers; yt-dlp's merge of those
measured 10 to 20 ms, so the live recording is left as it is. Oireachtas TV
muxes audio into every rendition, so its cuts were always in sync (0 ms).

## HouseLive: the House's floor video, captions and their lag (3 December 2026)

live.house.gov (the Clerk's HouseLive player, no robots.txt: 404) reads
`https://liveproxy-azapp-prod-eastus2-003.azurewebsites.net` (robots.txt empty).
`/broadcastevents/YYYYMMDD` (the hyphenated date answers 404) returns the
day's recording: HLS and DASH manifests on an Azure Front Door CDN
(`houseliveprod-*.a01.azurefd.net`, no robots.txt) and a WebVTT captions
file. Both records state the recording is in the public domain (17 U.S.C.
105). The HLS master has 240p to 720p video renditions in 2 s fMP4 segments
with an init segment (`#EXT-X-MAP`) and one separate 128k AAC rendition; a
day runs about 7.5 hours (13,635 segments on 2 December).

The captions start with `NOTE CAPTIONS TIME OFFSET: 00:04:37.270`, which is
added to every cue to give recording time. Every speaker is labelled
"UNIDENTIFIED SPEAKER:", so a member's turn is found from the chair's words
("THE CHAIR RECOGNIZES THE GENTLEMAN FROM MARYLAND, MR. HOYER") and ends where
the chair takes the floor back ("TIME HAS EXPIRED", the next recognition);
"WITHOUT OBJECTION" mid-speech is not an end. Names are sometimes misheard
("MR. WEED" for Tony Wied). The live captions run about 14 s behind the
sound (Hoyer, 2 December: captioned at 345.0 s, heard at 330.0 s), so the
window is fetched early and the speech is then found by its words.

Fetching segments one at a time from the laptop ran at about 400 KB/s (a
five-minute speech at 720p is about 120 MB); four at a time is used.

The Senate's floor video (www.senate.gov) answers 403 at its CDN to the
laptop, the Mac Mini and GitHub's runners alike, robots.txt included.

## ParlVU and SenVU: Sliq Harmony behind the Commons' and Senate's video (4 December 2026)

Fetched under Chris's robots override (docs/clip-options.md). Both sites run
Sliq Harmony 5.6 with the same keyless API: `/Harmony/en/api/Data/
GetContentEntityByYMD/YYYYMMDD/-1` lists the day's events (Id, Title "HoC
Sitting No. 177" or "Senate sitting no. 106", ActualStart), and
`/Harmony/en/api/PowerBrowserData/GetStreamData?id=<Id>` its renditions. "Floor
Video" (the original voice, 1080p) is on parlvuvod01.azureedge.net (Wowza):
playlist.m3u8 to chunklist.m3u8, 10 s MPEG-TS segments. The file name carries
the recording's clock start (`_14-01-58_VH.mp4`), which with Hansard's speech
time gives the offset. Hansard's times (ca_speeches.time) step by five minutes
and run past midnight as '24:25'; Senate senator ids match ca_senators.

## Canal del Congreso VOD (4 December 2026)

`https://vod.canaldelcongreso.gob.mx/api/videos` lists every item (1,612 on
the day): id, title, duration as "HH:MM:SS:FF" (frames last), customCreatedAt,
allowDownload. `/api/videos/<id>/stream?resolution=720p|360p` is an MP4 that
answers byte ranges (206), so ffmpeg -ss over HTTP reads only the stretch.
Whole sessions only, no speaker index: a turn's share of the Crónica's text
placed Laura Hernández García (19 November, turn 121) at 9,798 s; she was heard
at 9,612 s. The 2017 text of the Canal's Reglamento could not be read
(diputados.gob.mx timed out; the Canal's PDF link answers 404).

## Sejm video API (4 December 2026)

`api.sejm.gov.pl/sejm/term10/proceedings/<sitting>/<date>/transcripts` times
each statement to the second (startDateTime, endDateTime, Warsaw time, no
offset). `/videos/<date>` lists transmissions; the sitting's has type
"posiedzenie" and a videoLink on sejm.c.blueonline.tv that takes
`?start=<epoch ms>&stop=<epoch ms>` and redirects to the segments; ffmpeg
-c copy reads it whole.

## Eerste Kamer speech pages (4 December 2026)

Each spreekbeurt is `www.eerstekamer.nl/plenair/<YYYYMMDD>/<surname>` (then
`_2`, `_3` for later turns that day), linking a `/debat_gemist_video?...` page
whose player names the speech's own MP4 on debatgemistaccount.blob.core.
windows.net. The site's /contact and /colofon answer 404; the press page is
/pers.

## Robots changes seen on 4 December 2026

parlament.hu's robots.txt is now a plain allow. Sachsen's Landtag names our
user agent (CitizenGO-ParlMonitor) and disallows its video path to it: not
fetched.

## Congreso de los Diputados: interventions and their video (4 December 2026)

`www.congreso.es/es/opendata/intervenciones` links a daily
`/webpublica/opendata/intervenciones/IntervencionesCronologicamente__<stamp>.json`
(57 MB, 43,143 rows on the day, UTF-8 with a BOM): ORADOR ("Surname, Forename
(GROUP)"), SESION (dd/mm/yyyy), ORGANO, INICIOINTERVENCION and FININTERVENCION
(HH:MM), ENLACEDESCARGADIRECTA (the intervention's own MP4 on www.congreso.es),
ENLACEDIFERIDO (the player). Each MP4 is 640x360 with two AAC tracks: "qaa", the
floor (default, first) and "spa", the interpretation. From the Mac Mini the house
UA reads www.congreso.es; static.congreso.es answers 403 even for robots.txt; the
laptop got 403 from www and an F5 challenge from app.congreso.es.

## Parlamento de Cantabria videoteca (4 December 2026)

`/videoteca/sesiones?page=<n>` lists sittings (link, `<time datetime>`). A
sitting page groups marks by `data-grabacionid`; each speaker row has
`alt="Surname, Forename"`, the party at the end of the photo's file name
("... - VOX_0.jpg") and `data-marca-time` (seconds); the recording's MP4 is in
the play button's `data-ficheros` (HTML-escaped JSON) on
videoteca.parlamento-cantabria.es (no robots.txt; byte ranges answered 206).

## Spanish regional video (4 December 2026, under Chris's override)

- Mediateca (mediateca.ccyl.es, multimedia.cortesaragon.es, mediateca.parlamento-larioja.org; Andalucía's
  videoteca.parlamentodeandalucia.es timed out): `/api/people.json?name=<surname>&all=true&snapshoot=false`
  finds people; `/library/people/<id>` lists their sittings ("dd/mm/yyyy HH:MM", `open_graphic(<item>)`);
  `/api/items/<item>/markers.json` gives speech markers with `speaker.id`, `tm_start`, `tm_end`. Each
  marker's `download` link (`/f/media/<master>.mp4?...&start=&end=`) answers 401 without a login, so the
  watch page's HLS (`:1943/vod/_definst/.../playlist.m3u8`) is cut instead (ffmpeg -ss reads only the
  segments needed: 12 s of CyL took 6 s). `/api/people/<id>/interventions.json` needs `leg_id` and gives
  only totals per body.
- Canarias: `/api2/grabaciones/actividad/<g>/` gives every turn's wall-clock `hora` and `texto` (speakers
  as "Surname, Forename"; agenda items start with their number); `START_TIME` on `/video/jornada/<j>/<g>/`
  is the recording's start in seconds after midnight (37980 for 10:33 on 10 November 2026).
- Castilla-La Mancha's videoteca (http only) is an Etiqmedia portal; `/api/` is 404. Catalunya's Canal
  Parlament (`/ext/f?p=700:1`) serves an APEX shell with no video list.
- Alternatives probed from the Mini, 4 December 2026 (11:48 brief): videoteca.jgpa.es (Asturias) is a Mediateca
  with open markers (HLS on wmserver.jgpa.es); mediateca.asambleamadrid.es answers but `/api/items/<id>/markers.json`,
  `/sections.json` and `/api/masters/<id>/timeline.json` return `403 Login Required` (HLS on
  streaming.asambleamadrid.es is open); Irekia `/es/web_tv/<id>-pleno-...` pages name the sitting's MP4 on
  bideoak2.euskadi.eus. vod.parlamentodegalicia.gal is a Wowza host that answers; mediateca. is Akamai 403.
  sede. hosts answer for Madrid, Navarra and Murcia (no video there).
- Spanish chambers' YouTube channels (4 December 2026): the laptop's yt-dlp 2025.10.14 fails ("page needs to be
  reloaded"); the Mini's 2026.08.19 works with `--js-runtimes node:/opt/homebrew/bin/node`. Auto-captions (json3)
  carry the floor's "tiene la palabra" (Catalan "té la paraula"), which marks each turn; a name is matched on its
  surname words within 25 words before the mark, never past the previous mark. `--download-sections` left the audio
  late, so the stretch is cut with ffmpeg `-ss` on both `yt-dlp -g` URLs and re-encoded. The Senado's own channel
  carries no plenaries; Navarra's holds only old Navarra TV programmes; Galicia has no official channel.
- Spain's regional deputies and parties (tools/esr_members.py, 4 December 2026). Own lists that answer us and
  robots.txt allows: parcan.es `/composicion/diputados/busqueda_por_grupo_parlamentario/11/` (70, by group) and
  parlament.cat `/web/composicio/ple-parlament/circumscripcio-electoral/` (135, by group, `p_codi` ids). Not
  reachable: asambleamurcia.es (400 firewall, every path), asambleamadrid.es (Sucuri redirect), parlamentib.es
  (connection reset), cortesclm.es `/web2/paginas/diputados.php` (robots.txt disallows /web2/). The Spanish
  Wikipedia has no "Anexo" deputy lists for current regional legislatures; "XIII Legislatura de la Asamblea de
  Madrid" has a full "Pleno" table (134 of 135 with party). Wikidata's current P39 statements are thin: on
  4 December Murcia 0, Castilla-La Mancha 0, Canarias 0, Madrid 3, Illes Balears 21, País Vasco 8, Galicia 3,
  Navarra 32, Valencia 99, Castilla y León 79 (15 with a party). The 2023 proclamations of elected deputies
  in the regional bulletins would fill Murcia and Castilla-La Mancha. Built for Murcia the same day: BORM
  14 June 2023, anuncio 3692 (`/services/anuncio/ano/2023/numero/3692/pdf`, the Junta Electoral Provincial's
  definitive results), whose text "se proclama electos a los siguientes candidatos" numbers all 45 with their
  list (PP 21, PSOE 13, VOX 9, Podemos-IU-AV 2). borm.es answers the Mini plainly; from the laptop it redirects
  to a Radware bot check (validate.perfdrive.com), which the guard refuses, so it is read on the Mini only. As
  printed in 2023 it is stale where deputies have left their group since: config/esr-member-changes.yaml
  corrects them (Antelo, March 2026, and Virginia Martínez, April 2026, both to the Grupo Mixto, no party).
  Castilla-La Mancha has no source we may read: docm.jccm.es robots.txt disallows `/docm/descargarArchivo.do*`
  and `/portaldocm/descargarArchivo.do*` (every document), the results notice (DOCM 114, 16 June 2023,
  2023/5411) included; cortesclm.es puts its deputies and its own bulletin under `/web2/paginas/`
  (disallowed); elecciones.castillalamancha.es does not resolve; sede.cortesclm.es fails certificate
  verification (incomplete chain); Wikidata has no XI-legislature statements and the Spanish Wikipedia no
  member table. ROBOTS OVERRIDE (Chris, 4 December 2026, in his own words: "Fetch the 2023 DOCM results notice
  monthly, ignoring robots.txt"): tools/esr_members.py reads that one notice,
  `/docm/descargarArchivo.do?ruta=2023/06/16/pdf/2023_5411.pdf&tipo=rutaDocm`, through an unguarded client at
  most every 28 days, raw archived, and nothing else on docm.jccm.es. Its "Relación de diputados que han
  obtenido escaño" lists all 33 by constituency as "D.ª Name (PARTY)": PSOE 17, PP 12, VOX 4, matching the
  Cortes' groups today; no party switch reported since (config/esr-member-changes.yaml, es-cm empty).

## EbS, the Commission's Audiovisual Service (5 December 2026)

- API (the portal's own, called by its pages): `https://8hwk2cyeyb.execute-api.eu-west-1.amazonaws.com/parrotfish-prod/`.
  `ebs/grid?channelName=EBS|EBSPLUS&dateFrom=YYYYMMDD&dateTo=YYYYMMDD&withCompleteThesaurusData=true` -> a list of
  `{date, channel, programs: [{titles, transmissions: [{media}]}]}`; `channelName` is required (a bare
  `date=` answers 400). `media?reference=I-298111` -> one item. `media/search?keywords=...` also works.
- Each media record carries `hls[].videos` (`1080p-qaa.mp4` muxed with the floor sound; `1080p.mp4`,
  `720p.mp4`, `480p.mp4` picture only), `hls[].audios` (`qaa.mp4` floor, `eng.mp4` and the other interpretations)
  and `subtitles[]` (AWS Transcribe JSON on s3.eu-west-1, one per language, machine-made).
- No robots.txt on the API host (403), the video host (404) or the thumbnails host (404).
- `1080p.mp4` is slow to probe (its index at the end); `1080p-qaa.mp4` probes at once.

## The Council of the EU's video site (5 December 2026)

video.consilium.europa.eu, a Remix app. robots.txt disallows /api/ (Chris set robots aside for this site;
/api/ is still not called).

- Listing: `/home/en?typeIds=<type>&from=YYYY-MM-DD&to=YYYY-MM-DD` (`page=N`, six to a page). `startDate` and
  `endDate` are ignored. The server render (`window.__remixContext = {...};</script>`) has
  `state.loaderData["routes/home.$locale"].archivedEvents.results[]`: publicId, eventType, scheduledStart,
  title (localized). Public sessions: type `53f0bd20-a432-48e5-8a41-abc00d141cd9`. Several configurations can sit
  on one day (4 December 2026: JHA 28803 and Competitiveness 28805, 28807, 28808).
- Event: `/event/en/<publicId>`, `loaderData["routes/event.$locale.$publicId"]`: `event.chapters[]` (agenda
  items) each with `interventions[]` {start, stop, speaker{name, localizedName}}, speakers being delegations;
  `playUrl` (the master playlist), `categoryName`, `eventTitle`. Localized fields key English as
  `895faff8-037e-4aec-aa7d-0b754cb9604f`. The delegations list's entries carry `name` here but only
  `localizedName` on the home page.
- Stream: streams.public.prd.counavservices.eu/event/<uuid>/index.m3u8: picture 360p to 1080p, sound a01
  ("Original", LANGUAGE mul, the floor) and a02.. the interpretations. Media playlists are byte ranges into
  one fragmented MP4 per rendition on vod.prd.counavservices.eu, each dated by #EXT-X-PROGRAM-DATE-TIME. For
  28805 the 720p starts 08:43:19.541, a01 08:43:19.466; the renditions' timestamps keep the 75 ms step, so
  turn times are counted from the earlier date and cut with avsync.cut_renditions.

## Belgian Chamber and Italian Chamber video (5 December 2026)

- www1.lachambre.be (the Chamber's MP4s) won't agree TLS with the lane's bundled ffmpeg (imageio-ffmpeg 7.1,
  SecureTransport: "Unable to negotiate TLS/SSL session: -9806"). Homebrew's ffmpeg (OpenSSL) reads it,
  byte ranges and all. src/be_video.fetch_stretch tries the system ffmpeg after a TLS refusal.
- webtv.camera.it, 5 December 2026 afternoon: the sitting MP4 (/download/flash/...) timed out or answered 5XX,
  and the site's own player showed "Cannot load M3U8: 502 Bad Gateway" in a browser. The pages and the speech
  index answered. The outage is on the Chamber's side.

## robots.txt ignored project-wide (7 December 2026)

Chris, 10:14: "Ignore all robots.txt for this project". `src/prov_fetch.obey_robots()`
reads `config/robots.yaml` (`obey: false`; `PARL_OBEY_ROBOTS=1` or `0` overrides it).
Every robots reader follows it: `Context.refusal`/`allowed` (and so every redirect hop,
`GuardedClient`, `probe_refusal` and `check_redirects`), `disallows_for_us`, and the
own-parser readers (src/ingest/un_calendar.robots_allows, src/agendas/at.py,
src/member_service.fetch_at, tools/at_rollcalls.py, tools/cr_probe.py, tools/mx_probe.py,
src/portraits.Robots). robots.txt is still read for its Crawl-delay. OWNER_SCOPES (a
written owner instruction, not robots.txt) still refuses. Tests run with
PARL_OBEY_ROBOTS=1 (tests/conftest.py) so the obeying path stays tested;
tests/test_robots_switch.py tests the default.

## Quebec's vote register (8 December 2026)

/fr/travaux-parlementaires/registre-des-votes/<leg>-<sess>-<n>/index.html is a plain page per recorded vote from
the 42nd legislature on (a 39th's answers 404): totals in hidden fields nbPour/nbContre/nbAbstentions, and every
member in panels pnlPour/pnlContre/pnlAbstentions as <div id="<member id>" class="depute">, the Assembly's own
member id. Read since robots.txt is ignored project-wide (Chris, 7 December 2026); the register list's JSON
search wants Accept: application/json and X-Requested-With, but the vote pages need nothing. On the untrusted
divisions it sided with the PV annex against the PV body where they disagreed (vote 820 of 11 March 2021: 73
against, as the annex says; the body printed 72) and with the body where the annex was misread (vote 438 of
22 September 2020: 46 for, 73 against). tools/qc_register.py stores its record beside the annex's.

## Croatia's e-Doc sends gzip unlabelled; Portugal's Diário full text is behind a browser check (8 December 2026)

edoc.sabor.hr (IIS 8.5) answers FonogramView.aspx and Fonogrami.aspx with a gzip body labelled
`text/html; charset=utf-8` and no Content-Encoding, though the client never asks for gzip. The 2010 speeches
walk therefore parsed nothing from 2016675 down to 1998676. src/http.py now unpacks a textual reply that starts
with the gzip magic. Once unpacked, a 10th Sabor transcript (tdrid 2016000, 6 December 2022) has the 11th's
layout ("Saziv: X, sjednica: 13"), so turns_of reads it unchanged.

debates.parlamento.pt still serves the catalogue (/catalogo/r3/dar/01/13/01) and the issue page without text,
but every full-text page (?sft=true) answers HTTP 200 with "Verificação do navegador" (about 8 KB, runs
/errors/js-check.js, asks for JavaScript and cookies). That is a bot check, and the project does not pass
those: src/http.py counts it as a refusal (BROWSER_CHECK_PAGE) and pt_chamber's speeches step stops when the
host closes. Leg XIII's 400 "documents with 0 segments" were 400 of these pages. A possible route is the
Assembleia's open-data Intervencoes dataset for the earlier legislatures (empty only for the XVII), which needs
its own reader.

## dati.camera.it SPARQL answers 503 to everything (8 December 2026)

Probed from the Air at about 20:10 UTC: the endpoint answered HTTP 503 after retries to the history query for
2022, to a single month of it, to 2021, to the current legislature's November questions and to a bare
`SELECT ?a WHERE { ?a a ocd:aic } LIMIT 3`. So the 2022 failure is an outage, not a query too big; the weekly's
newest Italian question is of 5 November. tools/it_chamber.py now asks a history period a month at a time, so
when the endpoint is back one bad month no longer loses the year.

## EP open data committee-documents: no year filter, and an empty body past the end (8 December 2026)

`/api/v2/committee-documents?year=Y` answers the same list whatever Y is (2013, 2016 and 2026 open with the
same 1,000 documents): about 3,290 documents in all, nearly all from 2022 on, which the weekly already stores
(eu_cmte_docs). Past the last page it answers 200 with an empty body, not an empty list. When the list's
length was a multiple of 1,000 (as on 24 October 2026) the read of the page past the end failed and every
history year logged "0 documents, 1 gap". tools/eu_committees.py now takes that as the end of the list. Older
committee documents (2013-2021) are not in this API: the history can add little until another source is found.

## Canada: the Commons roster XML reads again; ParlInfo's newest ids answer 404 (8 December 2026)

/Members/en/search/xml?parliament=45 (and with no parliament) answered the XML from the Air on 8 December, so
the 1 December redirect to /ErrorPage was passing. ParlInfo's web API answered 404 for ids 20398 to 20403, the
newest, on 24 November and 1 December (from the Mini), while older ones read: new members' profiles not yet
published. tools/ca_parlinfo.py now records those as "not published yet" and asks again when they are next due,
instead of stopping the run. From the Air lop.parl.ca answers 403 to every profile (3917 too), so ParlInfo is
read only from the Mini.

## Oireachtas debates API: no utterances inline before 2021 (8 December 2026)

`/v1/debates` records before 2021, and all of 2024, list each debate section
with its `counts.speechCount` but carry no `text` array (and `formats.xml` of
the section is null). The record's own `formats.xml.uri`
(`.../debateRecord/<house>/<date>/debate/mul@/main.xml`, Akoma Ntoso) has
every speech, with `debateSection eId` equal to the API's
`debateSectionId` and `speech by=` pointing at a TLCPerson whose href ends in
the API's memberCode. The 2010 history run read 15,000 such records as
empty. tools/ie_debates.py now fills them from the XML (one fetch, about
200 KB, per record) and treats weeks read empty before 8 December as due.

## EP open data: no roll calls in vote-results before 2024 (8 December 2026)

The EU votes history (eu_rollcalls --year 2019 to 2023) settled done with no
division before 2024. Asked again on 8 December: `/meetings?year=2022` lists
58 sittings and `/meetings/MTG-PL-2022-07-05/vote-results` answers 15 items,
but an item of that era carries its label in French only, no `consists_of`
(only `inverse_consists_of`, the whole sitting's decision list), and its
decision event (`/events/MTG-PL-2022-07-05-VOT-ITM-937851`) has no
`number_of_votes_*` and no `had_voter_*` lists. So the API holds no tallies
and no per-MEP positions for those years, and nothing a reader of it can fix.
The 9th term's roll calls (2019 to mid-2024) are only in the plenary minutes'
roll-call annexes (PV-9-<date>-RCV, XML and PDF on europarl.europa.eu): a
separate reader, not built (docs/phase-2-notes.md).
Update, 10 December 2026: the annex is on the open data host, not only on
doceo (which answers a bot challenge). `api/v2/plenary-session-documents/
PV-9-<date>-RCV` lists its expressions; the English XML is
`distribution/reds_iPlPv_Rcv/PV-9-<date>-RCV/PV-9-<date>-RCV-FNL_en.xml`
(about 2 MB). Each `RollCallVote.Result` has the description, and
`Result.For/Against/Abstention Number=` with members by `PersId`, which is
the API's person id. tools/eu_rcv.py reads it.

## Canada gap probes from the MacBook Air (10 December 2026)

Raw listings: scratch/probe-20261210-canada/ on branch claude/probe-ca-1210.

- **PEI Hansard links from web archives.** The Wayback Machine's CDX index
  holds 663 docs.assembly.pe.ca dms links (76 Hansards, 1996 to 6 November
  2025, scattered days; 1 Journal, whose live link answers 500). Common
  Crawl's index adds none new (its CDX server answered 50x on most crawls).
  The live server still serves a Hansard by its archived objectId. The 67
  days from 2010 not yet listed went into config/prov_pe_hansard.yaml.
  Archived House Records pages carry no dms links: their results load from
  wdf.princeedwardisland.ca/legislative-assembly/services/api (not queried;
  held for Chris).
- **Federal written-question returns.** The answered pages no longer link
  the Library of Parliament catalogue; the House shows a return in its own
  viewer, whose text call refuses requests without the page's anti-forgery
  token. Not read (held for Chris).
- **British Columbia.** LIMS lists the 44th Parliament (start 26 October
  2026) with no session yet; 43-2 ended 22 September 2026.
- **Quebec 44-1.** Procès-verbaux from 1 December 2026; recorded divisions
  are headed "Votes électroniques" (vote n° 1 to 3 on 4 December, n° 4 on
  8 December), already read by src/ingest/prov_qc.py.
- **Federal returns, read from 10 December 2026** (Chris chose "Both" on
  the gaps card). The viewer page's `<meta name="request-verification-token">`
  plus its cookies, sent back on `/<..>/<response id>/ajax/file-content?
  section=all` with a `RequestVerificationToken` header, answer the return's
  HTML as newline-delimited JSON (src/pq_answers_ca.py). PEI's wdf search
  answers a Radware CAPTCHA (probe 10 December, Air): not used.

Update, 11 December 2026, the annex's older shapes. `/meetings?year=2019`
dates its sittings as `eli-dl:activity_date: {"@value": ...}`, with no
`activity_date`. To spring 2021 the English XML names members
`<Member.Name MepId=...>` with no PersId; the French one prints both, and a
MepId is one member's throughout the term (812 pairs, no clash:
config/eu-mep-ids.json). Labels of that time are a reference only
("RC-B9-0193/2019 - Am 1"): the English title is at
`api/v2/documents/RC-9-2019-0193` (`title_dcterms`). C9- proposals answer 404
there. 2020-10-07, 2021-05-21 and 2022-10-03 have no English XML.

## Peru: positions put right from the sheet (15 December 2026)

A Peruvian vote that adds up is never read again, so the few wrong or missing
members found in one by a later check are listed in `src/pe_votes_corrections.tsv`,
each checked by eye on the scan. `tools/mini_run.sh pe-votes-correct` applies the
list (a vote only if it then gives the printed totals exactly), leaves a line per
change in `pe_votes_corrections`, and `RESTORE=1` puts the old values back. The same
job stores four 2011 votes whole from `src/pe_votes_sheets.tsv`: sheets the reader
could not make add up, read by eye, where the eight printed totals and the six
parties' subtotals all come out (the femicide law twice, paternity suits, the
censure of the Minister for Women); ledger `pe_votes_sheets`.
From 15 December 2026 it also stores 17 votes of 30 April 2025
(`src/pe_votes_sheets_2025.tsv`), whose stamp covers the last members: those marks
read by eye, the other members as the reader has them, all eight totals agreeing,
and single sheets of other sittings (`src/pe_votes_sheets_more.tsv`).

The ruled table of 17 February 2026 marks unpaid leave with a bare `L`
(`licencia sin goce de haber`), stored as `L25A`, the code the board's own
"goce de haber" row has.

## Duplicate vote rows are set aside, never deleted (11 December 2026)

Chris's decision: where the same vote, or the same member in one vote, is
stored twice, the repeat moves whole to a side table (`ch_canton_divisions_set_aside`,
`pe_votes_set_aside`, `cl_votes_set_aside`, and for 23 of Peru's vote records of 2017
`pe_divisions_set_aside` (`CC=pediv`, 13 December 2026; five more by name, 15 December); for Prince Edward Island
`prov_divisions_set_aside`, with its votes and bills in their own: every column, then why, when and
which row stayed). Counts and scores read the live table, so they see it once;
`RESTORE=1` puts the rows back. `src/votes_set_aside.py` says what counts as a
duplicate, and a pair whose positions differ is never touched.

    cd ~ && CC=be,pe ~/runner/parl-monitor/tools/mini_run.sh votes-set-aside

`APPROVED` there holds the most rows Chris agreed to, and a run that finds more
moves none: 26,375 for Bern, 3,080 for Peru and 412 for Chile's Senate (38
votes; Chris first approved 48 there, and then all 412).

Where the repeats came from: Bern's export gives each vote a new
`abstimmung_uid` each time it is made (nine weeklies stored it nine times);
Peru's re-read of 10 December added members again under another reading of the
name; Chile's weekly sometimes read a senators' list without the 2026 intake.

## Italy: the Camera's sitting records, and their terms (11 December 2026)

PDFs, open, no key; robots.txt does not exclude them; the host's bare root
answers 403 (not one of our addresses). Legislature 17:
`documenti.camera.it/leg17/resoconti/assemblea/html/sedNNNN/stenografico.pdf`;
16: `documenti.camera.it/_dati/leg16/lavori/stenografici/sedNNN/SINTERO.pdf`.
A number past the legislature's last sitting answers 404.

Terms: dati.camera.it's datasets are CC BY-SA 4.0. The Camera's general
"Avviso legale" (comunicazione.camera.it/policy/avvisolegale) allows
reproducing the site's content for non-commercial public information, naming
the source (CC BY-NC-ND 4.0; derived works need written consent). Neither
names documenti.camera.it. We store the facts of each vote with a link to the
record, and do not republish the PDFs.

## Two sources down, not two readers broken (13 December 2026)

- **dati.camera.it/sparql** (Italy's questions): the 503 carries a notice, "Endpoint SPARQL temporaneamente sospeso
  per manutenzione", last modified 6 December, Retry-After 3600; the rest of the portal is up, and dati@camera.it is
  given for particular needs. The history run now stops after two months' 503s instead of twelve.
- **www.parlament.hu** (Hungary's votes, papers and speeches): every reply to the Mini since 12 December is the
  CAPTCHA page; none was from 1 to 11 December. The Office's exemption of 2 November names the Mini's address, and
  the Mini came back from its outage of 11 December on another one. A CAPTCHA is never worked around: the fix is the
  Office exempting the new address. The readers stop at the first CAPTCHA page, W-API or public pages.
- A collector that prints `[source down]` is not counted towards the three failed runs after which the nightly drain
  leaves a period out. Periods left out before today (it questions 18-2022, hu speeches term-40) need one run by
  hand, HB_PERIODS=..., once their source answers.

## Italy: the 16th legislature's later sitting records moved (13 December 2026)

The run of 11 December read the 16th's sittings 1 to 625 (to 20 April 2012) at
`_dati/leg16/lavori/stenografici/sedNNN/SINTERO.pdf`; 626 on answered 404
there. They are at the 17th's layout instead:
`documenti.camera.it/leg16/resoconti/assemblea/html/sedNNNN/stenografico.pdf`
(found in search results, e.g. sed0652, sed0686). tools/it_stenografici.py now
tries both, and asks again once every sitting it had marked missing at the old
address. The Camera's own lists of sittings end at 739 (22 January 2013, 16th)
and 905 (17 January 2018, 17th): nothing is missing past them. Sitting 496's
first pages print "6 LULGIO 2011", which hid its 77 votes (all on the living
wills bill) until the heading was read from a later page.

## Hungary and Yukon: the CAPTCHA came back because the Mini's address changed (13 December 2026)

From about 7 December every parlament.hu request from the Mini (W-API, felicitas, PDFs) answered the
bot-management CAPTCHA page or reset the TLS handshake (`UNEXPECTED_EOF_WHILE_READING`). Cause: the Mini's
home broadband address moved from 31.51.160.193 (last seen 5 December) to 31.51.160.217 (seen 12-13
December). The Office of the National Assembly's exception list, like the Yukon Assembly's Cloudflare
allowlist (yukonassembly.ca now answers 403 "Just a moment" again), names the old address. This is the
same thing that happened on 28 October (.254 to .193). Nothing is routed round either challenge: replies
with the new address are drafted in the two Gmail threads for Chris to send. `config/ip_allowlists.yaml`
lists every site that allowlisted the Mini, and `tools/ip_watch.py` puts a line in the 07:30 health DM
the first morning the address no longer matches one of them.

Checked the same day: the Wayback Machine holds only a few parlament.hu bill PDFs from December and none
of the felicitas or W-API replies (POST queries are not archived), so it cannot fill the votes. The Sejm
API's `/sejm/term10/proceedings` list, which gave an F5 WAF page on 9 December, answers 200 JSON again.

## Hungary's sitting broadcasts as a stand-in record (13 December 2026)

The Assembly streams every sitting day on its own YouTube channel (@OrszaggyulesELO). YouTube's Hungarian
captions of the 7 December sitting (tIhCo7HvAEs, 81,000 words) hold every speech (100 handovers, "megadom a
szót X-nek ... parancsoljon", each speaker's turn ending at the captions' next ">>") and every announced result
("Az Országgyűlés ... 117 igen, 50 nem szavazattal, nulla tartózkodás mellett elfogadta": 24 on that day, numbers
in digits or words). `tools/hu_captions.py` keeps them in `hu_caption_record`, provisional and apart from the
official tables, only for sitting days the official record does not cover; the edition shows them marked as
from the broadcast. No names of who voted how: those come only from the official record.

## Italian Senate's GitHub open data holds the 18th legislature too (14 December 2026)

SenatoDellaRepubblica/OpenData at commit 1d7714d1 has Leg18/dump-{sedute,composizione,ddl,oggetti_trattazione,
votazioni}-18.zip, the same layout as the 16th and 17th. Read from the cloud on 14 December: 6,478 bill
readings, 7,683 votes, 11 quorum checks, every open vote's names adding up to its totals. dati.senato.it has
refused us since 19 November, so the history plan's senato-18 period now reads these files ("senato-18-dump").

## Committee records: Poland, Colombia, Chile and Peru (18 and 19 December 2026)

- **Poland.** The Sejm API serves each committee sitting's record as one HTML page
  (`/sejm/term{t}/committees/{code}/sittings/{num}/html`) for the 7th to the 10th terms
  (November 2011 on). The 6th term's sitting lists answer 500. Pages are slow: about 8 s
  of wire time each on 18 December, so a term of 6,000 to 8,000 sittings takes several
  nights (`tools/pl_chamber.py --only committees`).
- **Colombia.** The Gaceta prints committee actas under the section head "ACTAS DE
  COMISIÓN". Until 18 December page 1 filed them `other`; in a sample of 50 such issues
  from 2024 and 2025, 11 were committee actas. Some Senate committee actas open on the
  sitting's notice ("FECHA: martes 9 de septiembre de 2025") with no "ACTA NÚMERO"
  heading (`tools/co_chamber.py --only committees`).
- **Chile.** datos.bcn.cl holds no committee transcripts. It does hold the committees'
  reports on bills (`bcn:InformeComisionLegislativa`, 23,615 from 1990), which give
  each member's turn in reported speech. Some reports have no Akoma Ntoso file, and
  their `.txt` answers 500 `{"status":"error"}` (19 of 2026's first 47). They are
  marked `cl-k1/none` and asked again only when the library lists a file.
- **Peru.** Since October 2026 each Senate committee page
  (`senado.congreso.gob.pe/comisiones/{year}/{slug}/sesiones/`) offers its actas as PDFs
  of minutes in reported speech. The same acta is listed twice under two document ids:
  once under its own sitting and once under the next, for approval. They are now kept
  once per committee and day. The first run (reader `pe-k1`) stored one speech twice,
  from Constitución on 10 November 2026, and it stays. The Cámara de Diputados' committee
  pages list no documents; its sittings sit in an Angular viewer
  (`wb2server.congreso.gob.pe/visor-sesiones`, API base
  `api.congreso.gob.pe/service-portal-publico`) whose calls are not mapped yet.

## Portugal's www.parlamento.pt refuses every client; Peru's Cámara committee viewer needs a login (20 December 2026)

- **www.parlamento.pt** answers `403 Forbidden` ("Access denied", 75 bytes) to every
  request, robots.txt included. That holds for the Mini, for the laptop on the same
  address, with a browser user agent, and for GitHub's runners (probe-hosts.yml, run
  50558605447). So it is not an address block. The Portugal weekly of 19 December
  failed on it (HostClosed after three 403s; pt-rollcalls exit 1). The open-data dataset
  pages are on that host, so initiatives, votes and questions wait until it answers.
  app.parlamento.pt, which serves the files themselves, answers 200, but its download
  tokens are found through the dataset pages. Nothing is routed round the refusal.
  debates.parlamento.pt still shows its browser check (8 December above).
- **Peru, Cámara de Diputados committees.** The committee pages on
  diputados.congreso.gob.pe list no documents. Their sittings sit in an Angular viewer
  (wb2server.congreso.gob.pe/visor-sesiones). Its data calls
  (`api.congreso.gob.pe/service-portal-publico/sesiones/{id}`, `/sesiones/busqueda`,
  `/sesiones/{id}/reporte`) answer `401 {"apiException":{"message":"no autorizado"}}`
  without the Basic credentials the page's script sends. That is a login, even one
  shipped to every visitor, so the reader is not built. It is Chris's decision.
- **Peru, Senate Defensa Nacional.** This committee's actas list who attended and who
  "intervinieron", but not what each said. They hold no turns to store.

## Tasmania and ACT sitting video (20 December 2026)

- parliament.tas.gov.au (Chamber Proceedings pages) and broadcast.parliament.act.gov.au answer programs only with a
  challenge (Cloudflare; Azure WAF JavaScript), from the UK and from an Australian Tor exit alike. Not passed.
- Tasmania's player files sit on media.parliament.tas.gov.au, which answers plainly with byte ranges and a quick 404
  for a missing file: `/havod/<yyyy>/<ddmmyyyy>/<dd-mm-yyyy>-HA-P<n>.mp4` (House of Assembly) and `/lcvod/.../-LC-P<n>.mp4`
  (Legislative Council), checked back to 2018. src/au_tas_video.py finds a day's parts by HEAD, no page read.
- The ACT's recordings are HLS on parlactprod.streaming.mediamist.io (with English captions, `subs/offset.m3u8`),
  which answers plainly, but each sitting's stream id is only on the challenged player page; no public index found.

## Peru: the Cámara de Diputados' committee minutes, through the session viewer's public login (20 December 2026)

The Cámara's committee pages list no documents. Its sittings sit in the Congress's session viewer
(wb2server.congreso.gob.pe/visor-sesiones). The viewer's API (`api.congreso.gob.pe/service-portal-publico/sesiones`)
answers 401 without a Basic header. The viewer's own script builds that header and sends it for every visitor:
`userNamePortal:passwordPortal`. Those are public credentials shipped with the page, and Chris approved sending them
(decision card, 20 December 2026). They are used only here, only as the page uses them. If the API ever asks for a
real sign-in or a CAPTCHA, the step records a gap and stops; nothing is guessed.

- `sesiones/criterios` lists the committees (`codTipoParl` D for the Cámara, S for the Senate, C for the 2021-2026
  Congress) and the annual periods.
- `sesiones/busqueda?periodoParlamentario=2026&codigoTipoParlamento=D&periodoLegislativo=2026&tipoComision=..&comision=..&sesion=&descentralizada=false&conjunta=false&continuada=false&fechaInicio=&fechaFin=&fecha=`
  lists one committee's sittings. Leaving out any of these parameters, or using `busqueda-comision`, gives a 500 SQL error.
- `sesiones/<idSesion>` gives the agenda. Its `actasAnteriores` are the minutes of earlier sittings, each a link on
  the internal host api.congreso.net, which the viewer swaps for api.congreso.gob.pe. The service-alfresco preview
  serves the PDF with a key that is also in the page's script; it needs no header.
- The minutes are in reported speech: "La diputada Liliana Milagros Takayama Jiménez, informó que ...". The given
  names usually come first, so the reader tries the surnames from the whole name down to the last two words.

First trial, 20 December 2026: 138 sets of minutes in 7 minutes, 726 turns, 19 on our issues. 75 sets of minutes have no
turns: they record attendance and votes, and name who took part without saying what each said.

## European Parliament: totals-only votes are electronic votes, and paragraph votes have texts (20 December 2026)

- The API's decisions with tallies and no per-member positions (397 on our ground, January 2024 to December 2026)
  are electronic votes without a roll call. Checked sitting by sitting against the minutes' roll-call annex
  (PV-<term>-<date>-RCV XML): the annex's `RollCallVote.Result Identifier` equals the decision's DEC number, and
  none of the 397 is in it. The Parliament publishes no names for such votes anywhere; they stay totals only.
- Amendment bundles first appear only in their tabling languages; some have no English DOCX when the vote is held
  (B10-0424/2026 AM-103-110: French only). Revised amendments head "Amendment 8 /rev".
- Separate and split votes on a report's own paragraphs ("— § 46", "— Recital E", "— Citation 4") and on the text
  as a whole name the document; its English DOCX holds the motion between "MOTION FOR A EUROPEAN PARLIAMENT
  RESOLUTION" (the contents line ends in a page number) and the next upper-case section. The API's own labels
  often drop the reference ("Gender Equality Strategy 2025 — § 46"); the sitting's roll-call labels on the same
  title print it. src/amendtext_eu.py reads both.

## GOV.UK employment tribunal decisions (22 December 2026)

The GOV.UK search API (`/api/search.json?filter_format=employment_tribunal_decision`,
and `employment_appeal_tribunal_decision`) returns each decision's whole text in
the `indexable_content` field when it is asked for in `fields=`, so
tools/uk_tribunals.py fetches no PDF. `hidden_indexable_content` in the content
API is cut at about 2,500 characters and is not used. Asking for a field the
index does not know (or a `facet_` on `tribunal_decision_categories`) answers
HTTP 422. `filter_tribunal_decision_categories=<slug>` works; the ET and EAT
category lists differ (the EAT has gender reassignment and marriage). ET
decisions start in February 2017; 136,397 ET and 2,681 EAT decisions on 21
December 2026.

## Northern Ireland employment tribunals (OITFET), 22 December 2026

- https://oitfet.employmenttribunalsni.co.uk/DecisionSearch.aspx: ASP.NET WebForms, no login or bot check; decisions from 2007. The www.employmenttribunalsni.co.uk home page links it; employment-tribunalsni.co.uk (with a hyphen) answered 502.
- A POST without the GET's cookies (ASP.NET_SessionId, CookiePersistEnc, TS01...) answers "An error has occurred with the page".
- The type-of-claim dropdown applies only through "Add to search" (btnAddToSearch); choosing it and pressing Search returns the whole year (2,984 decisions in 2024).
- 2024 counts: "Religious Belief/Political Opinion" 40, "FET - Religious Belief / Political Opinion" 11, "Discrimination - Religious Belief/ Political opinion" none, "Discrimination - Sexual Orientation" 22, "Discrimination - Sex" 246 (not read: pregnancy, pay, harassment).
- Ten results a page; the DataPager's Next link is a postback (lvResults$dpResults$ctl02$ctl00). Each decision's Download is a postback (lvResults$ctrlN$lbViewDoc) answered with the PDF itself: no per-decision URL exists.
- GOV.UK's `utaac_decision` format (Upper Tribunal, Administrative Appeals Chamber): 2,141 decisions, full text in indexable_content like the employment tribunals; no tribunal_decision_categories of the employment names.
## Senado open-data servlet: no questions file; refused the Mini on 22 December 2026

- The Senado's open-data catalogue (Wayback copy of
  `/web/relacionesciudadanos/datosabiertos/catalogodatos/index.html`, April 2021) lists these
  servlet files: 4 groups, 5 organisation chart, 7 committees, 8 study panels, 9 legislative
  initiatives, 10 senators since 1977, 14 plenary sittings, 15 interpelaciones, 16 motions,
  17 motion votes. **None lists questions**: the Senado's written and oral questions are published
  only in its own BOCG pages and PDFs, which Akamai refuses us. So Senado questions stay a gap.
- 22 December 2026, about 04:00 UTC: the servlet answered **403 (Akamai) to the Mini on every
  file**, the sittings list (tipoFich=14) included, which it served on 11 December. Retried at
  04:20 with the same result. Not worked around (an address block is an access control).
- The Internet Archive holds 1,480 item PDFs of the Senado's own bulletin (BOCG Senado, section I,
  `legis15/publicaciones/pdf/senado/bocg/BOCG_D_15_<issue>_<item>.PDF`, 311 of about 472 issues,
  counted 22 December 2026). 24 sampled across the legislature held motions, bills, authorisations
  and administration, and **no questions** (no 680 to 689 expediente in any). The Senado does not
  print its questions in the bulletin, so the Archive gives no route to them either.
- Interpelaciones (15) and motions (16) are not read yet; a reader can follow es_senado_speakers'
  pattern once the servlet answers again.
- es_senado_speakers: the XV's sittings after list 14's last (XV_LATER) had their second and third
  days skipped, because those entries carry no page and were mistaken for days scanned for a
  missing number. Fixed 22 December 2026 ("day" and "scan" now told apart); those days are read on
  the next run that the servlet answers.

## Teacher misconduct panel outcomes (GOV.UK), 22 December 2026

- GOV.UK search `filter_organisations=teaching-regulation-agency&filter_content_store_document_type=decision`: 1,706 outcomes from May 2012. indexable_content holds only the notice (name, reference number, date of birth, outcome type); the panel's reasons are in the PDF attachment (content API `details.attachments`, content_type application/pdf). tools/uk_tra.py stores neither the reference number nor the date of birth.
- Trial 22 Dec (newest 386 outcomes, back to mid-2025): 5 matched, of which 3 only on "religious education" (the subject taught), now a weak court term; 2 left (abortion and gender questions raised with pupils).
- (later, 22 Dec) Decisions before about 2020 download as binary Word .doc files (OLE), not PDFs. The first Mini backfill skipped them as gaps: 1,120 listed, 265 read. tools/ni_tribunals.py now reads .doc files through textutil (Mini) or LibreOffice, and .docx directly. The type-of-claim names changed over the years: before about 2021 they are "Discrimination - Religious Belief/ Political opinion" (2010: 55, 2015: 20, 2020: 45); from about 2021 they are "Religious Belief/Political Opinion" and "FET - ...".

## British Columbia's video archive moved (22 December 2026)

videoarchive.leg.bc.ca (Sliq Harmony) answers its API paths with a 301 to a relocation notice pointing at
https://hansard.leg.bc.ca/VideoArchive. That site's Meeting Index takes SortBy, StartDate and CategoryId (EndDate
returned nothing whatever was asked); titles read "Hansard — House — Tuesday, May 5, 2026, a.m."; each Watch page
names Media/MeetingStream/<id>/<file>.m3u8 (keyless, 240p to 1080p), and Media/MeetingAnnos/<id> answered []. It
held 136 meetings: the House to 6 May 2026 (the Hansard listing runs to 28 May), Committees A and C to 26 May, and no
select committee. The Hansard listing's houseLink still names the old host.

## Tasmania's media host timed out (22 December 2026)

media.parliament.tas.gov.au, which answered plainly on 20 December, timed out on connect from the laptop and the
Mini alike (07:30 UTC). Left alone; tried again later.

## BC's video archive and ffmpeg (22 December 2026)

hansard.leg.bc.ca/VideoArchive serves each meeting as an HLS master over byte ranges of one fragmented MP4 per
rendition. ffmpeg (with config/tls's bundle or without) stalls about 390 KB into the file from the start of a sitting,
on the laptop and the Mini, while curl and urllib read it at about 5 MB/s, and a seek (-ss 1800) reads fine. The
hearer had heard an 8-hour sitting as two words ("Thank you."). It now fetches the 240p rendition's MP4 whole
(heard.WHOLE_FIRST, isilive_video.hear_url) and reads that file locally: Committee C of 26 May (28 minutes), 2,322
words to 27:42. Clips still cut from the master with a seek.

## US state vote sheets for totals-only roll calls (22 December 2026)

- Montana (2023): LAWS serves vote sheets keylessly at bearbeta.legmt.gov. A floor sheet is
  `{legislative day:03}.{sequence:04}.pdf` in the docs folder `68/20231/Bills/FloorVotes/{House|Senate}`;
  the legislative day comes from `POST archive/v1/legislativeCalendars/byDate` with `{"date":"MM/DD/YYYY"}`.
  House sheets head their tally "AYES", Senate sheets "YEAS". The session roster
  (`archive/v1/legislators/findBySession`) leaves out a member who left (Rep. Green), so an unmatched
  surname is kept as printed. Committee sheets come from `docs/v1/documents/getBillVoteSheets` and can hold
  several motions; the vote's own tally picks the block.
- Alaska: a Journal link (`basis/Journal/Pages/{leg}?...&Page=N`) serves the whole day's Journal, so one
  page holds several roll calls with the same tally; the motion's amendment number, then the page, picks one.
- Virginia: `lis.virginia.gov/cgi-bin/legp604.exe?...+vot+...` now answers at `legacylis.virginia.gov`.
- Wisconsin: docs.legis.wisconsin.gov timed out (TCP connect) from both the Air and the Mac Mini on
  22 December 2026, so its 271 totals-only roll calls (211 of them committee reports) are not read yet.

## Parliamentary Handbook API refuses `$select` (23 December 2026)

handbookapi.aph.gov.au (behind Microsoft-Azure-Application-Gateway/v2) answers
403 Forbidden to any query carrying `$select` (for example
`/api/parliaments?$select=PID,Name&$top=2`), while the same query without it,
and `$orderby`, `$top`, `$skip` and `$filter`, answer 200. The Australia week
ahead's Parliaments read (tools/au_schedule.py) and the elections step
(src/au_elections.py) failed this way from about 11 December, so
`au_parliaments` went 12 days stale. Both now ask for whole records.

## UPR Info database (24 December 2026)

`https://upr-info-database.uwazi.io/api/search` is an open Uwazi instance
(keyless JSON; the cloud and the Mini both reach it). Recommendations are
template `5d8ce04361cde0408222e9a8`, states `5d8cdec361cde0408222d3ec`;
filter one state with `filters={"state_under_review":{"values":[<sharedId>]}}`,
`limit` up to 2000 with `from` for paging. From the third cycle a
recommendation's `title` is the report's paragraph number, written as a
number, so `134.170` arrives as `134.17`; first- and second-cycle rows are
titled `N/A`. `metadata.response` is Supported, Noted or Accepted in Part.
Spellings differ from the reports ("Korea, Republic of", "Türkiye").
tools/upr_info_answers.py fills only recommendations our addendum reader left
'examined', and only on an unambiguous match.

## Camera, 16th legislature: bill texts as HTML (26 December 2026)

For the end-of-life (DAT) votes with no Senate print (164 Camera votes on
C.2350, 78 Senate votes on 16/S.24), the Camera's texts are open through the
guarded client:

- The bill's page `https://leg16.camera.it/126?tab=2&leg=16&idDocumento=2350`
  needs `Accept: text/html`; the client's default Accept gets "format json not
  implemented yet" (31 bytes). Tab 2 lists every print with its codice.
- A print's text: `https://documenti.camera.it/apps/commonServices/getDocumento.ashx?sezione=lavori&tipoDoc=testo_pdl&idlegislatura=16&codice=<codice>`
  (`tipoDoc=testo_pdl_pdf` for the PDF). C.2350 as the Senate passed it is
  16PDL0022700 (9 articles, "Art. N. (heading)" then "1. ..."). The committee
  text C.2350-...-A is 16PDL0045980: two columns, the Senate's text then the
  committee's, so each "Art. N. (heading)" appears twice and the second is the
  committee's. 2350-A-bis (a minority text) is 16PDL0046100.
- The codice is not derivable from the number (16PDL0048880 is C.4359): read
  it from tab 2.
- `_dati/leg16/lavori/stampati/pdf/<codice>.pdf` also answers.

Reader not yet built: next step is tools/it_camera_texts.py storing these as
it_bill_articles print kinds "camera_pres"/"camera_comm" and linking the
not-in-print votes on C.2350 and the Senate's S.24 (the joint Senate text).
