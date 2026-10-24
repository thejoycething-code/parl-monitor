# Belgium 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-10-24, by rules, no AI call. **This list confirms nothing.** It ranks the 2 readings waiting in `config/be_stance.yaml` (1 proposed, 0 procedural, 1 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-be-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc be --confirm 56/143/5 --by 'Christopher Joyce'

## Top 2

### 1. `56/143/5` Geheel van het wetsvoorstel tot flexibilisering van de periode van rouwverlof in geval van geplande euthanasie en van de periode van palliat

- **Why first (90 points):** a vote on the whole text; the last such vote on its bill; watched bill 56/1338; values proposed: one tick to sign; near-unanimous (134-0, lower); meaning line ready; feeds brief be-wetsontwerp-tot-flexibilisering-van-de-periode-v-56-1338 (NOT READY until signed); recent.
- **When / result:** 2026-10-08; Kamer; adopted; Ja / Oui 134, Nee / Non 0, Abstain 1
- **On:** Wetsvoorstel tot flexibilisering van de periode van rouwverlof in geval van geplande euthanasie en van de periode van palliatief verlof.
- **Area:** assisted dying
- **Lobbies:** Ja / Oui: N-VA 22, VB 18, PS 14, MR 14, PVDA-PTB 14, Les Engagés 13, Vooruit 12, Ecolo-Groen 9, cd&v 9, Anders. 7, DéFI 1, INDEP 1. Abstain: PS 1
- Meaning: **Ja / Oui** = to pass 56/1338 (Bereavement leave around 'planned euthanasia' (and palliative leave)) as a whole; **Nee / Non** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** Ja / Oui -2, Nee / Non +2
  - Voted Ja / Oui on 56/1338 (Bereavement leave around 'planned euthanasia' (and palliative leave)): for passing it, against CitizenGO's position.
- **Flag:** On the bill's direction: Adopted 134-0-1: a near-unanimous vote tells few members apart.
- **Auto-check:** left for a person: direction not settled (56/1338 is flagged: Adopted 134-0-1: a near-unanimous vote tells few members apart.); 1 more
- **Sign:** `python3 tools/country_5ca.py --cc be --confirm 56/143/5 --by 'Christopher Joyce'`

### 2. `56/143/4` Aangehouden amendement en artikel van het wetsvoorstel tot flexibilisering van de periode van rouwverlof in geval van geplande euthanasie en

- **Why first (52 points):** amendment-level (lower); watched bill 56/1338; contested: 55-75; split MR (3 against their group); meaning line ready; feeds brief be-wetsontwerp-tot-flexibilisering-van-de-periode-v-56-1338 (NOT READY until signed); recent.
- **When / result:** 2026-10-08; Kamer; rejected; Ja / Oui 55, Nee / Non 75, Abstain 5
- **On:** Wetsvoorstel tot flexibilisering van de periode van rouwverlof in geval van geplande euthanasie en van de periode van palliatief verlof.
- **Area:** assisted dying
- **Lobbies:** Ja / Oui: VB 18, PVDA-PTB 14, PS 11, Ecolo-Groen 8, MR 3, DéFI 1. Nee / Non: N-VA 22, Les Engagés 13, Vooruit 12, MR 11, cd&v 9, Anders. 7, INDEP 1. Abstain: PS 4, Ecolo-Groen 1
- Meaning: **Ja / Oui** = to adopt the amendment and article held over from the earlier vote to 56/1338 (Bereavement leave around 'planned euthanasia' (and palliative leave)); **Nee / Non** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Aangehouden amendement en artikel van het wetsvoorstel tot flexibilisering van de periode van rouwverlof in geval van ge'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Amendment text on the Belgian Chamber site was blocked, so it could not be read; it concerns a bill on mourning leave after euthanasia.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `56/143/4` in config/be_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc be --confirm 56/143/4 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **assisted dying** (2 waiting): #1 `56/143/5` 2026-10-08, 90 pts; #2 `56/143/4` 2026-10-08, 52 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

