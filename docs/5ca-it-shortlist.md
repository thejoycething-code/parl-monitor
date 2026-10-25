# Italy 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-10-25, by rules, no AI call. **This list confirms nothing.** It ranks the 164 readings waiting in `config/it_stance.yaml` (2 proposed, 13 procedural, 149 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-it-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc it --confirm camera-vs19_563_004 camera-vs19_563_003 camera-vs19_576_018 camera-vs19_576_001 camera-vs19_576_014 camera-vs19_576_016 camera-vs19_576_017 camera-vs19_576_019 camera-vs19_576_021 camera-vs19_576_022 camera-vs19_576_032 --by 'Christopher Joyce'

## Top 20

### 1. `camera-vs19_563_004` DDL 2423-A E AB - Q PREG MERITO N 1 - Votazione

- **Why first (85 points):** a motion to reject the text; the last such vote on its bill; watched bill 19/C.2423; values proposed: one tick to sign; meaning line ready; this year.
- **When / result:** 2025-11-11; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to reject 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)) outright at this stage (a motion to reject); **Contrario** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed:** Favorevole -2, Contrario +2
  - Voted Favorevole on 19/C.2423 (Consenso informato in ambito scolastico: parents' prior consent to sex and relationships e): for rejecting it, against CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Favorevole 0, Contrario 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_563_004 --by 'Christopher Joyce'`

### 2. `camera-vs19_563_003` DDL 2423-A E AB - Q PREG COST 1,2,3 - Votazione

- **Why first (75 points):** a motion to reject the text; watched bill 19/C.2423; values proposed: one tick to sign; meaning line ready; this year.
- **When / result:** 2025-11-11; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to reject 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)) outright at this stage (a motion to reject); **Contrario** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed:** Favorevole -2, Contrario +2
  - Voted Favorevole on 19/C.2423 (Consenso informato in ambito scolastico: parents' prior consent to sex and relationships e): for rejecting it, against CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Favorevole 0, Contrario 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_563_003 --by 'Christopher Joyce'`

### 3. `camera-vs19_618_002` MOZ 1-518 NF RIF CPV 2,3,8,13 DISP - Votazione

- **Why first (44 points):** tier 1; close-ish: 124-151; split FI-PPE, LEGA, M-ALT, NM-M-C (6 against their group); this year.
- **When / result:** 2026-02-18; Camera; Respinta
- **Area:** conversion practices, sex-based rights, parental rights and education, free speech and civil liberties, prostitution and trafficking
- **Lobbies:** Favorevole: PD-IDP 56, M5S 39, APERRE 7, AVS 7, M-MIN 4, IVICRE 3, M-+EUR 2, M-ALT 2, FI-PPE 2, LEGA 1, NM-M-C 1. Contrario: FDI 79, LEGA 34, FI-PPE 32, NM-M-C 4, M-ALT 2
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('MOZ 1-518 NF RIF CPV 2,3,8,13 DISP - Votazione'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('MOZ 1-518 NF RIF CPV 2,3,8,13 DISP - Votazione'): read the question put, then write ye))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_618_002` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_618_002 --by 'Christopher Joyce'`

### 4. `camera-vs19_576_018` ARTICOLO 3 - Votazione Articolo 3

- **Why first (40 points):** amendment-level (lower); watched bill 19/C.2423; contested: 138-104; split FI-PPE, NM(N-C-U-I)-M (2 against their group); meaning line ready; this year.
- **When / result:** 2025-12-02; Camera; Approvata
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt article 3 of 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Final vote on article 3, the financial neutrality clause; no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_018 --by 'Christopher Joyce'`

### 5. `camera-vs19_576_001` DDL 2423-A E ABB - EM 1.144 - Votazione

- **Why first (36 points):** amendment-level (lower); watched bill 19/C.2423; contested: 101-147; split MISTO (1 against their group); meaning line ready; this year.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Drops the words on schools using their own flexibility to provide alternative activities; a drafting change with no )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_001 --by 'Christopher Joyce'`

### 6. `camera-vs19_576_003` EM 1.145 - Votazione

- **Why first (36 points):** amendment-level (lower); watched bill 19/C.2423; contested: 103-151; split MISTO (1 against their group); meaning line ready; this year.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('EM 1.145 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Check)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_576_003` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_003 --by 'Christopher Joyce'`

### 7. `camera-vs19_576_014` EM 2.26 - Votazione

- **Why first (36 points):** amendment-level (lower); watched bill 19/C.2423; contested: 99-137; split FI-PPE (1 against their group); meaning line ready; this year.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt amendment 2 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Requires the school board to set expert selection criteria yearly before the school year starts; a procedural tweak )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_014 --by 'Christopher Joyce'`

### 8. `camera-vs19_626_001` MOZ 1-545 NF - Votazione

- **Why first (33 points):** tier 1; close-ish: 122-142; split M-ALT (3 against their group); this year.
- **When / result:** 2026-03-04; Camera; Respinta
- **Area:** abortion, sex-based rights, parental rights and education, surrogacy and embryology
- **Lobbies:** Favorevole: PD-IDP 62, M5S 33, AVS 9, APERRE 6, IVICRE 4, M-MIN 4, M-ALT 3, M-+EUR 1. Contrario: FDI 73, LEGA 32, FI-PPE 30, NM-M-C 4, M-ALT 3
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('MOZ 1-545 NF - Votazione'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('MOZ 1-545 NF - Votazione'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_626_001` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_626_001 --by 'Christopher Joyce'`

### 9. `camera-vs19_576_016` EM 3.3 - Votazione

- **Why first (33 points):** amendment-level (lower); watched bill 19/C.2423; contested: 99-138; meaning line ready; this year.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt amendment 3 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Deletes article 3, the financial neutrality clause; no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_016 --by 'Christopher Joyce'`

### 10. `camera-vs19_576_017` EM 3.6 - Votazione

- **Why first (33 points):** amendment-level (lower); watched bill 19/C.2423; contested: 101-140; meaning line ready; this year.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt amendment 3 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Replaces the neutrality clause with EUR 5 million a year for alternative activities; a funding provision with no cle)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_017 --by 'Christopher Joyce'`

### 11. `camera-vs19_576_019` ART AGG 3.02 - Votazione

- **Why first (33 points):** amendment-level (lower); watched bill 19/C.2423; contested: 98-141; meaning line ready; this year.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = adopted additional article 3.02 to the school informed-consent bill (parental consent for school sex education); the record does not give its text; **Contrario** = rejected that additional article, leaving the school informed-consent bill as drafted. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Adds a monitoring and evaluation article on sex and relationships education; reporting provision with no clear effec)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_019 --by 'Christopher Joyce'`

### 12. `camera-vs19_576_021` ODG 9/2423-A E ABB/2 - Votazione Ordine del giorno 9/2423-A E ABB/2

- **Why first (33 points):** amendment-level (lower); watched bill 19/C.2423; contested: 92-134; meaning line ready; this year.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Non-binding motion asking for guidelines on curricular activities and alternative activities; implementation detail )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_021 --by 'Christopher Joyce'`

### 13. `camera-vs19_576_022` ODG 9/2423-A E ABB/3 - Votazione Ordine del giorno 9/2423-A E ABB/3

- **Why first (33 points):** amendment-level (lower); watched bill 19/C.2423; contested: 94-136; meaning line ready; this year.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Non-binding motion asking for funds for school staff to implement the law; no clear stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_022 --by 'Christopher Joyce'`

### 14. `camera-vs19_576_032` ODG 9/2423-A E ABB/14 - Votazione Ordine del giorno 9/2423-A E ABB/14

- **Why first (33 points):** amendment-level (lower); watched bill 19/C.2423; contested: 90-134; meaning line ready; this year.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Non-binding motion for teacher training funds and staffing for classroom supervision; resourcing, no clear stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_032 --by 'Christopher Joyce'`

### 15. `camera-vs19_582_004` MOZ 1-529 - Votazione

- **Why first (32 points):** tier 1; close-ish: 120-143; split M-ALT (1 against their group); this year.
- **When / result:** 2025-12-11; Camera; Respinta
- **Area:** free speech and civil liberties
- **Lobbies:** Favorevole: PD-IDP 57, M5S 38, AVS 9, APERRE 4, IVICRE 4, M-MIN 4, M-ALT 3, M-+EUR 1. Contrario: FDI 80, LEGA 34, FI-PPE 24, NM-M-C 4, M-ALT 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('MOZ 1-529 - Votazione'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('MOZ 1-529 - Votazione'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_582_004` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_582_004 --by 'Christopher Joyce'`

### 16. `camera-vs19_179_020` Mozione n. 1-00193 limitatamente al capoverso trentaduesimo della parte dispositiva, QUARTINI ANDREA (M5S) ed altri - Votazione Mozione 1_00

- **Why first (31 points):** tier 1; close-ish: 134-156; split FDI, FI-PPE, LEGA (6 against their group).
- **When / result:** 2023-10-17; Camera; Respinta; Favorevole 134, Contrario 156, Abstain 7
- **Area:** abortion
- **Lobbies:** Favorevole: PD-IDP 63, M5S 41, AZ-PER-RE 13, AVS 9, FI-PPE 4, MISTO 2, LEGA 1, FDI 1. Contrario: FDI 90, LEGA 41, FI-PPE 21, NM(N-C-U-I)-M 4. Abstain: MISTO 5, LEGA 2
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Mozione n. 1-00193 limitatamente al capoverso trentaduesimo della parte dispositiva, QUARTINI ANDREA (M5S) ed altri - Vo'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Mozione n. 1-00193 limitatamente al capoverso trentaduesimo della parte dispositiva, Q))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_179_020` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_179_020 --by 'Christopher Joyce'`

### 17. `camera-vs19_718_018` ODG 9/3118/10 - Votazione Ordine del giorno 9/3118/10

- **Why first (26 points):** amendment-level (lower); tier 1; contested: 118-157; split MISTO (5 against their group); meaning line quotes the source; recent.
- **When / result:** 2026-10-01; Camera; Respinta; Favorevole 118, Contrario 157, Abstain 4
- **On:** Conversione in legge, con modificazioni, del decreto-legge 7 agosto 2026, n. 143, recante disposizioni urgenti in materia di obbligo di compostabilità di determinate tipologie di imballaggi
- **Area:** assisted dying
- **Lobbies:** Favorevole: PD-IDP 60, M5S 33, AZ-PER-RE 8, IV-C-RE 6, AVS 6, MISTO 5. Contrario: FDI 87, FI-PPE 30, LEGA 29, MISTO 9, NM(N-C-U-I)-M 2. Abstain: MISTO 4
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on the text “Conversione in legge, con modificazioni, del decreto-legge 7 agosto 2026, n. 143, recante…”; **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('ODG 9/3118/10 - Votazione Ordine del giorno 9/3118/10'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('ODG 9/3118/10 - Votazione Ordine del giorno 9/3118/10'): which side is ours depends on its text, whi))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_718_018` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_718_018 --by 'Christopher Joyce'`

### 18. `camera-vs19_582_001` MOZ 1-519 NF - Votazione

- **Why first (26 points):** tier 1; contested: 103-142; split M-ALT (1 against their group); this year.
- **When / result:** 2025-12-11; Camera; Respinta
- **Area:** free speech and civil liberties
- **Lobbies:** Favorevole: PD-IDP 57, M5S 35, AVS 9, M-+EUR 1, M-ALT 1. Contrario: FDI 80, LEGA 34, FI-PPE 24, NM-M-C 3, M-ALT 1. Abstain: APERRE 4, IVICRE 4, M-MIN 4, M-ALT 2, NM-M-C 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('MOZ 1-519 NF - Votazione'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('MOZ 1-519 NF - Votazione'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_582_001` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_582_001 --by 'Christopher Joyce'`

### 19. `camera-vs19_582_002` MOZ 1-524 - Votazione

- **Why first (26 points):** tier 1; contested: 145-109; split M-ALT (1 against their group); this year.
- **When / result:** 2025-12-11; Camera; Approvata
- **Area:** free speech and civil liberties
- **Lobbies:** Favorevole: FDI 80, LEGA 34, FI-PPE 24, NM-M-C 4, M-ALT 3. Contrario: PD-IDP 57, M5S 37, AVS 9, IVICRE 4, M-+EUR 1, M-ALT 1. Abstain: APERRE 4, M-MIN 4
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('MOZ 1-524 - Votazione'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('MOZ 1-524 - Votazione'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_582_002` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_582_002 --by 'Christopher Joyce'`

### 20. `senato-19-424-10` Em. 2.0.2 (1a parte) , D'Elia e altri

- **Why first (25 points):** amendment-level (lower); watched bill 19/S.1735; meaning line ready; this year.
- **When / result:** 2026-06-04; Senato; respinto; Favorevole 49, Contrario 80
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- **Lobbies:** Favorevole: PD-IDP 25, M5S 15, IV-CR 4, Misto 3, Aut (SVP-PATT, Cb) 2. Contrario: FdI 49, LSP-PSd'Az 17, FI-BP-PPE 11, Cd'I-UDC-NM (NcI, CI, IaC)-MAIE-CP 3
- Meaning: **Favorevole** = adopted the first part of amendment 2.0.2 to the school informed-consent bill, an opposition amendment adding new text after article 2; **Contrario** = rejected that amendment, leaving the school informed-consent bill as drafted. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Em. 2.0.2 (1a parte) , D'Elia e altri'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Split vote (1st part only).)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senato-19-424-10` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm senato-19-424-10 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (15 waiting): #8 `camera-vs19_626_001` 2026-03-04, 33 pts; #16 `camera-vs19_179_020` 2023-10-17, 31 pts; #29 `camera-vs19_314_040` 2024-06-26, 24 pts
- **assisted dying** (12 waiting): #17 `camera-vs19_718_018` 2026-10-01, 26 pts; #31 `camera-vs19_598_002` 2026-01-21, 22 pts; #34 `camera-vs19_426_034` 2025-02-11, 22 pts
- **conversion practices** (3 waiting): #3 `camera-vs19_618_002` 2026-02-18, 44 pts; #139 `camera-vs19_618_001` 2026-02-18, 0 pts; #140 `camera-vs19_618_004` 2026-02-18, 0 pts
- **sex-based rights** (22 waiting): #3 `camera-vs19_618_002` 2026-02-18, 44 pts; #8 `camera-vs19_626_001` 2026-03-04, 33 pts; #32 `camera-vs19_571_042` 2025-11-25, 22 pts
- **parental rights and education** (62 waiting): #1 `camera-vs19_563_004` 2025-11-11, 85 pts; #2 `camera-vs19_563_003` 2025-11-11, 75 pts; #3 `camera-vs19_618_002` 2026-02-18, 44 pts
- **free speech and civil liberties** (26 waiting): #3 `camera-vs19_618_002` 2026-02-18, 44 pts; #15 `camera-vs19_582_004` 2025-12-11, 32 pts; #18 `camera-vs19_582_001` 2025-12-11, 26 pts
- **religious freedom** (2 waiting): #60 `camera-vs19_288_016` 2024-05-07, 16 pts; #66 `camera-vs19_704_037` 2026-08-05, 13 pts
- **marriage and family** (37 waiting): #33 `camera-vs19_452_003` 2025-03-20, 22 pts; #39 `camera-vs19_687_019` 2026-07-08, 20 pts; #40 `camera-vs19_687_020` 2026-07-08, 20 pts
- **surrogacy and embryology** (6 waiting): #8 `camera-vs19_626_001` 2026-03-04, 33 pts; #30 `camera-vs19_147_033` 2023-07-26, 23 pts; #114 `camera-vs19_402_109` 2024-12-20, 6 pts
- **migration** (16 waiting): #41 `camera-vs19_648_007` 2026-04-22, 20 pts; #65 `camera-vs19_046_004` 2023-01-31, 14 pts; #66 `camera-vs19_704_037` 2026-08-05, 13 pts
- **prostitution and trafficking** (20 waiting): #3 `camera-vs19_618_002` 2026-02-18, 44 pts; #27 `camera-vs19_569_001` 2025-11-19, 25 pts; #28 `camera-vs19_569_002` 2025-11-19, 25 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

