Dominican Republic Actas where tools/do_chamber.acta_turns finds few or no member turns.
Fetched 2026-11-17 on the Mac Mini through tools/do_rollcalls.make_client() (src/http.py),
text by src/amendtext_do.pdf_pages_text. PDFs not committed.

Store (do_record_reads, speeches, 17 Nov 2026):
  kind     period   sittings  contributions  avg   zero  on our ground  avg chars read
  acta     2020-24      366        3232       8.8    73       121          12,131
  acta     2024-28      158        1765      11.2    34        57          13,403
  debates  2020-24        1          24      24.0     0         0          27,973
  debates  2024-28       14         348      24.9     1        14          37,569
An acta of 100-200 pages (300-600k chars) yields about 12k chars of speech.

Samples (acta_turns on origin/main 1ba0f3d9+, non-chair = what process() keeps):
  acta-133491-247434.txt  2026-03-18, Extraordinaria 2h21, 94 pp: 24 turns, 0 non-chair
  acta-133483-244999.txt  2026-01-12, Extraordinaria 2h39, 18 pp: 3 turns, 0 non-chair
                          (a short acta for a long sitting; may simply record little)
  acta-133427-233710.txt  2025-07-09, Ordinaria 3h42, 192 pp: 40 turns, 12 non-chair;
                          the index lists many more member speakers (pp. 115-131)

Intros _INTRO misses (verbatim, acta 233710, pypdf spacing kept):
  "... diputado  Gregorio Domínguez Domínguez  quien expuso lo tr anscrito a continuación :  “"
  "... el proponente de la iniciativa, d iputado Franklin Ramírez de los  Santos quien manifestó :  “"
  "Ahora intervino en los debates el d iputado Charles Noel Mariotti Paz quien señaló lo siguiente:   “"
Matched: "De su lado la diputada Nurca Nieves Luciano Jiménez de Galván expresó:  “"
So: el/la is optional; "quien <verb>" and multi-word verb phrases ("lo siguiente",
"lo transcrito a continuación") come before the colon. The acta's index (first pages)
lists each speaker per agenda point with a page, a cross-check for recall.
