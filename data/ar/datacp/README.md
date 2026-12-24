# Data CP's nominal votes of the Chamber of Deputies

Dr. Pablo Cerchia of Data CP (Carrera de Ciencia Política, Universidad de
Buenos Aires) emailed us the Chamber of Deputies' nominal votes on 23 December
2026, in answer to our request of 28 November (Gmail label "Parliamentary
Monitor"). Licence: CC BY 4.0. Cite as "Data CP (UBA), CC BY 4.0"; every
stored vote also links the Chamber's own vote page (`url_acta`).

The file he sent, `datacp_votaciones_nominales_diputados_2021-2026.csv`
(57 MB, 179,366 rows), holds 698 votes: 68 in 2021, 79 in 2022, 55 in 2023,
180 in 2024, 116 in 2025 and 200 in 2026. Checked against the store on
24 December 2026, 678 were already held: under the same id (dip-vot-<id>,
dip-acta-<id>), or as the Chamber's twin id with the same totals on the same
day (4525/4526, 4829/4830 and the 2026 aliases). Only the rows of the other 20 are
committed here, in Data CP's own columns:

| File | Votes | Rows | Dates |
|------|-------|------|-------|
| `votaciones-2021-2024.csv` | 20: ids 4119, 4140, 4141, 4146, 4522, 4590, 4628, 4632, 4646, 4696, 4771, 4772, 4778, 4839, 4842, 4844, 4863, 5259, 5266, 5275 | 5,140 | 2 Jul 2021 to 28 Jun 2024 |

The Wayback reader had marked these 20 "held" because each fell within
minutes of another stored vote, a check too coarse for a long sitting
(27 October 2021: three votes at 05:52, 05:55 and 08:51). Their totals and
titles differ from every vote stored that day.

The Chamber's own actas for three of them (4140, 4141 and 4146, 27 October
2021) arrived the same day as scans with no text layer (Trabajo Especial 584,
2021 part 2; `actas/`). Read by OCR, their headers give the time and acta
number (`chamber-times.csv`: 05:52 acta 13, 05:55 acta 14, 08:51 acta 19) and
the same totals as Data CP's rows, so those votes are stored from these rows
with the Chamber's time.

`tools/ar_datacp.py` reads them, after `tools/ar_hcdn_supplied.py`, in
`jobs/ar-wayback-votes-backfill.sh` on the Mac Mini. A later batch goes in
the same way: commit only the rows of the votes the store lacks.
