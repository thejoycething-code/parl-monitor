# Dominican Republic 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for do in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc do --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc do --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/do_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 64 procedural (evidence only), 91 need reading, 8 confirmed (6 automatically). 27 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Procedural (evidence only once confirmed)

### [ ] `cd/22546` Sometida a votación la propuesta de modificación presentada por el diputado Nolberto Ortiz de la Cruz, al artículo 146, leída por el diputado presidente.

- 2026-07-20; Not scored (amendment reading, 2026-10-12): Amendment to article 146 on sexual harassment in public spaces; general criminal law, no clear CitizenGO stake and text not stated.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22545` Sometida a votación la propuesta de modificación presentada por el diputado Nolberto Ortiz de la Cruz, al artículo 145, leída por el diputado presidente.

- 2026-07-20; Not scored (amendment reading, 2026-10-12): Amendment to article 145 on sexual harassment; general criminal law, no clear CitizenGO stake and text not stated.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22544` Sometida a votación la propuesta de modificación presentada por el diputado Julio Emil Durán Rodríguez, que dice: “Aplicar en las vistas las correcciones de dat

- 2026-07-20; Not scored (amendment reading, 2026-10-12): Technical correction of data in the hearings per the Gaceta Oficial; drafting only.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22541` Sometida a votación, por segunda vez, la propuesta de modificación presentada por el diputado Abelardo Antonio Rutinel Arzeno, al artículo 198, leída por el dip

- 2026-07-20; Not scored (amendment reading, 2026-10-12): Second vote on the article 198 personal-data amendment; no CitizenGO stake.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación, por segunda vez, la propuesta de modificación…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22540` Sometida a votación la propuesta de modificación presentada por el diputado Abelardo Antonio Rutinel Arzeno, al artículo 198, leída por el diputado presidente.

- 2026-07-20; Not scored (amendment reading, 2026-10-12): Amendment to article 198 on unauthorised collection and use of personal data; data-protection criminal law with no CitizenGO stake.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22539` Sometida a votación la propuesta de modificación presentada por la diputada Tayluma Monserrat Calderón Fortuna, al artículo 354, leída por el diputado president

- 2026-07-20; Not scored (amendment reading, 2026-10-12): Amendment to article 354 area on false documents and certificates (falsedad); unrelated to CitizenGO areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por la…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22538` Sometida a votación, por segunda vez, la propuesta de modificación presentada por la diputada Estamy Rafaela Colón Tatis, al artículo 219, leída por el diputado

- 2026-07-20; Not scored (amendment reading, 2026-10-12): Second vote on the article 219 amendment on committing offences with a minor; general criminal law with no clear CitizenGO stake.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación, por segunda vez, la propuesta de modificación…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22537` Sometida a votación la propuesta de modificación presentada por la diputada Estamy Rafaela Colón Tatis, al artículo 219, leída por el diputado presidente.

- 2026-07-20; Not scored (amendment reading, 2026-10-12): Amendment to article 219 on committing an offence accompanied by a minor; general criminal law with no clear CitizenGO stake.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por la…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22535` Sometida a votación la propuesta de modificación presentada por el diputado Wandy Modesto Batista Gómez y Eugenio Cedeño Areche, que dice: “Modificar el artícul

- 2026-07-20; Not scored (amendment reading, 2026-10-12): Extends the 30-year limitation rule for sexual offences under article 141 to people in situations of vulnerability; victim-protection drafting extension with no clear CitizenGO stake.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22529` El diputado presidente propuso y sometió a votación que los proyectos de ley fuesen liberados de los trámites correspondientes.

- 2026-07-20; Procedural (El diputado presidente propuso y sometió a votación que los proyectos de ley fuesen liberados de los trámites correspond): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to agree the procedural motion (“El diputado presidente propuso y sometió a votación que los…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26): the handling, not the substance; **No** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22518` Sometida a votación la modificación propuesta por el diputado Eugenio Cedeño Areche, que dice: “Mantener los artículos 143 y 144 según el orden establecido en l

- 2026-07-18; Not scored (amendment reading, 2026-10-12): Keeps articles 143 and 144 (stalking) in their existing order in the Penal Code; a structural drafting point only.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por el diputado Eugenio…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22515` Sometida a votación, la modificación propuesta por el diputado Eugenio Cedeño Areche, que dice: “Mover los artículos 143 y 144 de la Ley Orgánica que instituye 

- 2026-07-18; Not scored (amendment reading, 2026-10-12): Moves articles 143 and 144 (stalking) within the Penal Code; a structural drafting change only.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación, la modificación propuesta por el diputado…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22514` Sometida a votación, la modificación propuesta por el diputado Eugenio Cedeño Areche, que dice: “Modificar el numeral 1) del párrafo IV del artículo 8 propuesto

- 2026-07-18; Not scored (amendment reading, 2026-10-12): Edits item 1 of paragraph IV of article 8 on criminal liability of legal persons; no CitizenGO stake.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación, la modificación propuesta por el diputado…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22512` Sometida a votación la modificación propuesta por la diputada Carolin Mercedes de la Cruz, que dice: “Modificar el artículo 144 propuesto en el informe, para qu

- 2026-07-18; Not scored (amendment reading, 2026-10-12): Rewrites article 144 on aggravated stalking (acoso agravado); general criminal-law harassment with no clear CitizenGO stake.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por la diputada Carolin…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22511` Sometida a votación la modificación propuesta por los diputados Carolin Mercedes de la Cruz y otros diputados, que dice: "Eliminar el párrafo del artículo 269 p

- 2026-07-18; Not scored (amendment reading, 2026-10-12): Repeat vote to delete the paragraph of article 269 on trespass to property; unrelated to CitizenGO areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por los diputados…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22510` Sometida a votación la modificación propuesta por los diputados Carolin Mercedes de la Cruz y otros diputados, que dice: ‘Eliminar el párrafo del artículo 269 p

- 2026-07-18; Not scored (amendment reading, 2026-10-12): Deletes the paragraph of article 269 on trespass to property; unrelated to CitizenGO areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por los diputados…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22509` Sometida a votación la modificación propuesta por los diputados Carolin Mercedes de la Cruz y otros diputados, que dice: “Modificar el párrafo I del artículo 8 

- 2026-07-18; Not scored (amendment reading, 2026-10-12): Edits paragraph I of article 8 on criminal liability of legal persons; corporate criminal law with no CitizenGO stake.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por los diputados…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22508` Sometida a votación, por segunda vez, la modificación propuesta por los diputados Indhira Shary de Jesús Morla y otros diputados, leída por el presidente Alfred

- 2026-07-18; Not scored (amendment reading, 2026-10-12): Second vote on the same article 238 fraud amendment (fraudulent sale of another's property); no CitizenGO stake.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación, por segunda vez, la modificación propuesta por…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22507` Sometida a votación la modificación propuesta por los diputados Indhira Shary de Jesús Morla y otros diputados, leída por el presidente Alfredo Pacheco Osoria, 

- 2026-07-18; Not scored (amendment reading, 2026-10-12): Adds fraudulent sale of another person's property as an aggravated fraud circumstance in article 238; no CitizenGO stake.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por los diputados…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22506` Sometida a votación la modificación propuesta por los diputados Braulio Espinal y otros diputados, que dice: “Modificar el numeral 4 del párrafo VI del artículo

- 2026-07-18; Not scored (amendment reading, 2026-10-12): Edits item 4 of a corporate compliance-programme paragraph in article 8 on criminal liability of legal persons; no CitizenGO stake.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por los diputados…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22504` Sometida a votación la modificación propuesta por el diputado Charles Noel Mariotti Tapia, que dice: “Art. 393 Entrada en vigencia. La presente ley entrará en v

- 2026-07-18; Not scored (amendment reading, 2026-10-12): Would delay entry into force of the amended Penal Code to 18 months; a timing point only, as abortion is already criminalised in both old and new codes.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por el diputado Charles…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22502` El diputado presidente propuso y sometió a votación que los proyectos de ley correspondientes a los puntos del 12.2 al 12.10 fuesen liberados del trámite de lec

- 2026-07-18; Procedural (El diputado presidente propuso y sometió a votación que los proyectos de ley correspondientes a los puntos del 12.2 al 1): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to agree the procedural motion (“El diputado presidente propuso y sometió a votación que los…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26): the handling, not the substance; **No** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22477` Sometido a votación que el proyecto de ley fuese remitido a la Comisión Bicameral designada para el estudio de las iniciativas 06015-2024-2028-CD y 06026-2024-2

- 2026-07-08; Procedural (Sometido a votación que el proyecto de ley fuese remitido a la Comisión Bicameral designada para el estudio de las inici): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to send 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26) back to committee; **No** = against sending it back. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/22473` El diputado presidente propuso y sometió a votación una modificación al orden del día, para que fuesen incluidas las iniciativas números: 06015-2024-2028-CD, 06

- 2026-07-08; Procedural (El diputado presidente propuso y sometió a votación una modificación al orden del día, para que fuesen incluidas las ini): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to change the order of business to take 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against that change to the order of business. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21566` Sometida a votación la propuesta de modificación, leída por Secretaría, presentada por el diputado Adelso de Jesús Ruben Contreras, que dice: “Artículo Número 2

- 2025-07-31; Not scored (amendment reading, 2026-10-12): Proposal on an article headed illegitimate vehicle searches and procedural guarantees; unrelated to CitizenGO areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación, leída por…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21565` Sometida a votación la propuesta de modificación presentada por el diputado Brailyn Miguel Vargas Núñez, que dice: “1. Artículo 250, modificar donde dice ‘a que

- 2025-07-31; Not scored (amendment reading, 2026-10-12): Rewords the wording of the extortion-type offence in article 250 on corporate liability for fraud; a criminal-law drafting point with no CitizenGO stake.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21564` Sometida a votación la modificación propuesta por el diputado Jorge Leonardo Tavárez Valdez, que dice: “Propuesta de Modificación al Artículo 78 del Proyecto de

- 2025-07-31; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por el diputado Jorge…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21563` Sometida a votación la propuesta de modificación presentada por la diputada Gabriela María Abreu Santos, que dice: ‘Eliminar el inciso 3 del artículo 124 por re

- 2025-07-31; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por la…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21561` Sometida a votación la propuesta de modificación presentada por la diputada Dorina Yajaira Rodríguez Salazar y otros diputados, que dice: ‘Párrafo III. Artículo

- 2025-07-31; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por la…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21560` Sometida a votación la propuesta de modificación presentada por el diputado Wandy Modesto Batista Gómez, que dice: ‘1. Propuesta de modificación del artículo 13

- 2025-07-31; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21557` Sometida a votación la modificación presentada por el diputado Mélido Mercedes Castillo, que dice: “Modificar el numeral 6) del artículo 2 del informe, para que

- 2025-07-31; Not scored (amendment reading, 2026-10-12): Redrafts the presumption-of-innocence principle in article 2; no CitizenGO stake.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación presentada por el diputado Mélido…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21555` Sometida a votación la propuesta de modificación presentada por el diputado Wandy Modesto Batista Gómez, que dice: ‘Modificar el artículo 296 para que diga: ‘Ar

- 2025-07-31; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21554` Sometida a votación que la propuesta de modificación presentada por la diputada Mirna Josefina López Francisco de Matos fuese dejada sobre la mesa.

- 2025-07-31; Not scored (amendment reading, 2026-10-12): Procedural motion to leave a deputy's proposal on the table, not a substantive amendment.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación que la propuesta de modificación presentada por…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21513` Sometida a votación la modificación presentada por los diputados Eugenio Cedeño Areche, Daritza Felicidad Zapata Díaz y Robinson de Jesús Díaz Mejía, que dice: 

- 2025-07-31; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación presentada por los diputados…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21511` Sometida a votación la modificación propuesta por el diputado Braulio de Jesús Espinal Tavárez, que dice: “Modificar el artículo 297 propuesto en el informe eli

- 2025-07-31; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por el diputado Braulio…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21508` Sometida a votación la modificación propuesta por los diputados Eugenio Cedeño Areche y Carlos de Pérez Juan, que dice: “Modificar en el informe el art. 141 pár

- 2025-07-31; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por los diputados…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21507` Sometida a votación la modificación propuesta por el diputado Wandy Modesto Batista Gómez, que dice: “1. Modificar el mandato 58 del informe para que diga: ‘58.

- 2025-07-31; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por el diputado Wandy…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21506` Sometida a votación la modificación propuesta por la diputada Indhira Shary de Jesús de Morla, que dice: “La persona que se introduzca sin autorización en una p

- 2025-07-31; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por la diputada Indhira…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21553` Sometida a votación la propuesta de modificación presentada por los diputados Ydenia Doñé Tiburcio y Elías Wessin Chávez, que dice: ‘Agregar un párrafo al Artíc

- 2025-07-30; Not scored (amendment reading, 2026-10-12): Adds a paragraph to the genocide article about displacement; unrelated to CitizenGO areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por los…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21551` Sometida a votación la propuesta de modificación presentada por el diputado Mélido Mercedes Castillo, que dice: ‘Eliminar el artículo 300, Contrato sin cumplimi

- 2025-07-30; Not scored (amendment reading, 2026-10-12): Deletes article 300 on contracts lacking legal requirements; no CitizenGO stake.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21548` Sometida a votación la propuesta de modificación presentada por el diputado Heriberto Aracena Montilla, que dice: Modificar el numeral 1) del artículo 236 para 

- 2025-07-30; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21547` Sometida a votación la propuesta de modificación presentada por la diputada Ycelmary Brito O´Neal, que dice: 'Modificar el artículo 200 del proyecto, para que d

- 2025-07-30; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por la…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21546` Sometida a votación la propuesta de modificación presentada por los diputados Charles Noel Mariotti Paz y Fanny Selinés Méndez Simonó, que dice: ‘Modificar el s

- 2025-07-30; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por los…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21545` Sometida a votación la propuesta de modificación presentada por la diputada Llaniris del Carmen Espinal Cabrera, que dice: Agregar al numeral 4) del artículo 27

- 2025-07-30; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por la…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21542` Sometida a votación la propuesta de modificación al proyecto, presentada por el diputado Wandy Modesto Batista Gómez, que dice: ‘Agregar un artículo que regule 

- 2025-07-30; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación al proyecto…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21538` Sometida a votación la propuesta de modificación presentada por el diputado Wandy Modesto Batista Gómez del proyecto, que dice: “Propuesta de modificar el artíc

- 2025-07-30; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21537` Sometida a votación la propuesta de modificación presentada por el diputado Carlos de Pérez Juan, que dice: ‘Artículo 240.- Excepciones de persecución penal por

- 2025-07-30; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21535` Sometida a votación la propuesta de modificación al proyecto presentada por el diputado Edward Enrique Cruz Asunción: “Artículo 251. Entre los casos que tipific

- 2025-07-30; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación al proyecto…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21534` Sometida a votación la propuesta de modificación, presentada por los diputados Wandy Modesto Batista Gómez y Alfredo Pacheco Osoria, que dice: ‘1. Eliminar el p

- 2025-07-30; Not scored (amendment reading, 2026-10-12): Dominican penal code amendment on a technical, criminal-procedure or non-CitizenGO matter (property, fraud, sexual-offence penalties, drafting); no stake in our areas.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación, presentada por los…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21529` El diputado presidente propuso y sometió a votación que fuesen dejados sobre la mesa todos los puntos de la estructura 11, excepto el punto 11.6, para pasar a c

- 2025-07-30; Not scored (amendment reading, 2026-10-12): Procedural motion to leave items of structure 11 on the table, not an amendment on substance.
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“El diputado presidente propuso y sometió a votación que fuesen…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21528` El diputado presidente propuso y sometió a votación que en virtud de lo que establece el párrafo 1) del artículo 114 del Reglamento, el informe fuese liberado d

- 2025-07-30; Procedural (El diputado presidente propuso y sometió a votación que en virtud de lo que establece el párrafo 1) del artículo 114 del): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to agree the procedural motion (“El diputado presidente propuso y sometió a votación que en…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight): the handling, not the substance; **No** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21498` El diputado presidente propuso y sometió a votación que el proyecto de ley fuese remitido, de nuevo, a estudio de una Comisión Especial, a plazo fijo de dos (02

- 2025-07-29; Procedural (El diputado presidente propuso y sometió a votación que el proyecto de ley fuese remitido, de nuevo, a estudio de una Co): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to send 04557-2024-2028-CD (the vehicle of the long three causales fight) back to committee; **No** = against sending it back. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21480` El diputado presidente propuso y sometió a votación que el proyecto de ley fuese dejado sobre la mesa.

- 2025-07-25; Procedural (El diputado presidente propuso y sometió a votación que el proyecto de ley fuese dejado sobre la mesa.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to agree the procedural motion (“El diputado presidente propuso y sometió a votación que el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight): the handling, not the substance; **No** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21455` El diputado presidente propuso y sometió a votación que el conocimiento del proyecto de ley fuese declarado de urgencia.

- 2025-07-23; Procedural (El diputado presidente propuso y sometió a votación que el conocimiento del proyecto de ley fuese declarado de urgencia.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to speed up the handling of 04557-2024-2028-CD (the vehicle of the long three causales fight) (urgency or a shorter deadline); **No** = against speeding it up. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21454` El diputado presidente propuso y sometió a votación que el proyecto de ley fuese liberado de los trámites correspondientes.

- 2025-07-23; Procedural (El diputado presidente propuso y sometió a votación que el proyecto de ley fuese liberado de los trámites correspondient): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to agree the procedural motion (“El diputado presidente propuso y sometió a votación que el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight): the handling, not the substance; **No** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21453` El diputado presidente propuso y sometió a votación que el proyecto de ley y el informe fuesen liberados del trámite de la disponibilidad previa de la documenta

- 2025-07-23; Procedural (El diputado presidente propuso y sometió a votación que el proyecto de ley y el informe fuesen liberados del trámite de ): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to agree the procedural motion (“El diputado presidente propuso y sometió a votación que el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight): the handling, not the substance; **No** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21451` El diputado presidente propuso y sometió una modificación al orden del día para que fuesen incorporadas las iniciativas números: 04557-2024-2028-CD y 03746-2024

- 2025-07-23; Procedural (El diputado presidente propuso y sometió una modificación al orden del día para que fuesen incorporadas las iniciativas ): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to change the order of business to take 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against that change to the order of business. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/21448` (Se continúa la numeración del archivo de votación iniciado en la sesión ordinaria No.54 de este día.) El diputado presidente propuso y sometió a votación que e

- 2025-07-23; Procedural ((Se continúa la numeración del archivo de votación iniciado en la sesión ordinaria No.54 de este día.) El diputado presi): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to agree the procedural motion (“(Se continúa la numeración del archivo de votación iniciado…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight): the handling, not the substance; **No** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `sen/2025-05-13/46/004` Sometida a votación la propuesta del senador Franklin Martín Romero Morillo, para incluir en el Orden del Día la Iniciativa núm. 00651-2025, Proyecto de ley que

- 2025-05-13; Procedural (Sometida a votación la propuesta del senador Franklin Martín Romero Morillo, para incluir en el Orden del Día la Iniciat): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to change the order of business to take the text “Senado, acta 0046 del 2025-05-13, votación 004”; **No** = against that change to the order of business. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `sen/2025-05-02/44/001` Sometida a votación la propuesta del senador Franklin Martín Romero Morillo, para incluir en el Orden del Día la Iniciativa núm. 00651-2025, Proyecto de ley que

- 2025-05-02; Procedural (Sometida a votación la propuesta del senador Franklin Martín Romero Morillo, para incluir en el Orden del Día la Iniciat): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to change the order of business to take the text “Senado, acta 0044 del 2025-05-02, votación 001”; **No** = against that change to the order of business. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `sen/2024-10-22/14/002` Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, para incluir en el Orden del Día y declarar de urgencia la Iniciativa núm. 00216-202

- 2024-10-22; Procedural (Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, para incluir en el Orden del Día y declarar ): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to speed up the handling of the text “Senado, acta 0014 del 2024-10-22, votación 002” (urgency or a shorter deadline); **No** = against speeding it up. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `sen/14/002` Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, para incluir en el Orden del Día y declarar de urgencia la Iniciativa núm. 00216-202

- 2024-10-22; Procedural (Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, para incluir en el Orden del Día y declarar ): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to speed up the handling of the text “Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, para incluir…” (urgency or a shorter deadline); **No** = against speeding it up. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/19944` El diputado presidente propuso y sometió a votación que el proyecto de ley fuese dejado sobre la mesa hasta mañana, conjuntamente con las iniciativas números: 1

- 2024-07-17; Procedural (El diputado presidente propuso y sometió a votación que el proyecto de ley fuese dejado sobre la mesa hasta mañana, conj): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to agree the procedural motion (“El diputado presidente propuso y sometió a votación que el…”) on 11466-2020-2024-CD (The 2020-2024 Penal Code bill, left on the table at second reading when that period ended; the causales votes…): the…; **No** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `cd/19857` El diputado presidente propuso y sometió a votación que el proyecto de ley fuese liberado de los trámites de lectura y de estudio en comisión.

- 2024-07-09; Procedural (El diputado presidente propuso y sometió a votación que el proyecto de ley fuese liberado de los trámites de lectura y d): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Sí** = to agree the procedural motion (“El diputado presidente propuso y sometió a votación que el…”) on 11466-2020-2024-CD (The 2020-2024 Penal Code bill, left on the table at second reading when that period ended; the causales votes…): the…; **No** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `cd/22543` 2026-07-20 Sometida a votación la propuesta de modificación presentada por el diputado Nolberto Ortiz de la Cruz, al artí [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado Nolberto Ortiz de la Cruz, al artículo 121, '): which side is ours depends on its text, which the store 
  - **Read, side unclear:** text not found
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/22542` 2026-07-20 Sometida a votación la propuesta de modificación presentada por el diputado Wandy Modesto Batista Gómez y Euge [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado Wandy Modesto Batista Gómez y Eugenio Cedeño'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** text not found
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/22536` 2026-07-20 Sometida a votación la propuesta de modificación presentada por la diputada Tayluma Monserrat Calderón Fortuna [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por la diputada Tayluma Monserrat Calderón Fortuna, que dice'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** text not found
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por la…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/22534` 2026-07-20 Sometida a votación la propuesta de modificación presentada por el diputado Wandy Modesto Batista Gómez y Euge [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado Wandy Modesto Batista Gómez y Eugenio Cedeño'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** text not found
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/22533` 2026-07-20 Sometida a votación la propuesta de modificación presentada por los diputados Wandy Modesto Batista Gómez y Eu [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por los diputados Wandy Modesto Batista Gómez y Eugenio Cede'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** text not found
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por los…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/22532` 2026-07-20 Sometida a votación la propuesta de modificación presentada por la diputada Elida Yalis Soto Mordán, al artícu [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por la diputada Elida Yalis Soto Mordán, al artículo 123, le'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** text not found
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por la…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/22530` 2026-07-20 Sometida a votación la propuesta de modificación presentada por los diputados Indhira Shary de Jesús de Morla  [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por los diputados Indhira Shary de Jesús de Morla y Edward E'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** text not found
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por los…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/22519` 2026-07-18 Sometido a votación el informe presentado por la Comisión Bicameral que fusiona esta iniciativa con las inicia [other]: The kind of vote could not be read from its wording ('Sometido a votación el informe presentado por la Comisión Bicameral que fusiona esta iniciativa con las iniciativas núme'): read the question put, then write yea/nay.
- `cd/22517` 2026-07-18 Sometidas a votación las modificaciones propuestas por el Bloque de diputados de la Fuerza del Pueblo, leídas  [amendment]: The kind of vote could not be read from its wording ('Sometidas a votación las modificaciones propuestas por el Bloque de diputados de la Fuerza del Pueblo, leídas por Secret'): read the question put, then write yea/nay.
  - **Read, side unclear:** bundle; text not found
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometidas a votación las modificaciones propuestas por el Bloque de…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/22516` 2026-07-18 Sometida a votación, la modificación propuesta por el diputado Pedro Antonio Martínez Moronta, que dice: “1. M [amendment]: An amendment, an article or one point ('Sometida a votación, la modificación propuesta por el diputado Pedro Antonio Martínez Moronta, que dice: “1. Modificar e'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** abortion-related; text not found
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación, la modificación propuesta por el diputado Pedro…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/22513` 2026-07-18 Sometida a votación la modificación propuesta por el diputado Eugenio Cedeño Areche, que dice: “Modificar el a [amendment]: An amendment, an article or one point ('Sometida a votación la modificación propuesta por el diputado Eugenio Cedeño Areche, que dice: “Modificar el artículo 12'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** free-speech link; text not found
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por el diputado Eugenio…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/22505` 2026-07-18 Sometida a votación la modificación propuesta por los diputados Amado Antonio Díaz Jiménez, Carolin Mercedes d [amendment]: An amendment, an article or one point ('Sometida a votación la modificación propuesta por los diputados Amado Antonio Díaz Jiménez, Carolin Mercedes de la Cruz '): which side is ours depends on its text, which the store 
  - **Read, side unclear:** free-speech link; text not found
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por los diputados Amado…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/22503` 2026-07-18 Sometida a votación la modificación propuesta por el diputado presidente Alfredo Pacheco Osoria, que dice: “Ag [amendment]: An amendment, an article or one point ('Sometida a votación la modificación propuesta por el diputado presidente Alfredo Pacheco Osoria, que dice: “Agregar un n'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** check recital text in Diputados record
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por el diputado…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-10-07/80/005` 2025-10-07 Sometida a votación la propuesta de modificación del senador Rafael Barón Duluc Rijo, correspondiente a la Ini [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación del senador Rafael Barón Duluc Rijo, correspondiente a la Iniciativa nú'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación del senador Rafael…”) on the text “Senado, acta 0080 del 2025-10-07, votación 005”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/21562` 2025-07-31 Sometida a votación la propuesta de modificación presentada por el diputado Pedro Antonio Martínez Moronta, qu [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado Pedro Antonio Martínez Moronta, que dice: ‘M'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Redrafts article 111 exemptions for interruption of pregnancy; full text truncated, so unclear whether it widens or narrows the abortion exception.
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/21559` 2025-07-31 Sometida a votación la propuesta de modificación presentada por el diputado Willy Enrique Sánchez González, qu [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado Willy Enrique Sánchez González, que dice: ‘E'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or religion cannot be judged.
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/21558` 2025-07-31 Sometida a votación la propuesta de modificación presentada por los diputados Ydenia Doñé Tiburcio, Rafael Aug [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por los diputados Ydenia Doñé Tiburcio, Rafael Augusto Casti'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or religion cannot be judged.
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por los…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/21514` 2025-07-31 Sometido a votación el informe presentado por la Comisión Especial, con sus modificaciones. [other]: The kind of vote could not be read from its wording ('Sometido a votación el informe presentado por la Comisión Especial, con sus modificaciones.'): read the question put, then write yea/nay.
- `cd/21512` 2025-07-31 Sometida a votación la modificación propuesta por el diputado José Manuel Caraballo Gómez, que dice: “Que en e [amendment]: An amendment, an article or one point ('Sometida a votación la modificación propuesta por el diputado José Manuel Caraballo Gómez, que dice: “Que en el artículo'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or religion cannot be judged.
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por el diputado José…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/21552` 2025-07-30 Sometida a votación la propuesta de modificación, leída por el diputado presidente, presentada por los diputad [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación, leída por el diputado presidente, presentada por los diputados Ydenia '): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or religion cannot be judged.
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación, leída por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/21550` 2025-07-30 Sometida a votación la propuesta de modificación presentada por el diputado Elías Wessin Chávez, que dice: “Ag [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado Elías Wessin Chávez, que dice: “Agregar una '): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or religion cannot be judged.
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/21549` 2025-07-30 Sometida a votación la propuesta de modificación presentada por la diputada Ycelmary Brito O´Neal, que dice: 1 [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por la diputada Ycelmary Brito O´Neal, que dice: 1. Modifica'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or religion cannot be judged.
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por la…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/21544` 2025-07-30 Sometida a votación la propuesta de modificación presentada por la diputada Rafaela González González, que dic [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por la diputada Rafaela González González, que dice: ‘Propue'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Article 111 exception to sanction for termination of pregnancy to save the mother; full text truncated and scope (life only or wider causales) unknown.
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por la…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/21543` 2025-07-30 Sometida a votación la propuesta de modificación, leída por el diputado presidente, presentada por la diputada [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación, leída por el diputado presidente, presentada por la diputada Kinsberly'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or religion cannot be judged.
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación, leída por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/21541` 2025-07-30 Sometida a votación la propuesta de modificación, leída por el diputado presidente, presentada por el diputado [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación, leída por el diputado presidente, presentada por el diputado Wandy Mod'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or religion cannot be judged.
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación, leída por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/21540` 2025-07-30 Sometida a votación la propuesta de modificación presentada por el diputado José David Báez Reinoso, que dice: [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado José David Báez Reinoso, que dice: “Modifica'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or religion cannot be judged.
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/21539` 2025-07-30 Sometida a votación la propuesta de modificación presentada por el diputado Ramón Antonio Raposo Rodríguez, qu [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado Ramón Antonio Raposo Rodríguez, que dice: ‘E'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or religion cannot be judged.
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/21536` 2025-07-30 Sometida a votación la propuesta de modificación, presentada por el diputado Sadoky Duarte Suárez, leída por e [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación, presentada por el diputado Sadoky Duarte Suárez, leída por el diputado'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or religion cannot be judged.
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación, presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/21533` 2025-07-30 Sometida a votación la propuesta de modificación presentada por el diputado presidente Alfredo Pacheco Osoria, [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado presidente Alfredo Pacheco Osoria, que dice:'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Full amendment text could not be retrieved (vote question truncated, SIL portal not machine-readable), so the effect on abortion, speech or religion cannot be judged.
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-22/64/008` 2025-07-22 Sometida a votación la propuesta de modificación del senador Rafael Barón Duluc Rijo respecto a la Iniciativa  [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación del senador Rafael Barón Duluc Rijo respecto a la Iniciativa 00218- 202'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación del senador Rafael…”) on the text “Senado, acta 0064 del 2025-07-22, votación 008”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-22/64/004` 2025-07-22 Sometida a votación la propuesta de modificación del senador Andrés Guillermo Lama Pérez con respecto a la Ini [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación del senador Andrés Guillermo Lama Pérez con respecto a la Iniciativa 00'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación del senador Andrés…”) on the text “Senado, acta 0064 del 2025-07-22, votación 004”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-22/64/003` 2025-07-22 Sometida a votación la propuesta de modificación del senador Pedro Manuel Catrain Bonilla con respecto a la In [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación del senador Pedro Manuel Catrain Bonilla con respecto a la Iniciativa 0'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación del senador Pedro…”) on the text “Senado, acta 0064 del 2025-07-22, votación 003”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-21/63/119` 2025-07-21 Sometida a votación la propuesta de modificación del senador Cristóbal Venerado Antonio Castillo Liriano a la  [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación del senador Cristóbal Venerado Antonio Castillo Liriano a la Iniciativa'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación del senador…”) on the text “Senado, acta 0063 del 2025-07-21, votación 119”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-21/63/114` 2025-07-21 Sometida a votación la propuesta del senador Pedro Manuel Catrain Bonilla a la Iniciativa núm. 00437-2025, Tít [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador Pedro Manuel Catrain Bonilla a la Iniciativa núm. 00437-2025, Título modifi'): read the question put, then write yea/nay.
- `sen/2025-07-21/63/112` 2025-07-21 Sometida a votación la propuesta de los senadores Milciades Aneudy Ortiz Sajiun, Gustavo Lara Salazar, secunda [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta de los senadores Milciades Aneudy Ortiz Sajiun, Gustavo Lara Salazar, secundada por la '): read the question put, then write yea/nay.
- `sen/2025-07-21/63/103` 2025-07-21 Sometida a votación la propuesta de modificación del senador presidente Ricardo De Los Santos Polanco a la Ini [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación del senador presidente Ricardo De Los Santos Polanco a la Iniciativa nú'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación del senador…”) on the text “Senado, acta 0063 del 2025-07-21, votación 103”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-21/63/048` 2025-07-21 Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, María Mer'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación de los senadores…”) on the text “Senado, acta 0063 del 2025-07-21, votación 048”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-21/63/033` 2025-07-21 Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, María Mer'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación de los senadores…”) on the text “Senado, acta 0063 del 2025-07-21, votación 033”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-21/63/006` 2025-07-21 Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, María Mer'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación de los senadores…”) on the text “Senado, acta 0063 del 2025-07-21, votación 006”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-21/63/004` 2025-07-21 Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, María Mer'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación de los senadores…”) on the text “Senado, acta 0063 del 2025-07-21, votación 004”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-21/63/003` 2025-07-21 Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, María Mer'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación de los senadores…”) on the text “Senado, acta 0063 del 2025-07-21, votación 003”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-21/63/002` 2025-07-21 Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, María Mer'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación de los senadores…”) on the text “Senado, acta 0063 del 2025-07-21, votación 002”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-18/62/034` 2025-07-18 Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, María Mer'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación de los senadores…”) on the text “Senado, acta 0062 del 2025-07-18, votación 034”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-18/62/027` 2025-07-18 Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, María Mer'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación de los senadores…”) on the text “Senado, acta 0062 del 2025-07-18, votación 027”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-18/62/004` 2025-07-18 Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación de los senadores Cristóbal Venerado Antonio Castillo Liriano, María Mer'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación de los senadores…”) on the text “Senado, acta 0062 del 2025-07-18, votación 004”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `sen/2025-07-17/61/016` 2025-07-17 Sometida a votación la propuesta del senador Rafael Barón Duluc Rijo, para modificar los siguientes artículos  [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador Rafael Barón Duluc Rijo, para modificar los siguientes artículos del Proyec'): read the question put, then write yea/nay.
- `sen/2025-05-13/46/015` 2025-05-13 Sometida a votación la Iniciativa núm. 00651-2025, Título modificado: Ley que modifica la Ley núm. 137- 03, de [other]: The kind of vote could not be read from its wording ('Sometida a votación la Iniciativa núm. 00651-2025, Título modificado: Ley que modifica la Ley núm. 137- 03, del 7 de ago'): read the question put, then write yea/nay.
- `sen/2025-05-06/45/016` 2025-05-06 Sometida a votación la propuesta del senador presidente Ricardo De Los Santos Polanco, para que sea devuelta a [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador presidente Ricardo De Los Santos Polanco, para que sea devuelta a la Comisi'): read the question put, then write yea/nay.
- `sen/2025-05-02/44/005` 2025-05-02 Sometida a votación la Iniciativa núm. 00651-2025, Título modificado: Ley que modifica la Ley núm. 137-03, del [other]: The kind of vote could not be read from its wording ('Sometida a votación la Iniciativa núm. 00651-2025, Título modificado: Ley que modifica la Ley núm. 137-03, del 7 de agos'): read the question put, then write yea/nay.
- `sen/2025-05-02/44/004` 2025-05-02 Sometida a votación la propuesta del senador presidente, Ricardo De Los Santos Polanco, para liberar de lectur [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador presidente, Ricardo De Los Santos Polanco, para liberar de lectura la Inici'): read the question put, then write yea/nay.
- `sen/2024-10-22/15/001` 2024-10-22 Sometida a votación la Iniciativa núm. 00216-2024, Proyecto de ley que modifica el artículo 3 y agrega el artí [other]: The kind of vote could not be read from its wording ('Sometida a votación la Iniciativa núm. 00216-2024, Proyecto de ley que modifica el artículo 3 y agrega el artículo 3.1, '): read the question put, then write yea/nay.
- `sen/2024-10-22/14/006` 2024-10-22 Sometida a votación la Iniciativa núm. 00216-2024, Proyecto de ley que modifica el artículo 3 y agrega el artí [other]: The kind of vote could not be read from its wording ('Sometida a votación la Iniciativa núm. 00216-2024, Proyecto de ley que modifica el artículo 3 y agrega el artículo 3.1, '): read the question put, then write yea/nay.
- `sen/2024-10-22/14/005` 2024-10-22 Sometida a votación la propuesta del senador presidente, Ricardo De Los Santos Polanco, para liberar de lectur [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador presidente, Ricardo De Los Santos Polanco, para liberar de lectura las sigu'): read the question put, then write yea/nay.
- `sen/15/001` 2024-10-22 Sometida a votación la Iniciativa núm. 00216-2024, Proyecto de ley que modifica el artículo 3 y agrega el artí [other]: The kind of vote could not be read from its wording ('Sometida a votación la Iniciativa núm. 00216-2024, Proyecto de ley que modifica el artículo 3 y agrega el artículo 3.1, '): read the question put, then write yea/nay.
- `sen/14/006` 2024-10-22 Sometida a votación la Iniciativa núm. 00216-2024, Proyecto de ley que modifica el artículo 3 y agrega el artí [other]: The kind of vote could not be read from its wording ('Sometida a votación la Iniciativa núm. 00216-2024, Proyecto de ley que modifica el artículo 3 y agrega el artículo 3.1, '): read the question put, then write yea/nay.
- `sen/14/005` 2024-10-22 Sometida a votación la propuesta del senador presidente, Ricardo De Los Santos Polanco, para liberar de lectur [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador presidente, Ricardo De Los Santos Polanco, para liberar de lectura las sigu'): read the question put, then write yea/nay.
- `cd/19894` 2024-07-11 El diputado presidente propuso y sometió a votación que el proyecto de ley fuese enviado a estudio de la Comis [other]: The kind of vote could not be read from its wording ('El diputado presidente propuso y sometió a votación que el proyecto de ley fuese enviado a estudio de la Comisión Especi'): read the question put, then write yea/nay.
- `cd/19893` 2024-07-11 El diputado presidente propuso y sometió a votación que el proyecto de ley fuese enviado a estudio de la Comis [other]: The kind of vote could not be read from its wording ('El diputado presidente propuso y sometió a votación que el proyecto de ley fuese enviado a estudio de la Comisión Especi'): read the question put, then write yea/nay.
- `cd/19892` 2024-07-11 El diputado presidente propuso y sometió a votación que el proyecto de ley fuese enviado a estudio de una Comi [other]: The kind of vote could not be read from its wording ('El diputado presidente propuso y sometió a votación que el proyecto de ley fuese enviado a estudio de una Comisión Espec'): read the question put, then write yea/nay.
- `sen/223/003` 2024-07-09 Sometida a votación la propuesta del senador Bautista Antonio Rojas Gómez, para desapoderar a la Comisión Perm [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador Bautista Antonio Rojas Gómez, para desapoderar a la Comisión Permanente de '): read the question put, then write yea/nay.
- `sen/2024-07-09/223/003` 2024-07-09 Sometida a votación la propuesta del senador Bautista Antonio Rojas Gómez, para desapoderar a la Comisión Perm [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador Bautista Antonio Rojas Gómez, para desapoderar a la Comisión Permanente de '): read the question put, then write yea/nay.
- `cd/19858` 2024-07-09 Sometido a votación el proyecto de ley, en primera discusión. [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 11466-2020-2024-CD: CitizenGO's position on 'Sesión 024, Votación 006' needs a human reading. Add a `bill_directions` line or write yea/
  - Meaning: **Sí** = to pass 11466-2020-2024-CD (The 2020-2024 Penal Code bill, left on the table at second reading when that period ended; the causales votes…) as a whole; **No** = against passing it. _(by rule, from the vote's wording and the bill)_
- `sen/222/006` 2024-07-03 Sometida a votación la propuesta del senador Dionis Alfonso Sánchez Carrasco, para desapoderar de comisión bic [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador Dionis Alfonso Sánchez Carrasco, para desapoderar de comisión bicameral la '): read the question put, then write yea/nay.
- `sen/2024-07-03/222/006` 2024-07-03 Sometida a votación la propuesta del senador Dionis Alfonso Sánchez Carrasco, para desapoderar de comisión bic [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador Dionis Alfonso Sánchez Carrasco, para desapoderar de comisión bicameral la '): read the question put, then write yea/nay.
- `sen/2023-02-14/157/021` 2023-02-14 Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, referente a la Iniciativa núm. 016 [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, referente a la Iniciativa núm. 01676-2022, P'): read the question put, then write yea/nay.
- `sen/2023-02-14/157/020` 2023-02-14 Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, referente a la Iniciativa núm. 016 [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, referente a la Iniciativa núm. 01676-2022, P'): read the question put, then write yea/nay.
- `sen/2023-02-14/157/019` 2023-02-14 Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, referente a la Iniciativa núm. 016 [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, referente a la Iniciativa núm. 01676-2022, P'): read the question put, then write yea/nay.
- `sen/2023-02-14/157/002` 2023-02-14 Sometida a votación la propuesta del senador presidente Rafael Eduardo Estrella Virella, el retiro de la Inici [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador presidente Rafael Eduardo Estrella Virella, el retiro de la Iniciativa núm.'): read the question put, then write yea/nay.
- `sen/157/021` 2023-02-14 Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, referente a la Iniciativa núm. 016 [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, referente a la Iniciativa núm. 01676-2022, P'): read the question put, then write yea/nay.
- `sen/157/020` 2023-02-14 Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, referente a la Iniciativa núm. 016 [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, referente a la Iniciativa núm. 01676-2022, P'): read the question put, then write yea/nay.
- `sen/157/019` 2023-02-14 Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, referente a la Iniciativa núm. 016 [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, referente a la Iniciativa núm. 01676-2022, P'): read the question put, then write yea/nay.
- `sen/157/002` 2023-02-14 Sometida a votación la propuesta del senador presidente Rafael Eduardo Estrella Virella, el retiro de la Inici [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador presidente Rafael Eduardo Estrella Virella, el retiro de la Iniciativa núm.'): read the question put, then write yea/nay.
- `sen/2023-02-08/156/004` 2023-02-08 Sometida a votación la propuesta del senador Félix Ramón Bautista Rosario, para desapoderar a la Comisión Perm [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador Félix Ramón Bautista Rosario, para desapoderar a la Comisión Permanente de '): read the question put, then write yea/nay.
- `sen/156/004` 2023-02-08 Sometida a votación la propuesta del senador Félix Ramón Bautista Rosario, para desapoderar a la Comisión Perm [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador Félix Ramón Bautista Rosario, para desapoderar a la Comisión Permanente de '): read the question put, then write yea/nay.
- `sen/2022-07-12/120/008` 2022-07-12 Sometida a votación la Iniciativa núm. 01509-2022, Proyecto de ley que suprime la Corporación Dominicana de Em [other]: The kind of vote could not be read from its wording ('Sometida a votación la Iniciativa núm. 01509-2022, Proyecto de ley que suprime la Corporación Dominicana de Empresas Elé'): read the question put, then write yea/nay.
- `sen/120/008` 2022-07-12 Sometida a votación la Iniciativa núm. 01509-2022, Proyecto de ley que suprime la Corporación Dominicana de Em [other]: The kind of vote could not be read from its wording ('Sometida a votación la Iniciativa núm. 01509-2022, Proyecto de ley que suprime la Corporación Dominicana de Empresas Elé'): read the question put, then write yea/nay.
- `sen/2022-06-22/117/038` 2022-06-22 Sometida a votación la Iniciativa núm. 01442-2021, Resolución que reconoce a José Luis Corripio Estrada (Don P [other]: The kind of vote could not be read from its wording ('Sometida a votación la Iniciativa núm. 01442-2021, Resolución que reconoce a José Luis Corripio Estrada (Don Pepín) por '): read the question put, then write yea/nay.
- `sen/2022-06-22/117/037` 2022-06-22 Sometida a votación la propuesta del senador presidente en funciones, Santiago José Zorrilla, para liberar de  [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador presidente en funciones, Santiago José Zorrilla, para liberar de lectura la'): read the question put, then write yea/nay.
- `sen/117/038` 2022-06-22 Sometida a votación la Iniciativa núm. 01442-2021, Resolución que reconoce a José Luis Corripio Estrada (Don P [other]: The kind of vote could not be read from its wording ('Sometida a votación la Iniciativa núm. 01442-2021, Resolución que reconoce a José Luis Corripio Estrada (Don Pepín) por '): read the question put, then write yea/nay.
- `sen/117/037` 2022-06-22 Sometida a votación la propuesta del senador presidente en funciones, Santiago José Zorrilla, para liberar de  [other]: The kind of vote could not be read from its wording ('Sometida a votación la propuesta del senador presidente en funciones, Santiago José Zorrilla, para liberar de lectura la'): read the question put, then write yea/nay.
- `cd/17219` 2021-12-16 Sometida a votación la propuesta de modificación presentada por el diputado Juan Dionicio Rodríguez Restituyo, [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado Juan Dionicio Rodríguez Restituyo, que dice:'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on the text “Sometida a votación la propuesta de modificación presentada por el diputado Juan Dionicio…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/17215` 2021-12-16 Sometida a votación la propuesta de modificación presentada por el diputado Eugenio Cedeño Areche, que dice: ‘ [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado Eugenio Cedeño Areche, que dice: ‘Modificar '): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on the text “Sometida a votación la propuesta de modificación presentada por el diputado Eugenio…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/17211` 2021-12-16 Sometida a votación la propuesta de modificación presentada por la diputada Aida Nilsa López Reyna de Ceballos [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por la diputada Aida Nilsa López Reyna de Ceballos, que dice'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por la…”) on the text “Sometida a votación la propuesta de modificación presentada por la diputada Aida Nilsa…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/17210` 2021-12-16 Sometida a votación la propuesta de modificación presentada por el diputado Moisés Ayala que dice: ‘Modificar  [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación presentada por el diputado Moisés Ayala que dice: ‘Modificar el artícul'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on the text “Sometida a votación la propuesta de modificación presentada por el diputado Moisés Ayala…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/17206` 2021-12-16 Sometida a votación la propuesta de modificación al informe presentada por la diputada Nelsa Shoraya Suárez Ar [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación al informe presentada por la diputada Nelsa Shoraya Suárez Ariza, que d'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación al informe…”) on the text “Sometida a votación la propuesta de modificación al informe presentada por la diputada…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/16481` 2021-06-30 Sometidas a votación las modificaciones propuestas por la diputada Ysabel de la Cruz Javier, que dicen: ‘Se mo [amendment]: An amendment, an article or one point ('Sometidas a votación las modificaciones propuestas por la diputada Ysabel de la Cruz Javier, que dicen: ‘Se modifica el '): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometidas a votación las modificaciones propuestas por la diputada…”) on the text “Sometidas a votación las modificaciones propuestas por la diputada Ysabel de la Cruz…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/16478` 2021-06-30 Sometida a votación la modificación propuesta por la diputada Ivannia Rivera Núñez, que dice: ‘Modificar el ar [amendment]: An amendment, an article or one point ('Sometida a votación la modificación propuesta por la diputada Ivannia Rivera Núñez, que dice: ‘Modificar el artículo 112'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por la diputada Ivannia…”) on the text “Sometida a votación la modificación propuesta por la diputada Ivannia Rivera Núñez, que…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/14831` 2020-11-18 Sometida a votación la propuesta de modificación al informe presentada por el diputado Eugenio Cedeño Areche,  [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación al informe presentada por el diputado Eugenio Cedeño Areche, que dice: '): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación al informe…”) on the text “Sometida a votación la propuesta de modificación al informe presentada por el diputado…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/14829` 2020-11-18 Sometida a votación la propuesta de modificación al informe presentada por el diputado Eugenio Cedeño Areche,  [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación al informe presentada por el diputado Eugenio Cedeño Areche, que dice: '): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación al informe…”) on the text “Sometida a votación la propuesta de modificación al informe presentada por el diputado…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/14826` 2020-11-18 Sometida a votación la propuesta de modificación al proyecto presentada por el diputado Eugenio Cedeño Areche, [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación al proyecto presentada por el diputado Eugenio Cedeño Areche, que dice:'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación al proyecto…”) on the text “Sometida a votación la propuesta de modificación al proyecto presentada por el diputado…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cd/14825` 2020-11-18 Sometida a votación la propuesta de modificación al proyecto presentada por el diputado Eugenio Cedeño Areche, [amendment]: An amendment, an article or one point ('Sometida a votación la propuesta de modificación al proyecto presentada por el diputado Eugenio Cedeño Areche, que dice:'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación al proyecto…”) on the text “Sometida a votación la propuesta de modificación al proyecto presentada por el diputado…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

## Confirmed

### [x] `cd/22547` Sometido a votación el proyecto de ley, orgánica, con su informe y sus modificaciones, en segunda discusión.

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Omnibus; content not identified, read the commission report; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Sí** = to pass 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26) as a whole; **No** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `cd/22531` Sometida a votación la propuesta de modificación presentada por los diputados Wandy Modesto Batista Gómez y Eugenio Cedeño Areche, que dice: “Modificar el artíc

- Sí +2 / No -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por los…”) on 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `cd/22520` Sometido a votación el proyecto de ley, con su informe que lo fusiona con las iniciativas números 06026-2024-2028-CD, 06015-2024-2028-CD, 04642-2024-2028-CD, 05

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Omnibus; content not identified, read the commission report; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Sí** = to pass 06038-2024-2028-CD (Amends Ley 74-25, the Penal Code; promulgated as Ley 44-26) as a whole; **No** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `cd/21556` Sometida a votación la propuesta de modificación presentada por el diputado Mélido Mercedes Castillo, que dice: ‘Eliminar el artículo 189 relativo a la Prostitu

- Sí -2 / No +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la propuesta de modificación presentada por el…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `cd/21515` Sometido a votación el proyecto de ley, con su informe y sus modificaciones, en segunda discusión.

- Sí +2 / No -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Sí** = to pass 04557-2024-2028-CD (the vehicle of the long three causales fight) as a whole; **No** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `cd/21510` Sometida a votación, por segunda vez, la modificación propuesta por el diputado Eugenio Cedeño Areche y otros diputados, que dice: “Incluir dos párrafos al art 

- Sí +2 / No -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación, por segunda vez, la modificación propuesta por…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `cd/21509` Sometida a votación la modificación propuesta por el diputado Eugenio Cedeño Areche y otros diputados, que dice: “Incluir dos párrafos al art 184 que se lean: P

- Sí +2 / No -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Sí** = to adopt the amendment or part put to the vote (“Sometida a votación la modificación propuesta por el diputado Eugenio…”) on 04557-2024-2028-CD (the vehicle of the long three causales fight); **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `cd/21441` Sometido a votación el proyecto de ley (contentivo del informe presentado por la Comisión Bicameral, que fusiona esta iniciativa con las números: 03715-2024-202

- Sí +2 / No -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Sí** = to pass 04557-2024-2028-CD (the vehicle of the long three causales fight) as a whole; **No** = against passing it. _(by rule, from the vote's wording and the bill)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `sen/2025-11-12/88/011` 2025-11-12 Sometida a votación la Iniciativa núm. 00652-2025, Título modificado: Resolución de respaldo a las medidas tom
- `sen/2025-11-12/88/006` 2025-11-12 Sometida a votación la propuesta del senador presidente, Ricardo De Los Santos Polanco, para liberar de lectur
- `sen/2025-10-07/80/006` 2025-10-07 Sometida a votación la propuesta de modificación del senador Eduard Alexis Espiritusanto Castillo, correspondi
- `sen/2025-08-28/72/002` 2025-08-28 Sometida a votación la propuesta de la senadora María Mercedes Ortiz Diloné, para desapoderar de la Comisión P
- `sen/2025-04-01/41/004` 2025-04-01 Sometida a votación la propuesta del senador Antonio Manuel Taveras Guzmán, incluir en el Orden del Día la Ini
- `sen/31/018` 2025-01-10 Sometida a votación la Iniciativa núm. 00196-2024, Título modificado: Resolución que solicita al presidente de
- `sen/31/017` 2025-01-10 Sometida a votación la propuesta del senador presidente, Ricardo De Los Santos Polanco, para liberar de lectur
- `sen/2025-01-10/31/018` 2025-01-10 Sometida a votación la Iniciativa núm. 00196-2024, Título modificado: Resolución que solicita al presidente de
- `sen/2025-01-10/31/017` 2025-01-10 Sometida a votación la propuesta del senador presidente, Ricardo De Los Santos Polanco, para liberar de lectur
- `sen/23/026` 2024-12-03 Sometida a votación la Iniciativa núm. 00322-2024, Ratificación del nombramiento del señor Iván Emilio de Jesú
- `sen/23/021` 2024-12-03 Sometida a votación la propuesta del senador presidente, Ricardo De Los Santos Polanco, para liberar de lectur
- `sen/23/004` 2024-12-03 Sometida a votación la propuesta de la senadora María Mercedes Ortiz Diloné, para incluir en el Orden del Día 
- `sen/2024-12-03/23/026` 2024-12-03 Sometida a votación la Iniciativa núm. 00322-2024, Ratificación del nombramiento del señor Iván Emilio de Jesú
- `sen/2024-12-03/23/021` 2024-12-03 Sometida a votación la propuesta del senador presidente, Ricardo De Los Santos Polanco, para liberar de lectur
- `sen/2024-12-03/23/004` 2024-12-03 Sometida a votación la propuesta de la senadora María Mercedes Ortiz Diloné, para incluir en el Orden del Día 
- `sen/9/010` 2024-09-27 Sometida a votación la Iniciativa núm. 02906-2024, Título modificado: Resolución que solicita al director gene
- `sen/9/008` 2024-09-27 Sometida a votación la propuesta del senador presidente, Ricardo De Los Santos Polanco, para liberar de lectur
- `sen/2024-09-27/9/010` 2024-09-27 Sometida a votación la Iniciativa núm. 02906-2024, Título modificado: Resolución que solicita al director gene
- `sen/2024-09-27/9/008` 2024-09-27 Sometida a votación la propuesta del senador presidente, Ricardo De Los Santos Polanco, para liberar de lectur
- `cd/19195` 2023-09-13 (Se continúa la numeración del archivo de votación iniciado en la sesión ordinaria No. 06 de este día.) Someti
- `cd/18354` 2023-01-11 (Se continúa la numeración del archivo de votación iniciado en la sesión ordinaria No. 35 de este día.) Someti
- `sen/2022-11-15/141/021` 2022-11-15 Sometida a votación la Iniciativa núm. 01799-2022, Resolución mediante la cual se solicita al presidente de la
- `sen/2022-11-15/141/016` 2022-11-15 Sometida a votación la propuesta de procedimiento del senador presidente, Rafael Eduardo Estrella Virella, par
- `sen/141/021` 2022-11-15 Sometida a votación la Iniciativa núm. 01799-2022, Resolución mediante la cual se solicita al presidente de la
- `sen/141/016` 2022-11-15 Sometida a votación la propuesta de procedimiento del senador presidente, Rafael Eduardo Estrella Virella, par
- `sen/2022-10-05/135/006` 2022-10-05 Sometida a votación la propuesta del senador Bautista Antonio Rojas Gómez, para desapoderar de la Comisión Per
- `sen/135/006` 2022-10-05 Sometida a votación la propuesta del senador Bautista Antonio Rojas Gómez, para desapoderar de la Comisión Per

## Bill directions on file (inputs to the drafts; they place nobody)

- `06115-2024-2028-CD` with: Recognises parents' prior right to choose their children's sex education; bans comprehensive sexuality education and gender ideology in schools. Deposited 27 July 2026. (draft)
- `03715-2024-2028-CD` with: Merged bicameral-commission bill that became the new Penal Code (Law 74-25), keeping abortion a crime without the three exceptions sought by campaigners. (confirmed)

