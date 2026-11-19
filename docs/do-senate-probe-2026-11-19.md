# Dominican Senate vote probe, 19 November 2026

One-off, read-only probe. All fetching ran from the Mac Mini in
`~/runner/tmp/do-senate-probe` (outside the runner clone, store untouched),
UA `parl-monitor/1.0 (CitizenGO parliamentary monitor)`, 2 s between requests.
`www.senadord.gob.do` was not contacted at all (it blocks AI crawlers and asks
for a 120 s crawl delay).

Fixtures: `tests/fixtures/do/senate/` (PDF, `pdftotext -layout` .txt, DSpace
item JSON and bitstream JSON for each acta, plus the list of acta collections).

| File stem | Acta | Sitting | Why it is here |
|---|---|---|---|
| 2025-07-10-0059 | 0059 | Thu 10 Jul 2025, ordinaria | Código Penal (Iniciativa 00437-2025) first discussion |
| 2025-07-21-0063 | 0063 | Mon 21 Jul 2025, extraordinaria | Código Penal second discussion (117 electronic votes, article by article) |
| 2025-07-22-0064 | 0064 | Tue 22 Jul 2025, ordinaria | An ordinary 2025 sitting |
| 2026-07-22-0126 | 0126 | Wed 22 Jul 2026, ordinaria | Código Penal modifications (Iniciativa 01717-2026) first discussion, 25 of 28 |
| 2026-07-22-0127 | 0127 | Wed 22 Jul 2026, extraordinaria (same evening) | The same bill, second discussion, 25 of 28: the final vote |

## Task A: the actas

### How a vote is written

Every vote is an indented boxed paragraph of a fixed shape:

> Votación electrónica NNN. Sometida a votación [la Iniciativa núm. NNNNN-YYYY |
> la propuesta de ... a la Iniciativa núm. ...], [title]. N votos a favor, M
> senadores presentes para esta votación. [Aprobada | Aprobado en primera/segunda
> discusión | Rechazada la propuesta de modificación]. Votación adjunta al acta.

Exact quotes:

- 0127, final Código Penal vote: "Votación electrónica 002. Sometida a votación
  la Iniciativa núm. Iniciativa núm. 01717-2026, Proyecto de ley que modifica
  varias disposiciones de la Ley Orgánica que instituye el Código Penal de la
  República Dominicana núm. 74-25, del 3 de agosto de 2025. 25 votos a favor,
  28 senadores presentes para esta votación. Aprobada en segunda discusión.
  Votación adjunta al acta." (The doubled "Iniciativa núm." is in the source.)
- 0126, first discussion: "Votación electrónica 012. ... 25 votos a favor, 28
  senadores presentes para esta votación. Aprobado en primera discusión con sus
  modificaciones. Votación adjunta al acta." followed by the president saying
  "Aprobado con veinticinco síes y tres noes."
- 0059, 2025 first discussion: "Votación electrónica 003. Sometida a votación la
  Iniciativa núm. 00437-2025, Título modificado: Ley orgánica que instituye el
  Código Penal de la República Dominicana. ... 23 votos a favor, 23 senadores
  presentes para esta votación. Aprobada a unanimidad en primera discusión."
- 0063, 2025 second discussion: "Votación electrónica 117. Sometida a votación en
  segunda discusión con las modificaciones aprobadas la Iniciativa núm.
  00437-2025 ... 28 votos a favor, 28 senadores presentes para esta votación.
  Aprobado a unanimidad en segunda discusión."
- 0063, a rejected amendment: "... 10 votos a favor, 29 senadores presentes para
  esta votación. Rechazada la propuesta de modificación."

Only two numbers are recorded: votes in favour and senators present for that
vote. There is no "en contra" or "abstención" count. "Present minus in favour"
lumps against, abstained and did not press. The only source for "noes" is the
president's spoken line ("veinticinco síes y tres noes"), which is unreliable:
in 0126 he also says "Rechazada la propuesta con seis síes y veintiocho noes",
which adds up to 34 in a 32-seat chamber.

### Attendance

Per session, with names: "1. Primer pase de lista" lists "1.1 Senadores
presentes (N)" by name, then "1.2 Senadores ausentes con excusa legítima",
"1.3 ... sin excusa legítima", "1.4 Senadores incorporados después de comprobado
el quórum". "11. Pase de lista final" repeats the lists at the close.

Per vote, count only: "M senadores presentes para esta votación". This changes
from vote to vote (0126 runs from 19 to 28) and is never named.

### Named dissent

No senator is recorded by name as voting against or abstaining in any of the
five actas. There is no "razonando su voto" formula. Senators' speeches before a
vote are transcribed in full, so stated positions can be read out of the debate
(for example, in 0126 a senator says "yo no estoy en contra del código" while
backing the rejected amendments). That is speech, though, not a recorded vote.

Every vote says "Votación adjunta al acta", and the index lists "Anexos
(votaciones electrónicas)". **The published PDFs do not contain the annex.**
The last pages are only signature blocks (checked by rendering 0127's final
pages). The DSpace items carry a single ORIGINAL bitstream, the acta itself, plus
TEXT, THUMBNAIL and sometimes LICENSE bundles. So the per-senator electronic
tally exists but is not published on memoriahistorica.

### Linking a vote to an iniciativa

Each item on the order of the day has a heading such as "10.2.1 Iniciativa:
01717-2026-PLO-SE". That heading is followed by the title, proposers and a
procedural history ("Depositada el 21/07/2026. ... Aprobada en primera lectura
el 22/07/2026."). The vote box then names "la Iniciativa núm. 01717-2026". Key
on the number `NNNNN-YYYY` (suffix: PLO/SLO = primera/segunda legislatura
ordinaria, SE = Senado). Two cautions:

- Clerical errors happen. In 0126, vote 003 reads "Iniciativa núm. 01717-2026,
  Proyecto de ley que declara la provincia Azua como capital del tomate". That is
  the wrong number with the right title. Cross-check number against title.
- Section numbering is sloppy (0127 puts "10.2.1" under 10.7), and 0127's
  certification calls it "segunda legislatura" although it was the primera's
  closing day and DSpace files it under the primera.

## DSpace recipe (memoriahistorica.senadord.gob.do)

robots.txt (`User-agent: *`) disallows `/search`, `/admin/*`, `/processes`,
`/submit`, `/workspaceitems`, `/profile` and `/workflowitems`. `/server/api/...`
is not disallowed, and there is no crawl-delay.

- Community "Actas Sesiones del Senado": `3107e7f1-581e-4c21-b667-62458fa3d03a`.
  It holds 96 collections, one per legislatura (for example "2026 Primera
  Legislatura Ordinaria" = `dad1a737-0941-4a90-87a7-6c4eef725a2b`). There are no
  subcommunities. Full list in `tests/fixtures/do/senate/actas-collections.json`.
- List collections:
  `GET /server/api/core/communities/3107e7f1-581e-4c21-b667-62458fa3d03a/collections?size=100`
- List the actas in one collection:
  `GET /server/api/discover/search/objects?scope=<collection uuid>&dsoType=ITEM&size=100&page=N`.
  Read `_embedded.searchResult.page.totalElements` / `totalPages`. Collections
  are small (no more than 35), so one page usually covers one. Sorting by
  `dc.date.issued` does nothing: that field is empty. Sort client-side on
  `dc.date`.
- Item: `GET /server/api/core/items/<uuid>`. The metadata has `dc.title`
  ("Acta núm. 0126 de la sesión ordinaria ... miércoles 22 de julio de 2026"),
  `dc.date` (ISO), `dc.date.quadrennium`, `dc.format.extent`,
  `dc.identifier.uri` (handle). 2025 items also have `dc.identifier.govdoc`
  (acta number) and `local.type.session`. 2026 items lack both, so parse the
  number and session type from the title.
- PDF: `GET /server/api/core/items/<uuid>/bundles`, take the bundle named
  ORIGINAL, follow `_links.bitstreams.href`, then `.../bitstreams/<uuid>/content`.
- Counts for 2022 to 2026: **262 actas** in 16 collections (2022: 58, 2023: 49,
  2024: 56, 2025: 68, 2026: 31). 2023 looks thin (one "Segunda Legislatura
  Ordinaria" collection has 0 items, and its duplicate has 25), and 2026 Segunda
  holds only 4 so far.
- Publication lag: 0126 (22 Jul 2026) was accessioned 25 Sep 2026, about 9
  weeks later. 0064 (22 Jul 2025) was accessioned 9 Mar 2026, about 7.5 months
  later. Actas are a slow source, not a weekly one.
- Note: pdftotext prints thousands of "Syntax Warning: Invalid Font Weight"
  lines on these PDFs. Use `-q`.

## Task B: video

The official channel is YouTube `@SenadoRD` ("Canal oficial del Senado de la
República Dominicana", about 1.3k videos). Sittings are streamed live, titled
"Transmision en vivo de la sesión No. 0128, Viernes 24 de julio del 2026". The
title gives the acta number, which joins directly to DSpace. The `/streams` tab
(allowed by robots) shows only the latest 30, back to 0128 (24 Jul 2026). The
22 July 2026 streams (0126/0127) are older than that.

**Not done: no video downloaded, no frames.** YouTube's robots.txt disallows
`/youtubei/`, `/get_video`, `/get_video_info`, `/results` and
`/feeds/videos.xml`. Paging the channel past the first 30 needs `/youtubei/`,
and so does every yt-dlp download. Under the probe's robots rule both are out.
yt-dlp and ffmpeg are installed on the Mini. Playlists visible on the allowed
`/playlists` page stop at "Sesiones 2022-2023". The vote-board question
(whether the chamber screen shows names per senator) is therefore still open.
Answering it needs either an owner decision to make an exception for one video
on YouTube, or a request to the Senate's Departamento Elaboración de Actas for
the "votaciones electrónicas" annexes (Tel. 809-532-5561 ext. 5100, as printed
on every acta). The annexes would answer the name question directly.

## Verdict

From actas we get per-iniciativa totals (in favour and present), named
attendance per session, full debate text, and a reliable iniciativa key. We do
not get per-senator votes. For a CitizenGO roll call, that needs the unpublished
electronic-vote annex or the video board.
