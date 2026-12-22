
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

- Slovakia votes from Parlament SR, probed (16 December 2026, weekly routes
  check): the site's public JSON (`/api/apps/<app>/entities/VotingRecord`,
  filter `nrsr_vote_id`, the call its vote pages make) holds **per-member
  positions** (yes/no/abstain/absent, member with `nrsr_id` = PoslanecID,
  club) for votes through 15 December 2026 (58873, 58878). Checked against
  the FOI copy of vote 58507: 149 rows against the official 150 (one "for"
  missing), the other counts equal; 58873 also has 148. So it is close but
  not exact, and would fail our strict totals check as it stands. No licence
  on the site; Zgibor's grant covers speeches only. Next: ask Zgibor whether
  the export can carry votes under the same credit and why a member drops
  out; keep FOI as the source of record until then. Not built; no email sent.
  Also seen, no use: volbynrsr.sk (ON Digital) per-member votes stop at
  18 June 2026; akohlasovali.sk stops in October 2025; no new NR SR datasets
  on Hugging Face, data.slovensko.sk or news of the Q1 2027 open data.

## The raw archive is 1.27 million small files (11 December 2026)

On the night of 10-11 December the Mini's lanes spent longer starting and
saving than collecting. Each lane clones `data/raw` file by file (`cp -cR`,
20 to 50 minutes when several start at once), and a brand-new lane does it
twice (tools/mini_run.sh, the two "starts as a clone" steps). Then
`raw_state.py --pull` checks every folder (700 to 2,100 seconds), and a save
places and packs each file. More lanes at once make all of it slower.

Not built. Ways to cut it: a lane that starts with only the dates and sources
its job reads; old dates kept packed, unpacked on request; the pull's check
kept per folder (a count and a newest time) rather than per file.

- (13 December 2026) A fixed outbound address for the Mac Mini would end the re-allowlisting emails each
  time the home broadband address moves (Hungary W-API, Yukon). Free routes only for now (Chris, 10 Dec):
  ask the sites to tie the exception to our token or user agent instead.

## Member profiles review ideas (22 December 2026)

From the separate MP and peer profiles project (Asana task 1221758559147177), not built:

- **Changes of position.** A line on the profile when a member's votes on one issue switch sides over time (e.g. assisted suicide Second Reading No, then Third Reading Aye). The profiles work found 122.
- **Words against votes.** Eight curated cases where a member's own words run against their vote on the same issue (Clement-Jones on non-crime hate incidents, Coffey and Gove on the right to withdraw, Hinder, Merron, Mohammed of Tinsley, Naz Shah, Melanie Ward). Each needs a human read before use; Clement-Jones needs the full 11 March 2026 Lords debate read first.
- **Member labels** (Ally, Opponent, Split by issue) were declined: the 5CA placement is the Monitor's label, and a second set would conflict.
