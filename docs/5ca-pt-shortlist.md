# Portugal 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-11-08, by rules, no AI call. **This list confirms nothing.** It ranks the 1 readings waiting in `config/pt_stance.yaml` (0 proposed, 0 procedural, 1 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-pt-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

## Top 1

### 1. `XVII/193131` Votação na generalidade:

- **Why first (75 points):** a vote on the whole text; the last such vote on its bill; watched bill XVII/J/623; near-unanimous (160-0, lower); meaning line ready; feeds brief pt-aprova-o-estatuto-do-conselho-nacional-de-procri-xvii-j-623 (NOT READY until signed); recent.
- **When / result:** 2026-10-16; Assembleia da República; Aprovado
- **On:** Aprova o estatuto do Conselho Nacional de Procriação Medicamente Assistida e procede à nona alteração à Lei n.º 32/2006, de 26 de julho
- **Area:** surrogacy and embryology
- **Lobbies:** A favor: PSD 89, CH 60, IL 9, CDS-PP 2. Abstain: PS 58, L 6, PCP 3, BE 1, JPP 1, PAN 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = to approve XVII/J/623 (Statute of the national council for medically assisted procreation (CNPMA); amends Lei 32/2006) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XVII/J/623: CitizenGO's position on 'Aprova o estatuto do Conselho Nacional de Procriação Medicamente Assistida e procede à nona alteração à Lei n.º 32/2006, de 26 de julho' ne
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XVII/J/623: CitizenGO's position on 'Aprova o estatuto d))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XVII/193131` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XVII/193131 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **surrogacy and embryology** (1 waiting): #1 `XVII/193131` 2026-10-16, 75 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

