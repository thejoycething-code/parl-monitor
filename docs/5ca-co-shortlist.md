# Colombia 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-11-08, by rules, no AI call. **This list confirms nothing.** It ranks the 2 readings waiting in `config/co_stance.yaml` (0 proposed, 0 procedural, 2 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-co-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher** (no country signer is named yet; replace the name with whoever signs). `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

## Top 2

### 1. `senado-2023-11-22-66ac9c6d57` Proyecto de Ley número 064 de 2023 Senado

- **Why first (15 points):** watched bill senado/2023/64.
- **When / result:** 2023-11-22; Senado; Sí 59, No 11
- **On:** DIVORCIO POR MEDIO DE LA CUAL SE PERMITE EL DIVORCIO POR LA SOLA VOLUNTAD DE CUALQUIERA DE LOS DOS CONYUGES Y SE DICTAN OTRAS DISPOSICIONES
- **Area:** marriage and family
- **Lobbies:** Sí: ? 59. No: ? 11
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Proyecto de Ley número 064 de 2023 Senado'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Proyecto de Ley número 064 de 2023 Senado'): read the question put, then write yea/nay))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-2023-11-22-66ac9c6d57` in config/co_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc co --confirm senado-2023-11-22-66ac9c6d57 --by Christopher`

### 2. `senado-2018-03-20-1929cb8288` Proyecto de Ley número 123 de 2016 Senado, 082 de 2015 Cámara

- **Why first (15 points):** watched bill senado/2016/123.
- **When / result:** 2018-03-20; Senado; Sí 75, No 16
- **On:** Infertilidad Por medio de la cual se reconoce la infertilidad como una enfermedad, se autoriza su inclusión en el plan de beneficios y se dictan otras disposiciones
- **Area:** surrogacy and embryology
- **Lobbies:** Sí: ? 75. No: ? 16
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Proyecto de Ley número 123 de 2016 Senado, 082 de 2015 Cámara'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Proyecto de Ley número 123 de 2016 Senado, 082 de 2015 Cámara'): read the question put))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senado-2018-03-20-1929cb8288` in config/co_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc co --confirm senado-2018-03-20-1929cb8288 --by Christopher`

## By area (rank in the whole list)

- **marriage and family** (1 waiting): #1 `senado-2023-11-22-66ac9c6d57` 2023-11-22, 15 pts
- **surrogacy and embryology** (1 waiting): #2 `senado-2018-03-20-1929cb8288` 2018-03-20, 15 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

