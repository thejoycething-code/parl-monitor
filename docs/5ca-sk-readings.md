# Slovakia 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for sk in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc sk --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc sk --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/sk_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 15 procedural (evidence only), 115 need reading, 43 confirmed (14 automatically). 15 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Procedural (evidence only once confirmed)

### [ ] `50483` Návrh poslancov Národnej rady Slovenskej republiky Anny ANDREJUVOVEJ, Jozefa LUKÁČA a Richarda VAŠEČKU na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 370/2

- 2023-06-15; Procedural (Návrh poslancov Národnej rady Slovenskej republiky Anny ANDREJUVOVEJ, Jozefa LUKÁČA a Richarda VAŠEČKU na vydanie zákona): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to agree the procedural motion (“Návrh poslancov Národnej rady Slovenskej republiky Anny…”) on the text “Návrh poslancov Národnej rady Slovenskej republiky Anny ANDREJUVOVEJ, Jozefa LUKÁČA a…”: the handling, not the substance; **Proti** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `48819` Návrh poslankyne Národnej rady Slovenskej republiky Kataríny HATRÁKOVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a d

- 2022-11-08; Procedural (Návrh poslankyne Národnej rady Slovenskej republiky Kataríny HATRÁKOVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to agree the procedural motion (“Návrh poslankyne Národnej rady Slovenskej republiky…”) on the text “Návrh poslankyne Národnej rady Slovenskej republiky Kataríny HATRÁKOVEJ na vydanie…”: the handling, not the substance; **Proti** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `39448` Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 201/2008 Z. z. o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o rodine a o zmene a dopl

- 2017-11-28; Procedural (Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 201/2008 Z. z. o náhradnom výživnom a o zmene a doplnení zákona č.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to agree the procedural motion (“Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č.…”) on the text “Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 201/2008 Z. z. o náhradnom výživnom…”: the handling, not the substance; **Proti** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `38073` Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobode náboženskej viery a postav

- 2016-11-30; Procedural (Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 308/1991 ): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to move the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa…” straight to third reading; **Proti** = against moving straight to third reading. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `38071` Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobode náboženskej viery a postav

- 2016-11-30; Procedural (Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 308/1991 ): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to speed up the handling of the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa…” (urgency or a shorter deadline); **Proti** = against speeding it up. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `37871` Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobode náboženskej viery a postav

- 2016-10-26; Procedural (Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 308/1991 ): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to agree the procedural motion (“Návrh skupiny poslancov Národnej rady Slovenskej republiky…”) on the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa…”: the handling, not the substance; **Proti** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `36023` tlač 1501Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v znení neskorších predpisov a kto

- 2015-06-26; Procedural (tlač 1501Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zá): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to move the text “Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a…” straight to third reading; **Proti** = against moving straight to third reading. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `35685` Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v znení neskorších predpisov a ktorým sa me

- 2015-05-06; Procedural (Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v z): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to agree the procedural motion (“Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č.…”) on the text “Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a…”: the handling, not the substance; **Proti** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `26855` Návrh poslancov Národnej rady Slovenskej republiky Martina Kuruca a Juraja Lišku na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine v zn

- 2010-04-27; Procedural (Návrh poslancov Národnej rady Slovenskej republiky Martina Kuruca a Juraja Lišku na vydanie zákona, ktorým sa mení a dop): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to move the text “Návrh poslancov Národnej rady Slovenskej republiky Martina KURUCA a Juraja LIŠKU na…” straight to third reading; **Proti** = against moving straight to third reading. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `26727` Návrh poslancov Národnej rady Slovenskej republiky Martina Kuruca a Juraja Lišku na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine v zn

- 2010-03-09; Procedural (Návrh poslancov Národnej rady Slovenskej republiky Martina Kuruca a Juraja Lišku na vydanie zákona, ktorým sa mení a dop): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to agree the procedural motion (“Návrh poslancov Národnej rady Slovenskej republiky Martina…”) on the text “Návrh poslancov Národnej rady Slovenskej republiky Martina KURUCA a Juraja LIŠKU na…”: the handling, not the substance; **Proti** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `22850` Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v znení nálezu Ústavného 

- 2008-05-15; Procedural (Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o rodine a o zmene a doplnení niek): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to move the text “Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o…” straight to third reading; **Proti** = against moving straight to third reading. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `22591` Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v znení nálezu Ústavného 

- 2008-03-28; Procedural (Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o rodine a o zmene a doplnení niek): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to agree the procedural motion (“Vládny návrh zákona o náhradnom výživnom a o zmene a…”) on the text “Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o…”: the handling, not the substance; **Proti** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `20715` Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobo

- 2007-03-29; Procedural (Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákona, ktorým sa men): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to move the text “Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej…” straight to third reading; **Proti** = against moving straight to third reading. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `20340` Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobo

- 2007-02-06; Procedural (Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákona, ktorým sa men): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to agree the procedural motion (“Návrh poslancov Národnej rady Slovenskej republiky Jána…”) on the text “Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej…”: the handling, not the substance; **Proti** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `20339` Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobo

- 2007-02-06; Procedural (Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákona, ktorým sa men): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = to agree the procedural motion (“Návrh poslancov Národnej rady Slovenskej republiky Jána…”) on the text “Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej…”: the handling, not the substance; **Proti** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `58530` 2026-11-11 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 301/2005 Z. z. Trestný poriadok v znení neskorších predp [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 9/1439: CitizenGO's position on 'Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 301/2005 Z. z. Trestný poriadok v znení neskoršíc
  - Meaning: **Za** = to pass 9/1439 (Government bill amending the Criminal Procedure Code (Trestný poriadok) and other acts, delivered 27 August…) as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `50560` 2023-06-15 Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona o životnom partnerstve a o zmene  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 8/1663: CitizenGO's position on 'Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona o životnom partnerstve a o
  - Meaning: **Za** = to pass the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona o životnom…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `50540` 2023-06-15 Nárh poslancov Národnej rady Slovenskej republiky Jany BITTÓ CIGÁNIKOVEJ, Jarmily HALGAŠOVEJ a Branislava GRÖH [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 8/1679: CitizenGO's position on 'Nárh poslancov Národnej rady Slovenskej republiky Jany BITTÓ CIGÁNIKOVEJ, Jarmily HALGAŠOVEJ a Branisla
  - Meaning: **Za** = to pass the text “Nárh poslancov Národnej rady Slovenskej republiky Jany BITTÓ CIGÁNIKOVEJ, Jarmily…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `50482` 2023-06-15 Návrh poslancov Národnej rady Slovenskej republiky Anny ANDREJUVOVEJ, Jozefa LUKÁČA a Richarda VAŠEČKU na vyda [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 8/1625: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Anny ANDREJUVOVEJ, Jozefa LUKÁČA a Richarda VAŠEČKU 
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Anny ANDREJUVOVEJ, Jozefa LUKÁČA a…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `49846` 2023-03-28 Návrh poslankýň Národnej rady Slovenskej republiky Anny ANDREJUVOVEJ a Anny ZÁBORSKEJ na prijatie uznesenia Ná [other]: The kind of vote could not be read from its wording ('Návrh poslankýň Národnej rady Slovenskej republiky Anny ANDREJUVOVEJ a Anny ZÁBORSKEJ na prijatie uznesenia Národnej rad'): read the question put, then write yea/nay.
- `49722` 2023-03-17 Návrh poslancov Národnej rady Slovenskej republiky Jána SZŐLLŐSA, Anny ZÁBORSKEJ, Vojtecha TÓTHA, Petra VONSA  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 8/1483: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Jána SZŐLLŐSA, Anny ZÁBORSKEJ, Vojtecha TÓTHA, Petra
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Jána SZŐLLŐSA, Anny ZÁBORSKEJ…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `49573` 2023-02-14 Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa mení a dopĺňa z [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 8/1369: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa mení a d
  - Meaning: **Za** = to pass the text “Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `48818` 2022-11-08 Návrh poslankyne Národnej rady Slovenskej republiky Kataríny HATRÁKOVEJ na vydanie zákona, ktorým sa mení a do [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 8/1230: CitizenGO's position on 'Návrh poslankyne Národnej rady Slovenskej republiky Kataríny HATRÁKOVEJ na vydanie zákona, ktorým sa me
  - Meaning: **Za** = to pass the text “Návrh poslankyne Národnej rady Slovenskej republiky Kataríny HATRÁKOVEJ na vydanie…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `48697` 2022-10-19 Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovenskej repu [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 8/1164: CitizenGO's position on 'Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovensk
  - Meaning: **Za** = to adopt the motion “Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej…”; **Proti** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `48666` 2022-10-18 Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovenskej repu [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 8/1281: CitizenGO's position on 'Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovensk
  - Meaning: **Za** = to adopt the motion “Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej…”; **Proti** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `48665` 2022-10-18 Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovenskej repu [amendment]: An amendment, an article or one point ('Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovenskej republiky k si'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt the amendment or part put to the vote (“Návrh skupiny poslancov Národnej rady Slovenskej republiky na…”) on the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej…”; **Proti** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `48664` 2022-10-18 Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovenskej repu [amendment]: An amendment, an article or one point ('Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovenskej republiky k si'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt the amendment or part put to the vote (“Návrh skupiny poslancov Národnej rady Slovenskej republiky na…”) on the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej…”; **Proti** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `48663` 2022-10-18 Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovenskej repu [amendment]: An amendment, an article or one point ('Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovenskej republiky k si'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt the amendment or part put to the vote (“Návrh skupiny poslancov Národnej rady Slovenskej republiky na…”) on the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej…”; **Proti** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `48542` 2022-10-04 Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona o životnom partnerstve a o  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 8/1124: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona o životnom partnerst
  - Meaning: **Za** = to pass the text “Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona o…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `47930` 2022-05-06 Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa mení a dopĺňa z [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 8/990: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa mení a do
  - Meaning: **Za** = to pass the text “Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `47928` 2022-05-06 Návrh poslancov Národnej rady Slovenskej republiky Rastislava SCHLOSÁRA a Magdalény SULANOVEJ na vydanie zákon [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 8/982: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Rastislava SCHLOSÁRA a Magdalény SULANOVEJ na vydanie
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Rastislava SCHLOSÁRA a Magdalény…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `47740` 2022-03-24 Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona, ktorým sa mení a dopĺňa zá [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for 8/935: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona, ktorým sa mení
  - Meaning: **Za** = to reject the text “Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona…” outright at this stage (a motion to reject); **Proti** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- `47554` 2022-03-16 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 627/2005 Z. z. o príspevkoch na podporu náhradnej staros [other]: The kind of vote could not be read from its wording ('Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 627/2005 Z. z. o príspevkoch na podporu náhradnej starostlivosti o'): read the question put, then write yea/nay.
- `47553` 2022-03-16 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 627/2005 Z. z. o príspevkoch na podporu náhradnej staros [other]: The kind of vote could not be read from its wording ('Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 627/2005 Z. z. o príspevkoch na podporu náhradnej starostlivosti o'): read the question put, then write yea/nay.
- `47552` 2022-03-16 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 627/2005 Z. z. o príspevkoch na podporu náhradnej staros [other]: The kind of vote could not be read from its wording ('Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 627/2005 Z. z. o príspevkoch na podporu náhradnej starostlivosti o'): read the question put, then write yea/nay.
- `47551` 2022-03-16 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 627/2005 Z. z. o príspevkoch na podporu náhradnej staros [other]: The kind of vote could not be read from its wording ('Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 627/2005 Z. z. o príspevkoch na podporu náhradnej starostlivosti o'): read the question put, then write yea/nay.
- `47269` 2022-02-02 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 627/2005 Z. z. o príspevkoch na podporu náhradnej staros [other]: The kind of vote could not be read from its wording ('Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 627/2005 Z. z. o príspevkoch na podporu náhradnej starostlivosti o'): read the question put, then write yea/nay.
- `47268` 2022-02-02 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 627/2005 Z. z. o príspevkoch na podporu náhradnej staros [other]: The kind of vote could not be read from its wording ('Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 627/2005 Z. z. o príspevkoch na podporu náhradnej starostlivosti o'): read the question put, then write yea/nay.
- `46972` 2021-11-25 Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. [other]: The kind of vote could not be read from its wording ('Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 201/2008 '): read the question put, then write yea/nay.
- `46810` 2021-11-10 Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. [other]: The kind of vote could not be read from its wording ('Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 201/2008 '): read the question put, then write yea/nay.
- `46809` 2021-11-10 Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. [other]: The kind of vote could not be read from its wording ('Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 201/2008 '): read the question put, then write yea/nay.
- `46528` 2021-10-06 Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona o životnom partnerstve a o  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 8/673: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona o životnom partnerstv
  - Meaning: **Za** = to pass the text “Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona o…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `46527` 2021-10-06 Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona o životnom partnerstve a o  [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for 8/673: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona o životnom part
  - Meaning: **Za** = to reject the text “Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona o…” outright at this stage (a motion to reject); **Proti** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- `46526` 2021-10-06 Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona o životnom partnerstve a o  [other]: The kind of vote could not be read from its wording ('Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona o životnom partnerstve a o zmene a do'): read the question put, then write yea/nay.
- `46135` 2021-06-29 Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalény SULANOVEJ  [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for 8/566: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalén
  - Meaning: **Za** = to reject the text “Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA…” outright at this stage (a motion to reject); **Proti** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- `46134` 2021-06-29 Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa mení a dopĺňa z [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for 8/595: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa men
  - Meaning: **Za** = to reject the text “Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona…” outright at this stage (a motion to reject); **Proti** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- `44187` 2020-07-15 Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalény SULANOVEJ, [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 8/144: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalény SULA
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `44186` 2020-07-15 Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalény SULANOVEJ, [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 8/143: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalény SULA
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `43454` 2019-11-28 Návrh poslancov Národnej rady Slovenskej republiky Jaroslava PAŠKU, Tibora BERNAŤÁKA a Evy SMOLÍKOVEJ na prija [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Jaroslava PAŠKU, Tibora BERNAŤÁKA a Evy SMOLÍKOVEJ na prijatie uznese'): read the question put, then write yea/nay.
- `43453` 2019-11-28 Návrh poslancov Národnej rady Slovenskej republiky Jaroslava PAŠKU, Tibora BERNAŤÁKA a Evy SMOLÍKOVEJ na prija [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1814: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Jaroslava PAŠKU, Tibora BERNAŤÁKA a Evy SMOLÍKOVEJ n
  - Meaning: **Za** = to adopt the motion “Návrh poslancov Národnej rady Slovenskej republiky Jaroslava PAŠKU, Tibora BERNAŤÁKA a…”; **Proti** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `43389` 2019-11-26 Zákon zo 16. októbra 2019, ktorým sa mení a dopĺňa zákon č. 201/2008 Z. z. o náhradnom výživnom a o zmene a do [other]: The kind of vote could not be read from its wording ('Zákon zo 16. októbra 2019, ktorým sa mení a dopĺňa zákon č. 201/2008 Z. z. o náhradnom výživnom a o zmene a doplnení zák'): read the question put, then write yea/nay.
- `43388` 2019-11-26 Zákon zo 16. októbra 2019, ktorým sa mení a dopĺňa zákon č. 201/2008 Z. z. o náhradnom výživnom a o zmene a do [other]: The kind of vote could not be read from its wording ('Zákon zo 16. októbra 2019, ktorým sa mení a dopĺňa zákon č. 201/2008 Z. z. o náhradnom výživnom a o zmene a doplnení zák'): read the question put, then write yea/nay.
- `43156` 2019-10-16 Návrh poslancov Národnej rady Slovenskej republiky Róberta MADEJA, Roberta FICA, Erika TOMÁŠA a Juraja BLANÁRA [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Róberta MADEJA, Roberta FICA, Erika TOMÁŠA a Juraja BLANÁRA na vydani'): read the question put, then write yea/nay.
- `43155` 2019-10-16 Návrh poslancov Národnej rady Slovenskej republiky Róberta MADEJA, Roberta FICA, Erika TOMÁŠA a Juraja BLANÁRA [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Róberta MADEJA, Roberta FICA, Erika TOMÁŠA a Juraja BLANÁRA na vydani'): read the question put, then write yea/nay.
- `43154` 2019-10-16 Návrh poslancov Národnej rady Slovenskej republiky Róberta MADEJA, Roberta FICA, Erika TOMÁŠA a Juraja BLANÁRA [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Róberta MADEJA, Roberta FICA, Erika TOMÁŠA a Juraja BLANÁRA na vydani'): read the question put, then write yea/nay.
- `42998` 2019-09-25 Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa dopĺňa zákon Slovenske [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1652: CitizenGO's position on 'Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa dopĺňa zákon Sl
  - Meaning: **Za** = to pass the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `42997` 2019-09-25 Návrh poslancov Národnej rady Slovenskej republiky Milana KRAJNIAKA a Jozefa LUKÁČA na vydanie zákona, ktorým  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1633: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Milana KRAJNIAKA a Jozefa LUKÁČA na vydanie zákona, 
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Milana KRAJNIAKA a Jozefa LUKÁČA na…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `42996` 2019-09-25 Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Jany NEHÉZOVEJ, Stan [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1625: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Jany NEHÉZOVE
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `42995` 2019-09-25 Návrh poslanca Národnej rady Slovenskej republiky Richarda VAŠEČKU na vydanie zákona, ktorým sa mení a dopĺňa  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1580: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Richarda VAŠEČKU na vydanie zákona, ktorým sa mení a 
  - Meaning: **Za** = to pass the text “Návrh poslanca Národnej rady Slovenskej republiky Richarda VAŠEČKU na vydanie zákona…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `42965` 2019-09-20 Návrh poslancov Národnej rady Slovenskej republiky Ondreja DOSTÁLA, Alojza BARÁNIKA, Natálie BLAHOVEJ a Petra  [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Ondreja DOSTÁLA, Alojza BARÁNIKA, Natálie BLAHOVEJ a Petra OSUSKÉHO n'): read the question put, then write yea/nay.
- `42964` 2019-09-20 Návrh poslancov Národnej rady Slovenskej republiky Petry KRIŠTÚFKOVEJ a Borisa KOLLÁRA na vydanie zákona, ktor [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Petry KRIŠTÚFKOVEJ a Borisa KOLLÁRA na vydanie zákona, ktorým sa mení'): read the question put, then write yea/nay.
- `42963` 2019-09-20 Návrh poslancov Národnej rady Slovenskej republiky Róberta MADEJA, Roberta FICA, Erika TOMÁŠA a Juraja BLANÁRA [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Róberta MADEJA, Roberta FICA, Erika TOMÁŠA a Juraja BLANÁRA na vydani'): read the question put, then write yea/nay.
- `42962` 2019-09-20 Návrh poslancov Národnej rady Slovenskej republiky Róberta MADEJA, Roberta FICA, Erika TOMÁŠA a Juraja BLANÁRA [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Róberta MADEJA, Roberta FICA, Erika TOMÁŠA a Juraja BLANÁRA na vydani'): read the question put, then write yea/nay.
- `42676` 2019-09-10 Návrh Výboru Národnej rady Slovenskej republiky pre ľudské práva a národnostné menšiny na prijatie uznesenia N [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1554: CitizenGO's position on 'Návrh Výboru Národnej rady Slovenskej republiky pre ľudské práva a národnostné menšiny na prijatie uzne
  - Meaning: **Za** = to adopt the motion “Návrh Výboru Národnej rady Slovenskej republiky pre ľudské práva a národnostné menšiny na…”; **Proti** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `42347` 2019-05-21 Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1472: CitizenGO's position on 'Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa z
  - Meaning: **Za** = to pass the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `42290` 2019-05-15 Návrh poslancov Národnej rady Slovenskej republiky Natálie BLAHOVEJ a Ondreja DOSTÁLA na vydanie zákona, ktorý [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1452: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Natálie BLAHOVEJ a Ondreja DOSTÁLA na vydanie zákona
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Natálie BLAHOVEJ a Ondreja DOSTÁLA na…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `42282` 2019-05-15 Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1435: CitizenGO's position on 'Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa z
  - Meaning: **Za** = to pass the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `41735` 2019-02-08 Návrh poslanca Národnej rady Slovenskej republiky Richarda VAŠEČKU na vydanie zákona, ktorým sa mení a dopĺňa  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1258: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Richarda VAŠEČKU na vydanie zákona, ktorým sa mení a 
  - Meaning: **Za** = to pass the text “Návrh poslanca Národnej rady Slovenskej republiky Richarda VAŠEČKU na vydanie zákona…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `41173` 2018-12-06 Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Milana UHRÍKA, Rastislava SCHLOSÁRA, Jána  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1210: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Milana UHRÍKA, Rastislava SCHLOSÁRA
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Milana UHRÍKA…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `40881` 2018-10-23 Návrh poslancov Národnej rady Slovenskej republiky Petry KRIŠTÚFKOVEJ, Borisa KOLLÁRA a Zuzany ŠEBOVEJ na vyda [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Petry KRIŠTÚFKOVEJ, Borisa KOLLÁRA a Zuzany ŠEBOVEJ na vydanie zákona'): read the question put, then write yea/nay.
- `40459` 2018-06-21 Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1004: CitizenGO's position on 'Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa z
  - Meaning: **Za** = to pass the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `40264` 2018-06-13 Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Milana UHRÍKA a Stan [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for 7/961: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Milana U
  - Meaning: **Za** = to reject the text “Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA…” outright at this stage (a motion to reject); **Proti** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- `39762` 2018-02-06 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 201/2008 Z. z. o náhradnom výživnom a o zmene a doplnení [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/762: CitizenGO's position on 'Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 201/2008 Z. z. o náhradnom výživnom a o zmene a do
  - Meaning: **Za** = to pass the text “Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 201/2008 Z. z. o náhradnom výživnom…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `39447` 2017-11-28 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 201/2008 Z. z. o náhradnom výživnom a o zmene a doplnení [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/762: CitizenGO's position on 'Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 201/2008 Z. z. o náhradnom výživnom a o zmene a do
  - Meaning: **Za** = to pass the text “Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 201/2008 Z. z. o náhradnom výživnom…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `38793` 2017-05-18 Návrh poslancov Národnej rady Slovenskej republiky Petry KRIŠTÚFKOVEJ, Borisa KOLLÁRA a Zuzany ŠEBOVEJ na vyda [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/525: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Petry KRIŠTÚFKOVEJ, Borisa KOLLÁRA a Zuzany ŠEBOVEJ n
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Petry KRIŠTÚFKOVEJ, Borisa KOLLÁRA a…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `38792` 2017-05-18 Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/532: CitizenGO's position on 'Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zá
  - Meaning: **Za** = to pass the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `38580` 2017-04-05 Návrh poslanca Národnej rady Slovenskej republiky Milana KRAJNIAKA na vydanie zákona, ktorým sa mení a dopĺňa  [other]: The kind of vote could not be read from its wording ('Návrh poslanca Národnej rady Slovenskej republiky Milana KRAJNIAKA na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 5'): read the question put, then write yea/nay.
- `38290` 2017-02-07 Návrh poslancov Národnej rady Slovenskej republiky Borisa KOLLÁRA a Petry KRIŠTÚFKOVEJ na vydanie zákona, ktor [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Borisa KOLLÁRA a Petry KRIŠTÚFKOVEJ na vydanie zákona, ktorým sa mení'): read the question put, then write yea/nay.
- `38194` 2017-01-31 Zákon z 30. novembra 2016, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobode náboženskej viery a postave [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/350: CitizenGO's position on 'Zákon z 30. novembra 2016, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobode náboženskej viery a p
  - Meaning: **Za** = to pass the text “Zákon z 30. novembra 2016, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobode…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `38193` 2017-01-31 Zákon z 30. novembra 2016, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobode náboženskej viery a postave [other]: The kind of vote could not be read from its wording ('Zákon z 30. novembra 2016, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobode náboženskej viery a postavení cirkví '): read the question put, then write yea/nay.
- `38074` 2016-11-30 Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/273: CitizenGO's position on 'Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zá
  - Meaning: **Za** = to pass the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `38072` 2016-11-30 Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. [amendment]: An amendment, an article or one point ('Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 308/1991 '): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt the amendment or part put to the vote (“Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie…”) on the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa…”; **Proti** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `37870` 2016-10-26 Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/273: CitizenGO's position on 'Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zá
  - Meaning: **Za** = to pass the text “Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `37869` 2016-10-26 Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. [other]: The kind of vote could not be read from its wording ('Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 308/1991 '): read the question put, then write yea/nay.
- `37633` 2016-09-22 Návrh poslancov Národnej rady Slovenskej republiky Natálie BLAHOVEJ a Ondreja DOSTÁLA na vydanie zákona, ktorý [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/216: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Natálie BLAHOVEJ a Ondreja DOSTÁLA na vydanie zákona,
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Natálie BLAHOVEJ a Ondreja DOSTÁLA na…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `37600` 2016-09-20 Návrh poslankýň Národnej rady Slovenskej republiky Eriky JURINOVEJ, Sone GABORČÁKOVEJ, Silvie PETRUCHOVEJ a An [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 7/209: CitizenGO's position on 'Návrh poslankýň Národnej rady Slovenskej republiky Eriky JURINOVEJ, Sone GABORČÁKOVEJ, Silvie PETRUCHOVE
  - Meaning: **Za** = to pass the text “Návrh poslankýň Národnej rady Slovenskej republiky Eriky JURINOVEJ, Sone GABORČÁKOVEJ…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `37068` 2015-12-10 Návrh poslancov Národnej rady Slovenskej republiky Štefana KUFFU, Mariána KVASNIČKU a Jozefa MIKLOŠKA na vydan [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 6/1842: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Štefana KUFFU, Mariána KVASNIČKU a Jozefa MIKLOŠKA n
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Štefana KUFFU, Mariána KVASNIČKU a…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `36390` 2015-09-29 Návrh na vyslovenie súhlasu Národnej rady Slovenskej republiky s Dohovorom Rady Európy o ochrane detí pred sex [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 6/1669: CitizenGO's position on 'Návrh na vyslovenie súhlasu Národnej rady Slovenskej republiky s Dohovorom Rady Európy o ochrane detí p
  - Meaning: **Za** = to adopt the motion “Návrh na vyslovenie súhlasu Národnej rady Slovenskej republiky s Dohovorom Rady Európy o…”; **Proti** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `36024` 2015-06-26 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých z [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 6/1501: CitizenGO's position on 'Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niekt
  - Meaning: **Za** = to pass the text “Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `36022` 2015-06-26 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých z [amendment]: An amendment, an article or one point ('Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v z'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt the amendment or part put to the vote (“Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o…”) on the text “Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a…”; **Proti** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `36021` 2015-06-26 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých z [amendment]: An amendment, an article or one point ('Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v z'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt the amendment or part put to the vote (“Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o…”) on the text “Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a…”; **Proti** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `36020` 2015-06-26 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých z [amendment]: An amendment, an article or one point ('Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v z'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt the amendment or part put to the vote (“Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o…”) on the text “Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a…”; **Proti** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `36019` 2015-06-26 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých z [amendment]: An amendment, an article or one point ('Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v z'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt the amendment or part put to the vote (“Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o…”) on the text “Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a…”; **Proti** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `36018` 2015-06-26 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých z [amendment]: An amendment, an article or one point ('Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v z'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt an amendment to the text “Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a…”; **Proti** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `36017` 2015-06-26 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých z [amendment]: An amendment, an article or one point ('Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v z'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt an amendment to the text “Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a…”; **Proti** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `35684` 2015-05-06 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých z [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 6/1501: CitizenGO's position on 'Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niekt
  - Meaning: **Za** = to pass the text “Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `35083` 2014-12-11 Návrh poslancov Národnej rady Slovenskej republiky Juraja DROBU a Martina CHRENA na vydanie zákona, ktorým sa  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 6/1232: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Juraja DROBU a Martina CHRENA na vydanie zákona, kto
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Juraja DROBU a Martina CHRENA na…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `35060` 2014-12-10 Návrh poslanca Národnej rady Slovenskej republiky Alojza HLINU na vydanie zákona, ktorým sa mení a dopĺňa záko [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 6/1261: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Alojza HLINU na vydanie zákona, ktorým sa mení a dopĺ
  - Meaning: **Za** = to pass the text “Návrh poslanca Národnej rady Slovenskej republiky Alojza HLINU na vydanie zákona, ktorým…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `33426` 2013-12-18 Návrh poslancov Národnej rady Slovenskej republiky Richarda VAŠEČKU, Eriky JURINOVEJ a Branislava ŠKRIPEKA na  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 6/782: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Richarda VAŠEČKU, Eriky JURINOVEJ a Branislava ŠKRIPE
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Richarda VAŠEČKU, Eriky JURINOVEJ a…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `32792` 2013-09-24 Návrh poslanca Národnej rady Slovenskej republiky Branislava ŠKRIPEKA na vydanie zákona, ktorým sa mení a dopĺ [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 6/632: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Branislava ŠKRIPEKA na vydanie zákona, ktorým sa mení 
  - Meaning: **Za** = to pass the text “Návrh poslanca Národnej rady Slovenskej republiky Branislava ŠKRIPEKA na vydanie zákona…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `32185` 2013-05-22 Návrh poslancov Národnej rady Slovenskej republiky Antona MARTVOŇA, Otta BRIXIHO, Daniela DUCHOŇA a Anny VITTE [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Antona MARTVOŇA, Otta BRIXIHO, Daniela DUCHOŇA a Anny VITTEKOVEJ na v'): read the question put, then write yea/nay.
- `32184` 2013-05-22 Návrh poslancov Národnej rady Slovenskej republiky Antona MARTVOŇA, Otta BRIXIHO, Daniela DUCHOŇA a Anny VITTE [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Antona MARTVOŇA, Otta BRIXIHO, Daniela DUCHOŇA a Anny VITTEKOVEJ na v'): read the question put, then write yea/nay.
- `32183` 2013-05-22 Návrh poslancov Národnej rady Slovenskej republiky Antona MARTVOŇA, Otta BRIXIHO, Daniela DUCHOŇA a Anny VITTE [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Antona MARTVOŇA, Otta BRIXIHO, Daniela DUCHOŇA a Anny VITTEKOVEJ na v'): read the question put, then write yea/nay.
- `32182` 2013-05-22 Návrh poslancov Národnej rady Slovenskej republiky Antona MARTVOŇA, Otta BRIXIHO, Daniela DUCHOŇA a Anny VITTE [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Antona MARTVOŇA, Otta BRIXIHO, Daniela DUCHOŇA a Anny VITTEKOVEJ na v'): read the question put, then write yea/nay.
- `32181` 2013-05-22 Návrh poslancov Národnej rady Slovenskej republiky Antona MARTVOŇA, Otta BRIXIHO, Daniela DUCHOŇA a Anny VITTE [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Antona MARTVOŇA, Otta BRIXIHO, Daniela DUCHOŇA a Anny VITTEKOVEJ na v'): read the question put, then write yea/nay.
- `31943` 2013-03-26 Návrh poslancov Národnej rady Slovenskej republiky Antona MARTVOŇA, Otta BRIXIHO, Daniela DUCHOŇA a Anny VITTE [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Antona MARTVOŇA, Otta BRIXIHO, Daniela DUCHOŇA a Anny VITTEKOVEJ na v'): read the question put, then write yea/nay.
- `31942` 2013-03-26 Návrh poslancov Národnej rady Slovenskej republiky Antona MARTVOŇA, Otta BRIXIHO, Daniela DUCHOŇA a Anny VITTE [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Antona MARTVOŇA, Otta BRIXIHO, Daniela DUCHOŇA a Anny VITTEKOVEJ na v'): read the question put, then write yea/nay.
- `31058` 2012-11-06 Návrh poslancov Národnej rady Slovenskej republiky Lucie NICHOLSONOVEJ, Juraja DROBU a Martina POLIAČIKA na vy [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 6/208: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Lucie NICHOLSONOVEJ, Juraja DROBU a Martina POLIAČIKA
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Lucie NICHOLSONOVEJ, Juraja DROBU a…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `31057` 2012-11-06 Návrh poslancov Národnej rady Slovenskej republiky Lucie NICHOLSONOVEJ, Juraja DROBU a Martina POLIAČIKA na vy [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for 6/208: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Lucie NICHOLSONOVEJ, Juraja DROBU a Martina POL
  - Meaning: **Za** = to reject the text “Návrh poslancov Národnej rady Slovenskej republiky Lucie NICHOLSONOVEJ, Juraja DROBU a…” outright at this stage (a motion to reject); **Proti** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- `30255` 2012-06-28 Návrh poslancov Národnej rady Slovenskej republiky Juraja DROBU a Martina POLIAČIKA na vydanie zákona, ktorým  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 6/77: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Juraja DROBU a Martina POLIAČIKA na vydanie zákona, kt
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Juraja DROBU a Martina POLIAČIKA na…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `29921` 2012-02-09 Návrh poslanca Národnej rady Slovenskej republiky Ondreja DOSTÁLA na vydanie zákona, ktorým sa dopĺňa zákon Ná [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 5/581: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Ondreja DOSTÁLA na vydanie zákona, ktorým sa dopĺňa zá
  - Meaning: **Za** = to pass the text “Návrh poslanca Národnej rady Slovenskej republiky Ondreja DOSTÁLA na vydanie zákona…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `28596` 2011-05-31 Návrh poslancov Národnej rady Slovenskej republiky Natálie BLAHOVEJ, Jany KIŠŠOVEJ a Kamila KRNÁČA na vydanie  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 5/361: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Natálie BLAHOVEJ, Jany KIŠŠOVEJ a Kamila KRNÁČA na vy
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Natálie BLAHOVEJ, Jany KIŠŠOVEJ a…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `28595` 2011-05-31 Návrh poslancov Národnej rady Slovenskej republiky Natálie BLAHOVEJ, Jany KIŠŠOVEJ a Kamila KRNÁČA na vydanie  [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Natálie BLAHOVEJ, Jany KIŠŠOVEJ a Kamila KRNÁČA na vydanie zákona, kt'): read the question put, then write yea/nay.
- `26856` 2010-04-27 Návrh poslancov Národnej rady Slovenskej republiky Martina Kuruca a Juraja Lišku na vydanie zákona, ktorým sa  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 4/1499: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Martina KURUCA a Juraja LIŠKU na vydanie zákona, kto
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Martina KURUCA a Juraja LIŠKU na…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `26854` 2010-04-27 Návrh poslancov Národnej rady Slovenskej republiky Martina Kuruca a Juraja Lišku na vydanie zákona, ktorým sa  [amendment]: An amendment, an article or one point ('Návrh poslancov Národnej rady Slovenskej republiky Martina Kuruca a Juraja Lišku na vydanie zákona, ktorým sa mení a dop'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt the amendment or part put to the vote (“Návrh poslancov Národnej rady Slovenskej republiky Martina Kuruca a…”) on the text “Návrh poslancov Národnej rady Slovenskej republiky Martina KURUCA a Juraja LIŠKU na…”; **Proti** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `26853` 2010-04-27 Návrh poslancov Národnej rady Slovenskej republiky Martina Kuruca a Juraja Lišku na vydanie zákona, ktorým sa  [amendment]: An amendment, an article or one point ('Návrh poslancov Národnej rady Slovenskej republiky Martina Kuruca a Juraja Lišku na vydanie zákona, ktorým sa mení a dop'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt the amendment or part put to the vote (“Návrh poslancov Národnej rady Slovenskej republiky Martina Kuruca a…”) on the text “Návrh poslancov Národnej rady Slovenskej republiky Martina KURUCA a Juraja LIŠKU na…”; **Proti** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `26852` 2010-04-27 Návrh poslancov Národnej rady Slovenskej republiky Martina Kuruca a Juraja Lišku na vydanie zákona, ktorým sa  [other]: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Martina Kuruca a Juraja Lišku na vydanie zákona, ktorým sa mení a dop'): read the question put, then write yea/nay.
- `26726` 2010-03-09 Návrh poslancov Národnej rady Slovenskej republiky Martina Kuruca a Juraja Lišku na vydanie zákona, ktorým sa  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 4/1499: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Martina KURUCA a Juraja LIŠKU na vydanie zákona, kto
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Martina KURUCA a Juraja LIŠKU na…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `23528` 2008-09-16 Návrh poslanca Národnej rady Slovenskej republiky Petra Gaburu na vydanie zákona, ktorým sa zrušuje zákon Slov [other]: The kind of vote could not be read from its wording ('Návrh poslanca Národnej rady Slovenskej republiky Petra Gaburu na vydanie zákona, ktorým sa zrušuje zákon Slovenskej nár'): read the question put, then write yea/nay.
- `22913` 2008-05-21 Petícia občanov Slovenskej republiky za prijatie Zmluvy medzi Slovenskou republikou a Svätou stolicou o výhrad [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 4/597: CitizenGO's position on 'Petícia občanov Slovenskej republiky za prijatie Zmluvy medzi Slovenskou republikou a Svätou stolicou o 
  - Meaning: **Za** = to adopt the motion “Petícia občanov Slovenskej republiky za prijatie Zmluvy medzi Slovenskou republikou a…”; **Proti** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `22912` 2008-05-21 Petícia občanov Slovenskej republiky za prijatie Zmluvy medzi Slovenskou republikou a Svätou stolicou o výhrad [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 4/597: CitizenGO's position on 'Petícia občanov Slovenskej republiky za prijatie Zmluvy medzi Slovenskou republikou a Svätou stolicou o 
  - Meaning: **Za** = to adopt the motion “Petícia občanov Slovenskej republiky za prijatie Zmluvy medzi Slovenskou republikou a…”; **Proti** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `22851` 2008-05-15 Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o rodine a o zmene a dop [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 4/558: CitizenGO's position on 'Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o rodine a o zmene
  - Meaning: **Za** = to pass the text “Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `22849` 2008-05-15 Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o rodine a o zmene a dop [amendment]: An amendment, an article or one point ('Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o rodine a o zmene a doplnení niek'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt an amendment to the text “Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o…”; **Proti** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `22818` 2008-05-14 Návrh poslancov Národnej rady Slovenskej republiky Daniela Lipšica, Pavla Hrušovského a Ľudmily Muškovej na vy [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 4/539: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Daniela LIPŠICA, Pavla HRUŠOVSKÉHO a Ľudmily MUŠKOVEJ
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Daniela LIPŠICA, Pavla HRUŠOVSKÉHO a…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `22590` 2008-03-28 Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o rodine a o zmene a dop [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 4/558: CitizenGO's position on 'Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o rodine a o zmene
  - Meaning: **Za** = to pass the text “Vládny návrh zákona o náhradnom výživnom a o zmene a doplnení zákona č. 36/2005 Z. z. o…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `20716` 2007-03-29 Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákona, kto [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 4/187: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákon
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- `20714` 2007-03-29 Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákona, kto [amendment]: An amendment, an article or one point ('Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákona, ktorým sa men'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt the amendment or part put to the vote (“Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického…”) on the text “Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej…”; **Proti** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `20713` 2007-03-29 Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákona, kto [amendment]: An amendment, an article or one point ('Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákona, ktorým sa men'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt an amendment to the text “Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej…”; **Proti** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `20712` 2007-03-29 Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákona, kto [amendment]: An amendment, an article or one point ('Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákona, ktorým sa men'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = to adopt an amendment to the text “Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej…”; **Proti** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `20338` 2007-02-06 Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákona, kto [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 4/187: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej na vydanie zákon
  - Meaning: **Za** = to pass the text “Návrh poslancov Národnej rady Slovenskej republiky Jána Podmanického a Ľudmily Muškovej…” as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_

## Confirmed

### [x] `58272` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a dopl

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass, as a whole, the bill amending Slovakia's Family Act (print 1254) at third reading; **Proti** = against passing that bill. _(read by the free session judge)_

### [x] `58271` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a dopl

- out of play: Procedural (Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č.): it decides the timetable or the handling, not the substance, so n; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to move the bill amending Slovakia's Family Act straight to its third reading without delay; **Proti** = against moving straight to third reading. _(read by the free session judge)_

### [x] `58270` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a dopl

- out of play: Not scored (amendment reading, 2026-10-12): Amendments to the Family Act on paternity challenges, foundling anonymity and best interests of the child, plus effective date; no clear CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt the amendments put forward in the debate by deputy Puškárová to the bill amending Slovakia's Family Act; **Proti** = against adopting those amendments, leaving the bill's text as it stood. _(read by the free session judge)_

### [x] `58269` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a dopl

- out of play: Procedural (Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č.): it decides the timetable or the handling, not the substance, so n; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to shorten the deadline for proposals submitted in the debate on the bill amending Slovakia's Family Act, speeding up its handling; **Proti** = against shortening the deadline. _(read by the free session judge)_

### [x] `58252` Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a Zdenky MAČICOVEJ na vydanie zákona, ktor

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Match of print 1252 to the paternity bill inferred from dates (TASR 6 May 2026); technical family law, no clear 5CA stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to pass, as a whole at second reading, the Family Act amendment bill (print 1252) as amended in debate; **Proti** = against passing that bill. _(read by the free session judge)_

### [x] `58251` Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a Zdenky MAČICOVEJ na vydanie zákona, ktor

- out of play: Not scored (amendment reading, 2026-10-12): Amendment only moves the effective date of the maintenance bill to 1 January 2027; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt the amendments put forward in the debate by deputy Puškárová to the Family Act amendment bill (print 1252); **Proti** = against adopting those amendments, leaving the bill's text as it stood. _(read by the free session judge)_

### [x] `58250` Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a Zdenky MAČICOVEJ na vydanie zákona, ktor

- out of play: Not scored (amendment reading, 2026-10-12): Amendment to the minimum maintenance bill (court may set lower child support for hardship, floor 50% of subsistence minimum); no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt the amendments put forward in the debate by deputy Plaváková to the separate Family Act amendment bill (print 1252); **Proti** = against adopting those amendments, leaving the bill's text as it stood. _(read by the free session judge)_

### [x] `58027` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Ceremonial change to who may officiate weddings; no 5CA stake, consider not scoring; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to pass the bill amending the Slovak Family Act as a whole at third reading; **Proti** = to reject the bill amending the Slovak Family Act as a whole at third reading. _(read by the free session judge)_

### [x] `58025` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa

- out of play: Procedural (Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na): it decides the timetable or the handling, not the substance, so n; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to move the bill amending the Slovak Family Act straight on to its third reading immediately; **Proti** = to refuse to go straight to third reading, so the bill amending the Slovak Family Act is not voted on at once. _(read by the free session judge)_

### [x] `58024` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa

- out of play: Not scored (amendment reading, 2026-10-12): Satirical amendment having MPs and ministers give newlyweds 500 euro at weddings; no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt the amendments proposed in debate by MP Jakab to the bill amending the Slovak Family Act; **Proti** = to reject MP Jakab's amendments, leaving the bill amending the Slovak Family Act as it stood. _(read by the free session judge)_

### [x] `58023` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa

- out of play: Not scored (amendment reading, 2026-10-12): Committee amendment is a technical renumbering of a cross-reference in the Family Act bill.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt the amendment from the joint committee report to the bill amending the Slovak Family Act, at second reading; **Proti** = to reject the joint committee report's amendment to the bill amending the Slovak Family Act. _(read by the free session judge)_

### [x] `57935` Návrh poslancov Národnej rady Slovenskej republiky Ondreja PROSTREDNÍKA a Lucie PLAVÁKOVEJ na vydanie zákona, ktorým sa mení zákon č. 36/2005 Z. z. o rodine a o

- Za -2 / Proti +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to let the Prostredník and Plaváková bill amending the Slovak Family Act go forward to second reading; **Proti** = to stop the Prostredník and Plaváková bill amending the Slovak Family Act from going forward to second reading. _(read by the free session judge)_

### [x] `57920` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a dopl

- out of play: Procedural (Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č.): it decides the timetable or the handling, not the substance, so n; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to send Paula Puškárová's bill amending the Slovak Family Act to the named committees and set the deadline for them to discuss it; **Proti** = to refuse the committee referral and deadline for Paula Puškárová's bill amending the Slovak Family Act. _(read by the free session judge)_

### [x] `57919` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a dopl

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to let Paula Puškárová's bill amending the Slovak Family Act go forward to second reading; **Proti** = to stop Paula Puškárová's bill amending the Slovak Family Act from going forward to second reading. _(read by the free session judge)_

### [x] `57918` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa

- out of play: Procedural (Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na): it decides the timetable or the handling, not the substance, so n; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = agrees which committees will examine the second proposed Family Act amendment (print 1272) and the deadline they have to discuss it; **Proti** = rejects the proposed committee assignment and deadline for the Family Act amendment (print 1272). _(read by the free session judge)_

### [x] `57917` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Ceremonial change to who may officiate weddings; no 5CA stake, consider not scoring; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = moves the second proposed amendment to the Slovak Family Act (print 1272) on to its second reading in parliament; **Proti** = stops the proposed amendment to the Family Act (print 1272) from going on to a second reading. _(read by the free session judge)_

### [x] `57871` Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a Zdenky MAČICOVEJ na vydanie zákona, ktor

- out of play: Procedural (Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a ): it decides the timetable or the handling, not the substance, so n; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = agrees which committees will examine the proposed Family Act amendment (print 1252) and the deadline they have to discuss it; **Proti** = rejects the proposed committee assignment and deadline for the Family Act amendment (print 1252). _(read by the free session judge)_

### [x] `57870` Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a Zdenky MAČICOVEJ na vydanie zákona, ktor

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Match of print 1252 to the paternity bill inferred from dates (TASR 6 May 2026); technical family law, no clear 5CA stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = moves the proposed amendment to the Slovak Family Act (print 1252) on to its second reading in parliament; **Proti** = stops the proposed amendment to the Family Act (print 1252) from going on to a second reading. _(read by the free session judge)_

### [x] `56965` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - tretie čítanie. Hla

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 9/733 (Government constitutional amendment, adopted 26 September 2025 (vote 56965: 90 for, 7 against)) as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `56692` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- out of play: Not scored (amendment reading, 2026-10-12): Amendment only moves the effective date to 1 November 2025; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = adopted the amendment tabled by Z. Plevíková to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that amendment, leaving the constitutional amendment as drafted. _(read by the free session judge)_

### [x] `56691` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- out of play: Not scored (amendment reading, 2026-10-12): Amendment deletes the single-electoral-district rule for parliamentary elections; unrelated to CitizenGO areas.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = adopted the amendment tabled by M. Čellár to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that amendment, leaving the constitutional amendment as drafted. _(read by the free session judge)_

### [x] `56690` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = adopted the amendment tabled by M. Čaučík to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that amendment, leaving the constitutional amendment as drafted. _(read by the free session judge)_

### [x] `56689` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- out of play: Horecký's amendment 2 to the constitutional amendment (tlač 733): health, bodily-integrity and abuse-prevention teaching counts as general schooling without parental consent. It trims the new parental; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = adopted J. Horecký's second amendment to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that amendment, leaving the constitutional amendment as drafted. _(read by the free session judge)_

### [x] `56688` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- out of play: Not scored (amendment reading, 2026-10-12): Amendment only changes the effective date to 1 September 2025; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = adopted point 6 of J. Horecký's first amendment to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that point, leaving the constitutional amendment as drafted. _(read by the free session judge)_

### [x] `56687` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = adopted J. Horecký's first amendment package (points 1 to 5) to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that package, leaving the constitutional amendment as drafted. _(read by the free session judge)_

### [x] `56686` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- out of play: Not scored (amendment reading, 2026-10-12): Amendment only sets the constitutional amendment's effective date to 5 July 2025; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = adopted the amendment tabled by Podmanický to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that amendment, leaving the constitutional amendment as drafted. _(read by the free session judge)_

### [x] `56685` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- out of play: Procedural (Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších pr): it decides the timetable or the handling, not the substance, so n; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to speed up the handling of 9/733 (Government constitutional amendment, adopted 26 September 2025 (vote 56965: 90 for, 7 against)) (urgency or a shorter deadline); **Proti** = against speeding it up. _(by rule, from the vote's wording and the bill)_

### [x] `56684` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - druhé čítanie. Hlas

- Za -2 / Proti +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 9/733 (Government constitutional amendment, adopted 26 September 2025 (vote 56965: 90 for, 7 against)) outright at this stage (a motion to reject); **Proti** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `56672` Návrh poslancov Národnej rady Slovenskej republiky Anny ZÁBORSKEJ a Richarda VAŠEČKU na prijatie uznesenia Národnej rady Slovenskej republiky k odmietnutiu fina

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = voted to adopt the resolution rejecting funding for so-called abortion tourism and supporting member states' sovereignty on protecting life; **Proti** = voted against adopting that resolution on abortion tourism funding and member state sovereignty. _(read by the free session judge)_

### [x] `56671` Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovenskej republiky k Európskej iniciatíve občanov s názvom "My 

- Za +2 / Proti -2; confirmed by Christopher Joyce on 2026-10-28

### [x] `56534` Návrh poslancov Národnej rady Slovenskej republiky Ondreja PROSTREDNÍKA a Lucie PLAVÁKOVEJ na vydanie zákona, ktorým sa mení zákon č. 36/2005 Z. z. o rodine a o

- Za -2 / Proti +2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = voted to let the members' bill amending the Family Act move on from first reading to a second reading; **Proti** = voted against letting that bill amending the Family Act move on to a second reading. _(read by the free session judge)_

### [x] `56356` Návrh poslancov Národnej rady Slovenskej republiky Anny ZÁBORSKEJ a Richarda VAŠEČKU na vydanie zákona, ktorým sa mení zákon č. 73/1986 Zb. o umelom prerušení t

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = voted to let the members' bill amending the law on termination of pregnancy move on from first reading to a second reading; **Proti** = voted against letting that bill amending the abortion law move on to a second reading. _(read by the free session judge)_

### [x] `56255` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - prvé čítanie. (Zlúč

- out of play: Procedural (Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších pr): it decides the timetable or the handling, not the substance, so n; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to agree the procedural motion (“Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa…”) on 9/733 (Government constitutional amendment, adopted 26 September 2025 (vote 56965: 90 for, 7 against)): the handling, not the substance; **Proti** = against that procedural motion. _(by rule, from the vote's wording and the bill)_

### [x] `56254` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) - prvé čítanie. (Zlúč

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 9/733 (Government constitutional amendment, adopted 26 September 2025 (vote 56965: 90 for, 7 against)) as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `55671` Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 370/2019 Z. z. o finančnej podpore činnosti cirkví a náboženských spoločností (tlač 511) - tretie čítanie.

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = voted to pass, as a whole at third reading, the government bill on financial support for churches and religious societies; **Proti** = voted against passing the government bill on financial support for churches and religious societies. _(read by the free session judge)_

### [x] `55670` Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 370/2019 Z. z. o finančnej podpore činnosti cirkví a náboženských spoločností (tlač 511) - druhé čítanie. 

- out of play: Procedural (Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 370/2019 Z. z. o finančnej podpore činnosti cirkví a náboženských ): it decides the timetable or the handling, not the substance, so n; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = voted to move the government bill on financial support for churches and religious societies straight to its third reading; **Proti** = voted against moving that church funding bill straight to third reading. _(read by the free session judge)_

### [x] `55669` Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 370/2019 Z. z. o finančnej podpore činnosti cirkví a náboženských spoločností (tlač 511) - druhé čítanie. 

- out of play: Not scored (amendment reading, 2026-10-12): Committee amendments to the church funding law fix a cross-reference and delete an obsolete annex; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = voted to adopt points 1 and 2 of the committees' joint amendments to the government bill on financial support for churches and religious societies; **Proti** = voted against adopting those committee amendments to the church and religious society funding bill. _(read by the free session judge)_

### [x] `55573` Návrh poslancov Národnej rady Slovenskej republiky Jany HANULlAKOVEJ, Veroniky VESLÁROVEJ a Richarda DUBOVICKÉHO na vydanie zákona, ktorým sa dopĺňa zákon č. 36

- out of play: The text of this PS bill supplementing the Family Act could not be read from here (the Národná rada's pages refuse us), and the lobbies do not split on our ground: KDH voted with PS and SaS, Smer agai; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to let a bill amending the Family Act and the civil registers act move on to its second reading after the first reading; **Proti** = to stop that bill amending the Family Act and the civil registers act from moving on to a second reading. _(read by the free session judge)_

### [x] `55400` Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 370/2019 Z. z. o finančnej podpore činnosti cirkví a náboženských spoločností (tlač 511) - prvé čítanie. H

- out of play: Procedural (Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 370/2019 Z. z. o finančnej podpore činnosti cirkví a náboženských ): it decides the timetable or the handling, not the substance, so n; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = voted to refer the government bill on financial support for churches and religious societies to committees and set a deadline for their discussion; **Proti** = voted against that referral and deadline for the church funding bill. _(read by the free session judge)_

### [x] `55399` Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 370/2019 Z. z. o finančnej podpore činnosti cirkví a náboženských spoločností (tlač 511) - prvé čítanie. H

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = voted to let the government bill on financial support for churches and religious societies move on from first reading to a second reading; **Proti** = voted against letting that church funding bill move on to a second reading. _(read by the free session judge)_

### [x] `55364` Návrh poslanca Narodnej rady Slovenskej republiky Rastislava KRÁTKEHO na prijatie uznesenia Národnej rady Slovenskej republiky k uzneseniu Európskeho parlamentu

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt a Slovak parliament resolution responding to the European Parliament's call to write a right to abortion into the EU Charter of Fundamental Rights; **Proti** = to refuse to adopt that resolution on the European Parliament's call to add a right to abortion to the EU Charter. _(read by the free session judge)_

### [x] `55317` Návrh poslancov Národnej rady Slovenskej republiky Ondreja PROSTREDNÍKA, Lucie PLAVÁKOVEJ a Zory JAUROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 30

- Za +2 / Proti -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to let the bill amending the law on religious freedom and the status of churches go forward from first reading to a second reading; **Proti** = to stop the bill amending the law on religious freedom and the status of churches at first reading, with no second reading. _(read by the free session judge)_

### [x] `55270` Návrh poslancov Národnej rady Slovenskej republiky Vladimíry MARCINKOVEJ, Vladimíra LEDECKÉHO a Ondreja DOSTÁLA na vydanie zákona, ktorým sa mení zákon č. 36/20

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Child-welfare technicality (foster care survives carers' divorce, per SITA 2 Sept 2024); no 5CA stake, consider not scoring; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to let the bill amending the Family Act go forward from first reading to a second reading; **Proti** = to stop the bill amending the Family Act at first reading, with no second reading. _(read by the free session judge)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `49731` 2023-03-21 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 579/2004 Z. z. o záchrannej zdravotnej službe a o zmene 
- `49730` 2023-03-21 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 579/2004 Z. z. o záchrannej zdravotnej službe a o zmene 
- `49729` 2023-03-21 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 579/2004 Z. z. o záchrannej zdravotnej službe a o zmene 
- `49728` 2023-03-21 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 579/2004 Z. z. o záchrannej zdravotnej službe a o zmene 
- `49683` 2023-03-15 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 579/2004 Z. z. o záchrannej zdravotnej službe a o zmene 
- `49579` 2023-02-15 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 579/2004 Z. z. o záchrannej zdravotnej službe a o zmene 
- `49578` 2023-02-15 Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 579/2004 Z. z. o záchrannej zdravotnej službe a o zmene 
- `37775` 2016-10-19 Vládny návrh zákona o požiadavkách a postupoch pri odbere a transplantácii ľudského orgánu, ľudského tkaniva a
- `37774` 2016-10-19 Vládny návrh zákona o požiadavkách a postupoch pri odbere a transplantácii ľudského orgánu, ľudského tkaniva a
- `37773` 2016-10-19 Vládny návrh zákona o požiadavkách a postupoch pri odbere a transplantácii ľudského orgánu, ľudského tkaniva a
- `37772` 2016-10-19 Vládny návrh zákona o požiadavkách a postupoch pri odbere a transplantácii ľudského orgánu, ľudského tkaniva a
- `37771` 2016-10-19 Vládny návrh zákona o požiadavkách a postupoch pri odbere a transplantácii ľudského orgánu, ľudského tkaniva a
- `37522` 2016-09-08 Vládny návrh zákona o požiadavkách a postupoch pri odbere a transplantácii ľudského orgánu, ľudského tkaniva a
- `37521` 2016-09-08 Vládny návrh zákona o požiadavkách a postupoch pri odbere a transplantácii ľudského orgánu, ľudského tkaniva a
- `23433` 2008-09-10 Návrh na vyslovenie súhlasu Národnej rady Slovenskej republiky s pristúpením Slovenskej republiky k Dohovoru m

## Bill directions on file (inputs to the drafts; they place nobody)

- `9/733` with: Government constitutional amendment, adopted 26 September 2025 (vote 56965: 90 for, 7 against). Recognises two sexes only, gives Slovakia sovereignty on cultural and ethical questions, makes sex educa (draft)
- `9/393` with: PS bill easing church registration (first tier at 150 members instead of 50,000) and adding annual reports for churches; widens religious freedom for small faiths but adds state reporting duties. (confirmed)
- `9/266` with: Krátky's draft resolution rejecting the European Parliament's April 2024 call to put a right to abortion in the EU Charter, citing subsidiarity; passing it defends protection of life. (confirmed)
- `9/511` with: Government amendment raising and indexing state funding of churches and religious societies to minimum-wage growth (Act 344/2024); passing it strengthens churches' capacity to operate. (confirmed)
- `9/593` with: Záborská and Vašečka bill cutting the abortion-on-request limit from 12 to 8 weeks, to the point a heartbeat can be detected; passing it protects unborn children. (confirmed)
- `9/673` against: PS bill replacing parents' right to use reasonable means of upbringing with a duty to raise children without corporal punishment; read as state intrusion on parental discipline. (confirmed)
- `9/843` with: Záborská and Vašečka resolution rejecting EU funding of 'abortion tourism' and defending member states' sovereignty on abortion; passing it is pro-life. (confirmed)
- `9/1254` with: Puškárová's amendment raising minimum child maintenance from 30% to 100% of the child's subsistence minimum, signed 29 September 2026; passing it strengthens financial support for children of separate (confirmed)
- `9/1218` against: PS bill guaranteeing children a 'childhood without violence', banning corporal punishment by parents and weighing partner violence in custody cases; read as state intrusion on parental discipline. (confirmed)

