# Portugal 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person. Groups vote as blocks; deputies named in the record are facts, the rest DERIVED (X5).

**To amend any reading** (a signer for pt in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc pt --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc pt --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/pt_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 2 proposed, 8 procedural (evidence only), 24 need reading, 52 confirmed (44 automatically). 73 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Proposed readings

### [ ] `XV/114774` Votação na generalidade:

- **When / result:** 2023-04-21; Assembleia da República; Aprovado
- **On:** Proíbe práticas atentatórias contra pessoas LGBT+ através das denominadas «terapias de conversão sexual»
- **Lobbies:** A favor: PS 114, PSD 77, IL 8, BE 5, L 1, PAN 1. Abstain: CH 12, PS 6, PCP 6 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = to approve XV/J/707 (PS bill banning 'conversion therapies'; merged into the law published 29 January 2024) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** A favor -2 (Voted A favor on XV/J/707 (PS bill banning 'conversion therapies'; merged into the law published 29 January 2024): for passing it, against CitizenGO's position.); Contra +2 (Voted Contra on XV/J/707 (PS bill banning 'conversion therapies'; merged into the law published 29 January 2024): against passing it, with CitizenGO's position.)
- **Reasoning:** Area 4 (conversion practices), 5 (sex-based rights). Bill direction on file for XV/J/707 (a draft): passing it is AGAINST us -- PS bill banning 'conversion therapies'; merged into the law published 29 January 2024. This vote is a vote on the whole text or the motion itself, so A favor is against us.
- **Auto-check:** left for a person: not placeable (unanimous (A favor 206, Contra 0): it tells nobody apart)

### [ ] `XV/114770` Votação na generalidade:

- **When / result:** 2023-04-21; Assembleia da República; Aprovado
- **On:** Proibição e criminalização das “práticas de conversão”, que visam a repressão da orientação sexual, da identidade de género ou da expressão de género
- **Lobbies:** A favor: PS 114, PSD 77, IL 8, BE 5, L 1, PAN 1. Abstain: CH 12, PS 6, PCP 6 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = to approve XV/J/209 (Livre bill banning conversion practices; merged into the law published 29 January 2024) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** A favor -2 (Voted A favor on XV/J/209 (Livre bill banning conversion practices): for passing it, against CitizenGO's position.); Contra +2 (Voted Contra on XV/J/209 (Livre bill banning conversion practices): against passing it, with CitizenGO's position.)
- **Reasoning:** Area 4 (conversion practices), 5 (sex-based rights). Bill direction on file for XV/J/209 (a draft): passing it is AGAINST us -- Livre bill banning conversion practices; merged into the law published 29 January 2024. This vote is a vote on the whole text or the motion itself, so A favor is against us.
- **Auto-check:** left for a person: not placeable (unanimous (A favor 206, Contra 0): it tells nobody apart)

## Procedural (evidence only once confirmed)

### [ ] `XV/103860` Votação do recurso da decisão do PAR: Recurso apresentado pelo CH contra a decisão do Presidente da Assembleia da República sobre a “Reclamação contra inexatidõ

- 2023-01-04; Procedural (Votação do recurso da decisão do PAR: Recurso apresentado pelo CH contra a decisão do Presidente da Assembleia da Repúbl): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **A favor** = to agree the procedural motion (“Votação do recurso da decisão do PAR: Recurso apresentado…”) on XV/J/111 (IL euthanasia bill merged into Lei 22/2023): the handling, not the substance; **Contra** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XV/103859` Votação do recurso da decisão do PAR: Recurso apresentado pelo CH contra a decisão do Presidente da Assembleia da República sobre a “Reclamação contra inexatidõ

- 2023-01-04; Procedural (Votação do recurso da decisão do PAR: Recurso apresentado pelo CH contra a decisão do Presidente da Assembleia da Repúbl): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **A favor** = to agree the procedural motion (“Votação do recurso da decisão do PAR: Recurso apresentado…”) on XV/J/83 (PAN euthanasia bill merged into Lei 22/2023): the handling, not the substance; **Contra** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XV/103854` Votação do recurso da decisão do PAR: Recurso apresentado pelo CH contra a decisão do Presidente da Assembleia da República sobre a “Reclamação contra inexatidõ

- 2023-01-04; Procedural (Votação do recurso da decisão do PAR: Recurso apresentado pelo CH contra a decisão do Presidente da Assembleia da Repúbl): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **A favor** = to agree the procedural motion (“Votação do recurso da decisão do PAR: Recurso apresentado…”) on XV/J/74 (PS euthanasia bill merged into Lei 22/2023): the handling, not the substance; **Contra** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XV/103853` Votação do recurso da decisão do PAR: Recurso apresentado pelo CH contra a decisão do Presidente da Assembleia da República sobre a “Reclamação contra inexatidõ

- 2023-01-04; Procedural (Votação do recurso da decisão do PAR: Recurso apresentado pelo CH contra a decisão do Presidente da Assembleia da Repúbl): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **A favor** = to agree the procedural motion (“Votação do recurso da decisão do PAR: Recurso apresentado…”) on XV/J/5 (BE euthanasia bill; one of four merged into Lei 22/2023 (morte medicamente assistida), published 25 May 2023…): the handling, not the…; **Contra** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XV/103719` Votação do recurso da decisão do PAR: Recurso apresentado pelo CH contra a decisão do Presidente da Assembleia da República em manter no guião de votações o Tex

- 2022-12-09; Procedural (Votação do recurso da decisão do PAR: Recurso apresentado pelo CH contra a decisão do Presidente da Assembleia da Repúbl): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **A favor** = to agree the procedural motion (“Votação do recurso da decisão do PAR: Recurso apresentado…”) on XV/J/111 (IL euthanasia bill merged into Lei 22/2023): the handling, not the substance; **Contra** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XV/103716` Votação do recurso da decisão do PAR: Recurso apresentado pelo CH contra a decisão do Presidente da Assembleia da República em manter no guião de votações o Tex

- 2022-12-09; Procedural (Votação do recurso da decisão do PAR: Recurso apresentado pelo CH contra a decisão do Presidente da Assembleia da Repúbl): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **A favor** = to agree the procedural motion (“Votação do recurso da decisão do PAR: Recurso apresentado…”) on XV/J/83 (PAN euthanasia bill merged into Lei 22/2023): the handling, not the substance; **Contra** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XV/103713` Votação do recurso da decisão do PAR:

- 2022-12-09; Procedural (Votação do recurso da decisão do PAR:): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **A favor** = to agree the procedural motion (“Votação do recurso da decisão do PAR:”) on XV/J/74 (PS euthanasia bill merged into Lei 22/2023): the handling, not the substance; **Contra** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XV/103711` Votação do recurso da decisão do PAR:

- 2022-12-09; Procedural (Votação do recurso da decisão do PAR:): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **A favor** = to agree the procedural motion (“Votação do recurso da decisão do PAR:”) on XV/J/5 (BE euthanasia bill; one of four merged into Lei 22/2023 (morte medicamente assistida), published 25 May 2023…): the handling, not the substance; **Contra** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `XVII/193131` 2026-10-16 Votação na generalidade: [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XVII/J/623: CitizenGO's position on 'Aprova o estatuto do Conselho Nacional de Procriação Medicamente Assistida e procede à nona alteraç
  - Meaning: **A favor** = to approve XVII/J/623 (Statute of the national council for medically assisted procreation (CNPMA); amends Lei 32/2006) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_
- `XVI/128404` 2025-02-14 Votação na generalidade: [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XVI/J/345: CitizenGO's position on 'Novo regime jurídico da lecionação e da organização da disciplina e área curricular de Cidadania e D
  - Meaning: **A favor** = to approve XVI/J/345 (New legal regime for the Cidadania e Desenvolvimento subject; rejected 14 February 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_
- `XV/115440` 2023-05-12 Confirmação do decreto: [other]: The kind of vote could not be read from its wording ('Confirmação do decreto:'): read the question put, then write yea/nay.
  - Meaning: **A favor** = a favor confirmed the decree on the assisted-dying bill, which makes medically assisted death not punishable and amends the Penal Code, keeping it in force despite earlier vetoes; **Contra** = contra voted against confirming the decree on the assisted-dying bill, which makes medically assisted death not punishable and amends the Penal Code. _(read by the free session judge)_
- `XV/115439` 2023-05-12 Confirmação do decreto: [other]: The kind of vote could not be read from its wording ('Confirmação do decreto:'): read the question put, then write yea/nay.
  - Meaning: **A favor** = a favor confirmed the decree on the assisted-dying bill, which makes medically assisted death not punishable and amends the Penal Code, keeping it in force despite earlier vetoes; **Contra** = contra voted against confirming the decree on the assisted-dying bill, which makes medically assisted death not punishable and amends the Penal Code. _(read by the free session judge)_
- `XV/115438` 2023-05-12 Confirmação do decreto: [other]: The kind of vote could not be read from its wording ('Confirmação do decreto:'): read the question put, then write yea/nay.
  - Meaning: **A favor** = a favor confirmed the decree on the assisted-dying bill, which makes medically assisted death not punishable and amends the Penal Code, keeping it in force despite earlier vetoes; **Contra** = contra voted against confirming the decree on the assisted-dying bill, which makes medically assisted death not punishable and amends the Penal Code. _(read by the free session judge)_
- `XV/114933` 2023-05-12 Confirmação do decreto: [other]: The kind of vote could not be read from its wording ('Confirmação do decreto:'): read the question put, then write yea/nay.
  - Meaning: **A favor** = a favor confirmed the decree on the assisted-dying bill, which makes medically assisted death not punishable and amends the Penal Code, keeping it in force despite earlier vetoes; **Contra** = contra voted against confirming the decree on the assisted-dying bill, which makes medically assisted death not punishable and amends the Penal Code. _(read by the free session judge)_
- `XV/114984` 2023-03-31 Votação novo decreto: Votação do novo Decreto com as alterações introduzidas [other]: The kind of vote could not be read from its wording ('Votação novo decreto: Votação do novo Decreto com as alterações introduzidas'): read the question put, then write yea/nay.
  - Meaning: **A favor** = a favor approved the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code; **Contra** = contra voted against the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code. _(read by the free session judge)_
- `XV/114983` 2023-03-31 Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3. [amendment]: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3.º ; Propos'): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = a favour adopted joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill; **Contra** = against opposed joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill. _(read by the free session judge)_
- `XV/114982` 2023-03-31 Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º [amendment]: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º'): which side is ours depends on its text, which the store does not hold. Re
  - Meaning: **A favor** = a favour adopted the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill; **Contra** = against opposed the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill. _(read by the free session judge)_
- `XV/114981` 2023-03-31 Votação novo decreto: Votação do novo Decreto com as alterações introduzidas [other]: The kind of vote could not be read from its wording ('Votação novo decreto: Votação do novo Decreto com as alterações introduzidas'): read the question put, then write yea/nay.
  - Meaning: **A favor** = a favor approved the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code; **Contra** = contra voted against the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code. _(read by the free session judge)_
- `XV/114980` 2023-03-31 Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3. [amendment]: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3.º ; Propos'): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = a favour adopted joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill; **Contra** = against opposed joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill. _(read by the free session judge)_
- `XV/114979` 2023-03-31 Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º [amendment]: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º'): which side is ours depends on its text, which the store does not hold. Re
  - Meaning: **A favor** = a favour adopted the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill; **Contra** = against opposed the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill. _(read by the free session judge)_
- `XV/114978` 2023-03-31 Votação novo decreto: Votação do novo Decreto com as alterações introduzidas [other]: The kind of vote could not be read from its wording ('Votação novo decreto: Votação do novo Decreto com as alterações introduzidas'): read the question put, then write yea/nay.
  - Meaning: **A favor** = a favor approved the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code; **Contra** = contra voted against the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code. _(read by the free session judge)_
- `XV/114977` 2023-03-31 Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3. [amendment]: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3.º ; Propos'): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = a favour adopted joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill; **Contra** = against opposed joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill. _(read by the free session judge)_
- `XV/114976` 2023-03-31 Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º [amendment]: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º'): which side is ours depends on its text, which the store does not hold. Re
  - Meaning: **A favor** = a favour adopted the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill; **Contra** = against opposed the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill. _(read by the free session judge)_
- `XV/104635` 2023-03-31 Votação novo decreto: Votação do novo Decreto com as alterações introduzidas [other]: The kind of vote could not be read from its wording ('Votação novo decreto: Votação do novo Decreto com as alterações introduzidas'): read the question put, then write yea/nay.
  - Meaning: **A favor** = a favor approved the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code; **Contra** = contra voted against the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code. _(read by the free session judge)_
- `XV/104633` 2023-03-31 Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3. [amendment]: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3.º ; Propos'): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = a favour adopted joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill; **Contra** = against opposed joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill. _(read by the free session judge)_
- `XV/104630` 2023-03-31 Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º [amendment]: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º'): which side is ours depends on its text, which the store does not hold. Re
  - Meaning: **A favor** = a favour adopted the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill; **Contra** = against opposed the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill. _(read by the free session judge)_
- `XV/92993` 2022-06-09 Votação Deliberação: [other]: The kind of vote could not be read from its wording ('Votação Deliberação:'): read the question put, then write yea/nay.
  - Meaning: **A favor** = a favor voted for the proposal to hold a referendum on decriminalising medically assisted death, which the chamber rejected overall; **Contra** = contra voted to reject the proposal to hold a referendum on decriminalising medically assisted death. _(read by the free session judge)_
- `XIV/92010` 2021-10-22 Votação na especialidade: Votação da proposta de alteração do PS, BE, PCP, PEV e PAN: Emenda ao n.º 5 do artig [amendment]: An amendment, an article or one point ('Votação na especialidade: Votação da proposta de alteração do PS, BE, PCP, PEV e PAN: Emenda ao n.º 5 do artigo 23.º da '): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = voting Yes approved a joint amendment by PS, BE, PCP, PEV and PAN to the posthumous insemination bill, which also changes the assisted reproduction law; **Contra** = voting No opposed that joint amendment, so those parts of the bill were not changed by it. _(read by the free session judge)_
- `XIV/-874399373` 2021-10-22 Votação na especialidade: Votação da proposta de alteração do PS, BE, PCP, PEV e PAN: Emenda ao n.º 5 do artig [amendment]: An amendment, an article or one point ('Votação na especialidade: Votação da proposta de alteração do PS, BE, PCP, PEV e PAN: Emenda ao n.º 5 do artigo 23.º da '): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = to adopt the amendment or part put to the vote (“Votação na especialidade: Votação da proposta de alteração do PS, BE…”) on the text “Altera o Regime da Procriação Medicamente Assistida, permitindo a inseminação post mortem…”; **Contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `XIII/84765` 2019-07-19 Votação na especialidade: Votação da proposta apresentada pelo BE de alteração do artigo 14.º da Lei n.º 32/20 [other]: The kind of vote could not be read from its wording ('Votação na especialidade: Votação da proposta apresentada pelo BE de alteração do artigo 14.º da Lei n.º 32/2006, de 26 '): read the question put, then write yea/nay.
  - Meaning: **A favor** = yes supported a Left Bloc amendment to article 14 of the 2006 law on assisted reproduction and surrogacy, and the House rejected it; **Contra** = no opposed the Left Bloc amendment to article 14 of the 2006 law on assisted reproduction and surrogacy, so it was rejected. _(read by the free session judge)_
- `XIII/-347324603` 2016-07-20 Votação na especialidade: Votação das Propostas apresentadas pelo BE de alteração aos artigos 8.º e 14.º da Le [other]: The kind of vote could not be read from its wording ('Votação na especialidade: Votação das Propostas apresentadas pelo BE de alteração aos artigos 8.º e 14.º da Lei n.º 32/2'): read the question put, then write yea/nay.
- `XII/61683` 2012-09-21 Votação na especialidade: Votação da proposta do PCP de aditamento de um artigo 36.º-B (Divórcio, separação de [other]: The kind of vote could not be read from its wording ('Votação na especialidade: Votação da proposta do PCP de aditamento de um artigo 36.º-B (Divórcio, separação de facto e v'): read the question put, then write yea/nay.

## Confirmed

### [x] `XVII/182933` Votação final:

- A favor +2 / Contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XVII/R/1144 (Opposition to the European Democracy Shield; rejected 25 September 2026) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/172580` Votação final global: Texto Final, apresentado pela Comissão de Assuntos Constitucionais, Direitos, Liberdades e Garantias, relativo ao Projeto de Lei n.º 47/XV

- A favor +2 / Contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XVII/J/47 (Chega bill banning face coverings in public places (the burqa ban); approved and published as law, final vote…) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/172455` Requerimento dispensa redação final: Texto final, apresentado pela Comissão de Orçamento, Finanças e Administração Pública, relativo à Proposta de Lei n.º 74/XV

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Area link incidental; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **A favor** = to skip the final drafting stage of XVII/J/566 (Compensation for victims of sexual abuse in the Catholic Church equated with court awards), so the final vote can follow at once; **Contra** = against skipping it. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/172454` Votação final global: Texto final, apresentado pela Comissão de Orçamento, Finanças e Administração Pública, relativo à Proposta de Lei n.º 74/XVII/1.ª (GOV) e 

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Area link incidental; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **A favor** = to pass XVII/J/566 (Compensation for victims of sexual abuse in the Catholic Church equated with court awards) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/172453` Requerimento dispensa redação final: Requerimento oral, apresentado pelo PSD, a solicitar a dispensa de redação final e do prazo para apresentação de reclamaçõe

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Area link incidental; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **A favor** = to skip the final drafting stage of XVII/P/74 (Government bill exempting Church abuse compensation from income tax), so the final vote can follow at once; **Contra** = against skipping it. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/172452` Votação final global: Texto final, apresentado pela Comissão de Orçamento, Finanças e Administração Pública, relativo à Proposta de Lei n.º 74/XVII/1.ª (GOV) e 

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Area link incidental; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **A favor** = to pass XVII/P/74 (Government bill exempting Church abuse compensation from income tax) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/172141` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVII/J/628 (Strengthens the criminal framework for hate crimes) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/172100` Requerimento Baixa Comissão sem Votação (Generalidade): Requerimento, apresentado pelo CH, solicitando a baixa à Comissão de Assuntos Constitucionais, Direitos,

- out of play: Procedural (Requerimento Baixa Comissão sem Votação (Generalidade): Requerimento, apresentado pelo CH, solicitando a baixa à Comissã): it decides the timetable or the handling, not the substance, so n; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **A favor** = to send XVII/J/630 (Amends the Penal Code to bound prosecution by freedom of expression) back to committee; **Contra** = against sending it back. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/172086` Votação na generalidade:

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Area link incidental; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **A favor** = to approve XVII/J/566 (Compensation for victims of sexual abuse in the Catholic Church equated with court awards) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/172085` Votação na generalidade:

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Area link incidental; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **A favor** = to approve XVII/P/74 (Government bill exempting Church abuse compensation from income tax) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/171782` Votação do recurso da decisão do PAR:

- out of play: Procedural (Votação do recurso da decisão do PAR:): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **A favor** = to agree the procedural motion (“Votação do recurso da decisão do PAR:”) on XVII/J/493 (BE bill amending Lei 38/2018 (self-determination of gender identity) and its implementation; rejected on…): the handling, not the substance; **Contra** = against that procedural motion. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/171125` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVII/J/493 (BE bill amending Lei 38/2018 (self-determination of gender identity) and its implementation; rejected on…) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/171124` Votação na generalidade:

- A favor +2 / Contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVII/J/486 (Amends the legal regime for change of sex and first name in the civil register) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/171123` Votação na generalidade:

- A favor +2 / Contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVII/J/479 (CDS-PP bill banning puberty blockers and cross-sex hormones for minors; approved on generality 20 March 2026…) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/171122` Votação na generalidade:

- A favor +2 / Contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVII/J/391 (Updates the procedure for change of sex and first name in the civil register, with protections cited for…) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/139930` Votação na generalidade:

- A favor +2 / Contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVII/J/47 (Chega bill banning face coverings in public places (the burqa ban); approved and published as law, final vote…) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/139652` Votação na generalidade:

- A favor +2 / Contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVII/R/287 (Rejection of COM/2022/209 (Chat Control); rejected 19 September 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/139650` Votação na generalidade:

- A favor +2 / Contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVII/R/282 (Rejection of the Chat Control regulation; rejected 19 September 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/139649` Votação na generalidade:

- A favor +2 / Contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVII/R/260 (Opposition to Chat Control in the EU; rejected 19 September 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/139648` Votação na generalidade:

- A favor +2 / Contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVII/R/255 (Rejection of the EU Chat Control regulation (COM/2022/209); rejected 19 September 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/139198` Votação na generalidade:

- A favor +2 / Contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVII/J/88 (Chega bill protecting the pregnant woman and the unborn child (nascituro); rejected on generality 11 July 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVI/128406` Votação na generalidade:

- A favor +2 / Contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVI/R/611 (Remove ideological content from Cidadania e Desenvolvimento; approved on generality 14 February 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVI/127838` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVI/R/514 (Hiring non-objecting doctors to guarantee abortion access; rejected 10 January 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVI/127837` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVI/R/513 (Access to abortion (IVG); rejected 10 January 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVI/127836` Votação na generalidade:

- A favor +2 / Contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVI/J/412 (Protection of the pregnant woman and the unborn child; rejected 10 January 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVI/127835` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVI/J/410 (Extends the abortion time limit; rejected 10 January 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVI/127833` Votação na generalidade:

- A favor +2 / Contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVI/J/408 (Information for pregnant women before abortion (Lei 16/2007); rejected 10 January 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVI/127832` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVI/J/405 (Abortion consultation and conscientious objection; rejected 10 January 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVI/127831` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVI/J/403 (Widens access to abortion; rejected 10 January 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVI/127830` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVI/J/324 (Amends Lei 16/2007 on abortion; rejected 10 January 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVI/127829` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVI/J/264 (Third amendment to Lei 16/2007 (abortion law); rejected 10 January 2025 in the abortion package) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVI/127058` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XVI/R/290 (Calls for the regulations that would make the euthanasia law (Lei 22/2023) operative; rejected 27 September…) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XV/126116` Votação final global: Texto Final apresentado pela Comissão de Assuntos Constitucionais, Direitos, Liberdades e Garantias relativo aos Projetos de Lei n.ºs 72/X

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XV/J/707 (PS bill banning 'conversion therapies'; merged into the law published 29 January 2024) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XV/126114` Votação final global: Texto Final apresentado pela Comissão de Assuntos Constitucionais, Direitos, Liberdades e Garantias relativo aos Projetos de Lei n.ºs 72/X

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XV/J/209 (Livre bill banning conversion practices; merged into the law published 29 January 2024) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XV/126070` Votação final global: Texto Final apresentado pela Comissão de Assuntos Constitucionais, Direitos, Liberdades e Garantias relativo aos Projetos de Lei n.º 332/X

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XV/J/359 (Strengthens the right to self-determination of gender identity; passed 15 December 2023, then vetoed) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XV/126069` Votação final global: Texto Final apresentado pela Comissão de Assuntos Constitucionais, Direitos, Liberdades e Garantias relativo aos Projetos de Lei n.º 332/X

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XV/J/21 (First amendment to Lei 38/2018; passed 15 December 2023, then vetoed) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XV/126068` Votação final global: Texto Final apresentado pela Comissão de Assuntos Constitucionais, Direitos, Liberdades e Garantias relativo aos Projetos de Lei n.º 332/X

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XV/J/332 (Measures schools must adopt to implement Lei 38/2018 (gender self-identification in schools); passed 15…) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XV/114771` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XV/J/332 (Measures schools must adopt to implement Lei 38/2018 (gender self-identification in schools); passed 15…) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XV/114769` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XV/J/21 (First amendment to Lei 38/2018; passed 15 December 2023, then vetoed) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XV/114757` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XV/J/359 (Strengthens the right to self-determination of gender identity; passed 15 December 2023, then vetoed) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XV/103721` Votação final global: Texto Final apresentado pela Comissão de Assuntos Constitucionais, Direitos, Liberdades e Garantias relativo aos Projetos de Lei n.ºs 5/XV

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XV/J/111 (IL euthanasia bill merged into Lei 22/2023) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XV/103720` Requerimento de adiamento de Votação: Requerimento, apresentado pelo PSD, solicitando o adiamento por uma semana da votação final global do Texto Final apresent

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XV/J/111 (IL euthanasia bill merged into Lei 22/2023) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XV/103718` Votação final global: Texto Final apresentado pela Comissão de Assuntos Constitucionais, Direitos, Liberdades e Garantias relativo aos Projetos de Lei n.ºs 5/XV

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XV/J/83 (PAN euthanasia bill merged into Lei 22/2023) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XV/103717` Requerimento de adiamento de Votação: Requerimento, apresentado pelo PSD, solicitando o adiamento por uma semana da votação final global do Texto Final apresent

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XV/J/83 (PAN euthanasia bill merged into Lei 22/2023) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XV/103715` Votação final global: Texto Final apresentado pela Comissão de Assuntos Constitucionais, Direitos, Liberdades e Garantias relativo aos Projetos de Lei n.ºs 5/XV

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XV/J/74 (PS euthanasia bill merged into Lei 22/2023) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XV/103714` Requerimento de adiamento de Votação: Requerimento, apresentado pelo PSD, solicitando o adiamento por uma semana da votação final global do Texto Final apresent

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XV/J/74 (PS euthanasia bill merged into Lei 22/2023) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XV/103712` Votação final global: Texto Final apresentado pela Comissão de Assuntos Constitucionais, Direitos, Liberdades e Garantias relativo aos Projetos de Lei n.ºs 5/XV

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XV/J/5 (BE euthanasia bill; one of four merged into Lei 22/2023 (morte medicamente assistida), published 25 May 2023…) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XV/103710` Requerimento de adiamento de Votação: Requerimento, apresentado pelo PSD, solicitando o adiamento por uma semana da votação final global do Texto Final apresent

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass XV/J/5 (BE euthanasia bill; one of four merged into Lei 22/2023 (morte medicamente assistida), published 25 May 2023…) as a whole; **Contra** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XV/92992` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XV/J/111 (IL euthanasia bill merged into Lei 22/2023) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XV/92991` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XV/J/83 (PAN euthanasia bill merged into Lei 22/2023) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XV/92990` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XV/J/5 (BE euthanasia bill; one of four merged into Lei 22/2023 (morte medicamente assistida), published 25 May 2023…) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XV/92989` Votação na generalidade:

- A favor -2 / Contra +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-22 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to approve XV/J/74 (PS euthanasia bill merged into Lei 22/2023) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `XVII/172161` 2026-06-12 Votação final global: Texto final, apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesa
- `XVII/172160` 2026-06-12 Votação final global: Texto final, apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesa
- `XVII/172159` 2026-06-12 Votação final global: Texto final, apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesa
- `XVII/172158` 2026-06-12 Votação final global: Texto final, apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesa
- `XVII/172157` 2026-06-12 Votação final global: Texto final, apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesa
- `XVII/170721` 2026-02-13 Votação Deliberação: Texto Final, apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XVII/140052` 2025-10-28 Votação final global: Texto de substituição, apresentado pela Comissão de Assuntos Constitucionais, Direitos, 
- `XVII/140043` 2025-10-28 Votação na generalidade: Texto de substituição, apresentado pela Comissão de Assuntos Constitucionais, Direito
- `XVII/139792` 2025-09-26 Votação final global: Texto Final, apresentado Comissão de Negócios Estrangeiros e Comunidades Portuguesas, re
- `XVII/139253` 2025-07-16 Requerimento: Requerimento oral, apresentado pelo PSD, solicitando a dispensa de redação final e do prazo para
- `XVII/139252` 2025-07-16 Votação final global: Texto Final, apresentado pela Comissão de Assuntos Constitucionais, Direitos, Liberdades
- `XVII/139251` 2025-07-16 Requerimento: Requerimento oral, apresentado pelo PSD, solicitando a dispensa de redação final e do prazo para
- `XVII/139250` 2025-07-16 Votação final global: Texto Final, apresentado pela Comissão de Assuntos Constitucionais, Direitos, Liberdades
- `XVII/139249` 2025-07-16 Requerimento: Requerimento oral, apresentado pelo PSD, solicitando a dispensa de redação final e do prazo para
- `XVII/139248` 2025-07-16 Votação final global: Texto de substituição, apresentado pela Comissão de Assuntos Constitucionais, Direitos, 
- `XVII/139247` 2025-07-16 Votação na generalidade: Texto de substituição, apresentado pela Comissão de Assuntos Constitucionais, Direito
- `XVII/139246` 2025-07-16 Requerimento: Requerimento oral, apresentado pelo PSD, solicitando a dispensa de redação final e do prazo para
- `XVII/139245` 2025-07-16 Votação final global: Texto de substituição, apresentado pela Comissão de Assuntos Constitucionais, Direitos, 
- `XVII/139244` 2025-07-16 Votação na generalidade: Texto de substituição, apresentado pela Comissão de Assuntos Constitucionais, Direito
- `XVI/138798` 2025-03-14 Votação final global: Texto Final relativo ao Projeto de Lei n.º 533/XVI/1.ª (PS), apresentado pela Comissão d
- `XVI/138792` 2025-03-14 Votação final global: Texto Final relativo ao Projeto de Lei n.º 521/XVI/1.ª (PAN), apresentado pela Comissão 
- `XVI/128661` 2025-03-06 Votação final global: Texto Final relativo ao Projeto de Resolução n.º 675/XVI/1.ª (PAN) apresentado pela Comi
- `XVI/128660` 2025-03-06 Votação final global: Texto Final relativo ao Projeto de Resolução n.º 675/XVI/1.ª (PAN) apresentado pela Comi
- `XVI/128659` 2025-03-06 Votação final global: Texto Final relativo ao Projeto de Resolução n.º 678/XVI/1.ª (L) apresentado pela Comiss
- `XVI/128658` 2025-03-06 Votação final global: Texto Final relativo ao Projeto de Resolução n.º 675/XVI/1.ª (PAN) apresentado pela Comi
- `XVI/127431` 2024-10-31 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XVI/127430` 2024-10-31 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XVI/127429` 2024-10-31 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XVI/127428` 2024-10-31 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XVI/127426` 2024-10-31 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XVI/127425` 2024-10-31 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XVI/127424` 2024-10-31 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XVI/127423` 2024-10-31 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XVI/127422` 2024-10-31 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XVI/127421` 2024-10-31 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XVI/127420` 2024-10-31 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XV/126265` 2024-01-11 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XV/126264` 2024-01-11 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XV/126263` 2024-01-11 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XV/126262` 2024-01-11 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XV/126199` 2024-01-05 Votação final global: Texto de Substituição apresentado pela Comissão de Negócios Estrangeiros e Comunidades P
- `XV/126198` 2024-01-05 Votação na especialidade: Texto de Substituição apresentado pela Comissão de Negócios Estrangeiros e Comunidad
- `XV/126197` 2024-01-05 Votação na generalidade: Texto de Substituição apresentado pela Comissão de Negócios Estrangeiros e Comunidade
- `XV/126159` 2024-01-05 Votação final global: Texto de Substituição apresentado pela Comissão de Negócios Estrangeiros e Comunidades P
- `XV/126158` 2024-01-05 Votação na especialidade: Texto de Substituição apresentado pela Comissão de Negócios Estrangeiros e Comunidad
- `XV/126157` 2024-01-05 Votação na generalidade: Texto de Substituição apresentado pela Comissão de Negócios Estrangeiros e Comunidade
- `XV/115475` 2023-07-19 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XV/115410` 2023-07-07 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XV/115409` 2023-07-07 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XV/115408` 2023-07-07 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XV/115334` 2023-06-30 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XV/114950` 2023-05-12 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XV/114949` 2023-05-12 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XV/114948` 2023-05-12 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XV/103936` 2023-01-13 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XV/103935` 2023-01-13 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XIV/92358` 2021-11-19 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XIV/92356` 2021-11-19 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XIV/89764` 2021-01-20 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XIV/89763` 2021-01-20 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XIV/-984751145` 2020-10-02 Votação na especialidade: Proposta de alteração do BE, de emenda do n.º 2 do artigo 9.º da Lei da Nacionalidad
- `XIV/-846866082` 2020-10-02 Votação na especialidade: Proposta de alteração da IL, de emenda ao n.º 1 do artigo 3.º da Lei da Nacionalidad
- `XIV/-839129675` 2020-10-02 Votação na especialidade: Proposta de alteração do BE, de aditamento de um novo n.º 3 ao artigo 9.º da Lei da 
- `XIV/-3500675002` 2020-10-02 Votação na especialidade: Proposta de alteração do BE, de eliminação do n.º 5 do artigo 3.º da Lei da Nacional
- `XIV/-3256190140` 2020-10-02 Votação na especialidade: Proposta de alteração do BE, de emenda ao n.º 1 do artigo 3.º da Lei da Nacionalidad
- `XIV/-2595896527` 2020-10-02 Votação na especialidade: Proposta de alteração do BE, de emenda ao n.º 3 do artigo 3.º da Lei da Nacionalidad
- `XIV/-217295605` 2020-10-02 Votação na especialidade: Proposta de alteração do BE, de eliminação do n.º 4 do artigo 3.º da Lei da Nacional
- `XIV/-216311374` 2020-10-02 Votação na especialidade: Proposta de alteração do PS, de aditamento de um novo n.º 3 ao artigo 9.º da Lei da 
- `XIV/-1970590879` 2020-10-02 Votação na especialidade: Proposta de alteração da IL, de emenda ao n.º 3 do artigo 3.º da Lei da Nacionalidad
- `XIII/84860` 2019-05-10 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XII/68465` 2015-02-06 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XII/64784` 2013-07-29 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas
- `XII/64783` 2013-07-29 Votação final global: Texto Final apresentado pela Comissão de Negócios Estrangeiros e Comunidades Portuguesas

## Bill directions on file (inputs to the drafts; they place nobody)

- `XVII/J/479` with: CDS-PP bill banning puberty blockers and cross-sex hormones for minors; approved on generality 20 March 2026 (PSD, CH, CDS-PP for), now in committee. (draft)
- `XVII/J/47` with: Chega bill banning face coverings in public places (the burqa ban); approved and published as law, final vote 17 July 2026. (confirmed)
- `XVII/J/493` against: BE bill amending Lei 38/2018 (self-determination of gender identity) and its implementation; rejected on generality 20 March 2026. (draft)
- `XVII/R/364` with: Calls for suspension of the SNS technical manual on care of transgender people. (draft)
- `XVII/J/88` with: Chega bill protecting the pregnant woman and the unborn child (nascituro); rejected on generality 11 July 2025. (draft)
- `XVII/R/1202` against: BE resolution on effective and timely access to abortion (IVG) in the SNS. (draft)
- `XVII/R/897` against: IL resolution calling on the Government to regulate surrogacy (gestacao de substituicao) under the existing law. (draft)
- `XVII/R/35` with: CDS-PP resolution calling for revision of the Cidadania e Desenvolvimento school subject, 'free of ideological agendas'. (draft)
- `XVII/R/1015` with: Chega resolution on ideological neutrality in the school system. (draft)
- `XVII/R/205` against: Cross-curricular sex education in schools. (draft)
- `XVII/J/630` with: Amends the Penal Code to bound prosecution by freedom of expression. (draft)
- `XVII/J/628` against: Strengthens the criminal framework for hate crimes. (draft)
- `XVII/R/255` with: Rejection of the EU Chat Control regulation (COM/2022/209); rejected 19 September 2025. (draft)
- `XVII/R/260` with: Opposition to Chat Control in the EU; rejected 19 September 2025. (draft)
- `XVII/R/282` with: Rejection of the Chat Control regulation; rejected 19 September 2025. (draft)
- `XVII/R/287` with: Rejection of COM/2022/209 (Chat Control); rejected 19 September 2025. (draft)
- `XVII/R/1144` with: Opposition to the European Democracy Shield; rejected 25 September 2026. (draft)
- `XVII/R/557` with: National plan to help women leave prostitution. (draft)
- `XVI/J/264` against: Third amendment to Lei 16/2007 (abortion law); rejected 10 January 2025 in the abortion package. (draft)
- `XVI/J/324` against: Amends Lei 16/2007 on abortion; rejected 10 January 2025. (draft)
- `XVI/J/403` against: Widens access to abortion; rejected 10 January 2025. (draft)
- `XVI/J/405` against: Abortion consultation and conscientious objection; rejected 10 January 2025. (draft)
- `XVI/J/408` with: Information for pregnant women before abortion (Lei 16/2007); rejected 10 January 2025. (draft)
- `XVI/J/410` against: Extends the abortion time limit; rejected 10 January 2025. (draft)
- `XVI/J/412` with: Protection of the pregnant woman and the unborn child; rejected 10 January 2025. (draft)
- `XVI/R/513` against: Access to abortion (IVG); rejected 10 January 2025. (draft)
- `XVI/R/514` against: Hiring non-objecting doctors to guarantee abortion access; rejected 10 January 2025. (draft)
- `XVI/R/611` with: Remove ideological content from Cidadania e Desenvolvimento; approved on generality 14 February 2025. (draft)
- `XVI/R/290` against: Calls for the regulations that would make the euthanasia law (Lei 22/2023) operative; rejected 27 September 2024. (draft)
- `XV/J/5` against: BE euthanasia bill; one of four merged into Lei 22/2023 (morte medicamente assistida), published 25 May 2023 after two vetoes and a confirmation vote on 12 May 2023. (draft)
- `XV/J/74` against: PS euthanasia bill merged into Lei 22/2023. (draft)
- `XV/J/83` against: PAN euthanasia bill merged into Lei 22/2023. (draft)
- `XV/J/111` against: IL euthanasia bill merged into Lei 22/2023. (draft)
- `XV/R/62` against: Proposal for a referendum on euthanasia; rejected 9 June 2022, PSD split by name. (confirmed)
- `XV/J/209` against: Livre bill banning conversion practices; merged into the law published 29 January 2024. (draft)
- `XV/J/707` against: PS bill banning 'conversion therapies'; merged into the law published 29 January 2024. (draft)
- `XV/J/332` against: Measures schools must adopt to implement Lei 38/2018 (gender self-identification in schools); passed 15 December 2023, then vetoed. (draft)
- `XV/J/21` against: First amendment to Lei 38/2018; passed 15 December 2023, then vetoed. (draft)
- `XV/J/359` against: Strengthens the right to self-determination of gender identity; passed 15 December 2023, then vetoed. (draft)
- `XVII/J/391` with: Chega bill revising legal sex and name change in the civil registry to protect children and young people in line with recent scientific evidence, curbing self-ID for minors. (confirmed)
- `XVII/J/486` with: PSD bill amending the legal sex and name change regime, passed alongside Chega's bill, apparently to tighten the 2018 self-ID law, especially for minors. (confirmed)

