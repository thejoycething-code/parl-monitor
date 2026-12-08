# Guatemala 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-08, by rules, no AI call. **This list confirms nothing.** It ranks the 21 readings waiting in `config/gt_stance.yaml` (2 proposed, 0 procedural, 19 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-gt-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc gt --confirm gt-34613 gt-34598 --by 'Christopher Joyce'

## Top 20

### 1. `gt-34613` APROBACIÓN DE LA REDACCIÓN FINAL CON EL FONDO DE REVISIÓN INCORPORADO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272

- **Why first (80 points):** a vote on the whole text; the last such vote on its bill; watched bill 5272; values proposed: one tick to sign; meaning line ready.
- **When / result:** 2022-03-08; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = to pass 5272 (Ley para la Protección de la Vida y la Familia) as a whole; **En contra** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** A favor +2, En contra -2
  - Voted A favor on 5272 (Ley para la Protección de la Vida y la Familia): for passing it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (no recorded tally)
- **Sign:** `python3 tools/country_5ca.py --cc gt --confirm gt-34613 --by 'Christopher Joyce'`

### 2. `gt-34598` APROBACIÓN EN TERCER DEBATE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272

- **Why first (70 points):** a vote on the whole text; watched bill 5272; values proposed: one tick to sign; meaning line ready.
- **When / result:** 2022-03-08; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = to pass 5272 (Ley para la Protección de la Vida y la Familia) as a whole; **En contra** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** A favor +2, En contra -2
  - Voted A favor on 5272 (Ley para la Protección de la Vida y la Familia): for passing it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (no recorded tally)
- **Sign:** `python3 tools/country_5ca.py --cc gt --confirm gt-34598 --by 'Christopher Joyce'`

### 3. `gt-49415` APROBACIÓN DE MOCIÓN PRIVILEGIADA DISPENSA DE DICTÁMEN Y URGENCIA NACIONAL 6607

- **Why first (30 points):** watched bill 6607; meaning line ready.
- **When / result:** 2025-08-12; congreso; A favor 114, En contra 24
- **Area:** religious freedom
- **Lobbies:** A favor: VAMOS 36, UNE 17, CABAL 13, INDEPENDIENTE 11, VALOR 8, TODOS 6, VIVA 6, CREO 3, BIEN 3, VOS 2, VICTORIA 2, AZUL 2, PU 1, NOSOTROS 1, CAMBIO 1, ELEFANTE 1, ? 1
- Meaning: **A favor** = a favor voted to approve the motion skipping committee review and giving urgent passage to bill 6607 on the Day of the Bible; **En contra** = en contra voted against the motion skipping committee review and giving urgent passage to bill 6607 on the Day of the Bible. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('APROBACIÓN DE MOCIÓN PRIVILEGIADA DISPENSA DE DICTÁMEN Y URGENCIA NACIONAL 6607'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('APROBACIÓN DE MOCIÓN PRIVILEGIADA DISPENSA DE DICTÁMEN Y URGENCIA NACIONAL 6607'): rea))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-49415` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-49415 --by 'Christopher Joyce'`

### 4. `gt-49416` APROBACIÓN EN ÚNICO DEBATE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA 6607

- **Why first (30 points):** watched bill 6607; meaning line ready.
- **When / result:** 2025-08-12; congreso; A favor 111, En contra 27
- **Area:** religious freedom
- **Lobbies:** A favor: VAMOS 35, UNE 17, CABAL 11, INDEPENDIENTE 11, VALOR 8, TODOS 6, VIVA 6, CREO 3, BIEN 3, VOS 2, VICTORIA 2, AZUL 2, PU 1, NOSOTROS 1, CAMBIO 1, ELEFANTE 1, ? 1
- Meaning: **A favor** = a favor voted to pass bill 6607, the Day of the Bible bill, in a single debate; **En contra** = en contra voted against passing bill 6607, the Day of the Bible bill, in a single debate. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('APROBACIÓN EN ÚNICO DEBATE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA 6607'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('APROBACIÓN EN ÚNICO DEBATE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA 6))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-49416` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-49416 --by 'Christopher Joyce'`

### 5. `gt-49419` APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 6607

- **Why first (30 points):** watched bill 6607; meaning line ready.
- **When / result:** 2025-08-12; congreso; A favor 109, En contra 31
- **Area:** religious freedom
- **Lobbies:** A favor: VAMOS 33, UNE 19, CABAL 12, INDEPENDIENTE 9, VALOR 8, TODOS 6, VIVA 6, BIEN 3, ELEFANTE 2, VICTORIA 2, CREO 2, AZUL 2, PU 1, NOSOTROS 1, VOS 1, CAMBIO 1, ? 1
- Meaning: **A favor** = a favor approved the preamble, the decree's opening statement of reasons, for bill 6607 on the Day of the Bible; **En contra** = en contra rejected the preamble, the decree's opening statement of reasons, for bill 6607 on the Day of the Bible. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 6607'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-49419` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-49419 --by 'Christopher Joyce'`

### 6. `gt-34599` APROBACIÓN DEL CAPÍTULO I QUE CONTIENE LOS ARTÍCULOS DEL 1 AL 2 INCLUSIVE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5

- **Why first (25 points):** watched bill 5272; meaning line ready.
- **When / result:** 2022-03-08; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = a favor approved chapter I, articles 1 and 2, of the Law for the Protection of Life and the Family, initiative 5272; **En contra** = en contra voted against chapter I, articles 1 and 2, of the Law for the Protection of Life and the Family, initiative 5272. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('APROBACIÓN DEL CAPÍTULO I QUE CONTIENE LOS ARTÍCULOS DEL 1 AL 2 INCLUSIVE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('APROBACIÓN DEL CAPÍTULO I QUE CONTIENE LOS ARTÍCULOS DEL 1 AL 2 INCLUSIVE DEL PROYECTO))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-34599` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-34599 --by 'Christopher Joyce'`

### 7. `gt-34607` APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272

- **Why first (25 points):** watched bill 5272; meaning line ready.
- **When / result:** 2022-03-08; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = a favor approved the preamble, the decree's opening statement of reasons, for the Law for the Protection of Life and the Family, initiative 5272; **En contra** = en contra rejected the preamble, the decree's opening statement of reasons, for the Law for the Protection of Life and the Family, initiative 5272. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-34607` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-34607 --by 'Christopher Joyce'`

### 8. `gt-34611` APROBACIÓN DE MOCIÓN DE REVISIÓN 5272

- **Why first (25 points):** watched bill 5272; meaning line ready.
- **When / result:** 2022-03-08; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = a favor approved a motion to review bill 5272, the Law for the Protection of Life and the Family; **En contra** = en contra rejected a motion to review bill 5272, the Law for the Protection of Life and the Family. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('APROBACIÓN DE MOCIÓN DE REVISIÓN 5272'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('APROBACIÓN DE MOCIÓN DE REVISIÓN 5272'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-34611` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-34611 --by 'Christopher Joyce'`

### 9. `gt-34612` APROBACIÓN DE FONDO DE REVISIÓN DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272

- **Why first (25 points):** watched bill 5272; meaning line ready.
- **When / result:** 2022-03-08; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = a favor approved the substantive review of the decree adopting the Law for the Protection of Life and the Family, initiative 5272; **En contra** = en contra rejected the substantive review of the decree adopting the Law for the Protection of Life and the Family, initiative 5272. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('APROBACIÓN DE FONDO DE REVISIÓN DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('APROBACIÓN DE FONDO DE REVISIÓN DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIAT))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-34612` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-34612 --by 'Christopher Joyce'`

### 10. `gt-9271` APROBACIÓN DE MOCIÓN PRIVILEGIADA (RETIRO DE DISCUSIÓN DE LA INICIATIVA 5272)

- **Why first (25 points):** watched bill 5272; meaning line ready.
- **When / result:** 2018-02-20; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = a Yes vote approved a privileged motion to withdraw initiative 5272 from discussion in Congress; **En contra** = a No vote opposed the privileged motion to withdraw initiative 5272 from discussion in Congress. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('APROBACIÓN DE MOCIÓN PRIVILEGIADA (RETIRO DE DISCUSIÓN DE LA INICIATIVA 5272)'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('APROBACIÓN DE MOCIÓN PRIVILEGIADA (RETIRO DE DISCUSIÓN DE LA INICIATIVA 5272)'): read ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-9271` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-9271 --by 'Christopher Joyce'`

### 11. `gt-49417` APROBACIÓN DEL TÍTULO I QUE CONTIENE LOS CAPÍTULOS I Y II Y LOS ARTÍCULOS DEL 1 AL 4 INCLUSIVE CON LA ENMIENDA INCORPORADA DEL PROYECTO DE D

- **Why first (20 points):** amendment-level (lower); watched bill 6607; meaning line ready.
- **When / result:** 2025-08-12; congreso; A favor 112, En contra 29
- **Area:** religious freedom
- **Lobbies:** A favor: VAMOS 35, UNE 19, CABAL 12, INDEPENDIENTE 10, VALOR 8, TODOS 6, VIVA 6, ELEFANTE 2, VOS 2, VICTORIA 2, CREO 2, AZUL 2, BIEN 2, PU 1, NOSOTROS 1, WINAQ-URNG- MAIZ 1, CAMBIO 1
- Meaning: **A favor** = approving Title I and articles 1 to 4 of bill 6607, the Day of the Bible bill, with its incorporated amendment; **En contra** = rejecting Title I and articles 1 to 4 of bill 6607, the Day of the Bible bill, with the amendment included. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('APROBACIÓN DEL TÍTULO I QUE CONTIENE LOS CAPÍTULOS I Y II Y LOS ARTÍCULOS DEL 1 AL 4 INCLUSIVE CON LA ENMIENDA INCORPORA'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('APROBACIÓN DEL TÍTULO I QUE CONTIENE LOS CAPÍTULOS I Y II Y LOS ARTÍCULOS DEL 1 AL 4 INCLUSIVE CON L))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-49417` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-49417 --by 'Christopher Joyce'`

### 12. `gt-49418` APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 4 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 6607

- **Why first (20 points):** amendment-level (lower); watched bill 6607; meaning line ready.
- **When / result:** 2025-08-12; congreso; A favor 114, En contra 26
- **Area:** religious freedom
- **Lobbies:** A favor: VAMOS 36, UNE 18, CABAL 12, INDEPENDIENTE 11, VALOR 8, TODOS 6, VIVA 6, CREO 3, BIEN 3, ELEFANTE 2, VOS 2, VICTORIA 2, AZUL 2, PU 1, NOSOTROS 1, CAMBIO 1
- Meaning: **A favor** = replacing article 4 of bill 6607, the Day of the Bible bill, in full with the amendment's new wording; **En contra** = keeping article 4 of bill 6607 as originally drafted, rather than the replacement wording. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 4 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 4 DEL PROYECTO DE DECRETO QUE DISPONE APRO))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-49418` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-49418 --by 'Christopher Joyce'`

### 13. `gt-34600` APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 10 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272

- **Why first (15 points):** amendment-level (lower); watched bill 5272; meaning line ready.
- **When / result:** 2022-03-08; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = a Yes vote backed adopting a partial replacement of article 10 of bill 5272, the Protection of Life and Family Act; **En contra** = a No vote opposed that partial replacement of article 10, leaving the article's existing text unchanged. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 10 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA '): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 10 DEL PROYECTO DE DECRETO QUE DISPONE AP))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-34600` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-34600 --by 'Christopher Joyce'`

### 14. `gt-34601` APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 12 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272

- **Why first (15 points):** amendment-level (lower); watched bill 5272; meaning line ready.
- **When / result:** 2022-03-08; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = a Yes vote backed adopting a partial replacement of article 12 of bill 5272, the Protection of Life and Family Act; **En contra** = a No vote opposed that partial replacement of article 12, leaving the article's existing text unchanged. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 12 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA '): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 12 DEL PROYECTO DE DECRETO QUE DISPONE AP))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-34601` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-34601 --by 'Christopher Joyce'`

### 15. `gt-34602` APROBACIÓN DEL CAPÍTULO II QUE CONTIENE LOS ARTÍCULOS DEL 3 AL 13 INCLUSIVE CON LAS ENMIENDAS INCORPORADAS DEL PROYECTO DE DECRETO QUE DISPO

- **Why first (15 points):** amendment-level (lower); watched bill 5272; meaning line ready.
- **When / result:** 2022-03-08; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = a Yes voted to approve articles 3 to 13 of the Life and Family Protection bill, with the amendments already included, as part of the bill's text; **En contra** = a No voted against approving that chapter, leaving articles 3 to 13 of the Life and Family Protection bill without this approval. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('APROBACIÓN DEL CAPÍTULO II QUE CONTIENE LOS ARTÍCULOS DEL 3 AL 13 INCLUSIVE CON LAS ENMIENDAS INCORPORADAS DEL PROYECTO '): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('APROBACIÓN DEL CAPÍTULO II QUE CONTIENE LOS ARTÍCULOS DEL 3 AL 13 INCLUSIVE CON LAS ENMIENDAS INCORP))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-34602` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-34602 --by 'Christopher Joyce'`

### 16. `gt-34603` APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 15 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272

- **Why first (15 points):** amendment-level (lower); watched bill 5272; meaning line ready.
- **When / result:** 2022-03-08; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = a Yes voted to adopt a partial replacement amendment to article 15 of the Life and Family Protection bill, changing part of that article's wording; **En contra** = a No voted against that amendment, so the replaced part of article 15 kept its original wording. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 15 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA '): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 15 DEL PROYECTO DE DECRETO QUE DISPONE AP))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-34603` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-34603 --by 'Christopher Joyce'`

### 17. `gt-34604` APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 18 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272

- **Why first (15 points):** amendment-level (lower); watched bill 5272; meaning line ready.
- **When / result:** 2022-03-08; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = a Yes voted to adopt a partial replacement amendment to article 18 of the Life and Family Protection bill, changing part of that article's wording; **En contra** = a No voted against that amendment, so the replaced part of article 18 kept its original wording. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 18 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA '): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 18 DEL PROYECTO DE DECRETO QUE DISPONE AP))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-34604` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-34604 --by 'Christopher Joyce'`

### 18. `gt-34605` APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 19 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272

- **Why first (15 points):** amendment-level (lower); watched bill 5272; meaning line ready.
- **When / result:** 2022-03-08; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = a Yes voted to adopt a partial replacement amendment to article 19 of the Life and Family Protection bill, changing part of that article's wording; **En contra** = a No voted against that amendment, so the replaced part of article 19 kept its original wording. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 19 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA '): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 19 DEL PROYECTO DE DECRETO QUE DISPONE AP))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-34605` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-34605 --by 'Christopher Joyce'`

### 19. `gt-34606` APROBACIÓN DEL CAPÍTULO III QUE CONTIENE LOS ARTÍCULOS DEL 14 AL 21 INCLUSIVE CON LAS ENMIENDAS INCORPORADAS DEL PROYECTO DE DECRETO QUE DIS

- **Why first (15 points):** amendment-level (lower); watched bill 5272; meaning line ready.
- **When / result:** 2022-03-08; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = a Yes voted to approve articles 14 to 21 of the Life and Family Protection bill, with the amendments already included, as part of the bill's text; **En contra** = a No voted against approving that chapter, leaving articles 14 to 21 of the Life and Family Protection bill without this approval. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('APROBACIÓN DEL CAPÍTULO III QUE CONTIENE LOS ARTÍCULOS DEL 14 AL 21 INCLUSIVE CON LAS ENMIENDAS INCORPORADAS DEL PROYECT'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('APROBACIÓN DEL CAPÍTULO III QUE CONTIENE LOS ARTÍCULOS DEL 14 AL 21 INCLUSIVE CON LAS ENMIENDAS INCO))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-34606` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-34606 --by 'Christopher Joyce'`

### 20. `gt-34609` APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 14 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272

- **Why first (15 points):** amendment-level (lower); watched bill 5272; meaning line ready.
- **When / result:** 2022-03-08; congreso
- **Area:** abortion, sex-based rights, parental rights and education, marriage and family
- Meaning: **A favor** = a Yes voted to adopt an amendment replacing article 14 of the Life and Family Protection bill in full with new wording; **En contra** = a No voted against that amendment, so article 14 of the Life and Family Protection bill kept its original text. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 14 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA D'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 14 DEL PROYECTO DE DECRETO QUE DISPONE APR))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-34609` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-34609 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (16 waiting): #1 `gt-34613` 2022-03-08, 80 pts; #2 `gt-34598` 2022-03-08, 70 pts; #6 `gt-34599` 2022-03-08, 25 pts
- **sex-based rights** (16 waiting): #1 `gt-34613` 2022-03-08, 80 pts; #2 `gt-34598` 2022-03-08, 70 pts; #6 `gt-34599` 2022-03-08, 25 pts
- **parental rights and education** (16 waiting): #1 `gt-34613` 2022-03-08, 80 pts; #2 `gt-34598` 2022-03-08, 70 pts; #6 `gt-34599` 2022-03-08, 25 pts
- **religious freedom** (5 waiting): #3 `gt-49415` 2025-08-12, 30 pts; #4 `gt-49416` 2025-08-12, 30 pts; #5 `gt-49419` 2025-08-12, 30 pts
- **marriage and family** (16 waiting): #1 `gt-34613` 2022-03-08, 80 pts; #2 `gt-34598` 2022-03-08, 70 pts; #6 `gt-34599` 2022-03-08, 25 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

