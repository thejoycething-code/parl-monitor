# Italy 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for it in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc it --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc it --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/it_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 2 proposed, 13 procedural (evidence only), 149 need reading, 106 confirmed (106 automatically). 295 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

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

- `camera-vs19_727_035` 2026-10-14 RIS 6-300 - Votazione Risoluzione 6_00300 [other]: The kind of vote could not be read from its wording ('RIS 6-300 - Votazione Risoluzione 6_00300'): read the question put, then write yea/nay.
- `camera-vs19_718_018` 2026-10-01 ODG 9/3118/10 - Votazione Ordine del giorno 9/3118/10 [amendment]: An amendment, an article or one point ('ODG 9/3118/10 - Votazione Ordine del giorno 9/3118/10'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 7 agosto 2026, n. 143, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_704_037` 2026-08-05 ODG 9/3053/40 - Votazione Ordine del giorno 9/3053/40 [amendment]: An amendment, an article or one point ('ODG 9/3053/40 - Votazione Ordine del giorno 9/3053/40'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge del decreto-legge 12 giugno 2026, n. 100, recante misure urgenti in…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_687_024` 2026-07-08 EM 1.33 - Votazione [amendment]: An amendment, an article or one point ('EM 1.33 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1 to the text “Disposizioni in materia di giovani e servizio civile universale e deleghe al Governo per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_687_023` 2026-07-08 EM 1.32 - Votazione [amendment]: An amendment, an article or one point ('EM 1.32 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1 to the text “Disposizioni in materia di giovani e servizio civile universale e deleghe al Governo per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_687_022` 2026-07-08 EM 1.31 - Votazione [amendment]: An amendment, an article or one point ('EM 1.31 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1 to the text “Disposizioni in materia di giovani e servizio civile universale e deleghe al Governo per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_687_021` 2026-07-08 EM 1.30 - Votazione [amendment]: An amendment, an article or one point ('EM 1.30 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1 to the text “Disposizioni in materia di giovani e servizio civile universale e deleghe al Governo per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_687_020` 2026-07-08 EM 1.29 - Votazione [amendment]: An amendment, an article or one point ('EM 1.29 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1 to the text “Disposizioni in materia di giovani e servizio civile universale e deleghe al Governo per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_687_019` 2026-07-08 EM 1.28 - Votazione [amendment]: An amendment, an article or one point ('EM 1.28 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1 to the text “Disposizioni in materia di giovani e servizio civile universale e deleghe al Governo per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_687_018` 2026-07-08 EM 1.27 - Votazione [amendment]: An amendment, an article or one point ('EM 1.27 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1 to the text “Disposizioni in materia di giovani e servizio civile universale e deleghe al Governo per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_687_017` 2026-07-08 EM 1.26 - Votazione [amendment]: An amendment, an article or one point ('EM 1.26 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1 to the text “Disposizioni in materia di giovani e servizio civile universale e deleghe al Governo per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_687_016` 2026-07-08 EM 1.25 - Votazione [amendment]: An amendment, an article or one point ('EM 1.25 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1 to the text “Disposizioni in materia di giovani e servizio civile universale e deleghe al Governo per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_683_009` 2026-06-30 MOZ 1-586 - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-586 - Votazione'): read the question put, then write yea/nay.
- `senato-19-424-11` 2026-06-04 Em. 2.0.104, Maiorino e altri [amendment]: An amendment, an article or one point ('Em. 2.0.104, Maiorino e altri'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Off the bill's subject; may be better not_scored. (text: https://github.com/SenatoDellaRepubblica/AkomaNtosoBulkData/blob/master/Leg19/Atto00059761/emend/01503375-em.akn.xml)
  - Meaning: **Favorevole** = adopted amendment 2.0.104 to the school informed-consent bill, an opposition amendment adding new text after article 2; **Contrario** = rejected that amendment, leaving the school informed-consent bill as drafted. _(read by the free session judge)_
- `senato-19-424-10` 2026-06-04 Em. 2.0.2 (1a parte) , D'Elia e altri [amendment]: An amendment, an article or one point ('Em. 2.0.2 (1a parte) , D'Elia e altri'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Split vote (1st part only). (text: https://github.com/SenatoDellaRepubblica/AkomaNtosoBulkData/blob/master/Leg19/Atto00059761/emend/01503336-em.akn.xml)
  - Meaning: **Favorevole** = adopted the first part of amendment 2.0.2 to the school informed-consent bill, an opposition amendment adding new text after article 2; **Contrario** = rejected that amendment, leaving the school informed-consent bill as drafted. _(read by the free session judge)_
- `camera-vs19_666_041` 2026-05-27 ODG 9/632-A E ABB/6 - Votazione Ordine del giorno 9/632-A E ABB/6 [amendment]: An amendment, an article or one point ('ODG 9/632-A E ABB/6 - Votazione Ordine del giorno 9/632-A E ABB/6'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Modifiche al codice di cui al decreto legislativo 30 giugno 2003, n. 196, in materia di…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_666_040` 2026-05-27 ODG 9/632-A E ABB/5 - Votazione Ordine del giorno 9/632-A E ABB/5 [amendment]: An amendment, an article or one point ('ODG 9/632-A E ABB/5 - Votazione Ordine del giorno 9/632-A E ABB/5'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Modifiche al codice di cui al decreto legislativo 30 giugno 2003, n. 196, in materia di…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_648_118` 2026-04-22 ODG 9/2886/143 - Votazione Ordine del giorno 9/2886/143 [amendment]: An amendment, an article or one point ('ODG 9/2886/143 - Votazione Ordine del giorno 9/2886/143'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 24 febbraio 2026, n. 23…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_648_106` 2026-04-22 ODG 9/2886/126 - Votazione Ordine del giorno 9/2886/126 [amendment]: An amendment, an article or one point ('ODG 9/2886/126 - Votazione Ordine del giorno 9/2886/126'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 24 febbraio 2026, n. 23…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_648_104` 2026-04-22 ODG 9/2886/124 - Votazione Ordine del giorno 9/2886/124 [amendment]: An amendment, an article or one point ('ODG 9/2886/124 - Votazione Ordine del giorno 9/2886/124'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 24 febbraio 2026, n. 23…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_648_007` 2026-04-22 ODG 9/2886/9 - Votazione Ordine del giorno 9/2886/9 [amendment]: An amendment, an article or one point ('ODG 9/2886/9 - Votazione Ordine del giorno 9/2886/9'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 24 febbraio 2026, n. 23…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_641_005` 2026-04-09 ODG 9/2807-A/8 - Votazione Ordine del giorno 9/2807-A/8 [amendment]: An amendment, an article or one point ('ODG 9/2807-A/8 - Votazione Ordine del giorno 9/2807-A/8'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 19 febbraio 2026, n. 19…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_626_001` 2026-03-04 MOZ 1-545 NF - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-545 NF - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_620_009` 2026-02-23 ODG 9/2753-A/21 - Votazione Ordine del giorno 9/2753-A/21 [amendment]: An amendment, an article or one point ('ODG 9/2753-A/21 - Votazione Ordine del giorno 9/2753-A/21'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 31 dicembre 2025, n. 200…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_618_004` 2026-02-18 MOZ 1-542 NF RIF NO CPV 11 DISP - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-542 NF RIF NO CPV 11 DISP - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_618_002` 2026-02-18 MOZ 1-518 NF RIF CPV 2,3,8,13 DISP - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-518 NF RIF CPV 2,3,8,13 DISP - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_618_001` 2026-02-18 MOZ 1-518 NF RIF NO C 2,3,6,8,13 DI - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-518 NF RIF NO C 2,3,6,8,13 DI - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_599_038` 2026-01-22 EM 4.1000 - Votazione [amendment]: An amendment, an article or one point ('EM 4.1000 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 4 to the text “Delega al Governo per il sostegno delle attività educative e ricreative non formali”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_598_009` 2026-01-21 RIS 6-234 - Votazione Risoluzione 6_00234 [other]: The kind of vote could not be read from its wording ('RIS 6-234 - Votazione Risoluzione 6_00234'): read the question put, then write yea/nay.
- `camera-vs19_598_002` 2026-01-21 RIS 6-229 NO CPV 9, 10, 11, 20 DISP - Votazione Risoluzione 6_00229 [other]: The kind of vote could not be read from its wording ('RIS 6-229 NO CPV 9, 10, 11, 20 DISP - Votazione Risoluzione 6_00229'): read the question put, then write yea/nay.
- `camera-vs19_589_097` 2025-12-29 ODG 9/2750/141 - Votazione Ordine del giorno 9/2750/141 [amendment]: An amendment, an article or one point ('ODG 9/2750/141 - Votazione Ordine del giorno 9/2750/141'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Bilancio di previsione dello Stato per l'anno finanziario 2026 e bilancio pluriennale per…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_582_009` 2025-12-11 MOZ 1-526 RIF NO CPV 12 DIS, 6,16 P - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-526 RIF NO CPV 12 DIS, 6,16 P - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_582_004` 2025-12-11 MOZ 1-529 - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-529 - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_582_002` 2025-12-11 MOZ 1-524 - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-524 - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_582_001` 2025-12-11 MOZ 1-519 NF - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-519 NF - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_580_034` 2025-12-09 EM 1.199 - Votazione [amendment]: An amendment, an article or one point ('EM 1.199 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1 to the text “Legge annuale per il mercato e la concorrenza per il 2025”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_577_087` 2025-12-03 ODG 9/2574-A/3 - Votazione Ordine del giorno 9/2574-A/3 [amendment]: An amendment, an article or one point ('ODG 9/2574-A/3 - Votazione Ordine del giorno 9/2574-A/3'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Delega al Governo per il recepimento delle direttive europee e l'attuazione di altri atti…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_577_085` 2025-12-03 ODG 9/2574-A/1 - Votazione Ordine del giorno 9/2574-A/1 [amendment]: An amendment, an article or one point ('ODG 9/2574-A/1 - Votazione Ordine del giorno 9/2574-A/1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Delega al Governo per il recepimento delle direttive europee e l'attuazione di altri atti…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_576_030` 2025-12-02 ODG 9/2423-A E ABB/12 - Votazione Ordine del giorno 9/2423-A E ABB/12 [amendment]: An amendment, an article or one point ('ODG 9/2423-A E ABB/12 - Votazione Ordine del giorno 9/2423-A E ABB/12'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Check (text: https://www.camera.it/leg19/410?idSeduta=0576&tipo=documenti_seduta)
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_576_003` 2025-12-02 EM 1.145 - Votazione [amendment]: An amendment, an article or one point ('EM 1.145 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Check (text: https://www.camera.it/leg19/410?idSeduta=0576&tipo=documenti_seduta)
  - Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_571_044` 2025-11-25 ODG 9/2528/25 - Votazione Ordine del giorno 9/2528/25 [amendment]: An amendment, an article or one point ('ODG 9/2528/25 - Votazione Ordine del giorno 9/2528/25'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Introduzione del delitto di femminicidio e altri interventi normativi per il contrasto…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_571_042` 2025-11-25 ODG 9/2528/23 - Votazione Ordine del giorno 9/2528/23 [amendment]: An amendment, an article or one point ('ODG 9/2528/23 - Votazione Ordine del giorno 9/2528/23'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Introduzione del delitto di femminicidio e altri interventi normativi per il contrasto…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_571_036` 2025-11-25 ODG 9/2528/16 - Votazione Ordine del giorno 9/2528/16 [amendment]: An amendment, an article or one point ('ODG 9/2528/16 - Votazione Ordine del giorno 9/2528/16'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Introduzione del delitto di femminicidio e altri interventi normativi per il contrasto…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_571_035` 2025-11-25 ODG 9/2528/12 - Votazione Ordine del giorno 9/2528/12 [amendment]: An amendment, an article or one point ('ODG 9/2528/12 - Votazione Ordine del giorno 9/2528/12'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Introduzione del delitto di femminicidio e altri interventi normativi per il contrasto…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_571_033` 2025-11-25 ODG 9/2528/7 - Votazione Ordine del giorno 9/2528/7 [amendment]: An amendment, an article or one point ('ODG 9/2528/7 - Votazione Ordine del giorno 9/2528/7'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Introduzione del delitto di femminicidio e altri interventi normativi per il contrasto…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_571_032` 2025-11-25 ODG 9/2528/4 - Votazione Ordine del giorno 9/2528/4 [amendment]: An amendment, an article or one point ('ODG 9/2528/4 - Votazione Ordine del giorno 9/2528/4'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Introduzione del delitto di femminicidio e altri interventi normativi per il contrasto…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_571_015` 2025-11-25 EM 4.1000 - Votazione [amendment]: An amendment, an article or one point ('EM 4.1000 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 4 to the text “Introduzione del delitto di femminicidio e altri interventi normativi per il contrasto…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_571_007` 2025-11-25 EM 2.4 - Votazione [amendment]: An amendment, an article or one point ('EM 2.4 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 2 to the text “Introduzione del delitto di femminicidio e altri interventi normativi per il contrasto…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_569_002` 2025-11-19 ODG 9/1693-A/4 - Votazione Ordine del giorno 9/1693-A/4 [amendment]: An amendment, an article or one point ('ODG 9/1693-A/4 - Votazione Ordine del giorno 9/1693-A/4'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Modifica dell'articolo 609-bis del codice penale in materia di violenza sessuale e di…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_569_001` 2025-11-19 PDL 1693-A - ODG 9/1693-A/1 - Votazione Ordine del giorno 9/1693-A/1 [amendment]: An amendment, an article or one point ('PDL 1693-A - ODG 9/1693-A/1 - Votazione Ordine del giorno 9/1693-A/1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Modifica dell'articolo 609-bis del codice penale in materia di violenza sessuale e di…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_555_107` 2025-10-29 EM 19.9, 19.10 - Votazione [amendment]: An amendment, an article or one point ('EM 19.9, 19.10 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 19 to the text “Misure per la semplificazione normativa e il miglioramento della qualità della normazione…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_555_104` 2025-10-29 EM 19.5 - Votazione [amendment]: An amendment, an article or one point ('EM 19.5 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 19 to the text “Misure per la semplificazione normativa e il miglioramento della qualità della normazione…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_548_001` 2025-10-15 Mozione n. 1-00498 SCHLEIN ELLY (PD-IDP), FRATOIANNI NICOLA (AVS), BOSCHI MARIA ELENA (IVICRE), MAGI RICCARDO  [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00498 SCHLEIN ELLY (PD-IDP), FRATOIANNI NICOLA (AVS), BOSCHI MARIA ELENA (IVICRE), MAGI RICCARDO (M-+EUR) e'): read the question put, then write yea/nay.
- `camera-vs19_519_035` 2025-07-29 ODG 9/2526/7 - Votazione Ordine del giorno 9/2526/7 [amendment]: An amendment, an article or one point ('ODG 9/2526/7 - Votazione Ordine del giorno 9/2526/7'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 24 giugno 2025, n. 90, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_498_194` 2025-06-24 SUBEM 0.19.200.4 - Votazione [other]: The kind of vote could not be read from its wording ('SUBEM 0.19.200.4 - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_498_050` 2025-06-24 EM 7.2 - Votazione [amendment]: An amendment, an article or one point ('EM 7.2 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 7 to the text “Disposizioni e deleghe al Governo in materia di intelligenza artificiale”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_498_002` 2025-06-24 EM 1.2 - Votazione [amendment]: An amendment, an article or one point ('EM 1.2 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1 to the text “Disposizioni e deleghe al Governo in materia di intelligenza artificiale”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_495_011` 2025-06-17 MOZ 1-457 - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-457 - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_491_134` 2025-06-11 ODG 9/2280/6 - Votazione Ordine del giorno 9/2280/6 [amendment]: An amendment, an article or one point ('ODG 9/2280/6 - Votazione Ordine del giorno 9/2280/6'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Delega al Governo per il recepimento delle direttive europee e l'attuazione di altri atti…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_489_025` 2025-06-03 ODG 9/2420/43 - Votazione Ordine del giorno 9/2420/43 [amendment]: An amendment, an article or one point ('ODG 9/2420/43 - Votazione Ordine del giorno 9/2420/43'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 7 aprile 2025, n. 45, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_489_004` 2025-06-03 ODG 9/2420/5 - Votazione Ordine del giorno 9/2420/5 [amendment]: An amendment, an article or one point ('ODG 9/2420/5 - Votazione Ordine del giorno 9/2420/5'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 7 aprile 2025, n. 45, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_489_002` 2025-06-03 ODG 9/2420/3 - Votazione Ordine del giorno 9/2420/3 [amendment]: An amendment, an article or one point ('ODG 9/2420/3 - Votazione Ordine del giorno 9/2420/3'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 7 aprile 2025, n. 45, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_487_077` 2025-05-28 ODG 9/2355/107 - Votazione Ordine del giorno 9/2355/107 [amendment]: An amendment, an article or one point ('ODG 9/2355/107 - Votazione Ordine del giorno 9/2355/107'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge del decreto-legge 11 aprile 2025, n. 48, recante disposizioni…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_487_042` 2025-05-28 ODG 9/2355/71 - Votazione Ordine del giorno 9/2355/71 [amendment]: An amendment, an article or one point ('ODG 9/2355/71 - Votazione Ordine del giorno 9/2355/71'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge del decreto-legge 11 aprile 2025, n. 48, recante disposizioni…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_487_033` 2025-05-28 ODG 9/2355/59 - Votazione Ordine del giorno 9/2355/59 [amendment]: An amendment, an article or one point ('ODG 9/2355/59 - Votazione Ordine del giorno 9/2355/59'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge del decreto-legge 11 aprile 2025, n. 48, recante disposizioni…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_475_012` 2025-05-06 Mozione n. 1-00403 (Nuova formulazione) BONAFE' SIMONA (PD-IDP) ed altri - Votazione Mozione 1_00403 [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00403 (Nuova formulazione) BONAFE' SIMONA (PD-IDP) ed altri - Votazione Mozione 1_00403'): read the question put, then write yea/nay.
- `camera-vs19_452_003` 2025-03-20 Mozione n. 1-00407, ad eccezione del capoverso quattordicesimo della parte dispositiva, D'ORSO VALENTINA (M5S) [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00407, ad eccezione del capoverso quattordicesimo della parte dispositiva, D'ORSO VALENTINA (M5S) ed altri '): read the question put, then write yea/nay.
- `camera-vs19_450_078` 2025-03-19 Ordine del giorno n. 9/2084/20 DI BIASE MICHELA (PD-IDP) - Votazione Ordine del giorno 9/2084/20 PDL n. 2084 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/2084/20 DI BIASE MICHELA (PD-IDP) - Votazione Ordine del giorno 9/2084/20 PDL n. 2084'): which side is ours depends on its text, which the store does not hol
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Modifiche alla disciplina in materia di durata delle operazioni di intercettazione”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_426_034` 2025-02-11 Mozione n. 1-00391, ad eccezione dei capoversi terzo, sesto e decimo della parte dispositiva, BENZONI FABRIZIO [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00391, ad eccezione dei capoversi terzo, sesto e decimo della parte dispositiva, BENZONI FABRIZIO (APERRE) '): read the question put, then write yea/nay.
- `camera-vs19_422_013` 2025-02-05 Ordine del giorno n. 9/2183/76 CARAMIELLO ALESSANDRO (M5S) - Votazione Ordine del giorno 9/2183/76 DDL n. 2183 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/2183/76 CARAMIELLO ALESSANDRO (M5S) - Votazione Ordine del giorno 9/2183/76 DDL n. 2183'): which side is ours depends on its text, which the store does not h
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 27 dicembre 2024, n. 201…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_414_029` 2025-01-22 Risoluzione n. 6-00158, limitatamente al capoverso trentesimo della parte dispositiva, D'ORSO VALENTINA (M5S)  [other]: The kind of vote could not be read from its wording ('Risoluzione n. 6-00158, limitatamente al capoverso trentesimo della parte dispositiva, D'ORSO VALENTINA (M5S) ed altri -'): read the question put, then write yea/nay.
- `camera-vs19_414_028` 2025-01-22 Risoluzione n. 6-00158, limitatamente al capoverso ventisettesimo della parte dispositiva, D'ORSO VALENTINA (M [other]: The kind of vote could not be read from its wording ('Risoluzione n. 6-00158, limitatamente al capoverso ventisettesimo della parte dispositiva, D'ORSO VALENTINA (M5S) ed alt'): read the question put, then write yea/nay.
- `camera-vs19_414_025` 2025-01-22 Risoluzione n. 6-00158, limitatamente ai capoversi dodicesimo, tredicesimo, quattordicesimo, quindicesimo, dic [other]: The kind of vote could not be read from its wording ('Risoluzione n. 6-00158, limitatamente ai capoversi dodicesimo, tredicesimo, quattordicesimo, quindicesimo, diciannovesim'): read the question put, then write yea/nay.
- `camera-vs19_413_030` 2025-01-21 Emendamento 7.6 ASCARI STEFANIA (M5S) - Votazione Emendamento 7.6 DDL n. 2196 [amendment]: An amendment, an article or one point ('Emendamento 7.6 ASCARI STEFANIA (M5S) - Votazione Emendamento 7.6 DDL n. 2196'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 7.6 to the text “Conversione in legge, con modificazioni, del decreto-legge 29 novembre 2024, n. 178…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_402_172` 2024-12-20 Ordine del giorno n. 9/2112-bis/203 FERRARI SARA (PD-IDP) - Votazione Ordine del giorno 9/2112-bis/203 DDL n.  [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/2112-bis/203 FERRARI SARA (PD-IDP) - Votazione Ordine del giorno 9/2112-bis/203 DDL n. 2112-bis'): which side is ours depends on its text, which the store do
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Ordine del giorno n. 9/2112-bis/203 FERRARI SARA (PD-IDP) - Votazione Ordine del giorno…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_402_109` 2024-12-20 Ordine del giorno n. 9/2112-bis/97 QUARTINI ANDREA (M5S) - Votazione Ordine del giorno 9/2112-bis/97 DDL n. 21 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/2112-bis/97 QUARTINI ANDREA (M5S) - Votazione Ordine del giorno 9/2112-bis/97 DDL n. 2112-bis'): which side is ours depends on its text, which the store does
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Ordine del giorno n. 9/2112-bis/97 QUARTINI ANDREA (M5S) - Votazione Ordine del giorno…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_402_096` 2024-12-20 Ordine del giorno n. 9/2112-bis/84 ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/2112-bis/84 DDL n. 21 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/2112-bis/84 ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/2112-bis/84 DDL n. 2112-bis'): which side is ours depends on its text, which the store does
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Ordine del giorno n. 9/2112-bis/84 ASCARI STEFANIA (M5S) - Votazione Ordine del giorno…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_388_003` 2024-11-27 Mozione n. 1-00355, limitatamente al capoverso quarto della parte dispositiva, ASCARI STEFANIA (M5S) ed altri  [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00355, limitatamente al capoverso quarto della parte dispositiva, ASCARI STEFANIA (M5S) ed altri - Votazion'): read the question put, then write yea/nay.
- `camera-vs19_388_002` 2024-11-27 Mozione n. 1-00355, ad eccezione della premessa e dei capoversi quarto, diciottesimo, ventesimo e ventiseiesim [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00355, ad eccezione della premessa e dei capoversi quarto, diciottesimo, ventesimo e ventiseiesimo della pa'): read the question put, then write yea/nay.
- `camera-vs19_383_001` 2024-11-19 MOZ 1-250 UNF RIF - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-250 UNF RIF - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_367_013` 2024-10-17 MOZ 1-326 NF CPV 13 DISP - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-326 NF CPV 13 DISP - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_367_004` 2024-10-17 MOZ 1-326 NF CPV 4 DISP - Votazione [other]: The kind of vote could not be read from its wording ('MOZ 1-326 NF CPV 4 DISP - Votazione'): read the question put, then write yea/nay.
- `camera-vs19_354_032` 2024-09-25 Mozione n. 1-00321 SASSO ROSSANO (LEGA), AMORESE ALESSANDRO (FDI), TASSINARI ROSARIA (FI-PPE), PISANO CALOGERO [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00321 SASSO ROSSANO (LEGA), AMORESE ALESSANDRO (FDI), TASSINARI ROSARIA (FI-PPE), PISANO CALOGERO (NM-M) ed'): read the question put, then write yea/nay.
- `camera-vs19_349_110` 2024-09-18 Ordine del giorno n. 9/1660/77 PASTORELLA GIULIA (APERRE) [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1660/77 PASTORELLA GIULIA (APERRE)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Disposizioni in materia di sicurezza pubblica, di tutela del personale in servizio…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_349_090` 2024-09-18 Ordine del giorno n. 9/1660/57 MARI FRANCESCO (AVS) - Votazione Ordine del giorno 9/1660/57 DDL n. 1660 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1660/57 MARI FRANCESCO (AVS) - Votazione Ordine del giorno 9/1660/57 DDL n. 1660'): which side is ours depends on its text, which the store does not hold. Re
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Disposizioni in materia di sicurezza pubblica, di tutela del personale in servizio…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_349_005` 2024-09-18 Emendamento 34.4 CAFIERO DE RAHO FEDERICO (M5S) - Votazione Emendamento 34.4 DDL n. 1660 [amendment]: An amendment, an article or one point ('Emendamento 34.4 CAFIERO DE RAHO FEDERICO (M5S) - Votazione Emendamento 34.4 DDL n. 1660'): which side is ours depends on its text, which the store does not hold. Read it, then wri
  - Meaning: **Favorevole** = to adopt amendment 34.4 to the text “Disposizioni in materia di sicurezza pubblica, di tutela del personale in servizio…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_337_074` 2024-07-31 Ordine del giorno n. 9/1691/39 ASCARI STEFANIA (M5S) [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1691/39 ASCARI STEFANIA (M5S)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Istituzione della filiera formativa tecnologico-professionale”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_336_113` 2024-07-30 Ordine del giorno n. 9/1930/13 FONTANA ILARIA (M5S) - Votazione Ordine del giorno 9/1930/13 DDL n. 1930 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1930/13 FONTANA ILARIA (M5S) - Votazione Ordine del giorno 9/1930/13 DDL n. 1930'): which side is ours depends on its text, which the store does not hold. Re
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 25 giugno 2024, n. 84, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_331_124` 2024-07-23 Ordine del giorno n. 9/1975/86, limitatamente al capoverso secondo dell'impegno, QUARTAPELLE PROCOPIO LIA (PD- [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1975/86, limitatamente al capoverso secondo dell'impegno, QUARTAPELLE PROCOPIO LIA (PD-IDP)'): which side is ours depends on its text, which the store does n
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 7 giugno 2024, n. 73, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_331_123` 2024-07-23 Ordine del giorno n. 9/1975/86, limitatamente al capoverso primo dell'impegno, QUARTAPELLE PROCOPIO LIA (PD-ID [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1975/86, limitatamente al capoverso primo dell'impegno, QUARTAPELLE PROCOPIO LIA (PD-IDP)'): which side is ours depends on its text, which the store does not
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 7 giugno 2024, n. 73, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_331_097` 2024-07-23 Ordine del giorno n. 9/1975/53 SPORTIELLO GILDA (M5S) [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1975/53 SPORTIELLO GILDA (M5S)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 7 giugno 2024, n. 73, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_328_051` 2024-07-18 Ordine del giorno n. 9/1896/68 D'ORSO VALENTINA (M5S) - Votazione Ordine del giorno 9/1896/68 DDL n. 1896 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1896/68 D'ORSO VALENTINA (M5S) - Votazione Ordine del giorno 9/1896/68 DDL n. 1896'): which side is ours depends on its text, which the store does not hold. 
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 29 maggio 2024, n. 69, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_328_019` 2024-07-18 Ordine del giorno n. 9/1896/36 FURFARO MARCO (PD-IDP) - Votazione Ordine del giorno 9/1896/36 DDL n. 1896 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1896/36 FURFARO MARCO (PD-IDP) - Votazione Ordine del giorno 9/1896/36 DDL n. 1896'): which side is ours depends on its text, which the store does not hold. 
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 29 maggio 2024, n. 69, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_326_013` 2024-07-16 Ordine del giorno n. 9/1902/19 ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/1902/19 DDL n. 1902 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1902/19 ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/1902/19 DDL n. 1902'): which side is ours depends on its text, which the store does not hold. R
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 31 maggio 2024, n. 71, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_321_071` 2024-07-09 Ordine del giorno n. 9/1718/6 CASO ANTONIO (M5S) - Votazione Ordine del giorno 9/1718/6 DDL n. 1718 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1718/6 CASO ANTONIO (M5S) - Votazione Ordine del giorno 9/1718/6 DDL n. 1718'): which side is ours depends on its text, which the store does not hold. Read i
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Modifiche al codice penale, al codice di procedura penale, all'ordinamento giudiziario e…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_321_030` 2024-07-09 Emendamento 2.42 D'ORSO VALENTINA (M5S) - Votazione Emendamento 2.42 DDL n. 1718 [amendment]: An amendment, an article or one point ('Emendamento 2.42 D'ORSO VALENTINA (M5S) - Votazione Emendamento 2.42 DDL n. 1718'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
  - Meaning: **Favorevole** = to adopt amendment 2.42 to the text “Modifiche al codice penale, al codice di procedura penale, all'ordinamento giudiziario e…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_317_016` 2024-07-03 Ordine del giorno n. 9/1933/16 GIANASSI FEDERICO (PD-IDP) - Votazione Ordine del giorno 9/1933/16 DDL n. 1933 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1933/16 GIANASSI FEDERICO (PD-IDP) - Votazione Ordine del giorno 9/1933/16 DDL n. 1933'): which side is ours depends on its text, which the store does not ho
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 7 maggio 2024, n. 60, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_314_040` 2024-06-26 Risoluzione n. 6-00124, ad eccezione dei capoversi secondo, sesto ed ottavo della parte dispositiva, ZANELLA L [other]: The kind of vote could not be read from its wording ('Risoluzione n. 6-00124, ad eccezione dei capoversi secondo, sesto ed ottavo della parte dispositiva, ZANELLA LUANA (AVS)'): read the question put, then write yea/nay.
- `camera-vs19_314_001` 2024-06-26 Risoluzione n. 6-00120 FOTI TOMMASO (FDI), MOLINARI RICCARDO (LEGA), BARELLI PAOLO (FI-PPE) e LUPI MAURIZIO (N [other]: The kind of vote could not be read from its wording ('Risoluzione n. 6-00120 FOTI TOMMASO (FDI), MOLINARI RICCARDO (LEGA), BARELLI PAOLO (FI-PPE) e LUPI MAURIZIO (NM-M) - Vot'): read the question put, then write yea/nay.
- `camera-vs19_288_016` 2024-05-07 Ordine del giorno n. 9/1018/7 CIANI PAOLO (PD-IDP) - Votazione Ordine del giorno 9/1018/7 PDL n. 1018 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1018/7 CIANI PAOLO (PD-IDP) - Votazione Ordine del giorno 9/1018/7 PDL n. 1018'): which side is ours depends on its text, which the store does not hold. Read
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Modifica all'articolo 71 del codice del Terzo settore, di cui al decreto legislativo 3…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_282_028` 2024-04-18 Ordine del giorno n. 9/1752/102 FERRARI SARA (PD-IDP) - Votazione Ordine del giorno 9/1752/102 DDL n. 1752 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1752/102 FERRARI SARA (PD-IDP) - Votazione Ordine del giorno 9/1752/102 DDL n. 1752'): which side is ours depends on its text, which the store does not hold.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 2 marzo 2024, n. 19, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_273_007` 2024-04-04 Emendamento 2.9 ZANELLA LUANA (AVS) - Votazione Emendamento 2.9 DDL n. 1532 [amendment]: An amendment, an article or one point ('Emendamento 2.9 ZANELLA LUANA (AVS) - Votazione Emendamento 2.9 DDL n. 1532'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 2.9 to the text “Emendamento 2.9 ZANELLA LUANA (AVS) - Votazione Emendamento 2.9 DDL n. 1532”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_251_128` 2024-02-27 Mozione n. 1-00246, sul capoverso quarto degli impegni FARAONE DAVIDE (IVICRE) ed altri - Votazione Mozione 1_ [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00246, sul capoverso quarto degli impegni FARAONE DAVIDE (IVICRE) ed altri - Votazione Mozione 1_00246'): read the question put, then write yea/nay.
- `camera-vs19_251_127` 2024-02-27 Mozione n. 1-00246, sul capoverso terzo degli impegni FARAONE DAVIDE (IVICRE) ed altri - Votazione Mozione 1_0 [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00246, sul capoverso terzo degli impegni FARAONE DAVIDE (IVICRE) ed altri - Votazione Mozione 1_00246'): read the question put, then write yea/nay.
- `camera-vs19_251_037` 2024-02-27 Mozione n. 1-00244, sul capoverso sesto degli impegni ORRICO ANNA LAURA (M5S) ed altri - Votazione Mozione 1_0 [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00244, sul capoverso sesto degli impegni ORRICO ANNA LAURA (M5S) ed altri - Votazione Mozione 1_00244'): read the question put, then write yea/nay.
- `camera-vs19_237_020` 2024-01-31 Risoluzione n. 6-00071, limitatamente alla parte dispositiva, ad eccezione degli impegni nn. 14, 20 e 27, GIOR [other]: The kind of vote could not be read from its wording ('Risoluzione n. 6-00071, limitatamente alla parte dispositiva, ad eccezione degli impegni nn. 14, 20 e 27, GIORDANO ANTON'): read the question put, then write yea/nay.
- `camera-vs19_228_003` 2024-01-17 Risoluzione n. 6-00086, ad eccezione dei capoversi sesto, nono, undicesimo, dodicesimo, quattordicesimo, venti [other]: The kind of vote could not be read from its wording ('Risoluzione n. 6-00086, ad eccezione dei capoversi sesto, nono, undicesimo, dodicesimo, quattordicesimo, ventitreesimo, '): read the question put, then write yea/nay.
- `camera-vs19_219_061` 2023-12-28 Emendamento 1.61 SCARPA RACHELE (PD-IDP) - Votazione Emendamento 1.61 DDL n. 1627 [amendment]: An amendment, an article or one point ('Emendamento 1.61 SCARPA RACHELE (PD-IDP) - Votazione Emendamento 1.61 DDL n. 1627'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/
  - Meaning: **Favorevole** = to adopt amendment 1.61 to the text “Bilancio di previsione dello Stato per l'anno finanziario 2024 e bilancio pluriennale per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_219_017` 2023-12-28 Emendamento 1.17 ASCARI STEFANIA (M5S) - Votazione Emendamento 1.17 DDL n. 1627 [amendment]: An amendment, an article or one point ('Emendamento 1.17 ASCARI STEFANIA (M5S) - Votazione Emendamento 1.17 DDL n. 1627'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/na
  - Meaning: **Favorevole** = to adopt amendment 1.17 to the text “Bilancio di previsione dello Stato per l'anno finanziario 2024 e bilancio pluriennale per…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_190_003` 2023-11-07 Ordine del giorno n. 9/1517/11 FURFARO MARCO (PD-IDP) - Votazione Ordine del giorno 9/1517/11 DDL n. 1517 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1517/11 FURFARO MARCO (PD-IDP) - Votazione Ordine del giorno 9/1517/11 DDL n. 1517'): which side is ours depends on its text, which the store does not hold. 
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 15 settembre 2023, n. 123…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_185_064` 2023-10-26 Ordine del giorno n. 9/1294 E ABB/13 BONELLI ANGELO (AVS) - Votazione Ordine del giorno 9/1294 E ABB/13 DDL n. [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1294 E ABB/13 BONELLI ANGELO (AVS) - Votazione Ordine del giorno 9/1294 E ABB/13 DDL n. 1294'): which side is ours depends on its text, which the store does 
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Disposizioni per il contrasto della violenza sulle donne e della violenza domestica”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_185_059` 2023-10-26 Ordine del giorno n. 9/1294 E ABB/4 ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/1294 E ABB/4 DDL n.  [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1294 E ABB/4 ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/1294 E ABB/4 DDL n. 1294'): which side is ours depends on its text, which the store does n
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Disposizioni per il contrasto della violenza sulle donne e della violenza domestica”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_185_033` 2023-10-26 Emendamento 15.101 FORATTINI ANTONELLA (PD-IDP) - Votazione Emendamento 15.101 DDL n. 1294 [amendment]: An amendment, an article or one point ('Emendamento 15.101 FORATTINI ANTONELLA (PD-IDP) - Votazione Emendamento 15.101 DDL n. 1294'): which side is ours depends on its text, which the store does not hold. Read it, then w
  - Meaning: **Favorevole** = to adopt amendment 15.101 to the text “Disposizioni per il contrasto della violenza sulle donne e della violenza domestica”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_185_028` 2023-10-26 Emendamento 13.2 CAFIERO DE RAHO FEDERICO (M5S) - Votazione Emendamento 13.2 DDL n. 1294 [amendment]: An amendment, an article or one point ('Emendamento 13.2 CAFIERO DE RAHO FEDERICO (M5S) - Votazione Emendamento 13.2 DDL n. 1294'): which side is ours depends on its text, which the store does not hold. Read it, then wri
  - Meaning: **Favorevole** = to adopt amendment 13.2 to the text “Disposizioni per il contrasto della violenza sulle donne e della violenza domestica”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_179_029` 2023-10-17 Mozione n. 1-00197, come riformulato, ad eccezione dei capoversi quarto, settimo, ottavo e quindicesimo della  [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00197, come riformulato, ad eccezione dei capoversi quarto, settimo, ottavo e quindicesimo della parte disp'): read the question put, then write yea/nay.
- `camera-vs19_179_020` 2023-10-17 Mozione n. 1-00193 limitatamente al capoverso trentaduesimo della parte dispositiva, QUARTINI ANDREA (M5S) ed  [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00193 limitatamente al capoverso trentaduesimo della parte dispositiva, QUARTINI ANDREA (M5S) ed altri - Vo'): read the question put, then write yea/nay.
- `camera-vs19_179_008` 2023-10-17 Mozione n. 1-00191 (Nuova formulazione), ad eccezione dei capoversi primo, settimo, nono e dodicesimo della pa [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00191 (Nuova formulazione), ad eccezione dei capoversi primo, settimo, nono e dodicesimo della parte dispos'): read the question put, then write yea/nay.
- `camera-vs19_175_044` 2023-10-10 Ordine del giorno n. 9/835/5 ORRICO ANNA LAURA (M5S) - Votazione Ordine del giorno 9/835/5 PDL n. 0835 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/835/5 ORRICO ANNA LAURA (M5S) - Votazione Ordine del giorno 9/835/5 PDL n. 0835'): which side is ours depends on its text, which the store does not hold. Rea
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Modifiche agli articoli 61, 336 e 341-bis del codice penale e altre disposizioni per la…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_175_043` 2023-10-10 Ordine del giorno n. 9/835/4 FERRARI SARA (PD-IDP) - Votazione Ordine del giorno 9/835/4 PDL n. 0835 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/835/4 FERRARI SARA (PD-IDP) - Votazione Ordine del giorno 9/835/4 PDL n. 0835'): which side is ours depends on its text, which the store does not hold. Read 
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Modifiche agli articoli 61, 336 e 341-bis del codice penale e altre disposizioni per la…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_175_023` 2023-10-10 Emendamento 2.2 PICCOLOTTI ELISABETTA (AVS) - Votazione Emendamento 2.2 PDL n. 0835 [amendment]: An amendment, an article or one point ('Emendamento 2.2 PICCOLOTTI ELISABETTA (AVS) - Votazione Emendamento 2.2 PDL n. 0835'): which side is ours depends on its text, which the store does not hold. Read it, then write ye
  - Meaning: **Favorevole** = to adopt amendment 2.2 to the text “Modifiche agli articoli 61, 336 e 341-bis del codice penale e altre disposizioni per la…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_172_021` 2023-10-05 Mozione n. 1-00185, ad eccezione dei capoversi quarto, ottavo e dodicesimo della parte dispositiva, CASO ANTON [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00185, ad eccezione dei capoversi quarto, ottavo e dodicesimo della parte dispositiva, CASO ANTONIO (M5S) e'): read the question put, then write yea/nay.
- `camera-vs19_172_019` 2023-10-05 Mozione n. 1-00177, ad eccezione dei capoversi primo e quarto della parte dispositiva, MANZI IRENE (PD-IDP) ed [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00177, ad eccezione dei capoversi primo e quarto della parte dispositiva, MANZI IRENE (PD-IDP) ed altri - V'): read the question put, then write yea/nay.
- `camera-vs19_168_003` 2023-09-28 Ordine del giorno n. 9/1373/4, come riformulato, ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/1373/4, [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1373/4, come riformulato, ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/1373/4, DDL n. 13'): which side is ours depends on its text, which the store 
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 10 agosto 2023, n. 105…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_161_012` 2023-09-13 Ordine del giorno n. 9/1344/4 PICCOLOTTI ELISABETTA (AVS) - Votazione Ordine del giorno 9/1344/4 DDL n. 1344 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1344/4 PICCOLOTTI ELISABETTA (AVS) - Votazione Ordine del giorno 9/1344/4 DDL n. 1344'): which side is ours depends on its text, which the store does not hol
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Disposizioni per l'assestamento del bilancio dello Stato per l'anno finanziario 2023”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_157_014` 2023-09-06 Emendamento 3.200 delle Commissioni - Votazione Emendamento 3.200 PDL n. 0536 [amendment]: An amendment, an article or one point ('Emendamento 3.200 delle Commissioni - Votazione Emendamento 3.200 PDL n. 0536'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 3.200 to the text “Modifiche al codice penale, alla legge 29 maggio 2017, n. 71, e al regio decreto-legge 20…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_153_024` 2023-08-03 Ordine del giorno n. 9/418/7 ZANELLA LUANA (AVS) - Votazione Ordine del giorno 9/418/7 PDL n. 0418 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/418/7 ZANELLA LUANA (AVS) - Votazione Ordine del giorno 9/418/7 PDL n. 0418'): which side is ours depends on its text, which the store does not hold. Read it
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Introduzione dello sviluppo di competenze non cognitive e trasversali nei percorsi delle…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_147_039` 2023-07-26 Ordine del giorno n. 9/887 E ABB./17, come riformulato, CARFAGNA MARIA ROSARIA (AIV-RE) - Votazione Ordine del [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/887 E ABB./17, come riformulato, CARFAGNA MARIA ROSARIA (AIV-RE) - Votazione Ordine del giorno 9/'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Reformulated text; person should check. (text: https://www.camera.it/leg19/1008?idLegislatura=19&sezione=documenti&tipoDoc=assemblea_file&idSeduta=0147&nomefile=allegato_a&back_to=2)
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_147_033` 2023-07-26 Ordine del giorno n. 9/887 E ABB./8 DI LAURO CARMEN (M5S) - Votazione Ordine del giorno 9/887 E ABB./8 PDL n.  [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/887 E ABB./8 DI LAURO CARMEN (M5S) - Votazione Ordine del giorno 9/887 E ABB./8 PDL n. 0887'): which side is ours depends on its text, which the store does n
  - **Read, side unclear:** Vague non-binding motion on non-discrimination of children regardless of parents' status; could mean either surrogacy-status recognition or general welfare. (text: https://www.camera.it/leg19/1008?idLegislatura=19&sezione=documenti&tipoDoc=assemblea_file&idSeduta=0147&nomefile=allegato_a&back_to=2)
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_147_013` 2023-07-26 Emendamento 1.1008 MONTARULI AUGUSTA (FDI) - Votazione Emendamento 1.1008 PDL n. 0887 [amendment]: An amendment, an article or one point ('Emendamento 1.1008 MONTARULI AUGUSTA (FDI) - Votazione Emendamento 1.1008 PDL n. 0887'): which side is ours depends on its text, which the store does not hold. Read it, then write 
  - **Read, side unclear:** Majority amendment; check whether it weakens the bill. (text: https://www.camera.it/leg19/1008?idLegislatura=19&sezione=documenti&tipoDoc=assemblea_file&idSeduta=0147&nomefile=allegato_a&back_to=2)
  - Meaning: **Favorevole** = to adopt amendment 1.1008 to 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_141_012` 2023-07-18 Mozione n. 1-00168, nel testo riformulato, ZINZI GIANPIERO (LEGA), MATTIA ALDO (FDI), MAZZETTI ERICA (FI-PPE), [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00168, nel testo riformulato, ZINZI GIANPIERO (LEGA), MATTIA ALDO (FDI), MAZZETTI ERICA (FI-PPE), ROMANO FR'): read the question put, then write yea/nay.
- `camera-vs19_141_011` 2023-07-18 Mozione n. 1-00167, nel testo riformulato, MANES FRANCO (MISTO) ed altri - Votazione Mozione 1_00167 [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00167, nel testo riformulato, MANES FRANCO (MISTO) ed altri - Votazione Mozione 1_00167'): read the question put, then write yea/nay.
- `camera-vs19_137_098` 2023-07-11 Emendamento 5.51 ALIFANO ENRICA (M5S) - Votazione Emendamento 5.51 DDL n. 1038 [amendment]: An amendment, an article or one point ('Emendamento 5.51 ALIFANO ENRICA (M5S) - Votazione Emendamento 5.51 DDL n. 1038'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay
  - Meaning: **Favorevole** = to adopt amendment 5.51 to the text “Emendamento 5.51 ALIFANO ENRICA (M5S) - Votazione Emendamento 5.51 DDL n. 1038”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_137_083` 2023-07-11 Emendamento 5.28 DELLA VEDOVA BENEDETTO (MISTO) - Votazione Emendamento 5.28 DDL n. 1038 [amendment]: An amendment, an article or one point ('Emendamento 5.28 DELLA VEDOVA BENEDETTO (MISTO) - Votazione Emendamento 5.28 DDL n. 1038'): which side is ours depends on its text, which the store does not hold. Read it, then wri
  - Meaning: **Favorevole** = to adopt amendment 5.28 to the text “Emendamento 5.28 DELLA VEDOVA BENEDETTO (MISTO) - Votazione Emendamento 5.28 DDL n. 1038”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_137_033` 2023-07-11 Emendamento 2.64 ALIFANO ENRICA (M5S) - Votazione Emendamento 2.64 DDL n. 1038 [amendment]: An amendment, an article or one point ('Emendamento 2.64 ALIFANO ENRICA (M5S) - Votazione Emendamento 2.64 DDL n. 1038'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay
  - Meaning: **Favorevole** = to adopt amendment 2.64 to the text “Emendamento 2.64 ALIFANO ENRICA (M5S) - Votazione Emendamento 2.64 DDL n. 1038”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_137_009` 2023-07-11 Emendamento 2.9 ALIFANO ENRICA (M5S) - Votazione Emendamento 2.9 DDL n. 1038 [amendment]: An amendment, an article or one point ('Emendamento 2.9 ALIFANO ENRICA (M5S) - Votazione Emendamento 2.9 DDL n. 1038'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 2.9 to the text “Emendamento 2.9 ALIFANO ENRICA (M5S) - Votazione Emendamento 2.9 DDL n. 1038”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_128_003` 2023-06-28 Risoluzione n. 6-00039, ad eccezione dei capoversi dodicesimo e diciassettesimo, della parte dispositiva, BARE [other]: The kind of vote could not be read from its wording ('Risoluzione n. 6-00039, ad eccezione dei capoversi dodicesimo e diciassettesimo, della parte dispositiva, BARELLI PAOLO '): read the question put, then write yea/nay.
- `camera-vs19_108_003` 2023-05-24 Mozione n. 1-00141, come riformulata, GIRELLI GIAN ANTONIO (PD-IDP) ed altri - Votazione Mozione 1_00141 [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00141, come riformulata, GIRELLI GIAN ANTONIO (PD-IDP) ed altri - Votazione Mozione 1_00141'): read the question put, then write yea/nay.
- `camera-vs19_097_075` 2023-05-04 Ordine del giorno n. 9/1112/82 ZAN ALESSANDRO (PD-IDP) - Votazione Ordine del giorno 9/1112/82 DDL n. 1112 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1112/82 ZAN ALESSANDRO (PD-IDP) - Votazione Ordine del giorno 9/1112/82 DDL n. 1112'): which side is ours depends on its text, which the store does not hold.
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 10 marzo 2023, n. 20, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_097_026` 2023-05-04 Ordine del giorno n. 9/1112/33 BONELLI ANGELO (AVS) - Votazione Ordine del giorno 9/1112/33 DDL n. 1112 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/1112/33 BONELLI ANGELO (AVS) - Votazione Ordine del giorno 9/1112/33 DDL n. 1112'): which side is ours depends on its text, which the store does not hold. Re
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 10 marzo 2023, n. 20, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_073_006` 2023-03-22 Risoluzione n. 6-00024, ad eccezione del capoverso primo della parte dispositiva, SERRACCHIANI DEBORA (PD-IDP) [other]: The kind of vote could not be read from its wording ('Risoluzione n. 6-00024, ad eccezione del capoverso primo della parte dispositiva, SERRACCHIANI DEBORA (PD-IDP) ed altri '): read the question put, then write yea/nay.
- `camera-vs19_072_012` 2023-03-21 Emendamento 1.4 QUARTINI ANDREA (M5S) - Votazione Emendamento 1.4 DDL n. 0977 [amendment]: An amendment, an article or one point ('Emendamento 1.4 QUARTINI ANDREA (M5S) - Votazione Emendamento 1.4 DDL n. 0977'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Favorevole** = to adopt amendment 1.4 to the text “Deleghe al Governo in materia di politiche in favore delle persone anziane”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_065_018` 2023-03-08 Mozione n. 1-00069, limitatamente alla parte dispositiva, come riformulata, ad eccezione del capoverso secondo [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00069, limitatamente alla parte dispositiva, come riformulata, ad eccezione del capoverso secondo, ZANELLA '): read the question put, then write yea/nay.
- `camera-vs19_065_015` 2023-03-08 Mozione n. 1-00067 (Nuova formulazione), limitatamente alla parte dispositiva, come riformulata, FURFARO MARCO [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00067 (Nuova formulazione), limitatamente alla parte dispositiva, come riformulata, FURFARO MARCO (PD-IDP) '): read the question put, then write yea/nay.
- `camera-vs19_065_008` 2023-03-08 Mozione n. 1-00051, limitatamente alla parte dispositiva, ad eccezione dei capoversi terzo, quinto, settimo, o [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00051, limitatamente alla parte dispositiva, ad eccezione dei capoversi terzo, quinto, settimo, ottavo e ve'): read the question put, then write yea/nay.
- `camera-vs19_046_004` 2023-01-31 Emendamento 1.101 GIACHETTI ROBERTO (AIV-RE) - Votazione Emendamento 1.101 PDL n. 0303 [amendment]: An amendment, an article or one point ('Emendamento 1.101 GIACHETTI ROBERTO (AIV-RE) - Votazione Emendamento 1.101 PDL n. 0303'): which side is ours depends on its text, which the store does not hold. Read it, then write
  - Meaning: **Favorevole** = to adopt amendment 1.101 to the text “Istituzione di una Commissione parlamentare di inchiesta sul fenomeno delle mafie e sulle…”; **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_042_021` 2023-01-24 Ordine del giorno n. 9/640 e ABB./2, come riformulato, ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/6 [amendment]: An amendment, an article or one point ('Ordine del giorno n. 9/640 e ABB./2, come riformulato, ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/640 e ABB./'): which side is ours depends on its text, which the store 
  - Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Istituzione di una Commissione parlamentare di inchiesta sul femminicidio, nonché su ogni…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camera-vs19_039_018` 2023-01-19 Risoluzione n. 6-00019, limitatamente al capoverso quindicesimo della parte dispositiva, SILVESTRI FRANCESCO ( [other]: The kind of vote could not be read from its wording ('Risoluzione n. 6-00019, limitatamente al capoverso quindicesimo della parte dispositiva, SILVESTRI FRANCESCO (M5S) ed al'): read the question put, then write yea/nay.
- `camera-vs19_013_002` 2022-11-23 Mozione n. 1-00005 (Ulteriore nuova formulazione) POLIDORI CATIA (FI-PPE), VARCHI MARIA CAROLINA (FDI), SERRAC [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00005 (Ulteriore nuova formulazione) POLIDORI CATIA (FI-PPE), VARCHI MARIA CAROLINA (FDI), SERRACCHIANI DEB'): read the question put, then write yea/nay.
- `camera-vs19_013_001` 2022-11-23 Mozione n. 1-00004 ASCARI STEFANIA (M5S) ed altri - Votazione Mozione 1_00004 [other]: The kind of vote could not be read from its wording ('Mozione n. 1-00004 ASCARI STEFANIA (M5S) ed altri - Votazione Mozione 1_00004'): read the question put, then write yea/nay.

## Confirmed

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

### [x] `camera-vs19_576_002` EM 1.1006 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_565_001` DDL 2423-A E AB - EM 1.134 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_564_001` DDL 2423-A E AB - EM 1.38 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_563_005` DDL 2423-A E AB - EM 1.3, 1.5 - Votazione

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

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

### [x] `camera-vs19_147_042` Maternità surrogata reato universale

- Favorevole +2 / Contrario -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to pass 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023) as a whole; **Contrario** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_041` Ordine del giorno n. 9/887 E ABB./19 ZAN ALESSANDRO (PD-IDP) - Votazione Ordine del giorno 9/887 E ABB./19 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.887 (Surrogacy as a universal crime (reato universale), Camera reading, voted 26 July 2023); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `camera-vs19_147_040` Ordine del giorno n. 9/887 E ABB./18 GIANASSI FEDERICO (PD-IDP) - Votazione Ordine del giorno 9/887 E ABB./18 PDL n. 0887

- Favorevole -2 / Contrario +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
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

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `camera-vs19_727_051` 2026-10-14 RIS 6-308 PARTE RESTANTE - Votazione Risoluzione 6_00308
- `camera-vs19_727_046` 2026-10-14 RIS 6-306 - Votazione Risoluzione 6_00306
- `camera-vs19_727_041` 2026-10-14 RIS 6-303 NO PREM, CPV 5 E 15 DISP - Votazione Risoluzione 6_00303
- `camera-vs19_727_039` 2026-10-14 RIS 6-302 NO PREM E CPV 2 DISP - Votazione Risoluzione 6_00302
- `camera-vs19_727_036` 2026-10-14 RIS 6-301 NO PREM, CPV 1 E 21 DISP - Votazione Risoluzione 6_00301
- `camera-vs19_704_033` 2026-08-05 ODG 9/3053/36 - Votazione Ordine del giorno 9/3053/36
- `camera-vs19_704_027` 2026-08-05 ODG 9/3053/30 - Votazione Ordine del giorno 9/3053/30
- `camera-vs19_704_026` 2026-08-05 ODG 9/3053/28 - Votazione Ordine del giorno 9/3053/28
- `camera-vs19_704_024` 2026-08-05 ODG 9/3053/26 - Votazione Ordine del giorno 9/3053/26
- `camera-vs19_704_022` 2026-08-05 ODG 9/3053/24 - Votazione Ordine del giorno 9/3053/24
- `camera-vs19_704_017` 2026-08-05 ODG 9/3053/17 - Votazione Ordine del giorno 9/3053/17
- `camera-vs19_704_014` 2026-08-05 ODG 9/3053/14 - Votazione Ordine del giorno 9/3053/14
- `camera-vs19_704_013` 2026-08-05 ODG 9/3053/13 - Votazione Ordine del giorno 9/3053/13
- `camera-vs19_704_012` 2026-08-05 ODG 9/3053/12 - Votazione Ordine del giorno 9/3053/12
- `camera-vs19_704_010` 2026-08-05 ODG 9/3053/9 - Votazione Ordine del giorno 9/3053/9
- `camera-vs19_702_053` 2026-08-03 Ratifica accordo di cooperazione con l'Albania su diversi temi tra cui l'immigrazione
- `camera-vs19_687_097` 2026-07-08 ODG 9/2825-A/23 - Votazione Ordine del giorno 9/2825-A/23
- `camera-vs19_687_066` 2026-07-08 EM 3.2 - Votazione
- `camera-vs19_687_042` 2026-07-08 EM 2.15 - Votazione
- `camera-vs19_683_004` 2026-06-30 RIS 6-266 - Votazione Risoluzione 6_00266
- `camera-vs19_676_042` 2026-06-16 ODG 9/2947/16 - Votazione Ordine del giorno 9/2947/16
- `camera-vs19_676_041` 2026-06-16 ODG 9/2947/15 - Votazione Ordine del giorno 9/2947/15
- `camera-vs19_676_038` 2026-06-16 ODG 9/2947/11 - Votazione Ordine del giorno 9/2947/11
- `camera-vs19_676_035` 2026-06-16 ODG 9/2947/8 - Votazione Ordine del giorno 9/2947/8
- `camera-vs19_676_031` 2026-06-16 ODG 9/2947/4 - Votazione Ordine del giorno 9/2947/4
- `camera-vs19_676_030` 2026-06-16 ODG 9/2947/3 - Votazione Ordine del giorno 9/2947/3
- `camera-vs19_676_016` 2026-06-16 EM 1.26, 1.27 - Votazione
- `camera-vs19_676_011` 2026-06-16 EM 1.17 - Votazione
- `camera-vs19_676_006` 2026-06-16 EM 1.9 - Votazione
- `camera-vs19_676_004` 2026-06-16 EM 1.8 - Votazione
- `camera-vs19_673_016` 2026-06-11 RIS 6-260 NO PREM NO CPV 4, 22 DISP - Votazione Risoluzione 6_00260
- `camera-vs19_673_011` 2026-06-11 RIS 6-258 NO PREM NO CPV2,3,7,10DIS - Votazione Risoluzione 6_00258
- `camera-vs19_673_007` 2026-06-11 RIS 6-256 NO CPV 1, 11, 13 DISP - Votazione Risoluzione 6_00256
- `camera-vs19_659_003` 2026-05-13 MOZ 1-534 NF CPV 17 DISP - Votazione
- `camera-vs19_648_110` 2026-04-22 ODG 9/2886/130 - Votazione Ordine del giorno 9/2886/130
- `camera-vs19_648_086` 2026-04-22 ODG 9/2886/102 - Votazione Ordine del giorno 9/2886/102
- `camera-vs19_648_074` 2026-04-22 ODG 9/2886/86 - Votazione Ordine del giorno 9/2886/86
- `camera-vs19_648_035` 2026-04-22 ODG 9/2886/39 - Votazione Ordine del giorno 9/2886/39
- `camera-vs19_648_019` 2026-04-22 ODG 9/2886/23 - Votazione Ordine del giorno 9/2886/23
- `camera-vs19_648_017` 2026-04-22 ODG 9/2886/21 - Votazione Ordine del giorno 9/2886/21
- `camera-vs19_648_005` 2026-04-22 ODG 9/2886/7 - Votazione Ordine del giorno 9/2886/7
- `camera-vs19_643_002` 2026-04-14 MOZ 1-565 - Votazione
- `camera-vs19_631_017` 2026-03-11 RIS 6-246 NO CPV 13 DISP - Votazione Risoluzione 6_00246
- `camera-vs19_631_011` 2026-03-11 RIS 6-244 NO PREC NO CPV 2 E 5 DISP - Votazione Risoluzione 6_00244
- `camera-vs19_631_006` 2026-03-11 RIS 6-243 CPV 1, 3, 11 E 14 DISP - Votazione Risoluzione 6_00243
- `camera-vs19_631_005` 2026-03-11 RIS 6-242 - Votazione Risoluzione 6_00242
- `camera-vs19_586_012` 2025-12-17 RIS 6-218 NO CPV 7 DISP - Votazione Risoluzione 6_00218
- `camera-vs19_586_009` 2025-12-17 RIS 6-217 NO CPV 2-4, 7 E 8-16 DISP - Votazione Risoluzione 6_00217
- `camera-vs19_586_002` 2025-12-17 RIS 6-215 NO CPV 2, 11,12 E 14 DISP - Votazione Risoluzione 6_00215
- `camera-vs19_581_084` 2025-12-10 ODG 9/2678-A/28 - Votazione Ordine del giorno 9/2678-A/28
- `camera-vs19_572_210` 2025-11-26 ODG 9/2655/32 - Votazione Ordine del giorno 9/2655/32
- `camera-vs19_568_075` 2025-11-18 ODG 9/2643-A/26 - Votazione Ordine del giorno 9/2643-A/26
- `camera-vs19_568_073` 2025-11-18 ODG 9/2643-A/24 - Votazione Ordine del giorno 9/2643-A/24
- `camera-vs19_568_067` 2025-11-18 ODG 9/2643-A/10 - Votazione Ordine del giorno 9/2643-A/10
- `camera-vs19_568_066` 2025-11-18 ODG 9/2643-A/9 - Votazione Ordine del giorno 9/2643-A/9
- `camera-vs19_568_065` 2025-11-18 ODG 9/2643-A/8 - Votazione Ordine del giorno 9/2643-A/8
- `camera-vs19_568_063` 2025-11-18 ODG 9/2643-A/4 - Votazione Ordine del giorno 9/2643-A/4
- `camera-vs19_568_058` 2025-11-18 EM 8.3 - Votazione
- `camera-vs19_568_051` 2025-11-18 EM 7.10 - Votazione
- `camera-vs19_568_031` 2025-11-18 EM 3.6 - Votazione
- `camera-vs19_568_030` 2025-11-18 EM 3.5 - Votazione
- `camera-vs19_552_042` 2025-10-22 Risoluzione n. 6-00212, ad eccezione del capoverso terzo della parte dispositiva, BOSCHI MARIA ELENA (IVICRE) 
- `camera-vs19_552_037` 2025-10-22 Risoluzione n. 6-00210, ad eccezione dei capoversi primo, secondo, terzo, quarto, quinto, ottavo e nono della 
- `camera-vs19_552_034` 2025-10-22 Risoluzione n. 6-00209, ad eccezione dei capoversi primo e decimo della parte dispositiva, BRAGA CHIARA (PD-ID
- `camera-vs19_552_031` 2025-10-22 Risoluzione n. 6-00208, ad eccezione dei capoversi terzo, quinto, sesto, settimo, ottavo e nono della parte di
- `camera-vs19_547_037` 2025-10-14 Ordine del giorno n. 9/2369/9 MANZI IRENE (PD-IDP) - Votazione Ordine del giorno 9/2369/9 DDL n. 2369
- `camera-vs19_547_035` 2025-10-14 Ordine del giorno n. 9/2369/6 PASTORELLA GIULIA (APERRE) - Votazione Ordine del giorno 9/2369/6 DDL n. 2369
- `camera-vs19_547_019` 2025-10-14 Emendamento 1.4 RICCIARDI TONI (PD-IDP) - Votazione Emendamento 1.4 DDL n. 2369
- `camera-vs19_495_014` 2025-06-17 MOZ 1-461 - Votazione
- `camera-vs19_495_009` 2025-06-17 MOZ 1-426 - Votazione
- `camera-vs19_487_113` 2025-05-28 ODG 9/2355/151 - Votazione Ordine del giorno 9/2355/151
- `camera-vs19_482_086` 2025-05-20 Conversione decreto cittadinanza italiana
- `camera-vs19_482_085` 2025-05-20 ODG 9/2402/20 - Votazione Ordine del giorno 9/2402/20
- `camera-vs19_482_084` 2025-05-20 ODG 9/2402/19 - Votazione Ordine del giorno 9/2402/19
- `camera-vs19_482_083` 2025-05-20 ODG 9/2402/18 - Votazione Ordine del giorno 9/2402/18
- `camera-vs19_482_081` 2025-05-20 ODG 9/2402/16 - Votazione Ordine del giorno 9/2402/16
- `camera-vs19_482_079` 2025-05-20 ODG 9/2402/14 - Votazione Ordine del giorno 9/2402/14
- `camera-vs19_482_076` 2025-05-20 ODG 9/2402/10 - Votazione Ordine del giorno 9/2402/10
- `camera-vs19_482_075` 2025-05-20 ODG 9/2402/9 - Votazione Ordine del giorno 9/2402/9
- `camera-vs19_482_074` 2025-05-20 ODG 9/2402/8 - Votazione Ordine del giorno 9/2402/8
- `camera-vs19_482_073` 2025-05-20 ODG 9/2402/7 - Votazione Ordine del giorno 9/2402/7
- `camera-vs19_482_072` 2025-05-20 ODG 9/2402/6 - Votazione Ordine del giorno 9/2402/6
- `camera-vs19_482_071` 2025-05-20 ODG 9/2402/5 - Votazione Ordine del giorno 9/2402/5
- `camera-vs19_482_070` 2025-05-20 ODG 9/2402/3 - Votazione Ordine del giorno 9/2402/3
- `camera-vs19_482_069` 2025-05-20 ODG 9/2402/2 - Votazione Ordine del giorno 9/2402/2
- `camera-vs19_482_068` 2025-05-20 ODG 9/2402/1 - Votazione Ordine del giorno 9/2402/1
- `camera-vs19_482_061` 2025-05-20 EM 1-TER.3 - Votazione
- `camera-vs19_482_060` 2025-05-20 EM 1-TER.2 - Votazione
- `camera-vs19_482_057` 2025-05-20 EM 1.64 - Votazione
- `camera-vs19_482_056` 2025-05-20 EM 1.63 - Votazione
- `camera-vs19_482_055` 2025-05-20 EM 1.62 - Votazione
- `camera-vs19_482_054` 2025-05-20 EM 1.57 - Votazione
- `camera-vs19_482_043` 2025-05-20 EM 1.43 - Votazione
- `camera-vs19_482_042` 2025-05-20 EM 1.42 - Votazione
- `camera-vs19_482_030` 2025-05-20 EM 1.30 - Votazione
- `camera-vs19_482_029` 2025-05-20 EM 1.1006 - Votazione
- `camera-vs19_482_028` 2025-05-20 EM 1.29 - Votazione
- `camera-vs19_482_025` 2025-05-20 EM 1.1011 - Votazione
- `camera-vs19_482_018` 2025-05-20 EM 1.18 - Votazione
- `camera-vs19_482_008` 2025-05-20 EM 1.6 - Votazione
- `camera-vs19_482_006` 2025-05-20 EM 1.7 - Votazione
- `camera-vs19_481_054` 2025-05-15 ODG 9/2329-A/57 - Votazione Ordine del giorno 9/2329-A/57
- `camera-vs19_481_053` 2025-05-15 ODG 9/2329-A/56 - Votazione Ordine del giorno 9/2329-A/56
- `camera-vs19_481_050` 2025-05-15 ODG 9/2329-A/50 - Votazione Ordine del giorno 9/2329-A/50
- `camera-vs19_481_028` 2025-05-15 ODG 9/2329-A/28 - Votazione Ordine del giorno 9/2329-A/28
- `camera-vs19_481_026` 2025-05-15 ODG 9/2329-A/26 - Votazione Ordine del giorno 9/2329-A/26
- `camera-vs19_481_020` 2025-05-15 ODG 9/2329-A/20 - Votazione Ordine del giorno 9/2329-A/20
- `camera-vs19_481_014` 2025-05-15 ODG 9/2329-A/14 - Votazione Ordine del giorno 9/2329-A/14
- `camera-vs19_481_003` 2025-05-15 ODG 9/2329-A/3 - Votazione Ordine del giorno 9/2329-A/3
- `camera-vs19_460_003` 2025-04-01 Emendamento 2.1 ZARATTI FILIBERTO (AVS) - Votazione Emendamento 2.1 DDL n. 2139
- `camera-vs19_450_047` 2025-03-19 Risoluzione n. 6-00165 BOSCHI MARIA ELENA (IVICRE) ed altri - Votazione Risoluzione 6_00165
- `camera-vs19_450_046` 2025-03-19 Risoluzione n. 6-00164 MANTOVANI LUCREZIA MARIA BENEDETTA (FDI), CANDIANI STEFANO (LEGA), ROSSELLO CRISTINA (F
- `camera-vs19_450_044` 2025-03-19 Risoluzione n. 6-00162 BRAGA CHIARA (PD-IDP) ed altri - Votazione Risoluzione 6_00162
- `camera-vs19_450_001` 2025-03-19 Risoluzione n. 6-00160, ad eccezione dei capoversi secondo, terzo, quarto, quinto, sesto, settimo, ottavo, non
- `camera-vs19_431_062` 2025-02-19 Ordine del giorno n. 9/2245/108 DI SANZO CHRISTIAN DIEGO (PD-IDP) - Votazione Ordine del giorno 9/2245/108 DDL
- `camera-vs19_431_054` 2025-02-19 Ordine del giorno n. 9/2245/93 ONORI FEDERICA (APERRE) - Votazione Ordine del giorno 9/2245/93 DDL n. 2245
- `camera-vs19_431_037` 2025-02-19 Ordine del giorno n. 9/2245/66 CASO ANTONIO (M5S) - Votazione Ordine del giorno 9/2245/66 DDL n. 2245
- `camera-vs19_431_026` 2025-02-19 Ordine del giorno n. 9/2245/54 ALIFANO ENRICA (M5S) - Votazione Ordine del giorno 9/2245/54 DDL n. 2245
- `camera-vs19_431_015` 2025-02-19 Ordine del giorno n. 9/2245/40 BAKKALI OUIDAD (PD-IDP) - Votazione Ordine del giorno 9/2245/40 DDL n. 2245
- `camera-vs19_429_024` 2025-02-17 Ordine del giorno n. 9/2184/42 CANTONE LUCIANO (M5S) - Votazione Ordine del giorno 9/2184/42 DDL n. 2184
- `camera-vs19_429_023` 2025-02-17 Ordine del giorno n. 9/2184/41 CAROTENUTO DARIO (M5S) - Votazione Ordine del giorno 9/2184/41 DDL n. 2184
- `camera-vs19_429_020` 2025-02-17 Ordine del giorno n. 9/2184/37 D'ORSO VALENTINA (M5S) - Votazione Ordine del giorno 9/2184/37 DDL n. 2184
- `camera-vs19_429_019` 2025-02-17 Ordine del giorno n. 9/2184/36 BARZOTTI VALENTINA (M5S) - Votazione Ordine del giorno 9/2184/36 DDL n. 2184
- `camera-vs19_429_018` 2025-02-17 Ordine del giorno n. 9/2184/35 PELLEGRINI MARCO (M5S) - Votazione Ordine del giorno 9/2184/35 DDL n. 2184
- `camera-vs19_429_017` 2025-02-17 Ordine del giorno n. 9/2184/34 BALDINO VITTORIA (M5S) - Votazione Ordine del giorno 9/2184/34 DDL n. 2184
- `camera-vs19_429_015` 2025-02-17 Ordine del giorno n. 9/2184/29 SILVESTRI FRANCESCO (M5S) - Votazione Ordine del giorno 9/2184/29 DDL n. 2184
- `camera-vs19_423_017` 2025-02-06 Ordine del giorno n. 9/2183/137 BONETTI ELENA (APERRE) - Votazione Ordine del giorno 9/2183/137 DDL n. 2183
- `camera-vs19_422_047` 2025-02-05 Ordine del giorno n. 9/2183/111 FERRARA ANTONIO (M5S) - Votazione Ordine del giorno 9/2183/111 DDL n. 2183
- `camera-vs19_402_170` 2024-12-20 Ordine del giorno n. 9/2112-bis/219 PRESTIPINO PATRIZIA (PD-IDP) - Votazione Ordine del giorno 9/2112-bis/219 
- `camera-vs19_402_117` 2024-12-20 Ordine del giorno n. 9/2112-bis/107 CAROTENUTO DARIO (M5S) - Votazione Ordine del giorno 9/2112-bis/107 DDL n.
- `camera-vs19_402_077` 2024-12-20 Ordine del giorno n. 9/2112-bis/65 COLUCCI ALFONSO (M5S) - Votazione Ordine del giorno 9/2112-bis/65 DDL n. 21
- `camera-vs19_399_030` 2024-12-17 Risoluzione n. 6-00145, limitatamente alle restanti parti della parte dispositiva, FARAONE DAVIDE (IVICRE) ed 
- `camera-vs19_399_028` 2024-12-17 Risoluzione n. 6-00145, limitatamente ai capoversi secondo, terzo, quarto, quinto, sesto, ottavo, decimo e dod
- `camera-vs19_399_021` 2024-12-17 Risoluzione n. 6-00143, limitatamente alle restanti parti della parte dispositiva, SILVESTRI FRANCESCO (M5S) e
- `camera-vs19_399_018` 2024-12-17 Risoluzione n. 6-00143, limitatamente alla lettera d) del capoverso terzo della parte dispositiva, SILVESTRI F
- `camera-vs19_399_017` 2024-12-17 Risoluzione n. 6-00143, limitatamente alla lettera c) del capoverso terzo della parte dispositiva, SILVESTRI F
- `camera-vs19_399_016` 2024-12-17 Risoluzione n. 6-00143, limitatamente alla lettera b) del capoverso terzo della parte dispositiva, SILVESTRI F
- `camera-vs19_388_001` 2024-11-27 Conversione decreto lavoratori stranieri, caporalato, flussi migratori
- `camera-vs19_387_092` 2024-11-26 Fiducia conversione decreto lavoratori stranieri, caporalato, flussi migratori
- `camera-vs19_387_091` 2024-11-26 Ordine del giorno n. 9/2088-AR/98 MAGI RICCARDO (M-+EUR) - Votazione Ordine del giorno 9/2088-AR/98 DDL n. 208
- `camera-vs19_387_087` 2024-11-26 Ordine del giorno n. 9/2088-AR/90 FERRARA ANTONIO (M5S) - Votazione Ordine del giorno 9/2088-AR/90 DDL n. 2088
- `camera-vs19_387_086` 2024-11-26 Ordine del giorno n. 9/2088-AR/89 RICCIARDI MARIANNA (M5S) - Votazione Ordine del giorno 9/2088-AR/89 DDL n. 2
- `camera-vs19_387_085` 2024-11-26 Ordine del giorno n. 9/2088-AR/88 GUBITOSA MICHELE (M5S) - Votazione Ordine del giorno 9/2088-AR/88 DDL n. 208
- `camera-vs19_387_082` 2024-11-26 Ordine del giorno n. 9/2088-AR/85 SPORTIELLO GILDA (M5S) - Votazione Ordine del giorno 9/2088-AR/85 DDL n. 208
- `camera-vs19_387_081` 2024-11-26 Ordine del giorno n. 9/2088-AR/84 FENU EMILIANO (M5S) - Votazione Ordine del giorno 9/2088-AR/84 DDL n. 2088
- `camera-vs19_387_080` 2024-11-26 Ordine del giorno n. 9/2088-AR/83 SCUTELLA' ELISA (M5S) - Votazione Ordine del giorno 9/2088-AR/83 DDL n. 2088
- `camera-vs19_387_079` 2024-11-26 Ordine del giorno n. 9/2088-AR/82 IARIA ANTONINO (M5S) - Votazione Ordine del giorno 9/2088-AR/82 DDL n. 2088
- `camera-vs19_387_069` 2024-11-26 Ordine del giorno n. 9/2088-AR/72 QUARTINI ANDREA (M5S) - Votazione Ordine del giorno 9/2088-AR/72 DDL n. 2088
- `camera-vs19_387_066` 2024-11-26 Ordine del giorno n. 9/2088-AR/69 TORTO DANIELA (M5S) - Votazione Ordine del giorno 9/2088-AR/69 DDL n. 2088
- `camera-vs19_387_065` 2024-11-26 Ordine del giorno n. 9/2088-AR/68 FONTANA ILARIA (M5S) - Votazione Ordine del giorno 9/2088-AR/68 DDL n. 2088
- `camera-vs19_387_063` 2024-11-26 Ordine del giorno n. 9/2088-AR/66 PAVANELLI EMMA (M5S) - Votazione Ordine del giorno 9/2088-AR/66 DDL n. 2088
- `camera-vs19_387_062` 2024-11-26 Ordine del giorno n. 9/2088-AR/65 PELLEGRINI MARCO (M5S) - Votazione Ordine del giorno 9/2088-AR/65 DDL n. 208
- `camera-vs19_387_061` 2024-11-26 Ordine del giorno n. 9/2088-AR/64 SANTILLO AGOSTINO (M5S) - Votazione Ordine del giorno 9/2088-AR/64 DDL n. 20
- `camera-vs19_387_059` 2024-11-26 Ordine del giorno n. 9/2088-AR/62 CAPPELLETTI ENRICO (M5S) - Votazione Ordine del giorno 9/2088-AR/62 DDL n. 2
- `camera-vs19_387_058` 2024-11-26 Ordine del giorno n. 9/2088-AR/61 COLUCCI ALFONSO (M5S) - Votazione Ordine del giorno 9/2088-AR/61 DDL n. 2088
- `camera-vs19_387_054` 2024-11-26 Ordine del giorno n. 9/2088-AR/57 SILVESTRI FRANCESCO (M5S) - Votazione Ordine del giorno 9/2088-AR/57 DDL n. 
- `camera-vs19_387_052` 2024-11-26 Ordine del giorno n. 9/2088-AR/55 CAROTENUTO DARIO (M5S) - Votazione Ordine del giorno 9/2088-AR/55 DDL n. 208
- `camera-vs19_387_048` 2024-11-26 Ordine del giorno n. 9/2088-AR/51 DELL'OLIO GIANMAURO (M5S) - Votazione Ordine del giorno 9/2088-AR/51 DDL n. 
- `camera-vs19_387_041` 2024-11-26 Ordine del giorno n. 9/2088-AR/44 SIMIANI MARCO (PD-IDP) - Votazione Ordine del giorno 9/2088-AR/44 DDL n. 208
- `camera-vs19_387_040` 2024-11-26 Ordine del giorno n. 9/2088-AR/43 DE LUCA PIERO (PD-IDP) - Votazione Ordine del giorno 9/2088-AR/43 DDL n. 208
- `camera-vs19_387_038` 2024-11-26 Ordine del giorno n. 9/2088-AR/41, come riformulato, BAKKALI OUIDAD (PD-IDP) - Votazione Ordine del giorno 9/2
- `camera-vs19_387_030` 2024-11-26 Ordine del giorno n. 9/2088-AR/33 GIANASSI FEDERICO (PD-IDP) - Votazione Ordine del giorno 9/2088-AR/33 DDL n.
- `camera-vs19_387_024` 2024-11-26 Ordine del giorno n. 9/2088-AR/27 RICCIARDI TONI (PD-IDP) - Votazione Ordine del giorno 9/2088-AR/27 DDL n. 20
- `camera-vs19_387_010` 2024-11-26 Ordine del giorno n. 9/2088-AR/11 ONORI FEDERICA (APERRE) - Votazione Ordine del giorno 9/2088-AR/11 DDL n. 20
- `camera-vs19_387_004` 2024-11-26 Ordine del giorno n. 9/2088-AR/5 BONELLI ANGELO (AVS) - Votazione Ordine del giorno 9/2088-AR/5 DDL n. 2088
- `camera-vs19_387_003` 2024-11-26 Ordine del giorno n. 9/2088-AR/4 BORRELLI FRANCESCO EMILIO (AVS) - Votazione Ordine del giorno 9/2088-AR/4 DDL
- `camera-vs19_365_019` 2024-10-15 RIS 6-135 - CPV 1,5,8,9 DISP - Votazione Risoluzione 6_00135
- `camera-vs19_354_028` 2024-09-25 Mozione n. 1-00324, limitatamente al capoverso primo, lettera h), della parte dispositiva RICHETTI MATTEO (APE
- `camera-vs19_354_027` 2024-09-25 Mozione n. 1-00324, limitatamente al capoverso primo, lettera g), della parte dispositiva RICHETTI MATTEO (APE
- `camera-vs19_354_026` 2024-09-25 Mozione n. 1-00324, limitatamente al capoverso primo, lettera f), della parte dispositiva RICHETTI MATTEO (APE
- `camera-vs19_354_025` 2024-09-25 Mozione n. 1-00324, limitatamente al capoverso primo, lettera e), della parte dispositiva RICHETTI MATTEO (APE
- `camera-vs19_354_024` 2024-09-25 Mozione n. 1-00324, limitatamente al capoverso primo, lettera d), della parte dispositiva RICHETTI MATTEO (APE
- `camera-vs19_354_023` 2024-09-25 Mozione n. 1-00324, limitatamente al capoverso primo, lettera c), della parte dispositiva RICHETTI MATTEO (APE
- `camera-vs19_354_022` 2024-09-25 Mozione n. 1-00324, limitatamente al capoverso primo, lettera b), della parte dispositiva RICHETTI MATTEO (APE
- `camera-vs19_354_021` 2024-09-25 Mozione n. 1-00324, limitatamente al capoverso primo, lettera a), della parte dispositiva RICHETTI MATTEO (APE
- `camera-vs19_354_020` 2024-09-25 Mozione n. 1-00323, limitatamente al capoverso primo, lettera f), della parte dispositiva FARAONE DAVIDE (IVIC
- `camera-vs19_354_019` 2024-09-25 Mozione n. 1-00323, limitatamente al capoverso primo, lettera e), della parte dispositiva FARAONE DAVIDE (IVIC
- `camera-vs19_354_018` 2024-09-25 Mozione n. 1-00323, limitatamente al capoverso primo, lettera d), della parte dispositiva FARAONE DAVIDE (IVIC
- `camera-vs19_354_017` 2024-09-25 Mozione n. 1-00323, limitatamente al capoverso primo, lettera c), della parte dispositiva FARAONE DAVIDE (IVIC
- `camera-vs19_354_016` 2024-09-25 Mozione n. 1-00323, limitatamente al capoverso primo, lettera b), della parte dispositiva FARAONE DAVIDE (IVIC
- `camera-vs19_354_015` 2024-09-25 Mozione n. 1-00323, limitatamente al capoverso primo, lettera a), della parte dispositiva FARAONE DAVIDE (IVIC
- `camera-vs19_354_014` 2024-09-25 Mozione n. 1-00320 BALDINO VITTORIA (M5S) ed altri
- `camera-vs19_354_013` 2024-09-25 Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera n), della parte dispositiva
- `camera-vs19_354_012` 2024-09-25 Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera m), della parte dispositiva
- `camera-vs19_354_011` 2024-09-25 Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera l), della parte dispositiva
- `camera-vs19_354_010` 2024-09-25 Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera i), della parte dispositiva
- `camera-vs19_354_009` 2024-09-25 Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera h), della parte dispositiva
- `camera-vs19_354_008` 2024-09-25 Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera g), della parte dispositiva
- `camera-vs19_354_007` 2024-09-25 Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera f), della parte dispositiva
- `camera-vs19_354_006` 2024-09-25 Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera e), della parte dispositiva
- `camera-vs19_354_005` 2024-09-25 Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera d), della parte dispositiva
- `camera-vs19_354_004` 2024-09-25 Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera c), della parte dispositiva
- `camera-vs19_354_003` 2024-09-25 Mozione n. 1-00314 (Nuova formulazione), limitatamente al capoverso primo, lettera b), della parte dispositiva
- `camera-vs19_354_002` 2024-09-25 Mozione n. 1-00314 (Nuova formulazione), limitatamente al primo capoverso, lettera a), della parte dispositiva
- `camera-vs19_349_111` 2024-09-18 Ordine del giorno n. 9/1660/79 MORFINO DANIELA (M5S)
- `camera-vs19_349_098` 2024-09-18 Ordine del giorno n. 9/1660/65 FARAONE DAVIDE (IVICRE) - Votazione Ordine del giorno 9/1660/65 DDL n. 1660
- `camera-vs19_349_094` 2024-09-18 Ordine del giorno n. 9/1660/61 ZANELLA LUANA (AVS) - Votazione Ordine del giorno 9/1660/61 DDL n. 1660
- `camera-vs19_349_053` 2024-09-18 Ordine del giorno n. 9/1660/19 BALDINO VITTORIA (M5S) - Votazione Ordine del giorno 9/1660/19 DDL n. 1660
- `camera-vs19_349_047` 2024-09-18 Ordine del giorno n. 9/1660/13 RICHETTI MATTEO (APERRE) - Votazione Ordine del giorno 9/1660/13 DDL n. 1660
- `camera-vs19_345_082` 2024-09-12 Dichiarazione di urgenza della proposta di legge n. 617: Modifiche alla legge 5 febbraio 1992, n. 91, recante 
- `camera-vs19_344_039` 2024-09-11 Emendamento 9.1004 ZARATTI FILIBERTO (AVS) - Votazione Emendamento 9.1004 DDL n. 1660
- `camera-vs19_344_038` 2024-09-11 Emendamento 9.1012 BAKKALI OUIDAD (PD-IDP) - Votazione Emendamento 9.1012 DDL n. 1660
- `camera-vs19_344_037` 2024-09-11 Emendamento 9.1010 RICHETTI MATTEO (APERRE) - Votazione Emendamento 9.1010 DDL n. 1660
- `camera-vs19_344_036` 2024-09-11 Emendamento 9.1005 ZANELLA LUANA (AVS) - Votazione Emendamento 9.1005 DDL n. 1660
- `camera-vs19_344_035` 2024-09-11 Emendamento 9.1013 BAKKALI OUIDAD (PD-IDP) - Votazione Emendamento 9.1013 DDL n. 1660
- `camera-vs19_332_015` 2024-07-24 Ordine del giorno n. 9/1952/7 CAROTENUTO DARIO (M5S)
- `camera-vs19_326_061` 2024-07-16 Ordine del giorno n. 9/1902/80 BERRUTO MAURO (PD-IDP) - Votazione Ordine del giorno 9/1902/80 DDL n. 1902
- `camera-vs19_314_075` 2024-06-26 Ordine del giorno n. 9/1737/2 AURIEMMA CARMELA (M5S) - Votazione Ordine del giorno 9/1737/2 PDL n. 1737
- `camera-vs19_314_006` 2024-06-26 Risoluzione n. 6-00121, sul capoverso quinto della parte dispositiva, FARAONE DAVIDE (IVICRE) ed altri - Votaz
- `camera-vs19_281_043` 2024-04-17 Ordine del giorno n. 9/1752/66 CARMINA IDA (M5S) - Votazione Ordine del giorno 9/1752/66 DDL n. 1752
- `camera-vs19_266_013` 2024-03-20 Risoluzione n. 6-00105, limitatamente ai capoversi settimo e undicesimo della parte dispositiva, RICHETTI MATT
- `camera-vs19_266_007` 2024-03-20 Risoluzione n. 6-00104, ad eccezione dei capoversi secondo, quarto, sesto, ottavo, dodicesimo, diciassettesimo
- `camera-vs19_266_002` 2024-03-20 Risoluzione n. 6-00102, limitatamente ai capoversi diciottesimo e diciannovesimo della parte dispositiva, GIGL
- `camera-vs19_237_025` 2024-01-31 Risoluzione n. 6-00070, ad eccezione dell'impegno n. 20, BRUNO RAFFAELE (M5S) ed altri (DOC LXXXVI 1) - Votazi
- `camera-vs19_232_068` 2024-01-24 Ratifica accordo Italia-Albania in tema di immigrazione
- `camera-vs19_232_067` 2024-01-24 Ordine del giorno n. 9/1620/18 BORRELLI FRANCESCO EMILIO (AVS) - Votazione Ordine del giorno 9/1620/18 DDL n. 
- `camera-vs19_232_061` 2024-01-24 Ordine del giorno n. 9/1620/12 BONELLI ANGELO (AVS) - Votazione Ordine del giorno 9/1620/12 DDL n. 1620
- `camera-vs19_232_058` 2024-01-24 Ordine del giorno n. 9/1620/9 ZANELLA LUANA (AVS) - Votazione Ordine del giorno 9/1620/9 DDL n. 1620
- `camera-vs19_232_054` 2024-01-24 Ordine del giorno n. 9/1620/5 BONAFE' SIMONA (PD-IDP) - Votazione Ordine del giorno 9/1620/5 DDL n. 1620
- `camera-vs19_232_014` 2024-01-24 Emendamento 4.28 BONAFE' SIMONA (PD-IDP) - Votazione Emendamento 4.28 DDL n. 1620
- `camera-vs19_232_010` 2024-01-24 Emendamento 4.24 BONAFE' SIMONA (PD-IDP) - Votazione Emendamento 4.24 DDL n. 1620
- `camera-vs19_232_003` 2024-01-24 Emendamento 4.6 ROSATO ETTORE (APERRE) - Votazione Emendamento 4.6 DDL n. 1620
- `camera-vs19_231_038` 2024-01-23 Emendamento 3.61 BONAFE' SIMONA (PD-IDP) - Votazione Emendamento 3.61 DDL n. 1620
- `camera-vs19_231_026` 2024-01-23 Emendamento 3.37 FRATOIANNI NICOLA (AVS) - Votazione Emendamento 3.37 DDL n. 1620
- `camera-vs19_231_022` 2024-01-23 Emendamento 3.31 BONAFE' SIMONA (PD-IDP) - Votazione Emendamento 3.31 DDL n. 1620
- `camera-vs19_231_021` 2024-01-23 Emendamento 3.30 BONAFE' SIMONA (PD-IDP) - Votazione Emendamento 3.30 DDL n. 1620
- `camera-vs19_231_017` 2024-01-23 Identici emendamenti 3.28 SCHULLIAN MANFRED (M-MIN) e 3.29 BONAFE' SIMONA (PD-IDP) - Votazione Emendamento 3.2
- `camera-vs19_228_002` 2024-01-17 Risoluzione n. 6-00085 ZANELLA LUANA (AVS) ed altri - Votazione Risoluzione 6_00085
- `camera-vs19_222_031` 2024-01-09 Emendamento 1.30 COLUCCI ALFONSO (M5S) - Votazione Emendamento 1.30 DDL n. 1624
- `camera-vs19_222_019` 2024-01-09 Emendamento 1.9 BONELLI ANGELO (AVS) - Votazione Emendamento 1.9 DDL n. 1624
- `camera-vs19_219_016` 2023-12-28 Emendamento 1.16 D'ORSO VALENTINA (M5S) - Votazione Emendamento 1.16 DDL n. 1627
- `camera-vs19_219_001` 2023-12-28 Emendamento 1.1 BARZOTTI VALENTINA (M5S) - Votazione Emendamento 1.1 DDL n. 1627
- `camera-vs19_212_004` 2023-12-12 Risoluzione n. 6-00073 MOLINARI RICCARDO (LEGA), FOTI TOMMASO (FDI), BARELLI PAOLO (FI-PPE), LUPI MAURIZIO (NM
- `camera-vs19_212_003` 2023-12-12 Risoluzione n. 6-00072, sulla premessa, congiuntamente ai capoversi quarto, quinto e settimo della parte dispo
- `camera-vs19_204_047` 2023-11-28 Conversione decreto immigrazione e sicurezza
- `camera-vs19_204_036` 2023-11-28 Ordine del giorno n. 9/1458/73 ASCARI STEFANIA (M5S) - Votazione Ordine del giorno 9/1458/73 DDL n. 1458
- `camera-vs19_204_033` 2023-11-28 Ordine del giorno n. 9/1458/70 CANTONE LUCIANO (M5S) - Votazione Ordine del giorno 9/1458/70 DDL n. 1458
- `camera-vs19_204_029` 2023-11-28 Ordine del giorno n. 9/1458/67, limitatamente alla parte dispositiva, LOMUTI ARNALDO (M5S) - Votazione Ordine 
- `camera-vs19_204_022` 2023-11-28 Ordine del giorno n. 9/1458/60 SCUTELLA' ELISA (M5S) - Votazione Ordine del giorno 9/1458/60 DDL n. 1458
- `camera-vs19_204_019` 2023-11-28 Ordine del giorno n. 9/1458/57 DI LAURO CARMEN (M5S) - Votazione Ordine del giorno 9/1458/57 DDL n. 1458
- `camera-vs19_204_018` 2023-11-28 Ordine del giorno n. 9/1458/56 DONNO LEONARDO (M5S) - Votazione Ordine del giorno 9/1458/56 DDL n. 1458
- `camera-vs19_204_016` 2023-11-28 Ordine del giorno n. 9/1458/54 COLUCCI ALFONSO (M5S) - Votazione Ordine del giorno 9/1458/54 DDL n. 1458
- `camera-vs19_204_014` 2023-11-28 Ordine del giorno n. 9/1458/52 QUARTINI ANDREA (M5S) - Votazione Ordine del giorno 9/1458/52 DDL n. 1458
- `camera-vs19_204_007` 2023-11-28 Ordine del giorno n. 9/1458/42 MARI FRANCESCO (AVS) - Votazione Ordine del giorno 9/1458/42 DDL n. 1458
- `camera-vs19_204_005` 2023-11-28 Ordine del giorno n. 9/1458/39 FRATOIANNI NICOLA (AVS) - Votazione Ordine del giorno 9/1458/39 DDL n. 1458
- `camera-vs19_204_004` 2023-11-28 Ordine del giorno n. 9/1458/38 PASTORINO LUCA (MISTO) - Votazione Ordine del giorno 9/1458/38 DDL n. 1458
- `camera-vs19_203_034` 2023-11-27 Fiducia conversione decreto immigrazione e sicurezza
- `camera-vs19_199_010` 2023-11-21 Risoluzione n. 6-00068, sul capoverso dodicesimo della parte dispositiva, COLUCCI ALFONSO (M5S) ed altri - Vot
- `camera-vs19_199_009` 2023-11-21 Risoluzione n. 6-00068, sul capoverso ottavo della parte dispositiva, COLUCCI ALFONSO (M5S) ed altri - Votazio
- `camera-vs19_199_004` 2023-11-21 Risoluzione n. 6-00068, ad eccezione del capoversi primo, secondo, quarto, sesto, ottavo, dodicesimo e quattor
- `camera-vs19_199_002` 2023-11-21 Risoluzione n. 6-00067, sulla parte dispositiva, come riformulata, BRAGA CHIARA (PD-IDP), ZANELLA LUANA (AVS),
- `camera-vs19_187_020` 2023-10-30 Ordine del giorno n. 9/1416/33 PELLEGRINI MARCO (M5S) - Votazione Ordine del giorno 9/1416/33 DDL n. 1416
- `camera-vs19_184_102` 2023-10-25 Risoluzione n. 6-00065, ad eccezione dei capoversi primo, secondo, terzo e settimo della parte dispositiva, RI
- `camera-vs19_184_096` 2023-10-25 Risoluzione n. 6-00061 SCUTELLA' ELISA (M5S) - Votazione Risoluzione 6_00061
- `camera-vs19_184_095` 2023-10-25 Risoluzione n. 6-00060 FOTI TOMMASO (FDI), MOLINARI RICCARDO (LEGA), BARELLI PAOLO (FI-PPE), LUPI MAURIZIO (NM
- `camera-vs19_184_094` 2023-10-25 Risoluzione n. 6-00059 ZANELLA LUANA (AVS) ed altri - Votazione Risoluzione 6_00059
- `camera-vs19_179_010` 2023-10-17 Mozione n. 1-00191 (Nuova formulazione), sui capoversi settimo, nono e dodicesimo della parte dispositiva, BRA
- `camera-vs19_128_015` 2023-06-28 Risoluzione n. 6-00042, limitatamente alla parte dispositiva, ad eccezione dei capoversi terzo e quinto, ZANEL
- `camera-vs19_128_007` 2023-06-28 Risoluzione n. 6-00040, ad eccezione delle lettere a) e b) del capoverso primo, della parte dispositiva, SCERR
- `camera-vs19_128_002` 2023-06-28 Risoluzione n. 6-00038, limitatamente ai capoversi primo, secondo, terzo, quinto riformulato, sesto e settimo 
- `camera-vs19_114_050` 2023-06-06 Ordine del giorno n. 9/1114/89 PORTA FABIO (PD-IDP) - Votazione Ordine del giorno 9/1114/89 DDL n. 1114
- `camera-vs19_097_077` 2023-05-04 Ordine del giorno n. 9/1112/84 BORRELLI FRANCESCO EMILIO (AVS) - Votazione Ordine del giorno 9/1112/84 DDL n. 
- `camera-vs19_097_076` 2023-05-04 Ordine del giorno n. 9/1112/83, limitatamente alla parte dispositiva, DORI DEVIS (AVS) - Votazione Ordine del 
- `camera-vs19_097_072` 2023-05-04 Ordine del giorno n. 9/1112/79 GIANASSI FEDERICO (PD-IDP) - Votazione Ordine del giorno 9/1112/79 DDL n. 1112
- `camera-vs19_097_070` 2023-05-04 Ordine del giorno n. 9/1112/77 FORATTINI ANTONELLA (PD-IDP) - Votazione Ordine del giorno 9/1112/77 DDL n. 111
- `camera-vs19_097_067` 2023-05-04 Ordine del giorno n. 9/1112/74 IACONO GIOVANNA (PD-IDP) - Votazione Ordine del giorno 9/1112/74 DDL n. 1112
- `camera-vs19_097_066` 2023-05-04 Ordine del giorno n. 9/1112/73 SCOTTO ARTURO (PD-IDP) - Votazione Ordine del giorno 9/1112/73 DDL n. 1112
- `camera-vs19_097_024` 2023-05-04 Ordine del giorno n. 9/1112/31 ZANELLA LUANA (AVS) - Votazione Ordine del giorno 9/1112/31 DDL n. 1112
- `camera-vs19_097_022` 2023-05-04 Ordine del giorno n. 9/1112/29 RICCIARDI RICCARDO (M5S) - Votazione Ordine del giorno 9/1112/29 DDL n. 1112
- `camera-vs19_097_020` 2023-05-04 Ordine del giorno n. 9/1112/27 DI LAURO CARMEN (M5S) - Votazione Ordine del giorno 9/1112/27 DDL n. 1112
- `camera-vs19_097_008` 2023-05-04 Ordine del giorno n. 9/1112/9 BALDINO VITTORIA (M5S) - Votazione Ordine del giorno 9/1112/9 DDL n. 1112
- `camera-vs19_097_005` 2023-05-04 Ordine del giorno n. 9/1112/6 AURIEMMA CARMELA (M5S) - Votazione Ordine del giorno 9/1112/6 DDL n. 1112
- `camera-vs19_097_002` 2023-05-04 Ordine del giorno n. 9/1112/2 (Versione corretta) CANDIANI STEFANO (LEGA) - Votazione Ordine del giorno 9/1112
- `camera-vs19_077_025` 2023-03-28 Ordine del giorno n. 9/939/19, limitatamente alle premesse e ai capoversi primo, secondo, quarto e quinto dell
- `camera-vs19_077_004` 2023-03-28 Emendamento 1.8 AURIEMMA CARMELA (M5S) - Votazione Emendamento 1.8 DDL n. 0939
- `camera-vs19_073_009` 2023-03-22 Risoluzione n. 6-00025, limitatamente ai capoversi sesto, decimo e undicesimo della parte dispositiva, MOLINAR
- `camera-vs19_073_003` 2023-03-22 Risoluzione n. 6-00023, come riformulata, ad eccezione dei capoversi settimo, ottavo, decismo, dodicesimo, qua
- `camera-vs19_073_001` 2023-03-22 Risoluzione n. 6-00022, ad eccezione della lettera a) del capoverso primo della parte dispositiva, SILVESTRI F
- `camera-vs19_057_051` 2023-02-23 Ordine del giorno n. 9/888/42, nel testo riformulato, GRIMALDI MARCO (AVS) - Votazione Ordine del giorno 9/888
- `camera-vs19_052_001` 2023-02-15 Conversione decreto flussi migratori
- `camera-vs19_051_036` 2023-02-14 Ordine del giorno n. 9/750/43 QUARTINI ANDREA (M5S) - Votazione Ordine del giorno 9/750/43 DDL n. 0750
- `camera-vs19_051_033` 2023-02-14 Ordine del giorno n. 9/750/40 COLUCCI ALFONSO (M5S) - Votazione Ordine del giorno 9/750/40 DDL n. 0750
- `camera-vs19_051_031` 2023-02-14 Ordine del giorno n. 9/750/37 CARMINA IDA (M5S) - Votazione Ordine del giorno 9/750/37 DDL n. 0750
- `camera-vs19_051_030` 2023-02-14 Ordine del giorno n. 9/750/36 IARIA ANTONINO (M5S) - Votazione Ordine del giorno 9/750/36 DDL n. 0750
- `camera-vs19_051_025` 2023-02-14 Ordine del giorno n. 9/750/31 RICCIARDI TONI (PD-IDP) - Votazione Ordine del giorno 9/750/31 DDL n. 0750
- `camera-vs19_051_010` 2023-02-14 Ordine del giorno n. 9/750/14 MARI FRANCESCO (AVS) - Votazione Ordine del giorno 9/750/14 DDL n. 0750
- `camera-vs19_051_009` 2023-02-14 Ordine del giorno n. 9/750/13 FRATOIANNI NICOLA (AVS) - Votazione Ordine del giorno 9/750/13 DDL n. 0750
- `camera-vs19_051_007` 2023-02-14 Ordine del giorno n. 9/750/11 EVI ELEONORA (AVS) - Votazione Ordine del giorno 9/750/11 DDL n. 0750
- `camera-vs19_051_006` 2023-02-14 Ordine del giorno n. 9/750/10 GHIRRA FRANCESCA (AVS) - Votazione Ordine del giorno 9/750/10 DDL n. 0750
- `camera-vs19_051_002` 2023-02-14 Ordine del giorno n. 9/750/5 D'ALESSIO ANTONIO (AIV-RE) - Votazione Ordine del giorno 9/750/5 DDL n. 0750
- `camera-vs19_051_001` 2023-02-14 Ordine del giorno n. 9/750/4 FARAONE DAVIDE (AIV-RE) - Votazione Ordine del giorno 9/750/4 DDL n. 0750
- `camera-vs19_046_003` 2023-01-31 Emendamento 1.100 PROVENZANO GIUSEPPE (PD-IDP) - Votazione Emendamento 1.100 PDL n. 0303
- `camera-vs19_027_045` 2022-12-23 Ordine del giorno n. 9/643-BIS/40 BOLDRINI LAURA (PD-IDP) - Votazione Ordine del giorno 9/643-BIS/40 DDL n. 06
- `camera-vs19_024_006` 2022-12-13 Risoluzione n. 6-00009, come riformulata, RICHETTI MATTEO (AIV-RE) ed altri - Votazione Risoluzione 6_00009
- `camera-vs19_024_001` 2022-12-13 Risoluzione n. 6-00007 FOTI TOMMASO (FDI), MOLINARI RICCARDO (LEGA), CATTANEO ALESSANDRO (FI-PPE), LUPI MAURIZ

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

