# Argentina 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for ar in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc ar --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc ar --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/ar_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 0 procedural (evidence only), 0 need reading, 2 confirmed (0 automatically).

## Confirmed

### [x] `sen-acta-2486` EN GENERAL Y EN PARTICULAR: Modificación del Código Penal de la Nación sobre la sustracción y/o comercialización de menores de edad.

- Afirmativo +2 / Negativo -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Afirmativo** = to approve the text “Modificación del Código Penal de la Nación sobre la sustracción y/o comercialización de…” in general and in its articles, in one vote; **Negativo** = against approving it. _(by rule, from the vote's wording and the bill)_

### [x] `sen-acta-2480` EN GENERAL: Modificación del art. 139 del Código Penal tipificando la sustracción y/o comercialización de menores de edad.

- Afirmativo +2 / Negativo -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“EN GENERAL: Modificación del art. 139 del Código Penal tipificando la…”) on the text “Modificación del art. 139 del Código Penal tipificando la sustracción y/o…”; **Negativo** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

## Bill directions on file (inputs to the drafts; they place nobody)

- `dip/4139-D-2026` with: Beneplácito for Argentina's adherence to the Geneva Consensus Declaration on women's health and strengthening the family. Five other expedientes (4036, 4188, 4290, 4644, 4645-D-2026) repudiate the sam (draft)
- `dip/2721-D-2026` against: Regulación de la eutanasia y la asistencia médica para morir: a euthanasia bill. (draft)
- `dip/2907-D-2026` against: Régimen legal de asistencia para terminar con la propia vida, amending the patients' rights law 26.529 and the Penal Code: a second assisted-dying bill. (draft)
- `dip/4772-D-2026` against: Declaración welcoming an ecumenical group's statement against 'terapias de conversión'. (draft)
- `dip/4948-D-2026` with: A national framework prohibiting establishments of sexual exploitation in federal jurisdiction (the abolitionist position). (draft)
- `dip/3116-D-2026` against: Institutes 2 June as the national day of 'personas trabajadoras sexuales' (the sex-work-as-work position). (draft)
- `dip/3943-D-2026` with: Penal Code: the buying and selling of children as an autonomous offence and as a form of trafficking. (draft)
- `sen-acta-2486` with: Amends Argentina's Penal Code on the abduction and sale of minors, strengthening child protection and anti-trafficking law that CitizenGO supports. (confirmed)

