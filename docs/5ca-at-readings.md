# Austria 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person. Only the Klub's vote is recorded: every member row is DERIVED (X5). Committee votes are not sheeted (no membership list).

**To amend any reading** (a signer for at in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc at --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc at --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/at_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 1 proposed, 3 procedural (evidence only), 66 need reading, 12 confirmed (11 automatically). 4 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Proposed readings

### [ ] `XXVIII/I/525@BR/BRSITZ/993#22` Antrag, keinen Einspruch zu erheben,

- **When / result:** 2026-07-15; Bundesrat; angenommen
- **On:** Sterbeverfügungsgesetz-Novelle 2026 – StVfG-Nov 2026
- **Lobbies:** Dafür: ÖVP 22, SPÖ 18, FPÖ 16 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to raise no objection to XXVIII/I/525 (Sterbeverfügungsgesetz-Novelle 2026 (Regierungsvorlage)), letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür on XXVIII/I/525 (Lets assisted-suicide declarations be renewed for five years by a simplified doctor's conf): for passing it, against CitizenGO's position.); Dagegen +2 (Voted Dagegen on XXVIII/I/525 (Lets assisted-suicide declarations be renewed for five years by a simplified doctor's conf): against passing it, with CitizenGO's position.)
- **Reasoning:** Area 2 (assisted dying). Bill direction on file for XXVIII/I/525 (CONFIRMED): passing it is AGAINST us -- Lets assisted-suicide declarations be renewed for five years by a simplified doctor's confirmation, after a court ruling; passing it makes assisted suicide easier to access. This vote is a vote on the whole text or the motion itself, so Dafür is against us.
- **Auto-check:** left for a person: not placeable (unanimous (Dafür 56, Dagegen 0): it tells nobody apart)

## Procedural (evidence only once confirmed)

### [ ] `XXVIII/I/525@XXVIII/NRSITZ/87#205.1` Abänderungsantrag der Abgeordneten Mag. Johanna Jachs, Mag. Selma Yildirim, Mag. Sophie Marie Wotschke, Kolleginnen und Kollegen (AA-78)

- 2026-07-07; Not scored (amendment reading, 2026-10-12): Amendment only moves a date in the assisted-dying register provision from 1 January to 1 February 2027 for technical reasons.
- Meaning: **Dafür** = to adopt the amendment moved by Mag. Johanna Jachs and others to XXVIII/I/525 (Sterbeverfügungsgesetz-Novelle 2026 (Regierungsvorlage)); **Dagegen** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVIII/A/295@XXVIII/NRSITZ/83#2.7` Antrag des Abgeordneten David Stögmüller auf Fristsetzung zur Berichterstattung durch den Gleichbehandlungsausschuss (855/GO)

- 2026-06-11; Procedural (Antrag des Abgeordneten David Stögmüller auf Fristsetzung zur Berichterstattung durch den Gleichbehandlungsausschuss (85): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Dafür** = to set a deadline for the Equal Treatment Committee to report on the bill protecting people from conversion measures, so it can reach a vote; **Dagegen** = to refuse to set that deadline, leaving the committee to report on the conversion measures protection bill in its own time. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/A/2265@XXVII/NRSITZ/249#TEXTOBJ_315320` Antrag der Abgeordneten Henrike Brandstötter auf Fristsetzung zur Berichterstattung durch den Gleichbehandlungsausschuss (1475/GO)

- 2024-01-31; Procedural (Antrag der Abgeordneten Henrike Brandstötter auf Fristsetzung zur Berichterstattung durch den Gleichbehandlungsausschuss): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Dafür** = to agree the procedural motion (“Antrag der Abgeordneten Henrike Brandstötter auf…”) on the text “Gewalt gegen Frauen - Unabhängige staatliche Koordinierungsstelle im Kampf gegen Femizide…”: the handling, not the substance; **Dagegen** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `XXVIII/AA/78@XXVIII/NRSITZ/87#210` 2026-07-07 Antrag [other]: The kind of vote could not be read from its wording ('Antrag'): read the question put, then write yea/nay.
- `BR/UEA-BR/792@BR/BRSITZ/985#142.2` 2025-12-18 Antrag [other]: The kind of vote could not be read from its wording ('Antrag'): read the question put, then write yea/nay.
  - Meaning: **Dafür** = to support a motion on a headscarf ban for female teachers and other school staff; **Dagegen** = to oppose the motion on a headscarf ban for female teachers and other school staff. _(read by the free session judge)_
- `BR/UEA-BR/771@BR/BRSITZ/981#45.5` 2025-10-09 Antrag [other]: The kind of vote could not be read from its wording ('Antrag'): read the question put, then write yea/nay.
  - Meaning: **Dafür** = to support a motion calling for clear laws on safe storage of weapons, to protect against suicides and the killing of women; **Dagegen** = to oppose the motion calling for clear laws on safe storage of weapons. _(read by the free session judge)_
- `BR/UEA-BR/761@BR/BRSITZ/980#28` 2025-07-17 Antrag [other]: The kind of vote could not be read from its wording ('Antrag'): read the question put, then write yea/nay.
  - Meaning: **Dafür** = to support a motion on a headscarf ban in Austrian schools; **Dagegen** = to oppose the motion on a headscarf ban in Austrian schools. _(read by the free session judge)_
- `XXVII/UEA/1237@XXVII/NRSITZ/266#TEXTOBJ_325496` 2024-06-12 Unselbständiger Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1237: CitizenGO's position on 'Kindergrundsicherung – Jedes Kind hat das Recht auf ein Aufwachsen ohne finanzielle Sorgen!' ne
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Kindergrundsicherung - Jedes Kind hat das Recht auf ein Aufwachsen ohne finanzielle…”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/UEA/1219@XXVII/NRSITZ/259#TEXTOBJ_322050` 2024-04-17 Unselbständiger Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1219: CitizenGO's position on 'Verbot von Off-Label-Verschreibung von "Pubertätsblockern"' needs a human reading. Add a `bill_
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Verbot von Off-Label-Verschreibung von "Pubertätsblockern"”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/2354@BR/BRSITZ/961#TEXTOBJ_314345` 2023-12-20 Antrag, keinen Einspruch zu erheben [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2354: CitizenGO's position on 'Personenstandsgesetz, Änderung' needs a human reading. Add a `bill_directions` line or write yea/
  - Meaning: **Dafür** = to raise no objection to the text “Antrag, keinen Einspruch zu erheben”, letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/3754@BR/BRSITZ/961#TEXTOBJ_314345` 2023-12-20 Antrag, keinen Einspruch zu erheben [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/3754: CitizenGO's position on 'Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023' needs a human reading. Add a `bill_direction
  - Meaning: **Dafür** = to raise no objection to the text “Abstammungsrechts-Anpassungsgesetz 2023 - AbAG 2023”, letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- `BR/UEA-BR/677@BR/BRSITZ/961#TEXTOBJ_314189` 2023-12-20 Antrag [other]: The kind of vote could not be read from its wording ('Antrag'): read the question put, then write yea/nay.
- `XXVII/UEA/1176@XXVII/NRSITZ/247#TEXTOBJ_313917` 2023-12-15 Unselbständiger Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1176: CitizenGO's position on 'Den Digital Services Act in der Praxis zum Leben erwecken' needs a human reading. Add a `bill_d
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Den Digital Services Act in der Praxis zum Leben erwecken”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/2354@XXVII/NRSITZ/247#TEXTOBJ_313433+2` 2023-12-15 Gesetzesvorschlag in dritter Lesung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2354: CitizenGO's position on 'Personenstandsgesetz, Änderung' needs a human reading. Add a `bill_directions` line or write yea/
  - Meaning: **Dafür** = to pass the text “Gesetzesvorschlag in dritter Lesung” at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/2354@XXVII/NRSITZ/247#TEXTOBJ_313433` 2023-12-15 Gesetzesvorschlag in zweiter Lesung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2354: CitizenGO's position on 'Personenstandsgesetz, Änderung' needs a human reading. Add a `bill_directions` line or write yea/
  - Meaning: **Dafür** = to pass the text “Gesetzesvorschlag in zweiter Lesung” at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `XXVII/AA/364@XXVII/NRSITZ/247#TEXTOBJ_313433` 2023-12-15 Antrag [other]: The kind of vote could not be read from its wording ('Antrag'): read the question put, then write yea/nay.
- `XXVII/A/3755@XXVII/NRSITZ/247#TEXTOBJ_313433+2` 2023-12-15 Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/3755: CitizenGO's position on 'Einrichtung eines zentralen Registers über Samen- und Eizellspenden' needs a human reading. Add a
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Einrichtung eines zentralen Registers über Samen- und Eizellspenden”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/3755@XXVII/NRSITZ/247#TEXTOBJ_313433` 2023-12-15 Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/3755: CitizenGO's position on 'Einrichtung eines zentralen Registers über Samen- und Eizellspenden' needs a human reading. Add a
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Einrichtung eines zentralen Registers über Samen- und Eizellspenden”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/3754@XXVII/NRSITZ/247#TEXTOBJ_313919+2` 2023-12-15 Gesetzesvorschlag in dritter Lesung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/3754: CitizenGO's position on 'Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023' needs a human reading. Add a `bill_direction
  - Meaning: **Dafür** = to pass the text “Abstammungsrechts-Anpassungsgesetz 2023 - AbAG 2023” at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/3754@XXVII/NRSITZ/247#TEXTOBJ_313919` 2023-12-15 Gesetzesvorschlag in zweiter Lesung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/3754: CitizenGO's position on 'Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023' needs a human reading. Add a `bill_direction
  - Meaning: **Dafür** = to pass the text “Abstammungsrechts-Anpassungsgesetz 2023 - AbAG 2023” at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/3754@XXVII/NRSITZ/247#RU_313394` 2023-12-15 Abänderungsantrag der Abgeordneten Mag. Michaela Steinacker, Mag. Agnes Sirkka Prammer, Kolleginnen und Kolleg [amendment]: An amendment, an article or one point ('Abänderungsantrag der Abgeordneten Mag. Michaela Steinacker, Mag. Agnes Sirkka Prammer, Kolleginnen und Kollegen (AA-364'): which side is ours depends on its text, which the store 
  - Meaning: **Dafür** = to adopt the amendment moved by Mag. Michaela Steinacker and others to the text “Abstammungsrechts-Anpassungsgesetz 2023 - AbAG 2023”; **Dagegen** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/2202@BR/BRSITZ/960#TEXTOBJ_311435` 2023-12-07 Antrag, keinen Einspruch zu erheben [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2202: CitizenGO's position on 'Meldegesetz, Personenstandsgesetz u.a., Änderung' needs a human reading. Add a `bill_directions` 
  - Meaning: **Dafür** = to raise no objection to the text “Meldegesetz, Personenstandsgesetz u.a., Änderung”, letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825+2` 2023-11-24 Gesetzesvorschlag in dritter Lesung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2202: CitizenGO's position on 'Meldegesetz, Personenstandsgesetz u.a., Änderung' needs a human reading. Add a `bill_directions` 
  - Meaning: **Dafür** = to pass the text “Meldegesetz, Personenstandsgesetz u.a., Änderung” at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825` 2023-11-24 Gesetzesvorschlag in zweiter Lesung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2202: CitizenGO's position on 'Meldegesetz, Personenstandsgesetz u.a., Änderung' needs a human reading. Add a `bill_directions` 
  - Meaning: **Dafür** = to pass the text “Meldegesetz, Personenstandsgesetz u.a., Änderung” at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/2202@XXVII/NRSITZ/241#RU_310845` 2023-11-24 Abänderungsantrag der Abgeordneten Dr. Christian Stocker, Mag. Georg Bürstmayr, Kolleginnen und Kollegen (AA-3 [amendment]: An amendment, an article or one point ('Abänderungsantrag der Abgeordneten Dr. Christian Stocker, Mag. Georg Bürstmayr, Kolleginnen und Kollegen (AA-350)'): which side is ours depends on its text, which the store does no
  - Meaning: **Dafür** = to adopt the amendment moved by Dr. Christian Stocker and others to the text “Meldegesetz, Personenstandsgesetz u.a., Änderung”; **Dagegen** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `XXVII/AA/350@XXVII/NRSITZ/241#TEXTOBJ_310825` 2023-11-24 Antrag [other]: The kind of vote could not be read from its wording ('Antrag'): read the question put, then write yea/nay.
- `XXVII/A/1910@XXVII/NRSITZ/222#TEXTOBJ_300254` 2023-07-05 Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for XXVII/A/1910: CitizenGO's position on 'ORF ohne Genderideologie' needs a human reading. Add a `bill_directions` line or write yea/
  - Meaning: **Dafür** = to reject the text “Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen” outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- `XXVII/UEA/1024@XXVII/NRSITZ/202#TEXTOBJ_291396` 2023-03-01 Unselbständiger Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1024: CitizenGO's position on 'Konversionstherapien stoppen' needs a human reading. Add a `bill_directions` line or write yea/
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Unselbständiger Entschließungsantrag”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/UEA/1023@XXVII/NRSITZ/202#TEXTOBJ_291396` 2023-03-01 Unselbständiger Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1023: CitizenGO's position on 'endlich qualitätsvolle sexuelle Bildung garantieren' needs a human reading. Add a `bill_directi
  - Meaning: **Dafür** = to adopt the resolution motion on the text “endlich qualitätsvolle sexuelle Bildung garantieren”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `BR/UEA-BR/613@BR/BRSITZ/948#TEXTOBJ_287353` 2022-12-20 Antrag [other]: The kind of vote could not be read from its wording ('Antrag'): read the question put, then write yea/nay.
- `XXVII/UEA/989@XXVII/NRSITZ/191#TEXTOBJ_286874` 2022-12-15 Unselbständiger Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/989: CitizenGO's position on 'Auftreten gegen Christenverfolgung' needs a human reading. Add a `bill_directions` line or write
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Unselbständiger Entschließungsantrag”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/UEA/985@XXVII/NRSITZ/191#TEXTOBJ_287070` 2022-12-15 Unselbständiger Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/985: CitizenGO's position on 'Gewalt gegen Frauen – Forderung einer einheitlichen Definition des Begriffs "Femizid" zur verbes
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Gewalt gegen Frauen - Forderung einer einheitlichen Definition des Begriffs "Femizid" zur…”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/2824@XXVII/NRSITZ/191#TEXTOBJ_286874+2` 2022-12-15 Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/2824: CitizenGO's position on 'Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung' needs a human reading.
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/2824@XXVII/NRSITZ/191#TEXTOBJ_286874` 2022-12-15 Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/2824: CitizenGO's position on 'Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung' needs a human reading.
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/2824@XXVII/NRSITZ/191#RU_286853` 2022-12-15 Unselbständiger Entschließungsantrag der Abgeordneten Dr. Susanne Fürst, Kolleginnen und Kollegen betreffend A [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/2824: CitizenGO's position on 'Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung' needs a human reading.
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/PET/60@NR/2022-10-13#1` 2022-10-13 Antrag, den Ausschussbericht zur Kenntnis zu nehmen [other]: The kind of vote could not be read from its wording ('Antrag, den Ausschussbericht zur Kenntnis zu nehmen'): read the question put, then write yea/nay.
- `XXVII/A/943@XXVII/NRSITZ/139#Seite_0298.html` 2022-01-20 Antrag der Abgeordneten Mag. Meri Disoski, Nico Marchetti, Kolleginnen und Kollegen auf Rückverweisung an den  [other]: The kind of vote could not be read from its wording ('Antrag der Abgeordneten Mag. Meri Disoski, Nico Marchetti, Kolleginnen und Kollegen auf Rückverweisung an den Gleichbeha'): read the question put, then write yea/nay.
- `XXVII/I/1177@BR/BRSITZ/936#TEXTOBJ_259712` 2021-12-22 Antrag, keinen Einspruch zu erheben [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/1177: CitizenGO's position on 'Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung' needs a human reading. Add 
  - Meaning: **Dafür** = to raise no objection to the text “Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung”, letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/1177@XXVII/NRSITZ/137#TEXTOBJ_259177+2` 2021-12-16 Gesetzesvorschlag in dritter Lesung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/1177: CitizenGO's position on 'Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung' needs a human reading. Add 
  - Meaning: **Dafür** = to pass the text “Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung” at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/1177@XXVII/NRSITZ/137#TEXTOBJ_259177` 2021-12-16 Gesetzesvorschlag in zweiter Lesung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/1177: CitizenGO's position on 'Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung' needs a human reading. Add 
  - Meaning: **Dafür** = to pass the text “Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung” at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/1177@XXVII/NRSITZ/137#RU_259075` 2021-12-16 Abänderungsantrag der Abgeordneten Mag. Michaela Steinacker, Mag. Agnes Sirkka Prammer, Kolleginnen und Kolleg [amendment]: An amendment, an article or one point ('Abänderungsantrag der Abgeordneten Mag. Michaela Steinacker, Mag. Agnes Sirkka Prammer, Kolleginnen und Kollegen (AA-204'): which side is ours depends on its text, which the store 
  - Meaning: **Dafür** = to adopt the amendment moved by Mag. Michaela Steinacker and others to the text “Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung”; **Dagegen** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `XXVII/AA/204@XXVII/NRSITZ/137#TEXTOBJ_259177` 2021-12-16 Antrag [other]: The kind of vote could not be read from its wording ('Antrag'): read the question put, then write yea/nay.
- `XXVII/UEA/706@XXVII/NRSITZ/131#TEXTOBJ_256603` 2021-11-19 Unselbständiger Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/706: CitizenGO's position on 'Angriff auf Meinungsfreiheit und LGTBIQ-Rechte in Polen' needs a human reading. Add a `bill_dire
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Angriff auf Meinungsfreiheit und LGTBIQ-Rechte in Polen”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/850@BR/BRSITZ/929#TEXTOBJ_251587` 2021-07-15 Antrag, keinen Einspruch zu erheben [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/850: CitizenGO's position on 'Bundesgesetz über die Rechtspersönlichkeit von religiösen Bekenntnisgemeinschaften, Islamgesetz, Ä
  - Meaning: **Dafür** = to raise no objection to the text “Bundesgesetz über die Rechtspersönlichkeit von religiösen Bekenntnisgemeinschaften…”, letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/850@XXVII/NRSITZ/115#TEXTOBJ_249829+2` 2021-07-07 Gesetzesvorschlag in dritter Lesung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/850: CitizenGO's position on 'Bundesgesetz über die Rechtspersönlichkeit von religiösen Bekenntnisgemeinschaften, Islamgesetz, Ä
  - Meaning: **Dafür** = to pass the text “Bundesgesetz über die Rechtspersönlichkeit von religiösen Bekenntnisgemeinschaften…” at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/850@XXVII/NRSITZ/115#TEXTOBJ_249829` 2021-07-07 Gesetzesvorschlag in zweiter Lesung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/850: CitizenGO's position on 'Bundesgesetz über die Rechtspersönlichkeit von religiösen Bekenntnisgemeinschaften, Islamgesetz, Ä
  - Meaning: **Dafür** = to pass the text “Bundesgesetz über die Rechtspersönlichkeit von religiösen Bekenntnisgemeinschaften…” at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/850@XXVII/NRSITZ/115#RU_249608` 2021-07-07 Unselbständiger Entschließungsantrag der Abgeordneten Mag. Jörg Leichtfried, Kolleginnen und Kollegen betreffe [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/850: CitizenGO's position on 'Bundesgesetz über die Rechtspersönlichkeit von religiösen Bekenntnisgemeinschaften, Islamgesetz, Ä
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Bundesgesetz über die Rechtspersönlichkeit von religiösen Bekenntnisgemeinschaften…”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/898@NR/2021-06-16#1` 2021-06-16 Abstimmung über die dem Auschussbericht beigedruckten Entschließung 63/AEA [other]: The kind of vote could not be read from its wording ('Abstimmung über die dem Auschussbericht beigedruckten Entschließung 63/AEA'): read the question put, then write yea/nay.
- `XXVII/A/1600@XXVII/NRSITZ/111#TEXTOBJ_247941` 2021-06-16 Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for XXVII/A/1600: CitizenGO's position on 'Konversionstherapien stoppen – einstimmigen Entschließungsantrag aus 2019 endlich umsetzen'
  - Meaning: **Dafür** = to reject the text “Konversionstherapien stoppen - einstimmigen Entschließungsantrag aus 2019 endlich umsetzen” outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/1600@XXVII/NRSITZ/111#Seite_0229.html` 2021-06-16 Abstimmung über die dem Auschussbericht beigedruckten Entschließung 63/AEA [other]: The kind of vote could not be read from its wording ('Abstimmung über die dem Auschussbericht beigedruckten Entschließung 63/AEA'): read the question put, then write yea/nay.
- `XXVII/A/1600@XXVII/NRSITZ/111#RU_247730` 2021-06-16 Unselbständiger Entschließungsantrag der Abgeordneten Mag. Yannick Shetty, Kolleginnen und Kollegen betreffend [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/1600: CitizenGO's position on 'Konversionstherapien stoppen – einstimmigen Entschließungsantrag aus 2019 endlich umsetzen' needs
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Konversionstherapien stoppen - einstimmigen Entschließungsantrag aus 2019 endlich umsetzen”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/1600@XXVII/NRSITZ/111#RU_247710` 2021-06-16 Unselbständiger Entschließungsantrag der Abgeordneten Nico Marchetti, Dr. Ewa Ernst-Dziedzic, Kolleginnen und  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/1600: CitizenGO's position on 'Konversionstherapien stoppen – einstimmigen Entschließungsantrag aus 2019 endlich umsetzen' needs
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Konversionstherapien stoppen - einstimmigen Entschließungsantrag aus 2019 endlich umsetzen”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/UEA/496@XXVII/NRSITZ/91#TEXTOBJ_240814` 2021-03-25 Unselbständiger Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/496: CitizenGO's position on 'Erstellung einer Statistik über Kinderehen in Österreich' needs a human reading. Add a `bill_dir
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Erstellung einer Statistik über Kinderehen in Österreich”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/BI/7@XXVII/NRSITZ/89#TEXTOBJ_240227` 2021-03-24 Antrag, den Ausschussbericht zur Kenntnis zu nehmen [other]: The kind of vote could not be read from its wording ('Antrag, den Ausschussbericht zur Kenntnis zu nehmen'): read the question put, then write yea/nay.
- `XXVII/BI/31@XXVII/NRSITZ/89#TEXTOBJ_240227` 2021-03-24 Antrag, den Ausschussbericht zur Kenntnis zu nehmen [other]: The kind of vote could not be read from its wording ('Antrag, den Ausschussbericht zur Kenntnis zu nehmen'): read the question put, then write yea/nay.
- `XXVII/UEA/466@XXVII/NRSITZ/85#TEXTOBJ_237798` 2021-02-24 Unselbständiger Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/466: CitizenGO's position on 'Blutspende-Diskriminierung von schwulen und bisexuellen Männern, sowie Transgenderpersonen endli
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Blutspende-Diskriminierung von schwulen und bisexuellen Männern, sowie…”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/UEA/385@XXVII/NRSITZ/69#TEXTOBJ_231604` 2020-12-10 Unselbständiger Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/385: CitizenGO's position on 'Begleitmaßnahmen zur tatsächlichen Wirksamkeit der Rechtsmittel bezüglich "Hass im Netz" für Kin
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Begleitmaßnahmen zur tatsächlichen Wirksamkeit der Rechtsmittel bezüglich "Hass im Netz"…”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604+2` 2020-12-10 Gesetzesvorschlag in dritter Lesung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/463: CitizenGO's position on 'Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung' needs a human reading. Add a `bill
  - Meaning: **Dafür** = to pass the text “Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung” at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604` 2020-12-10 Gesetzesvorschlag in zweiter Lesung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/463: CitizenGO's position on 'Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung' needs a human reading. Add a `bill
  - Meaning: **Dafür** = to pass the text “Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung” at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/463@XXVII/NRSITZ/69#RU_231547` 2020-12-10 Abänderungsantrag der Abgeordneten Eva-Maria Himmelbauer, BSc, Mag. Agnes Sirkka Prammer, Kolleginnen und Koll [amendment]: An amendment, an article or one point ('Abänderungsantrag der Abgeordneten Eva-Maria Himmelbauer, BSc, Mag. Agnes Sirkka Prammer, Kolleginnen und Kollegen (AA-9'): which side is ours depends on its text, which the store 
  - Meaning: **Dafür** = to adopt the amendment moved by Eva-Maria Himmelbauer and others to the text “Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung”; **Dagegen** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `XXVII/AA/91@XXVII/NRSITZ/69#TEXTOBJ_231604` 2020-12-10 Antrag [other]: The kind of vote could not be read from its wording ('Antrag'): read the question put, then write yea/nay.
- `XXVII/A/927@XXVII/NRSITZ/64#TEXTOBJ_230253` 2020-11-20 Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for XXVII/A/927: CitizenGO's position on 'Sicherstellung einer weltanschaulich neutralen Sexualerziehung' needs a human reading. Add a
  - Meaning: **Dafür** = to reject the text “Sicherstellung einer weltanschaulich neutralen Sexualerziehung” outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/724@XXVII/NRSITZ/47#TEXTOBJ_223045+2` 2020-07-09 Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/724: CitizenGO's position on 'Maßnahmen zur Bekämpfung des Menschenhandels' needs a human reading. Add a `bill_directions` line 
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Entschließungsantrag”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/724@XXVII/NRSITZ/47#TEXTOBJ_223045` 2020-07-09 Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/724: CitizenGO's position on 'Maßnahmen zur Bekämpfung des Menschenhandels' needs a human reading. Add a `bill_directions` line 
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Entschließungsantrag”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/721@XXVII/NRSITZ/45#Seite_0278.html+2` 2020-07-08 Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/721: CitizenGO's position on 'Sonderbeauftragter der Europäischen Kommission für Religionsfreiheit' needs a human reading. Add a
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Sonderbeauftragter der Europäischen Kommission für Religionsfreiheit”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/721@XXVII/NRSITZ/45#Seite_0278.html` 2020-07-08 Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/721: CitizenGO's position on 'Sonderbeauftragter der Europäischen Kommission für Religionsfreiheit' needs a human reading. Add a
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Sonderbeauftragter der Europäischen Kommission für Religionsfreiheit”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/UEA/223@XXVII/NRSITZ/36#TEXTOBJ_219711` 2020-06-17 Unselbständiger Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/223: CitizenGO's position on '3. Geschlechtseintrag – VfGH-Erkenntnis endlich umsetzen!' needs a human reading. Add a `bill_di
  - Meaning: **Dafür** = to adopt the resolution motion on the text “3. Geschlechtseintrag - VfGH-Erkenntnis endlich umsetzen!”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/A/476@XXVII/NRSITZ/27#Seite_0198.html` 2020-04-28 Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for XXVII/A/476: CitizenGO's position on 'Meinungsfreiheit statt schleichender Zensur' needs a human reading. Add a `bill_directions` 
  - Meaning: **Dafür** = to reject the text “Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen” outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- `XXVII/UEA/42@XXVII/NRSITZ/12#Seite_0127.html` 2020-02-27 Unselbständiger Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/42: CitizenGO's position on 'Achtung, Schutz und Gewährleistung der Presse- und Meinungsfreiheit in Europa' needs a human read
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Achtung, Schutz und Gewährleistung der Presse- und Meinungsfreiheit in Europa”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_

## Confirmed

### [x] `XXVIII/I/525@XXVIII/NRSITZ/87#210+2` Gesetzesvorschlag in dritter Lesung

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to pass XXVIII/I/525 (Sterbeverfügungsgesetz-Novelle 2026 (Regierungsvorlage)) at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XXVIII/I/525@XXVIII/NRSITZ/87#210` Gesetzesvorschlag in zweiter Lesung

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to pass XXVIII/I/525 (Sterbeverfügungsgesetz-Novelle 2026 (Regierungsvorlage)) at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XXVIII/A/504@XXVIII/NRSITZ/87#106` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to reject XXVIII/A/504 (Schluss mit Gender-Ideologie an Schulen! (motion)) outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `XXVIII/A/507@XXVIII/NRSITZ/81#112.1` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to accept the committee's negative report on the motion to protect women's sport by requiring participation by biological sex, so the motion is not taken forward; **Dagegen** = to refuse to accept the committee's negative report, keeping the motion on protecting women's sport by biological sex alive. _(read by the free session judge)_

### [x] `XXVIII/A/506@XXVIII/NRSITZ/81#112.2` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to accept the committee's negative report on the motion to protect women's sport by requiring participation by biological sex, so the motion is not taken forward; **Dagegen** = to refuse to accept the committee's negative report, keeping the motion on protecting women's sport by biological sex alive. _(read by the free session judge)_

### [x] `XXVIII/UEA/177@XXVIII/NRSITZ/73#76.2` Unselbständiger Entschließungsantrag

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = adopts a non-binding resolution calling for effective protection zones shielding people from anti-abortion protesters; **Dagegen** = rejects the non-binding resolution calling for protection zones against anti-abortion protesters. _(read by the free session judge)_

### [x] `XXVIII/UEA/158@XXVIII/NRSITZ/57#37.2` Unselbständiger Entschließungsantrag

- Dafür +2 / Dagegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt a resolution calling for a headscarf ban for female teachers and other school staff; **Dagegen** = to reject that resolution. _(read by the free session judge)_

### [x] `XXVIII/UEA/139@XXVIII/NRSITZ/44#214.2` Unselbständiger Entschließungsantrag

- Dafür +2 / Dagegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt a resolution calling for women's sport to be protected by requiring participants to compete according to their biological sex; **Dagegen** = to reject that resolution. _(read by the free session judge)_

### [x] `XXVIII/UEA/121@XXVIII/NRSITZ/41#121.7` Unselbständiger Entschließungsantrag

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: area 5 tagged on a weapons motion; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Dafür** = to adopt a resolution calling for clear laws on the safe storage of weapons, to protect against suicides and the killing of women; **Dagegen** = to reject that resolution. _(read by the free session judge)_

### [x] `XXVIII/UEA/117@XXVIII/NRSITZ/39#85` Unselbständiger Entschließungsantrag

- Dafür +2 / Dagegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = voted to adopt the non-binding resolution motion on the subject of a headscarf ban in Austrian schools; **Dagegen** = voted against adopting that resolution motion on a headscarf ban in Austrian schools. _(read by the free session judge)_

### [x] `XXVIII/UEA/106@XXVIII/NRSITZ/37#175` Unselbständiger Entschließungsantrag

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt the resolution motion on XXVIII/UEA/106 (Umwandlung von Eingetragener Partnerschaft in Ehe ermöglichen! (motion in plenary)); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_

### [x] `XXVIII/UEA/26@XXVIII/NRSITZ/15#73` Unselbständiger Entschließungsantrag

- Dafür +2 / Dagegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt the resolution motion on XXVIII/UEA/26 (Schutz der biologischen Geschlechter vor woker Genderideologie (motion)); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `XXVIII/I/475@BR/BRSITZ/991#80` 2026-06-03 Antrag, keinen Einspruch zu erheben,
- `XXVIII/I/475@XXVIII/NRSITZ/77#70+2` 2026-05-20 Gesetzesvorschlag in dritter Lesung
- `XXVIII/I/475@XXVIII/NRSITZ/77#70` 2026-05-20 Gesetzesvorschlag in zweiter Lesung
- `XXVII/AEA/25@XXVII/NRSITZ/47#TEXTOBJ_223045` 2020-07-09 Antrag

## Bill directions on file (inputs to the drafts; they place nobody)

- `XXVIII/A/1021` with: Es-gibt-nur-zwei-Geschlechter-Novelle (Gesetzesantrag, 23 September 2026). No taxonomy term in the title. (draft)
- `XXVIII/I/281` with: Bundesverfassungsgesetz über die zwei biologischen Geschlechter: committee report. taxonomy-de has 'biologisches Geschlecht' in the singular only. (draft)
- `XXVIII/UEA/26` with: Schutz der biologischen Geschlechter vor woker Genderideologie (motion). (draft)
- `XXVIII/A/504` with: Schluss mit Gender-Ideologie an Schulen! (motion). (draft)
- `XXVIII/A/934` against: Umwandlung von Eingetragener Partnerschaft in Ehe ermöglichen! (motion). (draft)
- `XXVIII/UEA/106` against: Umwandlung von Eingetragener Partnerschaft in Ehe ermöglichen! (motion in plenary). (draft)
- `XXVIII/A/1054` with: Anti-Gesichtsverhüllungsgesetz- und Strafgesetzbuch-Novelle 2026 (Gesetzesantrag). (confirmed)
- `XXVIII/A/1059` with: Verschärfung des Schutzes vor Zwangsverschleierung und Anpassung des Anti-Gesichtsverhüllungsgesetzes (motion). (confirmed)
- `XXVIII/A/959` against: Lückenschluss im Medienrecht: Hass im Netz bekämpfen (motion). (draft)
- `XXVIII/UEA/117` with: Motion for a headscarf ban for pupils in Austrian schools; Chris ruled on 12 October 2026 that religious-symbol bans are all with us, veils included (reversing his 11 October call on Belgium). (confirmed)
- `XXVIII/UEA/158` with: Motion for a headscarf ban for female teachers and school staff; Chris ruled on 12 October 2026 that religious-symbol bans are all with us, veils included (reversing his 11 October call on Belgium). (confirmed)
- `XXVIII/UEA/177` against: Motion demanding buffer zones against pro-life activists near abortion facilities; passing it would restrict pro-life speech and prayer, against CitizenGO. (confirmed)
- `XXVIII/I/475` with: Tightens bans on advertising organs for profit and brokering organs, targeting organ-tourism firms, and clarifies research on retrieved organs; passing it curbs organ trafficking. (confirmed)
- `XXVIII/I/525` against: Lets assisted-suicide declarations be renewed for five years by a simplified doctor's confirmation, after a court ruling; passing it makes assisted suicide easier to access. (confirmed)
- `XXVIII/UEA/139` with: Motion requiring participation in women's sport by biological sex; passing it protects sex-based rights in sport. (confirmed)
- `XXVIII/A/506` with: Motion requiring participation in women's sport by biological sex; passing it protects sex-based rights, so taking note of the negative report rejects a measure CitizenGO backs. (confirmed)
- `XXVIII/A/507` with: Motion requiring participation in women's sport by biological sex; passing it protects sex-based rights, so taking note of the negative report rejects a measure CitizenGO backs. (confirmed)

