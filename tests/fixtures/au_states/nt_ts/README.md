# Northern Territory: Territory Stories fixtures

Fetched 15 November 2026 from a home connection in the UK (the Mac Mini's network), as
`CitizenGO-ParlMonitor/1.0`, one request at a time, a few seconds apart. Content is the
Legislative Assembly of the Northern Territory's, CC BY 4.0.

robots.txt (saved here) disallows /api/ except /api/content and /api/full_record, and *.pdf on
territorystories.nt.gov.au. Page PDFs are served from ntdl-territorystories.s3.amazonaws.com
(no robots.txt there: 403).

- `full_record_<handle>_*.json`: `/api/full_record?handle=10070/<n>`, pretty-printed.
  - 1033728: Debates and Questions, Day 1, 25 Nov 2025 (127 pages). Its parent 1019322 is a
    parent record (`isparentrecord` true, no pages), not a collection.
  - 1050257: Debates and Questions, Day 1, 21 Jul 2026, Meeting No 58 (114 pages).
  - 1033699: Minutes of Proceedings, Meeting 39, 25 Nov 2025 (12 pages, no division).
  - 1047080: Minutes of Proceedings, Meeting 60, 23 Jul 2026 (5 pages, two divisions on p3).
  - 997077: Minutes, Meeting 22, 15 May 2025: a parent record with no pages.
- `sitemap_index.xml.gz`: /sitemap.txt.gz, an index of 100 shards (sitemap_0..99.txt.gz),
  each a urlset of `<loc>https://territorystories.nt.gov.au/10070/<n>/0[/k]</loc><lastmod>`.
  About 374,500 handles in all. No titles or collections: those come from full_record.
- `sitemap_sample.xml`: the urlset entries for the handles above, cut from those shards.
- `minutes_2026-07-23_meeting60_p2.pdf` / `_p3.pdf`: the item and both divisions on the
  Attorney-General Legislation Amendment (Boards, Committees and Statutory Offices) Bill 2026
  (Serial 65). Pages are rotated 270 degrees.
  - `.layout.txt`: `pdftotext -layout` (poppler 26.11, on the Mini); columns survive.
  - `.pypdf.txt`: pypdf 6.14 `extract_text()`; the name columns interleave (do not parse).
- `debates_2026-07-21_p75.pdf`: a division in Consideration in Detail (Ayes 7, Noes 16), with
  `.layout.txt` (pdftotext -layout) and `.pypdf.txt`.
