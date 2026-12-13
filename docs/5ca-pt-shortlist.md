# Portugal 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-13, by rules, no AI call. **This list confirms nothing.** It ranks the 34 readings waiting in `config/pt_stance.yaml` (2 proposed, 8 procedural, 24 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-pt-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc pt --confirm XV/114770 XV/114774 --by 'Christopher Joyce'

## Top 20

### 1. `XVII/193131` Votação na generalidade:

- **Why first (75 points):** a vote on the whole text; the last such vote on its bill; watched bill XVII/J/623; near-unanimous (160-0, lower); meaning line ready; feeds brief pt-aprova-o-estatuto-do-conselho-nacional-de-procri-xvii-j-623 (NOT READY until signed); recent.
- **When / result:** 2026-10-16; Assembleia da República; Aprovado
- **On:** Aprova o estatuto do Conselho Nacional de Procriação Medicamente Assistida e procede à nona alteração à Lei n.º 32/2006, de 26 de julho
- **Area:** surrogacy and embryology
- **Lobbies:** A favor: PSD 89, CH 60, IL 9, CDS-PP 2. Abstain: PS 58, L 6, PCP 3, BE 1, JPP 1, PAN 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = to approve XVII/J/623 (Statute of the national council for medically assisted procreation (CNPMA); amends Lei 32/2006) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XVII/J/623: CitizenGO's position on 'Aprova o estatuto do Conselho Nacional de Procriação Medicamente Assistida e procede à nona alteração à Lei n.º 32/2006, de 26 de julho' ne
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XVII/J/623: CitizenGO's position on 'Aprova o estatuto d))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XVII/193131` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XVII/193131 --by 'Christopher Joyce'`

### 2. `XVI/128404` Votação na generalidade:

- **Why first (70 points):** a vote on the whole text; the last such vote on its bill; watched bill XVI/J/345; meaning line ready.
- **When / result:** 2025-02-14; Assembleia da República; Rejeitado
- **On:** Novo regime jurídico da lecionação e da organização da disciplina e área curricular de Cidadania e Desenvolvimento (CD) nos estabelecimentos dos ensinos básico e secundário
- **Area:** parental rights and education
- **Lobbies:** A favor: CH 49, IL 8, CDS-PP 2, Ninsc 1. Contra: PS 78, PSD 78, BE 5, L 4, PCP 4, PAN 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = to approve XVI/J/345 (New legal regime for the Cidadania e Desenvolvimento subject; rejected 14 February 2025) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XVI/J/345: CitizenGO's position on 'Novo regime jurídico da lecionação e da organização da disciplina e área curricular de Cidadania e Desenvolvimento (CD) nos estabelecimentos
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XVI/J/345: CitizenGO's position on 'Novo regime jurídico))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XVI/128404` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XVI/128404 --by 'Christopher Joyce'`

### 3. `XV/114770` Votação na generalidade:

- **Why first (55 points):** a vote on the whole text; watched bill XV/J/209; values proposed: one tick to sign; near-unanimous (206-0, lower); meaning line ready.
- **When / result:** 2023-04-21; Assembleia da República; Aprovado
- **On:** Proibição e criminalização das “práticas de conversão”, que visam a repressão da orientação sexual, da identidade de género ou da expressão de género
- **Area:** conversion practices, sex-based rights
- **Lobbies:** A favor: PS 114, PSD 77, IL 8, BE 5, L 1, PAN 1. Abstain: CH 12, PS 6, PCP 6 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = to approve XV/J/209 (Livre bill banning conversion practices; merged into the law published 29 January 2024) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_
- **Proposed:** A favor -2, Contra +2
  - Voted A favor on XV/J/209 (Livre bill banning conversion practices): for passing it, against CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (A favor 206, Contra 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc pt --confirm XV/114770 --by 'Christopher Joyce'`

### 4. `XV/114774` Votação na generalidade:

- **Why first (55 points):** a vote on the whole text; watched bill XV/J/707; values proposed: one tick to sign; near-unanimous (206-0, lower); meaning line ready.
- **When / result:** 2023-04-21; Assembleia da República; Aprovado
- **On:** Proíbe práticas atentatórias contra pessoas LGBT+ através das denominadas «terapias de conversão sexual»
- **Area:** conversion practices, sex-based rights
- **Lobbies:** A favor: PS 114, PSD 77, IL 8, BE 5, L 1, PAN 1. Abstain: CH 12, PS 6, PCP 6 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = to approve XV/J/707 (PS bill banning 'conversion therapies'; merged into the law published 29 January 2024) on the general principle (first stage); **Contra** = against approving it in principle. _(by rule, from the vote's wording and the bill)_
- **Proposed:** A favor -2, Contra +2
  - Voted A favor on XV/J/707 (PS bill banning 'conversion therapies'; merged into the law published 29 January 2024): for passing it, against CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (A favor 206, Contra 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc pt --confirm XV/114774 --by 'Christopher Joyce'`

### 5. `XV/104635` Votação novo decreto: Votação do novo Decreto com as alterações introduzidas

- **Why first (36 points):** watched bill XV/J/5; split PS, PSD (11 against their group); meaning line ready.
- **When / result:** 2023-03-31; Assembleia da República; Aprovado
- **On:** Regula as condições em que a morte medicamente assistida não é punível e altera o Código Penal
- **Area:** assisted dying
- **Lobbies:** A favor: PS 114, IL 8, PSD 6, BE 5, L 1, PAN 1. Contra: PSD 64, CH 12, PCP 6, PS 5. Abstain: PS 1, PSD 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = a favor approved the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code; **Contra** = contra voted against the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Votação novo decreto: Votação do novo Decreto com as alterações introduzidas'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Votação novo decreto: Votação do novo Decreto com as alterações introduzidas'): read t))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XV/104635` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XV/104635 --by 'Christopher Joyce'`

### 6. `XV/114978` Votação novo decreto: Votação do novo Decreto com as alterações introduzidas

- **Why first (36 points):** watched bill XV/J/74; split PS, PSD (11 against their group); meaning line ready.
- **When / result:** 2023-03-31; Assembleia da República; Aprovado
- **On:** Regula as condições em que a morte medicamente assistida não é punível, e altera o Código Penal
- **Area:** assisted dying
- **Lobbies:** A favor: PS 114, IL 8, PSD 6, BE 5, L 1, PAN 1. Contra: PSD 64, CH 12, PCP 6, PS 5. Abstain: PS 1, PSD 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = a favor approved the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code; **Contra** = contra voted against the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Votação novo decreto: Votação do novo Decreto com as alterações introduzidas'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Votação novo decreto: Votação do novo Decreto com as alterações introduzidas'): read t))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XV/114978` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XV/114978 --by 'Christopher Joyce'`

### 7. `XV/114981` Votação novo decreto: Votação do novo Decreto com as alterações introduzidas

- **Why first (36 points):** watched bill XV/J/83; split PS, PSD (11 against their group); meaning line ready.
- **When / result:** 2023-03-31; Assembleia da República; Aprovado
- **On:** Regula as condições em que a morte medicamente assistida não é punível e procede à alteração do Código Penal
- **Area:** assisted dying
- **Lobbies:** A favor: PS 114, IL 8, PSD 6, BE 5, L 1, PAN 1. Contra: PSD 64, CH 12, PCP 6, PS 5. Abstain: PS 1, PSD 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = a favor approved the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code; **Contra** = contra voted against the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Votação novo decreto: Votação do novo Decreto com as alterações introduzidas'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Votação novo decreto: Votação do novo Decreto com as alterações introduzidas'): read t))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XV/114981` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XV/114981 --by 'Christopher Joyce'`

### 8. `XV/114984` Votação novo decreto: Votação do novo Decreto com as alterações introduzidas

- **Why first (36 points):** watched bill XV/J/111; split PS, PSD (11 against their group); meaning line ready.
- **When / result:** 2023-03-31; Assembleia da República; Aprovado
- **On:** Regula as condições em que a morte medicamente assistida não é punível e altera o Código Penal
- **Area:** assisted dying
- **Lobbies:** A favor: PS 114, IL 8, PSD 6, BE 5, L 1, PAN 1. Contra: PSD 64, CH 12, PCP 6, PS 5. Abstain: PS 1, PSD 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = a favor approved the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code; **Contra** = contra voted against the new decree, with the amendments introduced, on the bill making assisted death not punishable and amending the Penal Code. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Votação novo decreto: Votação do novo Decreto com as alterações introduzidas'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Votação novo decreto: Votação do novo Decreto com as alterações introduzidas'): read t))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XV/114984` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XV/114984 --by 'Christopher Joyce'`

### 9. `XIII/84765` Votação na especialidade: Votação da proposta apresentada pelo BE de alteração do artigo 14.º da Lei n.º 32/2006, de 26 de julho

- **Why first (29 points):** tier 1; close-ish: 108-122; meaning line ready.
- **When / result:** 2019-07-19; Assembleia da República; Rejeitado
- **On:** Alteração ao Regime Jurídico da Gestação de Substituição (quinta alteração à Lei n.º 32/2006, de 26 de julho)
- **Area:** surrogacy and embryology
- **Lobbies:** A favor: PS 85, BE 19, PEV 2, Ninsc 1, PAN 1. Contra: PSD 89, CDS-PP 18, PCP 15 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = yes supported a Left Bloc amendment to article 14 of the 2006 law on assisted reproduction and surrogacy, and the House rejected it; **Contra** = no opposed the Left Bloc amendment to article 14 of the 2006 law on assisted reproduction and surrogacy, so it was rejected. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Votação na especialidade: Votação da proposta apresentada pelo BE de alteração do artigo 14.º da Lei n.º 32/2006, de 26 '): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Votação na especialidade: Votação da proposta apresentada pelo BE de alteração do arti))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XIII/84765` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XIII/84765 --by 'Christopher Joyce'`

### 10. `XIII/-347324603` Votação na especialidade: Votação das Propostas apresentadas pelo BE de alteração aos artigos 8.º e 14.º da Lei n.º 32/2006, de 26 de julho

- **Why first (29 points):** tier 1; contested: 126-98; split PS, PSD (22 against their group).
- **When / result:** 2016-07-20; Assembleia da República; Aprovado
- **On:** Regula o acesso à gestação de substituição nos casos de ausência de útero, de lesão ou de doença deste órgão que impeça de forma absoluta e definitiva a gravidez, procedendo à segunda alteração à lei
- **Area:** surrogacy and embryology
- **Lobbies:** A favor: PS 84, PSD 20, BE 19, PEV 2, PAN 1. Contra: PSD 63, CDS-PP 18, PCP 15, PS 2. Abstain: PSD 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Votação na especialidade: Votação das Propostas apresentadas pelo BE de alteração aos artigos 8.º e 14.º da Lei n.º 32/2'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Votação na especialidade: Votação das Propostas apresentadas pelo BE de alteração aos ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XIII/-347324603` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XIII/-347324603 --by 'Christopher Joyce'`

### 11. `XV/104630` Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º

- **Why first (26 points):** amendment-level (lower); watched bill XV/J/5; split PS, PSD (11 against their group); meaning line ready.
- **When / result:** 2023-03-31; Assembleia da República; Aprovado
- **On:** Regula as condições em que a morte medicamente assistida não é punível e altera o Código Penal
- **Area:** assisted dying
- **Lobbies:** A favor: PS 114, IL 8, PSD 6, BE 5, L 1, PAN 1. Contra: PSD 64, CH 12, PCP 6, PS 5. Abstain: PS 1, PSD 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = a favour adopted the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill; **Contra** = against opposed the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XV/104630` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XV/104630 --by 'Christopher Joyce'`

### 12. `XV/104633` Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3.º ; Proposta de alteração do P

- **Why first (26 points):** amendment-level (lower); watched bill XV/J/5; split PS, PSD (11 against their group); meaning line ready.
- **When / result:** 2023-03-31; Assembleia da República; Aprovado
- **On:** Regula as condições em que a morte medicamente assistida não é punível e altera o Código Penal
- **Area:** assisted dying
- **Lobbies:** A favor: PS 114, IL 8, PSD 6, BE 5, L 1, PAN 1. Contra: PSD 64, CH 12, PCP 6, PS 5. Abstain: PS 1, PSD 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = a favour adopted joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill; **Contra** = against opposed joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3.º ; Propos'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XV/104633` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XV/104633 --by 'Christopher Joyce'`

### 13. `XV/114976` Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º

- **Why first (26 points):** amendment-level (lower); watched bill XV/J/74; split PS, PSD (11 against their group); meaning line ready.
- **When / result:** 2023-03-31; Assembleia da República; Aprovado
- **On:** Regula as condições em que a morte medicamente assistida não é punível, e altera o Código Penal
- **Area:** assisted dying
- **Lobbies:** A favor: PS 114, IL 8, PSD 6, BE 5, L 1, PAN 1. Contra: PSD 64, CH 12, PCP 6, PS 5. Abstain: PS 1, PSD 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = a favour adopted the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill; **Contra** = against opposed the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XV/114976` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XV/114976 --by 'Christopher Joyce'`

### 14. `XV/114977` Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3.º ; Proposta de alteração do P

- **Why first (26 points):** amendment-level (lower); watched bill XV/J/74; split PS, PSD (11 against their group); meaning line ready.
- **When / result:** 2023-03-31; Assembleia da República; Aprovado
- **On:** Regula as condições em que a morte medicamente assistida não é punível, e altera o Código Penal
- **Area:** assisted dying
- **Lobbies:** A favor: PS 114, IL 8, PSD 6, BE 5, L 1, PAN 1. Contra: PSD 64, CH 12, PCP 6, PS 5. Abstain: PS 1, PSD 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = a favour adopted joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill; **Contra** = against opposed joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3.º ; Propos'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XV/114977` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XV/114977 --by 'Christopher Joyce'`

### 15. `XV/114979` Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º

- **Why first (26 points):** amendment-level (lower); watched bill XV/J/83; split PS, PSD (11 against their group); meaning line ready.
- **When / result:** 2023-03-31; Assembleia da República; Aprovado
- **On:** Regula as condições em que a morte medicamente assistida não é punível e procede à alteração do Código Penal
- **Area:** assisted dying
- **Lobbies:** A favor: PS 114, IL 8, PSD 6, BE 5, L 1, PAN 1. Contra: PSD 64, CH 12, PCP 6, PS 5. Abstain: PS 1, PSD 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = a favour adopted the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill; **Contra** = against opposed the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XV/114979` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XV/114979 --by 'Christopher Joyce'`

### 16. `XV/114980` Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3.º ; Proposta de alteração do P

- **Why first (26 points):** amendment-level (lower); watched bill XV/J/83; split PS, PSD (11 against their group); meaning line ready.
- **When / result:** 2023-03-31; Assembleia da República; Aprovado
- **On:** Regula as condições em que a morte medicamente assistida não é punível e procede à alteração do Código Penal
- **Area:** assisted dying
- **Lobbies:** A favor: PS 114, IL 8, PSD 6, BE 5, L 1, PAN 1. Contra: PSD 64, CH 12, PCP 6, PS 5. Abstain: PS 1, PSD 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = a favour adopted joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill; **Contra** = against opposed joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3.º ; Propos'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XV/114980` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XV/114980 --by 'Christopher Joyce'`

### 17. `XV/114982` Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º

- **Why first (26 points):** amendment-level (lower); watched bill XV/J/111; split PS, PSD (11 against their group); meaning line ready.
- **When / result:** 2023-03-31; Assembleia da República; Aprovado
- **On:** Regula as condições em que a morte medicamente assistida não é punível e altera o Código Penal
- **Area:** assisted dying
- **Lobbies:** A favor: PS 114, IL 8, PSD 6, BE 5, L 1, PAN 1. Contra: PSD 64, CH 12, PCP 6, PS 5. Abstain: PS 1, PSD 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = a favour adopted the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill; **Contra** = against opposed the joint PS, IL, BE and PAN amendment to paragraph f) of Article 2 of the assisted dying bill. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo 2.º'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – emenda da alínea f) do artigo ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XV/114982` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XV/114982 --by 'Christopher Joyce'`

### 18. `XV/114983` Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3.º ; Proposta de alteração do P

- **Why first (26 points):** amendment-level (lower); watched bill XV/J/111; split PS, PSD (11 against their group); meaning line ready.
- **When / result:** 2023-03-31; Assembleia da República; Aprovado
- **On:** Regula as condições em que a morte medicamente assistida não é punível e altera o Código Penal
- **Area:** assisted dying
- **Lobbies:** A favor: PS 114, IL 8, PSD 6, BE 5, L 1, PAN 1. Contra: PSD 64, CH 12, PCP 6, PS 5. Abstain: PS 1, PSD 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **A favor** = a favour adopted joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill; **Contra** = against opposed joint PS, IL, BE and PAN amendments adding paragraph 5 to Article 3 and amending paragraph 2 of Article 9 of the assisted dying bill. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao artigo 3.º ; Propos'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('Votação na especialidade: Proposta de alteração do PS, IL, BE e PAN – aditamento de um novo n.º 5 ao))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XV/114983` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XV/114983 --by 'Christopher Joyce'`

### 19. `XV/114933` Confirmação do decreto:

- **Why first (25 points):** watched bill XV/J/5; meaning line ready.
- **When / result:** 2023-05-12; Assembleia da República; Aprovado
- **On:** Regula as condições em que a morte medicamente assistida não é punível e altera o Código Penal
- **Area:** assisted dying
- **Lobbies:** A favor: PSD 7. Contra: PS 4. Abstain: PSD 1
- Meaning: **A favor** = a favor confirmed the decree on the assisted-dying bill, which makes medically assisted death not punishable and amends the Penal Code, keeping it in force despite earlier vetoes; **Contra** = contra voted against confirming the decree on the assisted-dying bill, which makes medically assisted death not punishable and amends the Penal Code. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Confirmação do decreto:'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Confirmação do decreto:'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XV/114933` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XV/114933 --by 'Christopher Joyce'`

### 20. `XV/115438` Confirmação do decreto:

- **Why first (25 points):** watched bill XV/J/74; meaning line ready.
- **When / result:** 2023-05-12; Assembleia da República; Aprovado
- **On:** Regula as condições em que a morte medicamente assistida não é punível, e altera o Código Penal
- **Area:** assisted dying
- **Lobbies:** A favor: PSD 7. Contra: PS 4. Abstain: PSD 1
- Meaning: **A favor** = a favor confirmed the decree on the assisted-dying bill, which makes medically assisted death not punishable and amends the Penal Code, keeping it in force despite earlier vetoes; **Contra** = contra voted against confirming the decree on the assisted-dying bill, which makes medically assisted death not punishable and amends the Penal Code. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Confirmação do decreto:'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Confirmação do decreto:'): read the question put, then write yea/nay.))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XV/115438` in config/pt_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pt --confirm XV/115438 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **assisted dying** (25 waiting): #5 `XV/104635` 2023-03-31, 36 pts; #6 `XV/114978` 2023-03-31, 36 pts; #7 `XV/114981` 2023-03-31, 36 pts
- **conversion practices** (2 waiting): #3 `XV/114770` 2023-04-21, 55 pts; #4 `XV/114774` 2023-04-21, 55 pts
- **sex-based rights** (2 waiting): #3 `XV/114770` 2023-04-21, 55 pts; #4 `XV/114774` 2023-04-21, 55 pts
- **parental rights and education** (1 waiting): #2 `XVI/128404` 2025-02-14, 70 pts
- **marriage and family** (1 waiting): #24 `XII/61683` 2012-09-21, 13 pts
- **surrogacy and embryology** (5 waiting): #1 `XVII/193131` 2026-10-16, 75 pts; #9 `XIII/84765` 2019-07-19, 29 pts; #10 `XIII/-347324603` 2016-07-20, 29 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

