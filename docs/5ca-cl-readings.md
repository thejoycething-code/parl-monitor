# Chile 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for cl in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc cl --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc cl --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/cl_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 1 proposed, 2 procedural (evidence only), 23 need reading, 0 confirmed (0 automatically). 36 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Proposed readings

### [ ] `senado-16709-f5b00dd9443e` Proyecto de ley, iniciado en Moción de los Honorables Senadores señoras Núñez y Órdenes, y señores Castro González, Gahona y Macaya, en primer trámite constituc

- **When / result:** 2025-01-29; Senado; Afirmativo 17, En contra 0
- **On:** Modifica la ley N° 20.418, que fija normas sobre información, orientación y prestaciones en materia de regulación de la fertilidad, para promover la información y educación sobre la infertilidad
- **Lobbies:** Afirmativo: ? 6, U.D.I. 2, P.D.C. 2, Independiente 2, P.S. 1, R.N. 1, P.C 1, F.R.E.V.S. 1, Demócratas 1
- Meaning: **Afirmativo** = voted to pass at first stage the bill amending the fertility regulation law to promote information and education about infertility; **En contra** = voted against passing the bill to promote information and education about infertility. _(read by the free session judge)_
- **Proposed direction:** Afirmativo +2 (Voted Afirmativo on 16709-11 (Amends the fertility regulation law to promote information and education on infertility): for passing it, with CitizenGO's position.); En contra -2 (Voted En contra on 16709-11 (Amends the fertility regulation law to promote information and education on infertility): against passing it, against CitizenGO's position.)
- **Reasoning:** Area 6 (parental rights and education), 10 (surrogacy and embryology). Bill direction on file for 16709-11 (CONFIRMED): passing it is WITH us -- Amends the fertility regulation law to promote information and education on infertility; prevention supports families having children, but it could steer towards IVF promotion. This vote is a vote on the whole text or the motion itself, so Afirmativo is with us.
- **Auto-check:** left for a person: not placeable (unanimous (Afirmativo 17, En contra 0): it tells nobody apart)

## Procedural (evidence only once confirmed)

### [ ] `camara-89307` Boletín N° 16743-04 Indicación renovada, de la diputada Emilia Schneider, que agrega el siguiente número 4 nuevo al artículo primero del proyecto: “4. Incorpóra

- 2026-07-07; Not scored (amendment reading, 2026-10-12): Amendment requires birth-rate and migration to be considered in school demand estimates; no CitizenGO stake.
- Meaning: **Afirmativo** = to adopt a renewed amendment by Emilia Schneider adding a new article on how potential demand must be estimated, to the bill that makes it easier to create new schools; **En contra** = to reject that amendment, leaving the bill on creating new schools without the added article on demand estimates. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `camara-88946` Boletín N° 18216-05 Renovación de una indicación de la diputada Ana María Gazmuri para agregar un artículo nuevo permanente, de cuyo tenor dará lectura el señor

- 2026-05-20; Not scored (amendment reading, 2026-10-12): Amendment requires free reconnection of utilities in disaster zones; unrelated to CitizenGO areas.
- Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 18216-05 Renovación de una indicación de la diputada Ana…”) on the text “Para la reconstrucción nacional y el desarrollo económico y social”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `camara-91229` 2026-11-12 Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 10 - Prog 01 En la Partida 16, Capítulo 10 (Su [other]: The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 10 - Prog 01 En la Partida 16, Capítulo 10 (Subsecretarí'): read the question put, then write yea/nay.
- `camara-91203` 2026-11-12 Boletín N° 18702-05 del diputado Olivares Javier Part 16 - Cap 02 - Prog 01 “El Ministerio de Salud, por inter [other]: The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Olivares Javier Part 16 - Cap 02 - Prog 01 “El Ministerio de Salud, por intermedio del '): read the question put, then write yea/nay.
- `camara-91201` 2026-11-12 Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 02 - Prog 01 En la Partida 16, Capítulo 02, Pr [other]: The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 02 - Prog 01 En la Partida 16, Capítulo 02, Programa 01,'): read the question put, then write yea/nay.
- `camara-91191` 2026-11-12 Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 00 En la Partida 16, Ministerio de Salud, para [other]: The kind of vote could not be read from its wording ('Boletín N° 18702-05 del diputado Irarrázaval Juan Part 16 - Cap 00 En la Partida 16, Ministerio de Salud, para sustituir'): read the question put, then write yea/nay.
- `camara-91055` 2026-11-11 Boletín N° 18702-05 de la diputada Schneider Emilia Part 10 - Cap 06 - Prog 01 "Trimestralmente, dentro de los [other]: The kind of vote could not be read from its wording ('Boletín N° 18702-05 de la diputada Schneider Emilia Part 10 - Cap 06 - Prog 01 "Trimestralmente, dentro de los treinta d'): read the question put, then write yea/nay.
- `camara-90141` 2026-09-23 Boletín N° 18584-25 Indicación renovada de la diputada Schneider y los diputados Salinas, Pinilla y Araya, Jai [amendment]: An amendment, an article or one point ('Boletín N° 18584-25 Indicación renovada de la diputada Schneider y los diputados Salinas, Pinilla y Araya, Jaime, para a'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Question text is truncated; it adds an exemption to the transport-obstruction offence, but the full wording could not be found.
  - Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 18584-25 Indicación renovada de la diputada Schneider y…”) on the text “Modifica el Código Penal para ampliar el ámbito de aplicación del delito de interrupción…”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camara-86760` 2025-12-03 Proyecto de Resolución N° 1571 [other]: The kind of vote could not be read from its wording ('Proyecto de Resolución N° 1571'): read the question put, then write yea/nay.
  - Meaning: **Afirmativo** = to adopt the resolution or decision “Proyecto de Resolución N° 1571”; **En contra** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camara-86576` 2025-11-25 Boletín N° 17870-05 Modificación introducida por el Senado que rechaza la asignación 112 “Programa de Apoyo a  [other]: The kind of vote could not be read from its wording ('Boletín N° 17870-05 Modificación introducida por el Senado que rechaza la asignación 112 “Programa de Apoyo a la Identid'): read the question put, then write yea/nay.
- `camara-86440` 2025-11-18 Boletín N° 17870-05 del diputado Sauerbaum Frank Artículo NUEVO Para agregar un nuevo artículo del siguiente t [other]: The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Sauerbaum Frank Artículo NUEVO Para agregar un nuevo artículo del siguiente tenor: "Art'): read the question put, then write yea/nay.
- `camara-86384` 2025-11-18 Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - Item 03 Semestralmente,  [other]: The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - Item 03 Semestralmente, se deberá '): read the question put, then write yea/nay.
- `camara-86383` 2025-11-18 Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - Item 03 Trimestralmente, [other]: The kind of vote could not be read from its wording ('Boletín N° 17870-05 del diputado Romero Agustín Part 21 - Cap 10 - Prog 02 - Sub 24 - Item 03 Trimestralmente, se inform'): read the question put, then write yea/nay.
- `camara-52745` 2025-03-04 Proyecto de Resolución N° 1363 [other]: The kind of vote could not be read from its wording ('Proyecto de Resolución N° 1363'): read the question put, then write yea/nay.
  - Meaning: **Afirmativo** = to adopt the resolution or decision “Proyecto de Resolución N° 1363”; **En contra** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camara-42265` 2024-11-14 Boletín N° 17142-05 Indicaciones N° 6.1; 6.2 y 6.3 Part 16 Para incorporar la siguiente glosa asociada a la pa [amendment]: An amendment, an article or one point ('Boletín N° 17142-05 Indicaciones N° 6.1; 6.2 y 6.3 Part 16 Para incorporar la siguiente glosa asociada a la partida 16, '): which side is ours depends on its text, which the store 
  - Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 17142-05 Indicaciones N° 6.1; 6.2 y 6.3 Part 16 Para…”) on the text “Ley de Presupuestos para el Sector Público correspondiente al año 2025”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camara-41979` 2024-07-24 Proyecto de Resolución N° 1167 [other]: The kind of vote could not be read from its wording ('Proyecto de Resolución N° 1167'): read the question put, then write yea/nay.
  - Meaning: **Afirmativo** = to adopt the resolution or decision “Proyecto de Resolución N° 1167”; **En contra** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `camara-39648` 2018-01-23 Boletín N° 8924-07 Indicación renovada del diputado señor Jaime Bellolio para suprimir en el inciso primero de [amendment]: An amendment, an article or one point ('Boletín N° 8924-07 Indicación renovada del diputado señor Jaime Bellolio para suprimir en el inciso primero del artículo'): which side is ours depends on its text, which the store 
  - Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 8924-07 Indicación renovada del diputado señor Jaime…”) on the text “Reconoce y da protección al derecho a la identidad de género.”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camara-39647` 2018-01-23 Boletín N° 8924-07 Indicación renovada del diputado señor Jaime Bellolio para agregar en el inciso primero del [amendment]: An amendment, an article or one point ('Boletín N° 8924-07 Indicación renovada del diputado señor Jaime Bellolio para agregar en el inciso primero del artículo '): which side is ours depends on its text, which the store 
  - Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 8924-07 Indicación renovada del diputado señor Jaime…”) on the text “Reconoce y da protección al derecho a la identidad de género.”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camara-39640` 2018-01-23 Boletín N° 8924-07 Frase “Se entenderá por expresión de género la manifestación externa de los rasgos cultural [other]: The kind of vote could not be read from its wording ('Boletín N° 8924-07 Frase “Se entenderá por expresión de género la manifestación externa de los rasgos culturales que per'): read the question put, then write yea/nay.
- `camara-39638` 2018-01-23 Boletín N° 8924-07 Indicación renovada del diputado señor Jaime Bellolio para intercalar el siguiente artículo [amendment]: An amendment, an article or one point ('Boletín N° 8924-07 Indicación renovada del diputado señor Jaime Bellolio para intercalar el siguiente artículo 2°, pasan'): which side is ours depends on its text, which the store 
  - Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 8924-07 Indicación renovada del diputado señor Jaime…”) on the text “Reconoce y da protección al derecho a la identidad de género.”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camara-37124` 2016-03-17 Boletín N° 9895-11 indicación renovada del diputado señor Monckeberg, don Nicolás: para agregar al artículo 1° [amendment]: An amendment, an article or one point ('Boletín N° 9895-11 indicación renovada del diputado señor Monckeberg, don Nicolás: para agregar al artículo 1° el siguie'): which side is ours depends on its text, which the store 
  - Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 9895-11 indicación renovada del diputado señor Monckeberg…”) on the text “Regula la despenalización de la interrupción voluntaria del embarazo en tres causales.”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camara-37122` 2016-03-17 Boletín N° 9895-11 indicación renovada de la diputada señora Nogueira y de los diputados señores Coloma y Monc [amendment]: An amendment, an article or one point ('Boletín N° 9895-11 indicación renovada de la diputada señora Nogueira y de los diputados señores Coloma y Monckeberg, do'): which side is ours depends on its text, which the store 
  - Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 9895-11 indicación renovada de la diputada señora Nogueira…”) on the text “Regula la despenalización de la interrupción voluntaria del embarazo en tres causales.”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camara-10569` 2011-05-11 Boletín N° 7123-04 número 1 del artículo único, conjuntamente con la indicación de las diputadas María Antonie [amendment]: An amendment, an article or one point ('Boletín N° 7123-04 número 1 del artículo único, conjuntamente con la indicación de las diputadas María Antonieta Saa y C'): which side is ours depends on its text, which the store 
  - Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 7123-04 número 1 del artículo único, conjuntamente con la…”) on the text “Boletín N° 7123-04 número 1 del artículo único, conjuntamente con la indicación de las…”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camara-11655` 2011-04-06 Boletín N° 6190-19 artículo segundo transitorio –que ha pasado a ser tercero transitorio-, cuya votación separ [amendment]: An amendment, an article or one point ('Boletín N° 6190-19 artículo segundo transitorio –que ha pasado a ser tercero transitorio-, cuya votación separada se ha '): which side is ours depends on its text, which the store 
  - Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 6190-19 artículo segundo transitorio -que ha pasado a ser…”) on the text “Permite la introducción de la televisión digital terrestre.”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `camara-12769` 2010-09-29 Boletín N° 3536-18 Artículo 1°, número 1, con indicación de la Comisión de Constitución para sustituir el núme [amendment]: An amendment, an article or one point ('Boletín N° 3536-18 Artículo 1°, número 1, con indicación de la Comisión de Constitución para sustituir el número 1 por e'): which side is ours depends on its text, which the store 
  - Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“Boletín N° 3536-18 Artículo 1°, número 1, con indicación de la…”) on the text “Modifica la ley de matrimonio civil, estableciendo que será el ministro de la Iglesia…”; **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `senado-18532-37de15a63be5` 2026-11-11 En votación, en general y en particular, el proyecto de ley que rehabilita la nacionalidad chilena a Adolfo Jo
- `senado-18081-70b24cac5397` 2026-11-11 En votación, en general y en particular, el proyecto de ley que rehabilita la nacionalidad chilena a la señora
- `senado-17900-bf5335431760` 2026-11-11 En votación, en general y en particular, el proyecto de ley que rehabilita la nacionalidad chilena al señor Al
- `senado-17198-9aeb394b44f4` 2026-11-11 En votación, en general y en particular, el proyecto de ley que rehabilita la nacionalidad chilena al señor An
- `senado-17002-1ae3fcb6cb20` 2026-11-11 En votación, en general y en particular, el proyecto de ley que rehabilita la nacionalidad chilena a la señora
- `senado-13872-3dd2f242ce2e` 2026-11-11 En votación, en general y en particular, el proyecto de ley que rehabilita la nacionalidad chilena a doña Ana 
- `camara-91061` 2026-11-11 Boletín N° 18702-05 de la diputada Schneider Emilia Part 10 - Cap 06 - Prog 02 Trimestralmente, dentro de los 
- `camara-91058` 2026-11-11 Boletín N° 18702-05 del diputado Barraza Marcos Part 10 - Cap 06 - Prog 02 “Agréguese a la Partida 10, Capítul
- `camara-91056` 2026-11-11 Boletín N° 18702-05 del diputado Olivares Javier Part 10 - Cap 06 - Prog 01 - Sub 24 - Item 02 Indicación Para
- `camara-91054` 2026-11-11 Boletín N° 18702-05 de la diputada Schneider Emilia Part 10 - Cap 06 - Prog 01 Semestralmente, dentro de los t
- `camara-89383` 2026-07-13 Boletín N° 18399-06 Artículo único del proyecto, en los términos propuestos por la Comisión de Gobierno Interi
- `camara-86430` 2025-11-18 Boletín N° 17870-05 del diputado Sauerbaum Frank Artículo NUEVO Para agregar un nuevo artículo del siguiente t
- `camara-86417` 2025-11-18 Boletín N° 17870-05 del diputado Sauerbaum Frank Artículo NUEVO Para agregar un nuevo artículo del siguiente t
- `camara-86344` 2025-11-17 Boletín N° 17870-05 de la diputada Flores Camila Part 10 - Cap 03 - Prog 01 PARA AGREGAR UNA GLOSA NUEVA, DEL 
- `camara-86326` 2025-11-17 Boletín N° 17870-05 de la diputada Flores Camila Part 03 - Cap 01 - Prog 01 PARA AGREGAR UNA GLOSA NUEVA, DEL 
- `camara-84424` 2025-09-02 Boletín N° 13105-06 Admisibilidad de una indicación presentada en la Comisión de Gobierno Interior, Nacionalid
- `camara-84423` 2025-09-02 Boletín N° 13105-06 Admisibilidad de una indicación presentada en la Comisión de Gobierno Interior, Nacionalid
- `camara-84422` 2025-09-02 Boletín N° 13105-06 Admisibilidad de una indicación presentada en la Comisión de Gobierno Interior, Nacionalid
- `camara-84421` 2025-09-02 Boletín N° 13105-06 Inciso primero del artículo 139 bis introducido por el numeral 2) del artículo único del p
- `camara-84419` 2025-09-02 Boletín N° 13105-06 Numeral 1) del artículo único del proyecto, en los términos propuestos por la Comisión de 
- `camara-52887` 2025-03-18 Boletín N° 16132-06 Letra a) del numeral 1) del artículo 1 del proyecto, en los términos aprobados por la Comi
- `camara-42605` 2024-12-17 Proyecto de Resolución N° 1328
- `camara-42723` 2024-12-10 Boletín N° 16836-06 Votación general del nuevo inciso cuarto del artículo 134 de la ley N°21.325, de Migración
- `camara-42604` 2024-11-12 Boletín N° 17142-05 Indicación N° 71 del diputado Longton Andrés a la Part 05 - Cap 10 - Prog 01 Para incorpor
- `camara-42602` 2024-11-12 Boletín N° 17142-05 Indicación N° 63 del Ejecutivo Part 05 - Cap 10 - Prog 01 - Sub 24 - Item 01 En uso de mis
- `camara-41413` 2024-11-12 Boletín N° 17142-05 Votación Separada de la Partida 05 MINISTERIO DEL INTERIOR Y SEGURIDAD PÚBLICA Capítulo 35
- `camara-33585` 2024-03-20 Boletín N° 13991-07 Artículo 17 del proyecto con indicación renovada de la diputada Flores, del siguiente teno
- `camara-27242` 2024-03-12 Boletín N° 15661-07 El numeral 5) del artículo segundo del proyecto, en los términos propuestos por la Comisió
- `camara-24921` 2024-01-17 Boletín N° 16034-06 Proposición de la Comisión Mixta recaída en el proyecto de ley, originado en mensaje, que 
- `camara-40701` 2023-12-13 Boletín N° 16034-06 Indicación renovada de los diputados Becker, Berger y Longton, para agregar un nuevo numer
- `camara-38061` 2023-12-13 Boletín N° 16034-06 Indicación renovada de los diputados Becker, Berger y Longton, para incorporar el siguient
- `camara-35446` 2023-11-14 Boletín N° 16330-05 Indicación N° 76 de la Partida 05 del diputado Longton Andrés y otros Part 05 - Cap 35 - P
- `camara-35443` 2023-11-14 Boletín N° 16330-05 Indicación N° 68 de la Partida 05 de la diputada Naveillan Gloria - Votación Separada Part
- `camara-24265` 2023-10-02 Boletín N° 15643-06 1.- En votación particular el texto sugerido por la Comisión de Gobierno Interior, Naciona
- `camara-31397` 2023-07-11 Boletín N° 15409-06 Proposición de la Comisión Mixta recaída en el proyecto de ley, originado en mensaje, que 
- `camara-24726` 2023-04-18 Boletín N° 15270-06 Las enmiendas del Senado al proyecto de ley, originado en moción, que “Modifica la ley N°2

## Bill directions on file (inputs to the drafts; they place nobody)

- `7736-11` against: Euthanasia, the matrix bill: 'asistencia médica con el objeto de acelerar la muerte' (draft)
- `9644-11` against: Euthanasia, merged into 7736-11 (draft)
- `11745-11` against: Euthanasia, merged into 7736-11 (draft)
- `11577-11` against: Euthanasia, merged into 7736-11; its title is a patients' rights amendment (draft)
- `17571-18` with: Protects minors from irreversible medical or legal interventions (gender transition) (draft)
- `17586-18` with: Protects minors from irreversible medical or legal interventions (gender transition) (draft)
- `17636-18` with: Bans practices, treatments or surgery against children's healthy development (gender transition) (draft)
- `17798-11` with: Bans surgical or hormonal sex-change interventions under 18 (draft)
- `17564-11` against: Interrupción voluntaria del embarazo: elective abortion within a time limit (draft)
- `17494-07` with: Constitutional protection of the life of the human being in gestation (draft)
- `17728-11` with: Removes the rape ground of the three-grounds law (Ley 21.030) (draft)
- `17930-04` with: Regulates the parents' preferential right and duty to educate their children (draft)
- `17967-07` with: Creates a constitutional action protecting freedom of conscience, religion and worship (draft)
- `16709-11` with: Amends the fertility regulation law to promote information and education on infertility; prevention supports families having children, but it could steer towards IVF promotion. (confirmed)

