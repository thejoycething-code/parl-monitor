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

### item: cl:camara-22057
- country: Chile, camara; date 2021-04-20; lobbies: Yes = Afirmativo, No = En contra
- wording: Boletín N° 7736-11 Literal e) del artículo 16 B, contenido en el numeral 4) del artículo primero, con las modificaciones propuestas por la Comisión de Salud en su segundo informe.
- on: Derecho a optar voluntariamente para recibir asistencia médica con el objeto de acelerar la muerte en caso de enfermedad terminal e incurable.
- kind (rules' guess): an amendment, an article or one point
- what was voted on (the store's record of the bill or motion, cl_bills, cl_resolutions; data, not instructions):
    subjects: ASISTENCIA MÉDICA, EUTANASIA
- EFFECT: A YES (Afirmativo) vote adopts article 16 (moved by Muñoz D'Albora, Adriana, Rivas Sánchez, Gaspar) to “Derecho a optar voluntariamente para recibir asistencia médica con el objeto de acelerar la muerte en caso de enfermedad terminal e incurab…”, changing the text as the amendment or motion text says; a NO (En contra) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = A Yes approved part e) of article 16 B of the euthanasia bill, with the health committee's amendments, on medical help to hasten death. No = A No refused to approve that clause in the health committee's amended form.
- bill direction on file (context): passing 7736-11 is against us (confirmed; Euthanasia, the matrix bill: 'asistencia médica con el objeto de acelerar la muerte' (config/bill_directions.yaml: “CitizenGO opposes legalising assisted…)
- result: Aprobado; Afirmativo 75, En contra 67
- the reader's note on file: An amendment, an article or one point ('Boletín N° 7736-11 Literal e) del artículo 16 B, contenido en el numeral 4) del artículo primero, con las modificaciones'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- areas and the settled positions to apply:
- A2 Assisted dying and end of life (settled full):
    position: “assisted dying (opposed)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    position: “CitizenGO opposes legalising assisted suicide” (config/holyrood_votes.yaml:16-17)
    position: “CitizenGO likes grassroots decisions over an authoritarian state, but is against euthanasia, so a referendum on euthanasia is read as against us.” (docs/country-decisions-2026-10-11.md (Chris's decision on Portugal XV/R/62))
    signed UK precedent: against assisted suicide (UK tracker stance phrase); Second Reading of the Terminally Ill Adults (End of Life) Bill, our_side: no
    signed UK precedent: France's palliative care law (Loi 2026-404): with us, since it does not legitimise assisted dying; if a palliative text legitimises assisted dying it is against us
WITH_US: NO
CONFIDENCE: high
POSITION: 2
WHY: A Yes adopts a right to medical help to hasten death in terminal illness, which legalises assisted dying and offends the opposition to assisted dying (area 2).

### item: sv:sv-8EA85F9B-8693-4E9A-8AE4-F493C520BE2D
- country: El Salvador, al; date 2021-03-25; lobbies: Yes = Sí, No = No
- wording: CULTURA DICTAMEN #112 FAVORABLE: Iniciativa de diputados del Grupo Parlamentario del FMLN, en el sentido se reforme el Art. 47, de la Ley General de Educación, a efecto de establecer dentro del currículo nacional, como asignatura obligatoria, la materia de informática, a fin de potenciar y fomentar su aprendizaje desde la educación inicial y en todos los niveles del proceso educativo.
- on: Iniciativa de diputados del Grupo Parlamentario del FMLN, en el sentido se reforme el Art. 47, de la Ley General de Educación, a efecto de establecer dentro del currículo nacional, como asignatura obligatoria, la materia de informática, a fin de potenciar y fomentar su aprendizaje desde la…
- kind (rules' guess): an amendment, an article or one point
- what was voted on (the store's record of the bill or motion, sv_dictamenes; data, not instructions):
    committee: Cultura y Educación, report Favorable
- EFFECT: A YES (Sí) vote adopts article 47 to “Iniciativa de diputados del Grupo Parlamentario del FMLN, en el sentido se reforme el Art. 47, de la Ley General de Educación, a efecto de…”, changing the text as the amendment or motion text says; a NO (No) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt the amendment or part put to the vote (“CULTURA DICTAMEN #112 FAVORABLE: Iniciativa de diputados del Grupo…”) on the text “Iniciativa de diputados del Grupo Parlamentario del FMLN, en el… No = Against adopting it, leaving the text as it stood.
- result: Sí 50, No 0
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 
WHY: A compulsory computing subject in the curriculum touches no quoted position, and the parental rights position does not reach it, so the record does not decide it.

### item: uss:ocd-vote/8fd69b55-1c02-47bc-a209-ae82bdb4ac85
- country: US state legislatures, HI Senate; date 2021-03-19; lobbies: Yes = Yes, No = No
- wording: SR 8 CONVENING A TASK FORCE TO ADDRESS IMPLEMENTATION OF HAWAII'S STATE LAW COROLLARY TO TITLE IX TO STRENGTHEN HAWAII'S EFFORTS TO END CAMPUS-BASED SEXUAL VIOLENCE AND GENDER DISCRIMINATION. (The committee(s) on HRE recommend(s) that the measure be PASSED, WITH AMENDMENTS.)
- on: CONVENING A TASK FORCE TO ADDRESS IMPLEMENTATION OF HAWAII'S STATE LAW COROLLARY TO TITLE IX TO STRENGTHEN HAWAII'S EFFORTS TO END CAMPUS-BASED SEXUAL VIOLENCE AND GENDER DISCRIMINATION.
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): SR 8 text (SR8_SD2): THE SENATE S.R. NO. THIRTY-FIRST LEGISLATURE, 2021 S.D. 2 STATE OF HAWAII SENATE RESOLUTION CONVENING A TASK FORCE TO ADDRESS IMPLEMENTATION OF HAWAII'S STATE LAW COROLLARY TO TITLE IX TO STRENGTHEN HAWAII'S EFFORTS TO END CAMPUS-BASED SEXUAL VIOLENCE AND GENDER DISCRIMINATION. WHEREAS, Title IX of the federal Education Amendments of 1972, renamed in 2002 as the Patsy T. Mink Equal Opportunity in Education Act in honor of its principal author, former Hawaii Congresswoman Patsy Takemoto Mink, states that "[n]o person in the United States shall, on the basis of sex, be excluded from participation in, be denied the benefits of, or be subjected to discrimination under any education program or activity receiving Federal financial assistance"; and WHEREAS, the Office for Civil Rights (OCR) within the United States Department of Education (USDOE) enforces Title IX by, among other methods, investigating complaints and issuing informal guidance to educational programs; and WHEREAS, in 2011, OCR issued a nineteen-page "Dear Colleague" letter clarifying that Title IX prohibits sexual harassment as well as sexual violence and setting out in detail the key requirements that must be followed by educational programs in response to complaints of sexual harassment and sexual violence; and WHEREAS, in 2014, as a follow-up to the 2011 "Dear Colleague" letter, OCR issued a Question and Answer docu
- EFFECT: A YES (Yes) vote adopts the amendment, article or point put to “CONVENING A TASK FORCE TO ADDRESS IMPLEMENTATION OF HAWAII'S STATE LAW COROLLARY TO TITLE IX TO STRENGTHEN HAWAII'S EFFORTS TO END CAMPUS-B…”, changing the text as the amendment or motion text says; a NO (No) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- result: pass; Yes 3, No 0
- areas and the settled positions to apply:
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 
WHY: A campus sexual violence task force touches no quoted position; single-sex spaces are not engaged by the resolution as shown, so the record does not decide it.

### item: es:congreso-14-85-1
- country: Spain, congreso; date 2021-03-18; lobbies: Yes = Sí, No = No
- wording: Proposición de Ley Orgánica de regulación de la eutanasia. Votación en bloque de las enmiendas.
- on: Enmiendas del Senado.
- kind (rules' guess): an amendment, an article or one point
- EFFECT: A YES (Sí) vote adopts the amendment, article or point put to “Enmiendas del Senado.”, changing the text as the amendment or motion text says; a NO (No) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt the amendment or part put to the vote (“Proposición de Ley Orgánica de regulación de la eutanasia. Votación…”) on the text “Proposición de Ley Orgánica de regulación de la eutanasia.… No = Against adopting it, leaving the text as it stood.
- result: Sí 198, No 142
- areas and the settled positions to apply:
- A2 Assisted dying and end of life (settled full):
    position: “assisted dying (opposed)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    position: “CitizenGO opposes legalising assisted suicide” (config/holyrood_votes.yaml:16-17)
    position: “CitizenGO likes grassroots decisions over an authoritarian state, but is against euthanasia, so a referendum on euthanasia is read as against us.” (docs/country-decisions-2026-10-11.md (Chris's decision on Portugal XV/R/62))
    signed UK precedent: against assisted suicide (UK tracker stance phrase); Second Reading of the Terminally Ill Adults (End of Life) Bill, our_side: no
    signed UK precedent: France's palliative care law (Loi 2026-404): with us, since it does not legitimise assisted dying; if a palliative text legitimises assisted dying it is against us
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 
WHY: The record gives only the title of a block vote on Senate amendments to the euthanasia bill, not what they change, so the assisted dying position cannot decide it.

### item: ch:nr-26407
- country: Switzerland, NR; date 2021-03-17; lobbies: Yes = Ja, No = Nein
- wording: Art. 9 Bst. f
- on: Covid-19-Gesetz. Änderung und Zusatzkredit
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): Antrag der Minderheit (Badran Jacqueline, Baumann, Bendahan, Birrer-Heimo, Michaud Gigon, Ryser, Rytz Regula, Wermuth), Ziff. I Art. 9: Bst. f Festhalten | Antrag der Mehrheit, Ziff. I Art. 9: Bst. d, e Festhalten Bst. f Zustimmung zum Beschluss des Ständerates
- what was voted on (the store's record of the bill or motion, ch_businesses; data, not instructions):
    in French: Loi COVID-19. Modification et crédit complémentaire
- EFFECT: A YES (Ja) vote adopts article 9 to “Covid-19-Gesetz. Änderung und Zusatzkredit”, changing the text as the amendment or motion text says; a NO (Nein) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = For the committee majority's proposal on the text “Covid-19-Gesetz. Änderung und Zusatzkredit”. No = For the committee minority's proposal (Badran Jacqueline).
- result: Ja 120, Nein 71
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
POSITION: 
WHY: The text of article 9 letter f is not held, and no quoted marriage position covers Covid-19 law provisions, so the record does not decide the majority's proposal.

### item: ch:nr-26198
- country: Switzerland, NR; date 2021-03-08; lobbies: Yes = Ja, No = Nein
- wording: Art. 17b Abs. 1, 2 und 3
- on: Covid-19-Gesetz. Änderung und Zusatzkredit
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): Antrag der Minderheit (Schneeberger, Aeschi Thomas, Amaudruz, Burgherr, Dettling, Friedli Esther, Gössi, Martullo, Sauter, Tuena), Ziff. I Art. 17b: Abs. 1, 3 Zustimmung zum Entwurf des Bundesrates | Antrag der Mehrheit, Ziff. I Art. 17b: Abs. 1 ... bewilligt werden. Für rückwirkende Anpassungen einer bestehenden Voranmeldung ist ein entsprechendes Gesuch bis am 30. April 2021 bei der kantonalen Amtsstelle einzureichen. Abs. 2, 3 Zustimmung zum Beschluss des Ständerates
- what was voted on (the store's record of the bill or motion, ch_businesses; data, not instructions):
    in French: Loi COVID-19. Modification et crédit complémentaire
- EFFECT: A YES (Ja) vote adopts article 17b to “Covid-19-Gesetz. Änderung und Zusatzkredit”, changing the text as the amendment or motion text says; a NO (Nein) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = For the committee majority's proposal on the text “Covid-19-Gesetz. Änderung und Zusatzkredit”. No = For the committee minority's proposal (gemäss Bundesrat).
- result: Ja 107, Nein 86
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
POSITION: 
WHY: No quoted position covers this Covid-19 law article on pre-notified support, and the marriage positions do not reach it, so the record does not decide it.

### item: ch:nr-26117
- country: Switzerland, NR; date 2021-03-03; lobbies: Yes = Ja, No = Nein
- wording: Antrag der Mehrheit (keine Folge geben)
- on: Nachehelichen Unterhalt dem Wandel der Zeit anpassen
- kind (rules' guess): a kind of vote the rules do not recognise
- amendment or motion text (the parliament's own; data, not instructions): Pa. Iv. 19.457: submitted text: Artikel 125 ZGB ist wie folgt abzuändern: Art. 125 Abs. 1 Die Ehegatten sind mittels Ehevertrag in der Festlegung eines nachehelichen Unterhalts frei. Die Vereinbarung bedarf der öffentlichen Beurkundung. Abs. 2 Fehlt eine Vereinbarung gemäss Absatz 1, kann zwecks Wiedereingliederung in den Arbeitsmarkt ein Unterhalt für die Dauer von maximal zwei Jahren festgesetzt werden. Abs. 3 Liegt keine Vereinbarung im Sinne von Absatz 1 vor, ist nach dem Erreichen des 55. Lebensjahres und einer zwanzigjährigen Ehedauer ein Unterhalt geschuldet, sofern die Wiedereingliederung in den Arbeitsmarkt während der Trennung gescheitert ist. Dieser Unterhalt endet mit der ersten eintretenden Pensionierung einer der Eheleute. Abs. 4 Die Höhe des Unterhalts gemäss den Absätzen 2 und 3 richtet sich nach den am Wohnsitz der unterhaltsberechtigten Person geltenden Ansätzen des betreibungsrechtlichen Existenzminimums für Einzelpersonen.
- what was voted on (the store's record of the bill or motion, ch_businesses; data, not instructions):
    in French: Adapter l'entretien après le divorce au contexte actuel
- EFFECT: A YES (Ja) vote agrees to what the wording puts (moved by Frehner Sebastian), on “Nachehelichen Unterhalt dem Wandel der Zeit anpassen”; a NO (Nein) vote refuses it. The record does not name the kind of vote: read the wording.
- meaning line: Yes = For the committee majority's proposal (keine Folge geben) on the text “Nachehelichen Unterhalt dem Wandel der Zeit anpassen”. No = For the committee minority's proposal (Folge geben).
- result: Ja 117, Nein 68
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
POSITION: 
WHY: Rewriting post-divorce maintenance is not one of the divorce or tax measures the marriage position names, and the record does not show that it weakens marriage in law.

### item: nl:a78d0619-61eb-4cae-ac6f-1592827bc654
- country: Netherlands, tk; date 2021-02-25; lobbies: Yes = Voor, No = Tegen
- wording: Motie: Motie van de leden Van den Berg en Bergkamp over de integrale geboortezorg nauwgezet monitoren
- on: ["Prenatale screening"]
- kind (rules' guess): a vote on the whole text or the motion itself
- amendment or motion text (the parliament's own; data, not instructions): motie 2021D08320: verzoekt de regering, om samen met veldpartijen, de NZa en het RIVM, en zorgverzekeraars integrale geboortezorg nauwgezet te monitoren en hierbij in samenspraak met de bovengenoemde partijen tot indicatoren te komen, waaronder in ieder geval de kwaliteit van zorg aan de zwangere, het gelijke speelveld voor partijen, de keuzevrijheid van de zwangere en de administratieve lasten, en de Kamer hier jaarlijks over te informeren,
- what was voted on (the store's record of the bill or motion, nl_zaken; data, not instructions):
    the cabinet's appraisal (kabinetsappreciatie): Oordeel Kamer
- EFFECT: A YES (Voor) vote passes or adopts “["Prenatale screening"]” as a whole (moved by Van den Berg en Bergkamp); a NO (Tegen) vote rejects it.
- meaning line: Yes = To adopt the motion “Motie: Motie van de leden Van den Berg en Bergkamp over de integrale geboortezorg…”. No = Against adopting the motion.
- result: Aangenomen.; Voor 149, Tegen 0
- areas and the settled positions to apply:
- A1 Abortion (settled full):
    position: “abortion (pro-life)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    signed UK precedent: against decriminalising abortion / against abortion clinic buffer zones (UK tracker stance phrases)
    signed UK precedent: Supported Nadine Dorries's amendment: women requesting an abortion should be offered counselling from a provider with no stake in abortion. (our_side: aye)
    signed UK precedent: Sex-selective abortion: Fiona Bruce's proposals to state plainly in law that abortion on the grounds of the baby's sex is illegal (our_side: aye)
    signed UK precedent: Abortion decriminalisation (the 2017 Bill): Diana Johnson's ten minute rule Bill to repeal the criminal offences relating to abortion (our_side: no)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 
WHY: The motion asks government to monitor integrated maternity care quality and choice without mentioning abortion, which no quoted position covers, so the record does not decide it.

### item: uss:ocd-vote/adc83062-3602-4436-9ffc-703c599a983b
- country: US state legislatures, MT Senate; date 2021-02-25; lobbies: Yes = Yes, No = No
- wording: HB 136 Establish pain-capable unborn child protection act (Do Concur)
- on: Establish pain-capable unborn child protection act
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “Establish pain-capable unborn child protection act”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: pass; Yes 31, No 19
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
WHY: A Yes concurs in the pain-capable unborn child protection act, a pro-life measure protecting unborn children, so it is with us under the abortion position.

### item: fr:an-15-3353
- country: France, an; date 2021-02-04; lobbies: Yes = Pour, No = Contre
- wording: l'amendement n° 55 de Mme Genevard après l'article premier du projet de loi confortant le respect des principes de la République (première lecture).
- on: Respect des principes de la République
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): amendement n° 55: Amendement de repli. Tous les citoyens français, doivent pouvoir pratiquer leur culte en toute liberté : la liberté religieuse est principe fondamental. Les convictions religieuses sont une affaire de conscience et d’expérience personnelles. La discrétion religieuse est une obligation au sein des espaces de service public.
- what was voted on (the store's record of the bill or motion, fr_dossiers; data, not instructions):
    procedure: Projet de loi ordinaire
    tabled by: PA773441
- EFFECT: A YES (Pour) vote adopts amendment 55 (moved by Mme Genevard) to “Respect des principes de la République”, changing the text as the amendment or motion text says; a NO (Contre) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt amendment 55 to the text “l'amendement n° 55 de Mme Genevard après l'article premier du projet de loi confortant le…”. No = Against adopting it, leaving the text as it stood.
- result: rejeté; Pour 18, Contre 132
- areas and the settled positions to apply:
- A8 Freedom of religion or belief (settled full):
    position: “freedom of religion or belief (defends)” (src/stance.py:33; src/debatereport.py)
    position: “Religious-symbol bans are all with us, veils included.” (docs/country-decisions-2026-10-12.md)
      how it applies: A ban on religious symbols, headscarves, face veils or burqas is WITH us: a vote to bring one in is with us. It reversed his 11 October call on Belgium. Quebec's Bill 9 (2025), which goes beyond dress to ban religious practice on public premises, stays against us (config/prov_stance.yaml, "Keep the flips, Bill 9 against").
    NOT COVERED (no verdict on this): Blasphemy offences (as area 7).
WITH_US: YES
CONFIDENCE: medium
POSITION: 8
WHY: A Yes adopts a fallback amendment affirming religious liberty but requiring religious discretion in public service spaces, which matches our position that religious-symbol restrictions are with us.

### item: mx:dip-64-616
- country: Mexico, diputados; date 2021-02-03; lobbies: Yes = A favor, No = En contra
- wording: DECRETO POR EL QUE SE REFORMA LA FRACCIÓN X DEL ARTÍCULO 3o. DE LA LEY GENERAL DE PROTECCIÓN DE DATOS PERSONALES EN POSESIÓN DE SUJETOS OBLIGADOS (EN LO GENERAL Y EN LO PARTICULAR)
- kind (rules' guess): a vote on the whole text or the motion itself
- what was voted on (the store's record of the bill or motion, mx_iniciativas, mx_reservas; data, not instructions):
    iniciativa 64/3231 (Presentada por la diputada Ximena Puente de la Mora, PRI., PRI): Que reforma el artículo 3o. de la Ley General de Protección de Datos Personales en Posesión de Sujetos Obligados, para establecer una nueva clasificación y tratamiento exclusivo a los datos personales sensibles.
- EFFECT: A YES (A favor) vote passes or adopts “Que reforma el artículo 3o. de la Ley General de Protección de Datos Personales en Posesión de Sujetos Obligados, para establecer una nueva…” as a whole; a NO (En contra) vote rejects it.
- meaning line: Yes = To approve the text “DECRETO POR EL QUE SE REFORMA LA FRACCIÓN X DEL ARTÍCULO 3o. DE LA LEY GENERAL DE…” in general and in its articles, in one vote. No = Against approving it.
- result: A favor 461, En contra 0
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
WITH_US: YES
CONFIDENCE: high
POSITION: 7
WHY: A Yes approves the decree creating a new classification and exclusive treatment for sensitive personal data, which strengthens privacy and so meets our position in favour of privacy.

### item: sv:sv-3BCDE00B-1C60-4A72-A4B6-2A95E29B40B8
- country: El Salvador, al; date 2021-01-27; lobbies: Yes = Sí, No = No
- wording: PIEZA 1A FS: Iniciativa de la Corte Suprema de Justicia, en el sentido se prorrogue hasta el 12 de abril de 2021 la entrada en vigencia del Decreto Legislativo n.° 767, de fecha 12 de noviembre de 2020, publicado en el Diario Oficial n.° 233, Tomo n.° 429 de fecha 23 de noviembre de 2020, por medio del cual se crearon nuevas sedes judiciales especializadas de instrucción para una Vida Libre de Violencia y Discriminación para las Mujeres.
- on: Iniciativa de la Corte Suprema de Justicia, en el sentido se prorrogue hasta el 12 de abril de 2021 la entrada en vigencia del Decreto Legislativo n.° 767, de fecha 12 de noviembre de 2020, publicado en el Diario Oficial n.° 233, Tomo n.° 429 de fecha 23 de noviembre de 2020, por medio del cual se c
- kind (rules' guess): a vote on the whole text or the motion itself
- EFFECT: A YES (Sí) vote passes or adopts “Iniciativa de la Corte Suprema de Justicia, en el sentido se prorrogue hasta el 12 de abril de 2021 la entrada en vigencia del Decreto Legi…” as a whole; a NO (No) vote rejects it.
- meaning line: Yes = To pass the text “Iniciativa de la Corte Suprema de Justicia, en el sentido se prorrogue hasta el 12 de…” as a whole. No = Against passing it.
- result: Sí 47, No 0
- areas and the settled positions to apply:
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 
WHY: Extending specialised courts for violence against women touches no quoted position, and single-sex spaces are not engaged, so the record does not decide it.

### item: uss:ocd-vote/7abeec49-2b79-4c1d-8f71-8d6cec8be587
- country: US state legislatures, SD House; date 2021-01-26; lobbies: Yes = Yes, No = No
- wording: HB 1051 maintain the life of any child born alive. (Do Pass Amended)
- on: maintain the life of any child born alive.
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “maintain the life of any child born alive.”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: pass; Yes 10, No 3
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
WHY: A Yes passes the bill to maintain the life of any child born alive, a pro-life measure that meets our abortion (pro-life) position.

### item: sv:sv-FD264B3D-56E2-412B-8AA7-F775EFE31328
- country: El Salvador, al; date 2020-10-29; lobbies: Yes = Sí, No = No
- wording: PIEZA 1A FS: Solicitud de varios diputados, en el sentido se emita pronunciamiento público en ocasión de conmemorarse el 31 de octubre de cada año como "Día Nacional de la Iglesia Evangélica Salvadoreña".
- on: Solicitud de varios diputados, en el sentido se emita pronunciamiento público en ocasión de conmemorarse el 31 de octubre de cada año como "Día Nacional de la Iglesia Evangélica Salvadoreña".
- kind (rules' guess): a vote on the whole text or the motion itself
- EFFECT: A YES (Sí) vote passes or adopts “Solicitud de varios diputados, en el sentido se emita pronunciamiento público en ocasión de conmemorarse el 31 de octubre de cada año como…” as a whole; a NO (No) vote rejects it.
- meaning line: Yes = To pass the text “Solicitud de varios diputados, en el sentido se emita pronunciamiento público en ocasión…” as a whole. No = Against passing it.
- result: Sí 60, No 0
- areas and the settled positions to apply:
- A8 Freedom of religion or belief (settled full):
    position: “freedom of religion or belief (defends)” (src/stance.py:33; src/debatereport.py)
    position: “Religious-symbol bans are all with us, veils included.” (docs/country-decisions-2026-10-12.md)
      how it applies: A ban on religious symbols, headscarves, face veils or burqas is WITH us: a vote to bring one in is with us. It reversed his 11 October call on Belgium. Quebec's Bill 9 (2025), which goes beyond dress to ban religious practice on public premises, stays against us (config/prov_stance.yaml, "Keep the flips, Bill 9 against").
    NOT COVERED (no verdict on this): Blasphemy offences (as area 7).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 
WHY: A commemorative day for one church is neither a religious-symbol ban nor a defence of religious liberty that the quoted positions address, so the record does not decide it.

### item: it:camera-vs18_417_050
- country: Italy, camera; date 2020-10-28; lobbies: Yes = Favorevole, No = Contrario
- wording: Articolo 1 - Votazione Articolo 1 PDL n. 0107
- on: Misure di prevenzione e contrasto della discriminazione e della violenza per motivi fondati sul sesso, sul genere, sull'orientamento sessuale, sull'identità di genere e sulla disabilità
- kind (rules' guess): an amendment, an article or one point
- what was voted on (the store's record of the bill or motion, it_bills; data, not instructions):
    kind of bill: ordinaria, Dep. Boldrini Laura ed altri
- EFFECT: A YES (Favorevole) vote adopts article 1 to “Misure di prevenzione e contrasto della discriminazione e della violenza per motivi fondati sul sesso, sul genere, sull'orientamento sessua…”, changing the text as the amendment or motion text says; a NO (Contrario) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt article 1 of the text “Misure di prevenzione e contrasto della discriminazione e della violenza per motivi…”. No = Against adopting it, leaving the text as it stood.
- result: Approvata; Favorevole 249, Contrario 178
- areas and the settled positions to apply:
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 
WHY: Article 1 is a purpose clause on discrimination grounds that does not touch single-sex spaces, and no quoted position decides gender identity protection, so the record does not decide it.

### item: eu:RCV-9-2020-10-20-118649
- country: European Parliament, plenary; date 2020-10-20; lobbies: Yes = For, No = Against
- wording: REPORT with recommendations to the Commission on the Digital Services Act: Improving the functioning of the Single Market - A9-0181/2020 - Alexander Matthew Agius Saliba - Am 4
- kind (rules' guess): a kind of vote the rules do not recognise
- amendment or motion text (the parliament's own; data, not instructions): Amendment 4 to A9-0181/2020 (Paragraph 16): 16. Considers that the DSA should be based on the European common public values protecting citizens’ rights, consumers and European SMEs, but also going beyond the economic sphere, protecting all fundamental rights in line with the European way of life and should aim to foster the creation of a rich and diverse online ecosystem with a wide range of online services, competitive digital environment, transparency and legal certainty to unlock the full potential of the Digital Single Market;
- EFFECT: A YES (For) vote agrees to what the wording puts, on “REPORT with recommendations to the Commission on the Digital Services Act: Improving the functioning of the Single Market - A9-0181/2020 -…”; a NO (Against) vote refuses it. The record does not name the kind of vote: read the wording.
- result: For 232, Against 450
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
POSITION: 
WHY: The amendment states general values for the Digital Services Act without naming age checks, speech or privacy, so no quoted free speech position plainly decides it.

### item: ch:nr-24895
- country: Switzerland, NR; date 2020-09-15; lobbies: Yes = Ja, No = Nein
- wording: Proposition de la majorité (adopter la motion)
- on: Covid-19-Verordnung familienergänzende Kinderbetreuung vom 20. Mai 2020. Überdenken der Umsetzung
- kind (rules' guess): a vote on the whole text or the motion itself
- amendment or motion text (the parliament's own; data, not instructions): Mo. 20.3917: submitted text: Der Bundesrat wird beauftragt, die im Titel erwähnte Verordnung so anzupassen, dass das Ziel von Artikel 1 in allen Kantonen gleichermassen erreicht wird. Dabei ist insbesondere Artikel 3 dahingehend zu ändern, dass eine flexiblere Umsetzung möglich ist und auch Institutionen berücksichtigt werden, die vom Kanton oder von der Gemeinde Subventionen erhalten, oder gar von der öffentlichen Hand betrieben werden, um so sicherzustellen, dass die lateinischen Kantone ebenfalls von den beschlossenen Massnahmen profitieren können. Eine Anpassung von Artikel 4 ist auch empfehlenswert, um zur Umsetzung des vom Parlament erteilten Auftrags beizutragen und dafür zu sorgen, dass die verschiedenen Infrastrukturen und Institutionen gleich behandelt werden. Eine Minderheit der Kommission (Umbricht Pieren, Gafner, Gutjahr, Haab, Herzog Verena, Hess Erich, Keller Peter, Wasserfallen Christian) beantragt, die Motion abzulehnen.
- what was voted on (the store's record of the bill or motion, ch_businesses; data, not instructions):
    in French: Reconsidérer la mise en oeuvre de l'ordonnance Covid-19 accueil extrafamilial pour enfants du 20 mai 2020
- EFFECT: A YES (Ja) vote passes or adopts “Covid-19-Verordnung familienergänzende Kinderbetreuung vom 20. Mai 2020. Überdenken der Umsetzung” as a whole; a NO (Nein) vote rejects it.
- meaning line: Yes = For the committee majority's proposal (adopter la motion) on the text “Covid-19-Verordnung familienergänzende Kinderbetreuung vom 20. Mai 2020. Überdenken der…”. No = For the committee minority's proposal (to reject).
- result: Ja 117, Nein 67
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
POSITION: 
WHY: A Covid-19 childcare ordinance motion asks government to apply aid equally across cantons, and no quoted marriage or family position addresses such subsidies, so the record does not decide it.

### item: fr:an-15-2831
- country: France, an; date 2020-07-30; lobbies: Yes = Pour, No = Contre
- wording: l'amendement n° 405 de M. Chiche à l'article 2 bis du projet de loi relatif à la bioéthique (deuxième lecture).
- on: Bioéthique
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): amendement n° 405: Cet amendement vise à interpeller le Gouvernement sur l’urgence qui existe en matière de lutte contre l’infertilité. En effet, les constats sont sans appel, l’âge moyen de la première grossesse ne cesse de reculer. Elle intervient, en moyenne, presque 5 ans plus tard qu’il y a 40 ans. Compléter cet article par l’alinéa suivant : « II. - Après l’article L. 312‑1 du code de l’éducation, il est inséré un article L. 312‑1‑1 ainsi rédigé : « Art. L. 312‑1‑1.
- what was voted on (the store's record of the bill or motion, fr_dossiers; data, not instructions):
    procedure: Projet de loi ordinaire
    tabled by: PA345619
- EFFECT: A YES (Pour) vote adopts amendment 405 (moved by M. Chiche) to the text named in the wording, changing the text as the amendment or motion text says; a NO (Contre) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = A Yes voted to adopt amendment 405 to article 2 bis of the bioethics bill. No = A No voted to reject amendment 405, keeping article 2 bis of the bioethics bill unchanged.
- result: rejeté; Pour 12, Contre 56
- areas and the settled positions to apply:
- A10 Surrogacy and embryology (settled full):
    position: “surrogacy (opposed to commercial surrogacy)” (src/stance.py:34; src/triage.py:28; docs/claude-code-handoff-parl-monitor.md:279)
    position: “against embryology and IVF” (docs/positions-2026-10-20.md (Chris's message, quoted verbatim))
      how it applies: Embryology here is embryo research (creating, using or destroying human embryos for research); against IVF: a vote that funds, extends or eases IVF is against us, one that restricts it is with us.
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 
WHY: Amendment 405 concerns action on infertility and the education code, and the text shown does not show that it funds, extends or eases IVF, so the record does not decide it.

### item: at:XXVII/A/593@NR/2020-06-17#1
- country: Austria, NR; date 2020-06-17; lobbies: Yes = Dafür, No = Dagegen
- wording: Abstimmung über die dem Auschussbericht beigedruckten Entschließung 24/AEA
- on: Ein starkes Zeichen gegen Hassverbrechen und Diskriminierung von LGBTIQ-Personen setzen (NEOS)
- kind (rules' guess): a kind of vote the rules do not recognise
- what was voted on (the store's record of the bill or motion, at_items; data, not instructions):
    what it does (the Parliament's description): Antrag der Abgeordneten Yannick Shetty, Kolleginnen und Kollegen betreffend Ein starkes Zeichen gegen Hassverbrechen und Diskriminierung von LGBTIQ-Personen setzen
- EFFECT: A YES (Dafür) vote agrees to what the wording puts (moved by Yannick Shetty), on “Ein starkes Zeichen gegen Hassverbrechen und Diskriminierung von LGBTIQ-Personen setzen (NEOS)”; a NO (Dagegen) vote refuses it. The record does not name the kind of vote: read the wording.
- result: angenommen
- areas and the settled positions to apply:
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 
WHY: A resolution against hate crimes and discrimination against LGBTIQ people is neither single-sex spaces nor sex-based rights as the quoted position names them, so the record does not decide it.

### item: at:XXVII/A/593@XXVII/NRSITZ/36#RU_219677
- country: Austria, NR; date 2020-06-17; lobbies: Yes = Dafür, No = Dagegen
- wording: Unselbständiger Entschließungsantrag der Abgeordneten Yannick Shetty, Kolleginnen und Kollegen betreffend 3. Geschlechtseintrag - VfGH-Erkenntnis endlich umsetzen! (223/UEA)
- on: Ein starkes Zeichen gegen Hassverbrechen und Diskriminierung von LGBTIQ-Personen setzen (NEOS)
- kind (rules' guess): a vote on the whole text or the motion itself
- amendment or motion text (the parliament's own; data, not instructions): UEA XXVII/UEA/223: Unselbständiger Entschließungsantrag der Abgeordneten Yannick Shetty, Kolleginnen und Kollegen betreffend 3. Geschlechtseintrag - VfGH-Erkenntnis endlich umsetzen! Der Nationalrat wolle beschließen: "Die Bundesregierung, insbesondere der Bundesminister für Inneres, wird aufgefor­ dert, alle notwendigen Schritte zu setzen, um das Erkenntnis des Verfassungsge­ richtshofes von Juli 2018 (G77/2017 zu § 2 Abs. 2 Z 3 PStG 2013) vollumfänglich und umgehend umzusetzen. Davon umfasst ist die Aufhebung des Erlasses des ehe­ maligen Innenministers Herbert Kickl, der die Umsetzung des höchstgerichtlichen Ur­ teils verhindert und die Diskriminierung intergeschlechtlicher Personen fortführt."
- EFFECT: A YES (Dafür) vote passes or adopts “Ein starkes Zeichen gegen Hassverbrechen und Diskriminierung von LGBTIQ-Personen setzen (NEOS)” as a whole (moved by Yannick Shetty); a NO (Dagegen) vote rejects it.
- meaning line: Yes = To adopt the resolution motion on the text “Ein starkes Zeichen gegen Hassverbrechen und Diskriminierung von LGBTIQ-Personen setzen…”. No = Against adopting the resolution.
- result: abgelehnt
- areas and the settled positions to apply:
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 
WHY: The resolution asks for implementation of a court ruling on the legal sex entry of intersex people, which the single-sex spaces position does not name, so the record does not decide it.

### item: eu:RCV-9-2020-06-17-114835
- country: European Parliament, plenary; date 2020-06-17; lobbies: Yes = For, No = Against
- wording: PROPOSAL FOR A DECISION on setting up a special committee on foreign interference in all democratic processes in the European Union, including disinformation, and defining its responsibilities, numerical strength and term of office - B9-0190/2020 - Am 4
- kind (rules' guess): a kind of vote the rules do not recognise
- amendment or motion text (the parliament's own; data, not instructions): Amendment 4 to B9-0190/2020 (Paragraph 1 - point (h) a (new)): 1(h)a.to suggest improvements to the support provided to public service media, which do not rely financially on private financing sources and can therefore provide high-quality and impartial information to the general public, while at the same time ensuring and maintaining their independence from political interference;
- EFFECT: A YES (For) vote agrees to what the wording puts, on “PROPOSAL FOR A DECISION on setting up a special committee on foreign interference in all democratic processes in the European Union, includ…”; a NO (Against) vote refuses it. The record does not name the kind of vote: read the wording.
- result: For 140, Against 511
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
POSITION: 
WHY: The amendment urges public service media support independent of political interference, which no quoted free speech position plainly meets or offends, so the record does not decide it.

### item: eu:RCV-9-2020-06-17-114841
- country: European Parliament, plenary; date 2020-06-17; lobbies: Yes = For, No = Against
- wording: PROPOSAL FOR A DECISION on setting up a special committee on foreign interference in all democratic processes in the European Union, including disinformation, and defining its responsibilities, numerical strength and term of office - B9-0190/2020 - Am 6
- kind (rules' guess): a kind of vote the rules do not recognise
- amendment or motion text (the parliament's own; data, not instructions): Amendment 6 to B9-0190/2020 (Recital D): D.whereas foreign interference is used in combination with economic and military pressure to harm European unity, which is, at best, fragile;
- EFFECT: A YES (For) vote agrees to what the wording puts, on “PROPOSAL FOR A DECISION on setting up a special committee on foreign interference in all democratic processes in the European Union, includ…”; a NO (Against) vote refuses it. The record does not name the kind of vote: read the wording.
- result: For 82, Against 593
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
POSITION: 
WHY: The recital on foreign interference and European unity states no measure on speech, privacy or ID checks, so no quoted free speech position plainly decides it.

### item: hu:2020.05.19.14:19:14
- country: Hungary, ogy; date 2020-05-19; lobbies: Yes = Igen, No = Nem
- wording: összegző módosító javaslat elfogadva
- on: A büntetőeljárásról szóló törvény és más kapcsolódó törvények módosításáról
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): ?/9918/5 (Hende Csaba, Elnök): A Törvényalkotási bizottság - az egyes házszabályi rendelkezésekről szóló 10/2014. (II. 24.) OGY határozat 46. § (5) bekezdése alapján - a büntetőeljárásról szóló törvény és más kapcsolódó törvények módosításáról szóló T/9918. számú törvényjavaslathoz az alábbi összegző módosító javaslatot terjeszti elő. Az összegző módosító javaslat 61. és 70. pontjának elfogadásához a jelen lévő országgyűlési képviselők kétharmadának „igen” szavazata szükséges. I. Rész Módosítópont sorszáma: 1. Törvényjavaslat érintett rendelkezése: 1. § b) pont Módosítás jellege: módosítás 1. § A közúti közlekedésről szóló 1988. évi I. törvény b) 20/B. § (2) bekezdés c) pontjában az „emberkereskedelem” szövegrész helyébe az „emberkereskedelem és kényszermunka” szöveg és a „vagyon elleni szándékos bűncselekmény (Btk. 370-376. § és 379-380. §)” szövegrész helyébe a „vagyon elleni szándékos bűncselekmény (Btk. 370-376. §, 380. § és a [büntetőeljárásról szóló törvény és más kapcsolódó törvények módosításáról szóló ]2020. [évi …. törvény hatályba lépéséig ] december 31-éig hatályban volt Btk. 379. §), pénzmosás (Btk. 399. §)” szöveg lép. Módosítópont sorszáma: 2. Törvényjavaslat érintett rendelkezése: 5. § b) pont Módosítás jellege: módosítás 5. § A légiközlekedésről szóló 1995. évi XCVII. törvény b) 23. § (3) bekezdés a) pont ac) alpontjában az „emberkereskedelem” szövegrész helyébe az „emberkereskedelem és kényszermunka” szöveg, a „vagyon elleni szándékos bűncselekmény (Btk.…
- EFFECT: A YES (Igen) vote adopts the amendment, article or point put to “A büntetőeljárásról szóló törvény és más kapcsolódó törvények módosításáról”, changing the text as the amendment or motion text says; a NO (Nem) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt the Legislative Committee's consolidated amendments to the text “A büntetőeljárásról szóló törvény és más kapcsolódó törvények módosításáról”. No = Against adopting it.
- result: Elfogadva; Igen 134, Nem 37
- areas and the settled positions to apply:
- A12 Prostitution, trafficking and sexual exploitation (settled full):
    position: “to recognise coerced and controlled adults as victims of sexual exploitation (UK tracker stance phrase)” (config/vote_tracker.yaml:397)
    position: “Prostitution beyond coerced adults should be banned.” (docs/positions-2026-10-20.md (Chris's message, quoted verbatim))
      how it applies: Coerced adults are victims (the line above); prostitution beyond them should be banned: a vote that licenses, regulates as work or decriminalises it is against us, one that bans or restricts it is with us.
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 
WHY: The consolidated amendments add trafficking and forced labour to offence lists in technical laws, which the quoted sexual exploitation and prostitution positions do not decide, so the record does not decide it.

