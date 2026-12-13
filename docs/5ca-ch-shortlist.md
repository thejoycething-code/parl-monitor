# Switzerland 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-13, by rules, no AI call. **This list confirms nothing.** It ranks the 215 readings waiting in `config/ch_stance.yaml` (0 proposed, 0 procedural, 215 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-ch-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

## Top 20

### 1. `nr-35758` Adopter la motion

- **Why first (90 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 91-94; split M-E, RL (13 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-03-11; Nationalrat; Ja 91, Nein 94, Abstain 5
- **On:** Register zu Femiziden und häuslicher Gewalt
- **Area:** sex-based rights
- **Lobbies:** Ja: S 39, G 21, RL 15, GL 11, M-E 5. Nein: V 62, M-E 24, RL 8. Abstain: RL 3, M-E 2
- Meaning: **Ja** = for adopting the text “Register zu Femiziden und häuslicher Gewalt”; **Nein** = for rejecting it (selon proposition du CF). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 25.4848: CitizenGO's position on 'Register zu Femiziden und häuslicher Gewalt' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 25.4848: CitizenGO's position on 'Register zu Femiziden ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-35758` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-35758 --by 'Christopher Joyce'`

### 2. `nr-9126` Adopter la motion

- **Why first (82 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 67-81; split BD, CEg, M-E, RL (16 against their group); meaning line quotes the source.
- **When / result:** 2011-04-12; Nationalrat; Ja 67, Nein 81, Abstain 6
- **On:** Streichung von Geschlechtsumwandlungen aus dem Leistungskatalog
- **Area:** gender medicine and children
- **Lobbies:** Ja: V 51, CEg 12, RL 2, M-E 1, BD 1. Nein: S 29, G 19, RL 14, CEg 14, BD 3, - 1, M-E 1. Abstain: RL 5, CEg 1
- Meaning: **Ja** = for adopting the text “Streichung von Geschlechtsumwandlungen aus dem Leistungskatalog”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 09.3524: CitizenGO's position on 'Streichung von Geschlechtsumwandlungen aus dem Leistungskatalog' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 09.3524: CitizenGO's position on 'Streichung von Geschle))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-9126` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-9126 --by 'Christopher Joyce'`

### 3. `nr-31082` Annahme des Postulats

- **Why first (79 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 87-85; split M-E, RL, V (5 against their group); meaning line quotes the source.
- **When / result:** 2023-09-14; Nationalrat; Ja 87, Nein 85, Abstain 9
- **On:** Für einen angemessenen Schutz der Opfer von sexueller Gewalt
- **Area:** sex-based rights, prostitution and trafficking
- **Lobbies:** Ja: S 39, G 29, GL 14, M-E 2, RL 2, V 1. Nein: V 44, M-E 21, RL 20. Abstain: RL 5, M-E 3, GL 1
- Meaning: **Ja** = for adopting the text “Für einen angemessenen Schutz der Opfer von sexueller Gewalt”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 21.4215: CitizenGO's position on 'Für einen angemessenen Schutz der Opfer von sexueller Gewalt' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 21.4215: CitizenGO's position on 'Für einen angemessenen))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-31082` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-31082 --by 'Christopher Joyce'`

### 4. `nr-28828` Antrag der Mehrheit (Annahme der Motion)

- **Why first (77 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 96-83; split M-E, RL (19 against their group); meaning line quotes the source.
- **When / result:** 2022-06-08; Nationalrat; Ja 96, Nein 83, Abstain 3
- **On:** Alle Kinder ab Geburt rechtlich absichern
- **Area:** marriage and family, surrogacy and embryology
- **Lobbies:** Ja: S 36, G 27, GL 13, RL 10, M-E 9, - 1. Nein: V 50, M-E 18, RL 15. Abstain: M-E 1, RL 1, GL 1
- Meaning: **Ja** = for the committee majority's proposal (to accept) on the text “Alle Kinder ab Geburt rechtlich absichern”; **Nein** = for the committee minority's proposal (Addor und des Bundesrates Ablehnung der Motion)). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 22.3383: CitizenGO's position on 'Alle Kinder ab Geburt rechtlich absichern' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 22.3383: CitizenGO's position on 'Alle Kinder ab Geburt ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-28828` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-28828 --by 'Christopher Joyce'`

### 5. `nr-6082` Proposition de la majorité (adopter la motion)

- **Why first (77 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 78-81; split CEg, V (7 against their group); meaning line quotes the source.
- **When / result:** 2009-05-28; Nationalrat; Ja 78, Nein 81, Abstain 4
- **On:** Verstärkter Schutz für die Opfer von Frauenhandel
- **Area:** prostitution and trafficking
- **Lobbies:** Ja: S 35, G 22, CEg 17, BD 3, V 1. Nein: V 50, RL 24, CEg 6, M-E 1. Abstain: CEg 2, M-E 1, RL 1
- Meaning: **Ja** = for the committee majority's proposal (adopter la motion) on the text “Verstärkter Schutz für die Opfer von Frauenhandel”; **Nein** = for the committee minority's proposal (to reject). _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 09.3011: CitizenGO's position on 'Verstärkter Schutz für die Opfer von Frauenhandel' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 09.3011: CitizenGO's position on 'Verstärkter Schutz für))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-6082` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-6082 --by 'Christopher Joyce'`

### 6. `nr-34047` Annahme der Motion

- **Why first (74 points):** a vote on the whole text; tier 1; close: 89-96; split GL, M-E, RL (5 against their group); meaning line quotes the source.
- **When / result:** 2025-03-10; Nationalrat; Ja 89, Nein 96, Abstain 5
- **On:** Von Dänemark und Schweden lernen. Familiennachzug auf die Interessen der Schweiz ausrichten
- **Area:** marriage and family, migration
- **Lobbies:** Ja: V 67, RL 20, GL 1, M-E 1. Nein: S 37, M-E 27, G 22, GL 7, RL 3. Abstain: RL 3, GL 1, M-E 1
- Meaning: **Ja** = for adopting the text “Von Dänemark und Schweden lernen. Familiennachzug auf die Interessen der Schweiz…”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 24.4320: CitizenGO's position on 'Von Dänemark und Schweden lernen. Familiennachzug auf die Interessen der Schweiz ausrichten' needs a human reading. Add a `bill_directions` li
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 24.4320: CitizenGO's position on 'Von Dänemark und Schwe))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-34047` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-34047 --by 'Christopher Joyce'`

### 7. `nr-13322` Schlussabstimmung

- **Why first (74 points):** a vote on the whole text; the last such vote on its bill; tier 1; split CE, M-E, V (27 against their group); meaning line ready.
- **When / result:** 2013-09-27; Nationalrat; Ja 155, Nein 33, Abstain 7
- **On:** Abtreibungsfinanzierung ist Privatsache - Entlastung der Krankenversicherung durch Streichung der Kosten des Schwangerschaftsabbruchs aus der obligatorischen Grundversicherung. Volksinitiative
- **Area:** abortion
- **Lobbies:** Ja: S 46, RL 30, V 23, CE 16, G 12, GL 12, BD 9, M-E 6, - 1. Nein: V 29, M-E 2, CE 2. Abstain: CE 5, V 2
- Meaning: **Ja** = ja voted to accept the proposal, which recommends rejecting the initiative to take abortion costs out of compulsory basic health insurance; **Nein** = nein voted to reject the proposal, which recommends rejecting the initiative to take abortion costs out of compulsory basic health insurance. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 12.052: CitizenGO's position on 'Abtreibungsfinanzierung ist Privatsache - Entlastung der Krankenversicherung durch Streichung der Kosten des Schwangerschaftsabbruchs aus de' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 12.052: CitizenGO's position on 'Abtreibungsfinanzierung))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-13322` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-13322 --by 'Christopher Joyce'`

### 8. `nr-38765` Proposition de la majorité et du CF (Adopter la motion)

- **Why first (73 points):** a vote on the whole text; the last such vote on its bill; tier 1; split S (1 against their group); meaning line ready; recent.
- **When / result:** 2026-09-22; Nationalrat; Ja 166, Nein 24, Abstain 5
- **On:** Klare Integrationspflichten gegen häusliche Gewalt im Asyl-, Ausländer- und Bürgerrecht
- **Area:** sex-based rights, migration
- **Lobbies:** Ja: V 64, S 35, M-E 29, RL 27, GL 11. Nein: G 23, S 1. Abstain: S 5
- Meaning: **Ja** = voting Yes backed adopting the motion on clear integration duties against domestic violence in asylum, foreigners' and citizenship law; **Nein** = voting No backed rejecting that motion on clear integration duties against domestic violence in asylum, foreigners' and citizenship law. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 25.4557: CitizenGO's position on 'Klare Integrationspflichten gegen häusliche Gewalt im Asyl-, Ausländer- und Bürgerrecht' needs a human reading. Add a `bill_directions` line o
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 25.4557: CitizenGO's position on 'Klare Integrationspfli))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-38765` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-38765 --by 'Christopher Joyce'`

### 9. `nr-17545` Annahme der Motion

- **Why first (72 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 86-103; split S, V (9 against their group); meaning line quotes the source.
- **When / result:** 2016-09-13; Nationalrat; Ja 86, Nein 103, Abstain 4
- **On:** Bekämpfung von religiöser Diskriminierung mittels Entwicklungspolitik
- **Area:** religious freedom
- **Lobbies:** Ja: V 57, C 20, M-E 8, S 1. Nein: S 42, RL 29, G 12, V 8, GL 7, BD 5. Abstain: V 2, C 1, BD 1
- Meaning: **Ja** = for adopting the text “Bekämpfung von religiöser Diskriminierung mittels Entwicklungspolitik”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 14.3826: CitizenGO's position on 'Bekämpfung von religiöser Diskriminierung mittels Entwicklungspolitik' needs a human reading. Add a `bill_directions` line or write yea/nay he
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 14.3826: CitizenGO's position on 'Bekämpfung von religiö))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-17545` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-17545 --by 'Christopher Joyce'`

### 10. `nr-36105` Adopter la motion

- **Why first (71 points):** a vote on the whole text; the last such vote on its bill; tier 1; split M-E, V (14 against their group); meaning line quotes the source; this year.
- **When / result:** 2026-04-29; Nationalrat; Ja 14, Nein 175, Abstain 2
- **On:** Sarco-Sterbekapsel. Die rechtlichen Voraussetzungen sind zu klären
- **Area:** assisted dying
- **Lobbies:** Ja: V 11, M-E 3. Nein: V 53, S 40, M-E 26, RL 26, G 21, GL 9. Abstain: GL 1, M-E 1
- Meaning: **Ja** = for adopting the text “Sarco-Sterbekapsel. Die rechtlichen Voraussetzungen sind zu klären”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 24.4093: CitizenGO's position on 'Sarco-Sterbekapsel. Die rechtlichen Voraussetzungen sind zu klären' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 24.4093: CitizenGO's position on 'Sarco-Sterbekapsel. Di))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-36105` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-36105 --by 'Christopher Joyce'`

### 11. `nr-7280` Annahme der Motion

- **Why first (71 points):** a vote on the whole text; the last such vote on its bill; tier 1; contested: 103-77; split CEg, RL (19 against their group); meaning line quotes the source.
- **When / result:** 2010-03-03; Nationalrat; Ja 103, Nein 77, Abstain 7
- **On:** Bessere Kontrolle von Imamen
- **Area:** religious freedom
- **Lobbies:** Ja: V 59, CEg 23, RL 15, BD 5, M-E 1. Nein: S 39, G 19, RL 13, CEg 6. Abstain: CEg 3, G 2, M-E 1, RL 1
- Meaning: **Ja** = for adopting the text “Bessere Kontrolle von Imamen”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 09.3270: CitizenGO's position on 'Bessere Kontrolle von Imamen' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 09.3270: CitizenGO's position on 'Bessere Kontrolle von ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-7280` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-7280 --by 'Christopher Joyce'`

### 12. `sr-723` Vote final

- **Why first (70 points):** a vote on the whole text; tier 1; close: 20-22; split RL (4 against their group); meaning line ready.
- **When / result:** 2015-03-18; Ständerat; Ja 20, Nein 22, Abstain 1
- **On:** Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative
- **Area:** marriage and family
- **Lobbies:** Ja: S 10, RL 6, GL 2, G 2. Nein: M-E 11, V 6, RL 4, BD 1. Abstain: RL 1
- Meaning: **Ja** = a Yes vote adopted the draft federal decree on the popular initiative against the marriage penalty, in the Council of States' final vote; **Nein** = a No vote rejected the draft federal decree on the popular initiative against the marriage penalty, in the Council of States' final vote. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - g))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-723` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-723 --by 'Christopher Joyce'`

### 13. `nr-15050` Vote final

- **Why first (70 points):** a vote on the whole text; tier 1; split BD, CE, M-E, S and 1 more (27 against their group); meaning line ready.
- **When / result:** 2014-12-12; Nationalrat; Ja 160, Nein 31, Abstain 4
- **On:** Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes
- **Area:** surrogacy and embryology
- **Lobbies:** Ja: V 43, S 42, RL 29, G 14, CE 11, GL 11, BD 8, M-E 2. Nein: V 13, CE 10, M-E 6, BD 1, S 1. Abstain: RL 1, V 1, GL 1, CE 1
- Meaning: **Ja** = a Yes vote adopted the bill amending the constitution and the Reproductive Medicine Act to allow preimplantation genetic diagnosis; **Nein** = a No vote rejected the bill amending the constitution and the Reproductive Medicine Act on preimplantation genetic diagnosis. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs a human reading. Add a `bill_directions`
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnos))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-15050` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-15050 --by 'Christopher Joyce'`

### 14. `nr-15051` Vote final

- **Why first (70 points):** a vote on the whole text; tier 1; split BD, CE, G, M-E and 2 more (53 against their group); meaning line ready.
- **When / result:** 2014-12-12; Nationalrat; Ja 123, Nein 66, Abstain 5
- **On:** Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes
- **Area:** surrogacy and embryology
- **Lobbies:** Ja: V 40, RL 29, S 17, GL 11, CE 10, BD 8, G 6, M-E 2. Nein: S 23, V 17, CE 12, G 7, M-E 6, BD 1. Abstain: S 2, G 1, RL 1, GL 1
- Meaning: **Ja** = a Yes vote adopted the bill amending the constitution and the Reproductive Medicine Act to allow preimplantation genetic diagnosis; **Nein** = a No vote rejected the bill amending the constitution and the Reproductive Medicine Act on preimplantation genetic diagnosis. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs a human reading. Add a `bill_directions`
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnos))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-15051` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-15051 --by 'Christopher Joyce'`

### 15. `nr-14056` Gesamtabstimmung

- **Why first (70 points):** a vote on the whole text; tier 1; split CE, G, M-E, S and 1 more (31 against their group); meaning line ready.
- **When / result:** 2014-06-03; Nationalrat; Ja 138, Nein 38, Abstain 13
- **On:** Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes
- **Area:** surrogacy and embryology
- **Lobbies:** Ja: V 43, S 30, RL 30, GL 11, CE 10, BD 7, G 5, M-E 2. Nein: CE 10, V 8, G 8, S 6, M-E 6. Abstain: S 7, V 2, BD 2, CE 1, G 1
- Meaning: **Ja** = yes approved the bill as a whole, a federal law on preimplantation genetic diagnosis; **Nein** = no rejected the bill as a whole, a federal law on preimplantation genetic diagnosis. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs a human reading. Add a `bill_directions`
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnos))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-14056` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-14056 --by 'Christopher Joyce'`

### 16. `nr-36346` Proposition de la majorité (adopter la motion)

- **Why first (69 points):** a vote on the whole text; the last such vote on its bill; tier 1; split M-E (3 against their group); meaning line ready; this year.
- **When / result:** 2026-06-11; Nationalrat; Ja 111, Nein 72, Abstain 5
- **On:** Kein Familiennachzug bei Stellvertreterehen
- **Area:** marriage and family, migration
- **Lobbies:** Ja: V 61, RL 27, M-E 23. Nein: S 38, G 23, GL 8, M-E 3. Abstain: M-E 2, V 2, GL 1
- Meaning: **Ja** = voting Yes meant adopting the motion "No family reunification for proxy marriages"; **Nein** = voting No meant rejecting the motion "No family reunification for proxy marriages". _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 25.4039: CitizenGO's position on 'Kein Familiennachzug bei Stellvertreterehen' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 25.4039: CitizenGO's position on 'Kein Familiennachzug b))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-36346` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-36346 --by 'Christopher Joyce'`

### 17. `sr-721` Vote final

- **Why first (69 points):** a vote on the whole text; tier 1; close: 20-19; split RL (2 against their group); meaning line ready.
- **When / result:** 2015-03-18; Ständerat; Ja 20, Nein 19, Abstain 1
- **On:** Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative
- **Area:** marriage and family
- **Lobbies:** Ja: S 10, RL 7, GL 2, G 1. Nein: M-E 11, V 6, RL 2. Abstain: RL 1
- Meaning: **Ja** = a Yes vote adopted the draft federal decree on the popular initiative against the marriage penalty, in the Council of States' final vote; **Nein** = a No vote rejected the draft federal decree on the popular initiative against the marriage penalty, in the Council of States' final vote. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - g))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-721` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-721 --by 'Christopher Joyce'`

### 18. `nr-24486` Vote final

- **Why first (68 points):** a vote on the whole text; tier 1; contested: 113-77; split GL, M-E, RL (12 against their group); meaning line ready.
- **When / result:** 2020-06-19; Nationalrat; Ja 113, Nein 77, Abstain 7
- **On:** Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag
- **Area:** religious freedom
- **Lobbies:** Ja: S 37, G 28, RL 24, GL 14, M-E 9, - 1. Nein: V 55, M-E 19, RL 2, GL 1. Abstain: S 2, M-E 2, RL 1, G 1, GL 1
- Meaning: **Ja** = a Yes vote was to adopt the bill banning face coverings in public, the indirect counter-proposal to the popular initiative; **Nein** = a No vote was to reject the bill banning face coverings in public, the indirect counter-proposal to the popular initiative. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `bill_directions` line or write yea/nay h
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbo))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-24486` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-24486 --by 'Christopher Joyce'`

### 19. `nr-24487` Vote final

- **Why first (68 points):** a vote on the whole text; tier 1; contested: 104-85; split G, M-E, RL (13 against their group); meaning line ready.
- **When / result:** 2020-06-19; Nationalrat; Ja 104, Nein 85, Abstain 9
- **On:** Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag
- **Area:** religious freedom
- **Lobbies:** Ja: S 37, M-E 28, RL 20, GL 16, G 3. Nein: V 55, G 19, RL 7, M-E 3, - 1. Abstain: G 7, S 2
- Meaning: **Ja** = a Yes vote was to adopt the bill banning face coverings in public, the indirect counter-proposal to the popular initiative; **Nein** = a No vote was to reject the bill banning face coverings in public, the indirect counter-proposal to the popular initiative. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `bill_directions` line or write yea/nay h
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbo))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-24487` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-24487 --by 'Christopher Joyce'`

### 20. `nr-23561` Vote sur l'ensemble

- **Why first (68 points):** a vote on the whole text; tier 1; contested: 105-82; split G, RL (19 against their group); meaning line ready.
- **When / result:** 2019-12-12; Nationalrat; Ja 105, Nein 82, Abstain 7
- **On:** Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag
- **Area:** religious freedom
- **Lobbies:** Ja: S 36, M-E 30, GL 15, G 14, RL 9, - 1. Nein: V 55, RL 17, G 10. Abstain: G 4, S 3
- Meaning: **Ja** = voting Yes adopted the face-covering ban bill, which answers the people's initiative with an indirect counter-proposal; **Nein** = voting No rejected the face-covering ban bill, which answers the people's initiative with an indirect counter-proposal. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `bill_directions` line or write yea/nay h
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbo))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-23561` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-23561 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (20 waiting): #7 `nr-13322` 2013-09-27, 74 pts; #28 `nr-9127` 2011-04-12, 65 pts; #30 `nr-28655` 2022-05-11, 64 pts
- **assisted dying** (4 waiting): #10 `nr-36105` 2026-04-29, 71 pts; #145 `nr-11875` 2012-09-26, 25 pts; #150 `nr-13433` 2013-12-03, 23 pts
- **gender medicine and children** (2 waiting): #2 `nr-9126` 2011-04-12, 82 pts; #25 `nr-29669` 2022-12-12, 65 pts
- **conversion practices** (12 waiting): #25 `nr-29669` 2022-12-12, 65 pts; #43 `nr-25923` 2020-12-18, 61 pts; #44 `nr-24348` 2020-06-11, 61 pts
- **sex-based rights** (57 waiting): #1 `nr-35758` 2026-03-11, 90 pts; #3 `nr-31082` 2023-09-14, 79 pts; #8 `nr-38765` 2026-09-22, 73 pts
- **parental rights and education** (3 waiting): #29 `nr-36415` 2026-06-16, 64 pts; #31 `nr-36075` 2026-04-29, 63 pts; #170 `nr-29293` 2022-09-22, 16 pts
- **free speech and civil liberties** (28 waiting): #35 `nr-31289` 2023-09-25, 62 pts; #36 `nr-25392` 2020-10-30, 62 pts; #46 `nr-14190` 2014-06-17, 61 pts
- **religious freedom** (20 waiting): #9 `nr-17545` 2016-09-13, 72 pts; #11 `nr-7280` 2010-03-03, 71 pts; #18 `nr-24486` 2020-06-19, 68 pts
- **marriage and family** (73 waiting): #4 `nr-28828` 2022-06-08, 77 pts; #6 `nr-34047` 2025-03-10, 74 pts; #12 `sr-723` 2015-03-18, 70 pts
- **surrogacy and embryology** (28 waiting): #4 `nr-28828` 2022-06-08, 77 pts; #13 `nr-15050` 2014-12-12, 70 pts; #14 `nr-15051` 2014-12-12, 70 pts
- **migration** (32 waiting): #6 `nr-34047` 2025-03-10, 74 pts; #8 `nr-38765` 2026-09-22, 73 pts; #16 `nr-36346` 2026-06-11, 69 pts
- **prostitution and trafficking** (48 waiting): #3 `nr-31082` 2023-09-14, 79 pts; #5 `nr-6082` 2009-05-28, 77 pts; #23 `nr-25717` 2020-12-09, 67 pts
- **organ donation** (1 waiting): #84 `nr-6209` 2009-06-03, 50 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

