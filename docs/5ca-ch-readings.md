# Switzerland 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for ch in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc ch --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc ch --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/ch_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 1 procedural (evidence only), 51 need reading, 52 confirmed (14 automatically). 46 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Procedural (evidence only once confirmed)

### [ ] `nr-33377` Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)

- 2024-09-25; Not scored (amendment reading, 2026-10-12): Competing minority proposals on the federal income-tax tariff table in article 36 of the individual taxation law; rate detail with no direct CitizenGO stake.
- Meaning: **Ja** = to adopt article 36 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `nr-38765` 2026-09-22 Proposition de la majorité et du CF (Adopter la motion) [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 25.4557: CitizenGO's position on 'Klare Integrationspflichten gegen häusliche Gewalt im Asyl-, Ausländer- und Bürgerrecht' needs a human
  - Meaning: **Ja** = to adopt the motion “Klare Integrationspflichten gegen häusliche Gewalt im Asyl-, Ausländer- und Bürgerrecht”; **Nein** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `nr-36346` 2026-06-11 Proposition de la majorité (adopter la motion) [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 25.4039: CitizenGO's position on 'Kein Familiennachzug bei Stellvertreterehen' needs a human reading. Add a `bill_directions` line or wr
  - Meaning: **Ja** = to adopt the motion “Proposition de la majorité (adopter la motion)”; **Nein** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `nr-36318` 2026-06-09 Proposition de la majorité (donner suite à l'initiative) [other]: The kind of vote could not be read from its wording ('Proposition de la majorité (donner suite à l'initiative)'): read the question put, then write yea/nay.
- `nr-35936` 2026-03-20 Proposition de la commission (ne pas donner suite) [amendment]: An amendment, an article or one point ('Proposition de la commission (ne pas donner suite)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = to adopt the amendment or part put to the vote (“Proposition de la commission (ne pas donner suite)”) on the text “Annexion von Bergkarabach. Freilassung der politischen Gefangenen in Aserbaidschan”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-34997` 2025-09-24 Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5) [amendment]: An amendment, an article or one point ('Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5)'): which side is ours depends on its text, which the store does not hold. Read i
  - **Read, side unclear:** Detail of survivors' pension reform under the AHV (widows and widowers, benefits for children); a family-policy question, but direction pulls both ways and text not read, so no safe call.
  - Meaning: **Ja** = to adopt article 35 of the text “Änderung des Bundesgesetzes über die Alters- und Hinterlassenenversicherung (Anpassung…”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-34996` 2025-09-24 Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5) [amendment]: An amendment, an article or one point ('Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5)'): which side is ours depends on its text, which the store does not hold. Read i
  - **Read, side unclear:** Detail of survivors' pension reform under the AHV (widows and widowers, benefits for children); a family-policy question, but direction pulls both ways and text not read, so no safe call.
  - Meaning: **Ja** = to adopt article 35 of the text “Änderung des Bundesgesetzes über die Alters- und Hinterlassenenversicherung (Anpassung…”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-34995` 2025-09-24 Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5) [amendment]: An amendment, an article or one point ('Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5)'): which side is ours depends on its text, which the store does not hold. Read i
  - **Read, side unclear:** Detail of survivors' pension reform under the AHV (widows and widowers, benefits for children); a family-policy question, but direction pulls both ways and text not read, so no safe call.
  - Meaning: **Ja** = to adopt article 35 of the text “Änderung des Bundesgesetzes über die Alters- und Hinterlassenenversicherung (Anpassung…”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-34993` 2025-09-24 Art. 22ter (gilt auch für Art. 33bis Abs. 5, Art. 35ter, Art. 37bis, Art. 40 Abs. 3, Art. 41 Abs. 1, Art. 43 A [amendment]: An amendment, an article or one point ('Art. 22ter (gilt auch für Art. 33bis Abs. 5, Art. 35ter, Art. 37bis, Art. 40 Abs. 3, Art. 41 Abs. 1, Art. 43 Abs. 3, Zif'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Detail of survivors' pension reform under the AHV (widows and widowers, benefits for children); a family-policy question, but direction pulls both ways and text not read, so no safe call.
  - Meaning: **Ja** = to adopt article 22ter of the text “Änderung des Bundesgesetzes über die Alters- und Hinterlassenenversicherung (Anpassung…”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sr-7405` 2025-06-03 Art. 110 Abs. 2 und 3 DGB (gilt auch für Art. 114 Abs. 1, 132a, 140a, 147 Abs. 1 Einleitungssatz, Bst. d, Abs. [amendment]: An amendment, an article or one point ('Art. 110 Abs. 2 und 3 DGB (gilt auch für Art. 114 Abs. 1, 132a, 140a, 147 Abs. 1 Einleitungssatz, Bst. d, Abs. 2 zweiter'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 110 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sr-7404` 2025-06-03 Art. 36 Abs. 1 DBG (ebenso Art. 205g Abs. 3) [amendment]: An amendment, an article or one point ('Art. 36 Abs. 1 DBG (ebenso Art. 205g Abs. 3)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 36 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sr-7403` 2025-06-03 Art. 33b DBG (ebenso Art. 35 Abs. 1 Bst. a und b, Abs. 4, Art. 36 Abs. 2bis DBG sowie Art. 9a StHG) [amendment]: An amendment, an article or one point ('Art. 33b DBG (ebenso Art. 35 Abs. 1 Bst. a und b, Abs. 4, Art. 36 Abs. 2bis DBG sowie Art. 9a StHG)'): which side is ours depends on its text, which the store does not hold. Read i
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 33b of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-34361` 2025-05-07 Art. 36 Abs. 1 (gilt auch für Art. 205g Abs. 3) [amendment]: An amendment, an article or one point ('Art. 36 Abs. 1 (gilt auch für Art. 205g Abs. 3)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 36 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-34360` 2025-05-07 Art. 110 Abs. 2 und 3 (gilt auch für Art. 114 Abs. 1, Art. 132a, Art. 140a, Art. 147 Abs 1 Einleitungssatz, Bs [amendment]: An amendment, an article or one point ('Art. 110 Abs. 2 und 3 (gilt auch für Art. 114 Abs. 1, Art. 132a, Art. 140a, Art. 147 Abs 1 Einleitungssatz, Bst. d, Abs.'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 110 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-34359` 2025-05-07 Art. 33b (gilt auch für 35 Abs. 1 Bst. a und b, Art. 36 Abs. 2bis DBG sowie Art. 9a StHG [amendment]: An amendment, an article or one point ('Art. 33b (gilt auch für 35 Abs. 1 Bst. a und b, Art. 36 Abs. 2bis DBG sowie Art. 9a StHG'): which side is ours depends on its text, which the store does not hold. Read it, then wri
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 33b of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sr-7282` 2025-03-10 Art. 124 Abs. 1bis DBG [amendment]: An amendment, an article or one point ('Art. 124 Abs. 1bis DBG'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 124 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sr-7281` 2025-03-10 Konzeptantrag Würth. DBG: Art. 110 Abs. 2, Art. 114 Abs. 1, Art. 132a (neu), Art. 140a (neu), Art. 147 Abs. 1  [amendment]: An amendment, an article or one point ('Konzeptantrag Würth. DBG: Art. 110 Abs. 2, Art. 114 Abs. 1, Art. 132a (neu), Art. 140a (neu), Art. 147 Abs. 1 Bst. d (ne'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Concept motion on tax procedure (joint filing and assessment) under the individual taxation bill; effect on married couples unclear and full text not read.
  - Meaning: **Ja** = to adopt the amendment or part put to the vote (“Konzeptantrag Würth. DBG: Art. 110 Abs. 2, Art. 114 Abs. 1, Art. 132a…”) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual…; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sr-7280` 2025-03-10 Art. 36 Abs. 1 DBG [amendment]: An amendment, an article or one point ('Art. 36 Abs. 1 DBG'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 36 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sr-7279` 2025-03-10 Art. 36 Abs. 1 DBG [amendment]: An amendment, an article or one point ('Art. 36 Abs. 1 DBG'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 36 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sr-7255` 2025-03-04 Art. 33b Abs. 1 + 2 DBG [amendment]: An amendment, an article or one point ('Art. 33b Abs. 1 + 2 DBG'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 33b of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sr-7254` 2025-03-04 Art. 33 Abs. 3bis DBG [amendment]: An amendment, an article or one point ('Art. 33 Abs. 3bis DBG'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 33 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sr-7179` 2024-12-18 Abstimmung über die pa. Iv. 21.513, 21.514, 21.515, 21.516, 21.522 und 21.527 [other]: The kind of vote could not be read from its wording ('Abstimmung über die pa. Iv. 21.513, 21.514, 21.515, 21.516, 21.522 und 21.527'): read the question put, then write yea/nay.
- `nr-33381` 2024-09-25 Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel) [amendment]: An amendment, an article or one point ('Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 36 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-33380` 2024-09-25 Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel) [amendment]: An amendment, an article or one point ('Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 36 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-33379` 2024-09-25 Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel) [amendment]: An amendment, an article or one point ('Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 36 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-33378` 2024-09-25 Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel) [amendment]: An amendment, an article or one point ('Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Competing options on the tax tariff or deduction detail of individual taxation; the family-policy effect pulls both ways and I did not read the full Fahne text, so no safe call.
  - Meaning: **Ja** = to adopt article 36 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-33335` 2024-09-24 Antrag der Mehrheit (Abschreibung) [other]: The kind of vote could not be read from its wording ('Antrag der Mehrheit (Abschreibung)'): read the question put, then write yea/nay.
- `sr-6450` 2024-05-27 Art. 8 Ziff. 47quinquies [amendment]: An amendment, an article or one point ('Art. 8 Ziff. 47quinquies'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = to adopt article 8 of the text “Art. 8 Ziff. 47quinquies”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-32372` 2024-04-16 Art. 8 Ziff. 47quater [amendment]: An amendment, an article or one point ('Art. 8 Ziff. 47quater'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = to adopt article 8 of the text “Art. 8 Ziff. 47quater”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-32369` 2024-04-16 Art. 8 Ziff. 45bis [amendment]: An amendment, an article or one point ('Art. 8 Ziff. 45bis'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = to adopt article 8 of the text “Art. 8 Ziff. 45bis”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sr-6406` 2024-03-13 Abstimmung über Punkt 1 der Motion [other]: The kind of vote could not be read from its wording ('Abstimmung über Punkt 1 der Motion'): read the question put, then write yea/nay.
- `nr-32003` 2024-03-05 (gilt auch für 22.311 Kt. Iv. BS) [other]: The kind of vote could not be read from its wording ('(gilt auch für 22.311 Kt. Iv. BS)'): read the question put, then write yea/nay.
- `sr-6341` 2024-02-28 Eintreten [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 21.504: CitizenGO's position on 'Bei häuslicher Gewalt die Härtefallpraxis nach Artikel 50 AIG garantieren' needs a human reading. Add a
  - Meaning: **Ja** = to enter into the matter on the text “Bei häuslicher Gewalt die Härtefallpraxis nach Artikel 50 AIG garantieren”, opening its detailed reading; **Nein** = against entering into it, which rejects it at this stage. _(by rule, from the vote's wording and the bill)_
- `nr-31644` 2023-12-19 Eintreten [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 21.504: CitizenGO's position on 'Bei häuslicher Gewalt die Härtefallpraxis nach Artikel 50 AIG garantieren' needs a human reading. Add a
  - Meaning: **Ja** = to enter into the matter on the text “Bei häuslicher Gewalt die Härtefallpraxis nach Artikel 50 AIG garantieren”, opening its detailed reading; **Nein** = against entering into it, which rejects it at this stage. _(by rule, from the vote's wording and the bill)_
- `nr-31475` 2023-12-06 Gilt auch für: 21.514, 21.515, 21.516, 21.522, 21.527 [other]: The kind of vote could not be read from its wording ('Gilt auch für: 21.514, 21.515, 21.516, 21.522, 21.527'): read the question put, then write yea/nay.
- `nr-28996` 2022-06-16 Antrag der Mehrheit (keine Folge geben) [other]: The kind of vote could not be read from its wording ('Antrag der Mehrheit (keine Folge geben)'): read the question put, then write yea/nay.
- `nr-28987` 2022-06-16 Antrag der Mehrheit und des Bundesrates (Anahme der Motion) [other]: The kind of vote could not be read from its wording ('Antrag der Mehrheit und des Bundesrates (Anahme der Motion)'): read the question put, then write yea/nay.
- `nr-25923` 2020-12-18 Schlussabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.468: CitizenGO's position on 'Ehe für alle' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Ja** = to pass the text “Schlussabstimmung” as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_
- `nr-25709` 2020-12-09 Art. 252 Abs. 2 (gilt auch für Gliederungstitel vor Art. 255, Art. 255 Randtitel, Art. 255a, Art. 256 Randtite [amendment]: An amendment, an article or one point ('Art. 252 Abs. 2 (gilt auch für Gliederungstitel vor Art. 255, Art. 255 Randtitel, Art. 255a, Art. 256 Randtitel und Art.'): which side is ours depends on its text, which the store 
  - Meaning: **Ja** = to adopt article 252 of the text “Art. 252 Abs. 2 (gilt auch für Gliederungstitel vor Art. 255, Art. 255 Randtitel, Art.…”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-25708` 2020-12-09 Art. 252 Abs. 2 (gilt auch für Art. 255 Randtitel I, Art. 255a, Art. 256 Randtitel und Art. 24 Abs. 3 FMedG) [amendment]: An amendment, an article or one point ('Art. 252 Abs. 2 (gilt auch für Art. 255 Randtitel I, Art. 255a, Art. 256 Randtitel und Art. 24 Abs. 3 FMedG)'): which side is ours depends on its text, which the store does not hol
  - Meaning: **Ja** = to adopt article 252 of the text “Art. 252 Abs. 2 (gilt auch für Art. 255 Randtitel I, Art. 255a, Art. 256 Randtitel und…”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-24487` 2020-06-19 Vote final [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `
  - Meaning: **Ja** = to pass the text “Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag” as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_
- `nr-24486` 2020-06-19 Vote final [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `
  - Meaning: **Ja** = to pass the text “Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag” as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_
- `nr-24416` 2020-06-17 Art. 2 [amendment]: An amendment, an article or one point ('Art. 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = to adopt article 2 of the text “Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-24348` 2020-06-11 Vote sur l'ensemble [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.468: CitizenGO's position on 'Ehe für alle' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Ja** = to pass the text “Vote sur l'ensemble” as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_
- `nr-24347` 2020-06-11 Art. 252, al. 2 (vaut aussi pour le titre précédent l'art. 255 et pour l'art. 259a [amendment]: An amendment, an article or one point ('Art. 252, al. 2 (vaut aussi pour le titre précédent l'art. 255 et pour l'art. 259a'): which side is ours depends on its text, which the store does not hold. Read it, then write yea
  - Meaning: **Ja** = to adopt article 252 of the text “Art. 252, al. 2 (vaut aussi pour le titre précédent l'art. 255 et pour l'art. 259a”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-24346` 2020-06-11 Art. 92 (vaut aussi pour art. 96 et 97, 98, al. 1, art. 102, al. 2, art. 105, ch. 1, art 160, al. 2 et 3, art. [amendment]: An amendment, an article or one point ('Art. 92 (vaut aussi pour art. 96 et 97, 98, al. 1, art. 102, al. 2, art. 105, ch. 1, art 160, al. 2 et 3, art. 163, al. '): which side is ours depends on its text, which the store 
  - Meaning: **Ja** = to adopt article 92 of the text “Art. 92 (vaut aussi pour art. 96 et 97, 98, al. 1, art. 102, al. 2, art. 105, ch. 1, art…”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-24345` 2020-06-11 Proposition de la majorité (entrer en matière) [other]: The kind of vote could not be read from its wording ('Proposition de la majorité (entrer en matière)'): read the question put, then write yea/nay.
- `nr-23561` 2019-12-12 Vote sur l'ensemble [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `
  - Meaning: **Ja** = to pass the text “Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag” as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_
- `nr-23560` 2019-12-12 Art. 3a. 3. Loi fédérale sur la coopération au développement et l'aide humanitaire internationales: art. 5, al [amendment]: An amendment, an article or one point ('Art. 3a. 3. Loi fédérale sur la coopération au développement et l'aide humanitaire internationales: art. 5, al. 2, let. '): which side is ours depends on its text, which the store 
  - Meaning: **Ja** = to adopt article 3a of the text “Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-23559` 2019-12-12 Art. 3a. 2. Loi sur l'égalité: art. 14, al. 2, let. e [amendment]: An amendment, an article or one point ('Art. 3a. 2. Loi sur l'égalité: art. 14, al. 2, let. e'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = to adopt article 3a of the text “Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-23558` 2019-12-12 Art. 3a. 1. Loi fédérale sur les étrangers et l'intégration: art. 58, al. 3 [amendment]: An amendment, an article or one point ('Art. 3a. 1. Loi fédérale sur les étrangers et l'intégration: art. 58, al. 3'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = to adopt article 3a of the text “Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `nr-23557` 2019-12-12 Entrer en matière [other]: The kind of vote could not be read from its wording ('Entrer en matière'): read the question put, then write yea/nay.

## Confirmed

### [x] `nr-36076` Adopter le postulat

- Ja +2 / Nein -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = to adopt the motion 25.4892 (Po. 25.4892 binding age verification against online pornography for minors); **Nein** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `sr-8204` Schlussabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to pass the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)” as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-35942` Vote final

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to pass the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)” as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-8156` Abstimmung über alle noch offenen Bestimmungen

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt the amendment or part put to the vote (“Abstimmung über alle noch offenen Bestimmungen”) on the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-35734` Art. 30a, Art. 119, Art. 160 Titre, al. 2, 2bis et 3, Art. 160 Titre, al. 2, 2bis et 3, Art. 160b, Art. 270, al. 1-3, Art. 270a, al. 1 à 5, Tit. fin. art. 8a, T

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 30a of the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `sr-8082` Art. 30a

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 30a of the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `sr-8081` Art. 30a

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 30a of the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-35377` Proposition de la commission (maintenir)

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt the amendment or part put to the vote (“Proposition de la commission (maintenir)”) on the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7917` Abstimmung über die Motion

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): migration: out of 5CA scope; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to adopt the motion “Abstimmung über die Motion”; **Nein** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `nr-35087` Antrag der Mehrheit und des Bundesrates (Ablehnung der Motion)

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = to reject 25.3945 (Mo. 25.3945 monitoring of assisted suicide; same two misses as 25.3944) outright at this stage (a motion to reject); **Nein** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7709` Gesamtabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to pass the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)” as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7708` Art. 160 (gilt auch für die Bestimmungen in der Klammer)

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 160 of the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7707` Art. 160 (gilt auch für die Bestimmungen in der Klammer)

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 160 of the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7706` Art. 160 (gilt auch für die Bestimmungen in der Klammer)

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 160 of the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7705` Abstimmung über das Eintreten

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to enter into the matter on the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”, opening its detailed reading; **Nein** = against entering into it, which rejects it at this stage. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7646` Abstimmung über die Motion

- Ja +2 / Nein -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = to adopt the motion 25.3945 (Mo. 25.3945 monitoring of assisted suicide; same two misses as 25.3944); **Nein** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7645` Abstimmung über die Motion

- Ja +2 / Nein -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = to adopt the motion 25.3944 (Mo. 25.3944 Rahmenregulierung im Bereich des assistierten Suizids); **Nein** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7555` Schlussabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = to pass 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…) as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7554` Schlussabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = to pass 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…) as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-34677` Schlussabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = to pass 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…) as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-34676` Schlussabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = to pass 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…) as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7406` Art. 2

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = to adopt article 2 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-34363` Art. 2

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = to adopt article 2 of 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7374` Schlussabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: area 1 tagged on a disability-insurance bill; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to pass the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…” as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-34216` Schlussabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: area 1 tagged on a disability-insurance bill; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to pass the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…” as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7302` Abstimmung über die Motion

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): migration: out of 5CA scope; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to adopt the motion “Von Dänemark und Schweden lernen. Familiennachzug auf die Interessen der Schweiz…”; **Nein** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7283` Gesamtabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = to pass 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…) as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7253` Abstimmung über das Eintreten

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = to enter into the matter on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…), opening its detailed reading; **Nein** = against entering into it, which rejects it at this stage. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7252` Gesamtabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: area 1 tagged on a disability-insurance bill; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to pass the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…” as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33655` Gesamtabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: area 1 tagged on a disability-insurance bill; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to pass the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…” as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33654` Art. 13a Abs. 3

- out of play: Not scored (amendment reading, 2026-10-12): Early intervention for autism under the disability insurance law; unrelated to CitizenGO's areas (the abortion label looks mistaken).; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 13a of the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33653` Art. 52e (gilt auch für Ziff. II 1. IVG Art. 14septies, Art. 4octies, Übergangsbestimmung Abs. 2-3 Ziff. III Abs. 5bis und 5ter und Entwurf 2)

- out of play: Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 52e of the text “Bundesgesetz über die Krankenversicherung (KVG) (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33652` Art. 52d Abs. 2bis (gilt auch für Ziff. II 1. IVG Art. 14ter Abs. 3 Bst. bbis, Art. 14sexies Abs. 2bis )

- out of play: Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 52d of the text “Bundesgesetz über die Krankenversicherung (KVG) (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33651` Art. 52d Abs. 1 (gilt auch für Ziffer II 1. IVG Art. 14sexies Abs. 1)

- out of play: Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 52d of the text “Bundesgesetz über die Krankenversicherung (KVG) (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33650` Art. 52d Abs. 1 (gilt auch für Ziffer II 1. IVG Art. 14sexies Abs. 1)

- out of play: Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 52d of the text “Bundesgesetz über die Krankenversicherung (KVG) (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33649` Art. 52c (gilt auch für Ziff. II 1. IVG Art. 14quinquies Abs. 2-4, Übergangsbestimmung Abs. 1; Ziff. III Abs. 5)

- out of play: Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 52c of the text “Bundesgesetz über die Krankenversicherung (KVG) (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33383` Gesamtabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = to pass 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…) as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33382` Ziffer römisch II Abs. 1 bis 3

- out of play: Not scored (amendment reading, 2026-10-12): Concerns the entry-into-force and transitional paragraphs of the individual taxation bill; a drafting and timing matter with no direct CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt the amendment or part put to the vote (“Ziffer römisch II Abs. 1 bis 3”) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33375` Eintreten

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = to enter into the matter on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…), opening its detailed reading; **Nein** = against entering into it, which rejects it at this stage. _(by rule, from the vote's wording and the bill)_

### [x] `nr-32789` Gesamtabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to pass the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)” as a whole; **Nein** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-32788` Art. 270a Abs. 5

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 270a of the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-32787` Art. 270 Abs. 2 (gilt auch für Art. 270a Abs. 2)

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 270 of the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-32786` Art. 160a (gilt auch für Art. 270, 270a, 271 Abs. 1 und 2 SchlT Art. 13d sowie Art. 13e und n37c PartG)

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 160a of the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-32785` Art. 160 Abs. 4 (gilt auch für Art. 8abis Abs. 1 SchlT ZGB, Art. 37b Abs. 3 PartG und Art. 2 Abs. 4 AwG)

- out of play: Not scored (amendment reading, 2026-10-12): Keeps the committee text rather than deleting a double-surname provision in art. 160; marriage naming rules, no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt article 160 of the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-32784` Rückweisungsantrag

- out of play: Not scored (amendment reading, 2026-10-12): Vote on whether to send the double-surname bill back to committee; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt the amendment or part put to the vote (“Rückweisungsantrag”) on the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-32783` Rückweisungsantrag

- out of play: Not scored (amendment reading, 2026-10-12): Vote on whether to send the double-surname bill back to committee; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt the amendment or part put to the vote (“Rückweisungsantrag”) on the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-32243` Rückweisungsantrag

- out of play: Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt the amendment or part put to the vote (“Rückweisungsantrag”) on the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-32242` Rückweisungsantrag

- out of play: Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt the amendment or part put to the vote (“Rückweisungsantrag”) on the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-32241` Rückweisungsantrag

- out of play: Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt the amendment or part put to the vote (“Rückweisungsantrag”) on the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-32240` Rückweisungsantrag

- out of play: Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt the amendment or part put to the vote (“Rückweisungsantrag”) on the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-32239` Rückweisungsantrag

- out of play: Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to adopt the amendment or part put to the vote (“Rückweisungsantrag”) on the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”; **Nein** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `nr-32238` Eintreten

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to enter into the matter on the text “Schweizerisches Zivilgesetzbuch (Doppelnamen bei der Eheschliessung)”, opening its detailed reading; **Nein** = against entering into it, which rejects it at this stage. _(by rule, from the vote's wording and the bill)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `nr-38908` 2026-10-01 Point 6
- `nr-38907` 2026-10-01 Point 5
- `nr-38906` 2026-10-01 Point 4
- `nr-38905` 2026-10-01 Point 3
- `nr-38904` 2026-10-01 Point 2
- `nr-38901` 2026-10-01 Point 1
- `sr-8132` 2026-03-10 Abstimmung über die Motion
- `nr-35019` 2025-09-25 Antrag der Mehrheit (Annahme der Motion)
- `nr-35018` 2025-09-25 Antrag der Mehrheit (Annahme der Motion)
- `nr-35016` 2025-09-25 Antrag der Mehrheit (Annahme der Motion)
- `sr-7488` 2025-06-16 Abstimmung über die Motion
- `sr-7487` 2025-06-16 Abstimmung über die Motion
- `nr-34122` 2025-03-17 Eintreten
- `sr-7305` 2025-03-13 Abstimmung über die Motion
- `sr-7304` 2025-03-13 Abstimmung über die Motion
- `sr-7166` 2024-12-18 Abstimmung über die Motion
- `sr-7165` 2024-12-18 Abstimmung über die Motion
- `sr-6893` 2024-09-25 Abstimmung über die Motion
- `sr-6685` 2024-09-10 Abstimmung über das Eintreten
- `nr-32805` 2024-06-10 Gesamtabstimmung
- `nr-32804` 2024-06-10 Art. 42 Abs. 2 (gilt auch für Art. 58b Abs. 4)
- `nr-32803` 2024-06-10 Art. 42 Abs. 1
- `nr-32802` 2024-06-10 Art. 42 Abs. 1
- `nr-32801` 2024-06-10 Eintreten
- `nr-32537` 2024-05-27 Buchstabe c
- `nr-32536` 2024-05-27 Buchstabe a
- `nr-27606` 2021-10-01 Schlussabstimmung
- `nr-27605` 2021-10-01 Schlussabstimmung
- `nr-26640` 2021-05-05 Art. 2
- `nr-26635` 2021-05-05 Gesamtabstimmung
- `nr-26633` 2021-05-05 Art. 18 Abs. 1 Bst. d
- `nr-26632` 2021-05-05 Art. 10a Abs. 7
- `nr-26631` 2021-05-05 Art. 10a Abs. 6
- `nr-26628` 2021-05-05 Art. 10 Abs. 1
- `nr-26627` 2021-05-05 Art. 8b Sachüberschrift
- `nr-26626` 2021-05-05 Art. 8 Abs. 5
- `nr-26625` 2021-05-05 Art. 8 Abs. 3
- `nr-26624` 2021-05-05 Art. 8 Abs. 3
- `nr-26623` 2021-05-05 Art. 8 Abs. 2 (gilt auch für Art. 8abis, Art. 8b Abs. 1, 3 und 4, Art. 10a Abs. 1 2. Teilsatz und Art. 61 Abs.
- `nr-26621` 2021-05-05 Art. 7a (gilt auch für Art. 10a Abs. 5 Bst. c)
- `nr-26620` 2021-05-05 Eintreten
- `nr-26087` 2021-03-03 Eintreten
- `nr-25223` 2020-09-24 Entrer en matière
- `nr-24491` 2020-06-19 Vote final
- `nr-23544` 2019-12-10 Vote sur l'ensemble
- `nr-23541` 2019-12-10 Art. 1

## Bill directions on file (inputs to the drafts; they place nobody)

- `23.4408` with: Mo. 23.4408 Stopp der Gender-Ideologie: protect minors from hasty sex-change procedures. 'Geschlechtsumwandlung' is not a term in taxonomy-de. (draft)
- `25.4892` with: Po. 25.4892 binding age verification against online pornography for minors. Neither 'Pornografie' nor 'Altersverifikation' is a German term; the French list has 'vérification de l'âge' but the French  (draft)
- `26.3310` with: Mo. 26.3310 Situation verfolgter Christen berücksichtigen. The German list has 'Verfolgung von Christen' and 'Christenverfolgung', not the participle. (draft)
- `24.026` against: Replaces joint taxation of married couples with individual taxation, which family groups say penalises single-earner families and removes marriage as the tax unit; passing it is against CitizenGO. (confirmed)
- `25.3944` with: Motion asking for a federal framework on assisted suicide with conditions, a procedure and oversight, aimed at curbing its growth; passing it restrains assisted suicide. (confirmed)
- `25.3945` with: Motion to record the number and circumstances of assisted suicides, including foreigners and organisations, to check problematic trends; passing it supports scrutiny of assisted suicide. (confirmed)

