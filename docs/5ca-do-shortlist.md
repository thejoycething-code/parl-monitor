# Dominican Republic 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-11-29, by rules, no AI call. **This list confirms nothing.** It ranks the 155 readings waiting in `config/do_stance.yaml` (0 proposed, 64 procedural, 91 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-do-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc do --confirm cd/22540 cd/22507 cd/21513 cd/21561 cd/22538 cd/22541 cd/22508 cd/22537 cd/22509 cd/21566 cd/22511 --by 'Christopher Joyce'

## Top 20

### 1. `cd/19858` Sometido a votación el proyecto de ley, en primera discusión.

- **Why first (74 points):** a vote on the whole text; the last such vote on its bill; watched bill 11466-2020-2024-CD; split DXC-FA, PLD (6 against their group); meaning line ready.
- **When / result:** 2024-07-09; Cámara de Diputados; Sí 100, No 9
- **On:** Sesión 024, Votación 006
- **Area:** abortion
- **Lobbies:** Sí: PRM 64, PLD 17, FP 6, IND 4, PRSC 3, PRD 3, PQDC-MODA 2, DXC-FA 1. No: PLD 5, ALPAÍS-OD-PLR 2, JS 1, DXC-FA 1
- Meaning: **Sí** = to pass 11466-2020-2024-CD (The 2020-2024 Penal Code bill, left on the table at second reading when that period ended; the causales votes…) as a whole; **No** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 11466-2020-2024-CD: CitizenGO's position on 'Sesión 024, Votación 006' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 11466-2020-2024-CD: CitizenGO's position on 'Sesión 024,))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `cd/19858` in config/do_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc do --confirm cd/19858 --by 'Christopher Joyce'`

### 2. `cd/21543` Sometida a votación la propuesta de modificación, leída por el diputado presidente, presentada por la diputada Kinsberly Taveras Duarte.

- **Why first (43 points):** amendment-level (lower); watched bill 04557-2024-2028-CD; contested: 50-38; split DXC-ALPAÍS, FP, PLD, PRM (30 against their group); meaning line quotes the source.
- **When / result:** 2025-07-30; Cámara de Diputados; Sí 50, No 38
- **On:** Sesión 003, Votación 017
- **Area:** abortion
- **Lobbies:** Sí: PRM 43, PLD 3, PLR-PCR 2, FP 1, DXC-ALPAÍS 1. No: PRM 26, FP 7, PLD 2, DXC-ALPAÍS 2, PRD-PQDC 1
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación, leída por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Sometida a votación la propuesta de modificación, leída por el diputado presidente, presentada por la diputada Kinsberly'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `cd/21543` in config/do_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc do --confirm cd/21543 --by 'Christopher Joyce'`

### 3. `cd/22540` Sometida a votación la propuesta de modificación presentada por el diputado Abelardo Antonio Rutinel Arzeno, al artículo 198, leída por el d

- **Why first (42 points):** amendment-level (lower); watched bill 06038-2024-2028-CD; contested: 48-38; split DXC-ALPAÍS, PRM (36 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-07-20; Cámara de Diputados; Sí 48, No 38
- **On:** Sesión 042, Votación 020
- **Area:** abortion, marriage and family
- **Lobbies:** Sí: PRM 45, DXC-ALPAÍS 1, PLR-PCR 1, PLD 1. No: PRM 35, PRSC 1, DXC-ALPAÍS 1, INDEP 1
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Amendment to article 198 on unauthorised collection and use of personal data; data-protection criminal law with no C)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc do --confirm cd/22540 --by 'Christopher Joyce'`

### 4. `cd/22507` Sometida a votación la modificación propuesta por los diputados Indhira Shary de Jesús Morla y otros diputados, leída por el presidente Alfr

- **Why first (42 points):** amendment-level (lower); watched bill 06038-2024-2028-CD; contested: 51-35; split PLD, PRM (35 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-07-18; Cámara de Diputados; Sí 51, No 35
- **On:** Sesión 041, Votación 007
- **Area:** abortion, marriage and family
- **Lobbies:** Sí: PRM 42, PLD 4, DXC-ALPAÍS 3, PRSC 2. No: PRM 34, PLD 1
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por los diputados…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Adds fraudulent sale of another person's property as an aggravated fraud circumstance in article 238; no CitizenGO s)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc do --confirm cd/22507 --by 'Christopher Joyce'`

### 5. `cd/21513` Sometida a votación la modificación presentada por los diputados Eugenio Cedeño Areche, Daritza Felicidad Zapata Díaz y Robinson de Jesús Dí

- **Why first (40 points):** amendment-level (lower); watched bill 04557-2024-2028-CD; contested: 70-57; split FP, PLD, PRM (53 against their group); meaning line quotes the source.
- **When / result:** 2025-07-31; Cámara de Diputados; Sí 70, No 57
- **On:** Sesión 003, Votación 048
- **Area:** abortion
- **Lobbies:** Sí: PRM 58, FP 6, PLD 5, DXC-ALPAÍS 1. No: PRM 46, FP 5, PLD 2, PRD-PQDC 2, PLR-PCR 2
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación presentada por los diputados…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-o)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc do --confirm cd/21513 --by 'Christopher Joyce'`

### 6. `cd/21561` Sometida a votación la propuesta de modificación presentada por la diputada Dorina Yajaira Rodríguez Salazar y otros diputados, que dice: ‘P

- **Why first (40 points):** amendment-level (lower); watched bill 04557-2024-2028-CD; contested: 60-42; split FP, PLD, PRM (40 against their group); meaning line quotes the source.
- **When / result:** 2025-07-31; Cámara de Diputados; Sí 60, No 42
- **On:** Sesión 003, Votación 035
- **Area:** abortion
- **Lobbies:** Sí: PRM 41, FP 10, PLD 5, PLR-PCR 2, PRD-PQDC 1, PRSC 1. No: PRM 35, PLD 3, DXC-ALPAÍS 2, FP 2
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por la…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-o)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc do --confirm cd/21561 --by 'Christopher Joyce'`

### 7. `cd/21540` Sometida a votación la propuesta de modificación presentada por el diputado José David Báez Reinoso, que dice: “Modificar el artículo 96: In

- **Why first (37 points):** amendment-level (lower); watched bill 04557-2024-2028-CD; contested: 49-63; split PLD, PRM (22 against their group); meaning line quotes the source.
- **When / result:** 2025-07-30; Cámara de Diputados; Sí 49, No 63
- **On:** Sesión 003, Votación 014
- **Area:** abortion
- **Lobbies:** Sí: FP 22, PRM 20, DXC-ALPAÍS 2, PRD-PQDC 2, PLD 2, PRSC 1. No: PRM 59, PLD 4
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado José David Báez Reinoso, que dice: “Modifica'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `cd/21540` in config/do_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc do --confirm cd/21540 --by 'Christopher Joyce'`

### 8. `cd/21550` Sometida a votación la propuesta de modificación presentada por el diputado Elías Wessin Chávez, que dice: “Agregar una sección al capítulo 

- **Why first (37 points):** amendment-level (lower); watched bill 04557-2024-2028-CD; contested: 54-77; split PLD, PRM (29 against their group); meaning line quotes the source.
- **When / result:** 2025-07-30; Cámara de Diputados; Sí 54, No 77
- **On:** Sesión 003, Votación 024
- **Area:** abortion
- **Lobbies:** Sí: PRM 27, FP 19, PLD 2, DXC-ALPAÍS 2, PRD-PQDC 2, PLR-PCR 2. No: PRM 73, PLD 3, PRSC 1
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado Elías Wessin Chávez, que dice: “Agregar una '): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `cd/21550` in config/do_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc do --confirm cd/21550 --by 'Christopher Joyce'`

### 9. `cd/22538` Sometida a votación, por segunda vez, la propuesta de modificación presentada por la diputada Estamy Rafaela Colón Tatis, al artículo 219, l

- **Why first (34 points):** amendment-level (lower); watched bill 06038-2024-2028-CD; split PRM, PRSC (21 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-07-20; Cámara de Diputados; Sí 25, No 73
- **On:** Sesión 042, Votación 018
- **Area:** abortion, marriage and family
- **Lobbies:** Sí: PRM 20, DXC-ALPAÍS 2, PLD 1, PLR-PCR 1, PRSC 1. No: PRM 71, PRSC 1, INDEP 1
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación, por segunda vez, la propuesta de modificación…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Second vote on the article 219 amendment on committing offences with a minor; general criminal law with no clear Cit)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc do --confirm cd/22538 --by 'Christopher Joyce'`

### 10. `cd/22541` Sometida a votación, por segunda vez, la propuesta de modificación presentada por el diputado Abelardo Antonio Rutinel Arzeno, al artículo 1

- **Why first (34 points):** amendment-level (lower); watched bill 06038-2024-2028-CD; split PLD, PRM (25 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-07-20; Cámara de Diputados; Sí 26, No 70
- **On:** Sesión 042, Votación 021
- **Area:** abortion, marriage and family
- **Lobbies:** Sí: PRM 24, PLR-PCR 1, PLD 1. No: PRM 65, DXC-ALPAÍS 2, PRSC 1, PLD 1, INDEP 1
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación, por segunda vez, la propuesta de modificación…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Second vote on the article 198 personal-data amendment; no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc do --confirm cd/22541 --by 'Christopher Joyce'`

### 11. `cd/22508` Sometida a votación, por segunda vez, la modificación propuesta por los diputados Indhira Shary de Jesús Morla y otros diputados, leída por 

- **Why first (34 points):** amendment-level (lower); watched bill 06038-2024-2028-CD; split PLD, PRM (34 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-07-18; Cámara de Diputados; Sí 53, No 34
- **On:** Sesión 041, Votación 008
- **Area:** abortion, marriage and family
- **Lobbies:** Sí: PRM 45, PLD 4, PRSC 2, DXC-ALPAÍS 2. No: PRM 32, PLD 2
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación, por segunda vez, la modificación propuesta por…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Second vote on the same article 238 fraud amendment (fraudulent sale of another's property); no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc do --confirm cd/22508 --by 'Christopher Joyce'`

### 12. `cd/21562` Sometida a votación la propuesta de modificación presentada por el diputado Pedro Antonio Martínez Moronta, que dice: ‘Modificar el Artículo

- **Why first (32 points):** amendment-level (lower); watched bill 04557-2024-2028-CD; split DXC-ALPAÍS, PLD, PRM (21 against their group); meaning line quotes the source.
- **When / result:** 2025-07-31; Cámara de Diputados; Sí 21, No 119
- **On:** Sesión 003, Votación 036
- **Area:** abortion
- **Lobbies:** Sí: PRM 17, PLD 3, DXC-ALPAÍS 1. No: PRM 88, FP 21, PLD 4, PRD-PQDC 2, PLR-PCR 2, DXC-ALPAÍS 1, PRSC 1
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado Pedro Antonio Martínez Moronta, que dice: ‘M'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Redrafts article 111 exemptions for interruption of pregnancy; full text truncated, so unclear whether it widens or narrows the abortion exc)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `cd/21562` in config/do_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc do --confirm cd/21562 --by 'Christopher Joyce'`

### 13. `cd/22537` Sometida a votación la propuesta de modificación presentada por la diputada Estamy Rafaela Colón Tatis, al artículo 219, leída por el diputa

- **Why first (31 points):** amendment-level (lower); watched bill 06038-2024-2028-CD; split PRM (20 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-07-20; Cámara de Diputados; Sí 23, No 69
- **On:** Sesión 042, Votación 017
- **Area:** abortion, marriage and family
- **Lobbies:** Sí: PRM 20, DXC-ALPAÍS 2, PLD 1. No: PRM 65, PRSC 2, PLR-PCR 1, INDEP 1
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por la…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Amendment to article 219 on committing an offence accompanied by a minor; general criminal law with no clear Citizen)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc do --confirm cd/22537 --by 'Christopher Joyce'`

### 14. `cd/22509` Sometida a votación la modificación propuesta por los diputados Carolin Mercedes de la Cruz y otros diputados, que dice: “Modificar el párra

- **Why first (31 points):** amendment-level (lower); watched bill 06038-2024-2028-CD; split PLD, PRM (14 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-07-18; Cámara de Diputados; Sí 17, No 84
- **On:** Sesión 041, Votación 009
- **Area:** abortion, marriage and family
- **Lobbies:** Sí: PRM 13, PRSC 2, FP 1, PLD 1. No: PRM 79, PLD 3, DXC-ALPAÍS 2
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por los diputados…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Edits paragraph I of article 8 on criminal liability of legal persons; corporate criminal law with no CitizenGO stak)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc do --confirm cd/22509 --by 'Christopher Joyce'`

### 15. `cd/21566` Sometida a votación la propuesta de modificación, leída por Secretaría, presentada por el diputado Adelso de Jesús Ruben Contreras, que dice

- **Why first (31 points):** amendment-level (lower); watched bill 04557-2024-2028-CD; split DXC-ALPAÍS, FP, PRM (19 against their group); meaning line quotes the source.
- **When / result:** 2025-07-31; Cámara de Diputados; Sí 21, No 108
- **On:** Sesión 003, Votación 040
- **Area:** abortion
- **Lobbies:** Sí: PRM 12, FP 6, PRD-PQDC 2, DXC-ALPAÍS 1. No: PRM 87, FP 13, PLD 4, PLR-PCR 2, DXC-ALPAÍS 1, PRSC 1
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación, leída por…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Proposal on an article headed illegitimate vehicle searches and procedural guarantees; unrelated to CitizenGO areas.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc do --confirm cd/21566 --by 'Christopher Joyce'`

### 16. `cd/21539` Sometida a votación la propuesta de modificación presentada por el diputado Ramón Antonio Raposo Rodríguez, que dice: ‘Eliminar el artículo 

- **Why first (31 points):** amendment-level (lower); watched bill 04557-2024-2028-CD; split DXC-ALPAÍS, FP, PLD, PRM (12 against their group); meaning line quotes the source.
- **When / result:** 2025-07-30; Cámara de Diputados; Sí 14, No 114
- **On:** Sesión 003, Votación 013
- **Area:** abortion
- **Lobbies:** Sí: PRM 6, FP 3, PRD-PQDC 2, PLD 2, DXC-ALPAÍS 1. No: PRM 103, FP 5, PLD 3, DXC-ALPAÍS 2, PRSC 1
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado Ramón Antonio Raposo Rodríguez, que dice: ‘E'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `cd/21539` in config/do_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc do --confirm cd/21539 --by 'Christopher Joyce'`

### 17. `cd/17206` Sometida a votación la propuesta de modificación al informe presentada por la diputada Nelsa Shoraya Suárez Ariza, que dice: ‘Del artículo 1

- **Why first (31 points):** amendment-level (lower); tier 1; contested: 52-70; split DXC-FA, FP, PLD, PRM and 1 more (39 against their group); meaning line quotes the source.
- **When / result:** 2021-12-16; Cámara de Diputados; Sí 52, No 70
- **On:** Sesión 038, Votación 010
- **Area:** abortion, sex-based rights
- **Lobbies:** Sí: PRM 19, PLD 17, FP 8, PQDC-PCR-BIS 3, PRSC 2, PRD 2, DXC-FA 1. No: PRM 46, PLD 16, ALPAÍS 2, DXC-FA 2, FP 2, PRSC 1, PLR 1
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación al informe…”) on the text “Sometida a votación la propuesta de modificación al informe presentada por la diputada…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Sometida a votación la propuesta de modificación al informe presentada por la diputada Nelsa Shoraya Suárez Ariza, que d'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Sometida a votación la propuesta de modificación al informe presentada por la diputada Nelsa Shoraya))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `cd/17206` in config/do_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc do --confirm cd/17206 --by 'Christopher Joyce'`

### 18. `cd/22516` Sometida a votación, la modificación propuesta por el diputado Pedro Antonio Martínez Moronta, que dice: “1. Modificar el artículo 110 de la

- **Why first (30 points):** amendment-level (lower); watched bill 06038-2024-2028-CD; split DXC-ALPAÍS, PLD, PRM (7 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-07-18; Cámara de Diputados; Sí 7, No 104
- **On:** Sesión 041, Votación 016
- **Area:** abortion, marriage and family
- **Lobbies:** Sí: PRM 4, PLD 2, DXC-ALPAÍS 1. No: PRM 83, FP 15, PLD 3, DXC-ALPAÍS 2, PRSC 1
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación, la modificación propuesta por el diputado Pedro…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Sometida a votación, la modificación propuesta por el diputado Pedro Antonio Martínez Moronta, que dice: “1. Modificar e'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: abortion-related; text not found)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `cd/22516` in config/do_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc do --confirm cd/22516 --by 'Christopher Joyce'`

### 19. `cd/22511` Sometida a votación la modificación propuesta por los diputados Carolin Mercedes de la Cruz y otros diputados, que dice: "Eliminar el párraf

- **Why first (29 points):** amendment-level (lower); watched bill 06038-2024-2028-CD; split DXC-ALPAÍS, PRM (10 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-07-18; Cámara de Diputados; Sí 10, No 90
- **On:** Sesión 041, Votación 011
- **Area:** abortion, marriage and family
- **Lobbies:** Sí: PRM 9, DXC-ALPAÍS 1. No: PRM 83, PLD 3, PRSC 2, DXC-ALPAÍS 2
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por los diputados…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Repeat vote to delete the paragraph of article 269 on trespass to property; unrelated to CitizenGO areas.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc do --confirm cd/22511 --by 'Christopher Joyce'`

### 20. `cd/22519` Sometido a votación el informe presentado por la Comisión Bicameral que fusiona esta iniciativa con las iniciativas números 06026-2024-2028-

- **Why first (29 points):** watched bill 06038-2024-2028-CD; split PLD (2 against their group); this year.
- **When / result:** 2026-07-18; Cámara de Diputados; Sí 109, No 13
- **On:** Sesión 041, Votación 019
- **Area:** abortion, marriage and family
- **Lobbies:** Sí: PRM 102, PLD 4, DXC-ALPAÍS 2, PRSC 1. No: FP 11, PLD 2
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Sometido a votación el informe presentado por la Comisión Bicameral que fusiona esta iniciativa con las iniciativas núme'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Sometido a votación el informe presentado por la Comisión Bicameral que fusiona esta i))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `cd/22519` in config/do_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc do --confirm cd/22519 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (123 waiting): #1 `cd/19858` 2024-07-09, 74 pts; #2 `cd/21543` 2025-07-30, 43 pts; #3 `cd/22540` 2026-07-20, 42 pts
- **sex-based rights** (12 waiting): #17 `cd/17206` 2021-12-16, 31 pts; #45 `cd/16481` 2021-06-30, 17 pts; #49 `sen/2025-07-21/63/114` 2025-07-21, 10 pts
- **parental rights and education** (5 waiting): #78 `sen/156/004` 2023-02-08, 5 pts; #79 `sen/2023-02-08/156/004` 2023-02-08, 5 pts; #105 `sen/2025-07-21/63/033` 2025-07-21, 3 pts
- **free speech and civil liberties** (17 waiting): #43 `cd/22505` 2026-07-18, 18 pts; #49 `sen/2025-07-21/63/114` 2025-07-21, 10 pts; #50 `sen/2025-07-17/61/016` 2025-07-17, 10 pts
- **religious freedom** (8 waiting): #45 `cd/16481` 2021-06-30, 17 pts; #49 `sen/2025-07-21/63/114` 2025-07-21, 10 pts; #66 `sen/2024-07-09/223/003` 2024-07-09, 5 pts
- **marriage and family** (44 waiting): #3 `cd/22540` 2026-07-20, 42 pts; #4 `cd/22507` 2026-07-18, 42 pts; #9 `cd/22538` 2026-07-20, 34 pts
- **surrogacy and embryology** (1 waiting): #44 `cd/16478` 2021-06-30, 17 pts
- **migration** (31 waiting): #24 `cd/21552` 2025-07-30, 27 pts; #45 `cd/16481` 2021-06-30, 17 pts; #47 `cd/17219` 2021-12-16, 16 pts
- **prostitution and trafficking** (24 waiting): #51 `sen/2025-05-13/46/015` 2025-05-13, 10 pts; #52 `sen/2025-05-06/45/016` 2025-05-06, 10 pts; #53 `sen/2025-05-02/44/004` 2025-05-02, 10 pts
- **organ donation** (1 waiting): #109 `sen/2025-07-18/62/004` 2025-07-18, 3 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

