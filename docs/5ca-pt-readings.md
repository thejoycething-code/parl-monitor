# Portugal 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person. Groups vote as blocks; deputies named in the record are facts, the rest DERIVED (X5).

**To amend any reading** (a signer for pt in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc pt --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc pt --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/pt_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 2 procedural (evidence only), 1 need reading, 19 confirmed (13 automatically). 19 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Procedural (evidence only once confirmed)

### [ ] `XVII/172100` Requerimento Baixa Comissão sem Votação (Generalidade): Requerimento, apresentado pelo CH, solicitando a baixa à Comissão de Assuntos Constitucionais, Direitos,

- 2026-06-12; Procedural (Requerimento Baixa Comissão sem Votação (Generalidade): Requerimento, apresentado pelo CH, solicitando a baixa à Comissã): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **A favor** = to send XVII/J/630 (Amends the Penal Code to bound prosecution by freedom of expression) back to committee; **Contra** = against sending it back. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XVII/171782` Votação do recurso da decisão do PAR:

- 2026-03-20; Procedural (Votação do recurso da decisão do PAR:): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **A favor** = to agree the procedural motion (“Votação do recurso da decisão do PAR:”) on XVII/J/493 (BE bill amending Lei 38/2018 (self-determination of gender identity) and its implementation; rejected on…): the handling, not the substance; **Contra** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `XVII/193131` 2026-10-16 Votação na generalidade: [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XVII/J/623: CitizenGO's position on 'Aprova o estatuto do Conselho Nacional de Procriação Medicamente Assistida e procede à nona alteraç
  - Meaning: **A favor** = to approve XVII/J/623 (Statute of the national council for medically assisted procreation (CNPMA); amends Lei 32/2006) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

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

### [x] `XVII/172086` Votação na generalidade:

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Area link incidental; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **A favor** = to approve XVII/J/566 (Compensation for victims of sexual abuse in the Catholic Church equated with court awards) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

### [x] `XVII/172085` Votação na generalidade:

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Area link incidental; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **A favor** = to approve XVII/P/74 (Government bill exempting Church abuse compensation from income tax) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_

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

