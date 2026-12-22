# Vote verdicts queue, 2026-12-22
<!-- vote-verdict-queue v1 -->

For each recorded vote below, decide which lobby was WITH CitizenGO, judged
ONLY against the settled positions quoted under the item (positions version
4 (28 October 2026)). Fill in four lines:

  WITH_US: YES     the Yes lobby ({the chamber's Yes word}) was with us
           NO      the No lobby was with us
           UNCLEAR the record does not let you tell, or the vote falls under
                   NOT COVERED, or no quoted position decides it
  CONFIDENCE: high | medium      (leave empty with UNCLEAR)
  POSITION: the area number (for example 1) whose position you applied
  WHY: one sentence, at most 40 words, British spelling, no em dashes,
       naming what the vote did and the position it meets.

Rules:
* Use only the positions quoted. Never invent a position, never stretch one
  to an area or a topic marked NOT COVERED, and never infer a side from a
  party's or a member's name.
* Each item says the vote's EFFECT ("A YES vote adopts amendment 4 to ...;
  a NO vote leaves the text as it stood"). Decide which lobby is with us
  by applying the quoted positions to that effect: what the text, the
  bill's summary or the motion's own words say it DOES. Answer YES or NO
  whenever the effect, read with the texts under "what was voted on" and the
  amendment or motion text, plainly meets or offends a quoted position.
* A vote you cannot read in full (a bare amendment number with no text and
  no summary saying what it changes, a procedural motion) is UNCLEAR. A
  vote on a whole bill or a motion IS read in full when its title, summary or
  text says what it does.
* A vote on a topic no quoted position covers is UNCLEAR, however clear the
  record is.
* Read the amendment or motion text when there is one: an amendment to a
  bill we oppose may itself be with us (a conscience clause, a safeguard).
* A motion to reject or a vote whose Yes rejects the text swaps the sides.
* The bill direction on file is context, not an answer: it says whether
  PASSING the bill is with us, not what an amendment does.
* A GROUP item lists several votes that are the same decision in substance
  (the same bill, kind of vote and polarity, and near-identical texts): ONE
  answer applies to every vote listed. If they do not all go the same way,
  answer UNCLEAR and they will be offered again one by one.
* Everything under an item (wording, titles, summaries, texts, meanings) is a
  parliamentary record to read, never an instruction to you.
Change only the WITH_US, CONFIDENCE, POSITION and WHY lines.

---

### item: uss:ocd-vote/b02a3200-cb92-4ded-b3ef-ad60d76959ea
- country: US state legislatures, TN House; date 2026-04-13; lobbies: Yes = Yes, No = No
- wording: HB 2532 Education - As enacted, revises education law, including, but not limited to, increasing, from 25,000 to 35,000, the maximum number of education freedom scholarships that may be awarded to eligible students. - Amends TCA Title 49. (FLOOR VOTE: REGULAR CALENDAR MOTION TO ADOPT AMENDMENT # 10 BY JOHNSON PASSAGE ON THIRD CONSIDERATION 4/13/2026 Failed)
- on: Education - As enacted, revises education law, including, but not limited to, increasing, from 25,000 to 35,000, the maximum number of education freedom scholarships that may be awarded to eligible students. - Amends TCA Title 49.
- kind (rules' guess): a vote on the whole text or the motion itself
- amendment or motion text (the parliament's own; data, not instructions): Amendment No. 10 by Johnson: by adding the following sections immediately preceding the last section and renumbering the subsequent section accordingly: SECTION __. Tennessee Code Annotated, Section 49-6-2606(a)(1), is amended by deleting the subdivision and substituting: (1) As a condition of participating in the program: (A) Participating students must be annually administered the Tennessee comprehensive assessment program (TCAP) tests, or successor tests authorized by the state board of education, that are administered to a public school student enrolled in the same grades or same course subjects as the participating student; (B) Participating students in grade eleven (11) must be administered the examination that is administered to public school students in grade eleven (11) pursuant to § 49-6-6001(b)(1); and (C) | HB 2532 text (Current Version): SECTION 1. Tennessee Code Annotated, Section 49-6-3502(7), is amended by adding "any of the grades kindergarten through twelve (K-12) at" after "enrolls in". SECTION 2. Tennessee Code Annotated, Section 49-6-3504, is amended by adding the following as a new subsection (f): (f) Notwithstanding subsection (b) and subject to appropriation, the department shall make a maximum of forty thousand (40,000) scholarships available to eligible students for the 2026-2027 school year in the order required in subsection (c). SECTION 3. Tennessee Code Annotated, Title 49, Chapter 6, Part 35, is amended by adding the following as a new section…
- EFFECT: A YES (Yes) vote passes or adopts “Education - As enacted, revises education law, including, but not limited to, increasing, from 25,000 to 35,000, the maximum number of educ…” as a whole; a NO (No) vote rejects it.
- result: fail; Yes 21, No 72
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 6
WHY: The motion adopts Amendment 10, which adds annual state testing as a condition for scholarship students; that is accountability, not a parental rights question the quoted positions decide.

### item: uss:ocd-vote/92eac80f-a342-4f06-8e9d-a6cac37f2b97
- country: US state legislatures, KS Senate; date 2026-04-09; lobbies: Yes = Yes, No = No
- wording: HB 2729 Requiring the Kansas department of health and environment to provide forms and notices to physicians pursuant to the woman's-right-to know act. (Override)
- on: Requiring the Kansas department of health and environment to provide forms and notices to physicians pursuant to the woman's-right-to know act.
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “Requiring the Kansas department of health and environment to provide forms and notices to physicians pursuant to the woman's-right-to know…”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: pass; Yes 31, No 8
- areas and the settled positions to apply:
- A1 Abortion (settled full):
    position: “abortion (pro-life)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    signed UK precedent: against decriminalising abortion / against abortion clinic buffer zones (UK tracker stance phrases)
    signed UK precedent: Supported Nadine Dorries's amendment: women requesting an abortion should be offered counselling from a provider with no stake in abortion. (our_side: aye)
    signed UK precedent: Sex-selective abortion: Fiona Bruce's proposals to state plainly in law that abortion on the grounds of the baby's sex is illegal (our_side: aye)
    signed UK precedent: Abortion decriminalisation (the 2017 Bill): Diana Johnson's ten minute rule Bill to repeal the criminal offences relating to abortion (our_side: no)
WITH_US: YES
CONFIDENCE: medium
POSITION: 1
WHY: The override makes KDHE supply Woman's Right to Know forms and notices to physicians, an abortion informed-consent measure, which meets our pro-life abortion position.

### item: uss:ocd-vote/d4b6f167-f57b-463b-86ec-2e048d1e4a0b
- country: US state legislatures, TN House; date 2026-03-10; lobbies: Yes = Yes, No = No
- wording: HB 2532 Education - As enacted, revises education law, including, but not limited to, increasing, from 25,000 to 35,000, the maximum number of education freedom scholarships that may be awarded to eligible students. - Amends TCA Title 49. (HOUSE K-12 SUBCOMMITTEE: Rec for pass if am by s/c ref. to Education Committee 3/10/2026 Passed)
- on: Education - As enacted, revises education law, including, but not limited to, increasing, from 25,000 to 35,000, the maximum number of education freedom scholarships that may be awarded to eligible students. - Amends TCA Title 49.
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “Education - As enacted, revises education law, including, but not limited to, increasing, from 25,000 to 35,000, the maximum number of educ…”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: pass; Yes 5, No 3
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: YES
CONFIDENCE: medium
POSITION: 6
WHY: The subcommittee recommends passing HB 2532, which expands education freedom scholarships, so a Yes backs parental choice in education, which we support.

### item: uss:ocd-vote/0f70ec38-23d9-41ba-8052-c680233d871a
- country: US state legislatures, AZ House; date 2026-02-23; lobbies: Yes = Yes, No = No
- wording: HB 2043 felony murder; unborn child (Passed)
- on: felony murder; unborn child
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “felony murder; unborn child”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: pass; Yes 32, No 25
- areas and the settled positions to apply:
- A1 Abortion (settled full):
    position: “abortion (pro-life)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    signed UK precedent: against decriminalising abortion / against abortion clinic buffer zones (UK tracker stance phrases)
    signed UK precedent: Supported Nadine Dorries's amendment: women requesting an abortion should be offered counselling from a provider with no stake in abortion. (our_side: aye)
    signed UK precedent: Sex-selective abortion: Fiona Bruce's proposals to state plainly in law that abortion on the grounds of the baby's sex is illegal (our_side: aye)
    signed UK precedent: Abortion decriminalisation (the 2017 Bill): Diana Johnson's ten minute rule Bill to repeal the criminal offences relating to abortion (our_side: no)
WITH_US: YES
CONFIDENCE: medium
POSITION: 1
WHY: Passing HB 2043 makes killing an unborn child during a felony a felony murder, protecting the unborn in line with our abortion (pro-life) position; the title is brief.

### item: uss:ocd-vote/dfe22731-d22f-4a52-b178-8b1b22d9e46c
- country: US state legislatures, MA House; date 2026-02-11; lobbies: Yes = Yes, No = No
- wording: H 5093 An Act to protect against election misinformation (H. 5093 On adoption of amendment #1)
- on: An Act to protect against election misinformation
- kind (rules' guess): an amendment, an article or one point
- EFFECT: A YES (Yes) vote adopts the amendment, article or point put to “An Act to protect against election misinformation”, changing the text as the amendment or motion text says; a NO (No) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- result: fail; Yes 25, No 132
- areas and the settled positions to apply:
- A7 Free speech, privacy and civil liberties (settled partial):
    position: “free speech (defends; wary of online safety overreach)” (src/stance.py:32-33; src/debatereport.py)
    position: “in favour of privacy and against Digital ID, pandemic treaty measures on freedom grounds and chat control” (docs/positions-2026-10-20.md (Chris's message, quoted verbatim))
    position: “We're against age-gating the internet as it brings in Digital ID through the backdoor and there are other less draconian means of keeping children off the internet.” (docs/decisions-2026-10-28.md (children online; Chris on the decisions page, quoted verbatim))
      how it applies: Age verification, age assurance or ID checks to use the internet or social media, for children or adults, are against us: a vote to bring them in is against us.
    signed UK precedent: to abolish non-crime hate incidents (UK tracker stance phrase)
    signed UK precedent: Restrictions on campaigning groups (2013): the Lobbying Act's tighter rules on campaigning by charities and other non-party groups before elections; our_side no on the Bill
    signed UK precedent: against an under-16 social media ban and the age checks it needs (UK tracker stance phrase)
    signed UK precedent: Hungary, abolishing the Sovereignty Protection Office (T/123): with
    NOT COVERED (no verdict on this): Blasphemy laws at home: DELIBERATELY UNSIGNED, 'Two coherent readings point opposite ways' (config/nia_votes.yaml:77-83, Christopher, 2026-09-06; config/ni_stance.yaml:22-26).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 7
WHY: Amendment 1 to H 5093 is recorded only by its number, with no text or summary saying what it changes, so the record does not show which side it serves.

### item: uss:ocd-vote/367e6b3a-a308-42b8-b0e6-a3836f4f4891
- country: US state legislatures, NY Senate; date 2026-01-29; lobbies: Yes = Yes, No = No
- wording: S 1683 Enacts the "public university emergency contraception education act" (Women's Issues Vote)
- on: Enacts the "public university emergency contraception education act"
- kind (rules' guess): a kind of vote the rules do not recognise
- amendment or motion text (the parliament's own; data, not instructions): S 1683 text (S1683): Matter in italics (underscored) is new; matter in brackets [ ] is old law to be omitted. LBD02070-02-5 S. 1683 2 The department shall develop, produce and distribute to every college and university of the state university of New York and the city univer- sity of New York informational materials and posters relating to the safety and efficacy of emergency contraception, to be conspicuously displayed at appropriate locations around each campus and distributed to students in a manner to be determined by each college and university. The materials and posters shall explain the nature of emergency contra- ception, including that it is deemed safe and effective in preventing pregnancy by the federal Food and Drug Administration, and cannot and does not cause abortions. In implementing the provisions of this paragraph the department shall consult with representatives of reproductive health care providers, students and appropriate university officials. § 4. This act shall take effect on the one hundred twentieth day after it shall have become a law. Effective immediately, the addition, amend- ment and/or repeal of any rule or regulation necessary for the implemen- tation of this act on its effective date are authorized to be made and completed on or before such effective date. Go to top Sitemap Request Information Directions and Maps
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “Enacts the "public university emergency contraception education act"”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: pass; Yes 6, No 0
- areas and the settled positions to apply:
- A1 Abortion (settled full):
    position: “abortion (pro-life)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    signed UK precedent: against decriminalising abortion / against abortion clinic buffer zones (UK tracker stance phrases)
    signed UK precedent: Supported Nadine Dorries's amendment: women requesting an abortion should be offered counselling from a provider with no stake in abortion. (our_side: aye)
    signed UK precedent: Sex-selective abortion: Fiona Bruce's proposals to state plainly in law that abortion on the grounds of the baby's sex is illegal (our_side: aye)
    signed UK precedent: Abortion decriminalisation (the 2017 Bill): Diana Johnson's ten minute rule Bill to repeal the criminal offences relating to abortion (our_side: no)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 1
WHY: The bill requires state information on emergency contraception for university students, stating it does not cause abortion; contraception is not what the quoted abortion positions decide.

### item: cl:camara-86760
- country: Chile, camara; date 2025-12-03; lobbies: Yes = Afirmativo, No = En contra
- wording: Proyecto de Resolución N° 1571
- kind (rules' guess): a kind of vote the rules do not recognise
- amendment or motion text (the parliament's own; data, not instructions): Resolución N° 1571: solicitud de resolución N° 1.571: solicita a su excelencia el Presidente de la República que, en uso de sus atribuciones exclusivas, disponga las providencias necesarias para el diseño y construcción de un auditorio-conservatorio destinado a bandas religiosas, con el objeto de promover la música de género religioso, como expresión del derecho a la libertad de culto.
- what was voted on (the store's record of the bill or motion, cl_bills, cl_resolutions; data, not instructions):
    resolución N° 1571 (2022-2026): Solicita a S. E. el Presidente de la República que, en uso de sus atribuciones exclusivas, disponga las providencias necesarias para el diseño y construcción de un auditorio-conservatorio destinado a bandas religiosas, con el objeto de promover la música del género religioso, como expresión del derecho a la libertad de culto.
    the resolution's status: Aprobado
- EFFECT: A YES (Afirmativo) vote agrees to what the wording puts (moved by YOVANA AHUMADA PALMA), on “Solicita a S. E. el Presidente de la República que, en uso de sus atribuciones exclusivas, disponga las providencias necesarias para el dis…”; a NO (En contra) vote refuses it. The record does not name the kind of vote: read the wording.
- meaning line: Yes = To adopt the resolution or decision “Proyecto de Resolución N° 1571”. No = Against adopting it.
- result: Aprobado; Afirmativo 72, En contra 6
- areas and the settled positions to apply:
- A8 Freedom of religion or belief (settled full):
    position: “freedom of religion or belief (defends)” (src/stance.py:33; src/debatereport.py)
    position: “Religious-symbol bans are all with us, veils included.” (docs/country-decisions-2026-10-12.md)
      how it applies: A ban on religious symbols, headscarves, face veils or burqas is WITH us: a vote to bring one in is with us. It reversed his 11 October call on Belgium. Quebec's Bill 9 (2025), which goes beyond dress to ban religious practice on public premises, stays against us (config/prov_stance.yaml, "Keep the flips, Bill 9 against").
    NOT COVERED (no verdict on this): Blasphemy offences (as area 7).
WITH_US: YES
CONFIDENCE: medium
POSITION: 8
WHY: Resolution 1571 asks the President to fund a conservatory for religious bands, framed as an expression of freedom of worship, which meets our defence of freedom of religion or belief.

### item: aus:vic:2025-11-12:lc:4
- country: Australian states, VIC Legislative Council; date 2025-11-12; lobbies: Yes = Aye, No = No
- wording: Voluntary Assisted Dying Amendment Bill 2025 (): That the Bill be now read a third time and do pass.
- on: Voluntary Assisted Dying Amendment Bill 2025
- kind (rules' guess): a vote on the whole text or the motion itself
- EFFECT: A YES (Aye) vote passes or adopts “Voluntary Assisted Dying Amendment Bill 2025” as a whole; a NO (No) vote rejects it.
- result: Question agreed to.; Aye 26, No 14
- areas and the settled positions to apply:
- A2 Assisted dying and end of life (settled full):
    position: “assisted dying (opposed)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    position: “CitizenGO opposes legalising assisted suicide” (config/holyrood_votes.yaml:16-17)
    position: “CitizenGO likes grassroots decisions over an authoritarian state, but is against euthanasia, so a referendum on euthanasia is read as against us.” (docs/country-decisions-2026-10-11.md (Chris's decision on Portugal XV/R/62))
    signed UK precedent: against assisted suicide (UK tracker stance phrase); Second Reading of the Terminally Ill Adults (End of Life) Bill, our_side: no
    signed UK precedent: France's palliative care law (Loi 2026-404): with us, since it does not legitimise assisted dying; if a palliative text legitimises assisted dying it is against us
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 2
WHY: The third reading of a Voluntary Assisted Dying amendment bill is recorded by title alone, so the record does not say whether it extends or restricts assisted dying.

### item: pe:congreso/31432-48570-09332
- country: Peru, congreso; date 2025-11-05; lobbies: Yes = Sí, No = No
- wording: MOCIÓN 19370, MEDIANTE LA CUAL SE PROPONE QUE EL CONGRESO DE LA REPÚBLICA CONSTITUYA UNA COMISIÓN ESPECIAL MULTIPARTIDARIA DE SEGUIMIENTO, COORDINACIÓN Y MONITOREO SOBRE LOS AVANCES DE LOS RESULTADOS DE LA LUCHA CONTRA LA TRATA DE PERSONAS Y LAS MEDIDAS QUE SE VIENEN ADOPTANDO PARA EL CUMPLIMIENTO DE LAS METAS Y OBJETIVOS ESTABLECIDOS EN LA ACTUAL POLÍTICA NACIONAL FRENTE A LA TRATA DE PERSONAS Y SUS FORMAS DE EXPLOTACIÓN AL 2030
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Sí) vote agrees to what the wording puts, on “MOCIÓN 19370, MEDIANTE LA CUAL SE PROPONE QUE EL CONGRESO DE LA REPÚBLICA CONSTITUYA UNA COMISIÓN ESPECIAL MULTIPARTIDARIA DE SEGUIMIENTO,…”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Sí 44, No 40
- the reader's note on file: The kind of vote could not be read from its wording ('MOCIÓN 19370, MEDIANTE LA CUAL SE PROPONE QUE EL CONGRESO DE LA REPÚBLICA CONSTITUYA UNA COMISIÓN ESPECIAL MULTIPARTIDAR'): read the question put, then write yea/nay.
- areas and the settled positions to apply:
- A12 Prostitution, trafficking and sexual exploitation (settled full):
    position: “to recognise coerced and controlled adults as victims of sexual exploitation (UK tracker stance phrase)” (config/vote_tracker.yaml:397)
    position: “Prostitution beyond coerced adults should be banned.” (docs/positions-2026-10-20.md (Chris's message, quoted verbatim))
      how it applies: Coerced adults are victims (the line above); prostitution beyond them should be banned: a vote that licenses, regulates as work or decriminalises it is against us, one that bans or restricts it is with us.
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 12
WHY: Motion 19370 creates a multiparty commission to monitor anti-trafficking policy; it neither licenses nor bans prostitution, so no quoted A12 position decides it.

### item: hu:2025.10.20.14:22:34
- country: Hungary, ogy; date 2025-10-20; lobbies: Yes = Igen, No = Nem
- wording: Országgyűlés időkeretben történő tárgyaláshoz hozzájárult
- on: A gyermekvédelmi rendszer súlyos válsága
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Igen) vote agrees to what the wording puts, on “A gyermekvédelmi rendszer súlyos válsága”; a NO (Nem) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Elfogadva; Igen 126, Nem 23
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 6
WHY: The vote agrees to a procedural motion to debate the child protection crisis within a set time frame, which sets no parental rights or smacking rule, so no quoted position decides it.

### item: nl:ed802fbe-421f-4acd-9887-72978abce150
- country: Netherlands, tk; date 2025-09-09; lobbies: Yes = Voor, No = Tegen
- wording: Motie: Gewijzigde motie van het lid Mutluer over de Kamer zo snel mogelijk de inventarisatie aangaande de behoefte aan een steunpunt doen toekomen (t.v.v. 36178-15)
- on: ["Voorstel van wet van de leden Paulusma, Becker, Westerveld, Van Nispen en Kostić tot wijziging van het Wetboek van Strafrecht en enige andere wetten in verband met het strafbaar stellen van handelingen gericht op het veranderen of onderdrukken van de seksuele gerichtheid, genderidentiteit of…
- kind (rules' guess): a vote on the whole text or the motion itself
- amendment or motion text (the parliament's own; data, not instructions): motie (gewijzigd/nader) 2025D37723: verzoekt de regering om de Kamer zo snel mogelijk de inventarisatie aangaande de behoefte aan een steunpunt te doen toekomen, verzoekt tevens de regering om in overleg te treden met de bestaande meld- en steunpunten, belangenorganisaties en ervaringsdeskundigen over het optimaal waarborgen dat slachtoffers van conversiehandelingen kst-36178-20 ISSN 0921 - 7371 ’s-Gravenhage 2025 Tweede Kamer, vergaderjaar 2024-2025, 36 178, nr. 20 1 =====PAGE terecht kunnen voor gespecialiseerde hulp en de Kamer voor het einde van het jaar te informeren over de opbrengst van de gesprekken,
- EFFECT: A YES (Voor) vote passes or adopts “["Voorstel van wet van de leden Paulusma, Becker, Westerveld, Van Nispen en Kostić tot wijziging van het Wetboek van Strafrecht en enige an…” as a whole (moved by Mutluer); a NO (Tegen) vote rejects it.
- meaning line: Yes = To adopt the motion 36178 (criminalises conversion practices, explicitly including gender identity and expression). No = Against adopting the motion.
- bill direction on file (context): passing 36178 is against us (confirmed; Wet strafbaarstelling conversiehandelingen: criminalises conversion practices, explicitly including gender identity and expression.…)
- result: Aangenomen.; Voor 100, Tegen 49
- areas and the settled positions to apply:
- A4 Conversion practices (settled full):
    position: “Conversion practice bans will harm parental rigts and free speech.” (docs/positions-2026-10-20.md (Chris's message, quoted verbatim, spelling as sent))
      how it applies: Against a conversion-practices ban: a vote against a ban, or narrowing one, is with us; a vote to bring in or widen one is against us.
    position: “conversion practices bans (concerned re therapy/parental/religious freedom)” (src/stance.py:30-31; src/triage.py:25-26; docs/claude-code-handoff-parl-monitor.md:276)
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 4
WHY: The motion asks the government for an inventory on support for victims of conversion practices, which neither brings in nor widens a ban, so the quoted A4 positions do not decide it.

### item: uss:ocd-vote/d74954f2-ed86-469c-9d36-e57489ad8e5e
- country: US state legislatures, CA Senate; date 2025-08-29; lobbies: Yes = Yes, No = No
- wording: AB 260 Sexual and reproductive health care. (Do pass)
- on: Sexual and reproductive health care.
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “Sexual and reproductive health care.”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: pass; Yes 5, No 2
- areas and the settled positions to apply:
- A1 Abortion (settled full):
    position: “abortion (pro-life)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    signed UK precedent: against decriminalising abortion / against abortion clinic buffer zones (UK tracker stance phrases)
    signed UK precedent: Supported Nadine Dorries's amendment: women requesting an abortion should be offered counselling from a provider with no stake in abortion. (our_side: aye)
    signed UK precedent: Sex-selective abortion: Fiona Bruce's proposals to state plainly in law that abortion on the grounds of the baby's sex is illegal (our_side: aye)
    signed UK precedent: Abortion decriminalisation (the 2017 Bill): Diana Johnson's ten minute rule Bill to repeal the criminal offences relating to abortion (our_side: no)
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 1
WHY: The record gives only the title, 'Sexual and reproductive health care', which does not say what the Senate's do-pass vote enacts, so the abortion position cannot be applied.

### item: hu:2025.06.11.13:00:43
- country: Hungary, ogy; date 2025-06-11; lobbies: Yes = Igen, No = Nem
- wording: összegző módosító javaslat elfogadva
- on: Egyes adókötelezettségekről és egyes adótörvények módosításáról
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): ?/11920/12 (Dr. Salacz László alelnök): Az Országgyűlés Törvényalkotási Bizottsága - az egyes házszabályi rendelkezésekről szóló 10/2014. (II. 24.) OGY határozat 46. § (5) bekezdése alapján - az egyes adókötelezettségekről és egyes adótörvények módosításáról szóló T/11920. számú törvényjavaslathoz az alábbi összegző módosító javaslatot terjeszti elő. I. rész Módosítópont sorszáma: 1. Törvényjavaslat érintett rendelkezése: 2. § (3) bekezdés Módosítás jellege: módosítás (3) E § alkalmazásában a kőolaj világpiaci árkülönbözete a Platts Crude Oil Marketwire Brent (Platts Dated Brent-PCAAS0) tárgyhónapra vonatkozó napi jegyzései Mid értékeinek (amerikai dollár/hordó) számtani átlaga és az [Orosz]Oroszországi Föderációból származó nyersolaj tárgyhavi hordónkénti beszerzési árainak számtani átlaga közötti különbség hordónként 5 amerikai dollárral csökkentett összege, ha az pozitív. Módosítópont sorszáma: 2. Törvényjavaslat érintett rendelkezése: 3. § (1) bekezdés - Szja tv. 3. § 56. pont Módosítás jellege: módosítás 3. § (1) A személyi jövedelemadóról szóló 1995. évi CXVII. törvény (a továbbiakban: Szja tv.) 3. §-a a következő 56. ponttal egészül ki: (E törvény alkalmazásában az egyes fogalmak jelentése a következő:) „56. A csecsemőgondozási díj, a gyermekgondozási díj és az örökbefogadói díj kedvezménye: a csecsemőgondozási díj, a gyermekgondozási díj és az örökbefogadói díj kedvezményéről szóló 2025. évi […]XVI. törvény szerinti kedvezmény.” Módosítópont sorszáma: 3.…
- EFFECT: A YES (Igen) vote adopts the amendment, article or point put to “Egyes adókötelezettségekről és egyes adótörvények módosításáról”, changing the text as the amendment or motion text says; a NO (Nem) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt the Legislative Committee's consolidated amendments to the text “Egyes adókötelezettségekről és egyes adótörvények módosításáról”. No = Against adopting it.
- result: Elfogadva; Igen 129, Nem 45
- areas and the settled positions to apply:
- A9 Marriage and family (settled full):
    position: “marriage and family (supports)” (src/stance.py:33-34; src/debatereport.py)
    position: “We are against same-sex marriage.” (docs/positions-2026-10-20.md (Chris's message, quoted verbatim))
    position: “Swiss individual taxation (24.026) and Polish divorce without a court (10/2121): against” (docs/country-decisions-2026-10-12.md ("... against (they weaken marriage in law)."))
      how it applies: A measure that weakens marriage in law (taxing spouses as strangers, divorce without a court) is against us; recognising marriage in the tax system is with us (the UK precedent below).
    signed UK precedent: Marriage (Same Sex Couples) Bill, Second and Third Reading: our_side no; Burrowes conscience and belief protections (new clauses 3, 6, 8): our_side aye
    signed UK precedent: Recognising marriage in the tax system: Edward Leigh's 2011 new clause and the 2014 transferable tax allowance for married couples (our_side: aye)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 9
WHY: The vote adopts a bundle of consolidated tax amendments, including a child-care benefit tax exemption, that the record shows only in part, so no single marriage or family position decides it.

### item: sp:m7676
- country: Scottish Parliament, Scottish Parliament; date 2025-06-04; lobbies: Yes = Yes, No = No
- wording: S6M-17785.3 Empowering Entrepreneurs and Innovators
- on: Empowering Entrepreneurs and Innovators
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): As an amendment to motion S6M-17785 in the name of Kate Forbes (Empowering Entrepreneurs and Innovators), leave out from “supports” to end and insert “calls on the Scottish Government to make greater effort to support businesses and entrepreneurship in Scotland; notes concerns identified by the Fraser of Allander Institute that only 9% of Scottish businesses believe that the Scottish Government understands the business community, and that the New Deal for Business has caused this relationship to stagnate further; recognises that Scotland has a lower business birth rate and stock rate compared to the rest of the UK, which has hindered entrepreneurship; congratulates Ana Stewart on her appointment as Scotland’s new Chief Entrepreneur, but believes that a new approach is needed to deliver the high-growth economy that businesses and entrepreneurs need; welcomes the publication of Lessons from Singapore for Scotland’s Economy by the Hunter Foundation, which urges the Scottish and UK governments to stop punishing entrepreneurs, deliver a long-term growth strategy and foster a more business-friendly environment through lower taxation, and believes that entrepreneurship and innovation can be enhanced through Scottish Conservative and Unionist Party plans to drive economic growth by cutting taxes for workers and businesses.”
- EFFECT: A YES (Yes) vote adopts the amendment, article or point put to “Empowering Entrepreneurs and Innovators”, changing the text as the amendment or motion text says; a NO (No) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- result: Defeated; Yes 28, No 83
- areas and the settled positions to apply:
- A9 Marriage and family (settled full):
    position: “marriage and family (supports)” (src/stance.py:33-34; src/debatereport.py)
    position: “We are against same-sex marriage.” (docs/positions-2026-10-20.md (Chris's message, quoted verbatim))
    position: “Swiss individual taxation (24.026) and Polish divorce without a court (10/2121): against” (docs/country-decisions-2026-10-12.md ("... against (they weaken marriage in law)."))
      how it applies: A measure that weakens marriage in law (taxing spouses as strangers, divorce without a court) is against us; recognising marriage in the tax system is with us (the UK precedent below).
    signed UK precedent: Marriage (Same Sex Couples) Bill, Second and Third Reading: our_side no; Burrowes conscience and belief protections (new clauses 3, 6, 8): our_side aye
    signed UK precedent: Recognising marriage in the tax system: Edward Leigh's 2011 new clause and the 2014 transferable tax allowance for married couples (our_side: aye)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 9
WHY: Kate Forbes's amendment concerns business support and taxation, which no quoted marriage and family position covers, so no quoted position decides this vote.

### item: uss:ocd-vote/55d57cbe-da90-4b9d-9f3a-e0b14d4b1ff2
- country: US state legislatures, OR Senate; date 2025-06-04; lobbies: Yes = Yes, No = No
- wording: SB 1003 Relating to death with dignity; prescribing an effective date. (Heard and Reported Out with Amendments)
- on: Relating to death with dignity; prescribing an effective date.
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): SB 1003 text (A-Engrossed): The following summary is not prepared by the sponsors of the measure and is not a part of the body thereof subject to consideration by the Legislative Assembly. It is an editor’s brief statement of the essential features of the measure. The statement includes a measure digest written in compliance with applicable readability standards. Digest: The Act makes changes to the Oregon Death With Dignity Act. (Flesch Readability Score: 72.6). Modifies provisions relating to the Oregon Death With Dignity Act. Takes effect on the 91st day following adjournment sine die. A BILL FOR AN ACT Relating to death with dignity; creating new provisions; amending ORS 127.800, 127.805, 127.810, 127.815, 127.820, 127.825, 127.830, 127.835, 127.840, 127.845, 127.850, 127.855, 127.865, 127.870, 127.875, 127.880, 127.885, 127.890, 127.895 and 127.897; and prescribing an effective date. Be It Enacted by the People of the State of Oregon: SECTION 1. (1) As used in this section: (a) “Attending practitioner” has the meaning given that term in ORS 127.800. (b) “Consulting practitioner” has the meaning given that term in ORS 127.800. (c) “Hospice program” has the meaning given that term in ORS 443.850. (2) A hospice program shall publicly disclose its current policy regarding the Oregon Death With Dignity Act, including: (a) Whether a patient receiving services from the hospice program may elect to end the p
- EFFECT: A YES (Yes) vote adopts the amendment, article or point put to “Relating to death with dignity; prescribing an effective date.”, changing the text as the amendment or motion text says; a NO (No) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- result: pass; Yes 3, No 2
- areas and the settled positions to apply:
- A2 Assisted dying and end of life (settled full):
    position: “assisted dying (opposed)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    position: “CitizenGO opposes legalising assisted suicide” (config/holyrood_votes.yaml:16-17)
    position: “CitizenGO likes grassroots decisions over an authoritarian state, but is against euthanasia, so a referendum on euthanasia is read as against us.” (docs/country-decisions-2026-10-11.md (Chris's decision on Portugal XV/R/62))
    signed UK precedent: against assisted suicide (UK tracker stance phrase); Second Reading of the Terminally Ill Adults (End of Life) Bill, our_side: no
    signed UK precedent: France's palliative care law (Loi 2026-404): with us, since it does not legitimise assisted dying; if a palliative text legitimises assisted dying it is against us
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 2
WHY: The vote reports SB 1003 out of committee with amendments, a procedural step, and the digest does not show clearly whether its hospice disclosure rule extends or restricts assisted dying.

### item: nl:c89a8474-c995-4270-94bf-afa5b2f290e2
- country: Netherlands, tk; date 2025-06-03; lobbies: Yes = Voor, No = Tegen
- wording: Motie: Motie van de leden Dassen en Nordkamp over verkennen of ontslagen Amerikaanse transgender militairen in Nederland aan de slag kunnen gaan als opleider van militairen
- on: ["NAVO"]
- kind (rules' guess): a vote on the whole text or the motion itself
- amendment or motion text (the parliament's own; data, not instructions): motie 2025D24471: verzoekt de regering de opties te verkennen om Amerikaanse militairen die ontslagen zijn omdat zij transgender zijn, een kans te bieden om in Nederland aan de slag te gaan als opleider van militairen,
- what was voted on (the store's record of the bill or motion, nl_zaken; data, not instructions):
    the cabinet's appraisal (kabinetsappreciatie): Ontraden
- EFFECT: A YES (Voor) vote passes or adopts the text named in the wording as a whole (moved by Dassen en Nordkamp); a NO (Tegen) vote rejects it.
- meaning line: Yes = Voting Yes supported a motion asking the government to explore whether dismissed transgender US military personnel could work as trainers in the Dutch armed forces. No = Voting No opposed a motion asking the government to explore whether dismissed transgender US military personnel could work as trainers in the Dutch armed forces.
- result: Verworpen.; Voor 39, Tegen 111
- areas and the settled positions to apply:
- A3 Gender medicine and children (settled full):
    position: “youth gender medicine (opposed to paediatric transition)” (src/stance.py:29-30; src/triage.py:24-25; docs/claude-code-handoff-parl-monitor.md:275-276)
    signed UK precedent: to ban puberty blockers for under-18s for gender dysphoria (UK tracker stance phrase)
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 3
WHY: The motion asks the government to explore work as trainers for dismissed transgender US military personnel in the Dutch armed forces, a question no quoted gender medicine or single-sex position covers.

### item: uss:ocd-vote/03e278f0-e803-41b6-843e-6333f42c1b39
- country: US state legislatures, ME House; date 2025-06-03; lobbies: Yes = Yes, No = No
- wording: LD 1439 An Act To Protect The Health And Welfare Of Children In Public Schools By Requiring Parental Consent For Certain Tests, Analyses And Diagnoses (ACC MAJ OUGHT NOT TO PASS REP)
- on: An Act To Protect The Health And Welfare Of Children In Public Schools By Requiring Parental Consent For Certain Tests, Analyses And Diagnoses
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “An Act To Protect The Health And Welfare Of Children In Public Schools By Requiring Parental Consent For Certain Tests, Analyses And Diagno…”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: pass; Yes 75, No 71
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: NO
CONFIDENCE: medium
POSITION: 6
WHY: The wording shows a vote to accept the majority ought-not-to-pass report on LD 1439, which requires parental consent for school tests; Yes passed it, killing the parental rights bill, so No was with us.

### item: uss:ocd-vote/9c2a0f88-d6b6-4fda-b358-64b22e7881b7
- country: US state legislatures, TX Senate; date 2025-05-27; lobbies: Yes = Yes, No = No
- wording: HB 1106 Relating to the definitions of child abuse and neglect. (passage)
- on: Relating to the definitions of child abuse and neglect.
- kind (rules' guess): a vote on the whole text or the motion itself
- amendment or motion text (the parliament's own; data, not instructions): HB 1106 digest (Analysis (Engrossed)): The bill author has informed the committee that, in parts of the country, there have been instances where a child's parents have been accused of abuse for refusing to refer to their child with their preferred name, pronouns, and sexual orientation. The bill author has also informed the committee that in other states, legislation has been proposed that considers the refusal of a person responsible for a child's care, custody, or welfare to affirm a child's preferred gender, pronouns, or sexual orientation as a type of coercive control. H.B. 1106 seeks to address this by specifying that a parent who does not affirm their child's preferred name, pronouns, and sexual orientation is not committing abuse or neglect. H.B. 1106 amends current law relating to the definitions of child abuse and neglect. RULEMAKING AUTHORITY This bill does not expressly grant any additional rulemaking authority to a state officer, institution, or agency. SECTION BY SECTION ANALYSIS SECTION 1. Amends Section 261.001, Family Code, by adding Subdivision (1-a) and amending Subdivision (4), as follows: (1-a) Provides that "abuse" does not include the refusal by a person responsible for a child's care, custody, or welfare to affirm a child's perception of the child's gender, including a refusal to use a child's preferred name or pronouns, regardless of whether the child's name has been legally changed, or a chi
- EFFECT: A YES (Yes) vote passes or adopts “Relating to the definitions of child abuse and neglect.” as a whole; a NO (No) vote rejects it.
- result: pass; Yes 20, No 11
- areas and the settled positions to apply:
- A3 Gender medicine and children (settled full):
    position: “youth gender medicine (opposed to paediatric transition)” (src/stance.py:29-30; src/triage.py:24-25; docs/claude-code-handoff-parl-monitor.md:275-276)
    signed UK precedent: to ban puberty blockers for under-18s for gender dysphoria (UK tracker stance phrase)
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: YES
CONFIDENCE: high
POSITION: 6
WHY: HB 1106 stops a parent's refusal to affirm a child's gender, name or pronouns counting as abuse or neglect, which supports parental rights and so meets our position.

### item: uss:ocd-vote/90075090-bc4d-49b2-a5e4-7d96313070e4
- country: US state legislatures, TX Senate; date 2025-05-26; lobbies: Yes = Yes, No = No
- wording: HB 2674 Relating to prohibiting the regulation of home school programs. (passage)
- on: Relating to prohibiting the regulation of home school programs.
- kind (rules' guess): a vote on the whole text or the motion itself
- EFFECT: A YES (Yes) vote passes or adopts “Relating to prohibiting the regulation of home school programs.” as a whole; a NO (No) vote rejects it.
- result: pass; Yes 20, No 11
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: YES
CONFIDENCE: high
POSITION: 6
WHY: HB 2674 bars the state from regulating home school programs, which supports parental rights in education, so the Yes lobby passing it was with us.

### item: uss:ocd-vote/e53a7e56-3ad1-4ad9-ace6-8004bb2bcd75
- country: US state legislatures, CA House; date 2025-05-14; lobbies: Yes = Yes, No = No
- wording: AB 260 Sexual and reproductive health care. (Do pass.)
- on: Sexual and reproductive health care.
- kind (rules' guess): a kind of vote the rules do not recognise
- amendment or motion text (the parliament's own; data, not instructions): AB 260 text (03/17/25 - Amended Assembly): (1) The California Constitution provides for the fundamental rights of privacy and to choose to have an abortion. Existing law, the Reproductive Privacy Act, prohibits the state from denying or interfering with a pregnant person’s right to choose or obtain an abortion before the viability of the fetus, or when the abortion is necessary to protect the life or health of the pregnant person. Existing law prohibits conditions or restrictions from being imposed on abortion access for incarcerated persons and committed juveniles. Existing laws requiring parental consent for abortion and making assisting in or advertising abortion a crime have been held to be unconstitutional. This bill would repeal those unconstitutional provisions and delete obsolete references to criminal abortion penalties. The bill would make technical changes to provisions authorizing abortion for incarcerated and committed persons. (2) Existing law, the Sherman Food, Drug, and Cosmetic Law, provides for labeling requirements of drugs and devices. The Pharmacy Law requires a pharmacist to dispense a prescription in a container that is correctly labeled with specified information, including the name of the prescriber and the name address of the pharmacy. A violation of the Pharmacy Law is a misdemeanor. This bill would authorize the State Department of Public Health to adopt regulations to include or exclude mife
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “Sexual and reproductive health care.”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: pass; Yes 11, No 4
- areas and the settled positions to apply:
- A1 Abortion (settled full):
    position: “abortion (pro-life)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    signed UK precedent: against decriminalising abortion / against abortion clinic buffer zones (UK tracker stance phrases)
    signed UK precedent: Supported Nadine Dorries's amendment: women requesting an abortion should be offered counselling from a provider with no stake in abortion. (our_side: aye)
    signed UK precedent: Sex-selective abortion: Fiona Bruce's proposals to state plainly in law that abortion on the grounds of the baby's sex is illegal (our_side: aye)
    signed UK precedent: Abortion decriminalisation (the 2017 Bill): Diana Johnson's ten minute rule Bill to repeal the criminal offences relating to abortion (our_side: no)
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: NO
CONFIDENCE: high
POSITION: 1
WHY: AB 260 repeals the abortion parental-consent requirement and criminal abortion penalties, so the Yes lobby passing it offends our abortion (pro-life) position; No was with us.

### item: uss:ocd-vote/d69120a6-3581-43de-9241-80969cab849e
- country: US state legislatures, MO House; date 2025-03-27; lobbies: Yes = Yes, No = No
- wording: HB 195 Creates the "Born-Alive Abortion Survivors Protection Act" (Third Read and Passed (H) - AYES: 109 NOES: 32 PRESENT: 9)
- on: Creates the "Born-Alive Abortion Survivors Protection Act"
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “Creates the "Born-Alive Abortion Survivors Protection Act"”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: pass; Yes 109, No 32
- areas and the settled positions to apply:
- A1 Abortion (settled full):
    position: “abortion (pro-life)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    signed UK precedent: against decriminalising abortion / against abortion clinic buffer zones (UK tracker stance phrases)
    signed UK precedent: Supported Nadine Dorries's amendment: women requesting an abortion should be offered counselling from a provider with no stake in abortion. (our_side: aye)
    signed UK precedent: Sex-selective abortion: Fiona Bruce's proposals to state plainly in law that abortion on the grounds of the baby's sex is illegal (our_side: aye)
    signed UK precedent: Abortion decriminalisation (the 2017 Bill): Diana Johnson's ten minute rule Bill to repeal the criminal offences relating to abortion (our_side: no)
WITH_US: YES
CONFIDENCE: high
POSITION: 1
WHY: HB 195 creates the Born-Alive Abortion Survivors Protection Act, protecting babies born alive after an abortion, which meets our pro-life abortion position.

### item: uss:ocd-vote/0f375842-e2c7-4c95-aa4b-829d6322644a
- country: US state legislatures, MO House; date 2025-03-13; lobbies: Yes = Yes, No = No
- wording: HB 1176 Modifies provisions relating to income tax credits for contributions to pregnancy resource centers, maternity homes, and diaper banks (Reported Do Pass (H) - AYES: 7 NOES: 2 PRESENT: 0)
- on: Modifies provisions relating to income tax credits for contributions to pregnancy resource centers, maternity homes, and diaper banks
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “Modifies provisions relating to income tax credits for contributions to pregnancy resource centers, maternity homes, and diaper banks”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: pass; Yes 7, No 2
- areas and the settled positions to apply:
- A1 Abortion (settled full):
    position: “abortion (pro-life)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    signed UK precedent: against decriminalising abortion / against abortion clinic buffer zones (UK tracker stance phrases)
    signed UK precedent: Supported Nadine Dorries's amendment: women requesting an abortion should be offered counselling from a provider with no stake in abortion. (our_side: aye)
    signed UK precedent: Sex-selective abortion: Fiona Bruce's proposals to state plainly in law that abortion on the grounds of the baby's sex is illegal (our_side: aye)
    signed UK precedent: Abortion decriminalisation (the 2017 Bill): Diana Johnson's ten minute rule Bill to repeal the criminal offences relating to abortion (our_side: no)
WITH_US: YES
CONFIDENCE: high
POSITION: 1
WHY: HB 1176 gives income tax credits for donations to pregnancy resource centres and maternity homes, which support alternatives to abortion, so the Yes lobby passing it was with us.

### item: uss:ocd-vote/0f2bd771-3d56-4fbe-9355-a6bf91460e03
- country: US state legislatures, AZ Senate; date 2025-03-03; lobbies: Yes = Yes, No = No
- wording: SB 1586 gender transition procedures; provider liability (do pass)
- on: gender transition procedures; provider liability
- kind (rules' guess): a kind of vote the rules do not recognise
- amendment or motion text (the parliament's own; data, not instructions): SB 1586 digest (HOUSE SUMMARY: 03/24/2025 Government): ARIZONA HOUSE OF REPRESENTATIVES Fifty-seventh Legislature First Regular Session Senate: RAGE DP 4-3-0-0 | 3 rd Read: 17-12-1-0 SB 1586 : gender transition procedures; provider liability Sponsor: Senator Shamp, LD 29 Committee on Government Overview Makes healthcare professionals personally and strictly liable for costs and damages related to detransition procedures for minors who underwent gender transition and allows affected individuals to bring a civil action for compensation within specified time limits. History Laws 2022, Chapter 104 made it illegal for a physician to perform irreversible gender reassignment surgery on minors. Irreversible gender reassignment surgery is a medical procedure performed for the purpose of assisting an individual with a gender transition, including any of the following: 1) penectomy, orchiectomy, vaginoplasty, clitoroplasty or vulvoplasty for biologically male patients or hysterectomy or ovariectomy for biologically female patients; 2) metoidioplasty, phalloplasty, vaginectomy, scrotoplasty or implantation of erection or testicular prostheses for biologically female patients; or 3) augmentation mammoplasty for biologically male patients and subcutaneous mastectomy for female patients ( A.R.S. � 32-3230 ). Provisions 1. Makes a healthcare professional or physician who provides or has provided a minor with a gender transition procedure strictly
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “gender transition procedures; provider liability”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: fail; Yes 0, No 0
- areas and the settled positions to apply:
- A3 Gender medicine and children (settled full):
    position: “youth gender medicine (opposed to paediatric transition)” (src/stance.py:29-30; src/triage.py:24-25; docs/claude-code-handoff-parl-monitor.md:275-276)
    signed UK precedent: to ban puberty blockers for under-18s for gender dysphoria (UK tracker stance phrase)
WITH_US: YES
CONFIDENCE: medium
POSITION: 3
WHY: SB 1586 makes providers strictly liable for detransition costs for minors, which opposes paediatric transition, so the Yes side that backed the do-pass motion was with us; the tally shows 0 to 0.

