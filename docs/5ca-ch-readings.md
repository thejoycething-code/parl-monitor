# Switzerland 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for ch in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc ch --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc ch --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/ch_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 27 procedural (evidence only), 23 need reading, 26 confirmed (14 automatically). 9 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Procedural (evidence only once confirmed)

### [ ] `sr-8156` Abstimmung über alle noch offenen Bestimmungen

- 2026-03-16; Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.
- Meaning: **Ja** = backing the committee majority's wording, matching the National Council, for the remaining provisions of the double-surname marriage law; **Nein** = backing the alternative wording proposed by the Sommaruga minority for the remaining provisions of the double-surname marriage law. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-35734` Art. 30a, Art. 119, Art. 160 Titre, al. 2, 2bis et 3, Art. 160 Titre, al. 2, 2bis et 3, Art. 160b, Art. 270, al. 1-3, Art. 270a, al. 1 à 5, Tit. fin. art. 8a, T

- 2026-03-11; Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.
- Meaning: **Ja** = backing the committee's proposed wording for the articles of the law allowing double surnames at marriage; **Nein** = backing the Swiss People's Party group's alternative wording for the articles of the law allowing double surnames at marriage. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `sr-8082` Art. 30a

- 2026-03-04; Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.
- Meaning: **Ja** = backing the committee majority's wording of article 30a of the double-surname marriage law; **Nein** = backing the alternative wording of article 30a put forward by the second committee minority, led by Michel. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `sr-8081` Art. 30a

- 2026-03-04; Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.
- Meaning: **Ja** = backing the committee majority's wording of article 30a of the double-surname marriage law; **Nein** = backing the alternative wording of article 30a put forward by the first committee minority. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-35377` Proposition de la commission (maintenir)

- 2025-12-16; Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.
- Meaning: **Ja** = to keep the committee's version of the bill allowing double surnames at marriage, as the National Council had decided earlier; **Nein** = to take the SVP/UDC proposal instead, which matches the Council of States' version of the double-surnames bill. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `sr-7708` Art. 160 (gilt auch für die Bestimmungen in der Klammer)

- 2025-09-23; Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.
- Meaning: **Ja** = for the wording of article 160 proposed by committee minority I (Rieder) in the double-surnames marriage bill; **Nein** = for the alternative wording of article 160 proposed by committee minority III (Schwander). _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `sr-7707` Art. 160 (gilt auch für die Bestimmungen in der Klammer)

- 2025-09-23; Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.
- Meaning: **Ja** = for the wording of article 160 proposed by committee minority I (Rieder) in the double-surnames marriage bill; **Nein** = for the alternative wording of article 160 put forward by Michel as an individual proposal. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `sr-7706` Art. 160 (gilt auch für die Bestimmungen in der Klammer)

- 2025-09-23; Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.
- Meaning: **Ja** = for the committee majority's wording of article 160 in the double-surnames marriage bill; **Nein** = for the alternative wording of article 160 proposed by committee minority I (Rieder). _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-33654` Art. 13a Abs. 3

- 2024-12-09; Not scored (amendment reading, 2026-10-12): Early intervention for autism under the disability insurance law; unrelated to CitizenGO's areas (the abortion label looks mistaken).
- Meaning: **Ja** = for the committee majority's proposal on the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…”; **Nein** = for the committee minority's proposal (gemäss Bundesrat). _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-33653` Art. 52e (gilt auch für Ziff. II 1. IVG Art. 14septies, Art. 4octies, Übergangsbestimmung Abs. 2-3 Ziff. III Abs. 5bis und 5ter und Entwurf 2)

- 2024-12-09; Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.
- Meaning: **Ja** = for the committee majority's proposal on the text “KVG. Änderung (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = for the committee minority's proposal (Aeschi Thomas). _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-33652` Art. 52d Abs. 2bis (gilt auch für Ziff. II 1. IVG Art. 14ter Abs. 3 Bst. bbis, Art. 14sexies Abs. 2bis )

- 2024-12-09; Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.
- Meaning: **Ja** = for the committee majority's proposal on the text “KVG. Änderung (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = for the committee minority's proposal (streichen). _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-33651` Art. 52d Abs. 1 (gilt auch für Ziffer II 1. IVG Art. 14sexies Abs. 1)

- 2024-12-09; Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.
- Meaning: **Ja** = for the committee minority's proposal (I Silberschmidt) on the text “KVG. Änderung (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = for the committee minority's proposal (II Amaudruz). _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-33650` Art. 52d Abs. 1 (gilt auch für Ziffer II 1. IVG Art. 14sexies Abs. 1)

- 2024-12-09; Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.
- Meaning: **Ja** = for the committee majority's proposal on the text “KVG. Änderung (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = for the committee minority's proposal (I Silberschmidt). _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-33649` Art. 52c (gilt auch für Ziff. II 1. IVG Art. 14quinquies Abs. 2-4, Übergangsbestimmung Abs. 1; Ziff. III Abs. 5)

- 2024-12-09; Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.
- Meaning: **Ja** = for the committee majority's proposal on the text “KVG. Änderung (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = for the committee minority's proposal (as the Council of States decided). _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-33382` Ziffer römisch II Abs. 1 bis 3

- 2024-09-25; Not scored (amendment reading, 2026-10-12): Concerns the entry-into-force and transitional paragraphs of the individual taxation bill; a drafting and timing matter with no direct CitizenGO stake.
- Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (gemäss BR). _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-33377` Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)

- 2024-09-25; Not scored (amendment reading, 2026-10-12): Competing minority proposals on the federal income-tax tariff table in article 36 of the individual taxation law; rate detail with no direct CitizenGO stake.
- Meaning: **Ja** = for the committee minority's proposal (I Ryser) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (II Bertschy). _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-32788` Art. 270a Abs. 5

- 2024-06-06; Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.
- Meaning: **Ja** = to word Article 270a paragraph 5 of the double surnames bill as the committee majority proposed; **Nein** = to word Article 270a paragraph 5 of the double surnames bill as the Tuena committee minority proposed. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-32787` Art. 270 Abs. 2 (gilt auch für Art. 270a Abs. 2)

- 2024-06-06; Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.
- Meaning: **Ja** = to keep Article 270 paragraph 2 of the double surnames bill as the committee majority worded it; **Nein** = to delete Article 270 paragraph 2 from the double surnames bill, as the Addor minority proposed. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-32786` Art. 160a (gilt auch für Art. 270, 270a, 271 Abs. 1 und 2 SchlT Art. 13d sowie Art. 13e und n37c PartG)

- 2024-06-06; Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.
- Meaning: **Ja** = to word Article 160a of the double surnames bill as the committee majority proposed; **Nein** = to word Article 160a of the double surnames bill as the Brenzikofer committee minority proposed. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-32785` Art. 160 Abs. 4 (gilt auch für Art. 8abis Abs. 1 SchlT ZGB, Art. 37b Abs. 3 PartG und Art. 2 Abs. 4 AwG)

- 2024-06-06; Not scored (amendment reading, 2026-10-12): Keeps the committee text rather than deleting a double-surname provision in art. 160; marriage naming rules, no CitizenGO stake.
- Meaning: **Ja** = to keep Article 160 paragraph 4 of the double surnames bill as the committee majority worded it; **Nein** = to delete Article 160 paragraph 4 from the double surnames bill, as the Tuena minority proposed. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-32784` Rückweisungsantrag

- 2024-06-06; Not scored (amendment reading, 2026-10-12): Vote on whether to send the double-surname bill back to committee; naming rules have no CitizenGO stake.
- Meaning: **Ja** = not to send the bill allowing double surnames at marriage back to committee, so debate on it continues; **Nein** = to send the bill allowing double surnames at marriage back to committee for rework (Addor's proposal). _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-32783` Rückweisungsantrag

- 2024-06-06; Not scored (amendment reading, 2026-10-12): Vote on whether to send the double-surname bill back to committee; naming rules have no CitizenGO stake.
- Meaning: **Ja** = not to send the bill allowing double surnames at marriage back to committee, so debate on it continues; **Nein** = to send the bill allowing double surnames at marriage back to committee, to be reworked as a smaller solution (Addor's proposal). _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-32243` Rückweisungsantrag

- 2024-03-14; Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.
- Meaning: **Ja** = to agree to Thomas Aeschi's motion 3 to send the bill allowing double surnames at marriage back to committee; **Nein** = to reject Thomas Aeschi's motion 3, so the bill allowing double surnames at marriage is not sent back on that basis. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-32242` Rückweisungsantrag

- 2024-03-14; Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.
- Meaning: **Ja** = to agree to Thomas Aeschi's motion 2 to send the bill allowing double surnames at marriage back to committee; **Nein** = to reject Thomas Aeschi's motion 2, so the bill allowing double surnames at marriage is not sent back on that basis. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-32241` Rückweisungsantrag

- 2024-03-14; Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.
- Meaning: **Ja** = to send the bill allowing double surnames at marriage back to committee, as the Addor minority proposed; **Nein** = to reject the Addor motion, so the bill allowing double surnames at marriage is not sent back to committee. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-32240` Rückweisungsantrag

- 2024-03-14; Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.
- Meaning: **Ja** = to back the Addor minority's motion to send the double surnames bill back to committee, in a choice against Thomas Aeschi's motion 4; **Nein** = to back Thomas Aeschi's motion 4 on referring the double surnames bill back, in a choice against the Addor minority's motion. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `nr-32239` Rückweisungsantrag

- 2024-03-14; Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.
- Meaning: **Ja** = to back the Addor minority's motion to send the double surnames bill back to committee, in a choice against Thomas Aeschi's motion 1; **Nein** = to back Thomas Aeschi's motion 1 on referring the double surnames bill back, in a choice against the Addor minority's motion. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `nr-34997` 2025-09-24 Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5) [amendment]: An amendment, an article or one point ('Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5)'): which side is ours depends on its text, which the store does not hold. Read i
  - **Read, side unclear:** Detail of survivors' pension reform under the AHV (widows and widowers, benefits for children); a family-policy question, but direction pulls both ways and text not read, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on the text “Änderung des Bundesgesetzes über die Alters- und Hinterlassenenversicherung (Anpassung…”; **Nein** = for the Federal Council's proposal. _(by rule, from the vote's wording and the bill)_
- `nr-34996` 2025-09-24 Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5) [amendment]: An amendment, an article or one point ('Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5)'): which side is ours depends on its text, which the store does not hold. Read i
  - **Read, side unclear:** Detail of survivors' pension reform under the AHV (widows and widowers, benefits for children); a family-policy question, but direction pulls both ways and text not read, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on the text “Änderung des Bundesgesetzes über die Alters- und Hinterlassenenversicherung (Anpassung…”; **Nein** = for the committee minority's proposal (I Hässig Patrick). _(by rule, from the vote's wording and the bill)_
- `nr-34995` 2025-09-24 Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5) [amendment]: An amendment, an article or one point ('Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5)'): which side is ours depends on its text, which the store does not hold. Read i
  - **Read, side unclear:** Detail of survivors' pension reform under the AHV (widows and widowers, benefits for children); a family-policy question, but direction pulls both ways and text not read, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on the text “Änderung des Bundesgesetzes über die Alters- und Hinterlassenenversicherung (Anpassung…”; **Nein** = for the committee minority's proposal (II Marti Samira). _(by rule, from the vote's wording and the bill)_
- `nr-34993` 2025-09-24 Art. 22ter (gilt auch für Art. 33bis Abs. 5, Art. 35ter, Art. 37bis, Art. 40 Abs. 3, Art. 41 Abs. 1, Art. 43 A [amendment]: An amendment, an article or one point ('Art. 22ter (gilt auch für Art. 33bis Abs. 5, Art. 35ter, Art. 37bis, Art. 40 Abs. 3, Art. 41 Abs. 1, Art. 43 Abs. 3, Zif'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Detail of survivors' pension reform under the AHV (widows and widowers, benefits for children); a family-policy question, but direction pulls both ways and text not read, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on the text “Änderung des Bundesgesetzes über die Alters- und Hinterlassenenversicherung (Anpassung…”; **Nein** = for the committee minority's proposal (Piller Carrard). _(by rule, from the vote's wording and the bill)_
- `sr-7405` 2025-06-03 Art. 110 Abs. 2 und 3 DGB (gilt auch für Art. 114 Abs. 1, 132a, 140a, 147 Abs. 1 Einleitungssatz, Bst. d, Abs. [amendment]: An amendment, an article or one point ('Art. 110 Abs. 2 und 3 DGB (gilt auch für Art. 114 Abs. 1, 132a, 140a, 147 Abs. 1 Einleitungssatz, Bst. d, Abs. 2 zweiter'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for the committee's proposal (to hold to it) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for a member's proposal (as the National Council decided). _(by rule, from the vote's wording and the bill)_
- `sr-7404` 2025-06-03 Art. 36 Abs. 1 DBG (ebenso Art. 205g Abs. 3) [amendment]: An amendment, an article or one point ('Art. 36 Abs. 1 DBG (ebenso Art. 205g Abs. 3)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (gem. BR). _(by rule, from the vote's wording and the bill)_
- `sr-7403` 2025-06-03 Art. 33b DBG (ebenso Art. 35 Abs. 1 Bst. a und b, Abs. 4, Art. 36 Abs. 2bis DBG sowie Art. 9a StHG) [amendment]: An amendment, an article or one point ('Art. 33b DBG (ebenso Art. 35 Abs. 1 Bst. a und b, Abs. 4, Art. 36 Abs. 2bis DBG sowie Art. 9a StHG)'): which side is ours depends on its text, which the store does not hold. Read i
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal (to hold to it) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (as the National Council decided). _(by rule, from the vote's wording and the bill)_
- `nr-34361` 2025-05-07 Art. 36 Abs. 1 (gilt auch für Art. 205g Abs. 3) [amendment]: An amendment, an article or one point ('Art. 36 Abs. 1 (gilt auch für Art. 205g Abs. 3)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal (streichen) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (to hold to it). _(by rule, from the vote's wording and the bill)_
- `nr-34360` 2025-05-07 Art. 110 Abs. 2 und 3 (gilt auch für Art. 114 Abs. 1, Art. 132a, Art. 140a, Art. 147 Abs 1 Einleitungssatz, Bs [amendment]: An amendment, an article or one point ('Art. 110 Abs. 2 und 3 (gilt auch für Art. 114 Abs. 1, Art. 132a, Art. 140a, Art. 147 Abs 1 Einleitungssatz, Bst. d, Abs.'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal (to hold to it) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (II Pamini). _(by rule, from the vote's wording and the bill)_
- `nr-34359` 2025-05-07 Art. 33b (gilt auch für 35 Abs. 1 Bst. a und b, Art. 36 Abs. 2bis DBG sowie Art. 9a StHG [amendment]: An amendment, an article or one point ('Art. 33b (gilt auch für 35 Abs. 1 Bst. a und b, Art. 36 Abs. 2bis DBG sowie Art. 9a StHG'): which side is ours depends on its text, which the store does not hold. Read it, then wri
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (I Pamini). _(by rule, from the vote's wording and the bill)_
- `sr-7282` 2025-03-10 Art. 124 Abs. 1bis DBG [amendment]: An amendment, an article or one point ('Art. 124 Abs. 1bis DBG'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Herzog III). _(by rule, from the vote's wording and the bill)_
- `sr-7281` 2025-03-10 Konzeptantrag Würth. DBG: Art. 110 Abs. 2, Art. 114 Abs. 1, Art. 132a (neu), Art. 140a (neu), Art. 147 Abs. 1  [amendment]: An amendment, an article or one point ('Konzeptantrag Würth. DBG: Art. 110 Abs. 2, Art. 114 Abs. 1, Art. 132a (neu), Art. 140a (neu), Art. 147 Abs. 1 Bst. d (ne'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Concept motion on tax procedure (joint filing and assessment) under the individual taxation bill; effect on married couples unclear and full text not read.
  - Meaning: **Ja** = for agreeing to 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_
- `sr-7280` 2025-03-10 Art. 36 Abs. 1 DBG [amendment]: An amendment, an article or one point ('Art. 36 Abs. 1 DBG'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for a member's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Herzog II). _(by rule, from the vote's wording and the bill)_
- `sr-7279` 2025-03-10 Art. 36 Abs. 1 DBG [amendment]: An amendment, an article or one point ('Art. 36 Abs. 1 DBG'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal (gemäss BR) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for a member's proposal. _(by rule, from the vote's wording and the bill)_
- `sr-7255` 2025-03-04 Art. 33b Abs. 1 + 2 DBG [amendment]: An amendment, an article or one point ('Art. 33b Abs. 1 + 2 DBG'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Herzog I). _(by rule, from the vote's wording and the bill)_
- `sr-7254` 2025-03-04 Art. 33 Abs. 3bis DBG [amendment]: An amendment, an article or one point ('Art. 33 Abs. 3bis DBG'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Hegglin). _(by rule, from the vote's wording and the bill)_
- `nr-33381` 2024-09-25 Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel) [amendment]: An amendment, an article or one point ('Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (IV Pamini). _(by rule, from the vote's wording and the bill)_
- `nr-33380` 2024-09-25 Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel) [amendment]: An amendment, an article or one point ('Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for the committee minority's proposal (IV Pamini) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (V Aeschi Thomas). _(by rule, from the vote's wording and the bill)_
- `nr-33379` 2024-09-25 Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel) [amendment]: An amendment, an article or one point ('Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (II Bertschy). _(by rule, from the vote's wording and the bill)_
- `nr-33378` 2024-09-25 Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel) [amendment]: An amendment, an article or one point ('Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = for the committee minority's proposal (II Bertschy) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (III Wermuth). _(by rule, from the vote's wording and the bill)_
- `sr-6450` 2024-05-27 Art. 8 Ziff. 47quinquies [amendment]: An amendment, an article or one point ('Art. 8 Ziff. 47quinquies'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = for the committee majority's proposal on the text “Legislaturplanung 2023-2027”; **Nein** = for the committee minority's proposal (Binder). _(by rule, from the vote's wording and the bill)_
- `nr-32372` 2024-04-16 Art. 8 Ziff. 47quater [amendment]: An amendment, an article or one point ('Art. 8 Ziff. 47quater'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = for the committee majority's proposal on the text “Legislaturplanung 2023-2027”; **Nein** = for the committee minority's proposal (Wettstein). _(by rule, from the vote's wording and the bill)_
- `nr-32369` 2024-04-16 Art. 8 Ziff. 45bis [amendment]: An amendment, an article or one point ('Art. 8 Ziff. 45bis'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = for the committee majority's proposal on the text “Legislaturplanung 2023-2027”; **Nein** = for the committee minority's proposal (Mettler). _(by rule, from the vote's wording and the bill)_

## Confirmed

### [x] `nr-36076` Adopter le postulat

- Ja +2 / Nein -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for adopting 25.4892 (Po. 25.4892 binding age verification against online pornography for minors); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-8204` Schlussabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = passing the final law that lets married people combine both surnames into a double-barrelled name; **Nein** = rejecting the final law that lets married people use a double-barrelled surname. _(read by the free session judge)_

### [x] `nr-35942` Vote final

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = passes the bill allowing couples to use double-barrelled surnames when they marry, in the final vote; **Nein** = rejects the bill allowing couples to use double-barrelled surnames when they marry, in the final vote. _(read by the free session judge)_

### [x] `sr-7917` Abstimmung über die Motion

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): migration: out of 5CA scope; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to accept a motion asking that family reunification be refused where the marriage was a proxy marriage, as its author proposed; **Nein** = to reject that motion, as the Federal Council recommended. _(read by the free session judge)_

### [x] `nr-35087` Antrag der Mehrheit und des Bundesrates (Ablehnung der Motion)

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for the committee majority's and the Federal Council's proposal (to reject) on 25.3945 (Mo. 25.3945 monitoring of assisted suicide; same two misses as 25.3944); **Nein** = for the committee minority's proposal (to accept). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7709` Gesamtabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to adopt, in the overall vote, the federal law allowing double surnames at marriage; **Nein** = to reject that federal law in the overall vote. _(read by the free session judge)_

### [x] `sr-7705` Abstimmung über das Eintreten

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to go ahead and debate the bill allowing double surnames at marriage, as the committee majority proposed; **Nein** = not to take up the double-surnames bill for debate, as the committee minority led by Schwander proposed. _(read by the free session judge)_

### [x] `sr-7646` Abstimmung über die Motion

- Ja +2 / Nein -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for the committee's proposal (to accept) on 25.3945 (Mo. 25.3945 monitoring of assisted suicide; same two misses as 25.3944); **Nein** = for a member's proposal (to reject). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7645` Abstimmung über die Motion

- Ja +2 / Nein -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for the committee's proposal (to accept) on 25.3944 (Mo. 25.3944 Rahmenregulierung im Bereich des assistierten Suizids); **Nein** = for a member's proposal (to reject). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7555` Schlussabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for adopting 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7554` Schlussabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for adopting 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-34677` Schlussabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for adopting 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-34676` Schlussabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for adopting it (to accept) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7406` Art. 2

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for the committee majority's proposal (as the National Council decided) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (gem. BR). _(by rule, from the vote's wording and the bill)_

### [x] `nr-34363` Art. 2

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for the committee majority's proposal (to accept) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (to reject). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7374` Schlussabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: area 1 tagged on a disability-insurance bill; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = for adopting the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-34216` Schlussabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: area 1 tagged on a disability-insurance bill; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = for adopting the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7302` Abstimmung über die Motion

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): migration: out of 5CA scope; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = voted to accept the motion, as its author proposed, to align family reunification rules with Swiss interests, learning from Denmark and Sweden; **Nein** = voted with the Federal Council to reject the motion on aligning family reunification rules with Swiss interests. _(read by the free session judge)_

### [x] `sr-7283` Gesamtabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for adopting 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7253` Abstimmung über das Eintreten

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for the committee majority's proposal (Eintreten) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Nichteintreten). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7252` Gesamtabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: area 1 tagged on a disability-insurance bill; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = for adopting the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33655` Gesamtabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: area 1 tagged on a disability-insurance bill; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = for adopting the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33383` Gesamtabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for adopting 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33375` Eintreten

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for the committee majority's proposal (Eintreten) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Nichteintreten). _(by rule, from the vote's wording and the bill)_

### [x] `nr-32789` Gesamtabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to pass the bill allowing double surnames at marriage as a whole; **Nein** = to reject the bill allowing double surnames at marriage as a whole. _(read by the free session judge)_

### [x] `nr-32238` Eintreten

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to take up the bill allowing double surnames at marriage and move on to debating its detail; **Nein** = to decline to take up the bill allowing double surnames at marriage, so it goes no further. _(read by the free session judge)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `nr-34122` 2025-03-17 Eintreten
- `sr-7166` 2024-12-18 Abstimmung über die Motion
- `sr-7165` 2024-12-18 Abstimmung über die Motion
- `sr-6685` 2024-09-10 Abstimmung über das Eintreten
- `nr-32805` 2024-06-10 Gesamtabstimmung
- `nr-32804` 2024-06-10 Art. 42 Abs. 2 (gilt auch für Art. 58b Abs. 4)
- `nr-32803` 2024-06-10 Art. 42 Abs. 1
- `nr-32802` 2024-06-10 Art. 42 Abs. 1
- `nr-32801` 2024-06-10 Eintreten

## Bill directions on file (inputs to the drafts; they place nobody)

- `23.4408` with: Mo. 23.4408 Stopp der Gender-Ideologie: protect minors from hasty sex-change procedures. 'Geschlechtsumwandlung' is not a term in taxonomy-de. (draft)
- `25.4892` with: Po. 25.4892 binding age verification against online pornography for minors. Neither 'Pornografie' nor 'Altersverifikation' is a German term; the French list has 'vérification de l'âge' but the French  (draft)
- `26.3310` with: Mo. 26.3310 Situation verfolgter Christen berücksichtigen. The German list has 'Verfolgung von Christen' and 'Christenverfolgung', not the participle. (draft)
- `24.026` against: Replaces joint taxation of married couples with individual taxation, which family groups say penalises single-earner families and removes marriage as the tax unit; passing it is against CitizenGO. (confirmed)
- `25.3944` with: Motion asking for a federal framework on assisted suicide with conditions, a procedure and oversight, aimed at curbing its growth; passing it restrains assisted suicide. (confirmed)
- `25.3945` with: Motion to record the number and circumstances of assisted suicides, including foreigners and organisations, to check problematic trends; passing it supports scrutiny of assisted suicide. (confirmed)

