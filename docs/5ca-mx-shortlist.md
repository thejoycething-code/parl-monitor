# Mexico 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-20, by rules, no AI call. **This list confirms nothing.** It ranks the 51 readings waiting in `config/mx_stance.yaml` (1 proposed, 5 procedural, 45 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-mx-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc mx --confirm dip-66-234 dip-66-316 dip-66-280 dip-66-283 dip-66-200 --by 'Christopher Joyce'

## Top 20

### 1. `dip-66-234` DECRETO POR EL QUE SE ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE TURISMO, EN MATERIA DE TRATA DE PERSONAS (EN LO GENERAL Y EN LO 

- **Why first (55 points):** a vote on the whole text; tier 1; values proposed: one tick to sign; near-unanimous (463-0, lower); meaning line ready; this year.
- **When / result:** 2026-03-03; Cámara de Diputados; A favor 463, En contra 0
- **Area:** prostitution and trafficking
- **Lobbies:** A favor: MORENA 233, PAN 67, PVEM 59, PT 42, PRI 34, MC 27, IND 1
- Meaning: **A favor** = to approve 66/1952 (Adds provisions to the General Tourism Law on human trafficking, strengthening anti-trafficking measures in…) in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** A favor +2, En contra -2
  - Voted A favor on 66/1952 (Adds provisions to the General Tourism Law on human trafficking, strengthening anti-traffi): for passing it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (A favor 463, En contra 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc mx --confirm dip-66-234 --by 'Christopher Joyce'`

### 2. `dip-62-112064` De la Comisión de Derechos Humanos, con proyecto de decreto que adiciona un segundo párrafo a la fracción II del artículo 62 de la Ley Gener

- **Why first (53 points):** a vote on the whole text; tier 1; split PAN, PRD (5 against their group); meaning line ready.
- **When / result:** 2013-03-20; Cámara de Diputados; A favor 332, En contra 98, Abstain 3
- **Area:** prostitution and trafficking
- **Lobbies:** A favor: PRI 198, PRD 75, PVEM 21, PT 12, MC 12, PNA 10, PAN 4. En contra: PAN 97, PRD 1. Abstain: PRD 2, PAN 1
- Meaning: **A favor** = a Yes vote approved the human rights committee's decree adding a second paragraph to article 62 of the General Law on trafficking in persons, in general and in detail; **En contra** = a No vote opposed approving the human rights committee's decree adding a second paragraph to article 62 of the General Law on trafficking in persons. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 62/327: CitizenGO's position on 'De la Comisión de Derechos Humanos, con proyecto de decreto que adiciona un segundo párrafo a la fracción II del artículo 62 de la Ley Gener' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 62/327: CitizenGO's position on 'De la Comisión de Derec))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-62-112064` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-62-112064 --by 'Christopher Joyce'`

### 3. `dip-66-316` DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y ERRADICAR LOS DELITOS EN MATE

- **Why first (45 points):** a vote on the whole text; tier 1; near-unanimous (419-0, lower); meaning line ready; recent.
- **When / result:** 2026-10-20; Cámara de Diputados; A favor 419, En contra 0
- **Area:** prostitution and trafficking
- **Lobbies:** A favor: MORENA 225, PAN 55, PVEM 51, PT 36, PRI 31, MC 21
- Meaning: **A favor** = yes voted to approve the decree reforming the general law on human trafficking and victim protection, covering criminal recruitment, both overall and article by article; **En contra** = no would have voted against that decree, overall and article by article; no member chose No. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Unanimous: a vote everyone cast the same way tells no member apart.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc mx --confirm dip-66-316 --by 'Christopher Joyce'`

### 4. `dip-65-526` DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE SALUD, EN MATERIA DE OBJECIÓN DE CONCIENCIA (EN LO GE

- **Why first (45 points):** a vote on the whole text; tier 1; split MORENA, PRI (3 against their group); meaning line quotes the source.
- **When / result:** 2023-10-31; Cámara de Diputados; A favor 304, En contra 101, Abstain 13
- **Area:** abortion, religious freedom
- **Lobbies:** A favor: MORENA 170, PRI 46, PVEM 32, PT 24, MC 20, PRD 12. En contra: PAN 98, PRI 2, MORENA 1. Abstain: PRI 9, PT 2, PRD 1, MORENA 1
- Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 65/1093, 65/1122, 65/1130, 65/1244, 65/1293, 65/1628, 65/1707, 65/1877, 65/1989: CitizenGO's position on 'DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE L
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 65/1093, 65/1122, 65/1130, 65/1244, 65/1293, 65/1628, 65))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-65-526` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-65-526 --by 'Christopher Joyce'`

### 5. `dip-66-280` DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE LOS DERECHOS DE NIÑAS, NIÑOS Y ADOLESCENTES, EN MATER

- **Why first (40 points):** a vote on the whole text; tier 1; near-unanimous (449-0, lower); meaning line ready; this year.
- **When / result:** 2026-04-29; Cámara de Diputados; A favor 449, En contra 0
- **Area:** sex-based rights, parental rights and education, free speech and civil liberties, marriage and family
- **Lobbies:** A favor: MORENA 231, PAN 61, PVEM 57, PT 45, PRI 31, MC 23, IND 1
- Meaning: **A favor** = to approve 66/1483 (Lead initiative of the April 2026 reform of the Ley General de los Derechos de Niñas, Niños y Adolescentes…) in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Unanimous: a vote everyone cast the same way tells no member apart.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc mx --confirm dip-66-280 --by 'Christopher Joyce'`

### 6. `dip-66-283` DECRETO POR EL QUE SE REFORMAN Y ADICIONAN LOS ARTÍCULOS 199 OCTIES Y 199 NONIES DEL CÓDIGO PENAL FEDERAL Y 16 LA LEY GENERAL PARA PREVENIR,

- **Why first (40 points):** a vote on the whole text; tier 1; near-unanimous (455-0, lower); meaning line ready; this year.
- **When / result:** 2026-04-29; Cámara de Diputados; A favor 455, En contra 0
- **Area:** prostitution and trafficking
- **Lobbies:** A favor: MORENA 232, PAN 63, PVEM 58, PT 44, PRI 35, MC 22, IND 1
- Meaning: **A favor** = voting Yes approved the decree changing the federal Penal Code and the anti-trafficking law over crimes using artificial intelligence and digital editing, in general and in particular; **En contra** = voting No rejected the decree changing the federal Penal Code and the anti-trafficking law over crimes using artificial intelligence and digital editing, in general and in particular. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Unanimous: a vote everyone cast the same way tells no member apart.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc mx --confirm dip-66-283 --by 'Christopher Joyce'`

### 7. `dip-64-158` DECRETO POR EL QUE SE REFORMAN Y DEROGAN DIVERSAS DISPOSICIONES DEL CÓDIGO CIVIL FEDERAL, EN MATERIA DE PROHIBICIÓN DEL MATRIMONIO INFANTIL 

- **Why first (33 points):** a vote on the whole text; tier 1; near-unanimous (435-1, lower); split MORENA (1 against their group); meaning line ready.
- **When / result:** 2019-04-30; Cámara de Diputados; A favor 435, En contra 1
- **Area:** marriage and family
- **Lobbies:** A favor: MORENA 219, PAN 74, PRI 42, PT 34, MC 21, PES 19, PVEM 11, PRD 9, SP 6. En contra: MORENA 1
- Meaning: **A favor** = yes approved the decree banning child marriage by reforming and repealing parts of the Federal Civil Code, both in general and in its articles; **En contra** = no opposed the decree banning child marriage by reforming and repealing parts of the Federal Civil Code, both in general and in its articles. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 64/1090: CitizenGO's position on 'DECRETO POR EL QUE SE REFORMAN Y DEROGAN DIVERSAS DISPOSICIONES DEL CÓDIGO CIVIL FEDERAL, EN MATERIA DE PROHIBICIÓN DEL MATRIMONIO INFANTIL ' 
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 64/1090: CitizenGO's position on 'DECRETO POR EL QUE SE ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-64-158` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-64-158 --by 'Christopher Joyce'`

### 8. `dip-64-23` DECRETO, POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY DEL SEGURO SOCIAL Y DE LA LEY DEL INSTITUTO DE SEGURIDAD Y SERV

- **Why first (30 points):** a vote on the whole text; tier 1; near-unanimous (415-0, lower); meaning line ready.
- **When / result:** 2018-11-28; Cámara de Diputados; A favor 415, En contra 0, Abstain 6
- **Area:** marriage and family
- **Lobbies:** A favor: MORENA 233, PAN 57, PRI 36, PT 34, PES 17, MC 14, PRD 10, PVEM 8, SP 6. Abstain: PES 5, PT 1
- Meaning: **A favor** = voting yes approved the decree extending social security benefits to same-sex spouses and cohabiting partners, in general and in its articles; **En contra** = voting no opposed approving the decree extending social security benefits to same-sex spouses and cohabiting partners. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 64/373: CitizenGO's position on 'DECRETO, POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY DEL SEGURO SOCIAL Y DE LA LEY DEL INSTITUTO DE SEGURIDAD Y SERV' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 64/373: CitizenGO's position on 'DECRETO, POR EL QUE SE ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-64-23` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-64-23 --by 'Christopher Joyce'`

### 9. `dip-61-311124` De las Comisiones Unidas de Puntos Constitucionales, y de Justicia, con proyecto de decreto que adiciona el párrafo segundo de la fracción X

- **Why first (30 points):** a vote on the whole text; tier 1; near-unanimous (362-0, lower); meaning line ready.
- **When / result:** 2011-10-25; Cámara de Diputados; A favor 362, En contra 0, Abstain 2
- **Area:** free speech and civil liberties
- **Lobbies:** A favor: PRI 166, PAN 110, PRD 45, PVEM 20, PT 10, PNA 6, MC 4, SP 1. Abstain: PAN 2
- Meaning: **A favor** = backed the constitutional decree adding a second paragraph to article 73 on freedom of expression, in general and in detail, with the change the assembly accepted; **En contra** = a No vote opposed the constitutional decree adding a second paragraph to article 73 on freedom of expression, with the change the assembly accepted. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 61/1303: CitizenGO's position on 'De las Comisiones Unidas de Puntos Constitucionales, y de Justicia, con proyecto de decreto que adiciona el párrafo segundo de la fracción X' 
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 61/1303: CitizenGO's position on 'De las Comisiones Unid))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-61-311124` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-61-311124 --by 'Christopher Joyce'`

### 10. `dip-61-311156` De la Comisión de Derechos Humanos, con proyecto de decreto que deroga el último párrafo del artículo 6 de la Ley para prevenir y sancionar 

- **Why first (30 points):** a vote on the whole text; tier 1; near-unanimous (325-0, lower); meaning line ready.
- **When / result:** 2011-10-25; Cámara de Diputados; A favor 325, En contra 0, Abstain 1
- **Area:** prostitution and trafficking
- **Lobbies:** A favor: PRI 156, PAN 102, PRD 31, PVEM 18, PT 10, PNA 5, MC 2, SP 1. Abstain: PAN 1
- Meaning: **A favor** = backed the decree repealing the final paragraph of article 6 of the law on preventing and punishing human trafficking, in general and in detail; **En contra** = a No vote opposed the decree repealing the final paragraph of article 6 of the law on preventing and punishing human trafficking. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 61/162: CitizenGO's position on 'De la Comisión de Derechos Humanos, con proyecto de decreto que deroga el último párrafo del artículo 6 de la Ley para prevenir y sancionar ' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 61/162: CitizenGO's position on 'De la Comisión de Derec))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-61-311156` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-61-311156 --by 'Christopher Joyce'`

### 11. `dip-61-311025` De la Comisión de Derechos Humanos, con proyecto de decreto que reforma y adiciona diversas disposiciones de la Ley para prevenir y sanciona

- **Why first (30 points):** a vote on the whole text; tier 1; near-unanimous (350-0, lower); meaning line ready.
- **When / result:** 2011-09-29; Cámara de Diputados; A favor 350, En contra 0
- **Area:** prostitution and trafficking
- **Lobbies:** A favor: PRI 176, PAN 97, PRD 44, PVEM 14, PT 8, PNA 6, CONV 4, SP 1
- Meaning: **A favor** = backed the decree reforming and adding to various provisions of the law on preventing and punishing human trafficking, in general and in detail; **En contra** = a No vote opposed the decree reforming and adding to various provisions of the law on preventing and punishing human trafficking. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 61/1022: CitizenGO's position on 'De la Comisión de Derechos Humanos, con proyecto de decreto que reforma y adiciona diversas disposiciones de la Ley para prevenir y sanciona' 
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 61/1022: CitizenGO's position on 'De la Comisión de Dere))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-61-311025` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-61-311025 --by 'Christopher Joyce'`

### 12. `dip-61-212044` De la Comisión de Derechos Humanos, con proyecto de decreto que adiciona diversas disposiciones de la Ley para prevenir y sancionar la Trata

- **Why first (30 points):** a vote on the whole text; tier 1; near-unanimous (401-0, lower); meaning line ready.
- **When / result:** 2011-03-15; Cámara de Diputados; A favor 401, En contra 0, Abstain 6
- **Area:** prostitution and trafficking
- **Lobbies:** A favor: PRI 189, PAN 114, PRD 57, PVEM 20, CONV 7, PT 7, PNA 6, SP 1. Abstain: PT 4, PRI 2
- Meaning: **A favor** = voting Yes approved a decree adding provisions to the law on preventing and punishing human trafficking, in general and article by article, in one vote; **En contra** = voting No opposed approving that decree adding provisions to the human trafficking law, in general and in its particulars. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 61/1426: CitizenGO's position on 'De la Comisión de Derechos Humanos, con proyecto de decreto que adiciona diversas disposiciones de la Ley para prevenir y sancionar la Trata' 
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 61/1426: CitizenGO's position on 'De la Comisión de Dere))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-61-212044` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-61-212044 --by 'Christopher Joyce'`

### 13. `dip-66-200` DECRETO POR EL QUE SE REFORMAN, ADICIONAN Y DEROGAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA LA IGUALDAD ENTRE MUJERES Y HOMBRES; DE LA

- **Why first (23 points):** tier 1; split PRI (1 against their group); meaning line ready.
- **When / result:** 2025-12-02; Cámara de Diputados; A favor 333, En contra 70, Abstain 22
- **Area:** sex-based rights, migration
- **Lobbies:** A favor: MORENA 211, PVEM 54, PT 41, MC 25, IND 1, PRI 1. En contra: PAN 61, PRI 9. Abstain: PRI 21, MC 1
- Meaning: **A favor** = voting yes meant approving the decree amending several laws on gender equality, women's access to a life free of violence, health, education and social development; **En contra** = voting no meant opposing the decree amending several laws on gender equality and women's right to a life free of violence. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not placeable: a vote on the reserved articles of the substantive-equality package; which articles were reserved, and what they say, is unread.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc mx --confirm dip-66-200 --by 'Christopher Joyce'`

### 14. `dip-65-538` DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y ERRADICAR LOS DELITOS EN MATE

- **Why first (23 points):** a vote on the whole text; tier 1; near-unanimous (438-0, lower); meaning line quotes the source.
- **When / result:** 2023-11-23; Cámara de Diputados; A favor 438, En contra 0
- **Area:** prostitution and trafficking
- **Lobbies:** A favor: MORENA 176, PAN 101, PRI 57, PVEM 32, PT 30, MC 27, PRD 15
- Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 65/3829, 65/3991, 65/4245: CitizenGO's position on 'DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y ERRADICAR LOS
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 65/3829, 65/3991, 65/4245: CitizenGO's position on 'DECR))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-65-538` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-65-538 --by 'Christopher Joyce'`

### 15. `dip-65-518` DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y ERRADICAR LOS DELITOS EN MATE

- **Why first (23 points):** a vote on the whole text; tier 1; near-unanimous (412-0, lower); meaning line quotes the source.
- **When / result:** 2023-10-25; Cámara de Diputados; A favor 412, En contra 0
- **Area:** sex-based rights, prostitution and trafficking
- **Lobbies:** A favor: MORENA 170, PAN 85, PRI 57, PVEM 37, PT 30, MC 20, PRD 13
- Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 65/6117: CitizenGO's position on 'DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y ERRADICAR LOS DELITOS EN MATE' 
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 65/6117: CitizenGO's position on 'DECRETO POR EL QUE SE ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-65-518` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-65-518 --by 'Christopher Joyce'`

### 16. `dip-65-202` DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY DE MIGRACIÓN (EN LO GENERAL Y EN LO PARTICULAR) 8-Septiembre-202

- **Why first (23 points):** a vote on the whole text; tier 1; near-unanimous (456-0, lower); meaning line quotes the source.
- **When / result:** 2022-09-08; Cámara de Diputados; A favor 456, En contra 0
- **Area:** sex-based rights, migration
- **Lobbies:** A favor: MORENA 184, PAN 104, PRI 64, PVEM 39, PT 31, MC 23, PRD 11
- Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY DE MIGRACIÓN…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 65/1871: CitizenGO's position on 'DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY DE MIGRACIÓN (EN LO GENERAL Y EN LO PARTICULAR) 8-Septiembre-202' 
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 65/1871: CitizenGO's position on 'DECRETO POR EL QUE SE ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-65-202` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-65-202 --by 'Christopher Joyce'`

### 17. `dip-65-176` DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DEL CÓDIGO PENAL FEDERAL, EN MATERIA DE MATRIMONIO FORZADO DE PERSONAS MEN

- **Why first (23 points):** a vote on the whole text; tier 1; near-unanimous (474-0, lower); meaning line quotes the source.
- **When / result:** 2022-04-26; Cámara de Diputados; A favor 474, En contra 0
- **Area:** marriage and family, prostitution and trafficking
- **Lobbies:** A favor: MORENA 195, PAN 107, PRI 65, PVEM 39, PT 31, MC 23, PRD 14
- Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DEL CÓDIGO PENAL…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DEL CÓDIGO PENAL FEDERAL, EN MATERIA DE MATRIMONIO FORZADO DE PERSONAS MEN
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'DECRETO POR EL QUE S))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-65-176` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-65-176 --by 'Christopher Joyce'`

### 18. `dip-65-147` DECRETO POR EL QUE SE ADICIONA EL ARTÍCULO 105 DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y ERRADICAR LOS DELITOS EN MATERIA DE TRATA DE PER

- **Why first (23 points):** a vote on the whole text; tier 1; near-unanimous (472-0, lower); meaning line quotes the source.
- **When / result:** 2022-03-31; Cámara de Diputados; A favor 472, En contra 0
- **Area:** prostitution and trafficking
- **Lobbies:** A favor: MORENA 192, PAN 104, PRI 69, PVEM 41, PT 29, MC 24, PRD 13
- Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE ADICIONA EL ARTÍCULO 105 DE LA LEY GENERAL PARA PREVENIR, SANCIONAR…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'DECRETO POR EL QUE SE ADICIONA EL ARTÍCULO 105 DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y ERRADICAR LOS DELITOS EN MATERIA DE TRATA DE PER
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'DECRETO POR EL QUE S))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-65-147` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-65-147 --by 'Christopher Joyce'`

### 19. `dip-62-311077` De las Comisiones Unidas de Justicia, y de Derechos Humanos, con proyecto de decreto que reforma, adiciona y deroga diversas disposiciones d

- **Why first (21 points):** amendment-level (lower); tier 1; split MC, PRD (32 against their group); meaning line ready.
- **When / result:** 2014-12-03; Cámara de Diputados; A favor 301, En contra 49, Abstain 4
- **Area:** prostitution and trafficking
- **Lobbies:** A favor: PRI 170, PAN 79, PRD 27, PVEM 15, PNA 5, MC 5. En contra: PRD 29, PT 11, MC 9. Abstain: PRD 4
- Meaning: **A favor** = approving 16 reserved articles of the anti-trafficking law reform decree, as set out in the committee report; **En contra** = voting against those 16 reserved articles of the anti-trafficking law reform decree, so they are not approved as the committee proposed. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('De las Comisiones Unidas de Justicia, y de Derechos Humanos, con proyecto de decreto que reforma, adiciona y deroga dive'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('De las Comisiones Unidas de Justicia, y de Derechos Humanos, con proyecto de decreto que reforma, ad))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-62-311077` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-62-311077 --by 'Christopher Joyce'`

### 20. `dip-62-311078` De las Comisiones Unidas de Justicia, y de Derechos Humanos, con proyecto de decreto que reforma, adiciona y deroga diversas disposiciones d

- **Why first (15 points):** amendment-level (lower); tier 1; split PAN, PRD (8 against their group); meaning line ready.
- **When / result:** 2014-12-03; Cámara de Diputados; A favor 255, En contra 77, Abstain 4
- **Area:** prostitution and trafficking
- **Lobbies:** A favor: PRI 162, PRD 51, PVEM 13, MC 13, PT 9, PNA 5, PAN 2. En contra: PAN 71, PRD 6. Abstain: PRD 2, PAN 1, PT 1
- Meaning: **A favor** = approving reserved articles 84 and 86 of the anti-trafficking law reform decree, as set out in the committee report; **En contra** = voting against reserved articles 84 and 86 of the anti-trafficking law reform decree, so they are not approved as the committee proposed. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('De las Comisiones Unidas de Justicia, y de Derechos Humanos, con proyecto de decreto que reforma, adiciona y deroga dive'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('De las Comisiones Unidas de Justicia, y de Derechos Humanos, con proyecto de decreto que reforma, ad))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `dip-62-311078` in config/mx_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc mx --confirm dip-62-311078 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (3 waiting): #4 `dip-65-526` 2023-10-31, 45 pts; #22 `dip-65-527` 2023-10-31, 9 pts; #23 `sen-63-3686227-3686608` 2018-03-22, 9 pts
- **sex-based rights** (11 waiting): #5 `dip-66-280` 2026-04-29, 40 pts; #13 `dip-66-200` 2025-12-02, 23 pts; #15 `dip-65-518` 2023-10-25, 23 pts
- **parental rights and education** (1 waiting): #5 `dip-66-280` 2026-04-29, 40 pts
- **free speech and civil liberties** (5 waiting): #5 `dip-66-280` 2026-04-29, 40 pts; #9 `dip-61-311124` 2011-10-25, 30 pts; #40 `sen-63-3652901-3652913` 2017-12-14, -10 pts
- **religious freedom** (6 waiting): #4 `dip-65-526` 2023-10-31, 45 pts; #21 `sen-61-2737775-2738633` 2011-02-22, 11 pts; #22 `dip-65-527` 2023-10-31, 9 pts
- **marriage and family** (5 waiting): #5 `dip-66-280` 2026-04-29, 40 pts; #7 `dip-64-158` 2019-04-30, 33 pts; #8 `dip-64-23` 2018-11-28, 30 pts
- **surrogacy and embryology** (1 waiting): #32 `sen-63-3375219-3378099` 2016-04-28, -7 pts
- **migration** (10 waiting): #13 `dip-66-200` 2025-12-02, 23 pts; #16 `dip-65-202` 2022-09-08, 23 pts; #21 `sen-61-2737775-2738633` 2011-02-22, 11 pts
- **prostitution and trafficking** (30 waiting): #1 `dip-66-234` 2026-03-03, 55 pts; #2 `dip-62-112064` 2013-03-20, 53 pts; #3 `dip-66-316` 2026-10-20, 45 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

