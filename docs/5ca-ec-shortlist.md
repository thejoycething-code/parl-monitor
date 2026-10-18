# Ecuador 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-10-18, by rules, no AI call. **This list confirms nothing.** It ranks the 1 readings waiting in `config/ec_stance.yaml` (0 proposed, 0 procedural, 1 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-ec-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

## Top 1

### 1. `ec-1004205` Conocer el Informe para Primer Debate del Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica contra la trata de personas y el tráfico i

- **Why first (0 points):** tier 1; near-unanimous (0-67, lower); this year.
- **When / result:** 2025-12-09; asamblea; Sí 0, No 67, Abstain 80
- **On:** Conocer el Informe para Primer Debate del Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica contra la trata de personas y el tráfico ilícito de migrantes
- **Area:** migration, prostitution and trafficking
- **Lobbies:** No: Revolución Ciudadana 50, ? 13, Pachakutik 3, 16 1. Abstain: Acción Democrática Nacional (ADN) 51, ? 17, 26 4, Pachakutik 4, 15 3, 16 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Conocer el Informe para Primer Debate del Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica contra la trata de per'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Conocer el Informe para Primer Debate del Proyecto de Ley Orgánica Reformatoria a la L))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `ec-1004205` in config/ec_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ec --confirm ec-1004205 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **migration** (1 waiting): #1 `ec-1004205` 2025-12-09, 0 pts
- **prostitution and trafficking** (1 waiting): #1 `ec-1004205` 2025-12-09, 0 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

