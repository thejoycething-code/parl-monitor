# Brazil 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-06, by rules, no AI call. **This list confirms nothing.** It ranks the 37 readings waiting in `config/br_stance.yaml` (0 proposed, 11 procedural, 26 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-br-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc br --confirm camara-2310837-8 --by 'Christopher Joyce'

## Top 20

### 1. `camara-2482078-57` Aprovado o Projeto de Decreto Legislativo nº 3, de 2025. Sim: 317; Não: 111; Abstenção: 1; Total: 429.

- **Why first (95 points):** a vote on the whole text; the last such vote on its bill; watched bill PDL 3/2025; split AVANTE, MDB, PDT, PP and 7 more (22 against their group); meaning line ready.
- **When / result:** 2025-11-05; Câmara; approved; Sim 317, Não 111, Abstain 2
- **On:** Susta os efeitos da Resolução nº 258, de 23 de dezembro de 2024, do Conselho Nacional dos Direitos da Criança e do Adolescente (CONANDA).
- **Area:** abortion
- **Lobbies:** Sim: PL 74, UNIÃO 46, PSD 39, PP 38, REPUBLICANOS 38, MDB 32, PODE 15, PSDB 9, AVANTE 5, NOVO 4, PSB 4, PDT 4, PRD 3, SOLIDARIEDADE 2, PT 2, PV 1, CIDADANIA 1. Não: PT 60, PSOL 13, PSB 9, PCdoB 9, UNIÃO 4, PDT 3, PV 3, PSDB 2, REDE 2, AVANTE 2, REPUBLICANOS 1, PP 1, SOLIDARIEDADE 1, MDB 1. Abstain: 
- Meaning: **Sim** = to pass PDL 3/2025 (Suspends CONANDA Resolution 258/2024 on abortion care for girls who are victims of rape) as a whole; **Não** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for PDL 3/2025, PDL 3/2025: CitizenGO's position on 'Susta os efeitos da Resolução nº 258, de 23 de dezembro de 2024, do Conselho Nacional dos Direitos da Criança e do Adolescente 
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for PDL 3/2025, PDL 3/2025: CitizenGO's position on 'Susta o))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-2482078-57` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-2482078-57 --by 'Christopher Joyce'`

### 2. `camara-2310837-8` Aprovado o Requerimento de Urgência (Art. 154 do RICD). Sim: 238; não: 192; total: 430.

- **Why first (48 points):** amendment-level (lower); watched bill PL 2630/2020; contested: 238-192; split AVANTE, MDB, PATRIOTA, PDT and 9 more (89 against their group); meaning line ready.
- **When / result:** 2023-04-25; Câmara; approved; Sim 238, Não 192, Abstain 1
- **On:** Institui a Lei Brasileira de Liberdade, Responsabilidade e Transparência na Internet.
- **Area:** free speech and civil liberties
- Meaning: **Sim** = to grant urgency procedure to the bill regulating internet platforms and online disinformation (the "fake news" bill), so it could be taken up faster; **Não** = against granting urgency, so the bill would follow the normal, slower timetable. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Vote is an urgency request for the internet regulation bill, not an amendment.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc br --confirm camara-2310837-8 --by 'Christopher Joyce'`

### 3. `senado-6147` Votação da Emenda 153 (Subst.) ao PL 2630/2020, com os ajustes propostos pelo Relator, ressalvados os destaques.

- **Why first (46 points):** amendment-level (lower); watched bill PL 2630/2020; contested: 44-32; split CIDADANIA, MDB, PL, PODE and 5 more (16 against their group); meaning line ready.
- **When / result:** 2020-06-30; Senado; A; Sim 44, Não 32, Abstain 5
- **On:** Institui a Lei Brasileira de Liberdade, Responsabilidade e Transparência na Internet.
- **Area:** free speech and civil liberties
- **Lobbies:** Sim: PSD 9, MDB 8, PT 6, DEM 5, PP 3, PDT 3, REDE 2, CIDADANIA 2, PL 1, PODE 1, PSDB 1, PROS 1, PSB 1, REPUBLICANOS 1. Não: PODE 9, MDB 4, PSDB 4, PP 3, PSD 3, PROS 2, PSL 2, PSC 1, PL 1, S/Partido 1, CIDADANIA 1, PSB 1. Abstain: MDB 1, PSDB 1
- Meaning: **Sim** = to adopt amendment 153 to PL 2630/2020 (platform regulation); **Não** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Votação da Emenda 153 (Subst.) ao PL 2630/2020, com os ajustes propostos pelo Relator, ressalvados os destaques.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Votação da Emenda 153 (Subst.) ao PL 2630/2020, com os ajustes propostos pelo Relator, ressalvados o))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-6147` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm senado-6147 --by 'Christopher Joyce'`

### 4. `senado-6148` Votação da Emenda nº 142 - PLEN ao Projeto de Lei nº 2.630, de 2020, destacada.

- **Why first (46 points):** amendment-level (lower); watched bill PL 2630/2020; contested: 28-41; split CIDADANIA, DEM, MDB, PDT and 5 more (16 against their group); meaning line ready.
- **When / result:** 2020-06-30; Senado; R; Sim 28, Não 41, Abstain 12
- **On:** Institui a Lei Brasileira de Liberdade, Responsabilidade e Transparência na Internet.
- **Area:** free speech and civil liberties
- **Lobbies:** Sim: PODE 8, PP 3, MDB 3, PSD 3, PSDB 2, REDE 2, PSL 2, DEM 1, PDT 1, PROS 1, S/Partido 1, CIDADANIA 1. Não: PSD 8, MDB 7, PT 6, DEM 4, PP 3, PL 2, PSDB 2, CIDADANIA 2, PSB 2, PSC 1, PDT 1, PODE 1, PROS 1, REPUBLICANOS 1. Abstain: PSDB 1
- Meaning: **Sim** = to adopt amendment 142 to PL 2630/2020 (platform regulation); **Não** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Votação da Emenda nº 142 - PLEN ao Projeto de Lei nº 2.630, de 2020, destacada.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Votação da Emenda nº 142 - PLEN ao Projeto de Lei nº 2.630, de 2020, destacada.'): which side is our))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-6148` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm senado-6148 --by 'Christopher Joyce'`

### 5. `camara-2553457-17` Aprovado o Requerimento de Urgência (Art. 155 do RICD). Sim: 313; Não: 119; Abstenção: 1; Total: 433.

- **Why first (43 points):** amendment-level (lower); watched bill PDL 3/2025; split AVANTE, PDT, PODE, PP and 5 more (16 against their group); meaning line ready.
- **When / result:** 2025-11-05; Câmara; approved; Sim 313, Não 119, Abstain 1
- **On:** Susta os efeitos da Resolução nº 258, de 23 de dezembro de 2024, do Conselho Nacional dos Direitos da Criança e do Adolescente (CONANDA).
- **Area:** abortion
- **Lobbies:** Sim: PL 75, UNIÃO 45, REPUBLICANOS 41, PSD 41, PP 36, MDB 32, PODE 13, PSDB 9, NOVO 5, AVANTE 5, PRD 4, CIDADANIA 2, SOLIDARIEDADE 2, PSB 2, PDT 1. Não: PT 60, PSOL 13, PSB 12, PCdoB 9, PDT 6, UNIÃO 4, PV 4, PP 3, REDE 2, AVANTE 2, PSDB 1, PRD 1, PODE 1, SOLIDARIEDADE 1. Abstain: PSDB 1
- Meaning: **Sim** = approving an urgency request to fast-track the bill suspending CONANDA Resolution 258/2024 on abortion care for girls who are rape victims; **Não** = rejecting the urgency request, so the bill suspending CONANDA Resolution 258/2024 keeps its ordinary route. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Aprovado o Requerimento de Urgência (Art. 155 do RICD). Sim: 313; Não: 119; Abstenção: 1; Total: 433.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Aprovado o Requerimento de Urgência (Art. 155 do RICD). Sim: 313; Não: 119; Abstenção: 1; Total: 433))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-2553457-17` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-2553457-17 --by 'Christopher Joyce'`

### 6. `camara-534328-180` Mantido o texto. Sim: 227; não: 105; total: 332.

- **Why first (40 points):** amendment-level (lower); watched bill PL 1338/2022; split AVANTE, CIDADANIA, MDB, PDT and 7 more (26 against their group); meaning line ready.
- **When / result:** 2022-05-19; Câmara; Sim 227, Não 105, Abstain 1
- **On:** Acrescenta parágrafo ao art. 23 da Lei nº 9.394, de 1996, de diretrizes e bases da educação nacional, para dispor sobre a possibilidade de oferta domiciliar da educação básica. NOVA EMENTA: Altera as
- **Area:** parental rights and education
- Meaning: **Sim** = to keep the challenged part of PL 1338/2022 (Home education (educação domiciliar)) as drafted; **Não** = to strike the challenged part out. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Mantido o texto. Sim: 227; não: 105; total: 332.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Mantido o texto. Sim: 227; não: 105; total: 332.'): which side is ours depends on its text, which th))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-534328-180` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-534328-180 --by 'Christopher Joyce'`

### 7. `camara-534328-184` Rejeitada a Emenda de Plenário n° 4. Sim: 54; não: 271; total: 325.

- **Why first (40 points):** amendment-level (lower); watched bill PL 1338/2022; split AVANTE, MDB, PL, PSC and 4 more (34 against their group); meaning line ready.
- **When / result:** 2022-05-19; Câmara; rejected; Sim 54, Não 271, Abstain 1
- **On:** Acrescenta parágrafo ao art. 23 da Lei nº 9.394, de 1996, de diretrizes e bases da educação nacional, para dispor sobre a possibilidade de oferta domiciliar da educação básica. NOVA EMENTA: Altera as
- **Area:** parental rights and education
- Meaning: **Sim** = sim voted for adopting Plenary Amendment 4 to the home education bill, which the House then rejected; **Não** = não voted against Plenary Amendment 4 to the home education bill, so the amendment was rejected. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 4. Sim: 54; não: 271; total: 325.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 4. Sim: 54; não: 271; total: 325.'): which side is ours depends on))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-534328-184` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-534328-184 --by 'Christopher Joyce'`

### 8. `camara-534328-187` Rejeitada a Emenda de Plenário n° 6. Sim: 111; não: 252: total: 363.

- **Why first (40 points):** amendment-level (lower); watched bill PL 1338/2022; split AVANTE, CIDADANIA, MDB, PDT and 8 more (30 against their group); meaning line ready.
- **When / result:** 2022-05-19; Câmara; rejected; Sim 111, Não 252, Abstain 1
- **On:** Acrescenta parágrafo ao art. 23 da Lei nº 9.394, de 1996, de diretrizes e bases da educação nacional, para dispor sobre a possibilidade de oferta domiciliar da educação básica. NOVA EMENTA: Altera as
- **Area:** parental rights and education
- Meaning: **Sim** = sim voted for adopting Plenary Amendment 6 to the home education bill, which the House then rejected; **Não** = não voted against Plenary Amendment 6 to the home education bill, so the amendment was rejected. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 6. Sim: 111; não: 252: total: 363.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 6. Sim: 111; não: 252: total: 363.'): which side is ours depends o))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-534328-187` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-534328-187 --by 'Christopher Joyce'`

### 9. `camara-534328-190` Rejeitada a Emenda de Plenário n° 14. Sim: 123; não: 220; total: 343.

- **Why first (40 points):** amendment-level (lower); watched bill PL 1338/2022; split AVANTE, CIDADANIA, MDB, PATRIOTA and 6 more (29 against their group); meaning line ready.
- **When / result:** 2022-05-19; Câmara; rejected; Sim 123, Não 220, Abstain 1
- **On:** Acrescenta parágrafo ao art. 23 da Lei nº 9.394, de 1996, de diretrizes e bases da educação nacional, para dispor sobre a possibilidade de oferta domiciliar da educação básica. NOVA EMENTA: Altera as
- **Area:** parental rights and education
- Meaning: **Sim** = sim voted for adopting Plenary Amendment 14 to the home education bill, which the House then rejected; **Não** = não voted against Plenary Amendment 14 to the home education bill, so the amendment was rejected. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 14. Sim: 123; não: 220; total: 343.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 14. Sim: 123; não: 220; total: 343.'): which side is ours depends ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-534328-190` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-534328-190 --by 'Christopher Joyce'`

### 10. `camara-534328-194` Rejeitada a Emenda de Plenário n° 3. Sim: 47; não: 283; total: 330.

- **Why first (40 points):** amendment-level (lower); watched bill PL 1338/2022; split AVANTE, MDB, PL, PP and 6 more (40 against their group); meaning line ready.
- **When / result:** 2022-05-19; Câmara; rejected; Sim 47, Não 283, Abstain 1
- **On:** Acrescenta parágrafo ao art. 23 da Lei nº 9.394, de 1996, de diretrizes e bases da educação nacional, para dispor sobre a possibilidade de oferta domiciliar da educação básica. NOVA EMENTA: Altera as
- **Area:** parental rights and education
- Meaning: **Sim** = sim voted for adopting Plenary Amendment 3 to the home education bill, which the House then rejected; **Não** = não voted against Plenary Amendment 3 to the home education bill, so the amendment was rejected. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 3. Sim: 47; não: 283; total: 330.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 3. Sim: 47; não: 283; total: 330.'): which side is ours depends on))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-534328-194` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-534328-194 --by 'Christopher Joyce'`

### 11. `camara-534328-200` Rejeitada a Emenda de Plenário n° 12. Sim: 96; não: 197; total: 293.

- **Why first (40 points):** amendment-level (lower); watched bill PL 1338/2022; split AVANTE, MDB, PDT, PL and 4 more (25 against their group); meaning line ready.
- **When / result:** 2022-05-19; Câmara; rejected; Sim 96, Não 197, Abstain 1
- **On:** Acrescenta parágrafo ao art. 23 da Lei nº 9.394, de 1996, de diretrizes e bases da educação nacional, para dispor sobre a possibilidade de oferta domiciliar da educação básica. NOVA EMENTA: Altera as
- **Area:** parental rights and education
- Meaning: **Sim** = sim voted for adopting Plenary Amendment 12 to the home education bill, which the House then rejected; **Não** = não voted against Plenary Amendment 12 to the home education bill, so the amendment was rejected. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 12. Sim: 96; não: 197; total: 293.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 12. Sim: 96; não: 197; total: 293.'): which side is ours depends o))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-534328-200` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-534328-200 --by 'Christopher Joyce'`

### 12. `camara-534328-203` Rejeitada a Emenda de Plenário n° 5. Sim: 99; não: 229; total: 328.

- **Why first (40 points):** amendment-level (lower); watched bill PL 1338/2022; split AVANTE, MDB, PDT, PL and 4 more (23 against their group); meaning line ready.
- **When / result:** 2022-05-19; Câmara; rejected; Sim 99, Não 229, Abstain 1
- **On:** Acrescenta parágrafo ao art. 23 da Lei nº 9.394, de 1996, de diretrizes e bases da educação nacional, para dispor sobre a possibilidade de oferta domiciliar da educação básica. NOVA EMENTA: Altera as
- **Area:** parental rights and education
- Meaning: **Sim** = sim voted for adopting Plenary Amendment 5 to the home education bill, which the House then rejected; **Não** = não voted against Plenary Amendment 5 to the home education bill, so the amendment was rejected. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 5. Sim: 99; não: 229; total: 328.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 5. Sim: 99; não: 229; total: 328.'): which side is ours depends on))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-534328-203` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-534328-203 --by 'Christopher Joyce'`

### 13. `camara-534328-167` Aprovada a Subemenda Substitutiva Global ao Projeto de Lei nº 3.179, de 2012, adotada pela Relatora da Comissão Especial, ressalvados os des

- **Why first (40 points):** amendment-level (lower); watched bill PL 1338/2022; split AVANTE, CIDADANIA, MDB, PL and 8 more (44 against their group); meaning line ready.
- **When / result:** 2022-05-18; Câmara; approved; Sim 264, Não 144, Abstain 3
- **On:** Acrescenta parágrafo ao art. 23 da Lei nº 9.394, de 1996, de diretrizes e bases da educação nacional, para dispor sobre a possibilidade de oferta domiciliar da educação básica. NOVA EMENTA: Altera as
- **Area:** parental rights and education
- Meaning: **Sim** = sim approved the rapporteur's global substitute to Bill 3179/2012 on home-based basic education, except points set aside for separate votes; **Não** = não voted against the rapporteur's global substitute to Bill 3179/2012 on home-based basic education, except points set aside for separate votes. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Aprovada a Subemenda Substitutiva Global ao Projeto de Lei nº 3.179, de 2012, adotada pela Relatora da Comissão Especial'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Aprovada a Subemenda Substitutiva Global ao Projeto de Lei nº 3.179, de 2012, adotada pela Relatora ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-534328-167` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-534328-167 --by 'Christopher Joyce'`

### 14. `camara-534328-197` Mantido o texto. Sim: 206; não: 89; total: 295.

- **Why first (39 points):** amendment-level (lower); watched bill PL 1338/2022; split AVANTE, MDB, PL, PSD and 2 more (19 against their group); meaning line ready.
- **When / result:** 2022-05-19; Câmara; Sim 206, Não 89, Abstain 1
- **On:** Acrescenta parágrafo ao art. 23 da Lei nº 9.394, de 1996, de diretrizes e bases da educação nacional, para dispor sobre a possibilidade de oferta domiciliar da educação básica. NOVA EMENTA: Altera as
- **Area:** parental rights and education
- Meaning: **Sim** = to keep the challenged part of PL 1338/2022 (Home education (educação domiciliar)) as drafted; **Não** = to strike the challenged part out. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Mantido o texto. Sim: 206; não: 89; total: 295.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Mantido o texto. Sim: 206; não: 89; total: 295.'): which side is ours depends on its text, which the))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-534328-197` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-534328-197 --by 'Christopher Joyce'`

### 15. `senado-6149` Votação do Art. 10 do Substitutivo ao Projeto de Lei nº 2.630, de 2020, destacado.

- **Why first (39 points):** amendment-level (lower); watched bill PL 2630/2020; contested: 40-32; split CIDADANIA, DEM, MDB, PL and 6 more (16 against their group); meaning line quotes the source.
- **When / result:** 2020-06-30; Senado; A; Sim 40, Não 32, Abstain 9
- **On:** Institui a Lei Brasileira de Liberdade, Responsabilidade e Transparência na Internet.
- **Area:** free speech and civil liberties
- **Lobbies:** Sim: PSD 9, MDB 8, PT 6, PP 3, DEM 3, PODE 2, PDT 2, CIDADANIA 2, PL 1, PROS 1, PSB 1, REDE 1, REPUBLICANOS 1. Não: PODE 8, PSDB 6, PP 3, MDB 3, PSL 2, PSD 2, PSC 1, DEM 1, REDE 1, PL 1, PROS 1, S/Partido 1, CIDADANIA 1, PSB 1
- Meaning: **Sim** = to adopt the amendment or part put to the vote (“Votação do Art. 10 do Substitutivo ao Projeto de Lei nº 2.630, de…”) on PL 2630/2020 (platform regulation); **Não** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Votação do Art. 10 do Substitutivo ao Projeto de Lei nº 2.630, de 2020, destacado.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Votação do Art. 10 do Substitutivo ao Projeto de Lei nº 2.630, de 2020, destacado.'): which side is ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-6149` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm senado-6149 --by 'Christopher Joyce'`

### 16. `camara-2374400-58` Aprovada a Emenda de Plenário nº 34. Sim: 203; não: 164; total: 367.

- **Why first (38 points):** amendment-level (lower); tier 1; contested: 203-164; split CIDADANIA, MDB, PATRIOTA, PDT and 8 more (38 against their group); meaning line ready.
- **When / result:** 2023-09-13; Câmara; approved; Sim 203, Não 164, Abstain 1
- **On:** Altera a Medida Provisória nº 2.158-35, de 24 de agosto de 2001, a Lei nº 5.768, de 20 de dezembro de 1971, e a Lei nº 13.756, de 12 de dezembro de 2018. NOVA EMENTA: Dispõe sobre a modalidade lotéric
- **Area:** gambling and betting
- **Lobbies:** Sim: PL 69, REPUBLICANOS 34, MDB 29, PSD 26, UNIÃO 14, PSDB 10, PP 7, NOVO 3, PT 3, PODE 3, CIDADANIA 2, SOLIDARIEDADE 1, PDT 1, PATRIOTA 1. Não: PT 44, UNIÃO 33, PP 29, PDT 11, PSB 10, PODE 8, PSOL 7, PCdoB 6, PL 4, AVANTE 4, REDE 1, REPUBLICANOS 1, MDB 1, PATRIOTA 1, SOLIDARIEDADE 1, PSD 1, CIDADA
- Meaning: **Sim** = voting Yes approved Plenary Amendment 34 to the bill on fixed-odds betting, a lottery modality, changing the text as the amendment proposed; **Não** = voting No opposed Plenary Amendment 34, leaving the fixed-odds betting bill's text as it stood. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Aprovada a Emenda de Plenário nº 34. Sim: 203; não: 164; total: 367.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Aprovada a Emenda de Plenário nº 34. Sim: 203; não: 164; total: 367.'): which side is ours depends o))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-2374400-58` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-2374400-58 --by 'Christopher Joyce'`

### 17. `camara-534328-177` Rejeitada a Emenda de Plenário n° 11. Sim: 42; não: 231; abstenção: 2; total: 275.

- **Why first (38 points):** amendment-level (lower); watched bill PL 1338/2022; split CIDADANIA, MDB, PDT, PL and 4 more (16 against their group); meaning line ready.
- **When / result:** 2022-05-19; Câmara; rejected; Sim 42, Não 231, Abstain 47
- **On:** Acrescenta parágrafo ao art. 23 da Lei nº 9.394, de 1996, de diretrizes e bases da educação nacional, para dispor sobre a possibilidade de oferta domiciliar da educação básica. NOVA EMENTA: Altera as
- **Area:** parental rights and education
- Meaning: **Sim** = sim voted for adopting Plenary Amendment 11 to the home education bill, which the House then rejected; **Não** = não voted against Plenary Amendment 11 to the home education bill, so the amendment was rejected. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 11. Sim: 42; não: 231; abstenção: 2; total: 275.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 11. Sim: 42; não: 231; abstenção: 2; total: 275.'): which side is ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-534328-177` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-534328-177 --by 'Christopher Joyce'`

### 18. `senado-6797` Votação nominal da Emenda nº 139 ao Projeto de Lei nº 3.626, de 2023, destacada.

- **Why first (34 points):** amendment-level (lower); tier 1; contested: 37-27; split MDB, PODE, PP, PSB and 3 more (13 against their group); meaning line ready.
- **When / result:** 2023-12-12; Senado; A; Sim 37, Não 27, Abstain 17
- **On:** Altera a Medida Provisória nº 2.158-35, de 24 de agosto de 2001, a Lei nº 5.768, de 20 de dezembro de 1971, e a Lei nº 13.756, de 12 de dezembro de 2018. NOVA EMENTA: Dispõe sobre a modalidade lotéric
- **Area:** gambling and betting
- **Lobbies:** Sim: PL 11, PODE 5, REPUBLICANOS 4, UNIÃO 3, PSD 3, PP 2, PSB 2, PSDB 2, PT 2, NOVO 1, PDT 1, MDB 1. Não: MDB 6, PSD 6, PT 6, PP 3, UNIÃO 2, PSB 2, REDE 1, PODE 1
- Meaning: **Sim** = voting Yes supported Amendment 139 to the bill regulating fixed-odds betting, which had been separated for its own roll-call vote; **Não** = voting No opposed Amendment 139, so the fixed-odds betting bill would not take that change. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Votação nominal da Emenda nº 139 ao Projeto de Lei nº 3.626, de 2023, destacada.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Votação nominal da Emenda nº 139 ao Projeto de Lei nº 3.626, de 2023, destacada.'): which side is ou))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-6797` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm senado-6797 --by 'Christopher Joyce'`

### 19. `camara-15460-176` Rejeitada a Emenda de Plenário nº 6. Sim: 129; não: 265; abstenção: 7; total: 401.

- **Why first (30 points):** amendment-level (lower); tier 1; split AVANTE, MDB, PATRIOTA, PCdoB and 11 more (64 against their group); meaning line ready.
- **When / result:** 2022-02-24; Câmara; rejected; Sim 129, Não 265, Abstain 8
- **On:** Revoga os dispositivos legais que menciona , referentes à prática do " jogo do bicho " NOVA EMENTA: Dispõe sobre a exploração de jogos e apostas em todo o território nacional; altera a Lei nº 7.291, d
- **Area:** gambling and betting
- **Lobbies:** Sim: PT 43, REPUBLICANOS 14, PSB 13, UNIÃO 11, PL 8, PSOL 7, PCdoB 6, PODE 5, PV 4, PATRIOTA 3, PSDB 3, PDT 2, PROS 2, PSD 2, AVANTE 2, PSC 1, MDB 1, REDE 1, PTB 1. Não: UNIÃO 50, PP 32, PSD 27, PL 25, MDB 24, PDT 19, PSDB 18, REPUBLICANOS 11, PSB 11, CIDADANIA 8, SOLIDARIEDADE 8, NOVO 7, PODE 6, PS
- Meaning: **Sim** = voting sim supported adopting plenary amendment 6 to the bill on gambling and betting nationwide, but the chamber rejected that amendment; **Não** = voting não opposed plenary amendment 6, so the gambling and betting bill kept its text without that change. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Rejeitada a Emenda de Plenário nº 6. Sim: 129; não: 265; abstenção: 7; total: 401.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Rejeitada a Emenda de Plenário nº 6. Sim: 129; não: 265; abstenção: 7; total: 401.'): which side is ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-15460-176` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-15460-176 --by 'Christopher Joyce'`

### 20. `camara-2208720-68` Rejeitada a Emenda n° 72. Sim 114, não 284, total 398.

- **Why first (30 points):** amendment-level (lower); tier 1; split CIDADANIA, MDB, PDT, PODE and 6 more (25 against their group); meaning line ready.
- **When / result:** 2019-10-15; Câmara; rejected; Sim 114, Não 284, Abstain 1
- **On:** Altera a Lei nº 13.844, de 18 junho de 2019, a Lei nº 8.171, de 17 de janeiro de 1991, a Lei nº 12.897, de 18 de dezembro de 2013, a Lei nº 9.613, de 3 de março de 1998, e a Lei nº 13.334, de 13 de se
- **Area:** sex-based rights
- **Lobbies:** Sim: PT 41, PDT 20, PSB 17, PSOL 9, CIDADANIA 7, PCdoB 6, PSDB 3, PROS 2, PSD 2, PV 2, PODE 2, MDB 1, SOLIDARIEDADE 1, REDE 1. Não: PSL 48, PL 32, PSD 28, MDB 27, PP 25, PSDB 20, REPUBLICANOS 19, DEM 17, PTB 11, SOLIDARIEDADE 11, PSB 7, NOVO 7, PSC 6, PDT 5, PODE 5, PROS 5, AVANTE 5, PATRIOTA 4, PV 
- Meaning: **Sim** = voting Sim meant adopting amendment 72 to the bill reorganising the basic structure of the Presidency and ministries; **Não** = voting Não meant rejecting amendment 72, keeping it out of the bill reorganising the Presidency and ministries. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Rejeitada a Emenda n° 72. Sim 114, não 284, total 398.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Rejeitada a Emenda n° 72. Sim 114, não 284, total 398.'): which side is ours depends on its text, wh))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-2208720-68` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-2208720-68 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (7 waiting): #1 `camara-2482078-57` 2025-11-05, 95 pts; #5 `camara-2553457-17` 2025-11-05, 43 pts; #21 `camara-340812-208` 2016-04-27, 30 pts
- **sex-based rights** (1 waiting): #20 `camara-2208720-68` 2019-10-15, 30 pts
- **parental rights and education** (12 waiting): #6 `camara-534328-180` 2022-05-19, 40 pts; #7 `camara-534328-184` 2022-05-19, 40 pts; #8 `camara-534328-187` 2022-05-19, 40 pts
- **free speech and civil liberties** (4 waiting): #2 `camara-2310837-8` 2023-04-25, 48 pts; #3 `senado-6147` 2020-06-30, 46 pts; #4 `senado-6148` 2020-06-30, 46 pts
- **religious freedom** (4 waiting): #22 `camara-2351506-95` 2026-05-28, 27 pts; #33 `camara-2351506-102` 2026-05-28, 0 pts; #36 `camara-2351506-34` 2023-09-19, -17 pts
- **marriage and family** (4 waiting): #26 `camara-346155-112` 2023-10-10, 25 pts; #28 `senado-4758` 2010-07-07, 19 pts; #30 `camara-597005-101` 2015-09-24, 15 pts
- **prostitution and trafficking** (1 waiting): #34 `senado-5692` 2017-04-19, 0 pts
- **gambling and betting** (4 waiting): #16 `camara-2374400-58` 2023-09-13, 38 pts; #18 `senado-6797` 2023-12-12, 34 pts; #19 `camara-15460-176` 2022-02-24, 30 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

