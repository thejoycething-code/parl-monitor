# Brazil 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-10-18, by rules, no AI call. **This list confirms nothing.** It ranks the 8 readings waiting in `config/br_stance.yaml` (0 proposed, 6 procedural, 2 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-br-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc br --confirm camara-2351506-95 camara-2310837-8 camara-543252-45 camara-2351506-102 camara-346155-136 camara-2351506-34 --by 'Christopher Joyce'

## Top 8

### 1. `camara-543252-60` Aprovado o Parecer com o seguinte resultado: 35 votos "Sim", 15 votos "Não". Quórum de votação: 50 votos, apresentou voto em separado o Depu

- **Why first (44 points):** watched bill PEC 164/2012; split MDB, PSD, PT, UNIÃO (4 against their group); meaning line ready.
- **When / result:** 2024-11-27; Câmara; approved; Sim 35, Não 15
- **On:** Dá nova redação ao caput do art. 5º da Constituição Federal.
- **Area:** abortion
- **Lobbies:** Sim: PL 12, UNIÃO 8, REPUBLICANOS 4, PSD 4, MDB 3, PODE 2, NOVO 1, PT 1. Não: PT 6, PCdoB 2, PSOL 2, UNIÃO 1, PV 1, MDB 1, PSD 1, AVANTE 1
- Meaning: **Sim** = to approve the committee's opinion on a constitutional amendment rewording the opening paragraph of article 5, which concerns protecting the right to life from conception; **Não** = to reject that committee opinion on the constitutional amendment, so the committee would not adopt the opinion as its position. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Aprovado o Parecer com o seguinte resultado: 35 votos "Sim", 15 votos "Não". Quórum de votação: 50 votos, apresentou vot'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Aprovado o Parecer com o seguinte resultado: 35 votos "Sim", 15 votos "Não". Quórum de))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-543252-60` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-543252-60 --by 'Christopher Joyce'`

### 2. `camara-2351506-95` Rejeitado o Requerimento. Sim: 102; Não: 322; Abstenção: 1; Total: 425.

- **Why first (27 points):** procedural (lower); watched bill PEC 5/2023; split MDB, PDT, PL, PP and 3 more (15 against their group); meaning line ready; this year.
- **When / result:** 2026-05-28; Câmara; rejected; Sim 102, Não 322, Abstain 2
- **On:** Acrescenta § 4º-A ao art. 150 da Constituição Federal, para dispor sobre a imunidade tributária de que tratam as suas alíneas “b” e “c” do inciso VI.
- **Area:** religious freedom
- **Lobbies:** Sim: PT 57, PSOL 12, PCdoB 10, PV 5, PSB 3, PP 3, PSD 3, REDE 2, PDT 2, MDB 2, PL 1, REPUBLICANOS 1, MISSÃO 1. Não: PL 87, PSD 39, REPUBLICANOS 38, UNIÃO 37, PP 28, MDB 25, PODE 23, PSDB 17, PSB 9, SOLIDARIEDADE 5, AVANTE 5, NOVO 4, PDT 3, CIDADANIA 1, PRD 1. Abstain: MDB 1
- Meaning: **Sim** = to approve a procedural request (requerimento) on PEC 5/2023 (Extends tax immunity for religious organisations (art. 150 of the Constitution)); **Não** = against the request. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (Rejeitado o Requerimento. Sim: 102; Não: 322; Abstenção: 1; Total: 425.): it decides the timetable or the handling, not the substance, so neither lo)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc br --confirm camara-2351506-95 --by 'Christopher Joyce'`

### 3. `camara-346155-112` Aprovado o Parecer com Complementação de Voto, com Substitutivo, com o seguinte resultado: 12 votos "Sim", 5 votos "Não". Quórum de votação:

- **Why first (25 points):** watched bill PL 580/2007; meaning line ready.
- **When / result:** 2023-10-10; Câmara; approved; Sim 12, Não 5
- **On:** Altera a Lei nº 10.406, de 10 de janeiro de 2002 - Código Civil, para dispor sobre o contrato civil de união homoafetiva.
- **Area:** marriage and family
- **Lobbies:** Sim: PL 7, REPUBLICANOS 2, AVANTE 1, UNIÃO 1, PP 1. Não: PT 2, PSOL 2, PSD 1
- Meaning: **Sim** = to approve the committee's opinion, with a substitute text, on a bill amending the Civil Code to provide for a civil contract of same-sex union; **Não** = to reject that committee opinion and substitute text on the bill creating a civil contract of same-sex union. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Aprovado o Parecer com Complementação de Voto, com Substitutivo, com o seguinte resultado: 12 votos "Sim", 5 votos "Não"'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Aprovado o Parecer com Complementação de Voto, com Substitutivo, com o seguinte result))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `camara-346155-112` in config/br_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc br --confirm camara-346155-112 --by 'Christopher Joyce'`

### 4. `camara-2310837-8` Aprovado o Requerimento de Urgência (Art. 154 do RICD). Sim: 238; não: 192; total: 430.

- **Why first (23 points):** amendment-level (lower); watched bill PL 2630/2020; contested: 238-192; meaning line ready.
- **When / result:** 2023-04-25; Câmara; approved; Sim 238, Não 192, Abstain 1
- **On:** Institui a Lei Brasileira de Liberdade, Responsabilidade e Transparência na Internet.
- **Area:** free speech and civil liberties
- Meaning: **Sim** = to grant urgency procedure to the bill regulating internet platforms and online disinformation (the "fake news" bill), so it could be taken up faster; **Não** = against granting urgency, so the bill would follow the normal, slower timetable. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Vote is an urgency request for the internet regulation bill, not an amendment.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc br --confirm camara-2310837-8 --by 'Christopher Joyce'`

### 5. `camara-543252-45` Rejeitado o Requerimento de Retirada de Pauta. Resultado: 13 votos "Sim", 34 votos "Não". Quórum de votação: 47 votos e 1 obstrução.

- **Why first (7 points):** procedural (lower); watched bill PEC 164/2012; split MDB, UNIÃO (2 against their group); meaning line ready.
- **When / result:** 2024-11-13; Câmara; rejected; Sim 13, Não 34
- **On:** Dá nova redação ao caput do art. 5º da Constituição Federal.
- **Area:** abortion
- **Lobbies:** Sim: PT 5, PCdoB 2, PSOL 2, UNIÃO 1, PV 1, MDB 1, AVANTE 1. Não: PL 13, UNIÃO 7, REPUBLICANOS 4, PP 4, MDB 2, PODE 2, PSD 2
- Meaning: **Sim** = to approve a procedural request (requerimento) on PEC 164/2012 (inviolability of the right to life from conception, in the head of art. 5); **Não** = against the request. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (Rejeitado o Requerimento de Retirada de Pauta. Resultado: 13 votos "Sim", 34 votos "Não". Quórum de votação: 47 votos e ): it decides the timetable )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc br --confirm camara-543252-45 --by 'Christopher Joyce'`

### 6. `camara-2351506-102` Aprovada a preferência. Sim: 467; Não: 4; Abstenção: 1; Total: 472.

- **Why first (0 points):** procedural (lower); watched bill PEC 5/2023; near-unanimous (467-4, lower); split PCdoB, PDT, PSB (3 against their group); meaning line ready; this year.
- **When / result:** 2026-05-28; Câmara; approved; Sim 467, Não 4, Abstain 2
- **On:** Acrescenta § 4º-A ao art. 150 da Constituição Federal, para dispor sobre a imunidade tributária de que tratam as suas alíneas “b” e “c” do inciso VI.
- **Area:** religious freedom
- **Lobbies:** Sim: PL 96, PT 56, PSD 46, UNIÃO 44, REPUBLICANOS 40, PP 37, MDB 32, PODE 26, PSDB 18, PSB 15, PSOL 12, PCdoB 10, PDT 7, SOLIDARIEDADE 6, PV 6, AVANTE 5, NOVO 4, REDE 3, CIDADANIA 2, PRD 2. Não: MISSÃO 1, PCdoB 1, PDT 1, PSB 1. Abstain: PSB 1
- Meaning: **Sim** = to agree the procedural motion (“Aprovada a preferência. Sim: 467; Não: 4; Abstenção: 1…”) on PEC 5/2023 (Extends tax immunity for religious organisations (art. 150 of the Constitution)): the handling, not the substance; **Não** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (Aprovada a preferência. Sim: 467; Não: 4; Abstenção: 1; Total: 472.): it decides the timetable or the handling, not the substance, so neither lobby )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc br --confirm camara-2351506-102 --by 'Christopher Joyce'`

### 7. `camara-346155-136` Rejeitado o Requerimento de Retirada de Pauta. Resultado: 2 votos "Sim", 9 votos "Não". Quórum de votação: 11 votos.

- **Why first (-5 points):** procedural (lower); watched bill PL 580/2007; meaning line ready.
- **When / result:** 2024-08-13; Câmara; rejected; Sim 2, Não 9
- **On:** Altera a Lei nº 10.406, de 10 de janeiro de 2002 - Código Civil, para dispor sobre o contrato civil de união homoafetiva.
- **Area:** marriage and family
- **Lobbies:** Sim: PL 2. Não: PT 4, PSOL 4, PCdoB 1
- Meaning: **Sim** = to approve a procedural request (requerimento) on PL 580/2007 (Civil contract of 'união homoafetiva'; PL 5167/2009 was attached to it); **Não** = against the request. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (Rejeitado o Requerimento de Retirada de Pauta. Resultado: 2 votos "Sim", 9 votos "Não". Quórum de votação: 11 votos.): it decides the timetable or t)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc br --confirm camara-346155-136 --by 'Christopher Joyce'`

### 8. `camara-2351506-34` Rejeitado o Requerimento de Retirada de Pauta. Resultado: 1 voto "Sim", 39 votos "Não". Quórum de votação: 40 votos.

- **Why first (-17 points):** procedural (lower); watched bill PEC 5/2023; near-unanimous (1-39, lower); split PSOL (1 against their group); meaning line ready.
- **When / result:** 2023-09-19; Câmara; rejected; Sim 1, Não 39
- **On:** Acrescenta § 4º-A ao art. 150 da Constituição Federal, para dispor sobre a imunidade tributária de que tratam as suas alíneas “b” e “c” do inciso VI.
- **Area:** religious freedom
- **Lobbies:** Sim: PSOL 1. Não: PL 12, PT 6, UNIÃO 4, REPUBLICANOS 4, MDB 3, PSD 3, NOVO 2, PP 1, PSB 1, PODE 1, PSOL 1, AVANTE 1
- Meaning: **Sim** = to approve a procedural request (requerimento) on PEC 5/2023 (Extends tax immunity for religious organisations (art. 150 of the Constitution)); **Não** = against the request. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (Rejeitado o Requerimento de Retirada de Pauta. Resultado: 1 voto "Sim", 39 votos "Não". Quórum de votação: 40 votos.): it decides the timetable or t)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc br --confirm camara-2351506-34 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (2 waiting): #1 `camara-543252-60` 2024-11-27, 44 pts; #5 `camara-543252-45` 2024-11-13, 7 pts
- **free speech and civil liberties** (1 waiting): #4 `camara-2310837-8` 2023-04-25, 23 pts
- **religious freedom** (3 waiting): #2 `camara-2351506-95` 2026-05-28, 27 pts; #6 `camara-2351506-102` 2026-05-28, 0 pts; #8 `camara-2351506-34` 2023-09-19, -17 pts
- **marriage and family** (2 waiting): #3 `camara-346155-112` 2023-10-10, 25 pts; #7 `camara-346155-136` 2024-08-13, -5 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

