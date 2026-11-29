# Guatemala 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-11-29, by rules, no AI call. **This list confirms nothing.** It ranks the 5 readings waiting in `config/gt_stance.yaml` (0 proposed, 0 procedural, 5 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-gt-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

## Top 5

### 1. `gt-49415` APROBACIÓN DE MOCIÓN PRIVILEGIADA DISPENSA DE DICTÁMEN Y URGENCIA NACIONAL 6607

- **Why first (20 points):** watched bill 6607.
- **When / result:** 2025-08-12; congreso; A favor 114, En contra 24
- **Area:** religious freedom
- **Lobbies:** A favor: VAMOS 36, UNE 17, CABAL 13, INDEPENDIENTE 11, VALOR 8, TODOS 6, VIVA 6, CREO 3, BIEN 3, VOS 2, VICTORIA 2, AZUL 2, PU 1, NOSOTROS 1, CAMBIO 1, ELEFANTE 1, ? 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('APROBACIÓN DE MOCIÓN PRIVILEGIADA DISPENSA DE DICTÁMEN Y URGENCIA NACIONAL 6607'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('APROBACIÓN DE MOCIÓN PRIVILEGIADA DISPENSA DE DICTÁMEN Y URGENCIA NACIONAL 6607'): rea))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-49415` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-49415 --by 'Christopher Joyce'`

### 2. `gt-49416` APROBACIÓN EN ÚNICO DEBATE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA 6607

- **Why first (20 points):** watched bill 6607.
- **When / result:** 2025-08-12; congreso; A favor 111, En contra 27
- **Area:** religious freedom
- **Lobbies:** A favor: VAMOS 35, UNE 17, CABAL 11, INDEPENDIENTE 11, VALOR 8, TODOS 6, VIVA 6, CREO 3, BIEN 3, VOS 2, VICTORIA 2, AZUL 2, PU 1, NOSOTROS 1, CAMBIO 1, ELEFANTE 1, ? 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('APROBACIÓN EN ÚNICO DEBATE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA 6607'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('APROBACIÓN EN ÚNICO DEBATE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA 6))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-49416` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-49416 --by 'Christopher Joyce'`

### 3. `gt-49419` APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 6607

- **Why first (20 points):** watched bill 6607.
- **When / result:** 2025-08-12; congreso; A favor 109, En contra 31
- **Area:** religious freedom
- **Lobbies:** A favor: VAMOS 33, UNE 19, CABAL 12, INDEPENDIENTE 9, VALOR 8, TODOS 6, VIVA 6, BIEN 3, ELEFANTE 2, VICTORIA 2, CREO 2, AZUL 2, PU 1, NOSOTROS 1, VOS 1, CAMBIO 1, ? 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 6607'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-49419` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-49419 --by 'Christopher Joyce'`

### 4. `gt-49417` APROBACIÓN DEL TÍTULO I QUE CONTIENE LOS CAPÍTULOS I Y II Y LOS ARTÍCULOS DEL 1 AL 4 INCLUSIVE CON LA ENMIENDA INCORPORADA DEL PROYECTO DE D

- **Why first (13 points):** amendment-level (lower); watched bill 6607; meaning line quotes the source.
- **When / result:** 2025-08-12; congreso; A favor 112, En contra 29
- **Area:** religious freedom
- **Lobbies:** A favor: VAMOS 35, UNE 19, CABAL 12, INDEPENDIENTE 10, VALOR 8, TODOS 6, VIVA 6, ELEFANTE 2, VOS 2, VICTORIA 2, CREO 2, AZUL 2, BIEN 2, PU 1, NOSOTROS 1, WINAQ-URNG- MAIZ 1, CAMBIO 1
- Meaning: **A favor** = to adopt the amendment or part put to the vote (“APROBACIÓN DEL TÍTULO I QUE CONTIENE LOS CAPÍTULOS I Y II Y LOS…”) on 6607 (Day of the Bible, first Saturday of August (plenary 12 August 2025; voted on in the X legislature)); **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('APROBACIÓN DEL TÍTULO I QUE CONTIENE LOS CAPÍTULOS I Y II Y LOS ARTÍCULOS DEL 1 AL 4 INCLUSIVE CON LA ENMIENDA INCORPORA'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('APROBACIÓN DEL TÍTULO I QUE CONTIENE LOS CAPÍTULOS I Y II Y LOS ARTÍCULOS DEL 1 AL 4 INCLUSIVE CON L))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-49417` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-49417 --by 'Christopher Joyce'`

### 5. `gt-49418` APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 4 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 6607

- **Why first (13 points):** amendment-level (lower); watched bill 6607; meaning line quotes the source.
- **When / result:** 2025-08-12; congreso; A favor 114, En contra 26
- **Area:** religious freedom
- **Lobbies:** A favor: VAMOS 36, UNE 18, CABAL 12, INDEPENDIENTE 11, VALOR 8, TODOS 6, VIVA 6, CREO 3, BIEN 3, ELEFANTE 2, VOS 2, VICTORIA 2, AZUL 2, PU 1, NOSOTROS 1, CAMBIO 1
- Meaning: **A favor** = to adopt the amendment or part put to the vote (“APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 4 DEL…”) on 6607 (Day of the Bible, first Saturday of August (plenary 12 August 2025; voted on in the X legislature)); **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 4 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 4 DEL PROYECTO DE DECRETO QUE DISPONE APRO))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `gt-49418` in config/gt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc gt --confirm gt-49418 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **religious freedom** (5 waiting): #1 `gt-49415` 2025-08-12, 20 pts; #2 `gt-49416` 2025-08-12, 20 pts; #3 `gt-49419` 2025-08-12, 20 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

