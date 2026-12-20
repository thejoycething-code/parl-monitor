# Uruguay 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person. Few named roll calls are held (most votes are announced as totals): members are placed mostly from their own words (drafts).

**To amend any reading** (a signer for uy in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc uy --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc uy --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/uy_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 0 procedural (evidence only), 1 need reading, 0 confirmed (0 automatically).

## Needs reading (no box: write the values first)

- `uy-rep-4422-1` 2022-10-05 Eutanasia. (Regulación): Si no se hace uso de la palabra, se va a votar si se pasa a la discusión particular. [other]: The kind of vote could not be read from its wording ('Eutanasia. (Regulación): Si no se hace uso de la palabra, se va a votar si se pasa a la discusión particular.'): read the question put, then write yea/nay.

