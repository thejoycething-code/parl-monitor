# Chile 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-11-22, by rules, no AI call. **This list confirms nothing.** It ranks the 26 readings waiting in `config/cl_stance.yaml` (1 proposed, 2 procedural, 23 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-cl-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc cl --confirm senado-16709-f5b00dd9443e camara-89307 --by 'Christopher Joyce'

## Top 20

### 1. `senado-16709-f5b00dd9443e` Proyecto de ley, iniciado en Moción de los Honorables Senadores señoras Núñez y Órdenes, y señores Castro González, Gahona y Macaya, en prim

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

### 2. `camara-91055` Boletín N° 18702-05 de la diputada Schneider Emilia Part 10 - Cap 06 - Prog 01 "Trimestralmente, dentro de los treinta días siguientes al té

- **Why first (55 points):** tier 1; close: 71-72; split IND, PDG, PREP (13 against their group); recent.
- **When / result:** 2026-11-11; Cámara; Rechazado; Afirmativo 71, En contra 72
- **On:** Ley de Presupuestos para el Sector Público correspondiente al año 2027
- **Area:** marriage and family, migration
- **Lobbies:** Afirmativo: IND 15, FA 11, PDG 11, PS 9, DC 7, PC 7, PPD 4, PL 2, PAH 1, ? 1, PREP 1, FRVS 1, PR 1. En contra: PREP 26, UDI 12, IND 10, RN 9, PNL 8, PCCH 2, EVOP 2, PDG 2, DEM 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 18702-05 de la diputada Schneider Emilia Part 10 - Cap 06 - Prog 01 "Trimestralmente, dentro de los treinta d'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 18702-05 de la diputada Schneider Emilia Part 10 - Cap 06 - Prog 01 "Trimes))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-91055` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-91055 --by 'Christopher Joyce'`

### 3. `camara-91203` Boletín N° 18702-05 del diputado Olivares Javier Part 16 - Cap 02 - Prog 01 “El Ministerio de Salud, por intermedio del Fondo Nacional de Sa

- **Why first (40 points):** tier 1; contested: 78-52; split IND, PDG (12 against their group); recent.
- **When / result:** 2026-11-12; Cámara; Aprobado; Afirmativo 78, En contra 52, Abstain 1
- **On:** Ley de Presupuestos para el Sector Público correspondiente al año 2027
- **Area:** sex-based rights
- **Lobbies:** Afirmativo: PREP 26, IND 12, UDI 11, PDG 11, RN 9, PNL 6, DEM 1, PCCH 1, EVOP 1. En contra: IND 11, FA 10, PS 9, DC 7, PC 7, PPD 3, PAH 1, PL 1, ? 1, PDG 1, PR 1. Abstain: EVOP 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Olivares Javier Part 16 - Cap 02 - Prog 01 “El Ministerio de Salud, por intermedio del '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Olivares Javier Part 16 - Cap 02 - Prog 01 “El Minist))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-91203` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-91203 --by 'Christopher Joyce'`

### 4. `camara-86576` Boletín N° 17870-05 Modificación introducida por el Senado que rechaza la asignación 112 “Programa de Apoyo a la Identidad de Género” del ít

- **Why first (40 points):** tier 1; close: 61-57; split IND (4 against their group); this year.
- **When / result:** 2025-11-25; Cámara; Aprobado; Afirmativo 61, En contra 57, Abstain 3
- **On:** Ley de Presupuestos del Sector Público correspondiente al año 2026
- **Area:** sex-based rights
- **Lobbies:** Afirmativo: ? 32, PREP 8, RN 6, UDI 5, IND 4, PSC 3, PNL 2, DEM 1. En contra: ? 28, IND 8, FA 7, PC 5, PS 4, LIBERAL 2, PPD 1, DC 1, PAH 1. Abstain: ? 1, IND 1, EVOP 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 17870-05 Modificación introducida por el Senado que rechaza la asignación 112 “Programa de Apoyo a la Identid'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 17870-05 Modificación introducida por el Senado que rechaza la asignación 1))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-86576` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-86576 --by 'Christopher Joyce'`

### 5. `camara-90141` Boletín N° 18584-25 Indicación renovada de la diputada Schneider y los diputados Salinas, Pinilla y Araya, Jaime, para agregar un inciso fin

- **Why first (38 points):** amendment-level (lower); tier 1; close-ish: 63-70; split IND, PDG (11 against their group); meaning line quotes the source; recent.
- **When / result:** 2026-09-23; Cámara; Rechazado; Afirmativo 63, En contra 70, Abstain 1
- **On:** Modifica el Código Penal para ampliar el ámbito de aplicación del delito de interrupción u obstaculización de la libre circulación y del funcionamiento de los servicios de transporte
- **Area:** free speech and civil liberties
- **Lobbies:** Afirmativo: IND 13, FA 11, PDG 11, PS 8, DC 6, PC 6, PPD 3, PL 2, PAH 1, ? 1, PR 1. En contra: PREP 24, UDI 12, RN 10, IND 9, PNL 8, PCCH 2, EVOP 2, PDG 2, DEM 1. Abstain: IND 1
- Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 18584-25 Indicación renovada de la diputada Schneider y…”) on the text “Modifica el Código Penal para ampliar el ámbito de aplicación del delito de interrupción…”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Boletín N° 18584-25 Indicación renovada de la diputada Schneider y los diputados Salinas, Pinilla y Araya, Jaime, para a'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Question text is truncated; it adds an exemption to the transport-obstruction offence, but the full wording could not be found.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-90141` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-90141 --by 'Christopher Joyce'`

### 6. `camara-91201` Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 02 - Prog 01 En la Partida 16, Capítulo 02, Programa 01, agrégase la siguien

- **Why first (36 points):** tier 1; split DC, IND, PDG (14 against their group); recent.
- **When / result:** 2026-11-12; Cámara; Aprobado; Afirmativo 79, En contra 51, Abstain 2
- **On:** Ley de Presupuestos para el Sector Público correspondiente al año 2027
- **Area:** gender medicine and children
- **Lobbies:** Afirmativo: PREP 26, IND 12, PDG 11, UDI 10, RN 9, PNL 6, PCCH 2, DC 2, EVOP 1. En contra: IND 11, FA 10, PS 10, PC 7, DC 5, PPD 3, PAH 1, PL 1, ? 1, PDG 1, PR 1. Abstain: DEM 1, EVOP 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 02 - Prog 01 En la Partida 16, Capítulo 02, Programa 01,'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 02 - Prog 01 En la Par))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-91201` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-91201 --by 'Christopher Joyce'`

### 7. `camara-91229` Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 10 - Prog 01 En la Partida 16, Capítulo 10 (Subsecretaría de Redes Asistenci

- **Why first (35 points):** tier 1; contested: 75-53; split IND (9 against their group); recent.
- **When / result:** 2026-11-12; Cámara; Aprobado; Afirmativo 75, En contra 53, Abstain 3
- **On:** Ley de Presupuestos para el Sector Público correspondiente al año 2027
- **Area:** gender medicine and children
- **Lobbies:** Afirmativo: PREP 26, PDG 12, UDI 10, RN 9, IND 9, PNL 6, PCCH 2, EVOP 1. En contra: IND 12, FA 10, PS 10, DC 7, PC 7, PPD 3, PAH 1, PL 1, ? 1, PR 1. Abstain: DEM 1, EVOP 1, IND 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 10 - Prog 01 En la Partida 16, Capítulo 10 (Subsecretarí'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 10 - Prog 01 En la Par))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-91229` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-91229 --by 'Christopher Joyce'`

### 8. `camara-86384` Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - Item 03 Semestralmente, se deberá informar a la Comisi

- **Why first (35 points):** tier 1; close: 50-47; split IND (4 against their group).
- **When / result:** 2025-11-18; Cámara; Rechazado; Afirmativo 50, En contra 47, Abstain 5
- **On:** Ley de Presupuestos del Sector Público correspondiente al año 2026
- **Area:** gender medicine and children, sex-based rights, parental rights and education
- **Lobbies:** Afirmativo: ? 26, PREP 7, IND 5, RN 5, UDI 3, PSC 2, PNL 1, EVOP 1. En contra: ? 20, FA 9, PC 5, PS 5, IND 4, LIBERAL 1, DEM 1, DC 1, PAH 1. Abstain: ? 4, LIBERAL 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - Item 03 Semestralmente, se deberá '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-86384` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-86384 --by 'Christopher Joyce'`

### 9. `camara-91191` Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 00 En la Partida 16, Ministerio de Salud, para sustituir la glosa 33, por un

- **Why first (31 points):** tier 1; split FA, IND (11 against their group); recent.
- **When / result:** 2026-11-12; Cámara; Aprobado; Afirmativo 86, En contra 42, Abstain 3
- **On:** Ley de Presupuestos para el Sector Público correspondiente al año 2027
- **Area:** gender medicine and children
- **Lobbies:** Afirmativo: PREP 26, PDG 12, UDI 11, IND 11, RN 9, DC 7, PNL 6, PCCH 2, FA 1, EVOP 1. En contra: IND 10, FA 9, PS 9, PC 7, PPD 3, PAH 1, PL 1, ? 1, PR 1. Abstain: DEM 1, EVOP 1, IND 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 00 En la Partida 16, Ministerio de Salud, para sustituir'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 00 En la Partida 16, M))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-91191` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-91191 --by 'Christopher Joyce'`

### 10. `camara-89307` Boletín N° 16743-04 Indicación renovada, de la diputada Emilia Schneider, que agrega el siguiente número 4 nuevo al artículo primero del pro

- **Why first (31 points):** amendment-level (lower); tier 1; contested: 59-85; split IND (10 against their group); meaning line ready; this year.
- **When / result:** 2026-07-07; Cámara; Rechazado; Afirmativo 59, En contra 85
- **On:** Modifica diversos cuerpos legales, con el objeto de facilitar la creación de nuevos establecimientos educacionales
- **Area:** marriage and family, migration
- **Lobbies:** Afirmativo: IND 14, FA 12, PS 9, PC 8, DC 6, PPD 4, PL 2, PAH 1, ? 1, FRVS 1, PR 1. En contra: PREP 27, UDI 12, PDG 12, RN 11, IND 10, PNL 8, PSC 2, EVOP 2, DEM 1
- Meaning: **Afirmativo** = to adopt a renewed amendment by Emilia Schneider adding a new article on how potential demand must be estimated, to the bill that makes it easier to create new schools; **En contra** = to reject that amendment, leaving the bill on creating new schools without the added article on demand estimates. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Amendment requires birth-rate and migration to be considered in school demand estimates; no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc cl --confirm camara-89307 --by 'Christopher Joyce'`

### 11. `camara-86383` Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - Item 03 Trimestralmente, se informará a la Comisión Es

- **Why first (23 points):** tier 1; contested: 57-43; split IND (4 against their group).
- **When / result:** 2025-11-18; Cámara; Aprobado; Afirmativo 57, En contra 43, Abstain 1
- **On:** Ley de Presupuestos del Sector Público correspondiente al año 2026
- **Area:** gender medicine and children, sex-based rights
- **Lobbies:** Afirmativo: ? 29, PREP 7, IND 6, UDI 5, RN 5, PSC 2, DEM 1, PNL 1, EVOP 1. En contra: ? 17, FA 9, PC 5, PS 5, IND 4, LIBERAL 2, PAH 1. Abstain: ? 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - Item 03 Trimestralmente, se inform'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-86383` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-86383 --by 'Christopher Joyce'`

### 12. `camara-52745` Proyecto de Resolución N° 1363

- **Why first (20 points):** tier 1; split IND, UDI (3 against their group); meaning line quotes the source.
- **When / result:** 2025-03-04; Cámara; Aprobado; Afirmativo 66, En contra 27, Abstain 26
- **Area:** religious freedom
- **Lobbies:** Afirmativo: ? 36, FA 8, IND 7, PC 5, PS 5, RN 2, DC 1, PAH 1, UDI 1. En contra: ? 13, PREP 5, UDI 4, PSC 3, IND 2. Abstain: ? 15, IND 5, RN 3, UDI 1, PH 1, EVOP 1
- Meaning: **Afirmativo** = to adopt the resolution or decision “Proyecto de Resolución N° 1363”; **En contra** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Proyecto de Resolución N° 1363'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Proyecto de Resolución N° 1363'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-52745` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-52745 --by 'Christopher Joyce'`

### 13. `camara-86760` Proyecto de Resolución N° 1571

- **Why first (18 points):** tier 1; meaning line quotes the source; this year.
- **When / result:** 2025-12-03; Cámara; Aprobado; Afirmativo 72, En contra 6, Abstain 14
- **Area:** religious freedom
- **Lobbies:** Afirmativo: ? 40, IND 9, UDI 5, RN 4, FA 4, PREP 4, PC 3, DEM 1, PNL 1, FRVS 1. En contra: ? 5, PS 1. Abstain: ? 5, IND 2, PC 2, PREP 2, FA 2, PS 1
- Meaning: **Afirmativo** = to adopt the resolution or decision “Proyecto de Resolución N° 1571”; **En contra** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Proyecto de Resolución N° 1571'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Proyecto de Resolución N° 1571'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-86760` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-86760 --by 'Christopher Joyce'`

### 14. `camara-10569` Boletín N° 7123-04 número 1 del artículo único, conjuntamente con la indicación de las diputadas María Antonieta Saa y Cristina Girardi, y d

- **Why first (18 points):** amendment-level (lower); tier 1; close: 48-51; meaning line quotes the source.
- **When / result:** 2011-05-11; Cámara; Rechazado; Afirmativo 48, En contra 51, Abstain 2
- **On:** Sobre violencia escolar
- **Area:** parental rights and education
- **Lobbies:** Afirmativo: ? 47, IND 1. En contra: ? 49, UDI 1, RN 1. Abstain: RN 1, ? 1
- Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 7123-04 número 1 del artículo único, conjuntamente con la…”) on the text “Boletín N° 7123-04 número 1 del artículo único, conjuntamente con la indicación de las…”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Boletín N° 7123-04 número 1 del artículo único, conjuntamente con la indicación de las diputadas María Antonieta Saa y C'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Boletín N° 7123-04 número 1 del artículo único, conjuntamente con la indicación de las diputadas Mar))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-10569` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-10569 --by 'Christopher Joyce'`

### 15. `camara-86440` Boletín N° 17870-05 del diputado Sauerbaum Frank Artículo NUEVO Para agregar un nuevo artículo del siguiente tenor: "Art. xx.- Los órganos d

- **Why first (16 points):** tier 1; split IND (6 against their group).
- **When / result:** 2025-11-18; Cámara; Aprobado; Afirmativo 80, En contra 38, Abstain 2
- **On:** Ley de Presupuestos del Sector Público correspondiente al año 2026
- **Area:** free speech and civil liberties
- **Lobbies:** Afirmativo: ? 43, IND 7, PREP 7, UDI 6, RN 6, PS 4, PSC 2, DEM 1, PPD 1, PNL 1, DC 1, EVOP 1. En contra: ? 15, FA 9, IND 6, PC 5, LIBERAL 2, PAH 1. Abstain: ? 1, IND 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Sauerbaum Frank Artículo NUEVO Para agregar un nuevo artículo del siguiente tenor: "Art'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Sauerbaum Frank Artículo NUEVO Para agregar un nuevo ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-86440` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-86440 --by 'Christopher Joyce'`

### 16. `camara-39640` Boletín N° 8924-07 Frase “Se entenderá por expresión de género la manifestación externa de los rasgos culturales que permiten identificar a 

- **Why first (13 points):** tier 1; contested: 53-42.
- **When / result:** 2018-01-23; Cámara; Aprobado; Afirmativo 53, En contra 42, Abstain 8
- **On:** Reconoce y da protección al derecho a la identidad de género.
- **Area:** sex-based rights
- **Lobbies:** Afirmativo: ? 52, PR 1. En contra: ? 40, RN 2. Abstain: ? 8
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 8924-07 Frase “Se entenderá por expresión de género la manifestación externa de los rasgos culturales que per'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 8924-07 Frase “Se entenderá por expresión de género la manifestación extern))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-39640` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-39640 --by 'Christopher Joyce'`

### 17. `camara-42265` Boletín N° 17142-05 Indicaciones N° 6.1; 6.2 y 6.3 Part 16 Para incorporar la siguiente glosa asociada a la partida 16, Ministerio de Salud:

- **Why first (11 points):** amendment-level (lower); tier 1; contested: 65-45; split IND (4 against their group); meaning line quotes the source.
- **When / result:** 2024-11-14; Cámara; Aprobado; Afirmativo 65, En contra 45, Abstain 7
- **On:** Ley de Presupuestos para el Sector Público correspondiente al año 2025
- **Area:** gender medicine and children
- **Lobbies:** Afirmativo: ? 34, UDI 7, IND 7, PREP 7, RN 4, PSC 3, DEM 1, DC 1, EVOP 1. En contra: ? 22, FA 8, PC 5, IND 4, PS 3, PPD 1, PAH 1, LIBERAL 1. Abstain: ? 6, FA 1
- Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 17142-05 Indicaciones N° 6.1; 6.2 y 6.3 Part 16 Para…”) on the text “Ley de Presupuestos para el Sector Público correspondiente al año 2025”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Boletín N° 17142-05 Indicaciones N° 6.1; 6.2 y 6.3 Part 16 Para incorporar la siguiente glosa asociada a la partida 16, '): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Boletín N° 17142-05 Indicaciones N° 6.1; 6.2 y 6.3 Part 16 Para incorporar la siguiente glosa asocia))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-42265` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-42265 --by 'Christopher Joyce'`

### 18. `camara-37122` Boletín N° 9895-11 indicación renovada de la diputada señora Nogueira y de los diputados señores Coloma y Monckeberg, don Nicolás: para agre

- **Why first (6 points):** amendment-level (lower); tier 1; contested: 42-54; meaning line quotes the source.
- **When / result:** 2016-03-17; Cámara; Rechazado; Afirmativo 42, En contra 54, Abstain 10
- **On:** Regula la despenalización de la interrupción voluntaria del embarazo en tres causales.
- **Area:** abortion
- **Lobbies:** Afirmativo: ? 41, RN 1. En contra: ? 53, PR 1. Abstain: ? 10
- Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 9895-11 indicación renovada de la diputada señora Nogueira…”) on the text “Regula la despenalización de la interrupción voluntaria del embarazo en tres causales.”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Boletín N° 9895-11 indicación renovada de la diputada señora Nogueira y de los diputados señores Coloma y Monckeberg, do'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Boletín N° 9895-11 indicación renovada de la diputada señora Nogueira y de los diputados señores Col))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-37122` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-37122 --by 'Christopher Joyce'`

### 19. `camara-37124` Boletín N° 9895-11 indicación renovada del diputado señor Monckeberg, don Nicolás: para agregar al artículo 1° el siguiente numeral 4) nuevo

- **Why first (6 points):** amendment-level (lower); tier 1; contested: 60-48; meaning line quotes the source.
- **When / result:** 2016-03-17; Cámara; Aprobado; Afirmativo 60, En contra 48, Abstain 1
- **On:** Regula la despenalización de la interrupción voluntaria del embarazo en tres causales.
- **Area:** abortion
- **Lobbies:** Afirmativo: ? 59, RN 1. En contra: ? 47, PR 1. Abstain: ? 1
- Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 9895-11 indicación renovada del diputado señor Monckeberg…”) on the text “Regula la despenalización de la interrupción voluntaria del embarazo en tres causales.”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Boletín N° 9895-11 indicación renovada del diputado señor Monckeberg, don Nicolás: para agregar al artículo 1° el siguie'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Boletín N° 9895-11 indicación renovada del diputado señor Monckeberg, don Nicolás: para agregar al a))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-37124` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-37124 --by 'Christopher Joyce'`

### 20. `camara-11655` Boletín N° 6190-19 artículo segundo transitorio –que ha pasado a ser tercero transitorio-, cuya votación separada se ha solicitado, conjunta

- **Why first (-2 points):** amendment-level (lower); tier 1; meaning line quotes the source.
- **When / result:** 2011-04-06; Cámara; Aprobado; Afirmativo 92, En contra 5, Abstain 1
- **On:** Permite la introducción de la televisión digital terrestre.
- **Area:** parental rights and education
- **Lobbies:** Afirmativo: ? 89, RN 2, UDI 1. En contra: ? 4, IND 1. Abstain: ? 1
- Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 6190-19 artículo segundo transitorio -que ha pasado a ser…”) on the text “Permite la introducción de la televisión digital terrestre.”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Boletín N° 6190-19 artículo segundo transitorio –que ha pasado a ser tercero transitorio-, cuya votación separada se ha '): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Boletín N° 6190-19 artículo segundo transitorio –que ha pasado a ser tercero transitorio-, cuya vota))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-11655` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-11655 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (3 waiting): #18 `camara-37122` 2016-03-17, 6 pts; #19 `camara-37124` 2016-03-17, 6 pts; #26 `camara-88946` 2026-05-20, -60 pts
- **gender medicine and children** (6 waiting): #6 `camara-91201` 2026-11-12, 36 pts; #7 `camara-91229` 2026-11-12, 35 pts; #8 `camara-86384` 2025-11-18, 35 pts
- **sex-based rights** (8 waiting): #3 `camara-91203` 2026-11-12, 40 pts; #4 `camara-86576` 2025-11-25, 40 pts; #8 `camara-86384` 2025-11-18, 35 pts
- **parental rights and education** (4 waiting): #1 `senado-16709-f5b00dd9443e` 2025-01-29, 60 pts; #8 `camara-86384` 2025-11-18, 35 pts; #14 `camara-10569` 2011-05-11, 18 pts
- **free speech and civil liberties** (3 waiting): #5 `camara-90141` 2026-09-23, 38 pts; #15 `camara-86440` 2025-11-18, 16 pts; #22 `camara-41979` 2024-07-24, -7 pts
- **religious freedom** (3 waiting): #12 `camara-52745` 2025-03-04, 20 pts; #13 `camara-86760` 2025-12-03, 18 pts; #21 `camara-12769` 2010-09-29, -2 pts
- **marriage and family** (3 waiting): #2 `camara-91055` 2026-11-11, 55 pts; #10 `camara-89307` 2026-07-07, 31 pts; #21 `camara-12769` 2010-09-29, -2 pts
- **surrogacy and embryology** (1 waiting): #1 `senado-16709-f5b00dd9443e` 2025-01-29, 60 pts
- **migration** (2 waiting): #2 `camara-91055` 2026-11-11, 55 pts; #10 `camara-89307` 2026-07-07, 31 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

