# Switzerland 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-08, by rules, no AI call. **This list confirms nothing.** It ranks the 82 readings waiting in `config/ch_stance.yaml` (0 proposed, 0 procedural, 82 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-ch-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

## Top 20

### 1. `nr-13322` Schlussabstimmung

- **Why first (74 points):** a vote on the whole text; the last such vote on its bill; tier 1; split CE, M-E, V (27 against their group); meaning line ready.
- **When / result:** 2013-09-27; Nationalrat; Ja 155, Nein 33, Abstain 7
- **On:** Abtreibungsfinanzierung ist Privatsache - Entlastung der Krankenversicherung durch Streichung der Kosten des Schwangerschaftsabbruchs aus der obligatorischen Grundversicherung. Volksinitiative
- **Area:** abortion
- **Lobbies:** Ja: S 46, RL 30, V 23, CE 16, G 12, GL 12, BD 9, M-E 6, - 1. Nein: V 29, M-E 2, CE 2. Abstain: CE 5, V 2
- Meaning: **Ja** = ja voted to accept the proposal, which recommends rejecting the initiative to take abortion costs out of compulsory basic health insurance; **Nein** = nein voted to reject the proposal, which recommends rejecting the initiative to take abortion costs out of compulsory basic health insurance. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 12.052: CitizenGO's position on 'Abtreibungsfinanzierung ist Privatsache - Entlastung der Krankenversicherung durch Streichung der Kosten des Schwangerschaftsabbruchs aus de' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 12.052: CitizenGO's position on 'Abtreibungsfinanzierung))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-13322` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-13322 --by 'Christopher Joyce'`

### 2. `nr-38765` Proposition de la majorité et du CF (Adopter la motion)

- **Why first (73 points):** a vote on the whole text; the last such vote on its bill; tier 1; split S (1 against their group); meaning line ready; recent.
- **When / result:** 2026-09-22; Nationalrat; Ja 166, Nein 24, Abstain 5
- **On:** Klare Integrationspflichten gegen häusliche Gewalt im Asyl-, Ausländer- und Bürgerrecht
- **Area:** sex-based rights, migration
- **Lobbies:** Ja: V 64, S 35, M-E 29, RL 27, GL 11. Nein: G 23, S 1. Abstain: S 5
- Meaning: **Ja** = voting Yes backed adopting the motion on clear integration duties against domestic violence in asylum, foreigners' and citizenship law; **Nein** = voting No backed rejecting that motion on clear integration duties against domestic violence in asylum, foreigners' and citizenship law. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 25.4557: CitizenGO's position on 'Klare Integrationspflichten gegen häusliche Gewalt im Asyl-, Ausländer- und Bürgerrecht' needs a human reading. Add a `bill_directions` line o
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 25.4557: CitizenGO's position on 'Klare Integrationspfli))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-38765` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-38765 --by 'Christopher Joyce'`

### 3. `sr-723` Vote final

- **Why first (70 points):** a vote on the whole text; tier 1; close: 20-22; split RL (4 against their group); meaning line ready.
- **When / result:** 2015-03-18; Ständerat; Ja 20, Nein 22, Abstain 1
- **On:** Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative
- **Area:** marriage and family
- **Lobbies:** Ja: S 10, RL 6, GL 2, G 2. Nein: M-E 11, V 6, RL 4, BD 1. Abstain: RL 1
- Meaning: **Ja** = a Yes vote adopted the draft federal decree on the popular initiative against the marriage penalty, in the Council of States' final vote; **Nein** = a No vote rejected the draft federal decree on the popular initiative against the marriage penalty, in the Council of States' final vote. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - g))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-723` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-723 --by 'Christopher Joyce'`

### 4. `nr-15050` Vote final

- **Why first (70 points):** a vote on the whole text; tier 1; split BD, CE, M-E, S and 1 more (27 against their group); meaning line ready.
- **When / result:** 2014-12-12; Nationalrat; Ja 160, Nein 31, Abstain 4
- **On:** Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes
- **Area:** surrogacy and embryology
- **Lobbies:** Ja: V 43, S 42, RL 29, G 14, CE 11, GL 11, BD 8, M-E 2. Nein: V 13, CE 10, M-E 6, BD 1, S 1. Abstain: RL 1, V 1, GL 1, CE 1
- Meaning: **Ja** = a Yes vote adopted the bill amending the constitution and the Reproductive Medicine Act to allow preimplantation genetic diagnosis; **Nein** = a No vote rejected the bill amending the constitution and the Reproductive Medicine Act on preimplantation genetic diagnosis. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs a human reading. Add a `bill_directions`
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnos))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-15050` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-15050 --by 'Christopher Joyce'`

### 5. `nr-15051` Vote final

- **Why first (70 points):** a vote on the whole text; tier 1; split BD, CE, G, M-E and 2 more (53 against their group); meaning line ready.
- **When / result:** 2014-12-12; Nationalrat; Ja 123, Nein 66, Abstain 5
- **On:** Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes
- **Area:** surrogacy and embryology
- **Lobbies:** Ja: V 40, RL 29, S 17, GL 11, CE 10, BD 8, G 6, M-E 2. Nein: S 23, V 17, CE 12, G 7, M-E 6, BD 1. Abstain: S 2, G 1, RL 1, GL 1
- Meaning: **Ja** = a Yes vote adopted the bill amending the constitution and the Reproductive Medicine Act to allow preimplantation genetic diagnosis; **Nein** = a No vote rejected the bill amending the constitution and the Reproductive Medicine Act on preimplantation genetic diagnosis. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs a human reading. Add a `bill_directions`
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnos))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-15051` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-15051 --by 'Christopher Joyce'`

### 6. `nr-14056` Gesamtabstimmung

- **Why first (70 points):** a vote on the whole text; tier 1; split CE, G, M-E, S and 1 more (31 against their group); meaning line ready.
- **When / result:** 2014-06-03; Nationalrat; Ja 138, Nein 38, Abstain 13
- **On:** Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes
- **Area:** surrogacy and embryology
- **Lobbies:** Ja: V 43, S 30, RL 30, GL 11, CE 10, BD 7, G 5, M-E 2. Nein: CE 10, V 8, G 8, S 6, M-E 6. Abstain: S 7, V 2, BD 2, CE 1, G 1
- Meaning: **Ja** = yes approved the bill as a whole, a federal law on preimplantation genetic diagnosis; **Nein** = no rejected the bill as a whole, a federal law on preimplantation genetic diagnosis. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs a human reading. Add a `bill_directions`
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnos))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-14056` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-14056 --by 'Christopher Joyce'`

### 7. `nr-36346` Proposition de la majorité (adopter la motion)

- **Why first (69 points):** a vote on the whole text; the last such vote on its bill; tier 1; split M-E (3 against their group); meaning line ready; this year.
- **When / result:** 2026-06-11; Nationalrat; Ja 111, Nein 72, Abstain 5
- **On:** Kein Familiennachzug bei Stellvertreterehen
- **Area:** marriage and family, migration
- **Lobbies:** Ja: V 61, RL 27, M-E 23. Nein: S 38, G 23, GL 8, M-E 3. Abstain: M-E 2, V 2, GL 1
- Meaning: **Ja** = voting Yes meant adopting the motion "No family reunification for proxy marriages"; **Nein** = voting No meant rejecting the motion "No family reunification for proxy marriages". _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 25.4039: CitizenGO's position on 'Kein Familiennachzug bei Stellvertreterehen' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 25.4039: CitizenGO's position on 'Kein Familiennachzug b))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-36346` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-36346 --by 'Christopher Joyce'`

### 8. `sr-721` Vote final

- **Why first (69 points):** a vote on the whole text; tier 1; close: 20-19; split RL (2 against their group); meaning line ready.
- **When / result:** 2015-03-18; Ständerat; Ja 20, Nein 19, Abstain 1
- **On:** Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative
- **Area:** marriage and family
- **Lobbies:** Ja: S 10, RL 7, GL 2, G 1. Nein: M-E 11, V 6, RL 2. Abstain: RL 1
- Meaning: **Ja** = a Yes vote adopted the draft federal decree on the popular initiative against the marriage penalty, in the Council of States' final vote; **Nein** = a No vote rejected the draft federal decree on the popular initiative against the marriage penalty, in the Council of States' final vote. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - g))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-721` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-721 --by 'Christopher Joyce'`

### 9. `nr-24486` Vote final

- **Why first (68 points):** a vote on the whole text; tier 1; contested: 113-77; split GL, M-E, RL (12 against their group); meaning line ready.
- **When / result:** 2020-06-19; Nationalrat; Ja 113, Nein 77, Abstain 7
- **On:** Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag
- **Area:** religious freedom
- **Lobbies:** Ja: S 37, G 28, RL 24, GL 14, M-E 9, - 1. Nein: V 55, M-E 19, RL 2, GL 1. Abstain: S 2, M-E 2, RL 1, G 1, GL 1
- Meaning: **Ja** = a Yes vote was to adopt the bill banning face coverings in public, the indirect counter-proposal to the popular initiative; **Nein** = a No vote was to reject the bill banning face coverings in public, the indirect counter-proposal to the popular initiative. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `bill_directions` line or write yea/nay h
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbo))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-24486` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-24486 --by 'Christopher Joyce'`

### 10. `nr-24487` Vote final

- **Why first (68 points):** a vote on the whole text; tier 1; contested: 104-85; split G, M-E, RL (13 against their group); meaning line ready.
- **When / result:** 2020-06-19; Nationalrat; Ja 104, Nein 85, Abstain 9
- **On:** Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag
- **Area:** religious freedom
- **Lobbies:** Ja: S 37, M-E 28, RL 20, GL 16, G 3. Nein: V 55, G 19, RL 7, M-E 3, - 1. Abstain: G 7, S 2
- Meaning: **Ja** = a Yes vote was to adopt the bill banning face coverings in public, the indirect counter-proposal to the popular initiative; **Nein** = a No vote was to reject the bill banning face coverings in public, the indirect counter-proposal to the popular initiative. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `bill_directions` line or write yea/nay h
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbo))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-24487` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-24487 --by 'Christopher Joyce'`

### 11. `nr-23561` Vote sur l'ensemble

- **Why first (68 points):** a vote on the whole text; tier 1; contested: 105-82; split G, RL (19 against their group); meaning line ready.
- **When / result:** 2019-12-12; Nationalrat; Ja 105, Nein 82, Abstain 7
- **On:** Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag
- **Area:** religious freedom
- **Lobbies:** Ja: S 36, M-E 30, GL 15, G 14, RL 9, - 1. Nein: V 55, RL 17, G 10. Abstain: G 4, S 3
- Meaning: **Ja** = voting Yes adopted the face-covering ban bill, which answers the people's initiative with an indirect counter-proposal; **Nein** = voting No rejected the face-covering ban bill, which answers the people's initiative with an indirect counter-proposal. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `bill_directions` line or write yea/nay h
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbo))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-23561` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-23561 --by 'Christopher Joyce'`

### 12. `sr-618` Vote final

- **Why first (66 points):** a vote on the whole text; the last such vote on its bill; tier 1; split M-E, RL, V (4 against their group); meaning line ready.
- **When / result:** 2014-12-12; Ständerat; Ja 26, Nein 10, Abstain 9
- **On:** Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes
- **Area:** surrogacy and embryology
- **Lobbies:** Ja: RL 10, S 8, V 4, G 2, M-E 2. Nein: M-E 7, V 1, RL 1, BD 1. Abstain: M-E 4, GL 2, S 2, V 1
- Meaning: **Ja** = a Yes vote adopted the federal act amending the Reproductive Medicine Act to allow preimplantation genetic diagnosis; **Nein** = a No vote rejected that federal act. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs a human reading. Add a `bill_directions`
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnos))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-618` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-618 --by 'Christopher Joyce'`

### 13. `nr-10551` Schlussabstimmung

- **Why first (65 points):** a vote on the whole text; the last such vote on its bill; tier 1; split V (15 against their group); meaning line ready.
- **When / result:** 2011-12-23; Nationalrat; Ja 156, Nein 32, Abstain 7
- **On:** Übereinkommen über die Bekämpfung des Menschenhandels und Bundesgesetz über den ausserprozessualen Zeugenschutz
- **Area:** prostitution and trafficking
- **Lobbies:** Ja: S 44, RL 30, CE 23, V 15, G 15, GL 12, BD 8, M-E 8, - 1. Nein: V 32. Abstain: V 7
- Meaning: **Ja** = yes voted to approve, in the final vote, the international agreement against human trafficking and the federal law on out-of-court witness protection; **Nein** = a No vote meant rejecting the final text of the trafficking agreement and the out-of-court witness protection law. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 10.097: CitizenGO's position on 'Übereinkommen über die Bekämpfung des Menschenhandels und Bundesgesetz über den ausserprozessualen Zeugenschutz' needs a human reading. Add a `
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 10.097: CitizenGO's position on 'Übereinkommen über die ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-10551` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-10551 --by 'Christopher Joyce'`

### 14. `sr-916` Vote final

- **Why first (63 points):** a vote on the whole text; the last such vote on its bill; tier 1; contested: 25-20; meaning line ready.
- **When / result:** 2015-06-19; Ständerat; Ja 25, Nein 20
- **On:** Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative
- **Area:** marriage and family
- **Lobbies:** Ja: RL 11, S 10, GL 2, G 2. Nein: M-E 13, V 6, BD 1
- Meaning: **Ja** = a Yes voted to adopt the federal decree on the "For marriage and family" popular initiative; **Nein** = a No voted to reject the federal decree on the "For marriage and family" popular initiative. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - g))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-916` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-916 --by 'Christopher Joyce'`

### 15. `sr-3635` Schlussabstimmung

- **Why first (62 points):** a vote on the whole text; the last such vote on its bill; tier 1; split M-E, V (3 against their group); meaning line ready.
- **When / result:** 2020-06-19; Ständerat; Ja 35, Nein 8, Abstain 2
- **On:** Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag
- **Area:** religious freedom
- **Lobbies:** Ja: M-E 11, RL 10, S 8, G 5, V 1. Nein: V 6, M-E 2. Abstain: RL 2
- Meaning: **Ja** = voting Yes adopted the federal act on the face-covering ban popular initiative and its indirect counter-proposal; **Nein** = voting No rejected that federal act on the face-covering ban popular initiative and its indirect counter-proposal. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `bill_directions` line or write yea/nay h
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbo))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `sr-3635` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm sr-3635 --by 'Christopher Joyce'`

### 16. `nr-15383` Vote final

- **Why first (62 points):** a vote on the whole text; tier 1; contested: 100-81; split BD, V (6 against their group); meaning line ready.
- **When / result:** 2015-03-18; Nationalrat; Ja 100, Nein 81, Abstain 4
- **On:** Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative
- **Area:** marriage and family
- **Lobbies:** Ja: S 41, RL 27, G 15, GL 11, V 4, BD 2. Nein: V 49, CE 19, M-E 7, BD 6. Abstain: CE 3, BD 1
- Meaning: **Ja** = a Yes vote adopted the draft federal decree on the popular initiative against the marriage penalty, in the National Council's final vote; **Nein** = a No vote rejected the draft federal decree on the popular initiative against the marriage penalty, in the National Council's final vote. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - g))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-15383` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-15383 --by 'Christopher Joyce'`

### 17. `nr-14050` Gesamtabstimmung

- **Why first (62 points):** a vote on the whole text; tier 1; split CE, M-E, V (16 against their group); meaning line ready.
- **When / result:** 2014-06-03; Nationalrat; Ja 170, Nein 16, Abstain 5
- **On:** Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes
- **Area:** surrogacy and embryology
- **Lobbies:** Ja: V 47, S 42, RL 30, G 14, CE 13, GL 11, BD 9, M-E 4. Nein: CE 7, V 5, M-E 4. Abstain: S 3, CE 2
- Meaning: **Ja** = yes approved the federal decree as a whole, which changes the constitution to allow preimplantation genetic diagnosis; **Nein** = no rejected the federal decree as a whole, which changes the constitution on preimplantation genetic diagnosis. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs a human reading. Add a `bill_directions`
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnos))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-14050` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-14050 --by 'Christopher Joyce'`

### 18. `nr-25923` Schlussabstimmung

- **Why first (61 points):** a vote on the whole text; tier 1; split M-E, V (27 against their group); meaning line ready.
- **When / result:** 2020-12-18; Nationalrat; Ja 136, Nein 48, Abstain 9
- **On:** Ehe für alle
- **Area:** conversion practices, sex-based rights, marriage and family, migration
- **Lobbies:** Ja: S 36, RL 29, G 28, GL 15, V 15, M-E 12, - 1. Nein: V 34, M-E 14. Abstain: V 5, M-E 4
- Meaning: **Ja** = a yes vote passed the marriage for all bill as a whole, opening civil marriage to same-sex couples with the same legal status as opposite-sex marriage; **Nein** = a no vote rejected the marriage for all bill as a whole, keeping civil marriage limited to opposite-sex couples as the law stood. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.468: CitizenGO's position on 'Ehe für alle' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.468: CitizenGO's position on 'Ehe für alle' needs a h))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-25923` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-25923 --by 'Christopher Joyce'`

### 19. `nr-24348` Vote sur l'ensemble

- **Why first (61 points):** a vote on the whole text; tier 1; split M-E, V (21 against their group); meaning line ready.
- **When / result:** 2020-06-11; Nationalrat; Ja 132, Nein 52, Abstain 13
- **On:** Ehe für alle
- **Area:** conversion practices, sex-based rights, marriage and family, migration
- **Lobbies:** Ja: S 39, G 29, RL 26, GL 16, V 11, M-E 10, - 1. Nein: V 34, M-E 18. Abstain: V 10, M-E 2, RL 1
- Meaning: **Ja** = voting Yes approved the marriage-for-all bill as a whole, backing the committee majority's proposal; **Nein** = voting No rejected the marriage-for-all bill as a whole, backing the committee minority's proposal. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.468: CitizenGO's position on 'Ehe für alle' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.468: CitizenGO's position on 'Ehe für alle' needs a h))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-24348` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-24348 --by 'Christopher Joyce'`

### 20. `nr-15942` Vote final

- **Why first (61 points):** a vote on the whole text; tier 1; contested: 107-85; split BD, V (5 against their group); meaning line ready.
- **When / result:** 2015-06-19; Nationalrat; Ja 107, Nein 85, Abstain 1
- **On:** Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative
- **Area:** marriage and family
- **Lobbies:** Ja: S 45, RL 30, G 15, GL 12, BD 4, V 1. Nein: V 52, CE 21, M-E 8, BD 4. Abstain: V 1
- Meaning: **Ja** = a Yes voted to adopt the federal decree recommending rejection of the "For marriage and family" popular initiative; **Nein** = a No voted to reject the federal decree recommending rejection of that initiative, so the decree is not adopted. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - g))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `nr-15942` in config/ch_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc ch --confirm nr-15942 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (9 waiting): #1 `nr-13322` 2013-09-27, 74 pts; #23 `sr-6341` 2024-02-28, 59 pts; #38 `nr-31644` 2023-12-19, 45 pts
- **conversion practices** (10 waiting): #18 `nr-25923` 2020-12-18, 61 pts; #19 `nr-24348` 2020-06-11, 61 pts; #21 `sr-4146` 2020-12-18, 60 pts
- **sex-based rights** (17 waiting): #2 `nr-38765` 2026-09-22, 73 pts; #18 `nr-25923` 2020-12-18, 61 pts; #19 `nr-24348` 2020-06-11, 61 pts
- **free speech and civil liberties** (4 waiting): #32 `sr-7179` 2024-12-18, 51 pts; #45 `nr-35936` 2026-03-20, 37 pts; #47 `nr-21367` 2018-09-25, 35 pts
- **religious freedom** (11 waiting): #9 `nr-24486` 2020-06-19, 68 pts; #10 `nr-24487` 2020-06-19, 68 pts; #11 `nr-23561` 2019-12-12, 68 pts
- **marriage and family** (35 waiting): #3 `sr-723` 2015-03-18, 70 pts; #7 `nr-36346` 2026-06-11, 69 pts; #8 `sr-721` 2015-03-18, 69 pts
- **surrogacy and embryology** (16 waiting): #4 `nr-15050` 2014-12-12, 70 pts; #5 `nr-15051` 2014-12-12, 70 pts; #6 `nr-14056` 2014-06-03, 70 pts
- **migration** (15 waiting): #2 `nr-38765` 2026-09-22, 73 pts; #7 `nr-36346` 2026-06-11, 69 pts; #18 `nr-25923` 2020-12-18, 61 pts
- **prostitution and trafficking** (16 waiting): #13 `nr-10551` 2011-12-23, 65 pts; #23 `sr-6341` 2024-02-28, 59 pts; #25 `sr-6075` 2023-09-27, 55 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

