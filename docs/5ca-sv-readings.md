# El Salvador 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for sv in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc sv --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc sv --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/sv_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 0 procedural (evidence only), 0 need reading, 0 confirmed (0 automatically). 6 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `sv-34ACD6CB-9C7B-48A9-8A68-43D4635891C3` 2026-08-14 COMISION DE SALVADOREÑOS EN EL EXTERIOR, LEGISLACION Y GOBIERNO DICTAMEN #75 FAVORABLE: a la iniciativa del pr
- `sv-028B4C53-8D42-4D81-93A5-FCB161430083` 2026-08-14 COMISION DE SALVADOREÑOS EN EL EXTERIOR, LEGISLACION Y GOBIERNO DICTAMEN #74 FAVORABLE: a la iniciativa del pr
- `sv-D85C342E-AB6A-4A8B-841C-B58CFEDE413C` 2026-07-22 COMISION DE SALVADOREÑOS EN EL EXTERIOR LEGISLACION Y GOB DICTAMEN #72 FAVORABLE: a la iniciativa del presiden
- `sv-85F4BF17-4ECD-4B0B-80BC-4A7D1A030355` 2026-03-17 COMISION DE SALVADOREÑOS EN EL EXTERIOR LEGISLACION Y GOBIERNO DICTAMEN #60 FAVORABL: a la iniciativa del pres
- `sv-29B8C15D-EAD1-48B7-AEB7-1C45A9C674FF` 2025-08-07 COMISION DE SALVADOREÑOS EN EL EXTERIOR LEGISLACION Y GOBIERNO DICTAMEN #43 FAVORABLE: a la iniciativa del pre
- `sv-5D7E3577-8DA9-47FC-8D77-8B121E0B32FE` 2024-11-05 COMISION DE SALVADOREÑOS EN EL EXTERIOR DICTAMEN #16 FAVORABLE: a la iniciativa del vicepresidente de la Repúb

