# Argentina 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-06, by rules, no AI call. **This list confirms nothing.** It ranks the 19 readings waiting in `config/ar_stance.yaml` (0 proposed, 3 procedural, 16 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-ar-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc ar --confirm dip-vot-3805 dip-vot-3308 dip-vot-3678 --by 'Christopher Joyce'

## Top 19

### 1. `dip-vot-3817` : Expediente 039-S-2018 - Votación en General y Particular. - Modificación de la ley 24193 - Trasplantes de órganos y materiales anatómicos 

- **Why first (40 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (193-0, lower); meaning line ready.
- **When / result:** 2018-07-04; Diputados; AFIRMATIVO; Afirmativo 197
- **On:** Expediente 039-S-2018 - Votación en General y Particular. - Modificación de la ley 24193 - Trasplantes de órganos y materiales anatómicos -, respecto de la obtención y preservación de las células madr
- **Area:** surrogacy and embryology, organ donation
- **Lobbies:** Afirmativo: Frente para la Victoria - PJ 47, PRO 46, Unión Cívica Radical 36, Federal Unidos por una Nueva Argentina 15, Justicialista 13, Coalición Cívica 7, Frente de la Concordia Misionero 4, Unidad Justicialista 3, Córdoba Federal 3, Peronismo para la Victoria 2, Frente Cívico por Santiago 2, Ev
- Meaning: **Afirmativo** = a Yes vote approved, in general, the bill amending the organ transplant law on stem cell collection and storage and the functions of INCUCAI; **Negativo** = a No vote opposed approving that bill in general, on its broad terms before the articles are considered. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for dip/39-S-2018: CitizenGO's position on 'Expediente 039-S-2018 - Votación en General y Particular. - Modificación de la ley 24193 - Trasplantes de órganos y materiales anatómico
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for dip/39-S-2018: CitizenGO's position on 'Expediente 039-S))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-vot-3817` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-vot-3817 --by 'Christopher Joyce'`

### 2. `dip-vot-3805` : Interrupción voluntaria del embarazo. Régimen. Dictamen de Mayoría. Expediente 230-D-2018 y otros. Orden del Día 155.

- **Why first (23 points):** procedural (lower); tier 1; close: 125-120; split Coalición Cívica, Federal Unidos por una Nueva Argentina, Frente para la Victoria - PJ, Justicialista and 2 more (57 against their group); meaning line quotes the source.
- **When / result:** 2018-06-14; Diputados; AFIRMATIVO; Afirmativo 125, Negativo 120, Abstain 1
- **On:** Interrupción voluntaria del embarazo. Régimen. Dictamen de Mayoría. Expediente 230-D-2018 y otros. Orden del Día 155.
- **Area:** abortion
- **Lobbies:** Afirmativo: Frente para la Victoria - PJ 52, Unión Cívica Radical 24, PRO 16, Federal Unidos por una Nueva Argentina 8, Justicialista 7, Peronismo para la Victoria 4, Evolución Radical 3, PTS - Frente de Izquierda 2, Frente de la Concordia Misionero 2, Frente Cívico por Santiago 1, Libres del Sur 1,
- Meaning: **Afirmativo** = to change the order of business to take the text “Interrupción voluntaria del embarazo. Régimen. Dictamen de Mayoría. Expediente 230-D-2018…”; **Negativo** = against that change to the order of business. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (: Interrupción voluntaria del embarazo. Régimen. Dictamen de Mayoría. Expediente 230-D-2018 y otros. Orden del Día 155.): it decides the timetable o)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc ar --confirm dip-vot-3805 --by 'Christopher Joyce'`

### 3. `dip-acta-75` : Prohibición en cualquier medio de comunicación de todo aviso, publicación, publicidad y mensaje que fomente la oferta sexual y la trata de

- **Why first (15 points):** tier 1; meaning line ready.
- **When / result:** 2014-11-13; Diputados; AFIRMATIVO; Afirmativo 122, Negativo 54, Abstain 21
- **On:** Prohibición en cualquier medio de comunicación de todo aviso, publicación, publicidad y mensaje que fomente la oferta sexual y la trata de personas con fines de explotación sexual.
- **Area:** prostitution and trafficking
- **Lobbies:** Afirmativo: ? 122. Negativo: ? 54. Abstain: ? 21
- Meaning: **Afirmativo** = a Yes vote approved banning advertising and messages in any media that promote sexual services or trafficking for sexual exploitation; **Negativo** = a No vote opposed banning advertising and messages in any media that promote sexual services or trafficking for sexual exploitation. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Prohibición en cualquier medio de comunicación de todo aviso, publicación, publicidad y mensaje que fomente la oferta '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Prohibición en cualquier medio de comunicación de todo aviso, publicación, publicida))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-acta-75` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-acta-75 --by 'Christopher Joyce'`

### 4. `dip-acta-357` : Régimen de Contrato de Trabajo. Modificación sobre prohibición y libertad de expresión.

- **Why first (15 points):** tier 1; meaning line ready.
- **When / result:** 2012-06-27; Diputados; AFIRMATIVO; Afirmativo 143, Negativo 8, Abstain 2
- **On:** Régimen de Contrato de Trabajo. Modificación sobre prohibición y libertad de expresión.
- **Area:** free speech and civil liberties
- **Lobbies:** Afirmativo: ? 143. Negativo: ? 8. Abstain: ? 2
- Meaning: **Afirmativo** = a Yes vote approved amending the Employment Contract Act on prohibition and freedom of expression, though the record does not say what is prohibited; **Negativo** = a No vote opposed amending the Employment Contract Act on prohibition and freedom of expression, though the record does not say what is prohibited. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Régimen de Contrato de Trabajo. Modificación sobre prohibición y libertad de expresión.'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Régimen de Contrato de Trabajo. Modificación sobre prohibición y libertad de expresi))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-acta-357` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-acta-357 --by 'Christopher Joyce'`

### 5. `dip-acta-67` : Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) y la protección del 

- **Why first (5 points):** tier 1.
- **When / result:** 2014-11-12; Diputados; AFIRMATIVO; Afirmativo 204, Negativo 11, Abstain 6
- **On:** Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) y la protección del Embrión no implantado.
- **Area:** surrogacy and embryology
- **Lobbies:** Afirmativo: ? 204. Negativo: ? 11. Abstain: ? 6
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Re))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-acta-67` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-acta-67 --by 'Christopher Joyce'`

### 6. `dip-acta-68` : Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) y la protección del 

- **Why first (5 points):** tier 1.
- **When / result:** 2014-11-12; Diputados; AFIRMATIVO; Afirmativo 183, Negativo 34, Abstain 8
- **On:** Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) y la protección del Embrión no implantado.
- **Area:** surrogacy and embryology
- **Lobbies:** Afirmativo: ? 183. Negativo: ? 34. Abstain: ? 8
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Re))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-acta-68` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-acta-68 --by 'Christopher Joyce'`

### 7. `dip-acta-69` : Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) y la protección del 

- **Why first (5 points):** tier 1.
- **When / result:** 2014-11-12; Diputados; AFIRMATIVO; Afirmativo 149, Negativo 54, Abstain 19
- **On:** Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) y la protección del Embrión no implantado.
- **Area:** surrogacy and embryology
- **Lobbies:** Afirmativo: ? 149. Negativo: ? 54. Abstain: ? 19
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Re))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-acta-69` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-acta-69 --by 'Christopher Joyce'`

### 8. `dip-acta-70` : Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) y la protección del 

- **Why first (5 points):** tier 1.
- **When / result:** 2014-11-12; Diputados; AFIRMATIVO; Afirmativo 176, Negativo 37, Abstain 8
- **On:** Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) y la protección del Embrión no implantado.
- **Area:** surrogacy and embryology
- **Lobbies:** Afirmativo: ? 176. Negativo: ? 37. Abstain: ? 8
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Re))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-acta-70` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-acta-70 --by 'Christopher Joyce'`

### 9. `dip-vot-393` : Derecho a la Identidad de Género.

- **Why first (5 points):** tier 1.
- **When / result:** 2011-11-30; Diputados; AFIRMATIVO; Afirmativo 166, Negativo 17, Abstain 5
- **On:** Derecho a la Identidad de Género.
- **Area:** sex-based rights
- **Lobbies:** Afirmativo: Frente para la Victoria - PJ 49, Unión Cívica Radical 29, Coalición Cívica 18, Peronismo Federal 12, Partido Bloquista de San Juan 8, Partido Socialista 6, GEN 5, Unidad Popular 5, Unidos por una Nueva Argentina 4, Movimiento Popular Neuquino 3, Movimiento Proyecto Sur 3, Nucleo Unidad P
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Derecho a la Identidad de Género.'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Derecho a la Identidad de Género.'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-vot-393` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-vot-393 --by 'Christopher Joyce'`

### 10. `dip-vot-394` : Derecho a la Identidad de Género.

- **Why first (5 points):** tier 1.
- **When / result:** 2011-11-30; Diputados; AFIRMATIVO; Afirmativo 116, Negativo 50, Abstain 9
- **On:** Derecho a la Identidad de Género.
- **Area:** sex-based rights
- **Lobbies:** Afirmativo: Frente para la Victoria - PJ 35, Unión Cívica Radical 23, Coalición Cívica 12, Partido Socialista 6, GEN 5, Unidos por una Nueva Argentina 4, Unidad Popular 4, Movimiento Popular Neuquino 3, Peronismo Federal 3, Movimiento Proyecto Sur 3, Nucleo Unidad Peronista 2, De la Concertación 2, 
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Derecho a la Identidad de Género.'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Derecho a la Identidad de Género.'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-vot-394` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-vot-394 --by 'Christopher Joyce'`

### 11. `dip-vot-395` : Derecho a la Identidad de Género.

- **Why first (5 points):** tier 1.
- **When / result:** 2011-11-30; Diputados; AFIRMATIVO; Afirmativo 119, Negativo 39, Abstain 8
- **On:** Derecho a la Identidad de Género.
- **Area:** sex-based rights
- **Lobbies:** Afirmativo: Frente para la Victoria - PJ 42, Unión Cívica Radical 16, Coalición Cívica 12, Peronismo Federal 7, Partido Socialista 6, Unidad Popular 5, Unidos por una Nueva Argentina 4, Movimiento Popular Neuquino 3, GEN 3, Partido Bloquista de San Juan 3, Nucleo Unidad Peronista 2, De la Concertaci
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Derecho a la Identidad de Género.'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Derecho a la Identidad de Género.'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-vot-395` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-vot-395 --by 'Christopher Joyce'`

### 12. `dip-acta-4040` : Exp. 84-S-20. Programa Nacional de concientización del Grooming o ciberacoso contra niños, niñas y adolescentes.

- **Why first (0 points):** tier 1; near-unanimous (222-0, lower); meaning line ready.
- **When / result:** 2020-11-12; Diputados; AFIRMATIVO; Afirmativo 222
- **On:** Exp. 84-S-20. Programa Nacional de concientización del Grooming o ciberacoso contra niños, niñas y adolescentes.
- **Area:** parental rights and education, free speech and civil liberties, prostitution and trafficking
- **Lobbies:** Afirmativo: ? 222
- Meaning: **Afirmativo** = a Yes vote approved the bill creating a national programme to raise awareness of grooming and online harassment of children and adolescents; **Negativo** = a No vote opposed the bill creating a national programme to raise awareness of grooming and online harassment of children and adolescents. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Exp. 84-S-20. Programa Nacional de concientización del Grooming o ciberacoso contra niños, niñas y adolescentes.'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Exp. 84-S-20. Programa Nacional de concientización del Grooming o ciberacoso contra ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-acta-4040` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-acta-4040 --by 'Christopher Joyce'`

### 13. `dip-acta-61` : Régimen de Contrato de Trabajo. Modificación sobre uso de lenguaje no sexista.

- **Why first (0 points):** tier 1; near-unanimous (186-1, lower); meaning line ready.
- **When / result:** 2014-11-19; Diputados; AFIRMATIVO; Afirmativo 186, Negativo 1
- **On:** Régimen de Contrato de Trabajo. Modificación sobre uso de lenguaje no sexista.
- **Area:** sex-based rights
- **Lobbies:** Afirmativo: ? 186. Negativo: ? 1
- Meaning: **Afirmativo** = a Yes vote approved amending the Employment Contract Act so that it uses non-sexist language; **Negativo** = a No vote opposed amending the Employment Contract Act so that it uses non-sexist language. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Régimen de Contrato de Trabajo. Modificación sobre uso de lenguaje no sexista.'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Régimen de Contrato de Trabajo. Modificación sobre uso de lenguaje no sexista.'): re))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-acta-61` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-acta-61 --by 'Christopher Joyce'`

### 14. `dip-acta-319` : Medidas informativas y preventivas sobre la prohibición y las consecuencias de la explotación sexual de niños, niñas y adolescentes y la t

- **Why first (0 points):** tier 1; near-unanimous (196-0, lower); meaning line ready.
- **When / result:** 2012-11-14; Diputados; AFIRMATIVO; Afirmativo 196, Abstain 3
- **On:** Medidas informativas y preventivas sobre la prohibición y las consecuencias de la explotación sexual de niños, niñas y adolescentes y la trata de personas en el territorio de la República Argentina.
- **Area:** prostitution and trafficking
- **Lobbies:** Afirmativo: ? 196. Abstain: ? 3
- Meaning: **Afirmativo** = a Yes vote approved informational and preventive measures on the prohibition and consequences of child and adolescent sexual exploitation and human trafficking in Argentina; **Negativo** = a No vote opposed the informational and preventive measures on the prohibition and consequences of child and adolescent sexual exploitation and human trafficking in Argentina. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Medidas informativas y preventivas sobre la prohibición y las consecuencias de la explotación sexual de niños, niñas y'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Medidas informativas y preventivas sobre la prohibición y las consecuencias de la ex))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-acta-319` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-acta-319 --by 'Christopher Joyce'`

### 15. `dip-acta-353` : Reproducción Médicamente Asistida. Garantizar el acceso integral a los tratamientos médico asistenciales. Dictamen de Mayoría. Las Diputad

- **Why first (0 points):** tier 1; near-unanimous (167-0, lower); meaning line ready.
- **When / result:** 2012-06-27; Diputados; AFIRMATIVO; Afirmativo 167, Abstain 7
- **On:** Reproducción Médicamente Asistida. Garantizar el acceso integral a los tratamientos médico asistenciales. Dictamen de Mayoría. Las Diputadas PERIE, Julia; SEGARRA, Adela y BRAWER, Mara expresan su vot
- **Area:** surrogacy and embryology
- **Lobbies:** Afirmativo: ? 167. Abstain: ? 7
- Meaning: **Afirmativo** = a Yes vote approved the majority committee report guaranteeing comprehensive access to medical treatments for assisted reproduction; **Negativo** = a No vote opposed the majority committee report guaranteeing comprehensive access to medical treatments for assisted reproduction. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Reproducción Médicamente Asistida. Garantizar el acceso integral a los tratamientos médico asistenciales. Dictamen de '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Reproducción Médicamente Asistida. Garantizar el acceso integral a los tratamientos ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-acta-353` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-acta-353 --by 'Christopher Joyce'`

### 16. `dip-vot-397` : Ley 26.529 - derechos del paciente en su relación con los profesionales e instituciones de la salud-. Incorporación de la muerte digna. Di

- **Why first (0 points):** tier 1; near-unanimous (141-6, lower); meaning line ready.
- **When / result:** 2011-12-01; Diputados; AFIRMATIVO; Afirmativo 141, Negativo 6, Abstain 4
- **On:** Ley 26.529 - derechos del paciente en su relación con los profesionales e instituciones de la salud-. Incorporación de la muerte digna. Dictamen de Mayoría.
- **Area:** assisted dying
- **Lobbies:** Afirmativo: Frente para la Victoria - PJ 47, Unión Cívica Radical 19, Coalición Cívica 14, Peronismo Federal 10, Partido Bloquista de San Juan 8, Partido Socialista 6, GEN 5, Unidos por una Nueva Argentina 4, Unidad Popular 4, Peronista 3, Movimiento Popular Neuquino 3, Frente Cívico - Córdoba 3, Có
- Meaning: **Afirmativo** = a Yes vote approved adding provisions on dignified death to Patient Rights Act 26.529, as set out in the majority committee report; **Negativo** = a No vote opposed adding provisions on dignified death to Patient Rights Act 26.529, as set out in the majority committee report. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Ley 26.529 - derechos del paciente en su relación con los profesionales e instituciones de la salud-. Incorporación de'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Ley 26.529 - derechos del paciente en su relación con los profesionales e institucio))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-vot-397` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-vot-397 --by 'Christopher Joyce'`

### 17. `dip-vot-398` : Fertilización Asistida. Incorporar al programa médico obligatorio la infertilidad como enfermedad y su tratamiento.

- **Why first (0 points):** tier 1; near-unanimous (149-4, lower); meaning line ready.
- **When / result:** 2011-12-01; Diputados; AFIRMATIVO; Afirmativo 149, Negativo 4, Abstain 4
- **On:** Fertilización Asistida. Incorporar al programa médico obligatorio la infertilidad como enfermedad y su tratamiento.
- **Area:** surrogacy and embryology
- **Lobbies:** Afirmativo: Frente para la Victoria - PJ 45, Unión Cívica Radical 23, Coalición Cívica 16, Peronismo Federal 14, Partido Bloquista de San Juan 6, Unidad Popular 5, Partido Socialista 5, Unidos por una Nueva Argentina 4, GEN 4, Peronista 3, Movimiento Popular Neuquino 3, Frente Cívico - Córdoba 3, Fr
- Meaning: **Afirmativo** = a Yes vote approved adding infertility and its treatment to the compulsory medical programme as a recognised disease; **Negativo** = a No vote opposed adding infertility and its treatment to the compulsory medical programme as a recognised disease. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording (': Fertilización Asistida. Incorporar al programa médico obligatorio la infertilidad como enfermedad y su tratamiento.'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording (': Fertilización Asistida. Incorporar al programa médico obligatorio la infertilidad co))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-vot-398` in config/ar_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ar --confirm dip-vot-398 --by 'Christopher Joyce'`

### 18. `dip-vot-3308` : Expediente 0149-S-2015 - Orden del Día 912. Votación en General. Código Civil y Comercial de la Nación. Modificación sobre privación de re

- **Why first (-30 points):** procedural (lower); tier 1; near-unanimous (194-0, lower); meaning line ready.
- **When / result:** 2017-04-26; Diputados; AFIRMATIVO; Afirmativo 203, Abstain 1
- **On:** Expediente 0149-S-2015 - Orden del Día 912. Votación en General. Código Civil y Comercial de la Nación. Modificación sobre privación de responsabilidad parental. Dictamen de Mayoría.
- **Area:** parental rights and education
- **Lobbies:** Afirmativo: Frente para la Victoria - PJ 57, Unión PRO 33, Unión Cívica Radical 32, Federal Unidos por una Nueva Argentina 18, Justicialista 13, Peronismo para la Victoria 5, Unidos por una Nueva Argentina 5, Partido Socialista 4, Coalición Cívica 4, Compromiso Federal 3, Frente de la Concordia Misi
- Meaning: **Afirmativo** = yes meant approving in general the majority committee report's change to the Civil and Commercial Code on removing parental responsibility; **Negativo** = no meant opposing that change to the Civil and Commercial Code on removing parental responsibility in general. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (: Expediente 0149-S-2015 - Orden del Día 912. Votación en General. Código Civil y Comercial de la Nación. Modificación s): it decides the timetable )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc ar --confirm dip-vot-3308 --by 'Christopher Joyce'`

### 19. `dip-vot-3678` : Acuerdo entre la República Argentina y la República de Colombia para la prevención e investigación del delito de trata de personas y la as

- **Why first (-37 points):** procedural (lower); tier 1; near-unanimous (179-1, lower); meaning line quotes the source.
- **When / result:** 2017-11-08; Diputados; AFIRMATIVO; Afirmativo 179, Negativo 1, Abstain 3
- **On:** Acuerdo entre la República Argentina y la República de Colombia para la prevención e investigación del delito de trata de personas y la asistencia y protección de sus víctimas, suscripto en la ciudad
- **Area:** prostitution and trafficking
- **Lobbies:** Afirmativo: Unión Cívica Radical 34, Unión PRO 34, Frente para la Victoria - PJ 32, Federal Unidos por una Nueva Argentina 19, Justicialista 12, Unidos por una Nueva Argentina 6, Coalición Cívica 5, Frente Cívico por Santiago 4, Peronismo para la Victoria 4, Juntos por Argentina 3, Compromiso Federa
- Meaning: **Afirmativo** = to change the order of business to take the text “Acuerdo entre la República Argentina y la República de Colombia para la prevención e…”; **Negativo** = against that change to the order of business. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (: Acuerdo entre la República Argentina y la República de Colombia para la prevención e investigación del delito de trata): it decides the timetable )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc ar --confirm dip-vot-3678 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (1 waiting): #2 `dip-vot-3805` 2018-06-14, 23 pts
- **assisted dying** (1 waiting): #16 `dip-vot-397` 2011-12-01, 0 pts
- **sex-based rights** (4 waiting): #9 `dip-vot-393` 2011-11-30, 5 pts; #10 `dip-vot-394` 2011-11-30, 5 pts; #11 `dip-vot-395` 2011-11-30, 5 pts
- **parental rights and education** (2 waiting): #12 `dip-acta-4040` 2020-11-12, 0 pts; #18 `dip-vot-3308` 2017-04-26, -30 pts
- **free speech and civil liberties** (2 waiting): #4 `dip-acta-357` 2012-06-27, 15 pts; #12 `dip-acta-4040` 2020-11-12, 0 pts
- **surrogacy and embryology** (7 waiting): #1 `dip-vot-3817` 2018-07-04, 40 pts; #5 `dip-acta-67` 2014-11-12, 5 pts; #6 `dip-acta-68` 2014-11-12, 5 pts
- **prostitution and trafficking** (4 waiting): #3 `dip-acta-75` 2014-11-13, 15 pts; #12 `dip-acta-4040` 2020-11-12, 0 pts; #14 `dip-acta-319` 2012-11-14, 0 pts
- **organ donation** (1 waiting): #1 `dip-vot-3817` 2018-07-04, 40 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

