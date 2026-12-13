# Colombia 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for co in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc co --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc co --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/co_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 0 procedural (evidence only), 9 need reading, 0 confirmed (0 automatically). 3 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Needs reading (no box: write the values first)

- `camara-2025-12-15-f5fae7935d` 2025-12-15 PL.193/24 ATENCIO NMUJERES SIN REVICTIMIZACIÓN - ARTICULO NUEVO [other]: The kind of vote could not be read from its wording ('PL.193/24 ATENCIO NMUJERES SIN REVICTIMIZACIÓN - ARTICULO NUEVO'): read the question put, then write yea/nay.
  - Meaning: **Sí** = voting Sí approved adding a new article to the bill on women's care without re-victimisation, which makes gender-violence training compulsory for public servants and contractors; **No** = voting No rejected adding that new article to the bill on women's care without re-victimisation. _(read by the free session judge)_
- `senado-2024-12-11-803ab64c03` 2024-12-11 Al informe de conciliación del Proyecto de Ley número 64 de 2023 Senado, 316 de 2023 Cámara por medio de la cu [other]: The kind of vote could not be read from its wording ('Al informe de conciliación del Proyecto de Ley número 64 de 2023 Senado, 316 de 2023 Cámara por medio de la cual se perm'): read the question put, then write yea/nay.
  - Meaning: **Sí** = a Yes approved the conciliation report on the bill allowing divorce by the sole will of either spouse; **No** = a No rejected the conciliation report on the bill allowing divorce by the sole will of either spouse. _(read by the free session judge)_
- `senado-2024-11-13-9971872309` 2024-11-13 A la proposición modificativa al artículo 15 presentada por la honorable Senadora Karina Espinosa Oliver al Pr [other]: The kind of vote could not be read from its wording ('A la proposición modificativa al artículo 15 presentada por la honorable Senadora Karina Espinosa Oliver al Proyecto de '): read the question put, then write yea/nay.
- `senado-2024-11-13-6a6a155b6c` 2024-11-13 A la proposición modificativa al artículo 15 presentada por la honorable Senadora Clara Eugenia López Obregón  [other]: The kind of vote could not be read from its wording ('A la proposición modificativa al artículo 15 presentada por la honorable Senadora Clara Eugenia López Obregón y Aída Mar'): read the question put, then write yea/nay.
- `senado-2024-09-04-a9f713b499` 2024-09-04 A la omisión de la lectura del articulado, el bloque del articulado con las proposiciones 2º, 5º, 6º, 10 y 15  [other]: The kind of vote could not be read from its wording ('A la omisión de la lectura del articulado, el bloque del articulado con las proposiciones 2º, 5º, 6º, 10 y 15 avaladas, '): read the question put, then write yea/nay.
- `senado-2024-07-31-ac4cf809dc` 2024-07-31 A la omisión de la lectura del articulado, bloque del articulado con las modificaciones propuestas, titulo y t [amendment]: An amendment, an article or one point ('A la omisión de la lectura del articulado, bloque del articulado con las modificaciones propuestas, titulo y tránsito de'): which side is ours depends on its text, which the store 
  - Meaning: **Sí** = to adopt the amendment or part put to the vote (“A la omisión de la lectura del articulado, bloque del articulado con…”) on the text “ENTORNOS DIGITALES SEGUROS Por medio de la cual se establecen disposiciones para el…”; **No** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `senado-2024-06-06-19e8d8ec9c` 2024-06-06 A LA OMISIÓN DE LA LECTURA DEL BLOQUE DEL ARTICULADO, BLOQUE DEL ARTICULADO CON PROPOSICIÓN MODIFICATIV A AL A [other]: The kind of vote could not be read from its wording ('A LA OMISIÓN DE LA LECTURA DEL BLOQUE DEL ARTICULADO, BLOQUE DEL ARTICULADO CON PROPOSICIÓN MODIFICATIV A AL ARTÍCULO 2 '): read the question put, then write yea/nay.
- `senado-2023-11-22-66ac9c6d57` 2023-11-22 Proyecto de Ley número 064 de 2023 Senado [other]: The kind of vote could not be read from its wording ('Proyecto de Ley número 064 de 2023 Senado'): read the question put, then write yea/nay.
  - Meaning: **Sí** = a Yes voted to pass the bill allowing divorce by the sole will of either spouse in the Senate; **No** = a No voted against passing the bill allowing divorce by the sole will of either spouse in the Senate. _(read by the free session judge)_
- `senado-2018-03-20-1929cb8288` 2018-03-20 Proyecto de Ley número 123 de 2016 Senado, 082 de 2015 Cámara [other]: The kind of vote could not be read from its wording ('Proyecto de Ley número 123 de 2016 Senado, 082 de 2015 Cámara'): read the question put, then write yea/nay.
  - Meaning: **Sí** = a Yes vote approved the whole bill recognising infertility as a disease and adding its treatment to the health benefits plan; **No** = a No vote opposed the whole bill recognising infertility as a disease and adding its treatment to the health benefits plan. _(read by the free session judge)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `senado-2024-05-22-7b536f1c33` 2024-05-22 A la omisión de la lectura del articulado, el bloque del articulado, título y que haga su Tránsito a la otra C
- `senado-2024-05-22-15e191e40a` 2024-05-22 A la proposición positiva con que termina el Informe de Ponencia del Proyecto de Ley número 250 de 2022 Senado
- `senado-2017-06-14-7d9591ad12` 2017-06-14 Proyecto de Ley número 044 de 2015 Senado, 180 de 2015 Cámara

## Bill directions on file (inputs to the drafts; they place nobody)

- `senado/2023/64` against: Divorce by the sole will of either spouse: weakens marriage in law (settled_positions area 9, the Polish divorce-without-a-court precedent). (draft)
- `senado/2016/123` against: Brings infertility treatment into the public benefits plan: funds IVF (settled_positions area 10: a vote that funds, extends or eases IVF is against us). (draft)

