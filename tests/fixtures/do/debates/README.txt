Dominican Republic plenary transcripts: samples for a speeches reader
Fetched 2026-11-13 through tools/do_rollcalls.make_client() (src/http.py).
Listing: https://www.diputadosrd.gob.do/sil/api/sesion/documentos?page=1&id=<sesionId>&periodoId=<pid>
PDF:     https://s-sil.camaradediputados.gob.do:8095/ReportesGenerales/VerDocumento?documentoId=<id>
Text extracted with pypdf 6.14.2, page by page. PDFs are not committed.

FINDING: only the newest sessions list a 'Debates de la sesion N ...' document.
Every older session checked (June 2026 back to July 2022, 13 sessions) lists an
'Acta N ...' (or 'Minuta Acta' / 'Minuta sesion') in that slot instead: the Debates
transcript appears to be replaced once the Acta is published. The Acta is also
verbatim, but with a long index up front (the first 6 pages here are the index) and
the speeches later, so the 2025 and 2022 samples are Actas, and a second 2026
Debates (session 16) is added so the reader has two of each.

Session 134550  2026-10-28  00017-2026-SLO  period 2024-2028 (periodoId 2761)
  transcript: Debates, documentoId 266073, 94 pages, 650457 bytes PDF
  pages kept: 1, 2, 3, 4, 5, 6, 48, 49
  documents listed:
    - Debates de la sesión 17 del miércoles 28 de octubre de 2026
    - Votaciones verificadas sesión 17 del miércoles 28 de octubre de 2026
    - Sesión 17 del miércoles 28 de octubre de 2026
    - SESIÓN ORDINARIA NO.00017, MIÉRCOLES 28 DE OCTUBRE DE 2026, 10.00 AM
  speaker heading lines matched (whole text): 160; first 5 distinct, verbatim:
    Diputado presidente Alfredo Pacheco Osoria:
    Diputado presidente Alfredo Pacheco Os oria:
    Diputado Amado Antonio Díaz Jiménez:
    Diputado Rafael Augusto Castillo Casado:
    Diputada Ydenia Doñé Tiburcio:

Session 134549  2026-10-21  00016-2026-SLO  period 2024-2028 (periodoId 2761)
  transcript: Debates, documentoId 265592, 81 pages, 558047 bytes PDF
  pages kept: 1, 2, 3, 4, 5, 6, 41, 42
  documents listed:
    - Debates de la sesión 16 del miércoles 21 de octubre de 2026
    - Sesión 16 del miércoles 21 de octubre de 2026
    - Votaciones verificadas sesión 16 del miércoles 21 de octubre de 2026
    - SESIÓN ORDINARIA NO.00016, MIÉRCOLES 21 DE OCTUBRE DE 2026, 10.00 AM
  speaker heading lines matched (whole text): 134; first 5 distinct, verbatim:
    Diputada vicepresidenta en funciones de presidenta Dharuelly Leany D’Aza Caraballo:
    Diputado presidente Alfredo Pacheco Osoria:
    Diputada Kenia Felicia Bidó Parra  de Dell’Aquila:
    Diputado Félix Santiago Hiciano Almánzar:
    Diputada vicepresidenta en funciones de presidenta Dharuelly Leany D'Aza Caraballo:

Session 133427  2025-07-09  00043-2025-PLO  period 2024-2028 (periodoId 2761)
  transcript: Acta, documentoId 233710, 192 pages, 3440225 bytes PDF
  pages kept: 1, 2, 3, 4, 5, 6, 97, 98, 131 (first body page with speeches)
  documents listed:
    - Acta 43 del miércoles 09 de julio de 2025
    - Sesión 43 del miércoles 09 de julio de 2025
    - Votaciones verificadas sesión 43 del miércoles 09 de julio de 2025
    - SESIÓN ORDINARIA NÚM.00043, MIÉRCOLES 09 DE JULIO DE 2025, 10.00 AM
  Acta speech intros matched by a rough verb list (a lower bound): 23; first 5 distinct:
    Mientras se votaba, el diputado presidente Alfredo Pacheco Osoria dijo:
    Durante el proceso de votación, el diputado presidente Alfredo Pacheco Osoria dijo:
    Concluida la vota ción anterior, el d iputado presidente Al fredo Pacheco Osoria indicó:
    Mientras se votaba, el diputado preside nte Alfredo Pacheco Osoria dijo:
    En el proceso de votación , el diputado presidente Alfredo Pacheco Osoria dijo:

Session 131173  2022-10-11  00014-2022-SLO  period 2020-2024 (periodoId 2760)
  transcript: Acta, documentoId 162418, 180 pages, 2168592 bytes PDF
  pages kept: 1, 2, 3, 4, 5, 6, 91, 92, 23 (first body page with speeches)
  documents listed:
    - Acta 14 del martes 11 de octubre de 2022
    - Votaciones verificadas sesión 14 del martes 11 de octubre de 2022
    - Sesión 14 del martes 11 de octubre de 2022
    - AGE-14-SLO-2022-2020-2024-CD MARTES
  Acta speech intros matched by a rough verb list (a lower bound): 29; first 5 distinct:
    El d iputado presidente Alfredo Pacheco Osoria precisó:
    Tras la lectura de la correspondencia, el d iputado presidente Alfredo Pacheco Osoria dijo:
    En uso de su turno, el d iputado Miguel Ángel de los Santos Figueroa expresó:
    El d iputado presidente Alfredo Pacheco Osoria señaló:
    El diputado presidente Alfredo Pacheco Osoria señaló:

Debates speaker headings: a name line ending in a colon, 'Diputado'/'Diputada' + office
(presidente, vicepresidenta en funciones de presidenta...) + full name, then the
speech in curly quotes. pypdf sometimes splits a name or word with a stray space
('Pacheco Os oria') and a heading can wrap onto its own line before the quote.
Debates pages repeat a 5-line header and 'Pagina N de M'; Actas repeat
'ACTA NO. N DEL ... PAGINA NO. N DE M'. 'A viva voz...' marks off-mic remarks.
Acta speeches are reported, not headed: 'El diputado presidente Alfredo Pacheco
Osoria precisó: "..."', 'Mientras se votaba, el diputado X dijo: "..."', the
verb varies (dijo, precisó, expresó, manifestó...). pypdf splits words here too
('El d iputado'). The index (first pages) lists every speaker per agenda point
with a page number, which a reader could use to cross-check attribution.
