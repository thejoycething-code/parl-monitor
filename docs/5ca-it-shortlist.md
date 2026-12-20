# Italy 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-20, by rules, no AI call. **This list confirms nothing.** It ranks the 115 readings waiting in `config/it_stance.yaml` (2 proposed, 13 procedural, 100 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-it-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc it --confirm camera-vs19_563_004 camera-vs19_563_003 camera-vs19_576_018 camera-vs19_576_001 camera-vs19_576_014 camera-vs19_576_016 camera-vs19_576_017 camera-vs19_576_019 camera-vs19_576_021 camera-vs19_576_022 camera-vs19_576_032 --by 'Christopher Joyce'

## Top 20

### 1. `camera-vs19_563_004` DDL 2423-A E AB - Q PREG MERITO N 1 - Votazione

- **Why first (80 points):** a motion to reject the text; the last such vote on its bill; watched bill 19/C.2423; values proposed: one tick to sign; meaning line ready.
- **When / result:** 2025-11-11; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to reject 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)) outright at this stage (a motion to reject); **Contrario** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed:** Favorevole -2, Contrario +2
  - Voted Favorevole on 19/C.2423 (Consenso informato in ambito scolastico: parents' prior consent to sex and relationships e): for rejecting it, against CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Favorevole 0, Contrario 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_563_004 --by 'Christopher Joyce'`

### 2. `camera-vs19_563_003` DDL 2423-A E AB - Q PREG COST 1,2,3 - Votazione

- **Why first (70 points):** a motion to reject the text; watched bill 19/C.2423; values proposed: one tick to sign; meaning line ready.
- **When / result:** 2025-11-11; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to reject 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)) outright at this stage (a motion to reject); **Contrario** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed:** Favorevole -2, Contrario +2
  - Voted Favorevole on 19/C.2423 (Consenso informato in ambito scolastico: parents' prior consent to sex and relationships e): for rejecting it, against CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Favorevole 0, Contrario 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_563_003 --by 'Christopher Joyce'`

### 3. `camera-vs19_576_018` ARTICOLO 3 - Votazione Articolo 3

- **Why first (35 points):** amendment-level (lower); watched bill 19/C.2423; contested: 138-104; split FI-PPE, NM(N-C-U-I)-M (2 against their group); meaning line ready.
- **When / result:** 2025-12-02; Camera; Approvata
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt article 3 of 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Final vote on article 3, the financial neutrality clause; no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_018 --by 'Christopher Joyce'`

### 4. `camera-vs19_726_173` Articolo aggiuntivo 12.01000 SPORTIELLO GILDA (M5S) - Votazione Emendamento 12.01000 DDL n. 2789

- **Why first (34 points):** amendment-level (lower); tier 1; split FDI, FI-PPE, LEGA, M-FNVF (5 against their group); meaning line ready; recent.
- **When / result:** 2026-10-13; Camera; Respinta
- **On:** Riconoscimento e tutela delle persone che assistono e si prendono cura dei propri cari
- **Area:** assisted dying
- **Lobbies:** Favorevole: PD-IDP 41, M5S 32, AVS 7, APERRE 6, IV-CR 5, M-+E-S 2, LEGA 2, FDI 1, FI-PPE 1, M-FNVF 1, M-ALT 1. Contrario: FDI 82, FI-PPE 31, LEGA 29, M-FNVF 8, M-SCN 3, NM-M-C 2. Abstain: M-MIN 4, FDI 1
- Meaning: **Favorevole** = a Yes vote was a vote to add additional article 12.01000 to the bill on recognising and protecting people who care for their relatives; **Contrario** = a No vote kept the bill on recognising and protecting people who care for their relatives as it stood, without additional article 12.01000. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Articolo aggiuntivo 12.01000 SPORTIELLO GILDA (M5S) - Votazione Emendamento 12.01000 DDL n. 2789'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Articolo aggiuntivo 12.01000 SPORTIELLO GILDA (M5S) - Votazione Emendamento 12.01000 DDL n. 2789'): ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_726_173` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_726_173 --by 'Christopher Joyce'`

### 5. `camera-vs18_175_111` Modifiche all&amp;#39;articolo 5 della legge 1&amp;deg; dicembre 1970, n. 898, in materia di assegno spettante a seguito di scioglimento del

- **Why first (33 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (386-0, lower); meaning line quotes the source.
- **When / result:** 2019-05-14; Camera; Approvata; Favorevole 386, Contrario 0, Abstain 19
- **On:** Modifiche alla legge 1° dicembre 1970, n. 898, in materia di assegno spettante a seguito di scioglimento del matrimonio o dell'unione civile
- **Area:** marriage and family
- **Lobbies:** Favorevole: M5S 165, LEGA 92, PD 74, FI 37, MISTO 10, LEU-ART 1-SI 8. Abstain: FDI 16, FI 2, MISTO 1
- Meaning: **Favorevole** = to pass the text “Modifiche alla legge 1° dicembre 1970, n. 898, in materia di assegno spettante a seguito…” as a whole; **Contrario** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 18/C.506: CitizenGO's position on 'Modifiche alla legge 1° dicembre 1970, n. 898, in materia di assegno spettante a seguito di scioglimento del matrimonio o dell'unione civile'
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 18/C.506: CitizenGO's position on 'Modifiche alla legge ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs18_175_111` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs18_175_111 --by 'Christopher Joyce'`

### 6. `camera-vs19_752_001` MOZ 1-611 NO CPV 1 DISP - Votazione

- **Why first (31 points):** tier 1; contested: 107-152; split M-ALT (1 against their group); recent.
- **When / result:** 2026-11-25; Camera; Respinta
- **Area:** prostitution and trafficking
- **Lobbies:** Favorevole: PD-IDP 49, M5S 29, APERRE 9, AVS 7, IV-CR 6, M-MIN 4, M-ALT 2, M-+E-S 1. Contrario: FDI 77, LEGA 33, FI-PPE 28, M-FNVF 8, NM-M-C 3, M-SCN 2, M-ALT 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('MOZ 1-611 NO CPV 1 DISP - Votazione'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('MOZ 1-611 NO CPV 1 DISP - Votazione'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_752_001` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_752_001 --by 'Christopher Joyce'`

### 7. `camera-vs19_752_002` MOZ 1-611 CPV 1 DISP - Votazione

- **Why first (31 points):** tier 1; contested: 105-150; split M-ALT (1 against their group); recent.
- **When / result:** 2026-11-25; Camera; Respinta
- **Area:** parental rights and education
- **Lobbies:** Favorevole: PD-IDP 46, M5S 29, APERRE 9, AVS 8, IV-CR 6, M-MIN 4, M-ALT 2, M-+E-S 1. Contrario: FDI 77, LEGA 32, FI-PPE 28, M-FNVF 8, NM-M-C 3, M-ALT 1, M-SCN 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('MOZ 1-611 CPV 1 DISP - Votazione'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('MOZ 1-611 CPV 1 DISP - Votazione'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_752_002` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_752_002 --by 'Christopher Joyce'`

### 8. `camera-vs19_747_051` ODG 9/2830 E ABB/10 - Votazione Ordine del giorno 9/2830 E ABB/10

- **Why first (31 points):** amendment-level (lower); tier 1; contested: 101-141; split M-ALT (1 against their group); meaning line ready; recent.
- **When / result:** 2026-11-17; Camera; Respinta
- **On:** Disposizioni per il contrasto all'antisemitismo e per l'adozione della definizione operativa di antisemitismo
- **Area:** free speech and civil liberties
- **Lobbies:** Favorevole: PD-IDP 49, M5S 36, AVS 5, APERRE 4, IV-CR 4, M-ALT 3. Contrario: FDI 66, FI-PPE 31, LEGA 30, M-FNVF 8, M-SCN 3, NM-M-C 2, M-ALT 1. Abstain: M-MIN 3, M-+E-S 1
- Meaning: **Favorevole** = a Yes supported non-binding order of the day 9/2830 E ABB/10 on the bill on combating antisemitism and adopting an operational definition of it; **Contrario** = a No opposed non-binding order of the day 9/2830 E ABB/10 on the bill on combating antisemitism and adopting an operational definition of it. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('ODG 9/2830 E ABB/10 - Votazione Ordine del giorno 9/2830 E ABB/10'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('ODG 9/2830 E ABB/10 - Votazione Ordine del giorno 9/2830 E ABB/10'): which side is ours depends on i))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_747_051` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_747_051 --by 'Christopher Joyce'`

### 9. `camera-vs19_743_064` ODG 9/3121-A/31 - Votazione Ordine del giorno 9/3121-A/31

- **Why first (31 points):** amendment-level (lower); tier 1; contested: 100-128; split M-ALT (1 against their group); meaning line ready; recent.
- **When / result:** 2026-11-11; Camera; Respinta
- **On:** Conversione in legge, con modificazioni, del decreto-legge 29 settembre 2026, n. 168, recante misure urgenti in materia di giustizia, di funzionalità del Ministero dell'interno e di impianti di intere
- **Area:** parental rights and education
- **Lobbies:** Favorevole: PD-IDP 45, M5S 38, APERRE 5, AVS 5, IV-CR 3, M-ALT 2, M-MIN 1, M-+E-S 1. Contrario: FDI 70, LEGA 27, FI-PPE 23, M-FNVF 5, M-SCN 2, M-ALT 1. Abstain: M-MIN 2
- Meaning: **Favorevole** = a Yes supported non-binding order of the day 9/3121-A/31 on the decree on urgent justice measures and Interior Ministry functions; **Contrario** = a No opposed non-binding order of the day 9/3121-A/31 on the decree on urgent justice measures and Interior Ministry functions. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('ODG 9/3121-A/31 - Votazione Ordine del giorno 9/3121-A/31'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('ODG 9/3121-A/31 - Votazione Ordine del giorno 9/3121-A/31'): which side is ours depends on its text,))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_743_064` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_743_064 --by 'Christopher Joyce'`

### 10. `camera-vs19_734_029` EM 3.16 - Votazione

- **Why first (31 points):** amendment-level (lower); tier 1; contested: 104-150; split M-ALT (1 against their group); meaning line ready; recent.
- **When / result:** 2026-10-27; Camera; Respinta
- **On:** Delega al Governo in materia di professioni sanitarie e disposizioni relative alla responsabilità professionale degli esercenti le professioni sanitarie
- **Area:** free speech and civil liberties
- **Lobbies:** Favorevole: PD-IDP 52, M5S 39, AVS 9, M-+E-S 2, M-ALT 2. Contrario: FDI 76, FI-PPE 35, LEGA 27, M-FNVF 7, NM-M-C 2, M-MIN 1, M-ALT 1, M-SCN 1. Abstain: IV-CR 6, APERRE 5, M-MIN 2, PD-IDP 1
- Meaning: **Favorevole** = yes voted to adopt amendment 3.16, a change to article 3 of the bill delegating health profession reforms to the government; **Contrario** = no voted against adopting amendment 3.16, so article 3 of the bill stayed as it stood. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('EM 3.16 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('EM 3.16 - Votazione'): which side is ours depends on its text, which the store does not hold. Read i))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_734_029` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_734_029 --by 'Christopher Joyce'`

### 11. `camera-vs19_576_001` DDL 2423-A E ABB - EM 1.144 - Votazione

- **Why first (31 points):** amendment-level (lower); watched bill 19/C.2423; contested: 101-147; split MISTO (1 against their group); meaning line ready.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt amendment 1 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Drops the words on schools using their own flexibility to provide alternative activities; a drafting change with no )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_001 --by 'Christopher Joyce'`

### 12. `camera-vs19_576_014` EM 2.26 - Votazione

- **Why first (31 points):** amendment-level (lower); watched bill 19/C.2423; contested: 99-137; split FI-PPE (1 against their group); meaning line ready.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt amendment 2 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Requires the school board to set expert selection criteria yearly before the school year starts; a procedural tweak )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_014 --by 'Christopher Joyce'`

### 13. `camera-vs19_735_007` ODG 9/2700-A/34 - Votazione Ordine del giorno 9/2700-A/34

- **Why first (28 points):** amendment-level (lower); tier 1; contested: 117-150; meaning line ready; recent.
- **When / result:** 2026-10-28; Camera; Respinta
- **On:** Delega al Governo in materia di professioni sanitarie e disposizioni relative alla responsabilità professionale degli esercenti le professioni sanitarie
- **Area:** free speech and civil liberties
- **Lobbies:** Favorevole: PD-IDP 56, M5S 37, AVS 8, APERRE 7, IV-CR 5, M-+E-S 2, M-ALT 2. Contrario: FDI 75, FI-PPE 34, LEGA 28, M-FNVF 9, NM-M-C 3, M-SCN 1. Abstain: M-MIN 4
- Meaning: **Favorevole** = yes voted in favour of order of the day 9/2700-A/34, a non-binding motion asking the government to act on the health professions bill; **Contrario** = no voted against order of the day 9/2700-A/34, so the non-binding motion was not adopted. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('ODG 9/2700-A/34 - Votazione Ordine del giorno 9/2700-A/34'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('ODG 9/2700-A/34 - Votazione Ordine del giorno 9/2700-A/34'): which side is ours depends on its text,))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_735_007` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_735_007 --by 'Christopher Joyce'`

### 14. `camera-vs19_734_058` EM 3.52 - Votazione

- **Why first (28 points):** amendment-level (lower); tier 1; contested: 113-149; meaning line ready; recent.
- **When / result:** 2026-10-27; Camera; Respinta
- **On:** Delega al Governo in materia di professioni sanitarie e disposizioni relative alla responsabilità professionale degli esercenti le professioni sanitarie
- **Area:** free speech and civil liberties
- **Lobbies:** Favorevole: PD-IDP 52, M5S 37, AVS 9, IV-CR 6, APERRE 5, M-+E-S 2, M-ALT 2. Contrario: FDI 74, FI-PPE 35, LEGA 28, M-FNVF 7, NM-M-C 4, M-SCN 1. Abstain: M-MIN 3, M-ALT 1
- Meaning: **Favorevole** = yes voted to adopt amendment 3.52, a change to article 3 of the bill delegating health profession reforms to the government; **Contrario** = no voted against adopting amendment 3.52, so article 3 of the bill stayed as it stood. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('EM 3.52 - Votazione'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('EM 3.52 - Votazione'): which side is ours depends on its text, which the store does not hold. Read i))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camera-vs19_734_058` in config/it_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc it --confirm camera-vs19_734_058 --by 'Christopher Joyce'`

### 15. `camera-vs19_576_016` EM 3.3 - Votazione

- **Why first (28 points):** amendment-level (lower); watched bill 19/C.2423; contested: 99-138; meaning line ready.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt amendment 3 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Deletes article 3, the financial neutrality clause; no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_016 --by 'Christopher Joyce'`

### 16. `camera-vs19_576_017` EM 3.6 - Votazione

- **Why first (28 points):** amendment-level (lower); watched bill 19/C.2423; contested: 101-140; meaning line ready.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt amendment 3 to 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Replaces the neutrality clause with EUR 5 million a year for alternative activities; a funding provision with no cle)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_017 --by 'Christopher Joyce'`

### 17. `camera-vs19_576_019` ART AGG 3.02 - Votazione

- **Why first (28 points):** amendment-level (lower); watched bill 19/C.2423; contested: 98-141; meaning line ready.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = adopted additional article 3.02 to the school informed-consent bill (parental consent for school sex education); the record does not give its text; **Contrario** = rejected that additional article, leaving the school informed-consent bill as drafted. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Adds a monitoring and evaluation article on sex and relationships education; reporting provision with no clear effec)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_019 --by 'Christopher Joyce'`

### 18. `camera-vs19_576_021` ODG 9/2423-A E ABB/2 - Votazione Ordine del giorno 9/2423-A E ABB/2

- **Why first (28 points):** amendment-level (lower); watched bill 19/C.2423; contested: 92-134; meaning line ready.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Non-binding motion asking for guidelines on curricular activities and alternative activities; implementation detail )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_021 --by 'Christopher Joyce'`

### 19. `camera-vs19_576_022` ODG 9/2423-A E ABB/3 - Votazione Ordine del giorno 9/2423-A E ABB/3

- **Why first (28 points):** amendment-level (lower); watched bill 19/C.2423; contested: 94-136; meaning line ready.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Non-binding motion asking for funds for school staff to implement the law; no clear stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_022 --by 'Christopher Joyce'`

### 20. `camera-vs19_576_032` ODG 9/2423-A E ABB/14 - Votazione Ordine del giorno 9/2423-A E ABB/14

- **Why first (28 points):** amendment-level (lower); watched bill 19/C.2423; contested: 90-134; meaning line ready.
- **When / result:** 2025-12-02; Camera; Respinta
- **On:** Disposizioni in materia di consenso informato in ambito scolastico
- **Area:** parental rights and education
- Meaning: **Favorevole** = to adopt the order of the day 9 (a non-binding motion) on 19/C.2423 (parents' prior consent to sex and relationships education in schools, the government bill (Valditara)); **Contrario** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Non-binding motion for teacher training funds and staffing for classroom supervision; resourcing, no clear stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc it --confirm camera-vs19_576_032 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (7 waiting): #28 `camera-vs16_203_007` 2009-07-15, 25 pts; #60 `camera-vs16_203_006` 2009-07-15, 13 pts; #94 `camera-vs16_203_004` 2009-07-15, 5 pts
- **assisted dying** (9 waiting): #4 `camera-vs19_726_173` 2026-10-13, 34 pts; #35 `camera-vs19_748_004` 2026-11-18, 20 pts; #42 `camera-vs19_336_081` 2024-07-30, 17 pts
- **gender medicine and children** (1 waiting): #41 `camera-vs19_353_039` 2024-09-24, 17 pts
- **sex-based rights** (7 waiting): #31 `camera-vs19_747_003` 2026-11-17, 23 pts; #33 `camera-vs19_185_036` 2023-10-26, 23 pts; #38 `camera-vs19_185_037` 2023-10-26, 20 pts
- **parental rights and education** (32 waiting): #1 `camera-vs19_563_004` 2025-11-11, 80 pts; #2 `camera-vs19_563_003` 2025-11-11, 70 pts; #3 `camera-vs19_576_018` 2025-12-02, 35 pts
- **free speech and civil liberties** (18 waiting): #8 `camera-vs19_747_051` 2026-11-17, 31 pts; #10 `camera-vs19_734_029` 2026-10-27, 31 pts; #13 `camera-vs19_735_007` 2026-10-28, 28 pts
- **religious freedom** (2 waiting): #109 `camera-vs17_255_002` 2014-07-02, -10 pts; #110 `camera-vs17_255_003` 2014-07-02, -10 pts
- **marriage and family** (29 waiting): #5 `camera-vs18_175_111` 2019-05-14, 33 pts; #33 `camera-vs19_185_036` 2023-10-26, 23 pts; #34 `camera-vs19_759_044` 2026-12-10, 21 pts
- **surrogacy and embryology** (17 waiting): #27 `camera-vs17_619_099` 2016-05-04, 25 pts; #58 `camera-vs17_619_082` 2016-05-04, 13 pts; #59 `camera-vs17_619_085` 2016-05-04, 13 pts
- **migration** (2 waiting): #47 `camera-vs19_344_031` 2024-09-11, 16 pts; #67 `camera-vs19_759_012` 2026-12-10, 5 pts
- **prostitution and trafficking** (3 waiting): #6 `camera-vs19_752_001` 2026-11-25, 31 pts; #56 `camera-vs19_384_002` 2024-11-20, 13 pts; #62 `camera-vs19_185_043` 2023-10-26, 9 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

