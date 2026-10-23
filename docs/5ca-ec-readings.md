# Ecuador 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for ec in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc ec --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc ec --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/ec_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 0 procedural (evidence only), 2 need reading, 0 confirmed (0 automatically). 6 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Needs reading (no box: write the values first)

- `ec-1005089` 2026-10-20 Conocer y resolver respecto del Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley [other]: The kind of vote could not be read from its wording ('Conocer y resolver respecto del Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica '): read the question put, then write yea/nay.
  - Meaning: **Sí** = to approve the text “Conocer y resolver respecto del Informe para Segundo Debate del Proyecto de Ley Orgánica…” at its second debate (the Assembly's final vote); **No** = against approving it. _(by rule, from the vote's wording and the bill)_
- `ec-1004205` 2025-12-09 Conocer el Informe para Primer Debate del Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica contra la tr [other]: The kind of vote could not be read from its wording ('Conocer el Informe para Primer Debate del Proyecto de Ley Orgánica Reformatoria a la Ley Orgánica contra la trata de per'): read the question put, then write yea/nay.

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `ec-1004767` 2026-06-23 Conocer el Informe del Proceso de Fiscalización sobre las actuaciones institucionales y administrativas relaci
- `ec-1004126` 2025-10-28 Proyecto de Resolución para reconocer y destacar la reducción, entre los años 2023 y 2025, de más del 90% de l
- `ec-1004116` 2025-10-22 Conocer y resolver respecto del Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley
- `ec-1004115` 2025-10-22 Conocer y resolver respecto del Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley
- `ec-1004055` 2025-09-10 Conocer y resolver respecto del Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley
- `ec-1004054` 2025-09-10 Conocer y resolver respecto del Informe para Segundo Debate del Proyecto de Ley Orgánica Reformatoria a la Ley

## Bill directions on file (inputs to the drafts; they place nobody)

- `ec-1002666` against: IVE en caso de violación, second debate, 17 February 2022: the approving motion (Moreira), 75-41-14 (draft)
- `ec-1002667` with: IVE en caso de violación, 17 February 2022: reconsideration of the approval, defeated 41-78-11 (draft)
- `ec-1003822` against: Bill to register the deaths of 'concebidos no nacidos', first debate, 28 April 2025: the committee's motion to archive it (draft)

