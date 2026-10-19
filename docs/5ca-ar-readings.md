# Argentina 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for ar in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc ar --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc ar --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/ar_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 2 proposed, 0 procedural (evidence only), 0 need reading, 0 confirmed (0 automatically).

## Proposed readings

### [ ] `sen-acta-2486` EN GENERAL Y EN PARTICULAR: Modificación del Código Penal de la Nación sobre la sustracción y/o comercialización de menores de edad.

- **When / result:** 2024-08-22; Senado; AFIRMATIVO; Afirmativo 67, Negativo 0
- **On:** Modificación del Código Penal de la Nación sobre la sustracción y/o comercialización de menores de edad.
- **Lobbies:** Afirmativo: JUSTICIALISTA 14, UCR - UNIÓN CÍVICA RADICAL 12, LA LIBERTAD AVANZA 9, UNIDAD CIUDADANA 5, FRENTE NACIONAL Y POPULAR 4, FRENTE PRO 4, CONVICCIÓN FEDERAL 3, SIN ESPECIFICAR 2, JUSTICIA SOCIAL FEDERAL 2, MOVIMIENTO POR MISIONES 2, MOVERE SANTA CRUZ 2, CAMBIO FEDERAL 1, MOVIMIENTO NEUQUINO 1, PROVINCIAS UNIDAS 1, ? 1, UNIDAD FEDERAL 1, DESPIERTA CHUBUT 1, INDEPENDENCIA 1, JUNTOS SOMOS RÍO
- Meaning: **Afirmativo** = to approve the text “Modificación del Código Penal de la Nación sobre la sustracción y/o comercialización de…” in general and in its articles, in one vote; **Negativo** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Afirmativo +2 (Voted Afirmativo on sen-acta-2486 (Amends Argentina's Penal Code on the abduction and sale of minors, strengthening child pro): for passing it, with CitizenGO's position.); Negativo -2 (Voted Negativo on sen-acta-2486 (Amends Argentina's Penal Code on the abduction and sale of minors, strengthening child pro): against passing it, against CitizenGO's position.)
- **Reasoning:** Area 12 (prostitution and trafficking). Bill direction on file for sen-acta-2486 (CONFIRMED): passing it is WITH us -- Amends Argentina's Penal Code on the abduction and sale of minors, strengthening child protection and anti-trafficking law that CitizenGO supports. This vote is a vote on the whole text or the motion itself, so Afirmativo is with us.
- **Auto-check:** left for a person: not placeable (unanimous (Afirmativo 67, Negativo 0): it tells nobody apart)

### [ ] `sen-acta-2480` EN GENERAL: Modificación del art. 139 del Código Penal tipificando la sustracción y/o comercialización de menores de edad.

- **When / result:** 2024-07-04; Senado; AFIRMATIVO; Afirmativo 63, Negativo 0
- **On:** Modificación del art. 139 del Código Penal tipificando la sustracción y/o comercialización de menores de edad.
- **Lobbies:** Afirmativo: UCR - UNIÓN CÍVICA RADICAL 13, JUSTICIALISTA 10, LA LIBERTAD AVANZA 9, UNIDAD CIUDADANA 5, FRENTE PRO 5, FRENTE NACIONAL Y POPULAR 3, CONVICCIÓN FEDERAL 3, PROVINCIAS UNIDAS 2, JUSTICIA SOCIAL FEDERAL 2, MOVIMIENTO POR MISIONES 2, MOVERE SANTA CRUZ 2, CAMBIO FEDERAL 1, MOVIMIENTO NEUQUINO 1, ? 1, DESPIERTA CHUBUT 1, INDEPENDENCIA 1, JUNTOS SOMOS RÍO NEGRO 1, SIN ESPECIFICAR 1
- Meaning: **Afirmativo** = to adopt the amendment or part put to the vote (“EN GENERAL: Modificación del art. 139 del Código Penal tipificando la…”) on the text “Modificación del art. 139 del Código Penal tipificando la sustracción y/o…”; **Negativo** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Afirmativo +2 (Voted Afirmativo on amendment sen-acta-2480 (Bill raises penalties for receiving, handing over, facilitating or brokering the sale or t): for adopting it, with CitizenGO's position.); Negativo -2 (Voted Negativo on amendment sen-acta-2480 (Bill raises penalties for receiving, handing over, facilitating or brokering the sale or t): for rejecting it, against CitizenGO's position.)
- **Reasoning:** Area 12 (prostitution and trafficking). Amendment reading on file: adopting it is WITH us -- Bill raises penalties for receiving, handing over, facilitating or brokering the sale or trafficking of minors, with aggravation for officials; anti-trafficking and child protection. A Afirmativo here adopts it, so Afirmativo is with us.
- **Amendment reading:** adopting it is with CitizenGO (Bill raises penalties for receiving, handing over, facilitating or brokering the sale or trafficking of minors, with aggravation for officials; anti-trafficking and child protection.); text read: https://aldiaargentina.microjuris.com/wp-content/uploads/2024/07/proyecto-sustraccion-comercializacion-menores.pdf
- **Auto-check:** left for a person: not placeable (unanimous (Afirmativo 63, Negativo 0): it tells nobody apart)

## Bill directions on file (inputs to the drafts; they place nobody)

- `dip/4139-D-2026` with: Beneplácito for Argentina's adherence to the Geneva Consensus Declaration on women's health and strengthening the family. Five other expedientes (4036, 4188, 4290, 4644, 4645-D-2026) repudiate the sam (draft)
- `dip/2721-D-2026` against: Regulación de la eutanasia y la asistencia médica para morir: a euthanasia bill. (draft)
- `dip/2907-D-2026` against: Régimen legal de asistencia para terminar con la propia vida, amending the patients' rights law 26.529 and the Penal Code: a second assisted-dying bill. (draft)
- `dip/4772-D-2026` against: Declaración welcoming an ecumenical group's statement against 'terapias de conversión'. (draft)
- `dip/4948-D-2026` with: A national framework prohibiting establishments of sexual exploitation in federal jurisdiction (the abolitionist position). (draft)
- `dip/3116-D-2026` against: Institutes 2 June as the national day of 'personas trabajadoras sexuales' (the sex-work-as-work position). (draft)
- `dip/3943-D-2026` with: Penal Code: the buying and selling of children as an autonomous offence and as a form of trafficking. (draft)
- `sen-acta-2486` with: Amends Argentina's Penal Code on the abduction and sale of minors, strengthening child protection and anti-trafficking law that CitizenGO supports. (confirmed)

