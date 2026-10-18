# Portugal 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-10-18, by rules, no AI call. **This list confirms nothing.** It ranks the 2 readings waiting in `config/pt_stance.yaml` (0 proposed, 2 procedural, 0 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-pt-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc pt --confirm XVII/171782 XVII/172100 --by 'Christopher Joyce'

## Top 2

### 1. `XVII/171782` Votação do recurso da decisão do PAR:

- **Why first (5 points):** procedural (lower); watched bill XVII/J/493; meaning line ready; this year.
- **When / result:** 2026-03-20; Assembleia da República; Rejeitado
- **On:** Altera a Lei n.º 38/2018, de 7 de agosto e estabelece o quadro jurídico da sua implementação
- **Area:** sex-based rights
- **Lobbies:** A favor: PS 58, L 6, PCP 3, BE 1, JPP 1, PAN 1. Contra: PSD 90, CH 60, CDS-PP 3. Abstain: IL 9 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = to agree the procedural motion (“Votação do recurso da decisão do PAR:”) on XVII/J/493 (BE bill amending Lei 38/2018 (self-determination of gender identity) and its implementation; rejected on…): the handling, not the substance; **Contra** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (Votação do recurso da decisão do PAR:): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our gro)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pt --confirm XVII/171782 --by 'Christopher Joyce'`

### 2. `XVII/172100` Requerimento Baixa Comissão sem Votação (Generalidade): Requerimento, apresentado pelo CH, solicitando a baixa à Comissão de Assuntos Consti

- **Why first (-10 points):** procedural (lower); watched bill XVII/J/630; near-unanimous (222-0, lower); meaning line ready; this year.
- **When / result:** 2026-06-12; Assembleia da República; Aprovado
- **On:** Altera o Código Penal balizando os limites da ação penal no respeito pela liberdade de expressão
- **Area:** free speech and civil liberties
- **Lobbies:** A favor: PSD 90, CH 60, PS 58, IL 9, CDS-PP 3, JPP 1, PAN 1. Abstain: L 6, PCP 3, BE 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = to send XVII/J/630 (Amends the Penal Code to bound prosecution by freedom of expression) back to committee; **Contra** = against sending it back. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (Requerimento Baixa Comissão sem Votação (Generalidade): Requerimento, apresentado pelo CH, solicitando a baixa à Comissã): it decides the timetable )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pt --confirm XVII/172100 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **sex-based rights** (1 waiting): #1 `XVII/171782` 2026-03-20, 5 pts
- **free speech and civil liberties** (1 waiting): #2 `XVII/172100` 2026-06-12, -10 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

