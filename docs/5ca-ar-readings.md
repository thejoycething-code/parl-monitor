# Argentina 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for ar in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc ar --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc ar --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/ar_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 6 procedural (evidence only), 21 need reading, 2 confirmed (0 automatically). 1 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Procedural (evidence only once confirmed)

### [ ] `dip-vot-3805` : Interrupción voluntaria del embarazo. Régimen. Dictamen de Mayoría. Expediente 230-D-2018 y otros. Orden del Día 155.

- 2018-06-14; Procedural (: Interrupción voluntaria del embarazo. Régimen. Dictamen de Mayoría. Expediente 230-D-2018 y otros. Orden del Día 155.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Afirmativo** = to change the order of business to take the text “Interrupción voluntaria del embarazo. Régimen. Dictamen de Mayoría. Expediente 230-D-2018…”; **Negativo** = against that change to the order of business. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `dip-vot-3678` : Acuerdo entre la República Argentina y la República de Colombia para la prevención e investigación del delito de trata de personas y la asistencia y protecció

- 2017-11-08; Procedural (: Acuerdo entre la República Argentina y la República de Colombia para la prevención e investigación del delito de trata): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Afirmativo** = to change the order of business to take the text “Acuerdo entre la República Argentina y la República de Colombia para la prevención e…”; **Negativo** = against that change to the order of business. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `dip-vot-3308` : Expediente 0149-S-2015 - Orden del Día 912. Votación en General. Código Civil y Comercial de la Nación. Modificación sobre privación de responsabilidad parent

- 2017-04-26; Procedural (: Expediente 0149-S-2015 - Orden del Día 912. Votación en General. Código Civil y Comercial de la Nación. Modificación s): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Afirmativo** = yes meant approving in general the majority committee report's change to the Civil and Commercial Code on removing parental responsibility; **Negativo** = no meant opposing that change to the Civil and Commercial Code on removing parental responsibility in general. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `dip-vot-2094` : Exp. 2213-D-08 - Orden del Día 500 - De Ley. Código Penal. Modificación de su Artículo 41 ter, sobre el delito de trata de personas.Votación en General.

- 2008-08-20; Procedural (: Exp. 2213-D-08 - Orden del Día 500 - De Ley. Código Penal. Modificación de su Artículo 41 ter, sobre el delito de trat): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Afirmativo** = to change the order of business to take the text “Exp. 2213-D-08 - Orden del Día 500 - De Ley. Código Penal. Modificación de su Artículo 41…”; **Negativo** = against that change to the order of business. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `dip-vot-2139` : Exp. 257-S-06 - Orden del Día 76 - Votación en General.De Ley. Ley de prevención y sanción de la trata de personas y asistencia a sus víctimas. Establecimient

- 2008-04-09; Procedural (: Exp. 257-S-06 - Orden del Día 76 - Votación en General.De Ley. Ley de prevención y sanción de la trata de personas y a): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Afirmativo** = to change the order of business to take the text “Exp. 257-S-06 - Orden del Día 76 - Votación en General.De Ley. Ley de prevención y…”; **Negativo** = against that change to the order of business. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `dip-vot-2362` : Exp. 5145-D-06 - Orden del Día 1920 - Votación en General. Código Civil. Modificación del artículo 264 bis sobre Patria Potestad.

- 2007-03-28; Procedural (: Exp. 5145-D-06 - Orden del Día 1920 - Votación en General. Código Civil. Modificación del artículo 264 bis sobre Patri): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Afirmativo** = to change the order of business to take the text “Exp. 5145-D-06 - Orden del Día 1920 - Votación en General. Código Civil. Modificación del…”; **Negativo** = against that change to the order of business. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `dip-vot-4113` 2021-06-11 : OD 265 - Ley de Promoción Acceso al Empleo Formal para Pers Travestis, Transexuales y TransgENERO [other]: The kind of vote could not be read from its wording (': OD 265 - Ley de Promoción Acceso al Empleo Formal para Pers Travestis, Transexuales y TransgENERO'): read the question put, then write yea/nay.
- `dip-acta-4040` 2020-11-12 : Exp. 84-S-20. Programa Nacional de concientización del Grooming o ciberacoso contra niños, niñas y adolescen [other]: The kind of vote could not be read from its wording (': Exp. 84-S-20. Programa Nacional de concientización del Grooming o ciberacoso contra niños, niñas y adolescentes.'): read the question put, then write yea/nay.
  - Meaning: **Afirmativo** = a Yes vote approved the bill creating a national programme to raise awareness of grooming and online harassment of children and adolescents; **Negativo** = a No vote opposed the bill creating a national programme to raise awareness of grooming and online harassment of children and adolescents. _(read by the free session judge)_
- `dip-vot-3932` 2019-11-20 : Expediente 1548-D-2019. De Ley. Institúyase el "Dia de la Libertad Religiosa", a celebrarse el 25 de Noviemb [final]: A vote on the whole text or the motion itself, but no bill direction is on file for dip/1548-D-2019: CitizenGO's position on 'Expediente 1548-D-2019. De Ley. Institúyase el "Dia de la Libertad Religiosa", a celebrarse el
  - Meaning: **Afirmativo** = to approve the text “Expediente 1548-D-2019. De Ley. Institúyase el "Dia de la Libertad Religiosa", a…” in general (its broad terms, before the articles); **Negativo** = against approving it in general. _(by rule, from the vote's wording and the bill)_
- `dip-vot-3901` 2019-06-26 : Expediente 0021-S-2019. De Ley. Proyecto de ley en revisión por el cual se crea el fondo fiduciario público  [other]: The kind of vote could not be read from its wording (': Expediente 0021-S-2019. De Ley. Proyecto de ley en revisión por el cual se crea el fondo fiduciario público denominado'): read the question put, then write yea/nay.
- `dip-vot-3817` 2018-07-04 : Expediente 039-S-2018 - Votación en General y Particular. - Modificación de la ley 24193 - Trasplantes de ór [final]: A vote on the whole text or the motion itself, but no bill direction is on file for dip/39-S-2018: CitizenGO's position on 'Expediente 039-S-2018 - Votación en General y Particular. - Modificación de la ley 24193 - Trasp
  - Meaning: **Afirmativo** = a Yes vote approved, in general, the bill amending the organ transplant law on stem cell collection and storage and the functions of INCUCAI; **Negativo** = a No vote opposed approving that bill in general, on its broad terms before the articles are considered. _(read by the free session judge)_
- `dip-acta-61` 2014-11-19 : Régimen de Contrato de Trabajo. Modificación sobre uso de lenguaje no sexista. [other]: The kind of vote could not be read from its wording (': Régimen de Contrato de Trabajo. Modificación sobre uso de lenguaje no sexista.'): read the question put, then write yea/nay.
  - Meaning: **Afirmativo** = a Yes vote approved amending the Employment Contract Act so that it uses non-sexist language; **Negativo** = a No vote opposed amending the Employment Contract Act so that it uses non-sexist language. _(read by the free session judge)_
- `dip-acta-75` 2014-11-13 : Prohibición en cualquier medio de comunicación de todo aviso, publicación, publicidad y mensaje que fomente  [other]: The kind of vote could not be read from its wording (': Prohibición en cualquier medio de comunicación de todo aviso, publicación, publicidad y mensaje que fomente la oferta '): read the question put, then write yea/nay.
  - Meaning: **Afirmativo** = a Yes vote approved banning advertising and messages in any media that promote sexual services or trafficking for sexual exploitation; **Negativo** = a No vote opposed banning advertising and messages in any media that promote sexual services or trafficking for sexual exploitation. _(read by the free session judge)_
- `dip-acta-70` 2014-11-12 : Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asisti [other]: The kind of vote could not be read from its wording (': Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) '): read the question put, then write yea/nay.
- `dip-acta-69` 2014-11-12 : Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asisti [other]: The kind of vote could not be read from its wording (': Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) '): read the question put, then write yea/nay.
- `dip-acta-68` 2014-11-12 : Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asisti [other]: The kind of vote could not be read from its wording (': Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) '): read the question put, then write yea/nay.
- `dip-acta-67` 2014-11-12 : Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asisti [other]: The kind of vote could not be read from its wording (': Alcances, derechos y relaciones jurídicas derivadas del empleo de las Técnicas de Reproducción Humana Asistida (TRHA) '): read the question put, then write yea/nay.
- `dip-acta-319` 2012-11-14 : Medidas informativas y preventivas sobre la prohibición y las consecuencias de la explotación sexual de niño [other]: The kind of vote could not be read from its wording (': Medidas informativas y preventivas sobre la prohibición y las consecuencias de la explotación sexual de niños, niñas y'): read the question put, then write yea/nay.
  - Meaning: **Afirmativo** = a Yes vote approved informational and preventive measures on the prohibition and consequences of child and adolescent sexual exploitation and human trafficking in Argentina; **Negativo** = a No vote opposed the informational and preventive measures on the prohibition and consequences of child and adolescent sexual exploitation and human trafficking in Argentina. _(read by the free session judge)_
- `dip-acta-357` 2012-06-27 : Régimen de Contrato de Trabajo. Modificación sobre prohibición y libertad de expresión. [other]: The kind of vote could not be read from its wording (': Régimen de Contrato de Trabajo. Modificación sobre prohibición y libertad de expresión.'): read the question put, then write yea/nay.
  - Meaning: **Afirmativo** = a Yes vote approved amending the Employment Contract Act on prohibition and freedom of expression, though the record does not say what is prohibited; **Negativo** = a No vote opposed amending the Employment Contract Act on prohibition and freedom of expression, though the record does not say what is prohibited. _(read by the free session judge)_
- `dip-acta-353` 2012-06-27 : Reproducción Médicamente Asistida. Garantizar el acceso integral a los tratamientos médico asistenciales. Di [other]: The kind of vote could not be read from its wording (': Reproducción Médicamente Asistida. Garantizar el acceso integral a los tratamientos médico asistenciales. Dictamen de '): read the question put, then write yea/nay.
  - Meaning: **Afirmativo** = a Yes vote approved the majority committee report guaranteeing comprehensive access to medical treatments for assisted reproduction; **Negativo** = a No vote opposed the majority committee report guaranteeing comprehensive access to medical treatments for assisted reproduction. _(read by the free session judge)_
- `dip-vot-398` 2011-12-01 : Fertilización Asistida. Incorporar al programa médico obligatorio la infertilidad como enfermedad y su trata [other]: The kind of vote could not be read from its wording (': Fertilización Asistida. Incorporar al programa médico obligatorio la infertilidad como enfermedad y su tratamiento.'): read the question put, then write yea/nay.
  - Meaning: **Afirmativo** = a Yes vote approved adding infertility and its treatment to the compulsory medical programme as a recognised disease; **Negativo** = a No vote opposed adding infertility and its treatment to the compulsory medical programme as a recognised disease. _(read by the free session judge)_
- `dip-vot-397` 2011-12-01 : Ley 26.529 - derechos del paciente en su relación con los profesionales e instituciones de la salud-. Incorp [other]: The kind of vote could not be read from its wording (': Ley 26.529 - derechos del paciente en su relación con los profesionales e instituciones de la salud-. Incorporación de'): read the question put, then write yea/nay.
  - Meaning: **Afirmativo** = a Yes vote approved adding provisions on dignified death to Patient Rights Act 26.529, as set out in the majority committee report; **Negativo** = a No vote opposed adding provisions on dignified death to Patient Rights Act 26.529, as set out in the majority committee report. _(read by the free session judge)_
- `dip-vot-395` 2011-11-30 : Derecho a la Identidad de Género. [other]: The kind of vote could not be read from its wording (': Derecho a la Identidad de Género.'): read the question put, then write yea/nay.
- `dip-vot-394` 2011-11-30 : Derecho a la Identidad de Género. [other]: The kind of vote could not be read from its wording (': Derecho a la Identidad de Género.'): read the question put, then write yea/nay.
- `dip-vot-393` 2011-11-30 : Derecho a la Identidad de Género. [other]: The kind of vote could not be read from its wording (': Derecho a la Identidad de Género.'): read the question put, then write yea/nay.
- `dip-vot-2587` 2006-08-16 : Exp. 2210-D-05 y otros - Ord. del Día 713 - Vot. en General.Programa Nacional de Educación Sexual Integral.  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for dip/2210-D-2005: CitizenGO's position on 'Exp. 2210-D-05 y otros - Ord. del Día 713 - Vot. en General.Programa Nacional de Educación Sex
  - Meaning: **Afirmativo** = to approve the text “Exp. 2210-D-05 y otros - Ord. del Día 713 - Vot. en General.Programa Nacional de…” in general (its broad terms, before the articles); **Negativo** = against approving it in general. _(by rule, from the vote's wording and the bill)_
- `dip-vot-2636` 2006-06-28 : abortiva. [other]: The kind of vote could not be read from its wording (': abortiva.'): read the question put, then write yea/nay.

## Confirmed

### [x] `sen-acta-2486` EN GENERAL Y EN PARTICULAR: Modificación del Código Penal de la Nación sobre la sustracción y/o comercialización de menores de edad.

- Afirmativo +2 / Negativo -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Afirmativo** = yes voted to approve the bill amending the national Criminal Code on the abduction and sale of minors, both in general and article by article, in one vote; **Negativo** = no voted against approving that bill, both in general and in particular. _(read by the free session judge)_

### [x] `sen-acta-2480` EN GENERAL: Modificación del art. 139 del Código Penal tipificando la sustracción y/o comercialización de menores de edad.

- Afirmativo +2 / Negativo -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Afirmativo** = a Yes vote approved, in general, the bill amending article 139 of the Criminal Code to make the taking and trading of minors a specific offence; **Negativo** = a No vote opposed approving the bill in general. No senator voted that way. _(read by the free session judge)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `dip-acta-284` 2013-03-13 : Donación de órganos y material anatómico para trasplante: educación para su promoción.

## Bill directions on file (inputs to the drafts; they place nobody)

- `dip/4139-D-2026` with: Beneplácito for Argentina's adherence to the Geneva Consensus Declaration on women's health and strengthening the family. Five other expedientes (4036, 4188, 4290, 4644, 4645-D-2026) repudiate the sam (draft)
- `dip/2721-D-2026` against: Regulación de la eutanasia y la asistencia médica para morir: a euthanasia bill. (draft)
- `dip/2907-D-2026` against: Régimen legal de asistencia para terminar con la propia vida, amending the patients' rights law 26.529 and the Penal Code: a second assisted-dying bill. (draft)
- `dip/4772-D-2026` against: Declaración welcoming an ecumenical group's statement against 'terapias de conversión'. (draft)
- `dip/4948-D-2026` with: A national framework prohibiting establishments of sexual exploitation in federal jurisdiction (the abolitionist position). (draft)
- `dip/3116-D-2026` against: Institutes 2 June as the national day of 'personas trabajadoras sexuales' (the sex-work-as-work position). (draft)
- `dip/3943-D-2026` with: Penal Code: the buying and selling of children as an autonomous offence and as a form of trafficking. (draft)
- `sen-acta-2486` with: Amends Argentina's Penal Code on the abduction and sale of minors, strengthening child protection and anti-trafficking law that CitizenGO supports. (confirmed)

