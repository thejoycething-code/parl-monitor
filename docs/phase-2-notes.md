
- EU votes 2019 to mid-2024 (8 December 2026): the EP open data API has no
  tallies or positions for the 9th term (docs/api-notes.md). A reader of the
  minutes' roll-call annexes (PV-9-<date>-RCV XML) would fill it. DONE 10 December
  2026 (Chris: "Build it"): tools/eu_rcv.py, history plan eu votes rcv-2019 to rcv-2024.

- Slovakia votes from Parlament SR (9 December 2026, weekly routes check):
  parlamentsr.sk/hlasovania (Civis Actum, Kristián Zgibor) now lists NR SR
  votes up to 8 December 2026 (66th sitting), with totals, under the
  nrsr.sk vote IDs (e.g. 58785; every other per-member source stops at
  58499, 15 October). Its detail pages (/hlasovanie/<id>) render in the
  browser, so whether they carry per-member positions is not yet seen; its
  /zdroje page names nrsr.sk as the source and gives no licence. Zgibor's
  reuse grant (16-17 November) covers speeches only. Next: probe the site's
  JSON entity list for votes from the Mini (as the MPSpeech probe was done),
  and if it holds per-member positions, ask Zgibor whether the export can
  carry votes under the same credit. Not built; no email sent.
