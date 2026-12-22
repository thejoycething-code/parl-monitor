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

### item: pt:XIII/79706
- country: Portugal, ar; date 2018-05-29; lobbies: Yes = A favor, No = Contra
- wording: Votação na generalidade:
- on: Regula o acesso à morte medicamente assistida
- kind (rules' guess): a vote on the whole text or the motion itself
- EFFECT: A YES (A favor) vote passes or adopts “Regula o acesso à morte medicamente assistida” as a whole; a NO (Contra) vote rejects it.
- meaning line: Yes = To approve the text “Regula o acesso à morte medicamente assistida” on the general principle (first stage). No = Against approving it in principle.
- result: Rejeitado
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
WHY: The bill would have regulated access to medically assisted death, which meets the settled opposition to legalising assisted dying, so the No lobby was with us.

### item: at:XXVI/AA/17@XXVI/NRSITZ/25#Seite_0091.html
- country: Austria, NR; date 2018-05-17; lobbies: Yes = Dafür, No = Dagegen
- wording: Antrag
- on: Schulorganisationsgesetz, Land- und forstwirtschaftliche Bundesschulgesetz, Schulunterrichtsgesetz und Schulpflichtgesetz 1985 (ÖVP, FPÖ)
- kind (rules' guess): a kind of vote the rules do not recognise
- amendment or motion text (the parliament's own; data, not instructions): AA XXVI/AA/17: Abänderungsantrag der Abgeordneten Mag. Dr. Rudolf Taschner, Wendelin Mölzer, Kolleginnen und Kollegen zu der Regierungsvorlage (107 d.B.): Bundesgesetz, mit dem das Schulorganisationsgesetz, das Land- und forstwirtschaftliche Bundesschulgesetz, das Schulunterrichtsgesetz und das Schulpflichtgesetz 1985 geändert werden Der Nationalrat wolle in zweiter Lesung beschließen: Die Regierungsvorlage (107 d.B.) betreffend das Bundesgesetz, mit dem das Schulorganisationsgesetz, das Land- und forstwirtschaftliehe Bundesschulgesetz, das Schulunterrichtsgesetz und das Schulpflichtgesetz 1985 geändert werden, wird wie folgt geändert: 1. In Art. 4 der Regierungsvorlage (Änderung des Schulpjlichtgesetzes 1985) hat die Z 8 (§ 24 Abs. 4) zu lauten: ,,8. § 24 Abs. 4 lautet: ,,(4) Die Nichterfüllung der in den Abs. 1 bis 3 angeführten Pflichten stellt eine Verwaltungsübertretung dar, die nach Setzung geeigneter Maßnahmen gemäß § 25 Abs. 2 und je nach Schwere der Pflichtverletzung, jedenfalls aber bei ungerechtfertigtem Fernbleiben der Schülerin oder des Schülers vom Unterricht an mehr als drei aufeinander- oder nicht aufeinanderfolgenden Schultagen der neunjährigen allgemeinen Schulpflicht, bei der Bezirksverwaltungsbehörde zur Anzeige zu bringen ist und von dieser mit einer Geldstrafe von 110 € bis zu 440 €, im Fall der Uneinbringlichkeit mit Ersatzfreiheitsstrafe bis zu zwei Wochen zu bestrafen ist." " 2. In Art. 4 der Regierungsvorlage (Ä·nderung des Schulpjlichtgesetzes…
- what was voted on (the store's record of the bill or motion, at_items; data, not instructions):
    what it does (the Parliament's description): Abänderungsantrag der Abgeordneten Mag. Dr. Rudolf Taschner, Wendelin Mölzer, Kolleginnen und Kollegen zu der Regierungsvorlage (107 d.B.): Bundesgesetz, mit dem das Schulorganisationsgesetz, das Land- und forstwirtschaftliche Bundesschulgesetz, das Schulunterrichtsgesetz und das Schulpflichtgesetz 1985 geändert werden
- EFFECT: A YES (Dafür) vote agrees to what the wording puts (moved by Mag. Dr. Rudolf Taschner, Wendelin Mölzer), on “Schulorganisationsgesetz, Land- und forstwirtschaftliche Bundesschulgesetz, Schulunterrichtsgesetz und Schulpflichtgesetz 1985 (ÖVP, FPÖ)”; a NO (Dagegen) vote refuses it. The record does not name the kind of vote: read the wording.
- result: angenommen
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 6
WHY: The amendment sets reporting rules and fines for unjustified school absence; the parental rights position does not settle truancy penalties, and part of the text is cut off.

### item: uss:ocd-vote/d386089f-1c7b-4a04-b509-8bda51316093
- country: US state legislatures, LA Legislature; date 2018-04-10; lobbies: Yes = Yes, No = No
- wording: HB 387 SCHOOLS: Revises the Parents' Bill of Rights for Public Schools (FINAL PASSAGE (#364))
- on: SCHOOLS: Revises the Parents' Bill of Rights for Public Schools
- kind (rules' guess): a vote on the whole text or the motion itself
- amendment or motion text (the parliament's own; data, not instructions): HB 387 digest (Digest of HB387 Original): The digest printed below was prepared by House Legislative Services. It constitutes no part of the legislative instrument. The keyword, one-liner, abstract, and digest do not constitute part of the law or proof or indicia of legislative intent. [R.S. 1:13(B) and 24:177(E)] HB 387 Original 2018 Regular Session Edmonds Abstract: Amends the "Parents' Bill of Rights for Public Schools". Present law provides that the parents of public school children shall have all of the following rights: (1) To examine the textbooks, lesson plans, curriculum and supplemental material used in their child's classroom. (2) Inspect their child's school records, including academic records, medical or health records, records of any mental health counseling, or records of any vocational counseling. (3) To be notified when medical services are being offered to their child. (4) To be notified if a criminal action is deemed to have been committed against their child. (5) To be notified before the school allows law enforcement personnel to question their child. (6) To be notified before their child is taken or removed from the school campus. (7) To request and expect their child's family religious beliefs to be respected. (8) To receive written notice and to opt out of any surveys that include invasive questions about student's sexual experiences or attractions, the student's family beliefs, morality, religi
- EFFECT: A YES (Yes) vote passes or adopts “SCHOOLS: Revises the Parents' Bill of Rights for Public Schools” as a whole; a NO (No) vote rejects it.
- result: pass; Yes 81, No 6
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 6
WHY: The digest recites parents' existing rights but is cut off before the proposed changes, so the record does not show whether the revision strengthens or weakens parental rights.

### item: mx:dip-63-311117
- country: Mexico, diputados; date 2017-12-14; lobbies: Yes = A favor, No = En contra
- wording: De la Comisión de Derechos Humanos, con proyecto de decreto por el que se reforman y adicionan diversas disposiciones de la Ley Federal para prevenir y eliminar la Discriminación (en lo general y en lo particular).
- kind (rules' guess): a vote on the whole text or the motion itself
- what was voted on (the store's record of the bill or motion, mx_iniciativas, mx_reservas; data, not instructions):
    iniciativa 63/4902 (Presentada por la diputada Kathia María Bolio Pinelo, PAN., PAN): Que reforma el artículo 9 de la Ley Federal para prevenir y eliminar la Discriminación, para incluir al acoso como forma de discriminación.
    iniciativa 63/5081 (Presentada por el diputado Benjamín Medrano Quezada, PRI., PRI): Que reforma los artículos 1o. y 15 Sextus de la Ley Federal para prevenir y eliminar la Discriminación, en materia de respeto, protección y promoción de los derechos humanos de las personas transgenéricas, transexuales y travestis.
- EFFECT: A YES (A favor) vote passes or adopts “Que reforma el artículo 9 de la Ley Federal para prevenir y eliminar la Discriminación, para incluir al acoso como forma de discriminación.” as a whole; a NO (En contra) vote rejects it.
- meaning line: Yes = To approve the text “De la Comisión de Derechos Humanos, con proyecto de decreto por el que se reforman y…” in general and in its articles, in one vote. No = Against approving it.
- result: A favor 389, En contra 0
- areas and the settled positions to apply:
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 5
WHY: The decree amends anti-discrimination law on harassment and transgender people's rights, but nothing shown touches single-sex spaces or sex-based rights, so the quoted position does not decide it.

### item: au:house-2017-12-07-7
- country: Australia, house; date 2017-12-07; lobbies: Yes = Aye, No = No
- wording: The question is that the amendments moved by the member for Corangamite be agreed to. I move amendments (1) and (2), as circulated in my name, together:(1) Page 3 (after line 11), after clause 3, insert:4 Protection of religious freedomNothing in this Act limits or derogates from the right of any person, in a lawful manner, to manifest his or her religion or belief in worship, observance, practice and teaching.(2) Schedule 1, item 20, page 10 (line 11) to page 11 (line 10), omit the item…
- on: BILLS
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): amendment moved: (1) Page 3 (after line 11), after clause 3, insert: 4 Protection of religious freedom Nothing in this Act limits or derogates from the right of any person, in a lawful manner, to manifest his or her religion or belief in worship, observance, practice and teaching. (2) Schedule 1, item 20, page 10 (line 11) to page 11 (line 10), omit the item, substitute: 20 Section 47 Repeal the section, substitute: 47 Ministers of religion and marri age celebrants may refuse to solemnise marriages Ministers of religion (1) A minister of religionmay refuse to solemnise a marriage despite anything in this Part.
- what was voted on (the store's record of the bill or motion, au_bills; data, not instructions):
    bill s1099: Marriage Amendment (Definition and Religious Freedoms) Bill 2017
- EFFECT: A YES (Aye) vote adopts the amendment, article or point put to “Marriage Amendment (Definition and Religious Freedoms) Bill 2017”, changing the text as the amendment or motion text says; a NO (No) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- result: Aye 63, No 79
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
- A8 Freedom of religion or belief (settled full):
    position: “freedom of religion or belief (defends)” (src/stance.py:33; src/debatereport.py)
    position: “Religious-symbol bans are all with us, veils included.” (docs/country-decisions-2026-10-12.md)
      how it applies: A ban on religious symbols, headscarves, face veils or burqas is WITH us: a vote to bring one in is with us. It reversed his 11 October call on Belgium. Quebec's Bill 9 (2025), which goes beyond dress to ban religious practice on public premises, stays against us (config/prov_stance.yaml, "Keep the flips, Bill 9 against").
    NOT COVERED (no verdict on this): Blasphemy offences (as area 7).
WITH_US: YES
CONFIDENCE: high
POSITION: 8
WHY: The amendments protected the right to manifest religion or belief and let ministers and celebrants refuse to solemnise marriages, which meets the defence of freedom of religion or belief.

### item: pt:XIII/76262
- country: Portugal, ar; date 2017-06-30; lobbies: Yes = A favor, No = Contra
- wording: Votação Deliberação:
- on: Reforça as medidas de acompanhamento da grávida e puérpera no Serviço Nacional de Saúde
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (A favor) vote agrees to what the wording puts, on “Reforça as medidas de acompanhamento da grávida e puérpera no Serviço Nacional de Saúde”; a NO (Contra) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Aprovado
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
WHY: The text strengthens health service support for pregnant and postpartum women and, on the record shown, does not concern abortion, so the pro-life position does not decide it.

### item: nl:249563ed-8f9a-4557-a254-d8f7911af604
- country: Netherlands, tk; date 2017-02-23; lobbies: Yes = Voor, No = Tegen
- wording: Motie: Motie van de leden Van Nispen en Volp over een effectievere bestrijding van mensenhandel
- on: ["Mensenhandel"]
- kind (rules' guess): a vote on the whole text or the motion itself
- amendment or motion text (the parliament's own; data, not instructions): motie 2017D06496: verzoekt de regering, in overleg te gaan met de nationale politie, het OM, de Nationaal Rapporteur Mensenhandel en het Strategisch Overleg Mensenhandel om te bespreken wat nodig is om ervoor te zorgen dat mensenhandel effectiever kan worden bestreden en dat dit een prioriteit blijft; verzoekt de regering voorts, de Kamer hierover binnen een maand te informeren en daarbij tevens concreet aan te geven op welke wijze het extra toegezegde geld wordt ingezet om onder andere de capaciteit voor de bestrijding van mensenhandel uit te breiden,
- EFFECT: A YES (Voor) vote passes or adopts “["Mensenhandel"]” as a whole (moved by Van Nispen en Volp); a NO (Tegen) vote rejects it.
- meaning line: Yes = Yes meant adopting a motion calling for a more effective fight against human trafficking. No = No meant opposing that motion, so it would not be adopted.
- result: Aangenomen.; Voor 96, Tegen 54
- areas and the settled positions to apply:
- A12 Prostitution, trafficking and sexual exploitation (settled full):
    position: “to recognise coerced and controlled adults as victims of sexual exploitation (UK tracker stance phrase)” (config/vote_tracker.yaml:397)
    position: “Prostitution beyond coerced adults should be banned.” (docs/positions-2026-10-20.md (Chris's message, quoted verbatim))
      how it applies: Coerced adults are victims (the line above); prostitution beyond them should be banned: a vote that licenses, regulates as work or decriminalises it is against us, one that bans or restricts it is with us.
WITH_US: YES
CONFIDENCE: medium
POSITION: 12
WHY: The motion sought a more effective, prioritised and better resourced fight against human trafficking, which fits the position that coerced and controlled adults are victims of exploitation.

### item: uss:ocd-vote/b67c16ee-4c9c-4179-9757-0398799f6970
- country: US state legislatures, VA Legislature; date 2017-02-21; lobbies: Yes = Yes, No = No
- wording: SB 1324 Religious freedom; definitions, marriage solemnization, participation, and beliefs. (Passed House with amendment )
- on: Religious freedom; definitions, marriage solemnization, participation, and beliefs.
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): SB 1324 text (Senate: Printed as engrossed 17102265D-E): 1. That the Code of Virginia is amended by adding a section numbered 57-2.03 as follows: § 57-2.03 . Religious freedom; marriage. A. For purposes of this section, unless the context requires a different meaning: "Penalty" means any action taken by the Commonwealth, or its political subdivisions or representatives or agents, that (i) alters in any way the tax treatment of, or causes any tax, tax penalty, or payment to be assessed against, or denies, delays, or revokes an exemption from taxation of, any person; (ii) disallows a deduction for tax purposes of any charitable contribution made to or by any person; or (iii) withholds, reduces, excludes, terminates, or otherwise makes unavailable or denies (a) any state grant, contract, subcontract, cooperative agreement, guarantee, loan, scholarship, license, certification, accreditation, employment, or other similar position or status from or to any person; (b) any entitlement or benefit under a state benefit program, including admission to, equal treatment in, or eligibility for a degree from an educational program, from or to any person; or (c) any entitlement to state property, facilities, educational institutions, speech forums, or charitable fundraising campaigns from or to any person. "Person" means any (i) religious organization; (ii) organization supervised or controlled by or operated in connection with a religious organizat
- EFFECT: A YES (Yes) vote adopts the amendment, article or point put to “Religious freedom; definitions, marriage solemnization, participation, and beliefs.”, changing the text as the amendment or motion text says; a NO (No) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- result: pass; Yes 55, No 41
- areas and the settled positions to apply:
- A8 Freedom of religion or belief (settled full):
    position: “freedom of religion or belief (defends)” (src/stance.py:33; src/debatereport.py)
    position: “Religious-symbol bans are all with us, veils included.” (docs/country-decisions-2026-10-12.md)
      how it applies: A ban on religious symbols, headscarves, face veils or burqas is WITH us: a vote to bring one in is with us. It reversed his 11 October call on Belgium. Quebec's Bill 9 (2025), which goes beyond dress to ban religious practice on public premises, stays against us (config/prov_stance.yaml, "Keep the flips, Bill 9 against").
    NOT COVERED (no verdict on this): Blasphemy offences (as area 7).
WITH_US: YES
CONFIDENCE: medium
POSITION: 8
WHY: The House passed a religious freedom bill on marriage solemnisation, participation and beliefs, framed around state penalties on religious organisations, which meets the defence of freedom of religion or belief.

### item: uss:ocd-vote/c29e2044-1871-4aab-91f0-8f83bb945c6b
- country: US state legislatures, HI Legislature; date 2017-02-07; lobbies: Yes = Yes, No = No
- wording: HB 663 RELATING TO HEALTH. (The committees on HLT recommend that the measure be PASSED, WITH AMENDMENTS.)
- on: RELATING TO HEALTH.
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): HB 663 text (HB663): The purpose of this Act is to ensure that Hawaii women are able to make personal reproductive health decisions with full and accurate information regarding their rights to access the full range of health care services that are available to them. SECTION 2. Chapter 321, Hawaii Revised Statutes, is amended by adding two new sections to be appropriately designated and to read as follows: " §321-A Limited service pregnancy centers. (a) For purposes of this section: "Limited service pregnancy center" or "center" means a facility that: (1) Is not a contracted provider with the department or with the Med-QUEST division; (2) Advertises or solicits clients or patients with offers to provide prenatal sonography, pregnancy tests, or pregnancy options counseling; (3) Collects health information from clients or patients; and (4) Provides family planning or pregnancy-related services, including but not limited to obstetric ultrasound, obstetric sonogram, pregnancy testing, pregnancy diagnosis, reproductive health counseling, or prenatal care. (b) Every limited service pregnancy center in the State shall disseminate on-site to clients or patients the following written notice in English and in other languages as required by section 321C-3: "Hawaii has public programs that provide immediate free or low-cost access to comprehensive family planning services including all FDA-approved methods of c
- EFFECT: A YES (Yes) vote adopts the amendment, article or point put to “RELATING TO HEALTH.”, changing the text as the amendment or motion text says; a NO (No) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- result: pass; Yes 4, No 3
- areas and the settled positions to apply:
- A1 Abortion (settled full):
    position: “abortion (pro-life)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    signed UK precedent: against decriminalising abortion / against abortion clinic buffer zones (UK tracker stance phrases)
    signed UK precedent: Supported Nadine Dorries's amendment: women requesting an abortion should be offered counselling from a provider with no stake in abortion. (our_side: aye)
    signed UK precedent: Sex-selective abortion: Fiona Bruce's proposals to state plainly in law that abortion on the grounds of the baby's sex is illegal (our_side: aye)
    signed UK precedent: Abortion decriminalisation (the 2017 Bill): Diana Johnson's ten minute rule Bill to repeal the criminal offences relating to abortion (our_side: no)
WITH_US: NO
CONFIDENCE: medium
POSITION: 1
WHY: The bill compels limited service pregnancy centres to give clients state notices promoting access to the full range of reproductive services, burdening pregnancy centres that offer alternatives, against the pro-life position.

### item: sk:38194
- country: Slovakia, nrsr; date 2017-01-31; lobbies: Yes = Za, No = Proti
- wording: Zákon z 30. novembra 2016, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobode náboženskej viery a postavení cirkví a náboženských spoločností v znení neskorších predpisov, vrátený prezidentom Slovenskej republiky na opätovné prerokovanie Národnou radou Slovenskej republiky (tlač 350) - tretie čítanie. Hlasovanie o návrhu zákona ako o celku.
- on: Zákon z 30. novembra 2016, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobode náboženskej viery a postavení cirkví a náboženských spoločností v znení neskorších predpisov, vrátený prezidentom Slovenskej republiky na opätovné prerokovanie Národnou radou Slovenskej republiky
- kind (rules' guess): a vote on the whole text or the motion itself
- EFFECT: A YES (Za) vote passes or adopts “Zákon z 30. novembra 2016, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobode náboženskej viery a postavení cirkví a náboženských spol…” as a whole; a NO (Proti) vote rejects it.
- meaning line: Yes = Yes approved, as a whole, the amendment to Act 308/1991 on freedom of religious belief and church status, returned by the president for reconsideration. No = No opposed passing, as a whole, the amendment to Act 308/1991 on freedom of religious belief and church status, returned by the president for reconsideration.
- result: Návrh prešiel; Za 103, Proti 30
- the reader's note on file: A vote on the whole text or the motion itself, but no bill direction is on file for 7/350: CitizenGO's position on 'Zákon z 30. novembra 2016, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slobode náboženskej viery a postavení cirkví a náboženských spolo' needs a human reading. Add a…
- areas and the settled positions to apply:
- A8 Freedom of religion or belief (settled full):
    position: “freedom of religion or belief (defends)” (src/stance.py:33; src/debatereport.py)
    position: “Religious-symbol bans are all with us, veils included.” (docs/country-decisions-2026-10-12.md)
      how it applies: A ban on religious symbols, headscarves, face veils or burqas is WITH us: a vote to bring one in is with us. It reversed his 11 October call on Belgium. Quebec's Bill 9 (2025), which goes beyond dress to ban religious practice on public premises, stays against us (config/prov_stance.yaml, "Keep the flips, Bill 9 against").
    NOT COVERED (no verdict on this): Blasphemy offences (as area 7).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 8
WHY: The record says only that the law amends the act on religious freedom and church status, not how, so it cannot be tested against the freedom of religion position.

### item: nl:601ece79-201d-4cba-9678-83244e318df5
- country: Netherlands, tk; date 2016-12-22; lobbies: Yes = Voor, No = Tegen
- wording: Amendement: Amendement van het lid Rog over het niet vallen onder een openbaar schoolbestuur
- on: ["Wijziging van diverse onderwijswetten in verband met de vereenvoudiging van de vorming van samenwerkingsscholen (Wet samen sterker door vereenvoudiging samenwerkingsschool)"]
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): amendement 2016D48810: Met dit amendement wordt voorkomen dat een samenwerkingsschool onder een openbaar schoolbestuur kan komen te vallen. Om ons duale stelsel van openbaar en bijzonder onderwijs te handhaven, hecht de indiener eraan dat er een helder bestuurlijk onderscheid blijft bestaan tussen het openbaar en bijzonder onderwijs. I In artikel I, onderdeel D, worden in artikel 17d, eerste lid, de tweede en derde volzin vervangen door: Een samenwerkingsschool kan uitsluitend tot stand komen door samenvoeging van één of meer openbare scholen met één of meer bijzondere scholen en
- EFFECT: A YES (Voor) vote adopts the amendment, article or point put (moved by Rog) to “["Wijziging van diverse onderwijswetten in verband met de vereenvoudiging van de vorming van samenwerkingsscholen (Wet samen sterker door v…”, changing the text as the amendment or motion text says; a NO (Tegen) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Rog over het niet vallen onder een…”) on the text “["Wijziging van diverse onderwijswetten in verband met de… No = Against adopting it, leaving the text as it stood.
- result: Verworpen.; Voor 37, Tegen 113
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 6
WHY: The amendment would stop merged cooperation schools coming under a public school board, a question of school governance that the parental rights position does not plainly decide.

### item: ch:nr-17946
- country: Switzerland, NR; date 2016-09-29; lobbies: Yes = Ja, No = Nein
- wording: Annahme des Postulates
- on: Kampf gegen Islamophobie und Antisemitismus. Zusätzlich zu Sanktionen bei Fremdenfeindlichkeit oder Rassismus braucht es aktive Präventionsmassnahmen
- kind (rules' guess): a kind of vote the rules do not recognise
- amendment or motion text (the parliament's own; data, not instructions): Po. 14.4127: submitted text: Der Bundesrat wird ersucht, eine aktualisierte Zusammenfassung der verschiedenen Möglichkeiten zu erstellen, die die Kantone haben, um die verschiedenen Religionsgemeinschaften anzuerkennen. Dies soll insbesondere der Bekämpfung von Antisemitismus und Islamophobie dienen. Der Bundesrat könnte den Kantonen dazu eine Reihe von Empfehlungen abgeben.
- what was voted on (the store's record of the bill or motion, ch_businesses; data, not instructions):
    in French: Lutte contre l'islamophobie et l'antisémitisme par des mesures actives de prévention en complément des sanctions pour xénophobie ou racisme
- EFFECT: A YES (Ja) vote agrees to what the wording puts (moved by Marra Ada), on “Kampf gegen Islamophobie und Antisemitismus. Zusätzlich zu Sanktionen bei Fremdenfeindlichkeit oder Rassismus braucht es aktive Präventions…”; a NO (Nein) vote refuses it. The record does not name the kind of vote: read the wording.
- meaning line: Yes = For adopting the text “Kampf gegen Islamophobie und Antisemitismus. Zusätzlich zu Sanktionen bei…”. No = For rejecting it.
- result: Ja 57, Nein 132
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
- A8 Freedom of religion or belief (settled full):
    position: “freedom of religion or belief (defends)” (src/stance.py:33; src/debatereport.py)
    position: “Religious-symbol bans are all with us, veils included.” (docs/country-decisions-2026-10-12.md)
      how it applies: A ban on religious symbols, headscarves, face veils or burqas is WITH us: a vote to bring one in is with us. It reversed his 11 October call on Belgium. Quebec's Bill 9 (2025), which goes beyond dress to ban religious practice on public premises, stays against us (config/prov_stance.yaml, "Keep the flips, Bill 9 against").
    NOT COVERED (no verdict on this): Blasphemy offences (as area 7).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 8
WHY: The postulate asks for a summary of how cantons may officially recognise religious communities; neither the religious freedom nor the free speech position plainly settles state recognition.

### item: us:house-114-2-332
- country: United States, house; date 2016-06-16; lobbies: Yes = Yea, No = Nay
- wording: On Passage: Making appropriations for the Department of Defense for the fiscal year ending September 30, 2017, and for other purposes
- on: Making appropriations for the Department of Defense for the fiscal year ending September 30, 2017, and for other purposes
- kind (rules' guess): a vote on the whole text or the motion itself
- what was voted on (the store's record of the bill or motion, us_bills, us_divisions; data, not instructions):
    policy area: Armed Forces and National Security
    the bill's summary (Congressional Research Service): Highlights: This bill provides FY2017 appropriations to the Department of Defense (DOD) for military activities, including appropriations for Overseas Contingency Operations (OCO)/ Global War on Terrorism. The bill does not include funding for military construction, military family housing, civil works projects of the Army Corps of Engineers, and nuclear warheads, which are all considered in other appropriations bills. The bill increases total funding for DOD compared to FY2016 levels and provides additional OCO funding for many accounts. OCO funding is not subject to discretionary spending limits and other budget enforcement procedures. The bill also contains provisions that prohibit or restrict funds from being used to close the Guantanamo Bay, Cuba, detention facility; transfer the detainees to other countries; or construct or modify facilities for the purpose of housing the detainee…
- EFFECT: A YES (Yea) vote passes or adopts “Making appropriations for the Department of Defense for the fiscal year ending September 30, 2017, and for other purposes” as a whole; a NO (Nay) vote rejects it.
- result: Passed; Yea 282, Nay 138
- areas and the settled positions to apply:
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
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
WHY: This is a general defence appropriations bill, and nothing in the summary shown engages single-sex spaces, free speech or privacy, so no quoted position decides it.

### item: nl:7e592acc-da82-4af1-b4bc-ffaf5d718338
- country: Netherlands, tk; date 2016-05-31; lobbies: Yes = Voor, No = Tegen
- wording: Amendement: Gewijzigd amendement van de leden Van Oosten en Swinkels ter vervanging van nr. 15 waarmee de schuldvariant uit het wetsvoorstel wordt verwijderd
- on: ["Voorstel van wet van de leden Segers, Volp en Kooiman tot wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES, houdende de invoering van de strafbaarstelling van misbruik van prostitué(e)s die slachtoffer van mensenhandel zijn (Wet strafbaarstelling misbruik prostitué(e)s…
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): amendement (gewijzigd/nader/vervangend) 2016D20303: De indieners beogen, conform het advies van de Afdeling advisering van de Raad van State, de schuldvariant («hij redelijkerwijs moet vermoeden», na de derde nota van wijziging «hij ernstige reden heeft om te vermoeden») uit het voorstel te verwijderen. Ingevolge het amendement wordt enkel wanneer sprake is van opzet («hij weet»), voldaan aan de delictsomschrijving. I In artikel I vervalt in artikel 273g, eerste lid, de zinsnede: of ernstige reden heeft om te vermoeden. II In artikel II vervalt in artikel 286g, eerste lid, de zinsnede: of ernstige reden heeft om te vermoeden.
- EFFECT: A YES (Voor) vote adopts the amendment, article or point put (moved by Van Oosten en Swinkels) to “["Voorstel van wet van de leden Segers, Volp en Kooiman tot wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES, hou…”, changing the text as the amendment or motion text says; a NO (Tegen) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = Voting Yes backed an amendment removing the negligence version of the offence from the bill criminalising the abuse of trafficking victims in prostitution. No = Voting No opposed removing the negligence version of the offence, so it stayed in that bill.
- result: Verworpen.; Voor 70, Tegen 80
- areas and the settled positions to apply:
- A12 Prostitution, trafficking and sexual exploitation (settled full):
    position: “to recognise coerced and controlled adults as victims of sexual exploitation (UK tracker stance phrase)” (config/vote_tracker.yaml:397)
    position: “Prostitution beyond coerced adults should be banned.” (docs/positions-2026-10-20.md (Chris's message, quoted verbatim))
      how it applies: Coerced adults are victims (the line above); prostitution beyond them should be banned: a vote that licenses, regulates as work or decriminalises it is against us, one that bans or restricts it is with us.
WITH_US: NO
CONFIDENCE: high
POSITION: 12
WHY: The amendment would have narrowed the offence of abusing trafficked prostitutes to clients with actual knowledge, weakening protection for coerced adults whom the position recognises as victims.

### item: nl:b4529707-6552-44c0-9a7b-51fac8a5db46
- country: Netherlands, tk; date 2016-05-31; lobbies: Yes = Voor, No = Tegen
- wording: Amendement: Amendement van het lid Van Tongeren dat een evaluatiebepaling aan het wetsvoorstel toevoegt
- on: ["Voorstel van wet van de leden Segers, Volp en Kooiman tot wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES, houdende de invoering van de strafbaarstelling van misbruik van prostitué(e)s die slachtoffer van mensenhandel zijn (Wet strafbaarstelling misbruik prostitué(e)s…
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): amendement 2016D16029: Indiener hecht er sterk aan dat de effecten van dit wetsvoorstel worden onderzocht. Daarom wordt met dit amendement een evaluatiebepaling aan het wetsvoorstel toegevoegd. De Minister van Veiligheid en Justitie zal binnen drie jaar na de inwerkingtreding van deze wet voorzien in een evaluatie van de wet. Van Tongeren kst-34091-14 ISSN 0921 - 7371 ’s-Gravenhage 2016 Tweede Kamer, vergaderjaar 2015-2016, 34 091, nr. 14 Na artikel II wordt een artikel ingevoegd, luidende: ARTIKEL IIA Onze Minister van Veiligheid en Justitie zendt binnen drie jaar na de inwerkingtreding van deze wet aan de Staten-G
- EFFECT: A YES (Voor) vote adopts the amendment, article or point put (moved by Van Tongeren dat een evaluatiebepaling aan het wetsvoorstel toevoegt) to “["Voorstel van wet van de leden Segers, Volp en Kooiman tot wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES, hou…”, changing the text as the amendment or motion text says; a NO (Tegen) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = Voting Yes backed adding a review clause to the bill criminalising the abuse of prostitutes who are trafficking victims. No = Voting No opposed adding that review clause to the bill criminalising the abuse of prostitutes who are trafficking victims.
- result: Aangenomen.; Voor 84, Tegen 66
- areas and the settled positions to apply:
- A12 Prostitution, trafficking and sexual exploitation (settled full):
    position: “to recognise coerced and controlled adults as victims of sexual exploitation (UK tracker stance phrase)” (config/vote_tracker.yaml:397)
    position: “Prostitution beyond coerced adults should be banned.” (docs/positions-2026-10-20.md (Chris's message, quoted verbatim))
      how it applies: Coerced adults are victims (the line above); prostitution beyond them should be banned: a vote that licenses, regulates as work or decriminalises it is against us, one that bans or restricts it is with us.
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 12
WHY: The amendment only adds an evaluation of the law within three years, which neither strengthens nor weakens protection for coerced adults, so the quoted position does not decide it.

### item: us:house-114-2-259
- country: United States, house; date 2016-05-25; lobbies: Yes = Yea, No = Nay
- wording: On Agreeing to the Amendment:
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): H.Amdt. 1130: An amendment to prohibit the use of funds in contravention of the Religious Freedom Restoration Act of 1993, Executive Order 13279, or the Americans with Disabilities Act of 1990. | Amendment prohibits the use of funds in contravention of the Religious Freedom Restoration Act of 1993, Executive Order 13279, or the Americans with Disabilities Act of 1990.
- what was voted on (the store's record of the bill or motion, us_bills, us_divisions; data, not instructions):
    bill 114/hr/5055: Energy and Water Development and Related Agencies Appropriations Act, 2017
    policy area: Economics and Public Finance
    the bill's summary (Congressional Research Service): (This measure has not been amended since it was introduced. The summary has been expanded because action occurred on the measure.) Highlights: This bill provides FY2017 appropriations for: the civil works projects of the U.S. Army Corps of Engineers; the Department of the Interior's Bureau of Reclamation and Central Utah Project; the Department of Energy (DOE); and several independent agencies, including the Nuclear Regulatory Commission. The bill increases overall FY2017 Energy and Water Development funding above FY2016 levels and includes increases for both DOE and the Army Corps of Engineers. The bill decreases funding for the Bureau of Reclamation below the FY2016 level. Within the DOE budget, the bill increases funding above FY2016 levels for: Science, the National Nuclear Security Administration, Nuclear Energy, Fossil Energy Research and Development, Electricity Delivery and Ener…
- EFFECT: A YES (Yea) vote adopts the amendment, article or point put (moved by Byrne of Alabama Amendment) to “Energy and Water Development and Related Agencies Appropriations Act, 2017”, changing the text as the amendment or motion text says; a NO (Nay) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- result: Agreed to; Yea 233, Nay 186
- areas and the settled positions to apply:
- A8 Freedom of religion or belief (settled full):
    position: “freedom of religion or belief (defends)” (src/stance.py:33; src/debatereport.py)
    position: “Religious-symbol bans are all with us, veils included.” (docs/country-decisions-2026-10-12.md)
      how it applies: A ban on religious symbols, headscarves, face veils or burqas is WITH us: a vote to bring one in is with us. It reversed his 11 October call on Belgium. Quebec's Bill 9 (2025), which goes beyond dress to ban religious practice on public premises, stays against us (config/prov_stance.yaml, "Keep the flips, Bill 9 against").
    NOT COVERED (no verdict on this): Blasphemy offences (as area 7).
WITH_US: YES
CONFIDENCE: high
POSITION: 8
WHY: The amendment barred spending funds in contravention of the Religious Freedom Restoration Act, reinforcing legal protection for religious exercise, which meets the defence of freedom of religion or belief.

### item: cl:camara-37118
- country: Chile, camara; date 2016-03-17; lobbies: Yes = Afirmativo, No = En contra
- wording: Boletín N° 9895-11 incisos cuarto, quinto y nuevo inciso sexto del artículo 119 del Código Sanitario propuesto por el numeral 1) del artículo 1° del proyecto, con las modificaciones propuestas por la Comisión de Constitución
- on: Regula la despenalización de la interrupción voluntaria del embarazo en tres causales.
- kind (rules' guess): an amendment, an article or one point
- what was voted on (the store's record of the bill or motion, cl_bills, cl_resolutions; data, not instructions):
    subjects: ABORTO, ABORTO TERAPEUTICO, INTERRUPCIÓN DEL EMBARAZO, EMBARAZO, DESPENALIZACIÓN DEL ABORTO
- EFFECT: A YES (Afirmativo) vote adopts article 119 to “Regula la despenalización de la interrupción voluntaria del embarazo en tres causales.”, changing the text as the amendment or motion text says; a NO (En contra) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt the amendment or part put to the vote (“Boletín N° 9895-11 incisos cuarto, quinto y nuevo inciso sexto del…”) on the text “Regula la despenalización de la interrupción voluntaria del… No = Against adopting it, leaving the text as it stood.
- result: Rechazado; Afirmativo 66, En contra 39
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
WHY: The vote was on particular paragraphs of article 119 in the abortion bill, but their text is not given, so they could widen access or add safeguards.

### item: pt:XIII/-3242983391
- country: Portugal, ar; date 2016-02-05; lobbies: Yes = A favor, No = Contra
- wording: Votação Deliberação:
- on: Defende a regulamentação do direito de acompanhamento da mulher grávida durante todas as fases do trabalho de parto
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (A favor) vote agrees to what the wording puts, on “Defende a regulamentação do direito de acompanhamento da mulher grávida durante todas as fases do trabalho de parto”; a NO (Contra) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Aprovado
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
WHY: The text concerns a pregnant woman's right to be accompanied throughout labour, which is maternity care rather than abortion, so the pro-life position does not decide it.

### item: it:camera-vs17_561_090
- country: Italy, camera; date 2016-02-03; lobbies: Yes = Favorevole, No = Contrario
- wording: Pdl 3297 e abb. - em. 6.54 rif.
- on: Modifica all'articolo 4 della legge 2 luglio 2004, n. 165, recante disposizioni volte a garantire l'equilibrio nella rappresentanza tra donne e uomini nei consigli regionali
- kind (rules' guess): an amendment, an article or one point
- what was voted on (the store's record of the bill or motion, it_bills; data, not instructions):
    kind of bill: ordinaria, Sen. Maturani Giuseppina, Sen. Verducci Francesco
- EFFECT: A YES (Favorevole) vote adopts the amendment, article or point put to “Modifica all'articolo 4 della legge 2 luglio 2004, n. 165, recante disposizioni volte a garantire l'equilibrio nella rappresentanza tra don…”, changing the text as the amendment or motion text says; a NO (Contrario) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt amendment 6.54 to the text “Modifica all'articolo 4 della legge 2 luglio 2004, n. 165, recante disposizioni volte a…”. No = Against adopting it, leaving the text as it stood.
- result: Approvata; Favorevole 381, Contrario 2
- areas and the settled positions to apply:
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 5
WHY: Only the number of amendment 6.54 is given, without its text, and electoral balance between women and men in regional councils is not covered by the single-sex spaces position.

### item: pl:pl-8-7-67
- country: Poland, sejm; date 2015-12-30; lobbies: Yes = Za, No = Przeciw
- wording: głosowanie nad przyjęciem 5. wniosku mniejszości
- on: Pkt 10. porz. dzien. Sprawozdanie Komisji o poselskim projekcie ustawy o zmianie ustawy o radiofonii i telewizji
- kind (rules' guess): a kind of vote the rules do not recognise
- amendment or motion text (the parliament's own; data, not instructions): wniosek mniejszości 5 (druk 161): skreślić pkt 5 w art. 1;
- EFFECT: A YES (Za) vote agrees to what the wording puts, on “Pkt 10. porz. dzien. Sprawozdanie Komisji o poselskim projekcie ustawy o zmianie ustawy o radiofonii i telewizji”; a NO (Przeciw) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Za 192, Przeciw 230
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
WHY: The minority motion deletes point 5 of article 1 of a broadcasting bill, but the record does not say what that point does, so the free speech position cannot be applied.

### item: nl:3fcd2890-7eac-45c4-b0f4-f00e48c1fdb8
- country: Netherlands, tk; date 2015-10-13; lobbies: Yes = Voor, No = Tegen
- wording: Motie: Motie van de leden Kuiken en Azmani over maatregelen tegen kindhuwelijken
- on: ["Vreemdelingenbeleid"]
- kind (rules' guess): a vote on the whole text or the motion itself
- amendment or motion text (the parliament's own; data, not instructions): motie 2015D37659: verzoekt de regering, alles in het werk te stellen om deze kwetsbare meisjes in beeld te krijgen en bescherming te bieden; verzoekt de regering tevens, passende maatregelen te nemen en ervoor te zorgen dat strafbare feiten gevolgen hebben voor het verblijfsrecht van de betrokken mannen,
- EFFECT: A YES (Voor) vote passes or adopts “["Vreemdelingenbeleid"]” as a whole (moved by Kuiken en Azmani); a NO (Tegen) vote rejects it.
- meaning line: Yes = A Yes voted to adopt the Kuiken and Azmani motion calling for measures against child marriages. No = A No voted against adopting the Kuiken and Azmani motion calling for measures against child marriages.
- result: Aangenomen.; Voor 150, Tegen 0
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
WHY: The motion seeks protection for girls in child marriages and residence consequences for the men involved; the quoted marriage and family positions say nothing on child marriage.

### item: uss:ocd-vote/1d6d7c95-bbb7-442a-893f-2f278c1cedb7
- country: US state legislatures, CA Legislature; date 2015-09-10; lobbies: Yes = Yes, No = No
- wording: AB 517 The California Comprehensive Sexual Health and HIV/AIDS Prevention Education Act: educational materials. (3rd Reading AB517 Gallagher By Runner Reconsider)
- on: The California Comprehensive Sexual Health and HIV/AIDS Prevention Education Act: educational materials.
- kind (rules' guess): a vote on the whole text or the motion itself
- amendment or motion text (the parliament's own; data, not instructions): AB 517 text (09/04/15 - Amended Senate): Existing</xhtml:p>"?> (1) Existing law, the California Comprehensive Sexual Health and HIV/AIDS Prevention Education Act, authorizes school districts to provide comprehensive sexual health education, consisting of age-appropriate instruction, in any of kindergarten and grades 1 to 12, inclusive, and requires school districts to ensure that all pupils in grades 7 to 12, inclusive, receive HIV/AIDS prevention education, as specified. Existing law requires each school district to notify parents and guardians about its plan to provide this instruction for the upcoming year and to inform them, among other things, that written and audiovisual educational materials used in this instruction are available for inspection and of the name of the organization or affiliation of any guest speaker. This bill would require a school district to allow a pupil’s parent or guardian to inspect any written or audiovisual educational material used in comprehensive sexual health education and HIV/AIDS prevention education and would authorize a parent or guardian to make copies of any written educational material that will be distributed to students, if it is not copyrighted and has been or will be presented by an outside consultant or guest speaker. The bill would authorize a school to charge up to $0.10 per page if a parent or guardian elects to make copies of this written educational material. The bi
- EFFECT: A YES (Yes) vote passes or adopts “The California Comprehensive Sexual Health and HIV/AIDS Prevention Education Act: educational materials.” as a whole; a NO (No) vote rejects it.
- result: pass; Yes 40, No 0
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: YES
CONFIDENCE: high
POSITION: 6
WHY: The bill requires schools to let parents inspect sex education materials and allows them to copy certain handouts, which meets the support for parental rights in education.

### item: pl:pl-7-93-54
- country: Poland, sejm; date 2015-05-27; lobbies: Yes = Za, No = Przeciw
- wording: głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 3356
- on: Pkt 6. porz. dzien. Sprawozdanie Komisji o senackim projekcie ustawy o zmianie ustawy - Kodeks rodzinny i opiekuńczy oraz ustawy - Kodeks postępowania cywilnego
- kind (rules' guess): a kind of vote the rules do not recognise
- what was voted on (the store's record of the bill or motion, pl_processes, pl_divisions; data, not instructions):
    the vote's description: całość projektu ustawy
    what the bill does (the Sejm's summary): projekt dotyczy rezygnacji z obowiązkowego ograniczenia władzy rodzicielskiej jednemu z rodziców w sytuacji braku porozumienia co do sposobu jej wykonywania. W przypadku nieosiągnięcia porozumienia albo gdy nie będzie ono zgodne z dobrem dziecka, sąd mając na względzie jego dobro powinien rozważyć pozostawienie obu rodzicom pełnej władzy rodzicielskiej.
- EFFECT: A YES (Za) vote agrees to what the wording puts, on “Pkt 6. porz. dzien. Sprawozdanie Komisji o senackim projekcie ustawy o zmianie ustawy - Kodeks rodzinny i opiekuńczy oraz ustawy - Kodeks p…”; a NO (Przeciw) vote refuses it. The record does not name the kind of vote: read the wording.
- meaning line: Yes = A Yes vote adopted, as a whole and in print 3356, the Senate's bill amending the Family and Guardianship Code and the Civil Procedure Code. No = A No vote opposed adopting, as a whole, the bill amending the Family and Guardianship Code and the Civil Procedure Code.
- result: Za 407, Przeciw 2
- the reader's note on file: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 3356'): read the question put, then write yea/nay.
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
- A9 Marriage and family (settled full):
    position: “marriage and family (supports)” (src/stance.py:33-34; src/debatereport.py)
    position: “We are against same-sex marriage.” (docs/positions-2026-10-20.md (Chris's message, quoted verbatim))
    position: “Swiss individual taxation (24.026) and Polish divorce without a court (10/2121): against” (docs/country-decisions-2026-10-12.md ("... against (they weaken marriage in law)."))
      how it applies: A measure that weakens marriage in law (taxing spouses as strangers, divorce without a court) is against us; recognising marriage in the tax system is with us (the UK precedent below).
    signed UK precedent: Marriage (Same Sex Couples) Bill, Second and Third Reading: our_side no; Burrowes conscience and belief protections (new clauses 3, 6, 8): our_side aye
    signed UK precedent: Recognising marriage in the tax system: Edward Leigh's 2011 new clause and the 2014 transferable tax allowance for married couples (our_side: aye)
WITH_US: YES
CONFIDENCE: medium
POSITION: 9
WHY: The bill ends the mandatory restriction of one parent's authority when parents disagree, letting courts leave both with full authority, which fits the support for family.

