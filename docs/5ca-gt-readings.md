# Guatemala 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person. Party is the member's current bloc (GT4, X6).

**To amend any reading** (a signer for gt in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc gt --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc gt --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/gt_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 0 procedural (evidence only), 5 need reading, 1 confirmed (1 automatically).

## Needs reading (no box: write the values first)

- `gt-49419` 2025-08-12 APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 6607 [other]: The kind of vote could not be read from its wording ('APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 6607'): read the question put, then write yea/nay.
- `gt-49418` 2025-08-12 APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 4 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INI [amendment]: An amendment, an article or one point ('APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 4 DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE'): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = to adopt the amendment or part put to the vote (“APROBACIÓN DE ENMIENDA POR SUSTITUCIÓN TOTAL DEL ARTÍCULO 4 DEL…”) on 6607 (Day of the Bible, first Saturday of August (plenary 12 August 2025; voted on in the X legislature)); **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `gt-49417` 2025-08-12 APROBACIÓN DEL TÍTULO I QUE CONTIENE LOS CAPÍTULOS I Y II Y LOS ARTÍCULOS DEL 1 AL 4 INCLUSIVE CON LA ENMIENDA [amendment]: An amendment, an article or one point ('APROBACIÓN DEL TÍTULO I QUE CONTIENE LOS CAPÍTULOS I Y II Y LOS ARTÍCULOS DEL 1 AL 4 INCLUSIVE CON LA ENMIENDA INCORPORA'): which side is ours depends on its text, which the store 
  - Meaning: **A favor** = to adopt the amendment or part put to the vote (“APROBACIÓN DEL TÍTULO I QUE CONTIENE LOS CAPÍTULOS I Y II Y LOS…”) on 6607 (Day of the Bible, first Saturday of August (plenary 12 August 2025; voted on in the X legislature)); **En contra** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `gt-49416` 2025-08-12 APROBACIÓN EN ÚNICO DEBATE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA 6607 [other]: The kind of vote could not be read from its wording ('APROBACIÓN EN ÚNICO DEBATE DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA 6607'): read the question put, then write yea/nay.
- `gt-49415` 2025-08-12 APROBACIÓN DE MOCIÓN PRIVILEGIADA DISPENSA DE DICTÁMEN Y URGENCIA NACIONAL 6607 [other]: The kind of vote could not be read from its wording ('APROBACIÓN DE MOCIÓN PRIVILEGIADA DISPENSA DE DICTÁMEN Y URGENCIA NACIONAL 6607'): read the question put, then write yea/nay.

## Confirmed

### [x] `gt-49420` APROBACIÓN DE LA REDACCIÓN FINAL DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 6607

- A favor +2 / En contra -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **A favor** = to pass 6607 (Day of the Bible, first Saturday of August (plenary 12 August 2025; voted on in the X legislature)) as a whole; **En contra** = against passing it. _(by rule, from the vote's wording and the bill)_

## Bill directions on file (inputs to the drafts; they place nobody)

- `5272` with: Ley para la Protección de la Vida y la Familia. Registered 2017; passed third debate and final wording on 8 March 2022 as Decreto 18-2022 (votes gt-34598 to gt-34613, session 41013); shelved on 15 Mar (draft)
- `5395` against: Ley de Identidad de Género (gender self-identification). Opposed by the 2022 marches for life and the family. Reported number; confirm against the Congreso's own record. (draft)
- `5376` against: Protección integral, acceso a la justicia y reparación para niñas y adolescentes víctimas de violencia sexual; contested as opening abortion access for minors. Reported number; confirm against the Con (confirmed)
- `6607` with: Day of the Bible, first Saturday of August (plenary 12 August 2025; voted on in the X legislature). (draft)
- `6278` with: Reform of Decreto 9-2022, which declares 9 March the Día por la Vida y la Familia (plenary 6 September 2023). The listing truncates the summary; the day's name is inferred, confirm. (draft)

