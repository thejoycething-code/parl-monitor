# Croatia 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-02, by rules, no AI call. **This list confirms nothing.** It ranks the 14 readings waiting in `config/hr_stance.yaml` (2 proposed, 0 procedural, 12 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-hr-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc hr --confirm hr-11-213442 hr-11-212876 --by 'Christopher Joyce'

## Top 14

### 1. `hr-11-213442` KONAČNI PRIJEDLOG ZAKONA O PROVEDBI UREDBE (EU) 2022/2065 EUROPSKOG PARLAMENTA I VIJEĆA OD 19. LISTOPADA 2022. O JEDINSTVENOM TRŽIŠTU DIGITA

- **Why first (50 points):** a vote on the whole text; tier 1; values proposed: one tick to sign; near-unanimous (107-0, lower); meaning line ready.
- **When / result:** 2025-03-28; Sabor; Zakon je donesen na 5. sjednici, 28. ožujka 2025. (107 glasova "za", 9 "suzdržanih").; Za 107, Protiv 0, Abstain 9
- **Area:** free speech and civil liberties
- **Lobbies:** Za: HDZ 56, SDP 22, NZ 9, DP 7, Možemo! 2, HSLS 2, NPS 1, HSU 1, stranka Nezavisni 1, GLAS 1, DO i SIP 1, Centar 1, SDSS 1, HNS 1, HDS 1. Abstain: Možemo! 7, NZ 1, Most 1
- Meaning: **Za** = voted to pass at final reading the government's law implementing the EU Digital Services Act in Croatia; **Protiv** = voted against passing the law implementing the EU Digital Services Act in Croatia. _(read by the free session judge)_
- **Proposed:** Za -2, Protiv +2
  - Voted Za on 11/53 (Implements the EU Digital Services Act in Croatia, naming the coordinator and powers over ): for passing it, against CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Za 107, Protiv 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc hr --confirm hr-11-213442 --by 'Christopher Joyce'`

### 2. `hr-10-210323` KONAČNI PRIJEDLOG ZAKONA O MEDICINSKOM POSTUPKU PREKIDA TRUDNOĆE, hitni postupak, prvo i drugo čitanje, P.Z. br. 35 - predlagatelj: Klub zas

- **Why first (49 points):** a vote on the whole text; tier 1; split NZ (3 against their group); meaning line ready.
- **When / result:** 2022-05-13; Sabor; Dana 2. listopada 2020. na 3. sjednici prihvaćena je primjena hitnog postupka. Zakon nije donesen na 11. sjednici, 13. s; Za 47, Protiv 78, 
- **Area:** abortion
- **Lobbies:** Za: SDP 14, Socijaldemokrati 10, NZ 6, Možemo! 4, SDSS 3, HSLS 2, NL 1, HSS 1, Reformisti 1, GLAS 1, IDS 1, SsIP 1, RF 1, Centar 1. Protiv: HDZ 62, Most 7, NZ 3, Hrvatski suverenisti 3, Domovinski pokret 2, HDS 1. Abstain: NZ 4, HNS 1
- Meaning: **Za** = voting yes meant passing, under urgent procedure, the SDP club's bill on the medical procedure for ending pregnancy; **Protiv** = voting no meant rejecting that bill at its second reading, so it was not adopted. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 10/35, item:210323: CitizenGO's position on 'KONAČNI PRIJEDLOG ZAKONA O MEDICINSKOM POSTUPKU PREKIDA TRUDNOĆE, hitni postupak, prvo i drugo čitanje, P.Z. br. 35 - predlagatelj:
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 10/35, item:210323: CitizenGO's position on 'KONAČNI PRI))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `hr-10-210323` in config/hr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hr --confirm hr-10-210323 --by 'Christopher Joyce'`

### 3. `hr-10-212316` KONAČNI PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA OBITELJSKOG ZAKONA, drugo čitanje, P.Z. br. 578 – predlagateljica: Vlada Republike Hrvatske

- **Why first (48 points):** a vote on the whole text; tier 1; split NZ (1 against their group); meaning line ready.
- **When / result:** 2023-12-15; Sabor; Zakon je donesen na 19. sjednici, 15. prosinca 2023. (78 glasova "za", 9 "protiv", 27 "suzdržanih"). Zaključak Kluba zas; Za 78, Protiv 9, A
- **Area:** marriage and family
- **Lobbies:** Za: HDZ 62, NZ 7, HDS 2, Domovinski pokret 2, HSLS 2, SDSS 2, HNS 1. Protiv: Možemo! 3, NZ 1, NL 1, GLAS 1, SsIP 1, RF 1, Centar 1. Abstain: SDP 10, Socijaldemokrati 8, NZ 6, IDS 2, Hrvatski suverenisti 1
- Meaning: **Za** = voting Yes supported passing the amendments to the Family Act at its second and final reading; **Protiv** = voting No opposed passing the amendments to the Family Act at its final reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 10/578, item:212316: CitizenGO's position on 'KONAČNI PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA OBITELJSKOG ZAKONA, drugo čitanje, P.Z. br. 578 – predlagateljica: Vlada Republike
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 10/578, item:212316: CitizenGO's position on 'KONAČNI PR))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `hr-10-212316` in config/hr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hr --confirm hr-10-212316 --by 'Christopher Joyce'`

### 4. `hr-11-212876` PRIJEDLOG ZAKONA O PROVEDBI UREDBE (EU) 2022/2065 EUROPSKOG PARLAMENTA I VIJEĆA OD 19. LISTOPADA 2022. O JEDINSTVENOM TRŽIŠTU DIGITALNIH USL

- **Why first (45 points):** a vote on the whole text; tier 1; values proposed: one tick to sign; near-unanimous (116-0, lower); meaning line ready.
- **When / result:** 2024-10-11; Sabor; Na 3. sjednici, 11. listopada 2024. donesen je zaključak da se prihvaća Prijedlog zakona. Sve primjedbe, prijedlozi i mi; Za 116, Protiv 0, 
- **Area:** free speech and civil liberties
- **Lobbies:** Za: HDZ 56, SDP 27, NZ 8, DP 8, NPS 2, DOMINO 2, HSLS 2, Centar 2, Drito 2, HSU 1, stranka Nezavisni 1, GLAS 1, DO i SIP 1, IDS 1, HNS 1, HDS 1. Abstain: Možemo! 10, Most 3, NZ 1
- Meaning: **Za** = voted to accept at first reading the government's bill implementing the EU Digital Services Act in Croatia; **Protiv** = voted against accepting at first reading the bill implementing the EU Digital Services Act in Croatia. _(read by the free session judge)_
- **Proposed:** Za -2, Protiv +2
  - Voted Za on 11/53 (Implements the EU Digital Services Act in Croatia, naming the coordinator and powers over ): for passing it, against CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Za 116, Protiv 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc hr --confirm hr-11-212876 --by 'Christopher Joyce'`

### 5. `hr-10-210459` PRIJEDLOG ZAKONA O PROVEDBI UREDBE VIJEĆA (EU) 2019/1111 OD 25. LIPNJA 2019. O NADLEŽNOSTI, PRIZNAVANJU I IZVRŠENJU ODLUKA U BRAČNIM SPOROVI

- **Why first (40 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (118-0, lower); meaning line ready.
- **When / result:** 2022-05-27; Sabor; Na 11. sjednici, 27. svibnja 2022. donesen je zaključak da se prihvaća Prijedlog zakona. Sve primjedbe, prijedlozi i miš; Za 118, Protiv 0
- **On:** PRIJEDLOG ZAKONA O PROVEDBI UREDBE VIJEĆA (EU) 2019/1111 OD 25. LIPNJA 2019. O NADLEŽNOSTI, PRIZNAVANJU I IZVRŠENJU ODLUKA U BRAČNIM SPOROVIMA I U STVARIMA POVEZANIMA S RODITELJSKOM ODGOVORNOŠĆU TE O
- **Area:** marriage and family
- **Lobbies:** Za: HDZ 62, SDP 12, NZ 12, Socijaldemokrati 9, Možemo! 3, Most 3, IDS 2, HSLS 2, SDSS 2, Hrvatski suverenisti 2, HDS 1, Domovinski pokret 1, NL 1, Reformisti 1, GLAS 1, SsIP 1, RF 1, Centar 1, HNS 1
- Meaning: **Za** = voting Yes accepted the bill implementing EU Regulation 2019/1111 on family disputes and child abduction at its first reading; **Protiv** = voting No would have refused to accept that bill at its first reading; no member voted this way. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 10/278, item:210459: CitizenGO's position on 'PRIJEDLOG ZAKONA O PROVEDBI UREDBE VIJEĆA (EU) 2019/1111 OD 25. LIPNJA 2019. O NADLEŽNOSTI, PRIZNAVANJU I IZVRŠENJU ODLUKA U BRAČN
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 10/278, item:210459: CitizenGO's position on 'PRIJEDLOG ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `hr-10-210459` in config/hr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hr --confirm hr-10-210459 --by 'Christopher Joyce'`

### 6. `hr-9-205582` PRIJEDLOG ZAKONA O POTVRĐIVANJU KONVENCIJE VIJEĆA EUROPE O SPREČAVANJU I BORBI PROTIV NASILJA NAD ŽENAMA I NASILJA U OBITELJI, S KONAČNIM PR

- **Why first (37 points):** tier 1; split BM 365, HDZ, Most, NZ (20 against their group); meaning line ready.
- **When / result:** 2018-04-13; Sabor; Rasprava je zaključena 12. travnja 2018. Zakon je donesen na 8. sjednici 13. travnja 2018. (110 glasova "za", "30 protiv; Za 110, Protiv 30,
- **On:** PRIJEDLOG ZAKONA O POTVRĐIVANJU KONVENCIJE VIJEĆA EUROPE O SPREČAVANJU I BORBI PROTIV NASILJA NAD ŽENAMA I NASILJA U OBITELJI, S KONAČNIM PRIJEDLOGOM ZAKONA, hitni postupak, prvo i drugo čitanje, P.Z.
- **Area:** sex-based rights, marriage and family
- **Lobbies:** Za: HDZ 38, SDP 29, NZ 11, HNS 5, HSS 5, GLAS 3, IDS 3, SDSS 3, BM 365 3, Most 3, HSU 2, SNAGA 1, Reformisti 1, HDSSB 1, HSLS 1, Demokrati 1. Protiv: HDZ 14, Most 6, HDS 2, NZ 2, NHR 1, Blok 1, PH 1, NLM 1, BM 365 1, HRAST 1. Abstain: NLM 1, HDZ 1
- Meaning: **Za** = a Yes vote passed the law ratifying the Council of Europe Convention on preventing and combating violence against women and domestic violence; **Protiv** = a No vote opposed passing the law ratifying the Council of Europe Convention on preventing and combating violence against women and domestic violence. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('PRIJEDLOG ZAKONA O POTVRĐIVANJU KONVENCIJE VIJEĆA EUROPE O SPREČAVANJU I BORBI PROTIV NASILJA NAD ŽENAMA I NASILJA U OBI'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('PRIJEDLOG ZAKONA O POTVRĐIVANJU KONVENCIJE VIJEĆA EUROPE O SPREČAVANJU I BORBI PROTIV ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `hr-9-205582` in config/hr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hr --confirm hr-9-205582 --by 'Christopher Joyce'`

### 7. `hr-10-212263` PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA OBITELJSKOG ZAKONA, prvo čitanje, P.Z. br. 578 – predlagateljica: Vlada Republike Hrvatske

- **Why first (30 points):** a vote on the whole text; tier 1; near-unanimous (77-4, lower); meaning line ready.
- **When / result:** 2023-11-16; Sabor; Na 19. sjednici, 16. studenoga 2023. donesen je zaključak da se prihvaća Prijedlog zakona. Sve primjedbe, prijedlozi i m; Za 77, Protiv 4, A
- **Area:** marriage and family
- **Lobbies:** Za: HDZ 62, NZ 7, SDSS 3, HDS 2, HSLS 2, HNS 1. Protiv: Možemo! 3, NL 1. Abstain: SDP 12, Socijaldemokrati 11, NZ 7, Hrvatski suverenisti 4, Domovinski pokret 3, IDS 2, HSS 1, GLAS 1, SsIP 1, RF 1, Most 1
- Meaning: **Za** = yes accepted the government's bill amending the Family Act at first reading, so it could move on to later stages; **Protiv** = no voted against accepting the government's bill amending the Family Act at first reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 10/578, item:212263: CitizenGO's position on 'PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA OBITELJSKOG ZAKONA, prvo čitanje, P.Z. br. 578 – predlagateljica: Vlada Republike Hrvatske
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 10/578, item:212263: CitizenGO's position on 'PRIJEDLOG ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `hr-10-212263` in config/hr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hr --confirm hr-10-212263 --by 'Christopher Joyce'`

### 8. `hr-10-210516` KONAČNI PRIJEDLOG ZAKONA O PROVEDBI UREDBE VIJEĆA (EU) 2019/1111 OD 25. LIPNJA 2019. O NADLEŽNOSTI, PRIZNAVANJU I IZVRŠENJU ODLUKA U BRAČNIM

- **Why first (30 points):** a vote on the whole text; tier 1; near-unanimous (119-0, lower); meaning line ready.
- **When / result:** 2022-07-08; Sabor; Zakon je donesen na 11. sjednici, 8. srpnja 2022. (jednoglasno, 119 glasova "za").; Za 119, Protiv 0
- **Area:** marriage and family
- **Lobbies:** Za: HDZ 62, SDP 13, NZ 12, Socijaldemokrati 7, Možemo! 4, Domovinski pokret 3, SDSS 3, Hrvatski suverenisti 3, IDS 2, HSLS 2, HDS 1, Blok 1, NL 1, HSS 1, Reformisti 1, GLAS 1, Centar 1, HNS 1
- Meaning: **Za** = voting Yes adopted the act implementing EU Regulation 2019/1111 on jurisdiction and recognition of decisions in marital, parental responsibility and child abduction cases; **Protiv** = voting No opposed adopting the act implementing EU Regulation 2019/1111 on jurisdiction and recognition of decisions in marital, parental responsibility and child abduction cases. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 10/278, item:210516: CitizenGO's position on 'KONAČNI PRIJEDLOG ZAKONA O PROVEDBI UREDBE VIJEĆA (EU) 2019/1111 OD 25. LIPNJA 2019. O NADLEŽNOSTI, PRIZNAVANJU I IZVRŠENJU ODLUKA
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 10/278, item:210516: CitizenGO's position on 'KONAČNI PR))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `hr-10-210516` in config/hr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hr --confirm hr-10-210516 --by 'Christopher Joyce'`

### 9. `hr-10-210467` PRIJEDLOG ZAKLJUČKA O OBAVEZI OSIGURAVANJA ZAKONSKOG PRAVA NA PREKID TRUDNOĆE NA ZAHTJEV U SVIM OVLAŠTENIM ZDRAVSTVENIM USTANOVAMA U REPUBLI

- **Why first (21 points):** tier 1; split NZ (6 against their group); meaning line ready.
- **When / result:** 2022-07-15; Sabor; Zaključak nije donesen na 11. sjednici, 15. srpnja 2022. (38 glasova "za", 73 "protiv", 2 "suzdržana").; Za 38, Protiv 73, Abstain 2
- **Area:** abortion
- **Lobbies:** Za: SDP 11, NZ 6, Možemo! 4, Socijaldemokrati 4, IDS 2, HSLS 2, SDSS 2, NL 1, HSS 1, Reformisti 1, GLAS 1, SsIP 1, RF 1, Centar 1. Protiv: HDZ 62, NZ 6, Domovinski pokret 3, HDS 1, Blok 1. Abstain: SDSS 1, HNS 1
- Meaning: **Za** = a Yes vote supported a proposed resolution requiring every authorised health facility in Croatia to provide abortion on request; **Protiv** = a No vote opposed a proposed resolution requiring every authorised health facility in Croatia to provide abortion on request. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('PRIJEDLOG ZAKLJUČKA O OBAVEZI OSIGURAVANJA ZAKONSKOG PRAVA NA PREKID TRUDNOĆE NA ZAHTJEV U SVIM OVLAŠTENIM ZDRAVSTVENIM '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('PRIJEDLOG ZAKLJUČKA O OBAVEZI OSIGURAVANJA ZAKONSKOG PRAVA NA PREKID TRUDNOĆE NA ZAHTJ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `hr-10-210467` in config/hr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hr --confirm hr-10-210467 --by 'Christopher Joyce'`

### 10. `hr-9-207602` PRIJEDLOG ZAKONA O IZMJENAMA OBITELJSKOG ZAKONA, prvo čitanje, P.Z. br. 228 - predlagatelj: zastupnik Ivan Pernar;

- **Why first (21 points):** a vote whose Yes rejects the text; tier 1; near-unanimous (81-3, lower); split SDP (1 against their group); meaning line quotes the source.
- **When / result:** 2019-03-01; Sabor; Na 11. sjednici 1. ožujka 2019. donesen je zaključak da se ne prihvaća Prijedlog zakona (81 glas "za", 3 "protiv“, 2 "su; Za 81, Protiv 3, A
- **Area:** marriage and family
- **Lobbies:** Za: HDZ 54, NZ 8, HNS 5, SDSS 3, GLAS 2, HDS 2, SDP 2, BM 365 2, Reformisti 1, HDSSB 1, HSLS 1. Protiv: Živi zid 2, SDP 1. Abstain: SDP 1, NLM 1
- Meaning: **Za** = to reject the text “PRIJEDLOG ZAKONA O IZMJENAMA OBITELJSKOG ZAKONA, prvo čitanje, P.Z. br. 228 -…” (the record says a Yes here rejects it); **Protiv** = against rejecting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote whose Yes rejects the text (the record says so), but no bill direction is on file for 9/228, item:207602: CitizenGO's position on 'PRIJEDLOG ZAKONA O IZMJENAMA OBITELJSKOG ZAKONA, prvo čitanje, P.Z. br. 228 - predlagatelj: zastupnik Ivan Pernar;' needs 
- **Auto-check:** left for a person: needs reading (no values proposed (A vote whose Yes rejects the text (the record says so), but no bill direction is on file for 9/228, item:207602: CitizenGO's position on 'PR))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `hr-9-207602` in config/hr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hr --confirm hr-9-207602 --by 'Christopher Joyce'`

### 11. `hr-10-212128` PRIJEDLOG ZAKLJUČAKA O POKRETANJU POSTUPKA PREGOVORA O IZMJENAMA UGOVORA IZMEĐU SVETE STOLICE I REPUBLIKE HRVATSKE - predlagateljica: zastup

- **Why first (20 points):** tier 1; split NZ (5 against their group); meaning line ready.
- **When / result:** 2023-12-15; Sabor; Zaključak nije donesen na 19. sjednici, 15. prosinca 2023. (30 glasova "za", 81 "protiv").; Za 30, Protiv 81
- **Area:** religious freedom
- **Lobbies:** Za: SDP 10, Socijaldemokrati 6, NZ 5, Možemo! 3, NL 1, GLAS 1, SsIP 1, RF 1, HRB 1, Centar 1. Protiv: HDZ 62, NZ 7, SDSS 3, HDS 2, HSLS 2, Hrvatski suverenisti 2, Domovinski pokret 1, HNS 1, OIP 1
- Meaning: **Za** = supporting the proposed conclusion to start negotiations on amending the agreement between the Holy See and Croatia; **Protiv** = opposing the proposed conclusion to start negotiations on amending the agreement between the Holy See and Croatia. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('PRIJEDLOG ZAKLJUČAKA O POKRETANJU POSTUPKA PREGOVORA O IZMJENAMA UGOVORA IZMEĐU SVETE STOLICE I REPUBLIKE HRVATSKE - pre'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('PRIJEDLOG ZAKLJUČAKA O POKRETANJU POSTUPKA PREGOVORA O IZMJENAMA UGOVORA IZMEĐU SVETE ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `hr-10-212128` in config/hr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hr --confirm hr-10-212128 --by 'Christopher Joyce'`

### 12. `hr-9-208118` PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA ZAKONA O ŽIVOTNOM PARTNERSTVU OSOBA ISTOG SPOLA, S KONAČNIM PRIJEDLOGOM ZAKONA, hitni postupak, prvo

- **Why first (18 points):** tier 1; split NZ (1 against their group); meaning line ready.
- **When / result:** 2019-10-02; Sabor; Dana 18. rujna 2019. na 14. sjednici prihvaćena je primjena hitnog postupka. Zakon je donesen na 14. sjednici 2. listopa; Za 81, Protiv 12, 
- **Area:** marriage and family
- **Lobbies:** Za: HDZ 54, NZ 7, HNS 5, BM 365 5, SDSS 3, IDS 2, HDS 2, Reformisti 1, HDSSB 1, HSLS 1. Protiv: Most 4, HSS 3, NZ 1, Demokrati 1, NLM 1, SIP 1, HRAST 1. Abstain: SDP 14, Živi zid 2, SNAGA 1, GLAS 1, NLM 1
- Meaning: **Za** = yes: the Sabor voted in favour of the government's bill amending the Same-Sex Life Partnership Act at first and second reading; **Protiv** = no: the Sabor voted against the government's bill amending the Same-Sex Life Partnership Act at first and second reading. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA ZAKONA O ŽIVOTNOM PARTNERSTVU OSOBA ISTOG SPOLA, S KONAČNIM PRIJEDLOGOM ZAKONA, '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('PRIJEDLOG ZAKONA O IZMJENAMA I DOPUNAMA ZAKONA O ŽIVOTNOM PARTNERSTVU OSOBA ISTOG SPOL))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `hr-9-208118` in config/hr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hr --confirm hr-9-208118 --by 'Christopher Joyce'`

### 13. `hr-9-208135` PRIJEDLOG ZAKONA O IZMJENAMA OBITELJSKOG ZAKONA, S KONAČNIM PRIJEDLOGOM ZAKONA, hitni postupak, prvo i drugo čitanje, P.Z. br. 714 - predlag

- **Why first (18 points):** tier 1; split NZ (1 against their group); meaning line ready.
- **When / result:** 2019-10-02; Sabor; Dana 18. rujna 2019. na 14. sjednici prihvaćena je primjena hitnog postupka. Zakon je donesen na 14. sjednici 2. listopa; Za 81, Protiv 12, 
- **Area:** marriage and family
- **Lobbies:** Za: HDZ 54, NZ 7, HNS 5, BM 365 5, SDSS 3, IDS 2, HDS 2, Reformisti 1, HDSSB 1, HSLS 1. Protiv: Most 4, HSS 3, NZ 1, Demokrati 1, NLM 1, SIP 1, HRAST 1. Abstain: SDP 14, Živi zid 2, SNAGA 1, GLAS 1, NLM 1
- Meaning: **Za** = yes backed applying the urgent procedure to amendments to the Family Act, so the bill could pass its first and second readings together; **Protiv** = no opposed using the urgent procedure for the Family Act amendments, so the normal slower stages applied. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('PRIJEDLOG ZAKONA O IZMJENAMA OBITELJSKOG ZAKONA, S KONAČNIM PRIJEDLOGOM ZAKONA, hitni postupak, prvo i drugo čitanje, P.'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('PRIJEDLOG ZAKONA O IZMJENAMA OBITELJSKOG ZAKONA, S KONAČNIM PRIJEDLOGOM ZAKONA, hitni ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `hr-9-208135` in config/hr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hr --confirm hr-9-208135 --by 'Christopher Joyce'`

### 14. `hr-9-207619` PRIJEDLOG ZAKLJUČAKA O POKRETANJU POSTUPKA PREGOVORA O IZMJENAMA UGOVORA IZMEĐU SVETE STOLICE I REPUBLIKE HRVATSKE - predlagatelj: Klub zast

- **Why first (18 points):** tier 1; split BM 365 (1 against their group); meaning line ready.
- **When / result:** 2019-02-08; Sabor; Zaključak nije donesen na 11. sjednici 8. veljače 2019. (27 glasova "za", 67 "protiv“, 9 "suzdržanih").; Za 27, Protiv 67, Abstain 9
- **Area:** religious freedom
- **Lobbies:** Za: SDP 15, GLAS 4, IDS 3, HSU 1, Demokrati 1, SIP 1, NLM 1, BM 365 1. Protiv: HDZ 53, NZ 6, HDS 2, BM 365 2, Reformisti 1, HDSSB 1, HSLS 1, HRAST 1. Abstain: HNS 5, SDSS 3, NZ 1
- Meaning: **Za** = yes supported opening negotiations to amend the agreement between the Holy See and Croatia; the conclusion was not adopted; **Protiv** = no opposed opening negotiations to amend the agreement between the Holy See and Croatia, so the conclusion was not adopted. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('PRIJEDLOG ZAKLJUČAKA O POKRETANJU POSTUPKA PREGOVORA O IZMJENAMA UGOVORA IZMEĐU SVETE STOLICE I REPUBLIKE HRVATSKE - pre'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('PRIJEDLOG ZAKLJUČAKA O POKRETANJU POSTUPKA PREGOVORA O IZMJENAMA UGOVORA IZMEĐU SVETE ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `hr-9-207619` in config/hr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hr --confirm hr-9-207619 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (2 waiting): #2 `hr-10-210323` 2022-05-13, 49 pts; #9 `hr-10-210467` 2022-07-15, 21 pts
- **sex-based rights** (1 waiting): #6 `hr-9-205582` 2018-04-13, 37 pts
- **free speech and civil liberties** (2 waiting): #1 `hr-11-213442` 2025-03-28, 50 pts; #4 `hr-11-212876` 2024-10-11, 45 pts
- **religious freedom** (2 waiting): #11 `hr-10-212128` 2023-12-15, 20 pts; #14 `hr-9-207619` 2019-02-08, 18 pts
- **marriage and family** (8 waiting): #3 `hr-10-212316` 2023-12-15, 48 pts; #5 `hr-10-210459` 2022-05-27, 40 pts; #6 `hr-9-205582` 2018-04-13, 37 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

