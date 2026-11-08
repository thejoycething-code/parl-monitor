# France 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-11-08, by rules, no AI call. **This list confirms nothing.** It ranks the 140 readings waiting in `config/fr_stance.yaml` (12 proposed, 81 procedural, 47 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-fr-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc fr --confirm an-17-5728 an-17-5492 an-17-5442 an-17-5469 an-17-2106 an-17-1725 senat-2024-237 an-17-2044 an-17-5190 an-17-4839 an-17-5180 an-17-5480 an-17-7472 an-17-5172 an-17-5173 an-17-2021 an-17-5473 an-17-1920 an-17-1930 --by 'Christopher Joyce'

## Top 20

### 1. `senat-2025-328` sur la motion n° 2, présentée par Mme Christine Bonfanti-Dossat au nom de la commission des affaires sociales, tendant à opposer la question

- **Why first (67 points):** tier 1; close: 169-164; split Les Indépendants, Les Républicains, RDPI, UCI (23 against their group); meaning line ready; this year.
- **When / result:** 2026-07-07; Sénat; Pour 169, Contre 164, Abstain 11
- **Area:** assisted dying
- **Lobbies:** Pour: Les Républicains 126, UCI 38, RDPI 3, Les Indépendants 2. Contre: SER 63, Les Indépendants 18, CRCE-K 18, GEST 16, RDSE 16, UCI 15, RDPI 11, NI 4, Les Républicains 3. Abstain: RDPI 5, UCI 4, SER 1, Les Républicains 1
- Meaning: **Pour** = to declare there is no need to debate the assisted dying bill at this new reading, so the Senate ends its consideration of it without examining the articles; **Contre** = to refuse that motion, so the Senate goes on to debate and vote on the assisted dying bill at its new reading. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('sur la motion n° 2, présentée par Mme Christine Bonfanti-Dossat au nom de la commission des affaires sociales, tendant à'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('sur la motion n° 2, présentée par Mme Christine Bonfanti-Dossat au nom de la commissio))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senat-2025-328` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm senat-2025-328 --by 'Christopher Joyce'`

### 2. `an-17-5728` l'ensemble de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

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

### 3. `an-17-5492` l'amendement n° 211 de Mme Abadie-Amiel à l'article 14 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et

- **Why first (61 points):** amendment-level (lower); watched bill DLR5L17N51672; close: 48-45; split DEM, ECOS, EPR, HOR (8 against their group); meaning line ready; this year.
- **When / result:** 2026-02-18; Assemblée nationale; adopté; Pour 48, Contre 45, Abstain 45
- **On:** Soins palliatifs et d’accompagnement
- **Area:** assisted dying
- **Lobbies:** Pour: SOC 17, LFI-NFP 16, DEM 4, GDR 3, LIOT 2, EPR 2, ECOS 2, HOR 2. Contre: EPR 20, DR 11, ECOS 6, HOR 3, NI 2, DEM 2, UDDPLR 1. Abstain: RN 34, UDDPLR 6, HOR 2, ECOS 1, NI 1, EPR 1
- Meaning: **Pour** = to adopt amendment 211 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Lets trained volunteers be involved in the personalised support plan; a palliative-care support detail with no assis)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5492 --by 'Christopher Joyce'`

### 4. `an-17-5442` l'amendement n° 11 de Mme Corneloup et les amendements identiques suivants à l'article premier de la proposition de loi visant à garantir l'

- **Why first (61 points):** amendment-level (lower); watched bill DLR5L17N51672; close-ish: 88-104; split DEM, DR, EPR, HOR and 2 more (14 against their group); meaning line ready; this year.
- **When / result:** 2026-02-17; Assemblée nationale; rejeté; Pour 88, Contre 104, Abstain 2
- **On:** Soins palliatifs et d’accompagnement
- **Area:** assisted dying
- **Lobbies:** Pour: RN 52, DR 13, UDDPLR 8, HOR 4, EPR 3, LIOT 3, NI 2, GDR 2, DEM 1. Contre: LFI-NFP 27, SOC 23, EPR 20, ECOS 13, HOR 8, DEM 6, LIOT 3, NI 3, DR 1. Abstain: GDR 1, HOR 1
- Meaning: **Pour** = to adopt amendment 11 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Makes help from the care team with advance directives optional at the patient's wish; an autonomy tweak with no clea)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5442 --by 'Christopher Joyce'`

### 5. `an-17-5469` l'amendement n° 86 de M. Pilato à l'article 7 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soin

- **Why first (60 points):** amendment-level (lower); watched bill DLR5L17N51672; close: 87-84; split EPR, LIOT, NI, SOC (7 against their group); meaning line ready; this year.
- **When / result:** 2026-02-17; Assemblée nationale; adopté; Pour 87, Contre 84, Abstain 14
- **On:** Soins palliatifs et d’accompagnement
- **Area:** assisted dying
- **Lobbies:** Pour: SOC 29, LFI-NFP 29, ECOS 15, GDR 4, EPR 4, DR 3, LIOT 2, NI 1. Contre: RN 40, EPR 17, HOR 12, UDDPLR 6, NI 4, DEM 3, SOC 1, LIOT 1. Abstain: DR 13, EPR 1
- Meaning: **Pour** = to adopt amendment 86 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Adds prescribed sports activities to the funded scope; marginal with no clear CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5469 --by 'Christopher Joyce'`

### 6. `an-17-2106` l’ensemble de la proposition de loi visant à garantir l'égal accès de tous à l’accompagnement et aux soins palliatifs (première lecture).

- **Why first (60 points):** a vote on the whole text; watched bill DLR5L17N51672; values proposed: one tick to sign; near-unanimous (560-0, lower); meaning line ready.
- **When / result:** 2025-05-27; Assemblée nationale; adopté; Pour 560, Contre 0, Abstain 3
- **On:** Soins palliatifs et d’accompagnement
- **Area:** assisted dying
- **Lobbies:** Pour: RN 121, EPR 90, LFI-NFP 67, SOC 65, DR 49, ECOS 36, DEM 35, HOR 33, LIOT 23, PO847173 16, GDR 15, NI 10. Abstain: RN 2, DEM 1
- Meaning: **Pour** = to pass DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** Pour +2, Contre -2
  - Voted Pour on DLR5L17N51672 (Palliative care law (Loi 2026-404): funds palliative units, non-profit maisons d'accompagn): for passing it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Pour 560, Contre 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-2106 --by 'Christopher Joyce'`

### 7. `an-17-1725` l'ensemble de la proposition de loi visant à lutter contre la pédocriminalité (première lecture).

- **Why first (60 points):** a vote on the whole text; the last such vote on its bill; tier 1; values proposed: one tick to sign; near-unanimous (56-0, lower); meaning line ready.
- **When / result:** 2025-05-15; Assemblée nationale; adopté; Pour 56, Contre 0
- **On:** Lutter contre la pédocriminalité
- **Area:** prostitution and trafficking
- **Lobbies:** Pour: LIOT 13, RN 10, DEM 7, SOC 6, LFI-NFP 5, HOR 4, GDR 3, ECOS 3, EPR 2, PO847173 2, DR 1
- Meaning: **Pour** = voted to pass, as a whole and at first reading, the bill to combat the sexual abuse of children; **Contre** = voted against passing that bill to combat the sexual abuse of children. _(read by the free session judge)_
- **Proposed:** Pour +2, Contre -2
  - Voted Pour on DLR5L17N50627 (Strengthens criminal law against child sexual abuse and exploitation): for passing it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Pour 56, Contre 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-1725 --by 'Christopher Joyce'`

### 8. `senat-2024-237` sur l'ensemble de la proposition de loi visant à reconnaître le préjudice subi par les personnes condamnées sur le fondement de la législati

- **Why first (60 points):** a vote on the whole text; the last such vote on its bill; tier 1; values proposed: one tick to sign; near-unanimous (340-0, lower); meaning line ready.
- **When / result:** 2025-03-20; Sénat; Pour 340, Contre 0, Abstain 1
- **On:** Proposition de loi visant à reconnaître le préjudice subi par les personnes condamnées sur le fondement de la législation pénalisant l’avortement, et par toutes les femmes, avant la loi n° 75-17 du 17
- **Area:** abortion
- **Lobbies:** Pour: Les Républicains 130, SER 65, UCI 58, RDPI 19, Les Indépendants 18, CRCE-K 17, RDSE 17, GEST 16. Abstain: UCI 1
- Meaning: **Pour** = voted to pass the bill recognising the harm done to people convicted under abortion bans, and to all women, before the 1975 law legalising abortion; **Contre** = voted against passing that bill recognising the harm caused by the pre-1975 abortion bans. _(read by the free session judge)_
- **Proposed:** Pour -2, Contre +2
  - Voted Pour on DLR5L17N51351 (Senate version of the bill recognising as a wrong the harm suffered by women convicted und): for passing it, against CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Pour 340, Contre 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm senat-2024-237 --by 'Christopher Joyce'`

### 9. `an-17-2044` l'amendement n° 376 de Mme Runel à l'article 11 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- **Why first (57 points):** amendment-level (lower); watched bill DLR5L17N51670; close: 43-46; split ECOS, GDR, RN, SOC (11 against their group); meaning line ready.
- **When / result:** 2025-05-23; Assemblée nationale; rejeté; Pour 43, Contre 46, Abstain 7
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: LFI-NFP 26, RN 9, SOC 4, ECOS 3, GDR 1. Contre: EPR 14, DEM 9, HOR 6, RN 5, SOC 4, DR 2, UDR 2, NI 1, GDR 1, LIOT 1, ECOS 1. Abstain: RN 3, ECOS 2, DR 1, UDR 1
- Meaning: **Pour** = to adopt amendment 376 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Requires acts recorded in the information system to be notified to the person and any protection guardian, a transpa)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-2044 --by 'Christopher Joyce'`

### 10. `an-17-5190` l'amendement n° 101 de M. Delaporte à l'article 6 de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'u

- **Why first (55 points):** amendment-level (lower); watched bill DLR5L17N53187; close: 73-74; split DR, EPR, HOR (3 against their group); meaning line ready; this year.
- **When / result:** 2026-01-26; Assemblée nationale; rejeté; Pour 73, Contre 74, Abstain 6
- **On:** Protéger les mineurs des risques auxquels les expose l’utilisation des réseaux sociaux
- **Area:** free speech and civil liberties
- **Lobbies:** Pour: RN 21, LFI-NFP 20, SOC 10, HOR 9, ECOS 8, GDR 3, DR 1, EPR 1. Contre: EPR 54, DR 7, DEM 5, UDDPLR 4, NI 2, HOR 1, LIOT 1. Abstain: DEM 2, DR 1, EPR 1, ECOS 1, SOC 1
- Meaning: **Pour** = to adopt amendment 101 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Exempts adult lycée pupils from the school phone ban; no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5190 --by 'Christopher Joyce'`

### 11. `an-17-4839` l'ensemble de la proposition de loi visant à reconnaître le préjudice subi par les personnes condamnées sur le fondement de la législation p

- **Why first (55 points):** a vote on the whole text; tier 1; values proposed: one tick to sign; near-unanimous (93-0, lower); meaning line ready; this year.
- **When / result:** 2025-12-18; Assemblée nationale; adopté; Pour 93, Contre 0
- **Area:** abortion
- **Lobbies:** Pour: LFI-NFP 21, SOC 16, EPR 15, ECOS 11, DR 7, DEM 7, HOR 6, RN 5, UDDPLR 2, LIOT 2, NI 1
- Meaning: **Pour** = to pass, as a whole, the bill recognising the harm done to women convicted under the old abortion ban, and to all women, before the 1975 abortion law; **Contre** = to reject that bill as a whole. _(read by the free session judge)_
- **Proposed:** Pour -2, Contre +2
  - Voted Pour on an-17-4839 (Officially recognises as a wrong the convictions and harm under France's pre-1975 abortion): for passing it, against CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Pour 93, Contre 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-4839 --by 'Christopher Joyce'`

### 12. `an-17-5180` l'amendement n° 115 de M. Portier après l'article 3 de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l

- **Why first (54 points):** amendment-level (lower); watched bill DLR5L17N53187; close: 79-72; split HOR, UDDPLR (6 against their group); meaning line ready; this year.
- **When / result:** 2026-01-26; Assemblée nationale; adopté; Pour 79, Contre 72, Abstain 6
- **On:** Protéger les mineurs des risques auxquels les expose l’utilisation des réseaux sociaux
- **Area:** free speech and civil liberties
- **Lobbies:** Pour: LFI-NFP 28, RN 20, DR 9, ECOS 9, HOR 5, DEM 3, UDDPLR 3, LIOT 1, GDR 1. Contre: EPR 58, SOC 7, HOR 5, NI 1, UDDPLR 1. Abstain: SOC 3, DEM 2, HOR 1
- Meaning: **Pour** = to adopt amendment 115 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Bans advertising of social networks aimed at minors; no clear CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5180 --by 'Christopher Joyce'`

### 13. `an-17-5480` l'amendement n° 59 de Mme Dogor-Such à l'article 11 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et au

- **Why first (53 points):** amendment-level (lower); watched bill DLR5L17N51672; close: 27-25; split DR, RN (4 against their group); meaning line ready; this year.
- **When / result:** 2026-02-18; Assemblée nationale; adopté; Pour 27, Contre 25, Abstain 2
- **On:** Soins palliatifs et d’accompagnement
- **Area:** assisted dying
- **Lobbies:** Pour: RN 18, UDDPLR 4, DR 3, NI 1, LIOT 1. Contre: ECOS 7, LFI-NFP 5, SOC 4, HOR 3, DR 2, EPR 2, RN 2. Abstain: DEM 2
- Meaning: **Pour** = to adopt amendment 59 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Removes the reference to bereavement from care home projects; narrow drafting point with no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5480 --by 'Christopher Joyce'`

### 14. `an-17-7472` l'amendement n° 381 de Mme Gruet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- **Why first (52 points):** amendment-level (lower); watched bill DLR5L17N51670; contested: 83-117; split DEM, EPR, HOR, NI and 1 more (9 against their group); meaning line ready; this year.
- **When / result:** 2026-06-23; Assemblée nationale; rejeté; Pour 83, Contre 117, Abstain 2
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: RN 55, DR 16, EPR 4, UDDPLR 3, HOR 2, NI 1, SOC 1, DEM 1. Contre: SOC 33, LFI-NFP 26, EPR 19, ECOS 14, DEM 12, HOR 6, LIOT 4, NI 2, GDR 1. Abstain: DEM 1, RN 1
- Meaning: **Pour** = to adopt amendment 381 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Specifies the doctor or nurse must be in active practice rather than retired; a clarification with no real stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-7472 --by 'Christopher Joyce'`

### 15. `an-17-5172` l'amendement n° 74 de M. Iordanoff après l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les e

- **Why first (52 points):** amendment-level (lower); watched bill DLR5L17N53187; close: 76-77; split DEM, EPR (2 against their group); meaning line ready; this year.
- **When / result:** 2026-01-26; Assemblée nationale; rejeté; Pour 76, Contre 77, Abstain 1
- **On:** Protéger les mineurs des risques auxquels les expose l’utilisation des réseaux sociaux
- **Area:** free speech and civil liberties
- **Lobbies:** Pour: LFI-NFP 26, RN 20, SOC 10, ECOS 10, DEM 3, GDR 3, UDDPLR 3, EPR 1. Contre: EPR 54, HOR 10, DR 8, NI 2, LIOT 2, DEM 1. Abstain: UDDPLR 1
- Meaning: **Pour** = to adopt amendment 74 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Asks platforms to prevent recommending illegal or harmful content to minors; no clear CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5172 --by 'Christopher Joyce'`

### 16. `an-17-5173` l'amendement n° 75 de M. Iordanoff après l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les e

- **Why first (52 points):** amendment-level (lower); watched bill DLR5L17N53187; close: 76-75; split DEM, EPR (3 against their group); meaning line ready; this year.
- **When / result:** 2026-01-26; Assemblée nationale; adopté; Pour 76, Contre 75, Abstain 5
- **On:** Protéger les mineurs des risques auxquels les expose l’utilisation des réseaux sociaux
- **Area:** free speech and civil liberties
- **Lobbies:** Pour: LFI-NFP 26, RN 20, SOC 10, ECOS 10, UDDPLR 4, GDR 3, DEM 2, EPR 1. Contre: EPR 54, DR 9, HOR 5, DEM 5, LIOT 1, NI 1. Abstain: HOR 3, DEM 1, EPR 1
- Meaning: **Pour** = to adopt amendment 75 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Treats platforms as publishers for recommendations to minors' accounts; liability design with no clear CitizenGO sta)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5173 --by 'Christopher Joyce'`

### 17. `an-17-2021` l'amendement n° 2143 de M. Clouet à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- **Why first (52 points):** amendment-level (lower); watched bill DLR5L17N51670; close-ish: 67-57; split DEM, EPR, HOR, RN (13 against their group); meaning line ready.
- **When / result:** 2025-05-23; Assemblée nationale; adopté; Pour 67, Contre 57, Abstain 6
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: LFI-NFP 25, SOC 16, ECOS 8, RN 5, HOR 4, EPR 4, DEM 3, GDR 1, LIOT 1. Contre: RN 32, EPR 14, DEM 4, DR 3, UDR 3, HOR 1. Abstain: HOR 2, SOC 2, RN 2
- Meaning: **Pour** = to adopt amendment 2143 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Changes 'not' to 'no longer' on whether the health professional must stay beside the person after administration, a )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-2021 --by 'Christopher Joyce'`

### 18. `an-17-5473` l'amendement n° 91 de Mme Erodi et l'amendement identique suivant à l'article 8 de la proposition de loi visant à garantir l'égal accès de t

- **Why first (51 points):** amendment-level (lower); watched bill DLR5L17N51672; contested: 79-98; split DEM, EPR, LIOT, NI and 1 more (7 against their group); meaning line ready; this year.
- **When / result:** 2026-02-17; Assemblée nationale; rejeté; Pour 79, Contre 98, Abstain 2
- **On:** Soins palliatifs et d’accompagnement
- **Area:** assisted dying
- **Lobbies:** Pour: SOC 29, LFI-NFP 25, ECOS 16, GDR 3, LIOT 2, DEM 2, EPR 1, NI 1. Contre: RN 38, EPR 21, DR 15, HOR 7, UDDPLR 5, NI 4, DEM 4, LIOT 3, SOC 1. Abstain: HOR 2
- Meaning: **Pour** = to adopt amendment 91 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Broadens health training content to pain, end of life, disability and minors; no clear CitizenGO stake and vague on )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5473 --by 'Christopher Joyce'`

### 19. `an-17-1920` l'amendement n° 1814 de Mme Colin-Oesterlé à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- **Why first (50 points):** amendment-level (lower); watched bill DLR5L17N51670; close-ish: 56-63; split DEM, EPR, LFI-NFP, SOC (9 against their group); meaning line ready.
- **When / result:** 2025-05-21; Assemblée nationale; rejeté; Pour 56, Contre 63, Abstain 17
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: RN 27, HOR 8, DR 6, LFI-NFP 5, EPR 4, UDR 4, SOC 1, DEM 1. Contre: SOC 19, EPR 18, DEM 10, ECOS 7, LFI-NFP 3, NI 2, LIOT 2, GDR 2. Abstain: LFI-NFP 11, RN 3, NI 1, HOR 1, LIOT 1
- Meaning: **Pour** = to adopt amendment 1814 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Has the doctor read the patient's personalised support plan, if one exists, for coherence with the palliative care b)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-1920 --by 'Christopher Joyce'`

### 20. `an-17-1930` l'amendement n° 602 de Mme Thiébault-Martinez à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- **Why first (50 points):** amendment-level (lower); watched bill DLR5L17N51670; contested: 99-72; split DEM, ECOS, EPR, HOR and 2 more (14 against their group); meaning line ready.
- **When / result:** 2025-05-21; Assemblée nationale; adopté; Pour 99, Contre 72, Abstain 7
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: RN 51, SOC 23, UDR 7, EPR 4, DR 4, HOR 4, DEM 2, ECOS 2, NI 1, LIOT 1. Contre: LFI-NFP 30, EPR 14, DEM 13, HOR 7, GDR 3, LIOT 2, ECOS 2, NI 1. Abstain: RN 3, ECOS 2, DEM 1, LFI-NFP 1
- Meaning: **Pour** = to adopt amendment 602 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Extends the offer of psychological referral to the person's relatives; supportive but no direct effect on access to )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-1930 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (10 waiting): #8 `senat-2024-237` 2025-03-20, 60 pts; #11 `an-17-4839` 2025-12-18, 55 pts; #82 `an-17-4576` 2025-12-05, 26 pts
- **assisted dying** (75 waiting): #1 `senat-2025-328` 2026-07-07, 67 pts; #2 `an-17-5728` 2026-02-25, 65 pts; #3 `an-17-5492` 2026-02-18, 61 pts
- **gender medicine and children** (3 waiting): #119 `senat-2023-201` 2024-05-28, 12 pts; #122 `senat-2023-203` 2024-05-28, 11 pts; #125 `senat-2023-202` 2024-05-28, 9 pts
- **parental rights and education** (3 waiting): #84 `an-17-8667` 2026-10-09, 25 pts; #126 `an-17-7216` 2026-06-01, 8 pts; #140 `an-17-7215` 2026-06-01, -7 pts
- **free speech and civil liberties** (34 waiting): #10 `an-17-5190` 2026-01-26, 55 pts; #12 `an-17-5180` 2026-01-26, 54 pts; #15 `an-17-5172` 2026-01-26, 52 pts
- **religious freedom** (7 waiting): #59 `senat-2025-234` 2026-05-05, 29 pts; #60 `senat-2025-235` 2026-05-05, 29 pts; #61 `senat-2025-236` 2026-05-05, 29 pts
- **surrogacy and embryology** (2 waiting): #74 `an-17-3623` 2025-11-09, 28 pts; #106 `an-17-7934` 2026-07-02, 17 pts
- **prostitution and trafficking** (7 waiting): #7 `an-17-1725` 2025-05-15, 60 pts; #83 `an-17-8641` 2026-10-09, 25 pts; #95 `an-17-8542` 2026-10-06, 23 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

