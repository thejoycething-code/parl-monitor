# Acta PDFs the Chamber of Deputies emailed us

The Chamber's Dirección de Información Parlamentaria sends its roll-call actas
by email in answer to our request (Trabajo Especial 584, ex 516; Gmail label
"Parliamentary Monitor"), because its sites show us a bot check (rule AR4:
we never ask any hcdn.gob.ar host).

- `<year>/received.txt` lists every file in that year's email.
- Only the actas no other route held when they arrived are committed here.
  The other files' votes were already stored, and the same acta file name
  appears as their `source_url`.
- `tools/ar_hcdn_supplied.py` reads them, through
  `jobs/ar-wayback-votes-backfill.sh` on the Mac Mini.

| Year | Received | Files | New votes committed |
|------|----------|-------|---------------------|
| 2019 | 9 Dec 2026, Dra. Sandra Pastran | 96 (137OE08_12 sent 10 Dec 2026) | 15: 20 Nov 2019 (6) and 20 Dec 2019 (9, Ley de Solidaridad Social); 137OE08_12 read on the next run |
| 2020 | 15 Dec 2026, Dra. Sandra Pastran | 265 (88 votes as PDF + CSV + XLSX, plus a year list) | 2 of the 7 the store lacked: 31 Jul 2020 actas 1 and 4 (`acta_online_3996`, `3999`). The other 5 (actas 4012, 4035, 4055, 4057, 4066: 25 Sep a1, 11 Nov a5, 30 Nov a2/a4/a13) were past the Gmail reader's 200-attachment limit; re-sent on request 15 Dec 2026 19:08 and committed. All 88 of 2020 now held |
| 2021 | 23 Dec 2026, Dra. Sandra Pastran | 3 emails: 2 zips (27 and 28 MB, 20 scanned actas 4128-4147, saved by hand 24 Dec 2026) + 48 actas and a year list | All 4 the store lacked: 2 Jul 2021 acta 3 (`acta_online_4119`, Biocombustibles), and 27 Oct 2021 at 05:52, 05:55 and 08:51 (`acta_online_4140`, `4141`, `4146`). The three are scans with no text layer, so their votes are stored from Data CP's rows (data/ar/datacp/), with the time and acta number read from the scans, which are kept in data/ar/datacp/actas/. All 68 votes of 2021 now held |
