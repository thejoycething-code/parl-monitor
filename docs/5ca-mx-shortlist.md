# Mexico 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-11-08, by rules, no AI call. **This list confirms nothing.** It ranks the 6 readings waiting in `config/mx_stance.yaml` (1 proposed, 5 procedural, 0 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-mx-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc mx --confirm dip-66-234 dip-66-280 dip-66-316 dip-66-283 dip-66-200 dip-66-199 --by 'Christopher Joyce'

## Top 6

### 1. `dip-66-234` DECRETO POR EL QUE SE ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE TURISMO, EN MATERIA DE TRATA DE PERSONAS (EN LO GENERAL Y EN LO 

- **Why first (55 points):** a vote on the whole text; tier 1; values proposed: one tick to sign; near-unanimous (463-0, lower); meaning line ready; this year.
- **When / result:** 2026-03-03; Cámara de Diputados; A favor 463, En contra 0
- **Area:** prostitution and trafficking
- **Lobbies:** A favor: MORENA 233, PAN 67, PVEM 59, PT 42, PRI 34, MC 27, IND 1
- Meaning: **A favor** = to approve 66/1952 (Adds provisions to the General Tourism Law on human trafficking, strengthening anti-trafficking measures in…) in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** A favor +2, En contra -2
  - Voted A favor on 66/1952 (Adds provisions to the General Tourism Law on human trafficking, strengthening anti-traffi): for passing it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (A favor 463, En contra 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc mx --confirm dip-66-234 --by 'Christopher Joyce'`

### 2. `dip-66-280` DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE LOS DERECHOS DE NIÑAS, NIÑOS Y ADOLESCENTES, EN MATER

- **Why first (40 points):** a vote on the whole text; tier 1; near-unanimous (449-0, lower); meaning line ready; this year.
- **When / result:** 2026-04-29; Cámara de Diputados; A favor 449, En contra 0
- **Area:** sex-based rights, parental rights and education, free speech and civil liberties, marriage and family
- **Lobbies:** A favor: MORENA 231, PAN 61, PVEM 57, PT 45, PRI 31, MC 23, IND 1
- Meaning: **A favor** = to approve 66/1483 (Lead initiative of the April 2026 reform of the Ley General de los Derechos de Niñas, Niños y Adolescentes…) in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Unanimous: a vote everyone cast the same way tells no member apart.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc mx --confirm dip-66-280 --by 'Christopher Joyce'`

### 3. `dip-66-316` DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y ERRADICAR LOS DELITOS EN MATE

- **Why first (38 points):** a vote on the whole text; tier 1; near-unanimous (419-0, lower); meaning line quotes the source; recent.
- **When / result:** 2026-10-20; Cámara de Diputados; A favor 419, En contra 0
- **Area:** prostitution and trafficking
- **Lobbies:** A favor: MORENA 225, PAN 55, PVEM 51, PT 36, PRI 31, MC 21
- Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Unanimous: a vote everyone cast the same way tells no member apart.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc mx --confirm dip-66-316 --by 'Christopher Joyce'`

### 4. `dip-66-283` DECRETO POR EL QUE SE REFORMAN Y ADICIONAN LOS ARTÍCULOS 199 OCTIES Y 199 NONIES DEL CÓDIGO PENAL FEDERAL Y 16 LA LEY GENERAL PARA PREVENIR,

- **Why first (33 points):** a vote on the whole text; tier 1; near-unanimous (455-0, lower); meaning line quotes the source; this year.
- **When / result:** 2026-04-29; Cámara de Diputados; A favor 455, En contra 0
- **Area:** prostitution and trafficking
- **Lobbies:** A favor: MORENA 232, PAN 63, PVEM 58, PT 44, PRI 35, MC 22, IND 1
- Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN LOS ARTÍCULOS 199 OCTIES Y 199 NONIES DEL…” in general (its broad terms, before the articles); **En contra** = against approving it in general. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Unanimous: a vote everyone cast the same way tells no member apart.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc mx --confirm dip-66-283 --by 'Christopher Joyce'`

### 5. `dip-66-200` DECRETO POR EL QUE SE REFORMAN, ADICIONAN Y DEROGAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA LA IGUALDAD ENTRE MUJERES Y HOMBRES; DE LA

- **Why first (18 points):** tier 1; split PRI (1 against their group); this year.
- **When / result:** 2025-12-02; Cámara de Diputados; A favor 333, En contra 70, Abstain 22
- **Area:** sex-based rights, migration
- **Lobbies:** A favor: MORENA 211, PVEM 54, PT 41, MC 25, IND 1, PRI 1. En contra: PAN 61, PRI 9. Abstain: PRI 21, MC 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** procedural: evidence only, places nobody (Not placeable: a vote on the reserved articles of the substantive-equality package; which articles were reserved, and what they say, is unread.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc mx --confirm dip-66-200 --by 'Christopher Joyce'`

### 6. `dip-66-199` DECRETO POR EL QUE SE REFORMAN, ADICIONAN Y DEROGAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA LA IGUALDAD ENTRE MUJERES Y HOMBRES; DE LA

- **Why first (0 points):** tier 1; near-unanimous (442-0, lower); this year.
- **When / result:** 2025-12-02; Cámara de Diputados; A favor 442, En contra 0
- **Area:** sex-based rights, migration
- **Lobbies:** A favor: MORENA 219, PAN 64, PVEM 56, PT 45, PRI 31, MC 26, IND 1
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** procedural: evidence only, places nobody (Unanimous: a vote everyone cast the same way tells no member apart.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc mx --confirm dip-66-199 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **sex-based rights** (3 waiting): #2 `dip-66-280` 2026-04-29, 40 pts; #5 `dip-66-200` 2025-12-02, 18 pts; #6 `dip-66-199` 2025-12-02, 0 pts
- **parental rights and education** (1 waiting): #2 `dip-66-280` 2026-04-29, 40 pts
- **free speech and civil liberties** (1 waiting): #2 `dip-66-280` 2026-04-29, 40 pts
- **marriage and family** (1 waiting): #2 `dip-66-280` 2026-04-29, 40 pts
- **migration** (2 waiting): #5 `dip-66-200` 2025-12-02, 18 pts; #6 `dip-66-199` 2025-12-02, 0 pts
- **prostitution and trafficking** (3 waiting): #1 `dip-66-234` 2026-03-03, 55 pts; #3 `dip-66-316` 2026-10-20, 38 pts; #4 `dip-66-283` 2026-04-29, 33 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

