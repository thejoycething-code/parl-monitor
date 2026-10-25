# Poland 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for pl in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc pl --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc pl --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/pl_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 3 proposed, 62 procedural (evidence only), 16 need reading, 115 confirmed (105 automatically). 10 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Proposed readings

### [ ] `pl-10-48-48` poprawka 12

- **When / result:** 2025-12-18; Sejm; Za 0, Przeciw 418, Abstain 1
- **On:** Pkt. 20 Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy o zmianie ustawy o świadczeniu usług drogą elektroniczną oraz niektórych innych ustaw (druki nr 2069 i 2091)
- Meaning: **Za** = to adopt amendment 12 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Za +2 (Voted Za on amendment pl-10-48-48 (Requires domains to be removed from the blocking register and access restored within 48 ho): for adopting it, with CitizenGO's position.); Przeciw -2 (Voted Przeciw on amendment pl-10-48-48 (Requires domains to be removed from the blocking register and access restored within 48 ho): for rejecting it, against CitizenGO's position.)
- **Reasoning:** Area 7 (free speech and civil liberties). Amendment reading on file: adopting it is WITH us -- Requires domains to be removed from the blocking register and access restored within 48 hours when a decision is changed or quashed, a safeguard. A Za here adopts it, so Za is with us.
- **Amendment reading:** adopting it is with CitizenGO (Requires domains to be removed from the blocking register and access restored within 48 hours when a decision is changed or quashed, a safeguard.); text read: https://api.sejm.gov.pl/sejm/term10/prints/2069/2069.pdf
- **Auto-check:** left for a person: not placeable (unanimous (Za 0, Przeciw 418): it tells nobody apart)

### [ ] `pl-10-48-45` poprawka 5

- **When / result:** 2025-12-18; Sejm; Za 0, Przeciw 409
- **On:** Pkt. 20 Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy o zmianie ustawy o świadczeniu usług drogą elektroniczną oraz niektórych innych ustaw (druki nr 2069 i 2091)
- Meaning: **Za** = to adopt amendment 5 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Za +2 (Voted Za on amendment pl-10-48-45 (Removes trusted flaggers from those who can apply for blocking orders, narrowing who can s): for adopting it, with CitizenGO's position.); Przeciw -2 (Voted Przeciw on amendment pl-10-48-45 (Removes trusted flaggers from those who can apply for blocking orders, narrowing who can s): for rejecting it, against CitizenGO's position.)
- **Reasoning:** Area 7 (free speech and civil liberties). Amendment reading on file: adopting it is WITH us -- Removes trusted flaggers from those who can apply for blocking orders, narrowing who can seek content removal. A Za here adopts it, so Za is with us.
- **Amendment reading:** adopting it is with CitizenGO (Removes trusted flaggers from those who can apply for blocking orders, narrowing who can seek content removal.); text read: https://api.sejm.gov.pl/sejm/term10/prints/2069/2069.pdf
- **Auto-check:** left for a person: not placeable (unanimous (Za 0, Przeciw 409): it tells nobody apart)

### [ ] `pl-10-48-43` poprawka 3

- **When / result:** 2025-12-18; Sejm; Za 0, Przeciw 275, Abstain 136
- **On:** Pkt. 20 Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy o zmianie ustawy o świadczeniu usług drogą elektroniczną oraz niektórych innych ustaw (druki nr 2069 i 2091)
- Meaning: **Za** = to adopt amendment 3 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Za +2 (Voted Za on amendment pl-10-48-43 (Deletes the power to order blocking of content that "praises" an offence, removing a vague): for adopting it, with CitizenGO's position.); Przeciw -2 (Voted Przeciw on amendment pl-10-48-43 (Deletes the power to order blocking of content that "praises" an offence, removing a vague): for rejecting it, against CitizenGO's position.)
- **Reasoning:** Area 7 (free speech and civil liberties). Amendment reading on file: adopting it is WITH us -- Deletes the power to order blocking of content that "praises" an offence, removing a vague speech restriction. A Za here adopts it, so Za is with us.
- **Amendment reading:** adopting it is with CitizenGO (Deletes the power to order blocking of content that "praises" an offence, removing a vague speech restriction.); text read: https://api.sejm.gov.pl/sejm/term10/prints/2069/2069.pdf
- **Auto-check:** left for a person: not placeable (unanimous (Za 0, Przeciw 275): it tells nobody apart)

## Procedural (evidence only once confirmed)

### [ ] `pl-10-63-35` poprawka 10

- 2026-07-31; Not scored (amendment reading, 2026-10-12): Deletes article 3, which only amends a procedural rule on enforcement complaints in administrative execution; technical, no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 10 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-63-33` poprawka 8

- 2026-07-31; Not scored (amendment reading, 2026-10-12): Sets a one-month decision deadline and puts the burden of proof on the inspected firm over returning seized documents; procedural, no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 8 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-63-32` poprawka 7

- 2026-07-31; Not scored (amendment reading, 2026-10-12): Limits vetted researchers' use of platform data to the stated project and revokes status on misuse; a data protection rule with no clear CitizenGO stake.
- Meaning: **Za** = to adopt amendment 7 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-63-31` poprawki nr 3 i 5

- 2026-07-31; Not scored (amendment reading, 2026-10-12): Requires the data protection authority and other bodies to be consulted before trusted flagger and vetted researcher status is granted; procedural vetting, no clear CitizenGO stake.
- Meaning: **Za** = to adopt amendments 3 and 5 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-63-29` poprawka 1

- 2026-07-31; Not scored (amendment reading, 2026-10-12): Lets the digital services coordinator ask UOKiK or KRRiT to supplement their annual report within set deadlines; a technical oversight rule with no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 1 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-58-81` poprawka 36

- 2026-05-29; Not scored (amendment reading, 2026-10-12): Lewica amendment deleting art 152, which would add a partner section to the security vetting questionnaire; a minor administrative trim of the bill with no clear CitizenGO stake.
- Meaning: **Za** = to adopt amendment 36 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-58-77` poprawka 31

- 2026-05-29; Not scored (amendment reading, 2026-10-12): Lewica amendment deleting a point in the intelligence services law (art 95 pkt 6), apparently a consolidation change with no clear CitizenGO stake.
- Meaning: **Za** = to adopt amendment 31 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-58-61` poprawka 39

- 2026-05-29; Not scored (amendment reading, 2026-10-12): Consequential wording on documents proving the agreement ended; technical.
- Meaning: **Za** = to adopt amendment 39 to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-58-60` poprawka 15

- 2026-05-29; Not scored (amendment reading, 2026-10-12): Clarifies how a one-sided notarial declaration ends the agreement; technical.
- Meaning: **Za** = to adopt amendment 15 to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-58-133` poprawka 4

- 2026-05-29; Not scored (amendment reading, 2026-10-12): Senate amendment clarifying the transitional rule so the new procedural article applies only to steps taken after entry into force; technical.
- Meaning: **Za** = to adopt amendment 4 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-58-132` poprawka 3

- 2026-05-29; Not scored (amendment reading, 2026-10-12): Senate amendment adding "im" in article 10 so the duty to file a pleading covers both parties; drafting only.
- Meaning: **Za** = to adopt amendment 3 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-58-130` poprawka 1

- 2026-05-29; Not scored (amendment reading, 2026-10-12): Senate amendment trimming a cross-reference in article 6 to the Civil Procedure Code; drafting only.
- Meaning: **Za** = to adopt amendment 1 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-58-2` wniosek o uzupełnienie porządku dziennego oraz wniosek o skrócenie terminu, o którym mowa w art. 44 ust. 3 regulaminu Sejmu w sprawie sprawozdania z druku nr 25

- 2026-05-27; Not scored (amendment reading, 2026-10-12): Procedural motion to add the committee report to the agenda and shorten the deadline; not an amendment to the text.
- Meaning: **Za** = added the committee report on print 2594, the act implementing the cohabitation contracts law, to the Sejm agenda and shortened the usual waiting period; **Przeciw** = refused to add the report to the agenda or shorten the waiting period. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-58-1` wniosek o uzupełnienie porządku dziennego oraz wniosek o skrócenie terminu, o którym mowa w art. 44 ust. 3 regulaminu Sejmu w sprawie sprawozdania z druku nr 25

- 2026-05-27; Not scored (amendment reading, 2026-10-12): Procedural motion to add the committee report to the agenda and shorten the deadline; not an amendment to the text.
- Meaning: **Za** = added the committee report on print 2593, the registered cohabitation contracts bill, to the Sejm agenda and shortened the usual waiting period; **Przeciw** = refused to add the report to the agenda or shorten the waiting period. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-57-90` poprawka 20

- 2026-05-15; Not scored (amendment reading, 2026-10-12): KO transitional amendment applying the new article 4[1] to pending cases; procedural, no clear CitizenGO stake.
- Meaning: **Za** = to adopt amendment 20 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-57-89` poprawka 19

- 2026-05-15; Not scored (amendment reading, 2026-10-12): KO amendment replacing "social" with "non-governmental" organisations in article 16; terminology only.
- Meaning: **Za** = to adopt amendment 19 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-57-88` poprawka 18

- 2026-05-15; Not scored (amendment reading, 2026-10-12): KO amendment adding "or registered office" to the venue rule in article 15; technical.
- Meaning: **Za** = to adopt amendment 18 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-57-86` poprawka 15

- 2026-05-15; Not scored (amendment reading, 2026-10-12): KO amendment renaming chapter 3 as claims constituting abuse of procedure; a heading change only.
- Meaning: **Za** = to adopt amendment 15 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-57-85` poprawka 14

- 2026-05-15; Not scored (amendment reading, 2026-10-12): KO amendment renaming chapter 2 as manifestly unfounded claims; a heading change only.
- Meaning: **Za** = to adopt amendment 14 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-57-82` poprawki nr 11 i 17

- 2026-05-15; Not scored (amendment reading, 2026-10-12): KO amendments deleting article 6 and creating a new chapter 3a on other suits meant to suppress debate; structural reorganisation with unclear net effect.
- Meaning: **Za** = to adopt amendments 11 and 17 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-57-79` poprawki nr 7-8

- 2026-05-15; Not scored (amendment reading, 2026-10-12): KO procedural amendments on the security deposit rules (consecutive provisions and deadline); no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 7 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-57-78` poprawka 6

- 2026-05-15; Not scored (amendment reading, 2026-10-12): KO procedural amendment on costs of counterclaims in the security deposit rules; no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 6 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-57-76` poprawka 4

- 2026-05-15; Not scored (amendment reading, 2026-10-12): KO amendment redrafting a category in article 2 to cover suspected offences or administrative penalties; a scope and drafting detail with unclear effect on CitizenGO.
- Meaning: **Za** = to adopt amendment 4 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-57-73` poprawka 1

- 2026-05-15; Not scored (amendment reading, 2026-10-12): KO amendment retitling the anti-SLAPP law to say it covers civil proceedings; a labelling change with no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 1 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-53-64` poprawka 2

- 2026-03-13; Not scored (amendment reading, 2026-10-12): KO technical amendment aligning the registrar's notice about criminal liability for false statements in the non-court divorce procedure; drafting only.
- Meaning: **Za** = adopting amendment 2 to the government bill amending the Family and Guardianship Code, changing the bill's text; **Przeciw** = rejecting amendment 2, leaving that part of the Family and Guardianship Code bill as it stood. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-53-63` poprawka 1

- 2026-03-13; Not scored (amendment reading, 2026-10-12): KO technical amendment changing "zapewnienie" to plural in the non-court divorce provision; no substantive effect on CitizenGO's stake.
- Meaning: **Za** = adopting amendment 1 to the government bill amending the Family and Guardianship Code, changing the bill's text; **Przeciw** = rejecting amendment 1, leaving that part of the Family and Guardianship Code bill as it stood. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-51-78` wniosek o przystąpienie do drugiego czytania bez kierowania projektu do komisji

- 2026-02-13; Procedural (wniosek o przystąpienie do drugiego czytania bez kierowania projektu do komisji): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = moving straight to the second reading of the resolution setting up the extraordinary committee on the status of close persons, without first sending it to a committee; **Przeciw** = opposing a straight move to second reading, so the resolution setting up the committee on the status of close persons would first go to a committee. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-48-56` poprawki nr 38-39

- 2025-12-18; Not scored (amendment reading, 2026-10-12): Senate technical amendment on service of documents, inspections or fines procedure, or commencement; no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 38 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-48-55` poprawka 31

- 2025-12-18; Not scored (amendment reading, 2026-10-12): Senate technical amendment on service of documents, inspections or fines procedure, or commencement; no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 31 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-48-54` poprawka 28

- 2025-12-18; Not scored (amendment reading, 2026-10-12): Senate technical amendment on service of documents, inspections or fines procedure, or commencement; no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 28 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-48-53` poprawka 27

- 2025-12-18; Not scored (amendment reading, 2026-10-12): Senate technical amendment on service of documents, inspections or fines procedure, or commencement; no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 27 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-48-52` poprawka 25

- 2025-12-18; Not scored (amendment reading, 2026-10-12): Senate technical amendment on service of documents, inspections or fines procedure, or commencement; no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 25 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-48-51` poprawka 21

- 2025-12-18; Not scored (amendment reading, 2026-10-12): Senate technical amendment on service of documents, inspections or fines procedure, or commencement; no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 21 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-48-50` poprawka 16

- 2025-12-18; Not scored (amendment reading, 2026-10-12): Senate technical amendment on service of documents, inspections or fines procedure, or commencement; no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 16 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-48-49` poprawki nr 15, 17-18 i 26

- 2025-12-18; Not scored (amendment reading, 2026-10-12): Bundle of Senate wording changes on court appeal, procedural code application and inspection; no clear CitizenGO stake.
- Meaning: **Za** = to adopt amendments 15 and 17 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-48-46` poprawka 9

- 2025-12-18; Not scored (amendment reading, 2026-10-12): Makes the list of evidence the provider must hand over illustrative; procedural.
- Meaning: **Za** = to adopt amendment 9 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-48-42` poprawki nr 2, 6-8, 10, 13-14, 19-20, 22-24, 29-30 oraz 32-37

- 2025-12-18; Not scored (amendment reading, 2026-10-12): Bundle of Senate drafting, conjunction, publication and register-wording corrections with no clear CitizenGO stake.
- Meaning: **Za** = to adopt amendments 2 and 6 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-79` poprawka 53

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Court-procedure wording for forwarding appeals; technical.
- Meaning: **Za** = to adopt amendment 53 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-78` poprawki nr 48 i 50

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Appeals of regulator decisions to the competition court; procedural.
- Meaning: **Za** = to adopt amendments 48 and 50 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-77` poprawki nr 46-47

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Appeals of fines to the competition court; procedural.
- Meaning: **Za** = to adopt amendment 46 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-75` poprawki nr 43 i 51

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Appeal timing and removal of the word "immediately" in procedure; technical.
- Meaning: **Za** = to adopt amendments 43 and 51 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-74` poprawka 42

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Appeal route for procedural decisions to the competition court; procedural.
- Meaning: **Za** = to adopt amendment 42 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-72` poprawka 38

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Technical cross-reference correction.
- Meaning: **Za** = to adopt amendment 38 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-71` poprawka 37

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Defines inspection powers of observers; technical.
- Meaning: **Za** = to adopt amendment 37 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-70` poprawka 36

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Technical correction in the data-access provisions.
- Meaning: **Za** = to adopt amendment 36 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-69` poprawka 35

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Clarifies a data-access cross-reference; technical.
- Meaning: **Za** = to adopt amendment 35 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-68` poprawka 34

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Proportionality test for researcher data access; technical.
- Meaning: **Za** = to adopt amendment 34 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-67` poprawka 33

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Inspection protocol signing arrangements; technical.
- Meaning: **Za** = to adopt amendment 33 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-66` poprawka 32

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Inspection protocol and objection procedure for audited entities; technical.
- Meaning: **Za** = to adopt amendment 32 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-65` poprawka 31

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Makes a certification decision final; technical.
- Meaning: **Za** = to adopt amendment 31 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-64` poprawka 30

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Vetted researcher data-access application wording; no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 30 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-62` poprawka 27

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Deletes cross-references to the coordinator article; technical.
- Meaning: **Za** = to adopt amendment 27 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-61` poprawka 26

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Moves resolution of jurisdiction disputes between authorities to an administrative court; procedural.
- Meaning: **Za** = to adopt amendment 26 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-60` poprawka 23

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Gives customs and police authorities procedural standing in court proceedings; procedural, no clear stake.
- Meaning: **Za** = to adopt amendment 23 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-59` poprawka 22

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Technical cross-reference correction in the court objection article.
- Meaning: **Za** = to adopt amendment 22 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-57` poprawka 19

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Re-words deadlines for police and prosecutors in the decision procedure; procedural drafting.
- Meaning: **Za** = to adopt amendment 19 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-55` poprawka 13

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Technical cross-reference correction consequential on other amendments.
- Meaning: **Za** = to adopt amendment 13 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-50` poprawka 3

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Narrows the listed fiscal-penal-code offences in the blocking-order article; tax and customs matters, no CitizenGO stake.
- Meaning: **Za** = to adopt amendment 3 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-45-49` poprawka 2

- 2025-11-21; Not scored (amendment reading, 2026-10-12): Grammatical correction (plural) in the DSA bill content-blocking article; no policy effect.
- Meaning: **Za** = to adopt amendment 2 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-21-82` wniosek o przejście do drugiego czytania bez kierowania do komisji

- 2024-11-08; Procedural (wniosek o przejście do drugiego czytania bez kierowania do komisji): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = voted to go straight to second reading, without sending to committee, the draft resolution changing the membership of the special committee on abortion bills; **Przeciw** = voted against skipping committee, so the draft resolution on that special committee would be referred to a committee first. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-21-81` wniosek o skrócenie terminu, o którym mowa w art. 37 ust. 4 regulaminu Sejmu w sprawie przedłożenia z druku nr 789

- 2024-11-08; Not scored (amendment reading, 2026-10-12): Procedural motion to shorten a deadline for a resolution changing the membership of the abortion law special committee; not a vote on substance.
- Meaning: **Za** = voted to shorten the waiting period required by the Sejm's rules before the proposal in paper 789, on the committee for abortion bills, could be taken up; **Przeciw** = voted against shortening that waiting period, so the normal delay would apply to paper 789. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-10-1-39` wniosek mniejszości 4

- 2023-11-29; Not scored (amendment reading, 2026-10-12): Minority motion requiring yearly technology assessment and a report to the Sejm on IVF; oversight reporting with no clear CitizenGO stake.
- Meaning: **Za** = to adopt the committee minority's motion to 10/31 (state-funded IVF programme); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `pl-10-67-9` 2026-10-20 poprawka 2 [amendment]: An amendment, an article or one point ('poprawka 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 2 to 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-67-8` 2026-10-20 wniosek mniejszości 2 [amendment]: An amendment, an article or one point ('wniosek mniejszości 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt the committee minority's motion to 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-67-7` 2026-10-20 wniosek mniejszości 1 [amendment]: An amendment, an article or one point ('wniosek mniejszości 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt the committee minority's motion to 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-67-6` 2026-10-20 poprawka 1 [amendment]: An amendment, an article or one point ('poprawka 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 1 to 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-65-89` 2026-09-18 wniosek mniejszości 1 [amendment]: An amendment, an article or one point ('wniosek mniejszości 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt the committee minority's motion to the text “Pkt. 14 Sprawozdanie Komisji o poselskim projekcie ustawy o wychowaniu patriotycznym…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-64-63` 2026-09-04 poprawka 1 [amendment]: An amendment, an article or one point ('poprawka 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Check (text: https://api.sejm.gov.pl/sejm/term10/prints/2993/2993-uchwa%C5%82a.docx)
  - Meaning: **Za** = to adopt amendment 1 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-63-30` 2026-07-31 poprawka 2 [amendment]: An amendment, an article or one point ('poprawka 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Check council composition effect (text: https://api.sejm.gov.pl/sejm/term10/prints/2815-A/2815-A.pdf)
  - Meaning: **Za** = to adopt amendment 2 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-61-35` 2026-07-03 poprawki nr 4 oraz 6-8 [amendment]: An amendment, an article or one point ('poprawki nr 4 oraz 6-8'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 4 to the text “Pkt. 9 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o prawach…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-58-59` 2026-05-29 poprawka 12 [amendment]: An amendment, an article or one point ('poprawka 12'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Check. (text: https://api.sejm.gov.pl/sejm/term10/prints/2593-A/2593-A.pdf)
  - Meaning: **Za** = to adopt amendment 12 to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-52-78` 2026-02-27 głosowanie nad przyjęciem wniosku z druków. [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku z druków.'): read the question put, then write yea/nay.
  - Meaning: **Za** = to approve the membership of the special committee that will examine bills on the status of a closest person in a relationship and on cohabitation agreements; **Przeciw** = to reject the proposed membership of that special committee on closest-person status and cohabitation agreements. _(read by the free session judge)_
- `pl-10-48-44` 2025-12-18 poprawka 4 [amendment]: An amendment, an article or one point ('poprawka 4'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Check against the Sejm text of art. 11a and 11m. (text: https://api.sejm.gov.pl/sejm/term10/prints/2069/2069.pdf)
  - Meaning: **Za** = to adopt amendment 4 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-45-48` 2025-11-21 poprawki nr 1, 7, 11, 15, 17-18, 20, 24-25, 39, 49, 52 i 55 [amendment]: An amendment, an article or one point ('poprawki nr 1, 7, 11, 15, 17-18, 20, 24-25, 39, 49, 52 i 55'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Amendment text not readable.
  - Meaning: **Za** = to adopt amendments 1, 7, 11, 15 and 17 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-12-17` 2024-05-23 poprawka 2 [amendment]: An amendment, an article or one point ('poprawka 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 2 to the text “Pkt. 4 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie sygnalistów (druki nr…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-10-14` 2024-04-26 poprawki nr 1-3 [amendment]: An amendment, an article or one point ('poprawki nr 1-3'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 1 to the text “Pkt. 3 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o pomocy…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-9-38` 2024-04-12 wniosek o niezwłoczne przystąpienie do drugiego czytania projektu ustawy [other]: The kind of vote could not be read from its wording ('wniosek o niezwłoczne przystąpienie do drugiego czytania projektu ustawy'): read the question put, then write yea/nay.
  - Meaning: **Za** = to move straight to the second reading of the resolution setting up a special committee to examine bills on the right to abortion; **Przeciw** = to refuse an immediate second reading of the resolution setting up a special committee on abortion bills. _(read by the free session judge)_
- `pl-10-1-36` 2023-11-29 poprawki nr 1 i 4 [amendment]: An amendment, an article or one point ('poprawki nr 1 i 4'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Amendments 1 and 4 to the public IVF funding bill: second-reading text not found in the sources reached, so direction cannot be judged. (text: https://api.sejm.gov.pl/sejm/term10/prints/69/69.pdf)
  - Meaning: **Za** = to adopt amendments 1 and 4 to 10/31 (state-funded IVF programme); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

## Confirmed

### [x] `pl-10-67-5` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-23 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-67-4` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-23 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/611 (partial decriminalisation of abortion and of helping a woman to one) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-67-3` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-23 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/611 (partial decriminalisation of abortion and of helping a woman to one) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-67-10` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-23 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-65-11` głosowanie nad ponownym uchwaleniem ustawy

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/2111 (Implementing act for 10/2110) again, overriding the President's veto; **Przeciw** = against passing it again, so the veto stands. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-65-10` głosowanie nad ponownym uchwaleniem ustawy

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/2110 (registered cohabitation contracts) again, overriding the President's veto; **Przeciw** = against passing it again, so the veto stands. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-63-36` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-63-34` poprawka 9

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 9 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-61-40` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/2623 (repeals the duty to use gender-neutral job titles in job adverts) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-99` poprawka 64

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 64 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-98` poprawka 63

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 63 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-97` poprawka 62

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 62 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-96` poprawka 61

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 61 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-95` poprawka 60

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 60 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-94` poprawka 59

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 59 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-93` poprawka 58

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 58 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-92` poprawki nr 55-56

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 55 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-91` poprawka 54

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 54 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-90` poprawka 53

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 53 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-89` poprawka 51

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 51 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-88` poprawka 50

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 50 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-87` poprawka 49

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 49 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-86` poprawka 48

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 48 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-85` poprawka 47

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 47 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-84` poprawka 43

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 43 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-83` poprawki nr 39-42

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 39 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-82` poprawka 37

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 37 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-80` poprawki nr 35 i 52

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 35 and 52 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-79` poprawki nr 34 i 65

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 34 and 65 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-78` poprawka 32

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 32 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-76` poprawka 25

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 25 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-75` poprawki nr 23-24 i 33

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 23 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-74` poprawka 19

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 19 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-73` poprawka 18

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 18 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-72` poprawka 13

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 13 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-71` poprawki nr 8-12, 14-17, 20-22, 26-30 i 57

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 8 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-70` poprawka 7

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 7 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-69` poprawka 6

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 6 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-68` poprawka nr 5, wniosek mniejszości nr 3

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 5 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-67` poprawka nr 4, wniosek mniejszości nr 2

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 4 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-66` poprawka nr 3, wniosek mniejszości nr 1

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 3 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-65` poprawka 2

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 2 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-64` poprawki nr 1, 38 oraz 44-46

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 1 and 38 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-63` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/2111 (Implementing act for 10/2110) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-62` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/2110 (registered cohabitation contracts) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-58` wniosek mniejszości 2

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt the committee minority's motion to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-57` wniosek mniejszości 1

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt the committee minority's motion to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-56` poprawki nr 4-5, 7, 11, 14, 36 i 38

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 4 to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-55` poprawki nr 1-3, 6, 8-10, 13, 16-35, 37 i 40

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 1 to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-54` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/2110 (registered cohabitation contracts) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-131` poprawka 2

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 2 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-103` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/2111 (Implementing act for 10/2110) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-102` poprawka 68

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 68 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-101` poprawka 67

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 67 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-100` poprawka 66

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 66 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-91` głosowanie nad całością projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-87` poprawka 16

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 16 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-84` poprawka 13

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 13 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-83` poprawka 12

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 12 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-81` poprawka 10

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 10 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-80` poprawka 9

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 9 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-77` poprawka 5

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 5 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-75` poprawka 3

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 3 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-74` poprawka 2

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 2 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-53-66` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = passing the government bill amending the Family and Guardianship Code and related laws as a whole; **Przeciw** = voting against passing the government bill amending the Family and Guardianship Code and related laws as a whole. _(read by the free session judge)_

### [x] `pl-10-53-65` poprawka 3

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = adopting amendment 3 to the government bill amending the Family and Guardianship Code, changing the bill's text; **Przeciw** = rejecting amendment 3, leaving that part of the Family and Guardianship Code bill as it stood. _(read by the free session judge)_

### [x] `pl-10-53-62` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = rejecting the whole government bill amending the Family and Guardianship Code and related laws, so it would go no further; **Przeciw** = refusing to reject the government bill amending the Family and Guardianship Code, so it continues through the Sejm. _(read by the free session judge)_

### [x] `pl-10-51-79` głosowanie nad całością projektu.

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Procedural: creates the committee for 10/2110 and 10/2111 (both against us); confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = passing the resolution as a whole to set up an extraordinary committee for laws on the legal status of close persons; **Przeciw** = voting against the resolution to set up an extraordinary committee for laws on the legal status of close persons. _(read by the free session judge)_

### [x] `pl-10-51-77` wniosek o odrzucenie projektu uchwały w pierwszym czytaniu

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Procedural: creates the committee for 10/2110 and 10/2111 (both against us); confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = rejecting at first reading the draft resolution to set up an extraordinary committee for laws on the legal status of close persons, so it would go no further; **Przeciw** = refusing to reject the draft resolution setting up an extraordinary committee on the status of close persons, so it continues. _(read by the free session judge)_

### [x] `pl-10-51-73` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/2111 (Implementing act for 10/2110) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-51-72` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/2110 (registered cohabitation contracts) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-50-105` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = rejecting at first reading the government bill amending the Family and Guardianship Code and related laws, so it would go no further; **Przeciw** = refusing to reject the government bill amending the Family and Guardianship Code at first reading, so it continues through the Sejm. _(read by the free session judge)_

### [x] `pl-10-48-47` poprawka 11

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 11 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-41` poprawka 1

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 1 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-80` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-76` poprawki nr 44-45

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 44 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-73` poprawki nr 40-41

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 40 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-63` poprawki nr 28-29

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 28 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-58` poprawka 21

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 21 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-56` poprawki nr 16, 54 oraz 56-57

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 16 and 54 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-54` poprawki nr 8-9

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 8 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-53` poprawki nr 6, 10 i 14

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 6, 10 and 14 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-52` poprawka 5

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 5 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-51` poprawki nr 4 i 12

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 4 and 12 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-47` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-43-70` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-41-30` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/1603 (compulsory religion or ethics, two hours a week, in every school; reverses the 2024-25 cuts to religion…) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-30-16` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/876 (extends hate-speech and hate-crime protection to disability, age, sex and sexual orientation) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-30-15` poprawka 9

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 9 to 10/876 (extends hate-speech and hate-crime protection to disability, age, sex and sexual orientation); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-30-14` poprawki nr 2, 5 i 11

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 2, 5 and 11 to 10/876 (extends hate-speech and hate-crime protection to disability, age, sex and sexual orientation); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-30-13` poprawki nr 1, 4 i 10

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 1, 4 and 10 to 10/876 (extends hate-speech and hate-crime protection to disability, age, sex and sexual orientation); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-30-12` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/876 (extends hate-speech and hate-crime protection to disability, age, sex and sexual orientation) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-25-12` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/876 (extends hate-speech and hate-crime protection to disability, age, sex and sexual orientation) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-21-83` głosowanie nad całością projektu

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Procedural: committee membership only; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = voted to pass, as a whole, the draft resolution changing the membership of the special committee examining the bills on the right to abortion; **Przeciw** = voted against passing that draft resolution on the special committee examining the abortion bills. _(read by the free session judge)_

### [x] `pl-10-21-38` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/611 (partial decriminalisation of abortion and of helping a woman to one) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-16-81` głosowanie nad całością projektu.

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): NIK audit of KRRiT 2016-2024, a coalition-versus-PiS fight over regulators; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to pass the resolution as a whole, asking the Supreme Audit Office to inspect the work of the national broadcasting regulator; **Przeciw** = to reject the resolution as a whole that asks the Supreme Audit Office to inspect the national broadcasting regulator. _(read by the free session judge)_

### [x] `pl-10-16-80` poprawka 4

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): NIK audit of KRRiT 2016-2024, a coalition-versus-PiS fight over regulators; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to adopt amendment 4 to the draft resolution asking the audit office to inspect the broadcasting regulator; **Przeciw** = to reject amendment 4, leaving the draft resolution on the audit office inspecting the broadcasting regulator as it stood. _(read by the free session judge)_

### [x] `pl-10-16-79` poprawka 3

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): NIK audit of KRRiT 2016-2024, a coalition-versus-PiS fight over regulators; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to adopt amendment 3 to the draft resolution asking the audit office to inspect the broadcasting regulator; **Przeciw** = to reject amendment 3, leaving the draft resolution on the audit office inspecting the broadcasting regulator as it stood. _(read by the free session judge)_

### [x] `pl-10-16-78` poprawka 2

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): NIK audit of KRRiT 2016-2024, a coalition-versus-PiS fight over regulators; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to adopt amendment 2 to the draft resolution asking the audit office to inspect the broadcasting regulator; **Przeciw** = to reject amendment 2, leaving the draft resolution on the audit office inspecting the broadcasting regulator as it stood. _(read by the free session judge)_

### [x] `pl-10-16-77` poprawka 1

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): NIK audit of KRRiT 2016-2024, a coalition-versus-PiS fight over regulators; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to adopt amendment 1 to the draft resolution asking the audit office to inspect the broadcasting regulator; **Przeciw** = to reject amendment 1, leaving the draft resolution on the audit office inspecting the broadcasting regulator as it stood. _(read by the free session judge)_

### [x] `pl-10-16-76` wniosek o przystąpienie do głosowania nad projektem bez odsyłania go do komisji

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): NIK audit of KRRiT 2016-2024, a coalition-versus-PiS fight over regulators; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to vote straight away on the draft resolution asking the audit office to inspect the broadcasting regulator, without sending it back to committee; **Przeciw** = to refuse to vote straight away on that draft resolution, so it could be sent back to committee first. _(read by the free session judge)_

### [x] `pl-10-15-9` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/176 (decriminalises abortion up to 12 weeks with the woman's consent) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-15-8` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/176 (decriminalises abortion up to 12 weeks with the woman's consent) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-10-19` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/29 (protects expressing views grounded in one's religion in the Criminal Code) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-9-39` głosowanie nad całością projektu.

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Procedural: creates the committee that handles abortion bills; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to pass the resolution setting up and choosing the members of a special committee to examine the bills on abortion law; **Przeciw** = to reject the resolution setting up a special committee to examine the bills on abortion law. _(read by the free session judge)_

### [x] `pl-10-9-31` wniosek o odrzucenie projektu z druku nr 224 w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/176 (decriminalises abortion up to 12 weeks with the woman's consent) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-9-30` wniosek o odrzucenie projektu z druku nr 223 w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/176 (decriminalises abortion up to 12 weeks with the woman's consent) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-9-29` wniosek o odrzucenie projektu z druku nr 177 w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/176 (decriminalises abortion up to 12 weeks with the woman's consent) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-9-28` wniosek o odrzucenie projektu z druku nr 176 w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/176 (decriminalises abortion up to 12 weeks with the woman's consent) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-6-16` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/26 (bans assemblies promoting same-sex relations or gender change) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-6-15` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/25 (withdraw from the Istanbul Convention and draft a family-rights convention) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-1-40` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/31 (state-funded IVF programme) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-1-38` poprawka nr 3, wniosek mniejszości nr 3

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 3 to 10/31 (state-funded IVF programme); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-1-37` wniosek mniejszości 1

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt the committee minority's motion to 10/31 (state-funded IVF programme); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-1-31` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/31 (state-funded IVF programme) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `pl-10-67-136` 2026-10-22 poprawka 15
- `pl-10-63-44` 2026-07-31 wniosek o odrzucenie projektu w pierwszym czytaniu.
- `pl-10-39-155` 2025-08-05 wniosek mniejszości 6
- `pl-10-38-40` 2025-07-09 głosowanie nad całością projektu.
- `pl-10-38-39` 2025-07-09 wniosek mniejszości 4
- `pl-10-38-38` 2025-07-09 wniosek mniejszości 3
- `pl-10-38-37` 2025-07-09 wniosek mniejszości 2
- `pl-10-38-36` 2025-07-09 wniosek mniejszości 1
- `pl-10-38-35` 2025-07-09 poprawka
- `pl-10-35-52` 2025-05-21 wniosek o uzupełnienie porządku dziennego.

## Bill directions on file (inputs to the drafts; they place nobody)

- `10/176` against: Kodeks karny: decriminalises abortion up to 12 weeks with the woman's consent. Title says only 'Kodeks karny'. Rejected at final vote on 12 July 2024, 215 to 218 (sitting 15, vote 9). (draft)
- `10/177` against: O bezpiecznym przerywaniu ciąży: abortion as a health service to 12 weeks, narrows the conscience clause. Survived a motion to reject at first reading, 12 April 2024. (draft)
- `10/223` against: Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic ground restored). (draft)
- `10/224` against: O świadomym rodzicielstwie: a right to end a pregnancy, state role in family planning. (draft)
- `10/611` against: Kodeks karny: partial decriminalisation of abortion and of helping a woman to one. A motion to reject at first reading failed on 8 November 2024, 216 to 232. (draft)
- `10/25` with: Citizens' bill 'Tak dla rodziny, nie dla gender': withdraw from the Istanbul Convention and draft a family-rights convention. Carried over from the 9th term; rejected at first reading on 22 February 2 (draft)
- `10/26` with: Citizens' bill 'Stop LGBT': bans assemblies promoting same-sex relations or gender change. Rejected at first reading on 22 February 2024, 233 to 189. (draft)
- `10/876` against: Kodeks karny (government, passed): extends hate-speech and hate-crime protection to disability, age, sex and sexual orientation. (draft)
- `10/2623` with: Kodeks pracy: repeals the duty to use gender-neutral job titles in job adverts. (draft)
- `10/1457` against: O związkach partnerskich: registered partnerships, open to same-sex couples. (draft)
- `10/1458` against: Implementing act for the partnerships bill 10/1457. (draft)
- `10/2110` against: O statusie osoby najbliższej (government): registered cohabitation contracts. Passed 29 May 2026 (230 to 198); the President asked the Sejm to reconsider it. (draft)
- `10/2111` against: Implementing act for 10/2110. (draft)
- `10/1603` with: Citizens' bill: compulsory religion or ethics, two hours a week, in every school; reverses the 2024-25 cuts to religion lessons. (draft)
- `10/1006` with: Citizens' bill: age verification for pornographic sites, blocking for refusal. (draft)
- `10/2697` with: Government bill on protecting minors from online pornography: age verification by digital service providers. (draft)
- `10/1757` against: DSA implementation (usługi drogą elektroniczną): takedown orders for illegal content, the free-speech fight of 2025-26. (draft)
- `10/2694` against: Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content procedures. (draft)
- `10/29` with: Citizens' bill: protects expressing views grounded in one's religion in the Criminal Code. Carried over from the 9th term. (draft)
- `10/2145` with: Resolution condemning the public desecration of a religious symbol in a school. (draft)
- `10/31` against: Citizens' bill (passed, Dz.U. 2023 poz. 2730): state-funded IVF programme. (confirmed)
- `10/2121` against: Government bill allowing out-of-court divorce before a registrar for couples without minor children; making divorce quicker and administrative weakens the legal protection of marriage. (confirmed)
- `10/2488` with: Government anti-SLAPP bill protecting journalists, activists, NGOs and scientists from abusive lawsuits meant to silence public debate; passing it protects free expression, including campaigners. (confirmed)

