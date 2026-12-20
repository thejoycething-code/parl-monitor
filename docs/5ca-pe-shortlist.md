# Peru 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-20, by rules, no AI call. **This list confirms nothing.** It ranks the 110 readings waiting in `config/pe_stance.yaml` (0 proposed, 7 procedural, 103 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-pe-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

## Top 20

### 1. `congreso/23048-34243-05814` CUESTIÓN PREVIA PARA QUE RETORNE A LA COMISIÓN DE JUSTICIA EL PROYECTO DE LEY 785, QUE PROPONE RECONOCER DERECHOS AL CONCEBIDO

- **Why first (50 points):** tier 1; close: 48-51; split AP, APP, BM, FP and 3 more (20 against their group).
- **When / result:** 2023-03-23; congreso; Sí 48, Abstain 4
- **Area:** abortion
- **Lobbies:** Sí: CD-JPP 9, APP 7, FP 6, NA 6, PB 5, BM 5, AP 4, PP 3, PL 3. No: FP 12, PL 8, AP-PIS 8, RP 7, AP 6, SP 3, NA 2, APP 2, BM 2, PP 1. Abstain: PB 1, SP 1, PL 1, AP 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('CUESTIÓN PREVIA PARA QUE RETORNE A LA COMISIÓN DE JUSTICIA EL PROYECTO DE LEY 785, QUE PROPONE RECONOCER DERECHOS AL CON'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('CUESTIÓN PREVIA PARA QUE RETORNE A LA COMISIÓN DE JUSTICIA EL PROYECTO DE LEY 785, QUE))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/23048-34243-05814` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/23048-34243-05814 --by 'Christopher Joyce'`

### 2. `congreso/31432-48570-09332` MOCIÓN 19370, MEDIANTE LA CUAL SE PROPONE QUE EL CONGRESO DE LA REPÚBLICA CONSTITUYA UNA COMISIÓN ESPECIAL MULTIPARTIDARIA DE SEGUIMIENTO, C

- **Why first (49 points):** tier 1; close: 44-40; split APP, BDP, NA, PL and 2 more (9 against their group).
- **When / result:** 2025-11-05; congreso; Sí 44, No 40, Abstain 9
- **Area:** prostitution and trafficking
- **Lobbies:** Sí: RP 8, JPP-WP 7, AP 6, AP-PIS 4, PL 4, SP 4, PP 2, NA 2, BS 2, BDP 2, ? 1, APP 1, B5 1. No: FP 13, APP 11, PP 8, SP 3, HYD 2, PL 1, BDP 1, NA 1. Abstain: APP 2, BS 2, HYD 1, JPP-WP 1, BDP 1, PL 1, SP 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('MOCIÓN 19370, MEDIANTE LA CUAL SE PROPONE QUE EL CONGRESO DE LA REPÚBLICA CONSTITUYA UNA COMISIÓN ESPECIAL MULTIPARTIDAR'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('MOCIÓN 19370, MEDIANTE LA CUAL SE PROPONE QUE EL CONGRESO DE LA REPÚBLICA CONSTITUYA U))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/31432-48570-09332` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/31432-48570-09332 --by 'Christopher Joyce'`

### 3. `congreso/32470-50979-09689` CUESTIÓN PREVIA PARA QUE RETORNE A LA COMISIÓN DE CONSTITUCIÓN EL PROYECTO DE LEY 5923, QUE PROPONE MODIFICAR LA LEY 29635, LEY DE LIBERTAD 

- **Why first (47 points):** tier 1; close-ish: 46-40; split AP-PIS, FP, HYD, JPP-WP and 1 more (7 against their group); this year.
- **When / result:** 2026-05-07; congreso; Sí 46, No 40
- **Area:** abortion, religious freedom
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('CUESTIÓN PREVIA PARA QUE RETORNE A LA COMISIÓN DE CONSTITUCIÓN EL PROYECTO DE LEY 5923, QUE PROPONE MODIFICAR LA LEY 296'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('CUESTIÓN PREVIA PARA QUE RETORNE A LA COMISIÓN DE CONSTITUCIÓN EL PROYECTO DE LEY 5923))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/32470-50979-09689` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/32470-50979-09689 --by 'Christopher Joyce'`

### 4. `congreso/26116-38162-06550` RECONSIDERACIÓN DE LA VOTACIÓN RESPECTO DE LA MOCIÓN 8039, QUE PROPONE CENSURAR AL MINISTRO DE ENERGÍA Y MINAS, ÓSCAR ELECTO VERA GARGUREVIC

- **Why first (46 points):** tier 1; close: 53-49; split APP, BM, NA, PP and 2 more (13 against their group).
- **When / result:** 2023-09-21; congreso; Sí 53, No 49, Abstain 8
- **Area:** free speech and civil liberties
- **Lobbies:** Sí: FP 22, NA 9, AP-PIS 7, RP 7, PP 3, SP 2, UDP 1, APP 1, BM 1. No: PL 10, CD-JPP 8, BM 7, APP 5, NA 5, PB 4, PP 4, UDP 3, SP 3. Abstain: AP 5, PP 1, BM 1, NA 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('RECONSIDERACIÓN DE LA VOTACIÓN RESPECTO DE LA MOCIÓN 8039, QUE PROPONE CENSURAR AL MINISTRO DE ENERGÍA Y MINAS, ÓSCAR EL'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('RECONSIDERACIÓN DE LA VOTACIÓN RESPECTO DE LA MOCIÓN 8039, QUE PROPONE CENSURAR AL MIN))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/26116-38162-06550` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/26116-38162-06550 --by 'Christopher Joyce'`

### 5. `congreso/20957-31375-05173` ADMISIÓN A DEBATE DE LA MOCIÓN 4171, QUE PROPONE CENSURAR A LA SEGUNDA VICEPRESIDENTA, CONGRESISTA DIGNA CALLE LOBATÓN

- **Why first (45 points):** tier 1; close: 58-56; split AP, BM, ID, NA and 1 more (10 against their group).
- **When / result:** 2022-10-06; congreso; Sí 58, No 56
- **Area:** free speech and civil liberties
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('ADMISIÓN A DEBATE DE LA MOCIÓN 4171, QUE PROPONE CENSURAR A LA SEGUNDA VICEPRESIDENTA, CONGRESISTA DIGNA CALLE LOBATÓN'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('ADMISIÓN A DEBATE DE LA MOCIÓN 4171, QUE PROPONE CENSURAR A LA SEGUNDA VICEPRESIDENTA,))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/20957-31375-05173` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/20957-31375-05173 --by 'Christopher Joyce'`

### 6. `congreso/26116-38150-06540` MOCIÓN 8039, QUE PROPONE CENSURAR AL MINISTRO DE ENERGÍA Y MINAS, ÓSCAR ELECTO VERA GARGUREVICH

- **Why first (44 points):** tier 1; close: 51-47; split APP, NA, PP, SP and 1 more (9 against their group).
- **When / result:** 2023-09-21; congreso; No 47, Abstain 13
- **Area:** free speech and civil liberties
- **Lobbies:** Sí: FP 21, NA 10, AP-PIS 8, RP 7, SP 2, UDP 1, APP 1, PP 1. No: PL 8, APP 7, CD-JPP 7, PB 5, PP 5, BM 5, NA 4, UDP 3, SP 3. Abstain: AP 6, BM 3, PP 2, NA 2
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('MOCIÓN 8039, QUE PROPONE CENSURAR AL MINISTRO DE ENERGÍA Y MINAS, ÓSCAR ELECTO VERA GARGUREVICH'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('MOCIÓN 8039, QUE PROPONE CENSURAR AL MINISTRO DE ENERGÍA Y MINAS, ÓSCAR ELECTO VERA GA))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/26116-38150-06540` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/26116-38150-06540 --by 'Christopher Joyce'`

### 7. `congreso/20947-31289-05106` CUESTIÓN PREVIA PARA QUE RETORNE A LA COMISIÓN DE MUJER Y FAMILIA EL PROYECTO DE LEY 1520, QUE PROPONE GARANTIZAR LA PROTECCIÓN DEL EMBARAZO

- **Why first (41 points):** tier 1; close-ish: 43-51; split AP, AP-PIS, APP, PD and 2 more (14 against their group).
- **When / result:** 2022-09-15; congreso; Sí 43, No 51, Abstain 7
- **Area:** abortion
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('CUESTIÓN PREVIA PARA QUE RETORNE A LA COMISIÓN DE MUJER Y FAMILIA EL PROYECTO DE LEY 1520, QUE PROPONE GARANTIZAR LA PRO'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('CUESTIÓN PREVIA PARA QUE RETORNE A LA COMISIÓN DE MUJER Y FAMILIA EL PROYECTO DE LEY 1))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/20947-31289-05106` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/20947-31289-05106 --by 'Christopher Joyce'`

### 8. `congreso/21960-32458-05246` ADMISIÓN A DEBATE DE LA MOCIÓN 4320, QUE PROPONE CENSURAR AL TERCER VICEPRESIDENTE, ALEJANDRO MUÑANTE BARRIOS

- **Why first (39 points):** tier 1; close-ish: 52-59; split AP, BM, ID, NA and 1 more (10 against their group).
- **When / result:** 2022-10-19; congreso; Sí 52, No 59
- **Area:** free speech and civil liberties
- **Lobbies:** Sí: PL 15, AP 10, BM 6, PB 5, PD 5, ID 4, CD-JPP 3, PP 3, NA 1. No: FP 22, APP 9, AP-PIS 7, RP 7, AP 3, SP 3, BM 3, NA 2, PP 2, ID 1. Abstain: PP 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('ADMISIÓN A DEBATE DE LA MOCIÓN 4320, QUE PROPONE CENSURAR AL TERCER VICEPRESIDENTE, ALEJANDRO MUÑANTE BARRIOS'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('ADMISIÓN A DEBATE DE LA MOCIÓN 4320, QUE PROPONE CENSURAR AL TERCER VICEPRESIDENTE, AL))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/21960-32458-05246` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/21960-32458-05246 --by 'Christopher Joyce'`

### 9. `congreso/20947-31290-05107` CUESTIÓN PREVIA PARA QUE PASE A LA COMISIÓN DE SALUD EL PROYECTO DE LEY 1520, QUE PROPONE GARANTIZAR LA PROTECCIÓN DEL EMBARAZO, DE LA MADRE

- **Why first (38 points):** tier 1; close-ish: 55-46; split AP, APP, BM, PL and 1 more (8 against their group).
- **When / result:** 2022-09-15; congreso; Sí 55, No 46, Abstain 6
- **Area:** abortion
- **Lobbies:** Sí: PL 11, AP 10, APP 8, PB 5, BM 5, CD-JPP 4, PP 4, NA 3, ? 2, ID 2, SP 1. No: FP 21, AP-PIS 7, RP 7, AP 3, ? 2, SP 2, PL 2, APP 1, BM 1. Abstain: PD 4, BM 2
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('CUESTIÓN PREVIA PARA QUE PASE A LA COMISIÓN DE SALUD EL PROYECTO DE LEY 1520, QUE PROPONE GARANTIZAR LA PROTECCIÓN DEL E'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('CUESTIÓN PREVIA PARA QUE PASE A LA COMISIÓN DE SALUD EL PROYECTO DE LEY 1520, QUE PROP))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/20947-31290-05107` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/20947-31290-05107 --by 'Christopher Joyce'`

### 10. `congreso/17815-26978-04134` VOTACIÓN EN PRIMER TÉRMINO DEL PÁRRAFO ADICIONAL QUE SE PROPONE EN EL ARTÍCULO 68 DEL REGLAMENTO, REFERIDO AL NÚMERO DE FIRMAS QUE REQUIEREN

- **Why first (36 points):** tier 1; close: 57-53; split AP, PP, SP (4 against their group).
- **When / result:** 2021-12-09; congreso; Sí 57, No 53, Abstain 3
- **Area:** free speech and civil liberties
- **Lobbies:** Sí: FP 21, APP 10, AP-PIS 8, RP 8, SP 5, PP 3, AP 2. No: PL 31, AP 11, JP 4, NA 4, ? 1, PP 1, SP 1. Abstain: APP 1, AP-PIS 1, RP 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('VOTACIÓN EN PRIMER TÉRMINO DEL PÁRRAFO ADICIONAL QUE SE PROPONE EN EL ARTÍCULO 68 DEL REGLAMENTO, REFERIDO AL NÚMERO DE '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('VOTACIÓN EN PRIMER TÉRMINO DEL PÁRRAFO ADICIONAL QUE SE PROPONE EN EL ARTÍCULO 68 DEL ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/17815-26978-04134` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/17815-26978-04134 --by 'Christopher Joyce'`

### 11. `congreso/sicr-2026-02-17-1355-p9` Cuestión de orden presentada par la congresista Zegarra Saboya en el sentido de que correspondía la vacancia y no la censura del presidente 

- **Why first (35 points):** tier 1; split AP, APP, AvP, HD and 3 more (11 against their group); this year.
- **When / result:** 2026-02-17; congreso; Sí 34, No 71, Abstain 1
- **Area:** free speech and civil liberties
- **Lobbies:** Sí: FP 18, SP 5, AvP 4, AP 3, APP 1, NA 1, PP 1, HD 1. No: APP 12, RP 11, PL 8, PP 8, AP 5, BDP 5, JP-VP-BM 5, BS 5, HD 4, NA 4, AvP 2, SP 2. Abstain: AP 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Cuestión de orden presentada par la congresista Zegarra Saboya en el sentido de que correspondía la vacancia y no la cen'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Cuestión de orden presentada par la congresista Zegarra Saboya en el sentido de que co))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/sicr-2026-02-17-1355-p9` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/sicr-2026-02-17-1355-p9 --by 'Christopher Joyce'`

### 12. `congreso/23048-34241-05815` CUESTIÓN PREVIA PARA QUE PASE A LA COMISIÓN DE SALUD EL PROYECTO DE LEY 785, QUE PROPONE RECONOCER DERECHOS AL CONCEBIDO

- **Why first (35 points):** tier 1; contested: 41-61; split AP, APP, BM, FP and 3 more (14 against their group).
- **When / result:** 2023-03-23; congreso; Sí 41, No 61, Abstain 2
- **Area:** abortion
- **Lobbies:** Sí: CD-JPP 9, APP 7, NA 5, BM 5, PP 4, PB 3, PL 3, FP 2, AP 1, PE 1, SP 1. No: FP 16, PL 9, AP 9, RP 9, AP-PIS 8, NA 3, SP 3, APP 2, BM 2. Abstain: PB 1, NA 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('CUESTIÓN PREVIA PARA QUE PASE A LA COMISIÓN DE SALUD EL PROYECTO DE LEY 785, QUE PROPONE RECONOCER DERECHOS AL CONCEBIDO'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('CUESTIÓN PREVIA PARA QUE PASE A LA COMISIÓN DE SALUD EL PROYECTO DE LEY 785, QUE PROPO))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/23048-34241-05815` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/23048-34241-05815 --by 'Christopher Joyce'`

### 13. `congreso/26082-37765-06236` TEXTO SUSTITUTORIO DEL PROYECTO DE LEY 2541, QUE PROPONE MODIFICAR LA LEY 29635, LEY DE LIBERTAD RELIGIOSA, CON EL FIN DE GARANTIZAR LA LIBE

- **Why first (30 points):** tier 1; split AP, APP, BM, CD-JPP and 4 more (20 against their group).
- **When / result:** 2023-06-15; congreso; Sí 64, No 35, Abstain 5
- **Area:** religious freedom
- **Lobbies:** Sí: FP 19, AP 8, BM 6, NA 5, AP-PIS 5, RP 5, APP 4, PP 3, CD-JPP 3, PL 3, SP 3. No: PL 12, CD-JPP 5, PB 4, APP 4, NA 3, SP 2, BM 2, PP 2, AP 1. Abstain: AP-PIS 2, PB 1, FP 1, PP 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('TEXTO SUSTITUTORIO DEL PROYECTO DE LEY 2541, QUE PROPONE MODIFICAR LA LEY 29635, LEY DE LIBERTAD RELIGIOSA, CON EL FIN D'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('TEXTO SUSTITUTORIO DEL PROYECTO DE LEY 2541, QUE PROPONE MODIFICAR LA LEY 29635, LEY D))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/26082-37765-06236` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/26082-37765-06236 --by 'Christopher Joyce'`

### 14. `congreso/sicr-2026-02-17-1425-p11` Texto sustitutorio de las mociones 21240, 21241, 21247, 21251, 21256, 21257 y 21284 (acumuladas), que propone censurar al actual presidente 

- **Why first (29 points):** tier 1; split AP, FP, HO, PF (4 against their group); this year.
- **When / result:** 2026-02-17; congreso; Sí 76, No 24, Abstain 3
- **Area:** free speech and civil liberties
- **Lobbies:** Sí: AP 9, PL 5, PP 5, APP 5, ? 5, RP 4, AFP 3, APR 3, FL 2, PR 2, AYP 2, AF 2, BS 2, HO 1, BP 1, FP 1, HE 1, IP-WF-BRA 1, AS 1, HD 1, IF-WF-EH 1, RR 1, PE 1, PA 1, AGP 1, AE 1, EF 1, AO 1, MA 1, ML 1, HA 1, PF 1, JIA 1, BI 1, JP-WYP-EM 1, BOP 1, P-YP-EMA 1, JP-YP-EL 1, JP 1, AB 1. No: FP 7, FR 2, DE
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Texto sustitutorio de las mociones 21240, 21241, 21247, 21251, 21256, 21257 y 21284 (acumuladas), que propone censurar a'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Texto sustitutorio de las mociones 21240, 21241, 21247, 21251, 21256, 21257 y 21284 (a))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/sicr-2026-02-17-1425-p11` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/sicr-2026-02-17-1425-p11 --by 'Christopher Joyce'`

### 15. `congreso/26145-38428-06751` RECONSIDERACIÓN DE LA VOTACIÓN DE LA INSISTENCIA EN LA AUTÓGRAFA OBSERVADA POR LA PRESIDENTA DE LA REPÚBLICA RECAÍDA EN EL PROYECTO DE LEY 7

- **Why first (28 points):** tier 1; split AP, AP-PIS, NA, PB and 3 more (16 against their group).
- **When / result:** 2023-11-09; congreso; Sí 38, No 63, Abstain 10
- **Area:** abortion
- **Lobbies:** Sí: NA 9, CD-JPP 9, PL 7, PB 4, BM 3, PP 2, AP-PIS 1, UDP 1, EM 1, AP 1. No: FP 17, RP 9, AP-PIS 7, APP 6, NA 6, SP 4, PL 4, PP 3, UDP 3, AP 2, EP 1, PB 1. Abstain: AP 3, PP 3, APP 1, BM 1, SP 1, EM 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('RECONSIDERACIÓN DE LA VOTACIÓN DE LA INSISTENCIA EN LA AUTÓGRAFA OBSERVADA POR LA PRESIDENTA DE LA REPÚBLICA RECAÍDA EN '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('RECONSIDERACIÓN DE LA VOTACIÓN DE LA INSISTENCIA EN LA AUTÓGRAFA OBSERVADA POR LA PRES))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/26145-38428-06751` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/26145-38428-06751 --by 'Christopher Joyce'`

### 16. `congreso/sicr-2013-10-21-1407-p3` AA, 9 (A 2 > 2 y, ANGELES |: MOCIÓN 8597; CENSURA A LA MINISTRA DE RELACIONES EXTERIORES EDA ADRIAA RIVA ARANC IN, POR «e HABER ESCLARECIDO 

- **Why first (28 points):** tier 1; close: 52-53; split UR (1 against their group).
- **When / result:** 2013-10-21; congreso; Sí 52, No 53, Abstain 4
- **Area:** free speech and civil liberties
- **Lobbies:** Sí: GPFP 35, PPC-APP 7, SN 5, CP 4, UR 1. No: NGP 39, PP 7, AP-FA 4, UR 2, NOAG 1. Abstain: SN 2, UR 2
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('AA, 9 (A 2 > 2 y, ANGELES |: MOCIÓN 8597; CENSURA A LA MINISTRA DE RELACIONES EXTERIORES EDA ADRIAA RIVA ARANC IN, POR «'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('AA, 9 (A 2 > 2 y, ANGELES |: MOCIÓN 8597; CENSURA A LA MINISTRA DE RELACIONES EXTERIOR))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/sicr-2013-10-21-1407-p3` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/sicr-2013-10-21-1407-p3 --by 'Christopher Joyce'`

### 17. `congreso/26147-38462-06776` TEXTO SUSTITUTORIO DE LAS MOCIONES DE CENSURA 8911 Y 8927, QUE PROPONE CENSURAR AL MINISTRO DEL INTERIOR VICENTE ROMERO FERNÁNDEZ, POR LAS C

- **Why first (27 points):** tier 1; split AP-PIS, APP, BM, CD-JPP and 4 more (15 against their group).
- **When / result:** 2023-11-15; congreso; Sí 65, No 25, Abstain 13
- **Area:** free speech and civil liberties
- **Lobbies:** Sí: FP 16, PL 10, NA 9, CD-JPP 8, UDP 5, AP 5, SP 3, PP 2, BM 2, PB 1, APP 1, AP-PIS 1, RP 1, PFP 1. No: NA 6, RP 5, APP 4, AP-PIS 3, BM 3, PP 2, CD-JPP 1, SP 1. Abstain: BM 3, RP 3, AP-PIS 2, PP 2, APP 2, PB 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('TEXTO SUSTITUTORIO DE LAS MOCIONES DE CENSURA 8911 Y 8927, QUE PROPONE CENSURAR AL MINISTRO DEL INTERIOR VICENTE ROMERO '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('TEXTO SUSTITUTORIO DE LAS MOCIONES DE CENSURA 8911 Y 8927, QUE PROPONE CENSURAR AL MIN))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/26147-38462-06776` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/26147-38462-06776 --by 'Christopher Joyce'`

### 18. `congreso/23055-34325-05879` MOCIÓN 5829, QUE PROPONE CENSURAR AL SEÑOR VICENTE ROMERO FERNÁNDEZ, MINISTRO DEL INTERIOR, AL ENCONTRARLO RESPONSABLE POLÍTICO DEL ABUSO DE

- **Why first (27 points):** tier 1; contested: 42-60; split AP, NA, SP (10 against their group).
- **When / result:** 2023-04-04; congreso; No 60, Abstain 4
- **Area:** free speech and civil liberties
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('MOCIÓN 5829, QUE PROPONE CENSURAR AL SEÑOR VICENTE ROMERO FERNÁNDEZ, MINISTRO DEL INTERIOR, AL ENCONTRARLO RESPONSABLE P'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('MOCIÓN 5829, QUE PROPONE CENSURAR AL SEÑOR VICENTE ROMERO FERNÁNDEZ, MINISTRO DEL INTE))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/23055-34325-05879` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/23055-34325-05879 --by 'Christopher Joyce'`

### 19. `congreso/sicr-2013-07-04-2130-p7` Ne. 7 No ey l o l/. So P a A a Es LD, / % Refatot eneral panas CUESTION PREVIA PARA VOTAR POR SEPARADO UNA ON EN EL INCISO 2 D T. 46 DEL COD

- **Why first (27 points):** tier 1; split AGC, AP-FA, GPFP, NGP and 2 more (14 against their group).
- **When / result:** 2013-07-04; congreso; Sí 25, No 56, Abstain 17
- **Area:** sex-based rights
- **Lobbies:** Sí: NGP 8, CP 5, AP-FA 5, SN 3, AGC 2, PP 1, GPFP 1. No: NGP 26, GPFP 16, AGC 7, PP 5, SN 1, AP-FA 1. Abstain: GPFP 10, NGP 2, SN 2, AP-FA 1, PP 1, AGC 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Ne. 7 No ey l o l/. So P a A a Es LD, / % Refatot eneral panas CUESTION PREVIA PARA VOTAR POR SEPARADO UNA ON EN EL INCI'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Ne. 7 No ey l o l/. So P a A a Es LD, / % Refatot eneral panas CUESTION PREVIA PARA VO))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/sicr-2013-07-04-2130-p7` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/sicr-2013-07-04-2130-p7 --by 'Christopher Joyce'`

### 20. `congreso/23059-34367-05913` SEGUNDA VOTACIÓN DEL TEXTO SUSTITUTORIO DEL PROYECTO DE LEY 785, QUE PROPONE RECONOCER DERECHOS AL CONCEBIDO

- **Why first (26 points):** tier 1; split AP, BM, NA, PL and 1 more (13 against their group).
- **When / result:** 2023-04-13; congreso; Sí 65, No 29, Abstain 2
- **Area:** abortion
- **Lobbies:** Sí: FP 17, AP 8, RP 8, APP 7, AP-PIS 6, SP 5, NA 4, PL 4, BM 4, PP 1, CO-JPP 1. No: PL 8, CD-JPP 7, PB 5, AP 4, NA 2, BM 2, PP 1. Abstain: PL 1, PP 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('SEGUNDA VOTACIÓN DEL TEXTO SUSTITUTORIO DEL PROYECTO DE LEY 785, QUE PROPONE RECONOCER DERECHOS AL CONCEBIDO'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('SEGUNDA VOTACIÓN DEL TEXTO SUSTITUTORIO DEL PROYECTO DE LEY 785, QUE PROPONE RECONOCER))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso/23059-34367-05913` in config/pe_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pe --confirm congreso/23059-34367-05913 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (16 waiting): #1 `congreso/23048-34243-05814` 2023-03-23, 50 pts; #3 `congreso/32470-50979-09689` 2026-05-07, 47 pts; #7 `congreso/20947-31289-05106` 2022-09-15, 41 pts
- **sex-based rights** (6 waiting): #19 `congreso/sicr-2013-07-04-2130-p7` 2013-07-04, 27 pts; #24 `congreso/26111-38120-06522` 2023-09-14, 25 pts; #28 `congreso/26111-38124-06526` 2023-09-14, 24 pts
- **parental rights and education** (2 waiting): #61 `congreso/sicr-2015-04-09-2007-p12` 2015-04-09, 12 pts; #99 `congreso/sicr-2015-04-09-2002-p11` 2015-04-09, -10 pts
- **free speech and civil liberties** (54 waiting): #4 `congreso/26116-38162-06550` 2023-09-21, 46 pts; #5 `congreso/20957-31375-05173` 2022-10-06, 45 pts; #6 `congreso/26116-38150-06540` 2023-09-21, 44 pts
- **religious freedom** (6 waiting): #3 `congreso/32470-50979-09689` 2026-05-07, 47 pts; #13 `congreso/26082-37765-06236` 2023-06-15, 30 pts; #23 `congreso/26131-38280-06648` 2023-10-18, 25 pts
- **marriage and family** (2 waiting): #54 `congreso/17774-26636-03930` 2021-09-09, 15 pts; #79 `congreso/17774-26637-03929` 2021-09-09, -5 pts
- **migration** (5 waiting): #68 `congreso/sicr-2014-10-09-1918-p21` 2014-10-09, 8 pts; #81 `congreso/17820-27051-04194` 2021-12-17, -7 pts; #83 `congreso/sicr-2013-10-17-2031-p19` 2013-10-17, -7 pts
- **prostitution and trafficking** (25 waiting): #2 `congreso/31432-48570-09332` 2025-11-05, 49 pts; #44 `congreso/sicr-2015-03-12-1616-p6` 2015-03-12, 20 pts; #46 `congreso/31432-48569-09331` 2025-11-05, 18 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

