# Italy 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for it in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc it --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc it --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/it_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 2 proposed, 13 procedural (evidence only), 100 need reading, 547 confirmed (106 automatically). 83 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Proposed readings

### [ ] `camera-vs19_563_004` DDL 2423-A E AB - Q PREG MERITO N 1 - Votazione

- **When / result:** 2025-11-11; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- Meaning: **Favorevole** = to reject 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)) outright at this stage (a motion to reject); **Contrario** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Favorevole -2 (Voted Favorevole on 19/C.2423 (Consenso informato in ambito scolastico: parents' prior consent to sex and relationships e): for rejecting it, against CitizenGO's position.); Contrario +2 (Voted Contrario on 19/C.2423 (Consenso informato in ambito scolastico: parents' prior consent to sex and relationships e): against rejecting it, with CitizenGO's position.)
- **Reasoning:** Area 6 (parental rights and education). Bill direction on file for 19/C.2423 (a draft): passing it is WITH us -- Consenso informato in ambito scolastico: parents' prior consent to sex and relationships education in schools, the government bill (Valditara). Camera reading, approved. This vote is a motion to reject the text (the sides are swapped), so Favorevole is against us.
- **Auto-check:** left for a person: not placeable (no recorded tally)

### [ ] `camera-vs19_563_003` DDL 2423-A E AB - Q PREG COST 1,2,3 - Votazione

- **When / result:** 2025-11-11; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- Meaning: **Favorevole** = to reject 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)) outright at this stage (a motion to reject); **Contrario** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Favorevole -2 (Voted Favorevole on 19/C.2423 (Consenso informato in ambito scolastico: parents' prior consent to sex and relationships e): for rejecting it, against CitizenGO's position.); Contrario +2 (Voted Contrario on 19/C.2423 (Consenso informato in ambito scolastico: parents' prior consent to sex and relationships e): against rejecting it, with CitizenGO's position.)
- **Reasoning:** Area 6 (parental rights and education). Bill direction on file for 19/C.2423 (a draft): passing it is WITH us -- Consenso informato in ambito scolastico: parents' prior consent to sex and relationships education in schools, the government bill (Valditara). Camera reading, approved. This vote is a motion to reject the text (the sides are swapped), so Favorevole is against us.
- **Auto-check:** left for a person: not placeable (no recorded tally)

## Procedural (evidence only once confirmed)

### [ ] `senato-19-424-14` Articolo 3

- 2026-06-04; Not scored (amendment reading, 2026-10-12): Approves Article 3, the financial invariance clause stating the law creates no new public costs; purely budgetary.
- Meaning: **Favorevole** = approved article 3 of the school informed-consent bill as drafted; **Contrario** = rejected article 3 of the school informed-consent bill. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `senato-19-424-13` Em. 3.3, D'Elia e altri

- 2026-06-04; Not scored (amendment reading, 2026-10-12): Replaces the no-new-costs clause with EUR 5 million a year for alternative activities for pupils opted out; funding detail with no CitizenGO stake.
- Meaning: **Favorevole** = adopted amendment 3.3 to article 3 of the school informed-consent bill; **Contrario** = rejected that amendment, leaving article 3 of the school informed-consent bill as drafted. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `senato-19-424-12` Emm. 3.1 e 3.2

- 2026-06-04; Not scored (amendment reading, 2026-10-12): Deletes Article 3, the no-new-costs financial clause; a budgetary point with no direct effect on parental consent.
- Meaning: **Favorevole** = adopted amendments 3.1 and 3.2, voted together, changing article 3 of the school informed-consent bill; **Contrario** = rejected those two amendments, leaving article 3 of the school informed-consent bill as drafted. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camera-vs19_576_032` ODG 9/2423-A E ABB/14 - Votazione Ordine del giorno 9/2423-A E ABB/14

- 2025-12-02; Not scored (amendment reading, 2026-10-12): Non-binding motion for teacher training funds and staffing for classroom supervision; resourcing, no clear stake.
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camera-vs19_576_029` ODG 9/2423-A E ABB/11 - Votazione Ordine del giorno 9/2423-A E ABB/11

- 2025-12-02; Not scored (amendment reading, 2026-10-12): Non-binding motion for monitoring of sexuality education activities with civil society; reporting only, no clear stake.
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camera-vs19_576_022` ODG 9/2423-A E ABB/3 - Votazione Ordine del giorno 9/2423-A E ABB/3

- 2025-12-02; Not scored (amendment reading, 2026-10-12): Non-binding motion asking for funds for school staff to implement the law; no clear stake.
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camera-vs19_576_021` ODG 9/2423-A E ABB/2 - Votazione Ordine del giorno 9/2423-A E ABB/2

- 2025-12-02; Not scored (amendment reading, 2026-10-12): Non-binding motion asking for guidelines on curricular activities and alternative activities; implementation detail with no clear stake.
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camera-vs19_576_019` ART AGG 3.02 - Votazione

- 2025-12-02; Not scored (amendment reading, 2026-10-12): Adds a monitoring and evaluation article on sex and relationships education; reporting provision with no clear effect on consent.
- Meaning: **Favorevole** = adopted additional article 3.02 to the school informed-consent bill (parental consent for school sex education); the record does not give its text; **Contrario** = rejected that additional article, leaving the school informed-consent bill as drafted. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camera-vs19_576_018` ARTICOLO 3 - Votazione Articolo 3

- 2025-12-02; Not scored (amendment reading, 2026-10-12): Final vote on article 3, the financial neutrality clause; no CitizenGO stake.
- Meaning: **Favorevole** = to adopt article 3 of 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camera-vs19_576_017` EM 3.6 - Votazione

- 2025-12-02; Not scored (amendment reading, 2026-10-12): Replaces the neutrality clause with EUR 5 million a year for alternative activities; a funding provision with no clear stake.
- Meaning: **Favorevole** = to adopt amendment 3 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camera-vs19_576_016` EM 3.3 - Votazione

- 2025-12-02; Not scored (amendment reading, 2026-10-12): Deletes article 3, the financial neutrality clause; no CitizenGO stake.
- Meaning: **Favorevole** = to adopt amendment 3 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camera-vs19_576_014` EM 2.26 - Votazione

- 2025-12-02; Not scored (amendment reading, 2026-10-12): Requires the school board to set expert selection criteria yearly before the school year starts; a procedural tweak to a safeguard, no clear stake.
- Meaning: **Favorevole** = to adopt amendment 2 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camera-vs19_576_001` DDL 2423-A E ABB - EM 1.144 - Votazione

- 2025-12-02; Not scored (amendment reading, 2026-10-12): Drops the words on schools using their own flexibility to provide alternative activities; a drafting change with no clear effect on parental consent.
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `camera-vs19_759_064` 2026-12-10 ODG 9/3159-A/R/64 [amendment]: An amendment, an article or one point ('ODG 9/3159-A/R/64'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 22 ottobre 2026, n. 190…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_759_058` 2026-12-10 ODG 9/3159-A/R/58 [amendment]: An amendment, an article or one point ('ODG 9/3159-A/R/58'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 22 ottobre 2026, n. 190…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_759_044` 2026-12-10 ODG 9/3159-A/R/42 [amendment]: An amendment, an article or one point ('ODG 9/3159-A/R/42'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 22 ottobre 2026, n. 190…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_759_012` 2026-12-10 RIS 6-315 [other]: The kind of vote could not be read from its wording ('RIS 6-315'): read the question put, then write yea/nay.
- `camera-vs19_759_006` 2026-12-10 RIS 6-311 [other]: The kind of vote could not be read from its wording ('RIS 6-311'): read the question put, then write yea/nay.
- `camera-vs19_752_110` 2026-11-25 ODG 9/3189/114 - Votazione Ordine del giorno 9/3189/114 [amendment]: An amendment, an article or one point ('ODG 9/3189/114 - Votazione Ordine del giorno 9/3189/114'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = a Yes voted to adopt order of the day 9/3189/114, a non-binding request attached to the decree on the 2026/2027 school year start and PNRR measures; **Contrario** = a No voted against order of the day 9/3189/114, so that non-binding request was not adopted. _(read by the free session judge)_
- `camera-vs19_752_087` 2026-11-25 ODG 9/3189/88 - Votazione Ordine del giorno 9/3189/88 [amendment]: An amendment, an article or one point ('ODG 9/3189/88 - Votazione Ordine del giorno 9/3189/88'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = a Yes voted to adopt order of the day 9/3189/88, a non-binding request attached to the decree on the 2026/2027 school year start and PNRR measures; **Contrario** = a No voted against order of the day 9/3189/88, so that non-binding request was not adopted. _(read by the free session judge)_
- `camera-vs19_752_043` 2026-11-25 MOZ 1-619 CPV 39 DISP - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-619 CPV 39 DISP - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_752_042` 2026-11-25 MOZ 1-619 CPV 38 DISP - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-619 CPV 38 DISP - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_752_011` 2026-11-25 MOZ 1-619 CPV 7 DISP - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-619 CPV 7 DISP - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_752_002` 2026-11-25 MOZ 1-611 CPV 1 DISP - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-611 CPV 1 DISP - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_752_001` 2026-11-25 MOZ 1-611 NO CPV 1 DISP - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-611 NO CPV 1 DISP - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_748_004` 2026-11-18 EM 1.10 - Votazione [amendment]: An amendment, an article or one point ('EM 1.10 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = a Yes supported amendment 1.10 to the decree on urgent environmental inquiries, climate, circular economy and land reclamation measures; **Contrario** = a No opposed amendment 1.10 to the decree on urgent environmental inquiries, climate, circular economy and land reclamation measures. _(read by the free session judge)_
- `camera-vs19_747_051` 2026-11-17 ODG 9/2830 E ABB/10 - Votazione Ordine del giorno 9/2830 E ABB/10 [amendment]: An amendment, an article or one point ('ODG 9/2830 E ABB/10 - Votazione Ordine del giorno 9/2830 E ABB/10'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = a Yes supported non-binding order of the day 9/2830 E ABB/10 on the bill on combating antisemitism and adopting an operational definition of it; **Contrario** = a No opposed non-binding order of the day 9/2830 E ABB/10 on the bill on combating antisemitism and adopting an operational definition of it. _(read by the free session judge)_
- `camera-vs19_747_046` 2026-11-17 ODG 9/2830 E ABB/5 - Votazione Ordine del giorno 9/2830 E ABB/5 [amendment]: An amendment, an article or one point ('ODG 9/2830 E ABB/5 - Votazione Ordine del giorno 9/2830 E ABB/5'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = a Yes supported non-binding order of the day 9/2830 E ABB/5 on the bill on combating antisemitism and adopting an operational definition of it; **Contrario** = a No opposed non-binding order of the day 9/2830 E ABB/5 on the bill on combating antisemitism and adopting an operational definition of it. _(read by the free session judge)_
- `camera-vs19_747_019` 2026-11-17 EM 1.1001 - Votazione [amendment]: An amendment, an article or one point ('EM 1.1001 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = a Yes supported amendment 1.1001 to the bill on combating antisemitism and adopting an operational definition of antisemitism; **Contrario** = a No opposed amendment 1.1001 to the bill on combating antisemitism and adopting an operational definition of antisemitism. _(read by the free session judge)_
- `camera-vs19_747_003` 2026-11-17 EM 1.2 - Votazione [amendment]: An amendment, an article or one point ('EM 1.2 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = a Yes supported amendment 1.2 to the bill on combating antisemitism and adopting an operational definition of antisemitism; **Contrario** = a No opposed amendment 1.2 to the bill on combating antisemitism and adopting an operational definition of antisemitism. _(read by the free session judge)_
- `camera-vs19_747_001` 2026-11-17 PDL 2830 E ABB - EM 1.1002 - Votazione [amendment]: An amendment, an article or one point ('PDL 2830 E ABB - EM 1.1002 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = a Yes supported amendment 1.1002 to the bill on combating antisemitism and adopting an operational definition of antisemitism; **Contrario** = a No opposed amendment 1.1002 to the bill on combating antisemitism and adopting an operational definition of antisemitism. _(read by the free session judge)_
- `camera-vs19_743_064` 2026-11-11 ODG 9/3121-A/31 - Votazione Ordine del giorno 9/3121-A/31 [amendment]: An amendment, an article or one point ('ODG 9/3121-A/31 - Votazione Ordine del giorno 9/3121-A/31'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = a Yes supported non-binding order of the day 9/3121-A/31 on the decree on urgent justice measures and Interior Ministry functions; **Contrario** = a No opposed non-binding order of the day 9/3121-A/31 on the decree on urgent justice measures and Interior Ministry functions. _(read by the free session judge)_
- `camera-vs19_735_007` 2026-10-28 ODG 9/2700-A/34 - Votazione Ordine del giorno 9/2700-A/34 [amendment]: An amendment, an article or one point ('ODG 9/2700-A/34 - Votazione Ordine del giorno 9/2700-A/34'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = yes voted in favour of order of the day 9/2700-A/34, a non-binding motion asking the government to act on the health professions bill; **Contrario** = no voted against order of the day 9/2700-A/34, so the non-binding motion was not adopted. _(read by the free session judge)_
- `camera-vs19_734_058` 2026-10-27 EM 3.52 - Votazione [amendment]: An amendment, an article or one point ('EM 3.52 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = yes voted to adopt amendment 3.52, a change to article 3 of the bill delegating health profession reforms to the government; **Contrario** = no voted against adopting amendment 3.52, so article 3 of the bill stayed as it stood. _(read by the free session judge)_
- `camera-vs19_734_029` 2026-10-27 EM 3.16 - Votazione [amendment]: An amendment, an article or one point ('EM 3.16 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = yes voted to adopt amendment 3.16, a change to article 3 of the bill delegating health profession reforms to the government; **Contrario** = no voted against adopting amendment 3.16, so article 3 of the bill stayed as it stood. _(read by the free session judge)_
- `camera-vs19_726_173` 2026-10-13 Articolo aggiuntivo 12.01000 SPORTIELLO GILDA (M5S) - Votazione Emendamento 12.01000 DDL n. 2789 [amendment]: An amendment, an article or one point ('Articolo aggiuntivo 12.01000 SPORTIELLO GILDA (M5S) - Votazione Emendamento 12.01000 DDL n. 2789'): which side is ours depends on its text, which the store does not hold. Read it, 
  - Meaning: **Favorevole** = a Yes vote was a vote to add additional article 12.01000 to the bill on recognising and protecting people who care for their relatives; **Contrario** = a No vote kept the bill on recognising and protecting people who care for their relatives as it stood, without additional article 12.01000. _(read by the free session judge)_
- `camera-vs19_726_020` 2026-10-13 Emendamento 2.11 SPORTIELLO GILDA (M5S) - Votazione Emendamento 2.11 DDL n. 2789 [amendment]: An amendment, an article or one point ('Emendamento 2.11 SPORTIELLO GILDA (M5S) - Votazione Emendamento 2.11 DDL n. 2789'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
  - Meaning: **Favorevole** = a Yes vote was a vote to adopt amendment 2.11 to the bill on recognising and protecting people who care for their relatives; **Contrario** = a No vote kept the bill on recognising and protecting people who care for their relatives as it stood, without amendment 2.11. _(read by the free session judge)_
- `senato-19-424-11` 2026-06-04 Em. 2.0.104, Maiorino e altri [amendment]: An amendment, an article or one point ('Em. 2.0.104, Maiorino e altri'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Off the bill's subject; may be better not_scored. (text: https://github.com/SenatoDellaRepubblica/AkomaNtosoBulkData/blob/master/Leg19/Atto00059761/emend/01503375-em.akn.xml)
  - Meaning: **Favorevole** = adopted amendment 2.0.104 to the school informed-consent bill, an opposition amendment adding new text after article 2; **Contrario** = rejected that amendment, leaving the school informed-consent bill as drafted. _(read by the free session judge)_
- `senato-19-424-10` 2026-06-04 Em. 2.0.2 (1a parte) , D'Elia e altri [amendment]: An amendment, an article or one point ('Em. 2.0.2 (1a parte) , D'Elia e altri'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Split vote (1st part only). (text: https://github.com/SenatoDellaRepubblica/AkomaNtosoBulkData/blob/master/Leg19/Atto00059761/emend/01503336-em.akn.xml)
  - Meaning: **Favorevole** = adopted the first part of amendment 2.0.2 to the school informed-consent bill, an opposition amendment adding new text after article 2; **Contrario** = rejected that amendment, leaving the school informed-consent bill as drafted. _(read by the free session judge)_
- `camera-vs19_571_024` 2025-11-25 ART AGG 8.03 - Votazione [amendment]: An amendment, an article or one point ('ART AGG 8.03 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = voting Yes would have added additional article 8.03 to the bill introducing a crime of femicide and other measures against violence towards women; **Contrario** = voting No kept the bill introducing a crime of femicide unchanged, without additional article 8.03. _(read by the free session judge)_
- `camera-vs19_564_003` 2025-11-12 EM 1.60, 1.61, 1.62 - Votazione [amendment]: An amendment, an article or one point ('EM 1.60, 1.61, 1.62 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1 to the text “EM 1.60, 1.61, 1.62 - Votazione”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_563_014` 2025-11-11 EM 1.33 - Votazione [amendment]: An amendment, an article or one point ('EM 1.33 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1 to the text “EM 1.33 - Votazione”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_563_006` 2025-11-11 EM 1.10 - Votazione [amendment]: An amendment, an article or one point ('EM 1.10 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1 to the text “EM 1.10 - Votazione”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_498_175` 2025-06-24 ART AGG 25.02 - Votazione [amendment]: An amendment, an article or one point ('ART AGG 25.02 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the amendment or part put to the vote (“ART AGG 25.02 - Votazione”) on the text “Disposizioni e deleghe al Governo in materia di intelligenza artificiale”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_413_026` 2025-01-21 Emendamento 7.1000 SOUMAHORO ABOUBAKAR (M-ALT) - Votazione Emendamento 7.1000 DDL n. 2196 [amendment]: An amendment, an article or one point ('Emendamento 7.1000 SOUMAHORO ABOUBAKAR (M-ALT) - Votazione Emendamento 7.1000 DDL n. 2196'): which side is ours depends on its text, which the store does not hold. Read it, then wr
  - Meaning: **Favorevole** = to adopt amendment 7.1000 to the text “Conversione in legge, con modificazioni, del decreto-legge 29 novembre 2024, n. 178…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_413_025` 2025-01-21 Emendamento 7.3 DORI DEVIS (AVS) - Votazione Emendamento 7.3 DDL n. 2196 [amendment]: An amendment, an article or one point ('Emendamento 7.3 DORI DEVIS (AVS) - Votazione Emendamento 7.3 DDL n. 2196'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 7.3 to the text “Conversione in legge, con modificazioni, del decreto-legge 29 novembre 2024, n. 178…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_384_002` 2024-11-20 EM 2.1002 - Votazione [amendment]: An amendment, an article or one point ('EM 2.1002 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 2 to the text “Modifiche al codice penale, al codice di procedura penale e altre disposizioni per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_353_039` 2024-09-24 Articolo aggiuntivo 1.01 AMATO GAETANO (M5S) [amendment]: An amendment, an article or one point ('Articolo aggiuntivo 1.01 AMATO GAETANO (M5S)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = a Yes vote backed additional article 1.01 by Amato, which would add a new provision to the school reform bill on student assessment and teacher authority; **Contrario** = a No vote rejected additional article 1.01 by Amato, so the school reform bill on student assessment and teacher authority gained no new article. _(read by the free session judge)_
- `camera-vs19_353_037` 2024-09-24 Emendamento 1.59 CASO ANTONIO (M5S) [amendment]: An amendment, an article or one point ('Emendamento 1.59 CASO ANTONIO (M5S)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = a Yes vote backed amendment 1.59 by Caso to the school reform bill on student assessment, teacher authority and differentiated school tracks; **Contrario** = a No vote rejected amendment 1.59 by Caso, leaving the school reform bill on student assessment and teacher authority unchanged. _(read by the free session judge)_
- `camera-vs19_353_015` 2024-09-24 Emendamento 1.29 PICCOLOTTI ELISABETTA (AVS) [amendment]: An amendment, an article or one point ('Emendamento 1.29 PICCOLOTTI ELISABETTA (AVS)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = a Yes vote backed amendment 1.29 by Piccolotti to the school reform bill on student assessment, teacher authority and differentiated school tracks; **Contrario** = a No vote rejected amendment 1.29 by Piccolotti, leaving the school reform bill on student assessment and teacher authority unchanged. _(read by the free session judge)_
- `camera-vs19_344_031` 2024-09-11 Emendamento 9.1003 MAGI RICCARDO (M-+EUR) - Votazione Emendamento 9.1003 DDL n. 1660 [amendment]: An amendment, an article or one point ('Emendamento 9.1003 MAGI RICCARDO (M-+EUR) - Votazione Emendamento 9.1003 DDL n. 1660'): which side is ours depends on its text, which the store does not hold. Read it, then write y
  - Meaning: **Favorevole** = a Yes vote backed amendment 9.1003 by Magi to the public security bill on policing, prison rules and usury victims; **Contrario** = a No vote rejected amendment 9.1003 by Magi, leaving the public security bill on policing, prison rules and usury victims unchanged. _(read by the free session judge)_
- `camera-vs19_336_097` 2024-07-30 Articolo aggiuntivo 13.03, inammissibile limitatamente alla lettera a), PAVANELLI EMMA (M5S) - Votazione Emend [amendment]: An amendment, an article or one point ('Articolo aggiuntivo 13.03, inammissibile limitatamente alla lettera a), PAVANELLI EMMA (M5S) - Votazione Emendamento 13.'): which side is ours depends on its text, which the store 
  - Meaning: **Favorevole** = yes voted to adopt additional article 13.03 to the decree-law on critical raw materials, excluding letter a), which had been ruled inadmissible; **Contrario** = no voted against additional article 13.03, leaving the decree-law's text unchanged. _(read by the free session judge)_
- `camera-vs19_336_083` 2024-07-30 Articolo aggiuntivo 9.01001 DONDI DANIELA (FDI) - Votazione Emendamento 9.01001 DDL n. 1930 [amendment]: An amendment, an article or one point ('Articolo aggiuntivo 9.01001 DONDI DANIELA (FDI) - Votazione Emendamento 9.01001 DDL n. 1930'): which side is ours depends on its text, which the store does not hold. Read it, then 
  - Meaning: **Favorevole** = yes voted to adopt additional article 9.01001 to the decree-law on critical raw materials of strategic interest; **Contrario** = no voted against additional article 9.01001, leaving the decree-law's text unchanged. _(read by the free session judge)_
- `camera-vs19_336_081` 2024-07-30 Articolo aggiuntivo 9.04 PAVANELLI EMMA (M5S) - Votazione Emendamento 9.04 DDL n. 1930 [amendment]: An amendment, an article or one point ('Articolo aggiuntivo 9.04 PAVANELLI EMMA (M5S) - Votazione Emendamento 9.04 DDL n. 1930'): which side is ours depends on its text, which the store does not hold. Read it, then write
  - Meaning: **Favorevole** = yes voted to adopt additional article 9.04 to the decree-law on critical raw materials of strategic interest; **Contrario** = no voted against additional article 9.04, leaving the decree-law's text unchanged. _(read by the free session judge)_
- `camera-vs19_336_048` 2024-07-30 Emendamento 6.1001 DEL BARBA MAURO (IVICRE) [amendment]: An amendment, an article or one point ('Emendamento 6.1001 DEL BARBA MAURO (IVICRE)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = yes voted to adopt amendment 6.1001 to the decree-law on critical raw materials of strategic interest; **Contrario** = no voted against amendment 6.1001, leaving the decree-law's text unchanged. _(read by the free session judge)_
- `camera-vs19_336_047` 2024-07-30 Emendamento 6.16 PELUFFO VINICIO GIUSEPPE GUIDO (PD-IDP) [amendment]: An amendment, an article or one point ('Emendamento 6.16 PELUFFO VINICIO GIUSEPPE GUIDO (PD-IDP)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = yes voted to adopt amendment 6.16 to the decree-law on critical raw materials of strategic interest; **Contrario** = no voted against amendment 6.16, leaving the decree-law's text unchanged. _(read by the free session judge)_
- `camera-vs19_336_045` 2024-07-30 Emendamento 6.14 GHIRRA FRANCESCA (AVS) [amendment]: An amendment, an article or one point ('Emendamento 6.14 GHIRRA FRANCESCA (AVS)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = yes voted to adopt amendment 6.14 to the decree-law on critical raw materials of strategic interest; **Contrario** = no voted against amendment 6.14, leaving the decree-law's text unchanged. _(read by the free session judge)_
- `camera-vs19_216_045` 2023-12-19 Articolo aggiuntivo 6.01 COSTA SERGIO (M5S) - Votazione Emendamento 6.01 DDL n. 1555 [amendment]: An amendment, an article or one point ('Articolo aggiuntivo 6.01 COSTA SERGIO (M5S) - Votazione Emendamento 6.01 DDL n. 1555'): which side is ours depends on its text, which the store does not hold. Read it, then write y
  - Meaning: **Favorevole** = voting Yes supported adding a new article 6.01, proposed by Sergio Costa, to the annual market and competition law for 2022; **Contrario** = voting No opposed adding that article, so the law stayed as it stood. _(read by the free session judge)_
- `camera-vs19_185_043` 2023-10-26 Articolo aggiuntivo 16.02 ASCARI STEFANIA (M5S) - Votazione Emendamento 16.02 DDL n. 1294 [amendment]: An amendment, an article or one point ('Articolo aggiuntivo 16.02 ASCARI STEFANIA (M5S) - Votazione Emendamento 16.02 DDL n. 1294'): which side is ours depends on its text, which the store does not hold. Read it, then wr
  - Meaning: **Favorevole** = yes backed additional article 16.02 to the bill on combating violence against women and domestic violence; **Contrario** = no opposed additional article 16.02, leaving the bill's text on combating violence against women and domestic violence as it stood. _(read by the free session judge)_
- `camera-vs19_185_039` 2023-10-26 Articolo aggiuntivo 16.013 GHIRRA FRANCESCA (AVS) - Votazione Emendamento 16.013 DDL n. 1294 [amendment]: An amendment, an article or one point ('Articolo aggiuntivo 16.013 GHIRRA FRANCESCA (AVS) - Votazione Emendamento 16.013 DDL n. 1294'): which side is ours depends on its text, which the store does not hold. Read it, then
  - Meaning: **Favorevole** = yes backed additional article 16.013 to the bill on combating violence against women and domestic violence; **Contrario** = no opposed additional article 16.013, leaving the bill's text on combating violence against women and domestic violence as it stood. _(read by the free session judge)_
- `camera-vs19_185_038` 2023-10-26 Articolo aggiuntivo 16.012 ASCARI STEFANIA (M5S) - Votazione Emendamento 16.012 DDL n. 1294 [amendment]: An amendment, an article or one point ('Articolo aggiuntivo 16.012 ASCARI STEFANIA (M5S) - Votazione Emendamento 16.012 DDL n. 1294'): which side is ours depends on its text, which the store does not hold. Read it, then 
  - Meaning: **Favorevole** = yes backed additional article 16.012 to the bill on combating violence against women and domestic violence; **Contrario** = no opposed additional article 16.012, leaving the bill's text on combating violence against women and domestic violence as it stood. _(read by the free session judge)_
- `camera-vs19_185_037` 2023-10-26 Articolo aggiuntivo 16.0101 DORI DEVIS (AVS) - Votazione Emendamento 16.0101 DDL n. 1294 [amendment]: An amendment, an article or one point ('Articolo aggiuntivo 16.0101 DORI DEVIS (AVS) - Votazione Emendamento 16.0101 DDL n. 1294'): which side is ours depends on its text, which the store does not hold. Read it, then wri
  - Meaning: **Favorevole** = yes backed additional article 16.0101 to the bill on combating violence against women and domestic violence; **Contrario** = no opposed additional article 16.0101, leaving the bill's text on combating violence against women and domestic violence as it stood. _(read by the free session judge)_
- `camera-vs19_185_036` 2023-10-26 Articolo aggiuntivo 16.0105 ASCARI STEFANIA (M5S) - Votazione Emendamento 16.0105 DDL n. 1294 [amendment]: An amendment, an article or one point ('Articolo aggiuntivo 16.0105 ASCARI STEFANIA (M5S) - Votazione Emendamento 16.0105 DDL n. 1294'): which side is ours depends on its text, which the store does not hold. Read it, the
  - Meaning: **Favorevole** = yes backed additional article 16.0105 to the bill on combating violence against women and domestic violence; **Contrario** = no opposed additional article 16.0105, leaving the bill's text on combating violence against women and domestic violence as it stood. _(read by the free session judge)_
- `camera-vs19_009_046` 2022-11-10 Articolo aggiuntivo 21.05 BONETTI ELENA (AIV-RE) - Votazione Emendamento 21.05 DDL n. 0005 [amendment]: An amendment, an article or one point ('Articolo aggiuntivo 21.05 BONETTI ELENA (AIV-RE) - Votazione Emendamento 21.05 DDL n. 0005'): which side is ours depends on its text, which the store does not hold. Read it, then w
  - Meaning: **Favorevole** = a vote in favour of amendment 21.05, by Elena Bonetti, to the decree on energy policy, business productivity, social policy and the recovery plan; **Contrario** = a vote against amendment 21.05, leaving the decree on energy policy, business productivity, social policy and the recovery plan as it stood. _(read by the free session judge)_
- `camera-vs18_175_111` 2019-05-14 Modifiche all&amp;#39;articolo 5 della legge 1&amp;deg; dicembre 1970, n. 898, in materia di assegno spettante [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 18/C.506: CitizenGO's position on 'Modifiche alla legge 1° dicembre 1970, n. 898, in materia di assegno spettante a seguito di scioglime
  - Meaning: **Favorevole** = to pass the text “Modifiche alla legge 1° dicembre 1970, n. 898, in materia di assegno spettante a seguito…” as a whole; **Contrario** = against passing it. _(by rule, from the vote's wording and the bill)_
- `senato-17-700-5` 2016-10-13 Mozioni per contrasto al fenomeno del matrimonio forzato. Mozione 1-00649 (testo 2), Donno e altri. [other]: The kind of vote could not be read from its wording ('Mozioni per contrasto al fenomeno del matrimonio forzato. Mozione 1-00649 (testo 2), Donno e altri.'): read the question put, then write yea/nay.
- `senato-17-700-4` 2016-10-13 Mozioni per contrasto al fenomeno del matrimonio forzato. Mozione 1-00637, Fedeli e altri. [other]: The kind of vote could not be read from its wording ('Mozioni per contrasto al fenomeno del matrimonio forzato. Mozione 1-00637, Fedeli e altri.'): read the question put, then write yea/nay.
- `camera-vs17_619_099` 2016-05-04 Moz. Nicchi e a. 1-1230 V p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le f [other]: The kind of vote could not be read from its wording ('Moz. Nicchi e a. 1-1230 V p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di su'): read the question put, then write yea/nay.
- `camera-vs17_619_098` 2016-05-04 Moz. Nicchi e a. 1-1230 IV p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le  [other]: The kind of vote could not be read from its wording ('Moz. Nicchi e a. 1-1230 IV p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di s'): read the question put, then write yea/nay.
- `camera-vs17_619_097` 2016-05-04 Moz. Nicchi e a. 1-1230 III p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le [other]: The kind of vote could not be read from its wording ('Moz. Nicchi e a. 1-1230 III p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di '): read the question put, then write yea/nay.
- `camera-vs17_619_096` 2016-05-04 Moz. Nicchi e a. 1-1230 II p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le  [other]: The kind of vote could not be read from its wording ('Moz. Nicchi e a. 1-1230 II p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di s'): read the question put, then write yea/nay.
- `camera-vs17_619_095` 2016-05-04 Moz. Nicchi e a. 1-1230 I p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le f [other]: The kind of vote could not be read from its wording ('Moz. Nicchi e a. 1-1230 I p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di su'): read the question put, then write yea/nay.
- `camera-vs17_619_094` 2016-05-04 Moz. Rampelli e a. 1-1228 II p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte l [other]: The kind of vote could not be read from its wording ('Moz. Rampelli e a. 1-1228 II p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di'): read the question put, then write yea/nay.
- `camera-vs17_619_093` 2016-05-04 Moz. Rampelli e a. 1-1228 I p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le [other]: The kind of vote could not be read from its wording ('Moz. Rampelli e a. 1-1228 I p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di '): read the question put, then write yea/nay.
- `camera-vs17_619_092` 2016-05-04 Moz. Vezzali e a. 1-1227: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme [other]: The kind of vote could not be read from its wording ('Moz. Vezzali e a. 1-1227: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di surrog'): read the question put, then write yea/nay.
- `camera-vs17_619_090` 2016-05-04 Moz. Dellai e a. 1-1225 II p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le  [other]: The kind of vote could not be read from its wording ('Moz. Dellai e a. 1-1225 II p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di s'): read the question put, then write yea/nay.
- `camera-vs17_619_089` 2016-05-04 Moz. Dellai e a. 1-1225 I p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le f [other]: The kind of vote could not be read from its wording ('Moz. Dellai e a. 1-1225 I p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di su'): read the question put, then write yea/nay.
- `camera-vs17_619_088` 2016-05-04 Moz. Spadoni e a. 1-1223 II p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le [other]: The kind of vote could not be read from its wording ('Moz. Spadoni e a. 1-1223 II p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di '): read the question put, then write yea/nay.
- `camera-vs17_619_087` 2016-05-04 Moz. Spadoni e a. 1-1223 I p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le  [other]: The kind of vote could not be read from its wording ('Moz. Spadoni e a. 1-1223 I p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di s'): read the question put, then write yea/nay.
- `camera-vs17_619_085` 2016-05-04 Moz. Carfagna e a. 1-1187 III p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte  [other]: The kind of vote could not be read from its wording ('Moz. Carfagna e a. 1-1187 III p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme d'): read the question put, then write yea/nay.
- `camera-vs17_619_084` 2016-05-04 Moz. Carfagna e a. 1-1187 II p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte l [other]: The kind of vote could not be read from its wording ('Moz. Carfagna e a. 1-1187 II p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di'): read the question put, then write yea/nay.
- `camera-vs17_619_083` 2016-05-04 Moz. Carfagna e a. 1-1187 I p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le [other]: The kind of vote could not be read from its wording ('Moz. Carfagna e a. 1-1187 I p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di '): read the question put, then write yea/nay.
- `camera-vs17_619_082` 2016-05-04 Moz. Lupi e a. 1-1195 n.f. II p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte  [other]: The kind of vote could not be read from its wording ('Moz. Lupi e a. 1-1195 n.f. II p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme d'): read the question put, then write yea/nay.
- `camera-vs17_619_081` 2016-05-04 Moz. Lupi e a. 1-1195 n.f. I p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte l [other]: The kind of vote could not be read from its wording ('Moz. Lupi e a. 1-1195 n.f. I p.: Iniziative, in ambito nazionale e sovranazionale, per il contrasto di tutte le forme di'): read the question put, then write yea/nay.
- `camera-vs17_470_002` 2015-07-28 Moz. Rondini e a. 1-945 rif.: Iniziative in ambito internazionale in relazione al fenomeno dei matrimoni preco [other]: The kind of vote could not be read from its wording ('Moz. Rondini e a. 1-945 rif.: Iniziative in ambito internazionale in relazione al fenomeno dei matrimoni precoci e forza'): read the question put, then write yea/nay.
- `camera-vs17_470_001` 2015-07-28 Moz. Locatelli e a. 1-553 n.f.: Iniziative in ambito internazionale in relazione al fenomeno dei matrimoni pre [other]: The kind of vote could not be read from its wording ('Moz. Locatelli e a. 1-553 n.f.: Iniziative in ambito internazionale in relazione al fenomeno dei matrimoni precoci e for'): read the question put, then write yea/nay.
- `camera-vs17_410_012` 2015-04-16 Moz. Rondini e a. 1-809 III p.: Politiche a favore della natalità [other]: The kind of vote could not be read from its wording ('Moz. Rondini e a. 1-809 III p.: Politiche a favore della natalità'): read the question put, then write yea/nay.
- `camera-vs17_410_011` 2015-04-16 Moz. Rondini e a. 1-809 II p.: Politiche a favore della natalità [other]: The kind of vote could not be read from its wording ('Moz. Rondini e a. 1-809 II p.: Politiche a favore della natalità'): read the question put, then write yea/nay.
- `camera-vs17_410_010` 2015-04-16 Moz. Rondini e a. 1-809 I p. rif.: Politiche a favore della natalità [other]: The kind of vote could not be read from its wording ('Moz. Rondini e a. 1-809 I p. rif.: Politiche a favore della natalità'): read the question put, then write yea/nay.
- `camera-vs17_410_009` 2015-04-16 Moz. Sbrollini e a. 1-806: Politiche a favore della natalità [other]: The kind of vote could not be read from its wording ('Moz. Sbrollini e a. 1-806: Politiche a favore della natalità'): read the question put, then write yea/nay.
- `camera-vs17_410_008` 2015-04-16 Moz. Gigli e a. 1-804 rif.: Politiche a favore della natalità [other]: The kind of vote could not be read from its wording ('Moz. Gigli e a. 1-804 rif.: Politiche a favore della natalità'): read the question put, then write yea/nay.
- `camera-vs17_410_007` 2015-04-16 Moz. Rostellato e a. 1-802: Politiche a favore della natalità [other]: The kind of vote could not be read from its wording ('Moz. Rostellato e a. 1-802: Politiche a favore della natalità'): read the question put, then write yea/nay.
- `camera-vs17_410_006` 2015-04-16 Moz. Nicchi e a. 1-798 III p.: Politiche a favore della natalità [other]: The kind of vote could not be read from its wording ('Moz. Nicchi e a. 1-798 III p.: Politiche a favore della natalità'): read the question put, then write yea/nay.
- `camera-vs17_410_005` 2015-04-16 Moz. Nicchi e a. 1-798 II p.: Politiche a favore della natalità [other]: The kind of vote could not be read from its wording ('Moz. Nicchi e a. 1-798 II p.: Politiche a favore della natalità'): read the question put, then write yea/nay.
- `camera-vs17_410_004` 2015-04-16 Moz. Nicchi e a. 1-798 I p. rif.: Politiche a favore della natalità [other]: The kind of vote could not be read from its wording ('Moz. Nicchi e a. 1-798 I p. rif.: Politiche a favore della natalità'): read the question put, then write yea/nay.
- `camera-vs17_410_003` 2015-04-16 Moz. Lombardi e a. 1-794 rif.: Politiche a favore della natalità [other]: The kind of vote could not be read from its wording ('Moz. Lombardi e a. 1-794 rif.: Politiche a favore della natalità'): read the question put, then write yea/nay.
- `camera-vs17_410_002` 2015-04-16 Moz. Carfagna e a. 1-791: Politiche a favore della natalità [other]: The kind of vote could not be read from its wording ('Moz. Carfagna e a. 1-791: Politiche a favore della natalità'): read the question put, then write yea/nay.
- `camera-vs17_410_001` 2015-04-16 Moz. De Girolamo e a. 1-659: Politiche a favore della natalità [other]: The kind of vote could not be read from its wording ('Moz. De Girolamo e a. 1-659: Politiche a favore della natalità'): read the question put, then write yea/nay.
- `camera-vs17_255_003` 2014-07-02 Moz. Fratoianni e a 1-518 rif.: Iniziative volte alla tutela della libertà religiosa, con particolare riferime [other]: The kind of vote could not be read from its wording ('Moz. Fratoianni e a 1-518 rif.: Iniziative volte alla tutela della libertà religiosa, con particolare riferimento ai cri'): read the question put, then write yea/nay.
- `camera-vs17_255_002` 2014-07-02 Moz. Binetti e a 1-423 u.n.f.: Iniziative volte alla tutela della libertà religiosa, con particolare riferimen [other]: The kind of vote could not be read from its wording ('Moz. Binetti e a 1-423 u.n.f.: Iniziative volte alla tutela della libertà religiosa, con particolare riferimento ai cris'): read the question put, then write yea/nay.
- `camera-vs16_335_016` 2010-06-10 Moz. Vietti ed altri 1-383: Iniziative per la tutela dei diritti umani a Cuba, con particolare riferimento ai  [other]: The kind of vote could not be read from its wording ('Moz. Vietti ed altri 1-383: Iniziative per la tutela dei diritti umani a Cuba, con particolare riferimento ai dissidenti'): read the question put, then write yea/nay.
- `camera-vs16_335_015` 2010-06-10 Moz. Tempestini ed altri 1-381: Iniziative per la tutela dei diritti umani a Cuba, con particolare riferimento [other]: The kind of vote could not be read from its wording ('Moz. Tempestini ed altri 1-381: Iniziative per la tutela dei diritti umani a Cuba, con particolare riferimento ai dissid'): read the question put, then write yea/nay.
- `camera-vs16_335_014` 2010-06-10 Moz. Misiti ed altri 1-379: Iniziative per la tutela dei diritti umani a Cuba, con particolare riferimento ai  [other]: The kind of vote could not be read from its wording ('Moz. Misiti ed altri 1-379: Iniziative per la tutela dei diritti umani a Cuba, con particolare riferimento ai dissidenti'): read the question put, then write yea/nay.
- `camera-vs16_335_013` 2010-06-10 Moz. Evangelisti ed altri 1-376: Iniziative per la tutela dei diritti umani a Cuba, con particolare riferiment [other]: The kind of vote could not be read from its wording ('Moz. Evangelisti ed altri 1-376: Iniziative per la tutela dei diritti umani a Cuba, con particolare riferimento ai dissi'): read the question put, then write yea/nay.
- `camera-vs16_335_012` 2010-06-10 Moz. Mecacci ed altri 1-344 n.f.: Iniziative per la tutela dei diritti umani a Cuba, con particolare riferimen [other]: The kind of vote could not be read from its wording ('Moz. Mecacci ed altri 1-344 n.f.: Iniziative per la tutela dei diritti umani a Cuba, con particolare riferimento ai diss'): read the question put, then write yea/nay.
- `camera-vs16_335_011` 2010-06-10 Moz. Boniver ed altri 1-338: Iniziative per la tutela dei diritti umani a Cuba, con particolare riferimento ai [other]: The kind of vote could not be read from its wording ('Moz. Boniver ed altri 1-338: Iniziative per la tutela dei diritti umani a Cuba, con particolare riferimento ai dissident'): read the question put, then write yea/nay.
- `camera-vs16_203_007` 2009-07-15 Moz. Livia Turco e a 1-221 II p: Iniziative volte a contrastare l’uso dell’aborto come strumento di controllo  [other]: The kind of vote could not be read from its wording ('Moz. Livia Turco e a 1-221 II p: Iniziative volte a contrastare l’uso dell’aborto come strumento di controllo demografic'): read the question put, then write yea/nay.
- `camera-vs16_203_006` 2009-07-15 Moz. Livia Turco e a 1-221 I p: Iniziative volte a contrastare l’uso dell’aborto come strumento di controllo d [other]: The kind of vote could not be read from its wording ('Moz. Livia Turco e a 1-221 I p: Iniziative volte a contrastare l’uso dell’aborto come strumento di controllo demografico'): read the question put, then write yea/nay.
- `camera-vs16_203_005` 2009-07-15 Moz. Mura e a 1-214: Iniziative volte a contrastare l’uso dell’aborto come strumento di controllo demografico [other]: The kind of vote could not be read from its wording ('Moz. Mura e a 1-214: Iniziative volte a contrastare l’uso dell’aborto come strumento di controllo demografico'): read the question put, then write yea/nay.
- `camera-vs16_203_004` 2009-07-15 Moz. Farina Coscioni e a 1-213: Iniziative volte a contrastare l’uso dell’aborto come strumento di controllo d [other]: The kind of vote could not be read from its wording ('Moz. Farina Coscioni e a 1-213: Iniziative volte a contrastare l’uso dell’aborto come strumento di controllo demografico'): read the question put, then write yea/nay.
- `camera-vs16_203_003` 2009-07-15 Moz. Barani e a 1-211 II p: Iniziative volte a contrastare l’uso dell’aborto come strumento di controllo demog [other]: The kind of vote could not be read from its wording ('Moz. Barani e a 1-211 II p: Iniziative volte a contrastare l’uso dell’aborto come strumento di controllo demografico'): read the question put, then write yea/nay.
- `camera-vs16_203_002` 2009-07-15 Moz. Buttiglione e a 1-192 II p: Iniziative volte a contrastare l’uso dell’aborto come strumento di controllo  [other]: The kind of vote could not be read from its wording ('Moz. Buttiglione e a 1-192 II p: Iniziative volte a contrastare l’uso dell’aborto come strumento di controllo demografic'): read the question put, then write yea/nay.
- `camera-vs16_203_001` 2009-07-15 Moz. 1-192 e 1-211 - I p: Iniziative volte a contrastare l’uso dell’aborto come strumento di controllo demogra [other]: The kind of vote could not be read from its wording ('Moz. 1-192 e 1-211 - I p: Iniziative volte a contrastare l’uso dell’aborto come strumento di controllo demografico'): read the question put, then write yea/nay.

## Confirmed

### [x] `camera-vs19_727_051` RIS 6-308 PARTE RESTANTE - Votazione Risoluzione 6_00308

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_727_046` RIS 6-306 - Votazione Risoluzione 6_00306

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_727_041` RIS 6-303 NO PREM, CPV 5 E 15 DISP - Votazione Risoluzione 6_00303

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_727_039` RIS 6-302 NO PREM E CPV 2 DISP - Votazione Risoluzione 6_00302

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_727_036` RIS 6-301 NO PREM, CPV 1 E 21 DISP - Votazione Risoluzione 6_00301

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_727_035` RIS 6-300 - Votazione Risoluzione 6_00300

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_718_018` ODG 9/3118/10 - Votazione Ordine del giorno 9/3118/10

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed a non-binding motion on the decree requiring certain packaging to be compostable; the motion was not adopted; **Contrario** = voting No opposed adopting that non-binding motion on the decree requiring certain packaging to be compostable. _(read by the free session judge)_

### [x] `camera-vs19_704_037` ODG 9/3053/40 - Votazione Ordine del giorno 9/3053/40

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed non-binding motion 9/3053/40 on the decree on justice and the EU migration and asylum pact; the motion was not adopted; **Contrario** = voting No opposed adopting non-binding motion 9/3053/40 on the decree on justice and the EU migration and asylum pact. _(read by the free session judge)_

### [x] `camera-vs19_704_033` ODG 9/3053/36 - Votazione Ordine del giorno 9/3053/36

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed non-binding motion 9/3053/36 on the decree on justice and the EU migration and asylum pact; the motion was not adopted; **Contrario** = voting No opposed adopting non-binding motion 9/3053/36 on the decree on justice and the EU migration and asylum pact. _(read by the free session judge)_

### [x] `camera-vs19_704_027` ODG 9/3053/30 - Votazione Ordine del giorno 9/3053/30

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed non-binding motion 9/3053/30 on the decree on justice and the EU migration and asylum pact; the motion was not adopted; **Contrario** = voting No opposed adopting non-binding motion 9/3053/30 on the decree on justice and the EU migration and asylum pact. _(read by the free session judge)_

### [x] `camera-vs19_704_026` ODG 9/3053/28 - Votazione Ordine del giorno 9/3053/28

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed non-binding motion 9/3053/28 on the decree on justice and the EU migration and asylum pact; the motion was not adopted; **Contrario** = voting No opposed adopting non-binding motion 9/3053/28 on the decree on justice and the EU migration and asylum pact. _(read by the free session judge)_

### [x] `camera-vs19_704_024` ODG 9/3053/26 - Votazione Ordine del giorno 9/3053/26

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed non-binding motion 9/3053/26 on the decree on justice and the EU migration and asylum pact; the motion was not adopted; **Contrario** = voting No opposed adopting non-binding motion 9/3053/26 on the decree on justice and the EU migration and asylum pact. _(read by the free session judge)_

### [x] `camera-vs19_704_022` ODG 9/3053/24 - Votazione Ordine del giorno 9/3053/24

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed non-binding motion 9/3053/24 on the decree on justice and the EU migration and asylum pact; the motion was not adopted; **Contrario** = voting No opposed adopting non-binding motion 9/3053/24 on the decree on justice and the EU migration and asylum pact. _(read by the free session judge)_

### [x] `camera-vs19_704_017` ODG 9/3053/17 - Votazione Ordine del giorno 9/3053/17

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed non-binding motion 9/3053/17 on the decree on justice and the EU migration and asylum pact; the motion was not adopted; **Contrario** = voting No opposed adopting non-binding motion 9/3053/17 on the decree on justice and the EU migration and asylum pact. _(read by the free session judge)_

### [x] `camera-vs19_704_014` ODG 9/3053/14 - Votazione Ordine del giorno 9/3053/14

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed non-binding motion 9/3053/14 on the decree on justice and the EU migration and asylum pact; the motion was not adopted; **Contrario** = voting No opposed adopting non-binding motion 9/3053/14 on the decree on justice and the EU migration and asylum pact. _(read by the free session judge)_

### [x] `camera-vs19_704_013` ODG 9/3053/13 - Votazione Ordine del giorno 9/3053/13

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed non-binding motion 9/3053/13 on the decree on justice and the EU migration and asylum pact; the motion was not adopted; **Contrario** = voting No opposed adopting non-binding motion 9/3053/13 on the decree on justice and the EU migration and asylum pact. _(read by the free session judge)_

### [x] `camera-vs19_704_012` ODG 9/3053/12 - Votazione Ordine del giorno 9/3053/12

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed non-binding motion 9/3053/12 on the decree on justice and the EU migration and asylum pact; the motion was not adopted; **Contrario** = voting No opposed adopting non-binding motion 9/3053/12 on the decree on justice and the EU migration and asylum pact. _(read by the free session judge)_

### [x] `camera-vs19_704_010` ODG 9/3053/9 - Votazione Ordine del giorno 9/3053/9

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed non-binding motion 9/3053/9 on the decree on justice and the EU migration and asylum pact; the motion was not adopted; **Contrario** = voting No opposed adopting non-binding motion 9/3053/9 on the decree on justice and the EU migration and asylum pact. _(read by the free session judge)_

### [x] `camera-vs19_702_053` Ratifica accordo di cooperazione con l'Albania su diversi temi tra cui l'immigrazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to ratify the Italy-Albania agreement on strategic cooperation covering health, energy, security, migration management, education and other areas; **Contrario** = against ratifying that agreement. _(read by the free session judge)_

### [x] `camera-vs19_687_097` ODG 9/2825-A/23 - Votazione Ordine del giorno 9/2825-A/23

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting order of the day 9/2825-A/23, a non-binding motion on the youth and civil service bill; **Contrario** = voting No meant not adopting non-binding motion 9/2825-A/23 on the youth and civil service bill. _(read by the free session judge)_

### [x] `camera-vs19_687_066` EM 3.2 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendment 3.2 to the youth and civil service bill; **Contrario** = voting No meant not adopting amendment 3.2, so the youth and civil service bill stayed as it was. _(read by the free session judge)_

### [x] `camera-vs19_687_042` EM 2.15 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendment 2.15 to the youth and civil service bill; **Contrario** = voting No meant not adopting amendment 2.15, so the youth and civil service bill stayed as it was. _(read by the free session judge)_

### [x] `camera-vs19_687_024` EM 1.33 - Votazione

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendment 1.33 to the youth and civil service bill; **Contrario** = voting No meant not adopting amendment 1.33, so the youth and civil service bill stayed as it was. _(read by the free session judge)_

### [x] `camera-vs19_687_023` EM 1.32 - Votazione

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendment 1.32 to the youth and civil service bill; **Contrario** = voting No meant not adopting amendment 1.32, so the youth and civil service bill stayed as it was. _(read by the free session judge)_

### [x] `camera-vs19_687_022` EM 1.31 - Votazione

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendment 1.31 to the youth and civil service bill; **Contrario** = voting No meant not adopting amendment 1.31, so the youth and civil service bill stayed as it was. _(read by the free session judge)_

### [x] `camera-vs19_687_021` EM 1.30 - Votazione

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendment 1.30 to the youth and civil service bill; **Contrario** = voting No meant not adopting amendment 1.30, so the youth and civil service bill stayed as it was. _(read by the free session judge)_

### [x] `camera-vs19_687_020` EM 1.29 - Votazione

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendment 1.29 to the youth and civil service bill; **Contrario** = voting No meant not adopting amendment 1.29, so the youth and civil service bill stayed as it was. _(read by the free session judge)_

### [x] `camera-vs19_687_019` EM 1.28 - Votazione

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendment 1.28 to the youth and civil service bill; **Contrario** = voting No meant not adopting amendment 1.28, so the youth and civil service bill stayed as it was. _(read by the free session judge)_

### [x] `camera-vs19_687_018` EM 1.27 - Votazione

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendment 1.27 to the youth and civil service bill; **Contrario** = voting No meant not adopting amendment 1.27, so the youth and civil service bill stayed as it was. _(read by the free session judge)_

### [x] `camera-vs19_687_017` EM 1.26 - Votazione

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed amendment 1.26 to the youth and universal civil service bill; the amendment was not adopted; **Contrario** = voting No opposed amendment 1.26 to the youth and universal civil service bill, leaving its text unchanged. _(read by the free session judge)_

### [x] `camera-vs19_687_016` EM 1.25 - Votazione

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed amendment 1.25 to the youth and universal civil service bill; the amendment was not adopted; **Contrario** = voting No opposed amendment 1.25 to the youth and universal civil service bill, leaving its text unchanged. _(read by the free session judge)_

### [x] `camera-vs19_683_009` MOZ 1-586 - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_683_004` RIS 6-266 - Votazione Risoluzione 6_00266

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_676_042` ODG 9/2947/16 - Votazione Ordine del giorno 9/2947/16

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting order of the day 9/2947/16, a non-binding motion on the bill converting the decree on assisted voluntary returns into law; **Contrario** = voting No meant not adopting non-binding motion 9/2947/16 on the bill converting the decree on assisted voluntary returns into law. _(read by the free session judge)_

### [x] `camera-vs19_676_041` ODG 9/2947/15 - Votazione Ordine del giorno 9/2947/15

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting order of the day 9/2947/15, a non-binding motion on the bill converting the decree on assisted voluntary returns into law; **Contrario** = voting No meant not adopting non-binding motion 9/2947/15 on the bill converting the decree on assisted voluntary returns into law. _(read by the free session judge)_

### [x] `camera-vs19_676_038` ODG 9/2947/11 - Votazione Ordine del giorno 9/2947/11

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting order of the day 9/2947/11, a non-binding motion on the bill converting the decree on assisted voluntary returns into law; **Contrario** = voting No meant not adopting non-binding motion 9/2947/11 on the bill converting the decree on assisted voluntary returns into law. _(read by the free session judge)_

### [x] `camera-vs19_676_035` ODG 9/2947/8 - Votazione Ordine del giorno 9/2947/8

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting order of the day 9/2947/8, a non-binding motion on the bill converting the decree on assisted voluntary returns into law; **Contrario** = voting No meant not adopting non-binding motion 9/2947/8 on the bill converting the decree on assisted voluntary returns into law. _(read by the free session judge)_

### [x] `camera-vs19_676_031` ODG 9/2947/4 - Votazione Ordine del giorno 9/2947/4

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting order of the day 9/2947/4, a non-binding motion on the bill converting the decree on assisted voluntary returns into law; **Contrario** = voting No meant not adopting non-binding motion 9/2947/4 on the bill converting the decree on assisted voluntary returns into law. _(read by the free session judge)_

### [x] `camera-vs19_676_030` ODG 9/2947/3 - Votazione Ordine del giorno 9/2947/3

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting order of the day 9/2947/3, a non-binding motion on the bill converting the decree on assisted voluntary returns into law; **Contrario** = voting No meant not adopting non-binding motion 9/2947/3 on the bill converting the decree on assisted voluntary returns into law. _(read by the free session judge)_

### [x] `camera-vs19_676_016` EM 1.26, 1.27 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendments 1.26 and 1.27 to the bill converting the decree on assisted voluntary returns into law; **Contrario** = voting No meant not adopting amendments 1.26 and 1.27 to the bill converting the decree on assisted voluntary returns into law. _(read by the free session judge)_

### [x] `camera-vs19_676_011` EM 1.17 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendment 1.17 to the bill converting the decree on assisted voluntary returns into law; **Contrario** = voting No meant not adopting amendment 1.17 to the bill converting the decree on assisted voluntary returns into law. _(read by the free session judge)_

### [x] `camera-vs19_676_006` EM 1.9 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendment 1.9 to the bill converting the decree on assisted voluntary returns into law; **Contrario** = voting No meant not adopting amendment 1.9 to the bill converting the decree on assisted voluntary returns into law. _(read by the free session judge)_

### [x] `camera-vs19_676_004` EM 1.8 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendment 1.8 to the bill converting the decree on assisted voluntary returns into law; **Contrario** = voting No meant not adopting amendment 1.8 to the bill converting the decree on assisted voluntary returns into law. _(read by the free session judge)_

### [x] `camera-vs19_673_016` RIS 6-260 NO PREM NO CPV 4, 22 DISP - Votazione Risoluzione 6_00260

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_673_011` RIS 6-258 NO PREM NO CPV2,3,7,10DIS - Votazione Risoluzione 6_00258

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_673_007` RIS 6-256 NO CPV 1, 11, 13 DISP - Votazione Risoluzione 6_00256

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `senato-19-424-9` ODG G2.102, Maiorino e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = adopted order of the day G2.102, a non-binding motion setting out how the Senate wants the school informed-consent bill applied; **Contrario** = rejected that non-binding motion on the school informed-consent bill. _(read by the free session judge)_

### [x] `senato-19-424-8` ODG G1.1, De Cristofaro e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = adopted order of the day G1.1, a non-binding motion setting out how the Senate wants the school informed-consent bill applied; **Contrario** = rejected that non-binding motion on the school informed-consent bill. _(read by the free session judge)_

### [x] `senato-19-424-7` Em. 1.75, De Cristofaro e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = adopted amendment 1.75, an opposition amendment changing article 1 of the school informed-consent bill; **Contrario** = rejected that amendment, leaving article 1 of the school informed-consent bill as drafted. _(read by the free session judge)_

### [x] `senato-19-424-6` Em. 1.106, Maiorino e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = adopted amendment 1.106, an opposition amendment changing article 1 of the school informed-consent bill; **Contrario** = rejected that amendment, leaving article 1 of the school informed-consent bill as drafted. _(read by the free session judge)_

### [x] `senato-19-424-5` Em. 1.55, D'Elia e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = adopted amendment 1.55, an opposition amendment changing article 1 of the school informed-consent bill; **Contrario** = rejected that amendment, leaving article 1 of the school informed-consent bill as drafted. _(read by the free session judge)_

### [x] `senato-19-424-4` Em. 1.53, D'Elia e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = adopted amendment 1.53, an opposition amendment changing article 1 of the school informed-consent bill; **Contrario** = rejected that amendment, leaving article 1 of the school informed-consent bill as drafted. _(read by the free session judge)_

### [x] `senato-19-424-2` Em. 1.23 (1a parte) , D'Elia e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = adopted the first part of amendment 1.23, an opposition amendment changing article 1 of the school informed-consent bill; **Contrario** = rejected that amendment, leaving article 1 of the school informed-consent bill as drafted. _(read by the free session judge)_

### [x] `senato-19-424-16` Votazione finale

- Favorevole +2 / Contrario -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = passed the school informed-consent bill, requiring parental consent for school sex education activities, as a whole at its final Senate vote; **Contrario** = voted against passing the school informed-consent bill as a whole. _(read by the free session judge)_

### [x] `senato-19-424-15` Em. 3.0.1, D'Elia e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = adopted amendment 3.0.1, an opposition amendment adding new text after article 3 of the school informed-consent bill; **Contrario** = rejected that amendment, leaving the school informed-consent bill as drafted. _(read by the free session judge)_

### [x] `senato-19-424-1` Votazione questione pregiudiziale

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = threw out the school informed-consent bill (parental consent for school sex education) outright on a preliminary objection, before debating its articles; **Contrario** = refused to throw the bill out, so it went on to be debated article by article. _(read by the free session judge)_

### [x] `senato-19-423-1` Votazione questione sospensiva

- Favorevole +2 / Contrario -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to reject 19/S.104 (Morte volontaria medicalmente assistita (Bazoli and others), in committee since the start of the legislature) outright at this stage (a motion to reject); **Contrario** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_666_041` ODG 9/632-A E ABB/6 - Votazione Ordine del giorno 9/632-A E ABB/6

- Favorevole +1 / Contrario -1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/632-A E ABB/6, a non-binding motion on the bill amending the data protection code on publishing acquittal rulings; **Contrario** = voting No rejected order of the day 9/632-A E ABB/6, a non-binding motion on the bill amending the data protection code on publishing acquittal rulings. _(read by the free session judge)_

### [x] `camera-vs19_666_040` ODG 9/632-A E ABB/5 - Votazione Ordine del giorno 9/632-A E ABB/5

- Favorevole +1 / Contrario -1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/632-A E ABB/5, a non-binding motion on the bill amending the data protection code on publishing acquittal rulings; **Contrario** = voting No rejected order of the day 9/632-A E ABB/5, a non-binding motion on the bill amending the data protection code on publishing acquittal rulings. _(read by the free session judge)_

### [x] `camera-vs19_659_003` MOZ 1-534 NF CPV 17 DISP - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_648_118` ODG 9/2886/143 - Votazione Ordine del giorno 9/2886/143

- Favorevole +1 / Contrario -1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/2886/143, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration; **Contrario** = voting No rejected order of the day 9/2886/143, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration. _(read by the free session judge)_

### [x] `camera-vs19_648_110` ODG 9/2886/130 - Votazione Ordine del giorno 9/2886/130

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/2886/130, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration; **Contrario** = voting No rejected order of the day 9/2886/130, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration. _(read by the free session judge)_

### [x] `camera-vs19_648_106` ODG 9/2886/126 - Votazione Ordine del giorno 9/2886/126

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/2886/126, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration; **Contrario** = voting No rejected order of the day 9/2886/126, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration. _(read by the free session judge)_

### [x] `camera-vs19_648_104` ODG 9/2886/124 - Votazione Ordine del giorno 9/2886/124

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/2886/124, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration; **Contrario** = voting No rejected order of the day 9/2886/124, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration. _(read by the free session judge)_

### [x] `camera-vs19_648_086` ODG 9/2886/102 - Votazione Ordine del giorno 9/2886/102

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/2886/102, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration; **Contrario** = voting No rejected order of the day 9/2886/102, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration. _(read by the free session judge)_

### [x] `camera-vs19_648_074` ODG 9/2886/86 - Votazione Ordine del giorno 9/2886/86

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/2886/86, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration; **Contrario** = voting No rejected order of the day 9/2886/86, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration. _(read by the free session judge)_

### [x] `camera-vs19_648_035` ODG 9/2886/39 - Votazione Ordine del giorno 9/2886/39

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/2886/39, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration; **Contrario** = voting No rejected order of the day 9/2886/39, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration. _(read by the free session judge)_

### [x] `camera-vs19_648_019` ODG 9/2886/23 - Votazione Ordine del giorno 9/2886/23

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/2886/23, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration; **Contrario** = voting No rejected order of the day 9/2886/23, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration. _(read by the free session judge)_

### [x] `camera-vs19_648_017` ODG 9/2886/21 - Votazione Ordine del giorno 9/2886/21

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/2886/21, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration; **Contrario** = voting No rejected order of the day 9/2886/21, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration. _(read by the free session judge)_

### [x] `camera-vs19_648_007` ODG 9/2886/9 - Votazione Ordine del giorno 9/2886/9

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/2886/9, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration; **Contrario** = voting No rejected order of the day 9/2886/9, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration. _(read by the free session judge)_

### [x] `camera-vs19_648_005` ODG 9/2886/7 - Votazione Ordine del giorno 9/2886/7

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/2886/7, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration; **Contrario** = voting No rejected order of the day 9/2886/7, a non-binding motion on the bill converting decree-law 23/2026 on public security and immigration. _(read by the free session judge)_

### [x] `camera-vs19_643_002` MOZ 1-565 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_641_005` ODG 9/2807-A/8 - Votazione Ordine del giorno 9/2807-A/8

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/2807-A/8, a non-binding motion on the bill converting decree-law 19/2026 on the recovery plan (PNRR) and cohesion policy; **Contrario** = voting No rejected order of the day 9/2807-A/8, a non-binding motion on the bill converting decree-law 19/2026 on the recovery plan (PNRR) and cohesion policy. _(read by the free session judge)_

### [x] `camera-vs19_631_017` RIS 6-246 NO CPV 13 DISP - Votazione Risoluzione 6_00246

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_631_011` RIS 6-244 NO PREC NO CPV 2 E 5 DISP - Votazione Risoluzione 6_00244

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_631_006` RIS 6-243 CPV 1, 3, 11 E 14 DISP - Votazione Risoluzione 6_00243

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_631_005` RIS 6-242 - Votazione Risoluzione 6_00242

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_626_001` MOZ 1-545 NF - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_620_009` ODG 9/2753-A/21 - Votazione Ordine del giorno 9/2753-A/21

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported order of the day 9/2753-A/21, a non-binding motion linked to the decree on regulatory deadlines; **Contrario** = voting No opposed that non-binding order of the day linked to the decree on regulatory deadlines. _(read by the free session judge)_

### [x] `camera-vs19_618_004` MOZ 1-542 NF RIF NO CPV 11 DISP - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_618_002` MOZ 1-518 NF RIF CPV 2,3,8,13 DISP - Votazione

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_618_001` MOZ 1-518 NF RIF NO C 2,3,6,8,13 DI - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_599_038` EM 4.1000 - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes would have adopted amendment 4.1000 to the bill giving the government power to support non-formal educational and recreational activities; **Contrario** = voting No kept the bill on non-formal educational and recreational activities as it stood, without amendment 4.1000. _(read by the free session judge)_

### [x] `camera-vs19_598_009` RIS 6-234 - Votazione Risoluzione 6_00234

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_598_002` RIS 6-229 NO CPV 9, 10, 11, 20 DISP - Votazione Risoluzione 6_00229

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_589_097` ODG 9/2750/141 - Votazione Ordine del giorno 9/2750/141

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported order of the day 9/2750/141, a non-binding motion linked to the 2026 state budget and 2026-2028 multi-year budget; **Contrario** = voting No opposed that non-binding order of the day linked to the 2026 state budget and 2026-2028 multi-year budget. _(read by the free session judge)_

### [x] `camera-vs19_586_012` RIS 6-218 NO CPV 7 DISP - Votazione Risoluzione 6_00218

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_586_009` RIS 6-217 NO CPV 2-4, 7 E 8-16 DISP - Votazione Risoluzione 6_00217

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_586_002` RIS 6-215 NO CPV 2, 11,12 E 14 DISP - Votazione Risoluzione 6_00215

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_582_009` MOZ 1-526 RIF NO CPV 12 DIS, 6,16 P - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_582_004` MOZ 1-529 - Votazione

- Favorevole +2 / Contrario -2; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_582_002` MOZ 1-524 - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_582_001` MOZ 1-519 NF - Votazione

- Favorevole +2 / Contrario -2; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_581_084` ODG 9/2678-A/28 - Votazione Ordine del giorno 9/2678-A/28

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported order of the day 9/2678-A/28, a non-binding motion linked to the decree-law on urgent economic measures; **Contrario** = voting No opposed that non-binding order of the day linked to the decree-law on urgent economic measures. _(read by the free session judge)_

### [x] `camera-vs19_580_034` EM 1.199 - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes would have adopted amendment 1.199 to the annual law on market competition for 2025; **Contrario** = voting No kept the 2025 annual market and competition law as it stood, without amendment 1.199. _(read by the free session judge)_

### [x] `camera-vs19_577_087` ODG 9/2574-A/3 - Votazione Ordine del giorno 9/2574-A/3

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported order of the day 9/2574-A/3, a non-binding motion linked to the 2025 EU delegation law on transposing European directives; **Contrario** = voting No opposed that non-binding order of the day linked to the 2025 EU delegation law on transposing European directives. _(read by the free session judge)_

### [x] `camera-vs19_577_085` ODG 9/2574-A/1 - Votazione Ordine del giorno 9/2574-A/1

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported order of the day 9/2574-A/1, a non-binding motion linked to the 2025 EU delegation law on transposing European directives; **Contrario** = voting No opposed that non-binding order of the day linked to the 2025 EU delegation law on transposing European directives. _(read by the free session judge)_

### [x] `camera-vs19_576_041` ODG 9/2423-A E ABB/25 - Votazione Ordine del giorno 9/2423-A E ABB/25

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_040` ODG 9/2423-A E ABB/24 - Votazione Ordine del giorno 9/2423-A E ABB/24

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_039` ODG 9/2423-A E ABB/23 - Votazione Ordine del giorno 9/2423-A E ABB/23

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_038` ODG 9/2423-A E ABB/22 - Votazione Ordine del giorno 9/2423-A E ABB/22

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_037` ODG 9/2423-A E ABB/21 - Votazione Ordine del giorno 9/2423-A E ABB/21

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_036` ODG 9/2423-A E ABB/20 - Votazione Ordine del giorno 9/2423-A E ABB/20

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_035` ODG 9/2423-A E ABB/19 - Votazione Ordine del giorno 9/2423-A E ABB/19

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_034` ODG 9/2423-A E ABB/18 - Votazione Ordine del giorno 9/2423-A E ABB/18

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_033` ODG 9/2423-A E ABB/17 - Votazione Ordine del giorno 9/2423-A E ABB/17

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_031` ODG 9/2423-A E ABB/13 - Votazione Ordine del giorno 9/2423-A E ABB/13

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_030` ODG 9/2423-A E ABB/12 - Votazione Ordine del giorno 9/2423-A E ABB/12

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_028` ODG 9/2423-A E ABB/10 - Votazione Ordine del giorno 9/2423-A E ABB/10

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_027` ODG 9/2423-A E ABB/9 - Votazione Ordine del giorno 9/2423-A E ABB/9

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_026` ODG 9/2423-A E ABB/8 - Votazione Ordine del giorno 9/2423-A E ABB/8

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_025` ODG 9/2423-A E ABB/6 - Votazione Ordine del giorno 9/2423-A E ABB/6

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_024` ODG 9/2423-A E ABB/5 - Votazione Ordine del giorno 9/2423-A E ABB/5

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_023` ODG 9/2423-A E ABB/4 - Votazione Ordine del giorno 9/2423-A E ABB/4

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_020` ART AGG 3.05 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = adopted additional article 3.05 to the school informed-consent bill (parental consent for school sex education); the record does not give its text; **Contrario** = rejected that additional article, leaving the school informed-consent bill as drafted. _(read by the free session judge)_

### [x] `camera-vs19_576_015` ARTICOLO 2 - Votazione Articolo 2

- Favorevole +2 / Contrario -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt article 2 of 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_013` EM 2.2, 2.4 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 2 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_012` ARTICOLO 1 - Votazione Articolo 1

- Favorevole +2 / Contrario -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt article 1 of 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_011` EM 1.1000, 1.1001, 1.1002, 1.1005 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_010` EM 1.173 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_009` EM 1.171, 1.172 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_008` EM 1.1011 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_007` EM 1.187 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_006` EM 1.164 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_005` EM 1.158 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_004` EM 1.149 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_003` EM 1.145 - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_576_002` EM 1.1006 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_572_210` ODG 9/2655/32 - Votazione Ordine del giorno 9/2655/32

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported order of the day 9/2655/32, a non-binding motion linked to provisions simplifying and digitalising economic procedures for citizens and businesses; **Contrario** = voting No opposed that non-binding order of the day linked to provisions simplifying and digitalising economic procedures for citizens and businesses. _(read by the free session judge)_

### [x] `camera-vs19_571_044` ODG 9/2528/25 - Votazione Ordine del giorno 9/2528/25

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was in favour of a non-binding order of the day on the bill creating the crime of femicide and other measures against violence against women; **Contrario** = a No vote was against that non-binding order of the day on the femicide bill. _(read by the free session judge)_

### [x] `camera-vs19_571_042` ODG 9/2528/23 - Votazione Ordine del giorno 9/2528/23

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was in favour of a non-binding order of the day on the bill creating the crime of femicide and other measures against violence against women; **Contrario** = a No vote was against that non-binding order of the day on the femicide bill. _(read by the free session judge)_

### [x] `camera-vs19_571_036` ODG 9/2528/16 - Votazione Ordine del giorno 9/2528/16

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported order of the day 9/2528/16, a non-binding motion linked to the bill introducing a crime of femicide and other measures against violence towards women; **Contrario** = voting No opposed that non-binding order of the day linked to the bill introducing a crime of femicide and other measures against violence towards women. _(read by the free session judge)_

### [x] `camera-vs19_571_035` ODG 9/2528/12 - Votazione Ordine del giorno 9/2528/12

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported order of the day 9/2528/12, a non-binding motion linked to the bill introducing a crime of femicide and other measures against violence towards women; **Contrario** = voting No opposed that non-binding order of the day linked to the bill introducing a crime of femicide and other measures against violence towards women. _(read by the free session judge)_

### [x] `camera-vs19_571_033` ODG 9/2528/7 - Votazione Ordine del giorno 9/2528/7

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported order of the day 9/2528/7, a non-binding motion linked to the bill introducing a crime of femicide and other measures against violence towards women; **Contrario** = voting No opposed that non-binding order of the day linked to the bill introducing a crime of femicide and other measures against violence towards women. _(read by the free session judge)_

### [x] `camera-vs19_571_032` ODG 9/2528/4 - Votazione Ordine del giorno 9/2528/4

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported order of the day 9/2528/4, a non-binding motion linked to the bill introducing a crime of femicide and other measures against violence towards women; **Contrario** = voting No opposed that non-binding order of the day linked to the bill introducing a crime of femicide and other measures against violence towards women. _(read by the free session judge)_

### [x] `camera-vs19_571_015` EM 4.1000 - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes would have adopted amendment 4.1000 to the bill introducing a crime of femicide and other measures against violence towards women; **Contrario** = voting No kept the bill introducing a crime of femicide unchanged, without amendment 4.1000. _(read by the free session judge)_

### [x] `camera-vs19_571_007` EM 2.4 - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes would have adopted amendment 2.4 to the bill introducing a crime of femicide and other measures against violence towards women; **Contrario** = voting No kept the bill introducing a crime of femicide unchanged, without amendment 2.4. _(read by the free session judge)_

### [x] `camera-vs19_569_002` ODG 9/1693-A/4 - Votazione Ordine del giorno 9/1693-A/4

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was in favour of a non-binding order of the day on the bill amending the penal code's sexual violence offence around freely expressed consent; **Contrario** = a No vote was against that non-binding order of the day on the sexual violence bill. _(read by the free session judge)_

### [x] `camera-vs19_569_001` PDL 1693-A - ODG 9/1693-A/1 - Votazione Ordine del giorno 9/1693-A/1

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was in favour of a non-binding order of the day on the bill amending the penal code's sexual violence offence around freely expressed consent; **Contrario** = a No vote was against that non-binding order of the day on the sexual violence bill. _(read by the free session judge)_

### [x] `camera-vs19_568_075` ODG 9/2643-A/26 - Votazione Ordine del giorno 9/2643-A/26

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting this non-binding order of the day on the decree-law on regular entry of foreign workers and migration management; **Contrario** = voting No meant opposing adoption of this non-binding order of the day on that decree-law. _(read by the free session judge)_

### [x] `camera-vs19_568_073` ODG 9/2643-A/24 - Votazione Ordine del giorno 9/2643-A/24

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting this non-binding order of the day on the decree-law on regular entry of foreign workers and migration management; **Contrario** = voting No meant opposing adoption of this non-binding order of the day on that decree-law. _(read by the free session judge)_

### [x] `camera-vs19_568_067` ODG 9/2643-A/10 - Votazione Ordine del giorno 9/2643-A/10

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting this non-binding order of the day on the decree-law on regular entry of foreign workers and migration management; **Contrario** = voting No meant opposing adoption of this non-binding order of the day on that decree-law. _(read by the free session judge)_

### [x] `camera-vs19_568_066` ODG 9/2643-A/9 - Votazione Ordine del giorno 9/2643-A/9

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was in favour of a non-binding order of the day on the decree on regular entry of foreign workers and migration management; **Contrario** = a No vote was against that non-binding order of the day on the decree. _(read by the free session judge)_

### [x] `camera-vs19_568_065` ODG 9/2643-A/8 - Votazione Ordine del giorno 9/2643-A/8

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was in favour of a non-binding order of the day on the decree on regular entry of foreign workers and migration management; **Contrario** = a No vote was against that non-binding order of the day on the decree. _(read by the free session judge)_

### [x] `camera-vs19_568_063` ODG 9/2643-A/4 - Votazione Ordine del giorno 9/2643-A/4

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was in favour of a non-binding order of the day on the decree on regular entry of foreign workers and migration management; **Contrario** = a No vote was against that non-binding order of the day on the decree. _(read by the free session judge)_

### [x] `camera-vs19_568_058` EM 8.3 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was in favour of amendment 8.3 to the decree on regular entry of foreign workers and migration management; **Contrario** = a No vote was against amendment 8.3, keeping the decree's text as it stood. _(read by the free session judge)_

### [x] `camera-vs19_568_051` EM 7.10 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was in favour of amendment 7.10 to the decree on regular entry of foreign workers and migration management; **Contrario** = a No vote was against amendment 7.10, keeping the decree's text as it stood. _(read by the free session judge)_

### [x] `camera-vs19_568_031` EM 3.6 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was in favour of amendment 3.6 to the decree on regular entry of foreign workers and migration management; **Contrario** = a No vote was against amendment 3.6, keeping the decree's text as it stood. _(read by the free session judge)_

### [x] `camera-vs19_568_030` EM 3.5 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was in favour of amendment 3.5 to the decree on regular entry of foreign workers and migration management; **Contrario** = a No vote was against amendment 3.5, keeping the decree's text as it stood. _(read by the free session judge)_

### [x] `camera-vs19_565_001` DDL 2423-A E AB - EM 1.134 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_564_001` DDL 2423-A E AB - EM 1.38 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_563_005` DDL 2423-A E AB - EM 1.3, 1.5 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_555_107` EM 19.9, 19.10 - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendments 19.9 and 19.10 to the bill on regulatory simplification and delegated powers to the Government; **Contrario** = voting No meant rejecting amendments 19.9 and 19.10, leaving the bill as drafted. _(read by the free session judge)_

### [x] `camera-vs19_555_104` EM 19.5 - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendment 19.5 to the bill on regulatory simplification and delegated powers to the Government; **Contrario** = voting No meant rejecting amendment 19.5, leaving the bill as drafted. _(read by the free session judge)_

### [x] `camera-vs19_552_042` Risoluzione n. 6-00212, ad eccezione del capoverso terzo della parte dispositiva, BOSCHI MARIA ELENA (IVICRE) ed altri - Votazione Risoluzione 6_00212

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_552_037` Risoluzione n. 6-00210, ad eccezione dei capoversi primo, secondo, terzo, quarto, quinto, ottavo e nono della parte dispositiva, ZANELLA LUANA (AVS) ed altri - 

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_552_034` Risoluzione n. 6-00209, ad eccezione dei capoversi primo e decimo della parte dispositiva, BRAGA CHIARA (PD-IDP) ed altri - Votazione Risoluzione 6_00209

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_552_031` Risoluzione n. 6-00208, ad eccezione dei capoversi terzo, quinto, sesto, settimo, ottavo e nono della parte dispositiva, RICCIARDI RICCARDO (M5S) ed altri - Vot

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_548_001` Mozione n. 1-00498 SCHLEIN ELLY (PD-IDP), FRATOIANNI NICOLA (AVS), BOSCHI MARIA ELENA (IVICRE), MAGI RICCARDO (M-+EUR) ed altri - Votazione Mozione 1_00498

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_547_037` Ordine del giorno n. 9/2369/9 MANZI IRENE (PD-IDP) - Votazione Ordine del giorno 9/2369/9 DDL n. 2369

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting this non-binding order of the day on the reform of services for citizens and businesses abroad; **Contrario** = voting No meant opposing adoption of this non-binding order of the day on that reform. _(read by the free session judge)_

### [x] `camera-vs19_547_035` Ordine del giorno n. 9/2369/6 PASTORELLA GIULIA (APERRE) - Votazione Ordine del giorno 9/2369/6 DDL n. 2369

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting this non-binding order of the day on the reform of services for citizens and businesses abroad; **Contrario** = voting No meant opposing adoption of this non-binding order of the day on that reform. _(read by the free session judge)_

### [x] `camera-vs19_547_019` Emendamento 1.4 RICCIARDI TONI (PD-IDP) - Votazione Emendamento 1.4 DDL n. 2369

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting amendment 1.4 to the bill revising services for citizens and businesses abroad; **Contrario** = voting No meant rejecting amendment 1.4, leaving the bill as drafted. _(read by the free session judge)_

### [x] `camera-vs19_519_035` ODG 9/2526/7 - Votazione Ordine del giorno 9/2526/7

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a vote to adopt order of the day 9, a non-binding motion attached to the bill converting the decree on universities, research, education and health; **Contrario** = a vote against order of the day 9, so the bill converting that decree goes ahead without this non-binding commitment. _(read by the free session judge)_

### [x] `camera-vs19_498_194` SUBEM 0.19.200.4 - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported sub-amendment 0.19.200.4 to the bill containing provisions and government delegations on artificial intelligence; **Contrario** = a No vote opposed sub-amendment 0.19.200.4 to the bill containing provisions and government delegations on artificial intelligence. _(read by the free session judge)_

### [x] `camera-vs19_498_050` EM 7.2 - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 7 to the text “Disposizioni e deleghe al Governo in materia di intelligenza artificiale”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_498_002` EM 1.2 - Votazione

- Favorevole +1 / Contrario -1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to the text “Disposizioni e deleghe al Governo in materia di intelligenza artificiale”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_495_014` MOZ 1-461 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_495_011` MOZ 1-457 - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_495_009` MOZ 1-426 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_491_134` ODG 9/2280/6 - Votazione Ordine del giorno 9/2280/6

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Delega al Governo per il recepimento delle direttive europee e l'attuazione di altri atti…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_489_025` ODG 9/2420/43 - Votazione Ordine del giorno 9/2420/43

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 7 aprile 2025, n. 45, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_489_004` ODG 9/2420/5 - Votazione Ordine del giorno 9/2420/5

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 7 aprile 2025, n. 45, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_489_002` ODG 9/2420/3 - Votazione Ordine del giorno 9/2420/3

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 7 aprile 2025, n. 45, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_487_113` ODG 9/2355/151 - Votazione Ordine del giorno 9/2355/151

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting yes backed a non-binding order of the day (9/2355/151) on the public security decree-law of April 2025; **Contrario** = voting no opposed adopting that non-binding order of the day on the public security decree-law of April 2025. _(read by the free session judge)_

### [x] `camera-vs19_487_077` ODG 9/2355/107 - Votazione Ordine del giorno 9/2355/107

- Favorevole +1 / Contrario -1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge del decreto-legge 11 aprile 2025, n. 48, recante disposizioni…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_487_042` ODG 9/2355/71 - Votazione Ordine del giorno 9/2355/71

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge del decreto-legge 11 aprile 2025, n. 48, recante disposizioni…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_487_033` ODG 9/2355/59 - Votazione Ordine del giorno 9/2355/59

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge del decreto-legge 11 aprile 2025, n. 48, recante disposizioni…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_086` Conversione decreto cittadinanza italiana

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voted to convert into law, with changes, the government's urgent decree of 28 March 2025 on Italian citizenship; **Contrario** = voted against converting that urgent citizenship decree into law. _(read by the free session judge)_

### [x] `camera-vs19_482_085` ODG 9/2402/20 - Votazione Ordine del giorno 9/2402/20

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting non-binding motion 9/2402/20 on the citizenship decree-law of March 2025; **Contrario** = voting No meant refusing to adopt non-binding motion 9/2402/20 on the citizenship decree-law of March 2025. _(read by the free session judge)_

### [x] `camera-vs19_482_084` ODG 9/2402/19 - Votazione Ordine del giorno 9/2402/19

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting non-binding motion 9/2402/19 on the citizenship decree-law of March 2025; **Contrario** = voting No meant refusing to adopt non-binding motion 9/2402/19 on the citizenship decree-law of March 2025. _(read by the free session judge)_

### [x] `camera-vs19_482_083` ODG 9/2402/18 - Votazione Ordine del giorno 9/2402/18

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting non-binding motion 9/2402/18 on the citizenship decree-law of March 2025; **Contrario** = voting No meant refusing to adopt non-binding motion 9/2402/18 on the citizenship decree-law of March 2025. _(read by the free session judge)_

### [x] `camera-vs19_482_081` ODG 9/2402/16 - Votazione Ordine del giorno 9/2402/16

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting non-binding motion 9/2402/16 on the citizenship decree-law of March 2025; **Contrario** = voting No meant refusing to adopt non-binding motion 9/2402/16 on the citizenship decree-law of March 2025. _(read by the free session judge)_

### [x] `camera-vs19_482_079` ODG 9/2402/14 - Votazione Ordine del giorno 9/2402/14

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_076` ODG 9/2402/10 - Votazione Ordine del giorno 9/2402/10

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_075` ODG 9/2402/9 - Votazione Ordine del giorno 9/2402/9

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_074` ODG 9/2402/8 - Votazione Ordine del giorno 9/2402/8

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_073` ODG 9/2402/7 - Votazione Ordine del giorno 9/2402/7

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_072` ODG 9/2402/6 - Votazione Ordine del giorno 9/2402/6

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_071` ODG 9/2402/5 - Votazione Ordine del giorno 9/2402/5

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_070` ODG 9/2402/3 - Votazione Ordine del giorno 9/2402/3

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_069` ODG 9/2402/2 - Votazione Ordine del giorno 9/2402/2

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_068` ODG 9/2402/1 - Votazione Ordine del giorno 9/2402/1

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_061` EM 1-TER.3 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_060` EM 1-TER.2 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_057` EM 1.64 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_056` EM 1.63 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_055` EM 1.62 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_054` EM 1.57 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_043` EM 1.43 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_042` EM 1.42 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_030` EM 1.30 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_029` EM 1.1006 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_028` EM 1.29 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_025` EM 1.1011 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_018` EM 1.18 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1 to the text “Conversione in legge, con modificazioni, del decreto-legge 28 marzo 2025, n. 36, recante…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_482_008` EM 1.6 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting yes backed amendment 1.6 to the citizenship decree-law of March 2025; the record does not say what it changed; **Contrario** = voting no opposed amendment 1.6 to the citizenship decree-law, so that change was not made. _(read by the free session judge)_

### [x] `camera-vs19_482_006` EM 1.7 - Votazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting yes backed amendment 1.7 to the citizenship decree-law of March 2025; the record does not say what it changed; **Contrario** = voting no opposed amendment 1.7 to the citizenship decree-law, so that change was not made. _(read by the free session judge)_

### [x] `camera-vs19_481_054` ODG 9/2329-A/57 - Votazione Ordine del giorno 9/2329-A/57

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting non-binding motion 9/2329-A/57 on the March 2025 decree-law on combating irregular immigration; **Contrario** = voting No meant refusing to adopt non-binding motion 9/2329-A/57 on the March 2025 decree-law on combating irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_481_053` ODG 9/2329-A/56 - Votazione Ordine del giorno 9/2329-A/56

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting non-binding motion 9/2329-A/56 on the March 2025 decree-law on combating irregular immigration; **Contrario** = voting No meant refusing to adopt non-binding motion 9/2329-A/56 on the March 2025 decree-law on combating irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_481_050` ODG 9/2329-A/50 - Votazione Ordine del giorno 9/2329-A/50

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting non-binding motion 9/2329-A/50 on the March 2025 decree-law on combating irregular immigration; **Contrario** = voting No meant refusing to adopt non-binding motion 9/2329-A/50 on the March 2025 decree-law on combating irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_481_028` ODG 9/2329-A/28 - Votazione Ordine del giorno 9/2329-A/28

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting non-binding motion 9/2329-A/28 on the March 2025 decree-law on combating irregular immigration; **Contrario** = voting No meant refusing to adopt non-binding motion 9/2329-A/28 on the March 2025 decree-law on combating irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_481_026` ODG 9/2329-A/26 - Votazione Ordine del giorno 9/2329-A/26

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting non-binding motion 9/2329-A/26 on the March 2025 decree-law on combating irregular immigration; **Contrario** = voting No meant refusing to adopt non-binding motion 9/2329-A/26 on the March 2025 decree-law on combating irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_481_020` ODG 9/2329-A/20 - Votazione Ordine del giorno 9/2329-A/20

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting non-binding motion 9/2329-A/20 on the March 2025 decree-law on combating irregular immigration; **Contrario** = voting No meant refusing to adopt non-binding motion 9/2329-A/20 on the March 2025 decree-law on combating irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_481_014` ODG 9/2329-A/14 - Votazione Ordine del giorno 9/2329-A/14

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting non-binding motion 9/2329-A/14 on the March 2025 decree-law on combating irregular immigration; **Contrario** = voting No meant refusing to adopt non-binding motion 9/2329-A/14 on the March 2025 decree-law on combating irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_481_003` ODG 9/2329-A/3 - Votazione Ordine del giorno 9/2329-A/3

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes meant adopting non-binding motion 9/2329-A/3 on the March 2025 decree-law on combating irregular immigration; **Contrario** = voting No meant refusing to adopt non-binding motion 9/2329-A/3 on the March 2025 decree-law on combating irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_475_012` Mozione n. 1-00403 (Nuova formulazione) BONAFE' SIMONA (PD-IDP) ed altri - Votazione Mozione 1_00403

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_460_003` Emendamento 2.1 ZARATTI FILIBERTO (AVS) - Votazione Emendamento 2.1 DDL n. 2139

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 2.1 to the text “Misure in materia di ordinamento, organizzazione e funzionamento delle Forze di polizia…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_452_003` Mozione n. 1-00407, ad eccezione del capoverso quattordicesimo della parte dispositiva, D'ORSO VALENTINA (M5S) ed altri - Votazione Mozione 1_00407

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_450_078` Ordine del giorno n. 9/2084/20 DI BIASE MICHELA (PD-IDP) - Votazione Ordine del giorno 9/2084/20 PDL n. 2084

- Favorevole +1 / Contrario -1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes was a vote to adopt order of the day 9/2084/20 by Michela Di Biase, a non-binding motion on the bill changing how long wiretaps may last; **Contrario** = a No was a vote against adopting order of the day 9/2084/20 by Michela Di Biase, a non-binding motion on the bill changing how long wiretaps may last. _(read by the free session judge)_

### [x] `camera-vs19_450_047` Risoluzione n. 6-00165 BOSCHI MARIA ELENA (IVICRE) ed altri - Votazione Risoluzione 6_00165

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_450_046` Risoluzione n. 6-00164 MANTOVANI LUCREZIA MARIA BENEDETTA (FDI), CANDIANI STEFANO (LEGA), ROSSELLO CRISTINA (FI-PPE), PISANO CALOGERO (NM-M-C) e GIGLIO VIGNA AL

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_450_044` Risoluzione n. 6-00162 BRAGA CHIARA (PD-IDP) ed altri - Votazione Risoluzione 6_00162

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_450_001` Risoluzione n. 6-00160, ad eccezione dei capoversi secondo, terzo, quarto, quinto, sesto, settimo, ottavo, nono, decimo, undicesimo, tredicesimo, quattordicesim

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_431_062` Ordine del giorno n. 9/2245/108 DI SANZO CHRISTIAN DIEGO (PD-IDP) - Votazione Ordine del giorno 9/2245/108 DDL n. 2245

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was for a non-binding order of the day on the decree-law on urgent measures for statutory deadlines; **Contrario** = a No vote was against that non-binding order of the day, so it was not adopted. _(read by the free session judge)_

### [x] `camera-vs19_431_054` Ordine del giorno n. 9/2245/93 ONORI FEDERICA (APERRE) - Votazione Ordine del giorno 9/2245/93 DDL n. 2245

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was for a non-binding order of the day on the decree-law on urgent measures for statutory deadlines; **Contrario** = a No vote was against that non-binding order of the day, so it was not adopted. _(read by the free session judge)_

### [x] `camera-vs19_431_037` Ordine del giorno n. 9/2245/66 CASO ANTONIO (M5S) - Votazione Ordine del giorno 9/2245/66 DDL n. 2245

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 27 dicembre 2024, n. 202…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_431_026` Ordine del giorno n. 9/2245/54 ALIFANO ENRICA (M5S) - Votazione Ordine del giorno 9/2245/54 DDL n. 2245

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was for a non-binding order of the day on the decree-law on urgent measures for statutory deadlines; **Contrario** = a No vote was against that non-binding order of the day, so it was not adopted. _(read by the free session judge)_

### [x] `camera-vs19_431_015` Ordine del giorno n. 9/2245/40 BAKKALI OUIDAD (PD-IDP) - Votazione Ordine del giorno 9/2245/40 DDL n. 2245

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote was for a non-binding order of the day on the decree-law on urgent measures for statutory deadlines; **Contrario** = a No vote was against that non-binding order of the day, so it was not adopted. _(read by the free session judge)_

### [x] `camera-vs19_429_024` Ordine del giorno n. 9/2184/42 CANTONE LUCIANO (M5S) - Votazione Ordine del giorno 9/2184/42 DDL n. 2184

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 31 dicembre 2024, n. 208…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_429_023` Ordine del giorno n. 9/2184/41 CAROTENUTO DARIO (M5S) - Votazione Ordine del giorno 9/2184/41 DDL n. 2184

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 31 dicembre 2024, n. 208…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_429_020` Ordine del giorno n. 9/2184/37 D'ORSO VALENTINA (M5S) - Votazione Ordine del giorno 9/2184/37 DDL n. 2184

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 31 dicembre 2024, n. 208…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_429_019` Ordine del giorno n. 9/2184/36 BARZOTTI VALENTINA (M5S) - Votazione Ordine del giorno 9/2184/36 DDL n. 2184

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 31 dicembre 2024, n. 208…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_429_018` Ordine del giorno n. 9/2184/35 PELLEGRINI MARCO (M5S) - Votazione Ordine del giorno 9/2184/35 DDL n. 2184

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 31 dicembre 2024, n. 208…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_429_017` Ordine del giorno n. 9/2184/34 BALDINO VITTORIA (M5S) - Votazione Ordine del giorno 9/2184/34 DDL n. 2184

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 31 dicembre 2024, n. 208…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_429_015` Ordine del giorno n. 9/2184/29 SILVESTRI FRANCESCO (M5S) - Votazione Ordine del giorno 9/2184/29 DDL n. 2184

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 31 dicembre 2024, n. 208…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_426_034` Mozione n. 1-00391, ad eccezione dei capoversi terzo, sesto e decimo della parte dispositiva, BENZONI FABRIZIO (APERRE) ed altri - Votazione Mozione 1_00391

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_423_017` Ordine del giorno n. 9/2183/137 BONETTI ELENA (APERRE) - Votazione Ordine del giorno 9/2183/137 DDL n. 2183

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 27 dicembre 2024, n. 201…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_422_047` Ordine del giorno n. 9/2183/111 FERRARA ANTONIO (M5S) - Votazione Ordine del giorno 9/2183/111 DDL n. 2183

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 27 dicembre 2024, n. 201…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_422_013` Ordine del giorno n. 9/2183/76 CARAMIELLO ALESSANDRO (M5S) - Votazione Ordine del giorno 9/2183/76 DDL n. 2183

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 27 dicembre 2024, n. 201…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_414_029` Risoluzione n. 6-00158, limitatamente al capoverso trentesimo della parte dispositiva, D'ORSO VALENTINA (M5S) ed altri - Votazione Risoluzione 6_00158

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_414_028` Risoluzione n. 6-00158, limitatamente al capoverso ventisettesimo della parte dispositiva, D'ORSO VALENTINA (M5S) ed altri - Votazione Risoluzione 6_00158

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_414_025` Risoluzione n. 6-00158, limitatamente ai capoversi dodicesimo, tredicesimo, quattordicesimo, quindicesimo, diciannovesimo, ventunesimo, ventiquattresimo, ventic

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_413_030` Emendamento 7.6 ASCARI STEFANIA (M5S) - Votazione Emendamento 7.6 DDL n. 2196

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 7.6 to the text “Conversione in legge, con modificazioni, del decreto-legge 29 novembre 2024, n. 178…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_402_172` Ordine del giorno n. 9/2112-bis/203 FERRARI SARA (PD-IDP) - Votazione Ordine del giorno 9/2112-bis/203 DDL n. 2112-bis

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Ordine del giorno n. 9/2112-bis/203 FERRARI SARA (PD-IDP) - Votazione Ordine del giorno…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_402_170` Ordine del giorno n. 9/2112-bis/219 PRESTIPINO PATRIZIA (PD-IDP) - Votazione Ordine del giorno 9/2112-bis/219 DDL n. 2112-bis

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Ordine del giorno n. 9/2112-bis/219 PRESTIPINO PATRIZIA (PD-IDP) - Votazione Ordine del…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_402_117` Ordine del giorno n. 9/2112-bis/107 CAROTENUTO DARIO (M5S) - Votazione Ordine del giorno 9/2112-bis/107 DDL n. 2112-bis

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Ordine del giorno n. 9/2112-bis/107 CAROTENUTO DARIO (M5S) - Votazione Ordine del giorno…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_402_109` Ordine del giorno n. 9/2112-bis/97 QUARTINI ANDREA (M5S) - Votazione Ordine del giorno 9/2112-bis/97 DDL n. 2112-bis

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Ordine del giorno n. 9/2112-bis/97 QUARTINI ANDREA (M5S) - Votazione Ordine del giorno…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_402_096` Ordine del giorno n. 9/2112-bis/84 ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/2112-bis/84 DDL n. 2112-bis

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Ordine del giorno n. 9/2112-bis/84 ASCARI STEFANIA (M5S) - Votazione Ordine del giorno…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_402_077` Ordine del giorno n. 9/2112-bis/65 COLUCCI ALFONSO (M5S) - Votazione Ordine del giorno 9/2112-bis/65 DDL n. 2112-bis

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Ordine del giorno n. 9/2112-bis/65 COLUCCI ALFONSO (M5S) - Votazione Ordine del giorno…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_399_030` Risoluzione n. 6-00145, limitatamente alle restanti parti della parte dispositiva, FARAONE DAVIDE (IVICRE) ed altri - Votazione Risoluzione 6_00145

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_399_028` Risoluzione n. 6-00145, limitatamente ai capoversi secondo, terzo, quarto, quinto, sesto, ottavo, decimo e dodicesimo della parte dispositiva, FARAONE DAVIDE (I

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_399_021` Risoluzione n. 6-00143, limitatamente alle restanti parti della parte dispositiva, SILVESTRI FRANCESCO (M5S) ed altri - Votazione Risoluzione 6_00143

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_399_018` Risoluzione n. 6-00143, limitatamente alla lettera d) del capoverso terzo della parte dispositiva, SILVESTRI FRANCESCO (M5S) ed altri - Votazione Risoluzione 6_

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_399_017` Risoluzione n. 6-00143, limitatamente alla lettera c) del capoverso terzo della parte dispositiva, SILVESTRI FRANCESCO (M5S) ed altri - Votazione Risoluzione 6_

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_399_016` Risoluzione n. 6-00143, limitatamente alla lettera b) del capoverso terzo della parte dispositiva, SILVESTRI FRANCESCO (M5S) ed altri - Votazione Risoluzione 6_

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_388_003` Mozione n. 1-00355, limitatamente al capoverso quarto della parte dispositiva, ASCARI STEFANIA (M5S) ed altri - Votazione Mozione 1_00355

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_388_002` Mozione n. 1-00355, ad eccezione della premessa e dei capoversi quarto, diciottesimo, ventesimo e ventiseiesimo della parte dispositiva, ASCARI STEFANIA (M5S) e

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_388_001` Conversione decreto lavoratori stranieri, caporalato, flussi migratori

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voted to convert into law the government decree on foreign workers, illegal labour gangmastering and migration flows; **Contrario** = voted against converting that decree on foreign workers and migration flows into law. _(read by the free session judge)_

### [x] `camera-vs19_387_092` Fiducia conversione decreto lavoratori stranieri, caporalato, flussi migratori

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to back the government in a confidence vote tied to turning its decree on foreign workers, migration flows and protection of exploited labourers into law; **Contrario** = to refuse the government confidence on its decree on foreign workers and migration flows, opposing the decree being converted into law this way. _(read by the free session judge)_

### [x] `camera-vs19_387_091` Ordine del giorno n. 9/2088-AR/98 MAGI RICCARDO (M-+EUR) - Votazione Ordine del giorno 9/2088-AR/98 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote would have adopted this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows; **Contrario** = a No vote opposed adopting this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_087` Ordine del giorno n. 9/2088-AR/90 FERRARA ANTONIO (M5S) - Votazione Ordine del giorno 9/2088-AR/90 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote would have adopted this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows; **Contrario** = a No vote opposed adopting this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_086` Ordine del giorno n. 9/2088-AR/89 RICCIARDI MARIANNA (M5S) - Votazione Ordine del giorno 9/2088-AR/89 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge del decreto-legge 11 ottobre 2024, n. 145, recante disposizioni…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_387_085` Ordine del giorno n. 9/2088-AR/88 GUBITOSA MICHELE (M5S) - Votazione Ordine del giorno 9/2088-AR/88 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote would have adopted this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows; **Contrario** = a No vote opposed adopting this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_082` Ordine del giorno n. 9/2088-AR/85 SPORTIELLO GILDA (M5S) - Votazione Ordine del giorno 9/2088-AR/85 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote would have adopted this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows; **Contrario** = a No vote opposed adopting this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_081` Ordine del giorno n. 9/2088-AR/84 FENU EMILIANO (M5S) - Votazione Ordine del giorno 9/2088-AR/84 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote would have adopted this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows; **Contrario** = a No vote opposed adopting this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_080` Ordine del giorno n. 9/2088-AR/83 SCUTELLA' ELISA (M5S) - Votazione Ordine del giorno 9/2088-AR/83 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote would have adopted this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows; **Contrario** = a No vote opposed adopting this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_079` Ordine del giorno n. 9/2088-AR/82 IARIA ANTONINO (M5S) - Votazione Ordine del giorno 9/2088-AR/82 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote would have adopted this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows; **Contrario** = a No vote opposed adopting this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_069` Ordine del giorno n. 9/2088-AR/72 QUARTINI ANDREA (M5S) - Votazione Ordine del giorno 9/2088-AR/72 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote would have adopted this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows; **Contrario** = a No vote opposed adopting this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_066` Ordine del giorno n. 9/2088-AR/69 TORTO DANIELA (M5S) - Votazione Ordine del giorno 9/2088-AR/69 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote would have adopted this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows; **Contrario** = a No vote opposed adopting this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_065` Ordine del giorno n. 9/2088-AR/68 FONTANA ILARIA (M5S) - Votazione Ordine del giorno 9/2088-AR/68 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote would have adopted this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows; **Contrario** = a No vote opposed adopting this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_063` Ordine del giorno n. 9/2088-AR/66 PAVANELLI EMMA (M5S) - Votazione Ordine del giorno 9/2088-AR/66 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote would have adopted this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows; **Contrario** = a No vote opposed adopting this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_062` Ordine del giorno n. 9/2088-AR/65 PELLEGRINI MARCO (M5S) - Votazione Ordine del giorno 9/2088-AR/65 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote would have adopted this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows; **Contrario** = a No vote opposed adopting this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_061` Ordine del giorno n. 9/2088-AR/64 SANTILLO AGOSTINO (M5S) - Votazione Ordine del giorno 9/2088-AR/64 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote would have adopted this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows; **Contrario** = a No vote opposed adopting this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_059` Ordine del giorno n. 9/2088-AR/62 CAPPELLETTI ENRICO (M5S) - Votazione Ordine del giorno 9/2088-AR/62 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote would have adopted this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows; **Contrario** = a No vote opposed adopting this non-binding motion on the bill converting decree-law 145/2024 on foreign workers, labour-exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_058` Ordine del giorno n. 9/2088-AR/61 COLUCCI ALFONSO (M5S) - Votazione Ordine del giorno 9/2088-AR/61 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows; **Contrario** = a No vote meant not adopting this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_054` Ordine del giorno n. 9/2088-AR/57 SILVESTRI FRANCESCO (M5S) - Votazione Ordine del giorno 9/2088-AR/57 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows; **Contrario** = a No vote meant not adopting this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_052` Ordine del giorno n. 9/2088-AR/55 CAROTENUTO DARIO (M5S) - Votazione Ordine del giorno 9/2088-AR/55 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows; **Contrario** = a No vote meant not adopting this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_048` Ordine del giorno n. 9/2088-AR/51 DELL'OLIO GIANMAURO (M5S) - Votazione Ordine del giorno 9/2088-AR/51 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows; **Contrario** = a No vote meant not adopting this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_041` Ordine del giorno n. 9/2088-AR/44 SIMIANI MARCO (PD-IDP) - Votazione Ordine del giorno 9/2088-AR/44 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows; **Contrario** = a No vote meant not adopting this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_040` Ordine del giorno n. 9/2088-AR/43 DE LUCA PIERO (PD-IDP) - Votazione Ordine del giorno 9/2088-AR/43 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows; **Contrario** = a No vote meant not adopting this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_038` Ordine del giorno n. 9/2088-AR/41, come riformulato, BAKKALI OUIDAD (PD-IDP) - Votazione Ordine del giorno 9/2088-AR/41, DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed this reworded non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows; **Contrario** = a No vote meant opposing this reworded non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_030` Ordine del giorno n. 9/2088-AR/33 GIANASSI FEDERICO (PD-IDP) - Votazione Ordine del giorno 9/2088-AR/33 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows; **Contrario** = a No vote meant not adopting this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_024` Ordine del giorno n. 9/2088-AR/27 RICCIARDI TONI (PD-IDP) - Votazione Ordine del giorno 9/2088-AR/27 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows; **Contrario** = a No vote meant not adopting this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_010` Ordine del giorno n. 9/2088-AR/11 ONORI FEDERICA (APERRE) - Votazione Ordine del giorno 9/2088-AR/11 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows; **Contrario** = a No vote meant not adopting this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_004` Ordine del giorno n. 9/2088-AR/5 BONELLI ANGELO (AVS) - Votazione Ordine del giorno 9/2088-AR/5 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows; **Contrario** = a No vote meant not adopting this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_387_003` Ordine del giorno n. 9/2088-AR/4 BORRELLI FRANCESCO EMILIO (AVS) - Votazione Ordine del giorno 9/2088-AR/4 DDL n. 2088

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows; **Contrario** = a No vote meant not adopting this non-binding order of the day on the decree-law on foreign workers, labour exploitation victims and migration flows. _(read by the free session judge)_

### [x] `camera-vs19_383_001` MOZ 1-250 UNF RIF - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_367_013` MOZ 1-326 NF CPV 13 DISP - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_367_004` MOZ 1-326 NF CPV 4 DISP - Votazione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `senato-19-232-9` Em. 1.13, Bilotti e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.13, a change to the bill that makes surrogacy carried out abroad a criminal offence; **Contrario** = against adopting amendment 1.13, leaving the bill's text as it stood. _(read by the free session judge)_

### [x] `senato-19-232-8` Em. 1.12, Maiorino e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.12, a change to the bill that makes surrogacy carried out abroad a criminal offence; **Contrario** = against adopting amendment 1.12, leaving the bill's text as it stood. _(read by the free session judge)_

### [x] `senato-19-232-7` Em. 1.11, Castellone e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.11, a change to the bill that makes surrogacy carried out abroad a criminal offence; **Contrario** = against adopting amendment 1.11, leaving the bill's text as it stood. _(read by the free session judge)_

### [x] `senato-19-232-6` Em. 1.10, Bilotti e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.10, a change to the bill that makes surrogacy carried out abroad a criminal offence; **Contrario** = against adopting amendment 1.10, leaving the bill's text as it stood. _(read by the free session judge)_

### [x] `senato-19-232-5` Em. 1.9, Castellone e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.9, a change to the bill that makes surrogacy carried out abroad a criminal offence; **Contrario** = against adopting amendment 1.9, leaving the bill's text as it stood. _(read by the free session judge)_

### [x] `senato-19-232-4` Em. 1.8, Castellone e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.8, a change to the bill that makes surrogacy carried out abroad a criminal offence; **Contrario** = against adopting amendment 1.8, leaving the bill's text as it stood. _(read by the free session judge)_

### [x] `senato-19-232-3` Em. 1.7, Lopreiato e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.7, a change to the bill that makes surrogacy carried out abroad a criminal offence; **Contrario** = against adopting amendment 1.7, leaving the bill's text as it stood. _(read by the free session judge)_

### [x] `senato-19-232-24` Votazione finale

- Favorevole +2 / Contrario -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to pass, as a whole, the bill that makes surrogacy carried out abroad a criminal offence; **Contrario** = against passing that bill. _(read by the free session judge)_

### [x] `senato-19-232-23` Em. 1.0.1, Scalfarotto

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.0.1, an addition to the bill that makes surrogacy carried out abroad a criminal offence; **Contrario** = against adopting amendment 1.0.1, leaving the bill's text as it stood. _(read by the free session judge)_

### [x] `senato-19-232-22` Articolo 1

- Favorevole +2 / Contrario -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to approve article 1 of the bill that makes surrogacy carried out abroad a criminal offence; **Contrario** = against approving article 1 of that bill. _(read by the free session judge)_

### [x] `senato-19-232-21` ODG G1.109, Maiorino e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt order of the day G1.109, a non-binding motion attached to the bill making surrogacy carried out abroad a criminal offence; **Contrario** = against adopting order of the day G1.109. _(read by the free session judge)_

### [x] `senato-19-232-20` ODG G1.108, Castellone e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt order of the day G1.108, a non-binding motion attached to the bill making surrogacy carried out abroad a criminal offence; **Contrario** = against adopting order of the day G1.108. _(read by the free session judge)_

### [x] `senato-19-232-2` Emm. 1.1, 1.2, 1.3, 1.4 e 1.100

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the group of amendments 1.1 to 1.4 and 1.100 to the bill that makes surrogacy carried out abroad a criminal offence; **Contrario** = against adopting those amendments, leaving the bill's text as it stood. _(read by the free session judge)_

### [x] `senato-19-232-19` ODG G1.107, Castellone e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt order of the day G1.107, a non-binding motion attached to the bill making surrogacy carried out abroad a criminal offence; **Contrario** = against adopting order of the day G1.107. _(read by the free session judge)_

### [x] `senato-19-232-18` ODG G1.106, Castellone e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt order of the day G1.106, a non-binding motion attached to the bill making surrogacy carried out abroad a criminal offence; **Contrario** = against adopting order of the day G1.106. _(read by the free session judge)_

### [x] `senato-19-232-17` ODG G1.105, Maiorino e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt order of the day G1.105, a non-binding motion attached to the bill making surrogacy carried out abroad a criminal offence; **Contrario** = against adopting order of the day G1.105. _(read by the free session judge)_

### [x] `senato-19-232-16` ODG G1.104, Scalfarotto

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt order of the day G1.104, a non-binding motion attached to the bill making surrogacy carried out abroad a criminal offence; **Contrario** = against adopting order of the day G1.104. _(read by the free session judge)_

### [x] `senato-19-232-15` ODG G1.102, Maiorino e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt order of the day G1.102, a non-binding motion attached to the bill making surrogacy carried out abroad a criminal offence; **Contrario** = against adopting order of the day G1.102. _(read by the free session judge)_

### [x] `senato-19-232-14` ODG G1.101, Maiorino e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt order of the day G1.101, a non-binding motion attached to the bill making surrogacy carried out abroad a criminal offence; **Contrario** = against adopting order of the day G1.101. _(read by the free session judge)_

### [x] `senato-19-232-13` ODG G1.100, Castellone e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt order of the day G1.100, a non-binding motion attached to the bill making surrogacy carried out abroad a criminal offence; **Contrario** = against adopting order of the day G1.100. _(read by the free session judge)_

### [x] `senato-19-232-12` Em. 1.17, Bilotti e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.17, a change to the bill that makes surrogacy carried out abroad a criminal offence; **Contrario** = against adopting amendment 1.17, leaving the bill's text as it stood. _(read by the free session judge)_

### [x] `senato-19-232-11` Em. 1.16, Castellone e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.16, a change to the bill that makes surrogacy carried out abroad a criminal offence; **Contrario** = against adopting amendment 1.16, leaving the bill's text as it stood. _(read by the free session judge)_

### [x] `senato-19-232-10` Em. 1.15, Lopreiato e altri

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = adopted amendment 1.15, an opposition amendment changing the bill that makes surrogacy carried out abroad a crime; **Contrario** = rejected that amendment, leaving the surrogacy-abroad bill as drafted. _(read by the free session judge)_

### [x] `senato-19-232-1` Votazione questione pregiudiziale

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = threw out the bill making surrogacy carried out abroad a crime outright on a preliminary objection, before debating its articles; **Contrario** = refused to throw the bill out, so it went on to be debated article by article. _(read by the free session judge)_

### [x] `camera-vs19_365_019` RIS 6-135 - CPV 1,5,8,9 DISP - Votazione Risoluzione 6_00135

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_032` Mozione n. 1-00321 SASSO ROSSANO (LEGA), AMORESE ALESSANDRO (FDI), TASSINARI ROSARIA (FI-PPE), PISANO CALOGERO (NM-M) ed altri

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_028` Mozione n. 1-00324, limitatamente al capoverso primo, lettera h), della parte dispositiva RICHETTI MATTEO (APERRE) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_027` Mozione n. 1-00324, limitatamente al capoverso primo, lettera g), della parte dispositiva RICHETTI MATTEO (APERRE) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_026` Mozione n. 1-00324, limitatamente al capoverso primo, lettera f), della parte dispositiva RICHETTI MATTEO (APERRE) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_025` Mozione n. 1-00324, limitatamente al capoverso primo, lettera e), della parte dispositiva RICHETTI MATTEO (APERRE) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_024` Mozione n. 1-00324, limitatamente al capoverso primo, lettera d), della parte dispositiva RICHETTI MATTEO (APERRE) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_023` Mozione n. 1-00324, limitatamente al capoverso primo, lettera c), della parte dispositiva RICHETTI MATTEO (APERRE) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_022` Mozione n. 1-00324, limitatamente al capoverso primo, lettera b), della parte dispositiva RICHETTI MATTEO (APERRE) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_021` Mozione n. 1-00324, limitatamente al capoverso primo, lettera a), della parte dispositiva RICHETTI MATTEO (APERRE) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_020` Mozione n. 1-00323, limitatamente al capoverso primo, lettera f), della parte dispositiva FARAONE DAVIDE (IVICRE) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_019` Mozione n. 1-00323, limitatamente al capoverso primo, lettera e), della parte dispositiva FARAONE DAVIDE (IVICRE) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_018` Mozione n. 1-00323, limitatamente al capoverso primo, lettera d), della parte dispositiva FARAONE DAVIDE (IVICRE) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_017` Mozione n. 1-00323, limitatamente al capoverso primo, lettera c), della parte dispositiva FARAONE DAVIDE (IVICRE) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_016` Mozione n. 1-00323, limitatamente al capoverso primo, lettera b), della parte dispositiva FARAONE DAVIDE (IVICRE) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_015` Mozione n. 1-00323, limitatamente al capoverso primo, lettera a), della parte dispositiva FARAONE DAVIDE (IVICRE) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_014` Mozione n. 1-00320 BALDINO VITTORIA (M5S) ed altri

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_013` Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera n), della parte dispositiva BAKKALI OUIDAD (PD-IDP), ZANELLA LUANA (AVS), MAG

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_012` Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera m), della parte dispositiva BAKKALI OUIDAD (PD-IDP), ZANELLA LUANA (AVS), MAG

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_011` Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera l), della parte dispositiva BAKKALI OUIDAD (PD-IDP), ZANELLA LUANA (AVS), MAG

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_010` Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera i), della parte dispositiva BAKKALI OUIDAD (PD-IDP), ZANELLA LUANA (AVS), MAG

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_009` Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera h), della parte dispositiva BAKKALI OUIDAD (PD-IDP), ZANELLA LUANA (AVS), MAG

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_008` Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera g), della parte dispositiva BAKKALI OUIDAD (PD-IDP), ZANELLA LUANA (AVS), MAG

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_007` Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera f), della parte dispositiva BAKKALI OUIDAD (PD-IDP), ZANELLA LUANA (AVS), MAG

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_006` Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera e), della parte dispositiva BAKKALI OUIDAD (PD-IDP), ZANELLA LUANA (AVS), MAG

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_005` Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera d), della parte dispositiva BAKKALI OUIDAD (PD-IDP), ZANELLA LUANA (AVS), MAG

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_004` Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera c), della parte dispositiva BAKKALI OUIDAD (PD-IDP), ZANELLA LUANA (AVS), MAG

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_003` Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera b), della parte dispositiva BAKKALI OUIDAD (PD-IDP), ZANELLA LUANA (AVS), MAG

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_354_002` Mozione n. 1-00314 (Nuova formulazione), limitatamente al primo capoverso, lettera a), della parte dispositiva BAKKALI OUIDAD (PD-IDP), ZANELLA LUANA (AVS), MAG

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_349_111` Ordine del giorno n. 9/1660/79 MORFINO DANIELA (M5S)

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Disposizioni in materia di sicurezza pubblica, di tutela del personale in servizio…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_349_110` Ordine del giorno n. 9/1660/77 PASTORELLA GIULIA (APERRE)

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed non-binding order of the day 9/1660/77 by Pastorella on the public security bill; **Contrario** = a No vote rejected non-binding order of the day 9/1660/77 by Pastorella on the public security bill. _(read by the free session judge)_

### [x] `camera-vs19_349_098` Ordine del giorno n. 9/1660/65 FARAONE DAVIDE (IVICRE) - Votazione Ordine del giorno 9/1660/65 DDL n. 1660

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed non-binding order of the day 9/1660/65 by Faraone on the public security bill; **Contrario** = a No vote rejected non-binding order of the day 9/1660/65 by Faraone on the public security bill. _(read by the free session judge)_

### [x] `camera-vs19_349_094` Ordine del giorno n. 9/1660/61 ZANELLA LUANA (AVS) - Votazione Ordine del giorno 9/1660/61 DDL n. 1660

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed non-binding order of the day 9/1660/61 by Zanella on the public security bill; **Contrario** = a No vote rejected non-binding order of the day 9/1660/61 by Zanella on the public security bill. _(read by the free session judge)_

### [x] `camera-vs19_349_090` Ordine del giorno n. 9/1660/57 MARI FRANCESCO (AVS) - Votazione Ordine del giorno 9/1660/57 DDL n. 1660

- Favorevole +1 / Contrario -1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed non-binding order of the day 9/1660/57 by Mari on the public security bill; **Contrario** = a No vote rejected non-binding order of the day 9/1660/57 by Mari on the public security bill. _(read by the free session judge)_

### [x] `camera-vs19_349_053` Ordine del giorno n. 9/1660/19 BALDINO VITTORIA (M5S) - Votazione Ordine del giorno 9/1660/19 DDL n. 1660

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed non-binding order of the day 9/1660/19 by Baldino on the public security bill; **Contrario** = a No vote rejected non-binding order of the day 9/1660/19 by Baldino on the public security bill. _(read by the free session judge)_

### [x] `camera-vs19_349_047` Ordine del giorno n. 9/1660/13 RICHETTI MATTEO (APERRE) - Votazione Ordine del giorno 9/1660/13 DDL n. 1660

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed non-binding order of the day 9/1660/13 by Richetti on the public security bill; **Contrario** = a No vote rejected non-binding order of the day 9/1660/13 by Richetti on the public security bill. _(read by the free session judge)_

### [x] `camera-vs19_349_005` Emendamento 34.4 CAFIERO DE RAHO FEDERICO (M5S) - Votazione Emendamento 34.4 DDL n. 1660

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed amendment 34.4 by Cafiero De Raho to the public security bill on policing, prison rules and usury victims; **Contrario** = a No vote rejected amendment 34.4 by Cafiero De Raho, leaving the public security bill on policing, prison rules and usury victims unchanged. _(read by the free session judge)_

### [x] `camera-vs19_344_039` Emendamento 9.1004 ZARATTI FILIBERTO (AVS) - Votazione Emendamento 9.1004 DDL n. 1660

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes voted to adopt amendment 9.1004 to article 9 of the public security bill; **Contrario** = no voted against amendment 9.1004, leaving article 9 of the public security bill as it stood. _(read by the free session judge)_

### [x] `camera-vs19_344_038` Emendamento 9.1012 BAKKALI OUIDAD (PD-IDP) - Votazione Emendamento 9.1012 DDL n. 1660

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes voted to adopt amendment 9.1012 to article 9 of the public security bill; **Contrario** = no voted against amendment 9.1012, leaving article 9 of the public security bill as it stood. _(read by the free session judge)_

### [x] `camera-vs19_344_037` Emendamento 9.1010 RICHETTI MATTEO (APERRE) - Votazione Emendamento 9.1010 DDL n. 1660

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes voted to adopt amendment 9.1010 to article 9 of the public security bill; **Contrario** = no voted against amendment 9.1010, leaving article 9 of the public security bill as it stood. _(read by the free session judge)_

### [x] `camera-vs19_344_036` Emendamento 9.1005 ZANELLA LUANA (AVS) - Votazione Emendamento 9.1005 DDL n. 1660

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes voted to adopt amendment 9.1005 to article 9 of the public security bill; **Contrario** = no voted against amendment 9.1005, leaving article 9 of the public security bill as it stood. _(read by the free session judge)_

### [x] `camera-vs19_344_035` Emendamento 9.1013 BAKKALI OUIDAD (PD-IDP) - Votazione Emendamento 9.1013 DDL n. 1660

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed amendment 9.1013 by Bakkali to the public security bill on policing, prison rules and usury victims; **Contrario** = a No vote rejected amendment 9.1013 by Bakkali, leaving the public security bill on policing, prison rules and usury victims unchanged. _(read by the free session judge)_

### [x] `camera-vs19_337_074` Ordine del giorno n. 9/1691/39 ASCARI STEFANIA (M5S)

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes voted to adopt non-binding motion 9/1691/39 on the bill establishing technical and vocational training pathways; **Contrario** = no voted against adopting non-binding motion 9/1691/39 on that training bill. _(read by the free session judge)_

### [x] `camera-vs19_336_113` Ordine del giorno n. 9/1930/13 FONTANA ILARIA (M5S) - Votazione Ordine del giorno 9/1930/13 DDL n. 1930

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes voted to adopt non-binding motion 9/1930/13 on the decree-law on critical raw materials of strategic interest; **Contrario** = no voted against adopting non-binding motion 9/1930/13 on that decree-law. _(read by the free session judge)_

### [x] `camera-vs19_332_015` Ordine del giorno n. 9/1952/7 CAROTENUTO DARIO (M5S)

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Disposizioni per l'assestamento del bilancio dello Stato per l'anno finanziario 2024”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_331_124` Ordine del giorno n. 9/1975/86, limitatamente al capoverso secondo dell'impegno, QUARTAPELLE PROCOPIO LIA (PD-IDP)

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes voted to adopt the second paragraph of the commitments in non-binding motion 9/1975/86 on the healthcare waiting lists decree-law; **Contrario** = no voted against that second paragraph of motion 9/1975/86, leaving the commitments in it unadopted. _(read by the free session judge)_

### [x] `camera-vs19_331_123` Ordine del giorno n. 9/1975/86, limitatamente al capoverso primo dell'impegno, QUARTAPELLE PROCOPIO LIA (PD-IDP)

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes voted to adopt the first paragraph of the commitments in non-binding motion 9/1975/86 on the healthcare waiting lists decree-law; **Contrario** = no voted against that first paragraph of motion 9/1975/86, leaving the commitments in it unadopted. _(read by the free session judge)_

### [x] `camera-vs19_331_097` Ordine del giorno n. 9/1975/53 SPORTIELLO GILDA (M5S)

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes voted to adopt non-binding motion 9/1975/53 on the decree-law cutting healthcare waiting lists; **Contrario** = no voted against adopting non-binding motion 9/1975/53 on that decree-law. _(read by the free session judge)_

### [x] `camera-vs19_328_051` Ordine del giorno n. 9/1896/68 D'ORSO VALENTINA (M5S) - Votazione Ordine del giorno 9/1896/68 DDL n. 1896

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes voted to adopt non-binding motion 9/1896/68 on the decree-law simplifying building and planning rules; **Contrario** = no voted against adopting non-binding motion 9/1896/68 on that decree-law. _(read by the free session judge)_

### [x] `camera-vs19_328_019` Ordine del giorno n. 9/1896/36 FURFARO MARCO (PD-IDP) - Votazione Ordine del giorno 9/1896/36 DDL n. 1896

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes voted to adopt non-binding motion 9/1896/36 on the decree-law simplifying building and planning rules; **Contrario** = no voted against adopting non-binding motion 9/1896/36 on that decree-law. _(read by the free session judge)_

### [x] `camera-vs19_326_061` Ordine del giorno n. 9/1902/80 BERRUTO MAURO (PD-IDP) - Votazione Ordine del giorno 9/1902/80 DDL n. 1902

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes voted to adopt non-binding motion 9/1902/80 on the decree-law covering sport, school support for disabled pupils and universities; **Contrario** = no voted against adopting non-binding motion 9/1902/80 on that decree-law. _(read by the free session judge)_

### [x] `camera-vs19_326_013` Ordine del giorno n. 9/1902/19 ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/1902/19 DDL n. 1902

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes voted to adopt non-binding motion 9/1902/19 on the decree-law covering sport, school support for disabled pupils and universities; **Contrario** = no voted against adopting non-binding motion 9/1902/19 on that decree-law. _(read by the free session judge)_

### [x] `camera-vs19_321_071` Ordine del giorno n. 9/1718/6 CASO ANTONIO (M5S) - Votazione Ordine del giorno 9/1718/6 DDL n. 1718

- Favorevole +1 / Contrario -1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed a non-binding order of the day on the bill amending the criminal code, criminal procedure code, judicial system and military code; **Contrario** = a No vote opposed that non-binding order of the day on the bill amending the criminal code, criminal procedure code, judicial system and military code. _(read by the free session judge)_

### [x] `camera-vs19_321_030` Emendamento 2.42 D'ORSO VALENTINA (M5S) - Votazione Emendamento 2.42 DDL n. 1718

- Favorevole +1 / Contrario -1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes voted to adopt amendment 2.42 to the bill amending the criminal code, criminal procedure code, judicial system and military order code; **Contrario** = no voted against amendment 2.42, leaving the bill's text unchanged. _(read by the free session judge)_

### [x] `camera-vs19_317_016` Ordine del giorno n. 9/1933/16 GIANASSI FEDERICO (PD-IDP) - Votazione Ordine del giorno 9/1933/16 DDL n. 1933

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote backed a non-binding order of the day on the decree-law converting into law the 7 May 2024 decree on urgent cohesion policy measures; **Contrario** = a No vote opposed that non-binding order of the day on the decree-law converting into law the 7 May 2024 decree on urgent cohesion policy measures. _(read by the free session judge)_

### [x] `camera-vs19_314_075` Ordine del giorno n. 9/1737/2 AURIEMMA CARMELA (M5S) - Votazione Ordine del giorno 9/1737/2 PDL n. 1737

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Istituzione della Giornata nazionale delle periferie urbane”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_314_040` Risoluzione n. 6-00124, ad eccezione dei capoversi secondo, sesto ed ottavo della parte dispositiva, ZANELLA LUANA (AVS) ed altri - Votazione Risoluzione 6_0012

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting to adopt Resolution 6-00124, proposed by Luana Zanella and others, leaving out its second, sixth and eighth operative paragraphs; **Contrario** = voting against adopting Resolution 6-00124, proposed by Luana Zanella and others, leaving out its second, sixth and eighth operative paragraphs. _(read by the free session judge)_

### [x] `camera-vs19_314_006` Risoluzione n. 6-00121, sul capoverso quinto della parte dispositiva, FARAONE DAVIDE (IVICRE) ed altri - Votazione Risoluzione 6_00121

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting to keep the fifth operative paragraph of Resolution 6-00121, proposed by Davide Faraone and others, in the text; **Contrario** = voting against keeping the fifth operative paragraph of Resolution 6-00121, proposed by Davide Faraone and others, in the text. _(read by the free session judge)_

### [x] `camera-vs19_314_001` Risoluzione n. 6-00120 FOTI TOMMASO (FDI), MOLINARI RICCARDO (LEGA), BARELLI PAOLO (FI-PPE) e LUPI MAURIZIO (NM-M) - Votazione Risoluzione 6_00120

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_288_016` Ordine del giorno n. 9/1018/7 CIANI PAOLO (PD-IDP) - Votazione Ordine del giorno 9/1018/7 PDL n. 1018

- Favorevole +2 / Contrario -2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported a non-binding motion on the bill amending article 71 of the Third Sector Code on zoning rules for social promotion associations' premises; **Contrario** = voting No rejected that non-binding motion on zoning rules for association premises under the Third Sector Code. _(read by the free session judge)_

### [x] `camera-vs19_282_028` Ordine del giorno n. 9/1752/102 FERRARI SARA (PD-IDP) - Votazione Ordine del giorno 9/1752/102 DDL n. 1752

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported a non-binding order of the day on the bill converting decree-law 19 of 2024 on further urgent measures for Italy's recovery plan (PNRR); **Contrario** = voting No opposed that non-binding order of the day on the decree-law converting urgent measures for the recovery plan (PNRR). _(read by the free session judge)_

### [x] `camera-vs19_281_043` Ordine del giorno n. 9/1752/66 CARMINA IDA (M5S) - Votazione Ordine del giorno 9/1752/66 DDL n. 1752

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported a non-binding order of the day on the bill converting decree-law 19 of 2024 on further urgent measures for Italy's recovery plan (PNRR); **Contrario** = voting No opposed that non-binding order of the day on the decree-law converting urgent measures for the recovery plan (PNRR). _(read by the free session judge)_

### [x] `camera-vs19_273_007` Emendamento 2.9 ZANELLA LUANA (AVS) - Votazione Emendamento 2.9 DDL n. 1532

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 2.9 to the text “Emendamento 2.9 ZANELLA LUANA (AVS) - Votazione Emendamento 2.9 DDL n. 1532”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_266_013` Risoluzione n. 6-00105, limitatamente ai capoversi settimo e undicesimo della parte dispositiva, RICHETTI MATTEO (APERRE) ed altri - Votazione Risoluzione 6_001

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting to adopt the seventh and eleventh operative paragraphs of Resolution 6-00105, proposed by Matteo Richetti and others; **Contrario** = voting against the seventh and eleventh operative paragraphs of Resolution 6-00105, proposed by Matteo Richetti and others. _(read by the free session judge)_

### [x] `camera-vs19_266_007` Risoluzione n. 6-00104, ad eccezione dei capoversi secondo, quarto, sesto, ottavo, dodicesimo, diciassettesimo, ventitreesimo, ventiquattresimo e venticinquesim

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting to adopt Resolution 6-00104, proposed by Chiara Braga and others, leaving out its nine listed operative paragraphs; **Contrario** = voting against the rest of Resolution 6-00104, proposed by Chiara Braga and others, leaving out its nine listed operative paragraphs. _(read by the free session judge)_

### [x] `camera-vs19_266_002` Risoluzione n. 6-00102, limitatamente ai capoversi diciottesimo e diciannovesimo della parte dispositiva, GIGLIO VIGNA ALESSANDRO (LEGA), MANTOVANI LUCREZIA MAR

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting to adopt the eighteenth and nineteenth operative paragraphs of Resolution 6-00102, proposed by Alessandro Giglio Vigna and others; **Contrario** = voting against the eighteenth and nineteenth operative paragraphs of Resolution 6-00102, proposed by Alessandro Giglio Vigna and others. _(read by the free session judge)_

### [x] `camera-vs19_251_128` Mozione n. 1-00246, sul capoverso quarto degli impegni FARAONE DAVIDE (IVICRE) ed altri - Votazione Mozione 1_00246

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting to keep the fourth paragraph of the commitments in Motion 1-00246, proposed by Davide Faraone and others; **Contrario** = voting against keeping the fourth paragraph of the commitments in Motion 1-00246, proposed by Davide Faraone and others. _(read by the free session judge)_

### [x] `camera-vs19_251_127` Mozione n. 1-00246, sul capoverso terzo degli impegni FARAONE DAVIDE (IVICRE) ed altri - Votazione Mozione 1_00246

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting to keep the third paragraph of the commitments in Motion 1-00246, proposed by Davide Faraone and others; **Contrario** = voting against keeping the third paragraph of the commitments in Motion 1-00246, proposed by Davide Faraone and others. _(read by the free session judge)_

### [x] `camera-vs19_251_037` Mozione n. 1-00244, sul capoverso sesto degli impegni ORRICO ANNA LAURA (M5S) ed altri - Votazione Mozione 1_00244

- Favorevole +1 / Contrario -1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting to keep the sixth paragraph of the commitments in Motion 1-00244, proposed by Anna Laura Orrico and others; **Contrario** = voting against keeping the sixth paragraph of the commitments in Motion 1-00244, proposed by Anna Laura Orrico and others. _(read by the free session judge)_

### [x] `camera-vs19_237_025` Risoluzione n. 6-00070, ad eccezione dell'impegno n. 20, BRUNO RAFFAELE (M5S) ed altri (DOC LXXXVI 1) - Votazione Risoluzione 6_00070

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting to adopt Resolution 6-00070, proposed by Raffaele Bruno and others, leaving out commitment 20; **Contrario** = voting against Resolution 6-00070, proposed by Raffaele Bruno and others, leaving out commitment 20. _(read by the free session judge)_

### [x] `camera-vs19_237_020` Risoluzione n. 6-00071, limitatamente alla parte dispositiva, ad eccezione degli impegni nn. 14, 20 e 27, GIORDANO ANTONIO (FDI), CANDIANI STEFANO (LEGA), ROSSE

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting to adopt the operative part of Resolution 6-00071, proposed by Antonio Giordano and others, leaving out commitments 14, 20 and 27; **Contrario** = voting against the operative part of Resolution 6-00071, proposed by Antonio Giordano and others, leaving out commitments 14, 20 and 27. _(read by the free session judge)_

### [x] `camera-vs19_232_068` Ratifica accordo Italia-Albania in tema di immigrazione

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to ratify the Italy-Albania protocol on cooperation over migration, signed in Rome in November 2023, as a whole; **Contrario** = to refuse to ratify the Italy-Albania protocol on cooperation over migration. _(read by the free session judge)_

### [x] `camera-vs19_232_067` Ordine del giorno n. 9/1620/18 BORRELLI FRANCESCO EMILIO (AVS) - Votazione Ordine del giorno 9/1620/18 DDL n. 1620

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting for non-binding order of the day 9/1620/18, a motion attached to the bill ratifying the Italy-Albania migration protocol; **Contrario** = voting against non-binding order of the day 9/1620/18, so the motion would not be adopted on the bill ratifying the Italy-Albania migration protocol. _(read by the free session judge)_

### [x] `camera-vs19_232_061` Ordine del giorno n. 9/1620/12 BONELLI ANGELO (AVS) - Votazione Ordine del giorno 9/1620/12 DDL n. 1620

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting for non-binding order of the day 9/1620/12, a motion attached to the bill ratifying the Italy-Albania migration protocol; **Contrario** = voting against non-binding order of the day 9/1620/12, so the motion would not be adopted on the bill ratifying the Italy-Albania migration protocol. _(read by the free session judge)_

### [x] `camera-vs19_232_058` Ordine del giorno n. 9/1620/9 ZANELLA LUANA (AVS) - Votazione Ordine del giorno 9/1620/9 DDL n. 1620

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting for non-binding order of the day 9/1620/9, a motion attached to the bill ratifying the Italy-Albania migration protocol; **Contrario** = voting against non-binding order of the day 9/1620/9, so the motion would not be adopted on the bill ratifying the Italy-Albania migration protocol. _(read by the free session judge)_

### [x] `camera-vs19_232_054` Ordine del giorno n. 9/1620/5 BONAFE' SIMONA (PD-IDP) - Votazione Ordine del giorno 9/1620/5 DDL n. 1620

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting for non-binding order of the day 9/1620/5, a motion attached to the bill ratifying the Italy-Albania migration protocol; **Contrario** = voting against non-binding order of the day 9/1620/5, so the motion would not be adopted on the bill ratifying the Italy-Albania migration protocol. _(read by the free session judge)_

### [x] `camera-vs19_232_014` Emendamento 4.28 BONAFE' SIMONA (PD-IDP) - Votazione Emendamento 4.28 DDL n. 1620

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting for amendment 4.28, which would have changed article 4 of the bill ratifying the Italy-Albania migration protocol; **Contrario** = voting against amendment 4.28, so article 4 of the bill ratifying the Italy-Albania migration protocol would stay as drafted. _(read by the free session judge)_

### [x] `camera-vs19_232_010` Emendamento 4.24 BONAFE' SIMONA (PD-IDP) - Votazione Emendamento 4.24 DDL n. 1620

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting for amendment 4.24, which would have changed article 4 of the bill ratifying the Italy-Albania migration protocol; **Contrario** = voting against amendment 4.24, so article 4 of the bill ratifying the Italy-Albania migration protocol would stay as drafted. _(read by the free session judge)_

### [x] `camera-vs19_232_003` Emendamento 4.6 ROSATO ETTORE (APERRE) - Votazione Emendamento 4.6 DDL n. 1620

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting for amendment 4.6, which would have changed article 4 of the bill ratifying the Italy-Albania migration protocol; **Contrario** = voting against amendment 4.6, so article 4 of the bill ratifying the Italy-Albania migration protocol would stay as drafted. _(read by the free session judge)_

### [x] `camera-vs19_231_038` Emendamento 3.61 BONAFE' SIMONA (PD-IDP) - Votazione Emendamento 3.61 DDL n. 1620

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting for amendment 3.61, which would have changed article 3 of the bill ratifying the Italy-Albania migration protocol; **Contrario** = voting against amendment 3.61, so article 3 of the bill ratifying the Italy-Albania migration protocol would stay as drafted. _(read by the free session judge)_

### [x] `camera-vs19_231_026` Emendamento 3.37 FRATOIANNI NICOLA (AVS) - Votazione Emendamento 3.37 DDL n. 1620

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting for amendment 3.37, which would have changed article 3 of the bill ratifying the Italy-Albania migration protocol; **Contrario** = voting against amendment 3.37, so article 3 of the bill ratifying the Italy-Albania migration protocol would stay as drafted. _(read by the free session judge)_

### [x] `camera-vs19_231_022` Emendamento 3.31 BONAFE' SIMONA (PD-IDP) - Votazione Emendamento 3.31 DDL n. 1620

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting for amendment 3.31, which would have changed article 3 of the bill ratifying the Italy-Albania migration protocol; **Contrario** = voting against amendment 3.31, so article 3 of the bill ratifying the Italy-Albania migration protocol would stay as drafted. _(read by the free session judge)_

### [x] `camera-vs19_231_021` Emendamento 3.30 BONAFE' SIMONA (PD-IDP) - Votazione Emendamento 3.30 DDL n. 1620

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting for amendment 3.30, which would have changed article 3 of the bill ratifying the Italy-Albania migration protocol; **Contrario** = voting against amendment 3.30, so article 3 of the bill ratifying the Italy-Albania migration protocol would stay as drafted. _(read by the free session judge)_

### [x] `camera-vs19_231_017` Identici emendamenti 3.28 SCHULLIAN MANFRED (M-MIN) e 3.29 BONAFE' SIMONA (PD-IDP) - Votazione Emendamento 3.28 DDL n. 1620

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting for amendment 3.28 and its identical twin 3.29, which would have changed article 3 of the bill ratifying the Italy-Albania migration protocol; **Contrario** = voting against amendments 3.28 and 3.29, so article 3 of the bill ratifying the Italy-Albania migration protocol would stay as drafted. _(read by the free session judge)_

### [x] `camera-vs19_228_003` Risoluzione n. 6-00086, ad eccezione dei capoversi sesto, nono, undicesimo, dodicesimo, quattordicesimo, ventitreesimo, ventiquattresimo e ventiseiesimo della p

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting to adopt Resolution 6-00086, proposed by Valentina D'Orso and others, leaving out its eight listed operative paragraphs; **Contrario** = voting against Resolution 6-00086, proposed by Valentina D'Orso and others, leaving out its eight listed operative paragraphs. _(read by the free session judge)_

### [x] `camera-vs19_228_002` Risoluzione n. 6-00085 ZANELLA LUANA (AVS) ed altri - Votazione Risoluzione 6_00085

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting to adopt Resolution 6-00085, proposed by Luana Zanella and others; **Contrario** = voting against adopting Resolution 6-00085, proposed by Luana Zanella and others. _(read by the free session judge)_

### [x] `camera-vs19_222_031` Emendamento 1.30 COLUCCI ALFONSO (M5S) - Votazione Emendamento 1.30 DDL n. 1624

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1.30 to the text “Conversione in legge, con modificazioni, del decreto-legge 15 novembre 2023, n. 161…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_222_019` Emendamento 1.9 BONELLI ANGELO (AVS) - Votazione Emendamento 1.9 DDL n. 1624

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1.9 to the text “Conversione in legge, con modificazioni, del decreto-legge 15 novembre 2023, n. 161…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_219_061` Emendamento 1.61 SCARPA RACHELE (PD-IDP) - Votazione Emendamento 1.61 DDL n. 1627

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1.61 to the text “Bilancio di previsione dello Stato per l'anno finanziario 2024 e bilancio pluriennale per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_219_017` Emendamento 1.17 ASCARI STEFANIA (M5S) - Votazione Emendamento 1.17 DDL n. 1627

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1.17 to the text “Bilancio di previsione dello Stato per l'anno finanziario 2024 e bilancio pluriennale per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_219_016` Emendamento 1.16 D'ORSO VALENTINA (M5S) - Votazione Emendamento 1.16 DDL n. 1627

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1.16 to the text “Bilancio di previsione dello Stato per l'anno finanziario 2024 e bilancio pluriennale per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_219_001` Emendamento 1.1 BARZOTTI VALENTINA (M5S) - Votazione Emendamento 1.1 DDL n. 1627

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1.1 to the text “Bilancio di previsione dello Stato per l'anno finanziario 2024 e bilancio pluriennale per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_212_004` Risoluzione n. 6-00073 MOLINARI RICCARDO (LEGA), FOTI TOMMASO (FDI), BARELLI PAOLO (FI-PPE), LUPI MAURIZIO (NM-M) ed altri - Votazione Risoluzione 6_00073

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting to adopt Resolution 6-00073, proposed by Riccardo Molinari and others; **Contrario** = voting against adopting Resolution 6-00073, proposed by Riccardo Molinari and others. _(read by the free session judge)_

### [x] `camera-vs19_212_003` Risoluzione n. 6-00072, sulla premessa, congiuntamente ai capoversi quarto, quinto e settimo della parte dispositiva FARAONE DAVIDE (IVICRE) ed altri - Votazion

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting to keep the preamble, together with the fourth, fifth and seventh operative paragraphs of Resolution 6-00072, proposed by Davide Faraone and others; **Contrario** = voting against keeping the preamble, together with the fourth, fifth and seventh operative paragraphs of Resolution 6-00072, proposed by Davide Faraone and others. _(read by the free session judge)_

### [x] `camera-vs19_204_047` Conversione decreto immigrazione e sicurezza

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to convert the October 2023 emergency decree on immigration, international protection and security into law, with amendments; **Contrario** = to refuse to convert the October 2023 emergency decree on immigration, international protection and security into law. _(read by the free session judge)_

### [x] `camera-vs19_204_036` Ordine del giorno n. 9/1458/73 ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/1458/73 DDL n. 1458

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes backed the non-binding motion attached to the bill converting the October 2023 immigration and international protection decree into law; **Contrario** = no opposed that non-binding motion on the bill converting the October 2023 immigration and international protection decree into law. _(read by the free session judge)_

### [x] `camera-vs19_204_033` Ordine del giorno n. 9/1458/70 CANTONE LUCIANO (M5S) - Votazione Ordine del giorno 9/1458/70 DDL n. 1458

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes backed the non-binding motion attached to the bill converting the October 2023 immigration and international protection decree into law; **Contrario** = no opposed that non-binding motion on the bill converting the October 2023 immigration and international protection decree into law. _(read by the free session judge)_

### [x] `camera-vs19_204_029` Ordine del giorno n. 9/1458/67, limitatamente alla parte dispositiva, LOMUTI ARNALDO (M5S) - Votazione Ordine del giorno 9/1458/67, DDL n. 1458

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes approved the operative part of Lomuti's non-binding motion on the bill converting the October 2023 immigration and international protection decree into law; **Contrario** = no voted against approving the operative part of Lomuti's non-binding motion on the bill converting the October 2023 immigration and international protection decree into law. _(read by the free session judge)_

### [x] `camera-vs19_204_022` Ordine del giorno n. 9/1458/60 SCUTELLA' ELISA (M5S) - Votazione Ordine del giorno 9/1458/60 DDL n. 1458

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes backed the non-binding motion attached to the bill converting the October 2023 immigration and international protection decree into law; **Contrario** = no opposed that non-binding motion on the bill converting the October 2023 immigration and international protection decree into law. _(read by the free session judge)_

### [x] `camera-vs19_204_019` Ordine del giorno n. 9/1458/57 DI LAURO CARMEN (M5S) - Votazione Ordine del giorno 9/1458/57 DDL n. 1458

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes backed the non-binding motion attached to the bill converting the October 2023 immigration and international protection decree into law; **Contrario** = no opposed that non-binding motion on the bill converting the October 2023 immigration and international protection decree into law. _(read by the free session judge)_

### [x] `camera-vs19_204_018` Ordine del giorno n. 9/1458/56 DONNO LEONARDO (M5S) - Votazione Ordine del giorno 9/1458/56 DDL n. 1458

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes backed the non-binding motion attached to the bill converting the October 2023 immigration and international protection decree into law; **Contrario** = no opposed that non-binding motion on the bill converting the October 2023 immigration and international protection decree into law. _(read by the free session judge)_

### [x] `camera-vs19_204_016` Ordine del giorno n. 9/1458/54 COLUCCI ALFONSO (M5S) - Votazione Ordine del giorno 9/1458/54 DDL n. 1458

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes backed the non-binding motion attached to the bill converting the October 2023 immigration and international protection decree into law; **Contrario** = no opposed that non-binding motion on the bill converting the October 2023 immigration and international protection decree into law. _(read by the free session judge)_

### [x] `camera-vs19_204_014` Ordine del giorno n. 9/1458/52 QUARTINI ANDREA (M5S) - Votazione Ordine del giorno 9/1458/52 DDL n. 1458

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes backed the non-binding motion attached to the bill converting the October 2023 immigration and international protection decree into law; **Contrario** = no opposed that non-binding motion on the bill converting the October 2023 immigration and international protection decree into law. _(read by the free session judge)_

### [x] `camera-vs19_204_007` Ordine del giorno n. 9/1458/42 MARI FRANCESCO (AVS) - Votazione Ordine del giorno 9/1458/42 DDL n. 1458

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes backed the non-binding motion attached to the bill converting the October 2023 immigration and international protection decree into law; **Contrario** = no opposed that non-binding motion on the bill converting the October 2023 immigration and international protection decree into law. _(read by the free session judge)_

### [x] `camera-vs19_204_005` Ordine del giorno n. 9/1458/39 FRATOIANNI NICOLA (AVS) - Votazione Ordine del giorno 9/1458/39 DDL n. 1458

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported a non-binding order of the day on the bill converting the October 2023 immigration and security decree into law; **Contrario** = voting No opposed that non-binding order of the day, so the Chamber did not endorse it. _(read by the free session judge)_

### [x] `camera-vs19_204_004` Ordine del giorno n. 9/1458/38 PASTORINO LUCA (MISTO) - Votazione Ordine del giorno 9/1458/38 DDL n. 1458

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes supported a non-binding order of the day on the bill converting the October 2023 immigration and security decree into law; **Contrario** = voting No opposed that non-binding order of the day, so the Chamber did not endorse it. _(read by the free session judge)_

### [x] `camera-vs19_203_034` Fiducia conversione decreto immigrazione e sicurezza

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to back the government in a confidence vote tied to turning its decree on immigration, international protection and security into law with amendments; **Contrario** = to refuse the government confidence on its immigration and security decree, opposing the decree being converted into law this way. _(read by the free session judge)_

### [x] `camera-vs19_199_010` Risoluzione n. 6-00068, sul capoverso dodicesimo della parte dispositiva, COLUCCI ALFONSO (M5S) ed altri - Votazione Risoluzione 6_00068

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_199_009` Risoluzione n. 6-00068, sul capoverso ottavo della parte dispositiva, COLUCCI ALFONSO (M5S) ed altri - Votazione Risoluzione 6_00068

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_199_004` Risoluzione n. 6-00068, ad eccezione del capoversi primo, secondo, quarto, sesto, ottavo, dodicesimo e quattordicesimo della parte dispositiva, COLUCCI ALFONSO 

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_199_002` Risoluzione n. 6-00067, sulla parte dispositiva, come riformulata, BRAGA CHIARA (PD-IDP), ZANELLA LUANA (AVS), RICHETTI MATTEO (APERRE), MAGI RICCARDO (MISTO) e

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_190_003` Ordine del giorno n. 9/1517/11 FURFARO MARCO (PD-IDP) - Votazione Ordine del giorno 9/1517/11 DDL n. 1517

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes backed the non-binding motion attached to the bill converting the September 2023 decree on youth distress, educational poverty, juvenile crime and children's online safety into law; **Contrario** = no opposed that non-binding motion on the bill converting the September 2023 youth distress and children's online safety decree into law. _(read by the free session judge)_

### [x] `camera-vs19_187_020` Ordine del giorno n. 9/1416/33 PELLEGRINI MARCO (M5S) - Votazione Ordine del giorno 9/1416/33 DDL n. 1416

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes backed the non-binding motion attached to the bill converting the September 2023 decree on cohesion policy, Southern Italy's economy and immigration into law; **Contrario** = no opposed that non-binding motion on the bill converting the September 2023 decree on cohesion policy, Southern Italy's economy and immigration into law. _(read by the free session judge)_

### [x] `camera-vs19_185_064` Ordine del giorno n. 9/1294 E ABB/13 BONELLI ANGELO (AVS) - Votazione Ordine del giorno 9/1294 E ABB/13 DDL n. 1294

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes backed Bonelli's non-binding motion on the bill on combating violence against women and domestic violence; **Contrario** = no opposed Bonelli's non-binding motion on the bill on combating violence against women and domestic violence. _(read by the free session judge)_

### [x] `camera-vs19_185_059` Ordine del giorno n. 9/1294 E ABB/4 ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/1294 E ABB/4 DDL n. 1294

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes backed the non-binding motion attached to the bill on combating violence against women and domestic violence; **Contrario** = no opposed that non-binding motion on the bill on combating violence against women and domestic violence. _(read by the free session judge)_

### [x] `camera-vs19_185_033` Emendamento 15.101 FORATTINI ANTONELLA (PD-IDP) - Votazione Emendamento 15.101 DDL n. 1294

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes backed amendment 15.101 to the bill on combating violence against women and domestic violence; **Contrario** = no opposed amendment 15.101, leaving the bill's text on combating violence against women and domestic violence as it stood. _(read by the free session judge)_

### [x] `camera-vs19_185_028` Emendamento 13.2 CAFIERO DE RAHO FEDERICO (M5S) - Votazione Emendamento 13.2 DDL n. 1294

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = yes backed amendment 13.2 to the bill on combating violence against women and domestic violence; **Contrario** = no opposed amendment 13.2, leaving the bill's text on combating violence against women and domestic violence as it stood. _(read by the free session judge)_

### [x] `camera-vs19_184_102` Risoluzione n. 6-00065, ad eccezione dei capoversi primo, secondo, terzo e settimo della parte dispositiva, RICHETTI MATTEO (AIV-RE) ed altri - Votazione Risolu

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_184_096` Risoluzione n. 6-00061 SCUTELLA' ELISA (M5S) - Votazione Risoluzione 6_00061

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_184_095` Risoluzione n. 6-00060 FOTI TOMMASO (FDI), MOLINARI RICCARDO (LEGA), BARELLI PAOLO (FI-PPE), LUPI MAURIZIO (NM-M) ed altri - Votazione Risoluzione 6_00060

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_184_094` Risoluzione n. 6-00059 ZANELLA LUANA (AVS) ed altri - Votazione Risoluzione 6_00059

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_179_029` Mozione n. 1-00197, come riformulato, ad eccezione dei capoversi quarto, settimo, ottavo e quindicesimo della parte dispositiva, ZANELLA LUANA (AVS) ed altri - 

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_179_020` Mozione n. 1-00193 limitatamente al capoverso trentaduesimo della parte dispositiva, QUARTINI ANDREA (M5S) ed altri - Votazione Mozione 1_00193

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_179_010` Mozione n. 1-00191 (Nuova formulazione), sui capoversi settimo, nono e dodicesimo della parte dispositiva, BRAGA CHIARA (PD-IDP) ed altri - Votazione Mozione 1_

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_179_008` Mozione n. 1-00191 (Nuova formulazione), ad eccezione dei capoversi primo, settimo, nono e dodicesimo della parte dispositiva, BRAGA CHIARA (PD-IDP) ed altri - 

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_175_044` Ordine del giorno n. 9/835/5 ORRICO ANNA LAURA (M5S) - Votazione Ordine del giorno 9/835/5 PDL n. 0835

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Modifiche agli articoli 61, 336 e 341-bis del codice penale e altre disposizioni per la…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_175_043` Ordine del giorno n. 9/835/4 FERRARI SARA (PD-IDP) - Votazione Ordine del giorno 9/835/4 PDL n. 0835

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Modifiche agli articoli 61, 336 e 341-bis del codice penale e altre disposizioni per la…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_175_023` Emendamento 2.2 PICCOLOTTI ELISABETTA (AVS) - Votazione Emendamento 2.2 PDL n. 0835

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 2.2 to the text “Modifiche agli articoli 61, 336 e 341-bis del codice penale e altre disposizioni per la…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_172_021` Mozione n. 1-00185, ad eccezione dei capoversi quarto, ottavo e dodicesimo della parte dispositiva, CASO ANTONIO (M5S) ed altri - Votazione Mozione 1_00185

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_172_019` Mozione n. 1-00177, ad eccezione dei capoversi primo e quarto della parte dispositiva, MANZI IRENE (PD-IDP) ed altri - Votazione Mozione 1_00177

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_168_003` Ordine del giorno n. 9/1373/4, come riformulato, ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/1373/4, DDL n. 1373

- Favorevole +2 / Contrario -2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes approved a non-binding order of the day attached to the bill converting decree-law 105 of 2023; **Contrario** = voting No opposed that non-binding order of the day attached to the bill converting decree-law 105 of 2023. _(read by the free session judge)_

### [x] `camera-vs19_161_012` Ordine del giorno n. 9/1344/4 PICCOLOTTI ELISABETTA (AVS) - Votazione Ordine del giorno 9/1344/4 DDL n. 1344

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported a non-binding motion attached to the 2023 State budget adjustment bill, which the chamber rejected; **Contrario** = a No vote opposed that non-binding motion on the 2023 State budget adjustment bill. _(read by the free session judge)_

### [x] `camera-vs19_157_014` Emendamento 3.200 delle Commissioni - Votazione Emendamento 3.200 PDL n. 0536

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote adopted committee amendment 3.200 to the bill amending the criminal code on bullying and rehabilitative measures for minors; **Contrario** = a No vote opposed committee amendment 3.200, leaving that part of the bill as it stood. _(read by the free session judge)_

### [x] `camera-vs19_153_024` Ordine del giorno n. 9/418/7 ZANELLA LUANA (AVS) - Votazione Ordine del giorno 9/418/7 PDL n. 0418

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported a non-binding motion on the bill developing non-cognitive and transversal skills in schools and adult education; **Contrario** = a No vote opposed that non-binding motion on the bill developing non-cognitive and transversal skills in schools and adult education. _(read by the free session judge)_

### [x] `camera-vs19_147_042` Maternità surrogata reato universale

- Favorevole +2 / Contrario -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to pass 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023) as a whole; **Contrario** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_041` Ordine del giorno n. 9/887 E ABB./19 ZAN ALESSANDRO (PD-IDP) - Votazione Ordine del giorno 9/887 E ABB./19 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_040` Ordine del giorno n. 9/887 E ABB./18 GIANASSI FEDERICO (PD-IDP) - Votazione Ordine del giorno 9/887 E ABB./18 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_039` Ordine del giorno n. 9/887 E ABB./17, come riformulato, CARFAGNA MARIA ROSARIA (AIV-RE) - Votazione Ordine del giorno 9/887 E ABB./17, PDL n. 0887

- out of play: Not placeable: Near-unanimous (280-0): tells no member apart.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_038` Ordine del giorno n. 9/887 E ABB./12 GHIRRA FRANCESCA (AVS) - Votazione Ordine del giorno 9/887 E ABB./12 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_037` Ordine del giorno n. 9/887 E ABB./11 GRIMALDI MARCO (AVS) - Votazione Ordine del giorno 9/887 E ABB./11 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_036` Ordine del giorno n. 9/887 E ABB./10, sulle premesse, PICCOLOTTI ELISABETTA (AVS) - Votazione Ordine del giorno 9/887 E ABB./10, PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_035` Ordine del giorno n. 9/887 E ABB./10, sulla parte dispositiva, PICCOLOTTI ELISABETTA (AVS) - Votazione Ordine del giorno 9/887 E ABB./10, PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_034` Ordine del giorno n. 9/887 E ABB./9 MAGI RICCARDO (MISTO) - Votazione Ordine del giorno 9/887 E ABB./9 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_033` Ordine del giorno n. 9/887 E ABB./8 DI LAURO CARMEN (M5S) - Votazione Ordine del giorno 9/887 E ABB./8 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_032` Ordine del giorno n. 9/887 E ABB./7 SPORTIELLO GILDA (M5S) - Votazione Ordine del giorno 9/887 E ABB./7 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_031` Ordine del giorno n. 9/887 E ABB./6 RICCIARDI MARIANNA (M5S) - Votazione Ordine del giorno 9/887 E ABB./6 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_030` Ordine del giorno n. 9/887 E ABB./5 QUARTINI ANDREA (M5S) - Votazione Ordine del giorno 9/887 E ABB./5 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_029` Ordine del giorno n. 9/887 E ABB./4 APPENDINO CHIARA (M5S) - Votazione Ordine del giorno 9/887 E ABB./4 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_028` Ordine del giorno n. 9/887 E ABB./3 GIULIANO CARLA (M5S) - Votazione Ordine del giorno 9/887 E ABB./3 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_027` Ordine del giorno n. 9/887 E ABB./2 D'ORSO VALENTINA (M5S) - Votazione Ordine del giorno 9/887 E ABB./2 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_026` Ordine del giorno n. 9/887 E ABB./1 ORRICO ANNA LAURA (M5S) - Votazione Ordine del giorno 9/887 E ABB./1 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_025` Articolo aggiuntivo 1.01004 ZAN ALESSANDRO (PD-IDP) - Votazione Emendamento 1.01004 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.01004 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_024` Articolo aggiuntivo 1.01006 ZAN ALESSANDRO (PD-IDP) - Votazione Emendamento 1.01006 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.01006 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_023` Articolo aggiuntivo 1.01008 ZAN ALESSANDRO (PD-IDP) - Votazione Emendamento 1.01008 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.01008 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_022` Articolo aggiuntivo 1.01014 ZAN ALESSANDRO (PD-IDP) - Votazione Emendamento 1.01014 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.01014 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_021` Articolo aggiuntivo 1.01011 ZAN ALESSANDRO (PD-IDP) - Votazione Emendamento 1.01011 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.01011 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_020` Articolo aggiuntivo 1.01015 ZAN ALESSANDRO (PD-IDP) - Votazione Emendamento 1.01015 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.01015 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_019` Articolo aggiuntivo 1.03 APPENDINO CHIARA (M5S) - Votazione Emendamento 1.03 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.03 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_018` Articolo aggiuntivo 1.02 D'ORSO VALENTINA (M5S) - Votazione Emendamento 1.02 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.02 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_017` Articolo aggiuntivo 1.01 D'ORSO VALENTINA (M5S) - Votazione Emendamento 1.01 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.01 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_016` Articolo 1 - Votazione Articolo 1 PDL n. 0887

- Favorevole +2 / Contrario -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt article 1 of 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_015` Emendamento 1.16 D'ORSO VALENTINA (M5S) - Votazione Emendamento 1.16 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.16 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_014` Emendamento 1.15 D'ORSO VALENTINA (M5S) - Votazione Emendamento 1.15 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.15 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_013` Emendamento 1.1008 MONTARULI AUGUSTA (FDI) - Votazione Emendamento 1.1008 PDL n. 0887

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1.1008 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_012` Emendamento 1.1010 MAGI RICCARDO (MISTO) - Votazione Emendamento 1.1010 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.1010 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_011` Emendamento 1.14 QUARTINI ANDREA (M5S) - Votazione Emendamento 1.14 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.14 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_010` Emendamento 1.1013 MAGI RICCARDO (MISTO) - Votazione Emendamento 1.1013 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.1013 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_009` Emendamento 1.9 QUARTINI ANDREA (M5S) - Votazione Emendamento 1.9 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.9 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_008` Emendamento 1.1023 MAGI RICCARDO (MISTO) - Votazione Emendamento 1.1023 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.1023 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_007` Emendamento 1.8 APPENDINO CHIARA (M5S) - Votazione Emendamento 1.8 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.8 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_006` Emendamento 1.1027 ZAN ALESSANDRO (PD-IDP) - Votazione Emendamento 1.1027 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.1027 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_005` Emendamento 1.1026 ZAN ALESSANDRO (PD-IDP) - Votazione Emendamento 1.1026 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.1026 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_004` Emendamento 1.1025 ZAN ALESSANDRO (PD-IDP) - Votazione Emendamento 1.1025 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.1025 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_003` Emendamento 1.7 APPENDINO CHIARA (M5S) - Votazione Emendamento 1.7 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.7 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_002` Identici emendamenti 1.2 D'ORSO VALENTINA (M5S), 1.1001 GRIMALDI MARCO (AVS) e 1.1024 ZAN ALESSANDRO (PD-IDP) - Votazione Emendamento 1.2 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1.2 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_141_013` Questioni pregiudiziali di costituzionalità n. 1 GIANASSI FEDERICO (PD-IDP) ed altri e n. 2 MAGI RICCARDO (MISTO) e DELLA VEDOVA BENEDETTO (MISTO) - Votazione p

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to reject 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023) outright at this stage (a motion to reject); **Contrario** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_141_012` Mozione n. 1-00168, nel testo riformulato, ZINZI GIANPIERO (LEGA), MATTIA ALDO (FDI), MAZZETTI ERICA (FI-PPE), ROMANO FRANCESCO SAVERIO (NM-M) ed altri - Votazi

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_141_011` Mozione n. 1-00167, nel testo riformulato, MANES FRANCO (MISTO) ed altri - Votazione Mozione 1_00167

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_137_098` Emendamento 5.51 ALIFANO ENRICA (M5S) - Votazione Emendamento 5.51 DDL n. 1038

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote adopted amendment 5.51 to the bill giving the government powers to reform the tax system; **Contrario** = a No vote opposed amendment 5.51, leaving the tax reform enabling bill as it stood. _(read by the free session judge)_

### [x] `camera-vs19_137_083` Emendamento 5.28 DELLA VEDOVA BENEDETTO (MISTO) - Votazione Emendamento 5.28 DDL n. 1038

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote adopted amendment 5.28 to the bill giving the government powers to reform the tax system; **Contrario** = a No vote opposed amendment 5.28, leaving the tax reform enabling bill as it stood. _(read by the free session judge)_

### [x] `camera-vs19_137_033` Emendamento 2.64 ALIFANO ENRICA (M5S) - Votazione Emendamento 2.64 DDL n. 1038

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote adopted amendment 2.64 to the bill giving the government powers to reform the tax system; **Contrario** = a No vote opposed amendment 2.64, leaving the tax reform enabling bill as it stood. _(read by the free session judge)_

### [x] `camera-vs19_137_009` Emendamento 2.9 ALIFANO ENRICA (M5S) - Votazione Emendamento 2.9 DDL n. 1038

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote adopted amendment 2.9 to the bill giving the government powers to reform the tax system; **Contrario** = a No vote opposed amendment 2.9, leaving the tax reform enabling bill as it stood. _(read by the free session judge)_

### [x] `camera-vs19_128_015` Risoluzione n. 6-00042, limitatamente alla parte dispositiva, ad eccezione dei capoversi terzo e quinto, ZANELLA LUANA (AVS) ed altri - Votazione Risoluzione 6_

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported approving the operative part of resolution 6-00042, leaving out its third and fifth paragraphs; **Contrario** = a No vote opposed approving the operative part of resolution 6-00042, leaving out its third and fifth paragraphs. _(read by the free session judge)_

### [x] `camera-vs19_128_007` Risoluzione n. 6-00040, ad eccezione delle lettere a) e b) del capoverso primo, della parte dispositiva, SCERRA FILIPPO (M5S) ed altri - Votazione Risoluzione 6

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported approving resolution 6-00040, minus letters a) and b) of its first operative paragraph; **Contrario** = a No vote opposed approving resolution 6-00040, minus letters a) and b) of its first operative paragraph. _(read by the free session judge)_

### [x] `camera-vs19_128_003` Risoluzione n. 6-00039, ad eccezione dei capoversi dodicesimo e diciassettesimo, della parte dispositiva, BARELLI PAOLO (FI-PPE), LUPI MAURIZIO (NM-M), FOTI TOM

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote approved resolution 6-00039 in the Chamber of Deputies, leaving out its twelfth and seventeenth operative paragraphs; **Contrario** = a No vote opposed approving resolution 6-00039, minus its twelfth and seventeenth operative paragraphs. _(read by the free session judge)_

### [x] `camera-vs19_128_002` Risoluzione n. 6-00038, limitatamente ai capoversi primo, secondo, terzo, quinto riformulato, sesto e settimo riformulato, della parte dispositiva, RICHETTI MAT

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_114_050` Ordine del giorno n. 9/1114/89 PORTA FABIO (PD-IDP) - Votazione Ordine del giorno 9/1114/89 DDL n. 1114

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting in favour backed the non-binding order of the day on the urgent decree strengthening public administration capacity, but the Chamber rejected it; **Contrario** = voting against opposed adopting the non-binding order of the day on the urgent decree strengthening public administration capacity. _(read by the free session judge)_

### [x] `camera-vs19_108_003` Mozione n. 1-00141, come riformulata, GIRELLI GIAN ANTONIO (PD-IDP) ed altri - Votazione Mozione 1_00141

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote approved motion 1-00141 in its reworded form; **Contrario** = a No vote opposed approving motion 1-00141 in its reworded form. _(read by the free session judge)_

### [x] `camera-vs19_097_077` Ordine del giorno n. 9/1112/84 BORRELLI FRANCESCO EMILIO (AVS) - Votazione Ordine del giorno 9/1112/84 DDL n. 1112

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/1112/84, a non-binding motion on the decree on foreign worker entry and irregular immigration, but it was not adopted; **Contrario** = voting No opposed order of the day 9/1112/84, a non-binding motion on the decree on foreign worker entry and irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_097_076` Ordine del giorno n. 9/1112/83, limitatamente alla parte dispositiva, DORI DEVIS (AVS) - Votazione Ordine del giorno 9/1112/83, DDL n. 1112

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed the operative part of order of the day 9/1112/83, a non-binding motion on the decree on foreign worker entry and irregular immigration, but it was not adopted; **Contrario** = voting No opposed the operative part of order of the day 9/1112/83, a non-binding motion on the decree on foreign worker entry and irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_097_075` Ordine del giorno n. 9/1112/82 ZAN ALESSANDRO (PD-IDP) - Votazione Ordine del giorno 9/1112/82 DDL n. 1112

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/1112/82, a non-binding motion on the decree on foreign worker entry and irregular immigration, but it was not adopted; **Contrario** = voting No opposed order of the day 9/1112/82, a non-binding motion on the decree on foreign worker entry and irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_097_072` Ordine del giorno n. 9/1112/79 GIANASSI FEDERICO (PD-IDP) - Votazione Ordine del giorno 9/1112/79 DDL n. 1112

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/1112/79, a non-binding motion on the decree on foreign worker entry and irregular immigration, but it was not adopted; **Contrario** = voting No opposed order of the day 9/1112/79, a non-binding motion on the decree on foreign worker entry and irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_097_070` Ordine del giorno n. 9/1112/77 FORATTINI ANTONELLA (PD-IDP) - Votazione Ordine del giorno 9/1112/77 DDL n. 1112

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/1112/77, a non-binding motion on the decree on foreign worker entry and irregular immigration, but it was not adopted; **Contrario** = voting No opposed order of the day 9/1112/77, a non-binding motion on the decree on foreign worker entry and irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_097_067` Ordine del giorno n. 9/1112/74 IACONO GIOVANNA (PD-IDP) - Votazione Ordine del giorno 9/1112/74 DDL n. 1112

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/1112/74, a non-binding motion on the decree on foreign worker entry and irregular immigration, but it was not adopted; **Contrario** = voting No opposed order of the day 9/1112/74, a non-binding motion on the decree on foreign worker entry and irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_097_066` Ordine del giorno n. 9/1112/73 SCOTTO ARTURO (PD-IDP) - Votazione Ordine del giorno 9/1112/73 DDL n. 1112

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/1112/73, a non-binding motion on the decree on foreign worker entry and irregular immigration, but it was not adopted; **Contrario** = voting No opposed order of the day 9/1112/73, a non-binding motion on the decree on foreign worker entry and irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_097_026` Ordine del giorno n. 9/1112/33 BONELLI ANGELO (AVS) - Votazione Ordine del giorno 9/1112/33 DDL n. 1112

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/1112/33, a non-binding motion on the decree on foreign worker entry and irregular immigration, but it was not adopted; **Contrario** = voting No opposed order of the day 9/1112/33, a non-binding motion on the decree on foreign worker entry and irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_097_024` Ordine del giorno n. 9/1112/31 ZANELLA LUANA (AVS) - Votazione Ordine del giorno 9/1112/31 DDL n. 1112

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/1112/31, a non-binding motion on the decree on foreign worker entry and irregular immigration, but it was not adopted; **Contrario** = voting No opposed order of the day 9/1112/31, a non-binding motion on the decree on foreign worker entry and irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_097_022` Ordine del giorno n. 9/1112/29 RICCIARDI RICCARDO (M5S) - Votazione Ordine del giorno 9/1112/29 DDL n. 1112

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/1112/29, a non-binding motion on the decree on foreign worker entry and irregular immigration, but it was not adopted; **Contrario** = voting No opposed order of the day 9/1112/29, a non-binding motion on the decree on foreign worker entry and irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_097_020` Ordine del giorno n. 9/1112/27 DI LAURO CARMEN (M5S) - Votazione Ordine del giorno 9/1112/27 DDL n. 1112

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/1112/27, a non-binding motion on the decree on foreign worker entry and irregular immigration, but it was not adopted; **Contrario** = voting No opposed order of the day 9/1112/27, a non-binding motion on the decree on foreign worker entry and irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_097_008` Ordine del giorno n. 9/1112/9 BALDINO VITTORIA (M5S) - Votazione Ordine del giorno 9/1112/9 DDL n. 1112

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/1112/9, a non-binding motion on the decree on foreign worker entry and irregular immigration, but it was not adopted; **Contrario** = voting No opposed order of the day 9/1112/9, a non-binding motion on the decree on foreign worker entry and irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_097_005` Ordine del giorno n. 9/1112/6 AURIEMMA CARMELA (M5S) - Votazione Ordine del giorno 9/1112/6 DDL n. 1112

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes backed order of the day 9/1112/6, a non-binding motion on the decree on foreign worker entry and irregular immigration, but it was not adopted; **Contrario** = voting No opposed order of the day 9/1112/6, a non-binding motion on the decree on foreign worker entry and irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_097_002` Ordine del giorno n. 9/1112/2 (Versione corretta) CANDIANI STEFANO (LEGA) - Votazione Ordine del giorno 9/1112/2 DDL n. 1112

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = voting Yes adopted order of the day 9/1112/2, a non-binding motion on the decree on foreign worker entry and irregular immigration; **Contrario** = voting No opposed order of the day 9/1112/2, a non-binding motion on the decree on foreign worker entry and irregular immigration. _(read by the free session judge)_

### [x] `camera-vs19_077_025` Ordine del giorno n. 9/939/19, limitatamente alle premesse e ai capoversi primo, secondo, quarto e quinto della parte dispositiva, ZARATTI FILIBERTO (AVS) - Vot

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt the preamble and paragraphs one, two, four and five of Filiberto Zaratti's non-binding order of the day on the Ukraine protection decree; **Contrario** = to reject those parts of the order of the day, so the House does not endorse them. _(read by the free session judge)_

### [x] `camera-vs19_077_004` Emendamento 1.8 AURIEMMA CARMELA (M5S) - Votazione Emendamento 1.8 DDL n. 0939

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1.8, proposed by Carmela Auriemma, to the decree-law on temporary protection for people from Ukraine; **Contrario** = to reject amendment 1.8, leaving the decree-law text unchanged. _(read by the free session judge)_

### [x] `camera-vs19_073_009` Risoluzione n. 6-00025, limitatamente ai capoversi sesto, decimo e undicesimo della parte dispositiva, MOLINARI RICCARDO (LEGA), CATTANEO ALESSANDRO (FI-PPE), L

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote approved only the sixth, tenth and eleventh operative paragraphs of resolution 6-00025; **Contrario** = a No vote opposed approving only the sixth, tenth and eleventh operative paragraphs of resolution 6-00025. _(read by the free session judge)_

### [x] `camera-vs19_073_006` Risoluzione n. 6-00024, ad eccezione del capoverso primo della parte dispositiva, SERRACCHIANI DEBORA (PD-IDP) ed altri - Votazione Risoluzione 6_00024

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported approving resolution 6-00024, minus the first paragraph of its operative part; **Contrario** = a No vote opposed approving resolution 6-00024, minus the first paragraph of its operative part. _(read by the free session judge)_

### [x] `camera-vs19_073_003` Risoluzione n. 6-00023, come riformulata, ad eccezione dei capoversi settimo, ottavo, decismo, dodicesimo, quattordicesimo, quindicesimo e sedicesimo della prem

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote approved resolution 6-00023 as reworded, leaving out the listed paragraphs of its preamble and operative part; **Contrario** = a No vote opposed approving resolution 6-00023 as reworded, minus the listed paragraphs of its preamble and operative part. _(read by the free session judge)_

### [x] `camera-vs19_073_001` Risoluzione n. 6-00022, ad eccezione della lettera a) del capoverso primo della parte dispositiva, SILVESTRI FRANCESCO (M5S) ed altri - Votazione Risoluzione 6_

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported approving resolution 6-00022, minus letter a) of its first operative paragraph; **Contrario** = a No vote opposed approving resolution 6-00022, minus letter a) of its first operative paragraph. _(read by the free session judge)_

### [x] `camera-vs19_072_012` Emendamento 1.4 QUARTINI ANDREA (M5S) - Votazione Emendamento 1.4 DDL n. 0977

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1.4, proposed by Andrea Quartini, to the bill delegating powers to government on policies for older people; **Contrario** = to reject amendment 1.4, leaving the bill on policies for older people unchanged. _(read by the free session judge)_

### [x] `camera-vs19_065_018` Mozione n. 1-00069, limitatamente alla parte dispositiva, come riformulata, ad eccezione del capoverso secondo, ZANELLA LUANA (AVS) ed altri - Votazione Mozione

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote approved motion 1-00069's operative part as reformulated, minus its second paragraph; **Contrario** = a No vote opposed approving motion 1-00069's operative part as reformulated, minus its second paragraph. _(read by the free session judge)_

### [x] `camera-vs19_065_015` Mozione n. 1-00067 (Nuova formulazione), limitatamente alla parte dispositiva, come riformulata, FURFARO MARCO (PD-IDP) ed altri - Votazione Mozione 1_00067

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote approved the operative part of motion 1-00067 in its new wording, as reformulated; **Contrario** = a No vote opposed approving the operative part of motion 1-00067 in its new wording, as reformulated. _(read by the free session judge)_

### [x] `camera-vs19_065_008` Mozione n. 1-00051, limitatamente alla parte dispositiva, ad eccezione dei capoversi terzo, quinto, settimo, ottavo e ventiquattresimo, come riformulato, SPORTI

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote approved motion 1-00051's operative part as reworded, minus its third, fifth, seventh, eighth and twenty-fourth paragraphs; **Contrario** = a No vote opposed approving motion 1-00051's operative part as reworded, minus its third, fifth, seventh, eighth and twenty-fourth paragraphs. _(read by the free session judge)_

### [x] `camera-vs19_057_051` Ordine del giorno n. 9/888/42, nel testo riformulato, GRIMALDI MARCO (AVS) - Votazione Ordine del giorno 9/888/42, DDL n. 0888

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt Marco Grimaldi's reworded non-binding order of the day on the decree extending deadlines for delegated legislation; **Contrario** = to reject that order of the day, so the House does not endorse it. _(read by the free session judge)_

### [x] `camera-vs19_052_001` Conversione decreto flussi migratori

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to convert the emergency decree on migration flows into law; **Contrario** = to refuse to convert the emergency decree on migration flows into law. _(read by the free session judge)_

### [x] `camera-vs19_051_036` Ordine del giorno n. 9/750/43 QUARTINI ANDREA (M5S) - Votazione Ordine del giorno 9/750/43 DDL n. 0750

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported non-binding motion 9/750/43 on the migration decree-law of 2 January 2023; the chamber rejected it; **Contrario** = a No vote opposed non-binding motion 9/750/43 on the migration decree-law of 2 January 2023. _(read by the free session judge)_

### [x] `camera-vs19_051_033` Ordine del giorno n. 9/750/40 COLUCCI ALFONSO (M5S) - Votazione Ordine del giorno 9/750/40 DDL n. 0750

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported non-binding motion 9/750/40 on the migration decree-law of 2 January 2023; the chamber rejected it; **Contrario** = a No vote opposed non-binding motion 9/750/40 on the migration decree-law of 2 January 2023. _(read by the free session judge)_

### [x] `camera-vs19_051_031` Ordine del giorno n. 9/750/37 CARMINA IDA (M5S) - Votazione Ordine del giorno 9/750/37 DDL n. 0750

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported non-binding motion 9/750/37 on the migration decree-law of 2 January 2023; the chamber rejected it; **Contrario** = a No vote opposed non-binding motion 9/750/37 on the migration decree-law of 2 January 2023. _(read by the free session judge)_

### [x] `camera-vs19_051_030` Ordine del giorno n. 9/750/36 IARIA ANTONINO (M5S) - Votazione Ordine del giorno 9/750/36 DDL n. 0750

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported non-binding motion 9/750/36 on the migration decree-law of 2 January 2023; the chamber rejected it; **Contrario** = a No vote opposed non-binding motion 9/750/36 on the migration decree-law of 2 January 2023. _(read by the free session judge)_

### [x] `camera-vs19_051_025` Ordine del giorno n. 9/750/31 RICCIARDI TONI (PD-IDP) - Votazione Ordine del giorno 9/750/31 DDL n. 0750

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported non-binding motion 9/750/31 on the migration decree-law of 2 January 2023; the chamber rejected it; **Contrario** = a No vote opposed non-binding motion 9/750/31 on the migration decree-law of 2 January 2023. _(read by the free session judge)_

### [x] `camera-vs19_051_010` Ordine del giorno n. 9/750/14 MARI FRANCESCO (AVS) - Votazione Ordine del giorno 9/750/14 DDL n. 0750

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported non-binding motion 9/750/14 on the migration decree-law of 2 January 2023; the chamber rejected it; **Contrario** = a No vote opposed non-binding motion 9/750/14 on the migration decree-law of 2 January 2023. _(read by the free session judge)_

### [x] `camera-vs19_051_009` Ordine del giorno n. 9/750/13 FRATOIANNI NICOLA (AVS) - Votazione Ordine del giorno 9/750/13 DDL n. 0750

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported non-binding motion 9/750/13 on the migration decree-law of 2 January 2023; the chamber rejected it; **Contrario** = a No vote opposed non-binding motion 9/750/13 on the migration decree-law of 2 January 2023. _(read by the free session judge)_

### [x] `camera-vs19_051_007` Ordine del giorno n. 9/750/11 EVI ELEONORA (AVS) - Votazione Ordine del giorno 9/750/11 DDL n. 0750

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported non-binding motion 9/750/11 on the migration decree-law of 2 January 2023; the chamber rejected it; **Contrario** = a No vote opposed non-binding motion 9/750/11 on the migration decree-law of 2 January 2023. _(read by the free session judge)_

### [x] `camera-vs19_051_006` Ordine del giorno n. 9/750/10 GHIRRA FRANCESCA (AVS) - Votazione Ordine del giorno 9/750/10 DDL n. 0750

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported non-binding motion 9/750/10 on the migration decree-law of 2 January 2023; the chamber rejected it; **Contrario** = a No vote opposed non-binding motion 9/750/10 on the migration decree-law of 2 January 2023. _(read by the free session judge)_

### [x] `camera-vs19_051_002` Ordine del giorno n. 9/750/5 D'ALESSIO ANTONIO (AIV-RE) - Votazione Ordine del giorno 9/750/5 DDL n. 0750

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported non-binding motion 9/750/5 on the migration decree-law of 2 January 2023; the chamber rejected it; **Contrario** = a No vote opposed non-binding motion 9/750/5 on the migration decree-law of 2 January 2023. _(read by the free session judge)_

### [x] `camera-vs19_051_001` Ordine del giorno n. 9/750/4 FARAONE DAVIDE (AIV-RE) - Votazione Ordine del giorno 9/750/4 DDL n. 0750

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt Davide Faraone's non-binding order of the day on the decree-law on managing migration flows; **Contrario** = to reject that order of the day, so the House does not endorse it. _(read by the free session judge)_

### [x] `camera-vs19_046_004` Emendamento 1.101 GIACHETTI ROBERTO (AIV-RE) - Votazione Emendamento 1.101 PDL n. 0303

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1.101 to the text “Istituzione di una Commissione parlamentare di inchiesta sul fenomeno delle mafie e sulle…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_046_003` Emendamento 1.100 PROVENZANO GIUSEPPE (PD-IDP) - Votazione Emendamento 1.100 PDL n. 0303

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = to adopt amendment 1.100 to the text “Istituzione di una Commissione parlamentare di inchiesta sul fenomeno delle mafie e sulle…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_042_021` Ordine del giorno n. 9/640 e ABB./2, come riformulato, ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/640 e ABB./2, PDL n. 0640

- Favorevole -2 / Contrario +2; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote adopted a non-binding motion on the bill setting up a parliamentary inquiry into femicide and all gender-based violence; **Contrario** = a No vote opposed adopting that non-binding motion on the femicide inquiry bill. _(read by the free session judge)_

### [x] `camera-vs19_039_018` Risoluzione n. 6-00019, limitatamente al capoverso quindicesimo della parte dispositiva, SILVESTRI FRANCESCO (M5S) ed altri - Votazione Risoluzione 6_00019

- Favorevole -1 / Contrario +1; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported approving only the fifteenth operative paragraph of resolution 6-00019; **Contrario** = a No vote opposed approving only the fifteenth operative paragraph of resolution 6-00019. _(read by the free session judge)_

### [x] `camera-vs19_027_045` Ordine del giorno n. 9/643-BIS/40 BOLDRINI LAURA (PD-IDP) - Votazione Ordine del giorno 9/643-BIS/40 DDL n. 0643-bis

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29
- Meaning: **Favorevole** = a Yes vote supported non-binding motion 9/643-BIS/40 on the 2023 state budget and the 2023 to 2025 budget plan; the chamber rejected it; **Contrario** = a No vote opposed non-binding motion 9/643-BIS/40 on the 2023 state budget and the 2023 to 2025 budget plan. _(read by the free session judge)_

### [x] `camera-vs19_024_006` Risoluzione n. 6-00009, come riformulata, RICHETTI MATTEO (AIV-RE) ed altri - Votazione Risoluzione 6_00009

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_024_001` Risoluzione n. 6-00007 FOTI TOMMASO (FDI), MOLINARI RICCARDO (LEGA), CATTANEO ALESSANDRO (FI-PPE), LUPI MAURIZIO (NM-M) ed altri - Votazione Risoluzione 6_00007

- out of play: Migration (area 11) is never scored.; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_013_002` Mozione n. 1-00005 (Ulteriore nuova formulazione) POLIDORI CATIA (FI-PPE), VARCHI MARIA CAROLINA (FDI), SERRACCHIANI DEBORA (PD-IDP), BISA INGRID (LEGA), RICHET

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

### [x] `camera-vs19_013_001` Mozione n. 1-00004 ASCARI STEFANIA (M5S) ed altri - Votazione Mozione 1_00004

- out of play: Not placeable: Outside CitizenGO's settled positions, or no direction on our issues (text read: housing, health, budget, Ukraine, justice, violence against women, family-benefit design, or a technical; confirmed by Christopher Joyce on 2026-10-29

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `camera-vs19_759_001` 2026-12-10 RIS 6-309 NO CPV 1 E 21 DISP
- `camera-vs19_743_062` 2026-11-11 ODG 9/3121-A/29 - Votazione Ordine del giorno 9/3121-A/29
- `camera-vs19_743_057` 2026-11-11 ODG 9/3121-A/23 - Votazione Ordine del giorno 9/3121-A/23
- `camera-vs19_743_053` 2026-11-11 ODG 9/3121-A/17 - Votazione Ordine del giorno 9/3121-A/17
- `camera-vs19_743_025` 2026-11-11 EM 4.3 - Votazione
- `camera-vs19_743_024` 2026-11-11 EM 4.2 - Votazione
- `camera-vs19_676_001` 2026-06-16 DDL 2947 - EM 1.2 - Votazione
- `camera-vs19_581_063` 2025-12-10 ART AGG 5.021 - Votazione
- `camera-vs19_568_056` 2025-11-18 ART AGG 7.01000 - Votazione
- `camera-vs19_568_050` 2025-11-18 EM 7.4, 7.5 - Votazione
- `camera-vs19_568_048` 2025-11-18 ART AGG 6.01 - Votazione
- `camera-vs19_568_047` 2025-11-18 ART AGG 5.07 - Votazione
- `camera-vs19_568_045` 2025-11-18 ART AGG 5.05 - Votazione
- `camera-vs19_568_044` 2025-11-18 ART AGG 5.02 - Votazione
- `camera-vs19_568_036` 2025-11-18 EM 5.1, 5.2 - Votazione
- `camera-vs19_568_035` 2025-11-18 ART AGG 4.01, 4.02, 4.03 - Votazione
- `camera-vs19_568_026` 2025-11-18 EM 3.1 - Votazione
- `camera-vs19_568_025` 2025-11-18 ART AGG 2.02 - Votazione
- `camera-vs19_568_024` 2025-11-18 ART AGG 2.01 - Votazione
- `camera-vs19_568_013` 2025-11-18 EM 2.2 - Votazione
- `camera-vs19_568_003` 2025-11-18 EM 1.5 - Votazione
- `camera-vs19_515_032` 2025-07-22 ART AGG 8.03, 8.04 - Votazione
- `camera-vs19_482_067` 2025-05-20 ART AGG 1-TER.01002 - Votazione
- `camera-vs19_482_058` 2025-05-20 ART AGG 1.065 - Votazione
- `camera-vs19_482_004` 2025-05-20 EM 1.2 - Votazione
- `camera-vs19_482_003` 2025-05-20 EM 1.1016 - Votazione
- `camera-vs19_481_001` 2025-05-15 DDL 2329-A - ODG N 1 - Votazione Ordine del giorno
- `camera-vs19_387_070` 2024-11-26 ODG 9/2088-A/R/73 DONNO LEONARDO (M5S) - Votazione Ordine del giorno 9/2088-A-R/73 DDL n. 2088
- `camera-vs19_345_082` 2024-09-12 Dichiarazione di urgenza della proposta di legge n. 617: Modifiche alla legge 5 febbraio 1992, n. 91, recante 
- `camera-vs19_344_045` 2024-09-11 Articolo aggiuntivo 9.01000 ZANELLA LUANA (AVS) - Votazione Emendamento 9.01000 DDL n. 1660
- `camera-vs19_344_033` 2024-09-11 Emendamento 9.1002 MAGI RICCARDO (M-+EUR) - Votazione Emendamento 9.1002 DDL n. 1660
- `camera-vs19_344_032` 2024-09-11 Emendamento 9.1011 BOSCHI MARIA ELENA (IVICRE) - Votazione Emendamento 9.1011 DDL n. 1660
- `camera-vs19_232_041` 2024-01-24 Articolo aggiuntivo 5.02 ROSATO ETTORE (APERRE) - Votazione Emendamento 5.02 DDL n. 1620
- `senato-18-315-2` 2021-04-14 Mozioni su concessione cittadinanza italiana a Patrick Zaki e iniziative per la sua liberazione.ODG G1, Verduc
- `camera-vs18_440_007` 2020-12-09 Conversione in legge del decreto-legge 21 ottobre 2020, n. 130, recante disposizioni urgenti in materia di imm
- `camera-vs18_146_050` 2019-03-21 Conversione in legge, con modificazioni, del decreto-legge 28 gennaio 2019, n. 4, recante disposizioni urgenti
- `camera-vs18_092_056` 2018-11-28 Conversione in legge, con modificazioni, del decreto-legge 4 ottobre 2018, n. 113, recante disposizioni urgent
- `camera-vs17_726_015` 2017-01-18 Moz. Rampelli e a. n. 1-1471 pII: iniziative in materia di gestione dei flussi migratori, anche alla luce di r
- `camera-vs17_726_014` 2017-01-18 Moz. Rampelli e a. n. 1-1471 pI: iniziative in materia di gestione dei flussi migratori, anche alla luce di re
- `camera-vs17_726_011` 2017-01-18 Moz. Dieni e a. n. 1-1469 pII: iniziative in materia di gestione dei flussi migratori, anche alla luce di rece
- `camera-vs17_726_010` 2017-01-18 Moz. Dieni e a. n. 1-1469 pI: iniziative in materia di gestione dei flussi migratori, anche alla luce di recen
- `camera-vs17_726_009` 2017-01-18 Moz.Santerini e a. 1-1468 n.f. pII: iniziative in materia di gestione dei flussi migratori, anche alla luce di
- `camera-vs17_726_008` 2017-01-18 Moz. Santerini e a. 1-1468 n.f. pI: iniziative in materia di gestione dei flussi migratori, anche alla luce di
- `camera-vs17_726_005` 2017-01-18 Moz. Altieri e a. n. 1-1466 pII: iniziative in materia di gestione dei flussi migratori, anche alla luce di re
- `camera-vs17_726_004` 2017-01-18 Moz. Altieri e a. n.1-1466 pI rif.: iniziative in materia di gestione dei flussi migratori, anche alla luce di
- `camera-vs17_726_003` 2017-01-18 Moz. Palazzotto e a. n. 1-1465 pII: iniziative in materia di gestione dei flussi migratori, anche alla luce di
- `camera-vs17_726_002` 2017-01-18 Moz. Palazzotto e a. n. 1-1465 pI: iniziative in materia di gestione dei flussi migratori, anche alla luce di 
- `camera-vs17_726_001` 2017-01-18 Moz. Fedriga e a. n. 1-1231: iniziative in materia di gestione dei flussi migratori, anche alla luce di recent
- `senato-17-708-9` 2016-10-25 Mozioni in materia di immigrazione. Mozione 1-00668 (t. 2), Finocchiaro e altri
- `senato-17-708-8` 2016-10-25 Mozioni in materia di immigrazione. Mozione 1-00667 (2a p.),Petraglia e altri
- `senato-17-708-7` 2016-10-25 Mozioni in materia di immigrazione. Mozione 1-00667 (1a p.),Petraglia e altri
- `senato-17-708-6` 2016-10-25 Mozioni in materia di immigrazione. Mozione 1-00664 (t. 3), Bertorotta e altri
- `senato-17-708-5` 2016-10-25 Mozioni in materia di immigrazione. Mozione 1-00663 (t. 2), Orellana e altri
- `senato-17-708-4` 2016-10-25 Mozioni in materia di immigrazione. Mozione 1-00662 (t. 2), Barani e altri
- `senato-17-708-3` 2016-10-25 Mozioni in materia di immigrazione. Mozione 1-00661, Arrigoni e altri
- `senato-17-708-2` 2016-10-25 Mozioni in materia di immigrazione. Mozione 1-00627, Paolo Romani e altri
- `senato-17-708-10` 2016-10-25 Mozioni in materia di immigrazione. Mozione 1-00670, Giovanni Mauro e altri
- `camera-vs17_685_025` 2016-10-04 Moz. Lorefice e a. 1-1342: iniziative in relazione al centro di accoglienza per richiedenti asilo di Mineo
- `camera-vs17_512_085` 2015-10-28 Moz. Marotta e a. n. 1-1039: iniziative volte all’istituzione presso i tribunali ordinari di sezioni specializ
- `camera-vs17_512_084` 2015-10-28 Moz. Fiano e a. n. 1-1035: iniziative volte all’istituzione presso i tribunali ordinari di sezioni specializza
- `camera-vs17_512_083` 2015-10-28 Moz. Brescia e a. n. 1-1033: iniziative volte all’istituzione presso i tribunali ordinari di sezioni specializ
- `camera-vs17_512_082` 2015-10-28 Moz. Ravetto e a. n. 1-989: iniziative volte all’istituzione presso i tribunali ordinari di sezioni specializz
- `camera-vs17_511_024` 2015-10-27 Moz. Sberna e a. 1-1038 rif.: Iniziative per rafforzare la cooperazione allo sviluppo a favore dei Paesi afric
- `camera-vs17_511_021` 2015-10-27 Moz. Guidesi e a. 1-1028: Iniziative per rafforzare la cooperazione allo sviluppo a favore dei Paesi africani,
- `camera-vs17_511_020` 2015-10-27 Moz. Vargiu e a. 1-1027 rif.: Iniziative per rafforzare la cooperazione allo sviluppo a favore dei Paesi afric
- `camera-vs17_511_016` 2015-10-27 Moz. Alli e a. 1-956 n.f.: Iniziative per rafforzare la cooperazione allo sviluppo a favore dei Paesi africani
- `camera-vs17_352_008` 2014-12-18 Moz. Rampelli e a 1-654: Iniziative in materia di diritti dei richiedenti asilo e dei rifugiati, con particola
- `camera-vs17_352_007` 2014-12-18 Moz. Brunetta e a 1-619 rif.: Iniziative in materia di diritti dei richiedenti asilo e dei rifugiati, con part
- `camera-vs17_352_006` 2014-12-18 Moz. Bragantini M. e a 1-618: Iniziative in materia di diritti dei richiedenti asilo e dei rifugiati, con part
- `camera-vs17_352_005` 2014-12-18 Moz. Bianchi D. e a 1-617 rif.: Iniziative in materia di diritti dei richiedenti asilo e dei rifugiati, con pa
- `camera-vs17_352_004` 2014-12-18 Moz. Palazzotto e a 1-616 n.f.rif.: Iniziative in materia di diritti dei richiedenti asilo e dei rifugiati, co
- `camera-vs17_352_003` 2014-12-18 Moz. Di Stefano M. e a 1-605 rif.: Iniziative in materia di diritti dei richiedenti asilo e dei rifugiati, con
- `camera-vs17_352_002` 2014-12-18 Moz. Santerini e a 1-604 rif.: Iniziative in materia di diritti dei richiedenti asilo e dei rifugiati, con par
- `camera-vs17_352_001` 2014-12-18 Moz. Nicoletti e a 1-603 rif.: Iniziative in materia di diritti dei richiedenti asilo e dei rifugiati, con par
- `camera-vs16_572_011` 2012-01-18 Moz. Amici e a 1-811: Cooperazione con il Governo libico per la gestione dei flussi migratori originati dalla 
- `camera-vs16_572_009` 2012-01-18 Moz. Cicchitto e a 1-806: Cooperazione con il Governo libico per la gestione dei flussi migratori originati da
- `camera-vs16_572_008` 2012-01-18 Moz. Orlando L. e a 1-805: Cooperazione con il Governo libico per la gestione dei flussi migratori originati d
- `camera-vs16_572_007` 2012-01-18 Moz. Reguzzoni e a 1-803: Cooperazione con il Governo libico per la gestione dei flussi migratori originati da
- `senato-16-575-2` 2011-06-29 Mozione 1-00443 (testo corretto), Pardi e altri, sui flussi migratori dal Nord Africa
- `senato-16-575-1` 2011-06-29 Mozione 1-00408, Finocchiaro e altri, sui flussi migratori dal Nord Africa
- `camera-vs16_251_004` 2009-11-24 Moz. Cicchito, Cota ed a. n.1-275: Iniziative in materia di contrasto dell’immigrazione clandestina e per assi
- `camera-vs16_251_002` 2009-11-24 Moz. Di Pietro ed a. n.1-230: Iniziative in materia di contrasto dell’immigrazione clandestina e per assicurar
- `camera-vs16_251_001` 2009-11-24 Moz. Soro ed a. n.1-260: Iniziative in materia di contrasto dell’immigrazione clandestina e per assicurare il 

## Bill directions on file (inputs to the drafts; they place nobody)

- `19/S.165` with: Amends article 1 of the Civil Code to give the conceived child legal capacity (capacità giuridica del concepito). (draft)
- `19/S.171` with: Istituzione della Giornata della vita nascente: a national day for unborn life. (draft)
- `19/C.2064` against: Amends Law 194/1978 on choice and access to abortion (Sportiello, M5S, 2024). (draft)
- `19/C.1825` against: Constitutional bill (Sportiello): a right to abortion in article 32 of the Constitution. (draft)
- `19/S.1597` against: Disposizioni in materia di aiuto medico alla morte volontaria: a popular-initiative bill, presented 15 July 2025, in committee. 'Aiuto medico' is a phrase the first draft of the terms missed. (draft)
- `19/S.104` against: Morte volontaria medicalmente assistita (Bazoli and others), in committee since the start of the legislature. (draft)
- `19/C.2575` with: Appropriatezza prescrittiva dei farmaci per la disforia di genere: the government bill (Schillaci, Roccella) on puberty-blocking drugs for minors, presented 11 August 2025, in committee. (confirmed)
- `19/C.401` against: Discrimination and violence on grounds of sex, gender, sexual orientation and gender identity (Zan and others): the ddl Zan re-presented, with its speech implications. (draft)
- `19/C.402` against: Ban on conversion therapy for minors (Zan): terapie volte alla conversione dell'orientamento sessuale. (confirmed)
- `19/C.2423` with: Consenso informato in ambito scolastico: parents' prior consent to sex and relationships education in schools, the government bill (Valditara). Camera reading, approved. (draft)
- `19/S.1735` with: The same bill at the Senate, presented 4 December 2025; the Senate's record says 'appr. definit. Legge'. (draft)
- `19/C.1885` with: Bans curriculum objectives founded on 'teorie del gender' (Ravetto and others). Assigned, not examined. (draft)
- `19/C.887` with: Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023. Its title names only article 12 of Law 40/2004. (draft)
- `19/S.824` with: The same bill at the Senate; became law ('appr. definit. Legge'). (draft)
- `19/S.130` against: Marriage and civil union for all, with parentage for same-sex couples (Maiorino and others). (draft)

