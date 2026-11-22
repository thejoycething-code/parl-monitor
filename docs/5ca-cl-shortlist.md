# Chile 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-11-08, by rules, no AI call. **This list confirms nothing.** It ranks the 12 readings waiting in `config/cl_stance.yaml` (1 proposed, 2 procedural, 9 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-cl-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc cl --confirm senado-16709-f5b00dd9443e camara-89307 camara-88946 --by 'Christopher Joyce'

## Top 12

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

### 2. `camara-86576` Boletín N° 17870-05 Modificación introducida por el Senado que rechaza la asignación 112 “Programa de Apoyo a la Identidad de Género” del ít

- **Why first (40 points):** tier 1; close: 61-57; split IND (4 against their group); this year.
- **When / result:** 2025-11-25; Cámara; Aprobado; Afirmativo 61, En contra 57, Abstain 3
- **On:** Ley de Presupuestos del Sector Público correspondiente al año 2026
- **Area:** sex-based rights
- **Lobbies:** Afirmativo: ? 32, PREP 8, RN 6, UDI 5, IND 4, PSC 3, PNL 2, DEM 1. En contra: ? 28, IND 8, FA 7, PC 5, PS 4, LIBERAL 2, PPD 1, DC 1, PAH 1. Abstain: ? 1, IND 1, EVOP 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 17870-05 Modificación introducida por el Senado que rechaza la asignación 112 “Programa de Apoyo a la Identid'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 17870-05 Modificación introducida por el Senado que rechaza la asignación 1))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-86576` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-86576 --by 'Christopher Joyce'`

### 3. `camara-86384` Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - Item 03 Semestralmente, se deberá informar a la Comisi

- **Why first (40 points):** tier 1; close: 50-47; split IND (4 against their group); this year.
- **When / result:** 2025-11-18; Cámara; Rechazado; Afirmativo 50, En contra 47, Abstain 5
- **On:** Ley de Presupuestos del Sector Público correspondiente al año 2026
- **Area:** gender medicine and children, sex-based rights, parental rights and education
- **Lobbies:** Afirmativo: ? 26, PREP 7, IND 5, RN 5, UDI 3, PSC 2, PNL 1, EVOP 1. En contra: ? 20, FA 9, PC 5, PS 5, IND 4, LIBERAL 1, DEM 1, DC 1, PAH 1. Abstain: ? 4, LIBERAL 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - Item 03 Semestralmente, se deberá '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-86384` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-86384 --by 'Christopher Joyce'`

### 4. `camara-90141` Boletín N° 18584-25 Indicación renovada de la diputada Schneider y los diputados Salinas, Pinilla y Araya, Jaime, para agregar un inciso fin

- **Why first (38 points):** amendment-level (lower); tier 1; close-ish: 63-70; split IND, PDG (11 against their group); meaning line quotes the source; recent.
- **When / result:** 2026-09-23; Cámara; Rechazado; Afirmativo 63, En contra 70, Abstain 1
- **On:** Modifica el Código Penal para ampliar el ámbito de aplicación del delito de interrupción u obstaculización de la libre circulación y del funcionamiento de los servicios de transporte
- **Area:** free speech and civil liberties
- **Lobbies:** Afirmativo: IND 13, FA 11, PDG 11, PS 8, DC 6, PC 6, PPD 3, PL 2, PAH 1, ? 1, PR 1. En contra: PREP 24, UDI 12, RN 10, IND 9, PNL 8, PCCH 2, EVOP 2, PDG 2, DEM 1. Abstain: IND 1
- Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 18584-25 Indicación renovada de la diputada Schneider y…”) on the text “Modifica el Código Penal para ampliar el ámbito de aplicación del delito de interrupción…”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Boletín N° 18584-25 Indicación renovada de la diputada Schneider y los diputados Salinas, Pinilla y Araya, Jaime, para a'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Question text is truncated; it adds an exemption to the transport-obstruction offence, but the full wording could not be found.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-90141` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-90141 --by 'Christopher Joyce'`

### 5. `camara-89307` Boletín N° 16743-04 Indicación renovada, de la diputada Emilia Schneider, que agrega el siguiente número 4 nuevo al artículo primero del pro

- **Why first (31 points):** amendment-level (lower); tier 1; contested: 59-85; split IND (10 against their group); meaning line ready; this year.
- **When / result:** 2026-07-07; Cámara; Rechazado; Afirmativo 59, En contra 85
- **On:** Modifica diversos cuerpos legales, con el objeto de facilitar la creación de nuevos establecimientos educacionales
- **Area:** marriage and family, migration
- **Lobbies:** Afirmativo: IND 14, FA 12, PS 9, PC 8, DC 6, PPD 4, PL 2, PAH 1, ? 1, FRVS 1, PR 1. En contra: PREP 27, UDI 12, PDG 12, RN 11, IND 10, PNL 8, PSC 2, EVOP 2, DEM 1
- Meaning: **Afirmativo** = to adopt a renewed amendment by Emilia Schneider adding a new article on how potential demand must be estimated, to the bill that makes it easier to create new schools; **En contra** = to reject that amendment, leaving the bill on creating new schools without the added article on demand estimates. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Amendment requires birth-rate and migration to be considered in school demand estimates; no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc cl --confirm camara-89307 --by 'Christopher Joyce'`

### 6. `camara-86383` Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - Item 03 Trimestralmente, se informará a la Comisión Es

- **Why first (28 points):** tier 1; contested: 57-43; split IND (4 against their group); this year.
- **When / result:** 2025-11-18; Cámara; Aprobado; Afirmativo 57, En contra 43, Abstain 1
- **On:** Ley de Presupuestos del Sector Público correspondiente al año 2026
- **Area:** gender medicine and children, sex-based rights
- **Lobbies:** Afirmativo: ? 29, PREP 7, IND 6, UDI 5, RN 5, PSC 2, DEM 1, PNL 1, EVOP 1. En contra: ? 17, FA 9, PC 5, PS 5, IND 4, LIBERAL 2, PAH 1. Abstain: ? 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - Item 03 Trimestralmente, se inform'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-86383` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-86383 --by 'Christopher Joyce'`

### 7. `camara-86440` Boletín N° 17870-05 del diputado Sauerbaum Frank Artículo NUEVO Para agregar un nuevo artículo del siguiente tenor: "Art. xx.- Los órganos d

- **Why first (21 points):** tier 1; split IND (6 against their group); this year.
- **When / result:** 2025-11-18; Cámara; Aprobado; Afirmativo 80, En contra 38, Abstain 2
- **On:** Ley de Presupuestos del Sector Público correspondiente al año 2026
- **Area:** free speech and civil liberties
- **Lobbies:** Afirmativo: ? 43, IND 7, PREP 7, UDI 6, RN 6, PS 4, PSC 2, DEM 1, PPD 1, PNL 1, DC 1, EVOP 1. En contra: ? 15, FA 9, IND 6, PC 5, LIBERAL 2, PAH 1. Abstain: ? 1, IND 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Sauerbaum Frank Artículo NUEVO Para agregar un nuevo artículo del siguiente tenor: "Art'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Sauerbaum Frank Artículo NUEVO Para agregar un nuevo ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-86440` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-86440 --by 'Christopher Joyce'`

### 8. `camara-52745` Proyecto de Resolución N° 1363

- **Why first (20 points):** tier 1; split IND, UDI (3 against their group); meaning line quotes the source.
- **When / result:** 2025-03-04; Cámara; Aprobado; Afirmativo 66, En contra 27, Abstain 26
- **Area:** religious freedom
- **Lobbies:** Afirmativo: ? 36, FA 8, IND 7, PC 5, PS 5, RN 2, DC 1, PAH 1, UDI 1. En contra: ? 13, PREP 5, UDI 4, PSC 3, IND 2. Abstain: ? 15, IND 5, RN 3, UDI 1, PH 1, EVOP 1
- Meaning: **Afirmativo** = to adopt the resolution or decision “Proyecto de Resolución N° 1363”; **En contra** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Proyecto de Resolución N° 1363'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Proyecto de Resolución N° 1363'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-52745` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-52745 --by 'Christopher Joyce'`

### 9. `camara-86760` Proyecto de Resolución N° 1571

- **Why first (18 points):** tier 1; meaning line quotes the source; this year.
- **When / result:** 2025-12-03; Cámara; Aprobado; Afirmativo 72, En contra 6, Abstain 14
- **Area:** religious freedom
- **Lobbies:** Afirmativo: ? 40, IND 9, UDI 5, RN 4, FA 4, PREP 4, PC 3, DEM 1, PNL 1, FRVS 1. En contra: ? 5, PS 1. Abstain: ? 5, IND 2, PC 2, PREP 2, FA 2, PS 1
- Meaning: **Afirmativo** = to adopt the resolution or decision “Proyecto de Resolución N° 1571”; **En contra** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Proyecto de Resolución N° 1571'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Proyecto de Resolución N° 1571'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-86760` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-86760 --by 'Christopher Joyce'`

### 10. `camara-42265` Boletín N° 17142-05 Indicaciones N° 6.1; 6.2 y 6.3 Part 16 Para incorporar la siguiente glosa asociada a la partida 16, Ministerio de Salud:

- **Why first (16 points):** amendment-level (lower); tier 1; contested: 65-45; split IND (4 against their group); meaning line quotes the source.
- **When / result:** 2024-11-14; Cámara; Aprobado; Afirmativo 65, En contra 45, Abstain 7
- **On:** Ley de Presupuestos para el Sector Público correspondiente al año 2025
- **Area:** gender medicine and children
- **Lobbies:** Afirmativo: ? 34, UDI 7, IND 7, PREP 7, RN 4, PSC 3, DEM 1, DC 1, EVOP 1. En contra: ? 22, FA 8, PC 5, IND 4, PS 3, PPD 1, PAH 1, LIBERAL 1. Abstain: ? 6, FA 1
- Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 17142-05 Indicaciones N° 6.1; 6.2 y 6.3 Part 16 Para…”) on the text “Ley de Presupuestos para el Sector Público correspondiente al año 2025”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Boletín N° 17142-05 Indicaciones N° 6.1; 6.2 y 6.3 Part 16 Para incorporar la siguiente glosa asociada a la partida 16, '): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Boletín N° 17142-05 Indicaciones N° 6.1; 6.2 y 6.3 Part 16 Para incorporar la siguiente glosa asocia))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-42265` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-42265 --by 'Christopher Joyce'`

### 11. `camara-41979` Proyecto de Resolución N° 1167

- **Why first (-7 points):** tier 1; near-unanimous (77-4, lower); meaning line quotes the source.
- **When / result:** 2024-07-24; Cámara; Aprobado; Afirmativo 77, En contra 4, Abstain 32
- **Area:** free speech and civil liberties
- **Lobbies:** Afirmativo: ? 43, IND 10, FA 6, PS 5, PC 4, UDI 2, LIBERAL 2, PH 1, PPD 1, PSC 1, DC 1, EVOP 1. En contra: ? 2, PREP 2. Abstain: ? 15, PREP 6, IND 4, RN 4, UDI 2, PSC 1
- Meaning: **Afirmativo** = to adopt the resolution or decision “Proyecto de Resolución N° 1167”; **En contra** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Proyecto de Resolución N° 1167'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Proyecto de Resolución N° 1167'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-41979` in config/cl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc cl --confirm camara-41979 --by 'Christopher Joyce'`

### 12. `camara-88946` Boletín N° 18216-05 Renovación de una indicación de la diputada Ana María Gazmuri para agregar un artículo nuevo permanente, de cuyo tenor d

- **Why first (-60 points):** amendment-level (lower); tier 1; close-ish: 80-69; split IND, PDG, PSC, RN (12 against their group); meaning line quotes the source; this year; no longer on our ground in the store (reclassified): prune with tools/country_5ca.py --cc cl --prune-off-ground (lowest).
- **When / result:** 2026-05-20; Cámara; Aprobado; Afirmativo 80, En contra 69, Abstain 4
- **On:** Para la reconstrucción nacional y el desarrollo económico y social
- **Area:** abortion
- **Lobbies:** Afirmativo: IND 17, FA 14, PDG 12, PS 10, PC 8, DC 7, PPD 4, PL 2, RN 2, PSC 1, PAH 1, ? 1, PR 1. En contra: PREP 28, UDI 12, RN 8, PNL 8, IND 8, PSC 2, EVOP 2, PDG 1. Abstain: DEM 1, PDG 1, RN 1, FRVS 1
- Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 18216-05 Renovación de una indicación de la diputada Ana…”) on the text “Para la reconstrucción nacional y el desarrollo económico y social”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Amendment requires free reconnection of utilities in disaster zones; unrelated to CitizenGO areas.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc cl --confirm camara-88946 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (1 waiting): #12 `camara-88946` 2026-05-20, -60 pts
- **gender medicine and children** (3 waiting): #3 `camara-86384` 2025-11-18, 40 pts; #6 `camara-86383` 2025-11-18, 28 pts; #10 `camara-42265` 2024-11-14, 16 pts
- **sex-based rights** (3 waiting): #2 `camara-86576` 2025-11-25, 40 pts; #3 `camara-86384` 2025-11-18, 40 pts; #6 `camara-86383` 2025-11-18, 28 pts
- **parental rights and education** (2 waiting): #1 `senado-16709-f5b00dd9443e` 2025-01-29, 60 pts; #3 `camara-86384` 2025-11-18, 40 pts
- **free speech and civil liberties** (3 waiting): #4 `camara-90141` 2026-09-23, 38 pts; #7 `camara-86440` 2025-11-18, 21 pts; #11 `camara-41979` 2024-07-24, -7 pts
- **religious freedom** (2 waiting): #8 `camara-52745` 2025-03-04, 20 pts; #9 `camara-86760` 2025-12-03, 18 pts
- **marriage and family** (1 waiting): #5 `camara-89307` 2026-07-07, 31 pts
- **surrogacy and embryology** (1 waiting): #1 `senado-16709-f5b00dd9443e` 2025-01-29, 60 pts
- **migration** (1 waiting): #5 `camara-89307` 2026-07-07, 31 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

