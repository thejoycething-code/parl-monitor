Dominican Republic amendment-text samples (src/amendtext_do.py)
Fetched 2026-11-15 through tools/do_rollcalls.make_client() (src/http.py), periodoId 2761,
text by amendtext_do.pdf_pages_text. On the Mac Mini: s-sil.camaradediputados.gob.do:8095
refused connections from the MacBook Air (Errno 61) the same afternoon. PDFs not committed.

unreadable-reasons.txt: every cd/ vote the reader marked unreadable in the Mini's logs,
latest reason per vote (52):
  25  no acta published yet (sessions 134524, 134525; July 2026): wait, not a bug
  24  "no modification text before it"
   2  count mismatch: cd/20772 acta 8-0 vs SIL 138-0; cd/21350 acta 24-0 vs SIL 124-0
   1  "heads 0 vote(s) numbered 001": cd/20760, acta 225699 (2025-03-13), not sampled here

Files:
  acta-133434-234209.txt   18 Jul 2025, Acta 50, 108 pp, full text (votes 008-014)
  acta-133415-231834-extract.txt  11 Jun 2025, Acta 31: pages 71-73 and 96-97 only
                           (the 36th group's readings; votes 002-006)
  acta-133445-235211-excerpts.txt  30 Jul 2025, Acta 03 (Código Penal), 462 pp,
                           1.27 MB text: published. Excerpts: 8,000 chars before to
                           3,000 after the heads of votes 009, 010, 015, 017.
  documentos-<sesionId>.json  each session's document listing

What the samples show:
1. "no modification text before it": these votes say only "propuesta de modificación
   presentada por <names>, leída por Secretaría, resultó: APROBADA" with no "que dice:".
   The text is earlier in the acta, in a list of enmiendas each closed by
   "Proponente de la enmienda: diputado <name>.", read out before the votes, and
   the president votes them in a different order ("vamos a ponerlas al revés", acta
   234209 p.56). The reader has to find the enmienda in that list by proposer name
   (and order), not take the text right before the vote. 133415 votación 002 is a
   group vote ("trigésimo quinto grupo"): the modifications are spread over the
   group's points before it.
2. Count mismatch: pypdf splits digits, "1 24 DIPUTADOS A FAVOR DE 124" (acta 234209
   votación 014). COUNTS needs to allow spaces inside numbers, or check the total.

Trimmed in the cloud on 15 November 2026: the full texts of acta 232701 (18 June,
votes 008-010 are void votes on a modification whose words are never printed as
a reading) and acta 231834 were dropped, keeping the extract above.
