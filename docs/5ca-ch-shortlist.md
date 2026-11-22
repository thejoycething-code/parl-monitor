# Switzerland 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-11-08, by rules, no AI call. **This list confirms nothing.** It ranks the 35 readings waiting in `config/ch_stance.yaml` (0 proposed, 0 procedural, 35 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-ch-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

## Top 20

### 1. `nr-24487` Vote final

- **Why first (71 points):** a vote on the whole text; the last such vote on its bill; tier 1; contested: 104-85; split G, M-E, RL (13 against their group); meaning line quotes the source.
- **When / result:** 2020-06-19; Nationalrat; Ja 104, Nein 85, Abstain 9
- **On:** Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag
- **Area:** religious freedom
- **Lobbies:** Ja: S 37, M-E 28, RL 20, GL 16, G 3. Nein: V 55, G 19, RL 7, M-E 3, - 1. Abstain: G 7, S 2
- Meaning: **Ja** = for adopting the text “Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag”; **Nein** = for rejecting the bill. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `bill_directions` line or write yea/nay h
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbo))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-24487` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-24487 --by 'Christopher Joyce'`

### 2. `nr-38765` Proposition de la majorité et du CF (Adopter la motion)

- **Why first (66 points):** a vote on the whole text; the last such vote on its bill; tier 1; split S (1 against their group); meaning line quotes the source; recent.
- **When / result:** 2026-09-22; Nationalrat; Ja 166, Nein 24, Abstain 5
- **On:** Klare Integrationspflichten gegen häusliche Gewalt im Asyl-, Ausländer- und Bürgerrecht
- **Area:** sex-based rights, migration
- **Lobbies:** Ja: V 64, S 35, M-E 29, RL 27, GL 11. Nein: G 23, S 1. Abstain: S 5
- Meaning: **Ja** = for the committee majority's proposal (Adopter la motion) on the text “Klare Integrationspflichten gegen häusliche Gewalt im Asyl-, Ausländer- und Bürgerrecht”; **Nein** = for the committee minority's proposal (to reject). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 25.4557: CitizenGO's position on 'Klare Integrationspflichten gegen häusliche Gewalt im Asyl-, Ausländer- und Bürgerrecht' needs a human reading. Add a `bill_directions` line o
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 25.4557: CitizenGO's position on 'Klare Integrationspfli))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-38765` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-38765 --by 'Christopher Joyce'`

### 3. `nr-25923` Schlussabstimmung

- **Why first (64 points):** a vote on the whole text; the last such vote on its bill; tier 1; split M-E, V (27 against their group); meaning line quotes the source.
- **When / result:** 2020-12-18; Nationalrat; Ja 136, Nein 48, Abstain 9
- **On:** Ehe für alle
- **Area:** conversion practices, sex-based rights, marriage and family, migration
- **Lobbies:** Ja: S 36, RL 29, G 28, GL 15, V 15, M-E 12, - 1. Nein: V 34, M-E 14. Abstain: V 5, M-E 4
- Meaning: **Ja** = for adopting the text “Ehe für alle”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.468: CitizenGO's position on 'Ehe für alle' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.468: CitizenGO's position on 'Ehe für alle' needs a h))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-25923` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-25923 --by 'Christopher Joyce'`

### 4. `nr-36346` Proposition de la majorité (adopter la motion)

- **Why first (62 points):** a vote on the whole text; the last such vote on its bill; tier 1; split M-E (3 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-06-11; Nationalrat; Ja 111, Nein 72, Abstain 5
- **On:** Kein Familiennachzug bei Stellvertreterehen
- **Area:** marriage and family, migration
- **Lobbies:** Ja: V 61, RL 27, M-E 23. Nein: S 38, G 23, GL 8, M-E 3. Abstain: M-E 2, V 2, GL 1
- Meaning: **Ja** = for the committee majority's proposal (adopter la motion) on the text “Kein Familiennachzug bei Stellvertreterehen”; **Nein** = for the committee minority's proposal (to reject). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 25.4039: CitizenGO's position on 'Kein Familiennachzug bei Stellvertreterehen' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 25.4039: CitizenGO's position on 'Kein Familiennachzug b))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-36346` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-36346 --by 'Christopher Joyce'`

### 5. `nr-24486` Vote final

- **Why first (61 points):** a vote on the whole text; tier 1; contested: 113-77; split GL, M-E, RL (12 against their group); meaning line quotes the source.
- **When / result:** 2020-06-19; Nationalrat; Ja 113, Nein 77, Abstain 7
- **On:** Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag
- **Area:** religious freedom
- **Lobbies:** Ja: S 37, G 28, RL 24, GL 14, M-E 9, - 1. Nein: V 55, M-E 19, RL 2, GL 1. Abstain: S 2, M-E 2, RL 1, G 1, GL 1
- Meaning: **Ja** = for adopting the text “Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag”; **Nein** = for rejecting the bill. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `bill_directions` line or write yea/nay h
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbo))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-24486` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-24486 --by 'Christopher Joyce'`

### 6. `nr-23561` Vote sur l'ensemble

- **Why first (61 points):** a vote on the whole text; tier 1; contested: 105-82; split G, RL (19 against their group); meaning line quotes the source.
- **When / result:** 2019-12-12; Nationalrat; Ja 105, Nein 82, Abstain 7
- **On:** Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag
- **Area:** religious freedom
- **Lobbies:** Ja: S 36, M-E 30, GL 15, G 14, RL 9, - 1. Nein: V 55, RL 17, G 10. Abstain: G 4, S 3
- Meaning: **Ja** = for adopting the text “Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag”; **Nein** = for rejecting the bill. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `bill_directions` line or write yea/nay h
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbo))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-23561` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-23561 --by 'Christopher Joyce'`

### 7. `nr-24348` Vote sur l'ensemble

- **Why first (54 points):** a vote on the whole text; tier 1; split M-E, V (21 against their group); meaning line quotes the source.
- **When / result:** 2020-06-11; Nationalrat; Ja 132, Nein 52, Abstain 13
- **On:** Ehe für alle
- **Area:** conversion practices, sex-based rights, marriage and family, migration
- **Lobbies:** Ja: S 39, G 29, RL 26, GL 16, V 11, M-E 10, - 1. Nein: V 34, M-E 18. Abstain: V 10, M-E 2, RL 1
- Meaning: **Ja** = for the committee majority's proposal on the text “Ehe für alle”; **Nein** = for the committee minority's proposal. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.468: CitizenGO's position on 'Ehe für alle' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.468: CitizenGO's position on 'Ehe für alle' needs a h))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-24348` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-24348 --by 'Christopher Joyce'`

### 8. `sr-6341` Eintreten

- **Why first (52 points):** a vote on the whole text; the last such vote on its bill; tier 1; split RL (3 against their group); meaning line quotes the source.
- **When / result:** 2024-02-28; Ständerat; Ja; Ja 31, Nein 10, Abstain 1
- **On:** Bei häuslicher Gewalt die Härtefallpraxis nach Artikel 50 AIG garantieren
- **Area:** abortion, sex-based rights, marriage and family, migration, prostitution and trafficking
- **Lobbies:** Ja: M-E 13, S 8, RL 6, G 3, GL 1. Nein: V 7, RL 3. Abstain: M-E 1
- Meaning: **Ja** = for the committee majority's proposal (Eintreten) on the text “Bei häuslicher Gewalt die Härtefallpraxis nach Artikel 50 AIG garantieren”; **Nein** = for the committee minority's proposal (Nichteintreten). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 21.504: CitizenGO's position on 'Bei häuslicher Gewalt die Härtefallpraxis nach Artikel 50 AIG garantieren' needs a human reading. Add a `bill_directions` line or write yea/nay
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 21.504: CitizenGO's position on 'Bei häuslicher Gewalt d))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-6341` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-6341 --by 'Christopher Joyce'`

### 9. `sr-7179` Abstimmung über die pa. Iv. 21.513, 21.514, 21.515, 21.516, 21.522 und 21.527

- **Why first (44 points):** tier 1; close-ish: 18-21; split M-E, RL, S, V (10 against their group); meaning line quotes the source.
- **When / result:** 2024-12-18; Ständerat; Nein; Ja 18, Nein 21, Abstain 2
- **On:** Aufrufe zu Hass und Gewalt aufgrund des Geschlechts müssen strafbar werden
- **Area:** sex-based rights, free speech and civil liberties
- **Lobbies:** Ja: M-E 8, RL 5, V 4, S 1. Nein: S 8, M-E 6, G 3, RL 2, GL 1, V 1. Abstain: M-E 1, V 1
- Meaning: **Ja** = for the committee majority's proposal (keine Folge geben) on the text “Aufrufe zu Hass und Gewalt aufgrund des Geschlechts müssen strafbar werden”; **Nein** = for the committee minority's proposal (Folge geben). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Abstimmung über die pa. Iv. 21.513, 21.514, 21.515, 21.516, 21.522 und 21.527'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Abstimmung über die pa. Iv. 21.513, 21.514, 21.515, 21.516, 21.522 und 21.527'): read ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-7179` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-7179 --by 'Christopher Joyce'`

### 10. `nr-23557` Entrer en matière

- **Why first (42 points):** tier 1; close: 90-94; split G, RL (17 against their group); meaning line quotes the source.
- **When / result:** 2019-12-12; Nationalrat; Ja 90, Nein 94, Abstain 5
- **On:** Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag
- **Area:** religious freedom
- **Lobbies:** Ja: V 52, G 21, RL 16, - 1. Nein: S 34, M-E 28, GL 15, RL 10, G 7. Abstain: S 5
- Meaning: **Ja** = for the committee majority's proposal (ne pas entrer en matière) on the text “Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag”; **Nein** = for the committee minority's proposal (entrer en matière). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Entrer en matière'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Entrer en matière'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-23557` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-23557 --by 'Christopher Joyce'`

### 11. `nr-31644` Eintreten

- **Why first (38 points):** a vote on the whole text; tier 1; meaning line quotes the source.
- **When / result:** 2023-12-19; Nationalrat; Ja 126, Nein 65, Abstain 1
- **On:** Bei häuslicher Gewalt die Härtefallpraxis nach Artikel 50 AIG garantieren
- **Area:** abortion, sex-based rights, marriage and family, migration, prostitution and trafficking
- **Lobbies:** Ja: S 38, M-E 30, RL 26, G 22, GL 10. Nein: V 65. Abstain: V 1
- Meaning: **Ja** = for the committee majority's proposal (Eintreten) on the text “Bei häuslicher Gewalt die Härtefallpraxis nach Artikel 50 AIG garantieren”; **Nein** = for the committee minority's proposal (Nichteintreten). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 21.504: CitizenGO's position on 'Bei häuslicher Gewalt die Härtefallpraxis nach Artikel 50 AIG garantieren' needs a human reading. Add a `bill_directions` line or write yea/nay
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 21.504: CitizenGO's position on 'Bei häuslicher Gewalt d))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-31644` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-31644 --by 'Christopher Joyce'`

### 12. `sr-6406` Abstimmung über Punkt 1 der Motion

- **Why first (37 points):** tier 1; close: 22-21; split M-E, RL (7 against their group); meaning line quotes the source.
- **When / result:** 2024-03-13; Ständerat; Ja; Ja 22, Nein 21, Abstain 2
- **On:** Irreguläre Sekundärmigration stoppen und Ursachen bekämpfen
- **Area:** migration, prostitution and trafficking
- **Lobbies:** Ja: M-E 9, S 8, G 3, GL 1, RL 1. Nein: RL 9, V 6, M-E 6. Abstain: RL 1, V 1
- Meaning: **Ja** = for the committee majority's proposal (to reject) on the text “Irreguläre Sekundärmigration stoppen und Ursachen bekämpfen”; **Nein** = for the committee minority's proposal (to accept). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Abstimmung über Punkt 1 der Motion'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Abstimmung über Punkt 1 der Motion'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-6406` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-6406 --by 'Christopher Joyce'`

### 13. `nr-35936` Proposition de la commission (ne pas donner suite)

- **Why first (30 points):** amendment-level (lower); tier 1; split G, M-E, S, V (31 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-03-20; Nationalrat; Ja 108, Nein 33, Abstain 40
- **On:** Annexion von Bergkarabach. Freilassung der politischen Gefangenen in Aserbaidschan
- **Area:** free speech and civil liberties
- **Lobbies:** Ja: S 32, V 21, M-E 21, RL 20, GL 10, G 4. Nein: V 23, S 6, M-E 3, G 1. Abstain: V 17, G 15, RL 5, M-E 3
- Meaning: **Ja** = for the committee's proposal (ne pas donner suite) on the text “Annexion von Bergkarabach. Freilassung der politischen Gefangenen in Aserbaidschan”; **Nein** = for the CN Vontobel's proposal (donner suite). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Proposition de la commission (ne pas donner suite)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Proposition de la commission (ne pas donner suite)'): which side is ours depends on its text, which ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-35936` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-35936 --by 'Christopher Joyce'`

### 14. `nr-28996` Antrag der Mehrheit (keine Folge geben)

- **Why first (27 points):** tier 1; close-ish: 104-86; split M-E (4 against their group); meaning line quotes the source.
- **When / result:** 2022-06-16; Nationalrat; Ja 104, Nein 86, Abstain 1
- **On:** Entschädigung für Opfer von Menschenhandel (Art. 182 StGB)
- **Area:** prostitution and trafficking
- **Lobbies:** Ja: V 54, RL 26, M-E 24. Nein: S 38, G 28, GL 15, M-E 4, - 1. Abstain: RL 1
- Meaning: **Ja** = for the committee majority's proposal (keine Folge geben) on the text “Entschädigung für Opfer von Menschenhandel (Art. 182 StGB)”; **Nein** = for the committee minority's proposal (Folge geben). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Antrag der Mehrheit (keine Folge geben)'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Antrag der Mehrheit (keine Folge geben)'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-28996` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-28996 --by 'Christopher Joyce'`

### 15. `nr-36318` Proposition de la majorité (donner suite à l'initiative)

- **Why first (26 points):** tier 1; split M-E, V (4 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-06-09; Nationalrat; Ja 124, Nein 62, Abstain 6
- **On:** Übergangsregelung zur Verlängerung der Lagerfrist für kryokonservierte Eizellen
- **Area:** surrogacy and embryology
- **Lobbies:** Ja: S 39, RL 27, M-E 25, G 23, GL 9, V 1. Nein: V 59, M-E 3. Abstain: V 4, M-E 2
- Meaning: **Ja** = for the committee majority's proposal (donner suite à l'initiative) on the text “Übergangsregelung zur Verlängerung der Lagerfrist für kryokonservierte Eizellen”; **Nein** = for the committee minority's proposal (ne pas donner suite à l'initiative). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Proposition de la majorité (donner suite à l'initiative)'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Proposition de la majorité (donner suite à l'initiative)'): read the question put, the))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-36318` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-36318 --by 'Christopher Joyce'`

### 16. `nr-32003` (gilt auch für 22.311 Kt. Iv. BS)

- **Why first (26 points):** tier 1; contested: 77-99; split M-E, RL (8 against their group); meaning line quotes the source.
- **When / result:** 2024-03-05; Nationalrat; Ja 77, Nein 99, Abstain 13
- **On:** Verbot von Konversionstherapien
- **Area:** conversion practices, sex-based rights
- **Lobbies:** Ja: S 38, G 21, GL 10, RL 5, M-E 3. Nein: V 61, M-E 23, RL 15. Abstain: RL 7, M-E 4, V 2
- Meaning: **Ja** = for the committee majority's proposal (Folge geben) on the text “Verbot von Konversionstherapien”; **Nein** = for the committee minority's proposal (keine Folge geben). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('(gilt auch für 22.311 Kt. Iv. BS)'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('(gilt auch für 22.311 Kt. Iv. BS)'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-32003` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-32003 --by 'Christopher Joyce'`

### 17. `nr-33335` Antrag der Mehrheit (Abschreibung)

- **Why first (25 points):** tier 1; contested: 110-77; split M-E, V (7 against their group); meaning line quotes the source.
- **When / result:** 2024-09-24; Nationalrat; Ja 110, Nein 77, Abstain 3
- **On:** Für eine Übernahme der Arztkosten bei Schwangerschaftsabbrüchen vor der dreizehnten Woche
- **Area:** abortion
- **Lobbies:** Ja: V 58, RL 27, M-E 25. Nein: S 38, G 23, GL 9, M-E 4, V 3. Abstain: V 1, M-E 1, RL 1
- Meaning: **Ja** = for the committee majority's proposal (Abschreibung) on the text “Für eine Übernahme der Arztkosten bei Schwangerschaftsabbrüchen vor der dreizehnten Woche”; **Nein** = for the committee minority's proposal (keine Abschreibung). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Antrag der Mehrheit (Abschreibung)'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Antrag der Mehrheit (Abschreibung)'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-33335` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-33335 --by 'Christopher Joyce'`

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

### 19. `nr-24345` Proposition de la majorité (entrer en matière)

- **Why first (24 points):** tier 1; split M-E, V (34 against their group); meaning line quotes the source.
- **When / result:** 2020-06-11; Nationalrat; Ja 152, Nein 39, Abstain 4
- **On:** Ehe für alle
- **Area:** conversion practices, sex-based rights, marriage and family, migration
- **Lobbies:** Ja: S 39, G 29, RL 27, V 24, M-E 16, GL 16, - 1. Nein: V 29, M-E 10. Abstain: M-E 3, V 1
- Meaning: **Ja** = for the committee majority's proposal (entrer en matière) on the text “Ehe für alle”; **Nein** = for the committee minority's proposal (ne pas entrer en matière). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Proposition de la majorité (entrer en matière)'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Proposition de la majorité (entrer en matière)'): read the question put, then write ye))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-24345` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-24345 --by 'Christopher Joyce'`

### 20. `nr-24416` Art. 2

- **Why first (21 points):** amendment-level (lower); tier 1; contested: 114-76; split GL, M-E, RL (13 against their group); meaning line quotes the source.
- **When / result:** 2020-06-17; Nationalrat; Ja 114, Nein 76, Abstain 3
- **On:** Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag
- **Area:** religious freedom
- **Lobbies:** Ja: S 36, G 28, RL 25, GL 14, M-E 10, - 1. Nein: V 53, M-E 20, RL 2, GL 1. Abstain: S 2, GL 1
- Meaning: **Ja** = for the committee majority's proposal (to reject) on the text “Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag”; **Nein** = for the committee minority's proposal (recommandation d'accepter l'iv.pop.). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('Art. 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Art. 2'): which side is ours depends on its text, which the store does not hold. Read it, then write))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-24416` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-24416 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (7 waiting): #8 `sr-6341` 2024-02-28, 52 pts; #11 `nr-31644` 2023-12-19, 38 pts; #17 `nr-33335` 2024-09-24, 25 pts
- **conversion practices** (8 waiting): #3 `nr-25923` 2020-12-18, 64 pts; #7 `nr-24348` 2020-06-11, 54 pts; #16 `nr-32003` 2024-03-05, 26 pts
- **sex-based rights** (14 waiting): #2 `nr-38765` 2026-09-22, 66 pts; #3 `nr-25923` 2020-12-18, 64 pts; #7 `nr-24348` 2020-06-11, 54 pts
- **free speech and civil liberties** (3 waiting): #9 `sr-7179` 2024-12-18, 44 pts; #13 `nr-35936` 2026-03-20, 30 pts; #27 `nr-31475` 2023-12-06, 8 pts
- **religious freedom** (8 waiting): #1 `nr-24487` 2020-06-19, 71 pts; #5 `nr-24486` 2020-06-19, 61 pts; #6 `nr-23561` 2019-12-12, 61 pts
- **marriage and family** (13 waiting): #3 `nr-25923` 2020-12-18, 64 pts; #4 `nr-36346` 2026-06-11, 62 pts; #7 `nr-24348` 2020-06-11, 54 pts
- **surrogacy and embryology** (1 waiting): #15 `nr-36318` 2026-06-09, 26 pts
- **migration** (12 waiting): #2 `nr-38765` 2026-09-22, 66 pts; #3 `nr-25923` 2020-12-18, 64 pts; #4 `nr-36346` 2026-06-11, 62 pts
- **prostitution and trafficking** (4 waiting): #8 `sr-6341` 2024-02-28, 52 pts; #11 `nr-31644` 2023-12-19, 38 pts; #12 `sr-6406` 2024-03-13, 37 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

