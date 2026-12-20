# Chile 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-20, by rules, no AI call. **This list confirms nothing.** It ranks the 117 readings waiting in `config/cl_stance.yaml` (1 proposed, 2 procedural, 114 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-cl-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc cl --confirm senado-16709-f5b00dd9443e --by 'Christopher Joyce'

## Top 20

### 1. `camara-91055` Boletín N° 18702-05 de la diputada Schneider Emilia Part 10 - Cap 06 - Prog 01 "Trimestralmente, dentro de los treinta días siguientes al té

- **Why first (65 points):** tier 1; close: 71-72; split IND, PDG, PREP (13 against their group); meaning line ready; recent.
- **When / result:** 2026-11-11; Cámara; Rechazado; Afirmativo 71, En contra 72
- **On:** Ley de Presupuestos para el Sector Público correspondiente al año 2027
- **Area:** marriage and family, migration
- **Lobbies:** Afirmativo: IND 15, FA 11, PDG 11, PS 9, DC 7, PC 7, PPD 4, PL 2, PAH 1, ? 1, PREP 1, FRVS 1, PR 1. En contra: PREP 26, UDI 12, IND 10, RN 9, PNL 8, PCCH 2, EVOP 2, PDG 2, DEM 1
- Meaning: **Afirmativo** = a Yes vote supported requiring the Human Rights Subsecretariat to report quarterly to Congress on fee-contracted staff paid from this budget item; **En contra** = a No vote rejected that proposed note, so no quarterly reports on fee-contracted staff under this item were added. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 18702-05 de la diputada Schneider Emilia Part 10 - Cap 06 - Prog 01 "Trimestralmente, dentro de los treinta d'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 18702-05 de la diputada Schneider Emilia Part 10 - Cap 06 - Prog 01 "Trimes))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-91055` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-91055 --by 'Christopher Joyce'`

### 2. `senado-v8421` Aprobación del inciso tercero, nuevo, del artículo 10, literal b) del número 20 del proyecto de ley, iniciado en Moción de los Honorables Se

- **Why first (63 points):** a vote on the whole text; the last such vote on its bill; tier 1; contested: 21-16; split Independiente, Partido Renovación Nacional (3 against their group); meaning line quotes the source.
- **When / result:** 2021-08-03; Senado; Afirmativo 21, En contra 16
- **On:** Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra la discriminación.
- **Area:** sex-based rights, migration
- **Lobbies:** Afirmativo: Partido Socialista de Chile 6, Partido Demócrata Cristiano 5, Partido Por la Democracia 5, Independiente 3, Partido Renovación Nacional 1, Revolución Democrática 1. En contra: Partido Unión Demócrata Independiente 7, ? 3, Partido Renovación Nacional 3, Independiente 2, Partido Evolución 
- Meaning: **Afirmativo** = to pass the text “Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra…” as a whole; **En contra** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 12748-17: CitizenGO's position on 'Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra la discriminación.' needs a human reading. Add a `bil
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 12748-17: CitizenGO's position on 'Proyecto de ley que m))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-v8421` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm senado-v8421 --by 'Christopher Joyce'`

### 3. `senado-16709-f5b00dd9443e` Proyecto de ley, iniciado en Moción de los Honorables Senadores señoras Núñez y Órdenes, y señores Castro González, Gahona y Macaya, en prim

- **Why first (60 points):** a vote on the whole text; the last such vote on its bill; tier 1; values proposed: one tick to sign; near-unanimous (17-0, lower); meaning line ready.
- **When / result:** 2025-01-29; Senado; Afirmativo 17, En contra 0
- **On:** Modifica la ley N° 20.418, que fija normas sobre información, orientación y prestaciones en materia de regulación de la fertilidad, para promover la información y educación sobre la infertilidad
- **Area:** parental rights and education, surrogacy and embryology
- **Lobbies:** Afirmativo: ? 6, U.D.I. 2, P.D.C. 2, Independiente 2, P.S. 1, R.N. 1, P.C 1, F.R.E.V.S. 1, Demócratas 1
- Meaning: **Afirmativo** = voted to pass at first stage the bill amending the fertility regulation law to promote information and education about infertility; **En contra** = voted against passing the bill to promote information and education about infertility. _(read by the free session judge)_
- **Proposed:** Afirmativo +2, En contra -2
  - Voted Afirmativo on 16709-11 (Amends the fertility regulation law to promote information and education on infertility): for passing it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Afirmativo 17, En contra 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc cl --confirm senado-16709-f5b00dd9443e --by 'Christopher Joyce'`

### 4. `senado-v8418` Aprobación del inciso cuarto, del artículo 4 del número 8 del proyecto de ley, iniciado en Moción de los Honorables Senadores señor Insulza,

- **Why first (53 points):** a vote on the whole text; tier 1; contested: 20-15; split Independiente, Partido Renovación Nacional (3 against their group); meaning line quotes the source.
- **When / result:** 2021-08-03; Senado; Afirmativo 20, En contra 15
- **On:** Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra la discriminación.
- **Area:** sex-based rights, migration
- **Lobbies:** Afirmativo: Partido Socialista de Chile 5, Partido Demócrata Cristiano 5, Independiente 4, Partido Por la Democracia 4, Partido Renovación Nacional 1, Revolución Democrática 1. En contra: Partido Unión Demócrata Independiente 7, ? 3, Independiente 2, Partido Renovación Nacional 2, Partido Evolución 
- Meaning: **Afirmativo** = to pass the text “Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra…” as a whole; **En contra** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 12748-17: CitizenGO's position on 'Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra la discriminación.' needs a human reading. Add a `bil
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 12748-17: CitizenGO's position on 'Proyecto de ley que m))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-v8418` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm senado-v8418 --by 'Christopher Joyce'`

### 5. `senado-v8419` Aprobación de frase que incorpora el ordinal ii) de la letra b) del número 22 del proyecto de ley, iniciado en Moción de los Honorables Sena

- **Why first (53 points):** a vote on the whole text; tier 1; contested: 20-15; split Independiente, Partido Renovación Nacional (3 against their group); meaning line quotes the source.
- **When / result:** 2021-08-03; Senado; Afirmativo 20, En contra 15
- **On:** Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra la discriminación.
- **Area:** sex-based rights, migration
- **Lobbies:** Afirmativo: Partido Socialista de Chile 6, Partido Demócrata Cristiano 5, Independiente 4, Partido Por la Democracia 3, Partido Renovación Nacional 1, Revolución Democrática 1. En contra: Partido Unión Demócrata Independiente 7, ? 3, Independiente 2, Partido Renovación Nacional 2, Partido Evolución 
- Meaning: **Afirmativo** = to pass the text “Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra…” as a whole; **En contra** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 12748-17: CitizenGO's position on 'Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra la discriminación.' needs a human reading. Add a `bil
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 12748-17: CitizenGO's position on 'Proyecto de ley que m))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-v8419` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm senado-v8419 --by 'Christopher Joyce'`

### 6. `camara-91203` Boletín N° 18702-05 del diputado Olivares Javier Part 16 - Cap 02 - Prog 01 “El Ministerio de Salud, por intermedio del Fondo Nacional de Sa

- **Why first (50 points):** tier 1; contested: 78-52; split IND, PDG (12 against their group); meaning line ready; recent.
- **When / result:** 2026-11-12; Cámara; Aprobado; Afirmativo 78, En contra 52, Abstain 1
- **On:** Ley de Presupuestos para el Sector Público correspondiente al año 2027
- **Area:** sex-based rights
- **Lobbies:** Afirmativo: PREP 26, IND 12, UDI 11, PDG 11, RN 9, PNL 6, DEM 1, PCCH 1, EVOP 1. En contra: IND 11, FA 10, PS 9, DC 7, PC 7, PPD 3, PAH 1, PL 1, ? 1, PDG 1, PR 1. Abstain: EVOP 1
- Meaning: **Afirmativo** = a Yes vote adopted a requirement for the Health Ministry, through the National Health Fund, to report quarterly in 2027 to budget and health committees on this programme's funds; **En contra** = a No vote rejected that quarterly reporting requirement, so the Health Ministry was not required to report on this programme's funds in 2027. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Olivares Javier Part 16 - Cap 02 - Prog 01 “El Ministerio de Salud, por intermedio del '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Olivares Javier Part 16 - Cap 02 - Prog 01 “El Minist))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-91203` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-91203 --by 'Christopher Joyce'`

### 7. `camara-91201` Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 02 - Prog 01 En la Partida 16, Capítulo 02, Programa 01, agrégase la siguien

- **Why first (46 points):** tier 1; split DC, IND, PDG (14 against their group); meaning line ready; recent.
- **When / result:** 2026-11-12; Cámara; Aprobado; Afirmativo 79, En contra 51, Abstain 2
- **On:** Ley de Presupuestos para el Sector Público correspondiente al año 2027
- **Area:** gender medicine and children
- **Lobbies:** Afirmativo: PREP 26, IND 12, PDG 11, UDI 10, RN 9, PNL 6, PCCH 2, DC 2, EVOP 1. En contra: IND 11, FA 10, PS 10, PC 7, DC 5, PPD 3, PAH 1, PL 1, ? 1, PDG 1, PR 1. Abstain: DEM 1, EVOP 1
- Meaning: **Afirmativo** = a Yes vote adopted a budget note requiring the National Health Fund to report before 31 January 2027 to congressional committees and the Comptroller General on this programme's resources; **En contra** = a No vote rejected the new note, so this reporting requirement on the programme's resources was not added to the budget. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 02 - Prog 01 En la Partida 16, Capítulo 02, Programa 01,'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 02 - Prog 01 En la Par))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-91201` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-91201 --by 'Christopher Joyce'`

### 8. `camara-91229` Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 10 - Prog 01 En la Partida 16, Capítulo 10 (Subsecretaría de Redes Asistenci

- **Why first (45 points):** tier 1; contested: 75-53; split IND (9 against their group); meaning line ready; recent.
- **When / result:** 2026-11-12; Cámara; Aprobado; Afirmativo 75, En contra 53, Abstain 3
- **On:** Ley de Presupuestos para el Sector Público correspondiente al año 2027
- **Area:** gender medicine and children
- **Lobbies:** Afirmativo: PREP 26, PDG 12, UDI 10, RN 9, IND 9, PNL 6, PCCH 2, EVOP 1. En contra: IND 12, FA 10, PS 10, DC 7, PC 7, PPD 3, PAH 1, PL 1, ? 1, PR 1. Abstain: DEM 1, EVOP 1, IND 1
- Meaning: **Afirmativo** = a Yes vote adopted the revised budget note requiring health services to report to the Health Ministry, by 31 January 2027, on psychological, hormonal and surgical gender-affirming interventions; **En contra** = a No vote rejected that revision, keeping the original wording of the health services' reporting note. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 10 - Prog 01 En la Partida 16, Capítulo 10 (Subsecretarí'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 10 - Prog 01 En la Par))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-91229` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-91229 --by 'Christopher Joyce'`

### 9. `camara-90141` Boletín N° 18584-25 Indicación renovada de la diputada Schneider y los diputados Salinas, Pinilla y Araya, Jaime, para agregar un inciso fin

- **Why first (45 points):** amendment-level (lower); tier 1; close-ish: 63-70; split IND, PDG (11 against their group); meaning line ready; recent.
- **When / result:** 2026-09-23; Cámara; Rechazado; Afirmativo 63, En contra 70, Abstain 1
- **On:** Modifica el Código Penal para ampliar el ámbito de aplicación del delito de interrupción u obstaculización de la libre circulación y del funcionamiento de los servicios de transporte
- **Area:** free speech and civil liberties
- **Lobbies:** Afirmativo: IND 13, FA 11, PDG 11, PS 8, DC 6, PC 6, PPD 3, PL 2, PAH 1, ? 1, PR 1. En contra: PREP 24, UDI 12, RN 10, IND 9, PNL 8, PCCH 2, EVOP 2, PDG 2, DEM 1. Abstain: IND 1
- Meaning: **Afirmativo** = voting Yes backed an amendment excluding temporary disruptions from peaceful protests, assemblies and strikes from the offence of obstructing transport; **En contra** = voting No opposed that amendment, leaving the offence of obstructing transport services unchanged. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Boletín N° 18584-25 Indicación renovada de la diputada Schneider y los diputados Salinas, Pinilla y Araya, Jaime, para a'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Question text is truncated; it adds an exemption to the transport-obstruction offence, but the full wording could not be found.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-90141` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-90141 --by 'Christopher Joyce'`

### 10. `camara-86576` Boletín N° 17870-05 Modificación introducida por el Senado que rechaza la asignación 112 “Programa de Apoyo a la Identidad de Género” del ít

- **Why first (45 points):** tier 1; close: 61-57; split IND (4 against their group); meaning line ready.
- **When / result:** 2025-11-25; Cámara; Aprobado; Afirmativo 61, En contra 57, Abstain 3
- **On:** Ley de Presupuestos del Sector Público correspondiente al año 2026
- **Area:** sex-based rights
- **Lobbies:** Afirmativo: ? 32, PREP 8, RN 6, UDI 5, IND 4, PSC 3, PNL 2, DEM 1. En contra: ? 28, IND 8, FA 7, PC 5, PS 4, LIBERAL 2, PPD 1, DC 1, PAH 1. Abstain: ? 1, IND 1, EVOP 1
- Meaning: **Afirmativo** = voting yes approved the Senate's change to the 2026 budget bill that strikes out funding for the Gender Identity Support Programme; **En contra** = voting no meant rejecting the Senate's change, so the Gender Identity Support Programme keeps its funding line in the 2026 budget bill. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 17870-05 Modificación introducida por el Senado que rechaza la asignación 112 “Programa de Apoyo a la Identid'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 17870-05 Modificación introducida por el Senado que rechaza la asignación 1))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-86576` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-86576 --by 'Christopher Joyce'`

### 11. `camara-86384` Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - Item 03 Semestralmente, se deberá informar a la Comisi

- **Why first (45 points):** tier 1; close: 50-47; split IND (4 against their group); meaning line ready.
- **When / result:** 2025-11-18; Cámara; Rechazado; Afirmativo 50, En contra 47, Abstain 5
- **On:** Ley de Presupuestos del Sector Público correspondiente al año 2026
- **Area:** gender medicine and children, sex-based rights, parental rights and education
- **Lobbies:** Afirmativo: ? 26, PREP 7, IND 5, RN 5, UDI 3, PSC 2, PNL 1, EVOP 1. En contra: ? 20, FA 9, PC 5, PS 5, IND 4, LIBERAL 1, DEM 1, DC 1, PAH 1. Abstain: ? 4, LIBERAL 1
- Meaning: **Afirmativo** = voting yes supported semi-annual reports to the Joint Budget Committee on the Gender Identity Support Programme's activities, referrals and parental authorisation for minors; **En contra** = voting no opposed that semi-annual reporting requirement on the Gender Identity Support Programme, including parental authorisation for minors. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - Item 03 Semestralmente, se deberá '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-86384` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-86384 --by 'Christopher Joyce'`

### 12. `senado-v8417` Rechazo del artículo 3 ter, contenido en el número 6 del artículo primero del proyecto de ley, iniciado en Moción de los Honorables Senadore

- **Why first (45 points):** a vote on the whole text; tier 1; split Independiente, Partido Renovación Nacional (3 against their group); meaning line quotes the source.
- **When / result:** 2021-08-03; Senado; Afirmativo 22, En contra 14, Abstain 1
- **On:** Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra la discriminación.
- **Area:** sex-based rights, migration
- **Lobbies:** Afirmativo: Partido Socialista de Chile 6, Partido Demócrata Cristiano 5, Partido Por la Democracia 5, Independiente 4, Partido Renovación Nacional 1, Revolución Democrática 1. En contra: Partido Unión Demócrata Independiente 7, ? 3, Independiente 2, Partido Evolución Política 1, Partido Renovación 
- Meaning: **Afirmativo** = to pass the text “Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra…” as a whole; **En contra** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 12748-17: CitizenGO's position on 'Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra la discriminación.' needs a human reading. Add a `bil
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 12748-17: CitizenGO's position on 'Proyecto de ley que m))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-v8417` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm senado-v8417 --by 'Christopher Joyce'`

### 13. `camara-22050` Boletín N° 7736-11 Inciso tercero del artículo 16 A, contenido en el numeral 4) del artículo primero, en los términos sugeridos por la Comis

- **Why first (45 points):** watched bill 7736-11; close: 70-69; meaning line ready.
- **When / result:** 2021-04-20; Cámara; Rechazado; Afirmativo 70, En contra 69, Abstain 2
- **On:** Derecho a optar voluntariamente para recibir asistencia médica con el objeto de acelerar la muerte en caso de enfermedad terminal e incurable.
- **Area:** assisted dying
- **Lobbies:** Afirmativo: ? 55, PS 4, PC 2, PCS 2, LIBERAL 1, RD 1, PH 1, PPD 1, IND 1, FRVS 1, PR 1. En contra: ? 55, RN 9, UDI 4, DC 1. Abstain: ? 2
- Meaning: **Afirmativo** = voting yes approved the third paragraph of article 16 A of the assisted dying bill, as the Health Committee suggested; **En contra** = voting no rejected the third paragraph of article 16 A of the assisted dying bill, as the Health Committee suggested. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 7736-11 Inciso tercero del artículo 16 A, contenido en el numeral 4) del artículo primero, en los términos su'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 7736-11 Inciso tercero del artículo 16 A, contenido en el numeral 4) del ar))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-22050` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-22050 --by 'Christopher Joyce'`

### 14. `camara-22079` Boletín N° 7736-11 Artículo 16 M, nuevo, contenido en el numeral 5) del artículo primero, en los términos sugeridos por la Comisión de Salud

- **Why first (45 points):** watched bill 7736-11; close: 71-67; meaning line ready.
- **When / result:** 2021-04-20; Cámara; Aprobado; Afirmativo 71, En contra 67, Abstain 2
- **On:** Derecho a optar voluntariamente para recibir asistencia médica con el objeto de acelerar la muerte en caso de enfermedad terminal e incurable.
- **Area:** assisted dying
- **Lobbies:** Afirmativo: ? 57, PS 4, PC 2, PCS 2, LIBERAL 1, RD 1, PH 1, PPD 1, IND 1, PR 1. En contra: ? 52, RN 9, UDI 4, DC 1, FRVS 1. Abstain: ? 2
- Meaning: **Afirmativo** = voting yes approved adding the new article 16 M to the assisted dying bill, as the Health Committee proposed in its second report; **En contra** = voting no rejected adding the new article 16 M to the assisted dying bill, as the Health Committee proposed in its second report. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 7736-11 Artículo 16 M, nuevo, contenido en el numeral 5) del artículo primero, en los términos sugeridos por '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 7736-11 Artículo 16 M, nuevo, contenido en el numeral 5) del artículo prime))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-22079` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-22079 --by 'Christopher Joyce'`

### 15. `senado-v7885` Aprobación en general del proyecto de ley, en primer trámite constitucional, que regula el derecho de filiación de los hijos e hijas de pare

- **Why first (45 points):** a vote on the whole text; tier 1; split Independiente, Partido Renovación Nacional (2 against their group); meaning line quotes the source.
- **When / result:** 2020-07-01; Senado; Afirmativo 27, En contra 13, Abstain 1
- **Area:** marriage and family
- **Lobbies:** Afirmativo: Partido Socialista de Chile 7, Independiente 5, Partido Demócrata Cristiano 5, Partido Por la Democracia 5, ? 2, Partido Evolución Política 1, Revolución Democrática 1, Partido Renovación Nacional 1. En contra: Partido Unión Demócrata Independiente 9, Partido Renovación Nacional 2, ? 1, 
- Meaning: **Afirmativo** = to approve the text “Aprobación en general del proyecto de ley, en primer trámite constitucional, que regula…” in general (its broad terms, before the articles); **En contra** = against approving it in general. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 10626-07: CitizenGO's position on 'Aprobación en general del proyecto de ley, en primer trámite constitucional, que regula el derecho de filiación de los hijos e hijas de pare'
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 10626-07: CitizenGO's position on 'Aprobación en general))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-v7885` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm senado-v7885 --by 'Christopher Joyce'`

### 16. `senado-v4658` Votación en general del proyecto de ley, en primer trámite constitucional, que despenaliza la interrupción del embarazo por razones médicas.

- **Why first (45 points):** a vote on the whole text; tier 1; split Independiente, Partido Demócrata Cristiano (3 against their group); meaning line quotes the source.
- **When / result:** 2012-04-04; Senado; Afirmativo 12, En contra 19
- **Area:** abortion
- **Lobbies:** Afirmativo: ? 5, Partido Por la Democracia 3, Partido Demócrata Cristiano 2, Partido Socialista de Chile 1, Independiente 1. En contra: Partido Unión Demócrata Independiente 6, ? 5, Partido Renovación Nacional 4, Partido Demócrata Cristiano 3, Independiente 1
- Meaning: **Afirmativo** = to approve the text “Votación en general del proyecto de ley, en primer trámite constitucional, que…” in general (its broad terms, before the articles); **En contra** = against approving it in general. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'Votación en general del proyecto de ley, en primer trámite constitucional, que despenaliza la interrupción del embarazo por razones médicas.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'Votación en general ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-v4658` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm senado-v4658 --by 'Christopher Joyce'`

### 17. `camara-36089` Boletín N° 12507-11 Modificaciones incorporadas por el Senado en el proyecto de ley, iniciado en mensaje, sobre “Reconocimiento y protección

- **Why first (43 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (113-2, lower); split RN (1 against their group); meaning line ready.
- **When / result:** 2021-09-09; Cámara; Aprobado; Afirmativo 113, En contra 2, Abstain 1
- **On:** Reconocimiento y protección de los derechos de las personas con enfermedades terminales, y el buen morir
- **Area:** assisted dying
- **Lobbies:** Afirmativo: ? 90, RN 6, PS 3, UDI 2, IND 2, PCS 2, LIBERAL 1, RD 1, PH 1, PPD 1, DC 1, PC 1, FRVS 1, PR 1. En contra: RN 1, ? 1. Abstain: ? 1
- Meaning: **Afirmativo** = voting Yes approved the Senate's amendments to the bill on rights for people with terminal illnesses and a good death; **En contra** = voting No rejected the Senate's amendments to the bill on rights for people with terminal illnesses and a good death. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 12507-11: CitizenGO's position on 'Reconocimiento y protección de los derechos de las personas con enfermedades terminales, y el buen morir' needs a human reading. Add a `bill_
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 12507-11: CitizenGO's position on 'Reconocimiento y prot))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-36089` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-36089 --by 'Christopher Joyce'`

### 18. `senado-v8420` Rechazo del inciso quinto que incorpora la letra c) del número 22 del proyecto de ley, iniciado en Moción de los Honorables Senadores señor 

- **Why first (42 points):** a vote on the whole text; tier 1; split Independiente (2 against their group); meaning line quotes the source.
- **When / result:** 2021-08-03; Senado; Afirmativo 21, En contra 13, Abstain 2
- **On:** Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra la discriminación.
- **Area:** sex-based rights, migration
- **Lobbies:** Afirmativo: Partido Socialista de Chile 7, Partido Demócrata Cristiano 5, Independiente 4, Partido Por la Democracia 3, Partido Renovación Nacional 1, Revolución Democrática 1. En contra: Partido Unión Demócrata Independiente 7, ? 3, Independiente 2, Partido Evolución Política 1. Abstain: Partido Re
- Meaning: **Afirmativo** = to pass the text “Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra…” as a whole; **En contra** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 12748-17: CitizenGO's position on 'Proyecto de ley que modifica y fortalece la ley N° 20.609, que establece medidas contra la discriminación.' needs a human reading. Add a `bil
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 12748-17: CitizenGO's position on 'Proyecto de ley que m))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-v8420` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm senado-v8420 --by 'Christopher Joyce'`

### 19. `camara-22067` Boletín N° 7736-11 Se ha renovado una indicación de los diputados señores Calisto y Sabag, para sustituir el nuevo artículo 16 H (que pasó a

- **Why first (42 points):** amendment-level (lower); watched bill 7736-11; close: 68-70; split PCS, RN (2 against their group); meaning line ready.
- **When / result:** 2021-04-20; Cámara; Rechazado; Afirmativo 68, En contra 70, Abstain 4
- **On:** Derecho a optar voluntariamente para recibir asistencia médica con el objeto de acelerar la muerte en caso de enfermedad terminal e incurable.
- **Area:** abortion, assisted dying, religious freedom
- **Lobbies:** Afirmativo: ? 53, RN 8, UDI 4, DC 1, PCS 1, FRVS 1. En contra: ? 56, PS 4, PC 2, LIBERAL 1, RD 1, PH 1, PPD 1, IND 1, PCS 1, RN 1, PR 1. Abstain: ? 4
- Meaning: **Afirmativo** = a Yes backed a replacement article 16 G letting a doctor decline to perform euthanasia after declaring conscientious objection to the director; **En contra** = a No refused that replacement conscience-clause wording for article 16 G, leaving the text as it stood. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Boletín N° 7736-11 Se ha renovado una indicación de los diputados señores Calisto y Sabag, para sustituir el nuevo artíc'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Boletín N° 7736-11 Se ha renovado una indicación de los diputados señores Calisto y Sabag, para sust))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-22067` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-22067 --by 'Christopher Joyce'`

### 20. `camara-22068` Boletín N° 7736-11 Inciso segundo del artículo 16 G, contenido en el numeral 4) del artículo primero del proyecto, según el texto sugerido p

- **Why first (42 points):** watched bill 7736-11; close-ish: 75-66; split PS (1 against their group); meaning line ready.
- **When / result:** 2021-04-20; Cámara; Aprobado; Afirmativo 75, En contra 66, Abstain 1
- **On:** Derecho a optar voluntariamente para recibir asistencia médica con el objeto de acelerar la muerte en caso de enfermedad terminal e incurable.
- **Area:** assisted dying
- **Lobbies:** Afirmativo: ? 62, PS 3, PC 2, PCS 2, LIBERAL 1, RD 1, PH 1, PPD 1, IND 1, PR 1. En contra: ? 50, RN 9, UDI 4, DC 1, PS 1, FRVS 1. Abstain: ? 1
- Meaning: **Afirmativo** = voting yes approved the second paragraph of article 16 G of the assisted dying bill, in the text the Health Committee suggested in its second report; **En contra** = voting no rejected the second paragraph of article 16 G of the assisted dying bill, in the text the Health Committee suggested in its second report. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 7736-11 Inciso segundo del artículo 16 G, contenido en el numeral 4) del artículo primero del proyecto, según'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 7736-11 Inciso segundo del artículo 16 G, contenido en el numeral 4) del ar))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-22068` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-22068 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (9 waiting): #16 `senado-v4658` 2012-04-04, 45 pts; #19 `camara-22067` 2021-04-20, 42 pts; #36 `camara-33566` 2024-03-19, 33 pts
- **assisted dying** (50 waiting): #13 `camara-22050` 2021-04-20, 45 pts; #14 `camara-22079` 2021-04-20, 45 pts; #17 `camara-36089` 2021-09-09, 43 pts
- **gender medicine and children** (6 waiting): #7 `camara-91201` 2026-11-12, 46 pts; #8 `camara-91229` 2026-11-12, 45 pts; #11 `camara-86384` 2025-11-18, 45 pts
- **sex-based rights** (18 waiting): #2 `senado-v8421` 2021-08-03, 63 pts; #4 `senado-v8418` 2021-08-03, 53 pts; #5 `senado-v8419` 2021-08-03, 53 pts
- **parental rights and education** (6 waiting): #3 `senado-16709-f5b00dd9443e` 2025-01-29, 60 pts; #11 `camara-86384` 2025-11-18, 45 pts; #50 `senado-v4418` 2011-10-04, 33 pts
- **free speech and civil liberties** (12 waiting): #9 `camara-90141` 2026-09-23, 45 pts; #57 `camara-38811` 2024-05-07, 29 pts; #61 `camara-25809` 2019-01-16, 28 pts
- **religious freedom** (7 waiting): #19 `camara-22067` 2021-04-20, 42 pts; #69 `senado-v4599` 2012-01-11, 23 pts; #72 `camara-52745` 2025-03-04, 20 pts
- **marriage and family** (13 waiting): #1 `camara-91055` 2026-11-11, 65 pts; #15 `senado-v7885` 2020-07-01, 45 pts; #53 `camara-89307` 2026-07-07, 31 pts
- **surrogacy and embryology** (3 waiting): #3 `senado-16709-f5b00dd9443e` 2025-01-29, 60 pts; #107 `camara-24919` 2024-01-17, -4 pts; #109 `senado-v9068` 2023-03-22, -10 pts
- **migration** (13 waiting): #1 `camara-91055` 2026-11-11, 65 pts; #2 `senado-v8421` 2021-08-03, 63 pts; #4 `senado-v8418` 2021-08-03, 53 pts
- **prostitution and trafficking** (6 waiting): #71 `camara-25821` 2019-01-16, 22 pts; #95 `camara-36038` 2019-04-23, 12 pts; #105 `camara-28746` 2022-10-24, 0 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

