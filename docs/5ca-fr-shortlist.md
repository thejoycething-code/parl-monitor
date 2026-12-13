# France 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-13, by rules, no AI call. **This list confirms nothing.** It ranks the 636 readings waiting in `config/fr_stance.yaml` (12 proposed, 81 procedural, 543 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-fr-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc fr --confirm an-17-5728 an-17-5492 --by 'Christopher Joyce'

## Top 20

### 1. `an-17-10285` l'ensemble de la proposition de loi autorisant le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des femmes non ma

- **Why first (83 points):** a vote on the whole text; the last such vote on its bill; tier 1; split DR, EPR, RN, SOC (16 against their group); meaning line quotes the source; recent.
- **When / result:** 2026-12-02; Assemblée nationale; adopté; Pour 121, Contre 26, Abstain 8
- **On:** Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des femmes engagées dans une démarche d’assistance médicale à la procréation
- **Area:** surrogacy and embryology
- **Lobbies:** Pour: SOC 24, LFI-NFP 23, EPR 18, ECOS 16, RN 11, DEM 9, HOR 7, GDR 5, LIOT 3, NI 2, DR 2, UDR 1. Contre: RN 17, DR 6, EPR 2, SOC 1. Abstain: RN 4, DR 2, HOR 1, DEM 1
- Meaning: **Pour** = to pass the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L17N55079: CitizenGO's position on 'Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des femmes engagées dans une démarche d’assistance
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L17N55079: CitizenGO's position on 'Autoriser le dia))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-17-10285` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-17-10285 --by 'Christopher Joyce'`

### 2. `senat-2019-89` sur l'ensemble du projet de loi, adopté par l'Assemblée nationale, relatif à la bioéthique

- **Why first (83 points):** a vote on the whole text; tier 1; close: 153-143; split CRCE-K, Les Indépendants, Les Républicains, NI and 3 more (47 against their group); meaning line quotes the source.
- **When / result:** 2020-02-04; Sénat; Pour 153, Contre 143, Abstain 45
- **Area:** surrogacy and embryology
- **Lobbies:** Pour: SER 63, Les Républicains 25, RDPI 18, RDSE 18, CRCE-K 15, UCI 11, Les Indépendants 2, NI 1. Contre: Les Républicains 97, UCI 26, Les Indépendants 7, NI 5, RDPI 5, SER 2, CRCE-K 1. Abstain: Les Républicains 19, UCI 14, SER 5, Les Indépendants 4, RDSE 3
- Meaning: **Pour** = to pass the text “sur l'ensemble du projet de loi, adopté par l'Assemblée nationale, relatif à la bioéthique” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'sur l'ensemble du projet de loi, adopté par l'Assemblée nationale, relatif à la bioéthique' needs a human reading. Add a `bill_directions` l
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'sur l'ensemble du pr))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senat-2019-89` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm senat-2019-89 --by 'Christopher Joyce'`

### 3. `an-15-4414` l'ensemble de la proposition de loi visant à renforcer le droit à l'avortement (lecture définitive).

- **Why first (80 points):** a vote on the whole text; the last such vote on its bill; tier 1; split AGIR-E, DEM, LAREM, LR and 3 more (26 against their group); meaning line ready.
- **When / result:** 2022-02-23; Assemblée nationale; adopté; Pour 135, Contre 47, Abstain 9
- **On:** Renforcement du droit à l'avortement
- **Area:** abortion
- **Lobbies:** Pour: LAREM 86, SOC 15, DEM 13, NI 8, FI 5, LT 3, AGIR-E 2, GDR 2, LR 1. Contre: LR 19, LAREM 11, NI 6, DEM 5, UDI_I 3, SOC 1, AGIR-E 1, LT 1. Abstain: LAREM 4, DEM 2, UDI_I 2, LR 1
- Meaning: **Pour** = voting pour gave final approval to the bill strengthening the right to abortion as a whole; **Contre** = voting contre opposed final approval of the bill strengthening the right to abortion as a whole. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N40346: CitizenGO's position on 'Renforcement du droit à l'avortement' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N40346: CitizenGO's position on 'Renforcement du ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-15-4414` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-15-4414 --by 'Christopher Joyce'`

### 4. `an-15-3855` l'ensemble du projet de loi relatif à la bioéthique (lecture définitive).

- **Why first (80 points):** a vote on the whole text; the last such vote on its bill; tier 1; split AGIR-E, DEM, LAREM, LR and 4 more (35 against their group); meaning line ready.
- **When / result:** 2021-06-29; Assemblée nationale; adopté; Pour 326, Contre 115, Abstain 42
- **On:** Bioéthique
- **Area:** surrogacy and embryology
- **Lobbies:** Pour: LAREM 209, DEM 32, SOC 24, FI 16, AGIR-E 12, GDR 10, NI 8, LT 7, LR 5, UDI_I 3. Contre: LR 77, UDI_I 10, NI 9, DEM 8, LAREM 6, SOC 2, AGIR-E 2, LT 1. Abstain: LAREM 19, LR 7, GDR 4, DEM 4, LT 3, AGIR-E 2, UDI_I 2, NI 1
- Meaning: **Pour** = voting Yes gave final approval to the whole bioethics bill at its definitive reading in the National Assembly; **Contre** = voting No opposed final approval of the whole bioethics bill at its definitive reading in the National Assembly. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37672: CitizenGO's position on 'Bioéthique' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37672: CitizenGO's position on 'Bioéthique' need))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-15-3855` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-15-3855 --by 'Christopher Joyce'`

### 5. `an-16-3289` l’ensemble du projet de loi constitutionnelle relatif à la liberté de recourir à l’interruption volontaire de grossesse (première lecture).

- **Why first (77 points):** a vote on the whole text; the last such vote on its bill; tier 1; split LIOT, LR, NI, RN (30 against their group); meaning line ready.
- **When / result:** 2024-01-30; Assemblée nationale; adopté; Pour 493, Contre 30, Abstain 23
- **On:** Liberté de recourir à l’interruption volontaire de grossesse
- **Area:** abortion
- **Lobbies:** Pour: RE 164, LFI-NUPES 75, DEM 47, RN 46, LR 40, SOC 31, HOR 26, ECOLO 23, GDR-NUPES 20, LIOT 19, NI 2. Contre: LR 15, RN 12, NI 2, LIOT 1. Abstain: RN 14, LR 4, LIOT 2, DEM 2, NI 1
- Meaning: **Pour** = voting for the constitutional bill as a whole, which would enshrine the freedom to resort to abortion in the constitution; **Contre** = voting against the constitutional bill as a whole, so the freedom to resort to abortion would not be enshrined in the constitution. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L16N49095: CitizenGO's position on 'Liberté de recourir à l’interruption volontaire de grossesse' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L16N49095: CitizenGO's position on 'Liberté de recou))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-16-3289` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-16-3289 --by 'Christopher Joyce'`

### 6. `an-16-629` l'ensemble de la proposition de loi constitutionnelle visant à protéger et à garantir le droit fondamental à l'interruption volontaire de gr

- **Why first (77 points):** a vote on the whole text; the last such vote on its bill; tier 1; split LIOT, LR, NI, RN (32 against their group); meaning line ready.
- **When / result:** 2022-11-24; Assemblée nationale; adopté; Pour 337, Contre 32, Abstain 18
- **On:** Protéger et garantir le droit fondamental à l’interruption volontaire de grossesse et à la contraception
- **Area:** abortion
- **Lobbies:** Pour: RE 98, LFI-NUPES 71, RN 38, DEM 31, HOR 20, ECOLO 20, SOC 19, GDR-NUPES 16, LR 13, LIOT 10, NI 1. Contre: RN 23, LR 7, LIOT 1, NI 1. Abstain: RN 13, LR 2, SOC 1, DEM 1, RE 1
- Meaning: **Pour** = a Pour vote approved the whole constitutional bill that would protect and guarantee abortion and contraception as fundamental rights; **Contre** = a Contre vote opposed the constitutional bill as a whole, so it was not approved at first reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L16N46412: CitizenGO's position on 'Protéger et garantir le droit fondamental à l’interruption volontaire de grossesse et à la contraception' needs a human reading. Add a `
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L16N46412: CitizenGO's position on 'Protéger et gara))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-16-629` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-16-629 --by 'Christopher Joyce'`

### 7. `senat-2019-19` sur l'ensemble de la proposition de loi tendant à assurer la neutralité religieuse des personnes concourant au service public de l'éducation

- **Why first (76 points):** a vote on the whole text; the last such vote on its bill; tier 1; contested: 163-114; split Les Indépendants, Les Républicains, RDSE, UCI (17 against their group); meaning line quotes the source.
- **When / result:** 2019-10-29; Sénat; Pour 163, Contre 114, Abstain 40
- **On:** Service public de l'éducation et neutralité religieuse
- **Area:** religious freedom
- **Lobbies:** Pour: Les Républicains 130, UCI 13, RDSE 13, NI 5, Les Indépendants 2. Contre: SER 56, RDPI 23, CRCE-K 16, UCI 9, Les Indépendants 4, Les Républicains 3, RDSE 3. Abstain: UCI 20, Les Républicains 10, Les Indépendants 7, RDSE 3
- Meaning: **Pour** = to pass the text “Service public de l'éducation et neutralité religieuse” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37850: CitizenGO's position on 'Service public de l'éducation et neutralité religieuse' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37850: CitizenGO's position on 'Service public d))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senat-2019-19` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm senat-2019-19 --by 'Christopher Joyce'`

### 8. `an-14-1291` l'ensemble de la proposition de loi visant à lutter contre le recours à une mère porteuse (première lecture).

- **Why first (75 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 241-262; meaning line ready.
- **When / result:** 2016-06-21; Assemblée nationale; rejeté; Pour 241, Contre 262, Abstain 29
- **On:** Société : lutte contre le recours à une mère porteuse
- **Area:** surrogacy and embryology
- **Lobbies:** Abstain: SER 24, GDR 4, NI 1
- Meaning: **Pour** = pour meant approving, as a whole at first reading, the bill to combat resort to surrogate mothers; **Contre** = contre meant rejecting, as a whole at first reading, the bill to combat resort to surrogate mothers. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L14N33834: CitizenGO's position on 'Société : lutte contre le recours à une mère porteuse' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L14N33834: CitizenGO's position on 'Société : lutte ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-14-1291` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-14-1291 --by 'Christopher Joyce'`

### 9. `an-15-2952` l'ensemble de la proposition de loi visant à renforcer le droit à l'avortement (première lecture).

- **Why first (73 points):** a vote on the whole text; tier 1; contested: 86-59; split AGIR-E, DEM, LAREM, LR (16 against their group); meaning line ready.
- **When / result:** 2020-10-08; Assemblée nationale; adopté; Pour 86, Contre 59, Abstain 7
- **On:** Renforcement du droit à l'avortement
- **Area:** abortion
- **Lobbies:** Pour: LAREM 48, EDS 14, SOC 7, FI 6, DEM 3, GDR 3, LR 2, AGIR-E 2, LT 1. Contre: LR 31, LAREM 10, DEM 6, UDI_I 6, NI 5, AGIR-E 1. Abstain: LAREM 4, LR 2, DEM 1
- Meaning: **Pour** = a Yes vote passed the bill strengthening the right to abortion as a whole, at first reading; **Contre** = a No vote opposed passing the bill strengthening the right to abortion as a whole, at first reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N40346: CitizenGO's position on 'Renforcement du droit à l'avortement' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N40346: CitizenGO's position on 'Renforcement du ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-15-2952` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-15-2952 --by 'Christopher Joyce'`

### 10. `an-15-2742` l'ensemble de la proposition de loi visant à lutter contre les contenus haineux sur internet (lecture définitive).

- **Why first (73 points):** a vote on the whole text; the last such vote on its bill; tier 1; split LAREM, LT, MODEM, NI and 2 more (6 against their group); meaning line ready.
- **When / result:** 2020-05-13; Assemblée nationale; adopté; Pour 355, Contre 150, Abstain 47
- **On:** Lutte contre la haine sur internet
- **Area:** free speech and civil liberties
- **Lobbies:** Pour: LAREM 286, MODEM 43, UDI-A-I 23, LT 1, NI 1, SOC 1. Contre: LR 98, LT 18, FI 17, NI 13, SOC 1, UDI-A-I 1, MODEM 1, LAREM 1. Abstain: SOC 27, LAREM 7, NI 6, LR 4, UDI-A-I 3
- Meaning: **Pour** = voting Yes adopted the bill to tackle hateful online content as a whole at its final reading; **Contre** = voting No rejected the bill to tackle hateful online content as a whole at its final reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37327: CitizenGO's position on 'Lutte contre la haine sur internet' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37327: CitizenGO's position on 'Lutte contre la ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-15-2742` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-15-2742 --by 'Christopher Joyce'`

### 11. `senat-2022-8` sur l'ensemble de la proposition de loi constitutionnelle visant à protéger et à garantir le droit fondamental à l'interruption volontaire d

- **Why first (71 points):** a vote on the whole text; tier 1; contested: 139-172; split Les Indépendants, Les Républicains, NI, RDSE and 1 more (22 against their group); meaning line quotes the source.
- **When / result:** 2022-10-19; Sénat; Pour 139, Contre 172, Abstain 25
- **Area:** abortion
- **Lobbies:** Pour: SER 64, RDPI 18, CRCE-K 15, UCI 15, GEST 12, RDSE 9, Les Indépendants 3, Les Républicains 2, NI 1. Contre: Les Républicains 134, UCI 33, Les Indépendants 3, NI 1, RDSE 1. Abstain: Les Républicains 6, UCI 6, RDPI 6, RDSE 4, Les Indépendants 3
- Meaning: **Pour** = to pass the text “sur l'ensemble de la proposition de loi constitutionnelle visant à protéger et à garantir…” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'sur l'ensemble de la proposition de loi constitutionnelle visant à protéger et à garantir le droit fondamental à l'interruption volontaire d
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'sur l'ensemble de la))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senat-2022-8` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm senat-2022-8 --by 'Christopher Joyce'`

### 12. `an-15-2146` l'ensemble du projet de loi relatif à la bioéthique (première lecture).

- **Why first (70 points):** a vote on the whole text; tier 1; split GDR, LAREM, LR, LT and 4 more (38 against their group); meaning line ready.
- **When / result:** 2019-10-15; Assemblée nationale; adopté; Pour 359, Contre 114, Abstain 72
- **On:** Bioéthique
- **Area:** surrogacy and embryology
- **Lobbies:** Pour: LAREM 250, MODEM 28, SOC 24, FI 15, GDR 12, LR 12, LT 9, UDI-A-I 7, NI 2. Contre: LR 75, UDI-A-I 13, NI 9, LAREM 8, LT 3, MODEM 3, SOC 2, GDR 1. Abstain: LAREM 25, LR 15, MODEM 12, UDI-A-I 7, LT 5, SOC 3, NI 2, GDR 2, FI 1
- Meaning: **Pour** = voting Pour meant approving the whole bioethics bill at its first reading in the National Assembly; **Contre** = voting Contre meant opposing approval of the whole bioethics bill at its first reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37672: CitizenGO's position on 'Bioéthique' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37672: CitizenGO's position on 'Bioéthique' need))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-15-2146` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-15-2146 --by 'Christopher Joyce'`

### 13. `senat-2010-251` sur l'ensemble du projet de loi relatif à la bioéthique dans la rédaction du texte proposé par la commission mixte paritaire

- **Why first (70 points):** a vote on the whole text; tier 1; close: 170-157; split Les Républicains, NI, UCI (7 against their group); meaning line quotes the source.
- **When / result:** 2011-06-23; Sénat; Pour 170, Contre 157, Abstain 12
- **Area:** surrogacy and embryology
- **Lobbies:** Pour: Les Républicains 141, UCI 25, NI 4. Contre: SER 115, CRCE-K 24, RDSE 11, Les Républicains 3, NI 2, UCI 2. Abstain: RDSE 7, Les Républicains 2, NI 2, UCI 1
- Meaning: **Pour** = to pass the text “sur l'ensemble du projet de loi relatif à la bioéthique dans la rédaction du texte…” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'sur l'ensemble du projet de loi relatif à la bioéthique dans la rédaction du texte proposé par la commission mixte paritaire' needs a human 
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'sur l'ensemble du pr))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senat-2010-251` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm senat-2010-251 --by 'Christopher Joyce'`

### 14. `senat-2025-328` sur la motion n° 2, présentée par Mme Christine Bonfanti-Dossat au nom de la commission des affaires sociales, tendant à opposer la question

- **Why first (67 points):** tier 1; close: 169-164; split Les Indépendants, Les Républicains, RDPI, UCI (23 against their group); meaning line ready; this year.
- **When / result:** 2026-07-07; Sénat; Pour 169, Contre 164, Abstain 11
- **Area:** assisted dying
- **Lobbies:** Pour: Les Républicains 126, UCI 38, RDPI 3, Les Indépendants 2. Contre: SER 63, Les Indépendants 18, CRCE-K 18, GEST 16, RDSE 16, UCI 15, RDPI 11, NI 4, Les Républicains 3. Abstain: RDPI 5, UCI 4, SER 1, Les Républicains 1
- Meaning: **Pour** = to declare there is no need to debate the assisted dying bill at this new reading, so the Senate ends its consideration of it without examining the articles; **Contre** = to refuse that motion, so the Senate goes on to debate and vote on the assisted dying bill at its new reading. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('sur la motion n° 2, présentée par Mme Christine Bonfanti-Dossat au nom de la commission des affaires sociales, tendant à'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('sur la motion n° 2, présentée par Mme Christine Bonfanti-Dossat au nom de la commissio))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senat-2025-328` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm senat-2025-328 --by 'Christopher Joyce'`

### 15. `an-17-5728` l'ensemble de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- **Why first (65 points):** a vote on the whole text; watched bill DLR5L17N51672; values proposed: one tick to sign; near-unanimous (491-0, lower); meaning line ready; this year.
- **When / result:** 2026-02-25; Assemblée nationale; adopté; Pour 491, Contre 0, Abstain 69
- **On:** Soins palliatifs et d’accompagnement
- **Area:** assisted dying
- **Lobbies:** Pour: RN 122, EPR 88, SOC 69, DR 47, DEM 36, HOR 34, ECOS 34, LIOT 22, UDDPLR 17, GDR 11, NI 9, LFI-NFP 2. Abstain: LFI-NFP 67, ECOS 2
- Meaning: **Pour** = to pass DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** Pour +2, Contre -2
  - Voted Pour on DLR5L17N51672 (Palliative care law (Loi 2026-404): funds palliative units, non-profit maisons d'accompagn): for passing it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Pour 491, Contre 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5728 --by 'Christopher Joyce'`

### 16. `an-15-4204` l'ensemble de la proposition de loi visant à renforcer le droit à l'avortement (deuxième lecture).

- **Why first (64 points):** a vote on the whole text; tier 1; split AGIR-E, LAREM, NI, SOC (14 against their group); meaning line ready.
- **When / result:** 2021-11-30; Assemblée nationale; adopté; Pour 79, Contre 36, Abstain 8
- **On:** Renforcement du droit à l'avortement
- **Area:** abortion
- **Lobbies:** Pour: LAREM 46, NI 7, SOC 7, FI 7, DEM 7, GDR 2, LT 2, AGIR-E 1. Contre: LR 17, LAREM 8, NI 4, AGIR-E 3, UDI_I 3, SOC 1. Abstain: LAREM 4, SOC 2, DEM 1, AGIR-E 1
- Meaning: **Pour** = voting yes passed the whole bill to strengthen the right to abortion at second reading; **Contre** = voting no opposed passing the whole bill to strengthen the right to abortion at second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N40346: CitizenGO's position on 'Renforcement du droit à l'avortement' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N40346: CitizenGO's position on 'Renforcement du ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-15-4204` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-15-4204 --by 'Christopher Joyce'`

### 17. `an-15-3808` l'ensemble du projet de loi relatif à la bioéthique (nouvelle lecture).

- **Why first (64 points):** a vote on the whole text; tier 1; split DEM, LAREM, LR, NI and 1 more (8 against their group); meaning line ready.
- **When / result:** 2021-06-09; Assemblée nationale; adopté; Pour 84, Contre 43, Abstain 3
- **On:** Bioéthique
- **Area:** surrogacy and embryology
- **Lobbies:** Pour: LAREM 46, SOC 12, AGIR-E 7, DEM 7, FI 4, LR 3, GDR 2, LT 2, NI 1. Contre: LR 32, UDI_I 5, DEM 2, NI 2, SOC 1, LAREM 1. Abstain: LAREM 2, LT 1
- Meaning: **Pour** = voting Pour adopted the bioethics bill as a whole on its second reading; **Contre** = voting Contre opposed adopting the bioethics bill as a whole on its second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37672: CitizenGO's position on 'Bioéthique' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37672: CitizenGO's position on 'Bioéthique' need))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-15-3808` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-15-3808 --by 'Christopher Joyce'`

### 18. `an-14-569` l'ensemble de la proposition de loi tendant à modifier la loi n° 2011-814 du 7 juillet 2011 relative à la bioéthique en autorisant sous cert

- **Why first (63 points):** a vote on the whole text; the last such vote on its bill; tier 1; contested: 314-223; meaning line ready.
- **When / result:** 2013-07-16; Assemblée nationale; adopté; Pour 314, Contre 223, Abstain 3
- **On:** Modifier la loi n° 2011-814 du 7 juillet 2011 relative à la bioéthique en autorisant sous certaines conditions la recherche sur l'embryon et les cellules souches embryonnaires
- **Area:** surrogacy and embryology
- **Lobbies:** Abstain: SRC 3
- Meaning: **Pour** = pour voted to pass the bill amending the 2011 bioethics law to allow research on embryos and embryonic stem cells under certain conditions; **Contre** = contre voted against passing the bill amending the 2011 bioethics law to allow research on embryos and embryonic stem cells under certain conditions. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L14N29621: CitizenGO's position on 'Modifier la loi n° 2011-814 du 7 juillet 2011 relative à la bioéthique en autorisant sous certaines conditions la recherche sur l'embryo
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L14N29621: CitizenGO's position on 'Modifier la loi ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-14-569` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-14-569 --by 'Christopher Joyce'`

### 19. `an-15-2856` l'ensemble du projet de loi relatif à la bioéthique (deuxième lecture).

- **Why first (62 points):** a vote on the whole text; tier 1; split LAREM, LR, MODEM, SOC (11 against their group); meaning line ready.
- **When / result:** 2020-07-31; Assemblée nationale; adopté; Pour 60, Contre 37, Abstain 4
- **On:** Bioéthique
- **Area:** surrogacy and embryology
- **Lobbies:** Pour: LAREM 45, MODEM 7, AGIR-E 2, FI 2, SOC 1, LR 1, GDR 1, EDS 1. Contre: LR 20, LAREM 7, UDI_I 4, LT 2, MODEM 2, SOC 1, NI 1. Abstain: LAREM 3, MODEM 1
- Meaning: **Pour** = a Yes voted to pass the bioethics bill as a whole at second reading; **Contre** = a No voted to reject the bioethics bill as a whole at second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37672: CitizenGO's position on 'Bioéthique' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37672: CitizenGO's position on 'Bioéthique' need))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-15-2856` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-15-2856 --by 'Christopher Joyce'`

### 20. `an-17-5492` l'amendement n° 211 de Mme Abadie-Amiel à l'article 14 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et

- **Why first (61 points):** amendment-level (lower); watched bill DLR5L17N51672; close: 48-45; split DEM, ECOS, EPR, HOR (8 against their group); meaning line ready; this year.
- **When / result:** 2026-02-18; Assemblée nationale; adopté; Pour 48, Contre 45, Abstain 45
- **On:** Soins palliatifs et d’accompagnement
- **Area:** assisted dying
- **Lobbies:** Pour: SOC 17, LFI-NFP 16, DEM 4, GDR 3, LIOT 2, EPR 2, ECOS 2, HOR 2. Contre: EPR 20, DR 11, ECOS 6, HOR 3, NI 2, DEM 2, UDDPLR 1. Abstain: RN 34, UDDPLR 6, HOR 2, ECOS 1, NI 1, EPR 1
- Meaning: **Pour** = to adopt amendment 211 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Lets trained volunteers be involved in the personalised support plan; a palliative-care support detail with no assis)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5492 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (53 waiting): #3 `an-15-4414` 2022-02-23, 80 pts; #5 `an-16-3289` 2024-01-30, 77 pts; #6 `an-16-629` 2022-11-24, 77 pts
- **assisted dying** (132 waiting): #14 `senat-2025-328` 2026-07-07, 67 pts; #15 `an-17-5728` 2026-02-25, 65 pts; #20 `an-17-5492` 2026-02-18, 61 pts
- **gender medicine and children** (6 waiting): #267 `senat-2023-201` 2024-05-28, 19 pts; #268 `senat-2023-202` 2024-05-28, 19 pts; #280 `senat-2023-203` 2024-05-28, 18 pts
- **conversion practices** (1 waiting): #400 `senat-2021-55` 2021-12-07, 11 pts
- **sex-based rights** (1 waiting): #504 `an-15-1440` 2018-11-21, 1 pts
- **parental rights and education** (17 waiting): #105 `an-17-8667` 2026-10-09, 32 pts; #132 `an-15-1516` 2018-11-29, 30 pts; #327 `an-17-7216` 2026-06-01, 15 pts
- **free speech and civil liberties** (63 waiting): #10 `an-15-2742` 2020-05-13, 73 pts; #30 `an-17-5190` 2026-01-26, 55 pts; #33 `an-17-5180` 2026-01-26, 54 pts
- **religious freedom** (41 waiting): #7 `senat-2019-19` 2019-10-29, 76 pts; #29 `senat-2022-271` 2023-04-11, 56 pts; #49 `senat-2020-112` 2021-04-12, 49 pts
- **marriage and family** (105 waiting): #48 `an-15-4410` 2022-02-21, 49 pts; #61 `an-15-4419` 2022-02-24, 43 pts; #117 `senat-2019-72` 2020-01-23, 31 pts
- **surrogacy and embryology** (218 waiting): #1 `an-17-10285` 2026-12-02, 83 pts; #2 `senat-2019-89` 2020-02-04, 83 pts; #4 `an-15-3855` 2021-06-29, 80 pts
- **migration** (1 waiting): #204 `senat-2007-8` 2007-10-03, 24 pts
- **prostitution and trafficking** (26 waiting): #24 `an-17-1725` 2025-05-15, 60 pts; #26 `senat-2015-174` 2016-03-10, 60 pts; #32 `an-14-1265` 2016-04-06, 55 pts
- **organ donation** (1 waiting): #417 `an-16-4064` 2024-06-06, 9 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

