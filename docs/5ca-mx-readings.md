# Mexico 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person. Senate roll calls from Gobernación's SIL. * One senator's vote on that division is unknown (SIL's list falls one short of its own tally); the names listed are trusted.

**To amend any reading** (a signer for mx in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc mx --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc mx --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/mx_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 1 proposed, 5 procedural (evidence only), 45 need reading, 0 confirmed (0 automatically). 98 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Proposed readings

### [ ] `dip-66-234` DECRETO POR EL QUE SE ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE TURISMO, EN MATERIA DE TRATA DE PERSONAS (EN LO GENERAL Y EN LO PARTICULAR)

- **When / result:** 2026-03-03; Cámara de Diputados; A favor 463, En contra 0
- **Lobbies:** A favor: MORENA 233, PAN 67, PVEM 59, PT 42, PRI 34, MC 27, IND 1
- Meaning: **A favor** = to approve 66/1952 (Adds provisions to the General Tourism Law on human trafficking, strengthening anti-trafficking measures in…) in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** A favor +2 (Voted A favor on 66/1952 (Adds provisions to the General Tourism Law on human trafficking, strengthening anti-traffi): for passing it, with CitizenGO's position.); En contra -2 (Voted En contra on 66/1952 (Adds provisions to the General Tourism Law on human trafficking, strengthening anti-traffi): against passing it, against CitizenGO's position.)
- **Reasoning:** Area 12 (prostitution and trafficking). Bill direction on file for 66/1952 (CONFIRMED): passing it is WITH us -- Adds provisions to the General Tourism Law on human trafficking, strengthening anti-trafficking measures in the tourism sector. This vote is a vote on the whole text or the motion itself, so A favor is with us.
- **Auto-check:** left for a person: not placeable (unanimous (A favor 463, En contra 0): it tells nobody apart)

## Procedural (evidence only once confirmed)

### [ ] `dip-66-316` DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y ERRADICAR LOS DELITOS EN MATERIA DE TRATA DE PERS

- 2026-10-20; Unanimous: a vote everyone cast the same way tells no member apart.
- Meaning: **A favor** = yes voted to approve the decree reforming the general law on human trafficking and victim protection, covering criminal recruitment, both overall and article by article; **En contra** = no would have voted against that decree, overall and article by article; no member chose No. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `dip-66-283` DECRETO POR EL QUE SE REFORMAN Y ADICIONAN LOS ARTÍCULOS 199 OCTIES Y 199 NONIES DEL CÓDIGO PENAL FEDERAL Y 16 LA LEY GENERAL PARA PREVENIR, SANCIONAR Y ERRADIC

- 2026-04-29; Unanimous: a vote everyone cast the same way tells no member apart.
- Meaning: **A favor** = voting Yes approved the decree changing the federal Penal Code and the anti-trafficking law over crimes using artificial intelligence and digital editing, in general and in particular; **En contra** = voting No rejected the decree changing the federal Penal Code and the anti-trafficking law over crimes using artificial intelligence and digital editing, in general and in particular. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `dip-66-280` DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE LOS DERECHOS DE NIÑAS, NIÑOS Y ADOLESCENTES, EN MATERIA DE PROTECCIÓN A E

- 2026-04-29; Unanimous: a vote everyone cast the same way tells no member apart.
- Meaning: **A favor** = to approve 66/1483 (Lead initiative of the April 2026 reform of the Ley General de los Derechos de Niñas, Niños y Adolescentes…) in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `dip-66-200` DECRETO POR EL QUE SE REFORMAN, ADICIONAN Y DEROGAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA LA IGUALDAD ENTRE MUJERES Y HOMBRES; DE LA LEY GENERAL DE ACCE

- 2025-12-02; Not placeable: a vote on the reserved articles of the substantive-equality package; which articles were reserved, and what they say, is unread.
- Meaning: **A favor** = voting yes meant approving the decree amending several laws on gender equality, women's access to a life free of violence, health, education and social development; **En contra** = voting no meant opposing the decree amending several laws on gender equality and women's right to a life free of violence. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `dip-66-199` DECRETO POR EL QUE SE REFORMAN, ADICIONAN Y DEROGAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA LA IGUALDAD ENTRE MUJERES Y HOMBRES; DE LA LEY GENERAL DE ACCE

- 2025-12-02; Unanimous: a vote everyone cast the same way tells no member apart.
- Meaning: **A favor** = voting yes meant approving the decree amending several laws on gender equality, women's access to a life free of violence, health, education and social development; **En contra** = voting no meant opposing the decree amending several laws on gender equality and women's right to a life free of violence. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `sen-66-5036730-5037499` 2026-03-11 Con proyecto decreto por el que reforma y adiciona diversas disposiciones de la Ley de Migración y de la Ley G [other]: The kind of vote could not be read from its wording ('Con proyecto decreto por el que reforma y adiciona diversas disposiciones de la Ley de Migración y de la Ley General par'): read the question put, then write yea/nay.
- `sen-66-4995977-4998490` 2025-12-09 Con proyecto de decreto por el que reforma, adiciona y deroga diversas disposiciones de la Ley General para la [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto por el que reforma, adiciona y deroga diversas disposiciones de la Ley General para la Igualdad '): read the question put, then write yea/nay.
- `sen-65-4752143-4752491` 2024-04-25 Con proyecto de decreto que reforma y adiciona diversas disposiciones de la Ley General para Prevenir, Sancion [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto que reforma y adiciona diversas disposiciones de la Ley General para Prevenir, Sancionar y Errad'): read the question put, then write yea/nay.
- `dip-65-538` 2023-11-23 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 65/3829, 65/3991, 65/4245: CitizenGO's position on 'DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL 
  - Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- `dip-65-527` 2023-10-31 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE SALUD, EN MATERIA DE OB [amendment]: An amendment, an article or one point ('DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE SALUD, EN MATERIA DE OBJECIÓN DE '): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE…” in its articles (after its approval in general); **En contra** = against approving those articles. _(by rule, from the vote's wording and the bill)_
- `dip-65-526` 2023-10-31 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE SALUD, EN MATERIA DE OB [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 65/1093, 65/1122, 65/1130, 65/1244, 65/1293, 65/1628, 65/1707, 65/1877, 65/1989: CitizenGO's position on 'DECRETO POR EL QUE SE REFORMAN
  - Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- `dip-65-519` 2023-10-25 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y [amendment]: An amendment, an article or one point ('DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y ERRADICAR'): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA…” in its articles (after its approval in general); **En contra** = against approving those articles. _(by rule, from the vote's wording and the bill)_
- `dip-65-518` 2023-10-25 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 65/6117: CitizenGO's position on 'DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA PREVENIR, SAN
  - Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- `sen-65-4515597-4516238` 2023-03-15 Con proyecto de decreto que reforma el artículo 205-Bis y se adiciona un Capítulo IX al Título Octavo del Códi [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto que reforma el artículo 205-Bis y se adiciona un Capítulo IX al Título Octavo del Código Penal F'): read the question put, then write yea/nay.
- `sen-65-4495375-4497360` 2023-02-21 Con proyecto de decreto que adiciona un párrafo segundo al artículo 105 de la Ley General para Prevenir, Sanci [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto que adiciona un párrafo segundo al artículo 105 de la Ley General para Prevenir, Sancionar y Err'): read the question put, then write yea/nay.
- `sen-65-4469271-4470139` 2022-12-13 Con proyecto de decreto que reforma y adiciona diversas disposiciones de la Ley General para Prevenir, Sancion [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto que reforma y adiciona diversas disposiciones de la Ley General para Prevenir, Sancionar y Errad'): read the question put, then write yea/nay.
- `sen-65-4428666-4429675` 2022-11-03 Con proyecto de decreto que reforma 108 ordenamientos (en materia de paridad y lenguaje no sexista). [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto que reforma 108 ordenamientos (en materia de paridad y lenguaje no sexista).'): read the question put, then write yea/nay.
- `sen-65-4409937-4409994` 2022-10-11 Con proyecto de decreto que adiciona un Capítulo IX denominado Delitos contra la Orientación Sexual o la Ident [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto que adiciona un Capítulo IX denominado Delitos contra la Orientación Sexual o la Identidad de Gé'): read the question put, then write yea/nay.
- `dip-65-202` 2022-09-08 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY DE MIGRACIÓN (EN LO GENERAL Y EN L [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 65/1871: CitizenGO's position on 'DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY DE MIGRACIÓN (EN LO GENERA
  - Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY DE MIGRACIÓN…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- `dip-65-176` 2022-04-26 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DEL CÓDIGO PENAL FEDERAL, EN MATERIA DE MATR [final]: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DEL CÓDIGO PENAL FEDERAL, EN MATER
  - Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DEL CÓDIGO PENAL…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- `dip-65-147` 2022-03-31 DECRETO POR EL QUE SE ADICIONA EL ARTÍCULO 105 DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y ERRADICAR LOS DELI [final]: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'DECRETO POR EL QUE SE ADICIONA EL ARTÍCULO 105 DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y ERRADICA
  - Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE ADICIONA EL ARTÍCULO 105 DE LA LEY GENERAL PARA PREVENIR, SANCIONAR…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- `sen-65-4287882-4290215` 2021-12-14 Con proyecto de decreto que reforma el artículo 3 de la Ley de Migración (en materia de lenguaje incluyente). [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto que reforma el artículo 3 de la Ley de Migración (en materia de lenguaje incluyente).'): read the question put, then write yea/nay.
- `sen-65-4287878-4290213` 2021-12-14 Con proyecto de decreto que reforma diversas disposiciones de la Ley de Migración (en materia de lenguaje incl [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto que reforma diversas disposiciones de la Ley de Migración (en materia de lenguaje incluyente).'): read the question put, then write yea/nay.
- `dip-64-158` 2019-04-30 DECRETO POR EL QUE SE REFORMAN Y DEROGAN DIVERSAS DISPOSICIONES DEL CÓDIGO CIVIL FEDERAL, EN MATERIA DE PROHIB [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 64/1090: CitizenGO's position on 'DECRETO POR EL QUE SE REFORMAN Y DEROGAN DIVERSAS DISPOSICIONES DEL CÓDIGO CIVIL FEDERAL, EN MATERIA D
  - Meaning: **A favor** = yes approved the decree banning child marriage by reforming and repealing parts of the Federal Civil Code, both in general and in its articles; **En contra** = no opposed the decree banning child marriage by reforming and repealing parts of the Federal Civil Code, both in general and in its articles. _(read by the free session judge)_
- `dip-64-23` 2018-11-28 DECRETO, POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY DEL SEGURO SOCIAL Y DE LA LEY DEL [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 64/373: CitizenGO's position on 'DECRETO, POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY DEL SEGURO SOCIAL Y DE LA 
  - Meaning: **A favor** = voting yes approved the decree extending social security benefits to same-sex spouses and cohabiting partners, in general and in its articles; **En contra** = voting no opposed approving the decree extending social security benefits to same-sex spouses and cohabiting partners. _(read by the free session judge)_
- `sen-63-3686227-3686608` 2018-03-22 Con proyecto de decreto que adiciona un artículo 10 Bis a la Ley General de Salud, en materia de objeción de c [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto que adiciona un artículo 10 Bis a la Ley General de Salud, en materia de objeción de conciencia.'): read the question put, then write yea/nay.
- `sen-63-3652901-3652913` 2017-12-14 Con proyecto de decreto que reforma el Código Penal Federal, en materia de pornografía infantil. [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto que reforma el Código Penal Federal, en materia de pornografía infantil.'): read the question put, then write yea/nay.
- `sen-63-3495201-3496044` 2017-03-07 Con proyecto de decreto por el que se reforma la fracción III del artículo 84 de la Ley General para Prevenir, [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto por el que se reforma la fracción III del artículo 84 de la Ley General para Prevenir, Sancionar'): read the question put, then write yea/nay.
- `sen-63-3434892-3435559` 2016-10-27 Con proyecto de decreto que reforma, adiciona y deroga diversas disposiciones de la Ley General para Prevenir, [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto que reforma, adiciona y deroga diversas disposiciones de la Ley General para Prevenir, Sancionar'): read the question put, then write yea/nay.
- `sen-63-3375219-3378099` 2016-04-28 Con proyecto de decreto por el que se reforman y adicionan diversas disposiciones a la Ley General de Salud, e [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto por el que se reforman y adicionan diversas disposiciones a la Ley General de Salud, en materia '): read the question put, then write yea/nay.
- `dip-62-311078` 2014-12-03 De las Comisiones Unidas de Justicia, y de Derechos Humanos, con proyecto de decreto que reforma, adiciona y d [amendment]: An amendment, an article or one point ('De las Comisiones Unidas de Justicia, y de Derechos Humanos, con proyecto de decreto que reforma, adiciona y deroga dive'): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = approving reserved articles 84 and 86 of the anti-trafficking law reform decree, as set out in the committee report; **En contra** = voting against reserved articles 84 and 86 of the anti-trafficking law reform decree, so they are not approved as the committee proposed. _(read by the free session judge)_
- `dip-62-311077` 2014-12-03 De las Comisiones Unidas de Justicia, y de Derechos Humanos, con proyecto de decreto que reforma, adiciona y d [amendment]: An amendment, an article or one point ('De las Comisiones Unidas de Justicia, y de Derechos Humanos, con proyecto de decreto que reforma, adiciona y deroga dive'): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = approving 16 reserved articles of the anti-trafficking law reform decree, as set out in the committee report; **En contra** = voting against those 16 reserved articles of the anti-trafficking law reform decree, so they are not approved as the committee proposed. _(read by the free session judge)_
- `dip-62-311076` 2014-12-03 De las Comisiones Unidas de Justicia, y de Derechos Humanos, con proyecto de decreto que reforma, adiciona y d [amendment]: An amendment, an article or one point ('De las Comisiones Unidas de Justicia, y de Derechos Humanos, con proyecto de decreto que reforma, adiciona y deroga dive'): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = approving the decree amending the general law on human trafficking and victim protection, in general and in its unreserved articles; **En contra** = voting against approving that decree in general and in its unreserved articles. _(read by the free session judge)_
- `sen-62-3066501-3066656` 2014-02-12 Que reforma, adiciona y deroga diversos ordenamientos de la Ley General para Prevenir, Sancionar y Erradicar l [other]: The kind of vote could not be read from its wording ('Que reforma, adiciona y deroga diversos ordenamientos de la Ley General para Prevenir, Sancionar y Erradicar los Delitos'): read the question put, then write yea/nay.
- `sen-62-3065165-3065661` 2014-02-11 Que adiciona un segundo párrafo a la fracción II del artículo 62 de la Ley General para Prevenir, Sancionar y  [other]: The kind of vote could not be read from its wording ('Que adiciona un segundo párrafo a la fracción II del artículo 62 de la Ley General para Prevenir, Sancionar y Erradicar '): read the question put, then write yea/nay.
- `sen-62-3064327-3064724` 2014-02-06 Que aprueba el retiro de la reserva expresa al artículo 31 de la Convención sobre el Estatuto de los Apátridas [other]: The kind of vote could not be read from its wording ('Que aprueba el retiro de la reserva expresa al artículo 31 de la Convención sobre el Estatuto de los Apátridas, que se r'): read the question put, then write yea/nay.
- `sen-62-3035536-3035900` 2013-11-07 En relación con el proyecto de adición de un Título Vigésimo Séptimo al Código Penal Federal, denominado -De l [other]: The kind of vote could not be read from its wording ('En relación con el proyecto de adición de un Título Vigésimo Séptimo al Código Penal Federal, denominado -De los delitos'): read the question put, then write yea/nay.
- `dip-62-112064` 2013-03-20 De la Comisión de Derechos Humanos, con proyecto de decreto que adiciona un segundo párrafo a la fracción II d [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 62/327: CitizenGO's position on 'De la Comisión de Derechos Humanos, con proyecto de decreto que adiciona un segundo párrafo a la fracci
  - Meaning: **A favor** = a Yes vote approved the human rights committee's decree adding a second paragraph to article 62 of the General Law on trafficking in persons, in general and in detail; **En contra** = a No vote opposed approving the human rights committee's decree adding a second paragraph to article 62 of the General Law on trafficking in persons. _(read by the free session judge)_
- `dip-61-312100` 2012-04-27 De las Comisiones Unidas de Derechos Humanos y de Justicia, con proyecto de decreto que expide la Ley General  [other]: The kind of vote could not be read from its wording ('De las Comisiones Unidas de Derechos Humanos y de Justicia, con proyecto de decreto que expide la Ley General para preve'): read the question put, then write yea/nay.
  - Meaning: **A favor** = voting yes approved the General Law against human trafficking, with victim protection, and related reforms to federal criminal legislation; **En contra** = voting no opposed that General Law against human trafficking and its related reforms to federal criminal legislation. _(read by the free session judge)_
- `sen-61-2876675-2876738` 2012-04-24 Que expide la Ley General para prevenir, sancionar y erradicar los Delitos en materia de Trata de Personas y p [other]: The kind of vote could not be read from its wording ('Que expide la Ley General para prevenir, sancionar y erradicar los Delitos en materia de Trata de Personas y para la Pro'): read the question put, then write yea/nay.
- `dip-61-312050` 2012-03-15 De las Comisiones Unidas de Derechos Humanos, y de Justicia, con proyecto de decreto que expide la Ley General [other]: The kind of vote could not be read from its wording ('De las Comisiones Unidas de Derechos Humanos, y de Justicia, con proyecto de decreto que expide la Ley General para prev'): read the question put, then write yea/nay.
  - Meaning: **A favor** = voting yes approved the General Law against human trafficking, with victim protection, and related reforms to federal criminal legislation; **En contra** = voting no opposed that General Law against human trafficking and its related reforms to federal criminal legislation. _(read by the free session judge)_
- `dip-61-312049` 2012-03-15 De las Comisiones Unidas de Derechos Humanos, y de Justicia, con proyecto de decreto que expide la Ley General [other]: The kind of vote could not be read from its wording ('De las Comisiones Unidas de Derechos Humanos, y de Justicia, con proyecto de decreto que expide la Ley General para prev'): read the question put, then write yea/nay.
  - Meaning: **A favor** = voting yes approved the General Law against human trafficking, with victim protection, and related reforms to federal criminal legislation; **En contra** = voting no opposed that General Law against human trafficking and its related reforms to federal criminal legislation. _(read by the free session judge)_
- `dip-61-311156` 2011-10-25 De la Comisión de Derechos Humanos, con proyecto de decreto que deroga el último párrafo del artículo 6 de la  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 61/162: CitizenGO's position on 'De la Comisión de Derechos Humanos, con proyecto de decreto que deroga el último párrafo del artículo 6
  - Meaning: **A favor** = backed the decree repealing the final paragraph of article 6 of the law on preventing and punishing human trafficking, in general and in detail; **En contra** = a No vote opposed the decree repealing the final paragraph of article 6 of the law on preventing and punishing human trafficking. _(read by the free session judge)_
- `dip-61-311124` 2011-10-25 De las Comisiones Unidas de Puntos Constitucionales, y de Justicia, con proyecto de decreto que adiciona el pá [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 61/1303: CitizenGO's position on 'De las Comisiones Unidas de Puntos Constitucionales, y de Justicia, con proyecto de decreto que adicio
  - Meaning: **A favor** = backed the constitutional decree adding a second paragraph to article 73 on freedom of expression, in general and in detail, with the change the assembly accepted; **En contra** = a No vote opposed the constitutional decree adding a second paragraph to article 73 on freedom of expression, with the change the assembly accepted. _(read by the free session judge)_
- `dip-61-311025` 2011-09-29 De la Comisión de Derechos Humanos, con proyecto de decreto que reforma y adiciona diversas disposiciones de l [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 61/1022: CitizenGO's position on 'De la Comisión de Derechos Humanos, con proyecto de decreto que reforma y adiciona diversas disposicio
  - Meaning: **A favor** = backed the decree reforming and adding to various provisions of the law on preventing and punishing human trafficking, in general and in detail; **En contra** = a No vote opposed the decree reforming and adding to various provisions of the law on preventing and punishing human trafficking. _(read by the free session judge)_
- `dip-61-212120` 2011-04-29 De las Comisiones Unidas de Población, Fronteras y Asuntos Migratorios y de Justicia, con proyecto de decreto  [other]: The kind of vote could not be read from its wording ('De las Comisiones Unidas de Población, Fronteras y Asuntos Migratorios y de Justicia, con proyecto de decreto que expide'): read the question put, then write yea/nay.
  - Meaning: **A favor** = voting to approve the committee report recommending the new Migration Law and changes to several related laws; **En contra** = voting against the committee report recommending the new Migration Law and changes to several related laws. _(read by the free session judge)_
- `sen-61-2765084-2766443` 2011-04-14 Que adiciona diversas disposiciones a los artículos 5 y 13 de la Ley para Prevenir y Sancionar la Trata de Per [other]: The kind of vote could not be read from its wording ('Que adiciona diversas disposiciones a los artículos 5 y 13 de la Ley para Prevenir y Sancionar la Trata de Personas.'): read the question put, then write yea/nay.
- `dip-61-212044` 2011-03-15 De la Comisión de Derechos Humanos, con proyecto de decreto que adiciona diversas disposiciones de la Ley para [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 61/1426: CitizenGO's position on 'De la Comisión de Derechos Humanos, con proyecto de decreto que adiciona diversas disposiciones de la 
  - Meaning: **A favor** = voting Yes approved a decree adding provisions to the law on preventing and punishing human trafficking, in general and article by article, in one vote; **En contra** = voting No opposed approving that decree adding provisions to the human trafficking law, in general and in its particulars. _(read by the free session judge)_
- `sen-61-2737775-2738633` 2011-02-22 Que expide la Ley de Migración y se reforma, deroga y adiciona diversas disposiciones de la Ley General de Pob [other]: The kind of vote could not be read from its wording ('Que expide la Ley de Migración y se reforma, deroga y adiciona diversas disposiciones de la Ley General de Población, de'): read the question put, then write yea/nay.
- `sen-61-2664108-2664160` 2010-04-29 Con proyecto de decreto que reforma y adiciona diversas disposiciones del Código Penal Federal; del Código Fed [other]: The kind of vote could not be read from its wording ('Con proyecto de decreto que reforma y adiciona diversas disposiciones del Código Penal Federal; del Código Federal de Pr'): read the question put, then write yea/nay.

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `sen-66-5146374-5147018` 2026-09-29 Con proyecto de decreto por el que reforma y adiciona los artículos 82, 116 y 122 de la Constitución Política 
- `dip-66-299` 2026-09-22 DECRETO POR EL QUE REFORMAN Y ADICIONAN LOS ARTÍCULOS 82, 116 Y 122 DE LA CONSTITUCIÓN POLÍTICA DE LOS ESTADOS
- `dip-66-298` 2026-09-22 DECRETO POR EL QUE REFORMAN Y ADICIONAN LOS ARTÍCULOS 82, 116 Y 122 DE LA CONSTITUCIÓN POLÍTICA DE LOS ESTADOS
- `dip-66-281` 2026-04-29 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN LOS ARTÍCULOS 18 Y 52 DE LA LEY DE MIGRACIÓN (EN LO GENERAL Y EN LO
- `sen-65-4747012-4748987` 2024-04-23 Con proyecto de decreto que adiciona un tercer párrafo al artículo 314 y un tercer párrafo al artículo 1144 de
- `dip-65-709` 2024-04-10 DECRETO POR EL QUE SE REFORMAN DIVERSAS DISPOSICIONES DEL ARTÍCULO 3 DE LA LEY DE MIGRACIÓN (EN LO GENERAL Y E
- `dip-65-676` 2024-03-21 DECRETO POR EL QUE SE REFORMAN DIVERSAS DISPOSICIONES DE LA LEY SOBRE REFUGIADOS, PROTECCIÓN COMPLEMENTARIA Y 
- `dip-65-594` 2024-02-08 MINUTA CON PROYECTO DE DECRETO POR EL QUE SE REFORMA Y ADICIONA EL ARTÍCULO 36 DE LA LEY DE MIGRACIÓN (EN LO G
- `sen-65-4659050-4661551` 2023-11-22 Con proyecto de decreto que reforma y adiciona disposiciones de la Ley General de Cultura y Derechos Culturale
- `sen-65-4614309-4616752` 2023-10-03 Con proyecto de decreto que reforma y adiciona el artículo 52 de la Ley de Migración, sobre estancias y proced
- `dip-65-361` 2023-03-08 DECRETO POR EL QUE SE ADICIONA UN TERCER PÁRRAFO AL ARTÍCULO 97 DE LA LEY DE MIGRACIÓN (EN LO GENERAL Y EN LO 
- `sen-65-4492760-4493358` 2023-02-15 Con proyecto de decreto que reforma el párrafo primero del artículo 25 de la Ley de Migración.
- `sen-65-4490717-4491674` 2023-02-14 Con proyecto de decreto que reforma el artículo 87 de la Ley de Migración.
- `sen-65-4450169-4450776` 2022-11-24 Con proyecto de decreto que reforma los artículos 8 y 29 de la Ley de Migración; y los artículos 13 y 18 de la
- `sen-65-4342846-4343596` 2022-03-24 Con proyecto de decreto que reforma el segundo párrafo del artículo 35 de la Ley de Migración (para agilizar e
- `sen-65-4287886-4290218` 2021-12-14 Con proyecto de decreto que reforma y adiciona diversas disposiciones de la Ley sobre Refugiados, Protección C
- `sen-65-4287874-4290211` 2021-12-14 Con proyecto de decreto que reforma el párrafo quinto y adiciona los párrafos sexto y séptimo del artículo 36 
- `sen-65-4287869-4290209` 2021-12-14 Con proyecto de decreto que adiciona la fracción V al artículo 107 de la Ley de Migración.
- `dip-64-734` 2021-04-13 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE SALUD, EN MATERIA DE DO
- `dip-64-733` 2021-04-13 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE SALUD, EN MATERIA DE DO
- `dip-64-709` 2021-03-25 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN LOS ARTÍCULOS 2 Y 28 DE LA LEY DE MIGRACIÓN (EN LO GENERAL Y EN LO 
- `dip-64-613` 2021-02-03 DECRETO POR EL QUE SE REFORMA EL SEGUNDO PÁRRAFO DEL ARTÍCULO 35 DE LA LEY DE MIGRACIÓN (EN LO GENERAL Y EN LO
- `dip-64-600` 2020-12-14 DECRETO POR EL QUE SE REFORMA EL ARTÍCULO 30 DE LA CONSTITUCIÓN POLÍTICA DE LOS ESTADOS UNIDOS MEXICANOS, EN M
- `dip-64-571` 2020-12-03 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY DE MIGRACIÓN (EN LO GENERAL Y EN L
- `dip-64-555` 2020-12-01 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY SOBRE REFUGIADOS, PROTECCIÓN COMPL
- `dip-64-554` 2020-12-01 DECRETO POR EL QUE SE ADICIONA UN PÁRRAFO SEGUNDO A LA FRACCIÓN VII DEL ARTÍCULO 3O. DE LA LEY DE NACIONALIDAD
- `dip-64-538` 2020-11-26 DECRETO POR EL QUE SE REFORMAN LOS ARTÍCULOS 11 Y 20 DE LA LEY DE NACIONALIDAD (EN LO GENERAL Y EN LO PARTICUL
- `dip-64-537` 2020-11-26 DECRETO POR EL QUE SE REFORMAN LOS ARTÍCULOS 43, 64 Y 144 DE LA LEY DE MIGRACIÓN (EN LO GENERAL Y EN LO PARTIC
- `sen-64-4109694-4111063` 2020-11-18 Con proyecto de decreto que reforma la fracción II del inciso A) del artículo 30 de la Constitución Política d
- `dip-64-443` 2020-09-29 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY DE MIGRACIÓN Y DE LA LEY SOBRE REF
- `sen-64-4009349-4009971` 2020-02-27 Con proyecto de decreto por el que se reforma el primer párrafo y se adiciona un segundo párrafo al artículo 9
- `sen-64-3958808-3959945` 2019-11-05 Con proyecto de decreto que reforma el artículo 1 de la Ley de Migración.
- `dip-64-108` 2019-04-03 DECRETO POR EL QUE SE REFORMA EL ARTÍCULO 93 DE LA LEY DE MIGRACIÓN (EN LO GENERAL Y EN LO PARTICULAR)
- `dip-64-107` 2019-04-03 DECRETO POR EL QUE SE REFORMAN LOS ARTÍCULOS 109 Y 140 DE LA LEY DE MIGRACIÓN (EN LO GENERAL Y EN LO PARTICULA
- `dip-64-106` 2019-04-03 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN LOS ARTÍCULOS 70 Y 70 BIS DE LA LEY DE MIGRACIÓN (EN LO GENERAL Y E
- `dip-64-94` 2019-04-02 DECRETO POR EL QUE EL HONORABLE CONGRESO DE LA UNIÓN, DECLARA LA TERCERA SEMANA DE DICIEMBRE DE CADA AÑO, COMO
- `sen-63-3709241-3710026` 2018-04-26 Con proyecto de decreto que reforma los artículos 3 y 111 de la Ley de Migración.
- `sen-63-3707412-3710091` 2018-04-26 Con proyecto de decreto que reforma los artículos 109 y 140 de la Ley de Migración.
- `sen-63-3707407-3710071` 2018-04-26 Con proyecto de decreto que reforma el artículo 70 y adiciona un artículo 70 Bis a la Ley de Migración.
- `sen-63-3707402-3710028` 2018-04-26 Con proyecto de decreto que reforma los artículos 43, 64 y 144 de la Ley de Migración.
- `sen-63-3707397-3710059` 2018-04-26 Con proyecto de decreto que reforma el primer párrafo y se adiciona un cuarto párrafo al artículo 159 de la Le
- `sen-63-3707392-3714742` 2018-04-26 Con proyecto de decreto que reforma y adiciona diversas disposiciones de la Ley de Migración.
- `sen-63-3707387-3710049` 2018-04-26 Con proyecto de decreto que reforma la fracción I del artículo 30 de la Ley de Migración.
- `sen-63-3707382-3710046` 2018-04-26 Con proyecto de decreto que reforma el primer párrafo del artículo 66 de la Ley de Migración.
- `dip-63-312050` 2018-04-18 De la Comisión de Asuntos Migratorios, con proyecto de decreto por el que se reforma el artículo 111 de la Ley
- `sen-63-3699421-3699441` 2018-04-17 Con proyecto de decreto que reforma la Ley de Migración y la Ley sobre Refugiados, Protección Complementaria y
- `sen-63-3651601-3652315` 2017-12-14 Con proyecto de decreto por el que el Honorable Congreso de la Unión declara la tercera semana de diciembre de
- `dip-63-311072` 2017-12-05 De la Comisión de Asuntos Migratorios, con proyecto de decreto por el que se reforman y adicionan diversas dis
- `sen-63-3633482-3635478` 2017-11-30 Con proyecto de decreto por el que el Congreso de la Unión declara el día 22 de marzo de cada año como el -Día
- `dip-63-311027` 2017-10-24 De la Comisión de Asuntos Migratorios, con proyecto de decreto por el que se reforman diversas disposiciones d
- `dip-63-311008` 2017-10-03 De la Comisión de Asuntos Migratorios, con proyecto de decreto por el que se reforman los artículos 109 y 140 
- `dip-63-311006` 2017-09-28 De la Comisión de Asuntos Migratorios, con proyecto de decreto por el que se adiciona un tercer párrafo a la f
- `sen-63-3575781-3577187` 2017-09-26 Con proyecto de decreto por el que se reforman los artículos 29 y 112 de la Ley de Migración.
- `dip-63-212130` 2017-04-28 De la Comisión de Puntos Constitucionales, con proyecto de decreto por el que se modifica el artículo 37 de la
- `dip-63-212103` 2017-04-27 De la Comisión de Asuntos Migratorios, con proyecto de decreto por el que se reforma el primer párrafo del art
- `dip-63-212091` 2017-04-27 De la Comisión de Asuntos Migratorios, con proyecto de decreto por el que se reforma el artículo 30 de la Ley 
- `sen-63-3527983-3529050` 2017-04-25 Con proyecto de decreto por el que se adiciona una fracción IV al artículo 159 y se reforma y adiciona el artí
- `sen-63-3518520-3519414` 2017-04-06 Con proyecto de decreto por el que se reforma la fracción III del artículo 52 de la Ley de Migración.
- `sen-63-3511847-3512708` 2017-03-30 Con proyecto de decreto por el que se reforman y adicionan diversos artículos de la Ley de Migración.
- `sen-63-3511842-3512697` 2017-03-30 Con proyecto de decreto por el que se reforman la Ley de Migración y la Ley de Nacionalidad.
- `sen-63-3511837-3512683` 2017-03-30 Con proyecto de decreto por el que se adiciona un segundo párrafo al artículo 19 de la Ley de Migración.
- `sen-63-3511832-3512674` 2017-03-30 Con proyecto de decreto por el que se reforma el artículo 93 de la Ley de Migración.
- `dip-63-211069` 2016-11-29 De la Comisión de Asuntos Migratorios, con proyecto de decreto por el que se reforman los artículos 29 y 112 d
- `sen-63-3426316-3426940` 2016-10-13 Con proyecto de decreto por el que se reforman el primer párrafo y las fracciones I, II y III del artículo 112
- `sen-63-3420506-3421137` 2016-10-06 Con proyecto de decreto que reforma el artículo 111 de la Ley de Migración.
- `dip-63-112086` 2016-04-28 De la Comisión de Puntos Constitucionales, con proyecto de decreto que reforma el párrafo segundo del artículo
- `sen-63-3368875-3368919` 2016-04-21 Que reforma el párrafo XX del artículo 11 de la Constitución Política de los Estados Unidos Mexicanos, en mate
- `sen-63-3355878-3355912` 2016-04-05 Con proyecto de decreto que adiciona un tercer párrafo al artículo 11 y se reforma el primer párrafo y la frac
- `sen-63-3348748-3349067` 2016-03-16 Con proyecto de decreto que reforma y adiciona los artículos 20, 25, 69 y 107 de la Ley de Migración.
- `sen-63-3348740-3349046` 2016-03-16 Con proyecto de decreto que reforma y adiciona los artículos 2 y 28 de la Ley de Migración.
- `sen-63-3348732-3349037` 2016-03-16 Con proyecto de decreto que adiciona una fracción VI al artículo 48 de la Ley de Migración.
- `dip-63-112018` 2016-03-01 De la Comisión de Asuntos Migratorios, con proyecto de decreto por el que se reforman y adicionan diversas dis
- `dip-63-112017` 2016-03-01 De la Comisión de Asuntos Migratorios, con proyecto de decreto por el que se reforma la fracción III del artíc
- `sen-63-3312040-3313009` 2015-12-08 Con proyecto de decreto por el que se reforma la fracción II del Apartado A) del artículo 30 de la Constitució
- `dip-62-312007` 2015-02-10 De la Comisión de Asuntos Migratorios, con proyecto de decreto que reforma el artículo 112 de la Ley de Migrac
- `dip-62-311041` 2014-10-22 De la Comisión de Asuntos Migratorios, con proyecto de decreto que reforma el artículo 160 y adiciona el 159 B
- `dip-62-311040` 2014-10-22 De la Comisión de Asuntos Migratorios, con proyecto de decreto que adiciona un segundo párrafo al artículo 8 d
- `dip-62-311015` 2014-09-25 De las Comisiones Unidas de Relaciones Exteriores, y de Asuntos Migratorios, con proyecto de decreto que refor
- `dip-62-212095` 2014-04-28 De la Comisión de Asuntos Migratorios, con proyecto de decreto que reforma y adiciona los artículos 2o. y 28 d
- `dip-62-212086` 2014-04-22 De la Comisión de Asuntos Migratorios, con proyecto de decreto que reforma los artículos 3 y 111 de la Ley de 
- `sen-62-3064322-3064719` 2014-02-06 Que aprueba el retiro de la reserva expresa al artículo 32 de la Convención sobre el Estatuto de los Refugiado
- `dip-62-211054` 2013-10-16 De la Comisión de Asuntos Migratorios, con proyecto de decreto que adiciona la fracción VI al artículo 48 de l
- `dip-62-211003` 2013-09-03 De la Comisión de Asuntos Migratorios, con proyecto de decreto por el que se reforman los artículos 109 y 110 
- `sen-62-2978898-2979675` 2013-04-29 Que reforma y adiciona diversas disposiciones, así como la denominación de la Ley sobre Refugiados y Protecció
- `dip-62-112139` 2013-04-29 De la Comisión de Población, con proyecto de decreto que reforma los artículos 3 y 25 de la Ley de Migración (
- `sen-62-2974284-2975213` 2013-04-24 Que reforma y adiciona el artículo 112 de la Ley de Migración.
- `dip-62-112099` 2013-04-16 De la Comisión de Asuntos Migratorios, con proyecto de decreto que reforma los artículos 20, 25, 69 y 107 de l
- `dip-62-112070` 2013-03-21 De la Comisión de Asuntos Migratorios, con proyecto de decreto que reforma y adiciona el artículo 112 de la Le
- `sen-61-2875647-2878280` 2012-04-25 Que reforma los artículos 3 y 25 de la Ley de Migración.
- `sen-61-2858901-2859560` 2012-03-08 Que adiciona un segundo párrafo al inciso a) de la fracción I del artículo 20 de la Ley de Nacionalidad.
- `sen-61-2858897-2859553` 2012-03-08 Que modifica la fracción V del artículo 3 de la Ley de Nacionalidad y la fracción IV del artículo 36 de la Ley
- `sen-61-2829308-2830623` 2011-12-08 Que reforma el artículo 112 de la Ley de Migración.
- `sen-61-2810897-2811764` 2011-10-25 Que reforma y adiciona diversas disposiciones de la Ley General de Salud, en materia de donación de órganos.
- `dip-61-311116` 2011-10-25 De la Comisión de Población, Fronteras y Asuntos Migratorios, con proyecto de decreto que adiciona un segundo 
- `dip-61-212106` 2011-04-28 De la Comisión de Salud, con proyecto de decreto que reforma y adiciona diversas disposiciones de la Ley Gener
- `sen-61-2721461-2722541` 2010-12-09 Que expide la Ley sobre Refugiados y Protección Complementaria y se reforman, adicionan y derogan diversas dis
- `dip-61-211045` 2010-10-26 De la Comisión de Población, Fronteras y Asuntos Migratorios, con proyecto de decreto que expide la Ley sobre 
- `dip-61-211044` 2010-10-26 De la Comisión de Población, Fronteras y Asuntos Migratorios, con proyecto de decreto que expide la Ley sobre 

## Bill directions on file (inputs to the drafts; they place nobody)

- `66/62` against: Código Penal Federal, the crime of abortion: reform and repeal (Morena, Benítez Tiburcio). Justice committee, extension granted. (draft)
- `66/226` against: 'Salud reproductiva y aborto seguro': Ley General de Salud and Código Penal Federal (Movimiento Ciudadano group). (draft)
- `66/1130` against: Interrupción legal del embarazo: Código Penal Federal articles 329, 332 and a new 331 Bis (PT, Lilia Aguilar Gil). (draft)
- `66/1244` against: Interrupción legal del embarazo: Código Penal Federal articles 329 and 330 (PT, Rojo Pimentel). (draft)
- `66/1956` against: Decriminalisation of abortion in the Código Penal Federal and the Ley General de Salud (Morena, Ealy Díaz). (draft)
- `66/1955` against: Constitutional 'right to decide' on reproduction, article 4 (Morena, Ealy Díaz); companion of 66/1956. (draft)
- `66/774` with: Conscientious objection for health professionals, Ley General de Salud (PAN, Ramírez Barba): the positive flank. (draft)
- `66/6709` against: Decriminalisation and regulation of euthanasia, Ley General de Salud and Código Penal Federal (Morena, García Hernández). (draft)
- `66/3543` against: 'Muerte asistida', Ley General de Salud and Código Penal Federal (Morena, Jiménez Vásquez). (draft)
- `66/7722` against: Maternidad subrogada: new article 67 Bis of the Ley General de Salud (PVEM, Carrillo Soberanis). (draft)
- `66/7629` with: Prohibition of gestación subrogada, framed through the trafficking law (PT, Merino Escamilla): the abolitionist side. (draft)
- `66/1952` with: Adds provisions to the General Tourism Law on human trafficking, strengthening anti-trafficking measures in the tourism sector. (confirmed)
- `66/1483` with: Lead initiative of the April 2026 reform of the Ley General de los Derechos de Niñas, Niños y Adolescentes (digital environments, cyberbullying, digital violence, personal data; 32 initiatives, dip-66 (draft)

