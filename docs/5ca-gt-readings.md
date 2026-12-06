# Guatemala 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person. Party is the member's current bloc (GT4, X6).

**To amend any reading** (a signer for gt in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc gt --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc gt --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/gt_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 2 proposed, 0 procedural (evidence only), 19 need reading, 1 confirmed (1 automatically). 1 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Proposed readings

### [ ] `gt-34613` APROBACIÓN DE LA REDACCIÓN FINAL CON EL FONDO DE REVISIÓN INCORPORADO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272

- **When / result:** 2022-03-08; congreso
- Meaning: **A favor** = to pass 5272 (Ley para la Protección de la Vida y la Familia) as a whole; **En contra** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** A favor +2 (Voted A favor on 5272 (Ley para la Protección de la Vida y la Familia): for passing it, with CitizenGO's position.); En contra -2 (Voted En contra on 5272 (Ley para la Protección de la Vida y la Familia): against passing it, against CitizenGO's position.)
- **Reasoning:** Area 1 (abortion), 5 (sex-based rights), 6 (parental rights and education), 9 (marriage and family). Bill direction on file for 5272 (a draft): passing it is WITH us -- Ley para la Protección de la Vida y la Familia. Registered 2017; passed third debate and final wording on 8 March 2022 as Decreto 18-2022 (votes gt-34598 to gt-34613, session 41013); shelved on 15 Mar. This vote is a vote on the whole text or the motion itself, so A favor is with us.
- **Auto-check:** left for a person: not placeable (no recorded tally)

### [ ] `gt-34598` APROBACIÓN EN TERCER DEBATE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272

- **When / result:** 2022-03-08; congreso
- Meaning: **A favor** = to pass 5272 (Ley para la Protección de la Vida y la Familia) as a whole; **En contra** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** A favor +2 (Voted A favor on 5272 (Ley para la Protección de la Vida y la Familia): for passing it, with CitizenGO's position.); En contra -2 (Voted En contra on 5272 (Ley para la Protección de la Vida y la Familia): against passing it, against CitizenGO's position.)
- **Reasoning:** Area 1 (abortion), 5 (sex-based rights), 6 (parental rights and education), 9 (marriage and family). Bill direction on file for 5272 (a draft): passing it is WITH us -- Ley para la Protección de la Vida y la Familia. Registered 2017; passed third debate and final wording on 8 March 2022 as Decreto 18-2022 (votes gt-34598 to gt-34613, session 41013); shelved on 15 Mar. This vote is a vote on the whole text or the motion itself, so A favor is with us.
- **Auto-check:** left for a person: not placeable (no recorded tally)

## Needs reading (no box: write the values first)

- `gt-49419` 2025-08-12 APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 6607 [other]: The kind of vote could not be read from its wording ('APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 6607'): read the question put, then write yea/nay.
- `gt-49418` 2025-08-12 APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 4 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INI [amendment]: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 4 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE'): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = replacing article 4 of bill 6607, the Day of the Bible bill, in full with the amendment's new wording; **En contra** = keeping article 4 of bill 6607 as originally drafted, rather than the replacement wording. _(read by the free session judge)_
- `gt-49417` 2025-08-12 APROBACIÓN DEL TÍTULO I QUE CONTIENE LOS CAPÍTULOS I Y II Y LOS ARTÍCULOS DEL 1 AL 4 INCLUSIVE CON LA ENMIENDA [amendment]: An amendment, an article or one point ('APROBACIÓN DEL TÍTULO I QUE CONTIENE LOS CAPÍTULOS I Y II Y LOS ARTÍCULOS DEL 1 AL 4 INCLUSIVE CON LA ENMIENDA INCORPORA'): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = approving Title I and articles 1 to 4 of bill 6607, the Day of the Bible bill, with its incorporated amendment; **En contra** = rejecting Title I and articles 1 to 4 of bill 6607, the Day of the Bible bill, with the amendment included. _(read by the free session judge)_
- `gt-49416` 2025-08-12 APROBACIÓN EN ÚNICO DEBATE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA 6607 [other]: The kind of vote could not be read from its wording ('APROBACIÓN EN ÚNICO DEBATE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA 6607'): read the question put, then write yea/nay.
- `gt-49415` 2025-08-12 APROBACIÓN DE MOCIÓN PRIVILEGIADA DISPENSA DE DICTÁMEN Y URGENCIA NACIONAL 6607 [other]: The kind of vote could not be read from its wording ('APROBACIÓN DE MOCIÓN PRIVILEGIADA DISPENSA DE DICTÁMEN Y URGENCIA NACIONAL 6607'): read the question put, then write yea/nay.
- `gt-34612` 2022-03-08 APROBACIÓN DE FONDO DE REVISIÓN DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272 [other]: The kind of vote could not be read from its wording ('APROBACIÓN DE FONDO DE REVISIÓN DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272'): read the question put, then write yea/nay.
- `gt-34611` 2022-03-08 APROBACIÓN DE MOCIÓN DE REVISIÓN 5272 [other]: The kind of vote could not be read from its wording ('APROBACIÓN DE MOCIÓN DE REVISIÓN 5272'): read the question put, then write yea/nay.
- `gt-34610` 2022-03-08 APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 15 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA I [amendment]: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 15 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA '): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = to adopt the amendment or part put to the vote (“APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 15 DEL…”) on 5272 (Ley para la Protección de la Vida y la Familia); **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `gt-34609` 2022-03-08 APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 14 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA IN [amendment]: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 14 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA D'): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = to adopt the amendment or part put to the vote (“APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 14 DEL…”) on 5272 (Ley para la Protección de la Vida y la Familia); **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `gt-34607` 2022-03-08 APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272 [other]: The kind of vote could not be read from its wording ('APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 5272'): read the question put, then write yea/nay.
- `gt-34606` 2022-03-08 APROBACIÓN DEL CAPÍTULO III QUE CONTIENE LOS ARTÍCULOS DEL 14 AL 21 INCLUSIVE CON LAS ENMIENDAS INCORPORADAS D [amendment]: An amendment, an article or one point ('APROBACIÓN DEL CAPÍTULO III QUE CONTIENE LOS ARTÍCULOS DEL 14 AL 21 INCLUSIVE CON LAS ENMIENDAS INCORPORADAS DEL PROYECT'): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = to adopt the amendment or part put to the vote (“APROBACIÓN DEL CAPÍTULO III QUE CONTIENE LOS ARTÍCULOS DEL 14 AL 21…”) on 5272 (Ley para la Protección de la Vida y la Familia); **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `gt-34605` 2022-03-08 APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 19 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA I [amendment]: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 19 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA '): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = to adopt the amendment or part put to the vote (“APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 19 DEL…”) on 5272 (Ley para la Protección de la Vida y la Familia); **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `gt-34604` 2022-03-08 APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 18 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA I [amendment]: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 18 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA '): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = to adopt the amendment or part put to the vote (“APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 18 DEL…”) on 5272 (Ley para la Protección de la Vida y la Familia); **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `gt-34603` 2022-03-08 APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 15 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA I [amendment]: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 15 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA '): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = to adopt the amendment or part put to the vote (“APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 15 DEL…”) on 5272 (Ley para la Protección de la Vida y la Familia); **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `gt-34602` 2022-03-08 APROBACIÓN DEL CAPÍTULO II QUE CONTIENE LOS ARTÍCULOS DEL 3 AL 13 INCLUSIVE CON LAS ENMIENDAS INCORPORADAS DEL [amendment]: An amendment, an article or one point ('APROBACIÓN DEL CAPÍTULO II QUE CONTIENE LOS ARTÍCULOS DEL 3 AL 13 INCLUSIVE CON LAS ENMIENDAS INCORPORADAS DEL PROYECTO '): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = to adopt the amendment or part put to the vote (“APROBACIÓN DEL CAPÍTULO II QUE CONTIENE LOS ARTÍCULOS DEL 3 AL 13…”) on 5272 (Ley para la Protección de la Vida y la Familia); **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `gt-34601` 2022-03-08 APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 12 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA I [amendment]: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 12 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA '): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = to adopt the amendment or part put to the vote (“APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 12 DEL…”) on 5272 (Ley para la Protección de la Vida y la Familia); **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `gt-34600` 2022-03-08 APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 10 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA I [amendment]: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 10 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA '): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = to adopt the amendment or part put to the vote (“APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN PARCIAL AL ARTÍCULO 10 DEL…”) on 5272 (Ley para la Protección de la Vida y la Familia); **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `gt-34599` 2022-03-08 APROBACIÓN DEL CAPÍTULO I QUE CONTIENE LOS ARTÍCULOS DEL 1 AL 2 INCLUSIVE DEL PROYECTO DE DECRETO QUE DISPONE  [other]: The kind of vote could not be read from its wording ('APROBACIÓN DEL CAPÍTULO I QUE CONTIENE LOS ARTÍCULOS DEL 1 AL 2 INCLUSIVE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA'): read the question put, then write yea/nay.
- `gt-9271` 2018-02-20 APROBACIÓN DE MOCIÓN PRIVILEGIADA (RETIRO DE DISCUSIÓN DE LA INICIATIVA 5272) [other]: The kind of vote could not be read from its wording ('APROBACIÓN DE MOCIÓN PRIVILEGIADA (RETIRO DE DISCUSIÓN DE LA INICIATIVA 5272)'): read the question put, then write yea/nay.

## Confirmed

### [x] `gt-49420` APROBACIÓN DE LA REDACCIÓN FINAL DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 6607

- A favor +2 / En contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass 6607 (Day of the Bible, first Saturday of August (plenary 12 August 2025; voted on in the X legislature)) as a whole; **En contra** = against passing it. _(by rule, from the vote's wording and the bill)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `gt-8628` 2017-10-10 APROBACIÓN DE PROYECTO DE ACUERDO (RECONOCIMIENTO EMIGRANTES GUATEMALTECOS)

## Bill directions on file (inputs to the drafts; they place nobody)

- `5272` with: Ley para la Protección de la Vida y la Familia. Registered 2017; passed third debate and final wording on 8 March 2022 as Decreto 18-2022 (votes gt-34598 to gt-34613, session 41013); shelved on 15 Mar (draft)
- `5395` against: Ley de Identidad de Género (gender self-identification). Opposed by the 2022 marches for life and the family. Reported number; confirm against the Congreso's own record. (draft)
- `5376` against: Protección integral, acceso a la justicia y reparación para niñas y adolescentes víctimas de violencia sexual; contested as opening abortion access for minors. Reported number; confirm against the Con (confirmed)
- `6607` with: Day of the Bible, first Saturday of August (plenary 12 August 2025; voted on in the X legislature). (draft)
- `6278` with: Reform of Decreto 9-2022, which declares 9 March the Día por la Vida y la Familia (plenary 6 September 2023). The listing truncates the summary; the day's name is inferred, confirm. (draft)

