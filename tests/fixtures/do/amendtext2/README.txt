Dominican Republic amendment-text samples, round 2 (src/amendtext_do.py)
Fetched 2026-11-17 on the Mac Mini through tools/do_rollcalls.make_client() (src/http.py),
text by amendtext_do.pdf_pages_text, from a temporary clone; the live store untouched.
All texts are whole (each under 700 KB). PDFs not committed.

1. "acta N heads 0 vote(s) numbered N" (35 votes, 32 of them 2020)
   acta-130996-123453.txt  cd/14837, 2020-11-18, session 130996 (periodoId 2760), votación 034.
     Acta 29, 12 pages. Votes are headed "Votación 034 de manos levantadas" (show of hands:
     033-036), so HEAD (a bare "Votación NNN" line) finds none. The motion begins "(Se continúa
     la numeración del archivo de votación iniciado en la sesión ordinaria No. 28 de este día)".
   acta-131158-156239.txt  cd/17917, 2022-07-25, session 131158 (periodoId 2760), votación 018.
     The listing for session 51 carries "Acta 50 del lunes 25 de julio de 2022" (the sister
     sitting of the same day), whose votes run 001-012 only. The motion again says the
     numbering continues from session 50; vote 018 is session 51's and its own acta is not
     in this listing. Headings here are the usual "Votación NNN".
   So: accept "Votación NNN de manos levantadas" (and anything after the number), and when
   a motion says it continues another sitting's numbering, the acta in the listing may be
   the other sitting's: check its "ACTA NO." against the session number before matching.

2. "no modification text before it" (65 votes)
   acta-134507-254217.txt  session 134507, 2026-06-03, Acta 24:
     votación 010 (cd/22328) and 015 (cd/22305). The text IS there, just before:
     "Por Secretaría se dio lectura a la propuesta de modificación presentada por la diputada
     Fanny Selinés Méndez Simonó. A saber: • ... (sic)" then a line by the president, then the
     vote ("Sometidas a votación las modificaciones propuestas por la diputada ..., leídas
     por Secretaría"). Same for 015 (Julio Emil Durán Rodríguez). The reader should take the
     nearest "Por Secretaría se dio lectura a la propuesta de modificación presentada por
     <proposer>. A saber:" block before the vote, skipping chair lines.
   acta-134509-254602.txt  session 134509, 2026-06-09, Acta 26, votación 004 (cd/22335):
     modifications by Eduviges María Bautista Gomera to the "septuagésimo quinto grupo" of
     internal resolutions (point 9.3.1, RETOMADO). No reading of them appears before the vote;
     the text may genuinely be absent from the acta (a group vote).

3. Listings with no "Acta" document (acta_doc finds none)
   documentos-132174.json  2022-10-26: "Minuta sesión 16 ..." (a Minuta, not an Acta)
   documentos-133354.json  2024-09-18: "Minuta acta 11 ..."
   documentos-133492.json  2026-03-24: only "Debates de la sesión 08 ..." (no acta yet)
   documentos-*.json for the four sessions above are included too.
