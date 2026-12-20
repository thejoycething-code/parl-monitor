# France 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person. Every amendment and article vote on our ground is read and scored, as in every other country (Chris, 12 October 2026, lifting the limit of 10 October).

**To amend any reading** (a signer for fr in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc fr --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc fr --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/fr_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 12 proposed, 81 procedural (evidence only), 560 need reading, 1011 confirmed (911 automatically). 14 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Proposed readings

### [ ] `an-17-7796` l'article 14 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- **When / result:** 2026-06-27; Assemblée nationale; adopté; Pour 76, Contre 0, Abstain 12
- **On:** Fin de vie
- **Lobbies:** Pour: EPR 19, RN 18, SOC 16, LFI-NFP 8, ECOS 5, DEM 3, HOR 2, GDR 2, LIOT 2, UDDPLR 1. Abstain: DR 9, EPR 2, SOC 1
- Meaning: **Pour** = to adopt article 14 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Pour -2 (Voted Pour on amendment an-17-7796 (Adopting article 14 sets the conscience clause but also obliges establishments to admit as): for adopting it, against CitizenGO's position.); Contre +2 (Voted Contre on amendment an-17-7796 (Adopting article 14 sets the conscience clause but also obliges establishments to admit as): for rejecting it, with CitizenGO's position.)
- **Reasoning:** Area 2 (assisted dying). Amendment reading on file: adopting it is AGAINST us -- Adopting article 14 sets the conscience clause but also obliges establishments to admit assisted dying and excludes pharmacists, within a bill legalising it; net against CitizenGO. A Pour here adopts it, so Pour is against us.
- **Amendment reading:** adopting it is against CitizenGO (Adopting article 14 sets the conscience clause but also obliges establishments to admit assisted dying and excludes pharmacists, within a bill legalising it; net against CitizenGO.); text read: https://www.assemblee-nationale.fr/dyn/17/scrutins/7796
- **Auto-check:** left for a person: not placeable (unanimous (Pour 76, Contre 0): it tells nobody apart)

### [ ] `an-17-5728` l'ensemble de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- **When / result:** 2026-02-25; Assemblée nationale; adopté; Pour 491, Contre 0, Abstain 69
- **On:** Soins palliatifs et d’accompagnement
- **Lobbies:** Pour: RN 122, EPR 88, SOC 69, DR 47, DEM 36, HOR 34, ECOS 34, LIOT 22, UDDPLR 17, GDR 11, NI 9, LFI-NFP 2. Abstain: LFI-NFP 67, ECOS 2
- Meaning: **Pour** = to pass DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Pour +2 (Voted Pour on DLR5L17N51672 (Palliative care law (Loi 2026-404): funds palliative units, non-profit maisons d'accompagn): for passing it, with CitizenGO's position.); Contre -2 (Voted Contre on DLR5L17N51672 (Palliative care law (Loi 2026-404): funds palliative units, non-profit maisons d'accompagn): against passing it, against CitizenGO's position.)
- **Reasoning:** Area 2 (assisted dying). Bill direction on file for DLR5L17N51672 (CONFIRMED): passing it is WITH us -- Palliative care law (Loi 2026-404): funds palliative units, non-profit maisons d'accompagnement and a palliative specialism; read in full, it never mentions assisted dying or lethal substances. This vote is a vote on the whole text or the motion itself, so Pour is with us.
- **Auto-check:** left for a person: not placeable (unanimous (Pour 491, Contre 0): it tells nobody apart)

### [ ] `an-17-5497` l'article 14 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- **When / result:** 2026-02-18; Assemblée nationale; adopté; Pour 150, Contre 0, Abstain 1
- **On:** Soins palliatifs et d’accompagnement
- **Lobbies:** Pour: RN 39, EPR 22, LFI-NFP 19, SOC 15, DR 12, ECOS 12, HOR 11, UDDPLR 7, DEM 4, LIOT 3, NI 3, GDR 3. Abstain: DR 1
- Meaning: **Pour** = to adopt article 14 of DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Pour +2 (Voted Pour on amendment an-17-5497 (Adopts article 14 creating a personalised palliative-care support plan, strengthening pall): for adopting it, with CitizenGO's position.); Contre -2 (Voted Contre on amendment an-17-5497 (Adopts article 14 creating a personalised palliative-care support plan, strengthening pall): for rejecting it, against CitizenGO's position.)
- **Reasoning:** Area 2 (assisted dying). Amendment reading on file: adopting it is WITH us -- Adopts article 14 creating a personalised palliative-care support plan, strengthening palliative care as an alternative to assisted dying; judged from the amendments' context, article text not read. A Pour here adopts it, so Pour is with us.
- **Amendment reading:** adopting it is with CitizenGO (Adopts article 14 creating a personalised palliative-care support plan, strengthening palliative care as an alternative to assisted dying; judged from the amendments' context, article text not read.); text read: https://www.assemblee-nationale.fr/dyn/17/scrutins/5497
- **Auto-check:** left for a person: not placeable (unanimous (Pour 150, Contre 0): it tells nobody apart)

### [ ] `an-17-5487` l'article 13 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- **When / result:** 2026-02-18; Assemblée nationale; adopté; Pour 132, Contre 0
- **On:** Soins palliatifs et d’accompagnement
- **Lobbies:** Pour: RN 37, EPR 19, LFI-NFP 17, SOC 14, DR 10, ECOS 10, DEM 7, UDDPLR 6, HOR 5, NI 4, GDR 2, LIOT 1
- Meaning: **Pour** = to adopt article 13 of DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Pour +2 (Voted Pour on amendment an-17-5487 (Vote on article 13, on palliative care volunteer associations): for adopting it, with CitizenGO's position.); Contre -2 (Voted Contre on amendment an-17-5487 (Vote on article 13, on palliative care volunteer associations): for rejecting it, against CitizenGO's position.)
- **Reasoning:** Area 2 (assisted dying). Amendment reading on file: adopting it is WITH us -- Vote on article 13, on palliative care volunteer associations; adopting it supports palliative provision. A Pour here adopts it, so Pour is with us.
- **Amendment reading:** adopting it is with CitizenGO (Vote on article 13, on palliative care volunteer associations; adopting it supports palliative provision.); text read: https://www.assemblee-nationale.fr/dyn/17/scrutins/5487
- **Auto-check:** left for a person: not placeable (unanimous (Pour 132, Contre 0): it tells nobody apart)

### [ ] `an-17-5475` l'article 8 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- **When / result:** 2026-02-17; Assemblée nationale; adopté; Pour 187, Contre 0
- **On:** Soins palliatifs et d’accompagnement
- **Lobbies:** Pour: RN 41, SOC 29, LFI-NFP 26, EPR 23, DR 17, ECOS 15, HOR 12, DEM 6, NI 5, UDDPLR 5, LIOT 4, GDR 4
- Meaning: **Pour** = to adopt article 8 of DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Pour +2 (Voted Pour on amendment an-17-5475 (Vote on article 8, requiring palliative care training for health professionals): for adopting it, with CitizenGO's position.); Contre -2 (Voted Contre on amendment an-17-5475 (Vote on article 8, requiring palliative care training for health professionals): for rejecting it, against CitizenGO's position.)
- **Reasoning:** Area 2 (assisted dying). Amendment reading on file: adopting it is WITH us -- Vote on article 8, requiring palliative care training for health professionals; adopting it is with CitizenGO. A Pour here adopts it, so Pour is with us.
- **Amendment reading:** adopting it is with CitizenGO (Vote on article 8, requiring palliative care training for health professionals; adopting it is with CitizenGO.); text read: https://www.assemblee-nationale.fr/dyn/17/scrutins/5475
- **Auto-check:** left for a person: not placeable (unanimous (Pour 187, Contre 0): it tells nobody apart)

### [ ] `an-17-5446` l'article premier de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- **When / result:** 2026-02-17; Assemblée nationale; adopté; Pour 188, Contre 0, Abstain 11
- **On:** Soins palliatifs et d’accompagnement
- **Lobbies:** Pour: RN 54, SOC 28, EPR 26, LFI-NFP 25, HOR 14, ECOS 12, DEM 10, LIOT 6, NI 4, UDDPLR 4, GDR 3, DR 2. Abstain: DR 10, DEM 1
- Meaning: **Pour** = adopted the first article of the bill guaranteeing equal access to palliative and supportive care, at second reading; **Contre** = rejected the first article of the palliative care bill at second reading. _(read by the free session judge)_
- **Proposed direction:** Pour +2 (Voted Pour on amendment an-17-5446 (Vote on article 1 of the palliative care bill, which defines and secures palliative care a): for adopting it, with CitizenGO's position.); Contre -2 (Voted Contre on amendment an-17-5446 (Vote on article 1 of the palliative care bill, which defines and secures palliative care a): for rejecting it, against CitizenGO's position.)
- **Reasoning:** Area 2 (assisted dying). Amendment reading on file: adopting it is WITH us -- Vote on article 1 of the palliative care bill, which defines and secures palliative care as a right and priority; adopting it is with CitizenGO. A Pour here adopts it, so Pour is with us.
- **Amendment reading:** adopting it is with CitizenGO (Vote on article 1 of the palliative care bill, which defines and secures palliative care as a right and priority; adopting it is with CitizenGO.); text read: https://www.assemblee-nationale.fr/dyn/17/scrutins/5446
- **Auto-check:** left for a person: not placeable (unanimous (Pour 188, Contre 0): it tells nobody apart)

### [ ] `an-17-4839` l'ensemble de la proposition de loi visant à reconnaître le préjudice subi par les personnes condamnées sur le fondement de la législation pénalisant l'avorteme

- **When / result:** 2025-12-18; Assemblée nationale; adopté; Pour 93, Contre 0
- **Lobbies:** Pour: LFI-NFP 21, SOC 16, EPR 15, ECOS 11, DR 7, DEM 7, HOR 6, RN 5, UDDPLR 2, LIOT 2, NI 1
- Meaning: **Pour** = to pass, as a whole, the bill recognising the harm done to women convicted under the old abortion ban, and to all women, before the 1975 abortion law; **Contre** = to reject that bill as a whole. _(read by the free session judge)_
- **Proposed direction:** Pour -2 (Voted Pour on an-17-4839 (Officially recognises as a wrong the convictions and harm under France's pre-1975 abortion): for passing it, against CitizenGO's position.); Contre +2 (Voted Contre on an-17-4839 (Officially recognises as a wrong the convictions and harm under France's pre-1975 abortion): against passing it, with CitizenGO's position.)
- **Reasoning:** Area 1 (abortion). Bill direction on file for an-17-4839 (CONFIRMED): passing it is AGAINST us -- Officially recognises as a wrong the convictions and harm under France's pre-1975 abortion ban, framing legal protection of the unborn as injustice; passing it is against CitizenGO. This vote is a vote on the whole text or the motion itself, so Pour is against us.
- **Auto-check:** left for a person: not placeable (unanimous (Pour 93, Contre 0): it tells nobody apart)

### [ ] `an-17-4837` l'article premier de la proposition de loi visant à reconnaître le préjudice subi par les personnes condamnées sur le fondement de la législation pénalisant l'a

- **When / result:** 2025-12-18; Assemblée nationale; adopté; Pour 71, Contre 0
- **Lobbies:** Pour: LFI-NFP 17, SOC 13, EPR 11, ECOS 8, DEM 7, DR 4, HOR 4, RN 2, UDDPLR 2, LIOT 2, NI 1
- Meaning: **Pour** = adopting article 1 of the bill recognising the harm suffered by people convicted under the abortion laws, and by all women, before the 1975 law legalising abortion; **Contre** = rejecting article 1 of the bill recognising the harm suffered by people convicted under the pre-1975 abortion laws, and by all women. _(read by the free session judge)_
- **Proposed direction:** Pour -2 (Voted Pour on amendment an-17-4837 (Article 1 has the Nation recognise that abortion bans harmed women and those convicted): for adopting it, against CitizenGO's position.); Contre +2 (Voted Contre on amendment an-17-4837 (Article 1 has the Nation recognise that abortion bans harmed women and those convicted): for rejecting it, with CitizenGO's position.)
- **Reasoning:** Area 1 (abortion). Amendment reading on file: adopting it is AGAINST us -- Article 1 has the Nation recognise that abortion bans harmed women and those convicted; adopting it advances an abortion-rights framing, so it is against CitizenGO. A Pour here adopts it, so Pour is against us.
- **Amendment reading:** adopting it is against CitizenGO (Article 1 has the Nation recognise that abortion bans harmed women and those convicted; adopting it advances an abortion-rights framing, so it is against CitizenGO.); text read: https://www.assemblee-nationale.fr/dyn/17/textes/l17t0205_texte-adopte-provisoire
- **Auto-check:** left for a person: not placeable (unanimous (Pour 71, Contre 0): it tells nobody apart)

### [ ] `an-17-2106` l’ensemble de la proposition de loi visant à garantir l'égal accès de tous à l’accompagnement et aux soins palliatifs (première lecture).

- **When / result:** 2025-05-27; Assemblée nationale; adopté; Pour 560, Contre 0, Abstain 3
- **On:** Soins palliatifs et d’accompagnement
- **Lobbies:** Pour: RN 121, EPR 90, LFI-NFP 67, SOC 65, DR 49, ECOS 36, DEM 35, HOR 33, LIOT 23, PO847173 16, GDR 15, NI 10. Abstain: RN 2, DEM 1
- Meaning: **Pour** = to pass DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Pour +2 (Voted Pour on DLR5L17N51672 (Palliative care law (Loi 2026-404): funds palliative units, non-profit maisons d'accompagn): for passing it, with CitizenGO's position.); Contre -2 (Voted Contre on DLR5L17N51672 (Palliative care law (Loi 2026-404): funds palliative units, non-profit maisons d'accompagn): against passing it, against CitizenGO's position.)
- **Reasoning:** Area 2 (assisted dying). Bill direction on file for DLR5L17N51672 (CONFIRMED): passing it is WITH us -- Palliative care law (Loi 2026-404): funds palliative units, non-profit maisons d'accompagnement and a palliative specialism; read in full, it never mentions assisted dying or lethal substances. This vote is a vote on the whole text or the motion itself, so Pour is with us.
- **Auto-check:** left for a person: not placeable (unanimous (Pour 560, Contre 0): it tells nobody apart)

### [ ] `an-17-1954` le sous-amendement n° 2706 de M. Juvin et le sous-amendement identique suivant à l'amendement n° 1722 (rect.) de M. Valletoux à l'article 6 de la proposition de

- **When / result:** 2025-05-22; Assemblée nationale; adopté; Pour 172, Contre 0, Abstain 3
- **On:** Fin de vie
- **Lobbies:** Pour: RN 56, LFI-NFP 29, SOC 24, EPR 17, DEM 15, ECOS 9, HOR 6, DR 5, LIOT 4, UDR 3, GDR 2, NI 2. Abstain: HOR 2, RN 1
- Meaning: **Pour** = to adopt amendment 2706 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Pour +2 (Voted Pour on amendment an-17-1954 (Sub-amendment deleting alinea 29 to restore the opinion of the personne de confiance in th): for adopting it, with CitizenGO's position.); Contre -2 (Voted Contre on amendment an-17-1954 (Sub-amendment deleting alinea 29 to restore the opinion of the personne de confiance in th): for rejecting it, against CitizenGO's position.)
- **Reasoning:** Area 2 (assisted dying). Amendment reading on file: adopting it is WITH us -- Sub-amendment deleting alinea 29 to restore the opinion of the personne de confiance in the procedure; marginally strengthens consultation safeguards, so adopting it is with CitizenGO. A Pour here adopts it, so Pour is with us.
- **Amendment reading:** adopting it is with CitizenGO (Sub-amendment deleting alinea 29 to restore the opinion of the personne de confiance in the procedure; marginally strengthens consultation safeguards, so adopting it is with CitizenGO.); text read: https://www.assemblee-nationale.fr/dyn/17/amendements/1364/AN/2706
- **Auto-check:** left for a person: not placeable (unanimous (Pour 172, Contre 0): it tells nobody apart)

### [ ] `an-17-1725` l'ensemble de la proposition de loi visant à lutter contre la pédocriminalité (première lecture).

- **When / result:** 2025-05-15; Assemblée nationale; adopté; Pour 56, Contre 0
- **On:** Lutter contre la pédocriminalité
- **Lobbies:** Pour: LIOT 13, RN 10, DEM 7, SOC 6, LFI-NFP 5, HOR 4, GDR 3, ECOS 3, EPR 2, PO847173 2, DR 1
- Meaning: **Pour** = voted to pass, as a whole and at first reading, the bill to combat the sexual abuse of children; **Contre** = voted against passing that bill to combat the sexual abuse of children. _(read by the free session judge)_
- **Proposed direction:** Pour +2 (Voted Pour on DLR5L17N50627 (Strengthens criminal law against child sexual abuse and exploitation): for passing it, with CitizenGO's position.); Contre -2 (Voted Contre on DLR5L17N50627 (Strengthens criminal law against child sexual abuse and exploitation): against passing it, against CitizenGO's position.)
- **Reasoning:** Area 12 (prostitution and trafficking). Bill direction on file for DLR5L17N50627 (CONFIRMED): passing it is WITH us -- Strengthens criminal law against child sexual abuse and exploitation; passing it protects children and fits CitizenGO's anti-exploitation stance. This vote is a vote on the whole text or the motion itself, so Pour is with us.
- **Auto-check:** left for a person: not placeable (unanimous (Pour 56, Contre 0): it tells nobody apart)

### [ ] `senat-2024-237` sur l'ensemble de la proposition de loi visant à reconnaître le préjudice subi par les personnes condamnées sur le fondement de la législation pénalisant l'avor

- **When / result:** 2025-03-20; Sénat; Pour 340, Contre 0, Abstain 1
- **On:** Proposition de loi visant à reconnaître le préjudice subi par les personnes condamnées sur le fondement de la législation pénalisant l’avortement, et par toutes les femmes, avant la loi n° 75-17 du 17
- **Lobbies:** Pour: Les Républicains 130, SER 65, UCI 58, RDPI 19, Les Indépendants 18, CRCE-K 17, RDSE 17, GEST 16. Abstain: UCI 1
- Meaning: **Pour** = voted to pass the bill recognising the harm done to people convicted under abortion bans, and to all women, before the 1975 law legalising abortion; **Contre** = voted against passing that bill recognising the harm caused by the pre-1975 abortion bans. _(read by the free session judge)_
- **Proposed direction:** Pour -2 (Voted Pour on DLR5L17N51351 (Senate version of the bill recognising as a wrong the harm suffered by women convicted und): for passing it, against CitizenGO's position.); Contre +2 (Voted Contre on DLR5L17N51351 (Senate version of the bill recognising as a wrong the harm suffered by women convicted und): against passing it, with CitizenGO's position.)
- **Reasoning:** Area 1 (abortion). Bill direction on file for DLR5L17N51351 (CONFIRMED): passing it is AGAINST us -- Senate version of the bill recognising as a wrong the harm suffered by women convicted under France's pre-1975 abortion ban; passing it treats protection of the unborn as injustice. This vote is a vote on the whole text or the motion itself, so Pour is against us.
- **Auto-check:** left for a person: not placeable (unanimous (Pour 340, Contre 0): it tells nobody apart)

## Procedural (evidence only once confirmed)

### [ ] `an-17-7784` l'amendement n° 75 de M. Hetzel à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- 2026-06-27; Not scored (amendment reading, 2026-10-12): Changes 'administrative' court to 'competent' court in the appeal provision; a question of jurisdiction with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 75 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-7783` l'amendement n° 1204 de M. Bentz à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- 2026-06-27; Not scored (amendment reading, 2026-10-12): Purely drafting change replacing 'formé' with 'formulé'; no CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 1204 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-7732` l'amendement n° 465 de Mme Gruet à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- 2026-06-27; Not scored (amendment reading, 2026-10-12): Coordination amendment moving the preparation and delivery provisions into the standalone law; no change of substance.
- Meaning: **Pour** = to adopt amendment 465 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-7726` l'amendement n° 464 de Mme Gruet à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- 2026-06-26; Not scored (amendment reading, 2026-10-12): Specifies that relatives are informed about how the lethal substance is administered; a minor procedural detail with no clear effect on the law's scope.
- Meaning: **Pour** = to adopt amendment 464 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-7718` l'amendement n° 456 de Mme Gruet à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- 2026-06-26; Not scored (amendment reading, 2026-10-12): Coordination amendment moving the date-setting provision into the standalone law; no change of substance.
- Meaning: **Pour** = to adopt amendment 456 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-7690` l'amendement n° 733 de Mme Colin-Oesterlé et les amendements identiques suivants à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nou

- 2026-06-26; Not scored (amendment reading, 2026-10-12): Removes 'le cas échéant' so the written notification of the decision is always mandatory; a procedural and legal-certainty clarification.
- Meaning: **Pour** = to adopt amendment 733 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-7677` l'amendement n° 207 de M. Hetzel et l'amendement identique suivant à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture)

- 2026-06-26; Not scored (amendment reading, 2026-10-12): Drafting change to the wording 'proche aidant' to 'proche ou aidant', clarifying who may be consulted with no real effect on safeguards.
- Meaning: **Pour** = to adopt amendment 207 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-7647` l'amendement n° 431 de Mme Gruet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- 2026-06-26; Not scored (amendment reading, 2026-10-12): Coordination amendment moving the collegial procedure into the standalone law rather than the public health code; no change to eligibility or safeguards.
- Meaning: **Pour** = to adopt amendment 431 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-7514` l'amendement n° 396 de Mme Gruet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- 2026-06-24; Not scored (amendment reading, 2026-10-12): Coordination amendment moving eligibility conditions out of the public health code into the standalone law; no change to the conditions themselves.
- Meaning: **Pour** = to adopt amendment 396 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-7472` l'amendement n° 381 de Mme Gruet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- 2026-06-23; Not scored (amendment reading, 2026-10-12): Specifies the doctor or nurse must be in active practice rather than retired; a clarification with no real stake.
- Meaning: **Pour** = to adopt amendment 381 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5629` l'amendement n° 414 de Mme Gruet à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- 2026-02-20; Not scored (amendment reading, 2026-10-12): Adds that relatives are told about the course of the lethal administration; a procedural detail with no clear stake.
- Meaning: **Pour** = to adopt amendment 414 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5509` l'amendement n° 151 de M. Clouet et l'amendement identique suivant de rétablissement de l'article 20 sexies (supprimé) de la proposition de loi visant à garanti

- 2026-02-18; Not scored (amendment reading, 2026-10-12): Restores a report on funding of maisons d'accompagnement; a financing report with no CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 151 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5508` l'amendement n° 162 (rect.) de M. Clouet à l'article 20 bis A de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins pa

- 2026-02-18; Not scored (amendment reading, 2026-10-12): Substitutes a common charter for bereavement-support associations using volunteers; ethics framework with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 162 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5507` l'article 19 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- 2026-02-18; Not scored (amendment reading, 2026-10-12): Adopts article 19 on sedation recording and related provisions; technical with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt article 19 of DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5506` l'amendement n° 7 de Mme Dombre Coste et les amendements identiques suivants à l'article 19 de la proposition de loi visant à garantir l'égal accès de tous à l'

- 2026-02-18; Not scored (amendment reading, 2026-10-12): Restores counting and traceability of continuous deep sedation until death; a data-recording measure with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 7 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5505` l'article 18 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- 2026-02-18; Not scored (amendment reading, 2026-10-12): Adopts article 18 creating a national awareness campaign on palliative care and end of life; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt article 18 of DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5503` l'amendement n° 78 de Mme Erodi à l'article 18 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxi

- 2026-02-18; Not scored (amendment reading, 2026-10-12): Adds child-specific information to the national bereavement and prevention awareness campaign; no CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 78 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5500` l'article 15 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- 2026-02-18; Not scored (amendment reading, 2026-10-12): Adopts article 15 on advance directives held in the shared medical record; administrative, no clear CitizenGO stake.
- Meaning: **Pour** = to adopt article 15 of DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5499` l'amendement n° 66 de Mme Lingemann à l'article 15 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (d

- 2026-02-18; Not scored (amendment reading, 2026-10-12): Requires patients to be told to file advance directives in the shared medical record; a technical information point.
- Meaning: **Pour** = to adopt amendment 66 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5498` l'amendement n° 143 de M. Monnet et l'amendement identique suivant de rétablissement de l'article 14 bis (supprimé) de la proposition de loi visant à garantir l

- 2026-02-18; Not scored (amendment reading, 2026-10-12): Restores an article on consent and trusted-person rules for adults with disabilities or under protection; no assisted dying or pro-life stake evident.
- Meaning: **Pour** = to adopt amendment 143 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5492` l'amendement n° 211 de Mme Abadie-Amiel à l'article 14 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatif

- 2026-02-18; Not scored (amendment reading, 2026-10-12): Lets trained volunteers be involved in the personalised support plan; a palliative-care support detail with no assisted dying stake.
- Meaning: **Pour** = to adopt amendment 211 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5490` l'amendement n° 83 de Mme Erodi à l'article 14 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxi

- 2026-02-18; Not scored (amendment reading, 2026-10-12): Renames the personalised care plan to include 'and care'; terminology only.
- Meaning: **Pour** = to adopt amendment 83 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5489` l'amendement n° 46 de Mme Loir à l'article 14 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxiè

- 2026-02-18; Not scored (amendment reading, 2026-10-12): Specifies when a personalised care plan may be proposed; clinical detail with no CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 46 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5486` l'amendement n° 158 de Mme Leboucher à l'article 13 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (

- 2026-02-18; Not scored (amendment reading, 2026-10-12): Requires the volunteer association agreement model to be set by decree; technical.
- Meaning: **Pour** = to adopt amendment 158 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5480` l'amendement n° 59 de Mme Dogor-Such à l'article 11 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (

- 2026-02-18; Not scored (amendment reading, 2026-10-12): Removes the reference to bereavement from care home projects; narrow drafting point with no CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 59 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5478` le sous-amendement n° 229 de Mme Dombre Coste à l'amendement n° 219 du Gouvernement à l'article 10 (supprimé) de la proposition de loi visant à garantir l'égal 

- 2026-02-17; Not scored (amendment reading, 2026-10-12): Requires the contract to set tariffs in palliative care houses, barring fee excesses; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 229 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5476` le sous-amendement n° 224 de Mme Dombre Coste et les sous-amendements identiques suivants à l'amendement n° 219 du Gouvernement à l'article 10 (supprimé) de la 

- 2026-02-17; Not scored (amendment reading, 2026-10-12): Requires palliative care houses to be non-profit; a funding and ownership point with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 224 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5474` l'amendement n° 92 de M. Clouet à l'article 8 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxiè

- 2026-02-17; Not scored (amendment reading, 2026-10-12): Adds bereavement support to health training content; no CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 92 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5473` l'amendement n° 91 de Mme Erodi et l'amendement identique suivant à l'article 8 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagneme

- 2026-02-17; Not scored (amendment reading, 2026-10-12): Broadens health training content to pain, end of life, disability and minors; no clear CitizenGO stake and vague on assisted dying.
- Meaning: **Pour** = to adopt amendment 91 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5469` l'amendement n° 86 de M. Pilato à l'article 7 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxiè

- 2026-02-17; Not scored (amendment reading, 2026-10-12): Adds prescribed sports activities to the funded scope; marginal with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 86 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5464` l'amendement n° 57 de Mme Dogor-Such à l'article 7 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (d

- 2026-02-17; Not scored (amendment reading, 2026-10-12): Adds the words 'in palliative care' to keep the budget article within its scope; technical.
- Meaning: **Pour** = to adopt amendment 57 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5443` l'amendement n° 43 de Mme Loir à l'article premier de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (d

- 2026-02-17; Not scored (amendment reading, 2026-10-12): Requires training and legal security for volunteer palliative referents; technical with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 43 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5442` l'amendement n° 11 de Mme Corneloup et les amendements identiques suivants à l'article premier de la proposition de loi visant à garantir l'égal accès de tous à

- 2026-02-17; Not scored (amendment reading, 2026-10-12): Makes help from the care team with advance directives optional at the patient's wish; an autonomy tweak with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 11 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5439` l'amendement n° 76 de M. Clouet à l'article premier de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (

- 2026-02-17; Not scored (amendment reading, 2026-10-12): Restores wording integrating palliative care into supportive care; a technical definitional point with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 76 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5438` l'amendement n° 150 de M. Clouet à l'article premier de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs 

- 2026-02-17; Not scored (amendment reading, 2026-10-12): Moves support for relatives into a separate paragraph and adds psychological and social help; no clear stake for CitizenGO.
- Meaning: **Pour** = to adopt amendment 150 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5191` l'amendement n° 83 de Mme Belluco après l'article 7 de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des rés

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Asks for a report on platforms' compliance with EU rules on minors; no CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 83 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5190` l'amendement n° 101 de M. Delaporte à l'article 6 de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des résea

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Exempts adult lycée pupils from the school phone ban; no CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 101 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5189` l'amendement n° 9 de M. Saint-Martin et les amendements identiques suivants de suppression de l'article 6 de la proposition de loi visant à protéger les mineurs

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Deletes article 6 extending phone ban to lycées; school discipline matter with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 9 (to delete the provision) to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5188` l'amendement n° 112 de Mme Genetet de suppression de l'article 4 bis de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'ut

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Deletes article 4 bis on prevention obligations for parents, platforms and device providers on legal grounds; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 112 (to delete the provision) to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5187` l'amendement n° 16 de M. Arenas de rétablissement de l'article 4 (supprimé) de la proposition de loi visant à protéger les mineurs des risques auxquels les expo

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Restores article 4 adding digital harassment and mental-health awareness to school digital education; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 16 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5186` l'amendement n° 79 de Mme Belluco de rétablissement de l'article 4 (supprimé) de la proposition de loi visant à protéger les mineurs des risques auxquels les ex

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Restores article 4 adding digital harassment and mental-health awareness to school digital education; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 79 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5185` l'amendement n° 64 de M. Gustave après l'article 3 bis de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des 

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Requires training of health and childcare professionals on screen exposure risks; no CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 64 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5184` l'amendement n° 66 de M. Gustave après l'article 3 de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des rése

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Creates a three-yearly review of policies against children's screen exposure; no CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 66 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5183` l'amendement n° 65 de M. Gustave après l'article 3 de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des rése

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Adds a 'dangerous for under-15s' mention to influencer promotion of social networks; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 65 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5182` l'amendement n° 93 de Mme Belluco après l'article 3 de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des rés

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Extends the ban on advertising phones to children under 14 to other screens; no CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 93 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5181` l'amendement n° 98 de Mme Belluco après l'article 3 de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des rés

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Bans making devices primarily for young children with screens from 2026; unrelated to CitizenGO areas.
- Meaning: **Pour** = to adopt amendment 98 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5180` l'amendement n° 115 de M. Portier après l'article 3 de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des rés

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Bans advertising of social networks aimed at minors; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 115 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5179` l'amendement n° 94 de Mme Belluco après l'article 3 de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des rés

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Adds screen-exposure prevention to maternal and child health services' parenting support; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 94 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5178` l'amendement n° 14 de M. Arenas et les amendements identiques suivants de rétablissement de l'article 3 (supprimé) de la proposition de loi visant à protéger le

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Restores health warnings on advertising for social networks; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 14 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5177` l'amendement n° 80 de Mme Belluco de rétablissement de l'article 2 (supprimé) de la proposition de loi visant à protéger les mineurs des risques auxquels les ex

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Restores penal and fine provisions for health-warning duties in advertising; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 80 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5176` l'amendement n° 86 de M. Terlier après l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation de

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Requires a conduct charter and parental co-signature for 15 to 18 year olds joining social networks; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 86 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5175` l'amendement n° 67 de M. Gustave après l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation de

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Bans advertising to under-15s on social networks; a consumer-protection measure with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 67 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5174` l'amendement n° 69 de M. Gustave après l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation de

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Requires information on cyberharassment help services when content involves a minor; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 69 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5173` l'amendement n° 75 de M. Iordanoff après l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation 

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Treats platforms as publishers for recommendations to minors' accounts; liability design with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 75 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5172` l'amendement n° 74 de M. Iordanoff après l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation 

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Asks platforms to prevent recommending illegal or harmful content to minors; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 74 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5171` l'amendement n° 68 de M. Gustave après l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation de

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Requires social networks to give mental-health support information on reported content involving minors; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 68 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5170` l'amendement n° 61 de M. Gustave après l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation de

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Requires a default screen-time limit setting on social networks; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 61 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5169` l'amendement n° 70 de M. Gustave après l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation de

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Requires a built-in screen-time control on devices; consumer-safety detail with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 70 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5168` l'amendement n° 57 de M. Bothorel après l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation d

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Requires parental-control information in telecom contracts; child online safety detail with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 57 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5163` l'amendement n° 109 de Mme Hadizadeh à l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation de

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Bars excessive commercial pressure on minors on social networks; no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 109 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-5162` l'amendement n° 108 de Mme Hadizadeh à l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation de

- 2026-01-26; Not scored (amendment reading, 2026-10-12): Requires simple parental supervision tools on social networks; a child-safety design detail with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 108 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-2088` l'amendement n° 585 de Mme Leboucher à l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-24; Not scored (amendment reading, 2026-10-12): Redrafts the article's structure, making false deterrent information a separate limb of the offence; mainly drafting.
- Meaning: **Pour** = to adopt amendment 585 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-2081` l'amendement n° 305 de Mme Hamelet à l'article 16 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-23; Not scored (amendment reading, 2026-10-12): Applies dangerous goods transport rules to the lethal substance; a technical safety provision.
- Meaning: **Pour** = to adopt amendment 305 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-2079` l'amendement n° 2352 de M. Odoul à l'article 16 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-23; Not scored (amendment reading, 2026-10-12): Defines the lethal preparation as causing death quickly and painlessly; a technical definition with no clear direction.
- Meaning: **Pour** = to adopt amendment 2352 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-2078` l'amendement n° 235 de Mme Lorho à l'article 16 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-23; Not scored (amendment reading, 2026-10-12): Specifies rules on destruction of unused lethal substances; a technical safety detail.
- Meaning: **Pour** = to adopt amendment 235 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-2075` l'amendement n° 2407 de M. Bernhardt à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-23; Not scored (amendment reading, 2026-10-12): Adds two deputies and two senators to the oversight commission; an institutional composition change with no clear stake for CitizenGO.
- Meaning: **Pour** = to adopt amendment 2407 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-2053` l'amendement n° 2375 de Mme Leboucher à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-23; Not scored (amendment reading, 2026-10-12): Allows the applicant to use mediation as an optional alternative to litigation, a procedural point with no clear stake.
- Meaning: **Pour** = to adopt amendment 2375 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-2052` l'amendement n° 1063 de M. Ménagé à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-23; Not scored (amendment reading, 2026-10-12): Removes the reference to the administrative court for challenges, a question of which court has jurisdiction with no clear stake.
- Meaning: **Pour** = to adopt amendment 1063 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-2046` l'amendement n° 2140 de M. Verny l'article 11 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-23; Not scored (amendment reading, 2026-10-12): Requires the information system to be hosted on servers in France, a data sovereignty point with no CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 2140 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-2045` l'amendement n° 1468 de Mme Firmin le Bodo à l'article 11 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-23; Not scored (amendment reading, 2026-10-12): Sets the purposes for which data in the assisted dying information system may be consulted, with CNIL oversight, a data governance point with no clear stake.
- Meaning: **Pour** = to adopt amendment 1468 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-2044` l'amendement n° 376 de Mme Runel à l'article 11 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-23; Not scored (amendment reading, 2026-10-12): Requires acts recorded in the information system to be notified to the person and any protection guardian, a transparency measure with no clear stake.
- Meaning: **Pour** = to adopt amendment 376 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-2042` l'amendement n° 2214 de M. Verny à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-23; Not scored (amendment reading, 2026-10-12): Requires the decision to end the procedure to be notified also to the family, a notification point with no clear stake.
- Meaning: **Pour** = to adopt amendment 2214 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-2028` l'amendement n° 2255 de M. Verny à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-23; Not scored (amendment reading, 2026-10-12): Requires the doctor to inform the person's family or relatives when the procedure is ended, a notification point with no clear stake.
- Meaning: **Pour** = to adopt amendment 2255 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-2022` l'amendement n° 1788 de M. Delautrette à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-23; Not scored (amendment reading, 2026-10-12): Specifies the professional must remain close enough and in direct view after the substance is given, a technical supervision detail with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 1788 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-2021` l'amendement n° 2143 de M. Clouet à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-23; Not scored (amendment reading, 2026-10-12): Changes 'not' to 'no longer' on whether the health professional must stay beside the person after administration, a supervision detail with unclear stakes.
- Meaning: **Pour** = to adopt amendment 2143 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-1977` l'amendement n° 2131 de Mme Galliard-Minier à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-22; Not scored (amendment reading, 2026-10-12): Redrafting that moves the fifteen-day limit so it also covers notification of the decision; a technical amendment with no clear CitizenGO stake.
- Meaning: **Pour** = to adopt amendment 2131 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-1946` l'amendement n° 259 de Mme Gruet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-22; Not scored (amendment reading, 2026-10-12): Purely drafting change replacing 'regardée' with 'reconnue'; no effect on access or safeguards.
- Meaning: **Pour** = to adopt amendment 259 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-1935` l'amendement n° 2399 de M. Bernhardt à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-21; Not scored (amendment reading, 2026-10-12): Lets the patient ask that the decision also be notified to the trusted person and family; a neutral, patient-controlled information step.
- Meaning: **Pour** = to adopt amendment 2399 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-1930` l'amendement n° 602 de Mme Thiébault-Martinez à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-21; Not scored (amendment reading, 2026-10-12): Extends the offer of psychological referral to the person's relatives; supportive but no direct effect on access to aide à mourir.
- Meaning: **Pour** = to adopt amendment 602 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-1920` l'amendement n° 1814 de Mme Colin-Oesterlé à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-21; Not scored (amendment reading, 2026-10-12): Has the doctor read the patient's personalised support plan, if one exists, for coherence with the palliative care bill; no clear pro or anti effect.
- Meaning: **Pour** = to adopt amendment 1814 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `an-17-1900` l'amendement n° 630 de Mme Thiébault-Martinez à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- 2025-05-20; Not scored (amendment reading, 2026-10-12): Gives doctors accompanying aide à mourir a right to training; an appeal amendment with no clear pro or anti effect.
- Meaning: **Pour** = to adopt amendment 630 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `senat-2026-272` 2026-12-15 sur l'amendement n° 65, présenté par M. Gabriel Amard, à l'intitulé du projet de loi de cohésion républicaine  [amendment]: An amendment, an article or one point ('sur l'amendement n° 65, présenté par M. Gabriel Amard, à l'intitulé du projet de loi de cohésion républicaine par la lut'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 65 to the text “Projet de loi de cohésion républicaine par la lutte contre le racisme et l’antisémitisme”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-17-10285` 2026-12-02 l'ensemble de la proposition de loi autorisant le diagnostic préimplantatoire des aneuploïdies au bénéfice des [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L17N55079: CitizenGO's position on 'Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des femmes
  - Meaning: **Pour** = to pass the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- `an-17-10284` 2026-12-02 l'article 5 de la proposition de loi autorisant le diagnostic préimplantatoire des aneuploïdies au bénéfice de [amendment]: An amendment, an article or one point ('l'article 5 de la proposition de loi autorisant le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples,'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt article 5 of the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-17-10283` 2026-12-02 l'article premier de la proposition de loi autorisant le diagnostic préimplantatoire des aneuploïdies au bénéf [amendment]: An amendment, an article or one point ('l'article premier de la proposition de loi autorisant le diagnostic préimplantatoire des aneuploïdies au bénéfice des co'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt the amendment or part put to the vote (“l'article premier de la proposition de loi autorisant le diagnostic…”) on the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-17-10282` 2026-12-02 l'amendement n° 2 de Mme Gruet et l'amendement identique suivant à l'article premier de la proposition de loi  [amendment]: An amendment, an article or one point ('l'amendement n° 2 de Mme Gruet et l'amendement identique suivant à l'article premier de la proposition de loi autorisant'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2 to the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-17-10281` 2026-12-02 l'amendement n° 95 de M. Hetzel à l'article premier de la proposition de loi autorisant le diagnostic préimpla [amendment]: An amendment, an article or one point ('l'amendement n° 95 de M. Hetzel à l'article premier de la proposition de loi autorisant le diagnostic préimplantatoire d'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 95 to the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-17-10280` 2026-12-02 l'amendement n° 4 de Mme Gruet à l'article premier de la proposition de loi autorisant le diagnostic préimplan [amendment]: An amendment, an article or one point ('l'amendement n° 4 de Mme Gruet à l'article premier de la proposition de loi autorisant le diagnostic préimplantatoire de'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 4 to the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-17-10279` 2026-12-02 l'amendement n° 81 de Mme Lorho à l'article premier de la proposition de loi autorisant le diagnostic préimpla [amendment]: An amendment, an article or one point ('l'amendement n° 81 de Mme Lorho à l'article premier de la proposition de loi autorisant le diagnostic préimplantatoire d'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 81 to the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-17-10278` 2026-12-02 l'amendement n° 7 de M. Simion et l'amendement identique suivant à l'article premier de la proposition de loi  [amendment]: An amendment, an article or one point ('l'amendement n° 7 de M. Simion et l'amendement identique suivant à l'article premier de la proposition de loi autorisant'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 7 to the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-17-10277` 2026-12-02 l'amendement n° 32 de Mme Blin et les amendements identiques suivants à l'article premier de la proposition de [amendment]: An amendment, an article or one point ('l'amendement n° 32 de Mme Blin et les amendements identiques suivants à l'article premier de la proposition de loi autor'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 32 to the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-17-10276` 2026-12-02 l'amendement n° 78 de Mme Lorho à l'article premier de la proposition de loi autorisant le diagnostic préimpla [amendment]: An amendment, an article or one point ('l'amendement n° 78 de Mme Lorho à l'article premier de la proposition de loi autorisant le diagnostic préimplantatoire d'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 78 to the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-17-10275` 2026-12-02 l'amendement n° 129 de M. Bernhardt à l'article premier de la proposition de loi autorisant le diagnostic préi [amendment]: An amendment, an article or one point ('l'amendement n° 129 de M. Bernhardt à l'article premier de la proposition de loi autorisant le diagnostic préimplantatoi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 129 to the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-17-10274` 2026-12-02 l'amendement n° 30 de Mme Blin à l'article premier de la proposition de loi autorisant le diagnostic préimplan [amendment]: An amendment, an article or one point ('l'amendement n° 30 de Mme Blin à l'article premier de la proposition de loi autorisant le diagnostic préimplantatoire de'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 30 to the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-17-10273` 2026-12-02 l'amendement n° 125 de M. Bazin à l'article premier de la proposition de loi autorisant le diagnostic préimpla [amendment]: An amendment, an article or one point ('l'amendement n° 125 de M. Bazin à l'article premier de la proposition de loi autorisant le diagnostic préimplantatoire d'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 125 to the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-17-10272` 2026-12-02 l'amendement n° 6 de M. Potier et les amendements identiques suivants de suppression de l'article premier de l [amendment]: An amendment, an article or one point ('l'amendement n° 6 de M. Potier et les amendements identiques suivants de suppression de l'article premier de la proposit'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 6 (to delete the provision) to the text “Autoriser le diagnostic préimplantatoire des aneuploïdies au bénéfice des couples, et des…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-17-9525` 2026-11-02 l'amendement n° 2106 de M. Lucas-Lundy après l'article 23 du projet de loi de finances pour 2027 (première lec [amendment]: An amendment, an article or one point ('l'amendement n° 2106 de M. Lucas-Lundy après l'article 23 du projet de loi de finances pour 2027 (première lecture).'): which side is ours depends on its text, which the store does
  - Meaning: **Pour** = yes voted to adopt amendment 2106, which adds a new provision after article 23 of the 2027 finance bill, the state budget bill; **Contre** = no voted against adopting amendment 2106, so the 2027 finance bill stayed as it stood. _(read by the free session judge)_
- `an-17-8806` 2026-10-15 l'amendement n° 636 de M. Renault après l'article 3 du projet de loi de finances pour 2027 (première lecture). [amendment]: An amendment, an article or one point ('l'amendement n° 636 de M. Renault après l'article 3 du projet de loi de finances pour 2027 (première lecture).'): which side is ours depends on its text, which the store does not h
  - Meaning: **Pour** = yes voted to adopt amendment 636, which adds a new provision after article 3 of the 2027 finance bill, the state budget bill; **Contre** = no voted against adopting amendment 636, so the 2027 finance bill stayed as it stood on this point. _(read by the free session judge)_
- `an-17-8782` 2026-10-15 l'amendement n° 3462 de Mme Abomangoli après l'article 3 du projet de loi de finances pour 2027 (première lect [amendment]: An amendment, an article or one point ('l'amendement n° 3462 de Mme Abomangoli après l'article 3 du projet de loi de finances pour 2027 (première lecture).'): which side is ours depends on its text, which the store does 
  - Meaning: **Pour** = yes voted to adopt amendment 3462, which adds a new provision after article 3 of the 2027 finance bill, the state budget bill; **Contre** = no voted against adopting amendment 3462, so the 2027 finance bill stayed as it stood on this point. _(read by the free session judge)_
- `an-17-8698` 2026-10-13 l'amendement n° 2 de Mme Thiébault-Martinez à l'article 28 de la proposition de loi apportant une réponse inté [amendment]: An amendment, an article or one point ('l'amendement n° 2 de Mme Thiébault-Martinez à l'article 28 de la proposition de loi apportant une réponse intégrale au p'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = yes voted to adopt amendment 2 to article 28 of the bill giving a comprehensive response to sexual and sexist violence against women and children, at second reading; **Contre** = no voted against amendment 2 to article 28, so that article stayed as it stood; no member chose No. _(read by the free session judge)_
- `an-17-8667` 2026-10-09 l'amendement n° 684 de Mme Legrain à l'article 68 de la proposition de loi apportant une réponse intégrale au  [amendment]: An amendment, an article or one point ('l'amendement n° 684 de Mme Legrain à l'article 68 de la proposition de loi apportant une réponse intégrale au phénomène '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote was a vote to adopt amendment 684 to article 68 of the bill on responding to sexual and sexist violence against women and children; **Contre** = a No vote kept article 68 of the bill on responding to sexual and sexist violence against women and children as it stood, without amendment 684. _(read by the free session judge)_
- `an-17-8641` 2026-10-09 l'amendement n° 244 de M. Ménagé et les amendements identiques suivants de suppression de l'article 62 (examen [amendment]: An amendment, an article or one point ('l'amendement n° 244 de M. Ménagé et les amendements identiques suivants de suppression de l'article 62 (examen prioritai'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote was a vote to delete article 62 (priority examination) from the bill on responding to sexual and sexist violence against women and children; **Contre** = a No vote kept article 62 (priority examination) in the bill on responding to sexual and sexist violence against women and children. _(read by the free session judge)_
- `an-17-8570` 2026-10-07 l'amendement n° 1160 de Mme Melchior après l'article 28 bis de la proposition de loi apportant une réponse int [amendment]: An amendment, an article or one point ('l'amendement n° 1160 de Mme Melchior après l'article 28 bis de la proposition de loi apportant une réponse intégrale au '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote was a vote to add amendment 1160 after article 28 bis of the bill on responding to sexual and sexist violence against women and children; **Contre** = a No vote left the bill on responding to sexual and sexist violence against women and children without amendment 1160 after article 28 bis. _(read by the free session judge)_
- `an-17-8565` 2026-10-07 l'amendement n° 1274 (rect.) du Gouvernement à l'article 25 de la proposition de loi apportant une réponse int [amendment]: An amendment, an article or one point ('l'amendement n° 1274 (rect.) du Gouvernement à l'article 25 de la proposition de loi apportant une réponse intégrale au '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote was a vote to adopt government amendment 1274 to article 25 of the bill on responding to sexual and sexist violence against women and children; **Contre** = a No vote kept article 25 of the bill on responding to sexual and sexist violence against women and children as it stood, without government amendment 1274. _(read by the free session judge)_
- `an-17-8542` 2026-10-06 l'amendement n° 728 de Mme de Pélichy et les amendements identiques suivants après l'article 17 de la proposit [amendment]: An amendment, an article or one point ('l'amendement n° 728 de Mme de Pélichy et les amendements identiques suivants après l'article 17 de la proposition de loi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote added amendment 728 and identical amendments after article 17 of the bill on responding to sexual and sexist violence against women and children; **Contre** = a No vote left the bill on responding to sexual and sexist violence against women and children without amendment 728 after article 17. _(read by the free session judge)_
- `senat-2025-328` 2026-07-07 sur la motion n° 2, présentée par Mme Christine Bonfanti-Dossat au nom de la commission des affaires sociales, [other]: The kind of vote could not be read from its wording ('sur la motion n° 2, présentée par Mme Christine Bonfanti-Dossat au nom de la commission des affaires sociales, tendant à'): read the question put, then write yea/nay.
  - Meaning: **Pour** = to declare there is no need to debate the assisted dying bill at this new reading, so the Senate ends its consideration of it without examining the articles; **Contre** = to refuse that motion, so the Senate goes on to debate and vote on the assisted dying bill at its new reading. _(read by the free session judge)_
- `an-17-7934` 2026-07-02 l'amendement n° 310 de M. Molac à l'article 3 du projet de loi sur la justice criminelle et le respect des vic [amendment]: An amendment, an article or one point ('l'amendement n° 310 de M. Molac à l'article 3 du projet de loi sur la justice criminelle et le respect des victimes (pre'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting amendment 310 to article 3 of the criminal justice and victims' respect bill; **Contre** = voting No meant not adopting amendment 310, so article 3 of the criminal justice and victims' respect bill stayed as it was. _(read by the free session judge)_
- `an-17-7216` 2026-06-01 l'amendement n° 117 de M. Tesson à l'article 4 de la proposition de loi visant à protéger les enfants et à lut [amendment]: An amendment, an article or one point ('l'amendement n° 117 de M. Tesson à l'article 4 de la proposition de loi visant à protéger les enfants et à lutter contre'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes backed amendment 117, tabled by M. Tesson, to article 4 of the bill protecting children and combating violence in schools; **Contre** = voting No rejected amendment 117, tabled by M. Tesson, leaving article 4 of the bill as it stood. _(read by the free session judge)_
- `an-17-7215` 2026-06-01 l'amendement n° 184 du Gouvernement à l'article 3 de la proposition de loi visant à protéger les enfants et à  [amendment]: An amendment, an article or one point ('l'amendement n° 184 du Gouvernement à l'article 3 de la proposition de loi visant à protéger les enfants et à lutter con'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes adopted the Government's amendment 184 to article 3 of the bill protecting children and combating violence in schools; **Contre** = voting No rejected the Government's amendment 184 to article 3, leaving that article of the bill as it stood. _(read by the free session judge)_
- `senat-2025-236` 2026-05-05 sur la motion n° 6, présentée par M. Guillaume Gontard et plusieurs de ses collègues, tendant au renvoi en com [other]: The kind of vote could not be read from its wording ('sur la motion n° 6, présentée par M. Guillaume Gontard et plusieurs de ses collègues, tendant au renvoi en commission de'): read the question put, then write yea/nay.
  - Meaning: **Pour** = to send the bill against Islamist entryism back to committee for further work; **Contre** = to refuse to send the bill against Islamist entryism back to committee, so the Senate carries on with it. _(read by the free session judge)_
- `senat-2025-235` 2026-05-05 sur la motion n° 1, présentée par M. Ian Brossat et les membres du groupe Communiste Républicain Citoyen et Éc [other]: The kind of vote could not be read from its wording ('sur la motion n° 1, présentée par M. Ian Brossat et les membres du groupe Communiste Républicain Citoyen et Écologiste -'): read the question put, then write yea/nay.
  - Meaning: **Pour** = to declare there is no need to debate the bill against Islamist entryism, so the Senate ends its consideration without examining the articles; **Contre** = to refuse that motion, so the Senate goes on to debate the bill against Islamist entryism. _(read by the free session judge)_
- `senat-2025-234` 2026-05-05 sur la motion n° 3, présentée par M. Patrick Kanner et les membres du groupe Socialiste, Écologiste et Républi [other]: The kind of vote could not be read from its wording ('sur la motion n° 3, présentée par M. Patrick Kanner et les membres du groupe Socialiste, Écologiste et Républicain, tend'): read the question put, then write yea/nay.
  - Meaning: **Pour** = to declare the bill against Islamist entryism inadmissible, so the Senate drops it without debating its articles; **Contre** = to refuse that motion, so the Senate goes on to debate the bill against Islamist entryism. _(read by the free session judge)_
- `an-17-5096` 2026-01-22 l'amendement n° 4 de M. Le Gall et l'amendement identique suivant à l'article unique de la proposition de réso [amendment]: An amendment, an article or one point ('l'amendement n° 4 de M. Le Gall et l'amendement identique suivant à l'article unique de la proposition de résolution eur'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes would have adopted amendment 4 by M. Le Gall to the resolution seeking to list the Muslim Brotherhood movement on the EU terrorist list; **Contre** = voting No rejected amendment 4 by M. Le Gall, leaving the resolution on the Muslim Brotherhood as it stood. _(read by the free session judge)_
- `an-17-5094` 2026-01-22 l'amendement n° 3 de M. Le Gall à l'article unique de la proposition de résolution européenne visant à inscrir [amendment]: An amendment, an article or one point ('l'amendement n° 3 de M. Le Gall à l'article unique de la proposition de résolution européenne visant à inscrire la mouva'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes would have adopted amendment 3 by M. Le Gall to the resolution seeking to list the Muslim Brotherhood movement on the EU terrorist list; **Contre** = voting No rejected amendment 3 by M. Le Gall, leaving the resolution on the Muslim Brotherhood as it stood. _(read by the free session judge)_
- `an-17-5093` 2026-01-22 l'amendement n° 21 de Mme Voynet à l'article unique de la proposition de résolution européenne visant à inscri [amendment]: An amendment, an article or one point ('l'amendement n° 21 de Mme Voynet à l'article unique de la proposition de résolution européenne visant à inscrire la mouv'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes would have adopted amendment 21 by Mme Voynet to the resolution seeking to list the Muslim Brotherhood movement on the EU terrorist list; **Contre** = voting No rejected amendment 21 by Mme Voynet, leaving the resolution on the Muslim Brotherhood as it stood. _(read by the free session judge)_
- `an-17-5091` 2026-01-22 l'amendement n° 2 de M. Le Gall et l'amendement identique suivant à l'article unique de la proposition de réso [amendment]: An amendment, an article or one point ('l'amendement n° 2 de M. Le Gall et l'amendement identique suivant à l'article unique de la proposition de résolution eur'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes would have adopted amendment 2 by M. Le Gall to the resolution seeking to list the Muslim Brotherhood movement on the EU terrorist list; **Contre** = voting No rejected amendment 2 by M. Le Gall, leaving the resolution on the Muslim Brotherhood as it stood. _(read by the free session judge)_
- `an-17-4576` 2025-12-05 l'amendement n° 525 de Mme Erodi à l'article 17 et annexe (précédemment réservé) du projet de loi de financeme [amendment]: An amendment, an article or one point ('l'amendement n° 525 de Mme Erodi à l'article 17 et annexe (précédemment réservé) du projet de loi de financement de la s'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes adopted amendment 525 by Mme Erodi to article 17 and its annex of the 2026 social security financing bill on second reading; **Contre** = voting No opposed amendment 525 by Mme Erodi to article 17 and its annex of the 2026 social security financing bill. _(read by the free session judge)_
- `an-17-3656` 2025-11-09 l'amendement n° 1624 de M. Pilato après l'article 26 du projet de loi de financement de la sécurité sociale po [amendment]: An amendment, an article or one point ('l'amendement n° 1624 de M. Pilato après l'article 26 du projet de loi de financement de la sécurité sociale pour 2026 (p'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting amendment 1624, added after Article 26 of the 2026 social security financing bill; **Contre** = voting No meant rejecting amendment 1624, leaving the 2026 social security financing bill as drafted. _(read by the free session judge)_
- `an-17-3623` 2025-11-09 l'amendement n° 1676 de Mme Amiot après l'article 20 du projet de loi de financement de la sécurité sociale po [amendment]: An amendment, an article or one point ('l'amendement n° 1676 de Mme Amiot après l'article 20 du projet de loi de financement de la sécurité sociale pour 2026 (p'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting amendment 1676, added after Article 20 of the 2026 social security financing bill; **Contre** = voting No meant rejecting amendment 1676, leaving the 2026 social security financing bill as drafted. _(read by the free session judge)_
- `an-17-1769` 2025-05-16 l'amendement n° 655 de M. Clouet à l'article 19 de la proposition de loi relative à l'accompagnement et aux so [amendment]: An amendment, an article or one point ('l'amendement n° 655 de M. Clouet à l'article 19 de la proposition de loi relative à l'accompagnement et aux soins pallia'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting amendment 655 to article 19 of the bill on end-of-life support and palliative care; **Contre** = voting No meant refusing amendment 655 to article 19, leaving that article as it stood. _(read by the free session judge)_
- `an-17-1763` 2025-05-16 l'amendement n° 69 de Mme Dombre Coste à l'article 16 de la proposition de loi relative à l'accompagnement et  [amendment]: An amendment, an article or one point ('l'amendement n° 69 de Mme Dombre Coste à l'article 16 de la proposition de loi relative à l'accompagnement et aux soins '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting amendment 69 to article 16 of the bill on end-of-life support and palliative care; **Contre** = voting No meant refusing amendment 69 to article 16, leaving that article as it stood. _(read by the free session judge)_
- `an-17-1734` 2025-05-16 l'amendement n° 519 de Mme Pollet à l'article 10 de la proposition de loi relative à l'accompagnement et aux s [amendment]: An amendment, an article or one point ('l'amendement n° 519 de Mme Pollet à l'article 10 de la proposition de loi relative à l'accompagnement et aux soins palli'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting amendment 519 to article 10 of the bill on end-of-life support and palliative care; **Contre** = voting No meant refusing amendment 519 to article 10, leaving that article as it stood. _(read by the free session judge)_
- `an-17-1732` 2025-05-16 l'amendement n° 225 de Mme Corneloup et les amendements identiques suivants à l'article 10 de la proposition d [amendment]: An amendment, an article or one point ('l'amendement n° 225 de Mme Corneloup et les amendements identiques suivants à l'article 10 de la proposition de loi rela'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting amendment 225 and the identical amendments that follow, to article 10 of the end-of-life support and palliative care bill; **Contre** = voting No meant refusing amendment 225 and the identical amendments that follow, leaving the article unchanged. _(read by the free session judge)_
- `an-17-1728` 2025-05-16 l'amendement n° 592 de M. Gernigon à l'article 10 de la proposition de loi relative à l'accompagnement et aux  [amendment]: An amendment, an article or one point ('l'amendement n° 592 de M. Gernigon à l'article 10 de la proposition de loi relative à l'accompagnement et aux soins pall'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting amendment 592 to article 10 of the bill on end-of-life support and palliative care; **Contre** = voting No meant refusing amendment 592 to article 10, leaving that article as it stood. _(read by the free session judge)_
- `an-17-1670` 2025-05-14 l'amendement n° 316 de M. Le Fur et les amendements identiques suivants à l'article 8 de la proposition de loi [amendment]: An amendment, an article or one point ('l'amendement n° 316 de M. Le Fur et les amendements identiques suivants à l'article 8 de la proposition de loi relative '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting amendment 316 and the identical amendments that follow, to article 8 of the end-of-life support and palliative care bill; **Contre** = voting No meant refusing amendment 316 and the identical amendments that follow, leaving the article unchanged. _(read by the free session judge)_
- `an-17-1654` 2025-05-14 l'amendement n° 395 de M. Bentz à l'article 5 de la proposition de loi relative à l'accompagnement et aux soin [amendment]: An amendment, an article or one point ('l'amendement n° 395 de M. Bentz à l'article 5 de la proposition de loi relative à l'accompagnement et aux soins palliati'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting amendment 395 to article 5 of the bill on end-of-life support and palliative care; **Contre** = voting No meant refusing amendment 395 to article 5, leaving that article as it stood. _(read by the free session judge)_
- `an-17-1653` 2025-05-14 l'amendement n° 394 de M. Bentz à l'article 5 de la proposition de loi relative à l'accompagnement et aux soin [amendment]: An amendment, an article or one point ('l'amendement n° 394 de M. Bentz à l'article 5 de la proposition de loi relative à l'accompagnement et aux soins palliati'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting amendment 394 to article 5 of the bill on end-of-life support and palliative care; **Contre** = voting No meant refusing amendment 394 to article 5, leaving that article as it stood. _(read by the free session judge)_
- `an-17-1641` 2025-05-13 l'amendement n° 139 de M. Hetzel à l'article 4 de la proposition de loi relative à l'accompagnement et aux soi [amendment]: An amendment, an article or one point ('l'amendement n° 139 de M. Hetzel à l'article 4 de la proposition de loi relative à l'accompagnement et aux soins palliat'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting amendment 139 to article 4 of the bill on end-of-life support and palliative care; **Contre** = voting No meant refusing amendment 139 to article 4, leaving that article as it stood. _(read by the free session judge)_
- `an-17-1620` 2025-05-12 l'amendement n° 134 de M. Hetzel et l'amendement identique suivant à l'article premier de la proposition de lo [amendment]: An amendment, an article or one point ('l'amendement n° 134 de M. Hetzel et l'amendement identique suivant à l'article premier de la proposition de loi relative'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting amendment 134 and the identical amendment that follows, to article 1 of the end-of-life support and palliative care bill; **Contre** = voting No meant refusing amendment 134 and the identical amendment that follows, leaving that article as it stood. _(read by the free session judge)_
- `an-17-1614` 2025-05-12 l'amendement n° 434 de Mme Besse à l'article premier de la proposition de loi relative à l'accompagnement et a [amendment]: An amendment, an article or one point ('l'amendement n° 434 de Mme Besse à l'article premier de la proposition de loi relative à l'accompagnement et aux soins p'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting amendment 434 to article 1 of the bill on end-of-life support and palliative care; **Contre** = voting No meant refusing amendment 434 to article 1, leaving that article as it stood. _(read by the free session judge)_
- `an-17-1592` 2025-05-07 le sous-amendement n° 74 de M. Boyard à l'amendement n° 46 de M. Henriet à l'article 3 (supprimé) de la propos [amendment]: An amendment, an article or one point ('le sous-amendement n° 74 de M. Boyard à l'amendement n° 46 de M. Henriet à l'article 3 (supprimé) de la proposition de l'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes was a vote to adopt sub-amendment 74 by M. Boyard to amendment 46 on the deleted article 3 of the bill combating antisemitism in higher education; **Contre** = a No was a vote against adopting sub-amendment 74, leaving amendment 46 on the deleted article 3 as it stood. _(read by the free session judge)_
- `an-17-1591` 2025-05-07 le sous-amendement n° 77 de M. Boyard à l'amendement n° 46 de M. Henriet à l'article 3 (supprimé) de la propos [amendment]: An amendment, an article or one point ('le sous-amendement n° 77 de M. Boyard à l'amendement n° 46 de M. Henriet à l'article 3 (supprimé) de la proposition de l'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes meant adopting sub-amendment 77 to amendment 46 on article 3 (since deleted) of the higher education antisemitism bill; **Contre** = voting No meant refusing sub-amendment 77 to amendment 46, leaving the text as it stood. _(read by the free session judge)_
- `an-17-1571` 2025-05-06 l'amendement n° 33 de M. Gustave à l'article premier de la proposition de loi relative à la lutte contre l'ant [amendment]: An amendment, an article or one point ('l'amendement n° 33 de M. Gustave à l'article premier de la proposition de loi relative à la lutte contre l'antisémitisme'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes was a vote to adopt amendment 33 by M. Gustave to article 1 of the bill combating antisemitism in higher education; **Contre** = a No was a vote against adopting amendment 33 to article 1 of the bill combating antisemitism in higher education. _(read by the free session judge)_
- `an-17-1563` 2025-05-06 l'amendement n° 22 de M. Jacobelli à l'article unique de la proposition de résolution européenne appelant à la [amendment]: An amendment, an article or one point ('l'amendement n° 22 de M. Jacobelli à l'article unique de la proposition de résolution européenne appelant à la libératio'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes was a vote to adopt amendment 22 by M. Jacobelli to the European resolution calling for Boualem Sansal's immediate and unconditional release; **Contre** = a No was a vote against adopting amendment 22 to the resolution calling for Boualem Sansal's immediate and unconditional release. _(read by the free session judge)_
- `an-17-1556` 2025-05-06 l'amendement n° 16 de M. Bouyx à l'article unique de la proposition de résolution européenne appelant à la lib [amendment]: An amendment, an article or one point ('l'amendement n° 16 de M. Bouyx à l'article unique de la proposition de résolution européenne appelant à la libération im'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes was a vote to adopt amendment 16 by M. Bouyx to the European resolution calling for Boualem Sansal's immediate and unconditional release; **Contre** = a No was a vote against adopting amendment 16 to the resolution calling for Boualem Sansal's immediate and unconditional release. _(read by the free session judge)_
- `an-17-1554` 2025-05-06 l'amendement n° 17 de M. Bouyx à l'article unique de la proposition de résolution européenne appelant à la lib [amendment]: An amendment, an article or one point ('l'amendement n° 17 de M. Bouyx à l'article unique de la proposition de résolution européenne appelant à la libération im'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes was a vote to adopt amendment 17 by M. Bouyx to the European resolution calling for Boualem Sansal's immediate and unconditional release; **Contre** = a No was a vote against adopting amendment 17 to the resolution calling for Boualem Sansal's immediate and unconditional release. _(read by the free session judge)_
- `an-17-1156` 2025-03-24 l'amendement n° 163 de M. Gouffier Valente après l'article 13 de la proposition de loi visant à sortir la Fran [amendment]: An amendment, an article or one point ('l'amendement n° 163 de M. Gouffier Valente après l'article 13 de la proposition de loi visant à sortir la France du pièg'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes was a vote to adopt amendment 163 by M. Gouffier Valente, placed after article 13 of the bill to free France from the drug-trafficking trap; **Contre** = a No was a vote against adopting amendment 163 by M. Gouffier Valente, placed after article 13 of the bill to free France from the drug-trafficking trap. _(read by the free session judge)_
- `senat-2024-163` 2025-01-18 sur l'amendement n° II-80 rectifié, présenté par Mme Mathilde Ollivier et les membres du groupe Écologiste - S [amendment]: An amendment, an article or one point ('sur l'amendement n° II-80 rectifié, présenté par Mme Mathilde Ollivier et les membres du groupe Écologiste - Solidarité '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt the amendment or part put to the vote (“sur l'amendement n° II-80 rectifié, présenté par Mme Mathilde…”) on the text “sur l'amendement n° II-80 rectifié, présenté par Mme Mathilde Ollivier et les membres du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4104` 2024-06-07 l'amendement n° 3204 de M. Bentz à l'article 7 du projet de loi relatif à l'accompagnement des malades et de l [amendment]: An amendment, an article or one point ('l'amendement n° 3204 de M. Bentz à l'article 7 du projet de loi relatif à l'accompagnement des malades et de la fin de v'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 3204 to the text “l'amendement n° 3204 de M. Bentz à l'article 7 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4103` 2024-06-07 l'amendement n° 1016 de M. Odoul à l'article 7 du projet de loi relatif à l'accompagnement des malades et de l [amendment]: An amendment, an article or one point ('l'amendement n° 1016 de M. Odoul à l'article 7 du projet de loi relatif à l'accompagnement des malades et de la fin de v'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1016 to the text “l'amendement n° 1016 de M. Odoul à l'article 7 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4102` 2024-06-07 l'amendement n° 1864 de M. Pilato à l'article 7 du projet de loi relatif à l'accompagnement des malades et de  [amendment]: An amendment, an article or one point ('l'amendement n° 1864 de M. Pilato à l'article 7 du projet de loi relatif à l'accompagnement des malades et de la fin de '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1864 to the text “l'amendement n° 1864 de M. Pilato à l'article 7 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4101` 2024-06-07 l'amendement n° 845 de Mme Rilhac et les amendements identiques suivants à l'article 7 du projet de loi relati [amendment]: An amendment, an article or one point ('l'amendement n° 845 de Mme Rilhac et les amendements identiques suivants à l'article 7 du projet de loi relatif à l'acco'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 845 to the text “l'amendement n° 845 de Mme Rilhac et les amendements identiques suivants à l'article 7 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4100` 2024-06-07 l'amendement n° 2134 de Mme Rousseau à l'article 7 du projet de loi relatif à l'accompagnement des malades et  [amendment]: An amendment, an article or one point ('l'amendement n° 2134 de Mme Rousseau à l'article 7 du projet de loi relatif à l'accompagnement des malades et de la fin '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2134 to the text “l'amendement n° 2134 de Mme Rousseau à l'article 7 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4095` 2024-06-07 l'amendement n° 913 de M. de Courson à l'article 6 du projet de loi relatif à l'accompagnement des malades et  [amendment]: An amendment, an article or one point ('l'amendement n° 913 de M. de Courson à l'article 6 du projet de loi relatif à l'accompagnement des malades et de la fin '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 913 to the text “l'amendement n° 913 de M. de Courson à l'article 6 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4093` 2024-06-07 l'amendement n° 2341 de M. Le Gendre à l'article 6 du projet de loi relatif à l'accompagnement des malades et  [amendment]: An amendment, an article or one point ('l'amendement n° 2341 de M. Le Gendre à l'article 6 du projet de loi relatif à l'accompagnement des malades et de la fin '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2341 to the text “l'amendement n° 2341 de M. Le Gendre à l'article 6 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4089` 2024-06-07 l'amendement n° 2213 de M. Delautrette à l'article 6 du projet de loi relatif à l'accompagnement des malades e [amendment]: An amendment, an article or one point ('l'amendement n° 2213 de M. Delautrette à l'article 6 du projet de loi relatif à l'accompagnement des malades et de la fi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2213 to the text “l'amendement n° 2213 de M. Delautrette à l'article 6 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4087` 2024-06-07 l'amendement n° 825 de M. Juvin à l'article 6 du projet de loi relatif à l'accompagnement des malades et de la [amendment]: An amendment, an article or one point ('l'amendement n° 825 de M. Juvin à l'article 6 du projet de loi relatif à l'accompagnement des malades et de la fin de vi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 825 to the text “l'amendement n° 825 de M. Juvin à l'article 6 du projet de loi relatif à l'accompagnement…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4084` 2024-06-07 l'amendement n° 75 de M. Bazin et les amendements identiques suivants à l'article 6 du projet de loi relatif à [amendment]: An amendment, an article or one point ('l'amendement n° 75 de M. Bazin et les amendements identiques suivants à l'article 6 du projet de loi relatif à l'accompa'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 75 to the text “l'amendement n° 75 de M. Bazin et les amendements identiques suivants à l'article 6 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4083` 2024-06-06 l'amendement n° 1321 de M. Panifous et les amendements identiques suivants à l'article 6 du projet de loi rela [amendment]: An amendment, an article or one point ('l'amendement n° 1321 de M. Panifous et les amendements identiques suivants à l'article 6 du projet de loi relatif à l'ac'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1321 to the text “l'amendement n° 1321 de M. Panifous et les amendements identiques suivants à l'article 6…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4082` 2024-06-06 l'amendement n° 1246 de Mme Petel à l'article 6 du projet de loi relatif à l'accompagnement des malades et de  [amendment]: An amendment, an article or one point ('l'amendement n° 1246 de Mme Petel à l'article 6 du projet de loi relatif à l'accompagnement des malades et de la fin de '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1246 to the text “l'amendement n° 1246 de Mme Petel à l'article 6 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4081` 2024-06-06 l'amendement n° 65 de M. Bazin et les amendements identiques suivants à l'article 6 du projet de loi relatif à [amendment]: An amendment, an article or one point ('l'amendement n° 65 de M. Bazin et les amendements identiques suivants à l'article 6 du projet de loi relatif à l'accompa'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 65 to the text “l'amendement n° 65 de M. Bazin et les amendements identiques suivants à l'article 6 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4080` 2024-06-06 l'amendement n° 2206 de M. Delautrette et les amendements identiques suivants à l'article 6 du projet de loi r [amendment]: An amendment, an article or one point ('l'amendement n° 2206 de M. Delautrette et les amendements identiques suivants à l'article 6 du projet de loi relatif à l'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2206 to the text “l'amendement n° 2206 de M. Delautrette et les amendements identiques suivants à l'article…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4078` 2024-06-06 l'amendement n° 203 de M. Bazin et les amendements identiques suivants à l'article 6 du projet de loi relatif  [amendment]: An amendment, an article or one point ('l'amendement n° 203 de M. Bazin et les amendements identiques suivants à l'article 6 du projet de loi relatif à l'accomp'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 203 to the text “l'amendement n° 203 de M. Bazin et les amendements identiques suivants à l'article 6 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4077` 2024-06-06 l'amendement n° 2494 du Gouvernement et les amendements identiques suivants à l'article 6 du projet de loi rel [amendment]: An amendment, an article or one point ('l'amendement n° 2494 du Gouvernement et les amendements identiques suivants à l'article 6 du projet de loi relatif à l'a'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2494 to the text “l'amendement n° 2494 du Gouvernement et les amendements identiques suivants à l'article 6…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4074` 2024-06-06 le sous-amendement n° 3456 de Mme Laernoes et le sous-amendement identique suivant à l'amendement n° 2494 du G [amendment]: An amendment, an article or one point ('le sous-amendement n° 3456 de Mme Laernoes et le sous-amendement identique suivant à l'amendement n° 2494 du Gouvernemen'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 3456 to the text “le sous-amendement n° 3456 de Mme Laernoes et le sous-amendement identique suivant à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4071` 2024-06-06 le sous-amendement n° 3457 de Mme Laernoes et les sous-amendements identiques suivants à l'amendement n° 2494  [amendment]: An amendment, an article or one point ('le sous-amendement n° 3457 de Mme Laernoes et les sous-amendements identiques suivants à l'amendement n° 2494 du Gouvern'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 3457 to the text “le sous-amendement n° 3457 de Mme Laernoes et les sous-amendements identiques suivants à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4070` 2024-06-06 l'amendement n° 2204 de Mme Battistel et l'amendement identique suivant à l'article 6 du projet de loi relatif [amendment]: An amendment, an article or one point ('l'amendement n° 2204 de Mme Battistel et l'amendement identique suivant à l'article 6 du projet de loi relatif à l'accom'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2204 to the text “l'amendement n° 2204 de Mme Battistel et l'amendement identique suivant à l'article 6 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4069` 2024-06-06 l'amendement n° 76 de M. Bazin et les amendements identiques suivants de suppression de l'article 6 du projet  [amendment]: An amendment, an article or one point ('l'amendement n° 76 de M. Bazin et les amendements identiques suivants de suppression de l'article 6 du projet de loi rel'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 76 (to delete the provision) to the text “l'amendement n° 76 de M. Bazin et les amendements identiques suivants de suppression de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4068` 2024-06-06 l'amendement n° 3308 de Mme Maillart-Méhaignerie de rédaction globale de l'article 5 bis du projet de loi rela [amendment]: An amendment, an article or one point ('l'amendement n° 3308 de Mme Maillart-Méhaignerie de rédaction globale de l'article 5 bis du projet de loi relatif à l'ac'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 3308 to the text “l'amendement n° 3308 de Mme Maillart-Méhaignerie de rédaction globale de l'article 5 bis…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4066` 2024-06-06 l'amendement n° 2467 de Mme Simonnet à l'article 5 du projet de loi relatif à l'accompagnement des malades et  [amendment]: An amendment, an article or one point ('l'amendement n° 2467 de Mme Simonnet à l'article 5 du projet de loi relatif à l'accompagnement des malades et de la fin '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2467 to the text “l'amendement n° 2467 de Mme Simonnet à l'article 5 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4065` 2024-06-06 l'amendement n° 147 de M. Hetzel et l'amendement identique suivant à l'article 5 du projet de loi relatif à l' [amendment]: An amendment, an article or one point ('l'amendement n° 147 de M. Hetzel et l'amendement identique suivant à l'article 5 du projet de loi relatif à l'accompagne'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 147 to the text “l'amendement n° 147 de M. Hetzel et l'amendement identique suivant à l'article 5 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4064` 2024-06-06 l'amendement n° 2379 de Mme Genevard à l'article 5 du projet de loi relatif à l'accompagnement des malades et  [amendment]: An amendment, an article or one point ('l'amendement n° 2379 de Mme Genevard à l'article 5 du projet de loi relatif à l'accompagnement des malades et de la fin '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2379 to the text “l'amendement n° 2379 de Mme Genevard à l'article 5 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4063` 2024-06-06 l'amendement n° 2853 de Mme Gatel à l'article 5 du projet de loi relatif à l'accompagnement des malades et de  [amendment]: An amendment, an article or one point ('l'amendement n° 2853 de Mme Gatel à l'article 5 du projet de loi relatif à l'accompagnement des malades et de la fin de '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2853 to the text “l'amendement n° 2853 de Mme Gatel à l'article 5 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4057` 2024-06-05 l'amendement n° 3337 de M. de Lépinau à l'article 5 du projet de loi relatif à l'accompagnement des malades et [amendment]: An amendment, an article or one point ('l'amendement n° 3337 de M. de Lépinau à l'article 5 du projet de loi relatif à l'accompagnement des malades et de la fin'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 3337 to the text “l'amendement n° 3337 de M. de Lépinau à l'article 5 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4056` 2024-06-05 l'amendement n° 419 de Mme Rilhac et les amendements identiques suivants à l'article 5 du projet de loi relati [amendment]: An amendment, an article or one point ('l'amendement n° 419 de Mme Rilhac et les amendements identiques suivants à l'article 5 du projet de loi relatif à l'acco'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 419 to the text “l'amendement n° 419 de Mme Rilhac et les amendements identiques suivants à l'article 5 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4054` 2024-06-05 l'amendement n° 417 de Mme Rilhac et les amendements identiques suivants à l'article 5 du projet de loi relati [amendment]: An amendment, an article or one point ('l'amendement n° 417 de Mme Rilhac et les amendements identiques suivants à l'article 5 du projet de loi relatif à l'acco'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 417 to the text “l'amendement n° 417 de Mme Rilhac et les amendements identiques suivants à l'article 5 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4047` 2024-06-04 l'amendement n° 546 de Mme Ménard et les amendements identiques suivants à l'article 5 du projet de loi relati [amendment]: An amendment, an article or one point ('l'amendement n° 546 de Mme Ménard et les amendements identiques suivants à l'article 5 du projet de loi relatif à l'acco'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 546 to the text “l'amendement n° 546 de Mme Ménard et les amendements identiques suivants à l'article 5 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4046` 2024-06-04 l'amendement n° 874 de M. Ray et l'amendement identique suivant à l'article 5 du projet de loi relatif à l'acc [amendment]: An amendment, an article or one point ('l'amendement n° 874 de M. Ray et l'amendement identique suivant à l'article 5 du projet de loi relatif à l'accompagnemen'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 874 to the text “l'amendement n° 874 de M. Ray et l'amendement identique suivant à l'article 5 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4044` 2024-06-04 l'amendement n° 12 de Mme Frédérique Meunier et l'amendement identique suivant à l'article 5 du projet de loi  [amendment]: An amendment, an article or one point ('l'amendement n° 12 de Mme Frédérique Meunier et l'amendement identique suivant à l'article 5 du projet de loi relatif à '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 12 to the text “l'amendement n° 12 de Mme Frédérique Meunier et l'amendement identique suivant à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4043` 2024-06-04 l'amendement n° 2199 de Mme Pires Beaune à l'article 5 du projet de loi relatif à l'accompagnement des malades [amendment]: An amendment, an article or one point ('l'amendement n° 2199 de Mme Pires Beaune à l'article 5 du projet de loi relatif à l'accompagnement des malades et de la '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2199 to the text “l'amendement n° 2199 de Mme Pires Beaune à l'article 5 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4041` 2024-06-04 l'amendement n° 63 de Mme Dogor-Such à l'article 5 du projet de loi relatif à l'accompagnement des malades et  [amendment]: An amendment, an article or one point ('l'amendement n° 63 de Mme Dogor-Such à l'article 5 du projet de loi relatif à l'accompagnement des malades et de la fin '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 63 to the text “l'amendement n° 63 de Mme Dogor-Such à l'article 5 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4040` 2024-06-04 l'amendement n° 387 de Mme Genevard et les amendements identiques suivants à l'article 5 du projet de loi rela [amendment]: An amendment, an article or one point ('l'amendement n° 387 de Mme Genevard et les amendements identiques suivants à l'article 5 du projet de loi relatif à l'ac'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 387 to the text “l'amendement n° 387 de Mme Genevard et les amendements identiques suivants à l'article 5…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4039` 2024-06-04 l'amendement n° 2992 de M. Dharréville à l'article 5 du projet de loi relatif à l'accompagnement des malades e [amendment]: An amendment, an article or one point ('l'amendement n° 2992 de M. Dharréville à l'article 5 du projet de loi relatif à l'accompagnement des malades et de la fi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2992 to the text “l'amendement n° 2992 de M. Dharréville à l'article 5 du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4037` 2024-06-04 l'amendement n° 1330 de Mme Blin et l'amendement identique suivant à l'article 5 du projet de loi relatif à l' [amendment]: An amendment, an article or one point ('l'amendement n° 1330 de Mme Blin et l'amendement identique suivant à l'article 5 du projet de loi relatif à l'accompagne'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1330 to the text “l'amendement n° 1330 de Mme Blin et l'amendement identique suivant à l'article 5 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4036` 2024-06-04 l'amendement n° 136 de M. Hetzel et l'amendement identique suivant à l'article 5 du projet de loi relatif à l' [amendment]: An amendment, an article or one point ('l'amendement n° 136 de M. Hetzel et l'amendement identique suivant à l'article 5 du projet de loi relatif à l'accompagne'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 136 to the text “l'amendement n° 136 de M. Hetzel et l'amendement identique suivant à l'article 5 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4035` 2024-06-04 l'amendement n° 194 de M. Bazin et les amendements identiques suivants à l'article 5 du projet de loi relatif  [amendment]: An amendment, an article or one point ('l'amendement n° 194 de M. Bazin et les amendements identiques suivants à l'article 5 du projet de loi relatif à l'accomp'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 194 to the text “l'amendement n° 194 de M. Bazin et les amendements identiques suivants à l'article 5 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4034` 2024-06-04 l'amendement de suppression n° 50 de M. Bazin et les amendements identiques suivants à l'article 5 du projet d [amendment]: An amendment, an article or one point ('l'amendement de suppression n° 50 de M. Bazin et les amendements identiques suivants à l'article 5 du projet de loi rela'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 50 (to delete the provision) to the text “l'amendement de suppression n° 50 de M. Bazin et les amendements identiques suivants à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4033` 2024-06-03 l'amendement n° 294 de Mme Genevard à l'article 4 quater du projet de loi relatif à l'accompagnement des malad [amendment]: An amendment, an article or one point ('l'amendement n° 294 de Mme Genevard à l'article 4 quater du projet de loi relatif à l'accompagnement des malades et de l'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 294 to the text “l'amendement n° 294 de Mme Genevard à l'article 4 quater du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4032` 2024-06-03 l'amendement n° 49 de M. Bazin et l'amendement identique suivant à l'article 4 quater du projet de loi relatif [amendment]: An amendment, an article or one point ('l'amendement n° 49 de M. Bazin et l'amendement identique suivant à l'article 4 quater du projet de loi relatif à l'accom'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 49 to the text “l'amendement n° 49 de M. Bazin et l'amendement identique suivant à l'article 4 quater du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4031` 2024-06-03 l'amendement n° 289 de Mme Genevard et les amendements identiques suivants de suppression de l'article 4 quate [amendment]: An amendment, an article or one point ('l'amendement n° 289 de Mme Genevard et les amendements identiques suivants de suppression de l'article 4 quater du proje'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 289 (to delete the provision) to the text “l'amendement n° 289 de Mme Genevard et les amendements identiques suivants de suppression…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4030` 2024-06-03 l'amendement n° 384 de Mme Genevard avant l'article 4 quater du projet de loi relatif à l'accompagnement des m [amendment]: An amendment, an article or one point ('l'amendement n° 384 de Mme Genevard avant l'article 4 quater du projet de loi relatif à l'accompagnement des malades et '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 384 to the text “l'amendement n° 384 de Mme Genevard avant l'article 4 quater du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4029` 2024-06-03 l'amendement n° 48 de M. Bazin avant l'article 4 quater du projet de loi relatif à l'accompagnement des malade [amendment]: An amendment, an article or one point ('l'amendement n° 48 de M. Bazin avant l'article 4 quater du projet de loi relatif à l'accompagnement des malades et de la'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 48 to the text “l'amendement n° 48 de M. Bazin avant l'article 4 quater du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4028` 2024-06-03 l'amendement n° 713 de M. Odoul et l'amendement identique suivant avant l'article 4 quater du projet de loi re [amendment]: An amendment, an article or one point ('l'amendement n° 713 de M. Odoul et l'amendement identique suivant avant l'article 4 quater du projet de loi relatif à l''): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 713 to the text “l'amendement n° 713 de M. Odoul et l'amendement identique suivant avant l'article 4…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4027` 2024-06-03 l'amendement n° 996 de M. Odoul avant l'article 4 quater du projet de loi relatif à l'accompagnement des malad [amendment]: An amendment, an article or one point ('l'amendement n° 996 de M. Odoul avant l'article 4 quater du projet de loi relatif à l'accompagnement des malades et de l'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 996 to the text “l'amendement n° 996 de M. Odoul avant l'article 4 quater du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4026` 2024-06-03 l'amendement n° 1333 de Mme Dogor-Such et les amendements identiques suivants avant l'article 4 quater du proj [amendment]: An amendment, an article or one point ('l'amendement n° 1333 de Mme Dogor-Such et les amendements identiques suivants avant l'article 4 quater du projet de loi '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1333 to the text “l'amendement n° 1333 de Mme Dogor-Such et les amendements identiques suivants avant…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4025` 2024-06-03 l'amendement n° 133 de M. Hetzel et l'amendement identique suivant après l'article 4 du projet de loi relatif  [amendment]: An amendment, an article or one point ('l'amendement n° 133 de M. Hetzel et l'amendement identique suivant après l'article 4 du projet de loi relatif à l'accomp'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 133 to the text “l'amendement n° 133 de M. Hetzel et l'amendement identique suivant après l'article 4 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4018` 2024-05-31 l'amendement n° 2167 de M.Delautrette et l'amendement identique suivant à l'article 4 du projet de loi relatif [amendment]: An amendment, an article or one point ('l'amendement n° 2167 de M.Delautrette et l'amendement identique suivant à l'article 4 du projet de loi relatif à l'accom'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2167 to the text “l'amendement n° 2167 de M.Delautrette et l'amendement identique suivant à l'article 4 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-4015` 2024-05-31 l'amendement n° 2489 du Gouvernement et les amendements identiques suivants à l'article 4 du projet de loi rel [amendment]: An amendment, an article or one point ('l'amendement n° 2489 du Gouvernement et les amendements identiques suivants à l'article 4 du projet de loi relatif à l'a'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2489 to the text “l'amendement n° 2489 du Gouvernement et les amendements identiques suivants à l'article 4…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2023-203` 2024-05-28 sur les amendements identiques n° 4, présenté par Mme Silvana Silvani et plusieurs de ses collègues, n° 8 rect [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 4, présenté par Mme Silvana Silvani et plusieurs de ses collègues, n° 8 rectifié, prés'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote backed removing article 1 of the bill regulating medical care for minors questioning their gender; **Contre** = a No vote kept article 1 of the bill regulating medical care for minors questioning their gender. _(read by the free session judge)_
- `senat-2023-202` 2024-05-28 sur la motion préjudicielle n° 42, présentée par Mme Anne Souyris et les membres du groupe Écologiste - Solida [other]: The kind of vote could not be read from its wording ('sur la motion préjudicielle n° 42, présentée par Mme Anne Souyris et les membres du groupe Écologiste - Solidarité et Te'): read the question put, then write yea/nay.
  - Meaning: **Pour** = supporting Motion 42 to suspend debate on the bill regulating medical care for minors questioning their gender; **Contre** = opposing Motion 42, so debate on the bill regulating medical care for minors questioning their gender continues. _(read by the free session judge)_
- `senat-2023-201` 2024-05-28 sur la motion n° 1, présentée par Mme Mélanie Vogel et les membres du groupe Écologiste - Solidarité et Territ [other]: The kind of vote could not be read from its wording ('sur la motion n° 1, présentée par Mme Mélanie Vogel et les membres du groupe Écologiste - Solidarité et Territoires, ten'): read the question put, then write yea/nay.
  - Meaning: **Pour** = a Yes vote backed the motion to end debate on the bill regulating medical care for minors questioning their gender, rejecting it without further debate; **Contre** = a No vote opposed ending debate on the bill regulating medical care for minors questioning their gender, so debate continued. _(read by the free session judge)_
- `an-16-3969` 2024-05-28 l'amendement n° 1470 de M. Le Fur à l'article premier du projet de loi relatif à l'accompagnement des malades  [amendment]: An amendment, an article or one point ('l'amendement n° 1470 de M. Le Fur à l'article premier du projet de loi relatif à l'accompagnement des malades et de la f'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1470 to the text “l'amendement n° 1470 de M. Le Fur à l'article premier du projet de loi relatif à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-3558` 2024-03-20 l'amendement n° 55 de Mme Morel à l'article 4 A du projet de loi visant à renforcer la lutte contre les dérive [amendment]: An amendment, an article or one point ('l'amendement n° 55 de Mme Morel à l'article 4 A du projet de loi visant à renforcer la lutte contre les dérives sectaire'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 55 to the text “Projet de loi visant à renforcer la lutte contre les dérives sectaires”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2023-136` 2024-02-28 sur l'article unique constituant l'ensemble du projet de loi constitutionnelle relatif à la liberté de recouri [amendment]: An amendment, an article or one point ('sur l'article unique constituant l'ensemble du projet de loi constitutionnelle relatif à la liberté de recourir à l'inte'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote backed adopting the whole constitutional bill protecting the freedom to have an abortion; **Contre** = a No vote opposed adopting the whole constitutional bill protecting the freedom to have an abortion. _(read by the free session judge)_
- `senat-2023-135` 2024-02-28 sur l'amendement n° 1 rectifié sexies, présenté par M. Alain Milon et plusieurs de ses collègues, à l'article  [amendment]: An amendment, an article or one point ('sur l'amendement n° 1 rectifié sexies, présenté par M. Alain Milon et plusieurs de ses collègues, à l'article unique con'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1 to the text “sur l'amendement n° 1 rectifié sexies, présenté par M. Alain Milon et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2023-134` 2024-02-28 sur l'amendement n° 2 rectifié, présenté par M. Philippe Bas et plusieurs de ses collègues, à l'article unique [amendment]: An amendment, an article or one point ('sur l'amendement n° 2 rectifié, présenté par M. Philippe Bas et plusieurs de ses collègues, à l'article unique constitua'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2 to the text “Liberté de recourir à l’interruption volontaire de grossesse”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2023-133` 2024-02-28 sur la motion n° 4, présentée par M. Stéphane Ravier, tendant à opposer la question préalable au projet de loi [other]: The kind of vote could not be read from its wording ('sur la motion n° 4, présentée par M. Stéphane Ravier, tendant à opposer la question préalable au projet de loi constitut'): read the question put, then write yea/nay.
  - Meaning: **Pour** = a Yes vote backed Mr Ravier's motion raising a preliminary objection, which would have ended debate on the constitutional bill protecting abortion freedom; **Contre** = a No vote opposed that preliminary objection, so debate on the constitutional bill on abortion freedom continued. _(read by the free session judge)_
- `an-16-3356` 2024-02-13 l'amendement n° 156 de Mme Perrine Goulet à l'article 1er A du projet de loi visant à renforcer la lutte contr [amendment]: An amendment, an article or one point ('l'amendement n° 156 de Mme Perrine Goulet à l'article 1er A du projet de loi visant à renforcer la lutte contre les déri'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 156 to the text “Projet de loi visant à renforcer la lutte contre les dérives sectaires”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-3289` 2024-01-30 l’ensemble du projet de loi constitutionnelle relatif à la liberté de recourir à l’interruption volontaire de  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L16N49095: CitizenGO's position on 'Liberté de recourir à l’interruption volontaire de grossesse' needs a human reading. Add a `bill
  - Meaning: **Pour** = voting for the constitutional bill as a whole, which would enshrine the freedom to resort to abortion in the constitution; **Contre** = voting against the constitutional bill as a whole, so the freedom to resort to abortion would not be enshrined in the constitution. _(read by the free session judge)_
- `an-16-3249` 2024-01-24 l'article unique du projet de loi constitutionnelle relatif à la liberté de recourir à l’interruption volontai [amendment]: An amendment, an article or one point ('l'article unique du projet de loi constitutionnelle relatif à la liberté de recourir à l’interruption volontaire de gros'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting for the bill's single article, which enshrines the freedom to resort to abortion in the constitution; **Contre** = voting against the single article, so the freedom to resort to abortion would not be enshrined in the constitution. _(read by the free session judge)_
- `an-16-3248` 2024-01-24 l'amendement de suppression n° 1 de M. Breton et les amendements identiques suivants à l'article unique du pro [amendment]: An amendment, an article or one point ('l'amendement de suppression n° 1 de M. Breton et les amendements identiques suivants à l'article unique du projet de loi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting for amendment 1 and the identical amendments that follow, which would delete the bill's single article enshrining the freedom to resort to abortion; **Contre** = voting against those deletion amendments, so the single article enshrining the freedom to resort to abortion would stay in the bill. _(read by the free session judge)_
- `an-16-3070` 2023-11-29 l'amendement n° 52 de Mme Soudais à l'article unique de la proposition de résolution européenne relative aux s [amendment]: An amendment, an article or one point ('l'amendement n° 52 de Mme Soudais à l'article unique de la proposition de résolution européenne relative aux suites de l'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 52 to the text “Les suites de la conférence sur l’avenir de l’Europe”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2820` 2023-10-30 l'amendement n° 305 de Mme Keloua Hachi et l'amendement identique suivant à l'article 19 du projet de loi de f [amendment]: An amendment, an article or one point ('l'amendement n° 305 de Mme Keloua Hachi et l'amendement identique suivant à l'article 19 du projet de loi de financement'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 305 to the text “l'amendement n° 305 de Mme Keloua Hachi et l'amendement identique suivant à l'article 19…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2733` 2023-10-11 l'amendement n° 770 de M. Studer après l'article 5 quater du projet de loi visant à sécuriser et réguler l'esp [amendment]: An amendment, an article or one point ('l'amendement n° 770 de M. Studer après l'article 5 quater du projet de loi visant à sécuriser et réguler l'espace numéri'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 770 to the text “Projet de loi visant à sécuriser et réguler l’espace numérique”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2726` 2023-10-11 l'amendement n° 930 de Mme Carel et les amendements identiques suivants à l'article 5 du projet de loi visant  [amendment]: An amendment, an article or one point ('l'amendement n° 930 de Mme Carel et les amendements identiques suivants à l'article 5 du projet de loi visant à sécurise'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 930 to the text “Projet de loi visant à sécuriser et réguler l’espace numérique”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2714` 2023-10-09 l'amendement n° 288 de M. Lopez-Liguori et l'amendement identique suivant à l'article 5 du projet de loi visan [amendment]: An amendment, an article or one point ('l'amendement n° 288 de M. Lopez-Liguori et l'amendement identique suivant à l'article 5 du projet de loi visant à sécuri'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 288 to the text “Projet de loi visant à sécuriser et réguler l’espace numérique”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2689` 2023-10-05 l'amendement n° 914 de M. Alfandari après l'article 4 AC du projet de loi visant à sécuriser et réguler l'espa [amendment]: An amendment, an article or one point ('l'amendement n° 914 de M. Alfandari après l'article 4 AC du projet de loi visant à sécuriser et réguler l'espace numériq'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 914 to the text “Projet de loi visant à sécuriser et réguler l’espace numérique”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2687` 2023-10-05 l'amendement n° 438 de Mme Amiot et l'amendement identique suivant à l'article 4 AC du projet de loi visant à  [amendment]: An amendment, an article or one point ('l'amendement n° 438 de Mme Amiot et l'amendement identique suivant à l'article 4 AC du projet de loi visant à sécuriser '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 438 to the text “Projet de loi visant à sécuriser et réguler l’espace numérique”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2686` 2023-10-05 l'amendement n° 80 de M. Taché et les amendements identiques suivants à l'article 4 AC du projet de loi visant [amendment]: An amendment, an article or one point ('l'amendement n° 80 de M. Taché et les amendements identiques suivants à l'article 4 AC du projet de loi visant à sécuris'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 80 to the text “Projet de loi visant à sécuriser et réguler l’espace numérique”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2681` 2023-10-05 l'amendement n° 416 de M. Kerbrat après l'article 3 du projet de loi visant à sécuriser et réguler l'espace nu [amendment]: An amendment, an article or one point ('l'amendement n° 416 de M. Kerbrat après l'article 3 du projet de loi visant à sécuriser et réguler l'espace numérique (p'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 416 to the text “Projet de loi visant à sécuriser et réguler l’espace numérique”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2678` 2023-10-05 l'amendement n° 56 de Mme Loir à l'article 3 du projet de loi visant à sécuriser et réguler l'espace numérique [amendment]: An amendment, an article or one point ('l'amendement n° 56 de Mme Loir à l'article 3 du projet de loi visant à sécuriser et réguler l'espace numérique (première'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 56 to the text “Projet de loi visant à sécuriser et réguler l’espace numérique”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2677` 2023-10-05 l'amendement n° 55 de Mme Loir à l'article 3 du projet de loi visant à sécuriser et réguler l'espace numérique [amendment]: An amendment, an article or one point ('l'amendement n° 55 de Mme Loir à l'article 3 du projet de loi visant à sécuriser et réguler l'espace numérique (première'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 55 to the text “Projet de loi visant à sécuriser et réguler l’espace numérique”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2671` 2023-10-05 l'amendement n° 286 de M. Lopez-Liguori à l'article 2 du projet de loi visant à sécuriser et réguler l'espace  [amendment]: An amendment, an article or one point ('l'amendement n° 286 de M. Lopez-Liguori à l'article 2 du projet de loi visant à sécuriser et réguler l'espace numérique '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 286 to the text “Projet de loi visant à sécuriser et réguler l’espace numérique”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2666` 2023-10-05 l'amendement n° 51 de Mme Loir à l'article 2 du projet de loi visant à sécuriser et réguler l'espace numérique [amendment]: An amendment, an article or one point ('l'amendement n° 51 de Mme Loir à l'article 2 du projet de loi visant à sécuriser et réguler l'espace numérique (première'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 51 to the text “Projet de loi visant à sécuriser et réguler l’espace numérique”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2651` 2023-10-04 l'amendement n° 26 de M. Boucard et les amendements identiques suivants à l'article premier du projet de loi v [amendment]: An amendment, an article or one point ('l'amendement n° 26 de M. Boucard et les amendements identiques suivants à l'article premier du projet de loi visant à sé'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 26 to the text “Projet de loi visant à sécuriser et réguler l’espace numérique”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2647` 2023-10-04 l'amendement n° 376 de M. Kerbrat à l'article premier du projet de loi visant à sécuriser et réguler l'espace  [amendment]: An amendment, an article or one point ('l'amendement n° 376 de M. Kerbrat à l'article premier du projet de loi visant à sécuriser et réguler l'espace numérique '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 376 to the text “Projet de loi visant à sécuriser et réguler l’espace numérique”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2645` 2023-10-04 l'amendement de suppression n° 72 de M. Taché et l'amendement identique suivant à l'article premier du projet  [amendment]: An amendment, an article or one point ('l'amendement de suppression n° 72 de M. Taché et l'amendement identique suivant à l'article premier du projet de loi vis'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 72 (to delete the provision) to the text “Projet de loi visant à sécuriser et réguler l’espace numérique”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-2075` 2023-06-28 l’ensemble de la proposition de loi visant à instaurer une majorité numérique et à lutter contre la haine en l [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L16N47035: CitizenGO's position on 'Instaurer une majorité numérique et à lutter contre la haine en ligne' needs a human reading. Ad
  - Meaning: **Pour** = voting for adopted the whole bill establishing a digital majority and tackling online hate, in the text agreed by the joint committee; **Contre** = voting against opposed adopting the whole bill establishing a digital majority and tackling online hate, in the joint committee text. _(read by the free session judge)_
- `senat-2022-279` 2023-05-04 sur l'amendement n° 17 rectifié, présenté par Mme Mélanie Vogel et les membres du groupe Écologiste - Solidari [amendment]: An amendment, an article or one point ('sur l'amendement n° 17 rectifié, présenté par Mme Mélanie Vogel et les membres du groupe Écologiste - Solidarité et Terr'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 17 to the text “sur l'amendement n° 17 rectifié, présenté par Mme Mélanie Vogel et les membres du groupe…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2022-271` 2023-04-11 sur l'ensemble de la proposition de loi pour une école de la liberté, de l'égalité des chances et de la laïcit [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L16N47165: CitizenGO's position on 'Proposition de loi pour une école de la liberté, de l'égalité des chances et de la laïcité' need
  - Meaning: **Pour** = to pass the text “Proposition de loi pour une école de la liberté, de l'égalité des chances et de la laïcité” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- `senat-2022-270` 2023-04-11 sur les amendements identiques n° 24, présenté par M. Thomas Dossus et les membres du groupe Écologiste - Soli [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 24, présenté par M. Thomas Dossus et les membres du groupe Écologiste - Solidarité et '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 24 to the text “Proposition de loi pour une école de la liberté, de l'égalité des chances et de la laïcité”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2022-269` 2023-04-11 sur l'article 1er de la proposition de loi pour une école de la liberté, de l'égalité des chances et de la laï [amendment]: An amendment, an article or one point ('sur l'article 1er de la proposition de loi pour une école de la liberté, de l'égalité des chances et de la laïcité'): which side is ours depends on its text, which the store does n
  - Meaning: **Pour** = to adopt article 1er of the text “Proposition de loi pour une école de la liberté, de l'égalité des chances et de la laïcité”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-1127` 2023-03-07 l'amendement n° 4 de Mme Regol à l'article unique de la proposition de loi visant à étendre le champ d'applica [amendment]: An amendment, an article or one point ('l'amendement n° 4 de Mme Regol à l'article unique de la proposition de loi visant à étendre le champ d'application de la'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 4 to the text “l'amendement n° 4 de Mme Regol à l'article unique de la proposition de loi visant à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-1115` 2023-03-06 l'amendement n° 14 de M. Cinieri à l'article 2 de la proposition de loi visant à garantir le respect du droit  [amendment]: An amendment, an article or one point ('l'amendement n° 14 de M. Cinieri à l'article 2 de la proposition de loi visant à garantir le respect du droit à l'image '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 14 to the text “Garantir le respect du droit à l'image des enfants”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-16-1108` 2023-03-02 l'ensemble de la proposition de loi visant à instaurer une majorité numérique et à lutter contre la haine en l [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L16N47035: CitizenGO's position on 'Instaurer une majorité numérique et à lutter contre la haine en ligne' needs a human reading. Ad
  - Meaning: **Pour** = to pass the whole bill setting a digital majority and tackling online hate at first reading; **Contre** = to vote against passing the whole bill setting a digital majority and tackling online hate. _(read by the free session judge)_
- `an-16-1107` 2023-03-02 l'amendement n° 62 de M. Arenas à l'article 4 de la proposition de loi visant à instaurer une majorité numériq [amendment]: An amendment, an article or one point ('l'amendement n° 62 de M. Arenas à l'article 4 de la proposition de loi visant à instaurer une majorité numérique et à lu'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 62, proposed by Mr Arenas to article 4 of the bill setting a digital majority and tackling online hate; **Contre** = to reject amendment 62, leaving article 4 of the bill as drafted. _(read by the free session judge)_
- `an-16-1106` 2023-03-02 l'amendement n° 51 de Mme Amiot à l'article 2 de la proposition de loi visant à instaurer une majorité numériq [amendment]: An amendment, an article or one point ('l'amendement n° 51 de Mme Amiot à l'article 2 de la proposition de loi visant à instaurer une majorité numérique et à lu'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 51, proposed by Ms Amiot to article 2 of the bill setting a digital majority and tackling online hate; **Contre** = to reject amendment 51, leaving article 2 of the bill as drafted. _(read by the free session judge)_
- `senat-2022-119` 2023-02-01 sur l'amendement n° 1 rectifié bis, présenté par M. Philippe Bas, de rédaction globale de l'article unique de  [amendment]: An amendment, an article or one point ('sur l'amendement n° 1 rectifié bis, présenté par M. Philippe Bas, de rédaction globale de l'article unique de la proposi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1 to the text “sur l'amendement n° 1 rectifié bis, présenté par M. Philippe Bas, de rédaction globale de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2022-118` 2023-02-01 sur la motion n° 2, présentée par M. Stéphane Ravier, tendant à opposer la question préalable à la proposition [other]: The kind of vote could not be read from its wording ('sur la motion n° 2, présentée par M. Stéphane Ravier, tendant à opposer la question préalable à la proposition de loi co'): read the question put, then write yea/nay.
  - Meaning: **Pour** = to reject the text “sur la motion n° 2, présentée par M. Stéphane Ravier, tendant à opposer la question…” without further debate (a motion opposing the question préalable or the exception); **Contre** = against the motion, so the debate goes on. _(by rule, from the vote's wording and the bill)_
- `an-16-629` 2022-11-24 l'ensemble de la proposition de loi constitutionnelle visant à protéger et à garantir le droit fondamental à l [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L16N46412: CitizenGO's position on 'Protéger et garantir le droit fondamental à l’interruption volontaire de grossesse et à la contr
  - Meaning: **Pour** = a Pour vote approved the whole constitutional bill that would protect and guarantee abortion and contraception as fundamental rights; **Contre** = a Contre vote opposed the constitutional bill as a whole, so it was not approved at first reading. _(read by the free session judge)_
- `an-16-628` 2022-11-24 l'amendement n° 231 de rédaction globale de M. Balanant et l'amendement identique suivant à l'article unique d [amendment]: An amendment, an article or one point ('l'amendement n° 231 de rédaction globale de M. Balanant et l'amendement identique suivant à l'article unique de la propo'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Pour vote adopted amendment 231 by M. Balanant and identical amendments, which redraft the whole constitutional bill; **Contre** = a Contre vote opposed that full redrafting, so the bill's text would not be rewritten this way. _(read by the free session judge)_
- `an-16-627` 2022-11-24 le sous-amendement n° 588 de Mme Battistel à l'amendement n° 231 de rédaction globale de M. Balanant et à l'am [amendment]: An amendment, an article or one point ('le sous-amendement n° 588 de Mme Battistel à l'amendement n° 231 de rédaction globale de M. Balanant et à l'amendement i'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Pour vote adopted sub-amendment 588 by Mme Battistel, which changes M. Balanant's amendment 231 redrafting the whole bill; **Contre** = a Contre vote opposed sub-amendment 588, leaving Balanant's amendment 231 without this change. _(read by the free session judge)_
- `an-16-626` 2022-11-24 l'amendement de suppression n° 1 de Mme Ménard et les amendements identiques suivants à l'article unique de la [amendment]: An amendment, an article or one point ('l'amendement de suppression n° 1 de Mme Ménard et les amendements identiques suivants à l'article unique de la propositi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Pour vote backed amendment 1 and identical amendments, which would delete the bill's single article protecting abortion and contraception rights; **Contre** = a Contre vote opposed deleting that article, so the bill's single article stayed in place. _(read by the free session judge)_
- `an-16-625` 2022-11-24 l'amendement n° 48 de M. Marleix avant l'article unique de la proposition de loi constitutionnelle visant à pr [amendment]: An amendment, an article or one point ('l'amendement n° 48 de M. Marleix avant l'article unique de la proposition de loi constitutionnelle visant à protéger et '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Pour vote backed amendment 48 by M. Marleix, placed before the single article of a constitutional bill protecting abortion and contraception as fundamental rights; **Contre** = a Contre vote opposed amendment 48, leaving the bill's single article unchanged. _(read by the free session judge)_
- `senat-2022-8` 2022-10-19 sur l'ensemble de la proposition de loi constitutionnelle visant à protéger et à garantir le droit fondamental [final]: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'sur l'ensemble de la proposition de loi constitutionnelle visant à protéger et à garantir le droit f
  - Meaning: **Pour** = to pass the text “sur l'ensemble de la proposition de loi constitutionnelle visant à protéger et à garantir…” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- `senat-2022-7` 2022-10-19 sur la motion n°1, présentée par M. Stéphane Ravier, tendant à opposer la question préalable à la proposition  [other]: The kind of vote could not be read from its wording ('sur la motion n°1, présentée par M. Stéphane Ravier, tendant à opposer la question préalable à la proposition de loi con'): read the question put, then write yea/nay.
  - Meaning: **Pour** = to reject the text “sur la motion n°1, présentée par M. Stéphane Ravier, tendant à opposer la question…” without further debate (a motion opposing the question préalable or the exception); **Contre** = against the motion, so the debate goes on. _(by rule, from the vote's wording and the bill)_
- `senat-2021-116` 2022-02-24 sur la motion n° 1, présentée par Mme Marie Mercier au nom de la commission des lois, tendant à opposer la que [other]: The kind of vote could not be read from its wording ('sur la motion n° 1, présentée par Mme Marie Mercier au nom de la commission des lois, tendant à opposer la question préa'): read the question put, then write yea/nay.
  - Meaning: **Pour** = to reject the text “sur la motion n° 1, présentée par Mme Marie Mercier au nom de la commission des lois…” without further debate (a motion opposing the question préalable or the exception); **Contre** = against the motion, so the debate goes on. _(by rule, from the vote's wording and the bill)_
- `an-15-4419` 2022-02-24 l'ensemble de la proposition de loi relative au choix du nom issu de la filiation (lecture définitive). [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N44585: CitizenGO's position on 'Garantir l’égalité et la liberté dans l’attribution et le choix du nom' needs a human reading. A
  - Meaning: **Pour** = voting pour gave final approval to the bill guaranteeing equality and freedom in assigning and choosing a child's surname by parentage; **Contre** = voting contre opposed final approval of the bill guaranteeing equality and freedom in assigning and choosing a child's surname by parentage. _(read by the free session judge)_
- `an-15-4414` 2022-02-23 l'ensemble de la proposition de loi visant à renforcer le droit à l'avortement (lecture définitive). [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N40346: CitizenGO's position on 'Renforcement du droit à l'avortement' needs a human reading. Add a `bill_directions` line or wri
  - Meaning: **Pour** = voting pour gave final approval to the bill strengthening the right to abortion as a whole; **Contre** = voting contre opposed final approval of the bill strengthening the right to abortion as a whole. _(read by the free session judge)_
- `an-15-4413` 2022-02-23 la motion de rejet préalable, déposée par Mme Emmanuelle Ménard, de la proposition de loi visant à renforcer l [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for DLR5L15N40346: CitizenGO's position on 'Renforcement du droit à l'avortement' needs a human reading. Add a `bill_directions` line 
  - Meaning: **Pour** = voting pour supported the preliminary motion to reject outright the bill strengthening the right to abortion, so it would not go forward; **Contre** = voting contre opposed that preliminary rejection motion, so the bill strengthening the right to abortion went forward. _(read by the free session judge)_
- `senat-2021-107` 2022-02-21 sur les amendements identiques n° 1, présenté par M. Jean-Pierre Sueur et les membres du groupe Socialiste, Éc [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 1, présenté par M. Jean-Pierre Sueur et les membres du groupe Socialiste, Écologiste e'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1 to the text “Projet de loi ratifiant l’ordonnance n° 2021-1605 du 8 décembre 2021 étendant et adaptant…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-4410` 2022-02-21 l'ensemble de la proposition de loi relative au choix du nom issu de la filiation (nouvelle lecture). [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N44585: CitizenGO's position on 'Garantir l’égalité et la liberté dans l’attribution et le choix du nom' needs a human reading. A
  - Meaning: **Pour** = voting pour approved the bill guaranteeing equality and freedom in assigning and choosing a child's surname by parentage, at second reading; **Contre** = voting contre opposed approving that bill as a whole at second reading. _(read by the free session judge)_
- `senat-2021-102` 2022-02-16 sur la motion n° 1, présentée par Mme Catherine Deroche au nom de la commission des affaires sociales, tendant [other]: The kind of vote could not be read from its wording ('sur la motion n° 1, présentée par Mme Catherine Deroche au nom de la commission des affaires sociales, tendant à opposer'): read the question put, then write yea/nay.
  - Meaning: **Pour** = to reject the text “sur la motion n° 1, présentée par Mme Catherine Deroche au nom de la commission des…” without further debate (a motion opposing the question préalable or the exception); **Contre** = against the motion, so the debate goes on. _(by rule, from the vote's wording and the bill)_
- `an-15-4405` 2022-02-10 l'ensemble de la proposition de loi visant à renforcer le droit à l'avortement (nouvelle lecture). [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N40346: CitizenGO's position on 'Renforcement du droit à l'avortement' needs a human reading. Add a `bill_directions` line or wri
  - Meaning: **Pour** = voting pour approved the bill strengthening the right to abortion as a whole at second reading; **Contre** = voting contre opposed approving the bill strengthening the right to abortion as a whole at second reading. _(read by the free session judge)_
- `an-15-4404` 2022-02-10 l'amendement n° 5 de Mme Faucillon et les amendements identiques suivants à l'article 2 de la proposition de l [amendment]: An amendment, an article or one point ('l'amendement n° 5 de Mme Faucillon et les amendements identiques suivants à l'article 2 de la proposition de loi visant '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting pour backed amendment 5 and identical amendments to article 2 of the bill strengthening the right to abortion, but they were rejected; **Contre** = voting contre opposed amendment 5 and identical amendments to article 2, so article 2 stayed as drafted. _(read by the free session judge)_
- `an-15-4403` 2022-02-10 l'article 1er bis de la proposition de loi visant à renforcer le droit à l'avortement (nouvelle lecture). [amendment]: An amendment, an article or one point ('l'article 1er bis de la proposition de loi visant à renforcer le droit à l'avortement (nouvelle lecture).'): which side is ours depends on its text, which the store does not hold. 
  - Meaning: **Pour** = voting pour adopted article 1 bis of the bill strengthening the right to abortion at second reading; **Contre** = voting contre opposed adopting article 1 bis of the bill strengthening the right to abortion at second reading. _(read by the free session judge)_
- `an-15-4402` 2022-02-10 l'article premier de la proposition de loi visant à renforcer le droit à l'avortement (nouvelle lecture). [amendment]: An amendment, an article or one point ('l'article premier de la proposition de loi visant à renforcer le droit à l'avortement (nouvelle lecture).'): which side is ours depends on its text, which the store does not hold. 
  - Meaning: **Pour** = voting pour adopted article 1 of the bill strengthening the right to abortion at second reading; **Contre** = voting contre opposed adopting article 1 of the bill strengthening the right to abortion at second reading. _(read by the free session judge)_
- `an-15-4391` 2022-02-09 l'amendement n° 1 de M. Minot et les amendements identiques n° 10 de M. Diard, n° 35 de Mme Lorho, n° 46 de M. [amendment]: An amendment, an article or one point ('l'amendement n° 1 de M. Minot et les amendements identiques n° 10 de M. Diard, n° 35 de Mme Lorho, n° 46 de M. Pauget et'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1 to the text “l'amendement n° 1 de M. Minot et les amendements identiques n° 10 de M. Diard, n° 35 de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-4390` 2022-02-09 l'amendement n° 2 de Mme Le Grip et les amendements identiques n° 85 de Mme Ménard et n° 100 de M. Ciotti à l' [amendment]: An amendment, an article or one point ('l'amendement n° 2 de Mme Le Grip et les amendements identiques n° 85 de Mme Ménard et n° 100 de M. Ciotti à l'article pr'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2 to the text “l'amendement n° 2 de Mme Le Grip et les amendements identiques n° 85 de Mme Ménard et n°…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2021-82` 2022-01-19 sur la motion n° 2, présenté par Mme Catherine Deroche au nom de la commission des affaires sociales, tendant  [other]: The kind of vote could not be read from its wording ('sur la motion n° 2, présenté par Mme Catherine Deroche au nom de la commission des affaires sociales, tendant à opposer '): read the question put, then write yea/nay.
  - Meaning: **Pour** = to reject the text “Proposition de loi visant à améliorer les moyens d'action de l'Agence de gestion et de…” without further debate (a motion opposing the question préalable or the exception); **Contre** = against the motion, so the debate goes on. _(by rule, from the vote's wording and the bill)_
- `senat-2021-79` 2022-01-18 sur l'amendement n° 31 rectifié, présenté par M. Stéphane Piednoir et plusieurs de ses collègues, tendant à in [amendment]: An amendment, an article or one point ('sur l'amendement n° 31 rectifié, présenté par M. Stéphane Piednoir et plusieurs de ses collègues, tendant à insérer un a'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 31 to the text “sur l'amendement n° 31 rectifié, présenté par M. Stéphane Piednoir et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2021-55` 2021-12-07 sur l'amendement n° 7 rectifié sexies, présenté par Mme Jacqueline Eustache-Brinio et plusieurs de ses collègu [amendment]: An amendment, an article or one point ('sur l'amendement n° 7 rectifié sexies, présenté par Mme Jacqueline Eustache-Brinio et plusieurs de ses collègues, à l'ar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 7 to the text “sur l'amendement n° 7 rectifié sexies, présenté par Mme Jacqueline Eustache-Brinio et…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-4223` 2021-12-02 la proposition de résolution visant à lutter contre la banalisation des discours de haine dans le débat public [other]: The kind of vote could not be read from its wording ('la proposition de résolution visant à lutter contre la banalisation des discours de haine dans le débat public (article '): read the question put, then write yea/nay.
  - Meaning: **Pour** = voting Yes supported the resolution aimed at fighting the trivialisation of hate speech in public debate; **Contre** = voting No rejected the resolution aimed at fighting the trivialisation of hate speech in public debate. _(read by the free session judge)_
- `an-15-4204` 2021-11-30 l'ensemble de la proposition de loi visant à renforcer le droit à l'avortement (deuxième lecture). [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N40346: CitizenGO's position on 'Renforcement du droit à l'avortement' needs a human reading. Add a `bill_directions` line or wri
  - Meaning: **Pour** = voting yes passed the whole bill to strengthen the right to abortion at second reading; **Contre** = voting no opposed passing the whole bill to strengthen the right to abortion at second reading. _(read by the free session judge)_
- `an-15-4203` 2021-11-30 l'article 2 de la proposition de loi visant à renforcer le droit à l'avortement (deuxième lecture). [amendment]: An amendment, an article or one point ('l'article 2 de la proposition de loi visant à renforcer le droit à l'avortement (deuxième lecture).'): which side is ours depends on its text, which the store does not hold. Read i
  - Meaning: **Pour** = voting yes approved article 2 of the bill to strengthen the right to abortion; **Contre** = voting no opposed approving article 2 of the bill to strengthen the right to abortion. _(read by the free session judge)_
- `an-15-4202` 2021-11-30 l'amendement de suppression n° 4 de M. Bazin et les amendements identiques suivants à l'article 2 de la propos [amendment]: An amendment, an article or one point ('l'amendement de suppression n° 4 de M. Bazin et les amendements identiques suivants à l'article 2 de la proposition de l'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting yes backed amendment 4 and identical amendments, which would have deleted article 2 of the bill to strengthen the right to abortion; **Contre** = voting no opposed deleting article 2 of the bill to strengthen the right to abortion, keeping the article in place. _(read by the free session judge)_
- `an-15-4201` 2021-11-30 l'article 1er bis de la proposition de loi visant à renforcer le droit à l'avortement (deuxième lecture). [amendment]: An amendment, an article or one point ('l'article 1er bis de la proposition de loi visant à renforcer le droit à l'avortement (deuxième lecture).'): which side is ours depends on its text, which the store does not hold. 
  - Meaning: **Pour** = voting yes approved article 1 bis of the bill to strengthen the right to abortion; **Contre** = voting no opposed approving article 1 bis of the bill to strengthen the right to abortion. _(read by the free session judge)_
- `an-15-4200` 2021-11-30 l'amendement n° 438 de Mme Battistel à l'article 1er bis de la proposition de loi visant à renforcer le droit  [amendment]: An amendment, an article or one point ('l'amendement n° 438 de Mme Battistel à l'article 1er bis de la proposition de loi visant à renforcer le droit à l'avorte'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting yes adopted amendment 438, tabled by Battistel, to article 1 bis of the bill to strengthen the right to abortion; **Contre** = voting no opposed amendment 438 to article 1 bis of the bill to strengthen the right to abortion, leaving the text as it stood. _(read by the free session judge)_
- `an-15-4199` 2021-11-30 l'article premier de la proposition de loi visant à renforcer le droit à l'avortement (deuxième lecture). [amendment]: An amendment, an article or one point ('l'article premier de la proposition de loi visant à renforcer le droit à l'avortement (deuxième lecture).'): which side is ours depends on its text, which the store does not hold. 
  - Meaning: **Pour** = voting yes approved the first article of the bill to strengthen the right to abortion; **Contre** = voting no opposed approving the first article of the bill to strengthen the right to abortion. _(read by the free session judge)_
- `an-15-4198` 2021-11-29 la motion de rejet préalable, déposée par M. Son-Forget, de la proposition de loi visant à renforcer le droit  [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for DLR5L15N40346: CitizenGO's position on 'Renforcement du droit à l'avortement' needs a human reading. Add a `bill_directions` line 
  - Meaning: **Pour** = voting yes supported a preliminary motion to reject, outright, the bill strengthening the right to abortion at second reading, so it would not be considered further; **Contre** = voting no opposed the preliminary motion to reject the bill strengthening the right to abortion at second reading, so the bill would go on to be debated. _(read by the free session judge)_
- `an-15-3865` 2021-06-30 l'amendement de suppression n° 100 de M. Descoeur et les amendements identiques suivants à l'article 21 du pro [amendment]: An amendment, an article or one point ('l'amendement de suppression n° 100 de M. Descoeur et les amendements identiques suivants à l'article 21 du projet de loi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 100 (to delete the provision) to the text “l'amendement de suppression n° 100 de M. Descoeur et les amendements identiques suivants…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3859` 2021-06-29 l'amendement n° 407 de M. Ciotti et les amendements identiques suivants à l'article 2 ter du projet de loi con [amendment]: An amendment, an article or one point ('l'amendement n° 407 de M. Ciotti et les amendements identiques suivants à l'article 2 ter du projet de loi confortant le'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 407 to the text “l'amendement n° 407 de M. Ciotti et les amendements identiques suivants à l'article 2 ter…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3858` 2021-06-29 l'amendement n° 572 de M. Ravier à l'article 2 ter du projet de loi confortant le respect des principes de la  [amendment]: An amendment, an article or one point ('l'amendement n° 572 de M. Ravier à l'article 2 ter du projet de loi confortant le respect des principes de la République'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 572 to the text “l'amendement n° 572 de M. Ravier à l'article 2 ter du projet de loi confortant le respect…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3857` 2021-06-29 l'amendement n° 266 de Mme Genevard et les amendements identiques suivants à l'article 1er bis AB du projet de [amendment]: An amendment, an article or one point ('l'amendement n° 266 de Mme Genevard et les amendements identiques suivants à l'article 1er bis AB du projet de loi confo'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 266 to the text “l'amendement n° 266 de Mme Genevard et les amendements identiques suivants à l'article…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3856` 2021-06-29 l'amendement n° 265 de Mme Genevard et les amendements identiques suivants à l'article 1er bis AA du projet de [amendment]: An amendment, an article or one point ('l'amendement n° 265 de Mme Genevard et les amendements identiques suivants à l'article 1er bis AA du projet de loi confo'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 265 to the text “l'amendement n° 265 de Mme Genevard et les amendements identiques suivants à l'article…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3855` 2021-06-29 l'ensemble du projet de loi relatif à la bioéthique (lecture définitive). [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37672: CitizenGO's position on 'Bioéthique' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Pour** = voting Yes gave final approval to the whole bioethics bill at its definitive reading in the National Assembly; **Contre** = voting No opposed final approval of the whole bioethics bill at its definitive reading in the National Assembly. _(read by the free session judge)_
- `senat-2020-136` 2021-06-24 sur la motion n° 1, présentée par Mmes Muriel Jourda et Corinne Imbert et M. Olivier Henno au nom de la commis [other]: The kind of vote could not be read from its wording ('sur la motion n° 1, présentée par Mmes Muriel Jourda et Corinne Imbert et M. Olivier Henno au nom de la commission spéci'): read the question put, then write yea/nay.
  - Meaning: **Pour** = to reject the text “sur la motion n° 1, présentée par Mmes Muriel Jourda et Corinne Imbert et M. Olivier…” without further debate (a motion opposing the question préalable or the exception); **Contre** = against the motion, so the debate goes on. _(by rule, from the vote's wording and the bill)_
- `an-15-3808` 2021-06-09 l'ensemble du projet de loi relatif à la bioéthique (nouvelle lecture). [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37672: CitizenGO's position on 'Bioéthique' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Pour** = voting Pour adopted the bioethics bill as a whole on its second reading; **Contre** = voting Contre opposed adopting the bioethics bill as a whole on its second reading. _(read by the free session judge)_
- `an-15-3807` 2021-06-09 l'amendement n° 1 de Mme Fiat à l'article 7 ter du projet de loi relatif à la bioéthique (seconde délibération [amendment]: An amendment, an article or one point ('l'amendement n° 1 de Mme Fiat à l'article 7 ter du projet de loi relatif à la bioéthique (seconde délibération) (nouvell'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Pour adopted amendment 1 by Ms Fiat to article 7 ter of the bioethics bill, taken at a second deliberation; **Contre** = voting Contre opposed amendment 1 by Ms Fiat to article 7 ter, leaving the text as it stood. _(read by the free session judge)_
- `an-15-3806` 2021-06-09 l'amendement n° 602 de M. Lachaud et les amendements identiques suivants à l'article 20 du projet de loi relat [amendment]: An amendment, an article or one point ('l'amendement n° 602 de M. Lachaud et les amendements identiques suivants à l'article 20 du projet de loi relatif à la bi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Pour supported amendment 602 by Mr Lachaud and identical amendments to article 20 of the bioethics bill; the amendment was rejected; **Contre** = voting Contre opposed amendment 602 and identical amendments to article 20, so article 20 stayed as it stood. _(read by the free session judge)_
- `an-15-3805` 2021-06-09 l'article 17 du projet de loi relatif à la bioéthique (nouvelle lecture). [amendment]: An amendment, an article or one point ('l'article 17 du projet de loi relatif à la bioéthique (nouvelle lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = voting Pour adopted article 17 of the bioethics bill on its second reading; **Contre** = voting Contre opposed adopting article 17 of the bioethics bill, leaving that article as it stood. _(read by the free session judge)_
- `an-15-3804` 2021-06-09 l'article 14 du projet de loi relatif à la bioéthique (nouvelle lecture). [amendment]: An amendment, an article or one point ('l'article 14 du projet de loi relatif à la bioéthique (nouvelle lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = voting Pour adopted article 14 of the bioethics bill on its second reading; **Contre** = voting Contre opposed adopting article 14 of the bioethics bill, leaving that article as it stood. _(read by the free session judge)_
- `an-15-3803` 2021-06-09 l'article 4 du projet de loi relatif à la bioéthique (nouvelle lecture). [amendment]: An amendment, an article or one point ('l'article 4 du projet de loi relatif à la bioéthique (nouvelle lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = voting Pour adopted article 4 of the bioethics bill on its second reading; **Contre** = voting Contre opposed adopting article 4 of the bioethics bill, leaving that article as it stood. _(read by the free session judge)_
- `an-15-3802` 2021-06-08 l'article 3 du projet de loi relatif à la bioéthique (nouvelle lecture). [amendment]: An amendment, an article or one point ('l'article 3 du projet de loi relatif à la bioéthique (nouvelle lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = voting Pour adopted article 3 of the bioethics bill on its second reading; **Contre** = voting Contre opposed adopting article 3, leaving that article as it stood. _(read by the free session judge)_
- `an-15-3801` 2021-06-08 l'article 2 du projet de loi relatif à la bioéthique (nouvelle lecture). [amendment]: An amendment, an article or one point ('l'article 2 du projet de loi relatif à la bioéthique (nouvelle lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = voting Pour adopted article 2 of the bioethics bill on its second reading; **Contre** = voting Contre opposed adopting article 2, leaving that article as it stood. _(read by the free session judge)_
- `an-15-3800` 2021-06-08 l'article premier du projet de loi relatif à la bioéthique (nouvelle lecture). [amendment]: An amendment, an article or one point ('l'article premier du projet de loi relatif à la bioéthique (nouvelle lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay
  - Meaning: **Pour** = voting Pour adopted article 1 of the bioethics bill on its second reading; **Contre** = voting Contre opposed adopting article 1, leaving that article as it stood. _(read by the free session judge)_
- `an-15-3799` 2021-06-07 l'amendement n° 324 de Mme Pinel à l'article premier du projet de loi relatif à la bioéthique (nouvelle lectur [amendment]: An amendment, an article or one point ('l'amendement n° 324 de Mme Pinel à l'article premier du projet de loi relatif à la bioéthique (nouvelle lecture).'): which side is ours depends on its text, which the store does no
  - Meaning: **Pour** = a Yes vote would have adopted amendment 324 by Mme Pinel to article 1 of the bioethics bill; **Contre** = a No vote kept article 1 of the bioethics bill as it stood, without Mme Pinel's amendment 324. _(read by the free session judge)_
- `senat-2020-112` 2021-04-12 sur l'ensemble du projet de loi, adopté par l'Assemblée nationale après engagement de la procédure accélérée,  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'sur l'ensemble du projet de loi, adopté par l'Assemblée nationale après engagement de la procédure a
  - Meaning: **Pour** = to pass the text “sur l'ensemble du projet de loi, adopté par l'Assemblée nationale après engagement de la…” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- `senat-2020-111` 2021-04-12 sur l'amendement n° 285 rectifié bis, présenté par Mme Valérie Boyer et plusieurs de ses collègues, tendant à  [amendment]: An amendment, an article or one point ('sur l'amendement n° 285 rectifié bis, présenté par Mme Valérie Boyer et plusieurs de ses collègues, tendant à modifier l'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 285 to the text “sur l'amendement n° 285 rectifié bis, présenté par Mme Valérie Boyer et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-107` 2021-04-12 sur l'amendement n° 232 rectifié quater, présenté par M. Stéphane Artano et plusieurs de ses collègues, à l'ar [amendment]: An amendment, an article or one point ('sur l'amendement n° 232 rectifié quater, présenté par M. Stéphane Artano et plusieurs de ses collègues, à l'article 47 d'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 232 to the text “sur l'amendement n° 232 rectifié quater, présenté par M. Stéphane Artano et plusieurs de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3570` 2021-04-08 l'amendement de suppression n° 2 de M. Bazin et les amendements identiques suivants à l'article premier de la  [amendment]: An amendment, an article or one point ('l'amendement de suppression n° 2 de M. Bazin et les amendements identiques suivants à l'article premier de la propositio'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2 (to delete the provision) to the text “l'amendement de suppression n° 2 de M. Bazin et les amendements identiques suivants à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-105` 2021-04-07 sur l'amendement n° 237 rectifié bis, présenté par M. Michel Savin et plusieurs de ses collègues, à l'article  [amendment]: An amendment, an article or one point ('sur l'amendement n° 237 rectifié bis, présenté par M. Michel Savin et plusieurs de ses collègues, à l'article 25 du proj'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 237 to the text “sur l'amendement n° 237 rectifié bis, présenté par M. Michel Savin et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-101` 2021-04-06 sur l'amendement n°120 rectifié, présenté par M. Olivier Rietmann et plusieurs de ses collègues, tendant à rét [amendment]: An amendment, an article or one point ('sur l'amendement n°120 rectifié, présenté par M. Olivier Rietmann et plusieurs de ses collègues, tendant à rétablir l'ar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 120 to the text “sur l'amendement n°120 rectifié, présenté par M. Olivier Rietmann et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3480` 2021-03-15 l'amendement n° 217 de Mme Florennes et les amendements identiques suivants après l'article premier bis B de l [amendment]: An amendment, an article or one point ('l'amendement n° 217 de Mme Florennes et les amendements identiques suivants après l'article premier bis B de la proposit'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 217 to the text “Proposition de loi visant à protéger les jeunes mineurs des crimes sexuels”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-88` 2021-03-11 sur l'amendement n° 2 rectifié, présenté par M. Pierre Médevielle et plusieurs de ses collègues, tendant à sup [amendment]: An amendment, an article or one point ('sur l'amendement n° 2 rectifié, présenté par M. Pierre Médevielle et plusieurs de ses collègues, tendant à supprimer l'a'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2 to the text “sur l'amendement n° 2 rectifié, présenté par M. Pierre Médevielle et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3449` 2021-02-19 l'amendement n° 574 de M. Potier au cadre de partenariat global annexé au projet de loi de programmation relat [amendment]: An amendment, an article or one point ('l'amendement n° 574 de M. Potier au cadre de partenariat global annexé au projet de loi de programmation relatif au déve'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 574 to the text “l'amendement n° 574 de M. Potier au cadre de partenariat global annexé au projet de loi…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3418` 2021-02-13 l'amendement n° 831 de M. Diard et les amendements identiques suivants après article 39 du projet de loi confo [amendment]: An amendment, an article or one point ('l'amendement n° 831 de M. Diard et les amendements identiques suivants après article 39 du projet de loi confortant le r'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 831 to the text “l'amendement n° 831 de M. Diard et les amendements identiques suivants après article 39…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3398` 2021-02-11 l'amendement n° 2727 du Gouvernement à l'article 21 du projet de loi confortant le respect des principes de la [amendment]: An amendment, an article or one point ('l'amendement n° 2727 du Gouvernement à l'article 21 du projet de loi confortant le respect des principes de la Républiqu'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2727 to the text “l'amendement n° 2727 du Gouvernement à l'article 21 du projet de loi confortant le…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3397` 2021-02-11 l'amendement n° 1024 de M. Ravier à l'article 21 du projet de loi confortant le respect des principes de la Ré [amendment]: An amendment, an article or one point ('l'amendement n° 1024 de M. Ravier à l'article 21 du projet de loi confortant le respect des principes de la République ('): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1024 to the text “l'amendement n° 1024 de M. Ravier à l'article 21 du projet de loi confortant le respect…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3396` 2021-02-11 l'amendement n° 2461 (rect.) de M. Le Bohec à l'article 21 du projet de loi confortant le respect des principe [amendment]: An amendment, an article or one point ('l'amendement n° 2461 (rect.) de M. Le Bohec à l'article 21 du projet de loi confortant le respect des principes de la Ré'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2461 to the text “l'amendement n° 2461 (rect.) de M. Le Bohec à l'article 21 du projet de loi confortant le…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3388` 2021-02-10 l'amendement n° 1917 de M. Ravier après l'article 19 du projet de loi confortant le respect des principes de l [amendment]: An amendment, an article or one point ('l'amendement n° 1917 de M. Ravier après l'article 19 du projet de loi confortant le respect des principes de la Républiq'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1917 to the text “l'amendement n° 1917 de M. Ravier après l'article 19 du projet de loi confortant le…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3353` 2021-02-04 l'amendement n° 55 de Mme Genevard après l'article premier du projet de loi confortant le respect des principe [amendment]: An amendment, an article or one point ('l'amendement n° 55 de Mme Genevard après l'article premier du projet de loi confortant le respect des principes de la Ré'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 55 to the text “l'amendement n° 55 de Mme Genevard après l'article premier du projet de loi confortant le…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-79` 2021-02-03 sur la demande de seconde délibération, présentée par le Gouvernement, de l'article 4 du projet de loi, adopté [other]: The kind of vote could not be read from its wording ('sur la demande de seconde délibération, présentée par le Gouvernement, de l'article 4 du projet de loi, adopté avec modi'): read the question put, then write yea/nay.
- `senat-2020-78` 2021-02-03 sur les amendements identiques n° 11 rectifié, présenté par M. Jean-Marie Mizzon et plusieurs de ses collègues [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 11 rectifié, présenté par M. Jean-Marie Mizzon et plusieurs de ses collègues, n° 44 re'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 11 to the text “sur les amendements identiques n° 11 rectifié, présenté par M. Jean-Marie Mizzon et…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-77` 2021-02-03 sur les amendements identiques n° 94, présenté par Mme Laurence Cohen et les membres du groupe communiste, rép [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 94, présenté par Mme Laurence Cohen et les membres du groupe communiste, républicain c'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 94 to the text “sur les amendements identiques n° 94, présenté par Mme Laurence Cohen et les membres du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-76` 2021-02-03 sur l'amendement n° 62 rectifié ter, présenté par M. Guillaume Chevrollier et plusieurs de ses collègues, tend [amendment]: An amendment, an article or one point ('sur l'amendement n° 62 rectifié ter, présenté par M. Guillaume Chevrollier et plusieurs de ses collègues, tendant à supp'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 62 to the text “sur l'amendement n° 62 rectifié ter, présenté par M. Guillaume Chevrollier et plusieurs…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-75` 2021-02-03 sur l'amendement n°171, présenté par M. Bernard Jomier et plusieurs de ses collègues, à l'article 15 du projet [amendment]: An amendment, an article or one point ('sur l'amendement n°171, présenté par M. Bernard Jomier et plusieurs de ses collègues, à l'article 15 du projet de loi, a'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 171 to the text “sur l'amendement n°171, présenté par M. Bernard Jomier et plusieurs de ses collègues, à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-74` 2021-02-03 sur les amendements identiques n° 32, présenté par le Gouvernement, et n° 172, présenté par M. Bernard Jomier  [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 32, présenté par le Gouvernement, et n° 172, présenté par M. Bernard Jomier et plusieu'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 32 to the text “sur les amendements identiques n° 32, présenté par le Gouvernement, et n° 172, présenté…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-73` 2021-02-03 sur les amendements identiques n° 71 rectifié, présenté par M. André Reichardt et plusieurs de ses collègues,  [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 71 rectifié, présenté par M. André Reichardt et plusieurs de ses collègues, et n° 144,'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 71 to the text “sur les amendements identiques n° 71 rectifié, présenté par M. André Reichardt et…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-72` 2021-02-03 sur les amendements identiques n° 31, présenté par le Gouvernement, et n° 91 rectifié présenté par Mme Laurenc [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 31, présenté par le Gouvernement, et n° 91 rectifié présenté par Mme Laurence Cohen et'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 31 to the text “sur les amendements identiques n° 31, présenté par le Gouvernement, et n° 91 rectifié…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-71` 2021-02-03 sur l'amendement 12 rectifié septies, présenté par Mme Martine Berthet et plusieurs de ses collègues, à l'arti [amendment]: An amendment, an article or one point ('sur l'amendement 12 rectifié septies, présenté par Mme Martine Berthet et plusieurs de ses collègues, à l'article 4 du p'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 12 to the text “sur l'amendement 12 rectifié septies, présenté par Mme Martine Berthet et plusieurs de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3351` 2021-02-03 l'amendement n° 1613 de M. Ciotti après l'article premier du projet de loi confortant le respect des principes [amendment]: An amendment, an article or one point ('l'amendement n° 1613 de M. Ciotti après l'article premier du projet de loi confortant le respect des principes de la Rép'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1613 to the text “l'amendement n° 1613 de M. Ciotti après l'article premier du projet de loi confortant le…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-70` 2021-02-02 sur l'article 1er du projet de loi, adopté avec modifications par l'Assemblée nationale en deuxième lecture, r [amendment]: An amendment, an article or one point ('sur l'article 1er du projet de loi, adopté avec modifications par l'Assemblée nationale en deuxième lecture, relatif à l'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt article 1er of the text “sur l'article 1er du projet de loi, adopté avec modifications par l'Assemblée nationale…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-69` 2021-02-02 sur l'amendement n° 154, présenté par Mme Marie-Pierre de La Gontrie et plusieurs de ses collègues, à l'articl [amendment]: An amendment, an article or one point ('sur l'amendement n° 154, présenté par Mme Marie-Pierre de La Gontrie et plusieurs de ses collègues, à l'article 1er du p'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 154 to the text “sur l'amendement n° 154, présenté par Mme Marie-Pierre de La Gontrie et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-68` 2021-02-02 sur l'amendement n° 36 rectifié bis, présenté par Mme Élisabeth Doineau et plusieurs de ses collègues, à l'art [amendment]: An amendment, an article or one point ('sur l'amendement n° 36 rectifié bis, présenté par Mme Élisabeth Doineau et plusieurs de ses collègues, à l'article 1er d'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 36 to the text “sur l'amendement n° 36 rectifié bis, présenté par Mme Élisabeth Doineau et plusieurs de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-67` 2021-02-02 sur l'amendement n° 118 rectifié, présenté par Mme Véronique Guillotin et plusieurs de ses collègues, à l'arti [amendment]: An amendment, an article or one point ('sur l'amendement n° 118 rectifié, présenté par Mme Véronique Guillotin et plusieurs de ses collègues, à l'article 1er du'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 118 to the text “sur l'amendement n° 118 rectifié, présenté par Mme Véronique Guillotin et plusieurs de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-66` 2021-02-02 sur les amendements identiques n° 7 rectifié bis, présenté par M. Jean-Marie Mizzon, et n° 23 rectifié quinqui [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 7 rectifié bis, présenté par M. Jean-Marie Mizzon, et n° 23 rectifié quinquies, présen'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 7 to the text “sur les amendements identiques n° 7 rectifié bis, présenté par M. Jean-Marie Mizzon, et…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-65` 2021-02-02 sur l'amendement n° 16 rectifié ter, présenté par M. Dominique de Legge et plusieurs de ses collègues, à l'art [amendment]: An amendment, an article or one point ('sur l'amendement n° 16 rectifié ter, présenté par M. Dominique de Legge et plusieurs de ses collègues, à l'article 1er d'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 16 to the text “sur l'amendement n° 16 rectifié ter, présenté par M. Dominique de Legge et plusieurs de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-64` 2021-02-02 sur les amendements identiques n° 30 rectifié, présenté par le Gouvernement, et n° 113 rectifié bis, présenté  [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 30 rectifié, présenté par le Gouvernement, et n° 113 rectifié bis, présenté par Mme Vé'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 30 to the text “sur les amendements identiques n° 30 rectifié, présenté par le Gouvernement, et n° 113…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-63` 2021-02-02 sur l'amendement n° 85, présenté par Mme Laurence Cohen et les membres du groupe communiste républicain citoye [amendment]: An amendment, an article or one point ('sur l'amendement n° 85, présenté par Mme Laurence Cohen et les membres du groupe communiste républicain citoyen et écolo'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 85 to the text “sur l'amendement n° 85, présenté par Mme Laurence Cohen et les membres du groupe…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-62` 2021-02-02 sur l'amendement n° 126, présenté par M. Daniel Salmon et plusieurs de ses collègues, à l'article 1er du proje [amendment]: An amendment, an article or one point ('sur l'amendement n° 126, présenté par M. Daniel Salmon et plusieurs de ses collègues, à l'article 1er du projet de loi, '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 126 to the text “sur l'amendement n° 126, présenté par M. Daniel Salmon et plusieurs de ses collègues, à…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-61` 2021-02-02 sur les amendements identiques n° 3 rectifié ter, présenté par Mme Anne Chain-Larché et plusieurs de ses collè [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 3 rectifié ter, présenté par Mme Anne Chain-Larché et plusieurs de ses collègues, n° 6'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 3 to the text “sur les amendements identiques n° 3 rectifié ter, présenté par Mme Anne Chain-Larché et…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-53` 2021-01-20 sur la motion n° 1, présentée par Mme Corinne Imbert et les membres du groupe Les Républicains, tendant à oppo [other]: The kind of vote could not be read from its wording ('sur la motion n° 1, présentée par Mme Corinne Imbert et les membres du groupe Les Républicains, tendant à opposer la que'): read the question put, then write yea/nay.
  - Meaning: **Pour** = to reject the text “sur la motion n° 1, présentée par Mme Corinne Imbert et les membres du groupe Les…” without further debate (a motion opposing the question préalable or the exception); **Contre** = against the motion, so the debate goes on. _(by rule, from the vote's wording and the bill)_
- `an-15-3290` 2020-12-04 le sous-amendement n° 570 de M. Brindeau à l'amendement n° 491 du Gouvernement après l'article 11 quater de la [amendment]: An amendment, an article or one point ('le sous-amendement n° 570 de M. Brindeau à l'amendement n° 491 du Gouvernement après l'article 11 quater de la propositi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 570 to the text “le sous-amendement n° 570 de M. Brindeau à l'amendement n° 491 du Gouvernement après…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3289` 2020-12-04 le sous-amendement n° 568 de M. Brindeau à l'amendement n° 491 du Gouvernement après l'article 11 quater de la [amendment]: An amendment, an article or one point ('le sous-amendement n° 568 de M. Brindeau à l'amendement n° 491 du Gouvernement après l'article 11 quater de la propositi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 568 to the text “le sous-amendement n° 568 de M. Brindeau à l'amendement n° 491 du Gouvernement après…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2020-24` 2020-11-16 sur l'amendement n° 26 rectifié bis, présenté par Mme Sylvie Vermeillet et plusieurs de ses collègues, tendant [amendment]: An amendment, an article or one point ('sur l'amendement n° 26 rectifié bis, présenté par Mme Sylvie Vermeillet et plusieurs de ses collègues, tendant à insérer'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 26 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-3106` 2020-11-04 l'amendement n°130 de M. Gosselin à l'article premier du projet de loi autorisant la prorogation de l'état d'u [amendment]: An amendment, an article or one point ('l'amendement n°130 de M. Gosselin à l'article premier du projet de loi autorisant la prorogation de l'état d'urgence san'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 130 to the text “l'amendement n°130 de M. Gosselin à l'article premier du projet de loi autorisant la…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-2952` 2020-10-08 l'ensemble de la proposition de loi visant à renforcer le droit à l'avortement (première lecture). [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N40346: CitizenGO's position on 'Renforcement du droit à l'avortement' needs a human reading. Add a `bill_directions` line or wri
  - Meaning: **Pour** = a Yes vote passed the bill strengthening the right to abortion as a whole, at first reading; **Contre** = a No vote opposed passing the bill strengthening the right to abortion as a whole, at first reading. _(read by the free session judge)_
- `an-15-2951` 2020-10-08 l'amendement n° 98 de Mme Firmin Le Bodo après l'article 2 bis de la proposition de loi visant à renforcer le  [amendment]: An amendment, an article or one point ('l'amendement n° 98 de Mme Firmin Le Bodo après l'article 2 bis de la proposition de loi visant à renforcer le droit à l''): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote adopted amendment 98 to the bill strengthening the right to abortion, adding a provision after article 2 bis; **Contre** = a No vote opposed amendment 98 to the bill strengthening the right to abortion, which would have added a provision after article 2 bis. _(read by the free session judge)_
- `an-15-2950` 2020-10-08 l'article 2 de la proposition de loi visant à renforcer le droit à l'avortement (première lecture). [amendment]: An amendment, an article or one point ('l'article 2 de la proposition de loi visant à renforcer le droit à l'avortement (première lecture).'): which side is ours depends on its text, which the store does not hold. Read i
  - Meaning: **Pour** = a Yes vote adopted article 2 of the bill strengthening the right to abortion; **Contre** = a No vote opposed adopting article 2 of the bill strengthening the right to abortion. _(read by the free session judge)_
- `an-15-2949` 2020-10-08 l'article 1er ter de la proposition de loi visant à renforcer le droit à l'avortement (première lecture). [amendment]: An amendment, an article or one point ('l'article 1er ter de la proposition de loi visant à renforcer le droit à l'avortement (première lecture).'): which side is ours depends on its text, which the store does not hold. 
  - Meaning: **Pour** = voting Pour meant adopting article 1 ter of the bill strengthening the right to abortion, so it stays in the text; **Contre** = voting Contre meant rejecting article 1 ter, so it would not stand as part of the bill. _(read by the free session judge)_
- `an-15-2948` 2020-10-08 l'article 1er de la proposition de loi visant à renforcer le droit à l'avortement (première lecture). [amendment]: An amendment, an article or one point ('l'article 1er de la proposition de loi visant à renforcer le droit à l'avortement (première lecture).'): which side is ours depends on its text, which the store does not hold. Read
  - Meaning: **Pour** = voting Pour meant adopting article 1 of the bill strengthening the right to abortion, so it stays in the text; **Contre** = voting Contre meant rejecting article 1, so it would not stand as part of the bill. _(read by the free session judge)_
- `an-15-2947` 2020-10-08 l'amendement de suppression n° 1 de Mme Ménard et les amendements identiques suivants à l'article 1er de la pr [amendment]: An amendment, an article or one point ('l'amendement de suppression n° 1 de Mme Ménard et les amendements identiques suivants à l'article 1er de la proposition '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Pour meant backing Mme Ménard's amendment to delete article 1 of the bill strengthening the right to abortion, and the identical amendments that follow; **Contre** = voting Contre meant opposing that deletion, so article 1 would stay in the bill as it stood. _(read by the free session judge)_
- `an-15-2869` 2020-09-22 l'amendement n° 157 de M. Hetzel après l'article premier du projet de loi de programmation de la recherche pou [amendment]: An amendment, an article or one point ('l'amendement n° 157 de M. Hetzel après l'article premier du projet de loi de programmation de la recherche pour les anné'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 157 to the text “Programmation de la recherche pour les années 2021 à 2027”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-2856` 2020-07-31 l'ensemble du projet de loi relatif à la bioéthique (deuxième lecture). [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37672: CitizenGO's position on 'Bioéthique' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Pour** = a Yes voted to pass the bioethics bill as a whole at second reading; **Contre** = a No voted to reject the bioethics bill as a whole at second reading. _(read by the free session judge)_
- `an-15-2855` 2020-07-31 l'amendement n° 942 de M. Lachaud à l'article 21 bis du projet de loi relatif à la bioéthique (deuxième lectur [amendment]: An amendment, an article or one point ('l'amendement n° 942 de M. Lachaud à l'article 21 bis du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does no
  - Meaning: **Pour** = a Yes voted to adopt amendment 942 to article 21 bis of the bioethics bill; **Contre** = a No voted to reject amendment 942, keeping article 21 bis of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2854` 2020-07-31 l'amendement n° 946 de M. Lachaud à l'article 21 bis du projet de loi relatif à la bioéthique (deuxième lectur [amendment]: An amendment, an article or one point ('l'amendement n° 946 de M. Lachaud à l'article 21 bis du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does no
  - Meaning: **Pour** = a Yes voted to adopt amendment 946 to article 21 bis of the bioethics bill; **Contre** = a No voted to reject amendment 946, keeping article 21 bis of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2853` 2020-07-31 l'amendement n° 944 de Mme Obono à l'article 21 bis du projet de loi relatif à la bioéthique (deuxième lecture [amendment]: An amendment, an article or one point ('l'amendement n° 944 de Mme Obono à l'article 21 bis du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does not
  - Meaning: **Pour** = a Yes voted to adopt amendment 944 to article 21 bis of the bioethics bill; **Contre** = a No voted to reject amendment 944, keeping article 21 bis of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2852` 2020-07-31 l'amendement de suppression n° 2169 du Gouvernement et les amendements identiques suivants à l'article 19 bis  [amendment]: An amendment, an article or one point ('l'amendement de suppression n° 2169 du Gouvernement et les amendements identiques suivants à l'article 19 bis du projet '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes voted to adopt the Government's amendment 2169 and its identical companions, deleting a provision of article 19 bis of the bioethics bill; **Contre** = a No voted to reject amendment 2169 and its identical companions, keeping the provision in article 19 bis of the bioethics bill. _(read by the free session judge)_
- `an-15-2851` 2020-07-31 l'article 19 bis A du projet de loi relatif à la bioéthique (deuxième lecture). [amendment]: An amendment, an article or one point ('l'article 19 bis A du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/na
  - Meaning: **Pour** = a Yes voted to adopt article 19 bis A of the bioethics bill into the text; **Contre** = a No voted to reject article 19 bis A of the bioethics bill, which would have removed it from the text. _(read by the free session judge)_
- `an-15-2850` 2020-07-31 l'amendement n° 110 de M. Breton et les amendements identiques suivants à l'article 19 bis A du projet de loi  [amendment]: An amendment, an article or one point ('l'amendement n° 110 de M. Breton et les amendements identiques suivants à l'article 19 bis A du projet de loi relatif à '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes voted to adopt amendment 110 and its identical companion amendments to article 19 bis A of the bioethics bill; **Contre** = a No voted to reject amendment 110 and its identical companion amendments, keeping article 19 bis A of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2849` 2020-07-31 l'article 17 du projet de loi relatif à la bioéthique (deuxième lecture). [amendment]: An amendment, an article or one point ('l'article 17 du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = a Yes voted to adopt article 17 of the bioethics bill into the text; **Contre** = a No voted to reject article 17 of the bioethics bill, which would have removed it from the text. _(read by the free session judge)_
- `an-15-2848` 2020-07-31 l'amendement n° 390 de M. Breton et les amendements identiques suivants à l'article 17 du projet de loi relati [amendment]: An amendment, an article or one point ('l'amendement n° 390 de M. Breton et les amendements identiques suivants à l'article 17 du projet de loi relatif à la bio'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes voted to adopt amendment 390 and its identical companion amendments to article 17 of the bioethics bill; **Contre** = a No voted to reject amendment 390 and its identical companion amendments, keeping article 17 of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2847` 2020-07-31 l'amendement n° 733 de Mme Thill et les amendements identiques suivants à l'article 15 du projet de loi relati [amendment]: An amendment, an article or one point ('l'amendement n° 733 de Mme Thill et les amendements identiques suivants à l'article 15 du projet de loi relatif à la bio'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes voted to adopt amendment 733 and its identical companion amendments to article 15 of the bioethics bill; **Contre** = a No voted to reject amendment 733 and its identical companion amendments, keeping article 15 of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2846` 2020-07-31 l'amendement n° 1074 de M. Bazin et les amendements identiques suivants à l'article 15 du projet de loi relati [amendment]: An amendment, an article or one point ('l'amendement n° 1074 de M. Bazin et les amendements identiques suivants à l'article 15 du projet de loi relatif à la bio'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes voted to adopt amendment 1074 and its identical companion amendments to article 15 of the bioethics bill; **Contre** = a No voted to reject amendment 1074 and its identical companion amendments, keeping article 15 of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2845` 2020-07-31 l'amendement n° 1003 de M. Bazin et les amendements identiques suivants à l'article 14 du projet de loi relati [amendment]: An amendment, an article or one point ('l'amendement n° 1003 de M. Bazin et les amendements identiques suivants à l'article 14 du projet de loi relatif à la bio'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes voted to adopt amendment 1003 and its identical companion amendments to article 14 of the bioethics bill; **Contre** = a No voted to reject amendment 1003 and its identical companion amendments, keeping article 14 of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2844` 2020-07-31 l'amendement n° 1002 de M. Bazin et les amendements identiques suivants à l'article 14 du projet de loi relati [amendment]: An amendment, an article or one point ('l'amendement n° 1002 de M. Bazin et les amendements identiques suivants à l'article 14 du projet de loi relatif à la bio'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes voted to adopt amendment 1002 and its identical companion amendments to article 14 of the bioethics bill; **Contre** = a No voted to reject amendment 1002 and its identical companion amendments, keeping article 14 of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2843` 2020-07-31 l'amendement n° 541 de Mme Genevard et les amendements identiques suivants à l'article 14 du projet de loi rel [amendment]: An amendment, an article or one point ('l'amendement n° 541 de Mme Genevard et les amendements identiques suivants à l'article 14 du projet de loi relatif à la '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes voted to adopt amendment 541 and its identical companion amendments to article 14 of the bioethics bill; **Contre** = a No voted to reject amendment 541 and its identical companion amendments, keeping article 14 of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2842` 2020-07-31 l'amendement n° 80 de M. Breton et les amendements identiques suivants à l'article 14 du projet de loi relatif [amendment]: An amendment, an article or one point ('l'amendement n° 80 de M. Breton et les amendements identiques suivants à l'article 14 du projet de loi relatif à la bioé'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes voted to adopt amendment 80 and its identical companion amendments to article 14 of the bioethics bill; **Contre** = a No voted to reject amendment 80 and its identical companion amendments, keeping article 14 of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2841` 2020-07-31 l'amendement n° 363 de Mme Genevard et les amendements identiques suivants à l'article 4 bis du projet de loi  [amendment]: An amendment, an article or one point ('l'amendement n° 363 de Mme Genevard et les amendements identiques suivants à l'article 4 bis du projet de loi relatif à '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes voted to adopt amendment 363 and its identical companion amendments to article 4 bis of the bioethics bill; **Contre** = a No voted to reject amendment 363 and its identical companion amendments, keeping article 4 bis of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2840` 2020-07-31 l'amendement n° 888 de M. Bazin à l'article 4 bis du projet de loi relatif à la bioéthique (deuxième lecture). [amendment]: An amendment, an article or one point ('l'amendement n° 888 de M. Bazin à l'article 4 bis du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does not h
  - Meaning: **Pour** = a Yes vote backed amendment 888 by Mr Bazin changing article 4 bis of the bioethics bill; **Contre** = a No vote opposed amendment 888 by Mr Bazin changing article 4 bis of the bioethics bill. _(read by the free session judge)_
- `an-15-2839` 2020-07-30 l'article 4 du projet de loi relatif à la bioéthique (deuxième lecture). [amendment]: An amendment, an article or one point ('l'article 4 du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = a Yes voted to adopt article 4 of the bioethics bill into the text; **Contre** = a No voted to reject article 4 of the bioethics bill, which would have removed it from the text. _(read by the free session judge)_
- `an-15-2838` 2020-07-30 l'amendement n° 411 de M. Chiche à l'article 4 du projet de loi relatif à la bioéthique (deuxième lecture). [amendment]: An amendment, an article or one point ('l'amendement n° 411 de M. Chiche à l'article 4 du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does not hold
  - Meaning: **Pour** = a Yes voted to adopt amendment 411 to article 4 of the bioethics bill; **Contre** = a No voted to reject amendment 411, keeping article 4 of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2837` 2020-07-30 l'amendement n° 508 de M. Saulignac à l'article 4 du projet de loi relatif à la bioéthique (deuxième lecture). [amendment]: An amendment, an article or one point ('l'amendement n° 508 de M. Saulignac à l'article 4 du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does not h
  - Meaning: **Pour** = a Yes voted to adopt amendment 508 to article 4 of the bioethics bill; **Contre** = a No voted to reject amendment 508, keeping article 4 of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2836` 2020-07-30 l'amendement n° 408 de M. Chiche à l'article 4 du projet de loi relatif à la bioéthique (deuxième lecture). [amendment]: An amendment, an article or one point ('l'amendement n° 408 de M. Chiche à l'article 4 du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does not hold
  - Meaning: **Pour** = a Yes voted to adopt amendment 408 to article 4 of the bioethics bill; **Contre** = a No voted to reject amendment 408, keeping article 4 of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2835` 2020-07-30 l'amendement n° 930 de Mme Obono à l'article 4 du projet de loi relatif à la bioéthique (deuxième lecture). [amendment]: An amendment, an article or one point ('l'amendement n° 930 de Mme Obono à l'article 4 du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does not hold
  - Meaning: **Pour** = a Yes voted to adopt amendment 930 to article 4 of the bioethics bill; **Contre** = a No voted to reject amendment 930, keeping article 4 of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2834` 2020-07-30 l'amendement n° 2156 de Mme Battistel à l'article 4 du projet de loi relatif à la bioéthique (deuxième lecture [amendment]: An amendment, an article or one point ('l'amendement n° 2156 de Mme Battistel à l'article 4 du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does not
  - Meaning: **Pour** = a Yes voted to adopt amendment 2156 to article 4 of the bioethics bill; **Contre** = a No voted to reject amendment 2156, keeping article 4 of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2833` 2020-07-30 l'amendement n° 359 de Mme Genevard et les amendements identiques suivants à l'article 4 du projet de loi rela [amendment]: An amendment, an article or one point ('l'amendement n° 359 de Mme Genevard et les amendements identiques suivants à l'article 4 du projet de loi relatif à la b'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes voted to adopt amendment 359 and its identical companion amendments to article 4 of the bioethics bill; **Contre** = a No voted to reject amendment 359 and its identical companion amendments, keeping article 4 of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2832` 2020-07-30 l'amendement de suppression n° 553 de M. Pauget et les amendements identiques suivants à l'article 4 du projet [amendment]: An amendment, an article or one point ('l'amendement de suppression n° 553 de M. Pauget et les amendements identiques suivants à l'article 4 du projet de loi re'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes voted to adopt amendment 553 and its identical companions, deleting a provision of article 4 of the bioethics bill; **Contre** = a No voted to reject amendment 553 and its identical companions, keeping the provision in article 4 of the bioethics bill. _(read by the free session judge)_
- `an-15-2831` 2020-07-30 l'amendement n° 405 de M. Chiche à l'article 2 bis du projet de loi relatif à la bioéthique (deuxième lecture) [amendment]: An amendment, an article or one point ('l'amendement n° 405 de M. Chiche à l'article 2 bis du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does not 
  - Meaning: **Pour** = a Yes voted to adopt amendment 405 to article 2 bis of the bioethics bill; **Contre** = a No voted to reject amendment 405, keeping article 2 bis of the bioethics bill unchanged. _(read by the free session judge)_
- `an-15-2830` 2020-07-29 l'article premier du projet de loi relatif à la bioéthique (deuxième lecture). [amendment]: An amendment, an article or one point ('l'article premier du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay
  - Meaning: **Pour** = a Yes vote was to approve article one of the French bioethics bill as drafted in second reading; **Contre** = a No vote was to reject article one of the French bioethics bill as drafted in second reading. _(read by the free session judge)_
- `an-15-2829` 2020-07-29 l'amendement n° 846 de M. Bazin et l'amendement identique suivant à l'article premier du projet de loi relatif [amendment]: An amendment, an article or one point ('l'amendement n° 846 de M. Bazin et l'amendement identique suivant à l'article premier du projet de loi relatif à la bioé'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote was to adopt amendment 846, tabled by M. Bazin, and its identical follow-up, changing article one of the French bioethics bill; **Contre** = a No vote was to reject amendment 846 and its identical follow-up, leaving article one of the French bioethics bill as it stood. _(read by the free session judge)_
- `an-15-2828` 2020-07-29 l'amendement n° 493 de Mme Battistel et l'amendement identique suivant à l'article premier du projet de loi re [amendment]: An amendment, an article or one point ('l'amendement n° 493 de Mme Battistel et l'amendement identique suivant à l'article premier du projet de loi relatif à la'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote was to adopt amendment 493, tabled by Mme Battistel, and its identical follow-up, changing article one of the French bioethics bill; **Contre** = a No vote was to reject amendment 493 and its identical follow-up, leaving article one of the French bioethics bill as it stood. _(read by the free session judge)_
- `an-15-2827` 2020-07-29 l'amendement n° 2166 rectifié du Gouvernement et les amendements identiques suivants à l'article premier du pr [amendment]: An amendment, an article or one point ('l'amendement n° 2166 rectifié du Gouvernement et les amendements identiques suivants à l'article premier du projet de lo'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote was to adopt the Government's amendment 2166 and the identical amendments after it, changing article one of the French bioethics bill; **Contre** = a No vote was to reject the Government's amendment 2166 and the identical amendments, leaving article one of the French bioethics bill as it stood. _(read by the free session judge)_
- `an-15-2826` 2020-07-29 l'amendement n° 2177 de M. Touraine à l'article premier du projet de loi relatif à la bioéthique (deuxième lec [amendment]: An amendment, an article or one point ('l'amendement n° 2177 de M. Touraine à l'article premier du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does
  - Meaning: **Pour** = a Yes vote was to adopt amendment 2177, tabled by M. Touraine, to article one of the French bioethics bill; **Contre** = a No vote was to reject amendment 2177, leaving article one of the French bioethics bill as it stood. _(read by the free session judge)_
- `an-15-2825` 2020-07-29 l'amendement n° 489 de Mme Battistel à l'article premier du projet de loi relatif à la bioéthique (deuxième le [amendment]: An amendment, an article or one point ('l'amendement n° 489 de Mme Battistel à l'article premier du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store doe
  - Meaning: **Pour** = voting Yes would have adopted amendment 489 to article 1 of the bioethics bill on second reading; the record does not say what it changed; **Contre** = voting No rejected amendment 489, leaving article 1 of the bioethics bill as it stood. _(read by the free session judge)_
- `an-15-2824` 2020-07-29 l'amendement n° 2176 de M. Touraine à l'article premier du projet de loi relatif à la bioéthique (deuxième lec [amendment]: An amendment, an article or one point ('l'amendement n° 2176 de M. Touraine à l'article premier du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does
  - Meaning: **Pour** = voting Yes would have adopted amendment 2176 to article 1 of the bioethics bill on second reading; the record does not say what it changed; **Contre** = voting No rejected amendment 2176, leaving article 1 of the bioethics bill as it stood. _(read by the free session judge)_
- `an-15-2823` 2020-07-29 l'amendement n° 488 de Mme Battistel à l'article premier du projet de loi relatif à la bioéthique (deuxième le [amendment]: An amendment, an article or one point ('l'amendement n° 488 de Mme Battistel à l'article premier du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store doe
  - Meaning: **Pour** = voting Yes would have adopted amendment 488 to article 1 of the bioethics bill on second reading; the record does not say what it changed; **Contre** = voting No rejected amendment 488, leaving article 1 of the bioethics bill as it stood. _(read by the free session judge)_
- `an-15-2822` 2020-07-29 l'amendement n° 492 de M. Saulignac à l'article premier du projet de loi relatif à la bioéthique (deuxième lec [amendment]: An amendment, an article or one point ('l'amendement n° 492 de M. Saulignac à l'article premier du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does
  - Meaning: **Pour** = voting Yes would have adopted amendment 492 to article 1 of the bioethics bill on second reading; the record does not say what it changed; **Contre** = voting No rejected amendment 492, leaving article 1 of the bioethics bill as it stood. _(read by the free session judge)_
- `an-15-2821` 2020-07-28 l'amendement n° 172 de Mme Ménard et les amendements identiques suivants à l'article premier du projet de loi  [amendment]: An amendment, an article or one point ('l'amendement n° 172 de Mme Ménard et les amendements identiques suivants à l'article premier du projet de loi relatif à '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote was to adopt amendment 172, tabled by Mme Ménard, and its identical follow-ups, changing article one of the French bioethics bill; **Contre** = a No vote was to reject amendment 172 and its identical follow-ups, leaving article one of the French bioethics bill as it stood. _(read by the free session judge)_
- `an-15-2820` 2020-07-28 l'amendement de suppression n° 27 de M. Breton et les amendements identiques suivants à l'article premier du p [amendment]: An amendment, an article or one point ('l'amendement de suppression n° 27 de M. Breton et les amendements identiques suivants à l'article premier du projet de l'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote was to adopt amendment 27, tabled by M. Breton, to delete provisions in article one of the French bioethics bill, with its identical follow-ups; **Contre** = a No vote was to reject amendment 27 and its identical follow-ups, keeping the provisions in article one of the French bioethics bill. _(read by the free session judge)_
- `an-15-2819` 2020-07-28 l'amendement n° 339 de Mme Genevard et les amendements identiques suivants à l'article premier A du projet de  [amendment]: An amendment, an article or one point ('l'amendement n° 339 de Mme Genevard et les amendements identiques suivants à l'article premier A du projet de loi relati'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote was to adopt amendment 339, tabled by Mme Genevard, and its identical follow-up, changing article 1A of the French bioethics bill; **Contre** = a No vote was to reject amendment 339 and its identical follow-up, leaving article 1A of the French bioethics bill as it stood. _(read by the free session judge)_
- `an-15-2818` 2020-07-28 l'amendement n° 1398 de M. Le Fur à l'article premier A du projet de loi relatif à la bioéthique (deuxième lec [amendment]: An amendment, an article or one point ('l'amendement n° 1398 de M. Le Fur à l'article premier A du projet de loi relatif à la bioéthique (deuxième lecture).'): which side is ours depends on its text, which the store does
  - Meaning: **Pour** = a Yes vote was to adopt amendment 1398, tabled by M. Le Fur, to article 1A of the French bioethics bill; **Contre** = a No vote was to reject amendment 1398, leaving article 1A of the French bioethics bill as it stood. _(read by the free session judge)_
- `senat-2019-109` 2020-05-28 sur l'amendement n° 210 rectifié, présenté par Mme Laurence Cohen et les membres du groupe communiste républic [amendment]: An amendment, an article or one point ('sur l'amendement n° 210 rectifié, présenté par Mme Laurence Cohen et les membres du groupe communiste républicain citoye'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 210 to the text “sur l'amendement n° 210 rectifié, présenté par Mme Laurence Cohen et les membres du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-108` 2020-05-28 sur l'amendement n° 58 rectifié bis, présenté par Mme Laurence Rossignol et les membres du groupe socialiste e [amendment]: An amendment, an article or one point ('sur l'amendement n° 58 rectifié bis, présenté par Mme Laurence Rossignol et les membres du groupe socialiste et républic'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 58 to the text “sur l'amendement n° 58 rectifié bis, présenté par Mme Laurence Rossignol et les membres…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-2742` 2020-05-13 l'ensemble de la proposition de loi visant à lutter contre les contenus haineux sur internet (lecture définiti [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37327: CitizenGO's position on 'Lutte contre la haine sur internet' needs a human reading. Add a `bill_directions` line or write
  - Meaning: **Pour** = voting Yes adopted the bill to tackle hateful online content as a whole at its final reading; **Contre** = voting No rejected the bill to tackle hateful online content as a whole at its final reading. _(read by the free session judge)_
- `senat-2019-89` 2020-02-04 sur l'ensemble du projet de loi, adopté par l'Assemblée nationale, relatif à la bioéthique [final]: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'sur l'ensemble du projet de loi, adopté par l'Assemblée nationale, relatif à la bioéthique' needs a 
  - Meaning: **Pour** = to pass the text “sur l'ensemble du projet de loi, adopté par l'Assemblée nationale, relatif à la bioéthique” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- `senat-2019-88` 2020-01-29 sur l'amendement n° 92 rectifié ter, présenté par M. Guillaume Chevrollier et plusieurs de ses collègues, à l' [amendment]: An amendment, an article or one point ('sur l'amendement n° 92 rectifié ter, présenté par M. Guillaume Chevrollier et plusieurs de ses collègues, à l'article 21'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 92 to the text “sur l'amendement n° 92 rectifié ter, présenté par M. Guillaume Chevrollier et plusieurs…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-87` 2020-01-29 sur l'amendement n° 91 rectifié ter, présenté par M. Guillaume Chevrollier et plusieurs de ses collègues, à l' [amendment]: An amendment, an article or one point ('sur l'amendement n° 91 rectifié ter, présenté par M. Guillaume Chevrollier et plusieurs de ses collègues, à l'article 20'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 91 to the text “sur l'amendement n° 91 rectifié ter, présenté par M. Guillaume Chevrollier et plusieurs…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-86` 2020-01-28 sur les amendements identiques n° 68 rectifié, présenté par M. Jean-Marie Mizzon et plusieurs de ses collègues [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 68 rectifié, présenté par M. Jean-Marie Mizzon et plusieurs de ses collègues, n° 100 r'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 68 to the text “sur les amendements identiques n° 68 rectifié, présenté par M. Jean-Marie Mizzon et…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-85` 2020-01-28 sur l'amendement n° 296, présenté par le Gouvernement, à l'article 15 du projet de loi, adopté par l'Assemblée [amendment]: An amendment, an article or one point ('sur l'amendement n° 296, présenté par le Gouvernement, à l'article 15 du projet de loi, adopté par l'Assemblée nationale'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 296 to the text “sur l'amendement n° 296, présenté par le Gouvernement, à l'article 15 du projet de loi…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-84` 2020-01-28 sur l'article 14 du projet de loi, adopté par l'Assemblée nationale, relatif à la bioéthique [amendment]: An amendment, an article or one point ('sur l'article 14 du projet de loi, adopté par l'Assemblée nationale, relatif à la bioéthique'): which side is ours depends on its text, which the store does not hold. Read it, then
  - Meaning: **Pour** = to adopt article 14 of the text “sur l'article 14 du projet de loi, adopté par l'Assemblée nationale, relatif à la…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-83` 2020-01-28 sur les amendements identiques n° 101 rectifié ter, présenté par Mme Chantal Deseyne et plusieurs de ses collè [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 101 rectifié ter, présenté par Mme Chantal Deseyne et plusieurs de ses collègues, n° 1'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 101 to the text “sur les amendements identiques n° 101 rectifié ter, présenté par Mme Chantal Deseyne et…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-82` 2020-01-28 sur l'amendement n° 214 rectifié, présenté par Mme Éliane Assassi et plusieurs de ses collègues, tendant à sup [amendment]: An amendment, an article or one point ('sur l'amendement n° 214 rectifié, présenté par Mme Éliane Assassi et plusieurs de ses collègues, tendant à supprimer l'a'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 214 to the text “sur l'amendement n° 214 rectifié, présenté par Mme Éliane Assassi et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-81` 2020-01-28 sur l'amendement n° 291, présenté par le Gouvernement, tendant à supprimer l'article 10 ter du projet de loi,  [amendment]: An amendment, an article or one point ('sur l'amendement n° 291, présenté par le Gouvernement, tendant à supprimer l'article 10 ter du projet de loi, adopté par'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 291 to the text “sur l'amendement n° 291, présenté par le Gouvernement, tendant à supprimer l'article 10…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-80` 2020-01-28 sur les amendements identiques n° 204 rectifié bis, présenté par Mme Eliane Assassi et plusieurs de ses collèg [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 204 rectifié bis, présenté par Mme Eliane Assassi et plusieurs de ses collègues, et n°'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 204 to the text “sur les amendements identiques n° 204 rectifié bis, présenté par Mme Eliane Assassi et…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-79` 2020-01-23 sur l'article 4 bis du projet de loi, adopté par l'Assemblée nationale, relatif à la bioéthique [amendment]: An amendment, an article or one point ('sur l'article 4 bis du projet de loi, adopté par l'Assemblée nationale, relatif à la bioéthique'): which side is ours depends on its text, which the store does not hold. Read it, t
  - Meaning: **Pour** = to adopt article 4 of the text “sur l'article 4 bis du projet de loi, adopté par l'Assemblée nationale, relatif à la…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-78` 2020-01-23 sur l'amendement n° 333, présenté par Mme Muriel Jourda au nom de la commission spéciale sur la bioéthique, à  [amendment]: An amendment, an article or one point ('sur l'amendement n° 333, présenté par Mme Muriel Jourda au nom de la commission spéciale sur la bioéthique, à l'article '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 333 to the text “sur l'amendement n° 333, présenté par Mme Muriel Jourda au nom de la commission spéciale…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-77` 2020-01-23 sur les amendements identiques n° 117 rectifié, présenté par Mme Véronique Guillotin et plusieurs de ses collè [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 117 rectifié, présenté par Mme Véronique Guillotin et plusieurs de ses collègues, et n'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 117 to the text “sur les amendements identiques n° 117 rectifié, présenté par Mme Véronique Guillotin et…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-76` 2020-01-23 sur l'amendement n° 301, présenté par le Gouvernement, à l'article 4 bis du projet de loi, adopté par l'Assemb [amendment]: An amendment, an article or one point ('sur l'amendement n° 301, présenté par le Gouvernement, à l'article 4 bis du projet de loi, adopté par l'Assemblée nation'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 301 to the text “sur l'amendement n° 301, présenté par le Gouvernement, à l'article 4 bis du projet de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-75` 2020-01-23 sur l'amendement n° 216 rectifié quater, présenté par Mme Marie-Pierre de la Gontrie et plusieurs de ses collè [amendment]: An amendment, an article or one point ('sur l'amendement n° 216 rectifié quater, présenté par Mme Marie-Pierre de la Gontrie et plusieurs de ses collègues, à l''): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 216 to the text “sur l'amendement n° 216 rectifié quater, présenté par Mme Marie-Pierre de la Gontrie et…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-74` 2020-01-23 sur l'amendement n° 104, présenté par Mme Esther Benbassa, à l'article 4 bis du projet de loi, adopté par l'As [amendment]: An amendment, an article or one point ('sur l'amendement n° 104, présenté par Mme Esther Benbassa, à l'article 4 bis du projet de loi, adopté par l'Assemblée na'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 104 to the text “sur l'amendement n° 104, présenté par Mme Esther Benbassa, à l'article 4 bis du projet de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-73` 2020-01-23 sur l'amendement n° 8 rectifié, présenté par M. Olivier Cadic et plusieurs de ses collègues, à l'article 4 bis [amendment]: An amendment, an article or one point ('sur l'amendement n° 8 rectifié, présenté par M. Olivier Cadic et plusieurs de ses collègues, à l'article 4 bis du projet'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 8 to the text “sur l'amendement n° 8 rectifié, présenté par M. Olivier Cadic et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-72` 2020-01-23 sur l'amendement n° 67 rectifié ter, présenté par Mme Sophie Primas et plusieurs de ses collègues, à l'article [amendment]: An amendment, an article or one point ('sur l'amendement n° 67 rectifié ter, présenté par Mme Sophie Primas et plusieurs de ses collègues, à l'article 4 du proj'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 67 to the text “sur l'amendement n° 67 rectifié ter, présenté par Mme Sophie Primas et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-71` 2020-01-23 sur l'article 2 du projet de loi, adopté par l'Assemblée nationale, relatif à la bioéthique [amendment]: An amendment, an article or one point ('sur l'article 2 du projet de loi, adopté par l'Assemblée nationale, relatif à la bioéthique'): which side is ours depends on its text, which the store does not hold. Read it, then 
  - Meaning: **Pour** = to adopt article 2 of the text “sur l'article 2 du projet de loi, adopté par l'Assemblée nationale, relatif à la…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-70` 2020-01-23 sur les amendements identiques n° 126 rectifié ter, présenté par M. Dominique de Legge et plusieurs de ses col [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 126 rectifié ter, présenté par M. Dominique de Legge et plusieurs de ses collègues, et'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 126 to the text “sur les amendements identiques n° 126 rectifié ter, présenté par M. Dominique de Legge et…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-69` 2020-01-22 sur l'article 1er du projet de loi, adopté par l'Assemblée nationale, relatif à la bioéthique [amendment]: An amendment, an article or one point ('sur l'article 1er du projet de loi, adopté par l'Assemblée nationale, relatif à la bioéthique'): which side is ours depends on its text, which the store does not hold. Read it, the
  - Meaning: **Pour** = to adopt article 1er of the text “sur l'article 1er du projet de loi, adopté par l'Assemblée nationale, relatif à la…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-68` 2020-01-22 sur les amendements identiques n° 115 rectifié, présenté par Mme Véronique Guillotin et plusieurs de ses collè [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 115 rectifié, présenté par Mme Véronique Guillotin et plusieurs de ses collègues, n° 2'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 115 to the text “sur les amendements identiques n° 115 rectifié, présenté par Mme Véronique Guillotin et…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-67` 2020-01-21 sur l'amendement n° 41 rectifié ter, présenté par M. Guillaume Chevrollier et plusieurs de ses collègues, à l' [amendment]: An amendment, an article or one point ('sur l'amendement n° 41 rectifié ter, présenté par M. Guillaume Chevrollier et plusieurs de ses collègues, à l'article 1e'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 41 to the text “sur l'amendement n° 41 rectifié ter, présenté par M. Guillaume Chevrollier et plusieurs…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-66` 2020-01-21 sur les amendements identiques n° 4, présenté par M. Michel Amiel, n° 42 rectifié quinquies, présenté par Mme  [amendment]: An amendment, an article or one point ('sur les amendements identiques n° 4, présenté par M. Michel Amiel, n° 42 rectifié quinquies, présenté par Mme Anne Chain'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 4 to the text “sur les amendements identiques n° 4, présenté par M. Michel Amiel, n° 42 rectifié…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-2421` 2020-01-21 l'amendement n° 38 de M. Le Fur à l'article premier de la proposition de loi visant à lutter contre les conten [amendment]: An amendment, an article or one point ('l'amendement n° 38 de M. Le Fur à l'article premier de la proposition de loi visant à lutter contre les contenus haineux'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Yes supported Le Fur's amendment 38 to Article 1 of the bill on hateful content online; **Contre** = voting No rejected amendment 38, so Article 1 of the online hate bill stayed as it stood. _(read by the free session judge)_
- `senat-2019-19` 2019-10-29 sur l'ensemble de la proposition de loi tendant à assurer la neutralité religieuse des personnes concourant au [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37850: CitizenGO's position on 'Service public de l'éducation et neutralité religieuse' needs a human reading. Add a `bill_direc
  - Meaning: **Pour** = to pass the text “Service public de l'éducation et neutralité religieuse” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- `senat-2019-18` 2019-10-29 sur l'article 1er de la proposition de loi tendant à assurer la neutralité religieuse des personnes concourant [amendment]: An amendment, an article or one point ('sur l'article 1er de la proposition de loi tendant à assurer la neutralité religieuse des personnes concourant au servic'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt article 1er of the text “Service public de l'éducation et neutralité religieuse”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2019-17` 2019-10-29 sur l'amendement n° 10, présenté par M. Jacques-Bernard Magner et les membres du groupe socialiste et républic [amendment]: An amendment, an article or one point ('sur l'amendement n° 10, présenté par M. Jacques-Bernard Magner et les membres du groupe socialiste et républicain, tenda'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 10 to the text “Service public de l'éducation et neutralité religieuse”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-2146` 2019-10-15 l'ensemble du projet de loi relatif à la bioéthique (première lecture). [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L15N37672: CitizenGO's position on 'Bioéthique' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Pour** = voting Pour meant approving the whole bioethics bill at its first reading in the National Assembly; **Contre** = voting Contre meant opposing approval of the whole bioethics bill at its first reading. _(read by the free session judge)_
- `an-15-2139` 2019-10-09 l'amendement de suppression n° 1 du Gouvernement à l'article 4 bis du projet de loi relatif à la bioéthique (s [amendment]: An amendment, an article or one point ('l'amendement de suppression n° 1 du Gouvernement à l'article 4 bis du projet de loi relatif à la bioéthique (seconde dél'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = yes approved the government's amendment deleting a provision of article 4 bis of the bioethics bill, in second deliberation; **Contre** = no voted against deleting that provision from article 4 bis of the bioethics bill, in second deliberation. _(read by the free session judge)_
- `an-15-2138` 2019-10-09 l'article 29 A du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'article 29 A du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = yes voted to approve article 29 A of the bioethics bill at first reading; **Contre** = no voted against approving article 29 A of the bioethics bill at first reading. _(read by the free session judge)_
- `an-15-2137` 2019-10-09 l'amendement n° 1355 de M. Philippe Vigier à l'article 29 A du projet de loi relatif à la bioéthique (première [amendment]: An amendment, an article or one point ('l'amendement n° 1355 de M. Philippe Vigier à l'article 29 A du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Pour meant adopting Vigier's amendment 1355 to article 29 A of the bioethics bill; **Contre** = voting Contre meant rejecting Vigier's amendment 1355, so article 29 A of the bioethics bill stayed as drafted. _(read by the free session judge)_
- `an-15-2136` 2019-10-08 l'amendement n° 2334 de M. Gérard après l'article 21 du projet de loi relatif à la bioéthique (première lectur [amendment]: An amendment, an article or one point ('l'amendement n° 2334 de M. Gérard après l'article 21 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does no
  - Meaning: **Pour** = yes approved M. Gérard's amendment 2334, inserting a provision after article 21 of the bioethics bill; **Contre** = no voted against M. Gérard's amendment 2334, which inserts a provision after article 21 of the bioethics bill. _(read by the free session judge)_
- `an-15-2135` 2019-10-08 l'amendement n° 2427 de Mme Obono et l'amendement identique suivant après l'article 21 du projet de loi relati [amendment]: An amendment, an article or one point ('l'amendement n° 2427 de Mme Obono et l'amendement identique suivant après l'article 21 du projet de loi relatif à la bio'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = yes backed Mme Obono's amendment 2427 and the identical amendment that follows, inserting provisions after article 21; they were not adopted; **Contre** = no opposed Mme Obono's amendment 2427 and the identical amendment that follows, which would insert provisions after article 21. _(read by the free session judge)_
- `an-15-2134` 2019-10-08 l'amendement n° 2423 de M. Lachaud après l'article 21 du projet de loi relatif à la bioéthique (première lectu [amendment]: An amendment, an article or one point ('l'amendement n° 2423 de M. Lachaud après l'article 21 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does n
  - Meaning: **Pour** = yes backed M. Lachaud's amendment 2423, inserting a provision after article 21 of the bioethics bill; it was not adopted; **Contre** = no opposed M. Lachaud's amendment 2423 to insert a provision after article 21 of the bioethics bill. _(read by the free session judge)_
- `an-15-2133` 2019-10-08 l'amendement n° 1827 de Mme Battistel à l'article 21 du projet de loi relatif à la bioéthique (première lectur [amendment]: An amendment, an article or one point ('l'amendement n° 1827 de Mme Battistel à l'article 21 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does no
  - Meaning: **Pour** = yes backed Mme Battistel's amendment 1827 to article 21 of the bioethics bill; the amendment was not adopted; **Contre** = no opposed Mme Battistel's amendment 1827 to article 21 of the bioethics bill, so the article stayed as drafted. _(read by the free session judge)_
- `an-15-2132` 2019-10-08 l'article 20 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'article 20 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = yes voted to approve article 20 of the bioethics bill at first reading; **Contre** = no voted against approving article 20 of the bioethics bill at first reading. _(read by the free session judge)_
- `an-15-2129` 2019-10-07 l'amendement n° 1812 de M. Saulignac après l'article 19 du projet de loi relatif à la bioéthique (première lec [amendment]: An amendment, an article or one point ('l'amendement n° 1812 de M. Saulignac après l'article 19 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does
  - Meaning: **Pour** = yes backed M. Saulignac's amendment 1812, inserting a provision after article 19 of the bioethics bill; it was not adopted; **Contre** = no opposed M. Saulignac's amendment 1812 to insert a provision after article 19 of the bioethics bill. _(read by the free session judge)_
- `an-15-2128` 2019-10-07 l'amendement n° 781 de M. Berta et les amendements identiques suivants après l'article 19 du projet de loi rel [amendment]: An amendment, an article or one point ('l'amendement n° 781 de M. Berta et les amendements identiques suivants après l'article 19 du projet de loi relatif à la '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = yes backed M. Berta's amendment 781 and the identical amendments that follow, inserting provisions after article 19; they were not adopted; **Contre** = no opposed M. Berta's amendment 781 and the identical amendments that follow, which would insert provisions after article 19. _(read by the free session judge)_
- `an-15-2127` 2019-10-04 l'amendement n° 1080 de Mme Brunet après l'article 19 du projet de loi relatif à la bioéthique (première lectu [amendment]: An amendment, an article or one point ('l'amendement n° 1080 de Mme Brunet après l'article 19 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does n
  - Meaning: **Pour** = yes backed Mme Brunet's amendment 1080, inserting a provision after article 19 of the bioethics bill; it was not adopted; **Contre** = no opposed Mme Brunet's amendment 1080 to insert a provision after article 19 of the bioethics bill. _(read by the free session judge)_
- `an-15-2126` 2019-10-04 l'article 16 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'article 16 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = yes voted to approve article 16 of the bioethics bill at first reading; **Contre** = no voted against approving article 16 of the bioethics bill at first reading. _(read by the free session judge)_
- `an-15-2125` 2019-10-04 l'article 14 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'article 14 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = yes voted to approve article 14 of the bioethics bill at first reading; **Contre** = no voted against approving article 14 of the bioethics bill at first reading. _(read by the free session judge)_
- `an-15-2124` 2019-10-04 l'amendement n° 256 de M. Breton et les amendements identiques suivants à l'article 14 du projet de loi relati [amendment]: An amendment, an article or one point ('l'amendement n° 256 de M. Breton et les amendements identiques suivants à l'article 14 du projet de loi relatif à la bio'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = yes backed M. Breton's amendment 256 and the identical amendments that follow, to article 14 of the bioethics bill; they were not adopted; **Contre** = no opposed M. Breton's amendment 256 and the identical amendments that follow, to article 14 of the bioethics bill. _(read by the free session judge)_
- `an-15-2123` 2019-10-04 l'amendement n° 2347 de M. Bazin à l'article 14 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'amendement n° 2347 de M. Bazin à l'article 14 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not hol
  - Meaning: **Pour** = yes backed M. Bazin's amendment 2347 to article 14 of the bioethics bill; it was not adopted; **Contre** = no opposed M. Bazin's amendment 2347 to article 14 of the bioethics bill. _(read by the free session judge)_
- `an-15-2122` 2019-10-04 l'amendement n° 257 de M. Breton et les amendements identiques suivants à l'article 14 du projet de loi relati [amendment]: An amendment, an article or one point ('l'amendement n° 257 de M. Breton et les amendements identiques suivants à l'article 14 du projet de loi relatif à la bio'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = yes backed M. Breton's amendment 257 and the identical amendments that follow, to article 14 of the bioethics bill; they were not adopted; **Contre** = no opposed M. Breton's amendment 257 and the identical amendments that follow, to article 14 of the bioethics bill. _(read by the free session judge)_
- `an-15-2121` 2019-10-04 l'amendement n° 2332 de M. Chiche à l'article 14 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'amendement n° 2332 de M. Chiche à l'article 14 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not ho
  - Meaning: **Pour** = yes approved M. Chiche's amendment 2332 to article 14 of the bioethics bill; **Contre** = no voted against M. Chiche's amendment 2332 to article 14 of the bioethics bill. _(read by the free session judge)_
- `an-15-2120` 2019-10-04 l'article 11 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'article 11 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = yes voted to approve article 11 of the bioethics bill at first reading; **Contre** = no voted against approving article 11 of the bioethics bill at first reading. _(read by the free session judge)_
- `an-15-2119` 2019-10-04 l'amendement n° 1844 de M. Bazin après l'article 10 du projet de loi relatif à la bioéthique (première lecture [amendment]: An amendment, an article or one point ('l'amendement n° 1844 de M. Bazin après l'article 10 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not
  - Meaning: **Pour** = yes backed M. Bazin's amendment 1844, inserting a provision after article 10 of the bioethics bill; it was not adopted; **Contre** = no opposed M. Bazin's amendment 1844 to insert a provision after article 10 of the bioethics bill. _(read by the free session judge)_
- `an-15-2118` 2019-10-04 l'amendement n° 2537 de Mme de Vaucouleurs après l'article 10 du projet de loi relatif à la bioéthique (premiè [amendment]: An amendment, an article or one point ('l'amendement n° 2537 de Mme de Vaucouleurs après l'article 10 du projet de loi relatif à la bioéthique (première lecture'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = yes backed Mme de Vaucouleurs's amendment 2537, inserting a provision after article 10 of the bioethics bill; it was not adopted; **Contre** = no opposed Mme de Vaucouleurs's amendment 2537 to insert a provision after article 10 of the bioethics bill. _(read by the free session judge)_
- `an-15-2117` 2019-10-04 l'amendement n° 2583 de M. Brindeau à l'article 10 du projet de loi relatif à la bioéthique (première lecture) [amendment]: An amendment, an article or one point ('l'amendement n° 2583 de M. Brindeau à l'article 10 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not 
  - Meaning: **Pour** = yes approved M. Brindeau's amendment 2583 to article 10 of the bioethics bill; **Contre** = no voted against M. Brindeau's amendment 2583 to article 10 of the bioethics bill. _(read by the free session judge)_
- `an-15-2116` 2019-10-04 l'amendement n° 1653 de M. Berta après l'article 9 du projet de loi relatif à la bioéthique (première lecture) [amendment]: An amendment, an article or one point ('l'amendement n° 1653 de M. Berta après l'article 9 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not 
  - Meaning: **Pour** = yes backed M. Berta's amendment 1653, inserting a provision after article 9 of the bioethics bill; it was not adopted; **Contre** = no opposed M. Berta's amendment 1653 to insert a provision after article 9 of the bioethics bill. _(read by the free session judge)_
- `an-15-2115` 2019-10-04 l'article 8 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'article 8 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = yes voted to approve article 8 of the bioethics bill at first reading; **Contre** = no voted against approving article 8 of the bioethics bill at first reading. _(read by the free session judge)_
- `an-15-2114` 2019-10-04 l'amendement n° 1826 de Mme Battistel après l'article 6 du projet de loi relatif à la bioéthique (première lec [amendment]: An amendment, an article or one point ('l'amendement n° 1826 de Mme Battistel après l'article 6 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does
  - Meaning: **Pour** = yes backed Mme Battistel's amendment 1826, inserting a provision after article 6 of the bioethics bill; it was not adopted; **Contre** = no opposed Mme Battistel's amendment 1826 to insert a provision after article 6 of the bioethics bill. _(read by the free session judge)_
- `an-15-2113` 2019-10-03 l'article 4 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'article 4 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = voting Pour meant voting to adopt article 4 of the bioethics bill; **Contre** = voting Contre meant voting against adopting article 4 of the bioethics bill. _(read by the free session judge)_
- `an-15-2112` 2019-10-03 l'amendement n° 2345 de Mme Obono à l'article 4 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'amendement n° 2345 de Mme Obono à l'article 4 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not hol
  - Meaning: **Pour** = voting Pour meant backing amendment 2345 by Mme Obono to article 4 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 2345 by Mme Obono to article 4 of the bioethics bill, keeping the article unchanged. _(read by the free session judge)_
- `an-15-2111` 2019-10-03 l'amendement n° 1810 de M. Saulignac à l'article 4 du projet de loi relatif à la bioéthique (première lecture) [amendment]: An amendment, an article or one point ('l'amendement n° 1810 de M. Saulignac à l'article 4 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not 
  - Meaning: **Pour** = voting Pour meant backing amendment 1810 by M. Saulignac to article 4 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 1810 by M. Saulignac to article 4 of the bioethics bill, keeping the article unchanged. _(read by the free session judge)_
- `an-15-2110` 2019-10-03 l'amendement n° 2457 de Mme Dubost à l'article 4 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'amendement n° 2457 de Mme Dubost à l'article 4 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not ho
  - Meaning: **Pour** = voting Pour meant backing amendment 2457 by Mme Dubost to article 4 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 2457 by Mme Dubost to article 4 of the bioethics bill, keeping the article unchanged. _(read by the free session judge)_
- `an-15-2109` 2019-10-03 l'amendement n° 2026 de M. Saulignac à l'article 4 du projet de loi relatif à la bioéthique (première lecture) [amendment]: An amendment, an article or one point ('l'amendement n° 2026 de M. Saulignac à l'article 4 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not 
  - Meaning: **Pour** = voting Pour meant backing amendment 2026 by M. Saulignac to article 4 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 2026 by M. Saulignac to article 4 of the bioethics bill, keeping the article unchanged. _(read by the free session judge)_
- `an-15-2108` 2019-10-02 l'article 3 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'article 3 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = voting Pour meant voting to adopt article 3 of the bioethics bill; **Contre** = voting Contre meant voting against adopting article 3 of the bioethics bill. _(read by the free session judge)_
- `an-15-2107` 2019-10-02 l'amendement n° 2449 de Mme Dubost à l'article 3 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'amendement n° 2449 de Mme Dubost à l'article 3 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not ho
  - Meaning: **Pour** = voting Pour meant backing amendment 2449 by Mme Dubost to article 3 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 2449 by Mme Dubost to article 3 of the bioethics bill, keeping the article unchanged. _(read by the free session judge)_
- `an-15-2106` 2019-10-02 l'amendement n° 2322 de M. Lachaud à l'article 3 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'amendement n° 2322 de M. Lachaud à l'article 3 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not ho
  - Meaning: **Pour** = voting Pour meant backing amendment 2322 by M. Lachaud to article 3 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 2322 by M. Lachaud to article 3 of the bioethics bill, keeping the article unchanged. _(read by the free session judge)_
- `an-15-2105` 2019-10-01 l'amendement n° 80 de M. Breton et les amendements identiques suivants à l'article 3 du projet de loi relatif  [amendment]: An amendment, an article or one point ('l'amendement n° 80 de M. Breton et les amendements identiques suivants à l'article 3 du projet de loi relatif à la bioét'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Pour meant backing amendment 80 by M. Breton and the identical amendments that follow, to article 3 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 80 by M. Breton and the identical amendments that follow, to article 3 of the bioethics bill. _(read by the free session judge)_
- `an-15-2104` 2019-10-01 l'amendement n° 2580 de M. Brindeau à l'article 3 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'amendement n° 2580 de M. Brindeau à l'article 3 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not h
  - Meaning: **Pour** = voting Pour meant backing amendment 2580 by M. Brindeau to article 3 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 2580 by M. Brindeau to article 3 of the bioethics bill, keeping the article unchanged. _(read by the free session judge)_
- `an-15-2103` 2019-09-27 l'amendement n° 2559 (rect.) de Mme Firmin Le Bodo après l'article 2 du projet de loi relatif à la bioéthique  [amendment]: An amendment, an article or one point ('l'amendement n° 2559 (rect.) de Mme Firmin Le Bodo après l'article 2 du projet de loi relatif à la bioéthique (première '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Pour meant backing amendment 2559, as rectified, by Mme Firmin Le Bodo, to add a provision after article 2 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 2559, as rectified, by Mme Firmin Le Bodo, to add a provision after article 2 of the bioethics bill. _(read by the free session judge)_
- `an-15-2102` 2019-09-27 l'amendement n° 2231 de M. Touraine après l'article 2 du projet de loi relatif à la bioéthique (première lectu [amendment]: An amendment, an article or one point ('l'amendement n° 2231 de M. Touraine après l'article 2 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does n
  - Meaning: **Pour** = voting Pour meant backing amendment 2231 by M. Touraine to add a provision after article 2 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 2231 by M. Touraine to add a provision after article 2 of the bioethics bill. _(read by the free session judge)_
- `an-15-2101` 2019-09-27 l'article 2 du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'article 2 du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Pour** = voting Pour meant voting to adopt article 2 of the bioethics bill; **Contre** = voting Contre meant voting against adopting article 2 of the bioethics bill. _(read by the free session judge)_
- `an-15-2100` 2019-09-27 l'amendement n° 779 de Mme Lorho et les amendements identiques suivants à l'article 2 du projet de loi relatif [amendment]: An amendment, an article or one point ('l'amendement n° 779 de Mme Lorho et les amendements identiques suivants à l'article 2 du projet de loi relatif à la bioé'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Pour meant backing amendment 779 by Mme Lorho and the identical amendments that follow, to article 2 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 779 by Mme Lorho and the identical amendments that follow, to article 2 of the bioethics bill. _(read by the free session judge)_
- `an-15-2099` 2019-09-27 l'amendement n° 2472 de Mme Autain et l'amendement identique suivant à l'article 2 du projet de loi relatif à  [amendment]: An amendment, an article or one point ('l'amendement n° 2472 de Mme Autain et l'amendement identique suivant à l'article 2 du projet de loi relatif à la bioéthi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Pour meant backing amendment 2472 by Mme Autain and the identical amendment that follows, to article 2 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 2472 by Mme Autain and the identical amendment that follows, to article 2 of the bioethics bill. _(read by the free session judge)_
- `an-15-2098` 2019-09-27 l'article premier du projet de loi relatif à la bioéthique (première lecture). [amendment]: An amendment, an article or one point ('l'article premier du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay
  - Meaning: **Pour** = voting Pour meant voting to adopt article 1 of the bioethics bill; **Contre** = voting Contre meant voting against adopting article 1 of the bioethics bill. _(read by the free session judge)_
- `an-15-2097` 2019-09-27 l'amendement n° 76 de Mme Bonnivard et les amendements identiques suivants à l'article premier du projet de lo [amendment]: An amendment, an article or one point ('l'amendement n° 76 de Mme Bonnivard et les amendements identiques suivants à l'article premier du projet de loi relatif '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Pour meant backing amendment 76 by Mme Bonnivard and the identical amendments that follow, to article 1 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 76 by Mme Bonnivard and the identical amendments that follow, to article 1 of the bioethics bill. _(read by the free session judge)_
- `an-15-2096` 2019-09-26 l'amendement n° 1048 de Mme Brunet et l'amendement identique suivant à l'article premier du projet de loi rela [amendment]: An amendment, an article or one point ('l'amendement n° 1048 de Mme Brunet et l'amendement identique suivant à l'article premier du projet de loi relatif à la b'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting for meant backing amendment 1048, and the identical amendment after it, to article 1 of the bioethics bill; **Contre** = voting against kept article 1 of the bioethics bill as it stood, without amendment 1048 or the identical amendment after it. _(read by the free session judge)_
- `an-15-2095` 2019-09-26 l'amendement n° 2087 de Mme Vanceunebrock-Mialon à l'article premier du projet de loi relatif à la bioéthique  [amendment]: An amendment, an article or one point ('l'amendement n° 2087 de Mme Vanceunebrock-Mialon à l'article premier du projet de loi relatif à la bioéthique (première '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting for meant backing amendment 2087 to article 1 of the bioethics bill, which would have changed that article's text; **Contre** = voting against kept article 1 of the bioethics bill as it stood, without amendment 2087. _(read by the free session judge)_
- `an-15-2094` 2019-09-26 l'amendement n° 2143 de M. Gérard et l'amendement identique suivant à l'article premier du projet de loi relat [amendment]: An amendment, an article or one point ('l'amendement n° 2143 de M. Gérard et l'amendement identique suivant à l'article premier du projet de loi relatif à la bi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting for meant backing amendment 2143, and the identical amendment after it, to article 1 of the bioethics bill; **Contre** = voting against kept article 1 of the bioethics bill as it stood, without amendment 2143 or the identical amendment after it. _(read by the free session judge)_
- `an-15-2093` 2019-09-26 l'amendement n° 2146 de M. Gérard à l'article premier du projet de loi relatif à la bioéthique (première lectu [amendment]: An amendment, an article or one point ('l'amendement n° 2146 de M. Gérard à l'article premier du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does n
  - Meaning: **Pour** = voting for meant backing amendment 2146 to article 1 of the bioethics bill, which would have changed that article's text; **Contre** = voting against kept article 1 of the bioethics bill as it stood, without amendment 2146. _(read by the free session judge)_
- `an-15-2092` 2019-09-26 l'amendement n° 2220 (rect.) de M. Touraine à l'article premier du projet de loi relatif à la bioéthique (prem [amendment]: An amendment, an article or one point ('l'amendement n° 2220 (rect.) de M. Touraine à l'article premier du projet de loi relatif à la bioéthique (première lectu'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting for meant backing amendment 2220 to article 1 of the bioethics bill, which would have changed that article's text; **Contre** = voting against kept article 1 of the bioethics bill as it stood, without amendment 2220. _(read by the free session judge)_
- `an-15-2091` 2019-09-26 l'amendement n° 2129 de M. Gérard à l'article premier du projet de loi relatif à la bioéthique (première lectu [amendment]: An amendment, an article or one point ('l'amendement n° 2129 de M. Gérard à l'article premier du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does n
  - Meaning: **Pour** = voting for meant backing amendment 2129 to article 1 of the bioethics bill, which would have changed that article's text; **Contre** = voting against kept article 1 of the bioethics bill as it stood, without amendment 2129. _(read by the free session judge)_
- `an-15-2090` 2019-09-26 l'amendement n° 2088 de Mme Vanceunebrock-Mialon à l'article premier du projet de loi relatif à la bioéthique  [amendment]: An amendment, an article or one point ('l'amendement n° 2088 de Mme Vanceunebrock-Mialon à l'article premier du projet de loi relatif à la bioéthique (première '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting for meant backing amendment 2088 to article 1 of the bioethics bill, which would have changed that article's text; **Contre** = voting against kept article 1 of the bioethics bill as it stood, without amendment 2088. _(read by the free session judge)_
- `an-15-2089` 2019-09-26 l'amendement n° 1460 de Mme Trastour-Isnart à l'article premier du projet de loi relatif à la bioéthique (prem [amendment]: An amendment, an article or one point ('l'amendement n° 1460 de Mme Trastour-Isnart à l'article premier du projet de loi relatif à la bioéthique (première lectu'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting for meant backing amendment 1460 to article 1 of the bioethics bill, which would have changed that article's text; **Contre** = voting against kept article 1 of the bioethics bill as it stood, without amendment 1460. _(read by the free session judge)_
- `an-15-2088` 2019-09-26 l'amendement n° 2218 de M. Touraine à l'article premier du projet de loi relatif à la bioéthique (première lec [amendment]: An amendment, an article or one point ('l'amendement n° 2218 de M. Touraine à l'article premier du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does
  - Meaning: **Pour** = voting for meant backing amendment 2218 to article 1 of the bioethics bill, which would have changed that article's text; **Contre** = voting against kept article 1 of the bioethics bill as it stood, without amendment 2218. _(read by the free session judge)_
- `an-15-2087` 2019-09-26 l'amendement n° 1711 (rect.) de M. Naegelen à l'article premier du projet de loi relatif à la bioéthique (prem [amendment]: An amendment, an article or one point ('l'amendement n° 1711 (rect.) de M. Naegelen à l'article premier du projet de loi relatif à la bioéthique (première lectu'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting for meant backing amendment 1711 to article 1 of the bioethics bill, which would have changed that article's text; **Contre** = voting against kept article 1 of the bioethics bill as it stood, without amendment 1711. _(read by the free session judge)_
- `an-15-2086` 2019-09-26 l'amendement n° 1724 de M. Saulignac à l'article premier du projet de loi relatif à la bioéthique (première le [amendment]: An amendment, an article or one point ('l'amendement n° 1724 de M. Saulignac à l'article premier du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store doe
  - Meaning: **Pour** = voting Pour meant backing amendment 1724 by M. Saulignac to article 1 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 1724 by M. Saulignac to article 1 of the bioethics bill, keeping the article unchanged. _(read by the free session judge)_
- `an-15-2085` 2019-09-26 l'amendement n° 1725 de M. Saulignac à l'article premier du projet de loi relatif à la bioéthique (première le [amendment]: An amendment, an article or one point ('l'amendement n° 1725 de M. Saulignac à l'article premier du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store doe
  - Meaning: **Pour** = voting Pour meant backing amendment 1725 by M. Saulignac to article 1 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 1725 by M. Saulignac to article 1 of the bioethics bill, keeping the article unchanged. _(read by the free session judge)_
- `an-15-2084` 2019-09-26 l'amendement n° 2186 de M. Gérard et l'amendement identique suivant à l'article premier du projet de loi relat [amendment]: An amendment, an article or one point ('l'amendement n° 2186 de M. Gérard et l'amendement identique suivant à l'article premier du projet de loi relatif à la bi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Pour meant backing amendment 2186 by M. Gérard and the identical amendment that follows, to article 1 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 2186 by M. Gérard and the identical amendment that follows, to article 1 of the bioethics bill. _(read by the free session judge)_
- `an-15-2083` 2019-09-26 l'amendement n° 2277 de M. Coquerel à l'article premier du projet de loi relatif à la bioéthique (première lec [amendment]: An amendment, an article or one point ('l'amendement n° 2277 de M. Coquerel à l'article premier du projet de loi relatif à la bioéthique (première lecture).'): which side is ours depends on its text, which the store does
  - Meaning: **Pour** = voting Pour meant backing amendment 2277 by M. Coquerel to article 1 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 2277 by M. Coquerel to article 1 of the bioethics bill, keeping the article unchanged. _(read by the free session judge)_
- `an-15-2082` 2019-09-26 l'amendement n° 1153 de M. Favennec-Becot et les amendements identiques suivants à l'article premier du projet [amendment]: An amendment, an article or one point ('l'amendement n° 1153 de M. Favennec-Becot et les amendements identiques suivants à l'article premier du projet de loi re'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting Pour meant backing amendment 1153 by M. Favennec-Becot and the identical amendments that follow, to article 1 of the bioethics bill; **Contre** = voting Contre meant opposing amendment 1153 by M. Favennec-Becot and the identical amendments that follow, to article 1 of the bioethics bill. _(read by the free session judge)_
- `an-15-2081` 2019-09-25 l'amendement n° 15 de M. Breton et les amendements identiques suivants à l'article premier du projet de loi re [amendment]: An amendment, an article or one point ('l'amendement n° 15 de M. Breton et les amendements identiques suivants à l'article premier du projet de loi relatif à la'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting for meant backing amendment 15, and the identical amendments following it, to article 1 of the bioethics bill; **Contre** = voting against kept article 1 of the bioethics bill as it stood, without amendment 15 or the identical amendments following it. _(read by the free session judge)_
- `an-15-2080` 2019-09-24 la motion de rejet préalable, déposée par Mme Emmanuelle Ménard, du projet de loi relatif à la bioéthique (pre [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for DLR5L15N37672: CitizenGO's position on 'Bioéthique' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Pour** = a Yes vote backed Mme Ménard's motion to reject the bioethics bill outright before debate, so it would not proceed; **Contre** = a No vote opposed rejecting the bioethics bill outright, so it went on to be debated. _(read by the free session judge)_
- `an-15-2048` 2019-07-16 l'amendement n° 51 de Mme Tabarot à l'article 3 du projet de loi relatif à la création de l'Agence nationale d [amendment]: An amendment, an article or one point ('l'amendement n° 51 de Mme Tabarot à l'article 3 du projet de loi relatif à la création de l'Agence nationale du sport et'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 51 to the text “Agence nationale du sport et organisation des J.O. 2024”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-2037` 2019-07-04 l'amendement n° 387 du Gouvernement et l'amendement identique suivant à l'article 7 de la proposition de loi v [amendment]: An amendment, an article or one point ('l'amendement n° 387 du Gouvernement et l'amendement identique suivant à l'article 7 de la proposition de loi visant à lu'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 387 to the text “l'amendement n° 387 du Gouvernement et l'amendement identique suivant à l'article 7 de la…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2018-146` 2019-06-07 sur l'amendement n° 629 rectifié, présenté par Mme Laurence Rossignol et plusieurs de ses collègues, tendant à [amendment]: An amendment, an article or one point ('sur l'amendement n° 629 rectifié, présenté par Mme Laurence Rossignol et plusieurs de ses collègues, tendant à insérer u'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 629 to the text “sur l'amendement n° 629 rectifié, présenté par Mme Laurence Rossignol et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2018-145` 2019-06-07 sur l'amendement n° 349, présenté par Mme Laurence Cohen et les membres du groupe communiste citoyen républica [amendment]: An amendment, an article or one point ('sur l'amendement n° 349, présenté par Mme Laurence Cohen et les membres du groupe communiste citoyen républicain et écol'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 349 to the text “sur l'amendement n° 349, présenté par Mme Laurence Cohen et les membres du groupe…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2018-100` 2019-05-15 sur l'amendement n° 100 rectifié quater, présenté par M. Jérôme Bascher et plusieurs de ses collègues, tendant [amendment]: An amendment, an article or one point ('sur l'amendement n° 100 rectifié quater, présenté par M. Jérôme Bascher et plusieurs de ses collègues, tendant à insérer'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 100 to the text “sur l'amendement n° 100 rectifié quater, présenté par M. Jérôme Bascher et plusieurs de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-1685` 2019-02-14 l'amendement n° 299 de M. Pradié après l'article 5 quater du projet de loi pour une école de la confiance (pre [amendment]: An amendment, an article or one point ('l'amendement n° 299 de M. Pradié après l'article 5 quater du projet de loi pour une école de la confiance (première lect'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 299 to the text “l'amendement n° 299 de M. Pradié après l'article 5 quater du projet de loi pour une école…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-1681` 2019-02-14 l'amendement n° 704 de Mme Pau-Langevin après l'article 5 du projet de loi pour une école de la confiance (pre [amendment]: An amendment, an article or one point ('l'amendement n° 704 de Mme Pau-Langevin après l'article 5 du projet de loi pour une école de la confiance (première lect'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 704 to the text “l'amendement n° 704 de Mme Pau-Langevin après l'article 5 du projet de loi pour une école…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-1680` 2019-02-14 l'amendement n° 703 de Mme Pau-Langevin et l'amendement identique suivant après l'article 5 du projet de loi p [amendment]: An amendment, an article or one point ('l'amendement n° 703 de Mme Pau-Langevin et l'amendement identique suivant après l'article 5 du projet de loi pour une éc'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 703 to the text “l'amendement n° 703 de Mme Pau-Langevin et l'amendement identique suivant après l'article…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-1670` 2019-02-12 l'amendement n° 103 de M. Ciotti après l'article premier du projet de loi pour une école de la confiance (prem [amendment]: An amendment, an article or one point ('l'amendement n° 103 de M. Ciotti après l'article premier du projet de loi pour une école de la confiance (première lectu'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 103 to the text “l'amendement n° 103 de M. Ciotti après l'article premier du projet de loi pour une école…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-1516` 2018-11-29 l'ensemble de la proposition de loi relative à l'interdiction des violences éducatives ordinaires (première le [final]: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'l'ensemble de la proposition de loi relative à l'interdiction des violences éducatives ordinaires (p
  - Meaning: **Pour** = voting yes passed, at first reading, the bill banning ordinary violence in bringing up children, such as smacking, as a whole; **Contre** = voting no opposed passing, at first reading, the bill banning ordinary violence in bringing up children as a whole. _(read by the free session judge)_
- `an-15-1440` 2018-11-21 l'amendement n° 444 de M. Bernalicis après l'article 4 du projet de loi de programmation 2018-2022 et de réfor [amendment]: An amendment, an article or one point ('l'amendement n° 444 de M. Bernalicis après l'article 4 du projet de loi de programmation 2018-2022 et de réforme pour la'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 444 to the text “l'amendement n° 444 de M. Bernalicis après l'article 4 du projet de loi de programmation…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-1030` 2018-07-12 l'amendement n° 1269 de M. Mélenchon avant l'article premier du projet de loi constitutionnelle pour une démoc [amendment]: An amendment, an article or one point ('l'amendement n° 1269 de M. Mélenchon avant l'article premier du projet de loi constitutionnelle pour une démocratie plus'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1269 to the text “Démocratie plus représentative, responsable et efficace”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-1019` 2018-07-11 l'amendement n° 1116 de M. Mélenchon avant l'article premier du projet de loi constitutionnelle pour une démoc [amendment]: An amendment, an article or one point ('l'amendement n° 1116 de M. Mélenchon avant l'article premier du projet de loi constitutionnelle pour une démocratie plus'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1116 to the text “Démocratie plus représentative, responsable et efficace”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-1012` 2018-07-11 l'amendement n° 907 de M. Pajot et l'amendement identique suivant avant l'article premier du projet de loi con [amendment]: An amendment, an article or one point ('l'amendement n° 907 de M. Pajot et l'amendement identique suivant avant l'article premier du projet de loi constitutionn'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 907 to the text “Démocratie plus représentative, responsable et efficace”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2017-201` 2018-07-05 sur l'amendement n° 62 rectifié, présenté par Mme Marie-Pierre de la Gontrie et les membres du groupe socialis [amendment]: An amendment, an article or one point ('sur l'amendement n° 62 rectifié, présenté par Mme Marie-Pierre de la Gontrie et les membres du groupe socialiste et répu'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 62 to the text “sur l'amendement n° 62 rectifié, présenté par Mme Marie-Pierre de la Gontrie et les…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2017-197` 2018-07-05 sur l'amendement n° 106 rectifié, présenté par Mme Laurence Cohen et plusieurs de ses collègues, tendant à ins [amendment]: An amendment, an article or one point ('sur l'amendement n° 106 rectifié, présenté par Mme Laurence Cohen et plusieurs de ses collègues, tendant à insérer un ar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 106 to the text “sur l'amendement n° 106 rectifié, présenté par Mme Laurence Cohen et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-847` 2018-06-07 l'amendement n° 6 de Mme Le Pen et les amendements identiques suivants à l'article premier de la proposition d [amendment]: An amendment, an article or one point ('l'amendement n° 6 de Mme Le Pen et les amendements identiques suivants à l'article premier de la proposition de loi rela'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 6 to the text “Lutte contre la manipulation de l'information”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-15-384` 2018-02-01 la motion de rejet préalable, déposée par M. Sébastien Chenu, de la proposition de loi relative à l'euthanasie [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for DLR5L15N36228: CitizenGO's position on 'Euthanasie et suicide assisté, pour une fin de vie digne' needs a human reading. Add a `bi
  - Meaning: **Pour** = voting yes supported rejecting the bill on euthanasia and assisted suicide outright at this stage; **Contre** = voting no opposed rejecting the bill on euthanasia and assisted suicide, so it went on to be examined. _(read by the free session judge)_
- `an-15-243` 2017-11-13 l'amendement n°990 de Mme Bareigts à l'article 29 et état B de la seconde partie du projet de loi de finances  [amendment]: An amendment, an article or one point ('l'amendement n°990 de Mme Bareigts à l'article 29 et état B de la seconde partie du projet de loi de finances pour 2018 '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 990 to the text “l'amendement n°990 de Mme Bareigts à l'article 29 et état B de la seconde partie du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2016-99` 2017-02-14 l'amendement n° 1 rectifié bis, présenté par Mme Patricia Schillinger et les membres du groupe socialiste et r [amendment]: An amendment, an article or one point ('l'amendement n° 1 rectifié bis, présenté par Mme Patricia Schillinger et les membres du groupe socialiste et républicain'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1 to the text “l'amendement n° 1 rectifié bis, présenté par Mme Patricia Schillinger et les membres du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2016-98` 2017-02-14 sur l'amendement n° 2 rectifié, présenté par Mme Françoise Gatel et plusieurs de ses collègues, à l'article un [amendment]: An amendment, an article or one point ('sur l'amendement n° 2 rectifié, présenté par Mme Françoise Gatel et plusieurs de ses collègues, à l'article unique de la'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2 to the text “sur l'amendement n° 2 rectifié, présenté par Mme Françoise Gatel et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2016-73` 2016-12-07 sur l'article unique de la proposition de loi, adoptée par l'Assemblée nationale après engagement de la procéd [amendment]: An amendment, an article or one point ('sur l'article unique de la proposition de loi, adoptée par l'Assemblée nationale après engagement de la procédure accélé'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt the amendment or part put to the vote (“sur l'article unique de la proposition de loi, adoptée par…”) on the text “sur l'article unique de la proposition de loi, adoptée par l'Assemblée nationale après…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2016-72` 2016-12-07 sur l'amendement n° 2 rectifié bis, présenté par Mme Françoise Gatel et plusieurs de ses collègues à l'article [amendment]: An amendment, an article or one point ('sur l'amendement n° 2 rectifié bis, présenté par Mme Françoise Gatel et plusieurs de ses collègues à l'article unique de'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2 to the text “sur l'amendement n° 2 rectifié bis, présenté par Mme Françoise Gatel et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2016-26` 2016-10-12 sur l'amendement n° 676, présenté par le Gouvernement, à l'article 37 du projet de loi, adopté par l'Assemblée [amendment]: An amendment, an article or one point ('sur l'amendement n° 676, présenté par le Gouvernement, à l'article 37 du projet de loi, adopté par l'Assemblée nationale'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 676 to the text “sur l'amendement n° 676, présenté par le Gouvernement, à l'article 37 du projet de loi…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-1291` 2016-06-21 l'ensemble de la proposition de loi visant à lutter contre le recours à une mère porteuse (première lecture). [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L14N33834: CitizenGO's position on 'Société : lutte contre le recours à une mère porteuse' needs a human reading. Add a `bill_direct
  - Meaning: **Pour** = pour meant approving, as a whole at first reading, the bill to combat resort to surrogate mothers; **Contre** = contre meant rejecting, as a whole at first reading, the bill to combat resort to surrogate mothers. _(read by the free session judge)_
- `an-14-1289` 2016-06-16 la motion de rejet préalable, déposée par M. Bruno Le Roux, de la proposition de loi visant à lutter contre le [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for DLR5L14N33834: CitizenGO's position on 'Société : lutte contre le recours à une mère porteuse' needs a human reading. Add a `bill_
  - Meaning: **Pour** = voting Yes backed a preliminary motion to reject outright the bill against surrogacy, which would have stopped it going further; **Contre** = voting No opposed that preliminary motion, so the bill against surrogacy went on to be debated. _(read by the free session judge)_
- `an-14-1265` 2016-04-06 l'ensemble de la proposition de loi visant à renforcer la lutte contre le système prostitutionnel et à accompa [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L14N31477: CitizenGO's position on 'Société : lutte contre le système prostitutionnel' needs a human reading. Add a `bill_directions
  - Meaning: **Pour** = a Yes vote passed the whole bill to strengthen action against the prostitution system and support people in prostitution, at its final reading; **Contre** = a No vote opposed passing the whole bill that would strengthen action against the prostitution system and support people in prostitution. _(read by the free session judge)_
- `senat-2015-174` 2016-03-10 sur l'ensemble de la proposition de loi, adoptée par l'Assemblée nationale en nouvelle lecture, visant à renfo [final]: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'sur l'ensemble de la proposition de loi, adoptée par l'Assemblée nationale en nouvelle lecture, visa
  - Meaning: **Pour** = to pass the text “sur l'ensemble de la proposition de loi, adoptée par l'Assemblée nationale en nouvelle…” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- `senat-2015-173` 2016-03-10 sur l'amendement n° 1 rectifié bis, présenté par Mme Maryvonne Blondin et plusieurs de ses collègues, l'amende [amendment]: An amendment, an article or one point ('sur l'amendement n° 1 rectifié bis, présenté par Mme Maryvonne Blondin et plusieurs de ses collègues, l'amendement n° 4,'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1 to the text “sur l'amendement n° 1 rectifié bis, présenté par Mme Maryvonne Blondin et plusieurs de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2015-34` 2015-10-29 sur l'amendement n° 1 rectifié, présenté par M. Olivier Cadic et plusieurs de ses collègues, à l'article 3 de  [amendment]: An amendment, an article or one point ('sur l'amendement n° 1 rectifié, présenté par M. Olivier Cadic et plusieurs de ses collègues, à l'article 3 de la proposi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1 to the text “sur l'amendement n° 1 rectifié, présenté par M. Olivier Cadic et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2015-25` 2015-10-14 sur l'ensemble de la proposition de loi, adoptée avec modifications par l'Assemblée nationale, visant à renfor [final]: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'sur l'ensemble de la proposition de loi, adoptée avec modifications par l'Assemblée nationale, visan
  - Meaning: **Pour** = to pass the text “sur l'ensemble de la proposition de loi, adoptée avec modifications par l'Assemblée…” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- `senat-2015-24` 2015-10-14 sur l'amendement n° 5 rectifié bis, présenté par Mme Maryvonne Blondin et plusieurs de ses collègues, sur l'am [amendment]: An amendment, an article or one point ('sur l'amendement n° 5 rectifié bis, présenté par Mme Maryvonne Blondin et plusieurs de ses collègues, sur l'amendement n'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 5 to the text “sur l'amendement n° 5 rectifié bis, présenté par Mme Maryvonne Blondin et plusieurs de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2015-23` 2015-10-14 sur l'amendement n° 1 présenté par Mme Catherine Troendlé, à l'article 13 de la proposition de loi, adoptée av [amendment]: An amendment, an article or one point ('sur l'amendement n° 1 présenté par Mme Catherine Troendlé, à l'article 13 de la proposition de loi, adoptée avec modific'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1 to the text “sur l'amendement n° 1 présenté par Mme Catherine Troendlé, à l'article 13 de la…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-1165` 2015-10-05 l'amendement n° 257 de Mme Massonneau à l'article 3 de la proposition de loi créant de nouveaux droits pour le [amendment]: An amendment, an article or one point ('l'amendement n° 257 de Mme Massonneau à l'article 3 de la proposition de loi créant de nouveaux droits pour les personne'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 257 to the text “Société : nouveaux droits en faveur des personnes en fin de vie”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2014-257` 2015-09-18 sur l'amendement n° 5 rectifié quater, présenté par Mme Françoise Laborde et plusieurs de ses collègues, sur l [amendment]: An amendment, an article or one point ('sur l'amendement n° 5 rectifié quater, présenté par Mme Françoise Laborde et plusieurs de ses collègues, sur l'amendemen'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 5 to the text “sur l'amendement n° 5 rectifié quater, présenté par Mme Françoise Laborde et plusieurs de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-1114` 2015-05-13 l'amendement n° 18 de M. Ciotti à l'article 1er bis de la proposition de loi, adoptée par le Sénat, visant à é [amendment]: An amendment, an article or one point ('l'amendement n° 18 de M. Ciotti à l'article 1er bis de la proposition de loi, adoptée par le Sénat, visant à étendre l'o'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting yes supported amendment 18 by Mr Ciotti to article 1 bis of the bill extending the neutrality duty to private bodies that host minors; **Contre** = voting no rejected amendment 18, leaving article 1 bis of the bill unchanged. _(read by the free session judge)_
- `an-14-1113` 2015-05-13 l'amendement n° 17 de M. Ciotti à l'article 1er bis de la proposition de loi, adoptée par le Sénat, visant à é [amendment]: An amendment, an article or one point ('l'amendement n° 17 de M. Ciotti à l'article 1er bis de la proposition de loi, adoptée par le Sénat, visant à étendre l'o'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting yes supported amendment 17 by Mr Ciotti to article 1 bis of the bill extending the neutrality duty to private bodies that host minors; **Contre** = voting no rejected amendment 17, leaving article 1 bis of the bill unchanged. _(read by the free session judge)_
- `an-14-1112` 2015-05-13 l'amendement n° 19 de M. Ciotti à l'article 1er bis de la proposition de loi, adoptée par le Sénat, visant à é [amendment]: An amendment, an article or one point ('l'amendement n° 19 de M. Ciotti à l'article 1er bis de la proposition de loi, adoptée par le Sénat, visant à étendre l'o'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = voting yes supported amendment 19 by Mr Ciotti to article 1 bis of the bill extending the neutrality duty to private bodies that host minors; **Contre** = voting no rejected amendment 19, leaving article 1 bis of the bill unchanged. _(read by the free session judge)_
- `an-14-1097` 2015-04-08 l'amendement n° 552 de M. De Mazières et amendements identiques à l'article 17 bis du projet de loi de moderni [amendment]: An amendment, an article or one point ('l'amendement n° 552 de M. De Mazières et amendements identiques à l'article 17 bis du projet de loi de modernisation de '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 552 to the text “Questions sociales et santé : modernisation de notre système de santé”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2014-115` 2015-03-30 sur l'ensemble de la proposition de loi, adoptée par l'Assemblée nationale, renforçant la lutte contre le syst [final]: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'sur l'ensemble de la proposition de loi, adoptée par l'Assemblée nationale, renforçant la lutte cont
  - Meaning: **Pour** = to pass the text “sur l'ensemble de la proposition de loi, adoptée par l'Assemblée nationale, renforçant la…” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- `senat-2014-114` 2015-03-30 sur l'amendement n° 3 rectifié bis, présenté par Mme Laurence Cohen et plusieurs de ses collègues, et l'amende [amendment]: An amendment, an article or one point ('sur l'amendement n° 3 rectifié bis, présenté par Mme Laurence Cohen et plusieurs de ses collègues, et l'amendement n° 12'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 3 to the text “sur l'amendement n° 3 rectifié bis, présenté par Mme Laurence Cohen et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2014-113` 2015-03-30 sur l'amendement n° 31 rectifié bis, présenté par Mme Chantal Jouanno et plusieurs de ses collègues, tendant à [amendment]: An amendment, an article or one point ('sur l'amendement n° 31 rectifié bis, présenté par Mme Chantal Jouanno et plusieurs de ses collègues, tendant à rétablir '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 31 to the text “sur l'amendement n° 31 rectifié bis, présenté par Mme Chantal Jouanno et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2014-112` 2015-03-30 sur l'amendement n° 1 rectifié, présenté par M. Jean-Pierre Vial et plusieurs de ses collègues, tendant à supp [amendment]: An amendment, an article or one point ('sur l'amendement n° 1 rectifié, présenté par M. Jean-Pierre Vial et plusieurs de ses collègues, tendant à supprimer l'ar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1 to the text “sur l'amendement n° 1 rectifié, présenté par M. Jean-Pierre Vial et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2014-87` 2015-01-28 sur l'amendement n°33 rectifié ter, présenté par M. Alain Milon et plusieurs de ses collègues, tendant à rétab [amendment]: An amendment, an article or one point ('sur l'amendement n°33 rectifié ter, présenté par M. Alain Milon et plusieurs de ses collègues, tendant à rétablir l'arti'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 33 to the text “sur l'amendement n°33 rectifié ter, présenté par M. Alain Milon et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-983` 2014-12-04 la motion de rejet préalable de M. Bruno Le Roux de la proposition de loi visant à lutter contre les démarches [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for this item: CitizenGO's position on 'la motion de rejet préalable de M. Bruno Le Roux de la proposition de loi visant à lutter cont
  - Meaning: **Pour** = voting to reject outright, before any debate on its articles, the bill to curb French efforts to obtain surrogacy abroad; **Contre** = voting against that motion, so the bill to curb French efforts to obtain surrogacy abroad goes on to be debated. _(read by the free session judge)_
- `an-14-975` 2014-11-26 la proposition de résolution visant à réaffirmer le droit fondamental à l'Interruption Volontaire de Grossesse [other]: The kind of vote could not be read from its wording ('la proposition de résolution visant à réaffirmer le droit fondamental à l'Interruption Volontaire de Grossesse en France'): read the question put, then write yea/nay.
  - Meaning: **Pour** = a Yes vote adopted a non-binding resolution reaffirming the fundamental right to abortion (IVG) in France and Europe; **Contre** = a No vote opposed that non-binding resolution reaffirming the fundamental right to abortion in France and Europe. _(read by the free session judge)_
- `an-14-828` 2014-06-16 l'amendement n°133 après l'article 11 de la proposition de loi relative à l'autorité parentale et à l'intérêt  [amendment]: An amendment, an article or one point ('l'amendement n°133 après l'article 11 de la proposition de loi relative à l'autorité parentale et à l'intérêt de l'enfan'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 133 to the text “Famille : autorité parentale et intérêt de l'enfant”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-827` 2014-06-16 l'amendement n°132 après l'article 11 de la proposition de loi relative à l'autorité parentale et à l'intérêt  [amendment]: An amendment, an article or one point ('l'amendement n°132 après l'article 11 de la proposition de loi relative à l'autorité parentale et à l'intérêt de l'enfan'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 132 to the text “Famille : autorité parentale et intérêt de l'enfant”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-826` 2014-06-16 l'amendement n°129 après l'article 11 de la proposition de loi relative à l'autorité parentale et à l'intérêt  [amendment]: An amendment, an article or one point ('l'amendement n°129 après l'article 11 de la proposition de loi relative à l'autorité parentale et à l'intérêt de l'enfan'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 129 to the text “Famille : autorité parentale et intérêt de l'enfant”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2013-167` 2014-04-17 sur l'amendement n° 13 rectifié quater, présenté par M. Jean-Jacques Hyest et plusieurs de ses collègues, tend [amendment]: An amendment, an article or one point ('sur l'amendement n° 13 rectifié quater, présenté par M. Jean-Jacques Hyest et plusieurs de ses collègues, tendant à supp'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 13 to the text “sur l'amendement n° 13 rectifié quater, présenté par M. Jean-Jacques Hyest et plusieurs…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-767` 2014-01-21 l'amendement n° 224 de M. Poisson après l'article 5 quinquies C du projet de loi adopté par le Sénat, pour l'é [amendment]: An amendment, an article or one point ('l'amendement n° 224 de M. Poisson après l'article 5 quinquies C du projet de loi adopté par le Sénat, pour l'égalité ent'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 224 to the text “l'amendement n° 224 de M. Poisson après l'article 5 quinquies C du projet de loi adopté…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-738` 2013-12-04 l'ensemble de la proposition de loi renforçant la lutte contre le système prostitutionnel (première lecture). [final]: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'l'ensemble de la proposition de loi renforçant la lutte contre le système prostitutionnel (première 
  - Meaning: **Pour** = a Yes vote adopted the whole bill strengthening the fight against the prostitution system at first reading; **Contre** = a No vote opposed adopting the whole bill strengthening the fight against the prostitution system at first reading. _(read by the free session judge)_
- `an-14-735` 2013-11-29 la motion de renvoi en commission de de la proposition de loi renforçant la lutte contre le système prostituti [other]: The kind of vote could not be read from its wording ('la motion de renvoi en commission de de la proposition de loi renforçant la lutte contre le système prostitutionnel.'): read the question put, then write yea/nay.
  - Meaning: **Pour** = a Yes vote backed sending the bill strengthening the fight against the prostitution system back to committee; **Contre** = a No vote opposed sending the bill strengthening the fight against the prostitution system back to committee. _(read by the free session judge)_
- `an-14-569` 2013-07-16 l'ensemble de la proposition de loi tendant à modifier la loi n° 2011-814 du 7 juillet 2011 relative à la bioé [final]: A vote on the whole text or the motion itself, but no bill direction is on file for DLR5L14N29621: CitizenGO's position on 'Modifier la loi n° 2011-814 du 7 juillet 2011 relative à la bioéthique en autorisant sous certai
  - Meaning: **Pour** = pour voted to pass the bill amending the 2011 bioethics law to allow research on embryos and embryonic stem cells under certain conditions; **Contre** = contre voted against passing the bill amending the 2011 bioethics law to allow research on embryos and embryonic stem cells under certain conditions. _(read by the free session judge)_
- `an-14-568` 2013-07-11 l'amendement n° 297 de M. Breton à l'article unique de la proposition de loi tendant à modifier la loi n° 2011 [amendment]: An amendment, an article or one point ('l'amendement n° 297 de M. Breton à l'article unique de la proposition de loi tendant à modifier la loi n° 2011-814 du 7 '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote backed adopting amendment 297 by M. Breton to the bill allowing embryo and stem cell research under conditions; **Contre** = a No vote opposed adopting amendment 297 by M. Breton to that bill. _(read by the free session judge)_
- `an-14-567` 2013-07-11 l'amendement n° 283 de M. Breton à l'article unique de la proposition de loi tendant à modifier la loi n° 2011 [amendment]: An amendment, an article or one point ('l'amendement n° 283 de M. Breton à l'article unique de la proposition de loi tendant à modifier la loi n° 2011-814 du 7 '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote backed adopting amendment 283 by M. Breton to the bill allowing embryo and stem cell research under conditions; **Contre** = a No vote opposed adopting amendment 283 by M. Breton to that bill. _(read by the free session judge)_
- `an-14-566` 2013-07-11 l'amendement n° 288 de M. Breton à l'article unique de la proposition de loi tendant à modifier la loi n° 2011 [amendment]: An amendment, an article or one point ('l'amendement n° 288 de M. Breton à l'article unique de la proposition de loi tendant à modifier la loi n° 2011-814 du 7 '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = pour voted to adopt amendment 288 by M. Breton to the bill's single article on embryo research; **Contre** = contre voted against adopting amendment 288 by M. Breton to the bill's single article on embryo research. _(read by the free session judge)_
- `an-14-565` 2013-07-11 l'amendement n° 44 de M. Le Fur et les amendements identiques à l'article unique de la proposition de loi tend [amendment]: An amendment, an article or one point ('l'amendement n° 44 de M. Le Fur et les amendements identiques à l'article unique de la proposition de loi tendant à modi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = pour voted to adopt amendment 44 by M. Le Fur and identical amendments to the bill's single article on embryo research; **Contre** = contre voted against adopting amendment 44 by M. Le Fur and identical amendments to the bill's single article on embryo research. _(read by the free session judge)_
- `an-14-564` 2013-07-11 l'amendement n° 54 de M. Gosselin et les amendements identiques à l'article unique de la proposition de loi te [amendment]: An amendment, an article or one point ('l'amendement n° 54 de M. Gosselin et les amendements identiques à l'article unique de la proposition de loi tendant à mo'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = pour voted to adopt amendment 54 by M. Gosselin and identical amendments to the bill's single article on embryo research; **Contre** = contre voted against adopting amendment 54 by M. Gosselin and identical amendments to the bill's single article on embryo research. _(read by the free session judge)_
- `an-14-563` 2013-07-11 le sous amendement n° 306 de M. Le Fur à l'amendement n° 282 de M. Fromantin à l'article unique de la proposit [amendment]: An amendment, an article or one point ('le sous amendement n° 306 de M. Le Fur à l'amendement n° 282 de M. Fromantin à l'article unique de la proposition de loi'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = pour voted to adopt sub-amendment 306 by M. Le Fur to amendment 282 on the bill's single article, which concerns embryo research; **Contre** = contre voted against adopting sub-amendment 306 by M. Le Fur to amendment 282 on the bill's single article, which concerns embryo research. _(read by the free session judge)_
- `an-14-562` 2013-07-10 la motion de rejet préalable opposée par M. Christian Jacob sur la proposition de loi tendant à modifier la lo [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for this item: CitizenGO's position on 'la motion de rejet préalable opposée par M. Christian Jacob sur la proposition de loi tendant 
  - Meaning: **Pour** = a Yes vote backed Christian Jacob's preliminary motion to reject the bill on embryo and stem cell research outright at this stage; **Contre** = a No vote opposed Christian Jacob's preliminary motion to reject that bill, so it went on to be examined. _(read by the free session judge)_
- `an-14-508` 2013-04-18 l'amendement n° 973 de M. Gosselin et les amendements identiques à l'article 4 du projet de loi ouvrant le mar [amendment]: An amendment, an article or one point ('l'amendement n° 973 de M. Gosselin et les amendements identiques à l'article 4 du projet de loi ouvrant le mariage aux c'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 973 to the text “Société : ouverture du mariage aux couples de même sexe”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-507` 2013-04-18 l'amendement n°58 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi ouvrant le mariage [amendment]: An amendment, an article or one point ('l'amendement n°58 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi ouvrant le mariage aux coupl'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 58 to the text “Société : ouverture du mariage aux couples de même sexe”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2012-147` 2013-04-09 sur l'amendement n° 15 rectifié bis, présenté par M. Patrice Gélard, les membres du groupe Union pour un Mouve [amendment]: An amendment, an article or one point ('sur l'amendement n° 15 rectifié bis, présenté par M. Patrice Gélard, les membres du groupe Union pour un Mouvement popul'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 15 to the text “sur l'amendement n° 15 rectifié bis, présenté par M. Patrice Gélard, les membres du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2012-143` 2013-04-09 sur l'amendement n° 12 rectifié bis, présenté par M. Patrice Gélard, les membres du groupe Union pour un mouve [amendment]: An amendment, an article or one point ('sur l'amendement n° 12 rectifié bis, présenté par M. Patrice Gélard, les membres du groupe Union pour un mouvement popul'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 12 to the text “sur l'amendement n° 12 rectifié bis, présenté par M. Patrice Gélard, les membres du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2012-138` 2013-04-09 sur l'amendement n° 10 rectifié bis, présenté par M. Patrice Gélard, les membres du groupe Union pour un Mouve [amendment]: An amendment, an article or one point ('sur l'amendement n° 10 rectifié bis, présenté par M. Patrice Gélard, les membres du groupe Union pour un Mouvement popul'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 10 to the text “sur l'amendement n° 10 rectifié bis, présenté par M. Patrice Gélard, les membres du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2012-137` 2013-04-09 sur l'amendement n° 9 rectifié bis présenté par M. Patrice Gélard, les membres du groupe Union pour un Mouveme [amendment]: An amendment, an article or one point ('sur l'amendement n° 9 rectifié bis présenté par M. Patrice Gélard, les membres du groupe Union pour un Mouvement Populai'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 9 to the text “sur l'amendement n° 9 rectifié bis présenté par M. Patrice Gélard, les membres du groupe…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2012-136` 2013-04-09 sur l'amendement n° 5 rectifié bis présenté par M. Patrice Gélard, les membres du groupe Union pour un Mouveme [amendment]: An amendment, an article or one point ('sur l'amendement n° 5 rectifié bis présenté par M. Patrice Gélard, les membres du groupe Union pour un Mouvement Populai'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 5 to the text “sur l'amendement n° 5 rectifié bis présenté par M. Patrice Gélard, les membres du groupe…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-258` 2013-02-08 les amendements n° 4333 de M. Breton et n° 5062 de M. Mariton après l'article 23 du projet de loi portant ouve [amendment]: An amendment, an article or one point ('les amendements n° 4333 de M. Breton et n° 5062 de M. Mariton après l'article 23 du projet de loi portant ouverture du m'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 4333 to the text “les amendements n° 4333 de M. Breton et n° 5062 de M. Mariton après l'article 23 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-257` 2013-02-08 l'amendement n° 4214 de M. Breton et les amendements identiques après l'article 23 du projet de loi portant ou [amendment]: An amendment, an article or one point ('l'amendement n° 4214 de M. Breton et les amendements identiques après l'article 23 du projet de loi portant ouverture du'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 4214 to the text “l'amendement n° 4214 de M. Breton et les amendements identiques après l'article 23 du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-250` 2013-02-08 l'amendement n° 2464 de M. Philippe Gosselin et les amendements identiques à l'article 4 bis du projet de loi  [amendment]: An amendment, an article or one point ('l'amendement n° 2464 de M. Philippe Gosselin et les amendements identiques à l'article 4 bis du projet de loi portant ou'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2464 to the text “l'amendement n° 2464 de M. Philippe Gosselin et les amendements identiques à l'article 4…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-249` 2013-02-08 l'amendement n° 2460 de M. Philippe Gosselin et les amendements identiques à l'article 4 bis du projet de loi  [amendment]: An amendment, an article or one point ('l'amendement n° 2460 de M. Philippe Gosselin et les amendements identiques à l'article 4 bis du projet de loi portant ou'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2460 to the text “l'amendement n° 2460 de M. Philippe Gosselin et les amendements identiques à l'article 4…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-244` 2013-02-07 l'amendement n° 2026 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 2026 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2026 to the text “l'amendement n° 2026 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-243` 2013-02-07 l'amendement n° 2892 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 2892 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2892 to the text “l'amendement n° 2892 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-242` 2013-02-07 l'amendement n° 1999 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 1999 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1999 to the text “l'amendement n° 1999 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-241` 2013-02-07 l'amendement n° 2276 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2276 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2276 to the text “l'amendement n° 2276 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-240` 2013-02-07 l'amendement n° 2001 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 2001 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2001 to the text “l'amendement n° 2001 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-239` 2013-02-07 l'amendement n° 1989 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1989 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1989 to the text “l'amendement n° 1989 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-233` 2013-02-07 l'amendement n° 2263 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2263 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2263 to the text “l'amendement n° 2263 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-232` 2013-02-07 l'amendement n° 1935 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1935 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1935 to the text “l'amendement n° 1935 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-231` 2013-02-07 l'amendement n° 2137 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2137 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2137 to the text “l'amendement n° 2137 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-230` 2013-02-07 l'amendement n° 2133 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2133 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2133 to the text “l'amendement n° 2133 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-229` 2013-02-07 l'amendement n° 2260 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2260 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2260 to the text “l'amendement n° 2260 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-228` 2013-02-06 l'amendement n°2258 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°2258 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2258 to the text “l'amendement n°2258 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-227` 2013-02-06 l'amendement n°2252 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°2252 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2252 to the text “l'amendement n°2252 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-226` 2013-02-06 l'amendement n°2248 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°2248 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2248 to the text “l'amendement n°2248 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-225` 2013-02-06 l'amendement n°2243 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°2243 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2243 to the text “l'amendement n°2243 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-224` 2013-02-06 l'amendement n°2235 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°2235 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2235 to the text “l'amendement n°2235 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-223` 2013-02-06 l'amendement n°2230 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°2230 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2230 to the text “l'amendement n°2230 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-222` 2013-02-06 l'amendement n°1933 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertur [amendment]: An amendment, an article or one point ('l'amendement n°1933 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du maria'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1933 to the text “l'amendement n°1933 de M. Le Fur et les amendements identiques à l'article 4 du projet de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-221` 2013-02-06 l'amendement n°2202 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°2202 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2202 to the text “l'amendement n°2202 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-220` 2013-02-06 l'amendement n°2196 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°2196 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2196 to the text “l'amendement n°2196 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-219` 2013-02-06 l'amendement n°1932 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertur [amendment]: An amendment, an article or one point ('l'amendement n°1932 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du maria'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1932 to the text “l'amendement n°1932 de M. Le Fur et les amendements identiques à l'article 4 du projet de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-218` 2013-02-06 l'amendement n°2191 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°2191 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2191 to the text “l'amendement n°2191 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-217` 2013-02-06 l'amendement n°2186 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°2186 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2186 to the text “l'amendement n°2186 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-216` 2013-02-06 l'amendement n°2178 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°2178 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2178 to the text “l'amendement n°2178 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-215` 2013-02-06 l'amendement n°2171 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°2171 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2171 to the text “l'amendement n°2171 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-214` 2013-02-06 l'amendement n°1931 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertur [amendment]: An amendment, an article or one point ('l'amendement n°1931 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du maria'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1931 to the text “l'amendement n°1931 de M. Le Fur et les amendements identiques à l'article 4 du projet de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-213` 2013-02-06 l'amendement n°1925 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertur [amendment]: An amendment, an article or one point ('l'amendement n°1925 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du maria'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1925 to the text “l'amendement n°1925 de M. Le Fur et les amendements identiques à l'article 4 du projet de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-212` 2013-02-06 l'amendement n° 2163 de M. Poisson et les amendements identiques n° 2731 de M. Le Fur et 3742 de M. Breton à l [amendment]: An amendment, an article or one point ('l'amendement n° 2163 de M. Poisson et les amendements identiques n° 2731 de M. Le Fur et 3742 de M. Breton à l'article 4'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2163 to the text “l'amendement n° 2163 de M. Poisson et les amendements identiques n° 2731 de M. Le Fur et…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-211` 2013-02-06 l'amendement n°1920 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertur [amendment]: An amendment, an article or one point ('l'amendement n°1920 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du maria'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1920 to the text “l'amendement n°1920 de M. Le Fur et les amendements identiques à l'article 4 du projet de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-210` 2013-02-06 l'amendement n°1897 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°1897 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1897 to the text “l'amendement n°1897 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-209` 2013-02-06 l'amendement n°1884 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°1884 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1884 to the text “l'amendement n°1884 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-208` 2013-02-06 l'amendement n°1882 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°1882 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1882 to the text “l'amendement n°1882 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-207` 2013-02-06 l'amendement n°1881 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n°1881 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1881 to the text “l'amendement n°1881 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-206` 2013-02-06 l'amendement n° 1901 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1901 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1901 to the text “l'amendement n° 1901 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-205` 2013-02-06 l'amendement n° 1873 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 1873 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1873 to the text “l'amendement n° 1873 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-204` 2013-02-06 l'amendement n° 1872 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 1872 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1872 to the text “l'amendement n° 1872 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-203` 2013-02-06 l'amendement n° 1870 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 1870 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1870 to the text “l'amendement n° 1870 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-202` 2013-02-06 l'amendement n° 1868 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 1868 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1868 to the text “l'amendement n° 1868 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-201` 2013-02-06 l'amendement n° 1866 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 1866 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1866 to the text “l'amendement n° 1866 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-200` 2013-02-06 l'amendement n° 1864 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 1864 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1864 to the text “l'amendement n° 1864 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-199` 2013-02-06 l'amendement n° 1859 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 1859 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1859 to the text “l'amendement n° 1859 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-198` 2013-02-06 l'amendement n° 1858 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 1858 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1858 to the text “l'amendement n° 1858 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-197` 2013-02-06 l'amendement n° 1846 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1846 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1846 to the text “l'amendement n° 1846 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-196` 2013-02-06 l'amendement n° 2158 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2158 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2158 to the text “l'amendement n° 2158 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-195` 2013-02-06 l'amendement n° 1842 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1842 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1842 to the text “l'amendement n° 1842 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-194` 2013-02-06 l'amendement n° 2155 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2155 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2155 to the text “l'amendement n° 2155 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-193` 2013-02-06 l'amendement n° 1838 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1838 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1838 to the text “l'amendement n° 1838 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-192` 2013-02-06 l'amendement n° 1835 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1835 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1835 to the text “l'amendement n° 1835 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-191` 2013-02-06 l'amendement n° 1831 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1831 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1831 to the text “l'amendement n° 1831 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-190` 2013-02-06 l'amendement n° 1825 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 1825 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1825 to the text “l'amendement n° 1825 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-189` 2013-02-05 l'amendement n° 1821 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 1821 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1821 to the text “l'amendement n° 1821 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-188` 2013-02-05 l'amendement n° 2153 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2153 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2153 to the text “l'amendement n° 2153 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-187` 2013-02-05 l'amendement n° 1816 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1816 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1816 to the text “l'amendement n° 1816 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-186` 2013-02-05 l'amendement n° 1810 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1810 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1810 to the text “l'amendement n° 1810 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-185` 2013-02-05 l'amendement n° 2148 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2148 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2148 to the text “l'amendement n° 2148 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-184` 2013-02-05 l'amendement n° 1804 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1804 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1804 to the text “l'amendement n° 1804 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-183` 2013-02-05 l'amendement n° 2145 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2145 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2145 to the text “l'amendement n° 2145 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-182` 2013-02-05 l'amendement n° 2140 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2140 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2140 to the text “l'amendement n° 2140 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-181` 2013-02-05 l'amendement n° 1797 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1797 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1797 to the text “l'amendement n° 1797 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-180` 2013-02-05 l'amendement n° 1795 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1795 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1795 to the text “l'amendement n° 1795 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-179` 2013-02-05 l'amendement n° 1790 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1790 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1790 to the text “l'amendement n° 1790 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-178` 2013-02-05 l'amendement n° 2073 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2073 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2073 to the text “l'amendement n° 2073 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-177` 2013-02-05 l'amendement n° 1787 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1787 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1787 to the text “l'amendement n° 1787 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-176` 2013-02-05 l'amendement n° 2069 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2069 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2069 to the text “l'amendement n° 2069 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-175` 2013-02-05 l'amendement n° 2067 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2067 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2067 to the text “l'amendement n° 2067 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-174` 2013-02-05 l'amendement n° 2064 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2064 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2064 to the text “l'amendement n° 2064 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-173` 2013-02-05 l'amendement n° 2063 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2063 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2063 to the text “l'amendement n° 2063 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-172` 2013-02-05 l'amendement n° 2061 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2061 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2061 to the text “l'amendement n° 2061 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-171` 2013-02-05 l'amendement n° 2057 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2057 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2057 to the text “l'amendement n° 2057 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-170` 2013-02-05 l'amendement n° 1783 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1783 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1783 to the text “l'amendement n° 1783 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-169` 2013-02-05 l'amendement n° 2054 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2054 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2054 to the text “l'amendement n° 2054 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-168` 2013-02-05 l'amendement n° 1771 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouvertu [amendment]: An amendment, an article or one point ('l'amendement n° 1771 de M. Le Fur et les amendements identiques à l'article 4 du projet de loi portant ouverture du mari'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1771 to the text “l'amendement n° 1771 de M. Le Fur et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-167` 2013-02-05 l'amendement n° 2053 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2053 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2053 to the text “l'amendement n° 2053 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-166` 2013-02-05 l'amendement n° 2052 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2052 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2052 to the text “l'amendement n° 2052 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-165` 2013-02-04 l'amendement n° 2402 de M. Philippe Gosselin et les amendements identiques à l'article 4 du projet de loi port [amendment]: An amendment, an article or one point ('l'amendement n° 2402 de M. Philippe Gosselin et les amendements identiques à l'article 4 du projet de loi portant ouvert'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2402 to the text “l'amendement n° 2402 de M. Philippe Gosselin et les amendements identiques à l'article 4…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-164` 2013-02-04 l'amendement n° 1731 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 1731 de M. Poisson et les amendements identiques à l'article 4 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1731 to the text “l'amendement n° 1731 de M. Poisson et les amendements identiques à l'article 4 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-159` 2013-02-04 l'amendement n° 4773 de M. Salen à l'article 3 du projet de loi portant ouverture du mariage aux couples de pe [amendment]: An amendment, an article or one point ('l'amendement n° 4773 de M. Salen à l'article 3 du projet de loi portant ouverture du mariage aux couples de personnes de'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 4773 to the text “l'amendement n° 4773 de M. Salen à l'article 3 du projet de loi portant ouverture du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-153` 2013-02-03 l'amendement n° 2004 de M. Mariton et les amendements identiques à l'article 2 du projet de loi portant ouvert [amendment]: An amendment, an article or one point ('l'amendement n° 2004 de M. Mariton et les amendements identiques à l'article 2 du projet de loi portant ouverture du mar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2004 to the text “l'amendement n° 2004 de M. Mariton et les amendements identiques à l'article 2 du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-149` 2013-02-03 l'amendement n°1908 de M. Mariton et les amendements identiques à l'article additionnel après l'article 1er qu [amendment]: An amendment, an article or one point ('l'amendement n°1908 de M. Mariton et les amendements identiques à l'article additionnel après l'article 1er quater du pr'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote backed adopting the Mariton amendment requiring a national debate before any change to the rules on adoptive parentage; **Contre** = a No vote opposed adopting the Mariton amendment requiring a national debate before any change to the rules on adoptive parentage. _(read by the free session judge)_
- `an-14-142` 2013-02-03 l'amendement n°3281 de M. Gosselin et les amendements identiques sur l'article additionnel avant l'article 1er [amendment]: An amendment, an article or one point ('l'amendement n°3281 de M. Gosselin et les amendements identiques sur l'article additionnel avant l'article 1er bis du pr'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 3281 to the text “l'amendement n°3281 de M. Gosselin et les amendements identiques sur l'article…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-126` 2013-02-03 les amendements n° 1613 de Mme Buffet et n° 2705 de M. Coronado avant l'article 1er bis du projet de loi porta [amendment]: An amendment, an article or one point ('les amendements n° 1613 de Mme Buffet et n° 2705 de M. Coronado avant l'article 1er bis du projet de loi portant ouvertu'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote backed adopting the Buffet and Coronado amendments opening medically assisted procreation to female couples; **Contre** = a No vote opposed adopting the Buffet and Coronado amendments, which would open medically assisted procreation to female couples. _(read by the free session judge)_
- `an-14-125` 2013-02-03 l'amendement n° 2157 de M.Sergio Coronado avant l'article 1er bis du projet de loi portant ouverture du mariag [amendment]: An amendment, an article or one point ('l'amendement n° 2157 de M.Sergio Coronado avant l'article 1er bis du projet de loi portant ouverture du mariage aux coup'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote backed adopting the Coronado amendment on medically assisted procreation and parentage of a female spouse; **Contre** = a No vote opposed adopting the Coronado amendment on medically assisted procreation and parentage of a female spouse. _(read by the free session judge)_
- `an-14-124` 2013-02-03 l'amendement n° 882 de M. Martin-Lalande et les amendements identiques avant l'article 1er bis du projet de lo [amendment]: An amendment, an article or one point ('l'amendement n° 882 de M. Martin-Lalande et les amendements identiques avant l'article 1er bis du projet de loi portant '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote backed adopting the Martin-Lalande amendment and identical ones, reserving medically assisted procreation to heterosexual couples with pathological infertility; **Contre** = a No vote opposed adopting the Martin-Lalande amendment and identical ones, which would reserve medically assisted procreation to heterosexual couples with pathological infertility. _(read by the free session judge)_
- `an-14-123` 2013-02-03 l'amendement n° 2090 de Mme Dalloz avant l'article 1er bis du projet de loi portant ouverture du mariage aux c [amendment]: An amendment, an article or one point ('l'amendement n° 2090 de Mme Dalloz avant l'article 1er bis du projet de loi portant ouverture du mariage aux couples de '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote backed adopting the Dalloz amendment, which would limit medically assisted procreation in the marriage bill to heterosexual women; **Contre** = a No vote opposed adopting the Dalloz amendment, which would limit medically assisted procreation to heterosexual women. _(read by the free session judge)_
- `an-14-122` 2013-02-03 l'amendement n° 2714 de M. Philippe Gosselin avant l'article 1er bis du projet de loi portant ouverture du mar [amendment]: An amendment, an article or one point ('l'amendement n° 2714 de M. Philippe Gosselin avant l'article 1er bis du projet de loi portant ouverture du mariage aux c'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote backed adopting Gosselin's amendment on conditions for access to medically assisted procreation in the marriage bill; **Contre** = a No vote opposed adopting Gosselin's amendment on conditions for access to medically assisted procreation in the marriage bill. _(read by the free session judge)_
- `an-14-121` 2013-02-03 le sous-amendement n° 5369 rectifié de Mme Schmid à l'amendement n° 5039 de Mme Narassiguin après l'article 1e [amendment]: An amendment, an article or one point ('le sous-amendement n° 5369 rectifié de Mme Schmid à l'amendement n° 5039 de Mme Narassiguin après l'article 1er du proje'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote backed Schmid's sub-amendment on the competence conditions for civil registrars conducting same-sex marriages; **Contre** = a No vote opposed Schmid's sub-amendment on the competence conditions for civil registrars conducting same-sex marriages. _(read by the free session judge)_
- `an-14-120` 2013-02-02 l'amendement n° 1545 et les amendements identiques avant l'article 1er bis du projet de loi portant ouverture  [amendment]: An amendment, an article or one point ('l'amendement n° 1545 et les amendements identiques avant l'article 1er bis du projet de loi portant ouverture du mariage'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = a Yes vote backed adopting amendment 1545 and identical ones, declaring void agreements on assisted procreation or surrogacy; **Contre** = a No vote opposed adopting amendment 1545 and identical ones, which would declare void agreements on assisted procreation or surrogacy. _(read by the free session judge)_
- `an-14-119` 2013-02-02 les amendements n° 1594 de M. Poisson, n° 2715 de M. Gosselin et n° 3405 de M. Mariton avant l'article 1er bis [amendment]: An amendment, an article or one point ('les amendements n° 1594 de M. Poisson, n° 2715 de M. Gosselin et n° 3405 de M. Mariton avant l'article 1er bis du projet'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1594 to the text “les amendements n° 1594 de M. Poisson, n° 2715 de M. Gosselin et n° 3405 de M. Mariton…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-118` 2013-02-02 l'amendement n° 4506 de Mme Genevard avant l'article 1er bis du projet de loi portant ouverture du mariage aux [amendment]: An amendment, an article or one point ('l'amendement n° 4506 de Mme Genevard avant l'article 1er bis du projet de loi portant ouverture du mariage aux couples d'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 4506 to the text “l'amendement n° 4506 de Mme Genevard avant l'article 1er bis du projet de loi portant…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `an-14-96` 2013-02-01 l'amendement n° 1362 de M. Poisson et les amendements identiques à l'article premier du projet de loi ouvrant  [amendment]: An amendment, an article or one point ('l'amendement n° 1362 de M. Poisson et les amendements identiques à l'article premier du projet de loi ouvrant le mariage'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1362 to the text “l'amendement n° 1362 de M. Poisson et les amendements identiques à l'article premier du…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2012-58` 2012-12-04 sur l'article unique de la proposition de loi tendant à modifier la loi n° 2011-814 du 7 juillet 2011 relative [amendment]: An amendment, an article or one point ('sur l'article unique de la proposition de loi tendant à modifier la loi n° 2011-814 du 7 juillet 2011 relative à la bioé'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt the amendment or part put to the vote (“sur l'article unique de la proposition de loi tendant à modifier la…”) on the text “sur l'article unique de la proposition de loi tendant à modifier la loi n° 2011-814 du 7…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2012-57` 2012-12-04 sur la motion n° 1 rectifiée bis, présentée par M. Dominique de Legge et plusieurs de ses collègues, tendant à [other]: The kind of vote could not be read from its wording ('sur la motion n° 1 rectifiée bis, présentée par M. Dominique de Legge et plusieurs de ses collègues, tendant à opposer l'): read the question put, then write yea/nay.
  - Meaning: **Pour** = to reject the text “sur la motion n° 1 rectifiée bis, présentée par M. Dominique de Legge et plusieurs de ses…” without further debate (a motion opposing the question préalable or the exception); **Contre** = against the motion, so the debate goes on. _(by rule, from the vote's wording and the bill)_
- `an-14-48` 2012-10-26 l'amendement n° 134 de M. Tian de suppression de l'article 43 du projet de loi de financement de la sécurité s [amendment]: An amendment, an article or one point ('l'amendement n° 134 de M. Tian de suppression de l'article 43 du projet de loi de financement de la sécurité sociale pou'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 134 (to delete the provision) to the text “l'amendement n° 134 de M. Tian de suppression de l'article 43 du projet de loi de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-251` 2011-06-23 sur l'ensemble du projet de loi relatif à la bioéthique dans la rédaction du texte proposé par la commission m [final]: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'sur l'ensemble du projet de loi relatif à la bioéthique dans la rédaction du texte proposé par la co
  - Meaning: **Pour** = to pass the text “sur l'ensemble du projet de loi relatif à la bioéthique dans la rédaction du texte…” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- `senat-2010-239` 2011-06-09 sur l'ensemble du projet de loi, adopté avec modifications par l'Assemblée nationale, relatif à la bioéthique [final]: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'sur l'ensemble du projet de loi, adopté avec modifications par l'Assemblée nationale, relatif à la b
  - Meaning: **Pour** = to pass the text “sur l'ensemble du projet de loi, adopté avec modifications par l'Assemblée nationale…” as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_
- `senat-2010-238` 2011-06-09 sur l'amendement n° 55, présenté par le Gouvernement, tendant supprimer l'article 24 ter B, du projet de loi,  [amendment]: An amendment, an article or one point ('sur l'amendement n° 55, présenté par le Gouvernement, tendant supprimer l'article 24 ter B, du projet de loi, adopté ave'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 55 to the text “sur l'amendement n° 55, présenté par le Gouvernement, tendant supprimer l'article 24 ter…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-237` 2011-06-09 sur l'amendement n° 51 rectifié, présenté par M. Jean-Claude Gaudin et plusieurs de ses collègues, à l'article [amendment]: An amendment, an article or one point ('sur l'amendement n° 51 rectifié, présenté par M. Jean-Claude Gaudin et plusieurs de ses collègues, à l'article 23 du pro'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 51 to the text “sur l'amendement n° 51 rectifié, présenté par M. Jean-Claude Gaudin et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-236` 2011-06-09 sur le sous-amendement n° 57 rectifié, présenté par M. Alain Milon, au nom de la commission des affaires socia [amendment]: An amendment, an article or one point ('sur le sous-amendement n° 57 rectifié, présenté par M. Alain Milon, au nom de la commission des affaires sociales, à l'a'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 57 to the text “sur le sous-amendement n° 57 rectifié, présenté par M. Alain Milon, au nom de la…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-235` 2011-06-09 sur l'amendement n° 36 rectifié ter, présenté par Mme Marie-Thérèse Hermange et plusieurs de ses collègues, à  [amendment]: An amendment, an article or one point ('sur l'amendement n° 36 rectifié ter, présenté par Mme Marie-Thérèse Hermange et plusieurs de ses collègues, à l'article '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 36 to the text “sur l'amendement n° 36 rectifié ter, présenté par Mme Marie-Thérèse Hermange et plusieurs…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-234` 2011-06-08 sur l'amendement n° 34 rectifié quater, présenté par Mme Marie-Thérèse Hermange et plusieurs de ses collègues, [amendment]: An amendment, an article or one point ('sur l'amendement n° 34 rectifié quater, présenté par Mme Marie-Thérèse Hermange et plusieurs de ses collègues, à l'artic'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 34 to the text “sur l'amendement n° 34 rectifié quater, présenté par Mme Marie-Thérèse Hermange et…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-233` 2011-06-08 sur les amendements n° 1 rectifié, présenté par M. Jean Desessard et plusieurs de ses collègues, n° 3 rectifié [amendment]: An amendment, an article or one point ('sur les amendements n° 1 rectifié, présenté par M. Jean Desessard et plusieurs de ses collègues, n° 3 rectifié, présenté'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1 to the text “sur les amendements n° 1 rectifié, présenté par M. Jean Desessard et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-221` 2011-05-31 sur la proposition de résolution instituant une " journée nationale de la laïcité " [other]: The kind of vote could not be read from its wording ('sur la proposition de résolution instituant une " journée nationale de la laïcité "'): read the question put, then write yea/nay.
- `senat-2010-189` 2011-04-08 sur l'amendement n° 148, présenté par Mme Anne-Marie Payet, à l'article 23 du projet de loi, adopté par l'Asse [amendment]: An amendment, an article or one point ('sur l'amendement n° 148, présenté par Mme Anne-Marie Payet, à l'article 23 du projet de loi, adopté par l'Assemblée nati'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 148 to the text “sur l'amendement n° 148, présenté par Mme Anne-Marie Payet, à l'article 23 du projet de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-188` 2011-04-08 sur l'amendement n° 143, présenté par Mme Anne-Marie Payet, à l'article 23 du projet de loi, adopté par l'Asse [amendment]: An amendment, an article or one point ('sur l'amendement n° 143, présenté par Mme Anne-Marie Payet, à l'article 23 du projet de loi, adopté par l'Assemblée nati'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 143 to the text “sur l'amendement n° 143, présenté par Mme Anne-Marie Payet, à l'article 23 du projet de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-187` 2011-04-08 sur l'amendement n° 70 rectifié bis, présenté par Mme Marie-Thérèse Hermange et plusieurs de ses collègues, à  [amendment]: An amendment, an article or one point ('sur l'amendement n° 70 rectifié bis, présenté par Mme Marie-Thérèse Hermange et plusieurs de ses collègues, à l'article '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 70 to the text “sur l'amendement n° 70 rectifié bis, présenté par Mme Marie-Thérèse Hermange et plusieurs…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-186` 2011-04-08 sur l'amendement n° 169 présenté par le Gouvernement à l'article 23 du projet de loi, adopté par l'Assemblée n [amendment]: An amendment, an article or one point ('sur l'amendement n° 169 présenté par le Gouvernement à l'article 23 du projet de loi, adopté par l'Assemblée nationale, '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 169 to the text “sur l'amendement n° 169 présenté par le Gouvernement à l'article 23 du projet de loi…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-185` 2011-04-07 sur l'amendement n° 134, présenté par Mme Alima Boumediene-Thiery et plusieurs de ses collègues, tendant à ins [amendment]: An amendment, an article or one point ('sur l'amendement n° 134, présenté par Mme Alima Boumediene-Thiery et plusieurs de ses collègues, tendant à insérer un ar'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 134 to the text “sur l'amendement n° 134, présenté par Mme Alima Boumediene-Thiery et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-184` 2011-04-07 sur l'amendement n° 2 rectifié quater, présenté par M. Alain Milon et plusieurs de ses collègues et l'amendeme [amendment]: An amendment, an article or one point ('sur l'amendement n° 2 rectifié quater, présenté par M. Alain Milon et plusieurs de ses collègues et l'amendement n° 75 r'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 2 to the text “sur l'amendement n° 2 rectifié quater, présenté par M. Alain Milon et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-183` 2011-04-07 sur l'amendement n° 113 rectifié quinquies, présenté par M. Charles Revet et plusieurs de ses collègues, tenda [amendment]: An amendment, an article or one point ('sur l'amendement n° 113 rectifié quinquies, présenté par M. Charles Revet et plusieurs de ses collègues, tendant à insér'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 113 to the text “sur l'amendement n° 113 rectifié quinquies, présenté par M. Charles Revet et plusieurs de…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-182` 2011-04-07 sur les amendements n° 48 rectifié, présenté par M. Gilbert Barbier et plusieurs de ses collègues, n° 74 recti [amendment]: An amendment, an article or one point ('sur les amendements n° 48 rectifié, présenté par M. Gilbert Barbier et plusieurs de ses collègues, n° 74 rectifié, prése'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 48 to the text “sur les amendements n° 48 rectifié, présenté par M. Gilbert Barbier et plusieurs de ses…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-181` 2011-04-06 sur les amendements n° 1 rectifié quater, présenté par Mme Bernadette Dupont et plusieurs de ses colègues, 126 [amendment]: An amendment, an article or one point ('sur les amendements n° 1 rectifié quater, présenté par Mme Bernadette Dupont et plusieurs de ses colègues, 126 rectifié '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 1 to the text “sur les amendements n° 1 rectifié quater, présenté par Mme Bernadette Dupont et plusieurs…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-180` 2011-04-06 sur l'amendement n° 89 rectifié, présenté par M. Guy Fischer et les membres du groupe communiste, républicain, [amendment]: An amendment, an article or one point ('sur l'amendement n° 89 rectifié, présenté par M. Guy Fischer et les membres du groupe communiste, républicain, citoyen e'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 89 to the text “sur l'amendement n° 89 rectifié, présenté par M. Guy Fischer et les membres du groupe…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-179` 2011-04-06 sur l'amendement n° 15, présenté par M. Jean-Pierre Sueur et les membres du groupe socialiste, apparentés et r [amendment]: An amendment, an article or one point ('sur l'amendement n° 15, présenté par M. Jean-Pierre Sueur et les membres du groupe socialiste, apparentés et rattachés, '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 15 to the text “sur l'amendement n° 15, présenté par M. Jean-Pierre Sueur et les membres du groupe…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2010-166` 2011-02-17 sur la demande de constitution d'une commission spéciale sur le projet de loi, adopté par l'Assemblée national [other]: The kind of vote could not be read from its wording ('sur la demande de constitution d'une commission spéciale sur le projet de loi, adopté par l'Assemblée nationale, relatif'): read the question put, then write yea/nay.
- `senat-2007-102` 2008-06-19 sur l'amendement n° 423 rectifié, présenté par MM. Bernard Frimat, David Assouline, Robert Badinter et les mem [amendment]: An amendment, an article or one point ('sur l'amendement n° 423 rectifié, présenté par MM. Bernard Frimat, David Assouline, Robert Badinter et les membres du gr'): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 423 to the text “sur l'amendement n° 423 rectifié, présenté par MM. Bernard Frimat, David Assouline…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senat-2007-8` 2007-10-03 sur l'amendement n° 203, présenté par M. Jean-Jacques Hyest, à l'article 5 bis du projet de loi, adopté par l' [amendment]: An amendment, an article or one point ('sur l'amendement n° 203, présenté par M. Jean-Jacques Hyest, à l'article 5 bis du projet de loi, adopté par l'Assemblée '): which side is ours depends on its text, which the store 
  - Meaning: **Pour** = to adopt amendment 203 to the text “sur l'amendement n° 203, présenté par M. Jean-Jacques Hyest, à l'article 5 bis du projet…”; **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

## Confirmed

### [x] `senat-2025-337` sur l'ensemble de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des réseaux sociaux

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to pass DLR5L17N53187 (the under-15 social media rule and age checks) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-8431` l'ensemble de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des réseaux sociaux (texte de la commission mixt

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to pass DLR5L17N53187 (the under-15 social media rule and age checks) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-8280` l'ensemble de la proposition de loi relative au droit à l'aide à mourir (lecture définitive).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to pass DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7894` l'ensemble de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to pass DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7818` l'article 2 de la proposition de loi relative au droit à l'aide à mourir (seconde délibération) (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 2 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7817` l'amendement n° 1 de M. Philippe Vigier à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (seconde délibération) (nouvelle lecture).

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 1 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7816` l'amendement n° 117 de M. Bazin au titre de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 117 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7815` l'article 19 bis de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt article 19 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7814` l'article 19 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 19 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7813` l'amendement n° 1154 de Mme Pollet l'article 19 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1154 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7812` l'article 18 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 18 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7811` l'amendement n° 535 de Mme Gruet à l'article 18 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 535 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7810` l'amendement n° 1278 de M. Meurin de rétablissement de l'article 17 (supprimé) de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1278 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7809` l'amendement n° 1112 de M. Bernhardt et l'amendement identique suivant de rétablissement de l'article 17 (supprimé) de la proposition de loi relative au droit à

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1112 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7808` l'amendement n° 1362 de M. Clouet de rétablissement de l'article 17 (supprimé) de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1362 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7807` l'amendement n° 687 de M. Simion de rétablissement de l'article 17 (supprimé) de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 687 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7806` l'amendement n° 5 de M. Simion de rétablissement de l'article 17 (supprimé) de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 5 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7805` l'amendement n° 4 de M. Simion et l'amendement identique suivant de rétablissement de l'article 17 (supprimé) de la proposition de loi relative au droit à l'aid

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 4 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7804` l'amendement n° 1111 de M. Bernhardt de rétablissement de l'article 17 (supprimé) de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1111 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7803` l'amendement n° 1277 de M. Meurin de rétablissement de l'article 17 (supprimé) de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1277 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7802` l'article 16 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 16 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7801` l'amendement n° 789 de Mme Blin et l'amendement identique suivant de suppression de l'article 16 de la proposition de loi relative au droit à l'aide à mourir (n

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 789 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7800` l'article 15 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt article 15 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7799` l'amendement n° 948 de M. Juvin à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 948 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7798` l'amendement n° 1585 de M. Potier à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 1585 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7797` l'amendement n° 2 de M. Simion à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7795` l'amendement n° 508 de Mme Gruet et les amendements identiques suivants à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (nouvelle le

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 508 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7794` l'amendement n° 134 de Mme Dogor-Such à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 134 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7793` l'amendement n° 1223 de Mme Joncour à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1223 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7792` l'amendement n° 1150 de Mme Pollet à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1150 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7791` l'amendement n° 1292 de Mme Loir à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1292 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7790` l'amendement n° 713 de Mme Colin-Oesterlé et les amendements identique suivants à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (nou

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 713 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7789` l'article 13 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 13 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7788` l'article 12 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 12 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7787` l'amendement n° 1145 de Mme Pollet à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1145 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7786` l'amendement n° 1144 de Mme Pollet à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1144 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7785` l'amendement n° 1143 de Mme Pollet à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1143 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7782` l'amendement n° 488 de Mme Gruet à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 488 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7781` l'amendement n° 483 de Mme Gruet et l'amendement identique suivant à l'article 11 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 483 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7780` l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 10 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7779` l'amendement n° 1203 de M. Bentz à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1203 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7778` l'amendement n° 1376 de M. de Lépinau à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1376 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7777` l'amendement n° 1199 de M. Bentz à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1199 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7776` l'amendement n° 1198 de M. Bentz à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1198 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7775` l'amendement n° 1201 de M. Bentz à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1201 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7774` l'amendement n° 1200 de M. Bentz à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1200 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7773` l'amendement n° 1562 de M. Potier à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 1562 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7772` l'amendement n° 1048 de M. Bentz à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1048 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7771` l'amendement n° 1197 (rect.) de M. Bentz à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1197 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7770` l'amendement n° 935 de M. Juvin à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 935 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7769` l'amendement n° 1196 de M. Bentz à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1196 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7768` l'amendement n° 934 de M. Juvin à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 934 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7767` l'amendement n° 1475 de M. Odoul à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1475 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7766` l'amendement n° 133 de Mme Dogor-Such à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 133 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7765` l'amendement n° 933 de M. Juvin à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 933 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7764` l'amendement n° 11 de M. Bazin à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 11 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7763` l'amendement n° 576 de Mme Lorho à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 576 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7762` l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 9 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7761` l'amendement n° 605 de M. Hetzel à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 605 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7760` l'amendement n° 100 de M. Hetzel et les amendements identiques suivants à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 100 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7759` l'amendement n° 1190 de M. Bentz à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1190 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7758` l'amendement n° 72 de M. Hetzel à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 72 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7757` l'amendement n° 573 de Mme Lorho à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 573 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7756` l'amendement n° 817 de Mme Vidal et l'amendement identique suivant à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 817 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7755` l'amendement n° 931 de M. Juvin à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 931 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7754` l'amendement n° 468 de Mme Gruet à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 468 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7753` l'amendement n° 68 de M. Hetzel à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 68 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7752` l'amendement n° 1309 de Mme Loir à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1309 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7751` l'amendement n° 271 de Mme Dubré-Chirat et les amendements identiques suivants à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouve

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 271 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7750` l'amendement n° 928 de M. Juvin à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 928 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7749` l'amendement n° 927 de M. Juvin à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 927 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7748` l'amendement n° 572 de Mme Lorho à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 572 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7747` l'amendement n° 1187 de M. Bentz à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1187 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7746` l'amendement n° 571 de Mme Lorho à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 571 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7745` l'amendement n° 1047 de M. Bentz et les amendements identiques suivants de suppression de l'article 9 de la proposition de loi relative au droit à l'aide à mour

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1047 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7744` l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 8 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7743` l'amendement n° 131 de Mme Dogor-Such à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 131 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7742` l'amendement n° 926 de M. Juvin à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 926 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7741` l'amendement n° 1186 de M. Bentz à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 1186 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7740` l'amendement n° 1477 de M. Odoul à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- out of play: Not placeable: A definitional line that the lethal substance acts quickly and painlessly: no side is ours.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 1477 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7739` l'amendement n° 66 de M. Hetzel à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 66 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7738` l'amendement n° 925 de M. Juvin à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 925 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7737` l'amendement n° 145 de Mme Dogor-Such à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 145 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7736` l'amendement n° 247 de Mme Dogor-Such à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 247 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7735` l'amendement n° 65 de M. Hetzel à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 65 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7734` l'amendement n° 466 de Mme Gruet à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 466 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7733` l'amendement n° 212 de M. Hetzel à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 212 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7731` l'amendement n° 64 de M. Hetzel à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 64 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7730` l'amendement n° 1046 de M. Bentz de suppression de l'article 8 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1046 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7729` l'article 7 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 7 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7728` l'amendement n° 462 de Mme Gruet à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 462 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7727` l'amendement n° 463 de Mme Gruet à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 463 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7725` l'amendement n° 211 de M. Hetzel à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 211 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7724` l'amendement n° 62 de M. Hetzel à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 62 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7723` l'amendement n° 923 de M. Juvin à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 923 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7722` l'amendement n° 209 et les amendements identiques suivants de M. Hetzel à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lec

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 209 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7721` l'amendement n° 458 de Mme Gruet à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 458 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7720` l'amendement n° 208 (rect.) de M. Hetzel à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 208 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7719` l'amendement n° 922 de M. Juvin à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 922 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7717` l'amendement n° 10 de M. Bazin et les amendements identiques suivants de suppression de l'article 7 de la proposition de loi relative au droit à l'aide à mourir

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 10 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7716` l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 6 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7715` l'amendement n° 651 de Mme de Maistre à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 651 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7714` l'amendement n° 171 de M. Valletoux et les amendements identiques suivants à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 171 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7713` l'amendement n° 921 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 921 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7712` l'amendement n° 709 de Mme Colin-Oesterlé et l'amendement identique suivant à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 709 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7711` l'amendement n° 920 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 920 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7710` l'amendement n° 334 de M. Renault à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 334 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7709` l'amendement n° 453 (rect.) de Mme Gruet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 453 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7708` l'amendement n° 454 de Mme Gruet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 454 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7707` l'amendement n° 1182 de M. Bentz à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1182 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7706` l'amendement n° 1136 de Mme Pollet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1136 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7705` l'amendement n° 1360 de Mme Leboucher à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1360 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7704` l'amendement n° 1357 de Mme Leboucher à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1357 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7703` l'amendement n° 734 (rect.) de Mme Colin-Oesterlé à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 734 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7702` l'amendement n° 449 de Mme Gruet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 449 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7701` l'amendement n° 1388 de M. Bovet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1388 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7700` l'amendement n° 323 de Mme Corneloup et les amendements identiques suivants à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 323 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7699` l'amendement n° 918 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 918 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7698` l'amendement n° 766 de Mme Blin et l'amendement identique suivant à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 766 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7697` l'amendement n° 9 de M. Bazin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 9 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7696` l'amendement n° 765 de Mme Blin et l'amendement identique suivant à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 765 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7695` l'amendement n° 450 de Mme Gruet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 450 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7694` l'amendement n° 451 de Mme Gruet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 451 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7693` l'amendement n° 24 de M. Frappé et les amendements identiques suivants à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 24 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7692` l'amendement n° 916 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 916 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7691` l'amendement n° 915 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 915 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7689` l'amendement n° 443 de Mme Gruet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 443 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7688` l'amendement n° 23 de M. Frappé et les amendements identiques suivants à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 23 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7687` l'amendement n° 60 de M. Hetzel à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 60 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7686` l'amendement n° 446 de Mme Gruet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 446 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7685` l'amendement n° 7 de M. Bazin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 7 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7684` l'amendement n° 583 de M. Hetzel à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 583 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7683` l'amendement n° 544 de Mme Corneloup à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 544 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7682` l'amendement n° 1334 de M. Ray à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1334 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7681` l'amendement n° 914 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 914 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7680` l'amendement n° 1251 de Mme Gruet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1251 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7679` l'amendement n° 913 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 913 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7678` l'amendement n° 321 de Mme Corneloup à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 321 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7676` l'amendement n° 202 de Mme Roullaud à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 202 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7675` l'amendement n° 812 de Mme Vidal à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 812 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7674` l'amendement n° 911 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 911 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7673` l'amendement n° 910 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 910 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7672` l'amendement n° 584 de M. Hetzel à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 584 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7671` l'amendement n° 1391 de M. Neuder à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1391 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7670` l'amendement n° 909 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 909 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7669` l'amendement n° 908 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 908 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7668` l'amendement n° 907 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 907 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7667` l'amendement n° 582 de M. Hetzel à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 582 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7666` l'amendement n° 1216 de Mme Joncour et l'amendement identique suivant à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lectu

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1216 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7665` l'amendement n° 59 de M. Hetzel à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 59 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7664` l'amendement n° 84 de M. Hetzel et les amendements identiques suivants à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 84 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7663` l'amendement n° 906 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 906 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7662` l'amendement n° 251 de M. Hetzel à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 251 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7661` l'amendement n° 438 de Mme Gruet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 438 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7660` l'amendement n° 905 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 905 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7659` l'amendement n° 58 de M. Hetzel à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 58 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7658` l'amendement n° 1372 de M. de Lépinau à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1372 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7657` l'amendement n° 1115 de M. Bernhardt à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1115 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7656` l'amendement n° 1114 de M. Bernhardt à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1114 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7655` l'amendement n° 57 de M. Hetzel à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 57 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7654` l'amendement n° 89 de M. Bazin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 89 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7653` l'amendement n° 1062 de Mme Erodi à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1062 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7652` l'amendement n° 434 de Mme Gruet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 434 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7651` l'amendement n° 435 de Mme Gruet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 435 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7650` l'amendement n° 8 de M. Bazin et les amendements identiques suivants à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lectur

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 8 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7649` l'amendement n° 904 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 904 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7648` l'amendement n° 433 de Mme Gruet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 433 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7646` l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 5 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7645` l'amendement n° 430 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 430 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7644` l'amendement n° 429 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 429 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7643` l'amendement n° 1061 de Mme Leboucher à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1061 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7642` l'amendement n° 1241 de Mme Simonnet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1241 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7641` l'amendement n° 1333 de M. Ray à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1333 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7640` l'amendement n° 901 de M. Juvin à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 901 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7639` l'amendement n° 428 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 428 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7638` l'amendement n° 427 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 427 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7637` l'amendement n° 902 de M. Juvin à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 902 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7636` l'amendement n° 426 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 426 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7635` l'amendement n° 425 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 425 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7634` l'amendement n° 124 de Mme Dogor-Such et l'amendement identique suivant à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 124 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7633` l'amendement n° 1213 de Mme Joncour à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1213 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7632` l'amendement n° 424 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 424 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7631` l'amendement n° 1172 de M. Bentz à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1172 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7630` l'amendement n° 193 de M. Le Fur et l'amendement identique suivant à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 193 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7629` l'amendement n° 900 de M. Juvin à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 900 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7628` l'amendement n° 368 de Mme Corneloup à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 368 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7627` l'amendement n° 53 de M. Hetzel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 53 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7626` l'amendement n° 54 de M. Hetzel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 54 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7625` l'amendement n° 364 de M. Pauget et l'amendement identique suivant à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 364 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7624` l'amendement n° 657 de Mme Lebon et l'amendement identique suivant à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 657 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7623` l'amendement n° 547 de Mme Sylvie Bonnet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 547 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7622` l'amendement n° 250 de M. Hetzel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 250 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7621` l'amendement n° 49 de M. Hetzel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 49 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7620` l'amendement n° 206 de M. Hetzel et l'amendement identique suivant à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 206 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7619` l'amendement n° 726 de Mme Colin-Oesterlé à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 726 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7618` l'amendement n° 419 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 419 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7617` l'amendement n° 632 de M. Hetzel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 632 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7616` l'amendement n° 48 de M. Hetzel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 48 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7615` l'amendement n° 418 de Mme Gruet et l'amendement identique suivant à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 418 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7614` l'amendement n° 47 de M. Hetzel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 47 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7613` l'amendement n° 757 de Mme Blin à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 757 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7612` l'amendement n° 189 de M. Le Fur à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 189 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7611` l'amendement n° 52 de M. Hetzel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 52 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7610` l'amendement n° 1248 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1248 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7609` l'amendement n° 417 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 417 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7608` l'amendement n° 1060 de Mme Erodi à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1060 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7607` l'amendement n° 45 de M. Hetzel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 45 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7606` l'amendement n° 46 de M. Hetzel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 46 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7605` l'amendement n° 416 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 416 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7604` l'amendement n° 414 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 414 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7603` l'amendement n° 415 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 415 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7602` l'amendement n° 121 de Mme Dogor-Such à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 121 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7601` l'amendement n° 158 de Mme Hamelet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 158 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7600` l'amendement n° 95 de M. Bazin à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 95 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7599` l'amendement n° 299 de Mme Mansouri et l'amendement identique suivant à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lectu

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 299 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7598` l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 4 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7597` l'amendement n° 157 de Mme Hamelet à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 157 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7596` l'amendement n° 1132 de Mme Pollet à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1132 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7595` l'amendement n° 897 de M. Juvin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 897 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7594` l'amendement n° 895 de M. Juvin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 895 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7593` l'amendement n° 840 de M. Trébuchet à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 840 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7592` l'amendement n° 693 de Mme Colin-Oesterlé à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 693 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7591` l'amendement n° 894 de M. Juvin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 894 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7590` l'amendement n° 893 de M. Juvin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 893 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7589` l'amendement n° 839 de M. Trébuchet à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 839 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7588` l'amendement n° 892 de M. Juvin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 892 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7587` l'amendement n° 891 de M. Juvin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 891 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7586` l'amendement n° 1089 de M. Bentz à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1089 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7585` l'amendement n° 155 de Mme Hamelet et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lectur

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 155 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7584` l'amendement n° 588 de Mme Corneloup à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 588 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7583` l'amendement n° 753 de Mme Blin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 753 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7582` l'amendement n° 729 de M. Bentz à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 729 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7581` l'amendement n° 1158 de M. Lenoir à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1158 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7574` l'amendement n° 1249 de Mme Gruet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1249 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7573` l'amendement n° 39 de M. Hetzel et les amendements identiques suivants à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 39 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7572` l'amendement n° 889 de M. Juvin à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 889 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7571` l'amendement n° 1086 de M. Bentz à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1086 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7570` l'amendement n° 1371 de M. de Lépinau à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1371 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7569` l'amendement n° 412 de Mme Gruet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 412 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7568` l'amendement n° 896 de M. Juvin à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 896 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7567` l'amendement n° 1131 de Mme Pollet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1131 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7566` l'amendement n° 890 de M. Juvin à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 890 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7565` l'amendement n° 146 de M. Fayssat à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 146 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7564` l'amendement n° 725 de Mme Colin-Oesterlé et l'amendement identique suivant à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 725 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7563` l'amendement n° 355 de Mme Corneloup à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 355 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7562` l'amendement n° 754 de Mme Blin à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 754 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7561` l'amendement n° 43 de M. Hetzel à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 43 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7560` l'amendement n° 42 de M. Hetzel et l'amendement identique suivant à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 42 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7559` l'amendement n° 41 de M. Hetzel et l'amendement identique suivant à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 41 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7558` l'amendement n° 40 de M. Hetzel à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 40 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7557` l'amendement n° 1059 de Mme Erodi à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1059 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7556` l'amendement n° 756 de Mme Blin et l'amendement identique suivant à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 756 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7555` l'amendement n° 1326 de M. Bloch à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1326 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7554` l'amendement n° 888 de M. Juvin à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 888 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7553` l'amendement n° 411 de Mme Gruet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 411 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7552` l'amendement n° 652 de M. Monnet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 652 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7551` l'amendement n° 1157 de M. Lenoir à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1157 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7550` l'amendement n° 409 de Mme Gruet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 409 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7549` l'amendement n° 156 de Mme Hamelet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 156 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7548` l'amendement n° 751 de Mme Blin et l'amendement identique suivant à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 751 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7547` l'amendement n° 1058 de M. Pilato à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1058 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7546` l'amendement n° 1057 de M. Pilato à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1057 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7545` l'amendement n° 1269 de M. Bernhardt et l'amendement identique suivant à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1269 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7544` l'amendement n° 229 de Mme Lorho et l'amendement identique suivant à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 229 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7543` l'amendement n° 228 de Mme Lorho et l'amendement identique suivant à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 228 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7542` l'amendement n° 356 de Mme Corneloup à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 356 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7541` l'amendement n° 1129 de Mme Pollet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1129 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7540` l'amendement n° 1294 de Mme Loir à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1294 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7539` l'amendement n° 37 de M. Hetzel et les amendements identiques suivants à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 37 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7538` l'amendement n° 185 de M. Le Fur et l'amendement identique suivant à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 185 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7537` l'amendement n° 752 de Mme Blin à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 752 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7536` l'amendement n° 1293 de Mme Loir à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1293 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7535` l'amendement n° 1113 de M. Bernhardt et l'amendement identique suivant à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1113 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7534` l'amendement n° 410 de Mme Gruet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 410 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7533` l'amendement n° 407 de Mme Gruet et l'amendement identique suivant à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 407 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7532` l'amendement n° 682 de Mme Bamana à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 682 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7531` l'amendement n° 886 de M. Juvin à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 886 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7530` l'amendement n° 962 de M. Sitzenstuhl à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 962 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7529` l'amendement n° 352 de Mme Corneloup et les amendements identiques suivants à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 352 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7528` l'amendement n° 836 de M. Trébuchet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 836 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7527` l'amendement n° 291 de Mme Mansouri à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 291 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7526` l'amendement n° 35 de M. Hetzel et les amendements identiques suivants à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 35 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7525` l'amendement n° 884 de M. Juvin à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 884 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7524` l'amendement n° 402 de Mme Gruet et l'amendement identique suivant à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 402 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7523` l'amendement n° 834 de M. Trébuchet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 834 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7522` l'amendement n° 1056 de M. Clouet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1056 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7521` l'amendement n° 1107 de Mme Simonnet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1107 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7520` l'amendement n° 800 de Mme Sandrine Rousseau à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 800 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7519` l'amendement n° 1156 de M. Lenoir et l'amendement identique suiant à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1156 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7518` l'amendement n° 750 de Mme Blin à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 750 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7517` l'amendement n° 400 de Mme Gruet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 400 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7516` l'amendement n° 398 de Mme Gruet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 398 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7515` l'amendement n° 397 de Mme Gruet à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 397 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7513` l'amendement n° 38 de M. Hetzel et l'amendement identique suivant à l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 38 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7512` l'amendement n° 34 de M. Hetzel et les amendements identiques de suppression de l’article 4 de la proposition de loi relative au droit à l’aide à mourir (nouvel

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 34 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7511` l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 3 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7510` l’amendement n° 32 de M. Hetzel et l'amendement identique suivant à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 32 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7509` l’amendement n° 882 de M. Juvin à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 882 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7508` l’amendement n° 1034 de M. Bentz à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1034 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7507` l’amendement n° 181 de M. Le Fur et l'amendement identique suivant à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 181 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7506` l’amendement n° 1345 de M. Valentin à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1345 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7505` l’amendement n° 1349 de M. Valentin à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1349 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7504` l’amendement n° 393 de Mme Gruet et l'amendement identique suivant à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 393 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7503` l’amendement n° 1927 de M. Verny à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1927 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7502` l’amendement n° 715 de M. Bentz à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 715 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7501` l’amendement n° 224 de Mme Lorho à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 224 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7500` l’amendement n° 1085 de M. Bentz à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1085 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7499` l’amendement n° 1070 de Mme Joncour à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1070 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7498` l’amendement n° 144 de M. Bentz à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 144 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7497` l’amendement n° 395 de Mme Gruet à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 395 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7496` l’amendement n° 1247 de M. Valentin à l’article 3 de la proposition de loi relative au droit à l’aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1247 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7495` l’amendement n° 30 de M. Hetzel et les amendements identiques suivants de suppression de l’article 3 de la proposition de loi relative au droit à l’aide à mouri

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 30 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7492` l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 2 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7491` l'amendement n° 880 de M. Juvin à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 880 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7490` l'amendement n° 390 de Mme Gruet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 390 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7489` l'amendement n° 389 de Mme Gruet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 389 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7488` l'amendement n° 205 de M. Hetzel à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 205 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7487` l'amendement n° 29 de M. Hetzel et l'amendement identique suivant à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 29 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7486` l'amendement n° 881 de M. Juvin à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 881 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7485` l'amendement n° 179 de M. Le Fur et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 179 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7484` l'amendement n° 140 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 140 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7483` l'amendement n° 222 de Mme Lorho à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 222 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7482` l'amendement n° 141 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 141 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7481` l'amendement n° 115 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 115 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7480` l'amendement n° 1370 de M. de Lépinau à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1370 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7479` l'amendement n° 27 de M. Hetzel et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lect

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 27 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7478` l'amendement n° 320 de Mme Corneloup à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 320 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7477` l'amendement n° 1281 de Mme Battistel à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1281 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7476` l'amendement n° 153 de Mme Hamelet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 153 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7475` l'amendement n° 1125 de Mme Pollet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1125 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7474` l'amendement n° 879 de M. Juvin à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 879 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7473` l'amendement n° 114 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 114 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7471` l'amendement n° 92 de M. Hetzel et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 92 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7470` l'amendement n° 379 de Mme Gruet et l'amendement identique suivant à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 379 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7469` l'amendement n° 677 de Mme Battistel à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- out of play: Not placeable: A semantic swap in the administration clause, opposed across camps: no side is ours.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 677 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7468` l'amendement n° 641 de M. Monnet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 641 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7467` l'amendement n° 675 de Mme Battistel et l'amendement identique suivant à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lect

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 675 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7466` l'amendement n° 798 de Mme Dupont et l'amendement identique suivant à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 798 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7465` l'amendement n° 270 de Mme Dubré-Chirat et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouve

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 270 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7464` l'amendement n° 178 de M. Le Fur et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 178 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7463` l'amendement n° 26 de M. Hetzel et l'amendement identique suivant à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 26 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7462` l'amendement n° 1031 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1031 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7461` l'amendement n° 1124 de Mme Pollet et l'amendement identique suivant à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lectur

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1124 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7460` l'amendement n° 109 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 109 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7459` l'amendement n° 108 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 108 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7458` l'amendement n° 106 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 106 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7457` l'amendement n° 107 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 107 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7456` l'amendement n° 105 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 105 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7455` l'amendement n° 220 de Mme Lorho à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 220 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7453` l'amendement n° 384 de Mme Gruet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 384 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7452` l'amendement n° 383 de Mme Gruet et l'amendement identique suivant à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 383 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7451` l'amendement n° 1891 de M. Verny à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1891 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7450` l'amendement n° 386 de Mme Gruet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 386 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7449` l'amendement n° 626 de M. Sitzenstuhl à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 626 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7448` l'amendement n° 1437 de M. Golliot à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1437 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7447` l'amendement n° 1083 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1083 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7446` l'amendement n° 219 de Mme Lorho à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 219 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7445` l'amendement n° 350 de Mme Mansouri à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 350 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7444` l'amendement n° 22 de M. Hetzel et l'amendement identique suivant à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 22 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7443` l'amendement n° 102 de M. Bentz et l'amendement identique suivant à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 102 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7442` l'amendement n° 1078 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 1078 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7441` l'amendement n° 623 de M. Sitzenstuhl à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 623 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7440` l'amendement n° 372 de Mme Gruet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 372 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7439` l'amendement n° 1291 (rect.) de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1291 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7438` l'amendement n° 18 de M. Bentz et les amendements identiques suivants de suppression de l'article 2 de la proposition de loi relative au droit à l'aide à mourir

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 18 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7437` l'article premier de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = adopted the first article of the assisted dying bill at new reading, which sets out the principle of a right to assisted dying; **Contre** = rejected the first article of the assisted dying bill at new reading. _(read by the free session judge)_

### [x] `an-17-7436` l'amendement n° 1073 de M. Bentz à l'article premier de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1073 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7435` l'amendement n° 16 de M. Hetzel à l'article premier de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 16 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7434` l'amendement n° 622 de M. Sitzenstuhl à l'article premier de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 622 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7433` l'amendement n° 31 de M. Bentz et les amendements identiques suivants de suppression de l'article premier de la proposition de loi relative au droit à l'aide à 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 31 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-7432` la motion de rejet péalable, déposée par M. Patrick Hetzel, de la proposition de loi relative au droit à l'aide à mourir (nouvelle lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to reject DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')) outright at this stage (a motion to reject); **Contre** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-313` sur l'ensemble de la proposition de loi visant à réparer les préjudices causés par la transplantation de mineurs de La Réunion en France hexagonale de 1962 à 19

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: 'transplantation' of children, not organs; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Pour** = to pass as a whole the bill providing redress for the harm caused by moving minors from La Réunion to mainland France between 1962 and 1984; **Contre** = to reject the bill providing redress for the harm caused by moving minors from La Réunion to mainland France between 1962 and 1984. _(read by the free session judge)_

### [x] `senat-2025-294` sur l'ensemble de la proposition de loi visant à garantir la neutralité financière du don d'organes et d'autres éléments et produits du corps humain par les viv

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): organ donation: not contested ground; no stated position on donor cost neutrality; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Pour** = to pass as a whole the bill ensuring that living donors of organs and other body materials are not left out of pocket by donating; **Contre** = to reject the bill ensuring that living donors of organs and other body materials are not left out of pocket by donating. _(read by the free session judge)_

### [x] `senat-2025-265` sur l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture)

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 2 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-264` sur les amendements identiques n° 31 rectifié, présenté par M. Alain Houpert et plusieurs de ses collègues, n° 306, présenté par M. Stéphane Ravier, et n° 698 r

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 31 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-263` sur l'amendement n° 358 rectifié, présenté par MM. Alain Duffourg et Arnaud Bazin, à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (d

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 358 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-262` sur les amendements identiques n° 457 rectifié, présenté par M. David Margueritte et plusieurs de ses collègues, et n° 496 rectifié ter, présenté par M. Emmanue

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 457 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-261` sur l'amendement n° 576, présenté par Mme Anne Souyris et plusieurs de ses collègues, à l'article 2 de la proposition de loi relative au droit à l'aide à mourir

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 576 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-260` sur l'amendement n° 348 rectifié, présenté par M. Jean Sol et plusieurs de ses collègues, à l'article 2 de la proposition de loi relative au droit à l'aide à mo

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 348 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-259` sur l'amendement n° 2, présenté par Mme Silvana Silvani et plusieurs de ses collègues, à l'article 2 de la proposition de loi relative au droit à l'aide à mouri

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-258` sur l'amendement n° 497 rectifié bis, présenté par M. Emmanuel Capus et plusieurs de ses collègues, à l'article 2 de la proposition de loi relative au droit à l

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 497 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-257` sur l'amendement n° 211 rectifié, présenté par M. Olivier Henno et plusieurs de ses collègues, à l'article 2 de la proposition de loi relative au droit à l'aide

- out of play: Not placeable: Recasting article 2 as assisted suicide only, opposed by both camps (21-280): no side is ours.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 211 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-256` sur l'amendement n° 574, présenté par Mme Anne Souyris et plusieurs de ses collègues, à l'article 2 de la proposition de loi relative au droit à l'aide à mourir

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 574 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-255` sur les amendements identiques n° 198 rectifié, présenté par Mme Jocelyne Antoine et plusieurs de ses collègues, n° 509, présenté par Mme Marie-Pierre de la Gon

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 198 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-254` sur l'amendement n° 1, présenté par Mme Silvana Silvani et plusieurs de ses collègues, à l'article 2 de la proposition de loi relative au droit à l'aide à mouri

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-253` sur l'amendement n° 201 rectifié, présenté par Mme Jocelyne Antoine et plusieurs de ses collègues, à l'article 2 de la proposition de loi relative au droit à l'

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 201 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-252` sur les amendements identiques n° 79 rectifié quater, présenté par M. Guillaume Chevrollier et plusieurs de ses collègues, n° 118 rectifié bis, présenté par Mme

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 79 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-251` sur l'ensemble de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to pass DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-238` sur l'ensemble de la proposition de loi visant à lutter contre l'entrisme islamiste en France

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to pass the bill against Islamist entryism in France as a whole; **Contre** = to reject the bill against Islamist entryism in France as a whole. _(read by the free session judge)_

### [x] `senat-2025-237` sur les amendements identiques n° 7, présenté par Mme Corinne Narassiguin et les membres du groupe Socialiste, Écologiste et Républicain, n° 25, présenté par Mm

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt the identical amendments that delete article 1 of the bill against Islamist entryism; **Contre** = to reject the amendments, keeping article 1 in the bill against Islamist entryism. _(read by the free session judge)_

### [x] `senat-2025-219` sur l'amendement n° 32, présenté par le Gouvernement, à l'article 1er de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'u

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 32 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5729` l'ensemble de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to pass DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5727` l'article 9 de la proposition de loi relative au droit à l'aide à mourir (seconde délibération) (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 9 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5726` l'amendement n° 5 de M. Valletoux à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (seconde délibération) (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 5 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5725` l'article 6 de la proposition de loi relative au droit à l'aide à mourir (seconde délibération) (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 6 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5724` l'amendement n° 4 de M. Valletoux à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (seconde délibération) (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 4 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5723` l'article 4 de la proposition de loi relative au droit à l'aide à mourir (seconde délibération) (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 4 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5722` l'amendement n° 8 de M. Hetzel à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (seconde délibération) (deuxième lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 8 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5721` l'amendement n° 1 du Gouvernement et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (seconde délibéra

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5720` l'amendement n° 3 de M. Valletoux à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (seconde délibération) (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 3 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5719` le sous-amendement n° 6 de Mme Gruet à l'amendement n° 3 de M. Valletoux à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (seconde dél

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 6 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5718` l'amendement n° 273 de M. Bazin au titre de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 273 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5717` l'article 19 bis de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt article 19 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5716` l'article 19 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 19 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5715` l'amendement n° 1245 de Mme de Maistre à l'article 19 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1245 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5714` l'article 18 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 18 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5713` l'amendement n° 394 de Mme Gruet et les amendements identiques suivants à l'article 18 de la proposition de loi relative au droit à l'aide à mourir (deuxième le

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 394 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5712` l'amendement n° 220 de Mme Dogor-Such et les amendements identiques suivants à l'article 18 de la proposition de loi relative au droit à l'aide à mourir (deuxiè

- out of play: Not placeable: Removes words on minors for consistency with article 4; its effect on minors could not be read, so no side is ours.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 220 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5711` l'article 16 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 16 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5710` l'amendement n° 506 de Mme Mansouri et les amendements identiques suivants de suppression de l'article 16 de la proposition de loi relative au droit à l'aide à 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 506 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5709` l'article 15 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt article 15 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5708` l'amendement n° 1890 de M. Bernhardt à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1890 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5707` l'amendement n° 1710 de M. Juvin à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 1710 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5706` l'amendement n° 39 de M. Hetzel à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 39 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5705` l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 17 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5704` l'amendement n° 261 de M. Valletoux à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 261 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5703` le sous-amendement n° 2187 de M. Bentz à l'amendement n° 261 de M. Valletoux à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2187 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5702` le sous-amendement n° 2163 de M. Bazin et les sous-amendements identiques suivants à l'amendement n° 261 de M. Valletoux à l'article 17 (examen prioritaire) de 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2163 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5701` l'amendement n° 393 de Mme Gruet et les amendements identiques suivants à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 393 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5700` l'amendement n° 1587 de Mme Besse à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1587 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5699` l'amendement n° 1008 de Mme Vidal à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1008 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5698` l'amendement n° 1330 de Mme Colin-Oesterlé à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1330 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5697` l'amendement n° 560 de Mme Mansouri et l'amendement identique suivant à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 560 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5696` l'amendement n° 535 de Mme Mansouri à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 535 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5695` l'amendement n° 78 de M. Di Filippo et les amendements identiques suivants à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'ai

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 78 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5694` l'amendement n° 254 de M. Hetzel à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 254 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5693` l'amendement n° 217 (rect.) de Mme Dogor-Such à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 217 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5692` l'amendement n° 948 de Mme Blin à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 948 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5691` l'amendement n° 77 de M. Di Filippo et l'amendement identique suivant à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 77 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5690` l'amendement n° 2019 de M. Bentz à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2019 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5689` l'amendement n° 558 de Mme Mansouri et l'amendement identique suivant à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 558 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5688` l'amendement n° 533 de Mme Mansouri à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 533 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5687` l'amendement n° 2016 de M. Bentz à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2016 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5686` l'amendement n° 390 de Mme Gruet et les amendements identiques suivants à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 390 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5685` l'amendement n° 2008 de M. Bentz à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2008 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5684` l'amendement n° 2005 de M. Bentz à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2005 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5683` l'amendement n° 59 de M. Hetzel à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 59 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5682` l'amendement n° 722 de M. Trébuchet à l'article 17 (examen prioritaire) de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 722 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5681` l'amendement n° 42 de M. Hetzel et les amendements identiques suivants de suppression de l'article 17 (examen prioritaire) de la proposition de loi relative au 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 42 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5680` l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 14 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5679` l'amendement n° 1520 de Mme Pollet à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1520 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5678` l'amendement n° 1743 de M. Casterman à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1743 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5677` l'amendement n° 1983 de M. Bentz à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1983 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5676` l'amendement n° 1982 de M. Bentz à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1982 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5675` l'amendement n° 374 de Mme Gruet et les amendements identiques suivants à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième le

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 374 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5674` l'amendement n° 96 de M. de Lépinau à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 96 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5673` l'amendement n° 1788 de M. Gernigon à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1788 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5672` l'amendement n° 75 de M. Di Filippo et les amendements identiques suivants à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 75 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5671` l'amendement n° 210 de Mme Dogor-Such à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 210 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5670` l'amendement n° 710 de M. Trébuchet et les amendements identiques suivants à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 710 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5669` l'amendement n° 399 de Mme Corneloup et l'amendement identique suivant à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 399 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5668` l'amendement n° 1371 de Mme Tabarot et l'amendement identique suivant à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1371 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5667` l'amendement n° 209 de Mme Dogor-Such et l'amendement identique suivant à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième le

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 209 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5666` l'amendement n° 1527 de M. Juvin à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1527 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5665` l'amendement n° 1267 de M. Neuder et l'amendement identique suivant à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième lectur

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1267 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5664` l'amendement n° 1055 de M. Sitzenstuhl à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1055 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5663` l'amendement n° 707 de M. Trébuchet et les amendements identiques suivants à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (deuxième

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 707 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5662` l'article 13 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 13 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5661` l'amendement n° 705 de M. Trébuchet et les amendements identiques suivants à l'article 13 de la proposition de loi relative au droit à l'aide à mourir (deuxième

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 705 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5660` l'amendement n° 503 de Mme Mansouri et les amendement identiques suivants de suppression de l'article 13 de la proposition de loi relative au droit à l'aide à m

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 503 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5659` l'article 12 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 12 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5658` l'amendement n° 1695 de M. Juvin à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1695 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5657` l'amendement n° 939 de Mme Blin et l'amendement identique suivant à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 939 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5656` l'amendement n° 364 de Mme Gruet et l'amendement identique suivant à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 364 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5655` l'article 11 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 11 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5654` l'amendement n° 361 de Mme Gruet et les amendements identiques suivants à l'article 11 de la proposition de loi relative au droit à l'aide à mourir (deuxième le

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 361 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5653` l'article 10 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 10 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5652` l'amendement n° 1969 de M. Bentz à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 1969 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5651` l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 9 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5650` l'amendement n° 1182 de M. Pilato et les amendements identiques suivants à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième le

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1182 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5649` l'amendement n° 816 de Mme Dogor-Such à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 816 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5648` l'amendement n° 1956 de M. Bentz à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 1956 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5647` l'amendement n° 935 de Mme Blin à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 935 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5646` l'amendement n° 994 de Mme Vidal à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 994 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5645` l'amendement n° 355 de Mme Gruet et les amendements identiques suivants à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 355 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5644` l'amendement n° 415 de Mme Gruet à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 415 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5643` l'amendement n° 1246 de M. Juvin à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1246 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5642` l'amendement n° 34 de M. Hetzel et l'amendement identique suivant à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 34 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5641` l'amendement n° 700 de M. Trébuchet à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 700 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5640` l'amendement n° 1949 de M. Bentz à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1949 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5639` l'amendement n° 1503 de Mme Pollet à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1503 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5638` l'amendement n° 1368 de M. Juvin à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1368 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5637` l'amendement n° 353 de Mme Gruet et les amendements identiques suivants à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 353 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5636` l'amendement n° 110 de Mme Runel et les amendements identiques suivants à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lec

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 110 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5635` l'amendement n° 236 de M. Le Fur et l'amendement identique suivant à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 236 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5634` l'article 8 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 8 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5633` l'amendement n° 203 de Mme Dogor-Such et l'amendement identique suivant à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (deuxième lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 203 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5632` l'amendement n° 1940 de M. Bentz à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1940 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5631` l'article 7 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 7 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5630` l'amendement n° 352 de Mme Gruet et l'amendement identique suivant à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 352 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5628` l'amendement n° 413 de Mme Gruet à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 413 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5627` l'amendement n° 1938 de M. Bentz à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1938 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5626` l'amendement n° 1886 de M. Bernhardt à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1886 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5625` l'amendement n° 351 de Mme Gruet à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 351 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5624` l'amendement n° 350 de Mme Gruet à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 350 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5623` l'amendement n° 349 (rect.) de Mme Gruet à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 349 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5622` l'amendement n° 58 de M. Hetzel et les amendements identiques suivants à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (deuxième lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 58 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5621` l'amendement n° 296 (rect.) de Mme Dubré-Chirat et les amendements identiques suivants à l'article 7 de la proposition de loi relative au droit à l'aide à mouri

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 296 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5620` l'amendement n° 1209 de M. Juvin à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1209 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5619` l'amendement n° 1160 de Mme Erodi à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1160 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5618` l'amendement n° 1179 de Mme Erodi à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1179 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5617` l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 6 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5616` l'amendement n° 807 de Mme Dogor-Such à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 807 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5615` l'amendement n° 1177 de Mme Erodi à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1177 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5614` l'amendement n° 1875 de M. Potier à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1875 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5613` l'amendement n° 73 de M. Di Filippo et les amendements identiques suivants à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 73 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5612` l'amendement n° 1163 de M. Pilato à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1163 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5611` l'amendement n° 107 de Mme Runel et l'amendement identique suivant à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture)

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 107 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5610` l'amendement n° 1339 de Mme Colin-Oesterlé à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1339 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5609` l'amendement n° 118 de M. Renault et les amendements identiques suivants à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième le

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 118 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5608` l'amendement n° 1172 de Mme Leboucher à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1172 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5607` l'amendement n° 1680 de Mme Loir et l'amendement identique suivant à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1680 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5606` l'amendement n° 2172 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2172 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5605` l'amendement n° 2170 de M. Hetzel à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2170 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5604` l'amendement n° 280 de M. Bazin et l'amendement identique suivant à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 280 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5603` l'amendement n° 279 de M. Bazin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 279 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5602` l'amendement n° 653 de M. Hetzel et l'amendement identique suivant à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 653 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5601` l'amendement n° 890 de M. Bazin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 890 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5600` l'amendement n° 1693 de M. Bazin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1693 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5599` l'amendement n° 241 de M. Hetzel et les amendements identiques suivants à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (deuxième lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 241 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5598` l'article 5 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 5 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5597` l'amendement n° 1167 de Mme Leboucher à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1167 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5596` l'amendement n° 2142 de M. Bentz à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2142 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5595` l'amendement n° 333 de Mme Gruet et les amendements identiques suivants à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (deuxième lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 333 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5594` l'amendement n° 329 de Mme Gruet et les amendements identiques suivants à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (deuxième lec

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 329 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5593` l'amendement n° 2034 de M. Bentz à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2034 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5592` l'amendement n° 266 de M. Hetzel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 266 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5591` l'amendement n° 128 de M. Frappé à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 128 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5590` l'amendement n° 2165 de M. Hetzel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2165 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5589` l'amendement n° 416 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 416 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5588` l'amendement n° 804 de Mme Dogor-Such à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- out of play: Not placeable: Deletes a register check on legal protection, from an opponent of the bill: it weakens a safeguard, so it cuts both ways.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 804 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5587` l'amendement n° 409 (2ème rect.) de Mme Gruet et l'amendement identique suivant à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (deux

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 409 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5586` l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 4 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5585` l'amendement n° 1819 de M. Potier à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1819 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5584` l'amendement n° 1173 de M. Clouet à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1173 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5583` l'amendement n° 1310 de M. Juvin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1310 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5582` l'amendement n° 1254 de Mme de Maistre à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1254 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5581` l'amendement n° 14 de M. Hetzel à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 14 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5580` l'amendement n° 635 de Mme Corneloup et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 635 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5579` l'amendement n° 239 de M. Hetzel à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 239 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5578` l'amendement n° 1815 de M. Potier à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1815 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5577` l'amendement n° 2031 de M. Bentz à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2031 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5576` l'amendement n° 294 de Mme Dubré-Chirat à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 294 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5575` l'amendement n° 1706 de Mme Erodi à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1706 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5574` l'amendement n° 1317 de Mme Colin-Oesterlé à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1317 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5573` l'amendement n° 324 de Mme Gruet à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 324 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5572` l'amendement n° 106 de Mme Godard et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 106 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5571` l'amendement n° 1331 de Mme Colin-Oesterlé à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1331 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5570` l'amendement n° 1354 de Mme Firmin le Bodo et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxièm

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1354 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5569` l'amendement n° 92 de M. Le Fur et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 92 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5568` l'amendement n° 277 de M. Bazin et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 277 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5567` l'amendement n° 652 de M. Peu et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lectur

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 652 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5566` l'amendement n° 1175 de M. Pilato à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1175 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5565` l'amendement n° 1126 de M. Juvin et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1126 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5564` l'amendement n° 10 de M. Hetzel et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 10 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5563` l'amendement n° 631 de M. Peu à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 631 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5562` l'amendement n° 318 de Mme Gruet et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 318 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5561` l'amendement n° 1687 de M. Bazin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1687 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5560` l'amendement n° 770 de M. Monnet et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture)

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 770 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5559` l'amendement n° 771 de Mme Lebon et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture)

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 771 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5558` l'amendement n° 851 de M. Sitzenstuhl à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 851 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5557` l'amendement n° 66 de M. Di Filippo et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 66 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5556` l'amendement n° 1296 de M. Lenoir à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1296 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5555` l'amendement n° 9 de M. Hetzel et les amendents identiques suivants de suppression de l'article 4 de la proposition de loi relative au droit à l'aide à mourir (

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 9 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5554` l'amendement n° 1125 de M. Juvin à l'article 3 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1125 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5553` l'amendement n° 446 de Mme Gruet et les amendements identiques suivants à l'article 3 de la proposition de loi relative au droit à l'aide à mourir (deuxième lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 446 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5552` l'amendement n° 65 de M. Di Filippo et les amendements identiques suivants à l'article 3 de la proposition de loi relative au droit à l'aide à mourir (deuxième 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 65 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5551` l'amendement n° 313 de Mme Gruet à l'article 3 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 313 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5550` l'amendement n° 271 de M. Hetzel à l'article 3 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 271 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5549` l'amendement n° 44 de M. Hetzel et l'amendement identique suivant à l'article 3 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 44 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5548` l'amendement n° 8 de M. Hetzel et les amendements identiques suivants de suppression de l'article 3 de la proposition de loi relative au droit à l'aide à mourir

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 8 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5547` l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 2 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5546` l'amendement n° 2093 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2093 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5545` l'amendement n° 1308 de M. Juvin à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1308 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5544` l'amendement n° 408 de Mme Gruet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 408 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5543` l'amendement n° 407 de Mme Gruet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 407 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5542` l'amendement n° 7 de M. Hetzel à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 7 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5541` l'amendement n° 6 de M. Hetzel à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 6 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5540` l'amendement n° 1490 de Mme Pollet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1490 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5539` l'amendement n° 136 de Mme Lorho à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 136 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5538` l'amendement n° 897 de Mme Lorho à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 897 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5537` l'amendement n° 2117 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2117 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5536` l'amendement n° 539 de Mme Mansouri à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 539 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5535` l'amendement n° 514 de Mme Mansouri à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 514 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5534` l'amendement n° 467 de M. de Lépinau à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 467 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5533` l'amendement n° 419 de Mme Hamelet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 419 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5532` l'amendement n° 1700 de Mme Erodi à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1700 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5531` l'amendement n° 1489 de Mme Pollet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1489 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5530` l'amendement n° 466 de M. de Lépinau à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- out of play: Not placeable: Lay volunteers to administer the lethal substance: tabled by an opponent but it widens who may administer death, so it cuts both ways.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 466 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5529` l'amendement n° 135 de Mme Lorho à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 135 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5528` l'amendement n° 103 de Mme Godard et l'amendement identique suivant à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 103 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5527` l'amendement n° 101 de Mme Godard et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième le

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 101 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5526` l'amendement n° 87 de M. Le Fur et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 87 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5525` l'amendement n° 1159 de Mme Leboucher à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1159 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5524` l'amendement n° 1488 de Mme Pollet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1488 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5523` l'amendement n° 445 de Mme Gruet et l'amendement identique suivant à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 445 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5522` l'amendement n° 2109 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2109 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5521` l'amendement n° 418 de Mme Hamelet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 418 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5520` l'amendement n° 134 de Mme Lorho à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 134 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5519` l'amendement n° 5 de M. Hetzel et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lectu

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 5 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5518` l'amendement n° 63 de M. Di Filippo et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 63 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5517` l'amendement n° 186 de Mme Dogor-Such à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 186 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5516` l'amendement n° 2029 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2029 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5515` l'amendement n° 2030 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2030 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5514` l'amendement n° 3 de M. Hetzel et les amendements identiques suivants de suppression de l'article 2 de la proposition de loi relative au droit à l'aide à mourir

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 3 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5513` l'article premier de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = adopted the first article of the assisted dying bill at second reading, which sets out the principle of a right to assisted dying; **Contre** = rejected the first article of the assisted dying bill at second reading. _(read by the free session judge)_

### [x] `an-17-5512` l'amendement n° 511 de Mme Mansouri à l'article premier de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 511 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5511` l'amendement n° 659 de M. Trébuchet à l'article premier de la proposition de loi relative au droit à l'aide à mourir (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 659 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5510` l'amendement n° 1 de M. Hetzel et les amendements identiques suivants de suppression de l'article premier de la proposition de loi relative au droit à l'aide à 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5504` l'amendement n° 64 de Mme Dogor-Such à l'article 18 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 64 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5502` l'article 17 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- out of play: Not placeable: Article 17 of the palliative care bill adopted 147-0: tells no member apart.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt article 17 of DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5501` l'article 16 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- out of play: Not placeable: Article 16 of the palliative care bill adopted 124-0: tells no member apart.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt article 16 of DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5496` l'amendement n° 63 de Mme Dogor-Such et l'amendement identique suivant à l'article 14 de la proposition de loi visant à garantir l'égal accès de tous à l'accomp

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 63 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5495` l'amendement n° 122 de Mme Mansouri à l'article 14 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (d

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 122 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5494` l'amendement n° 205 de M. Bentz à l'article 14 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxi

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 205 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5493` l'amendement n° 62 de Mme Dogor-Such et l'amendement identique suivant à l'article 14 de la proposition de loi visant à garantir l'égal accès de tous à l'accomp

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 62 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5491` l'amendement n° 61 de Mme Dogor-Such et l'amendement identique suivant à l'article 14 de la proposition de loi visant à garantir l'égal accès de tous à l'accomp

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 61 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5488` l'amendement n° 81 de M. Clouet à l'article 14 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxi

- out of play: Not placeable: A mismatched amendment (its text targets another bill's article): no side is ours.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 81 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5485` l'amendement n° 60 de Mme Dogor-Such à l'article 13 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 60 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5484` l'article 12 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 12 of DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5483` l'amendement n° 135 de Mme Lebon et l'amendement identique suivant à l'article 12 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagne

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 135 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5482` l'amendement n° 121 de Mme Mansouri à l'article 11 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (d

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 121 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5481` l'amendement n° 58 de Mme Dogor-Such à l'article 11 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 58 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5479` l'amendement n° 219 du Gouvernement à l'article 10 (supprimé) de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins pa

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 219 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5477` le sous-amendement n° 222 de Mme Pollet à l'amendement n° 219 du Gouvernement à l'article 10 (supprimé) de la proposition de loi visant à garantir l'égal accès 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 222 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5472` l'amendement n° 128 de M. Monnet et l'amendement identique suivant à l'article 7 bis (supprimé) de la proposition de loi visant à garantir l'égal accès de tous 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 128 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5471` l'amendement n° 88 de Mme Erodi à l'article 7 bis (supprimé) de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins pal

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 88 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5470` l'article 7 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 7 of DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5468` l'amendement n° 41 de Mme Loir à l'article 7 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxièm

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 41 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5467` l'amendement n° 39 de Mme Loir et l'amendement identique suivant à l'article 7 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnemen

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 39 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5466` l'amendement n° 40 de Mme Loir à l'article 7 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxièm

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 40 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5465` l'amendement n° 131 de M. Neuder à l'article 7 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxi

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 131 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5463` l'amendement n° 42 de Mme Loir à l'article 7 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxièm

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 42 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5462` l'amendement n° 146 de Mme Firmin Le Bodo de suppression de l'article 7 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et au

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 146 (to delete the provision) to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5461` l'amendement n° 48 de Mme Loir et l'amendement identique suivant à l'article 6 bis (supprimé) de la proposition de loi visant à garantir l'égal accès de tous à 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 48 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5460` l'amendement n° 4 de Mme Dombre Coste et les amendements identiques suivants à l'article 5 (supprimé) de la proposition de loi visant à garantir l'égal accès de

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 4 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5459` l'amendement n° 84 de M. Pilato à l'article 5 (supprimé) de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliat

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 84 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5458` l'article 4 bis de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 4 of DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5457` l'amendement n° 56 de Mme Dogor-Such à l'article 4 bis de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatif

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 56 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5456` l'amendement n° 26 de M. Hetzel et l'amendement identique suivant à l'article 4 bis de la proposition de loi visant à garantir l'égal accès de tous à l'accompag

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 26 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5455` l'amendement n° 45 de Mme Loir à l'article 4 bis de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deu

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 45 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5454` l'amendement n° 44 de Mme Loir à l'article 4 bis de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deu

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 44 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5453` l'amendement n° 82 de M. Clouet à l'article 4 bis de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (de

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 82 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5452` l'article 4 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 4 of DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5451` l'amendement n° 55 de Mme Dogor-Such et l'amendement identique suivant à l'article 4 de la proposition de loi visant à garantir l'égal accès de tous à l'accompa

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 55 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5450` l'amendement n° 3 de Mme Dombre Coste et les amendements identiques suivants à l'article 4 de la proposition de loi visant à garantir l'égal accès de tous à l'a

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 3 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5449` l'amendement n° 154 de M. Pilato à l'article 4 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxi

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 154 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5448` l'amendement n° 124 de M. Monnet à l'article 4 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxi

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 124 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5447` l'article 2 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (deuxième lecture).

- out of play: Not placeable: Article 2 of the palliative care bill adopted 184-1: tells no member apart.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt article 2 of DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5445` l'amendement n° 153 de M. Pilato à l'article premier de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs 

- out of play: Not placeable: Amendment text not read (palliative care bill); no side is ours.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 153 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5444` l'amendement n° 54 de Mme Dogor-Such à l'article premier de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliat

- out of play: Not placeable: Fee excesses for palliative doctors: cuts both ways on access to palliative care.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 54 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5441` l'amendement n° 2 de Mme Dombre Coste et les amendements identiques suivants à l'article premier de la proposition de loi visant à garantir l'égal accès de tous

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5440` l'amendement n° 37 de Mme Loir à l'article premier de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs (d

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 37 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5437` l'amendement n° 51 de Mme Dogor-Such à l'article premier de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliat

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 51 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5436` l'amendement n° 38 de M. Trébuchet à l'article premier de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatif

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 38 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-189` sur l'amendement n° 9 rectifié, présenté par Mme Monique de Marco et les membres du groupe Écologiste - Solidarité et Territoires, à l'article 4 de la propositi

- out of play: Not placeable: Academic freedom bill: a group-only amendment (GEST 16) whose text was not read; no side is ours.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = adopting the Ecologist group's amendment 9 to article 4 of the bill on recognising and protecting the academic freedom of university staff, teachers and researchers; **Contre** = rejecting amendment 9 to article 4 of the academic freedom bill, leaving that article as it stood. _(read by the free session judge)_

### [x] `senat-2025-188` sur l'amendement n° 5 rectifié quinquies, présenté par M. Max Brisson et plusieurs de ses collègues, tendant à supprimer l'article 2 de la proposition de loi vi

- out of play: Not placeable: Academic freedom bill: deleting article 2 as redundant; no free-speech stake either way.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = adopting amendment 5, which deletes article 2 from the bill on recognising and protecting the academic freedom of university staff, teachers and researchers; **Contre** = rejecting amendment 5, so article 2 stays in the academic freedom bill. _(read by the free session judge)_

### [x] `senat-2025-187` sur l'amendement n° 8 rectifié, présenté par Mme Monique de Marco et les membres du groupe Écologiste - Solidarité et Territoires, à l'article 1er de la proposi

- out of play: Not placeable: Academic freedom bill: a group-only amendment (GEST 16) whose text was not read; no side is ours.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = adopting the Ecologist group's amendment 8 to article 1 of the bill on recognising and protecting the academic freedom of university staff, teachers and researchers; **Contre** = rejecting amendment 8 to article 1 of the academic freedom bill, leaving that article as it stood. _(read by the free session judge)_

### [x] `senat-2025-185` sur l'ensemble de la proposition de loi visant à prohiber l'achat de services sexuels virtuels personnalisés et à lutter contre le proxénétisme en ligne

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = passing the whole bill that bans buying personalised virtual sexual services and tackles online pimping; **Contre** = voting against the whole bill that bans buying personalised virtual sexual services and tackles online pimping. _(read by the free session judge)_

### [x] `senat-2025-170` sur l'ensemble de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to pass DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-169` sur l'ensemble de la proposition de loi relative au droit à l'aide à mourir

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to pass DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5244` l'ensemble de la proposition de loi visant à réparer les préjudices causés par la transplantation de mineurs de La Réunion en France hexagonale de 1962 à 1984 (

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: 'transplantation' of children, not organs; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Pour** = passing at first reading the whole bill to make amends for the harm done by moving children from Réunion to mainland France between 1962 and 1984; **Contre** = voting against the whole bill to make amends for the harm done by moving children from Réunion to mainland France from 1962 to 1984. _(read by the free session judge)_

### [x] `senat-2025-168` sur les amendements identiques n° 78 rectifié, présenté par Mme Jocelyne Antoine et plusieurs de ses collègues, et n° 108 rectifié bis, présenté par M. Daniel G

- out of play: Not placeable: Palliative care bill (Senate): amendment text not read and the split was on the bill's detail, not assisted dying.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 78 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-167` sur l'amendement n° 50 rectifié, présenté par Mme Annie Le Houerou et les membres du groupe Socialiste, Écologiste et Républicain, à l'article 8 de la propositi

- out of play: Not placeable: Palliative care bill (Senate): amendment text not read and the split was on the bill's detail, not assisted dying.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 50 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-166` sur les amendements identiques n° 47, présenté par M. Jean-Luc Fichet et les membres du groupe Socialiste, Écologiste et Républicain, et n° 86, présenté par Mme

- out of play: Not placeable: Palliative care bill (Senate): amendment text not read and the split was on the bill's detail, not assisted dying.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 47 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-165` sur l'amendement n° 22 rectifié, présenté par Mme Guylène Pantel et plusieurs de ses collègues, tendant à rétablir l'article 5 de la proposition de loi visant à

- out of play: Not placeable: Palliative care bill (Senate): amendment text not read and the split was on the bill's detail, not assisted dying.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 22 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-164` sur l'article 4 de la proposition de loi visant à garantir l'égal accès de tous à l'accompagnement et aux soins palliatifs

- out of play: Not placeable: Palliative care bill (Senate) article 4: text not read; the split was on the bill's detail, not assisted dying.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt article 4 of DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-163` sur les amendements identiques n° 72 rectifié, présenté par Mme Anne Souyris et plusieurs de ses collègues, et n° 85, présenté par Mme Silvana Silvani et les me

- out of play: Not placeable: Palliative care bill (Senate): amendment text not read and the split was on the bill's detail, not assisted dying.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 72 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-162` sur l'amendement n° 46 rectifié, présenté par M. Jean-Luc Fichet et les membres du groupe Socialiste, Écologiste et Républicain, à l'article 4 de la proposition

- out of play: Not placeable: Palliative care bill (Senate): amendment text not read and the split was on the bill's detail, not assisted dying.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 46 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-161` sur les amendements identiques n° 37, présenté par Mme Marion Canalès et les membres du groupe Socialiste, Écologiste et Républicain, et n° 82, présenté par Mme

- out of play: Not placeable: Palliative care bill (Senate): amendment text not read and the split was on the bill's detail, not assisted dying.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 37 to DLR5L17N51672 (Soins palliatifs et d'accompagnement, the companion bill to the aide a mourir law; promulgated 26 May 2026); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5192` l'ensemble de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des réseaux sociaux (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to pass DLR5L17N53187 (the under-15 social media rule and age checks) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5167` l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des réseaux sociaux (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = adopted the first article of the bill protecting minors from social media risks (the under-15 rules), at first reading; **Contre** = rejected the first article of the bill protecting minors from social media risks. _(read by the free session judge)_

### [x] `an-17-5166` l'amendement n° 43 de M. Pérez à l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des rése

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 43 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5165` l'amendement n° 42 de M. Pérez à l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation des rése

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 42 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5164` l'amendement n° 13 de M. Saint-Martin et l'amendement identique suivant à l'article premier de la proposition de loi visant à protéger les mineurs des risques a

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 13 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5161` l'amendement n° 46 du Gouvernement et les amendements identiques suivants à l'article premier de la proposition de loi visant à protéger les mineurs des risques

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 46 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5160` le sous-amendement n° 123 de M. Delaporte et le sous-amendement identique suivant à l'amendement n° 46 du Gouvernement à l'article premier de la proposition de 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 123 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5159` le sous-amendement n° 122 de M. Delaporte et le sous-amendement identique suivant à l'amendement n° 46 du Gouvernement à l'article premier de la proposition de 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 122 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5158` le sous-amendement n° 126 de M. Gustave à l'amendement n° 46 du Gouvernement à l'article premier de la proposition de loi visant à protéger les mineurs des risq

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 126 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5157` l'amendement n° 7 de M. Saint-Martin à l'article premier de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utilisation de

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 7 to DLR5L17N53187 (the under-15 social media rule and age checks); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-5156` sur la motion de rejet préalable, déposée par Mme Mathilde Panot, de la proposition de loi visant à protéger les mineurs des risques auxquels les expose l'utili

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to reject DLR5L17N53187 (the under-15 social media rule and age checks) outright at this stage (a motion to reject); **Contre** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-160` sur les amendements identiques n° 232 rectifié ter, présenté par Mme Annie Le Houerou et plusieurs de ses collègues, n° 271 rectifié, présenté par Mme Anne Souy

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 232 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-159` sur l'amendement 72 rectifié quater, présenté par Mme Anne Chain-Larché et plusieurs de ses collègues, à l'article 3 de la proposition de loi relative au droit 

- out of play: Not placeable: Amendment text not read; the vote split across camps (123 abstentions), so no side is ours.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 72 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-158` sur les amendements identiques n° 11 rectifié ter, présenté par M. Francis Szpiner et plusieurs de ses collègues, et n° 96 rectifié quater, présenté par M. Emma

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 11 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-157` sur l'article 4 de la proposition de loi relative au droit à l'aide à mourir

- out of play: Not placeable: Article 4 as the Senate drafted it: opponents split (31 Les Republicains Contre to refuse any access, the left Contre as too narrow), so no side is ours.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt article 4 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-156` sur l'amendement n° 165 rectifié bis, présenté par M. Bernard Fialaire et plusieurs de ses collègues, à l'article 4 de la proposition de loi relative au droit à

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 165 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-155` sur l'amendement n° 254 rectifié, présenté par Mme Anne Souyris et les membres du groupe Écologiste - Solidarité et Territoires, à l'article 4 de la proposition

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 254 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-154` sur les amendements identiques n° 55 rectifié, présenté par M. Olivier Henno et plusieurs de ses collègues, et n° 141 rectifié, présenté par M. Bernard Jomier e

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 55 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-153` sur l'amendement n° 283 rectifié, présenté par Mme Silvana Silvani et plusieurs de ses collègues, à l'article 4 de la proposition de loi relative au droit à l'a

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 283 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-152` sur l'amendement n° 253 rectifié, présenté par Mme Anne Souyris et les membres du groupe Écologiste - Solidarité et Territoires, à l'article 4 de la proposition

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 253 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-151` sur l'amendement n° 186 rectifié, présenté par Mme Véronique Guillotin et plusieurs de ses collègues, à l'article 4 de la proposition de loi relative au droit à

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 186 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-150` sur les amendements identiques n° 209 rectifié ter, présenté par Mme Marie-Pierre de la Gontrie et plusieurs de ses collègues, n° 246 rectifié bis, présenté par

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 209 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-149` sur l'amendement n° 328 rectifié ter, présenté par M. Olivier Cadic et plusieurs de ses collègues, à l'article 4 de la proposition de loi relative au droit à l'

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 328 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2025-148` sur l'amendement n° 208 rectifié quater, présenté par Mme Marie-Pierre de la Gontrie et plusieurs de ses collègues, à l'article 4 de la proposition de loi relat

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 208 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-4838` l'article 2 de la proposition de loi visant à reconnaître le préjudice subi par les personnes condamnées sur le fondement de la législation pénalisant l'avortem

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 2 of the bill recognising the harm done to women convicted under the old abortion ban, and to all women, before the 1975 abortion law; **Contre** = to reject article 2 of that bill, leaving it out of the text. _(read by the free session judge)_

### [x] `an-17-2107` l’ensemble de la proposition de loi relative au droit à l’aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to pass DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2103` l'article 19 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt article 19 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2102` l'article 18 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- out of play: Not placeable: Article 18 adopted with the opponents abstaining; its text was not read, so no side is ours.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt article 18 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2101` l'amendement n° 862 de M. Valletoux et l'amendement identique suivant après l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 862 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2100` le sous-amendement n° 2733 de Mme Vidal à l'amendement n° 862 de M. Valletoux et à l'amendement identique suivant après l'article 17 de la proposition de loi re

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2733 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2099` l'amendement n° 2019 de M. Trébuchet après l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2019 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2098` l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 17 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2097` l'amendement n° 2361 de M. Odoul à l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2361 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2096` l'amendement n° 109 de M. Di Filippo et les amendements identiques suivants à l'article 17 de la proposition de loi relative au droit à l'aide à mourir (premièr

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 109 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2095` l'amendement n° 240 de Mme Lorho à l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 240 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2094` l'amendement n° 477 de Mme Leboucher à l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 477 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2093` l'amendement n° 241 (rect.) de Mme Lorho à l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 241 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2092` l'amendement n° 239 de Mme Lorho à l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 239 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2091` l'amendement n° 238 de Mme Lorho à l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 238 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2090` l'amendement n° 2408 de M. Bernhardt à l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2408 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2089` l'amendement n° 1955 de Mme Pollet à l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1955 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2087` l'amendement n° 2608 de M. Juvin à l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 2608 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2086` l'amendement n° 586 de Mme Battistel et les amendements identiques suivants à l'article 17 de la proposition de loi relative au droit à l'aide à mourir (premièr

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 586 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2085` l'amendement n° 2604 de M. Juvin à l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2604 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2084` l'amendement n° 2021 de M. Trébuchet à l'article 17 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2021 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2083` l'amendement de suppression n° 76 de M. Hetzel et les amendements identiques suivants à l'article 17 de la proposition de loi relative au droit à l'aide à mouri

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 76 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2082` l'article 16 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 16 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2080` l'amendement n° 236 de Mme Lorho à l'article 16 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 236 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2077` l'amendement de suppression n° 75 de M. Hetzel et les amendements identiques suivants à l'article 16 de la proposition de loi relative au droit à l'aide à mouri

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 75 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2076` l'article 15 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 15 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2074` l'amendement n° 1220 de M. Bentz à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1220 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2073` l'amendement n° 1217 de M. Bentz à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1217 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2072` l'amendement n° 1215 de M. Bentz à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1215 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2071` l'amendement n° 1301 de M. Bentz à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1301 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2070` l'amendement n° 74 de M. Hetzel et les amendements identiques suivants à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (première lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 74 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2069` l'amendement n° 1299 de M. Bentz à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1299 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2068` l'amendement n° 234 de Mme Lorho à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 234 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2067` l'amendement n° 1204 de M. Bentz à l'article 15 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1204 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2066` l'article 14 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- out of play: Not placeable: Article 14 (a conscience clause with a duty to refer) adopted 126-10: the bill's opponents voted for it too, so it tells no member apart.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt article 14 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2065` l'amendement n° 2556 de M. Juvin à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2556 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2064` l'amendement n° 1196 de M. Bentz à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1196 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2063` l'amendement n° 1352 de M. Verny à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1352 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2062` l'amendement n° 377 de M. Simion à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 377 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2061` l'amendement n° 620 de Mme Dogor-Such à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 620 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2060` l'amendement n° 2123 de M. Verny à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2123 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2059` l'amendement n° 1686 de M. Bazin et l'amendement identique suivant à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (première lecture

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1686 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2058` l'amendement n° 1495 de M. Verny à l'article 14 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1495 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2057` l'article 13 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 13 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2056` l'amendement n° 2014 de M. Trébuchet et l'amendement identique suivant à l'article 13 de la proposition de loi relative au droit à l'aide à mourir (première lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2014 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2055` l'amendement de suppression n° 68 de M. Hetzel et les amendements identiques suivants à l'article 13 de la proposition de loi relative au droit à l'aide à mouri

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 68 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2054` l'article 12 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 12 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2051` l'amendement n° 1895 de M. Monnet à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1895 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2050` l'amendement n° 699 de Mme Blin et l'amendement identique suivant à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (première lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 699 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2049` l'amendement n° 1398 de M. Verny à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1398 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2048` l'amendement n° 1885 de M. Allégret-Pilot à l'article 12 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1885 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2047` l'article 11 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 11 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2043` l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 10 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2041` l'amendement n° 2259 de M. Verny à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2259 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2040` l'amendement n° 2406 de M. Bernhardt à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2406 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2039` l'amendement n° 1295 de M. Bentz à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1295 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2038` l'amendement n° 2321 de M. Verny à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2321 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2037` l'amendement n° 2325 de M. Verny à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2325 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2036` l'amendement n° 1472 de M. Renault à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1472 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2035` l'amendement n° 2438 de M. Verny à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2438 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2034` l'amendement n° 2324 de M. Verny à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2324 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2033` l'amendement n° 2329 de M. de Lépinau à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2329 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2032` l'amendement n° 2330 de M. de Lépinau à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2330 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2031` l'amendement n° 2342 de M. Verny à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2342 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2030` l'amendement n° 2413 de M. Verny à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2413 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2029` l'amendement n° 1855 de M. Allégret-Pilot à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1855 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2027` l'amendement n° 2294 de M. Verny à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2294 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2026` l'amendement n° 588 de Mme Le Peih à l'article 10 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 588 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2025` l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 9 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2024` l'amendement n° 260 de Mme Corneloup et les amendements identiques suivants à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 260 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2023` l'amendement n° 1670 de M. Bazin à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1670 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2020` l'amendement n° 1846 de M. Allégret-Pilot à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1846 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2019` l'amendement n° 520 de Mme Gruet et l'amendement identique suivant à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 520 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2018` l'amendement n° 1668 de M. Bazin à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1668 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2017` l'amendement n° 1669 de M. Bazin à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1669 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2016` l'amendement n° 556 de Mme Vidal à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 556 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2015` l'amendement n° 230 de Mme Lorho à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 230 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2014` l'amendement n° 63 de M. Hetzel et les amendements identiques suivants à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 63 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2013` l'amendement n° 2622 de M. Juvin à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2622 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2012` l'amendement n° 698 de Mme Blin et l'amendement identique suivant à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 698 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2011` l'amendement n° 2541 de M. Juvin à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2541 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2010` l'amendement n° 1377 de M. Sansu et l'amendement identique suivant à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture)

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1377 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2009` l'amendement n° 1833 de M. Allégret-Pilot à l'article 9 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1833 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2008` l'amendement de suppression n° 61 de M. Hetzel et les amendements identiques suivants à l'article 9 de la proposition de loi relative au droit à l'aide à mourir

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 61 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2007` l'article 8 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 8 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2006` l'amendement n° 1664 de M. Bazin à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1664 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2005` l'amendement n° 553 de Mme Vidal à l'article 8 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 553 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2004` l'amendement de suppression n° 58 de M. Hetzel et les amendements identiques suivants à l'article 8 de la proposition de loi relative au droit à l'aide à mourir

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 58 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2003` l'article 7 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 7 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2002` l'amendement n° 1413 de M. Verny à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1413 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2001` l'amendement n° 864 de Mme Sicard à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 864 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-2000` l'amendement n° 2403 de M. Bernhardt à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2403 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1999` l'amendement n° 2011 de M. Trébuchet à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2011 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1998` l'amendement n° 746 de Mme Runel à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 746 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1997` l'amendement n° 1893 de M. Monnet à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1893 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1996` l'amendement n° 2118 de M. Allégret-Pilot à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2118 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1995` l'amendement n° 2103 de M. Allégret-Pilot à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2103 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1994` l'amendement n° 2652 rectifié du Gouvernement à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2652 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1993` l'amendement n° 2548 de M. Juvin à l'article 7 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2548 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1992` l'amendement n° 52 de M. Hetzel et les amendements identiques suivants de suppression de l'article 7 de la proposition de loi relative au droit à l'aide à mouri

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 52 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1991` l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 6 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1990` l'amendement n° 226 de Mme Lorho à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 226 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1989` l'amendement n° 2115 de Mme Simonnet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2115 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1988` l'amendement n° 2651 du Gouvernement à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 2651 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1987` l'amendement n° 1290 de M. Bentz à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1290 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1986` l'amendement n° 1840 de M. Allégret-Pilot à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1840 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1985` l'amendement n° 2649 du Gouvernement et les amendements identiques suivants à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2649 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1984` l'amendement n° 694 de Mme Blin et les amendements identiques suivants à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 694 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1983` l'amendement n° 1652 de M. Bazin et l'amendement identique suivant à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1652 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1982` l'amendement n° 2009 de M. Trébuchet et l'amendement identique suivant à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2009 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1981` l'amendement n° 1830 de M. Verny à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1830 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1980` l'amendement n° 2158 de M. Allegret-Pilot à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2158 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1979` l'amendement n° 2331 de M. de Lépinau à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2331 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1978` l'amendement n° 1058 de M. Ménagé à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1058 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1976` l'amendement n° 1944 de Mme Pollet à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1944 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1975` l'amendement n° 1465 de Mme Firmin Le Bodo à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1465 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1974` l'amendement n° 2442 de M. Michoux à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2442 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1973` l'amendement n° 1904 de M. Allégret-Pilot à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1904 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1972` l'amendement n° 223 de Mme Lorho à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 223 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1971` l'amendement n° 2332 de M. de Lépinau à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2332 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1970` l'amendement n° 2128 de Mme Leboucher à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2128 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1969` l'amendement n° 1406 de M. Frappé à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1406 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1968` l'amendement n° 2436 de Mme Vidal à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2436 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1967` l'amendement n° 2505 de M. Juvin à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2505 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1966` l'amendement n° 2665 de M. Hetzel à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2665 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1965` l'amendement n° 2657 du Gouvernement à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2657 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1964` le sous-amendement n° 2674 de M. Hetzel et le sous-amendement identique suivant à l'amendement n° 2657 du Gouvernement à l'article 6 de la proposition de loi re

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 2674 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1963` le sous-amendement n° 2672 de M. Hetzel à l'amendement n° 2657 du Gouvernement à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (premi

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2672 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1962` le sous-amendement n° 2671 de M. Hetzel et le sous-amendement identique suivant à l'amendement n° 2657 du Gouvernement à l'article 6 de la proposition de loi re

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2671 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1961` le sous-amendement n° 2673 de M. Hetzel à l'amendement n° 2657 du Gouvernement à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (premi

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2673 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1960` le sous-amendement n° 2712 de M. Juvin à l'amendement n° 2657 du Gouvernement à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (premiè

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 2712 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1959` le sous-amendement n° 2711 de M. Juvin à l'amendement n° 2657 du Gouvernement à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (premiè

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 2711 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1958` le sous-amendement n° 1057 de M. Ménagé à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1057 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1957` l'amendement n° 1722 (rect.) de M. Valletoux et l'amendement identique suivant à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (premi

- Pour -1 / Contre +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 1722 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1956` le sous-amendement n° 2718 de M. Monnet et le sous-amendement identique suivant à l'amendement n° 1722 (rect.) de M. Valletoux à l'article 6 de la proposition d

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2718 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1955` le sous-amendement n° 2707 de M. Juvin et le sous-amendement identique suivant à l'amendement n° 1722 (rect.) de M. Valletoux à l'article 6 de la proposition de

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2707 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1953` l'amendement n° 1056 de M. Ménagé à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1056 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1952` l'amendement n° 1823 (rect.) de Mme Colin-Oesterlé à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1823 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1951` l'amendement n° 1461 de Mme Colin-Oesterlé à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1461 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1950` l'amendement n° 1460 de Mme Colin-Oesterlé à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1460 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1949` l'amendement n° 2334 de M. de Lépinau à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2334 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1948` l'amendement n° 93 de M. Di Filippo à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 93 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1947` l'amendement n° 2153 de Mme Erodi à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2153 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1945` l'amendement n° 612 de Mme Dogor-Such à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 612 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1944` l'amendement n° 153 de M. Le Fur et les amendements identiques suivants à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 153 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1943` l'amendement n° 2400 de M. Bernhardt à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 2400 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1942` l'amendement n° 1730 de M. Allégret-Pilot à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1730 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1941` l'amendement n° 689 de Mme Blin et l'amendement identique suivant à l'article 6 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 689 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1940` l'amendement de suppression n° 42 de M. Hetzel et les amendements identiques suivants à l'article 6 de la proposition de loi relative au droit à l'aide à mourir

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 42 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1939` l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 5 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1938` l'amendement n° 2464 de M. Fuchs à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2464 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1937` l'amendement n° 1818 de Mme Colin-Oesterlé à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1818 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1936` l'amendement n° 151 de M. Le Fur et les amendements identiques suivants à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 151 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1934` l'amendement n° 609 de Mme Dogor-Such à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 609 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1933` l'amendement n° 1547 de M. Verny à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1547 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1932` l'amendement n° 216 de Mme Lorho à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 216 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1931` l'amendement n° 716 de M. Portier à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 716 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1929` l'amendement n° 97 de M. Di Filippo et les amendements identiques suivants à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 97 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1928` l'amendement n° 1627 de M. Bazin à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1627 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1927` l'amendement n° 2119 de Mme Leboucher à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2119 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1926` l'amendement n° 1799 de Mme Battistel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1799 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1925` l'amendement n° 339 de Mme Runel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 339 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1924` l'amendement n° 1803 de Mme Colin-Oesterlé et l'amendement identique suivant à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (premièr

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1803 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1923` l'amendement n° 1458 de Mme Colin-Oesterlé à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1458 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1922` l'amendement n° 2007 de M. Trébuchet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2007 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1921` l'amendement n° 2516 de M. Juvin à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2516 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1919` l'amendement n° 2440 de M. Michoux à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2440 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1918` l'amendement n° 338 de Mme Runel à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 338 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1917` l'amendement n° 2503 de M. Juvin à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2503 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1916` l'amendement n° 1482 de M. Verny à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1482 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1915` l'amendement n° 1404 de M. Frappé à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1404 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1914` l'amendement n° 1189 de M. Bentz et l'amendement identique suivant à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1189 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1913` l'amendement n° 1942 de Mme Pollet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1942 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1912` l'amendement n° 213 de Mme Lorho à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 213 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1911` l'amendement n° 2272 de Mme Loir à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2272 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1910` l'amendement n° 688 de Mme Blin et l'amendement identique suivant à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 688 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1909` l'amendement n° 295 de Mme Hamelet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 295 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1908` l'amendement n° 2069 de M. Mazaury à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2069 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1907` l'amendement n° 1275 de M. Bentz à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1275 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1906` l'amendement n° 403 de Mme Gruet à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 403 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1905` l'amendement n° 2129 de M. Lauzzana à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2129 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1904` l'amendement n° 1797 de Mme Battistel et l'amendement identique suivant à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lec

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1797 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1903` l'amendement n° 1416 de M. Verny à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1416 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1902` l'amendement n° 420 de Mme Darrieussecq à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 420 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1901` l'amendement n° 1619 de M. Bazin à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1619 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1899` l'amendement n° 2515 de M. Juvin à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2515 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1898` l'amendement n° 657 de Mme Pirès Beaune à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 657 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1897` l'amendement n° 35 de M. Hetzel et les amendements identiques suivants à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 35 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1896` l'amendement n° 2702 du Gouvernement à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2702 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1895` l'amendement n° 1620 de M. Isaac-Sibille à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1620 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1894` l'amendement n° 89 de M. Isaac-Sibille à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 89 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1893` l'amendement n° 501 de Mme Gruet et l'amendement identique suivant à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 501 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1892` l'amendement n° 607 de Mme Dogor-Such à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 607 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1891` l'amendement n° 1618 de M. Bazin à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1618 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1890` l'amendement n° 1367 de M. Sansu à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1367 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1889` l'amendement n° 2381 de Mme Barèges à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2381 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1888` l'amendement n° 33 de M. Hetzel et l'amendement identique suivant à l'article 5 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 33 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1887` l'amendement de suppression n° 32 de M. Hetzel et les amendements identiques suivants à l'article 5 de la proposition de loi relative au droit à l'aide à mourir

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 32 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1886` l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 4 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1885` l'amendement n° 2335 de M. de Lépinau à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2335 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1884` l'amendement n° 1940 de Mme Pollet à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1940 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1883` l'amendement n° 141 de M. Le Fur et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 141 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1882` l'amendement n° 1010 de M. Verny à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1010 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1881` l'amendement n° 2589 de M. Juvin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2589 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1880` l'amendement n° 28 de M. Hetzel à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 28 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1879` l'amendement n° 2633 de Mme Ricourt Vaginay à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2633 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1878` l'amendement n° 1716 de M. Lenoir à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1716 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1877` l'amendement n° 29 de M. Hetzel à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 29 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1876` l'amendement n° 2396 de Mme Erodi à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2396 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1875` l'amendement n° 2580 de M. Juvin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 2580 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1874` l'amendement n° 26 de M. Hetzel et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 26 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1873` l'amendement n° 2005 de M. Trébuchet à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2005 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1872` l'amendement n° 2558 de M. Juvin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2558 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1871` l'amendement n° 1273 de M. Bentz à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1273 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1870` l'amendement n° 1612 de M. Bazin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1612 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1869` l'amendement n° 2581 de M. Juvin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2581 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1868` l'amendement n° 2619 de M. Juvin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2619 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1867` l'amendement n° 1613 de M. Bazin à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1613 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1866` l'amendement n° 30 de M. Hetzel et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 30 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1865` l'amendement n° 685 de Mme Blin et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 685 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1864` l'amendement n° 1457 de Mme Colin-Oesterlé à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1457 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1863` l'amendement n° 2345 de M. Odoul à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2345 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1862` l'amendement n° 142 de M. Le Fur et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 142 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1861` l'amendement n° 1856 de M. Monnet à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1856 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1860` l'amendement n° 872 de M. Verny à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 872 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1859` l'amendement n° 25 de M. Hetzel et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 25 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1858` l'amendement n° 461 de M. de Courson à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 461 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1857` l'amendement n° 597 de M. Guedj et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 597 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1856` l'amendement n° 136 rectifié de Mme Dubré-Chirat à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 136 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1855` l'amendement n° 1918 de Mme Simonnet à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1918 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1854` l'amendement n° 1452 de M. Potier et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1452 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1853` l'amendement n° 1268 de M. Bentz à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1268 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1852` l'amendement n° 395 de Mme Gruet à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 395 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1851` l'amendement n° 1714 de M. Lenoir à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1714 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1850` l'amendement n° 1453 de Mme Colin-Oesterlé à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1453 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1849` l'amendement n° 1034 de M. Verny à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1034 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1848` l'amendement n° 211 de Mme Lorho et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 211 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1847` l'amendement n° 210 de Mme Lorho à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 210 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1846` l'amendement n° 24 de M. Hetzel et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 24 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1845` l'amendement n° 1938 de Mme Pollet à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1938 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1844` l'amendement n° 2269 de Mme Loir à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2269 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1843` l'amendement n° 1267 de M. Bentz à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1267 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1842` l'amendement n° 1324 de M. Verny à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1324 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1841` l'amendement n° 1454 de Mme Colin-Oesterlé à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1454 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1840` l'amendement n° 209 de Mme Lorho et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 209 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1839` l'amendement n° 2471 de Mme Ranc à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2471 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1838` l'amendement n° 1031 de M. Verny à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1031 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1837` l'amendement n° 1455 de Mme Colin-Oesterlé à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1455 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1836` l'amendement n° 1052 de M. Ménagé à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1052 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1835` l'amendement n° 87 de M. Isaac-Sibille et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (premiè

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 87 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1834` l'amendement n° 137 de M. Le Fur et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 137 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1833` l'amendement n° 96 de M. Di Filippo et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 96 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1832` l'amendement n° 22 de M.Hetzel et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lectu

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 22 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1831` l'amendement n° 133 de M. Le Fur et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 133 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1830` l'amendement n° 1606 de M. Bazin et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1606 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1829` l'amendement n° 2676 du Gouvernement et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lect

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2676 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1828` le sous-amendement n° 2696 de M. Isaac-Sibille à l'amendement n° 2676 du Gouvernement et à l'amendement identique suivant à l'article 4 de la proposition de loi

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2696 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1827` l'amendement n° 21 de M. Hetzel et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 21 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1826` l'amendement n° 131 de M. Le Fur et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 131 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1825` l'amendement n° 1319 de M. Verny et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture)

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1319 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1824` l'amendement n° 208 de Mme Lorho à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 208 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1823` l'amendement n° 2398 de M. Bernhardt à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2398 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1822` l'amendement n° 20 de M. Hetzel et l'amemdement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 20 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1821` l'amendement n° 19 de M. Hetzel à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 19 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1820` l'amendement n° 1333 de M. Verny à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1333 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1819` l'amendement n° 490 de M. Isaac-Sibille et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (premi

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 490 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1818` l'amendement n° 1265 de M. Bentz à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1265 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1817` l'amendement n° 1263 de M. Bentz à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1263 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1816` l'amendement n° 744 de Mme Laernoes et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lectu

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 744 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1815` l'amendement n° 592 de Mme Godard à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 592 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1814` l'amendement n° 1447 de M. Monnet et l'amendement identique suivant à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1447 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1813` l'amendement n° 2257 de M. Pilato à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2257 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1812` l'amendement n° 2258 de M. Clouet à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2258 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1811` l'amendement n° 677 de Mme Dupont à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 677 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1810` l'amendement n° 2233 de Mme Leboucher à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2233 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1809` l'amendement n° 164 de M. Le Fur et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir (première lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 164 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1808` l'amendement de suppression n° 18 de M. Hetzel et les amendements identiques suivants à l'article 4 de la proposition de loi relative au droit à l'aide à mourir

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 18 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1807` l'article 3 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 3 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1806` l'amendement de suppression n° 17 de M. Hetzel et les amendements identiques suivants à l'article 3 de la proposition de loi relative au droit à l'aide à mourir

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 17 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1805` l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt article 2 of DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1804` l'amendement n° 534 de Mme Vidal à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 534 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1803` l'amendement n° 14 de M. Hetzel et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 14 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1802` l'amendement n° 2232 de Mme Erodi à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2232 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1801` l'amendement n° 839 de M. Sitzenstuhl à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 839 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1800` l'amendement n° 2650 du Gouvernement et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2650 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1799` l'amendement n° 382 de Mme Godard à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 382 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1798` l'amendement n° 13 de M. Hetzel et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lect

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 13 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1797` l'amendement n° 2496 de M. Juvin à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2496 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1796` l'amendement n° 1254 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 1254 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1795` l'amendement n° 1251 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1251 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1794` l'amendement n° 590 de Mme Godard et l'amendement identique suivant à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 590 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1793` l'amendement n° 1888 de Mme Simonnet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1888 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1792` l'amendement n° 1894 de Mme Simonnet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1894 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1791` l'amendement n° 1883 de Mme Simonnet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1883 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1790` l'amendement n° 1252 de M.Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 1252 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1789` l'amendement n° 386 de Mme Gruet et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 386 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1788` l'amendement n° 835 de M. Sitzenstuhl et l'amendement identique suivant à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 835 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1787` l'amendement n° 383 de Mme Justine Gruet et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (prem

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 383 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1786` l'amendement n° 869 de M. Sitzenstuhl à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 869 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1785` l'amendement n° 10 de M. Hetzel à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 10 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1784` l'amendement n° 204 de Mme Lorho à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 204 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1783` l'amendement n° 309 de Mme Corneloup et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 309 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1782` l'amendement n° 752 de M. Rodwell et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première le

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 752 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1781` l'amendement n° 1249 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 1249 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1780` l'amendement n° 1248 de M. Bentz à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +1 / Contre -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = to adopt amendment 1248 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1779` l'amendement n° 9 de M. Hetzel et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lectu

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 9 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1778` l'amendement n° 495 de Mme Gruet et les amendements identiques suivants à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lec

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 495 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1777` l'amendement n° 290 de Mme Sylvie Bonnet et l'amendement identique suivant à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première 

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 290 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1776` l'amendement n° 2000 de M. Trébuchet à l'article 2 de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 2000 to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1775` l'amendement n° 4 de M. Sitzenstuhl et les amendements identiques suivants de suppression de l'article 2 de la proposition de loi relative au droit à l'aide à m

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 4 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `an-17-1774` l'article premier de la proposition de loi relative au droit à l'aide à mourir (première lecture).

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = adopted the first article of the assisted dying bill at first reading, which sets out the principle of a right to assisted dying; **Contre** = rejected the first article of the assisted dying bill at first reading. _(read by the free session judge)_

### [x] `an-17-1773` l'amendement n° 3 de M. Sitzenstuhl et les amendements identiques suivants de suppression de l'article premier de la proposition de loi relative au droit à l'ai

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to adopt amendment 3 (to delete the provision) to DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')); **Contre** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `senat-2024-199` sur l'ensemble de la proposition de loi visant à assurer le respect du principe de laïcité dans le sport

- Pour +2 / Contre -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = voted to pass, as a whole, the bill on upholding the principle of secularism in sport; **Contre** = voted against passing the bill on upholding the principle of secularism in sport. _(read by the free session judge)_

### [x] `senat-2024-198` sur l'article 1er de la proposition de loi visant à assurer le respect du principe de laïcité dans le sport

- Pour +2 / Contre -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = voted to adopt article 1 of the bill on upholding the principle of secularism in sport; **Contre** = voted against adopting article 1 of the bill on upholding the principle of secularism in sport. _(read by the free session judge)_

### [x] `senat-2024-197` sur les amendements identiques n° 4, présenté par Mme Sylvie Robert et les membres du groupe Socialiste, Écologiste et Républicain, n° 9, présenté par Mme Mathi

- Pour -2 / Contre +2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = voted to adopt the identical amendments deleting article 1 of the bill on upholding the principle of secularism in sport; **Contre** = voted against deleting article 1, leaving that article of the secularism in sport bill in place. _(read by the free session judge)_

### [x] `senat-2023-204` sur l'ensemble de la proposition de loi visant à encadrer les pratiques médicales mises en œuvre dans la prise en charge des mineurs en questionnement de genre

- Pour +2 / Contre -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Pour** = a Yes vote approved the bill regulating medical care for minors questioning their gender as a whole; **Contre** = a No vote opposed approving the bill regulating medical care for minors questioning their gender as a whole. _(read by the free session judge)_

### [x] `senat-2020-25` sur l'ensemble du projet de loi de finances rectificative, adopté par l'Assemblée nationale, pour 2020 (4)

- Pour -2 / Contre +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-12-13 (auto-checks v1 (2026-10-11))
- Meaning: **Pour** = to pass DLR5L17N51670 (Droit a l'aide a mourir (dossier 'Fin de vie')) as a whole; **Contre** = against passing it. _(by rule, from the vote's wording and the bill)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `an-17-2849` 2025-06-27 l'amendement n° 50 de M. Gillet à l'article premier et rapport annexé du projet de loi de programmation pour l
- `an-17-2826` 2025-06-27 l'amendement n° 261 de Mme Abomangoli et l'amendement identique suivant à l'article premier et rapport annexé 
- `an-17-2818` 2025-06-27 l'amendement n° 30 de M. Gillet à l'article premier et rapport annexé du projet de loi de programmation pour l
- `an-16-2303` 2023-07-13 l'amendement n° 72 de Mme Lechanteux à l'article premier et rapport annexé du projet de loi d'orientation et d
- `an-16-2302` 2023-07-13 l'amendement n° 52 de M. Gillet à l'article premier et rapport annexé du projet de loi d'orientation et de pro
- `an-15-4368` 2022-02-04 l'amendement de suppression n° 6 de M. Mbaye à l'article 6 de la proposition de loi visant à garantir le respe
- `an-15-4367` 2022-02-04 l'amendement de suppression n° 5 de M. Mbaye à l'article 5 de la proposition de loi visant à garantir le respe
- `an-15-4366` 2022-02-04 l'amendement de suppression n° 4 de M. Mbaye à l'article 4 de la proposition de loi visant à garantir le respe
- `an-15-4365` 2022-02-04 l'amendement de suppression n° 3 de M. Mbaye à l'article 3 de la proposition de loi visant à garantir le respe
- `an-15-4364` 2022-02-04 l'amendement de suppression n° 2 de M. Mbaye à l'article 2 de la proposition de loi visant à garantir le respe
- `an-15-4363` 2022-02-04 l'amendement de suppression n° 1 de M. Mbaye à l'article premier de la proposition de loi visant à garantir le
- `an-15-4353` 2022-01-27 l'ensemble du projet de loi autorisant la ratification de la convention du Conseil de l'Europe contre le trafi
- `senat-2015-1` 2015-10-01 sur l'amendement n° 1258 présenté par le Gouvernement, tendant à rétablir l'article 46 ter du projet de loi, a
- `an-14-1105` 2015-04-10 l'amendement n° 1432 de M. Richard à l'article 46 ter du projet de loi de modernisation de notre système de sa

## Bill directions on file (inputs to the drafts; they place nobody)

- `DLR5L17N51670` against: Droit a l'aide a mourir (dossier 'Fin de vie'). Adopted in lecture definitive 15 July 2026, Conseil constitutionnel conforme 14 August, promulgated 18 August 2026. 380 scrutins name the dossier; 931 s (draft)
- `DLR5L17N51672` with: Palliative care law (Loi 2026-404): funds palliative units, non-profit maisons d'accompagnement and a palliative specialism; read in full, it never mentions assisted dying or lethal substances. (confirmed)
- `DLR5L16N49654` with: Senate bill to regulate medical practices for minors 'en questionnement de genre' (ppl23-435), adopted by the Senat and pending at the Assemblee since the 16th legislature. No Quebec term matches 'que (draft)
- `DLR5L17N53037` against: Universaliser l'assistance medicale a la procreation. France's legal term is 'assistance medicale a la procreation' (AMP); Quebec's list has 'procreation medicalement assistee'. (draft)
- `DLR5L17N51004` against: Faciliter la reconnaissance du genre a l'etat civil: self-identification at the civil register. Matched nothing. (draft)
- `DLR5L17N53403` against: Droits des personnes LGBTQIA+, intersex children and 'reconnaissance du genre a l'etat civil'. Matched nothing. (draft)
- `DLR5L17N53187` against: Protect minors from the risks of social networks (ppl25-304): the under-15 social media rule and age checks. Passed the Senat on 21 July 2026. Matched nothing. (confirmed)
- `DLR5L17N50627` with: Strengthens criminal law against child sexual abuse and exploitation; passing it protects children and fits CitizenGO's anti-exploitation stance. (confirmed)
- `an-17-4839` against: Officially recognises as a wrong the convictions and harm under France's pre-1975 abortion ban, framing legal protection of the unborn as injustice; passing it is against CitizenGO. (confirmed)
- `DLR5L16N49619` with: Bans conspicuous religious symbols, chiefly the headscarf, in sports competitions; Chris ruled on 12 October 2026 that religious-symbol bans are all with us, veils included (reversing his 11 October c (confirmed)
- `DLR5L17N51351` against: Senate version of the bill recognising as a wrong the harm suffered by women convicted under France's pre-1975 abortion ban; passing it treats protection of the unborn as injustice. (confirmed)
- `senat-2025-185` with: Bans buying personalised virtual sexual services and tackles online pimping; passing it fights the commercial sexual exploitation CitizenGO opposes. (confirmed)
- `DLR5L17N53936` with: Offence of Islamist entryism, dissolution grounds, prefect's binding opinion on new places of worship and oversight of out-of-home activities for minors; Chris backs it as a measure against Islamist e (confirmed)

