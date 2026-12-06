# Croatia 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for hr in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc hr --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc hr --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/hr_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 2 proposed, 0 procedural (evidence only), 12 need reading, 6 confirmed (0 automatically). 15 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Proposed readings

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

- `hr-10-212316` 2023-12-15 KONAČNI PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA OBITELJSKOG ZAKONA, drugo čitanje, P.Z. br. 578 – predlagatelj [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 10/578, item:212316: CitizenGO's position on 'KONAČNI PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA OBITELJSKOG ZAKONA, drugo čitanje, P.Z. br
  - Meaning: **Za** = voting Yes supported passing the amendments to the Family Act at its second and final reading; **Protiv** = voting No opposed passing the amendments to the Family Act at its final reading. _(read by the free session judge)_
- `hr-10-212128` 2023-12-15 PRIJEDLOG ZAKLJUČAKA O POKRETANJU POSTUPKA PREGOVORA O IZMJENAMA UGOVORA IZMEĐU SVETE STOLICE I REPUBLIKE HRVA [other]: The kind of vote could not be read from its wording ('PRIJEDLOG ZAKLJUČAKA O POKRETANJU POSTUPKA PREGOVORA O IZMJENAMA UGOVORA IZMEĐU SVETE STOLICE I REPUBLIKE HRVATSKE - pre'): read the question put, then write yea/nay.
  - Meaning: **Za** = supporting the proposed conclusion to start negotiations on amending the agreement between the Holy See and Croatia; **Protiv** = opposing the proposed conclusion to start negotiations on amending the agreement between the Holy See and Croatia. _(read by the free session judge)_
- `hr-10-212263` 2023-11-16 PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA OBITELJSKOG ZAKONA, prvo čitanje, P.Z. br. 578 – predlagateljica: Vlad [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 10/578, item:212263: CitizenGO's position on 'PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA OBITELJSKOG ZAKONA, prvo čitanje, P.Z. br. 578 – p
  - Meaning: **Za** = yes accepted the government's bill amending the Family Act at first reading, so it could move on to later stages; **Protiv** = no voted against accepting the government's bill amending the Family Act at first reading. _(read by the free session judge)_
- `hr-10-210467` 2022-07-15 PRIJEDLOG ZAKLJUČKA O OBAVEZI OSIGURAVANJA ZAKONSKOG PRAVA NA PREKID TRUDNOĆE NA ZAHTJEV U SVIM OVLAŠTENIM ZDR [other]: The kind of vote could not be read from its wording ('PRIJEDLOG ZAKLJUČKA O OBAVEZI OSIGURAVANJA ZAKONSKOG PRAVA NA PREKID TRUDNOĆE NA ZAHTJEV U SVIM OVLAŠTENIM ZDRAVSTVENIM '): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote supported a proposed resolution requiring every authorised health facility in Croatia to provide abortion on request; **Protiv** = a No vote opposed a proposed resolution requiring every authorised health facility in Croatia to provide abortion on request. _(read by the free session judge)_
- `hr-10-210516` 2022-07-08 KONAČNI PRIJEDLOG ZAKONA O PROVEDBI UREDBE VIJEĆA (EU) 2019/1111 OD 25. LIPNJA 2019. O NADLEŽNOSTI, PRIZNAVANJ [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 10/278, item:210516: CitizenGO's position on 'KONAČNI PRIJEDLOG ZAKONA O PROVEDBI UREDBE VIJEĆA (EU) 2019/1111 OD 25. LIPNJA 2019. O NAD
  - Meaning: **Za** = voting Yes adopted the act implementing EU Regulation 2019/1111 on jurisdiction and recognition of decisions in marital, parental responsibility and child abduction cases; **Protiv** = voting No opposed adopting the act implementing EU Regulation 2019/1111 on jurisdiction and recognition of decisions in marital, parental responsibility and child abduction cases. _(read by the free session judge)_
- `hr-10-210459` 2022-05-27 PRIJEDLOG ZAKONA O PROVEDBI UREDBE VIJEĆA (EU) 2019/1111 OD 25. LIPNJA 2019. O NADLEŽNOSTI, PRIZNAVANJU I IZVR [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 10/278, item:210459: CitizenGO's position on 'PRIJEDLOG ZAKONA O PROVEDBI UREDBE VIJEĆA (EU) 2019/1111 OD 25. LIPNJA 2019. O NADLEŽNOSTI
  - Meaning: **Za** = voting Yes accepted the bill implementing EU Regulation 2019/1111 on family disputes and child abduction at its first reading; **Protiv** = voting No would have refused to accept that bill at its first reading; no member voted this way. _(read by the free session judge)_
- `hr-10-210323` 2022-05-13 KONAČNI PRIJEDLOG ZAKONA O MEDICINSKOM POSTUPKU PREKIDA TRUDNOĆE, hitni postupak, prvo i drugo čitanje, P.Z. b [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 10/35, item:210323: CitizenGO's position on 'KONAČNI PRIJEDLOG ZAKONA O MEDICINSKOM POSTUPKU PREKIDA TRUDNOĆE, hitni postupak, prvo i dr
  - Meaning: **Za** = voting yes meant passing, under urgent procedure, the SDP club's bill on the medical procedure for ending pregnancy; **Protiv** = voting no meant rejecting that bill at its second reading, so it was not adopted. _(read by the free session judge)_
- `hr-9-208135` 2019-10-02 PRIJEDLOG ZAKONA O IZMJENAMA OBITELJSKOG ZAKONA, S KONAČNIM PRIJEDLOGOM ZAKONA, hitni postupak, prvo i drugo č [other]: The kind of vote could not be read from its wording ('PRIJEDLOG ZAKONA O IZMJENAMA OBITELJSKOG ZAKONA, S KONAČNIM PRIJEDLOGOM ZAKONA, hitni postupak, prvo i drugo čitanje, P.'): read the question put, then write yea/nay.
  - Meaning: **Za** = yes backed applying the urgent procedure to amendments to the Family Act, so the bill could pass its first and second readings together; **Protiv** = no opposed using the urgent procedure for the Family Act amendments, so the normal slower stages applied. _(read by the free session judge)_
- `hr-9-208118` 2019-10-02 PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA ZAKONA O ŽIVOTNOM PARTNERSTVU OSOBA ISTOG SPOLA, S KONAČNIM PRIJEDLOGO [other]: The kind of vote could not be read from its wording ('PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA ZAKONA O ŽIVOTNOM PARTNERSTVU OSOBA ISTOG SPOLA, S KONAČNIM PRIJEDLOGOM ZAKONA, '): read the question put, then write yea/nay.
  - Meaning: **Za** = yes: the Sabor voted in favour of the government's bill amending the Same-Sex Life Partnership Act at first and second reading; **Protiv** = no: the Sabor voted against the government's bill amending the Same-Sex Life Partnership Act at first and second reading. _(read by the free session judge)_
- `hr-9-207602` 2019-03-01 PRIJEDLOG ZAKONA O IZMJENAMA OBITELJSKOG ZAKONA, prvo čitanje, P.Z. br. 228 - predlagatelj: zastupnik Ivan Per [inverted]: A vote whose Yes rejects the text (the record says so), but no bill direction is on file for 9/228, item:207602: CitizenGO's position on 'PRIJEDLOG ZAKONA O IZMJENAMA OBITELJSKOG ZAKONA, prvo čitanje, P.Z. br. 228 - pred
  - Meaning: **Za** = voting yes rejected the bill amending the Family Act at first reading, so it was not taken forward; **Protiv** = voting no opposed rejecting the bill amending the Family Act at first reading. _(read by the free session judge)_
- `hr-9-207619` 2019-02-08 PRIJEDLOG ZAKLJUČAKA O POKRETANJU POSTUPKA PREGOVORA O IZMJENAMA UGOVORA IZMEĐU SVETE STOLICE I REPUBLIKE HRVA [other]: The kind of vote could not be read from its wording ('PRIJEDLOG ZAKLJUČAKA O POKRETANJU POSTUPKA PREGOVORA O IZMJENAMA UGOVORA IZMEĐU SVETE STOLICE I REPUBLIKE HRVATSKE - pre'): read the question put, then write yea/nay.
  - Meaning: **Za** = yes supported opening negotiations to amend the agreement between the Holy See and Croatia; the conclusion was not adopted; **Protiv** = no opposed opening negotiations to amend the agreement between the Holy See and Croatia, so the conclusion was not adopted. _(read by the free session judge)_
- `hr-9-205582` 2018-04-13 PRIJEDLOG ZAKONA O POTVRĐIVANJU KONVENCIJE VIJEĆA EUROPE O SPREČAVANJU I BORBI PROTIV NASILJA NAD ŽENAMA I NAS [other]: The kind of vote could not be read from its wording ('PRIJEDLOG ZAKONA O POTVRĐIVANJU KONVENCIJE VIJEĆA EUROPE O SPREČAVANJU I BORBI PROTIV NASILJA NAD ŽENAMA I NASILJA U OBI'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote passed the law ratifying the Council of Europe Convention on preventing and combating violence against women and domestic violence; **Protiv** = a No vote opposed passing the law ratifying the Council of Europe Convention on preventing and combating violence against women and domestic violence. _(read by the free session judge)_

## Confirmed

### [x] `hr-11-214348` PRIJEDLOG ZAKONA O DOPUNI OBITELJSKOG ZAKONA, prvo čitanje, P.Z. br. 244 - predlagatelj: Klub zastupnika SDP-a

- Za +2 / Protiv -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to reject 11/244 (Amendment to the Family Act (Obiteljski zakon), SDP club) (the record says a Yes here rejects it); **Protiv** = against rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `hr-11-214240` PRIJEDLOG ODLUKE O OSNIVANJU ISTRAŽNOG POVJERENSTVA ZA UTVRĐIVANJE INSTITUCIONALNIH PROPUSTA U SUSTAVU ZAŠTITE OD NASILJA NAD ŽENAMA KOJI REZULTIRAJU VELIKIM BR

- out of play: An inquiry into institutional failures on femicide: no CitizenGO stake. Not placeable (Chris, decisions page, 28 October 2026).; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt the resolution or decision item 214240 (Proposal to set up an inquiry into institutional failures in protecting women from violence, 'resulting in a…); **Protiv** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `hr-11-214304` KONAČNI PRIJEDLOG ZAKONA O PROVEDBI UREDBE (EU) 2024/1083 O USPOSTAVI ZAJEDNIČKOG OKVIRA ZA MEDIJSKE USLUGE NA UNUTARNJEM TRŽIŠTU I IZMJENI DIREKTIVE 2010/13/EU

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): EU Media Freedom Act implementation; no content powers; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = passing at second reading the government law that implements the EU European Media Freedom Act in Croatia; **Protiv** = voting against passing the government law that implements the EU European Media Freedom Act in Croatia. _(read by the free session judge)_

### [x] `hr-11-214147` PRIJEDLOG ZAKONA O DIGITALNOJ ZAŠTITI DJECE, prvo čitanje, P.Z. br. 213 - predlagatelj: Klub zastupnika Možemo!

- Za +2 / Protiv -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to reject 11/213 (Digital Protection of Children Act (Zakon o digitalnoj zastiti djece), Mozemo! club) (the record says a Yes here rejects it); **Protiv** = against rejecting it. _(by rule, from the vote's wording and the bill)_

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
- `hr-10-212261` 2023-11-16 IZVJEŠĆE O STANJU ILEGALNIH MIGRACIJA NA PODRUČJU REPUBLIKE HRVATSKE ZA RAZDOBLJE OD ULASKA REPUBLIKE HRVATSKE
- `hr-10-212077` 2023-11-16 PRIJEDLOG ZAKLJUČKA O OBVEZI VLADE REPUBLIKE HRVATSKE DA PODNESE HRVATSKOME SABORU IZVJEŠĆE O STANJU ILEGALNIH
- `hr-10-210580` 2022-09-23 PRIJEDLOG ZAKONA O IZMJENAMA ZAKONA O STRANCIMA, S KONAČNIM PRIJEDLOGOM ZAKONA, hitni postupak, prvo i drugo č
- `hr-10-210252` 2022-04-08 PRIJEDLOG ZAKONA O IZMJENAMA ZAKONA O OBVEZNOM ZDRAVSTVENOM OSIGURANJU I ZDRAVSTVENOJ ZAŠTITI STRANACA U REPUB
- `hr-9-208578` 2020-02-28 PRIJEDLOG ZAKONA O STRANCIMA, prvo čitanje, P.Z.E. br. 840 - predlagateljica: Vlada Republike Hrvatske
- `hr-9-207857` 2019-06-28 PRIJEDLOG ZAKONA O IZMJENAMA ZAKONA O STRANCIMA, prvo čitanje, P.Z. 354 - predlagatelj: Klub zastupnika GLAS-a
- `hr-9-205666` 2018-05-10 PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA ZAKONA O STRANCIMA, S KONAČNIM PRIJEDLOGOM ZAKONA, hitni postupak, prv
- `hr-9-205400` 2018-02-02 KONAČNI PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA ZAKONA O OBVEZNOM ZDRAVSTVENOM OSIGURANJU I ZDRAVSTVENOJ ZAŠTI
- `hr-9-204941` 2017-07-07 PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA ZAKONA O OBVEZNOM ZDRAVSTVENOM OSIGURANJU I ZDRAVSTVENOJ ZAŠTITI STRAN
- `hr-9-204927` 2017-06-30 KONAČNI PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA ZAKONA O STRANCIMA, drugo čitanje P. Z. E. br. 59
- `hr-9-204718` 2017-01-20 KONAČNI PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA ZAKONA O STRANCIMA, hitni postupak, prvo i drugo čitanje, P.Z.

## Bill directions on file (inputs to the drafts; they place nobody)

- `11/41` with: Withdrawal from the Istanbul Convention (repeal of the ratification act). Private member's bill, Marijan Pavlicek; on the agenda of every session since the 2nd, never debated. (draft)
- `11/53` against: Implements the EU Digital Services Act in Croatia, naming the coordinator and powers over illegal-content takedowns; consistent with Poland's DSA bills, it extends state-backed content moderation. (confirmed)
- `11/213` against: Možemo! bill banning social media accounts under 15 without parental consent with mandatory age verification, and phones in classes; follows the French minors-online decision as against us. (confirmed)
- `11/244` against: SDP amendment letting social services order parents of violent under-14s into parenting programmes, with fines up to 2,000 euros or partial limits on parental care for refusal; expands state power ove (confirmed)

