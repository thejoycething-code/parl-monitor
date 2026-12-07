# Colombia 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-06, by rules, no AI call. **This list confirms nothing.** It ranks the 4 readings waiting in `config/co_stance.yaml` (0 proposed, 0 procedural, 4 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-co-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher** (no country signer is named yet; replace the name with whoever signs). `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

## Top 4

### 1. `senado-2024-12-11-803ab64c03` Al informe de conciliación del Proyecto de Ley número 64 de 2023 Senado, 316 de 2023 Cámara por medio de la cual se permite el divorcio por 

- **Why first (30 points):** watched bill senado/2023/64; meaning line ready.
- **When / result:** 2024-12-11; Senado; Sí 55, No 10
- **On:** DIVORCIO POR MEDIO DE LA CUAL SE PERMITE EL DIVORCIO POR LA SOLA VOLUNTAD DE CUALQUIERA DE LOS DOS CONYUGES Y SE DICTAN OTRAS DISPOSICIONES
- **Area:** marriage and family
- **Lobbies:** Sí: ? 55. No: ? 10
- Meaning: **Sí** = a Yes approved the conciliation report on the bill allowing divorce by the sole will of either spouse; **No** = a No rejected the conciliation report on the bill allowing divorce by the sole will of either spouse. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Al informe de conciliación del Proyecto de Ley número 64 de 2023 Senado, 316 de 2023 Cámara por medio de la cual se perm'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Al informe de conciliación del Proyecto de Ley número 64 de 2023 Senado, 316 de 2023 C))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-2024-12-11-803ab64c03` in config/co_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc co --confirm senado-2024-12-11-803ab64c03 --by Christopher`

### 2. `senado-2023-11-22-66ac9c6d57` Proyecto de Ley número 064 de 2023 Senado

- **Why first (25 points):** watched bill senado/2023/64; meaning line ready.
- **When / result:** 2023-11-22; Senado; Sí 59, No 11
- **On:** DIVORCIO POR MEDIO DE LA CUAL SE PERMITE EL DIVORCIO POR LA SOLA VOLUNTAD DE CUALQUIERA DE LOS DOS CONYUGES Y SE DICTAN OTRAS DISPOSICIONES
- **Area:** marriage and family
- **Lobbies:** Sí: ? 59. No: ? 11
- Meaning: **Sí** = a Yes voted to pass the bill allowing divorce by the sole will of either spouse in the Senate; **No** = a No voted against passing the bill allowing divorce by the sole will of either spouse in the Senate. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Proyecto de Ley número 064 de 2023 Senado'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Proyecto de Ley número 064 de 2023 Senado'): read the question put, then write yea/nay))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-2023-11-22-66ac9c6d57` in config/co_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc co --confirm senado-2023-11-22-66ac9c6d57 --by Christopher`

### 3. `senado-2018-03-20-1929cb8288` Proyecto de Ley número 123 de 2016 Senado, 082 de 2015 Cámara

- **Why first (25 points):** watched bill senado/2016/123; meaning line ready.
- **When / result:** 2018-03-20; Senado; Sí 75, No 16
- **On:** Infertilidad Por medio de la cual se reconoce la infertilidad como una enfermedad, se autoriza su inclusión en el plan de beneficios y se dictan otras disposiciones
- **Area:** surrogacy and embryology
- **Lobbies:** Sí: ? 75. No: ? 16
- Meaning: **Sí** = a Yes vote approved the whole bill recognising infertility as a disease and adding its treatment to the health benefits plan; **No** = a No vote opposed the whole bill recognising infertility as a disease and adding its treatment to the health benefits plan. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Proyecto de Ley número 123 de 2016 Senado, 082 de 2015 Cámara'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Proyecto de Ley número 123 de 2016 Senado, 082 de 2015 Cámara'): read the question put))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-2018-03-20-1929cb8288` in config/co_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc co --confirm senado-2018-03-20-1929cb8288 --by Christopher`

### 4. `camara-2025-12-15-f5fae7935d` PL.193/24 ATENCIO NMUJERES SIN REVICTIMIZACIÓN - ARTICULO NUEVO

- **Why first (10 points):** tier 1; near-unanimous (107-1, lower); meaning line ready; this year.
- **When / result:** 2025-12-15; Cámara; Sí 107, No 1
- **On:** ATENCIÓN MUJERES SIN REVICTIMIZACIÓN Por medio de la cual se establece la capacitación obligatoria en violencias contra las mujeres y enfoque de género a los servidores públicos, particulares que dese
- **Area:** sex-based rights
- **Lobbies:** Sí: ? 74, PACTO HISTÓRICO 6, PARTIDO LIBERAL 6, CENTRO DEMOCRÁTICO 6, CONSERVADOR 5, CAMBIO RADICAL 4, PARTIDO DE LA U 2, ALIANZA VERDE 2, CITREP 6-CONSEJO COMUNITARIO MAYOR DE NÓVITA - COCOMAN 1, CITREP 11- CONSEJO COMUNITARIO LOS ANDES 1. No: ? 1
- Meaning: **Sí** = voting Sí approved adding a new article to the bill on women's care without re-victimisation, which makes gender-violence training compulsory for public servants and contractors; **No** = voting No rejected adding that new article to the bill on women's care without re-victimisation. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('PL.193/24 ATENCIO NMUJERES SIN REVICTIMIZACIÓN - ARTICULO NUEVO'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('PL.193/24 ATENCIO NMUJERES SIN REVICTIMIZACIÓN - ARTICULO NUEVO'): read the question p))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-2025-12-15-f5fae7935d` in config/co_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc co --confirm camara-2025-12-15-f5fae7935d --by Christopher`

## By area (rank in the whole list)

- **sex-based rights** (1 waiting): #4 `camara-2025-12-15-f5fae7935d` 2025-12-15, 10 pts
- **marriage and family** (2 waiting): #1 `senado-2024-12-11-803ab64c03` 2024-12-11, 30 pts; #2 `senado-2023-11-22-66ac9c6d57` 2023-11-22, 25 pts
- **surrogacy and embryology** (1 waiting): #3 `senado-2018-03-20-1929cb8288` 2018-03-20, 25 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

