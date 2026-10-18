# Brazil 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for br in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc br --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc br --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/br_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 6 procedural (evidence only), 2 need reading, 5 confirmed (5 automatically).

## Procedural (evidence only once confirmed)

### [ ] `camara-2351506-95` Rejeitado o Requerimento. Sim: 102; Não: 322; Abstenção: 1; Total: 425.

- 2026-05-28; Procedural (Rejeitado o Requerimento. Sim: 102; Não: 322; Abstenção: 1; Total: 425.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sim** = to approve a procedural request (requerimento) on PEC 5/2023 (Extends tax immunity for religious organisations (art. 150 of the Constitution)); **Não** = against the request. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camara-2351506-102` Aprovada a preferência. Sim: 467; Não: 4; Abstenção: 1; Total: 472.

- 2026-05-28; Procedural (Aprovada a preferência. Sim: 467; Não: 4; Abstenção: 1; Total: 472.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sim** = to agree the procedural motion (“Aprovada a preferência. Sim: 467; Não: 4; Abstenção: 1…”) on PEC 5/2023 (Extends tax immunity for religious organisations (art. 150 of the Constitution)): the handling, not the substance; **Não** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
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

## Needs reading (no box: write the values first)

- `camara-543252-60` 2024-11-27 Aprovado o Parecer com o seguinte resultado: 35 votos "Sim", 15 votos "Não". Quórum de votação: 50 votos, apre [other]: The kind of vote could not be read from its wording ('Aprovado o Parecer com o seguinte resultado: 35 votos "Sim", 15 votos "Não". Quórum de votação: 50 votos, apresentou vot'): read the question put, then write yea/nay.
  - Meaning: **Sim** = to approve the committee's opinion on a constitutional amendment rewording the opening paragraph of article 5, which concerns protecting the right to life from conception; **Não** = to reject that committee opinion on the constitutional amendment, so the committee would not adopt the opinion as its position. _(read by the free session judge)_
- `camara-346155-112` 2023-10-10 Aprovado o Parecer com Complementação de Voto, com Substitutivo, com o seguinte resultado: 12 votos "Sim", 5 v [other]: The kind of vote could not be read from its wording ('Aprovado o Parecer com Complementação de Voto, com Substitutivo, com o seguinte resultado: 12 votos "Sim", 5 votos "Não"'): read the question put, then write yea/nay.
  - Meaning: **Sim** = to approve the committee's opinion, with a substitute text, on a bill amending the Civil Code to provide for a civil contract of same-sex union; **Não** = to reject that committee opinion and substitute text on the bill creating a civil contract of same-sex union. _(read by the free session judge)_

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

