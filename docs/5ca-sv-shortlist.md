# El Salvador 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-13, by rules, no AI call. **This list confirms nothing.** It ranks the 2 readings waiting in `config/sv_stance.yaml` (0 proposed, 0 procedural, 2 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-sv-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

## Top 2

### 1. `sv-E5261F06-1942-4820-8452-F6B208A8D13C` LEGISLACION DICTAMEN #15 DESFAVORABLE: a la iniciativa de varios diputados, en el sentido se adicione un artículo 133-A al Código Penal, por

- **Why first (-10 points):** tier 1; near-unanimous (75-1, lower).
- **When / result:** 2021-10-20; al; Sí 75, No 1, Abstain 2
- **On:** a la iniciativa de varios diputados, en el sentido se adicione un artículo 133-A al Código Penal, por considerar que dicha iniciativa es inconstitucional.
- **Area:** abortion
- **Lobbies:** Sí: NUEVAS IDEAS 56, ARENA 11, GANA 5, PCN 2, PDC 1. No: NUESTRO TIEMPO 1. Abstain: FMLN 2
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('LEGISLACION DICTAMEN #15 DESFAVORABLE: a la iniciativa de varios diputados, en el sentido se adicione un artículo 133-A '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('LEGISLACION DICTAMEN #15 DESFAVORABLE: a la iniciativa de varios diputados, en el sent))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sv-E5261F06-1942-4820-8452-F6B208A8D13C` in config/sv_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sv --confirm sv-E5261F06-1942-4820-8452-F6B208A8D13C --by 'Christopher Joyce'`

### 2. `sv-623A81E2-E843-4E78-A962-81D4F3E89CA5` COMISION DE LA FAMILIA DICTAMEN #13 ARCHIVO: Por haber perdido actualidad a la fecha y por haberse resuelto el fondo de lo solicitado en las

- **Why first (-10 points):** tier 1; near-unanimous (43-0, lower).
- **When / result:** 2021-03-25; al; Sí 43, No 0
- **On:** Por haber perdido actualidad a la fecha y por haberse resuelto el fondo de lo solicitado en las mociones de mérito, a las iniciativas contenidas en los expedientes n.° 490-10-2018-1, 600-1-2019-1, 104
- **Area:** parental rights and education, free speech and civil liberties, marriage and family
- **Lobbies:** Sí: ARENA 16, FMLN 14, PCN 5, GANA 5, PDC 2, CD 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('COMISION DE LA FAMILIA DICTAMEN #13 ARCHIVO: Por haber perdido actualidad a la fecha y por haberse resuelto el fondo de '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('COMISION DE LA FAMILIA DICTAMEN #13 ARCHIVO: Por haber perdido actualidad a la fecha y))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sv-623A81E2-E843-4E78-A962-81D4F3E89CA5` in config/sv_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sv --confirm sv-623A81E2-E843-4E78-A962-81D4F3E89CA5 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (1 waiting): #1 `sv-E5261F06-1942-4820-8452-F6B208A8D13C` 2021-10-20, -10 pts
- **parental rights and education** (1 waiting): #2 `sv-623A81E2-E843-4E78-A962-81D4F3E89CA5` 2021-03-25, -10 pts
- **free speech and civil liberties** (1 waiting): #2 `sv-623A81E2-E843-4E78-A962-81D4F3E89CA5` 2021-03-25, -10 pts
- **marriage and family** (1 waiting): #2 `sv-623A81E2-E843-4E78-A962-81D4F3E89CA5` 2021-03-25, -10 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

