# France 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-10-24, by rules, no AI call. **This list confirms nothing.** It ranks the 233 readings waiting in `config/fr_stance.yaml` (12 proposed, 81 procedural, 140 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-fr-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc fr --confirm an-17-5728 an-17-5492 an-17-5442 an-17-5469 an-17-2106 an-17-1725 senat-2024-237 an-17-2044 an-17-5190 --by 'Christopher Joyce'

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

### 3. `senat-2025-157` sur l'article 4 de la proposition de loi relative au droit à l'aide à mourir

- **Why first (64 points):** amendment-level (lower); watched bill DLR5L17N51670; close-ish: 123-144; split CRCE-K, Les Indépendants, Les Républicains, RDPI and 1 more (58 against their group); meaning line ready; this year.
- **When / result:** 2026-01-21; Sénat; Pour 123, Contre 144, Abstain 51
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: Les Républicains 76, UCI 17, CRCE-K 15, RDPI 11, Les Indépendants 4. Contre: SER 62, Les Républicains 31, UCI 22, RDSE 17, Les Indépendants 5, CRCE-K 3, RDPI 3, NI 1. Abstain: GEST 16, UCI 15, Les Indépendants 11, Les Républicains 5, RDPI 4
- Meaning: **Pour** = to adopt article 4 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('sur l'article 4 de la proposition de loi relative au droit à l'aide à mourir'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Article vote; text not read.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senat-2025-157` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm senat-2025-157 --by 'Christopher Joyce'`

### 4. `senat-2025-156` sur l'amendement n° 165 rectifié bis, présenté par M. Bernard Fialaire et plusieurs de ses collègues, à l'article 4 de la proposition de loi

- **Why first (63 points):** amendment-level (lower); watched bill DLR5L17N51670; close-ish: 134-150; split CRCE-K, Les Indépendants, Les Républicains, RDPI and 3 more (18 against their group); meaning line ready; this year.
- **When / result:** 2026-01-21; Sénat; Pour 134, Contre 150, Abstain 14
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: SER 62, GEST 16, RDSE 15, CRCE-K 15, UCI 12, RDPI 11, Les Indépendants 2, Les Républicains 1. Contre: Les Républicains 125, Les Indépendants 9, UCI 6, CRCE-K 3, RDPI 3, RDSE 2, NI 1, SER 1. Abstain: Les Indépendants 9, RDPI 4, Les Républicains 1
- Meaning: **Pour** = to adopt amendment 165 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('sur l'amendement n° 165 rectifié bis, présenté par M. Bernard Fialaire et plusieurs de ses collègues, à l'article 4 de l'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Sénat text not read.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senat-2025-156` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm senat-2025-156 --by 'Christopher Joyce'`

### 5. `an-17-5492` l'amendement n° 211 de Mme Abadie-Amiel à l'article 14 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et

- **Why first (61 points):** amendment-level (lower); watched bill DLR5L17N51672; close: 48-45; split DEM, ECOS, EPR, HOR (8 against their group); meaning line ready; this year.
- **When / result:** 2026-02-18; Assemblée nationale; adopté; Pour 48, Contre 45, Abstain 45
- **On:** Soins palliatifs et d’accompagnement
- **Area:** assisted dying
- **Lobbies:** Pour: SOC 17, LFI-NFP 16, DEM 4, GDR 3, LIOT 2, EPR 2, ECOS 2, HOR 2. Contre: EPR 20, DR 11, ECOS 6, HOR 3, NI 2, DEM 2, UDDPLR 1. Abstain: RN 34, UDDPLR 6, HOR 2, ECOS 1, NI 1, EPR 1
- Meaning: **Pour** = to adopt amendment 211 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Lets trained volunteers be involved in the personalised support plan; a palliative-care support detail with no assis)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5492 --by 'Christopher Joyce'`

### 6. `an-17-5442` l'amendement n° 11 de Mme Corneloup et les amendements identiques suivants à l'article premier de la proposition de loi visant à garantir l'

- **Why first (61 points):** amendment-level (lower); watched bill DLR5L17N51672; close-ish: 88-104; split DEM, DR, EPR, HOR and 2 more (14 against their group); meaning line ready; this year.
- **When / result:** 2026-02-17; Assemblée nationale; rejeté; Pour 88, Contre 104, Abstain 2
- **On:** Soins palliatifs et d’accompagnement
- **Area:** assisted dying
- **Lobbies:** Pour: RN 52, DR 13, UDDPLR 8, HOR 4, EPR 3, LIOT 3, NI 2, GDR 2, DEM 1. Contre: LFI-NFP 27, SOC 23, EPR 20, ECOS 13, HOR 8, DEM 6, LIOT 3, NI 3, DR 1. Abstain: GDR 1, HOR 1
- Meaning: **Pour** = to adopt amendment 11 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Makes help from the care team with advance directives optional at the patient's wish; an autonomy tweak with no clea)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5442 --by 'Christopher Joyce'`

### 7. `senat-2025-150` sur les amendements identiques n° 209 rectifié ter, présenté par Mme Marie-Pierre de la Gontrie et plusieurs de ses collègues, n° 246 rectif

- **Why first (61 points):** amendment-level (lower); watched bill DLR5L17N51670; close-ish: 150-168; split CRCE-K, Les Indépendants, RDPI, UCI (33 against their group); meaning line ready; this year.
- **When / result:** 2026-01-20; Sénat; Pour 150, Contre 168, Abstain 19
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: SER 65, UCI 22, RDSE 17, GEST 16, CRCE-K 15, RDPI 11, Les Indépendants 4. Contre: Les Républicains 127, UCI 25, Les Indépendants 9, RDPI 4, CRCE-K 3. Abstain: UCI 8, Les Indépendants 7, RDPI 4
- Meaning: **Pour** = to adopt amendment 209 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('sur les amendements identiques n° 209 rectifié ter, présenté par Mme Marie-Pierre de la Gontrie et plusieurs de ses coll'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Sénat text not read.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senat-2025-150` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm senat-2025-150 --by 'Christopher Joyce'`

### 8. `senat-2025-154` sur les amendements identiques n° 55 rectifié, présenté par M. Olivier Henno et plusieurs de ses collègues, et n° 141 rectifié, présenté par

- **Why first (61 points):** amendment-level (lower); watched bill DLR5L17N51670; close-ish: 147-167; split CRCE-K, Les Indépendants, RDPI, UCI (29 against their group); meaning line ready; this year.
- **When / result:** 2026-01-20; Sénat; Pour 147, Contre 167, Abstain 21
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: SER 63, UCI 23, RDSE 17, CRCE-K 16, GEST 16, RDPI 11, Les Indépendants 1. Contre: Les Républicains 127, UCI 24, Les Indépendants 10, RDPI 3, CRCE-K 2, NI 1. Abstain: Les Indépendants 9, UCI 8, RDPI 4
- Meaning: **Pour** = to adopt amendment 55 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('sur les amendements identiques n° 55 rectifié, présenté par M. Olivier Henno et plusieurs de ses collègues, et n° 141 re'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Sénat text not read.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senat-2025-154` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm senat-2025-154 --by 'Christopher Joyce'`

### 9. `an-17-5469` l'amendement n° 86 de M. Pilato à l'article 7 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soin

- **Why first (60 points):** amendment-level (lower); watched bill DLR5L17N51672; close: 87-84; split EPR, LIOT, NI, SOC (7 against their group); meaning line ready; this year.
- **When / result:** 2026-02-17; Assemblée nationale; adopté; Pour 87, Contre 84, Abstain 14
- **On:** Soins palliatifs et d’accompagnement
- **Area:** assisted dying
- **Lobbies:** Pour: SOC 29, LFI-NFP 29, ECOS 15, GDR 4, EPR 4, DR 3, LIOT 2, NI 1. Contre: RN 40, EPR 17, HOR 12, UDDPLR 6, NI 4, DEM 3, SOC 1, LIOT 1. Abstain: DR 13, EPR 1
- Meaning: **Pour** = to adopt amendment 86 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Adds prescribed sports activities to the funded scope; marginal with no clear CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5469 --by 'Christopher Joyce'`

### 10. `an-17-2106` l’ensemble de la proposition de loi visant à garantir l'égal accès de tous à l’accompagnement et aux soins palliatifs (première lecture).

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

### 11. `an-17-1725` l'ensemble de la proposition de loi visant à lutter contre la pédocriminalité (première lecture).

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

### 12. `senat-2024-237` sur l'ensemble de la proposition de loi visant à reconnaître le préjudice subi par les personnes condamnées sur le fondement de la législati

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

### 13. `an-17-5722` l'amendement n° 8 de M. Hetzel à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (seconde délibération) (deuxième l

- **Why first (58 points):** amendment-level (lower); watched bill DLR5L17N51670; contested: 119-176; split DEM, DR, EPR, HOR and 3 more (29 against their group); meaning line ready; this year.
- **When / result:** 2026-02-25; Assemblée nationale; rejeté; Pour 119, Contre 176, Abstain 10
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: RN 65, DR 20, EPR 9, HOR 8, UDDPLR 6, DEM 5, NI 3, LIOT 2, SOC 1. Contre: SOC 41, LFI-NFP 38, EPR 33, ECOS 21, DEM 15, HOR 13, LIOT 6, GDR 5, NI 3, DR 1. Abstain: HOR 2, RN 2, GDR 2, LFI-NFP 1, DEM 1, DR 1, EPR 1
- Meaning: **Pour** = to adopt amendment 8 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('l'amendement n° 8 de M. Hetzel à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (seconde délib'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Hetzel amendment 8 to article 4 in the second deliberation: text not available, so direction cannot be judged.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-17-5722` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-17-5722 --by 'Christopher Joyce'`

### 14. `senat-2025-153` sur l'amendement n° 283 rectifié, présenté par Mme Silvana Silvani et plusieurs de ses collègues, à l'article 4 de la proposition de loi rel

- **Why first (58 points):** amendment-level (lower); watched bill DLR5L17N51670; close-ish: 131-151; split CRCE-K, Les Indépendants, RDPI, UCI (14 against their group); meaning line ready; this year.
- **When / result:** 2026-01-20; Sénat; Pour 131, Contre 151, Abstain 14
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: SER 63, RDSE 17, CRCE-K 16, GEST 16, RDPI 11, Les Indépendants 4, UCI 4. Contre: Les Républicains 127, Les Indépendants 9, UCI 8, RDPI 4, CRCE-K 2, NI 1. Abstain: Les Indépendants 7, RDPI 4, UCI 3
- Meaning: **Pour** = to adopt amendment 283 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('sur l'amendement n° 283 rectifié, présenté par Mme Silvana Silvani et plusieurs de ses collègues, à l'article 4 de la pr'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Sénat text not read.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senat-2025-153` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm senat-2025-153 --by 'Christopher Joyce'`

### 15. `senat-2025-155` sur l'amendement n° 254 rectifié, présenté par Mme Anne Souyris et les membres du groupe Écologiste - Solidarité et Territoires, à l'article

- **Why first (57 points):** amendment-level (lower); watched bill DLR5L17N51670; close-ish: 129-152; split CRCE-K, Les Indépendants, RDPI, UCI (13 against their group); meaning line ready; this year.
- **When / result:** 2026-01-20; Sénat; Pour 129, Contre 152, Abstain 14
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: SER 63, RDSE 17, GEST 16, CRCE-K 15, RDPI 11, Les Indépendants 4, UCI 3. Contre: Les Républicains 127, UCI 9, Les Indépendants 9, CRCE-K 3, RDPI 3, NI 1. Abstain: Les Indépendants 7, RDPI 4, UCI 3
- Meaning: **Pour** = to adopt amendment 254 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('sur l'amendement n° 254 rectifié, présenté par Mme Anne Souyris et les membres du groupe Écologiste - Solidarité et Terr'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Sénat text not read.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senat-2025-155` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm senat-2025-155 --by 'Christopher Joyce'`

### 16. `an-17-2044` l'amendement n° 376 de Mme Runel à l'article 11 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- **Why first (57 points):** amendment-level (lower); watched bill DLR5L17N51670; close: 43-46; split ECOS, GDR, RN, SOC (11 against their group); meaning line ready.
- **When / result:** 2025-05-23; Assemblée nationale; rejeté; Pour 43, Contre 46, Abstain 7
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: LFI-NFP 26, RN 9, SOC 4, ECOS 3, GDR 1. Contre: EPR 14, DEM 9, HOR 6, RN 5, SOC 4, DR 2, UDR 2, NI 1, GDR 1, LIOT 1, ECOS 1. Abstain: RN 3, ECOS 2, DR 1, UDR 1
- Meaning: **Pour** = to adopt amendment 376 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Requires acts recorded in the information system to be notified to the person and any protection guardian, a transpa)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-2044 --by 'Christopher Joyce'`

### 17. `an-17-1988` l'amendement n° 2651 du Gouvernement à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- **Why first (57 points):** amendment-level (lower); watched bill DLR5L17N51670; close: 62-68; split DEM, EPR, RN, UDR (11 against their group); meaning line ready.
- **When / result:** 2025-05-22; Assemblée nationale; rejeté; Pour 62, Contre 68, Abstain 3
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: RN 37, EPR 7, DEM 7, DR 5, HOR 4, UDR 2. Contre: LFI-NFP 26, SOC 15, ECOS 12, EPR 10, RN 2, DEM 1, LIOT 1, UDR 1. Abstain: LIOT 1, UDR 1, RN 1
- Meaning: **Pour** = to adopt amendment 2651 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('l'amendement n° 2651 du Gouvernement à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (premièr'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Pulls both ways; check.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `an-17-1988` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm an-17-1988 --by 'Christopher Joyce'`

### 18. `an-17-5190` l'amendement n° 101 de M. Delaporte à l'article 6 de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'u

- **Why first (55 points):** amendment-level (lower); watched bill DLR5L17N53187; close: 73-74; split DR, EPR, HOR (3 against their group); meaning line ready; this year.
- **When / result:** 2026-01-26; Assemblée nationale; rejeté; Pour 73, Contre 74, Abstain 6
- **On:** Protéger les mineurs des risques auxquels les expose l’utilisation des réseaux sociaux
- **Area:** free speech and civil liberties
- **Lobbies:** Pour: RN 21, LFI-NFP 20, SOC 10, HOR 9, ECOS 8, GDR 3, DR 1, EPR 1. Contre: EPR 54, DR 7, DEM 5, UDDPLR 4, NI 2, HOR 1, LIOT 1. Abstain: DEM 2, DR 1, EPR 1, ECOS 1, SOC 1
- Meaning: **Pour** = to adopt amendment 101 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Exempts adult lycée pupils from the school phone ban; no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc fr --confirm an-17-5190 --by 'Christopher Joyce'`

### 19. `senat-2025-149` sur l'amendement n° 328 rectifié ter, présenté par M. Olivier Cadic et plusieurs de ses collègues, à l'article 4 de la proposition de loi re

- **Why first (55 points):** amendment-level (lower); watched bill DLR5L17N51670; contested: 131-175; split CRCE-K, Les Indépendants, RDPI, UCI (30 against their group); meaning line ready; this year.
- **When / result:** 2026-01-20; Sénat; Pour 131, Contre 175, Abstain 32
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: SER 63, UCI 19, GEST 16, CRCE-K 15, RDPI 11, Les Indépendants 4, RDSE 3. Contre: Les Républicains 127, UCI 32, Les Indépendants 9, RDPI 4, CRCE-K 3. Abstain: RDSE 14, Les Indépendants 7, UCI 5, RDPI 4, SER 2
- Meaning: **Pour** = to adopt amendment 328 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('sur l'amendement n° 328 rectifié ter, présenté par M. Olivier Cadic et plusieurs de ses collègues, à l'article 4 de la p'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Sénat text not read.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senat-2025-149` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm senat-2025-149 --by 'Christopher Joyce'`

### 20. `senat-2025-151` sur l'amendement n° 186 rectifié, présenté par Mme Véronique Guillotin et plusieurs de ses collègues, à l'article 4 de la proposition de loi

- **Why first (55 points):** amendment-level (lower); watched bill DLR5L17N51670; contested: 134-184; split CRCE-K, Les Indépendants, RDPI, UCI (33 against their group); meaning line ready; this year.
- **When / result:** 2026-01-20; Sénat; Pour 134, Contre 184, Abstain 18
- **On:** Fin de vie
- **Area:** assisted dying
- **Lobbies:** Pour: SER 63, UCI 23, RDSE 17, CRCE-K 16, RDPI 11, Les Indépendants 4. Contre: Les Républicains 127, UCI 25, GEST 16, Les Indépendants 9, RDPI 4, CRCE-K 2, NI 1. Abstain: UCI 7, Les Indépendants 7, RDPI 4
- Meaning: **Pour** = to adopt amendment 186 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('sur l'amendement n° 186 rectifié, présenté par Mme Véronique Guillotin et plusieurs de ses collègues, à l'article 4 de l'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Sénat text not read.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `senat-2025-151` in config/fr_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc fr --confirm senat-2025-151 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (10 waiting): #12 `senat-2024-237` 2025-03-20, 60 pts; #21 `an-17-4839` 2025-12-18, 55 pts; #161 `an-17-4576` 2025-12-05, 26 pts
- **assisted dying** (161 waiting): #1 `senat-2025-328` 2026-07-07, 67 pts; #2 `an-17-5728` 2026-02-25, 65 pts; #3 `senat-2025-157` 2026-01-21, 64 pts
- **gender medicine and children** (4 waiting): #37 `senat-2023-204` 2024-05-28, 51 pts; #210 `senat-2023-201` 2024-05-28, 12 pts; #213 `senat-2023-203` 2024-05-28, 11 pts
- **parental rights and education** (3 waiting): #163 `an-17-8667` 2026-10-09, 25 pts; #219 `an-17-7216` 2026-06-01, 8 pts; #233 `an-17-7215` 2026-06-01, -7 pts
- **free speech and civil liberties** (37 waiting): #18 `an-17-5190` 2026-01-26, 55 pts; #27 `an-17-5180` 2026-01-26, 54 pts; #33 `an-17-5172` 2026-01-26, 52 pts
- **religious freedom** (10 waiting): #131 `senat-2025-234` 2026-05-05, 29 pts; #132 `senat-2025-235` 2026-05-05, 29 pts; #133 `senat-2025-236` 2026-05-05, 29 pts
- **surrogacy and embryology** (2 waiting): #151 `an-17-3623` 2025-11-09, 28 pts; #194 `an-17-7934` 2026-07-02, 17 pts
- **prostitution and trafficking** (7 waiting): #11 `an-17-1725` 2025-05-15, 60 pts; #162 `an-17-8641` 2026-10-09, 25 pts; #182 `an-17-8542` 2026-10-06, 23 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

