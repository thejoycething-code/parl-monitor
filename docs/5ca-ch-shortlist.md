# Switzerland 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-10-23, by rules, no AI call. **This list confirms nothing.** It ranks the 50 readings waiting in `config/ch_stance.yaml` (0 proposed, 27 procedural, 23 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-ch-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc ch --confirm nr-33382 sr-8156 nr-35734 sr-8081 sr-8082 nr-35377 nr-32786 sr-7706 nr-32241 --by 'Christopher Joyce'

## Top 20

### 1. `sr-7403` Art. 33b DBG (ebenso Art. 35 Abs. 1 Bst. a und b, Abs. 4, Art. 36 Abs. 2bis DBG sowie Art. 9a StHG)

- **Why first (40 points):** amendment-level (lower); watched bill 24.026; close: 22-23; meaning line ready.
- **When / result:** 2025-06-03; Ständerat; Nein; Ja 22, Nein 23
- **On:** «Für eine zivilstandsunabhängige Individualbesteuerung (Steuergerechtigkeits-Initiative)». Volksinitiative und indirekter Gegenvorschlag (Bundesgesetz über die Individualbesteuerung)
- **Area:** marriage and family
- **Lobbies:** Ja: M-E 15, V 7. Nein: RL 11, S 8, G 3, GL 1
- Meaning: **Ja** = for the committee majority's proposal (to hold to it) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (as the National Council decided). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Art. 33b DBG (ebenso Art. 35 Abs. 1 Bst. a und b, Abs. 4, Art. 36 Abs. 2bis DBG sowie Art. 9a StHG)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-7403` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-7403 --by 'Christopher Joyce'`

### 2. `sr-7404` Art. 36 Abs. 1 DBG (ebenso Art. 205g Abs. 3)

- **Why first (40 points):** amendment-level (lower); watched bill 24.026; close: 23-22; meaning line ready.
- **When / result:** 2025-06-03; Ständerat; Ja; Ja 23, Nein 22
- **On:** «Für eine zivilstandsunabhängige Individualbesteuerung (Steuergerechtigkeits-Initiative)». Volksinitiative und indirekter Gegenvorschlag (Bundesgesetz über die Individualbesteuerung)
- **Area:** marriage and family
- **Lobbies:** Ja: RL 11, S 8, G 3, GL 1. Nein: M-E 15, V 7
- Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (gem. BR). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Art. 36 Abs. 1 DBG (ebenso Art. 205g Abs. 3)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-7404` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-7404 --by 'Christopher Joyce'`

### 3. `sr-7405` Art. 110 Abs. 2 und 3 DGB (gilt auch für Art. 114 Abs. 1, 132a, 140a, 147 Abs. 1 Einleitungssatz, Bst. d, Abs. 2 zweiter Satz, 151 Abs. 3 DB

- **Why first (40 points):** amendment-level (lower); watched bill 24.026; close: 22-23; meaning line ready.
- **When / result:** 2025-06-03; Ständerat; Nein; Ja 22, Nein 23
- **On:** «Für eine zivilstandsunabhängige Individualbesteuerung (Steuergerechtigkeits-Initiative)». Volksinitiative und indirekter Gegenvorschlag (Bundesgesetz über die Individualbesteuerung)
- **Area:** marriage and family
- **Lobbies:** Ja: M-E 15, V 7. Nein: RL 11, S 8, G 3, GL 1
- Meaning: **Ja** = for the committee's proposal (to hold to it) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for a member's proposal (as the National Council decided). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Art. 110 Abs. 2 und 3 DGB (gilt auch für Art. 114 Abs. 1, 132a, 140a, 147 Abs. 1 Einleitungssatz, Bst. d, Abs. 2 zweiter'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-7405` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-7405 --by 'Christopher Joyce'`

### 4. `nr-34361` Art. 36 Abs. 1 (gilt auch für Art. 205g Abs. 3)

- **Why first (40 points):** amendment-level (lower); watched bill 24.026; close: 101-95; meaning line ready.
- **When / result:** 2025-05-07; Nationalrat; Ja 101, Nein 95
- **On:** «Für eine zivilstandsunabhängige Individualbesteuerung (Steuergerechtigkeits-Initiative)». Volksinitiative und indirekter Gegenvorschlag (Bundesgesetz über die Individualbesteuerung)
- **Area:** marriage and family
- **Lobbies:** Ja: S 41, RL 26, G 23, GL 11. Nein: V 66, M-E 29
- Meaning: **Ja** = for the committee majority's proposal (streichen) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (to hold to it). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Art. 36 Abs. 1 (gilt auch für Art. 205g Abs. 3)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-34361` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-34361 --by 'Christopher Joyce'`

### 5. `sr-7279` Art. 36 Abs. 1 DBG

- **Why first (40 points):** amendment-level (lower); watched bill 24.026; close: 22-23; meaning line ready.
- **When / result:** 2025-03-10; Ständerat; Nein; Ja 22, Nein 23
- **On:** «Für eine zivilstandsunabhängige Individualbesteuerung (Steuergerechtigkeits-Initiative)». Volksinitiative und indirekter Gegenvorschlag (Bundesgesetz über die Individualbesteuerung)
- **Area:** marriage and family
- **Lobbies:** Ja: M-E 15, V 7. Nein: RL 11, S 8, G 3, GL 1
- Meaning: **Ja** = for the committee majority's proposal (gemäss BR) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for a member's proposal. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Art. 36 Abs. 1 DBG'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-7279` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-7279 --by 'Christopher Joyce'`

### 6. `sr-7254` Art. 33 Abs. 3bis DBG

- **Why first (40 points):** amendment-level (lower); watched bill 24.026; close: 23-21; meaning line ready.
- **When / result:** 2025-03-04; Ständerat; Ja; Ja 23, Nein 21, Abstain 1
- **On:** «Für eine zivilstandsunabhängige Individualbesteuerung (Steuergerechtigkeits-Initiative)». Volksinitiative und indirekter Gegenvorschlag (Bundesgesetz über die Individualbesteuerung)
- **Area:** marriage and family
- **Lobbies:** Ja: RL 10, S 9, G 3, GL 1. Nein: M-E 14, V 7. Abstain: M-E 1
- Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Hegglin). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Art. 33 Abs. 3bis DBG'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-7254` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-7254 --by 'Christopher Joyce'`

### 7. `nr-33382` Ziffer römisch II Abs. 1 bis 3

- **Why first (38 points):** amendment-level (lower); watched bill 24.026; close: 99-94; split V (1 against their group); meaning line ready.
- **When / result:** 2024-09-25; Nationalrat; Ja 99, Nein 94
- **On:** «Für eine zivilstandsunabhängige Individualbesteuerung (Steuergerechtigkeits-Initiative)». Volksinitiative und indirekter Gegenvorschlag (Bundesgesetz über die Individualbesteuerung)
- **Area:** marriage and family
- **Lobbies:** Ja: S 39, RL 28, G 22, GL 9, V 1. Nein: V 63, M-E 31
- Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (gemäss BR). _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Concerns the entry-into-force and transitional paragraphs of the individual taxation bill; a drafting and timing mat)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc ch --confirm nr-33382 --by 'Christopher Joyce'`

### 8. `sr-8156` Abstimmung über alle noch offenen Bestimmungen

- **Why first (36 points):** amendment-level (lower); tier 1; contested: 25-17; split M-E, S, V (9 against their group); meaning line ready; this year.
- **When / result:** 2026-03-16; Ständerat; ja; Ja 25, Nein 17
- **On:** Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)
- **Area:** marriage and family
- **Lobbies:** Ja: RL 11, M-E 7, G 3, S 2, GL 1, V 1. Nein: V 6, M-E 6, S 5
- Meaning: **Ja** = backing the committee majority's wording, matching the National Council, for the remaining provisions of the double-surname marriage law; **Nein** = backing the alternative wording proposed by the Sommaruga minority for the remaining provisions of the double-surname marriage law. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc ch --confirm sr-8156 --by 'Christopher Joyce'`

### 9. `nr-33381` Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)

- **Why first (35 points):** amendment-level (lower); watched bill 24.026; close: 98-95; meaning line ready.
- **When / result:** 2024-09-25; Nationalrat; Ja 98, Nein 95
- **On:** «Für eine zivilstandsunabhängige Individualbesteuerung (Steuergerechtigkeits-Initiative)». Volksinitiative und indirekter Gegenvorschlag (Bundesgesetz über die Individualbesteuerung)
- **Area:** marriage and family
- **Lobbies:** Ja: S 39, RL 28, G 22, GL 9. Nein: V 64, M-E 31
- Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (IV Pamini). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-33381` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-33381 --by 'Christopher Joyce'`

### 10. `nr-35734` Art. 30a, Art. 119, Art. 160 Titre, al. 2, 2bis et 3, Art. 160 Titre, al. 2, 2bis et 3, Art. 160b, Art. 270, al. 1-3, Art. 270a, al. 1 à 5, 

- **Why first (32 points):** amendment-level (lower); tier 1; contested: 111-76; split M-E (13 against their group); meaning line ready; this year.
- **When / result:** 2026-03-11; Nationalrat; Ja 111, Nein 76, Abstain 1
- **On:** Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)
- **Area:** marriage and family
- **Lobbies:** Ja: S 36, RL 26, G 22, M-E 16, GL 11. Nein: V 63, M-E 13. Abstain: M-E 1
- Meaning: **Ja** = backing the committee's proposed wording for the articles of the law allowing double surnames at marriage; **Nein** = backing the Swiss People's Party group's alternative wording for the articles of the law allowing double surnames at marriage. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc ch --confirm nr-35734 --by 'Christopher Joyce'`

### 11. `sr-8081` Art. 30a

- **Why first (31 points):** amendment-level (lower); tier 1; contested: 25-19; split RL, S (4 against their group); meaning line ready; this year.
- **When / result:** 2026-03-04; Ständerat; ja; Ja 25, Nein 19
- **On:** Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)
- **Area:** marriage and family
- **Lobbies:** Ja: M-E 14, V 7, S 2, RL 2. Nein: RL 10, S 5, G 3, GL 1
- Meaning: **Ja** = backing the committee majority's wording of article 30a of the double-surname marriage law; **Nein** = backing the alternative wording of article 30a put forward by the first committee minority. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc ch --confirm sr-8081 --by 'Christopher Joyce'`

### 12. `sr-7280` Art. 36 Abs. 1 DBG

- **Why first (28 points):** amendment-level (lower); watched bill 24.026; split M-E, V (5 against their group); meaning line ready.
- **When / result:** 2025-03-10; Ständerat; Nein; Ja 15, Nein 29
- **On:** «Für eine zivilstandsunabhängige Individualbesteuerung (Steuergerechtigkeits-Initiative)». Volksinitiative und indirekter Gegenvorschlag (Bundesgesetz über die Individualbesteuerung)
- **Area:** marriage and family
- **Lobbies:** Ja: RL 10, M-E 4, V 1. Nein: M-E 11, S 8, V 6, G 3, GL 1
- Meaning: **Ja** = for a member's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Herzog II). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Art. 36 Abs. 1 DBG'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-7280` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-7280 --by 'Christopher Joyce'`

### 13. `sr-7282` Art. 124 Abs. 1bis DBG

- **Why first (28 points):** amendment-level (lower); watched bill 24.026; split M-E, RL (4 against their group); meaning line ready.
- **When / result:** 2025-03-10; Ständerat; Nein; Ja 12, Nein 32
- **On:** «Für eine zivilstandsunabhängige Individualbesteuerung (Steuergerechtigkeits-Initiative)». Volksinitiative und indirekter Gegenvorschlag (Bundesgesetz über die Individualbesteuerung)
- **Area:** marriage and family
- **Lobbies:** Ja: RL 9, M-E 3. Nein: M-E 11, S 9, V 7, G 3, GL 1, RL 1
- Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Herzog III). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Art. 124 Abs. 1bis DBG'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-7282` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-7282 --by 'Christopher Joyce'`

### 14. `sr-8082` Art. 30a

- **Why first (27 points):** amendment-level (lower); tier 1; contested: 24-19; split S (3 against their group); meaning line ready; this year.
- **When / result:** 2026-03-04; Ständerat; ja; Ja 24, Nein 19, Abstain 1
- **On:** Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)
- **Area:** marriage and family
- **Lobbies:** Ja: M-E 14, V 7, S 3. Nein: RL 12, G 3, S 3, GL 1. Abstain: S 1
- Meaning: **Ja** = backing the committee majority's wording of article 30a of the double-surname marriage law; **Nein** = backing the alternative wording of article 30a put forward by the second committee minority, led by Michel. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc ch --confirm sr-8082 --by 'Christopher Joyce'`

### 15. `nr-35377` Proposition de la commission (maintenir)

- **Why first (27 points):** amendment-level (lower); tier 1; split M-E, V (12 against their group); meaning line ready; this year.
- **When / result:** 2025-12-16; Nationalrat; Ja 115, Nein 71, Abstain 2
- **On:** Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)
- **Area:** marriage and family
- **Lobbies:** Ja: S 38, RL 25, G 23, M-E 17, GL 11, V 1. Nein: V 60, M-E 11. Abstain: M-E 1, V 1
- Meaning: **Ja** = to keep the committee's version of the bill allowing double surnames at marriage, as the National Council had decided earlier; **Nein** = to take the SVP/UDC proposal instead, which matches the Council of States' version of the double-surnames bill. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc ch --confirm nr-35377 --by 'Christopher Joyce'`

### 16. `nr-32786` Art. 160a (gilt auch für Art. 270, 270a, 271 Abs. 1 und 2 SchlT Art. 13d sowie Art. 13e und n37c PartG)

- **Why first (27 points):** amendment-level (lower); tier 1; contested: 110-81; split M-E, RL, V (10 against their group); meaning line ready.
- **When / result:** 2024-06-06; Nationalrat; Ja 110, Nein 81, Abstain 1
- **On:** Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)
- **Area:** marriage and family
- **Lobbies:** Ja: V 64, M-E 27, RL 19. Nein: S 40, G 22, GL 9, RL 6, M-E 3, V 1. Abstain: RL 1
- Meaning: **Ja** = to word Article 160a of the double surnames bill as the committee majority proposed; **Nein** = to word Article 160a of the double surnames bill as the Brenzikofer committee minority proposed. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc ch --confirm nr-32786 --by 'Christopher Joyce'`

### 17. `sr-7706` Art. 160 (gilt auch für die Bestimmungen in der Klammer)

- **Why first (25 points):** amendment-level (lower); tier 1; split M-E, RL, S, V (7 against their group); meaning line ready.
- **When / result:** 2025-09-23; Ständerat; nein; Ja 17, Nein 27
- **On:** Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)
- **Area:** marriage and family
- **Lobbies:** Ja: S 7, RL 4, G 3, GL 1, M-E 1, V 1. Nein: M-E 14, V 6, RL 6, S 1
- Meaning: **Ja** = for the committee majority's wording of article 160 in the double-surnames marriage bill; **Nein** = for the alternative wording of article 160 proposed by committee minority I (Rieder). _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc ch --confirm sr-7706 --by 'Christopher Joyce'`

### 18. `sr-6450` Art. 8 Ziff. 47quinquies

- **Why first (25 points):** amendment-level (lower); tier 1; close: 22-20; split G, V (2 against their group); meaning line quotes the source.
- **When / result:** 2024-05-27; Ständerat; Ja; Ja 22, Nein 20
- **On:** Legislaturplanung 2023-2027
- **Area:** marriage and family
- **Lobbies:** Ja: RL 10, S 8, G 2, GL 1, V 1. Nein: M-E 13, V 6, G 1
- Meaning: **Ja** = for the committee majority's proposal on the text “Legislaturplanung 2023-2027”; **Nein** = for the committee minority's proposal (Binder). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Art. 8 Ziff. 47quinquies'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Art. 8 Ziff. 47quinquies'): which side is ours depends on its text, which the store does not hold. R))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-6450` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-6450 --by 'Christopher Joyce'`

### 19. `nr-33380` Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)

- **Why first (24 points):** amendment-level (lower); watched bill 24.026; split M-E (12 against their group); meaning line ready.
- **When / result:** 2024-09-25; Nationalrat; Ja 153, Nein 40
- **On:** «Für eine zivilstandsunabhängige Individualbesteuerung (Steuergerechtigkeits-Initiative)». Volksinitiative und indirekter Gegenvorschlag (Bundesgesetz über die Individualbesteuerung)
- **Area:** marriage and family
- **Lobbies:** Ja: V 64, S 39, G 22, M-E 19, GL 9. Nein: RL 28, M-E 12
- Meaning: **Ja** = for the committee minority's proposal (IV Pamini) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (V Aeschi Thomas). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read )
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-33380` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-33380 --by 'Christopher Joyce'`

### 20. `nr-32241` Rückweisungsantrag

- **Why first (24 points):** amendment-level (lower); tier 1; close-ish: 87-98; split V (5 against their group); meaning line ready.
- **When / result:** 2024-03-14; Nationalrat; Ja 87, Nein 98, Abstain 2
- **On:** Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)
- **Area:** marriage and family
- **Lobbies:** Ja: V 59, M-E 28. Nein: S 39, RL 25, G 22, GL 7, V 5. Abstain: V 1, M-E 1
- Meaning: **Ja** = to send the bill allowing double surnames at marriage back to committee, as the Addor minority proposed; **Nein** = to reject the Addor motion, so the bill allowing double surnames at marriage is not sent back to committee. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc ch --confirm nr-32241 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (10 waiting): #41 `nr-33649` 2024-12-09, -73 pts; #42 `nr-33650` 2024-12-09, -73 pts; #43 `nr-33652` 2024-12-09, -76 pts
- **marriage and family** (40 waiting): #1 `sr-7403` 2025-06-03, 40 pts; #2 `sr-7404` 2025-06-03, 40 pts; #3 `sr-7405` 2025-06-03, 40 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

