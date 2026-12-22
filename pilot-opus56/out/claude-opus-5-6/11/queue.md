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

### item: us:house-114-1-35
- country: United States, house; date 2015-01-14; lobbies: Yes = Yea, No = Nay
- wording: On Passage: Making appropriations for the Department of Homeland Security for the fiscal year ending September 30, 2015, and for other purposes
- on: Making appropriations for the Department of Homeland Security for the fiscal year ending September 30, 2015, and for other purposes
- kind (rules' guess): a vote on the whole text or the motion itself
- what was voted on (the store's record of the bill or motion, us_bills, us_divisions; data, not instructions):
    policy area: Emergency Management
    the bill's summary (Congressional Research Service): (This measure has not been amended since it was passed by the Senate on February 27, 2015. The summary of that version is repeated here.) Highlights: The Department of Homeland Security Appropriations Act, 2015 provides FY2015 appropriations for the Department of Homeland Security (DHS), including U.S. Customs and Border Protection (CBP), the U.S. Coast Guard, U.S. Immigration and Customs Enforcement (ICE), the Transportation Security Administration (TSA), the Federal Emergency Management Agency, the U.S. Secret Service, and other DHS programs. The Act increases total funding for the bill compared to the FY2014 funding level. Compared to FY2014 levels, the Act increases funding for CBP, ICE, and the U.S. Secret Service. The Act decreases funding below FY2014 levels for the TSA and the U.S. Coast Guard. The Act does not include House-passed amendments that prohibit funding from being use…
- EFFECT: A YES (Yea) vote passes or adopts “Making appropriations for the Department of Homeland Security for the fiscal year ending September 30, 2015, and for other purposes” as a whole; a NO (Nay) vote rejects it.
- result: Passed; Yea 236, Nay 191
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
WHY: The vote passed annual funding for homeland security agencies, and nothing in the summary engages the free speech or privacy positions.

### item: cl:camara-17968
- country: Chile, camara; date 2014-11-05; lobbies: Yes = Afirmativo, No = En contra
- wording: Boletín N° 9603-13 Indicación de las diputadas señoras Sepúlveda, Cicardini, Fernández y de los diputados señores Arriagada y Flores para incorporar en todo el texto del artículo único del proyecto las palabras Ministras y Pastoras cada vez que se hace referencia a los Ministros y Pastores con el artículo único del proyecto.
- on: Modifica Código del Trabajo, en materia de protección del trabajador que se desempeña como pastor religioso o ministro de culto.
- kind (rules' guess): an amendment, an article or one point
- EFFECT: A YES (Afirmativo) vote adopts the amendment, article or point put to “Modifica Código del Trabajo, en materia de protección del trabajador que se desempeña como pastor religioso o ministro de culto.”, changing the text as the amendment or motion text says; a NO (En contra) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt the amendment or part put to the vote (“Boletín N° 9603-13 Indicación de las diputadas señoras Sepúlveda…”) on the text “Modifica Código del Trabajo, en materia de protección del trabajador… No = Against adopting it, leaving the text as it stood.
- result: Aprobado; Afirmativo 82, En contra 0
- areas and the settled positions to apply:
- A8 Freedom of religion or belief (settled full):
    position: “freedom of religion or belief (defends)” (src/stance.py:33; src/debatereport.py)
    position: “Religious-symbol bans are all with us, veils included.” (docs/country-decisions-2026-10-12.md)
      how it applies: A ban on religious symbols, headscarves, face veils or burqas is WITH us: a vote to bring one in is with us. It reversed his 11 October call on Belgium. Quebec's Bill 9 (2025), which goes beyond dress to ban religious practice on public premises, stays against us (config/prov_stance.yaml, "Keep the flips, Bill 9 against").
    NOT COVERED (no verdict on this): Blasphemy offences (as area 7).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 8
WHY: The amendment only added the feminine words for ministers and pastors to a labour bill, a wording change the religious freedom position does not decide.

### item: nl:e9ad0602-1ddb-4163-85a3-eed8cfd0ce88
- country: Netherlands, tk; date 2014-10-14; lobbies: Yes = Voor, No = Tegen
- wording: Motie: Motie van het lid Siderius over de opname van ouderschapsverlof
- on: ["Modernisering regelingen voor verlof en arbeidstijden"]
- kind (rules' guess): a vote on the whole text or the motion itself
- amendment or motion text (the parliament's own; data, not instructions): motie 2014D36146: verzoekt de regering om, de opname van ouderschapsverlof voor mensen met een laag inkomen aantrekkelijker te maken en de Kamer hierover te informeren,
- EFFECT: A YES (Voor) vote passes or adopts “["Modernisering regelingen voor verlof en arbeidstijden"]” as a whole (moved by Siderius); a NO (Tegen) vote rejects it.
- meaning line: Yes = To adopt the motion “Motie: Motie van het lid Siderius over de opname van ouderschapsverlof”. No = Against adopting the motion.
- result: Verworpen.; Voor 27, Tegen 122
- areas and the settled positions to apply:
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
WHY: The motion asked the government to make parental leave more attractive for people on low incomes, helping parents care for their children, which meets the position supporting the family.

### item: pl:pl-7-75-37
- country: Poland, sejm; date 2014-09-26; lobbies: Yes = Za, No = Przeciw
- wording: głosowanie nad przyjęciem w całości projektu uchwały w sprawie ludobójstwa dokonywanego na chrześcijanach, jazydach, Kurdach oraz innych mniejszościach religijnych i etnicznych przez organizację terrorystyczną tzw. Islamskie Państwo (ISIS) na obszarze północnego Iraku i Syrii, w brzmieniu proponowanym przez Komisję Spraw Zagranicznych
- on: Pkt 11. porz. dzien. Sprawozdanie Komisji o poselskim projekcie uchwały w sprawie ludobójstwa dokonywanego na chrześcijanach, jazydach, Kurdach oraz innych mniejszościach religijnych i etnicznych przez organizację terrorystyczną tzw. Islamskie Państwo (ISIS) na obszarze północnego Iraku i Syrii
- kind (rules' guess): a kind of vote the rules do not recognise
- what was voted on (the store's record of the bill or motion, pl_processes, pl_divisions; data, not instructions):
    the vote's description: całość projektu uchwały
- EFFECT: A YES (Za) vote agrees to what the wording puts, on “Pkt 11. porz. dzien. Sprawozdanie Komisji o poselskim projekcie uchwały w sprawie ludobójstwa dokonywanego na chrześcijanach, jazydach, Kur…”; a NO (Przeciw) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Za 428, Przeciw 1
- areas and the settled positions to apply:
- A8 Freedom of religion or belief (settled full):
    position: “freedom of religion or belief (defends)” (src/stance.py:33; src/debatereport.py)
    position: “Religious-symbol bans are all with us, veils included.” (docs/country-decisions-2026-10-12.md)
      how it applies: A ban on religious symbols, headscarves, face veils or burqas is WITH us: a vote to bring one in is with us. It reversed his 11 October call on Belgium. Quebec's Bill 9 (2025), which goes beyond dress to ban religious practice on public premises, stays against us (config/prov_stance.yaml, "Keep the flips, Bill 9 against").
    NOT COVERED (no verdict on this): Blasphemy offences (as area 7).
WITH_US: YES
CONFIDENCE: high
POSITION: 8
WHY: The vote adopted a resolution on the genocide of Christians, Yazidis and other religious minorities by ISIS, which meets the position defending freedom of religion or belief.

### item: es:congreso-10-184-8
- country: Spain, congreso; date 2014-04-30; lobbies: Yes = Sí, No = No
- wording: Moción consecuencia de interpelación urgente del Grupo Parlamentario de IU, ICV-EUiA, CHA: La Izquierda Plural, sobre las causas del incremento de víctimas de violencia de género. Votación separada por puntos Punto 4
- on: Mociones consecuencia de interpelaciones urgentes.
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): point 4 of the motion as published (BOCG-10-D-453): Garantizar la continuidad de las políticas locales dirigidas a fortalecer redes efectivas de coordinación entre asociaciones de atención, servicios sociales e igualdad y demás agentes territoriales. | the motion as published (BOCG-10-D-453): El Congreso de los Diputados insta al Gobierno a: Impulsar un Acuerdo social y político que garantice de forma efectiva y real el derecho fundamental de las mujeres a una vida libre de violencia que implique como mínimo los siguientes ejes: 1. Evaluar el grado de implementación y cumplimiento de la aplicación de la Ley Orgánica 1/2004, de 28 de diciembre, de Medidas de Protección Integral contra la Violencia de Género, y potenciar su aplicación, garantizando la participación y colaboración con el conjunto de CCAA, Entes Locales, el Consejo General del Poder Judicial, la Fiscalía General del Estado, los partidos políticos y las organizaciones feministas y de lucha contra la violencia machista y demás agentes sociales implicados con el objetivo de impulsar las mejoras pertinentes. 2. Poner a disposición los recursos públicos necesarios para prevenir, detectar y actuar sobre las causas estructurales de la violencia machista garantizando una dotación presupuestaria suficiente para asegurar la eficacia y la implementación adecuada de las medidas integrales reguladas por la Ley de Violencia de Género, recuperando la inversión en las políticas de equidad entre mujeres y hombres, los servicios…
- EFFECT: A YES (Sí) vote adopts point 4 to “Mociones consecuencia de interpelaciones urgentes.”, changing the text as the amendment or motion text says; a NO (No) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt the motion “Moción consecuencia de interpelación urgente del Grupo Parlamentario de IU, ICV-EUiA…”. No = Against adopting the motion.
- result: Sí 315, No 0
- areas and the settled positions to apply:
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
- A12 Prostitution, trafficking and sexual exploitation (settled full):
    position: “to recognise coerced and controlled adults as victims of sexual exploitation (UK tracker stance phrase)” (config/vote_tracker.yaml:397)
    position: “Prostitution beyond coerced adults should be banned.” (docs/positions-2026-10-20.md (Chris's message, quoted verbatim))
      how it applies: Coerced adults are victims (the line above); prostitution beyond them should be banned: a vote that licenses, regulates as work or decriminalises it is against us, one that bans or restricts it is with us.
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 5
WHY: Point 4 continues local coordination between support associations and social services on gender violence, touching neither single-sex spaces nor prostitution, so no quoted position decides it.

### item: hu:2013.11.18.17:41:51
- country: Hungary, ogy; date 2013-11-18; lobbies: Yes = Igen, No = Nem
- wording: Határozathozatal módosítókról
- on: Az egyes civil szervezetekkel kapcsolatos törvényeknek a Polgári Törvénykönyvről szóló 2013. évi V. törvény hatálybalépésével összefüggő, valamint egyéb célú módosításáról
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): T/12833/3: 1. A törvényjavaslat 2. §-a egészüljön ki új (2) bekezdéssel, a további bekezdések jelölése értelemszerűen változik: (2) Az Szftv. 4. § (1) bekezdése a következői) ponttal egészül ki: (Kedvezményezettnek minősül) „i) a vallási tevékenységet végzőszervezet.” 2. A törvényjavaslat 2. §-a egészüljön ki új (3) bekezdéssel, a további bekezdések jelölése értelemszerűen változik: (3) Az Szftv. 4. §-a a következő(2b) bekezdéssel elészül ki: „(2b) Az adóhatóság a vallási tevékenvsé2et végző szervezetet - kérelmére - technikai számmal látja el. A vallási tevékenységet végző szervezet a technikai szám kiadásának évét követőévben válik kedvezményezetté.”
- EFFECT: A YES (Igen) vote adopts the amendment, article or point put to “Az egyes civil szervezetekkel kapcsolatos törvényeknek a Polgári Törvénykönyvről szóló 2013. évi V. törvény hatálybalépésével összefüggő, v…”, changing the text as the amendment or motion text says; a NO (Nem) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt the amendment or part put to the vote (“Határozathozatal módosítókról”) on the text “Az egyes civil szervezetekkel kapcsolatos törvényeknek a Polgári Törvénykönyvről szóló…”. No = Against adopting it, leaving the text as it stood.
- result: Elutasítva; Igen 59, Nem 247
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
WHY: The amendment would let organisations carrying out religious activity receive income tax designations, which the quoted free speech and privacy positions do not address.

### item: pl:pl-7-52-18
- country: Poland, sejm; date 2013-10-23; lobbies: Yes = Za, No = Przeciw
- wording: głosowanie nad pociągnięciem do odpowiedzialności przed Trybunałem Stanu członka Krajowej Rady Radiofonii i Telewizji pana Sławomira Rogowskiego
- on: Pkt 8. porz. dzien. Sprawozdanie Komisji z prac nad wnioskiem wstępnym o pociągnięcie do odpowiedzialności konstytucyjnej przed Trybunałem Stanu Przewodniczącego Krajowej Rady Radiofonii i Telewizji Jana Dworaka oraz członków Krajowej Rady Radiofonii i Telewizji Witolda Grabosia, Krzysztofa Lufta i…
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Za) vote agrees to what the wording puts, on “Pkt 8. porz. dzien. Sprawozdanie Komisji z prac nad wnioskiem wstępnym o pociągnięcie do odpowiedzialności konstytucyjnej przed Trybunałem…”; a NO (Przeciw) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Za 148, Przeciw 291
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
WHY: The vote was on sending a broadcasting council member before the State Tribunal, and the record does not give the grounds, so the free speech position cannot be applied.

### item: hu:2013.09.30.19:10:23
- country: Hungary, ogy; date 2013-09-30; lobbies: Yes = Igen, No = Nem
- wording: Határozathozatal módosítókról
- on: Egyes törvényeknek a szociális és gyermekvédelmi ellátások országos nyilvántartásával összefüggő módosításáról
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): T/12093/2: A törvényjavaslat 2. §-a az alábbiak szerint módosul: „2•§ Az Szt. 18. §-a és 18/A. §-a helyébe a következőrendelkezések lépnek: „18. § A jegyz ő a települési önkormányzat és a jegyző feladat- és hatáskörébe tartozó szociális ellátásokra való jogosultság megállapítása, az ellátások biztosítása, fenntartása é s megszűntetése céljából nyilvántartást vezet. A nyilvántartás tartalma7ma a) a jogosult és az adott ellátás megállapítása során e törvény rendelkezései alapjá n figyelembe vett más személyek aa) természetes személyazonosító adatait, ab) belföldi lakó-, vagy tartózkodási helyét, ac) Társadalombiztosítási Azonosító Jelét; b) a jogosult állampolgárságát, illetve bevándorolt, letelepedett, menekült, oltalmazott vagy hontalan jogállását; c) a jogosultsági feltételekre és az azokban bekövetkezett változásokra vonatkozó adatokat; d) a szociális ellátás da) megnevezését, db) jogcímét, dc) összegét, dd) megállapítására, megváltoztatására, megszűnésére vagy megszüntetésére vonatkozó adatokat, de) megszűnésének vagy megszüntetésének jogcímét; e) a szociális ellátásra való jogosultsággal összefüggőérdemi döntés jogerőre emelkedésének időpontját; ,i a szociális ellátás megállapítása során figyelembe vett, egy főre vagy egy fogyasztási egységre jutó jövedelem összegét; g) a 3 . § (3) és (4) bekezdése szerinti személy esetében a Magyarországon tartózkodás jogcímét, hozzátartozói jogcímen történőtartózkodás esetén a rokoni kapcsolatot; h) az ápolási díjra jogosult személy…
- EFFECT: A YES (Igen) vote adopts the amendment, article or point put to “Egyes törvényeknek a szociális és gyermekvédelmi ellátások országos nyilvántartásával összefüggő módosításáról”, changing the text as the amendment or motion text says; a NO (Nem) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt the amendment or part put to the vote (“Határozathozatal módosítókról”) on the text “Egyes törvényeknek a szociális és gyermekvédelmi ellátások országos nyilvántartásával…”. No = Against adopting it, leaving the text as it stood.
- result: Elfogadva; Igen 281, Nem 6
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 6
WHY: The amendment sets out what data local registers of social benefit claimants hold, which the parental rights and education positions do not address.

### item: sp:m2107
- country: Scottish Parliament, Scottish Parliament; date 2013-09-25; lobbies: Yes = Yes, No = No
- wording: S4M-07783 Named Persons
- on: Named Persons
- kind (rules' guess): a kind of vote the rules do not recognise
- amendment or motion text (the parliament's own; data, not instructions): That the Parliament notes with concern the Scottish Government's proposals to introduce a named person for all children and young people up to age 18; agrees with those groups that believe that, for many families, the named person would undermine the role of parents, and agrees with the many stakeholders who have expressed concerns about the extensive costs and bureaucracy of the policy and the likely implications of diverting limited resources away from the most vulnerable children.
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “Named Persons”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Carried; Yes 72, No 19
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 6
WHY: The motion as lodged criticises named persons for undermining parents, but its 72 to 19 passage suggests it was amended first, and the record does not show the text finally voted on.

### item: hu:2013.06.26.12:29:53
- country: Hungary, ogy; date 2013-06-26; lobbies: Yes = Igen, No = Nem
- wording: Határozathozatal módosítókról
- on: A vallási közösségek jogállásával és működésével összefüggő törvényeknek az Alaptörvény negyedik módosításával összefüggő módosításáról
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): T/10750/32: 1. Az egységes javaslat 52. §-a a következők szerint módosuljon: 52. (1) A személyi jövedelemadó meghatározott részének az adózó rendelkezése szerint i felhasználásáról szóló 1996. évi CXXVI. törvény 4/A. § (1) bekezdés a) pontja helyébe a következő rendelkezés lép: (E törvény alkalmazásában kedvezményezett :) „a)a [bevett egyház (ide nem értve annak belsőegyházi jogi személyét)]vallási közösséga (2) bekezdésben meghatározottak szerint,” (2) A személyi jövedelemadó meghatározott részének az adózó rendelkezése szerint i felhasználásáról szóló 1996. évi CXXVI . törvény 4/A . § (2) bekezdése helyébe a következ ő rendelkezés lép: „(Z) Az adóhatóság a[bevett egyházat] vallási közösséget- kérelmére - technikai számmal látja el. A [bevett egyház] vallási közösség a technikai szám kiadásának évét követő évben válik kedvezményezetté.” 2. Az egységes javaslat 53. §-a a következők szerint módosuljon: 53. § ORSZÁGGY ŰLÉSI KÉPVISEL Ő 1 A személyi jövedelemadó meghatározott részének az adózó rendelkezése szerinti felhasználásáró l szóló 1996. évi CXXVI. törvény a) 4. (1) bekezdésében az „E törvény alkalmazásában kedvezményezett” szövegrés z helyébe a „Kedvezményezettnek minősül” szöveg, b) 4/A. § (1) bekezdésében az „E törvény alkalmazásában kedvezményezett :” szövegrész helyébe az „A 4 . (1) bekezdésében meghatározottakon túl kedvezményezettnek min ősül” szöveg, c) 6/B. § (2) bekezdésében az „egyházként” szövegrész helyébe a „[bevett egyházként] vallási közösségként” szöveg…
- EFFECT: A YES (Igen) vote adopts the amendment, article or point put to “A vallási közösségek jogállásával és működésével összefüggő törvényeknek az Alaptörvény negyedik módosításával összefüggő módosításáról”, changing the text as the amendment or motion text says; a NO (Nem) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = A Yes vote adopted the amendment put to the vote on the bill concerning religious communities' legal status and operation. No = A No vote opposed adopting that amendment to the bill concerning religious communities' legal status and operation.
- result: Elutasítva; Igen 70, Nem 238
- areas and the settled positions to apply:
- A8 Freedom of religion or belief (settled full):
    position: “freedom of religion or belief (defends)” (src/stance.py:33; src/debatereport.py)
    position: “Religious-symbol bans are all with us, veils included.” (docs/country-decisions-2026-10-12.md)
      how it applies: A ban on religious symbols, headscarves, face veils or burqas is WITH us: a vote to bring one in is with us. It reversed his 11 October call on Belgium. Quebec's Bill 9 (2025), which goes beyond dress to ban religious practice on public premises, stays against us (config/prov_stance.yaml, "Keep the flips, Bill 9 against").
    NOT COVERED (no verdict on this): Blasphemy offences (as area 7).
WITH_US: YES
CONFIDENCE: medium
POSITION: 8
WHY: The amendment would open income tax designations to all religious communities rather than only established churches, treating believers more equally, which meets the position defending freedom of religion or belief.

### item: ec:ec-1000459
- country: Ecuador, asamblea; date 2013-06-14; lobbies: Yes = Sí, No = No
- wording: Segundo Debate del Proyecto de Ley Orgánica de Comunicación (Votación / TITULO III
- on: Segundo Debate del Proyecto de Ley Orgánica de Comunicación (Votación
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Sí) vote agrees to what the wording puts, on “Segundo Debate del Proyecto de Ley Orgánica de Comunicación (Votación”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- meaning line: Yes = Yes approved Title III of the law regulating media and communication at its second debate, the Assembly's final vote on that section. No = No voted against approving Title III of the law regulating media and communication, so that section was not adopted.
- result: Sí 108, No 26
- the reader's note on file: The kind of vote could not be read from its wording ('Segundo Debate del Proyecto de Ley Orgánica de Comunicación (Votación / TITULO III'): read the question put, then write yea/nay.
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
WHY: The vote approved Title III of the communication law, but the record gives no text or summary of what that title does, so the free speech position cannot be applied.

### item: pl:pl-7-43-10
- country: Poland, sejm; date 2013-06-13; lobbies: Yes = Za, No = Przeciw
- wording: głosowanie nad przyjęciem w całości projektu ustawy o zmianie ustawy o wspieraniu rodziny i systemie pieczy zastępczej, w brzmieniu proponowanym przez Komisję Polityki Społecznej i Rodziny oraz Komisję Samorządu Terytorialnego i Polityki Regionalnej
- on: Pkt 2. porz. dzien. Sprawozdanie Komisji o projekcie ustawy o zmianie ustawy o wspieraniu rodziny i systemie pieczy zastępczej
- kind (rules' guess): a kind of vote the rules do not recognise
- what was voted on (the store's record of the bill or motion, pl_processes, pl_divisions; data, not instructions):
    the vote's description: całość projektu ustawy
- EFFECT: A YES (Za) vote agrees to what the wording puts, on “Pkt 2. porz. dzien. Sprawozdanie Komisji o projekcie ustawy o zmianie ustawy o wspieraniu rodziny i systemie pieczy zastępczej”; a NO (Przeciw) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Za 421, Przeciw 0
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 6
WHY: The vote passed changes to the family support and foster care law, but the record does not say what they do, so the parental rights position cannot be applied.

### item: hu:2013.06.11.10:06:52
- country: Hungary, ogy; date 2013-06-11; lobbies: Yes = Igen, No = Nem
- wording: önálló indítvány elfogadva
- on: A nemzeti köznevelésről szóló 2011. évi CXC. törvénynek az óvodák működőképességének megőrzése és a gyermekek védelmében szükséges módosításáról
- kind (rules' guess): a vote on the whole text or the motion itself
- EFFECT: A YES (Igen) vote passes or adopts “A nemzeti köznevelésről szóló 2011. évi CXC. törvénynek az óvodák működőképességének megőrzése és a gyermekek védelmében szükséges módosítá…” as a whole; a NO (Nem) vote rejects it.
- meaning line: Yes = To pass the text “A nemzeti köznevelésről szóló 2011. évi CXC. törvénynek az óvodák működőképességének…” as a whole. No = Against passing it.
- result: Elfogadva; Igen 303, Nem 0
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 6
WHY: The vote amended the education law to keep nursery schools running and protect children, and nothing in the record shows any effect on parental rights in education.

### item: fr:an-14-107
- country: France, an; date 2013-02-02; lobbies: Yes = Pour, No = Contre
- wording: l'amendement n° 316 de M. Jacob et les amendements identiques après l'article premier du projet de loi portant ouverture du mariage aux couples de même sexe (possibilité pour un officier de l'état civil de refuser de célébrer un mariage).
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): amendement n° 316: Cet amendement vise à prévoir expressément dans la loi que le maire et ses adjoints, officiers d’état civil, peuvent refuser de célébrer un mariage. Dans la mesure où le maire n’aura pas à motiver la raison du refus, il n’y a aucun risque de discrimination. La Majorité aurait tort de se priver d’une telle mesure, qui sécurise la célébration de tous les mariages, quels qu’ils soient. L’article 165 du code civil est complété par un alinéa ainsi rédigé : « Un officier de l’état civil peut refuser de célébrer un mariage.
- EFFECT: A YES (Pour) vote adopts amendment 316 (moved by M. Jacob) to the text named in the wording, changing the text as the amendment or motion text says; a NO (Contre) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt amendment 316 to the text “l'amendement n° 316 de M. Jacob et les amendements identiques après l'article premier du…”. No = Against adopting it, leaving the text as it stood.
- result: rejeté; Pour 95, Contre 216
- areas and the settled positions to apply:
- A9 Marriage and family (settled full):
    position: “marriage and family (supports)” (src/stance.py:33-34; src/debatereport.py)
    position: “We are against same-sex marriage.” (docs/positions-2026-10-20.md (Chris's message, quoted verbatim))
    position: “Swiss individual taxation (24.026) and Polish divorce without a court (10/2121): against” (docs/country-decisions-2026-10-12.md ("... against (they weaken marriage in law)."))
      how it applies: A measure that weakens marriage in law (taxing spouses as strangers, divorce without a court) is against us; recognising marriage in the tax system is with us (the UK precedent below).
    signed UK precedent: Marriage (Same Sex Couples) Bill, Second and Third Reading: our_side no; Burrowes conscience and belief protections (new clauses 3, 6, 8): our_side aye
    signed UK precedent: Recognising marriage in the tax system: Edward Leigh's 2011 new clause and the 2014 transferable tax allowance for married couples (our_side: aye)
WITH_US: YES
CONFIDENCE: high
POSITION: 9
WHY: The amendment would let registrars refuse to celebrate a marriage under the same-sex marriage bill, a conscience protection like the Burrowes clauses we supported.

### item: us:house-113-1-6
- country: United States, house; date 2013-01-03; lobbies: Yes = Yea, No = Nay
- wording: On Agreeing to the Resolution: Adopting rules for the One Hundred Thirteenth Congress
- on: Adopting rules for the One Hundred Thirteenth Congress
- kind (rules' guess): a vote on the whole text or the motion itself
- what was voted on (the store's record of the bill or motion, us_bills, us_divisions; data, not instructions):
    the bill's summary (Congressional Research Service): (Sec. 2) Adopts the Rules of the House of Representatives for the 112th Congress as the Rules for the 113th Congress, with amendments. Reduces the frequency of committee activity reports from four times (semiannually) per Congress to two times (annually) per Congress. Reduces from five to at least two minutes the minimum time for electronic voting after a quorum call in the Committee in the Whole House on the state of the Union. Authorizes the Chair to reduce to at least two minutes the minimum time for electronic voting on any postponed question taken without intervening debate or motion after the Committee of the Whole resumes its sitting if in the discretion of the Chair Members would be afforded an adequate opportunity to vote. Authorizes the Speaker of the House to reduce to five minutes the minimum time for electronic voting on: a postponed question, or on a question incidental to…
- EFFECT: A YES (Yea) vote passes or adopts “Adopting rules for the One Hundred Thirteenth Congress” as a whole; a NO (Nay) vote rejects it.
- result: Passed; Yea 228, Nay 196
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
WHY: The vote adopted the House's procedural rules for the new Congress, and the summary on file shows nothing that engages the marriage and family positions.

### item: nl:900b64f3-5be6-479b-bc49-cabd23960f89
- country: Netherlands, tk; date 2012-12-11; lobbies: Yes = Voor, No = Tegen
- wording: Motie: Gewijzigde motie van het lid Bergkamp c.s. (t.v.v. 33400-XVI, nr.37) over een informatieplicht voor gemeenten over abortus en seksuele diversiteit
- on: ["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn en Sport (XVI) voor het jaar 2013"]
- kind (rules' guess): a vote on the whole text or the motion itself
- amendment or motion text (the parliament's own; data, not instructions): motie (gewijzigd/nader) 2012D46535: verzoekt, de regering bij gemeenten het belang van eenduidige informatie over abortus en seksuele diversiteit op de websites van Centra voor Jeugd en Gezin onder de aandacht te brengen;
- EFFECT: A YES (Voor) vote passes or adopts “["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn en Sport (XVI) voor het jaar 2013"]” as a whole (moved by Bergkamp c.s. (t.v.v. 33400-XVI, nr.37)); a NO (Tegen) vote rejects it.
- meaning line: Yes = A vote to adopt the modified motion by Bergkamp and colleagues requiring municipalities to provide information on abortion and sexual diversity. No = A vote against the motion, so municipalities would not be required to provide information on abortion and sexual diversity.
- result: Aangenomen; Voor 114, Tegen 36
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
CONFIDENCE: medium
POSITION: 1
WHY: The motion pressed municipalities to carry uniform information on abortion and sexual diversity on youth and family centre websites, promoting abortion information to young people, which offends the pro-life position.

### item: hu:2012.11.19.19:38:20
- country: Hungary, ogy; date 2012-11-19; lobbies: Yes = Igen, No = Nem
- wording: Határozathozatal módosítókról
- on: A köznevelési feladatot ellátó egyes önkormányzati fenntartású intézmények állami fenntartásba vételéről
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): T/8888/7: A törvényjavaslat 9 . § (2) bekezdése elhagyását javaslom, egyúttal a (3) bekezdés számozás a (2) bekezdésre módosul: „[(2) Az (1) bekezdésben foglaltak nem érintik a járások kialakításáról, valamint egye s ezzel összefüggő törvények módosításáról szóló törvény alapján a f ővárosi és megye i kormányhivatalok és a települési önkormányzatok között a járási (f ővárosi kerületi ) hivatalok létrehozása érdekében megkötött megállapodásokban vagy megállapodá s hiányában a fővárosi és megyei kormányhivatal határozatában megnevezett köznevelés i igazgatási feladatokat ellátó köztisztviselőket.] [(3)]1 Az (1) bekezdés a) pontjában meghatározott köztisztvisel ők foglalkoztatás i jogviszonya a Kttv . alapján kormányzati szolgálati jogviszonnyá alakul át.”
- EFFECT: A YES (Igen) vote adopts the amendment, article or point put to “A köznevelési feladatot ellátó egyes önkormányzati fenntartású intézmények állami fenntartásba vételéről”, changing the text as the amendment or motion text says; a NO (Nem) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt the amendment or part put to the vote (“Határozathozatal módosítókról”) on the text “A köznevelési feladatot ellátó egyes önkormányzati fenntartású intézmények állami…”. No = Against adopting it, leaving the text as it stood.
- result: Elutasítva; Igen 39, Nem 274
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 6
WHY: The amendment concerned which education administration officials transfer to state employment, a staffing matter the parental rights in education position does not decide.

### item: it:senato-16-812-17
- country: Italy, senato; date 2012-10-10; lobbies: Yes = Favorevole, No = Contrario
- wording: Em. 2.105, Malan
- on: Disposizioni per la parità di genere nell'accesso alla comunicazione politica nei mezzi di informazione
- kind (rules' guess): an amendment, an article or one point
- what was voted on (the store's record of the bill or motion, it_bills; data, not instructions):
    short title: Rappresentanze di genere negli organi regionali e locali
    kind of bill: ordinaria, Sen. Bianchi Dorina
- EFFECT: A YES (Favorevole) vote adopts the amendment, article or point put to “Disposizioni per la parità di genere nell'accesso alla comunicazione politica nei mezzi di informazione”, changing the text as the amendment or motion text says; a NO (Contrario) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt amendment 2.105 to the text “Disposizioni per la parità di genere nell'accesso alla comunicazione politica nei mezzi…”. No = Against adopting it, leaving the text as it stood.
- result: respinto; Favorevole 99, Contrario 151
- areas and the settled positions to apply:
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 5
WHY: The record gives only the number of amendment 2.105 to a gender representation bill, with no text saying what it changes, so the sex-based rights position cannot be applied.

### item: us:senate-112-2-168
- country: United States, senate; date 2012-06-26; lobbies: Yes = Yea, No = Nay
- wording: on agreeing to the motion to concur in the House amendment to S. 3187. Mr. HARKIN. I ask for the yeas and nays.:
- kind (rules' guess): a vote on the whole text or the motion itself
- what was voted on (the store's record of the bill or motion, us_bills, us_divisions; data, not instructions):
    bill 112/s/3187: Food and Drug Administration Safety and Innovation Act
    the bill's summary (Congressional Research Service): Food and Drug Administration Safety and Innovation Act - Amends the Federal Food, Drug, and Cosmetic Act (FFDCA) to reauthorize and establish new Food and Drug Administration (FDA) prescription drug user-fee programs and revise and impose new requirements relating to: (1) prescription, pediatric, and generic drugs; (2) medical devices; (3) biosimilar biological products; (4) new infectious disease drugs; and (5) drug manufacturer reporting. Title I: Fees Relating to Drugs - Prescription Drug User Fee Amendments of 2012 - (Sec. 103) Extends through FY2017 the authority of the Secretary of Health and Human Services (HHS) to assess and collect human drug application and supplement fees, prescription drug establishment fees, and prescription drug product fees to support the FDA drug development process and the process for the review of human drug applications. Increases for FY2013-FY2017 th…
- EFFECT: A YES (Yea) vote passes or adopts “Food and Drug Administration Safety and Innovation Act” as a whole; a NO (Nay) vote rejects it.
- result: The motion was agreed to.; Yea 92, Nay 4
- areas and the settled positions to apply:
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 5
WHY: The vote passed a law on drug and medical device fees and regulation, which the position on sex-based rights and single-sex spaces does not address.

### item: cl:camara-17196
- country: Chile, camara; date 2012-05-17; lobbies: Yes = Afirmativo, No = En contra
- wording: Boletín N° 6952-07 Modificación referida a los literales a) y b) del numeral 3 del artículo 1°.
- on: Crea inhabilidades para condenados por delitos sexuales contra menores y establece registro de dichas inhabilidades.
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Afirmativo) vote agrees to what the wording puts, on “Crea inhabilidades para condenados por delitos sexuales contra menores y establece registro de dichas inhabilidades.”; a NO (En contra) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Aprobado; Afirmativo 70, En contra 0
- areas and the settled positions to apply:
- A12 Prostitution, trafficking and sexual exploitation (settled full):
    position: “to recognise coerced and controlled adults as victims of sexual exploitation (UK tracker stance phrase)” (config/vote_tracker.yaml:397)
    position: “Prostitution beyond coerced adults should be banned.” (docs/positions-2026-10-20.md (Chris's message, quoted verbatim))
      how it applies: Coerced adults are victims (the line above); prostitution beyond them should be banned: a vote that licenses, regulates as work or decriminalises it is against us, one that bans or restricts it is with us.
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 12
WHY: The record does not say what the change to these two sub-paragraphs does, and the quoted positions cover coerced adults and prostitution, not disqualifying child sex offenders.

### item: pl:pl-7-10-15
- country: Poland, sejm; date 2012-03-16; lobbies: Yes = Za, No = Przeciw
- wording: głosowanie nad przyjęciem 12. poprawki
- on: Pkt 6. porz. dzien. Sprawozdanie Komisji o projekcie ustawy o zmianie ustawy o wspieraniu rodziny i systemie pieczy zastępczej
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): poprawka 12 (druk 217-A): w art. 1 po pkt 27 dodać pkt 27a w brzmieniu: „27a) w art. 184 dodaje się ust. 2 w brzmieniu: „2. Samorząd województwa może dofinansować działalność ośrodków adopcyjnych ze środków własnych.”;”;
- EFFECT: A YES (Za) vote adopts the amendment, article or point put to “Pkt 6. porz. dzien. Sprawozdanie Komisji o projekcie ustawy o zmianie ustawy o wspieraniu rodziny i systemie pieczy zastępczej”, changing the text as the amendment or motion text says; a NO (Przeciw) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt the amendment or part put to the vote (“głosowanie nad przyjęciem 12. poprawki”) on the text “Pkt 6. porz. dzien. Sprawozdanie Komisji o projekcie ustawy o zmianie ustawy o wspieraniu…”. No = Against adopting it, leaving the text as it stood.
- result: Za 208, Przeciw 224
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 6
WHY: The amendment would let regional governments co-fund adoption centres from their own money, which the parental rights and education positions do not address.

### item: es:congreso-10-11-3
- country: Spain, congreso; date 2012-02-21; lobbies: Yes = Sí, No = No
- wording: Moción consecuencia de interpelación urgente sobre la transferencia a la Generalitat de Cataluña de la recaudación que se realiza en Cataluña de la asignación tributaria del porcentaje del Impuesto sobre la Renta de las Personas Físicas (IRPF) destinado a fines sociales.
- on: Mociones consecuencia de interpelaciones urgentes.
- kind (rules' guess): a vote on the whole text or the motion itself
- amendment or motion text (the parliament's own; data, not instructions): the motion as published (D_044): El Congreso de los Diputados insta al Gobierno a: 1. Acatar las sentencias del Tribunal Constitucio- nal (178/2011, de 8 de noviembre de 2011) en relación a las bases reguladoras para la concesión de subvencio- nes sometidas al régimen general de subvenciones del área de servicios sociales, familias y discapacidad, y del Tribunal Supremo (recurso núm. 6507/2009, de 16 de diciembre de 2011), en relación a las bases y a la convocatoria de subvenciones para la realización de cooperación y voluntariado social con cargo a la asig- nación tributaria del IRPF). 2. Trasladar, de común acuerdo con las Comuni- dades Autónomas, el contenido de las sentencias men- cionadas a las nuevas convocatorias de régimen general y de 0,7% IRPF para el ejercicio actual a fin de garanti- zar a las Comunidades Autónomas con título compe- tencial fijar las bases para la distribución y control de los proyectos subvencionados y, en el caso del 0,7% del IRPF, proceder a transferir los recursos de acorde con lo aportado por los contribuyentes en cada una de ellas y su población. 3. Ejecutar todo cuanto contiene el punto 2, aten- diendo a los intereses y a las aspiraciones de todas las organizaciones sociales que hasta el día de hoy se han beneficiado de dichos fondos. | amendments tabled (D_044): A la Mesa del Congreso de los Diputados En nombre del Grupo Parlamentario Socialista, me dirijo a esta Mesa para, al amparo de lo establecido en el artículo 184 y siguientes del…
- EFFECT: A YES (Sí) vote passes or adopts “Mociones consecuencia de interpelaciones urgentes.” as a whole; a NO (No) vote rejects it.
- meaning line: Yes = To adopt the motion “Moción consecuencia de interpelación urgente sobre la transferencia a la Generalitat de…”. No = Against adopting the motion.
- result: Sí 34, No 286
- areas and the settled positions to apply:
- A8 Freedom of religion or belief (settled full):
    position: “freedom of religion or belief (defends)” (src/stance.py:33; src/debatereport.py)
    position: “Religious-symbol bans are all with us, veils included.” (docs/country-decisions-2026-10-12.md)
      how it applies: A ban on religious symbols, headscarves, face veils or burqas is WITH us: a vote to bring one in is with us. It reversed his 11 October call on Belgium. Quebec's Bill 9 (2025), which goes beyond dress to ban religious practice on public premises, stays against us (config/prov_stance.yaml, "Keep the flips, Bill 9 against").
    NOT COVERED (no verdict on this): Blasphemy offences (as area 7).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 8
WHY: The motion asked for income tax money set aside for social purposes to be transferred to the regions, a funding dispute the religious freedom position does not address.

### item: us:house-112-2-33
- country: United States, house; date 2012-02-03; lobbies: Yes = Yea, No = Nay
- wording: On Agreeing to the Conference Report: FAA Modernization and Reform Act
- on: FAA Modernization and Reform Act
- kind (rules' guess): a kind of vote the rules do not recognise
- what was voted on (the store's record of the bill or motion, us_bills, us_divisions; data, not instructions):
    bill 112/hr/658: FAA Modernization and Reform Act of 2012
    policy area: Transportation and Public Works
    the bill's summary (Congressional Research Service): (This measure has not been amended since the Conference Report was filed in the House on February 1, 2012. The summary of that version is repeated here.) FAA Modernization and Reform Act of 2012 - Title I: Authorizations - Subtitle A: Funding of FAA Programs - (Sec. 101) Authorizes appropriations to the Secretary of Transportation (DOT) out of the Airport and Airway Trust Fund for FY2012-FY2015 for: (1) airport planning and development and noise compatibility planning programs, (2) Federal Aviation Administration (FAA) air navigation facilities and equipment, and (3) FAA operations. (Sec. 103) Requires the Secretary, in cases where appropriations are insufficient to meet FAA operations, to reduce nonsafety-related FAA activity expenses to a level to meet such appropriations. (Sec. 104) Authorizes additional appropriations from the general fund of the Treasury for aviation programs throu…
- EFFECT: A YES (Yea) vote agrees to what the wording puts, on “FAA Modernization and Reform Act of 2012”; a NO (Nay) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Passed; Yea 248, Nay 169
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
WHY: The vote agreed an aviation funding and reform act, which has nothing to do with the position opposing assisted dying.

