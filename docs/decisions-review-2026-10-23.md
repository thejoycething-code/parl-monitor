# Decisions review, 23 October 2026

**DRAFT for Chris's review. Nothing here is confirmed.** One line per open question,
with Claude's recommended answer. Reply with the codes, e.g. `IT-3 Y`, `HU-1 N: against`,
or `ES-* Y` for a whole country. Anything you don't answer stays open.

Each item is an entry in `config/decisions-<cc>.yaml` (the source line is there,
under `source:`). Germany's new items are appended to the live
`config/decisions-de.yaml`, marked `draft: true`. The UK keeps its own log
(`config/decisions.yaml`) and Canada's was confirmed on 22 October, so neither is
here.

Edition delivery: every edition has an `edition-readers` item recommending it
stays a DM to you alone, as you set for Canada on 22 October ("keep editions DM
only"). Answer them all at once with `READERS Y`.

Taxonomy native reads: every country has a `taxonomy-native-read` item. The
recommendation is to send each review pack to the country's lead, but your 13
October line was "no outreach to country teams", so `TAX N` (leave the lists
as approved) is a fine answer too.

## The ten that matter most

1. **ES-2** (Spain): Who confirms SUMAR's Penal Code free-expression reform (15/122/000006, repealing the offence against religious sentiments) as with us, as Chris drafted it on 12 October "for the HazteOir team to confirm"? Recommended: Chris confirms "with" himself. Approve? Y/N
2. **US-2** (United States): Are the 49 drafted US Congress 5CA readings signed, after the flagged ones (S. 9 and S. 6 cloture; S.J.Res. 103, where a Yea is against us) are settled? Recommended: amend the flagged ones, then sign. Approve? Y/N
3. **IE-2** (Ireland): Are the 18 drafted Oireachtas 5CA readings signed (e.g. the Three Day Wait vote; the Child Trafficking bill, where reaching into congregations' trust assets may be a religious-freedom concern)? Recommended: amend the flagged ones, then sign. Approve? Y/N
4. **EU-2** (EU): How are the 102 roll calls on the Islamist entryism / Muslim Brotherhood resolution (8 October 2026) read, since free speech and religious freedom pull both ways? Recommended: sign the whole-text vote only. Approve? Y/N
5. **HU-2** (Hungary): Is passing T/294 (the ban on symbols referring to sexual and gender orientations) with us, as Claude drafted, so its votes can be scored? Recommended: with us. Approve? Y/N
6. **NL-2** (Netherlands): Are the motions in the Embryowet dossier 36416 (e.g. Bikker and Van Dijk on germline modification, adopted 72-70) scored by Chris's 20 October line against embryo research? Recommended: score them by the 20 October line. Approve? Y/N
7. **SK-2** (Slovakia): Is SK_POSITIONS_MIRROR=true run once on the Mini, to fill 2,283 owed vote positions from the Žltá stopa GitHub mirror, which declares no licence? Recommended: ask Žltá stopa for a licence, then run. Approve? Y/N
8. **BE-2** (Belgium): Does the (unsent) FPS Justice permission email for the Moniteur belge also ask for the ELI listing paths (ejustice.just.fgov.be/eli/arrete/YYYY/MM), which robots.txt disallows, and is it sent? Recommended: send it with the ELI line. Approve? Y/N
9. **FR-2** (France): Is one France weekly run with FR_RECLASSIFY=true on the Mini, so taxonomy v0.4 takes the stray abortion area off eight assisted-dying divisions (an-17-2065, 2086, 5663, 5674, 5678, 7805-7807)? Recommended: run it once. Approve? Y/N
10. **AR-2** (Argentina): Does Chris send the drafted follow-up to HCDN's open-data office (dtl.dgis@hcdn.gob.ar, cc dip@hcdn.gob.ar) about Diputados roll-call votes, unanswered since 12 October? Recommended: send it as drafted. Approve? Y/N

## Counts

| Edition | Open | Decided (recorded) |
|---|---|---|
| EU (eu) | 8 | 7 |
| Ireland (ie) | 9 | 7 |
| United States (us) | 11 | 8 |
| Australia (au) | 10 | 8 |
| Germany (de) | 6 | 5 |
| France (fr) | 6 | 8 |
| Spain (es) | 6 | 6 |
| Italy (it) | 6 | 8 |
| Portugal (pt) | 5 | 7 |
| Netherlands (nl) | 5 | 8 |
| Belgium (be) | 7 | 7 |
| Austria (at) | 8 | 7 |
| Switzerland (ch) | 6 | 7 |
| Poland (pl) | 4 | 8 |
| Slovakia (sk) | 6 | 6 |
| Croatia (hr) | 5 | 6 |
| Hungary (hu) | 8 | 7 |
| Brazil (br) | 7 | 7 |
| Argentina (ar) | 5 | 8 |
| Mexico (mx) | 8 | 7 |
| Latin America (latam) | 11 | 8 |

## EU (EU)

- [ ] **EU-1** `delegated-deadline-counted`: Does the EU edition show delegated acts' objection deadlines, which no source prints and we count (Reg. 1182/71), labelled "counted", or hide them?  
  Recommended: **show them labelled "counted"** (the count follows the Regulation and is labelled as not printed; it can be a day early around EU holidays). Other options: hide them; show the transmission date and period only. Approve? Y/N
- [ ] **EU-2** `islamist-entryism`: How are the 102 roll calls on the Islamist entryism / Muslim Brotherhood resolution (8 October 2026) read, since free speech and religious freedom pull both ways?  
  Recommended: **sign the whole-text vote only** (it worked for the Democracy Shield; most split votes have no direction). Other options: read each split vote; leave all as evidence only. Approve? Y/N
- [ ] **EU-3** `grid-placement`: Does the EU 5CA grid move from tallies to readings5ca.place() before the drafted readings are signed in bulk?  
  Recommended: **move first, then sign** (the record says that with every draft signed on the tally grid almost every MEP shows as mixed). Other options: sign as it is. Approve? Y/N
- [ ] **EU-4** `readings-backlog`: Are the 192 drafted, unsigned EP 5CA readings signed (202 more have no direction yet)?  
  Recommended: **sign the drafts with a proposed side, after the grid moves** (only 12 signed readings place MEPs today). Other options: sign the drafts with a proposed side; sign evidence-only ticks too; leave them to the automatic settled-positions verdicts. Approve? Y/N
- [ ] **EU-5** `adopted-text-numbering`: Who checks that adopted-text paragraph numbers match the motion's before the 17 EU readings that quote them are signed?  
  Recommended: **check before signing** (the drafts say the numbering is assumed, unchecked). Other options: sign as drafted. Approve? Y/N
- [ ] **EU-6** `council-gap`: The Council of the EU has no legitimate route (Cloudflare 403; SPARQL a placeholder): is it recorded as a gap, or does someone ask the Council's secretariat?  
  Recommended: **accept the gap** (dossier stages already arrive through the EP procedures API). Other options: ask the Council's secretariat. Approve? Y/N
- [ ] **EU-7** `cross-parliament-note`: Is a weekly cross-parliament themes note built, and if so where does it live?  
  Recommended: **not built for now** (nothing has followed it up since 2 September). Other options: a section of the EU edition; a separate note; not built. Approve? Y/N
- [ ] **EU-8** `edition-readers`: Does an EU campaigner or channel get the EU edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October; the EU channel has been held since 1 September). Other options: add a named campaigner; post to a channel. Approve? Y/N

Already decided (recorded as decided, for you to check): `separate-edition` (2026-09-01); `democracy-shield` (2026-09-17); `sweep-per-sitting-day` (2026-09-17); `remove-vote-tracker` (2026-10-23); `mep-portraits` (2026-10-23); `settled-positions-verdicts` (2026-10-20); `5ca-canvases` (2026-10-23).

## Ireland (IE)

- [ ] **IE-1** `edition-readers`: Does a Irish campaigner or channel get the Irish edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **IE-2** `five-ca-readings`: Are the 18 drafted Oireachtas 5CA readings signed (e.g. the Three Day Wait vote; the Child Trafficking bill, where reaching into congregations' trust assets may be a religious-freedom concern)?  
  Recommended: **amend the flagged ones, then sign** (no automatic sign-off covers Ireland, so every sheet still ends "NO SIGNED READINGS"). Other options: sign as drafted; leave them to automatic verdicts. Approve? Y/N
- [ ] **IE-3** `watchlist-review`: Is the 8-bill Irish watchlist accepted as drafted, including the free-speech entries (SLAPP, Media Regulation, intimate-image bills)?  
  Recommended: **accept all** (a key only adds areas; it already lends to 37 speeches). Other options: drop the free-speech entries; drop some. Approve? Y/N
- [ ] **IE-4** `govie-permission-email`: Is the drafted email asking the gov.ie web team to allow our user agent sent (www.gov.ie answers a CloudFront 403)?  
  Recommended: **send it** (permission is the only route to gov.ie consultations and the Legislation Programme). Other options: don't send; rely on the agency readers. Approve? Y/N
- [ ] **IE-5** `scope-baptism-barrier`: Are school admission by religion (the baptism barrier), guardianship bills and the Mental Health Bill's consent provisions our ground?  
  Recommended: **baptism barrier in (area 8); Mental Health Bill left to triage** (the baptism barrier is a clear religious-freedom question; the others are thin). Other options: all in; baptism barrier only; none. Approve? Y/N
- [ ] **IE-6** `iris-oifigiuil`: Iris Oifigiúil (the state gazette) forbids robots: ask them, read it by hand, or leave it?  
  Recommended: **ask them** (low cost; statutory instruments already come from the Statute Book). Other options: read it by hand; leave it. Approve? Y/N
- [ ] **IE-7** `committee-witnesses`: Is witness evidence at Oireachtas committee hearings collected, as it is for Canada's committees?  
  Recommended: **collect, internal use only** (the Canadian precedent of 2 October). Other options: don't collect. Approve? Y/N
- [ ] **IE-8** `reclassify-run`: Is IE_RECLASSIFY run once on the Mac Mini so stored Irish rows pick up taxonomy v1.21-v1.30 (pregnancy loss, MAiD tier 1)?  
  Recommended: **run it once** (no run is recorded since v1.20). Other options: wait for the next taxonomy change. Approve? Y/N
- [ ] **IE-9** `taxonomy-native-read`: Who reads the Irish (English) term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `edition-dm-only` (2026-10-09); `free-judge` (2026-10-09); `vote-briefs` (2026-10-09); `govie-routes` (2026-10-20); `settled-positions-verdicts` (2026-10-20); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## United States (US)

- [ ] **US-1** `edition-readers`: Does a US campaigner or channel get the US edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **US-2** `five-ca-readings`: Are the 49 drafted US Congress 5CA readings signed, after the flagged ones (S. 9 and S. 6 cloture; S.J.Res. 103, where a Yea is against us) are settled?  
  Recommended: **amend the flagged ones, then sign** (no automatic sign-off covers the US; the sheets still end "NO SIGNED READINGS"). Other options: sign as drafted; leave them to automatic verdicts. Approve? Y/N
- [ ] **US-3** `watchlist-review`: Are the federal watchlist (Equality Act H.R. 15 and S. 1503, Kids Off Social Media Act) and the 46-entry state watchlist accepted as drafted?  
  Recommended: **accept both** (both have run unchanged since 9 October with no reported noise). Other options: accept federal only; amend. Approve? Y/N
- [ ] **US-4** `rekey-120th`: Who re-keys the US watchlists when the 120th Congress convenes on 3 January 2027 and bills return under new numbers?  
  Recommended: **Claude, on a dated task** (every key lapses on that day otherwise). Other options: Chris; nobody (entries lapse). Approve? Y/N
- [ ] **US-5** `reclassify-run`: Is US_RECLASSIFY run once more for taxonomy v1.26-v1.30 (the last run was 14 October)?  
  Recommended: **run it once** (MAiD tier 1 and the vetoes (20 October) have not reached stored rows). Other options: wait. Approve? Y/N
- [ ] **US-6** `states-noise-guard`: Are "foster care", "child protection" and "human trafficking" guarded for the states (areas 6 and 12), or left to the judge?  
  Recommended: **guard them for the states** (the federal area-12 guard (v1.18) is the precedent). Other options: leave them to the judge. Approve? Y/N
- [ ] **US-7** `states-judge`: Does a judge score the state items (107; about $2-4 a week on the paid route)?  
  Recommended: **free session judge** (the 9 October default for the US; no paid scoring without opt-in). Other options: paid judge; no judge. Approve? Y/N
- [ ] **US-8** `states-store-size`: Keep every state member position (about +67 MB a session cycle), or only votes on tier-1 bills?  
  Recommended: **keep all** (X15, "Store every member position" (docs/country-decisions-2026-10-10.md:47)). Other options: tier-1 bills only. Approve? Y/N
- [ ] **US-9** `states-order`: Are states printed alphabetically or by salience (live fights first)?  
  Recommended: **by salience** (a one-line change that puts live fights first). Other options: alphabetical. Approve? Y/N
- [ ] **US-10** `congress-key-mini`: Is CONGRESS_API_KEY set in ~/runner/env on the Mini, where one doc says it is there and another says it is not?  
  Recommended: **check and add it if missing** (same-day House amendment purposes need it). Other options: leave. Approve? Y/N
- [ ] **US-11** `taxonomy-native-read`: Who reads the US (English) term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `edition-dm-only` (2026-10-09); `scope-contraception-dei` (2026-10-09); `legiscan-dropped` (2026-10-13); `puberty-blocker-audit` (2026-10-13); `secondary-legislation` (2026-10-23); `settled-positions-verdicts` (2026-10-20); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Australia (AU)

- [ ] **AU-1** `edition-readers`: Does a Australian campaigner or channel get the Australian edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **AU-2** `five-ca-readings`: Are the 11 drafted Australian 5CA readings signed, after the flagged ones (Baby Priya's amendment, uncertain direction; the hate package) are settled?  
  Recommended: **amend the flagged ones, then sign** (no automatic sign-off covers Australia; nothing places anyone until then). Other options: sign as drafted; strike the uncertain ones. Approve? Y/N
- [ ] **AU-3** `hate-package-area8`: Does area 8 (religious freedom) apply to the Combatting Antisemitism, Hate and Extremism package as well as area 7?  
  Recommended: **add area 8** (the draft notes offences aimed at preachers). Other options: area 7 only. Approve? Y/N
- [ ] **AU-4** `adult-online-safety`: Are the adult Online Safety bills (s1487, s1491, s1471) ours, or only the children's?  
  Recommended: **all ours** (area 7: privacy and free speech). Other options: children's only. Approve? Y/N
- [ ] **AU-5** `human-rights-bill`: Is the Human Rights Bill (r7488, watched for areas 7 and 8) ours?  
  Recommended: **keep** (a federal charter bears directly on religious freedom and speech). Other options: drop. Approve? Y/N
- [ ] **AU-6** `watchlist-acts`: Are the federal watchlist and its principal Acts list accepted as drafted?  
  Recommended: **accept** (it has run since 9 October without a reported miss). Other options: amend by Register ID. Approve? Y/N
- [ ] **AU-7** `aph-probe-mini`: Is the aph.gov.au probe run from the Mac Mini (steps written, never run)?  
  Recommended: **run it** (it is the last untried network). Other options: drop it; the APH email covers it. Approve? Y/N
- [ ] **AU-8** `api-keys`: Are free TheyVoteForYou and OpenAustralia API keys requested?  
  Recommended: **not now** (the record says "Not needed now"). Other options: request them. Approve? Y/N
- [ ] **AU-9** `reclassify-run`: Is AU_RECLASSIFY run once (federal and states) for taxonomy v1.21-v1.30?  
  Recommended: **run it once** (no run is recorded since v1.20). Other options: wait. Approve? Y/N
- [ ] **AU-10** `taxonomy-native-read`: Who reads the Australian (English) term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `edition-dm-only` (2026-10-09); `aph-request` (2026-10-09); `states-emails` (2026-10-13); `states-watchlist` (2026-10-13); `photos` (2026-10-12); `settled-positions-verdicts` (2026-10-20); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Germany (DE)

*New entries appended to `config/decisions-de.yaml` with `draft: true`. Also still open there:
`verify-german-taxonomy` (who on the German team reads it; due 31 October) and
`schedule-document-window-mode` (overdue since 10 October).*

- [ ] **DE-1** `edition-readers`: Does a German campaigner or channel get the German edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **DE-2** `de-reclassify-run`: Is DE_RECLASSIFY run once on the Mini, re-deriving stored roll calls' areas and re-gating amendment text?  
  Recommended: **run it once** (the NIPT polls 6727/6715 come out right only after the reclassify). Other options: leave it. Approve? Y/N
- [ ] **DE-3** `dip-terms-of-use`: Who reads DIP's terms of use before the German weekly runs unattended on the published example key?  
  Recommended: **Chris reads them** (the scope calls the example-key use a terms-of-use exposure). Other options: the German team reads them; keep relying on the example key. Approve? Y/N
- [ ] **DE-4** `mediathek-footage`: May Bundestag Mediathek footage be downloaded for clips, or only linked?  
  Recommended: **keep link-only** (until someone reads the terms; social clips are "not yet" anyway (20 October)). Other options: read the terms and allow clips; ask the Bundestag. Approve? Y/N
- [ ] **DE-5** `fill-watchlist`: Who fills config/watchlist-de.yaml (empty on purpose) with the bills and organisations to track?  
  Recommended: **Claude seeds it from what is on our ground** (Chris used that route for the regions ("Seed from what's on our ground", 12 October)). Other options: Claude seeds it from what is on our ground, the team prunes; the German team fills it; leave it empty. Approve? Y/N
- [ ] **DE-6** `laender-access-requests`: Do we ask Berlin for a documented agenda feed and Sachsen about its sitzungskalender disallow (Saarland: retry)?  
  Recommended: **email both** (cheap, and robots.txt is the only blocker). Other options: accept the gaps. Approve? Y/N

Already decided (recorded as decided, for you to check): `positions-agreed` (2026-09-29); `taxonomy-signoff-v05` (2026-09-29); `organ-donation` (2026-09-26); `committee-flags` (2026-10-16); `5ca-canvases` (2026-10-23).

## France (FR)

- [ ] **FR-1** `edition-readers`: Does a French campaigner or channel get the French edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **FR-2** `reclassify-run`: Is one France weekly run with FR_RECLASSIFY=true on the Mini, so taxonomy v0.4 takes the stray abortion area off eight assisted-dying divisions (an-17-2065, 2086, 5663, 5674, 5678, 7805-7807)?  
  Recommended: **run it once** (it is a known wrong tag on stored rows; without the run it stays). Other options: leave it. Approve? Y/N
- [ ] **FR-3** `watchlist-review`: Is config/watchlist-fr.yaml accepted as drafted (France was not in the 10 October watchlist approvals)?  
  Recommended: **accept as drafted** (it has run since 9 October; the header is the last thing calling it a draft). Other options: a French campaigner reviews it. Approve? Y/N
- [ ] **FR-4** `unclear-readings`: What happens to the roughly 96 French readings marked "side unclear", mostly Sénat votes?  
  Recommended: **leave them unscored** (the automatic sign-off already confirmed 913; automatic verdicts cover the rest). Other options: a person reads them; mark them not scored. Approve? Y/N
- [ ] **FR-5** `debate-day-net-task`: Does Chris update the work account's debate-day-net scheduled task (STEP 1B: debate today for NL, CH, FR, BE)?  
  Recommended: **update it** (the French feed it needs was built in #320). Other options: leave it. Approve? Y/N
- [ ] **FR-6** `taxonomy-native-read`: Who reads the French term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `terms-political-islam` (2026-10-10); `score-all-amendments` (2026-10-12); `minors-online` (2026-10-11); `palliative-care-law` (2026-10-12); `islamist-entryism` (2026-10-12); `photos-commons` (2026-10-22); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Spain (ES)

- [ ] **ES-1** `edition-readers`: Does a Spanish campaigner or channel get the Spanish edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **ES-2** `sumar-free-expression`: Who confirms SUMAR's Penal Code free-expression reform (15/122/000006, repealing the offence against religious sentiments) as with us, as Chris drafted it on 12 October "for the HazteOir team to confirm"?  
  Recommended: **Chris confirms "with" himself** (no HazteOir reader has been named in 11 days and every reading on the bill waits on it). Other options: the HazteOir team confirms "with"; set against; not scored. Approve? Y/N
- [ ] **ES-3** `senado-access`: With the Senado's open-data office silent since 9 October, do we wait, authorise a per-host user-agent exception, or go without the Senado?  
  Recommended: **keep waiting until the XVI sits (23 December), then go without** (Congreso votes on Senate amendments show the outcome meanwhile). Other options: keep waiting; a per-host user-agent exception; go without the Senado. Approve? Y/N
- [ ] **ES-4** `regional-access`: Do we ask Madrid, Navarra and Galicia (bot checks), Murcia and Extremadura (robots.txt) and Canarias (/api/) for access, or accept the gaps?  
  Recommended: **Madrid first** (the largest blocked parliament and the most active on life and family). Other options: email all; accept the gaps. Approve? Y/N
- [ ] **ES-5** `xvi-watchlist`: Who re-keys config/watchlist-es.yaml for the XVI legislature (convenes 23 December), since every XV key lapsed at the dissolution?  
  Recommended: **Claude seeds it, Chris accepts** (the watchlist is otherwise empty from 23 December). Other options: Claude seeds it from the first XVI initiatives, Chris accepts; the Spanish team picks them. Approve? Y/N
- [ ] **ES-6** `taxonomy-native-read`: Who reads the Spanish and Catalan/Valencian term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `terms-scope-calls` (2026-10-10); `senado-email` (2026-10-10); `minors-online` (2026-10-12); `regional-terms` (2026-10-12); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Italy (IT)

- [ ] **IT-1** `edition-readers`: Does a Italian campaigner or channel get the Italian edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **IT-2** `watchlist-review`: Is the national config/watchlist-it.yaml accepted, and are entries the terms now catch pruned?  
  Recommended: **accept and prune** (the file itself says to prune once the Italian terms landed (they did)). Other options: accept as drafted; an Italian campaigner reviews it. Approve? Y/N
- [ ] **IT-3** `blocked-regional-councils`: For the six blocked regional councils (Veneto, Puglia, Basilicata, ARS, Molise, Lombardia's agenda) and five unreachable ones, do we ask their offices, accept the gap, or run a reader from an Italian address?  
  Recommended: **ask the offices** (the runner is a new service and only on Chris's say-so). Other options: accept the gap; an Italian-address runner (a new service). Approve? Y/N
- [ ] **IT-4** `next-councils-order`: In what order are the next regional councils built (Lazio, Toscana, Calabria, FVG, the Aula agendas), and is Lombardia's vote-PDF phase wanted?  
  Recommended: **Lazio then Toscana** (largest populations, both active on our ground). Other options: by activity on our ground; pause. Approve? Y/N
- [ ] **IT-5** `motions-need-reading`: Who reads the 44 Italian votes marked "need reading", mostly Camera motion votes whose kind the drafter cannot tell?  
  Recommended: **leave them unscored** (106 were confirmed automatically and verdicts cover the rest). Other options: a person reads them. Approve? Y/N
- [ ] **IT-6** `taxonomy-native-read`: Who reads the Italian term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `terms-sources` (2026-10-10); `bill-directions` (2026-10-11); `senate-amendment-texts` (2026-10-12); `regional-terms` (2026-10-12); `portraits` (2026-10-12); `senate-primary-source` (2026-10-22); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Portugal (PT)

- [ ] **PT-1** `edition-readers`: Does a Portuguese campaigner or channel get the Portuguese edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **PT-2** `reuse-terms`: Has Chris read the parlamento.pt open-data reuse terms (PT7), given the weekly already runs unattended?  
  Recommended: **read and record that they allow our use** (the data terms already quoted say the data "podem ser livremente reutilizados"). Other options: read and restrict use; leave unread. Approve? Y/N
- [ ] **PT-3** `procedural-readings`: Does Chris sign the two procedural readings (XVII/171782, XVII/172100) that the automatic sign-off leaves for a person?  
  Recommended: **sign both as procedural** (they place nobody and one command clears Portugal's queue). Other options: sign both as procedural (evidence only); leave them unsigned. Approve? Y/N
- [ ] **PT-4** `portrait-licence`: Does CitizenGO ask the Assembleia's press office to firm up the portrait licence (used now as "licence unclear")?  
  Recommended: **leave as used** (Chris already said to use them (12 October)). Other options: ask. Approve? Y/N
- [ ] **PT-5** `taxonomy-native-read`: Who reads the Portuguese term list as a native speaker, using the review pack of 20 October? In particular, does "cuidados paliativos" flood area 2?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `euthanasia-referendum` (2026-10-11); `face-covering` (2026-10-12); `scope-calls` (2026-10-10); `daily-diario` (2026-10-16); `portraits` (2026-10-12); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Netherlands (NL)

- [ ] **NL-1** `edition-readers`: Does a Dutch campaigner or channel get the Dutch edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **NL-2** `embryowet-motions`: Are the motions in the Embryowet dossier 36416 (e.g. Bikker and Van Dijk on germline modification, adopted 72-70) scored by Chris's 20 October line against embryo research?  
  Recommended: **score them by the 20 October line** (the line already settles the bill; a motion restricting embryo work makes a Voor vote with us). Other options: read each motion; mark them not placeable. Approve? Y/N
- [ ] **NL-3** `proposed-readings`: Does Chris confirm the 5 proposed Dutch readings (all embryo-research motions) in one command?  
  Recommended: **confirm all 5 once the Embryowet question is answered** (they turn on the same question). Other options: confirm all 5; read first. Approve? Y/N
- [ ] **NL-4** `disclaimer`: Has Chris read the Tweede Kamer open-data disclaimer (NL5) before the weekly runs unattended?  
  Recommended: **read and record** (the portraits review already quotes it (CC-BY-NC 4.0), so it is quick to close). Other options: leave. Approve? Y/N
- [ ] **NL-5** `taxonomy-native-read`: Who reads the Dutch term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `dm-votes-week-ahead` (2026-10-11); `sex-work` (2026-10-11); `islam-motions` (2026-10-12); `embryowet-amendment` (2026-10-12); `koop-sru` (2026-10-22); `portraits` (2026-10-12); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Belgium (BE)

- [ ] **BE-1** `edition-readers`: Does a Belgian campaigner or channel get the Belgian edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **BE-2** `moniteur-eli-line`: Does the (unsent) FPS Justice permission email for the Moniteur belge also ask for the ELI listing paths (ejustice.just.fgov.be/eli/arrete/YYYY/MM), which robots.txt disallows, and is it sent?  
  Recommended: **send it with the ELI line** (it is the only route to royal decrees; Logius said yes to the same kind of request on 22 October). Other options: send it without; don't send; keep the gap. Approve? Y/N
- [ ] **BE-3** `euthanasia-leave`: Is 56/1338 (bereavement leave around planned euthanasia) settled as against us, so its final vote 56/143/5 (134-0-1) can be scored?  
  Recommended: **against us, sign the vote** (it treats euthanasia as a scheduled event in employment law, and a brief waits on it). Other options: mark the vote not placeable (near-unanimous); with us. Approve? Y/N
- [ ] **BE-4** `clip-agreement`: The Chamber has not answered the request for short credited clips: chase pri@dekamer.be, wait, or drop clips?  
  Recommended: **wait** (social clips are "not yet" for every country (20 October), so nothing is blocked). Other options: chase once; drop clips. Approve? Y/N
- [ ] **BE-5** `german-community`: Does CitizenGO write to the German-speaking Community's parliament, which sits wholly behind a Cloudflare challenge?  
  Recommended: **leave it as a gap** (it covers about 80,000 people; ask only if a campaign needs it). Other options: write asking to be allowlisted. Approve? Y/N
- [ ] **BE-6** `senate-portraits`: Do the Belgian Senate's portraits count as internal use?  
  Recommended: **leave** (the Senate is on no vote page). Other options: yes. Approve? Y/N
- [ ] **BE-7** `taxonomy-native-read`: Who reads the Belgian (Dutch and French) term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `religious-symbols` (2026-10-12); `scope-calls` (2026-10-10); `full-edition` (2026-10-10); `regions-watchlist` (2026-10-13); `chamber-portraits` (2026-10-12); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Austria (AT)

- [ ] **AT-1** `edition-readers`: Does a Austrian campaigner or channel get the Austrian edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **AT-2** `ris-permission`: Does CitizenGO ask the Bundeskanzleramt's RIS team for written permission to use the RIS open-data API (robots.txt Disallow: /), so made law and Land laws can be read?  
  Recommended: **email the Bundeskanzleramt** (the parser is ready and Logius's yes (22 October) is the precedent). Other options: leave the gap. Approve? Y/N
- [ ] **AT-3** `meineabgeordneten`: The meineabgeordneten.at licence request (AT5, sent 9 October) has no reply: chase it, or drop Austrian member interests?  
  Recommended: **chase once** (one reminder is cheap; interests are otherwise missing). Other options: drop it. Approve? Y/N
- [ ] **AT-4** `unread-bill-directions`: Which side are we on for the Austrian motions with no direction on file (third gender entry, "Meinungsfreiheit statt schleichender Zensur", an EU religious-freedom envoy, press freedom)?  
  Recommended: **Claude drafts directions for Chris** (66 of 70 Austrian readings wait on a direction). Other options: leave them unscored. Approve? Y/N
- [ ] **AT-5** `sterbeverfuegung-bundesrat`: Is the Bundesrat's 56-0 no-objection vote on the Sterbeverfügungsgesetz amendment signed, or marked not placeable?  
  Recommended: **mark not placeable** (a unanimous vote tells nobody apart). Other options: sign as proposed. Approve? Y/N
- [ ] **AT-6** `land-votes`: Are Land votes read as votes (phase 2: all of Oberösterreich's decisions with Klub lines)?  
  Recommended: **leave** (no Land vote on our ground has been missed yet). Other options: build phase 2. Approve? Y/N
- [ ] **AT-7** `tirol-reader`: Is Tirol's open consultation-drafts page worth a reader, given the Tirol and Kärnten Landtage are blocked?  
  Recommended: **leave** (until a Tirol item matters). Other options: build it. Approve? Y/N
- [ ] **AT-8** `taxonomy-native-read`: Who reads the Austrian (German) term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `klub-votes` (2026-10-10); `scope-calls` (2026-10-10); `face-veil` (2026-10-12); `landtage-watchlist` (2026-10-13); `portraits` (2026-10-12); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Switzerland (CH)

- [ ] **CH-1** `edition-readers`: Does a Swiss campaigner or channel get the Swiss edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **CH-2** `24026-article-votes`: Which side is ours on the article votes of individual taxation 24.026 (tariff and deduction detail), now the bill itself is against us?  
  Recommended: **mark them not placeable unless an article changes the marriage effect** (the drafter says the family-policy effect pulls both ways). Other options: score them as the bill (against); read each; mark them not placeable. Approve? Y/N
- [ ] **CH-3** `proposed-readings`: Does Chris confirm the 10 proposed Swiss readings in one command?  
  Recommended: **confirm after a skim** (they are drafted with a proposed side and clear Switzerland's queue). Other options: read each first. Approve? Y/N
- [ ] **CH-4** `aargau`: Aargau's whole parliament section is blocked: was the request to its Parlamentsdienst sent (one record says 13 October, another says it awaits Chris), and is it chased?  
  Recommended: **chase parlamentsdienst@ag.ch** (the record conflicts, so one message settles both). Other options: read adopted acts only. Approve? Y/N
- [ ] **CH-5** `st-gallen`: St. Gallen has not answered the open-data permission email: chase it, or keep reading ratsinfo.sg.ch?  
  Recommended: **keep the alternative route** (it already works). Other options: chase. Approve? Y/N
- [ ] **CH-6** `taxonomy-native-read`: Who reads the Swiss (German, French, Italian) term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `individual-taxation` (2026-10-12); `scope-calls` (2026-10-10); `family-reunification` (2026-10-12); `blocked-cantons` (2026-10-13); `openparldata` (2026-10-16); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Poland (PL)

- [ ] **PL-1** `edition-readers`: Does a Polish campaigner or channel get the Polish edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **PL-2** `cohabitation-amendments`: Which side is CitizenGO's on the amendment votes waiting for a reading, led by those on 10/2110 (status osoby najbliższej, the cohabitation bill)?  
  Recommended: **read each amendment** (pl-10-58-59 tops the shortlist (227-199, split, and feeds a brief)). Other options: read each amendment and write yea/nay; mark them not placeable; leave them unscored. Approve? Y/N
- [ ] **PL-3** `sejm-photo-licence`: Does CitizenGO ask the Sejm press office to firm up the MP portrait licence (used now with the licence unclear)?  
  Recommended: **leave as used** (Chris already said "use the photos anyway"; the request is marked optional). Other options: ask. Approve? Y/N
- [ ] **PL-4** `taxonomy-native-read`: Who reads the Polish term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `divorce-without-court` (2026-10-12); `state-ivf` (2026-10-11); `nik-krrit` (2026-10-12); `terms-senate-watchlist` (2026-10-10); `sejmiki` (2026-10-13); `questions-section` (2026-10-23); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Slovakia (SK)

- [ ] **SK-1** `edition-readers`: Does a Slovak campaigner or channel get the Slovak edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **SK-2** `positions-mirror-run`: Is SK_POSITIONS_MIRROR=true run once on the Mini, to fill 2,283 owed vote positions from the Žltá stopa GitHub mirror, which declares no licence?  
  Recommended: **ask Žltá stopa for a licence, then run** (every check against our own pages matched, but the repository declares no licence). Other options: run it once now; don't run; leave the gap. Approve? Y/N
- [ ] **SK-3** `unread-votes`: Which side is ours on the three Slovak votes that need reading (the "My Voice, My Choice" abortion initiative resolution 56671; Hanuliaková's Family Act bill 55573; Horecký's amendment 2 to tlač 733, 56689)?  
  Recommended: **read each** (all three are on abortion or the family). Other options: read each and write yea/nay; mark them not placeable; leave them unscored. Approve? Y/N
- [ ] **SK-4** `vlada-petitions`: Is www.vlada.gov.sk retried once from the Mini, and the Úrad vlády written to if it still refuses?  
  Recommended: **retry once from the Mini** (the scope calls it worth one retry before writing). Other options: retry once, then write; leave the gap. Approve? Y/N
- [ ] **SK-5** `jbig2dec`: Does Chris run `brew install jbig2dec` on the Mini so Slovak scanned answers can be OCR'd?  
  Recommended: **drop it** (since 21 October the scans sit under nrsr.sk /web/, which we no longer read). Other options: install it. Approve? Y/N
- [ ] **SK-6** `taxonomy-native-read`: Who reads the Slovak term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `no-kancelaria-letter` (2026-10-22); `smacking-bans` (2026-10-12); `scope-calls` (2026-10-10); `portraits-off` (2026-10-12); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Croatia (HR)

- [ ] **HR-1** `edition-readers`: Does a Croatian campaigner or channel get the Croatian edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **HR-2** `inverted-vote-check`: On the Sabor votes where a Yes rejects the text (SDP Family Act amendment 11/244; Možemo! under-15 social media bill 11/213), is the question put checked so the readings can be signed?  
  Recommended: **check the transcript and sign** (each is one tick to sign and tops the shortlist). Other options: flip the sides; leave. Approve? Y/N
- [ ] **HR-3** `femicide-inquiry`: Is the vote to set up an inquiry into femicides with us, against us, or out of play?  
  Recommended: **not placeable** (no CitizenGO stake is visible in an inquiry vote). Other options: with us; against us. Approve? Y/N
- [ ] **HR-4** `reclassify-run`: Is HR_RECLASSIFY=true run once on the Mini after taxonomy-hr v0.2?  
  Recommended: **skip it** (it would only rename the matched term; no area changes). Other options: run it. Approve? Y/N
- [ ] **HR-5** `taxonomy-native-read`: Who reads the Croatian term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `under-15-social-media` (2026-10-12); `media-freedom-act` (2026-10-12); `scope-calls` (2026-10-10); `textbook-term` (2026-10-16); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Hungary (HU)

- [ ] **HU-1** `edition-readers`: Does a Hungarian campaigner or channel get the Hungarian edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **HU-2** `rainbow-symbol-ban`: Is passing T/294 (the ban on symbols referring to sexual and gender orientations) with us, as Claude drafted, so its votes can be scored?  
  Recommended: **with us** (it is the only Hungarian bill line still `status: draft`; Chris has signed the others). Other options: against us; out of play. Approve? Y/N
- [ ] **HU-3** `amendments-reread`: Are the Hungarian amendment votes on T/122 and T/123 re-read now that the W-API serves the amendment PDFs?  
  Recommended: **re-read them** (the old blocker (the bot check) went when the access code arrived on 20 October). Other options: re-read through src/amendtext_hu.py; leave them unscored. Approve? Y/N
- [ ] **HU-4** `interpellation-replies`: Which side is ours on the votes accepting ministers' replies to interpellations on sex education and parents' rights (1 June) and same-sex marriage (8 June)?  
  Recommended: **read each** (HU5 counts interpellation votes, and both are on our ground). Other options: read each and write yea/nay; mark them not placeable. Approve? Y/N
- [ ] **HU-5** `watchlist-review`: Is the Hungarian watchlist (T/51, T/324, T/123, T/122, T/294, T/573, T/48, H/179) accepted as seeded (Hungary was not in the 10 October approvals)?  
  Recommended: **accept as seeded** (every entry is a bill Chris has already given a side or that is on our ground). Other options: amend it; a Hungarian campaigner reviews it. Approve? Y/N
- [ ] **HU-6** `referendum-permission`: Does Chris send the drafted email asking the Nemzeti Választási Iroda to let us read referendum initiatives on valasztas.hu (robots.txt Disallow: /)?  
  Recommended: **send the draft** (it is written, and the W-API precedent worked). Other options: leave the gap. Approve? Y/N
- [ ] **HU-7** `token-env-export`: Is the lasting fix for the W-API access code not being exported applied on the Mini (`export` in ~/runner/env, or `set -a` in tools/mini_run.sh)?  
  Recommended: **export it in ~/runner/env** (smallest change, and it touches no shared script). Other options: set -a in mini_run.sh; keep the hu-weekly workaround. Approve? Y/N
- [ ] **HU-8** `taxonomy-native-read`: Who reads the Hungarian term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `sovereignty-office` (2026-10-12); `hate-ads-law` (2026-10-11); `wapi-access` (2026-10-10); `karzat-and-rules` (2026-10-10); `earlier-terms` (2026-10-20); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Brazil (BR)

- [ ] **BR-1** `edition-readers`: Does a Brazilian campaigner or channel get the Brazilian edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **BR-2** `pec164-reading`: Which side is ours on the committee vote on PEC 164/2012 (right to life from conception), whose kind could not be read automatically?  
  Recommended: **Chris reads it** (it tops the shortlist: watched bill, abortion, split vote). Other options: Chris reads it and writes yea/nay; mark it not placeable; leave it unscored. Approve? Y/N
- [ ] **BR-3** `lexml-request`: Does CitizenGO ask the LexML team (lexml@senado.leg.br) to allow /busca/SRU for identified programs, one source for every state's laws?  
  Recommended: **send the request** (Chris said "Yes, both" on 13 October, but the ask is recorded as not sent). Other options: don't send. Approve? Y/N
- [ ] **BR-4** `almg-paging`: ALMG has not answered whether paging (p=, tp=) is allowed on its open-data API: chase it, or keep the capped one-by-one reads?  
  Recommended: **chase once** (the cap leaves gap lines on heavy days). Other options: chase once (protocolo 126599); wait; accept the cap. Approve? Y/N
- [ ] **BR-5** `vantage-point`: Is a Brazilian vantage point (a partner's machine, or a paid VPS) worth having for the five assemblies that answer neither the UK nor GitHub (RS, DF, ES, AP, MA)?  
  Recommended: **a partner's machine if one exists, otherwise go without** (no paid proxy or VPS without Chris; a partner machine costs nothing). Other options: a partner's machine in Brazil; a VPS (paid); go without. Approve? Y/N
- [ ] **BR-6** `reclassify-run`: Is BR_RECLASSIFY run once on the Mini after the 20 October watchlist change (PDL 3/2025 added)?  
  Recommended: **run it once** (the job says to run it after a watchlist change; no run is recorded). Other options: wait for the next term change. Approve? Y/N
- [ ] **BR-7** `taxonomy-native-read`: Who reads the Portuguese (Brazil) term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `terms-misogyny` (2026-10-10); `gambling-drugs` (2026-10-10); `edition-language` (2026-10-10); `watchlist-pdl` (2026-10-20); `parana-lexml` (2026-10-13); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Argentina (AR)

- [ ] **AR-1** `edition-readers`: Does a Argentine campaigner or channel get the Argentine edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **AR-2** `hcdn-followup`: Does Chris send the drafted follow-up to HCDN's open-data office (dtl.dgis@hcdn.gob.ar, cc dip@hcdn.gob.ar) about Diputados roll-call votes, unanswered since 12 October?  
  Recommended: **send it as drafted** (Diputados roll calls are the edition's biggest gap and every other route failed on 21 October). Other options: edit, then send; accept the gap. Approve? Y/N
- [ ] **AR-3** `unanimous-readings`: Are the two unanimous Senate readings on child abduction and trafficking (sen-acta-2486, sen-acta-2480) signed, or left?  
  Recommended: **strike them as not placeable** (a unanimous vote tells nobody apart). Other options: sign both; leave them unsigned. Approve? Y/N
- [ ] **AR-4** `reclassify-run`: Is AR_RECLASSIFY run once after Spanish taxonomy v0.6 (paliativ* no longer applies to Argentina), so stored rows lose the false palliative tag?  
  Recommended: **run it once** (a known wrong tag stays on stored rows until then). Other options: leave it. Approve? Y/N
- [ ] **AR-5** `taxonomy-native-read`: Who reads the Spanish (Argentina) term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `terms-watchlist` (2026-10-10); `hcdn-access` (2026-10-10); `actas-probe` (2026-10-21); `roster` (2026-10-21); `palliative-taxonomy` (2026-10-21); `provinces` (2026-10-13); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Mexico (MX)

- [ ] **MX-1** `edition-readers`: Does a Mexican campaigner or channel get the Mexican edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **MX-2** `nna-stance`: What is CitizenGO's position on the reforms to the Ley General de los Derechos de Niñas, Niños y Adolescentes (66/1483 and others), so votes such as dip-66-280 can be scored?  
  Recommended: **Claude drafts a direction per bill for Chris** (it is second on the shortlist (tier 1, four areas) and has no direction). Other options: mark them out of play; leave them for a person. Approve? Y/N
- [ ] **MX-3** `senate-robots`: Is the Senate's robots.txt `Disallow: /#test` taken as written (Senate out, MX4), or does CitizenGO ask the Senate's comunicación social for permission?  
  Recommended: **ask the Senate for permission, keeping it out until then** (MX4 kept it out, yet the scope still lists it as waiting on Chris (21 October)). Other options: take it as written; ask the Senate for permission; treat it as a typo. Approve? Y/N
- [ ] **MX-4** `runner-probe`: Does Chris dispatch a runner-side probe so Mexico's written questions (and the reservas reader) can be measured (sessions may not dispatch workflows)?  
  Recommended: **dispatch the probe** (nothing can be measured from the UK). Other options: leave it as a gap. Approve? Y/N
- [ ] **MX-5** `puebla-route`: Puebla's Congress was never emailed (no verified address): use the PNT transparency platform, find an address, or rely on the SCJN route?  
  Recommended: **the PNT formal route** (it needs no address; the SCJN reader covers the gap meanwhile). Other options: find an address and email; rely on the SCJN route. Approve? Y/N
- [ ] **MX-6** `campeche-slp-replies`: Campeche and San Luis Potosí have not answered the access emails of 12-13 October: chase them, or keep the gazette routes only?  
  Recommended: **chase once** (the gazette readers cover the gap meanwhile). Other options: wait; gazette routes only. Approve? Y/N
- [ ] **MX-7** `mexican-exit`: Does the Mini use a Mexican address (a VPN exit) for the five state congresses unreachable from the UK (Veracruz, Guanajuato, Nuevo León, Michoacán, Zacatecas)?  
  Recommended: **wait for the GitHub runner, then the SCJN fallback** (no VPN exit without Chris, and the free routes are not exhausted). Other options: a VPN exit (paid, needs Chris). Approve? Y/N
- [ ] **MX-8** `taxonomy-native-read`: Who reads the Spanish (Mexico) term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `terms` (2026-10-10); `runtime` (2026-10-10); `watchlist` (2026-10-10); `blocked-states` (2026-10-12); `states-watchlist` (2026-10-12); `5ca-canvases` (2026-10-23); `stance-signer` (2026-10-11).

## Latin America (LATAM)

- [ ] **LATAM-1** `edition-readers`: Does a Latin American campaigner or channel get the Latin American edition, or does it stay a DM to Chris alone?  
  Recommended: **stay a DM to Chris alone** (the same default Chris set for Canada on 22 October ("keep editions DM only"); nothing in the record asks for more). Other options: add a named campaigner; post to a channel. Approve? Y/N
- [ ] **LATAM-2** `gt-enmiendas-request`: Guatemala: does Chris send the drafted public-information request to the Congreso's Unidad de Información Pública for the texts of amendments voted in plenary?  
  Recommended: **send it after checking the address** (610 of 2,667 Guatemalan votes are on amendments with no readable text). Other options: don't send. Approve? Y/N
- [ ] **LATAM-3** `bo-gaceta-request`: Bolivia: does Chris send the drafted request to the Ministerio de la Presidencia (minpres@presidencia.gob.bo) about reaching the Gaceta Oficial from abroad?  
  Recommended: **send it** (the host times out from both the laptop and the Mini). Other options: don't send. Approve? Y/N
- [ ] **LATAM-4** `ec-fiscalizacion-request`: Ecuador: does Chris send the drafted request to the Asamblea for documented access to its information-request service, once the address is confirmed?  
  Recommended: **confirm the address and send** (credentials embedded in the site are never used (EC4), so a request is the only route). Other options: don't send. Approve? Y/N
- [ ] **LATAM-5** `gt-dca-probe`: Guatemala: does Chris dispatch the runner probe (probe-hosts.yml) for the Diario de Centro América before a reader is built?  
  Recommended: **dispatch the probe** (the gazette answered GitHub's runners on 9 October). Other options: leave it as a gap. Approve? Y/N
- [ ] **LATAM-6** `pe-tesseract`: Peru: is Tesseract installed on the Mini (brew install tesseract tesseract-lang) so scan-only vote records are read (X7 approved it; it has not been done)?  
  Recommended: **install it** (approved, free, and the step skips until then). Other options: leave the step skipping. Approve? Y/N
- [ ] **LATAM-7** `co-court-comunicados`: Colombia: does Chris ask the Constitutional Court to publish its press-release list as open data (the listing API needs a key we may not use)?  
  Recommended: **send a request** (the rulings file already feeds the court section; this adds the summaries). Other options: accept the gap. Approve? Y/N
- [ ] **LATAM-8** `access-replies`: Are the unanswered access requests chased once: Paraguay SILpy (9 October), Uruguay open data, El Salvador's missing votes (SV6), Guatemala's Constitutional Court (12 October)?  
  Recommended: **chase all once** (none has a recorded reply after 11-14 days). Other options: wait; close them as gaps. Approve? Y/N
- [ ] **LATAM-9** `cr-access`: Costa Rica's access request bounced: ask a third party (acontecer.co.cr or delfino.cr) for permission, find a Costa Rican vantage point, or stay parked?  
  Recommended: **ask a third party for permission** (the ground is live (a life-from-conception reform and a conversion-practices ban were filed this autumn)). Other options: a partner's machine in Costa Rica; stay parked. Approve? Y/N
- [ ] **LATAM-10** `pa-watchlist`: Panama: does the watchlist get entries (PA5 deferred; segLegis refused since 17 October)?  
  Recommended: **wait for the reply, then seed** (the source cannot be read until then). Other options: wait for the reply to the 12 October request, then seed; seed from what is on our ground now; keep it empty. Approve? Y/N
- [ ] **LATAM-11** `taxonomy-native-read`: Who reads the shared Spanish (Latin America) term list as a native speaker, using the review pack of 20 October?  
  Recommended: **send the review pack to the country's campaign lead** (the pack is already written; X4 approved the list without a native read and only a native reader catches wrong-side terms). Other options: Chris reads it himself; leave it approved as drafted (X4) without a native read. Approve? Y/N

Already decided (recorded as decided, for you to check): `structure` (2026-10-10); `no-paid-judge` (2026-10-10); `auto-checks` (2026-10-11); `gt-5376` (2026-10-11); `co-votes-court` (2026-10-10); `leave-flags` (2026-10-10); `portraits` (2026-10-12); `5ca-canvases` (2026-10-23).
