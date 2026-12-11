# Germany: scoping the Bundestag monitor

Probed live on 22 September 2026. Every number below was measured, not
estimated; the probes are reproducible from `tools/de_rollcalls.py` and the
notes here.

## The finding that shapes everything

**The English taxonomy is blind to German.** Run over the 68 named votes of
the current Bundestag, `config/taxonomy.yaml` matched 5, and four of those
matched only because "Migration" is spelled the same in both languages. One
of the four is the Chancellor's budget, which is a false positive from the
intro text. Area 11 is collated and never campaigned, so the honest score is
**one useful match in sixty-eight**.

Nothing else in this document matters until that is fixed. A German monitor
that reuses the English term lists collects everything and sees nothing.

## What Germany publishes

### abgeordnetenwatch.de (open, no key) -- WORKS TODAY

`https://www.abgeordnetenwatch.de/api/v2`. Covers the Bundestag (parliament
id 5) and all sixteen Land parliaments, plus the European Parliament.

**Access (16 October 2026): written permission.** The site's robots.txt
disallows `/api/v2/`. Till Wolschina (Product Owner, abgeordnetenwatch |
Parlamentwatch e.V.) wrote that the rule targets general crawlers and search
engines, not targeted API queries, and that CitizenGO-ParlMonitor/1.0 may
use the API for weekly votes of the Bundestag and the Landtage, MP profiles
and daily vote briefs. Conditions: 30 requests a minute per IP (technical
limit), at most 1 a second (fair use), larger pulls preferably 22:00-06:00,
on a 429 throttle and retry after a short wait. Recorded in
`src/robots_guard.PERMISSIONS`; `tools/de_rollcalls.py`,
`tools/de_profiles.py` and the daily vote-brief reader
(`src/vote_brief_sources.DE`) read it through the guarded client, 2.5 s
apart, a 429 retried after the backoff or its Retry-After
(docs/robots-runtime.md, "Written permissions"). Sidejobs
(Nebentätigkeiten) were OFF by Chris's decision of 16 October; since 19
October 2026 they are read weekly (Chris's decision, branch
country-member-records), five requests, 2.5 s apart. This replaces the decision
of 13 October 2026 (read unguarded while permission was requested).

* `parliament-periods?parliament=5&type=legislature` -- the legislature id.
  Current: **161, "Bundestag 2025 - 2029"**, 2025-03-25 to 2029-02-22.
* `polls?field_legislature=161` -- the *namentliche Abstimmungen* (recorded
  votes). 68 in the current legislature, 162 in the last.
* `polls/<id>?related_data=votes` -- **every member's position on one call**:
  630 rows for the Tempolimit vote, each with the member, their *Fraktion*
  and `yes` / `no` / `abstain` / `no_show`. This is the 5CA layer, complete,
  in one request.
* Each poll carries `field_topics` (a 23-term controlled vocabulary),
  `field_committees`, `field_accepted`, and `field_intro`, whose HTML links
  the **Drucksache** the House actually voted on.

### dserver.bundestag.de (open, no key) -- WORKS TODAY

The Drucksachen themselves, as PDF, linked from every poll's intro. Probed:
`btd/21/053/2105319.pdf` returns 231 KB. This is the same shape as the EU
side, where the vote label says nothing and the body says everything, and it
is where a German taxonomy will earn its keep.

### DIP, the official Bundestag API -- NEEDS A KEY

`https://search.dip.bundestag.de/api/v1/` returns **401 without a key**. This
is the whole document and proceedings system: Vorgänge, Drucksachen,
Plenarprotokolle, Aktivitäten. The key is issued by the Bundestag on
application. **Somebody has to request one**; it is the only blocking
dependency in this plan, and it gates the phase that carries the volume.

## Why named votes alone are not enough

Across both recent legislatures, 230 recorded votes, the count touching
CitizenGO's ground, searched with German terms:

| Ground | 2025-2029 | 2021-2025 |
|---|---|---|
| Abortion (Abtreibung, Schwangerschaftsabbruch, §218) | 0 | 1 |
| Assisted dying (Sterbehilfe, assistierter Suizid) | 0 | 2 |
| Gender / self-ID (Selbstbestimmungsgesetz) | 0 | 1 |
| Free speech (Meinungsfreiheit, NetzDG) | 1 | 0 |
| Conversion practices, surrogacy, parental rights, religious freedom | 0 | 0 |

**Five relevant votes in two legislatures.** The Bundestag reserves recorded
votes for set-pieces; the issues we campaign on move through motions,
committee papers and plenary debate, which live in DIP. A monitor built on
recorded votes alone would be accurate, cheap and almost always empty.

That is not a reason to skip them: those five votes are exactly the ones a
5CA is for, and the per-member data is free and complete. It is a reason not
to stop there.

## Proposed phasing

**Phase 1 (no key, build now).** `de_members`, `de_divisions`, `de_votes`
from abgeordnetenwatch. Store every recorded vote -- the volume is tiny, and
a blind English filter would discard all of them. Record the German topics
verbatim. No areas, no tiers, no verdicts: nothing is classified until there
is something honest to classify with.

**Phase 2 (the blocker).** A German layer for the taxonomy. The areas do not
change -- they are CitizenGO's positions, not England's -- but each needs its
German terms, and German compounds mean substring matching behaves
differently from English (`Schwangerschaftsabbruch` contains
`Schwangerschaft`; `Lebensschutz` and `Lebensmittel` share a stem). This is
a drafting job with a native reader, not a translation job.

**Phase 3 (needs the DIP key).** Vorgänge and Drucksachen as the document
layer, with body matching over the PDFs exactly as `src/eudoc.py` does for
adopted texts. This is where the monitor starts finding things weekly.

**Phase 4.** Verdicts and a German 5CA, once there is something to sign.
A division's meaning is signed by hand here as everywhere else.

### Where it actually got to, 22 September 2026

Phases 1-3 are built and scheduled. `tools/de_monitor.py` writes
`editions/de-monitor-<date>.md` and DMs a summary; `.github/workflows/de-weekly.yml`
runs it Sunday 19:00 UTC with a 21:00 retry slot behind a gate job. The first
real render carried **183 Vorgänge on our ground**, six of them scored 3, and
two Bavarian abortion votes.

Phase 3 landed with ONE deliberate gap. The weekly runs
`de_documents.py --mode terms`, which drives DIP from the tier-1 German terms
and writes `de_vorgaenge` only, so `de_documents` -- the body-text layer -- is
empty and stays empty. `--mode window` is what fills it, and it is not
scheduled. That zero is declared in three places rather than left to look like
a broken collector: `coverage.ALLOWED_EMPTY`, the edition's own Watching
table, and here. **Scheduling `--mode window` is the switch that turns the
document layer on, and it is a deliberate decision about runtime, not an
oversight to be quietly fixed.**

## Decisions taken, 22 September 2026

1. **The DIP key is not blocking after all.** The Bundestag publishes a
   working key in its own public OpenAPI specification, tested and returning
   current data. It is read from that spec at runtime so a rotation heals
   itself, with `DIP_API_KEY` and `config/secrets.yaml` taking precedence, so
   the day a key is issued in CitizenGO's name nothing changes but a secret.
   **Still apply for one:** driving a scheduled harvest from a key published
   as a documentation example is a terms-of-use exposure, not just a technical
   one, and runtime discovery survives a rotation but not a policy change.
2. **The German terms were an AI first draft** (`docs/keyword-taxonomy-de.md`),
   signed off by Christopher at v0.5 on 29 September 2026, with the German
   team's corrections to follow. Measured on the day it was written: it
   took the stored Bundestag votes on our ground from 1 to 7.
3. **Bundestag and all sixteen Länder.** Taken knowing the cost: the Länder
   carry about 114 recorded votes between them, most of them Bavaria's, and
   there is **no document system for them** -- DIP is federal. Land coverage
   is therefore votes-only, which is the thin seam, and the edition says so
   rather than letting a short section imply a strict filter.
4. **Germany gets its own edition**, `editions/de-monitor-<date>.md`, plus a
   DM. The EU pattern, not the devolved one: a different parliament on a
   different rhythm, not a section of Westminster's week. The channel stays
   held, as the EU's does.

## What the first live run taught

**A third of Germany's matched items are migration.** 171 of 507 Vorgänge on
our ground matched on area 11 alone, and every one of the six matched
*Bundestag recorded votes* did. Migration is collated, never campaigned
(Christopher's standing instruction), so all of them are suppressed -- which
means the German team's first edition would otherwise have opened on six
deportation items in a row, and the recorded-votes section would have carried
nothing else at all.

The rule was already repo-wide (`src/partner.py` and four other modules carry
`HIDDEN_AREAS = (11,)`); `tools/de_monitor.py` now carries it too, and the
edition PRINTS the suppressed count rather than simply rendering shorter. An
empty section says *which* kind of empty it is: "the House was quiet" and "the
standing rule removed all six" are different facts and a reader acts
differently on each.

Worth the German team knowing when they review the taxonomy: this is not a
sign the German terms are over-broad. The migration terms are working exactly
as written. It is a sign that migration is a very large share of what the
Bundestag transacts.

## The IP block of 24 September 2026, and the rule it bought

bundestag.de began resetting our connections **during the TLS handshake** --
CONNECTED, then errno 54, no peer certificate. DNS resolved and port 443 was
open, so it was not an outage, not routing, not the API key and not the
User-Agent: the server never got far enough to see a request. An edge block
on this machine's IP.

It followed roughly 2,000 requests to that host in one day, and one of them
was not like the others: a committee-report backfill with
`--since 2025-06-01` that pulled **1,816 documents in a single pass**. The
weekly's own window is 60 days and its recurring load is a fraction of that.

**THE RULE: backfills run from CI, paced, and are announced.** A one-off
historical sweep is the heaviest thing this project does to any source, it is
always a deliberate act rather than a scheduled one, and running it from a
laptop puts a single IP behind every request. The weekly windows are chosen
to be light; the backfills are what will get us blocked.

Five German collectors depend on that host -- de_documents, de_speeches,
de_amendments, de_committees and de_agenda. The Sunday run uses GitHub's IPs
and is probably unaffected, but that is a hope rather than a verification
while the block stands.

**The block lifted overnight on 25 September**, without a word from anyone:
both hosts answered normally again the next morning. Nothing about the rule
above changes -- an edge block that lifts by itself can return by itself, and
it left the debate packs unbuildable for a day.

## Debate packs (25 September 2026)

`tools/de_debate_pack.py` builds the German equivalent of the Westminster
pack: round-up, onside checklist, quotes and shot list for one agenda item.
The differences from Westminster are all forced by the sources, and each was
measured on sitting 96:

- **The Stenografischer Bericht carries no per-speech timecodes.** Protocol
  21/96 has four "Uhr" mentions in 858,106 characters and three are about
  voting urns, so Hansard's trick of reading a clock off each contribution
  does not exist here. Interpolating from `Beginn: 09:00 Uhr` across a
  sitting that ended at 02:15 would drift by hours.
- **The Mediathek is better than interpolation, and better than Hansard.** It
  publishes ONE VIDEO PER SPEECH with the speaker, their party and the
  wall-clock second they rose. Sitting 96 has 309 of them. So the clock times
  in a German pack are the Bundestag's own, and there is nothing to
  interpolate.
- **The speaker list therefore comes from the Mediathek, not the text.** The
  protocol DIP serves on the day is a *Vorabfassung*: sitting 96's ran TOP 7,
  8, 9, 10, 12 -- item 11 was not in it at all, while the Mediathek had the
  whole debate on video. The recording is complete on the day and the
  transcript is not, so the recording decides who spoke and the pack reports
  how many of them the protocol carries the words of.
- **Footage is LINKED, never downloaded.** The Westminster pack downloads
  under the Parliamentary Recording Unit's terms. The Bundestag's terms are
  its own and nobody here has read them, so this pack links to their player
  and stops. That is a decision for whoever reads the licence, and it belongs
  with the open question above.

Building it turned up a recall bug in the SPEECHES COLLECTOR, not just the
packs: `Michael Brand (Fulda) (CDU/CSU):` -- a constituency printed to tell
two members of the same name apart -- and `Karl-Josef Laumann, Minister
(Nordrhein-\nWestfalen):`, a Land minister speaking for the Bundesrat with
the Land name hyphenated across a line break. Neither matched, so the
speeches were dropped silently: five headings in protocol 21/96, one of them
the lead signatory of the motion being debated. Fixed in `src/de_protocol.py`,
which is where the parser now lives so the packs and the collector share one
copy. **Protocols read before 25 September were parsed without the fix**, so
past speeches by members whose heading takes either form are still missing
from the store.

## If DIP is ever refused us (surveyed 26 September 2026)

We are NOT blocked today: `src/dip.py` reads the key the Bundestag
publishes as an example in its own spec, and that works. The survey below
is a fallback, and the answer is that one exists but is worse.

**Only DIP needs a key at all.** Everything else the German monitor reads is
keyless already: abgeordnetenwatch (votes, members, profiles), dserver
(Drucksachen), `www.bundestag.de` (the Tagesordnung and the Mediathek) and
epetitionen. What DIP carries is two layers: **Vorgänge**, and the
**plenary protocol text**.

**Protocols have a keyless route, in PDF only.** The list endpoint answers
plain curl with no key --
`www.bundestag.de/ajax/filterlist/de/dokumente/protokolle/plenarprotokolle/442112-442112`
-- and reports 4,656 protocols with a predictable URL per sitting:
`dserver.bundestag.de/btp/<wp>/<wp><nnn>.pdf` (21/96 is `21096.pdf`, 1.7 MB,
verified). **No XML is offered on that route**, despite the Bundestag
publishing a DTD for plenary protocols on its open-data page;
`btp/21/21096.xml` is a 404. So the fallback reverses the property this
scope doc opens by celebrating -- that Germany needs no PDF parsing at all
because DIP returns text. `pypdf` is already installed by the weekly, so it
is buildable; it is just a step down, and it should be built only if DIP
actually refuses us.

**BUILT, 26 September.** `src/de_btp.py` plus `tools/de_speeches.py
--source pdf`. Measured on protocol 21/96 against the same protocol's DIP
text: 474 speeches parsed from each, 137 distinct speakers from each of
which 136 are shared, and 464 of 474 speech bodies found VERBATIM in the
PDF text. The parser needed no change. Two things do not survive
extraction and both nearly sank it:

- **Order.** The front matter interleaves differently, so the two texts are
  not the same sequence. Anything comparing them must normalise first.
- **Hyphenation.** The Bericht is justified and breaks words freely --
  3,467 hyphen-newline splits in 21/96, where DIP's text has none. Left
  alone, `Bundesregie-\nrung` is not `Bundesregierung` and the term list
  silently under-matches: the first live run found 11 speeches on our
  ground where DIP found 14, and 13 after `dehyphenate()`. A word is
  rejoined only when the next line starts lower case, so a real compound
  keeps its hyphen.

Comparing raw prefixes, before normalising, suggested 33 of 474 bodies
matched. That number was an artefact of line breaking and is the reason to
normalise before judging any two renderings of the same document.

**Vorgänge have no keyless equivalent.** The only other route to them is
scraping DIP's own web interface, which is the same service without the
API. That is a bigger terms-of-use exposure than using the published
example key, not a smaller one.

**MdB-Stammdaten: TAKEN, 26 September.** `tools/de_stammdaten.py` ->
`de_mdb` and `de_mdb_terms`. 4,614 members, 13,046 terms, Wahlperioden 1 to
21, keyless. Deeper history than abgeordnetenwatch, and the right source
when a German 5CA needs a member who left before the current Wahlperiode.

It also answers the parser question from the day before. **532 members
carry an ORTSZUSATZ** -- the constituency the Bericht prints to tell two
members apart -- and in the current Wahlperiode alone **26 surnames are
held by more than one sitting member**, Schmidt by eight of them and Müller
by six. That is why "Michael Brand (Fulda)" is written that way, and this
is the authoritative list of who is written that way.

Two traps in the file. A member can have SEVERAL names, recorded with
HISTORIE_VON/BIS -- 434 name elements across 400 members in the sample --
so the current one is the one with no HISTORIE_BIS, and taking the first
would give some members the name they were elected under decades ago. And
ORTSZUSATZ arrives as `(Fulda)`, brackets included, which are stripped so
the value compares with what a parser pulled out of a heading.

**RELIGION is in the file and is not stored.** It is special category data,
holding it is not necessary for anything this monitor does, and a public
register being the source does not make it ours to keep. The omission is
named in `src/db.py` and in the tool, so it reads as a decision rather than
an oversight.

## Verifying the taxonomy (26 September 2026)

Measured against everything the German store holds, rather than reasoned
about. The headline: **the taxonomy behaves well, and the thin areas are
the window, not the words.**

| | |
|---|---|
| Rows the taxonomy REJECTED, across committee reports, divisions, petitions, judgments and amendments | 2,172 |
| Of those, carrying an obvious term for one of our areas | 14 |
| Of those 14, in an area we campaign on | **0** — all fourteen are migration |

Migration is deliberately sparse: area 11's own note says its terms "exist
to file items correctly rather than to raise them", and it is hidden on
every surface. `Migration` is in `exclusions_global` and `Flüchtling` is
not in the file at all. So the one place recall is loose is the one place
nothing is shown.

Precision reads correctly by eye on the broad sweeps. Every one of the
twelve areas yields something — none is dead — and migration is 249 of
about 620 matches, still roughly 40%, still the Bundestag's own volume
rather than loose terms.

**The thin areas are not a vocabulary problem.** Assisted dying matched 2
and conversion practices 3, which looks like a gap in two flagship areas.
It is not: DIP holds **15 Sterbehilfe and 9 Konversionstherapie Vorgänge
and we hold none of them**, because they are dated 2020 to 2022 and
`de_documents` sweeps a 120-day window. Both terms are tier 1 and both are
in the 131 that drive the sweep. Germany argued about assisted dying before
our corpus begins. A paced historical backfill would collect them, under
the rule above.

**What this does NOT establish.** The probe list used to test recall was
written from the same understanding that produced the taxonomy, so it
cannot find a term neither of them knows: measuring behaviour is not the
same test as reading the words, and only the second finds a blind spot the
two share. The Vorgänge corpus compounds it -- those rows are fetched BY
the terms, so they structurally cannot show the terms are complete, which
is exactly what `--mode window` would settle.

So "TAXONOMY v0.4 UNVERIFIED" stays on the face of every German surface.
The question is now narrower than it was: not "is this taxonomy any good",
which has an evidenced answer, but "does a German reader agree these 131
tier-1 terms are the words the Bundestag uses?"

## Organ donation is in scope for Germany (26 September 2026)

Christopher: "check we are covering Organspendern and Organspende." We were
not. No area claimed organ donation, and 154 of the 156 organ-donation
Vorgänge in DIP were missed, including the opt-out Transplantationsgesetz
debated on 24 September. It now sits in area 2 (end of life), because what
is contested is consent at death and the definition of death; organ
trafficking went to area 12. 156 of 156 now match.

**Covering an area takes two layers, and the first fix only did one.** The
taxonomy decides what is a candidate; the judge decides what reaches the
edition. With the terms added, all fourteen speeches of the 24 September
debate were tagged -- and the German judge scored every one 0 or 1,
"outside CitizenGO's campaign scope", because the area list in its prompt
did not name organ donation. They were tagged and invisible. The German
prompt now names it (Germany only; the UK judge is unchanged), the fifteen
rows were re-scored, and they now sit at 2 and 3. A test fails if the
taxonomy and the judge disagree about this area again.

The debate is also a check on this week's parser fixes: two of its fourteen
speeches are only in the store because of them -- Karl-Josef Laumann, the
Land minister speaking for the Bundesrat, and Michael Brand, printed as
"Michael Brand (Fulda)".

## The shared country frameworks (16 October 2026, branch de-ca-gaps)

Germany now reads into the frameworks built for the new countries, through a
reader adapter (`src/editions/de.py`); the German edition is still
`tools/de_monitor.py`'s own.

- Same-day vote briefs for Bundestag recorded votes: daily (abgeordnetenwatch's
  newest votes, sorted by date; the morning's vote was listed by midday on 16
  October) and after the Sunday weekly. Ledger `data/vote-briefs/de.json`.
- Daily sweep: DIP's Vorgänge dated in the window (one paged query) and the
  Bundestag's agenda (`src/agendas/de.py`): the plenary "Tagesordnung komplett"
  PDFs for the coming sitting week and the next, and the committees' sittings,
  dated by the sitting date in their titles. (`de_agenda`, the edition's own
  table, still stores the feed's publication stamp as `date`; the edition's
  week ahead reads that table unchanged.)
- Review window: built, off with the other editions.
- Member intelligence: every committee's and sub-body's members from the
  Bundestag's own committee pages (the members fragment each page loads,
  allowed by robots.txt). The Bundestag publishes neither committee seats nor
  Nebentätigkeiten as data (MdB-Stammdaten has neither; the biography XML is
  under /xml/, disallowed). abgeordnetenwatch's sidejobs are data (CC0); its
  API is read under the written permission of 16 October 2026 (votes,
  profiles, daily vote briefs); sidejobs are read since 19 October 2026 by
  Chris's decision (4,681 rows for 615 members of this term on that day;
  `DE_SIDEJOBS=0` switches them off). The profiles also list each member's
  co-signed motions and bills on our ground (de_authorship, the analogue of
  the UK's EDM signatures) and their Anfragen, and a party line DERIVED from
  each roll call by the listed Fraktion (src/party_line.py).
- Member profiles: `profiles/de/`, this term's members (a mandate id is per
  term), positions labelled with the Fraktion as stored (X6), committee seats
  flagged on our ground by name (config/member-intel-groups.yaml, the German
  rows PROPOSED for Chris).

## Still open

- **Who reads the terms of use** at `dip.bundestag.de/über-dip/nutzungsbedingungen`
  before the German weekly starts running unattended.
- **The German team's corrections to the taxonomy.** Christopher checked and
  signed off v0.5 on 29 September 2026, so the draft warning came off every
  German surface. They now say who signed it off and that the German team may
  still refine it (`TAXONOMY_STATUS` in `tools/de_monitor.py`). The German
  team's changes go into `docs/keyword-taxonomy-de.md` and are then regenerated.

## Government consultations and publications (gov_docs, 16 October 2026)

UK parity for "government consultations and publications": `src/gov_doc_sources/de.py`, run by `tools/country_gov_docs.py de` into `gov_docs`. Germany has no edition adapter, so the module names its taxonomy (`TAXONOMIES = (("taxonomy-de.yaml", "de"),)`). No source needs a key; none is a documented API, so robots.txt is asked for every URL at run time.

Sources used:

- **BMJV legislative procedures** (www.bmjv.de; www.bmj.de now redirects there). The ministry's own RSS feed `/SiteGlobals/Functions/RSSNewsfeed/DE/RSSNewsfeed/RSSNewsfeedGesetzgebungsverfahren.xml` (RSS 2.0, 80 procedures, newest change first) and its press releases feed `RSSNewsfeedPressemitteilungen.xml` (100 items). Each procedure in the window has its page read (`/SharedDocs/Gesetzgebungsverfahren/DE/...`, at most 30 a run) for its status ('Entwurf' or 'Gesetz'), its latest stage (Referentenentwurf, Verordnungsentwurf, Regierungsentwurf, parlamentarisches Verfahren, Gesetz beschlossen) and its summary. The procedure page does not print the deadline for statements; the press release announcing a Referentenentwurf does ("Die interessierten Kreise haben nun Gelegenheit, bis zum 06.11.2026 Stellung zu nehmen") and links the procedure page, so press releases in the window that mention a draft are read (at most 15) and the deadline attached to the procedure.
- **BMBFSFJ** (www.bmbfsfj.bund.de, the family ministry; www.bmfsfj.de redirects). The 'Gesetze' listing `/bmbfsfj/ministerium/gesetze` (newest first; tagline Gesetzgebungsvorhaben, Gesetzgebungsvorgang or Gesetz; no dates), each of its ten items' pages read for its date; and two RSS feeds, Pressemitteilungen (`/service/rss/bmbfsfj/111102/feed.rss`) and Aktuelle Meldungen (`/108854/feed.rss`). The ministry also lists every published Stellungnahme (`/gesetze/gesetze-stellungnahmen`, 1,318), not read: it lists statements, not drafts.
- **BMG** (www.bundesgesundheitsministerium.de). 'Gesetze und Verordnungen' (`/service/gesetze-und-verordnungen`, the latest ten procedures with dates), each detail page in the window read for its category ('Laufendes Verfahren', 'Gesetz', 'Verordnung') and latest stage ("Referentenentwurf: 03.07.2026", "Bundestag, 2./3. Lesung: 15.10.2026"); and `/pressemitteilungen.xml` (RSS, 217 items back to 2022).
- **Bundesregierung** (www.bundesregierung.de). RSS feeds `/service/rss/breg-de/1151246/feed.xml` (Artikel, explanations of cabinet decisions) and `/1151244/feed.xml` (Pressemitteilungen), 20 items each, about three weeks: enough for a weekly run.

Doc types: a procedure still in draft is a `bill_draft` (`regulation_draft` for a Verordnung), its stage in `status`; once its page says Gesetz or Verordnung (in force) it is `law` / `regulation`. Press releases are `press_release`, the Bundesregierung's articles and the BMBFSFJ's Meldungen `publication`. A closing date is set only where the ministry prints one (BMJV press releases; any page read that says "bis zum ... Stellung"). BMBFSFJ and BMG pages publish none.

robots.txt, read 16 October 2026:

- www.bmjv.de (and www.bmj.de): `Disallow: /SiteGlobals/`, `Disallow: /DE/Service/`, but `Allow: /SiteGlobals/Functions/RSSNewsfeed/`. The feeds are allowed; the procedure search forms under `/SiteGlobals/Forms/Gesetzgebungsverfahrensuche/` are disallowed and not used. `/SharedDocs/` is allowed.
- www.bmbfsfj.bund.de: `User-agent: *` / `Disallow:` (empty: everything allowed).
- www.bundesgesundheitsministerium.de: `Allow: /`, with `Disallow: /*?id=*`, `/*cHash`, `/*tx_form_formframework`, `/*tx_solr` and `/typo3/`; none touches the listing, the detail pages or the feeds.
- www.bundesregierung.de: no group for `*` or for our agent; only named crawlers (AhrefsBot, SemrushBot, YandexBot and others) are disallowed.

Routes tried that were not used: the BMJV procedure search (`/SiteGlobals/Forms/...`, disallowed by robots.txt; the RSS feed carries the same procedures); the BMJV's RSS overview page `/DE/presse/newsletter/rssnewsfeed/rss_node.html` (read once to find the feeds). The Referentenentwurf PDFs (which also print the deadline) are not read: the press release carries it in text.

Measured, live run of 16 October 2026 against a scratch store (`.probe/scratch-de.db`, about 45 s of fetching): BMJV 26 listed in the window (19 press releases, 7 procedures), 2 on our ground; 4 procedures carried a deadline from their press release (6 November, 30 October twice, 23 October), 1 of them on our ground. BMBFSFJ 44 listed, 1 on our ground. BMG 14 listed, 0. Bundesregierung 40 listed, 0. In all 124 listed, 3 on our ground, no gaps; 1 open deadline row.

Examples:

- "Gesetz zur weiteren Verbesserung des Schutzes bei häuslicher Gewalt", `bill_draft`, BMJV, status "Entwurf; Referentenentwurf", closes 30 October 2026 (area 5).
- "Weiterer Gesetzentwurf zum Schutz bei häuslicher Gewalt: Neue Regeln für die Lösung aus einem gemeinsamen Mietvertrag und für den Schutz von Angehörigen", `press_release`, BMJV, 5 October 2026 (area 5).
- "Ministerin Prien wirbt in Brüssel für gemeinsame europäische Regeln zum Schutz von Kindern und Jugendlichen im Netz", `press_release`, BMBFSFJ, 16 July 2026 (area 7).

Just outside the window on 16 October: BMG's Suizidpräventionsgesetz Referentenentwurf of 3 July 2026 (the listing's date); it would have been a `bill_draft` on our ground with no deadline printed.

## Parity for the leaders: Verordnungen and the questions page (23 October 2026, branch `leaders-pq-secleg-de`)

Chris, 23 October 2026: bring Germany to the UK's "Written questions and government answers" and "Secondary legislation with scrutiny stages", per the UK Parity audit of 21 October.

**Before.** Secondary legislation: `sec_leg` held nothing for Germany (the `dip` source mirrored only the Rechtsverordnungen the document layer's title search had found: one, outside the year's window; "0 in the window"), and the edition's "Secondary legislation" table listed `de_vorgaenge` rows by stage word only. Questions: 441 answers in `pq_answers`, but the questions page (`partner_site/de/questions.html`) showed each Bundestag question from `de_vorgaenge` as unanswered and listed its answer again as a separate row (87 rows in six months, 37 of them duplicates).

**After.**
- `src/secondary_leg_sources/de.py`, source `dip`: every Vorgang of type Rechtsverordnung dated in the year is listed from DIP (`/vorgang?f.vorgangstyp=Rechtsverordnung`, guarded client, 100 a page), classified on its title, abstract and DIP's descriptors under the made-regulation gate (tier 1 or watched), and each kept one's positions (`/vorgangsposition`) give laid (Bundesrat or Bundestag, with the Drucksache, the ministry and the committees), the committees' recommendations, a Land's Plenarantrag, the plenary's consent ("Zustimmung", "Zustimmung/Änderungen": the Maßgabe procedure, verbatim) or refusal, and promulgation (ausgefertigt, verkündet in the BGBl, as the final instrument). No scrutiny deadline: none is printed as a date. `SL.got(listed=...)` lets the coverage line count what was read, not only what was kept.
- `tools/de_monitor.py`: the countdown edition carries the UK-style block (`src/country_countdown.secondary_leg_block`) after the publications, replacing the older Reference table when it prints, and the coverage notes carry the secondary legislation line.
- `src/country_home.question_rows` (minimal hook): a Bundestag question is joined to its `pq_answers` row on the Vorgang id, so it carries the answer, the ministry and the asker once.

**Measured on a copy of store f71c0c8b0384 (dry run, nothing published).** DIP: 110 Rechtsverordnungen dated since 23 October 2025 (two requests), 0 on our ground: the only matches were migration (area 11, never shown: the Ukraine residence orders, the Aufenthaltsverordnung) and tier 2 (Kindergeld data exchange), which the gate keeps out, so the block stays empty this week and the coverage line says "111 in the window, 0 on our ground". Questions page: 87 rows (50 answered, 37 duplicates shown unanswered) became 52 rows, 51 answered.

## Constituencies: the 299 Wahlkreise and their history (29 October 2026, branch `de-constituencies`)

Chris, 29 October 2026: "fill all gaps we can": the UK's Constituencies page for Germany, as Canada's, Australia's and Brazil's.

- `/de/constituencies.html` (src/de_constituencies.py): the 299 Wahlkreise of 2025 on the map, coloured by the party that won the first vote, by the second-vote leader or by the majority; Land tabs; the hemicycle of Wahlkreise by winner with the 23 that took no seat drawn open (Zweitstimmendeckung, the 2023 reform); the sitting members by the Wahlkreis each won or stood in (de_members, with profile links); search and the sortable table.
- `/de/constituencies/<nnn-name>.html`: each Wahlkreis's results under the same name back to 1949, whatever its number then (linked by name as Canada's are; Chris, 29 October 2026: "Yes, link by name like Canada") (first and second votes by party, majority, turnout), the first-vote winner each time (2025: the Bundeswahlleiterin's members file; 1953-2021: the Bundestag's register, de_mdb_terms, by Wahlperiode and number; 1949's numbers were the Länder's own and are not joined), the change on 2021 as the Bundeswahlleiterin recalculated it onto 2025's lines, and whether 2025's winner took the seat.
- Data: tools/pull_de_seat_results.py (src/de_seat_results.py), three files from www.bundeswahlleiterin.de (robots.txt a 404): btw_kerg.zip (every election to 2021, 2 MB), the 2025 kerg2.csv and gewaehlte_02.xml; read once per election, not archived, 2.5 s apart; tables de_seat_areas, de_seat_results (parties with 0.5% of a vote or more), de_seat_list, de_seat_events. Only names, parties and votes are kept, never the members file's birth year, birthplace, residence or occupation.
- Boundaries: data/geo/de-wk.geojson, the Bundeswahlleiterin's generalised 2025 Wahlkreise in WGS84, by tools/fetch_boundaries.py --de (505 KB).
- Licence: Datenlizenz Deutschland – Namensnennung – 2.0 for the results and the boundaries ("© Geobasis-DE / BKG 2024"), credited on every page.
- Limits: the Wahlkreise are redrawn before most elections. A page's history follows the name back to the first election where no Wahlkreis, or more than one, bore it; each older result is on that election's boundaries and names the number it had then ("then Wahlkreis 93"), since a redraw that kept the name may have moved the area. The 2025 renumbering had left 192 Wahlkreise with only 2025 under the same number and name; 184 of those kept their name and now have their history (Köln I: 93 until 2021, 92 since). The 23 winners without a seat are named by party only: the candidates' file the Bundeswahlleiterin published was withdrawn on 15 September 2025.

## Answers in texts that lost their line breaks (10 December 2026)

197 of the 979 questions on our ground had no answer stored, and most failed
with "question N not found in the Drucksache". The main cause was ours: DIP's
text of many collections (mostly the 18th Wahlperiode, 2013-17) has no line
break before a question's number or its "Antwort des ..." line, and the reader
looked for both at the start of a line. `unglue` puts them back, taking a
number only where it is the next one due. Where DIP's own number is wrong (it
says 56, the Drucksache prints 50), the question is the one in the document by
that asker, answered by that answerer; two such stay a gap.

A second cause: the Plenarprotokolle of the 17th Wahlperiode print a written
answer in an Anlage as "Antwort des ... auf die Frage der Abgeordneten ...
(Drucksache x/y, Frage n)", a layout the reader did not know
(`frage_from_anlage`).

A trial over the 197 read 169 answers in full. 25 have a question and no
separate answer to read (answered orally in the Fragestunde, where DIP gives
no XML for the early 17th Wahlperiode, or answered with another member's
question), which is stored as such; 3 stay unreadable.
