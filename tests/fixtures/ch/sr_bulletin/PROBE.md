# Staenderat per-member votes, spring 2014 to winter 2021: probe (13 November 2026)

Research probe only (30 requests, 2 s apart, UA "parl-monitor research probe").
Nothing collected or stored.

## Answer

The Staenderat publishes one **PDF Abstimmungsprotokoll per name-list vote**,
from the Fruehjahrssession 2014 on:

    https://www.parlament.ch/poly/AbstimmungSR/<leg>/out/Abstimmung_<leg>_<VoteId>.pdf

* `<leg>` is the legislature the vote falls in (49 = to HS15, 50 = WS15 to HS19,
  51 = WS19 to WS23). The wrong legislature 404s (`49/.../Abstimmung_49_1113.pdf`
  404, `50/.../Abstimmung_50_1113.pdf` 200).
* `<VoteId>` is the Staenderat's own "Erfassung-Nr.", one running sequence
  that does **not** reset per legislature (FS14 25-164, WS15 1111-1226,
  SoSe19 2879-3021, WS21 4737-4933, FS22 4942-5052). It is unrelated to the
  Nationalrat's OData Vote IDs.
* The same PDFs continue after the xlsx sheets start (`Abstimmung_51_4942.pdf`,
  FS22, 200), so the PDFs could also cross-check the xlsx years.

## Discovery: OData Transcript, not a listing page

`ws.parlament.ch/odata.svc` has **no** Staenderat Vote/Voting rows (Vote and
Voting have no council field; NR only, as tools/ch_rollcalls.py already says).
But the **Transcript** entity (Amtliches Bulletin) carries the SR vote IDs:

    Transcript?$filter=Language eq 'DE' and MeetingCouncilAbbreviation eq 'S'
      and VoteId ne null and IdSession eq '<sessionId>'
      &$select=ID,VoteId,Text,MeetingDate,VoteBusinessNumber,IdSession&$format=json

(`IdSession` is a string there: `eq 5004` is a 400, `eq '5004'` works.)
Each row is one vote's result block: `VoteId`, `VoteBusinessNumber`
(e.g. 20100467 = 10.467), `MeetingDate`, and `Text` with the totals. **A PDF
exists only when `Text` contains `[NAM]`** (name list published):

| Session | SR votes in transcript | `[NAM]` | 
|---|---|---|
| FS14 (4912) | 127 | 43 |
| WS15 (5001) | 104 | 46 |
| FS17 (5007) | 105 | 50 |
| SoSe19 (5018) | 130 | 54 |
| WS19 (5101) | 128 | 57 |
| HS20 (5105) | 272 | 107 |
| WS21 (5112) | 181 | 68 |
| FS22 (5113) | 96 | 96 (all published from FS22) |

Tested: `[NAM]` votes 38, 747, 1113, 2882, 4737 -> 200; non-`[NAM]` votes 39, 4743 -> 404;
ID gaps 30, 4739 -> 404. Whole range 3 March 2014 to 31 January 2022:
**4,154 SR votes, 1,821 with `[NAM]`** (`$inlinecount`, filter
`substringof('[NAM]',Text)`), i.e. about 45-70 PDFs a session, ~1,800 requests
for a full backfill. Before 2022 the SR named only final votes, overall votes,
Ausgabenbremse votes and votes on request (Art. 44a GRS), so most
amendment votes have totals only.

Session IDs come from `Session` (4912 FS14 ... 4920 HS15, 5001 WS15 ... 5019 HS19,
5101 WS19 ... 5112 WS21; note 5102 and 5103 are both "FS 20", the broken-off
Covid session).

## File content

One page, trilingual. Header: business number with draft (`10.467-1`), titles DE/FR/IT,
`Gegenstand / Objet du vote` (e.g. Vote final, Vote sur l'ensemble, Art. 1 plus
"Abstimmung nach der Regel über die Ausgabenbremse"), timestamp, then two
columns of `Lastname Firstname <sym> <canton>`, where the symbols are
`+` Ja, `-` Nein, `=` Enthaltung, `E` entschuldigt (Art. 44a Abs. 6 GRS),
`0` nicht teilgenommen, `P` president does not vote. Then the totals legend,
"Bedeutung Ja/Nein", and footer `Ref. : Erfassung-Nr. : <VoteId>` and
`identif. : <leg>.<session> / <timestamp>` (e.g. `50.18`).

* **Names and canton only, no PersonNumber.** Match `LastName FirstName` +
  canton against MemberCouncilHistory (`CouncilAbbreviation eq 'SR'`; 'S' returns
  nothing), saved here as member_council_history_sr.json.gz: one request, 202
  mandate rows, 101 persons, every SR mandate since 1 January 2014. Against it,
  all 46 names in each of the five PDFs here match exactly on name + canton,
  except one wrapped name (below).
* Text extracts cleanly with pypdf (`extract_text()`), two members per line,
  pattern `<name> <sym> <canton>`. A long name wraps across lines:
  `'Gmür-'`, `'Schönenberger'`, `'Andrea + LU Stark Jakob + TG'` (3671, 4737),
  so join preceding name-only lines. (The first version of this note said a
  canton is clipped, "+ G"; that was my own print truncation, not the PDF.)
* 2014-early 2015 files are ~15 KB; from WS15 ~510-580 KB (embedded fonts).

## Coverage and refusals

* First: FS14 (3 March 2014, VoteId 27 is the first SR vote in transcripts;
  first PDF found 38, 5 March 2014). The site's own table says the same:
  "Abstimmungsprotokolle im Amtlichen Bulletin ... ab Frühjahrssession 2014",
  OWS "ab Frühjahrssession 2014", Excel "ab Frühjahrssession 2022".
  Before 2014 only six ad-hoc name votes (2002-2012), listed on the page.
* Last needed: WS21 (VoteId max 4933); FS22 onward is in the xlsx.
* `https://www.parlament.ch/de/ratsbetrieb/abstimmungen/abstimmung-sr` is a 404
  (SharePoint not-found). The overview is `/de/ratsbetrieb/abstimmungen`
  (saved here as abstimmungen_de.html.gz); it has no per-vote SR links.
* Directory listings `poly/AbstimmungSR/50/out/` and `51/out/` answer 200
  with an F5 "Request Rejected" page; individual files are served.
* robots.txt disallows only `/_layouts/`, `/_vti_bin/`, `/_catalogs/`,
  `/publish/`; `/poly/` is allowed.
* A non-existent PDF is a 404 with an empty body; the guessed
  `vote_<leg>_<id>.pdf` spelling is a 404.

## Files here

* `Abstimmung_49_747.pdf` - FS15, 20 March 2015, 10.467 Konsumkredit, Vote final (31:11:1)
* `Abstimmung_50_2882.pdf` - SoSe19, 3 June 2019, 18.047 KVG Zulassung, Vote sur l'ensemble
* `Abstimmung_50_1851.pdf` - FS17, 27 February 2017, 16.486
* `Abstimmung_51_3671.pdf` - HS20, 7 September 2020, 20.055
* `Abstimmung_51_4737.pdf` - WS21, 29 November 2021, 21.035 Art. 1, Ausgabenbremse
* `transcript_sr_votes_5112.json.gz` - the discovery listing: OData Transcript, all SR vote rows of WS21 (181, 68 `[NAM]`)
* `transcript_sr_votes_5101.json.gz` - discovery listing for WS19 (session 5101, first of legislature 51): 128 SR vote rows, 57 `[NAM]`
* `member_council_history_sr.json.gz` - MemberCouncilHistory, SR mandates since 2014 (202 rows)
* `abstimmungen_de.html.gz` - www.parlament.ch/de/ratsbetrieb/abstimmungen (format/coverage table)
