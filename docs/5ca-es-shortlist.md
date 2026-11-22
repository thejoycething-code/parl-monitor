# Spain 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-11-08, by rules, no AI call. **This list confirms nothing.** It ranks the 30 readings waiting in `config/es_stance.yaml` (6 proposed, 13 procedural, 11 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-es-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc es --confirm congreso-15-13-1 congreso-15-191-3 congreso-15-46-10 congreso-15-46-11 congreso-15-46-13 congreso-15-46-2 congreso-15-46-3 congreso-15-46-4 congreso-15-46-5 --by 'Christopher Joyce'

## Top 20

### 1. `congreso-15-13-1` Proposición de Ley del Grupo Parlamentario Plurinacional SUMAR, Orgánica de reforma de la Ley Orgánica 10/1995, de 23 de noviembre, del Códi

- **Why first (83 points):** a vote on the whole text; tier 1; values proposed: one tick to sign; close: 177-169; split GMx (1 against their group); meaning line ready.
- **When / result:** 2023-12-19; Congreso; Sí 177, No 169
- **On:** Toma en consideración de Proposiciones de Ley.
- **Area:** free speech and civil liberties
- Meaning: **Sí** = to take into consideration the Sumar bill reforming the Criminal Code to protect freedom of expression, so that it proceeds to detailed examination; **No** = to reject taking into consideration the Sumar bill reforming the Criminal Code to protect freedom of expression. _(read by the free session judge)_
- **Proposed:** Sí +2, No -2
  - Voted Sí on 15/122/000006 (SUMAR bill reforming the Penal Code for free expression, expected to repeal offences such ): for passing it, with CitizenGO's position.
- **Flag:** On the bill's direction: HazteOir team to confirm: it repeals the offence of offending religious sentiments.
- **Auto-check:** left for a person: direction not settled (15/122/000006 is flagged: HazteOir team to confirm: it repeals the offence of offending religious sentiments.)
- **Sign:** `python3 tools/country_5ca.py --cc es --confirm congreso-15-13-1 --by 'Christopher Joyce'`

### 2. `congreso-15-175-2` Proposición de Ley del Grupo Parlamentario VOX, de modificación del Código Civil, para la protección de los menores tutelados en situación d

- **Why first (48 points):** a vote on the whole text; tier 1; meaning line quotes the source; this year.
- **When / result:** 2026-04-28; Congreso; Sí 33, No 178, Abstain 138
- **On:** Toma en consideración de Proposiciones de Ley.
- **Area:** prostitution and trafficking
- **Lobbies:** Sí: GVOX 33. No: GS 121, GSUMAR 26, GMx 7, GR 7, GEH Bildu 6, GJxCAT 6, GV (EAJ-PNV) 5. Abstain: GP 137, GMx 1
- Meaning: **Sí** = to pass the text “Proposición de Ley del Grupo Parlamentario VOX, de modificación del Código Civil, para la…” as a whole; **No** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 15/122/000209: CitizenGO's position on 'Toma en consideración de Proposiciones de Ley.' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 15/122/000209: CitizenGO's position on 'Toma en consider))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso-15-175-2` in config/es_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc es --confirm congreso-15-175-2 --by 'Christopher Joyce'`

### 3. `congreso-15-173-2` Proposición de Ley del Grupo Parlamentario Socialista, de modificación de la regulación sobre la crioconservación de ovocitos.

- **Why first (48 points):** a vote on the whole text; tier 1; meaning line quotes the source; this year.
- **When / result:** 2026-04-21; Congreso; Sí 306, No 33, Abstain 8
- **On:** Toma en consideración de Proposiciones de Ley.
- **Area:** surrogacy and embryology
- **Lobbies:** Sí: GP 137, GS 119, GSUMAR 25, GMx 7, GR 7, GEH Bildu 6, GV (EAJ-PNV) 5. No: GVOX 33. Abstain: GJxCAT 7, GMx 1
- Meaning: **Sí** = to pass the text “Proposición de Ley del Grupo Parlamentario Socialista, de modificación de la regulación…” as a whole; **No** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 15/122/000267: CitizenGO's position on 'Toma en consideración de Proposiciones de Ley.' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 15/122/000267: CitizenGO's position on 'Toma en consider))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso-15-173-2` in config/es_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc es --confirm congreso-15-173-2 --by 'Christopher Joyce'`

### 4. `congreso-15-192-56` Proposición de Ley Orgánica de reforma de la Ley Orgánica 10/1995, de 23 de noviembre, del Código Penal para la protección de la libertad de

- **Why first (38 points):** amendment-level (lower); tier 1; close: 171-178; split GMx (1 against their group); meaning line ready; this year.
- **When / result:** 2026-07-14; Congreso; Sí 171, No 178
- **On:** Debates de totalidad de iniciativas legislativas.
- **Area:** free speech and civil liberties
- Meaning: **Sí** = to replace the bill reforming the Criminal Code to protect freedom of expression with the alternative text tabled by the People's Party; **No** = against replacing the bill with the People's Party's alternative text. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Proposición de Ley Orgánica de reforma de la Ley Orgánica 10/1995, de 23 de noviembre, del Código Penal para la protecci'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: PP alternative text keeps existing offences such as religious-feelings protection and only tightens glorification of terrorism; pulls both w)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso-15-192-56` in config/es_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc es --confirm congreso-15-192-56 --by 'Christopher Joyce'`

### 5. `congreso-15-171-1` Proposición de Ley del Grupo Parlamentario Junts per Catalunya, Orgánica sobre la regulación del uso de velos integrales y la delegación en 

- **Why first (33 points):** a vote on the whole text; tier 1; near-unanimous (7-327, lower); meaning line quotes the source; this year.
- **When / result:** 2026-04-14; Congreso; Sí 7, No 327, Abstain 13
- **On:** Toma en consideración de Proposiciones de Ley.
- **Area:** religious freedom
- **Lobbies:** Sí: GJxCAT 7. No: GP 137, GS 120, GVOX 32, GSUMAR 25, GMx 7, GEH Bildu 6. Abstain: GR 7, GV (EAJ-PNV) 5, GMx 1
- Meaning: **Sí** = to pass the text “Proposición de Ley del Grupo Parlamentario Junts per Catalunya, Orgánica sobre la…” as a whole; **No** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 15/122/000256: CitizenGO's position on 'Toma en consideración de Proposiciones de Ley.' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 15/122/000256: CitizenGO's position on 'Toma en consider))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso-15-171-1` in config/es_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc es --confirm congreso-15-171-1 --by 'Christopher Joyce'`

### 6. `congreso-15-85-8` Proposición de Ley Orgánica de protección de las libertades y seguridad ciudadana. Enmiendas a la totalidad de texto alternativo. Enmienda a

- **Why first (33 points):** amendment-level (lower); tier 1; close: 169-176; split GMx (1 against their group); meaning line ready.
- **When / result:** 2024-12-12; Congreso; Sí 169, No 176
- **On:** Debates de totalidad de iniciativas legislativas.
- **Area:** free speech and civil liberties
- Meaning: **Sí** = voted to replace the organic bill on protecting freedoms and citizen security with the alternative text put forward by the People's Party; **No** = voted against replacing the bill with the People's Party alternative text. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Proposición de Ley Orgánica de protección de las libertades y seguridad ciudadana. Enmiendas a la totalidad de texto alt'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: PP alternative text keeps the 2015 citizen-security law instead of the reform; effect on assembly and protest freedoms pulls both ways and I)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso-15-85-8` in config/es_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc es --confirm congreso-15-85-8 --by 'Christopher Joyce'`

### 7. `congreso-15-191-3` Proposición de Ley Orgánica por la que se modifica la Ley Orgánica 10/1995, de 23 de noviembre, del Código Penal, para penalizar las terapia

- **Why first (26 points):** amendment-level (lower); tier 1; contested: 138-204; split GMx (1 against their group); meaning line ready; this year.
- **When / result:** 2026-06-25; Congreso; Sí 138, No 204, Abstain 7
- **On:** Dictámenes de Comisiones sobre iniciativas legislativas.
- **Area:** conversion practices, sex-based rights
- Meaning: **Sí** = to adopt the People's Party amendment 26 to the bill making conversion therapies a criminal offence; **No** = to reject People's Party amendment 26, leaving the bill making conversion therapies a criminal offence as drafted. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): PP amendment 26 only rewords a paragraph of the preamble, which the PP itself calls a technical improvement; no clea)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc es --confirm congreso-15-191-3 --by 'Christopher Joyce'`

### 8. `congreso-15-200-2` Proposición no de Ley del Grupo Parlamentario Mixto (Sra. Belarra Urteaga y Sra. Santana Perera), relativa a la aprobación de la Ley de Fami

- **Why first (24 points):** amendment-level (lower); tier 1; split GMx (2 against their group); meaning line ready; recent.
- **When / result:** 2026-09-23; Congreso; Sí 19, No 177, Abstain 147
- **On:** Proposiciones no de Ley.
- **Area:** marriage and family
- Meaning: **Sí** = to adopt the Mixed Group motion calling for the Families Law to be approved, in the terms amended by the group itself; **No** = against adopting that motion. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Proposición no de Ley del Grupo Parlamentario Mixto (Sra. Belarra Urteaga y Sra. Santana Perera), relativa a la aprobaci'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Vote on the Ley de Familias motion as amended: backs recognising family diversity (against us) but adds carer payments (arguably pro-family))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso-15-200-2` in config/es_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc es --confirm congreso-15-200-2 --by 'Christopher Joyce'`

### 9. `congreso-15-56-42` Proyecto de Ley básica de bomberos forestales. Enmiendas presentadas por el Grupo Parlamentario Popular en el Congreso Enmiendas 76, 80, 81,

- **Why first (21 points):** amendment-level (lower); tier 1; close: 171-175; split GMx (1 against their group); meaning line quotes the source.
- **When / result:** 2024-07-23; Congreso; Sí 171, No 175, Abstain 1
- **On:** Dictámenes de Comisiones sobre iniciativas legislativas.
- **Area:** sex-based rights
- **Lobbies:** Sí: GP 137, GVOX 33, GMx 1. No: GS 119, GSUMAR 25, GR 7, GJxCAT 7, GEH Bildu 6, GMx 6, GV (EAJ-PNV) 5. Abstain: GMx 1
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Proyecto de Ley básica de bomberos forestales. Enmiendas presentadas…”) on the text “Proyecto de Ley básica de bomberos forestales. Enmiendas presentadas por el Grupo…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Proyecto de Ley básica de bomberos forestales. Enmiendas presentadas por el Grupo Parlamentario Popular en el Congreso E'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Proyecto de Ley básica de bomberos forestales. Enmiendas presentadas por el Grupo Parlamentario Popu))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso-15-56-42` in config/es_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc es --confirm congreso-15-56-42 --by 'Christopher Joyce'`

### 10. `congreso-15-192-55` Proposición de Ley Orgánica de reforma de la Ley Orgánica 10/1995, de 23 de noviembre, del Código Penal para la protección de la libertad de

- **Why first (15 points):** amendment-level (lower); tier 1; meaning line ready; this year.
- **When / result:** 2026-07-14; Congreso; Sí 33, No 179, Abstain 138
- **On:** Debates de totalidad de iniciativas legislativas.
- **Area:** free speech and civil liberties
- Meaning: **Sí** = to replace the bill reforming the Criminal Code to protect freedom of expression with the alternative text tabled by Vox; **No** = against replacing the bill with Vox's alternative text. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Proposición de Ley Orgánica de reforma de la Ley Orgánica 10/1995, de 23 de noviembre, del Código Penal para la protecci'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Vox alternative text adds an anti-Christian aggravation to religious offences but also adds nationality loss and offences on insulting Spain)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso-15-192-55` in config/es_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc es --confirm congreso-15-192-55 --by 'Christopher Joyce'`

### 11. `congreso-15-185-3` Proposición de Ley de modificación del Real Decreto Legislativo 8/2015, de 30 de octubre, por el que se aprueba el texto refundido de la Ley

- **Why first (15 points):** amendment-level (lower); tier 1; split GSUMAR, GV (EAJ-PNV) (2 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-06-11; Congreso; Sí 54, No 260, Abstain 33
- **On:** Dictámenes de Comisiones sobre iniciativas legislativas.
- **Area:** sex-based rights, migration
- **Lobbies:** Sí: GSUMAR 22, GMx 8, GJxCAT 7, GR 7, GEH Bildu 6, GV (EAJ-PNV) 4. No: GP 137, GS 121, GV (EAJ-PNV) 1, GSUMAR 1. Abstain: GVOX 33
- Meaning: **Sí** = to adopt amendment 1 to the text “Proposición de Ley de modificación del Real Decreto Legislativo 8/2015, de 30 de octubre…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Proposición de Ley de modificación del Real Decreto Legislativo 8/2015, de 30 de octubre, por el que se aprueba el texto'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Proposición de Ley de modificación del Real Decreto Legislativo 8/2015, de 30 de octubre, por el que))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso-15-185-3` in config/es_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc es --confirm congreso-15-185-3 --by 'Christopher Joyce'`

### 12. `congreso-15-85-9` Proposición de Ley Orgánica de protección de las libertades y seguridad ciudadana. Enmiendas a la totalidad de texto alternativo. Enmienda a

- **Why first (10 points):** amendment-level (lower); tier 1; meaning line ready.
- **When / result:** 2024-12-12; Congreso; Sí 33, No 176, Abstain 137
- **On:** Debates de totalidad de iniciativas legislativas.
- **Area:** free speech and civil liberties
- Meaning: **Sí** = voted to replace the organic bill on protecting freedoms and citizen security with the alternative text put forward by VOX; **No** = voted against replacing the bill with the VOX alternative text. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Proposición de Ley Orgánica de protección de las libertades y seguridad ciudadana. Enmiendas a la totalidad de texto alt'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Vox alternative text keeps the 2015 citizen-security law instead of the reform; effect on assembly and protest freedoms pulls both ways and )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso-15-85-9` in config/es_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc es --confirm congreso-15-85-9 --by 'Christopher Joyce'`

### 13. `congreso-15-106-3` Proposición de Ley Orgánica por la que se modifica la Ley Orgánica 1/2002, de 22 de marzo, reguladora del derecho de asociación. Enmiendas p

- **Why first (7 points):** amendment-level (lower); tier 1; split GMx (3 against their group); meaning line quotes the source.
- **When / result:** 2025-04-10; Congreso; Sí 52, No 298
- **On:** Dictámenes de Comisiones sobre iniciativas legislativas.
- **Area:** free speech and civil liberties
- **Lobbies:** Sí: GSUMAR 27, GJxCAT 7, GR 7, GEH Bildu 6, GMx 5. No: GP 137, GS 120, GVOX 33, GV (EAJ-PNV) 5, GMx 3
- Meaning: **Sí** = to adopt amendment 3 to the text “Proposición de Ley Orgánica por la que se modifica la Ley Orgánica 1/2002, de 22 de…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Proposición de Ley Orgánica por la que se modifica la Ley Orgánica 1/2002, de 22 de marzo, reguladora del derecho de aso'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Proposición de Ley Orgánica por la que se modifica la Ley Orgánica 1/2002, de 22 de marzo, regulador))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `congreso-15-106-3` in config/es_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc es --confirm congreso-15-106-3 --by 'Christopher Joyce'`

### 14. `congreso-15-46-10` Proposición no de Ley del Grupo Parlamentario Popular en el Congreso, para la protección de los menores en el entorno digital. Votación sepa

- **Why first (5 points):** amendment-level (lower); tier 1; meaning line ready.
- **When / result:** 2024-06-13; Congreso; Sí 158, No 32, Abstain 157
- **On:** Proposiciones no de Ley.
- **Area:** parental rights and education
- Meaning: **Sí** = to adopt point 10 of the People's Party non-binding motion on protecting minors in the digital environment; **No** = to reject point 10 of the People's Party non-binding motion on protecting minors in the digital environment. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): PP motion on minors in the digital environment, point 10: International cooperation; institutional or technical, no )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc es --confirm congreso-15-46-10 --by 'Christopher Joyce'`

### 15. `congreso-15-46-11` Proposición no de Ley del Grupo Parlamentario Popular en el Congreso, para la protección de los menores en el entorno digital. Votación sepa

- **Why first (5 points):** amendment-level (lower); tier 1; values proposed: one tick to sign; near-unanimous (183-0, lower); meaning line ready.
- **When / result:** 2024-06-13; Congreso; Sí 183, No 0, Abstain 164
- **On:** Proposiciones no de Ley.
- **Area:** parental rights and education
- Meaning: **Sí** = to adopt point 11 of the People's Party non-binding motion on protecting minors in the digital environment; **No** = to reject point 11 of the People's Party non-binding motion on protecting minors in the digital environment. _(read by the free session judge)_
- **Proposed:** Sí +2, No -2
  - Voted Sí on amendment congreso-15-46-11 (PP motion on minors in the digital environment, point 11: A new audiovisual code of conduc): for adopting it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Sí 183, No 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc es --confirm congreso-15-46-11 --by 'Christopher Joyce'`

### 16. `congreso-15-46-13` Proposición no de Ley del Grupo Parlamentario Popular en el Congreso, para la protección de los menores en el entorno digital. Votación sepa

- **Why first (5 points):** amendment-level (lower); tier 1; meaning line ready.
- **When / result:** 2024-06-13; Congreso; Sí 176, No 13, Abstain 157
- **On:** Proposiciones no de Ley.
- **Area:** parental rights and education
- Meaning: **Sí** = to adopt point 13 of the People's Party non-binding motion on protecting minors in the digital environment; **No** = to reject point 13 of the People's Party non-binding motion on protecting minors in the digital environment. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): PP motion on minors in the digital environment, point 13: Self-regulation bodies and out-of-court dispute resolution)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc es --confirm congreso-15-46-13 --by 'Christopher Joyce'`

### 17. `congreso-15-46-2` Proposición no de Ley del Grupo Parlamentario Popular en el Congreso, para la protección de los menores en el entorno digital. Votación sepa

- **Why first (5 points):** amendment-level (lower); tier 1; meaning line ready.
- **When / result:** 2024-06-13; Congreso; Sí 174, No 20, Abstain 151
- **On:** Proposiciones no de Ley.
- **Area:** parental rights and education
- Meaning: **Sí** = to adopt point 2 of the People's Party non-binding motion on protecting minors in the digital environment; **No** = to reject point 2 of the People's Party non-binding motion on protecting minors in the digital environment. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): PP motion on minors in the digital environment, point 2: Reform of the competition authority statute; institutional )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc es --confirm congreso-15-46-2 --by 'Christopher Joyce'`

### 18. `congreso-15-46-3` Proposición no de Ley del Grupo Parlamentario Popular en el Congreso, para la protección de los menores en el entorno digital. Votación sepa

- **Why first (5 points):** amendment-level (lower); tier 1; meaning line ready.
- **When / result:** 2024-06-13; Congreso; Sí 175, No 13, Abstain 159
- **On:** Proposiciones no de Ley.
- **Area:** parental rights and education
- Meaning: **Sí** = to adopt point 3 of the People's Party non-binding motion on protecting minors in the digital environment; **No** = to reject point 3 of the People's Party non-binding motion on protecting minors in the digital environment. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): PP motion on minors in the digital environment, point 3: More resources for the regulator; institutional or technica)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc es --confirm congreso-15-46-3 --by 'Christopher Joyce'`

### 19. `congreso-15-46-4` Proposición no de Ley del Grupo Parlamentario Popular en el Congreso, para la protección de los menores en el entorno digital. Votación sepa

- **Why first (5 points):** amendment-level (lower); tier 1; values proposed: one tick to sign; near-unanimous (183-0, lower); meaning line ready.
- **When / result:** 2024-06-13; Congreso; Sí 183, No 0, Abstain 164
- **On:** Proposiciones no de Ley.
- **Area:** parental rights and education
- Meaning: **Sí** = to adopt point 4 of the People's Party non-binding motion on protecting minors in the digital environment; **No** = to reject point 4 of the People's Party non-binding motion on protecting minors in the digital environment. _(read by the free session judge)_
- **Proposed:** Sí +2, No -2
  - Voted Sí on amendment congreso-15-46-4 (PP motion on minors in the digital environment, point 4: Effective age-verification proced): for adopting it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Sí 183, No 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc es --confirm congreso-15-46-4 --by 'Christopher Joyce'`

### 20. `congreso-15-46-5` Proposición no de Ley del Grupo Parlamentario Popular en el Congreso, para la protección de los menores en el entorno digital. Votación sepa

- **Why first (5 points):** amendment-level (lower); tier 1; values proposed: one tick to sign; near-unanimous (187-0, lower); meaning line ready.
- **When / result:** 2024-06-13; Congreso; Sí 187, No 0, Abstain 157
- **On:** Proposiciones no de Ley.
- **Area:** parental rights and education
- Meaning: **Sí** = to adopt point 5 of the People's Party non-binding motion on protecting minors in the digital environment; **No** = to reject point 5 of the People's Party non-binding motion on protecting minors in the digital environment. _(read by the free session judge)_
- **Proposed:** Sí +2, No -2
  - Voted Sí on amendment congreso-15-46-5 (PP motion on minors in the digital environment, point 5: Accessible user reporting and mod): for adopting it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Sí 187, No 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc es --confirm congreso-15-46-5 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **conversion practices** (1 waiting): #7 `congreso-15-191-3` 2026-06-25, 26 pts
- **sex-based rights** (3 waiting): #7 `congreso-15-191-3` 2026-06-25, 26 pts; #9 `congreso-15-56-42` 2024-07-23, 21 pts; #11 `congreso-15-185-3` 2026-06-11, 15 pts
- **parental rights and education** (13 waiting): #14 `congreso-15-46-10` 2024-06-13, 5 pts; #15 `congreso-15-46-11` 2024-06-13, 5 pts; #16 `congreso-15-46-13` 2024-06-13, 5 pts
- **free speech and civil liberties** (10 waiting): #1 `congreso-15-13-1` 2023-12-19, 83 pts; #4 `congreso-15-192-56` 2026-07-14, 38 pts; #6 `congreso-15-85-8` 2024-12-12, 33 pts
- **religious freedom** (1 waiting): #5 `congreso-15-171-1` 2026-04-14, 33 pts
- **marriage and family** (1 waiting): #8 `congreso-15-200-2` 2026-09-23, 24 pts
- **surrogacy and embryology** (1 waiting): #3 `congreso-15-173-2` 2026-04-21, 48 pts
- **migration** (1 waiting): #11 `congreso-15-185-3` 2026-06-11, 15 pts
- **prostitution and trafficking** (1 waiting): #2 `congreso-15-175-2` 2026-04-28, 48 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

