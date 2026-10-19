# Croatia 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for hr in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc hr --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc hr --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/hr_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 4 proposed, 0 procedural (evidence only), 1 need reading, 3 confirmed (0 automatically). 4 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Proposed readings

### [ ] `hr-11-214348` PRIJEDLOG ZAKONA O DOPUNI OBITELJSKOG ZAKONA, prvo čitanje, P.Z. br. 244 - predlagatelj: Klub zastupnika SDP-a

- **When / result:** 2026-04-30; Sabor; Na 10. sjednici, 30. travnja 2026. donesen je zaključak da se ne prihvaća Prijedlog zakona (78 glasova "za", 42 "protiv"; Za 78, Protiv 42, Abstain 2
- **Lobbies:** Za: HDZ 55, NZ 8, DP 7, HSLS 2, HSU 1, stranka Nezavisni 1, HNS 1, HSS 1, HDS 1, Dario Zurovec - NL 1. Protiv: SDP 26, Možemo! 10, Centar 2, IDS 2, GLAS 1, DO i SIP 1. Abstain: Most 2
- Meaning: **Za** = to reject 11/244 (Amendment to the Family Act (Obiteljski zakon), SDP club) (the record says a Yes here rejects it); **Protiv** = against rejecting it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Za +2 (Voted Za on 11/244 (SDP amendment letting social services order parents of violent under-14s into parenting pr): for rejecting it, with CitizenGO's position.); Protiv -2 (Voted Protiv on 11/244 (SDP amendment letting social services order parents of violent under-14s into parenting pr): against rejecting it, against CitizenGO's position.)
- **Reasoning:** Area 9 (marriage and family). Bill direction on file for 11/244 (CONFIRMED): passing it is AGAINST us -- SDP amendment letting social services order parents of violent under-14s into parenting programmes, with fines up to 2,000 euros or partial limits on parental care for refusal; expands state power ove. This vote is a vote whose Yes rejects the text (the record says so), so Za is with us.
- **Flag for you:** The record says a Yes here REJECTS the text; check the question put.
- **Auto-check:** left for a person: direction not settled (flagged for a person: The record says a Yes here REJECTS the text; check the question put.); 1 more

### [ ] `hr-11-214147` PRIJEDLOG ZAKONA O DIGITALNOJ ZAŠTITI DJECE, prvo čitanje, P.Z. br. 213 - predlagatelj: Klub zastupnika Možemo!

- **When / result:** 2026-03-06; Sabor; Na 9. sjednici, 6. ožujka 2026. donesen je zaključak da se ne prihvaća Prijedlog zakona (76 glasova "za", 44 "protiv", 4; Za 76, Protiv 44, Abstain 4
- **Lobbies:** Za: HDZ 55, NZ 8, DP 7, HSLS 2, HSU 1, stranka Nezavisni 1, HNS 1, HDS 1. Protiv: SDP 28, Možemo! 10, Centar 2, NPS 1, GLAS 1, DO i SIP 1, Drito 1. Abstain: DOMINO 3, Hrvatski suverenisti 1
- Meaning: **Za** = to reject 11/213 (Digital Protection of Children Act (Zakon o digitalnoj zastiti djece), Mozemo! club) (the record says a Yes here rejects it); **Protiv** = against rejecting it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Za +2 (Voted Za on 11/213 (Možemo! bill banning social media accounts under 15 without parental consent with mandator): for rejecting it, with CitizenGO's position.); Protiv -2 (Voted Protiv on 11/213 (Možemo! bill banning social media accounts under 15 without parental consent with mandator): against rejecting it, against CitizenGO's position.)
- **Reasoning:** Area 6 (parental rights and education), 7 (free speech and civil liberties). Bill direction on file for 11/213 (CONFIRMED): passing it is AGAINST us -- Možemo! bill banning social media accounts under 15 without parental consent with mandatory age verification, and phones in classes; follows the French minors-online decision as against us. This vote is a vote whose Yes rejects the text (the record says so), so Za is with us.
- **Flag for you:** The record says a Yes here REJECTS the text; check the question put.
- **Auto-check:** left for a person: direction not settled (flagged for a person: The record says a Yes here REJECTS the text; check the question put.); 1 more

### [ ] `hr-11-213442` KONAČNI PRIJEDLOG ZAKONA O PROVEDBI UREDBE (EU) 2022/2065 EUROPSKOG PARLAMENTA I VIJEĆA OD 19. LISTOPADA 2022. O JEDINSTVENOM TRŽIŠTU DIGITALNIH USLUGA I IZMJEN

- **When / result:** 2025-03-28; Sabor; Zakon je donesen na 5. sjednici, 28. ožujka 2025. (107 glasova "za", 9 "suzdržanih").; Za 107, Protiv 0, Abstain 9
- **Lobbies:** Za: HDZ 56, SDP 22, NZ 9, DP 7, Možemo! 2, HSLS 2, NPS 1, HSU 1, stranka Nezavisni 1, GLAS 1, DO i SIP 1, Centar 1, SDSS 1, HNS 1, HDS 1. Abstain: Možemo! 7, NZ 1, Most 1
- Meaning: **Za** = voted to pass at final reading the government's law implementing the EU Digital Services Act in Croatia; **Protiv** = voted against passing the law implementing the EU Digital Services Act in Croatia. _(read by the free session judge)_
- **Proposed direction:** Za -2 (Voted Za on 11/53 (Implements the EU Digital Services Act in Croatia, naming the coordinator and powers over ): for passing it, against CitizenGO's position.); Protiv +2 (Voted Protiv on 11/53 (Implements the EU Digital Services Act in Croatia, naming the coordinator and powers over ): against passing it, with CitizenGO's position.)
- **Reasoning:** Area 7 (free speech and civil liberties). Bill direction on file for 11/53 (CONFIRMED): passing it is AGAINST us -- Implements the EU Digital Services Act in Croatia, naming the coordinator and powers over illegal-content takedowns; consistent with Poland's DSA bills, it extends state-backed content moderation. This vote is a vote on the whole text or the motion itself, so Za is against us.
- **Auto-check:** left for a person: not placeable (unanimous (Za 107, Protiv 0): it tells nobody apart)

### [ ] `hr-11-212876` PRIJEDLOG ZAKONA O PROVEDBI UREDBE (EU) 2022/2065 EUROPSKOG PARLAMENTA I VIJEĆA OD 19. LISTOPADA 2022. O JEDINSTVENOM TRŽIŠTU DIGITALNIH USLUGA I IZMJENI DIREKT

- **When / result:** 2024-10-11; Sabor; Na 3. sjednici, 11. listopada 2024. donesen je zaključak da se prihvaća Prijedlog zakona. Sve primjedbe, prijedlozi i mi; Za 116, Protiv 0, Abstain 14
- **Lobbies:** Za: HDZ 56, SDP 27, NZ 8, DP 8, NPS 2, DOMINO 2, HSLS 2, Centar 2, Drito 2, HSU 1, stranka Nezavisni 1, GLAS 1, DO i SIP 1, IDS 1, HNS 1, HDS 1. Abstain: Možemo! 10, Most 3, NZ 1
- Meaning: **Za** = voted to accept at first reading the government's bill implementing the EU Digital Services Act in Croatia; **Protiv** = voted against accepting at first reading the bill implementing the EU Digital Services Act in Croatia. _(read by the free session judge)_
- **Proposed direction:** Za -2 (Voted Za on 11/53 (Implements the EU Digital Services Act in Croatia, naming the coordinator and powers over ): for passing it, against CitizenGO's position.); Protiv +2 (Voted Protiv on 11/53 (Implements the EU Digital Services Act in Croatia, naming the coordinator and powers over ): against passing it, with CitizenGO's position.)
- **Reasoning:** Area 7 (free speech and civil liberties). Bill direction on file for 11/53 (CONFIRMED): passing it is AGAINST us -- Implements the EU Digital Services Act in Croatia, naming the coordinator and powers over illegal-content takedowns; consistent with Poland's DSA bills, it extends state-backed content moderation. This vote is a vote on the whole text or the motion itself, so Za is against us.
- **Auto-check:** left for a person: not placeable (unanimous (Za 116, Protiv 0): it tells nobody apart)

## Needs reading (no box: write the values first)

- `hr-11-214240` 2026-03-27 PRIJEDLOG ODLUKE O OSNIVANJU ISTRAŽNOG POVJERENSTVA ZA UTVRĐIVANJE INSTITUCIONALNIH PROPUSTA U SUSTAVU ZAŠTITE [other]: The kind of vote could not be read from its wording ('PRIJEDLOG ODLUKE O OSNIVANJU ISTRAŽNOG POVJERENSTVA ZA UTVRĐIVANJE INSTITUCIONALNIH PROPUSTA U SUSTAVU ZAŠTITE OD NASILJ'): read the question put, then write yea/nay.
  - Meaning: **Za** = to adopt the resolution or decision item 214240 (Proposal to set up an inquiry into institutional failures in protecting women from violence, 'resulting in a…); **Protiv** = against adopting it. _(by rule, from the vote's wording and the bill)_

## Confirmed

### [x] `hr-11-214304` KONAČNI PRIJEDLOG ZAKONA O PROVEDBI UREDBE (EU) 2024/1083 O USPOSTAVI ZAJEDNIČKOG OKVIRA ZA MEDIJSKE USLUGE NA UNUTARNJEM TRŽIŠTU I IZMJENI DIREKTIVE 2010/13/EU

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): EU Media Freedom Act implementation; no content powers; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = passing at second reading the government law that implements the EU European Media Freedom Act in Croatia; **Protiv** = voting against passing the government law that implements the EU European Media Freedom Act in Croatia. _(read by the free session judge)_

### [x] `hr-11-214089` PRIJEDLOG ZAKONA O PROVEDBI UREDBE (EU) 2024/1083 O USPOSTAVI ZAJEDNIČKOG OKVIRA ZA MEDIJSKE USLUGE NA UNUTARNJEM TRŽIŠTU I IZMJENI DIREKTIVE 2010/13/EU (EUROPS

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): EU Media Freedom Act implementation; no content powers; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to accept at first reading the government's bill implementing the EU European Media Freedom Act in Croatia; **Protiv** = to reject that bill at first reading. _(read by the free session judge)_

### [x] `hr-11-213747` PRIJEDLOG ZAKONA O IZMJENI I DOPUNI ZAKONA O RAVNOPRAVNOSTI SPOLOVA, prvo čitanje, P.Z. br. 169 - predlagateljice: zastupnice Anka Mrak-Taritaš i Dalija Oreškov

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Electoral list quotas; not a sex-based-rights issue in CitizenGO's sense; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to reject 11/169 (Amendment to the Gender Equality Act (Zakon o ravnopravnosti spolova), Mrak-Taritas and Oreskovic) (the record says a Yes here rejects it); **Protiv** = against rejecting it. _(by rule, from the vote's wording and the bill)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `hr-11-214487` 2026-05-15 KONAČNI PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA ZAKONA O STRANCIMA, drugo čitanje, P.Z.E. br. 262 - predlagate
- `hr-11-214280` 2026-02-20 PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA ZAKONA O STRANCIMA, prvo čitanje, P.Z.E. br. 262 - predlagateljica: Vl
- `hr-11-213382` 2025-02-21 KONAČNI PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA ZAKONA O STRANCIMA, drugo čitanje, P.Z.E. br. 63 - predlagatel
- `hr-11-213008` 2024-10-25 PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA ZAKONA O STRANCIMA, prvo čitanje, P.Z.E. br. 63 - predlagateljica: Vla

## Bill directions on file (inputs to the drafts; they place nobody)

- `11/41` with: Withdrawal from the Istanbul Convention (repeal of the ratification act). Private member's bill, Marijan Pavlicek; on the agenda of every session since the 2nd, never debated. (draft)
- `11/53` against: Implements the EU Digital Services Act in Croatia, naming the coordinator and powers over illegal-content takedowns; consistent with Poland's DSA bills, it extends state-backed content moderation. (confirmed)
- `11/213` against: Možemo! bill banning social media accounts under 15 without parental consent with mandatory age verification, and phones in classes; follows the French minors-online decision as against us. (confirmed)
- `11/244` against: SDP amendment letting social services order parents of violent under-14s into parenting programmes, with fines up to 2,000 euros or partial limits on parental care for refusal; expands state power ove (confirmed)

