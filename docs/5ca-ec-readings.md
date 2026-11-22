# Ecuador 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for ec in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc ec --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc ec --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/ec_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 0 procedural (evidence only), 13 need reading, 0 confirmed (0 automatically). 20 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Needs reading (no box: write the values first)

- `ec-1005089` 2026-10-20 Conocer y resolver respecto del Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley [other]: The kind of vote could not be read from its wording ('Conocer y resolver respecto del Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica '): read the question put, then write yea/nay.
  - Meaning: **Sí** = to approve the text “Conocer y resolver respecto del Informe para Segundo Debate del Proyecto de Ley Orgánica…” at its second debate (the Assembly's final vote); **No** = against approving it. _(by rule, from the vote's wording and the bill)_
- `ec-1004205` 2025-12-09 Conocer el Informe para Primer Debate del Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica contra la tr [other]: The kind of vote could not be read from its wording ('Conocer el Informe para Primer Debate del Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica contra la trata de per'): read the question put, then write yea/nay.
- `ec-1002310` 2021-01-26 Informe No Vinculante de la Objeción Parcial del Presidente de la República al Proyecto de Ley Orgánica Reform [other]: The kind of vote could not be read from its wording ('Informe No Vinculante de la Objeción Parcial del Presidente de la República al Proyecto de Ley Orgánica Reformatoria de '): read the question put, then write yea/nay.
- `ec-1002259` 2020-12-10 Informe de Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica de Comunicación / Aproba [other]: The kind of vote could not be read from its wording ('Informe de Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica de Comunicación / Aprobación del P'): read the question put, then write yea/nay.
  - Meaning: **Sí** = to approve the text “Informe de Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica de…” at its second debate (the Assembly's final vote); **No** = against approving it. _(by rule, from the vote's wording and the bill)_
- `ec-1002208` 2020-08-27 Conocer y resolver sobre el Informe No Vinculante de la Comisión Multipartidista de Investigación de las denun [other]: The kind of vote could not be read from its wording ('Conocer y resolver sobre el Informe No Vinculante de la Comisión Multipartidista de Investigación de las denuncias prese'): read the question put, then write yea/nay.
- `ec-1001962` 2019-09-17 Segundo Debate del Proyecto de Ley Orgánica Reformatoria del Código Integral Penal / Moción Número Dos: Aproba [other]: The kind of vote could not be read from its wording ('Segundo Debate del Proyecto de Ley Orgánica Reformatoria del Código Integral Penal / Moción Número Dos: Aprobación de lo'): read the question put, then write yea/nay.
  - Meaning: **Sí** = to approve the text “Segundo Debate del Proyecto de Ley Orgánica Reformatoria del Código Integral Penal” at its second debate (the Assembly's final vote); **No** = against approving it. _(by rule, from the vote's wording and the bill)_
- `ec-1001694` 2019-02-14 Conocer y resolver sobre la Objeción Parcial al Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica de Com [other]: The kind of vote could not be read from its wording ('Conocer y resolver sobre la Objeción Parcial al Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica de Comunicación '): read the question put, then write yea/nay.
- `ec-1001693` 2019-02-14 Conocer y resolver sobre la Objeción Parcial al Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica de Com [other]: The kind of vote could not be read from its wording ('Conocer y resolver sobre la Objeción Parcial al Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica de Comunicación '): read the question put, then write yea/nay.
- `ec-1001692` 2019-02-14 Conocer y resolver sobre la Objeción Parcial al Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica de Com [other]: The kind of vote could not be read from its wording ('Conocer y resolver sobre la Objeción Parcial al Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica de Comunicación '): read the question put, then write yea/nay.
- `ec-1001691` 2019-02-14 Conocer y resolver sobre la Objeción Parcial al Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica de Com [other]: The kind of vote could not be read from its wording ('Conocer y resolver sobre la Objeción Parcial al Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica de Comunicación '): read the question put, then write yea/nay.
- `ec-1001610` 2018-12-18 Conocer y resolver sobre el Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria a Ley Orgáni [other]: The kind of vote could not be read from its wording ('Conocer y resolver sobre el Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria a Ley Orgánica de Comu'): read the question put, then write yea/nay.
  - Meaning: **Sí** = to approve the text “Conocer y resolver sobre el Informe para Segundo Debate del Proyecto de Ley Orgánica…” at its second debate (the Assembly's final vote); **No** = against approving it. _(by rule, from the vote's wording and the bill)_
- `ec-1001498` 2018-09-13 Proyecto de Resolución para rechazar los delitos de violencia sexual cometidos en contra de los niños, niñas y [other]: The kind of vote could not be read from its wording ('Proyecto de Resolución para rechazar los delitos de violencia sexual cometidos en contra de los niños, niñas y adolescen'): read the question put, then write yea/nay.
  - Meaning: **Sí** = to adopt the resolution or decision “Proyecto de Resolución para rechazar los delitos de violencia sexual cometidos en contra…”; **No** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `ec-1001323` 2018-03-12 Juicio político al Ex Superintendente de la Información y Comunicación, Lcdo. Carlos Alberto Ochoa Hernández / [other]: The kind of vote could not be read from its wording ('Juicio político al Ex Superintendente de la Información y Comunicación, Lcdo. Carlos Alberto Ochoa Hernández / Moción pa'): read the question put, then write yea/nay.

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `ec-1004767` 2026-06-23 Conocer el Informe del Proceso de Fiscalización sobre las actuaciones institucionales y administrativas relaci
- `ec-1004126` 2025-10-28 Proyecto de Resolución para reconocer y destacar la reducción, entre los años 2023 y 2025, de más del 90% de l
- `ec-1004116` 2025-10-22 Conocer y resolver respecto del Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley
- `ec-1004115` 2025-10-22 Conocer y resolver respecto del Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley
- `ec-1004055` 2025-09-10 Conocer y resolver respecto del Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley
- `ec-1004054` 2025-09-10 Conocer y resolver respecto del Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley
- `ec-1002314` 2021-01-28 Informe No Vinculante de la Objeción Parcial del Presidente de la República al Proyecto de Ley Orgánica Reform
- `ec-1002313` 2021-01-28 Informe No Vinculante de la Objeción Parcial del Presidente de la República al Proyecto de Ley Orgánica Reform
- `ec-1002312` 2021-01-28 Informe No Vinculante de la Objeción Parcial del Presidente de la República al Proyecto de Ley Orgánica Reform
- `ec-1002258` 2020-12-03 Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria de la Ley Orgánica de Movilidad Humana (
- `ec-1002125` 2020-04-21 Proyecto de solicitud al Señor Presidente de la República Lenin Moreno Garcés, para exigir la repatriación de 
- `ec-1001885` 2019-06-27 Proyecto de Resolución de comparecencia al Canciller de la República del Ecuador, al Viceministro de Movilidad
- `ec-1001829` 2019-06-05 Juicio Político a la ex Ministra de Relaciones Exteriores y Movilidad Humana, Dra. María Fernanda Espinosa / M
- `ec-1001752` 2019-04-11 En el marco de la resolución aprobada por el Pleno de la Asamblea Nacional, el 28 de marzo de 2019, que en su 
- `ec-1001751` 2019-04-11 En el marco de la resolución aprobada por el Pleno de la Asamblea Nacional, el 28 de marzo de 2019, que en su 
- `ec-1001418` 2018-06-19 Proyecto de Resolución por el Día Mundial del Refugiado y Comisión General para recibir a María Clara Martin, 
- `ec-1001392` 2018-05-16 Proyecto de Resolución para que el Ministerio de Relaciones Exteriores y Movilidad Humana priorice atender el 
- `ec-1001356` 2018-04-17 Proyecto de Resolución para convocar la comparecencia de los Ministros del Interior, Defensa y Relaciones Exte
- `ec-1001171` 2017-09-14 Proyecto de Resolución de apoyo a Hermanos Migrantes en España perjudicados por Créditos Hipotecarios / Aproba
- `ec-1001088` 2017-06-27 Proyecto de Resolución de respaldo a nuestros hermanos migrantes deportados desde Estados Unidos / Aprobación 

## Bill directions on file (inputs to the drafts; they place nobody)

- `ec-1002666` against: IVE en caso de violación, second debate, 17 February 2022: the approving motion (Moreira), 75-41-14 (draft)
- `ec-1002667` with: IVE en caso de violación, 17 February 2022: reconsideration of the approval, defeated 41-78-11 (draft)
- `ec-1003822` against: Bill to register the deaths of 'concebidos no nacidos', first debate, 28 April 2025: the committee's motion to archive it (draft)

