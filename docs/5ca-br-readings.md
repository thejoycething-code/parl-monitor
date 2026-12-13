# Brazil 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for br in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc br --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc br --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/br_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 11 procedural (evidence only), 27 need reading, 6 confirmed (5 automatically). 1 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Procedural (evidence only once confirmed)

### [ ] `camara-2351506-95` Rejeitado o Requerimento. Sim: 102; Não: 322; Abstenção: 1; Total: 425.

- 2026-05-28; Procedural (Rejeitado o Requerimento. Sim: 102; Não: 322; Abstenção: 1; Total: 425.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sim** = to approve a procedural request (requerimento) on PEC 5/2023 (Extends tax immunity for religious organisations (art. 150 of the Constitution)); **Não** = against the request. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camara-2351506-102` Aprovada a preferência. Sim: 467; Não: 4; Abstenção: 1; Total: 472.

- 2026-05-28; Procedural (Aprovada a preferência. Sim: 467; Não: 4; Abstenção: 1; Total: 472.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sim** = to agree the procedural motion (“Aprovada a preferência. Sim: 467; Não: 4; Abstenção: 1…”) on PEC 5/2023 (Extends tax immunity for religious organisations (art. 150 of the Constitution)): the handling, not the substance; **Não** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camara-2482078-54` Aprovado o Requerimento. Sim: 310; Não: 120; Abstenção: 1; Total: 431.

- 2025-11-05; Procedural (Aprovado o Requerimento. Sim: 310; Não: 120; Abstenção: 1; Total: 431.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sim** = to approve a procedural request (requerimento) on PDL 3/2025 (Suspends CONANDA Resolution 258/2024 on abortion care for girls who are victims of rape); **Não** = against the request. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camara-2482078-49` Rejeitado o Requerimento. Sim: 124; Não: 297; Total: 421.

- 2025-11-05; Procedural (Rejeitado o Requerimento. Sim: 124; Não: 297; Total: 421.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sim** = to approve a procedural request (requerimento) on PDL 3/2025 (Suspends CONANDA Resolution 258/2024 on abortion care for girls who are victims of rape); **Não** = against the request. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camara-543252-45` Rejeitado o Requerimento de Retirada de Pauta. Resultado: 13 votos "Sim", 34 votos "Não". Quórum de votação: 47 votos e 1 obstrução.

- 2024-11-13; Procedural (Rejeitado o Requerimento de Retirada de Pauta. Resultado: 13 votos "Sim", 34 votos "Não". Quórum de votação: 47 votos e ): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sim** = to approve a procedural request (requerimento) on PEC 164/2012 (inviolability of the right to life from conception, in the head of art. 5); **Não** = against the request. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camara-346155-136` Rejeitado o Requerimento de Retirada de Pauta. Resultado: 2 votos "Sim", 9 votos "Não". Quórum de votação: 11 votos.

- 2024-08-13; Procedural (Rejeitado o Requerimento de Retirada de Pauta. Resultado: 2 votos "Sim", 9 votos "Não". Quórum de votação: 11 votos.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sim** = to approve a procedural request (requerimento) on PL 580/2007 (Civil contract of 'união homoafetiva'; PL 5167/2009 was attached to it); **Não** = against the request. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camara-2351506-34` Rejeitado o Requerimento de Retirada de Pauta. Resultado: 1 voto "Sim", 39 votos "Não". Quórum de votação: 40 votos.

- 2023-09-19; Procedural (Rejeitado o Requerimento de Retirada de Pauta. Resultado: 1 voto "Sim", 39 votos "Não". Quórum de votação: 40 votos.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sim** = to approve a procedural request (requerimento) on PEC 5/2023 (Extends tax immunity for religious organisations (art. 150 of the Constitution)); **Não** = against the request. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camara-2310837-8` Aprovado o Requerimento de Urgência (Art. 154 do RICD). Sim: 238; não: 192; total: 430.

- 2023-04-25; Not scored (amendment reading, 2026-10-12): Vote is an urgency request for the internet regulation bill, not an amendment.
- Meaning: **Sim** = to grant urgency procedure to the bill regulating internet platforms and online disinformation (the "fake news" bill), so it could be taken up faster; **Não** = against granting urgency, so the bill would follow the normal, slower timetable. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camara-534328-174` Rejeitado o Requerimento. Sim: 29; não: 228; abstenção: 1; total: 258.

- 2022-05-19; Procedural (Rejeitado o Requerimento. Sim: 29; não: 228; abstenção: 1; total: 258.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sim** = to approve a procedural request (requerimento) on PL 1338/2022 (Home education (educação domiciliar)); **Não** = against the request. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camara-534328-155` Rejeitado o Requerimento. Sim: 47; não: 275; abstenção: 2; total: 324.

- 2022-05-18; Procedural (Rejeitado o Requerimento. Sim: 47; não: 275; abstenção: 2; total: 324.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sim** = to approve a procedural request (requerimento) on PL 1338/2022 (Home education (educação domiciliar)); **Não** = against the request. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `senado-6063` Permite a prorrogação, por até 15 anos, das isenções, dos incentivos e dos benefícios fiscais ou financeiro-fiscais vinculados ao ICMS e destinados a templos de

- 2019-12-04; Procedural (Permite a prorrogação, por até 15 anos, das isenções, dos incentivos e dos benefícios fiscais ou financeiro-fiscais vinc): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sim** = voting Sim meant approving the bill letting tax exemptions for religious temples and charities be extended by up to 15 years; **Não** = voting Não meant rejecting extending those tax exemptions for religious temples and charities by up to 15 years. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `camara-2553457-17` 2025-11-05 Aprovado o Requerimento de Urgência (Art. 155 do RICD). Sim: 313; Não: 119; Abstenção: 1; Total: 433. [amendment]: An amendment, an article or one point ('Aprovado o Requerimento de Urgência (Art. 155 do RICD). Sim: 313; Não: 119; Abstenção: 1; Total: 433.'): which side is ours depends on its text, which the store does not hold. Read
  - Meaning: **Sim** = approving an urgency request to fast-track the bill suspending CONANDA Resolution 258/2024 on abortion care for girls who are rape victims; **Não** = rejecting the urgency request, so the bill suspending CONANDA Resolution 258/2024 keeps its ordinary route. _(read by the free session judge)_
- `camara-2482078-57` 2025-11-05 Aprovado o Projeto de Decreto Legislativo nº 3, de 2025. Sim: 317; Não: 111; Abstenção: 1; Total: 429. [final]: A vote on the whole text or the motion itself, but no bill direction is on file for PDL 3/2025, PDL 3/2025: CitizenGO's position on 'Susta os efeitos da Resolução nº 258, de 23 de dezembro de 2024, do Conselho Nacional d
  - Meaning: **Sim** = to pass PDL 3/2025 (Suspends CONANDA Resolution 258/2024 on abortion care for girls who are victims of rape) as a whole; **Não** = against passing it. _(by rule, from the vote's wording and the bill)_
- `senado-6798` 2023-12-12 Votação nominal da Emenda nº 147 ao Projeto de Lei nº 3.626, de 2023, destacada. [amendment]: An amendment, an article or one point ('Votação nominal da Emenda nº 147 ao Projeto de Lei nº 3.626, de 2023, destacada.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
  - Meaning: **Sim** = voting Yes supported Amendment 147 to the fixed-odds betting bill, which had been separated for its own roll-call vote; **Não** = voting No opposed Amendment 147, so the fixed-odds betting bill would not take that change. _(read by the free session judge)_
- `senado-6797` 2023-12-12 Votação nominal da Emenda nº 139 ao Projeto de Lei nº 3.626, de 2023, destacada. [amendment]: An amendment, an article or one point ('Votação nominal da Emenda nº 139 ao Projeto de Lei nº 3.626, de 2023, destacada.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
  - Meaning: **Sim** = voting Yes supported Amendment 139 to the bill regulating fixed-odds betting, which had been separated for its own roll-call vote; **Não** = voting No opposed Amendment 139, so the fixed-odds betting bill would not take that change. _(read by the free session judge)_
- `camara-346155-112` 2023-10-10 Aprovado o Parecer com Complementação de Voto, com Substitutivo, com o seguinte resultado: 12 votos "Sim", 5 v [other]: The kind of vote could not be read from its wording ('Aprovado o Parecer com Complementação de Voto, com Substitutivo, com o seguinte resultado: 12 votos "Sim", 5 votos "Não"'): read the question put, then write yea/nay.
  - Meaning: **Sim** = to approve the committee's opinion, with a substitute text, on a bill amending the Civil Code to provide for a civil contract of same-sex union; **Não** = to reject that committee opinion and substitute text on the bill creating a civil contract of same-sex union. _(read by the free session judge)_
- `camara-2374400-58` 2023-09-13 Aprovada a Emenda de Plenário nº 34. Sim: 203; não: 164; total: 367. [amendment]: An amendment, an article or one point ('Aprovada a Emenda de Plenário nº 34. Sim: 203; não: 164; total: 367.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Sim** = voting Yes approved Plenary Amendment 34 to the bill on fixed-odds betting, a lottery modality, changing the text as the amendment proposed; **Não** = voting No opposed Plenary Amendment 34, leaving the fixed-odds betting bill's text as it stood. _(read by the free session judge)_
- `camara-534328-203` 2022-05-19 Rejeitada a Emenda de Plenário n° 5. Sim: 99; não: 229; total: 328. [amendment]: An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 5. Sim: 99; não: 229; total: 328.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Sim** = sim voted for adopting Plenary Amendment 5 to the home education bill, which the House then rejected; **Não** = não voted against Plenary Amendment 5 to the home education bill, so the amendment was rejected. _(read by the free session judge)_
- `camara-534328-200` 2022-05-19 Rejeitada a Emenda de Plenário n° 12. Sim: 96; não: 197; total: 293. [amendment]: An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 12. Sim: 96; não: 197; total: 293.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Sim** = sim voted for adopting Plenary Amendment 12 to the home education bill, which the House then rejected; **Não** = não voted against Plenary Amendment 12 to the home education bill, so the amendment was rejected. _(read by the free session judge)_
- `camara-534328-197` 2022-05-19 Mantido o texto. Sim: 206; não: 89; total: 295. [amendment]: An amendment, an article or one point ('Mantido o texto. Sim: 206; não: 89; total: 295.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Sim** = to keep the challenged part of PL 1338/2022 (Home education (educação domiciliar)) as drafted; **Não** = to strike the challenged part out. _(by rule, from the vote's wording and the bill)_
- `camara-534328-194` 2022-05-19 Rejeitada a Emenda de Plenário n° 3. Sim: 47; não: 283; total: 330. [amendment]: An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 3. Sim: 47; não: 283; total: 330.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Sim** = sim voted for adopting Plenary Amendment 3 to the home education bill, which the House then rejected; **Não** = não voted against Plenary Amendment 3 to the home education bill, so the amendment was rejected. _(read by the free session judge)_
- `camara-534328-190` 2022-05-19 Rejeitada a Emenda de Plenário n° 14. Sim: 123; não: 220; total: 343. [amendment]: An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 14. Sim: 123; não: 220; total: 343.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Sim** = sim voted for adopting Plenary Amendment 14 to the home education bill, which the House then rejected; **Não** = não voted against Plenary Amendment 14 to the home education bill, so the amendment was rejected. _(read by the free session judge)_
- `camara-534328-187` 2022-05-19 Rejeitada a Emenda de Plenário n° 6. Sim: 111; não: 252: total: 363. [amendment]: An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 6. Sim: 111; não: 252: total: 363.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Sim** = sim voted for adopting Plenary Amendment 6 to the home education bill, which the House then rejected; **Não** = não voted against Plenary Amendment 6 to the home education bill, so the amendment was rejected. _(read by the free session judge)_
- `camara-534328-184` 2022-05-19 Rejeitada a Emenda de Plenário n° 4. Sim: 54; não: 271; total: 325. [amendment]: An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 4. Sim: 54; não: 271; total: 325.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Sim** = sim voted for adopting Plenary Amendment 4 to the home education bill, which the House then rejected; **Não** = não voted against Plenary Amendment 4 to the home education bill, so the amendment was rejected. _(read by the free session judge)_
- `camara-534328-180` 2022-05-19 Mantido o texto. Sim: 227; não: 105; total: 332. [amendment]: An amendment, an article or one point ('Mantido o texto. Sim: 227; não: 105; total: 332.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Sim** = to keep the challenged part of PL 1338/2022 (Home education (educação domiciliar)) as drafted; **Não** = to strike the challenged part out. _(by rule, from the vote's wording and the bill)_
- `camara-534328-177` 2022-05-19 Rejeitada a Emenda de Plenário n° 11. Sim: 42; não: 231; abstenção: 2; total: 275. [amendment]: An amendment, an article or one point ('Rejeitada a Emenda de Plenário n° 11. Sim: 42; não: 231; abstenção: 2; total: 275.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea
  - Meaning: **Sim** = sim voted for adopting Plenary Amendment 11 to the home education bill, which the House then rejected; **Não** = não voted against Plenary Amendment 11 to the home education bill, so the amendment was rejected. _(read by the free session judge)_
- `camara-534328-167` 2022-05-18 Aprovada a Subemenda Substitutiva Global ao Projeto de Lei nº 3.179, de 2012, adotada pela Relatora da Comissã [amendment]: An amendment, an article or one point ('Aprovada a Subemenda Substitutiva Global ao Projeto de Lei nº 3.179, de 2012, adotada pela Relatora da Comissão Especial'): which side is ours depends on its text, which the store 
  - Meaning: **Sim** = sim approved the rapporteur's global substitute to Bill 3179/2012 on home-based basic education, except points set aside for separate votes; **Não** = não voted against the rapporteur's global substitute to Bill 3179/2012 on home-based basic education, except points set aside for separate votes. _(read by the free session judge)_
- `camara-15460-176` 2022-02-24 Rejeitada a Emenda de Plenário nº 6. Sim: 129; não: 265; abstenção: 7; total: 401. [amendment]: An amendment, an article or one point ('Rejeitada a Emenda de Plenário nº 6. Sim: 129; não: 265; abstenção: 7; total: 401.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea
  - Meaning: **Sim** = voting sim supported adopting plenary amendment 6 to the bill on gambling and betting nationwide, but the chamber rejected that amendment; **Não** = voting não opposed plenary amendment 6, so the gambling and betting bill kept its text without that change. _(read by the free session judge)_
- `senado-6149` 2020-06-30 Votação do Art. 10 do Substitutivo ao Projeto de Lei nº 2.630, de 2020, destacado. [amendment]: An amendment, an article or one point ('Votação do Art. 10 do Substitutivo ao Projeto de Lei nº 2.630, de 2020, destacado.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea
  - Meaning: **Sim** = to adopt the amendment or part put to the vote (“Votação do Art. 10 do Substitutivo ao Projeto de Lei nº 2.630, de…”) on PL 2630/2020 (platform regulation); **Não** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senado-6148` 2020-06-30 Votação da Emenda nº 142 - PLEN ao Projeto de Lei nº 2.630, de 2020, destacada. [amendment]: An amendment, an article or one point ('Votação da Emenda nº 142 - PLEN ao Projeto de Lei nº 2.630, de 2020, destacada.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/na
  - Meaning: **Sim** = to adopt amendment 142 to PL 2630/2020 (platform regulation); **Não** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senado-6147` 2020-06-30 Votação da Emenda 153 (Subst.) ao PL 2630/2020, com os ajustes propostos pelo Relator, ressalvados os destaque [amendment]: An amendment, an article or one point ('Votação da Emenda 153 (Subst.) ao PL 2630/2020, com os ajustes propostos pelo Relator, ressalvados os destaques.'): which side is ours depends on its text, which the store does not
  - Meaning: **Sim** = to adopt amendment 153 to PL 2630/2020 (platform regulation); **Não** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camara-2208720-68` 2019-10-15 Rejeitada a Emenda n° 72. Sim 114, não 284, total 398. [amendment]: An amendment, an article or one point ('Rejeitada a Emenda n° 72. Sim 114, não 284, total 398.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Sim** = voting Sim meant adopting amendment 72 to the bill reorganising the basic structure of the Presidency and ministries; **Não** = voting Não meant rejecting amendment 72, keeping it out of the bill reorganising the Presidency and ministries. _(read by the free session judge)_
- `senado-5692` 2017-04-19 Votação que torna inelegível agente público denunciado por envolvimento com prostituição infantil. [other]: The kind of vote could not be read from its wording ('Votação que torna inelegível agente público denunciado por envolvimento com prostituição infantil.'): read the question put, then write yea/nay.
  - Meaning: **Sim** = a Yes vote made public officials charged with involvement in child prostitution ineligible to stand for office, by amending the Ineligibility Law; **Não** = a No vote rejected amending the Ineligibility Law to bar public officials charged with involvement in child prostitution from standing for office. _(read by the free session judge)_
- `camara-340812-208` 2016-04-27 Mantido o texto. Sim: 259; não: 122; abstenção: 5; total: 386. [amendment]: An amendment, an article or one point ('Mantido o texto. Sim: 259; não: 122; abstenção: 5; total: 386.'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Sim** = voting Yes kept the challenged wording creating a Women, Elderly, Children, Adolescents, Youth and Minorities Committee in the Chamber of Deputies; **Não** = voting No sought to strike that wording out, so the committee would not be created by this provision. _(read by the free session judge)_
- `senado-5541` 2016-03-22 Votação nominal da PEC 133/2015, em segundo turno - Altera a Constituição Federal para estabelecer que o IPTU  [other]: The kind of vote could not be read from its wording ('Votação nominal da PEC 133/2015, em segundo turno - Altera a Constituição Federal para estabelecer que o IPTU não incide'): read the question put, then write yea/nay.
- `camara-597005-101` 2015-09-24 Aprovado o Parecer com Complementação de Voto, ressalvados os destaques, contra os votos dos Deputados Maria d [amendment]: An amendment, an article or one point ('Aprovado o Parecer com Complementação de Voto, ressalvados os destaques, contra os votos dos Deputados Maria do Rosário,'): which side is ours depends on its text, which the store 
  - Meaning: **Sim** = a Yes approved the rapporteur's supplementary opinion on the Family Statute bill, leaving highlighted points to separate votes; **Não** = a No voted against the rapporteur's supplementary opinion on the Family Statute bill. _(read by the free session judge)_
- `senado-4758` 2010-07-07 Votação da PEC nº 28, de 2009 (2º turno) - Dá nova redação ao § 6º do art. 226 da Constituição Federal, que di [amendment]: An amendment, an article or one point ('Votação da PEC nº 28, de 2009 (2º turno) - Dá nova redação ao § 6º do art. 226 da Constituição Federal, que dispõe sobre'): which side is ours depends on its text, which the store 
  - Meaning: **Sim** = yes approved, in the second round, a constitutional amendment letting couples divorce without first being legally or de facto separated; **Não** = no meant rejecting that amendment, so divorce would still require prior judicial or de facto separation. _(read by the free session judge)_
- `camara-345103-54` 2010-05-19 Aprovado o Parecer com Complementação de Voto contra os votos dos Deputados Dr. Rosinha, Henrique Fontana, Dar [other]: The kind of vote could not be read from its wording ('Aprovado o Parecer com Complementação de Voto contra os votos dos Deputados Dr. Rosinha, Henrique Fontana, Darcísio Pero'): read the question put, then write yea/nay.
  - Meaning: **Sim** = voting Yes backed the rapporteur's opinion, which was approved, on the bill setting out a Statute of the Unborn Child; **Não** = voting No opposed the rapporteur's opinion, which was approved, on the bill setting out a Statute of the Unborn Child. _(read by the free session judge)_

## Confirmed

### [x] `camara-2351506-122` Aprovada, em segundo turno, a Proposta de Emenda à Constituição n° 5, de 2023. Sim: 368; Não: 96; Abstenção: 7; Total: 471.

- Sim +2 / Não -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Sim** = to approve PEC 5/2023 (Extends tax immunity for religious organisations (art. 150 of the Constitution)) in the second and final round; **Não** = against approving it. _(by rule, from the vote's wording and the bill)_

### [x] `camara-2351506-115` Mantido o texto. Sim: 335; Não: 117; Abstenção: 5; Total: 457.

- Sim +2 / Não -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Sim** = to keep the challenged part of PEC 5/2023 (Extends tax immunity for religious organisations (art. 150 of the Constitution)) as drafted; **Não** = to strike the challenged part out. _(by rule, from the vote's wording and the bill)_

### [x] `camara-2351506-112` Mantido o texto. Sim: 342; Não: 113; Abstenção: 5; Total: 460.

- Sim +2 / Não -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Sim** = to keep the challenged part of PEC 5/2023 (Extends tax immunity for religious organisations (art. 150 of the Constitution)) as drafted; **Não** = to strike the challenged part out. _(by rule, from the vote's wording and the bill)_

### [x] `camara-2351506-108` Mantido o texto. Sim: 340; Não: 110; Abstenção: 7; Total: 457.

- Sim +2 / Não -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Sim** = to keep the challenged part of PEC 5/2023 (Extends tax immunity for religious organisations (art. 150 of the Constitution)) as drafted; **Não** = to strike the challenged part out. _(by rule, from the vote's wording and the bill)_

### [x] `camara-2351506-104` Aprovada, em primeiro turno, a Proposta de Emenda à Constituição nº 5, de 2023, na forma da Emenda Aglutinativa Substitutiva nº 3. Sim: 385; Não: 93; Abstenção:

- Sim +2 / Não -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Sim** = to approve PEC 5/2023 (Extends tax immunity for religious organisations (art. 150 of the Constitution)) in the first round; **Não** = against approving it in the first round. _(by rule, from the vote's wording and the bill)_

### [x] `camara-543252-60` Aprovado o Parecer com o seguinte resultado: 35 votos "Sim", 15 votos "Não". Quórum de votação: 50 votos, apresentou voto em separado o Deputado Bacelar.

- Sim +2 / Não -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Sim** = to approve the committee's opinion on a constitutional amendment rewording the opening paragraph of article 5, which concerns protecting the right to life from conception; **Não** = to reject that committee opinion on the constitutional amendment, so the committee would not adopt the opinion as its position. _(read by the free session judge)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `camara-1672576-141` 2019-03-20 Mantido o texto. Sim: 301; não: 115; abstenção: 5; total: 421.

## Bill directions on file (inputs to the drafts; they place nobody)

- `PL 1904/2024` with: Equates abortion after 22 weeks of gestation with homicide, including after rape. The ementa only cites arts. 124-128 of the Penal Code; 'aborto' is in the Câmara's keywords. (draft)
- `PEC 164/2012` with: Constitutional amendment: inviolability of the right to life from conception, in the head of art. 5. The ementa says only 'new wording for the head of art. 5'. Voted in the CCJC in 2024. (draft)
- `PL 478/2007` with: Estatuto do Nascituro (Statute of the Unborn Child). (draft)
- `PL 5167/2009` with: Bars recognising same-sex unions as marriage; approved by the family committee (CPASF) in October 2023. The ementa only cites art. 1,521 of the Civil Code. (draft)
- `PL 580/2007` against: Civil contract of 'união homoafetiva'; PL 5167/2009 was attached to it. (draft)
- `PL 6583/2013` with: Estatuto da Família: defines the family entity. (draft)
- `PL 7180/2014` with: Escola sem Partido (original bill). The ementa only cites art. 3 of the education law (LDB). (draft)
- `PL 246/2019` with: Programa Escola sem Partido (2019 bill). (draft)
- `PL 1338/2022` with: Home education (educação domiciliar). Passed the Câmara in 2022 as PL 3179/2012 and renumbered on reaching the Senate. (draft)
- `PL 2630/2020` against: The 'PL das Fake News': platform regulation. Its ementa ('Liberdade, Responsabilidade e Transparência na Internet') carries no term. (draft)
- `PEC 5/2023` with: Extends tax immunity for religious organisations (art. 150 of the Constitution). Eight nominal votes in the Câmara, 2023-26. (draft)

