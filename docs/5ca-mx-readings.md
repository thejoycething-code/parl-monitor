# Mexico 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for mx in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc mx --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc mx --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/mx_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 1 proposed, 0 procedural (evidence only), 5 need reading, 0 confirmed (0 automatically). 3 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Proposed readings

### [ ] `dip-66-234` DECRETO POR EL QUE SE ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE TURISMO, EN MATERIA DE TRATA DE PERSONAS (EN LO GENERAL Y EN LO PARTICULAR)

- **When / result:** 2026-03-03; Cámara de Diputados; A favor 463, En contra 0
- **Lobbies:** A favor: MORENA 233, PAN 67, PVEM 59, PT 42, PRI 34, MC 27, IND 1
- Meaning: **A favor** = to approve 66/1952 (Adds provisions to the General Tourism Law on human trafficking, strengthening anti-trafficking measures in…) in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** A favor +2 (Voted A favor on 66/1952 (Adds provisions to the General Tourism Law on human trafficking, strengthening anti-traffi): for passing it, with CitizenGO's position.); En contra -2 (Voted En contra on 66/1952 (Adds provisions to the General Tourism Law on human trafficking, strengthening anti-traffi): against passing it, against CitizenGO's position.)
- **Reasoning:** Area 12 (prostitution and trafficking). Bill direction on file for 66/1952 (CONFIRMED): passing it is WITH us -- Adds provisions to the General Tourism Law on human trafficking, strengthening anti-trafficking measures in the tourism sector. This vote is a vote on the whole text or the motion itself, so A favor is with us.
- **Auto-check:** left for a person: not placeable (unanimous (A favor 463, En contra 0): it tells nobody apart)

## Needs reading (no box: write the values first)

- `dip-66-316` 2026-10-20 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA PREVENIR, SANCIONAR Y [final]: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA PREVENIR, S
  - Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- `dip-66-283` 2026-04-29 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN LOS ARTÍCULOS 199 OCTIES Y 199 NONIES DEL CÓDIGO PENAL FEDERAL Y 16 [final]: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'DECRETO POR EL QUE SE REFORMAN Y ADICIONAN LOS ARTÍCULOS 199 OCTIES Y 199 NONIES DEL CÓDIGO PENAL FE
  - Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN LOS ARTÍCULOS 199 OCTIES Y 199 NONIES DEL…” in general (its broad terms, before the articles); **En contra** = against approving it in general. _(by rule, from the vote's wording and the bill)_
- `dip-66-280` 2026-04-29 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE LOS DERECHOS DE NIÑAS,  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 66/1483, 66/2154, 66/2201, 66/2325, 66/2373, 66/2374, 66/2480, 66/2854, 66/3023, 66/3324, 66/4155, 66/4421, 66/4448, 66/4555, 66/4668, 6
  - Meaning: **A favor** = to approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL DE…” in general and in its articles, in one vote; **En contra** = against approving it. _(by rule, from the vote's wording and the bill)_
- `dip-66-200` 2025-12-02 DECRETO POR EL QUE SE REFORMAN, ADICIONAN Y DEROGAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA LA IGUALDAD  [other]: The kind of vote could not be read from its wording ('DECRETO POR EL QUE SE REFORMAN, ADICIONAN Y DEROGAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA LA IGUALDAD ENTRE MUJE'): read the question put, then write yea/nay.
- `dip-66-199` 2025-12-02 DECRETO POR EL QUE SE REFORMAN, ADICIONAN Y DEROGAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA LA IGUALDAD  [other]: The kind of vote could not be read from its wording ('DECRETO POR EL QUE SE REFORMAN, ADICIONAN Y DEROGAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA LA IGUALDAD ENTRE MUJE'): read the question put, then write yea/nay.

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `dip-66-299` 2026-09-22 DECRETO POR EL QUE REFORMAN Y ADICIONAN LOS ARTÍCULOS 82, 116 Y 122 DE LA CONSTITUCIÓN POLÍTICA DE LOS ESTADOS
- `dip-66-298` 2026-09-22 DECRETO POR EL QUE REFORMAN Y ADICIONAN LOS ARTÍCULOS 82, 116 Y 122 DE LA CONSTITUCIÓN POLÍTICA DE LOS ESTADOS
- `dip-66-281` 2026-04-29 DECRETO POR EL QUE SE REFORMAN Y ADICIONAN LOS ARTÍCULOS 18 Y 52 DE LA LEY DE MIGRACIÓN (EN LO GENERAL Y EN LO

## Bill directions on file (inputs to the drafts; they place nobody)

- `66/62` against: Código Penal Federal, the crime of abortion: reform and repeal (Morena, Benítez Tiburcio). Justice committee, extension granted. (draft)
- `66/226` against: 'Salud reproductiva y aborto seguro': Ley General de Salud and Código Penal Federal (Movimiento Ciudadano group). (draft)
- `66/1130` against: Interrupción legal del embarazo: Código Penal Federal articles 329, 332 and a new 331 Bis (PT, Lilia Aguilar Gil). (draft)
- `66/1244` against: Interrupción legal del embarazo: Código Penal Federal articles 329 and 330 (PT, Rojo Pimentel). (draft)
- `66/1956` against: Decriminalisation of abortion in the Código Penal Federal and the Ley General de Salud (Morena, Ealy Díaz). (draft)
- `66/1955` against: Constitutional 'right to decide' on reproduction, article 4 (Morena, Ealy Díaz); companion of 66/1956. (draft)
- `66/774` with: Conscientious objection for health professionals, Ley General de Salud (PAN, Ramírez Barba): the positive flank. (draft)
- `66/6709` against: Decriminalisation and regulation of euthanasia, Ley General de Salud and Código Penal Federal (Morena, García Hernández). (draft)
- `66/3543` against: 'Muerte asistida', Ley General de Salud and Código Penal Federal (Morena, Jiménez Vásquez). (draft)
- `66/7722` against: Maternidad subrogada: new article 67 Bis of the Ley General de Salud (PVEM, Carrillo Soberanis). (draft)
- `66/7629` with: Prohibition of gestación subrogada, framed through the trafficking law (PT, Merino Escamilla): the abolitionist side. (draft)
- `66/1952` with: Adds provisions to the General Tourism Law on human trafficking, strengthening anti-trafficking measures in the tourism sector. (confirmed)

