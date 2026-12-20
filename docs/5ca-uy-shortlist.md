# Uruguay 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-20, by rules, no AI call. **This list confirms nothing.** It ranks the 1 readings waiting in `config/uy_stance.yaml` (0 proposed, 0 procedural, 1 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-uy-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher** (no country signer is named yet; replace the name with whoever signs). `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

## Top 1

### 1. `uy-rep-4422-1` Eutanasia. (Regulación): Si no se hace uso de la palabra, se va a votar si se pasa a la discusión particular.

- **Why first (24 points):** tier 1; contested: 57-39; split Partido Colorado, Partido Nacional (11 against their group).
- **When / result:** 2022-10-05; Cámara de Representantes; Afirmativa 57, Negativa 39
- **On:** Eutanasia. (Regulación)
- **Area:** assisted dying
- **Lobbies:** Afirmativa: Frente Amplio 41, Partido Colorado 8, Partido Nacional 6, Partido Independiente 1, Partido de la Gente 1. Negativa: Partido Nacional 22, Cabildo Abierto 11, Partido Colorado 5, Partido Ecologista Radical Intransigente 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Eutanasia. (Regulación): Si no se hace uso de la palabra, se va a votar si se pasa a la discusión particular.'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Eutanasia. (Regulación): Si no se hace uso de la palabra, se va a votar si se pasa a l))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `uy-rep-4422-1` in config/uy_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc uy --confirm uy-rep-4422-1 --by Christopher`

## By area (rank in the whole list)

- **assisted dying** (1 waiting): #1 `uy-rep-4422-1` 2022-10-05, 24 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

