# Untrusted Canadian divisions: the readers' own text (11 December 2026)

Fetched from the MacBook Air, text by src/ingest/prov_nl.hansard_text, prov_fetch.pdf_text and prov_qc.split_pv.

- NL (6): the Hansard prints the names but no Clerk's count on 2010-05-19, 2013-11-20, 2016-05-12, 2016-12-06
  and 2022-10-18. On 2018-10-31 the count (27 to 0) is there; the names are broken by an interruption after
  "Mr. Holloway".
- SK 2024-03-28: pypdf's text loses 16 of the 41 Nays (Ottenbreit to Domotor, the top of page 3);
  `pdftotext -layout` has all 41.
- QC 2010-05-12 vote 87: the PV prints "CONTRE - 60" over 56 names. Vote 85's list of the same 60 also has
  Vallée, Vien, Weil and Whissell, which vote 87's leaves out: the source's own omission.
