# Slovakia 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for sk in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc sk --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc sk --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/sk_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 1 proposed, 20 procedural (evidence only), 3 need reading, 19 confirmed (14 automatically).

## Proposed readings

### [ ] `56534` Návrh poslancov Národnej rady Slovenskej republiky Ondreja PROSTREDNÍKA a Lucie PLAVÁKOVEJ na vydanie zákona, ktorým sa mení zákon č. 36/2005 Z. z. o rodine a o

- **When / result:** 2025-06-03; Národná rada; Návrh neprešiel; Za 42, Proti 0, Abstain 97
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Ondreja PROSTREDNÍKA a Lucie PLAVÁKOVEJ na vydanie zákona, ktorým sa mení zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v z
- **Lobbies:** Za: PS 29, SaS 11, ? 1, SLOVENSKO 1. Abstain: SMER - SD 39, HLAS - SD 26, KDH 11, SLOVENSKO 9, SNS 8, ? 4
- Meaning: **Za** = voted to let the members' bill amending the Family Act move on from first reading to a second reading; **Proti** = voted against letting that bill amending the Family Act move on to a second reading. _(read by the free session judge)_
- **Proposed direction:** Za -2 (Voted Za on 9/673 (PS bill replacing parents' right to use reasonable means of upbringing with a duty to rais): for passing it, against CitizenGO's position.); Proti +2 (Voted Proti on 9/673 (PS bill replacing parents' right to use reasonable means of upbringing with a duty to rais): against passing it, with CitizenGO's position.)
- **Reasoning:** Area 9 (marriage and family). Bill direction on file for 9/673 (CONFIRMED): passing it is AGAINST us -- PS bill replacing parents' right to use reasonable means of upbringing with a duty to raise children without corporal punishment; read as state intrusion on parental discipline. This vote is a vote on the whole text or the motion itself, so Za is against us.
- **Auto-check:** left for a person: not placeable (unanimous (Za 42, Proti 0): it tells nobody apart)

## Procedural (evidence only once confirmed)

### [ ] `58271` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a dopl

- 2026-09-16; Procedural (Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to move the bill amending Slovakia's Family Act straight to its third reading without delay; **Proti** = against moving straight to third reading. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `58270` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a dopl

- 2026-09-16; Not scored (amendment reading, 2026-10-12): Amendments to the Family Act on paternity challenges, foundling anonymity and best interests of the child, plus effective date; no clear CitizenGO stake.
- Meaning: **Za** = to adopt the amendments put forward in the debate by deputy Puškárová to the bill amending Slovakia's Family Act; **Proti** = against adopting those amendments, leaving the bill's text as it stood. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `58269` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a dopl

- 2026-09-16; Procedural (Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to shorten the deadline for proposals submitted in the debate on the bill amending Slovakia's Family Act, speeding up its handling; **Proti** = against shortening the deadline. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `58251` Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a Zdenky MAČICOVEJ na vydanie zákona, ktor

- 2026-09-15; Not scored (amendment reading, 2026-10-12): Amendment only moves the effective date of the maintenance bill to 1 January 2027; technical.
- Meaning: **Za** = to adopt the amendments put forward in the debate by deputy Puškárová to the Family Act amendment bill (print 1252); **Proti** = against adopting those amendments, leaving the bill's text as it stood. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `58250` Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a Zdenky MAČICOVEJ na vydanie zákona, ktor

- 2026-09-15; Not scored (amendment reading, 2026-10-12): Amendment to the minimum maintenance bill (court may set lower child support for hardship, floor 50% of subsistence minimum); no CitizenGO stake.
- Meaning: **Za** = to adopt the amendments put forward in the debate by deputy Plaváková to the separate Family Act amendment bill (print 1252); **Proti** = against adopting those amendments, leaving the bill's text as it stood. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `58025` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa

- 2026-06-02; Procedural (Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to move the bill amending the Slovak Family Act straight on to its third reading immediately; **Proti** = to refuse to go straight to third reading, so the bill amending the Slovak Family Act is not voted on at once. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `58024` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa

- 2026-06-02; Not scored (amendment reading, 2026-10-12): Satirical amendment having MPs and ministers give newlyweds 500 euro at weddings; no CitizenGO stake.
- Meaning: **Za** = to adopt the amendments proposed in debate by MP Jakab to the bill amending the Slovak Family Act; **Proti** = to reject MP Jakab's amendments, leaving the bill amending the Slovak Family Act as it stood. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `58023` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa

- 2026-06-02; Not scored (amendment reading, 2026-10-12): Committee amendment is a technical renumbering of a cross-reference in the Family Act bill.
- Meaning: **Za** = to adopt the amendment from the joint committee report to the bill amending the Slovak Family Act, at second reading; **Proti** = to reject the joint committee report's amendment to the bill amending the Slovak Family Act. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `57920` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a dopl

- 2026-05-06; Procedural (Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to send Paula Puškárová's bill amending the Slovak Family Act to the named committees and set the deadline for them to discuss it; **Proti** = to refuse the committee referral and deadline for Paula Puškárová's bill amending the Slovak Family Act. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `57918` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa

- 2026-05-05; Procedural (Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = agrees which committees will examine the second proposed Family Act amendment (print 1272) and the deadline they have to discuss it; **Proti** = rejects the proposed committee assignment and deadline for the Family Act amendment (print 1272). _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `57871` Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a Zdenky MAČICOVEJ na vydanie zákona, ktor

- 2026-05-05; Procedural (Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a ): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = agrees which committees will examine the proposed Family Act amendment (print 1252) and the deadline they have to discuss it; **Proti** = rejects the proposed committee assignment and deadline for the Family Act amendment (print 1252). _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `56692` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- 2025-06-17; Not scored (amendment reading, 2026-10-12): Amendment only moves the effective date to 1 November 2025; technical.
- Meaning: **Za** = adopted the amendment tabled by Z. Plevíková to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that amendment, leaving the constitutional amendment as drafted. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `56691` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- 2025-06-17; Not scored (amendment reading, 2026-10-12): Amendment deletes the single-electoral-district rule for parliamentary elections; unrelated to CitizenGO areas.
- Meaning: **Za** = adopted the amendment tabled by M. Čellár to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that amendment, leaving the constitutional amendment as drafted. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `56688` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- 2025-06-17; Not scored (amendment reading, 2026-10-12): Amendment only changes the effective date to 1 September 2025; technical.
- Meaning: **Za** = adopted point 6 of J. Horecký's first amendment to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that point, leaving the constitutional amendment as drafted. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `56686` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- 2025-06-17; Not scored (amendment reading, 2026-10-12): Amendment only sets the constitutional amendment's effective date to 5 July 2025; technical.
- Meaning: **Za** = adopted the amendment tabled by Podmanický to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that amendment, leaving the constitutional amendment as drafted. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `56685` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- 2025-06-17; Procedural (Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších pr): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to speed up the handling of 9/733 (Government constitutional amendment, adopted 26 September 2025 (vote 56965: 90 for, 7 against)) (urgency or a shorter deadline); **Proti** = against speeding it up. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `56255` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - prvé čítanie. (Zlúč

- 2025-04-09; Procedural (Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších pr): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to agree the procedural motion (“Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa…”) on 9/733 (Government constitutional amendment, adopted 26 September 2025 (vote 56965: 90 for, 7 against)): the handling, not the substance; **Proti** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `55670` Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 370/2019 Z. z. o finančnej podpore činnosti cirkví a náboženských spoločností (tlač 511) - druhé čítanie. 

- 2024-11-27; Procedural (Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 370/2019 Z. z. o finančnej podpore činnosti cirkví a náboženských ): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = voted to move the government bill on financial support for churches and religious societies straight to its third reading; **Proti** = voted against moving that church funding bill straight to third reading. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `55669` Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 370/2019 Z. z. o finančnej podpore činnosti cirkví a náboženských spoločností (tlač 511) - druhé čítanie. 

- 2024-11-27; Not scored (amendment reading, 2026-10-12): Committee amendments to the church funding law fix a cross-reference and delete an obsolete annex; technical.
- Meaning: **Za** = voted to adopt points 1 and 2 of the committees' joint amendments to the government bill on financial support for churches and religious societies; **Proti** = voted against adopting those committee amendments to the church and religious society funding bill. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `55400` Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 370/2019 Z. z. o finančnej podpore činnosti cirkví a náboženských spoločností (tlač 511) - prvé čítanie. H

- 2024-10-23; Procedural (Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 370/2019 Z. z. o finančnej podpore činnosti cirkví a náboženských ): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = voted to refer the government bill on financial support for churches and religious societies to committees and set a deadline for their discussion; **Proti** = voted against that referral and deadline for the church funding bill. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `56689` 2025-06-17 Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení nes [amendment]: An amendment, an article or one point ('Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších pr'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Adds that health, bodily integrity and abuse-prevention education is part of general age-appropriate schooling without parental consent; narrows the consent rule slightly but could be a loophole. (text: https://www.nrsr.sk/web/Dynamic/Download.aspx?DocID=567691)
  - Meaning: **Za** = adopted J. Horecký's second amendment to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that amendment, leaving the constitutional amendment as drafted. _(read by the free session judge)_
- `56671` 2025-06-17 Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovenskej repu [other]: The kind of vote could not be read from its wording ('Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovenskej republiky k Eu'): read the question put, then write yea/nay.
- `55573` 2024-11-05 Návrh poslancov Národnej rady Slovenskej republiky Jany HANULlAKOVEJ, Veroniky VESLÁROVEJ a Richarda DUBOVICKÉ [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Jany HANULlAKOVEJ, Veroniky VESLÁROVEJ a Richarda DUBOVICKÉHO na vyda'): read the question put, then write yea/nay.
  - Meaning: **Za** = to let a bill amending the Family Act and the civil registers act move on to its second reading after the first reading; **Proti** = to stop that bill amending the Family Act and the civil registers act from moving on to a second reading. _(read by the free session judge)_

## Confirmed

### [x] `58272` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a dopl

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass, as a whole, the bill amending Slovakia's Family Act (print 1254) at third reading; **Proti** = against passing that bill. _(read by the free session judge)_

### [x] `58252` Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a Zdenky MAČICOVEJ na vydanie zákona, ktor

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Match of print 1252 to the paternity bill inferred from dates (TASR 6 May 2026); technical family law, no clear 5CA stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to pass, as a whole at second reading, the Family Act amendment bill (print 1252) as amended in debate; **Proti** = against passing that bill. _(read by the free session judge)_

### [x] `58027` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Ceremonial change to who may officiate weddings; no 5CA stake, consider not scoring; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to pass the bill amending the Slovak Family Act as a whole at third reading; **Proti** = to reject the bill amending the Slovak Family Act as a whole at third reading. _(read by the free session judge)_

### [x] `57935` Návrh poslancov Národnej rady Slovenskej republiky Ondreja PROSTREDNÍKA a Lucie PLAVÁKOVEJ na vydanie zákona, ktorým sa mení zákon č. 36/2005 Z. z. o rodine a o

- Za -2 / Proti +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to let the Prostredník and Plaváková bill amending the Slovak Family Act go forward to second reading; **Proti** = to stop the Prostredník and Plaváková bill amending the Slovak Family Act from going forward to second reading. _(read by the free session judge)_

### [x] `57919` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a dopl

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to let Paula Puškárová's bill amending the Slovak Family Act go forward to second reading; **Proti** = to stop Paula Puškárová's bill amending the Slovak Family Act from going forward to second reading. _(read by the free session judge)_

### [x] `57917` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Ceremonial change to who may officiate weddings; no 5CA stake, consider not scoring; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = moves the second proposed amendment to the Slovak Family Act (print 1272) on to its second reading in parliament; **Proti** = stops the proposed amendment to the Family Act (print 1272) from going on to a second reading. _(read by the free session judge)_

### [x] `57870` Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a Zdenky MAČICOVEJ na vydanie zákona, ktor

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Match of print 1252 to the paternity bill inferred from dates (TASR 6 May 2026); technical family law, no clear 5CA stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = moves the proposed amendment to the Slovak Family Act (print 1252) on to its second reading in parliament; **Proti** = stops the proposed amendment to the Family Act (print 1252) from going on to a second reading. _(read by the free session judge)_

### [x] `56965` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - tretie čítanie. Hla

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 9/733 (Government constitutional amendment, adopted 26 September 2025 (vote 56965: 90 for, 7 against)) as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `56690` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = adopted the amendment tabled by M. Čaučík to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that amendment, leaving the constitutional amendment as drafted. _(read by the free session judge)_

### [x] `56687` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = adopted J. Horecký's first amendment package (points 1 to 5) to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that package, leaving the constitutional amendment as drafted. _(read by the free session judge)_

### [x] `56684` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- Za -2 / Proti +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 9/733 (Government constitutional amendment, adopted 26 September 2025 (vote 56965: 90 for, 7 against)) outright at this stage (a motion to reject); **Proti** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `56672` Návrh poslancov Národnej rady Slovenskej republiky Anny ZÁBORSKEJ a Richarda VAŠEČKU na prijatie uznesenia Národnej rady Slovenskej republiky k odmietnutiu fina

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = voted to adopt the resolution rejecting funding for so-called abortion tourism and supporting member states' sovereignty on protecting life; **Proti** = voted against adopting that resolution on abortion tourism funding and member state sovereignty. _(read by the free session judge)_

### [x] `56356` Návrh poslancov Národnej rady Slovenskej republiky Anny ZÁBORSKEJ a Richarda VAŠEČKU na vydanie zákona, ktorým sa mení zákon č. 73/1986 Zb. o umelom prerušení t

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = voted to let the members' bill amending the law on termination of pregnancy move on from first reading to a second reading; **Proti** = voted against letting that bill amending the abortion law move on to a second reading. _(read by the free session judge)_

### [x] `56254` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - prvé čítanie. (Zlúč

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 9/733 (Government constitutional amendment, adopted 26 September 2025 (vote 56965: 90 for, 7 against)) as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `55671` Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 370/2019 Z. z. o finančnej podpore činnosti cirkví a náboženských spoločností (tlač 511) - tretie čítanie.

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = voted to pass, as a whole at third reading, the government bill on financial support for churches and religious societies; **Proti** = voted against passing the government bill on financial support for churches and religious societies. _(read by the free session judge)_

### [x] `55399` Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 370/2019 Z. z. o finančnej podpore činnosti cirkví a náboženských spoločností (tlač 511) - prvé čítanie. H

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = voted to let the government bill on financial support for churches and religious societies move on from first reading to a second reading; **Proti** = voted against letting that church funding bill move on to a second reading. _(read by the free session judge)_

### [x] `55364` Návrh poslanca Narodnej rady Slovenskej republiky Rastislava KRÁTKEHO na prijatie uznesenia Národnej rady Slovenskej republiky k uzneseniu Európskeho parlamentu

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt a Slovak parliament resolution responding to the European Parliament's call to write a right to abortion into the EU Charter of Fundamental Rights; **Proti** = to refuse to adopt that resolution on the European Parliament's call to add a right to abortion to the EU Charter. _(read by the free session judge)_

### [x] `55317` Návrh poslancov Národnej rady Slovenskej republiky Ondreja PROSTREDNÍKA, Lucie PLAVÁKOVEJ a Zory JAUROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 30

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to let the bill amending the law on religious freedom and the status of churches go forward from first reading to a second reading; **Proti** = to stop the bill amending the law on religious freedom and the status of churches at first reading, with no second reading. _(read by the free session judge)_

### [x] `55270` Návrh poslancov Národnej rady Slovenskej republiky Vladimíry MARCINKOVEJ, Vladimíra LEDECKÉHO a Ondreja DOSTÁLA na vydanie zákona, ktorým sa mení zákon č. 36/20

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Child-welfare technicality (foster care survives carers' divorce, per SITA 2 Sept 2024); no 5CA stake, consider not scoring; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to let the bill amending the Family Act go forward from first reading to a second reading; **Proti** = to stop the bill amending the Family Act at first reading, with no second reading. _(read by the free session judge)_

## Bill directions on file (inputs to the drafts; they place nobody)

- `9/733` with: Government constitutional amendment, adopted 26 September 2025 (vote 56965: 90 for, 7 against). Recognises two sexes only, gives Slovakia sovereignty on cultural and ethical questions, makes sex educa (draft)
- `9/393` with: PS bill easing church registration (first tier at 150 members instead of 50,000) and adding annual reports for churches; widens religious freedom for small faiths but adds state reporting duties. (confirmed)
- `9/266` with: Krátky's draft resolution rejecting the European Parliament's April 2024 call to put a right to abortion in the EU Charter, citing subsidiarity; passing it defends protection of life. (confirmed)
- `9/511` with: Government amendment raising and indexing state funding of churches and religious societies to minimum-wage growth (Act 344/2024); passing it strengthens churches' capacity to operate. (confirmed)
- `9/593` with: Záborská and Vašečka bill cutting the abortion-on-request limit from 12 to 8 weeks, to the point a heartbeat can be detected; passing it protects unborn children. (confirmed)
- `9/673` against: PS bill replacing parents' right to use reasonable means of upbringing with a duty to raise children without corporal punishment; read as state intrusion on parental discipline. (confirmed)
- `9/843` with: Záborská and Vašečka resolution rejecting EU funding of 'abortion tourism' and defending member states' sovereignty on abortion; passing it is pro-life. (confirmed)
- `9/1254` with: Puškárová's amendment raising minimum child maintenance from 30% to 100% of the child's subsistence minimum, signed 29 September 2026; passing it strengthens financial support for children of separate (confirmed)
- `9/1218` against: PS bill guaranteeing children a 'childhood without violence', banning corporal punishment by parents and weighing partner violence in custody cases; read as state intrusion on parental discipline. (confirmed)

