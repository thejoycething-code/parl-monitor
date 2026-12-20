# Argentina 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-20, by rules, no AI call. **This list confirms nothing.** It ranks the 47 readings waiting in `config/ar_stance.yaml` (0 proposed, 6 procedural, 41 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-ar-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc ar --confirm dip-vot-3805 --by 'Christopher Joyce'

## Top 20

### 1. `sen-acta-361` EN GENERAL: PROYECTO DE LEY EN REVISION SOBRE REGIMEN DE INTERRUPCION VOLUNTARIA DEL EMBARAZO.

- **Why first (78 points):** a vote on the whole text; the last such vote on its bill; tier 1; contested: 31-38; split FRENTE DE TODOS, FRENTE PARA LA VICTORIA - PJ, FRENTE PRO, JUSTICIALISTA and 1 more (14 against their group); meaning line quotes the source.
- **When / result:** 2018-08-08; Senado; NEGATIVO; Afirmativo 31, Negativo 38, Abstain 2
- **On:** PROYECTO DE LEY EN REVISION SOBRE REGIMEN DE INTERRUPCION VOLUNTARIA DEL EMBARAZO.
- **Area:** abortion
- **Lobbies:** Afirmativo: FRENTE DE TODOS 10, JUSTICIALISTA 5, FRENTE PRO 4, FRENTE PARA LA VICTORIA - PJ 3, UCR - UNIÓN CÍVICA RADICAL 3, PERONISMO REPUBLICANO RIO NEGRO 1, FRENTE CÍVICO Y SOCIAL DE CATAMARCA 1, PROYECTO SUR-UNEN 1, MOVIMIENTO POPULAR NEUQUINO 1, RIO - FRENTE PROGRESISTA 1, UNIDAD CIUDADANA 1. N
- Meaning: **Afirmativo** = to approve the text “PROYECTO DE LEY EN REVISION SOBRE REGIMEN DE INTERRUPCION VOLUNTARIA DEL EMBARAZO.” in general (its broad terms, before the articles); **Negativo** = against approving it in general. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for sen/22-CD-2018: CitizenGO's position on 'PROYECTO DE LEY EN REVISION SOBRE REGIMEN DE INTERRUPCION VOLUNTARIA DEL EMBARAZO.' needs a human reading. Add a `bill_directions` line
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for sen/22-CD-2018: CitizenGO's position on 'PROYECTO DE LEY))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sen-acta-361` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm sen-acta-361 --by 'Christopher Joyce'`

### 2. `sen-acta-1260` EN GENERAL Y EN PARTICULAR: Interrupción voluntaria del embarazo.

- **Why first (74 points):** a vote on the whole text; the last such vote on its bill; tier 1; contested: 38-29; split FRENTE DE TODOS, FRENTE NACIONAL Y POPULAR, FRENTE PRO, UCR - UNIÓN CÍVICA RADICAL (12 against their group); meaning line quotes the source.
- **When / result:** 2020-12-29; Senado; AFIRMATIVO; Afirmativo 38, Negativo 29, Abstain 1
- **On:** Interrupción voluntaria del embarazo.
- **Area:** abortion
- **Lobbies:** Afirmativo: FRENTE DE TODOS 12, UNIDAD CIUDADANA 9, UCR - UNIÓN CÍVICA RADICAL 5, FRENTE PRO 5, UNIDAD FEDERAL 2, FRENTE CÍVICO Y SOCIAL DE CATAMARCA 1, FRENTE NACIONAL Y POPULAR 1, MOVIMIENTO NEUQUINO 1, ? 1, JUNTOS SOMOS RÍO NEGRO 1. Negativo: UCR - UNIÓN CÍVICA RADICAL 9, FRENTE NACIONAL Y POPULA
- Meaning: **Afirmativo** = to approve the text “EN GENERAL Y EN PARTICULAR: Interrupción voluntaria del embarazo.” in general and in its articles, in one vote; **Negativo** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for sen/53-CD-2020, dip/11-PE-2020: CitizenGO's position on 'Interrupción voluntaria del embarazo.' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for sen/53-CD-2020, dip/11-PE-2020: CitizenGO's position on ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sen-acta-1260` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm sen-acta-1260 --by 'Christopher Joyce'`

### 3. `sen-acta-390` EN GENERAL Y EN PARTICULAR: PINEDO Y SCHIAVONI: PROYECTO DE LEY DE EXTINCION DE DOMINIO DE BIENES VINCULADOS AL NARCOTRAFICO, TERRORISMO, TR

- **Why first (48 points):** a vote on the whole text; the last such vote on its bill; tier 1; meaning line quotes the source.
- **When / result:** 2018-08-22; Senado; AFIRMATIVO; Afirmativo 40, Negativo 26
- **On:** PINEDO Y SCHIAVONI: PROYECTO DE LEY DE EXTINCION DE DOMINIO DE BIENES VINCULADOS AL NARCOTRAFICO, TERRORISMO, TRATA DE PERSONAS Y DELITOS DE CORRUPCION.
- **Area:** prostitution and trafficking
- **Lobbies:** Afirmativo: FRENTE DE TODOS 12, JUSTICIALISTA 7, FRENTE NACIONAL Y POPULAR 6, FRENTE PARA LA VICTORIA - PJ 4, PERONISMO REPUBLICANO RIO NEGRO 1, JUSTICIALISTA 8 DE OCTUBRE 1, FRENTE CÍVICO POR SANTIAGO 1, PROYECTO SUR-UNEN 1, MOVIMIENTO POPULAR NEUQUINO 1, RIO - FRENTE PROGRESISTA 1, PARES 1, FRENTE
- Meaning: **Afirmativo** = to approve the text “PINEDO Y SCHIAVONI: PROYECTO DE LEY DE EXTINCION DE DOMINIO DE BIENES VINCULADOS AL…” in general and in its articles, in one vote; **Negativo** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for sen/31-CD-2016, sen/1824-S-2018, sen/2275-S-2018, sen/2469-S-2018: CitizenGO's position on 'PINEDO Y SCHIAVONI: PROYECTO DE LEY DE EXTINCION DE DOMINIO DE BIENES VINCULADOS AL 
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for sen/31-CD-2016, sen/1824-S-2018, sen/2275-S-2018, sen/24))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sen-acta-390` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm sen-acta-390 --by 'Christopher Joyce'`

### 4. `dip-vot-3817` : Expediente 039-S-2018 - Votación en General y Particular. - Modificación de la ley 24193 - Trasplantes de órganos y materiales anatómicos 

- **Why first (40 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (193-0, lower); meaning line ready.
- **When / result:** 2018-07-04; Diputados; AFIRMATIVO; Afirmativo 197
- **On:** Expediente 039-S-2018 - Votación en General y Particular. - Modificación de la ley 24193 - Trasplantes de órganos y materiales anatómicos -, respecto de la obtención y preservación de las células madr
- **Area:** surrogacy and embryology, organ donation
- **Lobbies:** Afirmativo: Frente para la Victoria - PJ 47, PRO 46, Unión Cívica Radical 36, Federal Unidos por una Nueva Argentina 15, Justicialista 13, Coalición Cívica 7, Frente de la Concordia Misionero 4, Unidad Justicialista 3, Córdoba Federal 3, Peronismo para la Victoria 2, Frente Cívico por Santiago 2, Ev
- Meaning: **Afirmativo** = a Yes vote approved, in general, the bill amending the organ transplant law on stem cell collection and storage and the functions of INCUCAI; **Negativo** = a No vote opposed approving that bill in general, on its broad terms before the articles are considered. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for dip/39-S-2018: CitizenGO's position on 'Expediente 039-S-2018 - Votación en General y Particular. - Modificación de la ley 24193 - Trasplantes de órganos y materiales anatómico
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for dip/39-S-2018: CitizenGO's position on 'Expediente 039-S))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-vot-3817` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-vot-3817 --by 'Christopher Joyce'`

### 5. `sen-acta-628` EN GENERAL: PROYECTO DE LEY EN REVISION GARANTIZANDO EL ACCESO INTEGRAL A LOS PROCEDIMIENTOS Y TECNICAS MEDICO ASISTENCIALES DE REPRODUCCION

- **Why first (40 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (60-2, lower); split FRENTE CÍVICO Y SOCIAL DE CATAMARCA, JUSTICIALISTA SAN LUIS (2 against their group); meaning line quotes the source.
- **When / result:** 2013-04-24; Senado; AFIRMATIVO; Afirmativo 60, Negativo 2
- **On:** PROYECTO DE LEY EN REVISION GARANTIZANDO EL ACCESO INTEGRAL A LOS PROCEDIMIENTOS Y TECNICAS MEDICO ASISTENCIALES DE REPRODUCCION MEDICAMENTE ASISTIDA .
- **Area:** surrogacy and embryology
- **Lobbies:** Afirmativo: PJ FRENTE PARA LA VICTORIA 28, UCR - UNIÓN CÍVICA RADICAL 12, NUEVO ENCUENTRO 2, FRENTE CIVICO DE LA PROVINCIA DE CORDOBA 2, PARTIDO JUSTICIALISTA LA PAMPA 2, SANTA FE FEDERAL 1, JUSTICIALISTA 8 DE OCTUBRE 1, FEDERALISMO SANTAFESINO 1, FRENTE CÍVICO Y SOCIAL DE CATAMARCA 1, PRODUCCIÓN Y 
- Meaning: **Afirmativo** = to approve the text “PROYECTO DE LEY EN REVISION GARANTIZANDO EL ACCESO INTEGRAL A LOS PROCEDIMIENTOS Y…” in general (its broad terms, before the articles); **Negativo** = against approving it in general. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for sen/28-CD-2012, sen/16-S-2011, sen/1026-S-2011, sen/1070-S-2011, sen/1316-S-2011, sen/1442-S-2011, sen/1529-S-2011, sen/1104-S-2012, sen/1436-S-2012, sen/2201-S-2012: CitizenGO
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for sen/28-CD-2012, sen/16-S-2011, sen/1026-S-2011, sen/1070))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sen-acta-628` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm sen-acta-628 --by 'Christopher Joyce'`

### 6. `sen-acta-1304` EN GENERAL Y EN PARTICULAR: Ley de promoción del acceso al empleo formal para personas travestis, transexuales y transgénero "Diana Sacayán-

- **Why first (36 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (55-1, lower); split FRENTE PRO (1 against their group); meaning line quotes the source.
- **When / result:** 2021-06-24; Senado; AFIRMATIVO; Afirmativo 55, Negativo 1, Abstain 6
- **On:** Ley de promoción del acceso al empleo formal para personas travestis, transexuales y transgénero "Diana Sacayán-Lohana Berkins".
- **Area:** sex-based rights
- **Lobbies:** Afirmativo: FRENTE DE TODOS 13, FRENTE NACIONAL Y POPULAR 11, UCR - UNIÓN CÍVICA RADICAL 10, UNIDAD CIUDADANA 9, FRENTE PRO 3, UNIDAD FEDERAL 2, FRENTE CÍVICO Y SOCIAL DE CATAMARCA 1, MOVIMIENTO NEUQUINO 1, MISIONES 1, AVANZAR SAN LUIS 1, ? 1, JUNTOS SOMOS RÍO NEGRO 1, SIN ESPECIFICAR 1. Negativo: F
- Meaning: **Afirmativo** = to approve the text “Ley de promoción del acceso al empleo formal para personas travestis, transexuales y…” in general and in its articles, in one vote; **Negativo** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for sen/14-CD-2021, dip/4032-D-2019: CitizenGO's position on 'Ley de promoción del acceso al empleo formal para personas travestis, transexuales y transgénero "Diana Sacayán-Lohana
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for sen/14-CD-2021, dip/4032-D-2019: CitizenGO's position on))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sen-acta-1304` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm sen-acta-1304 --by 'Christopher Joyce'`

### 7. `dip-vot-3932` : Expediente 1548-D-2019. De Ley. Institúyase el "Dia de la Libertad Religiosa", a celebrarse el 25 de Noviembre de cada año. Votación en Ge

- **Why first (36 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (129-1, lower); split Unión Cívica Radical (1 against their group); meaning line quotes the source.
- **When / result:** 2019-11-20; Diputados; AFIRMATIVO; Afirmativo 129, Negativo 1, Abstain 25
- **On:** Expediente 1548-D-2019. De Ley. Institúyase el "Dia de la Libertad Religiosa", a celebrarse el 25 de Noviembre de cada año. Votación en General y Particular.
- **Area:** religious freedom
- **Lobbies:** Afirmativo: Frente para la Victoria - PJ 35, PRO 31, Unión Cívica Radical 18, Justicialista 7, Frente Cívico por Santiago 6, Federal Unidos por una Nueva Argentina 4, Frente de la Concordia Misionero 4, Consenso Federal 3, Movimiento Evita 3, Coalición Cívica 3, Red por Argentina 2, Evolución Radica
- Meaning: **Afirmativo** = to approve the text “Expediente 1548-D-2019. De Ley. Institúyase el "Dia de la Libertad Religiosa", a…” in general (its broad terms, before the articles); **Negativo** = against approving it in general. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for dip/1548-D-2019: CitizenGO's position on 'Expediente 1548-D-2019. De Ley. Institúyase el "Dia de la Libertad Religiosa", a celebrarse el 25 de Noviembre de cada año. Votación e
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for dip/1548-D-2019: CitizenGO's position on 'Expediente 154))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-vot-3932` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-vot-3932 --by 'Christopher Joyce'`

### 8. `sen-acta-1205` EN GENERAL Y EN PARTICULAR: Programa Nacional de Concientización del Grooming o Ciberacoso contra Niñas, Niños y Adolescentes. (

- **Why first (33 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (69-0, lower); meaning line quotes the source.
- **When / result:** 2020-09-03; Senado; AFIRMATIVO; Afirmativo 69, Negativo 0
- **On:** Programa Nacional de Concientización del Grooming o Ciberacoso contra Niñas, Niños y Adolescentes. (
- **Area:** parental rights and education, free speech and civil liberties, prostitution and trafficking
- **Lobbies:** Afirmativo: FRENTE DE TODOS 15, UCR - UNIÓN CÍVICA RADICAL 14, FRENTE NACIONAL Y POPULAR 10, UNIDAD CIUDADANA 9, FRENTE PRO 8, UNIDAD FEDERAL 3, SANTA FE FEDERAL 1, FRENTE CÍVICO Y SOCIAL DE CATAMARCA 1, PRODUCCIÓN Y TRABAJO 1, MOVIMIENTO NEUQUINO 1, MISIONES 1, AVANZAR SAN LUIS 1, ? 1, JUNTOS SOMOS
- Meaning: **Afirmativo** = to approve the text “Programa Nacional de Concientización del Grooming o Ciberacoso contra Niñas, Niños y…” in general and in its articles, in one vote; **Negativo** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for sen/398-S-2020, sen/1046-S-2020, sen/1394-S-2020, sen/977-S-2019, sen/1369-S-2020: CitizenGO's position on 'Programa Nacional de Concientización del Grooming o Ciberacoso contr
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for sen/398-S-2020, sen/1046-S-2020, sen/1394-S-2020, sen/97))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sen-acta-1205` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm sen-acta-1205 --by 'Christopher Joyce'`

### 9. `sen-acta-1116` EN GENERAL Y EN PARTICULAR: Ley de Educación Nacional modificación sobre el fortalecimiento de la Educación Igualitaria con enfoque de géner

- **Why first (33 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (40-0, lower); meaning line quotes the source.
- **When / result:** 2019-07-17; Senado; AFIRMATIVO; Afirmativo 40, Negativo 0, Abstain 1
- **On:** Ley de Educación Nacional modificación sobre el fortalecimiento de la Educación Igualitaria con enfoque de género y prevención de la violencia
- **Area:** sex-based rights, parental rights and education
- **Lobbies:** Afirmativo: FRENTE DE TODOS 9, UCR - UNIÓN CÍVICA RADICAL 6, JUSTICIALISTA 5, FRENTE PRO 5, FRENTE NACIONAL Y POPULAR 4, FRENTE CÍVICO POR SANTIAGO 2, MOVIMIENTO POPULAR NEUQUINO 2, JUSTICIALISTA 8 DE OCTUBRE 1, PRODUCCIÓN Y TRABAJO 1, PROYECTO SUR-UNEN 1, FRENTE PARA LA VICTORIA - PJ 1, RIO - FRENT
- Meaning: **Afirmativo** = to approve the text “Ley de Educación Nacional modificación sobre el fortalecimiento de la Educación…” in general and in its articles, in one vote; **Negativo** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for sen/2-S-2018, sen/258-S-2019: CitizenGO's position on 'Ley de Educación Nacional modificación sobre el fortalecimiento de la Educación Igualitaria con enfoque de género y preve
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for sen/2-S-2018, sen/258-S-2019: CitizenGO's position on 'L))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sen-acta-1116` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm sen-acta-1116 --by 'Christopher Joyce'`

### 10. `sen-acta-406` EN GENERAL Y EN PARTICULAR: PROYECTO DE LEY EN REVISION SOBRE CAPACITACION OBLIGATORIA EN LA TEMATICA DE GENERO Y VIOLENCIA CONTRA LAS MUJER

- **Why first (33 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (59-0, lower); meaning line quotes the source.
- **When / result:** 2018-12-19; Senado; AFIRMATIVO; Afirmativo 59, Negativo 0
- **On:** PROYECTO DE LEY EN REVISION SOBRE CAPACITACION OBLIGATORIA EN LA TEMATICA DE GENERO Y VIOLENCIA CONTRA LAS MUJERES, PARA TODAS LAS PERSONAS QUE INTEGRAN LOS TRES PODERES DEL ESTADO - LEY MICAELA -.
- **Area:** sex-based rights
- **Lobbies:** Afirmativo: FRENTE DE TODOS 14, UCR - UNIÓN CÍVICA RADICAL 9, FRENTE PRO 8, JUSTICIALISTA 7, FRENTE PARA LA VICTORIA - PJ 4, FRENTE NACIONAL Y POPULAR 3, FRENTE CÍVICO POR SANTIAGO 2, SANTA FE FEDERAL 1, PERONISMO REPUBLICANO RIO NEGRO 1, FRENTE CÍVICO Y SOCIAL DE CATAMARCA 1, PRODUCCIÓN Y TRABAJO 1
- Meaning: **Afirmativo** = to approve the text “PROYECTO DE LEY EN REVISION SOBRE CAPACITACION OBLIGATORIA EN LA TEMATICA DE GENERO Y…” in general and in its articles, in one vote; **Negativo** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for sen/60-CD-2018: CitizenGO's position on 'PROYECTO DE LEY EN REVISION SOBRE CAPACITACION OBLIGATORIA EN LA TEMATICA DE GENERO Y VIOLENCIA CONTRA LAS MUJERES, PARA TODAS LAS PERS
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for sen/60-CD-2018: CitizenGO's position on 'PROYECTO DE LEY))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sen-acta-406` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm sen-acta-406 --by 'Christopher Joyce'`

### 11. `sen-acta-348` EN GENERAL Y EN PARTICULAR: MARINO: PROYECTO DE LEY QUE MODIFICA SU SIMILAR 24.193 (TRASPLANTES DE ORGANOS Y MATERIALES ANATOMICOS) RESPECTO

- **Why first (33 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (68-0, lower); meaning line quotes the source.
- **When / result:** 2018-05-30; Senado; AFIRMATIVO; Afirmativo 68, Negativo 0
- **On:** MARINO: PROYECTO DE LEY QUE MODIFICA SU SIMILAR 24.193 (TRASPLANTES DE ORGANOS Y MATERIALES ANATOMICOS) RESPECTO DEL PROCESO DE DONACION Y ABLACION DE ORGANOS.
- **Area:** surrogacy and embryology, organ donation
- **Lobbies:** Afirmativo: FRENTE DE TODOS 15, UCR - UNIÓN CÍVICA RADICAL 11, FRENTE PRO 8, JUSTICIALISTA 7, FRENTE NACIONAL Y POPULAR 5, FRENTE PARA LA VICTORIA - PJ 4, MOVIMIENTO POPULAR NEUQUINO 2, UNIDAD FEDERAL 2, SANTA FE FEDERAL 1, PERONISMO REPUBLICANO RIO NEGRO 1, FRENTE CÍVICO Y SOCIAL DE CATAMARCA 1, JU
- Meaning: **Afirmativo** = to approve the text “MARINO: PROYECTO DE LEY QUE MODIFICA SU SIMILAR 24.193 (TRASPLANTES DE ORGANOS Y…” in general and in its articles, in one vote; **Negativo** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for sen/1002-S-2018, sen/1694-S-2018, sen/453-S-2017, sen/621-S-2017: CitizenGO's position on 'MARINO: PROYECTO DE LEY QUE MODIFICA SU SIMILAR 24.193 (TRASPLANTES DE ORGANOS Y MATE
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for sen/1002-S-2018, sen/1694-S-2018, sen/453-S-2017, sen/62))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sen-acta-348` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm sen-acta-348 --by 'Christopher Joyce'`

### 12. `sen-acta-226` EN GENERAL Y EN PARTICULAR: RIOFRIO Y ABAL MEDINA: PROYECTO DE LEY INCORPORANDO EL ART. 700 BIS AL CODIGO CIVIL Y COMERCIAL DE LA NACION, ES

- **Why first (33 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (47-0, lower); meaning line quotes the source.
- **When / result:** 2017-05-31; Senado; AFIRMATIVO; Afirmativo 47, Negativo 0
- **On:** RIOFRIO Y ABAL MEDINA: PROYECTO DE LEY INCORPORANDO EL ART. 700 BIS AL CODIGO CIVIL Y COMERCIAL DE LA NACION, ESTABLECIENDO LA PRIVACION DE LA RESPONSABILIDAD PARENTAL AL FEMICIDA.
- **Area:** parental rights and education
- **Lobbies:** Afirmativo: PJ FRENTE PARA LA VICTORIA 13, FRENTE DE TODOS 11, UCR - UNIÓN CÍVICA RADICAL 6, FRENTE PRO 4, JUSTICIALISTA 3, FRENTE PARA LA VICTORIA - PJ 2, PRODUCCIÓN Y TRABAJO 1, FRENTE CÍVICO POR SANTIAGO 1, GEN 1, ? 1, MOVIMIENTO POPULAR NEUQUINO 1, RIO - FRENTE PROGRESISTA 1, FRENTE POPULAR 1, M
- Meaning: **Afirmativo** = to approve the text “RIOFRIO Y ABAL MEDINA: PROYECTO DE LEY INCORPORANDO EL ART. 700 BIS AL CODIGO CIVIL Y…” in general and in its articles, in one vote; **Negativo** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for sen/3685-S-2015: CitizenGO's position on 'RIOFRIO Y ABAL MEDINA: PROYECTO DE LEY INCORPORANDO EL ART. 700 BIS AL CODIGO CIVIL Y COMERCIAL DE LA NACION, ESTABLECIENDO LA PRIVACI
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for sen/3685-S-2015: CitizenGO's position on 'RIOFRIO Y ABAL))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sen-acta-226` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm sen-acta-226 --by 'Christopher Joyce'`

### 13. `sen-acta-711` EN GENERAL Y EN PARTICULAR: HIGONET Y VERNA: PROYECTO DE LEY INCORPORANDO AL CODIGO PENAL EL DELITO DE LA PRACTICA DEL GROOMING, REFERENTE A

- **Why first (33 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (42-0, lower); meaning line quotes the source.
- **When / result:** 2013-11-13; Senado; AFIRMATIVO; Afirmativo 42, Negativo 0
- **On:** HIGONET Y VERNA: PROYECTO DE LEY INCORPORANDO AL CODIGO PENAL EL DELITO DE LA PRACTICA DEL GROOMING, REFERENTE A LA UTILIZACION DE MEDIOS ELECTRONICOS DESTINADOS A EJERCER INFLUENCIA SOBRE UN MENOR PA
- **Area:** parental rights and education, free speech and civil liberties, prostitution and trafficking
- **Lobbies:** Afirmativo: PJ FRENTE PARA LA VICTORIA 22, UCR - UNIÓN CÍVICA RADICAL 6, NUEVO ENCUENTRO 2, PARTIDO JUSTICIALISTA LA PAMPA 2, SANTA FE FEDERAL 1, JUSTICIALISTA 8 DE OCTUBRE 1, FEDERALISMO SANTAFESINO 1, PARTIDO SOCIALISTA 1, PRODUCCIÓN Y TRABAJO 1, MOVIMIENTO POPULAR NEUQUINO 1, FRENTE CÍVICO Y SOCI
- Meaning: **Afirmativo** = to approve the text “HIGONET Y VERNA: PROYECTO DE LEY INCORPORANDO AL CODIGO PENAL EL DELITO DE LA PRACTICA…” in general and in its articles, in one vote; **Negativo** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for sen/2174-S-2011: CitizenGO's position on 'HIGONET Y VERNA: PROYECTO DE LEY INCORPORANDO AL CODIGO PENAL EL DELITO DE LA PRACTICA DEL GROOMING, REFERENTE A LA UTILIZACION DE MED
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for sen/2174-S-2011: CitizenGO's position on 'HIGONET Y VERN))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sen-acta-711` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm sen-acta-711 --by 'Christopher Joyce'`

### 14. `sen-acta-722` EN GENERAL Y EN PARTICULAR: PROYECTO DE LEY EN REVISION MODIFICANDO EL ART. 73 DE LA LEY 20.744 -CONTRATO DE TRABAJO- SOBRE LA LIBERTAD DE E

- **Why first (33 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (37-0, lower); meaning line quotes the source.
- **When / result:** 2013-11-13; Senado; AFIRMATIVO; Afirmativo 37, Negativo 0
- **On:** PROYECTO DE LEY EN REVISION MODIFICANDO EL ART. 73 DE LA LEY 20.744 -CONTRATO DE TRABAJO- SOBRE LA LIBERTAD DE EXPRESION DEL TRABAJADOR EN SU AMBITO LABORAL.
- **Area:** free speech and civil liberties
- **Lobbies:** Afirmativo: PJ FRENTE PARA LA VICTORIA 21, UCR - UNIÓN CÍVICA RADICAL 6, NUEVO ENCUENTRO 2, SANTA FE FEDERAL 1, JUSTICIALISTA 8 DE OCTUBRE 1, FEDERALISMO SANTAFESINO 1, PRODUCCIÓN Y TRABAJO 1, FRENTE CÍVICO POR SANTIAGO 1, TRABAJO Y DIGNIDAD 1, PARTIDO JUSTICIALISTA LA PAMPA 1, GEN 1
- Meaning: **Afirmativo** = to approve the text “PROYECTO DE LEY EN REVISION MODIFICANDO EL ART. 73 DE LA LEY 20.744 -CONTRATO DE TRABAJO-…” in general and in its articles, in one vote; **Negativo** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for sen/43-CD-2012, dip/1123-D-2012: CitizenGO's position on 'PROYECTO DE LEY EN REVISION MODIFICANDO EL ART. 73 DE LA LEY 20.744 -CONTRATO DE TRABAJO- SOBRE LA LIBERTAD DE EXPRESI
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for sen/43-CD-2012, dip/1123-D-2012: CitizenGO's position on))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sen-acta-722` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm sen-acta-722 --by 'Christopher Joyce'`

### 15. `dip-vot-2587` : Exp. 2210-D-05 y otros - Ord. del Día 713 - Vot. en General.Programa Nacional de Educación Sexual Integral. Creación

- **Why first (33 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (169-1, lower); meaning line quotes the source.
- **When / result:** 2006-08-16; Diputados; AFIRMATIVO; Afirmativo 169, Negativo 1
- **On:** Exp. 2210-D-05 y otros - Ord. del Día 713 - Vot. en General.Programa Nacional de Educación Sexual Integral. Creación
- **Area:** parental rights and education
- **Lobbies:** Afirmativo: Frente para la Victoria - PJ 37, Unión Cívica Radical 7, A.R.I 5, Justicialista Nacional 4, Propuesta Republicana 4, Peronista Federal 3, Movimiento Popular Neuquino 1, Convergencia 1, Partido Nuevo Contra la Corrupción 1
- Meaning: **Afirmativo** = to approve the text “Exp. 2210-D-05 y otros - Ord. del Día 713 - Vot. en General.Programa Nacional de…” in general (its broad terms, before the articles); **Negativo** = against approving it in general. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for dip/2210-D-2005: CitizenGO's position on 'Exp. 2210-D-05 y otros - Ord. del Día 713 - Vot. en General.Programa Nacional de Educación Sexual Integral. Creación' needs a human re
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for dip/2210-D-2005: CitizenGO's position on 'Exp. 2210-D-05))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-vot-2587` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-vot-2587 --by 'Christopher Joyce'`

### 16. `dip-vot-3805` : Interrupción voluntaria del embarazo. Régimen. Dictamen de Mayoría. Expediente 230-D-2018 y otros. Orden del Día 155.

- **Why first (23 points):** procedural (lower); tier 1; close: 125-120; split Coalición Cívica, Federal Unidos por una Nueva Argentina, Frente para la Victoria - PJ, Justicialista and 2 more (57 against their group); meaning line quotes the source.
- **When / result:** 2018-06-14; Diputados; AFIRMATIVO; Afirmativo 125, Negativo 120, Abstain 1
- **On:** Interrupción voluntaria del embarazo. Régimen. Dictamen de Mayoría. Expediente 230-D-2018 y otros. Orden del Día 155.
- **Area:** abortion
- **Lobbies:** Afirmativo: Frente para la Victoria - PJ 52, Unión Cívica Radical 24, PRO 16, Federal Unidos por una Nueva Argentina 8, Justicialista 7, Peronismo para la Victoria 4, Evolución Radical 3, PTS - Frente de Izquierda 2, Frente de la Concordia Misionero 2, Frente Cívico por Santiago 1, Libres del Sur 1,
- Meaning: **Afirmativo** = to change the order of business to take the text “Interrupción voluntaria del embarazo. Régimen. Dictamen de Mayoría. Expediente 230-D-2018…”; **Negativo** = against that change to the order of business. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (: Interrupción voluntaria del embarazo. Régimen. Dictamen de Mayoría. Expediente 230-D-2018 y otros. Orden del Día 155.): it decides the timetable o)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc ar --confirm dip-vot-3805 --by 'Christopher Joyce'`

### 17. `dip-acta-75` : Prohibición en cualquier medio de comunicación de todo aviso, publicación, publicidad y mensaje que fomente la oferta sexual y la trata de

- **Why first (15 points):** tier 1; meaning line ready.
- **When / result:** 2014-11-13; Diputados; AFIRMATIVO; Afirmativo 122, Negativo 54, Abstain 21
- **On:** Prohibición en cualquier medio de comunicación de todo aviso, publicación, publicidad y mensaje que fomente la oferta sexual y la trata de personas con fines de explotación sexual.
- **Area:** prostitution and trafficking
- **Lobbies:** Afirmativo: ? 122. Negativo: ? 54. Abstain: ? 21
- Meaning: **Afirmativo** = a Yes vote approved banning advertising and messages in any media that promote sexual services or trafficking for sexual exploitation; **Negativo** = a No vote opposed banning advertising and messages in any media that promote sexual services or trafficking for sexual exploitation. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Prohibición en cualquier medio de comunicación de todo aviso, publicación, publicidad y mensaje que fomente la oferta '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Prohibición en cualquier medio de comunicación de todo aviso, publicación, publicida))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-acta-75` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-acta-75 --by 'Christopher Joyce'`

### 18. `dip-acta-357` : Régimen de Contrato de Trabajo. Modificación sobre prohibición y libertad de expresión.

- **Why first (15 points):** tier 1; meaning line ready.
- **When / result:** 2012-06-27; Diputados; AFIRMATIVO; Afirmativo 143, Negativo 8, Abstain 2
- **On:** Régimen de Contrato de Trabajo. Modificación sobre prohibición y libertad de expresión.
- **Area:** free speech and civil liberties
- **Lobbies:** Afirmativo: ? 143. Negativo: ? 8. Abstain: ? 2
- Meaning: **Afirmativo** = a Yes vote approved amending the Employment Contract Act on prohibition and freedom of expression, though the record does not say what is prohibited; **Negativo** = a No vote opposed amending the Employment Contract Act on prohibition and freedom of expression, though the record does not say what is prohibited. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Régimen de Contrato de Trabajo. Modificación sobre prohibición y libertad de expresión.'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Régimen de Contrato de Trabajo. Modificación sobre prohibición y libertad de expresi))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-acta-357` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-acta-357 --by 'Christopher Joyce'`

### 19. `dip-vot-4113` : OD 265 - Ley de Promoción Acceso al Empleo Formal para Pers Travestis, Transexuales y TransgENERO

- **Why first (13 points):** tier 1; split Pro (11 against their group).
- **When / result:** 2021-06-11; Diputados; AFIRMATIVO; Afirmativo 207, Negativo 11, Abstain 7
- **On:** OD 265 - Ley de Promoción Acceso al Empleo Formal para Pers Travestis, Transexuales y TransgENERO
- **Area:** sex-based rights
- **Lobbies:** Afirmativo: Frente De Todos 114, Unión Cívica Radical 41, Pro 18, Coalicion Civica 10, Cordoba Federal 4, Consenso Federal 3, Frente De La Concordia Misionero 3, Justicialista 2, Izquierda Socialista - Frente de Izquierda 2, Unidad y Equidad Federal 2, Acción Federal 2, Frente Cívico y Social de Cat
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording (': OD 265 - Ley de Promoción Acceso al Empleo Formal para Pers Travestis, Transexuales y TransgENERO'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': OD 265 - Ley de Promoción Acceso al Empleo Formal para Pers Travestis, Transexuales ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-vot-4113` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-vot-4113 --by 'Christopher Joyce'`

### 20. `sen-acta-630` EN PARTICULAR: PROYECTO DE LEY EN REVISION GARANTIZANDO EL ACCESO INTEGRAL A LOS PROCEDIMIENTOS Y TECNICAS MEDICO ASISTENCIALES DE REPRODUCC

- **Why first (13 points):** amendment-level (lower); tier 1; contested: 26-37; split FRENTE CÍVICO Y SOCIAL DE CATAMARCA, JUSTICIALISTA SAN LUIS (2 against their group); meaning line quotes the source.
- **When / result:** 2013-04-24; Senado; NEGATIVO; Afirmativo 26, Negativo 37
- **On:** PROYECTO DE LEY EN REVISION GARANTIZANDO EL ACCESO INTEGRAL A LOS PROCEDIMIENTOS Y TECNICAS MEDICO ASISTENCIALES DE REPRODUCCION MEDICAMENTE ASISTIDA .
- **Area:** surrogacy and embryology
- **Lobbies:** Afirmativo: UCR - UNIÓN CÍVICA RADICAL 12, FRENTE CIVICO DE LA PROVINCIA DE CORDOBA 2, SANTA FE FEDERAL 1, JUSTICIALISTA 8 DE OCTUBRE 1, FRENTE CÍVICO Y SOCIAL DE CATAMARCA 1, PRODUCCIÓN Y TRABAJO 1, JUSTICIALISTA SAN LUIS 1, ALIANZA COALICIÓN CÍVICA 1, PROYECTO BUENOS AIRES FEDERAL 1, MOVIMIENTO PO
- Meaning: **Afirmativo** = to approve the text “PROYECTO DE LEY EN REVISION GARANTIZANDO EL ACCESO INTEGRAL A LOS PROCEDIMIENTOS Y…” in its articles (after its approval in general); **Negativo** = against approving those articles. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('EN PARTICULAR: PROYECTO DE LEY EN REVISION GARANTIZANDO EL ACCESO INTEGRAL A LOS PROCEDIMIENTOS Y TECNICAS MEDICO ASISTE'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('EN PARTICULAR: PROYECTO DE LEY EN REVISION GARANTIZANDO EL ACCESO INTEGRAL A LOS PROCEDIMIENTOS Y TE))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sen-acta-630` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm sen-acta-630 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (4 waiting): #1 `sen-acta-361` 2018-08-08, 78 pts; #2 `sen-acta-1260` 2020-12-29, 74 pts; #16 `dip-vot-3805` 2018-06-14, 23 pts
- **assisted dying** (1 waiting): #35 `dip-vot-397` 2011-12-01, 0 pts
- **sex-based rights** (8 waiting): #6 `sen-acta-1304` 2021-06-24, 36 pts; #9 `sen-acta-1116` 2019-07-17, 33 pts; #10 `sen-acta-406` 2018-12-19, 33 pts
- **parental rights and education** (8 waiting): #8 `sen-acta-1205` 2020-09-03, 33 pts; #9 `sen-acta-1116` 2019-07-17, 33 pts; #12 `sen-acta-226` 2017-05-31, 33 pts
- **free speech and civil liberties** (5 waiting): #8 `sen-acta-1205` 2020-09-03, 33 pts; #13 `sen-acta-711` 2013-11-13, 33 pts; #14 `sen-acta-722` 2013-11-13, 33 pts
- **religious freedom** (1 waiting): #7 `dip-vot-3932` 2019-11-20, 36 pts
- **surrogacy and embryology** (15 waiting): #4 `dip-vot-3817` 2018-07-04, 40 pts; #5 `sen-acta-628` 2013-04-24, 40 pts; #11 `sen-acta-348` 2018-05-30, 33 pts
- **prostitution and trafficking** (12 waiting): #3 `sen-acta-390` 2018-08-22, 48 pts; #8 `sen-acta-1205` 2020-09-03, 33 pts; #13 `sen-acta-711` 2013-11-13, 33 pts
- **organ donation** (2 waiting): #4 `dip-vot-3817` 2018-07-04, 40 pts; #11 `sen-acta-348` 2018-05-30, 33 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

