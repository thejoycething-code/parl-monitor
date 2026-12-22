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

### item: sk:56387
- country: Slovakia, nrsr; date 2025-04-16; lobbies: Yes = Za, No = Proti
- wording: Návrh poslancov Národnej rady Slovenskej republiky Dagmar KRAMPLOVEJ, Milana GARAJA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 213/1997 Z. z. o neziskových organizáciách poskytujúcich všeobecne prospešné služby v znení neskorších predpisov a ktorým sa menia a dopĺňajú niektoré zákony (tlač 245) - druhé čítanie. Hlasovanie o bode 18 informácie.
- on: Návrh poslancov Národnej rady Slovenskej republiky Dagmar KRAMPLOVEJ, Milana GARAJA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 213/1997 Z. z. o neziskových organizáciách poskytujúcich všeobecne prospešné služby v znení neskorších predpisov a ktorým sa menia a dopĺňajú…
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Za) vote agrees to what the wording puts, on “Návrh poslancov Národnej rady Slovenskej republiky Dagmar KRAMPLOVEJ, Milana GARAJA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a…”; a NO (Proti) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Návrh neprešiel; Za 0, Proti 136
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
WHY: The bill's title does not say what it changes in the NGO law, and no quoted free speech, privacy or ID position plainly decides the second-reading vote, so the record cannot settle it.

### item: eu:MTG-PL-2025-04-02-DEC-174569
- country: European Parliament, plenary; date 2025-04-02; lobbies: Yes = For, No = Against
- wording: Guidelines for the 2026 budget - Section III, A10-0042/2025 - Andrzej Halicki - After § 3 - Am 50
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): Amendment 50 to A10-0042/2025 (Paragraph 3 a (new)): 3a.Highlights that the Budapest Declaration on the New European Competitiveness Deal declares that competitiveness is a horizontal issue and as such it should be mainstreamed in all policies; recalls that competitiveness is to be improved not through redistribution, but through the creation of an appropriate enabling framework; requests that the starting point should be simplification and deregulation on the EU level;
- EFFECT: A YES (For) vote adopts amendment 50 to “Guidelines for the 2026 budget – Section III — A10-0042/2025 – Andrzej Halicki – After § 3 – Am 50”, changing the text as the amendment or motion text says; a NO (Against) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- result: REJECTED; For 210, Against 434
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
WHY: Amendment 50 asks for competitiveness through simplification and deregulation, touching no free speech, privacy or age-check position, so no quoted position plainly decides this budget vote.

### item: eu:MTG-PL-2025-04-02-DEC-174613
- country: European Parliament, plenary; date 2025-04-02; lobbies: Yes = For, No = Against
- wording: Guidelines for the 2026 budget - Section III, A10-0042/2025 - Andrzej Halicki - After § 19 - Am 33
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): Amendment 33 to A10-0042/2025 (Paragraph 19 a (new)): 19a.Recalls that families are the main pillar that supports the burden of social expenditure in the EU, especially those with children in their care; notes, at the same time, that families are also those who are suffering the most and enduring the consequences of the successive economic crises that we have suffered over the last 15 years; stresses, for all these reasons, that they must be the subject of special attention in the relevant aspects of the EU budget and of the European Pillar of Social Rights priorities;
- EFFECT: A YES (For) vote adopts amendment 33 to “Guidelines for the 2026 budget – Section III — A10-0042/2025 – Andrzej Halicki – After § 19 – Am 33”, changing the text as the amendment or motion text says; a NO (Against) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- result: ADOPTED; For 372, Against 279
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
WHY: Amendment 33 recognises families' burden in social spending and asks for them to get attention in the EU budget, touching no free speech, privacy or ID-check position, so no quoted position decides it.

### item: eu:MTG-PL-2025-03-12-DEC-172247
- country: European Parliament, plenary; date 2025-03-12; lobbies: Yes = For, No = Against
- wording: European Semester for economic policy coordination: employment and social priorities for 2025, A10-0023/2025 - Maravillas Abadía Jover - § 17/1: the text without the words ‘non-EU born individuals, LGBTI’ and the words ‘with binding targets to reduce homelessness’
- kind (rules' guess): an amendment, an article or one point
- EFFECT: A YES (For) vote adopts the amendment, article or point put to “European Semester for economic policy coordination: employment and social priorities for 2025 — A10–0023/2025 – Maravillas Abadía Jover – §…”, changing the text as the amendment or motion text says; a NO (Against) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- result: ADOPTED; For 544, Against 109
- areas and the settled positions to apply:
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 5
WHY: The change drops "LGBTI" and binding homelessness targets from employment priorities; it concerns no single-sex space, so the quoted single-sex position does not plainly decide it.

### item: fr:senat-2024-208
- country: France, senat; date 2025-02-20; lobbies: Yes = Pour, No = Contre
- wording: sur l'article unique de la proposition de loi visant à interdire un mariage en France lorsque l'un des futurs époux réside de façon irrégulière sur le territoire
- kind (rules' guess): an amendment, an article or one point
- EFFECT: A YES (Pour) vote adopts the amendment, article or point put to the text named in the wording, changing the text as the amendment or motion text says; a NO (Contre) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt the amendment or part put to the vote (“sur l'article unique de la proposition de loi visant à interdire un…”) on the text “sur l'article unique de la proposition de loi visant à interdire… No = Against adopting it, leaving the text as it stood.
- result: Pour 229, Contre 113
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
WHY: The article bans marriage where one spouse is irregularly resident; it restricts who may marry rather than weakening marriage in law as the quoted examples do, so neither lobby plainly meets the position.

### item: eu:MTG-PL-2025-02-11-DEC-171687
- country: European Parliament, plenary; date 2025-02-11; lobbies: Yes = For, No = Against
- wording: European Central Bank - annual report 2024, § 36
- kind (rules' guess): an amendment, an article or one point
- EFFECT: A YES (For) vote adopts the amendment, article or point put to “European Central Bank – annual report 2024 — § 36”, changing the text as the amendment or motion text says; a NO (Against) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- result: ADOPTED; For 382, Against 181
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
WHY: The record gives only the paragraph number of the ECB annual report, with no text or summary of what § 36 changes, so the vote cannot be read in full against the free speech or privacy positions.

### item: it:camera-vs19_413_025
- country: Italy, camera; date 2025-01-21; lobbies: Yes = Favorevole, No = Contrario
- wording: Emendamento 7.3 DORI DEVIS (AVS) - Votazione Emendamento 7.3 DDL n. 2196
- on: Conversione in legge, con modificazioni, del decreto-legge 29 novembre 2024, n. 178, recante misure urgenti in materia di giustizia
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): eme 7.3 ac 2196: Al comma 2, sostituire il capoverso «Art. 97-ter» con il seguente: Art. 97-ter. (Modalità di accertamento della fattibilità tecnica, ivi inclusa quella operativa, delle particolari modalità di controllo di cui agli articoli 275-bis, 282-bis e 282-ter del codice) 1. Con decreto del Ministro dell'interno, di concerto con il Ministro della giustizia e con il Ministro per la famiglia, la natalità e le pari opportunità da emanarsi entro trenta giorni dalla data di entrata in vigore della presente disposizione sono stabilite: a) le modalità per l'accertamento della fattibilità tecnica, ivi inclusa quella operativa, di cui agli articoli 275-bis, 282-bis e 282-ter del codice, analizzando, anche negli specifici casi e contesti applicativi, le caratteristiche dei luoghi, le distanze, la copertura di rete, la qualità della connessione e i tempi di trasmissione dei segnali elettronici del luogo o dell'area di installazione, la gestione dei predetti mezzi o strumenti e ogni altra circostanza rilevante in concreto ai fini della valutazione dell'efficacia del controllo sull'osservanza delle prescrizioni imposte all'imputato; b) le modalità di verifica periodica, con cadenza almeno mensile, della fattibilità tecnica, ivi compresa quella operativa, tenuto conto anche del concreto funzionamento degli strumenti elettronici di controllo; c) le modalità di applicazione degli strumenti elettronici di controllo, in particolare quando previsto dagli articoli 275-bis, 282-bis e…
- what was voted on (the store's record of the bill or motion, it_bills; data, not instructions):
    kind of bill: di conversione di decreto-legge, Pres. Consiglio Meloni Giorgia (Meloni-I), Ministro giustizia Nordio Carlo (Meloni-I) ed altri.
- EFFECT: A YES (Favorevole) vote adopts amendment 7.3 to “Conversione in legge, con modificazioni, del decreto-legge 29 novembre 2024, n. 178, recante misure urgenti in materia di giustizia”, changing the text as the amendment or motion text says; a NO (Contrario) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt amendment 7.3 to the text “Conversione in legge, con modificazioni, del decreto-legge 29 novembre 2024, n. 178…”. No = Against adopting it, leaving the text as it stood.
- result: Respinta; Favorevole 107, Contrario 169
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
WHY: Amendment 7.3 sets technical rules for electronic monitoring under protective orders against violent offenders; it is criminal procedure, not marriage or family law, so the quoted marriage position does not decide it.

### item: eu:MTG-PL-2024-12-19-DEC-171299
- country: European Parliament, plenary; date 2024-12-19; lobbies: Yes = For, No = Against
- wording: Recommendation to the Council on the EU priorities for the 69th session of the UN Commission on the Status of Women, A10-0030/2024 - Lina Gálvez - § 1, point a/1: the text without the words ‘and rights’
- kind (rules' guess): an amendment, an article or one point
- EFFECT: A YES (For) vote adopts the amendment, article or point put to “Recommendation to the Council on the EU priorities for the 69th session of the UN Commission on the Status of Women — A10–0030/2024 – Lina…”, changing the text as the amendment or motion text says; a NO (Against) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- result: ADOPTED; For 464, Against 99
- areas and the settled positions to apply:
- A1 Abortion (settled full):
    position: “abortion (pro-life)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    signed UK precedent: against decriminalising abortion / against abortion clinic buffer zones (UK tracker stance phrases)
    signed UK precedent: Supported Nadine Dorries's amendment: women requesting an abortion should be offered counselling from a provider with no stake in abortion. (our_side: aye)
    signed UK precedent: Sex-selective abortion: Fiona Bruce's proposals to state plainly in law that abortion on the grounds of the baby's sex is illegal (our_side: aye)
    signed UK precedent: Abortion decriminalisation (the 2017 Bill): Diana Johnson's ten minute rule Bill to repeal the criminal offences relating to abortion (our_side: no)
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 1
WHY: The record shows only the deleted words ‘and rights’, not the phrase they sit in, so it cannot be read as an abortion vote against the quoted abortion position.

### item: mx:dip-66-57
- country: Mexico, diputados; date 2024-12-11; lobbies: Yes = A favor, No = En contra
- wording: DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA LA IGUALDAD ENTRE MUJERES Y HOMBRES, DE LA LEY GENERAL DE ACCESO DE LAS MUJERES A UNA VIDA LIBRE DE VIOLENCIA Y DEL CÓDIGO NACIONAL DE PROCEDIMIENTOS CIVILES Y FAMILIARES (EN LO GENERAL Y EN LO PARTICULAR)
- kind (rules' guess): a vote on the whole text or the motion itself
- EFFECT: A YES (A favor) vote passes or adopts “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA LA IGUALDAD ENTRE MUJERES Y HOMBRES, DE LA LEY GEN…” as a whole; a NO (En contra) vote rejects it.
- meaning line: Yes = To approve the text “DECRETO POR EL QUE SE REFORMAN Y ADICIONAN DIVERSAS DISPOSICIONES DE LA LEY GENERAL PARA…” in general and in its articles, in one vote. No = Against approving it.
- result: A favor 445, En contra 0
- areas and the settled positions to apply:
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 5
WHY: The title reforms equality and violence-against-women laws but does not say it touches single-sex spaces or sex-based rights, so the quoted single-sex position does not plainly decide this unanimous vote.

### item: sv:sv-08C88344-8D71-4E80-B231-CA361931B1C6
- country: El Salvador, al; date 2024-12-05; lobbies: Yes = Sí, No = No
- wording: PIEZA 5A FS: Solicitud de diputados del grupo parlamentario Nuevas Ideas, en el sentido se emita pronunciamiento público en el marco de celebrarse el 5 de diciembre de cada año, “Día Nacional del Pastor Evangélico Salvadoreño”.
- on: Pronunciamiento Día Nacional del Pastor Evangelico Salvadoreño.
- kind (rules' guess): a vote on the whole text or the motion itself
- EFFECT: A YES (Sí) vote passes or adopts “Pronunciamiento Día Nacional del Pastor Evangelico Salvadoreño.” as a whole; a NO (No) vote rejects it.
- meaning line: Yes = To pass the text “Pronunciamiento Día Nacional del Pastor Evangelico Salvadoreño.” as a whole. No = Against passing it.
- result: Sí 59, No 0
- areas and the settled positions to apply:
- A8 Freedom of religion or belief (settled full):
    position: “freedom of religion or belief (defends)” (src/stance.py:33; src/debatereport.py)
    position: “Religious-symbol bans are all with us, veils included.” (docs/country-decisions-2026-10-12.md)
      how it applies: A ban on religious symbols, headscarves, face veils or burqas is WITH us: a vote to bring one in is with us. It reversed his 11 October call on Belgium. Quebec's Bill 9 (2025), which goes beyond dress to ban religious practice on public premises, stays against us (config/prov_stance.yaml, "Keep the flips, Bill 9 against").
    NOT COVERED (no verdict on this): Blasphemy offences (as area 7).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 8
WHY: A commemorative pronouncement for evangelical pastors' day neither bans religious symbols nor restricts belief, so the quoted religious-symbol position does not plainly decide this vote.

### item: pl:pl-10-22-37
- country: Poland, sejm; date 2024-11-21; lobbies: Yes = Za, No = Przeciw
- wording: wniosek mniejszości 3
- on: Pkt. 11 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o systemie oświaty oraz niektórych innych ustaw (druki nr 759, 807 i 807-A)
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): wniosek mniejszości 3 (druk 807): w art. 9 w ust. 1 w pkt 2 wyrazy „przystąpił do przedmiotu dodatkowego w części pisemnej” zastąpić wyrazami „przystąpił przynajmniej do jednego przedmiotu dodatkowego w części pisemnej i otrzymał z jednego przedmiotu dodatkowego co najmniej 30 % punktów możliwych do uzyskania”.
- what was voted on (the store's record of the bill or motion, pl_processes, pl_divisions; data, not instructions):
    what the bill does (the Sejm's summary): projekt dotyczy wprowadzenia zmian dotyczących m.in. przeprowadzania egzaminów zewnętrznych: egzaminu maturalnego oraz egzaminu zawodowego polegających m.in. na przedłużeniu odstąpienia od warunku uzyskania 30% punktów możliwych do uzyskania z jednego wybranego przedmiotu dodatkowego na egzaminie maturalnym, wprowadzenia funkcji egzaminatora-weryfikatora, zapewnienia cyfrowego odzwierciedlenia wszystkich podręczników dopuszczonych do użytku szkolnego w postaci papierowej, możliwości wnoszenia urządzeń telekomunikacyjnych, które wyposażone są w aplikację monitorującą stan zdrowia osoby zdającej
- EFFECT: A YES (Za) vote adopts the amendment, article or point put to “Pkt. 11 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o systemie oświaty oraz niektórych innych ustaw (druki nr 759, 80…”, changing the text as the amendment or motion text says; a NO (Przeciw) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt the committee minority's motion to the text “Pkt. 11 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o systemie…”. No = Against adopting it, leaving the text as it stood.
- result: Za 202, Przeciw 237
- areas and the settled positions to apply:
- A6 Parental rights and education (settled full):
    position: “parental rights in education (supports)” (src/stance.py:32)
    position: “Smacking bans: against” (docs/country-decisions-2026-10-12.md ("Smacking bans: against (parental rights): Slovakia 9/673 and 9/1218."))
      how it applies: A ban on smacking or physical punishment by parents is against us (parental rights): a vote to bring one in is against us.
    signed UK precedent: for parental rights in education (UK tracker stance phrase)
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 6
WHY: The minority motion tightens an exam rule on 30 per cent in an additional subject; it concerns exam requirements, not parental rights in education, so no quoted position plainly decides it.

### item: sk:55326
- country: Slovakia, nrsr; date 2024-10-03; lobbies: Yes = Za, No = Proti
- wording: Vládny návrh zákona, ktorým sa menia a dopĺňajú niektoré zákony v súvislosti s ďalším zlepšovaním stavu verejných financií (tlač 483) - druhé čítanie. Hlasovanie o pozmeňujúcich návrhoch zo spoločnej správy výborov - body 2 až 9 a 11 až 32.
- on: Vládny návrh zákona, ktorým sa menia a dopĺňajú niektoré zákony v súvislosti s ďalším zlepšovaním stavu verejných financií
- kind (rules' guess): an amendment, an article or one point
- what was voted on (the store's record of the bill or motion, sk_bills; data, not instructions):
    from the print's documents (an excerpt): Vplyvy na rodinné prostredie, vzájomnú súdržnosť členov rodiny, výchovu detí, práva rodičov voči deťom, základné zásady zákona o rodine, uzavieranie manželstva a na disponibilný príjem domácností viacdetných rodín
- EFFECT: A YES (Za) vote adopts point(s) 2 az 9 a 11 az 32 to “Vládny návrh zákona, ktorým sa menia a dopĺňajú niektoré zákony v súvislosti s ďalším zlepšovaním stavu verejných financií”, changing the text as the amendment or motion text says; a NO (Proti) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = To adopt an amendment to the text “Vládny návrh zákona, ktorým sa menia a dopĺňajú niektoré zákony v súvislosti s ďalším…”. No = Against adopting it.
- result: Návrh prešiel; Za 79, Proti 46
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
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 9
WHY: Points 2 to 9 and 11 to 32 are a bundle of amendments to a public finances bill, and the record gives no text for them, so the marriage and parental-rights positions cannot be applied.

### item: eu:MTG-PL-2024-09-19-DEC-169647
- country: European Parliament, plenary; date 2024-09-19; lobbies: Yes = For, No = Against
- wording: Continued financial and military support to Ukraine by EU Member States, RC-B10-0028/2024 - § 9/1: ‘Underlines that insufficient deliveries of ammunition and weapons and restrictions on their use risk undermining efforts made so far and deeply deplores the d…
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): § 9 of RC-B10-0028/2024: 9.Underlines that insufficient deliveries of ammunition and weapons and restrictions on their use risk undermining efforts made so far and deeply deplores the declining financial volume of bilateral military aid to Ukraine from Member States, despite the strong statements made at the beginning of this year; reiterates, therefore, its calls on the Member States to fulfil their commitment of March 2023 to deliver one million rounds of ammunition to Ukraine, to accelerate weapons deliveries, in particular of modern air defence systems and other weapons and ammunition in response to clearly identified needs, including Taurus missiles; calls for the swift implementation of the commitments made in joint security commitments between the EU and Ukraine; reiterates its position that all EU Member States and NATO allies should collectively and individually commit to supporting Ukraine militarily, with no less than 0.25 % of their GDP annually;
- EFFECT: A YES (For) vote adopts the amendment, article or point put to “Continued financial and military support to Ukraine by EU Member States — RC-B10-0028/2024 – § 9/1: ‘Underlines that insufficient deliverie…”, changing the text as the amendment or motion text says; a NO (Against) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- result: ADOPTED; For 403, Against 159
- areas and the settled positions to apply:
- A1 Abortion (settled full):
    position: “abortion (pro-life)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    signed UK precedent: against decriminalising abortion / against abortion clinic buffer zones (UK tracker stance phrases)
    signed UK precedent: Supported Nadine Dorries's amendment: women requesting an abortion should be offered counselling from a provider with no stake in abortion. (our_side: aye)
    signed UK precedent: Sex-selective abortion: Fiona Bruce's proposals to state plainly in law that abortion on the grounds of the baby's sex is illegal (our_side: aye)
    signed UK precedent: Abortion decriminalisation (the 2017 Bill): Diana Johnson's ten minute rule Bill to repeal the criminal offences relating to abortion (our_side: no)
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 1
WHY: The paragraph calls for more Ukrainian military aid, including Taurus missiles; no quoted position covers military support, and the abortion and single-sex positions do not reach it.

### item: ch:nr-32725
- country: Switzerland, NR; date 2024-05-30; lobbies: Yes = Ja, No = Nein
- wording: Annahme des Postulates
- on: Studie über die Kosten von geschlechtsspezifischer Gewalt
- kind (rules' guess): a kind of vote the rules do not recognise
- amendment or motion text (the parliament's own; data, not instructions): Po. 22.4086: submitted text: Der Bundesrat wird beauftragt, einen Bericht über Ausmass und Kosten von geschlechterspezifischer Gewalt zu verfassen. Unter geschlechtsspezifischer Gewalt ist sexuelle und häusliche Gewalt zu verstehen, die in Paarbeziehungen, aber auch ausserhalb von Paarbeziehungen ausgeübt wird. Im Bericht sind die Empfehlungen und Schlussfolgerungen der vom Eidgenössischen Büro für Gleichstellung veröffentlichten INFRAS-Studie 2013 "Kosten von Gewalt in Paarbeziehungen" zu berücksichtigen. Zu berücksichtigen sind ebenfalls neuere internationale Studien, insbesondere die Studie "The costs of gender-based violence in the European Union" des Europäischen Instituts für Gleichstellungsfragen (EIGE). Dies, damit sich ein Quervergleich machen und dann die Entwicklung der Kosten auf der Zeitachse ablesen lassen.
- what was voted on (the store's record of the bill or motion, ch_businesses; data, not instructions):
    in French: Étude sur le coût des actes de violence fondés sur le genre
- EFFECT: A YES (Ja) vote agrees to what the wording puts (moved by Gysin Greta), on “Studie über die Kosten von geschlechtsspezifischer Gewalt”; a NO (Nein) vote refuses it. The record does not name the kind of vote: read the wording.
- meaning line: Yes = For adopting the text “Studie über die Kosten von geschlechtsspezifischer Gewalt”. No = For rejecting it.
- result: Ja 87, Nein 100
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
POSITION: 12
WHY: The postulate asks for a cost study of gender-based violence and says nothing about prostitution, so the prostitution position does not plainly decide the vote.

### item: pl:pl-10-11-55
- country: Poland, sejm; date 2024-05-15; lobbies: Yes = Za, No = Przeciw
- wording: głosowanie nad całością projektu.
- on: Pkt. 23 Sprawozdanie Komisji o rządowym projekcie ustawy o wspieraniu rodziców w aktywności zawodowej oraz w wychowaniu dziecka - "Aktywny rodzic" (druki nr 319 i 376)
- kind (rules' guess): a vote on the whole text or the motion itself
- what was voted on (the store's record of the bill or motion, pl_processes, pl_divisions; data, not instructions):
    the vote's description: całość projektu ustawy
    what the bill does (the Sejm's summary): projekt dotyczy wprowadzenia od 1 października 2024 roku dla rodziców dzieci w wieku od 12. do ukończenia 35. miesiąca życia następujących świadczeń: "aktywni rodzice w pracy" (tzw. babciowe), "aktywnie w żłobku" oraz "aktywnie w domu"; rodzice będą mogli skorzystać z jednego z wyżej wymienionych świadczeń
- EFFECT: A YES (Za) vote passes or adopts “Pkt. 23 Sprawozdanie Komisji o rządowym projekcie ustawy o wspieraniu rodziców w aktywności zawodowej oraz w wychowaniu dziecka - "Aktywny…” as a whole; a NO (Przeciw) vote rejects it.
- meaning line: Yes = To pass the text “Pkt. 23 Sprawozdanie Komisji o rządowym projekcie ustawy o wspieraniu rodziców w…” as a whole. No = Against passing it.
- result: Za 405, Przeciw 14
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
WHY: The whole bill gives parents of children aged 12 to 35 months cash support for work or home care; that supports family, which meets the marriage and family position.

### item: sk:54504
- country: Slovakia, nrsr; date 2024-02-27; lobbies: Yes = Za, No = Proti
- wording: Návrh poslancov Národnej rady Slovenskej republiky Simony PETRÍK, Lucie PLAVÁKOVEJ, Dany KLEINERT a Mareka LACKOVIČA na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 245/2008 Z. z. o výchove a vzdelávaní (školský zákon) a o zmene a doplnení niektorých zákonov v znení neskorších predpisov a ktorým sa mení a dopĺňa zákon č. 571/2009 Z. z. o rodičovskom príspevku a o zmene a doplnení niektorých zákonov v znení neskorších predpisov a ktorým sa mení a dopĺňa zákon č. 596/2003 Z. z. o štátnej…
- on: Návrh poslancov Národnej rady Slovenskej republiky Simony PETRÍK, Lucie PLAVÁKOVEJ, Dany KLEINERT a Mareka LACKOVIČA na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 245/2008 Z. z. o výchove a vzdelávaní (školský zákon) a o zmene a doplnení niektorých zákonov v znení neskorších predpisov a…
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Za) vote agrees to what the wording puts, on “Návrh poslancov Národnej rady Slovenskej republiky Simony PETRÍK, Lucie PLAVÁKOVEJ, Dany KLEINERT a Mareka LACKOVIČA na vydanie zákona, kto…”; a NO (Proti) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Návrh neprešiel; Za 49, Proti 34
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
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 6
WHY: The record shows only the start of the bill's title, amending the school and parental-allowance laws, with no summary of its changes, so the parental-rights and marriage positions cannot be applied.

### item: sk:52975
- country: Slovakia, nrsr; date 2024-02-08; lobbies: Yes = Za, No = Proti
- wording: Hlasovanie o procedurálnom návrhu - posl. Ľ. Galko.
- on: Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 300/2005 Z. z. Trestný zákon v znení neskorších predpisov a ktorým sa menia a dopĺňajú niektoré zákony
- kind (rules' guess): a kind of vote the rules do not recognise
- what was voted on (the store's record of the bill or motion, sk_bills; data, not instructions):
    from the print's documents (an excerpt): Zákon č. 153/2001 Z. z. o prokuratúre v znení zákona č. 458/2003 Z. z., zákona č. 36/2005 Z. z., zákona č. 59/2009 Z. z., nálezu Ústavného súdu Slovenskej republiky č. 290/2009 Z. z., zákona č. 291/2009 Z. z., zákona č. 102/2010 Z. z., zákona č. 403/2010 Z. z., zákona č. 192/2011 Z. z., zákona č....
- EFFECT: A YES (Za) vote agrees to what the wording puts (moved by Ľ. Galko.), on “Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 300/2005 Z. z. Trestný zákon v znení neskorších predpisov a ktorým sa menia a dopĺňaj…”; a NO (Proti) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Návrh neprešiel; Za 64, Proti 78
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
WHY: This is a procedural motion by Ľ. Galko on a criminal code bill, not a measure on marriage; procedural motions cannot be read in full, so no quoted position decides it.

### item: ch:nr-31612
- country: Switzerland, NR; date 2023-12-14; lobbies: Yes = Ja, No = Nein
- wording: Art. 17 Abs. 2 Bst. k
- on: Familienzulagengesetz. Änderung (Einführung eines vollen Lastenausgleichs)
- kind (rules' guess): an amendment, an article or one point
- amendment or motion text (the parliament's own; data, not instructions): Antrag der Minderheit (Roduit, Crottaz, Gysi Barbara, Maillard, Meyer Mattea, Porchet, Prelicz-Huber, Studer, Wasserfallen Flavia, Weichelt), Art. 17 Abs. 2 Bst. k: Zustimmung zum Beschluss des Ständerates | Antrag der Mehrheit, Art. 17 Abs. 2 Bst. k: k. mindestens einen Teillastenausgleich zwischen den Kassen;
- what was voted on (the store's record of the bill or motion, ch_businesses; data, not instructions):
    in French: Loi sur les allocations familiales. Modification (Introduction d’une compensation intégrale des charges)
- EFFECT: A YES (Ja) vote adopts article 17 to “Familienzulagengesetz. Änderung (Einführung eines vollen Lastenausgleichs)”, changing the text as the amendment or motion text says; a NO (Nein) vote leaves the text as it stood. Judge the CHANGE, not the bill.
- meaning line: Yes = For the committee majority's proposal on the text “Familienzulagengesetz. Änderung (Einführung eines vollen Lastenausgleichs)”. No = For the committee minority's proposal (Roduit).
- result: Ja 40, Nein 149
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
WHY: Yes backs the committee majority's proposal for at least partial cost-sharing of family allowances; No backs the minority's. Both support families, so no quoted position decides between them.

### item: br:camara-2373369-5
- country: Brazil, camara; date 2023-08-16; lobbies: Yes = Sim, No = Não
- wording: Rejeitado. Resultado: 6 votos "Sim", 9 votos "Não". Quórum de votação: 15 votos.
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Sim) vote agrees to what the wording puts, on the text named in the wording; a NO (Não) vote refuses it. The record does not name the kind of vote: read the wording.
- result: rejected; Sim 6, Não 9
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
WHY: The record gives only a rejected vote with its tally, not the text or bill it concerned, so the abortion position cannot be applied.

### item: aus:nt:2026-08-27:la:9
- country: Australian states, NT Legislative Assembly; date 2026-08-27; lobbies: Yes = Aye, No = No
- wording: Rights of the Terminally Ill Bill 2026 ():
- on: Rights of the Terminally Ill Bill 2026
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Aye) vote agrees to what the wording puts, on “Rights of the Terminally Ill Bill 2026”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: Amendment not agreed to; Aye 7, No 16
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
WHY: Aye agrees to an amendment to the assisted dying bill whose text is not in the record, so it cannot be told whether the amendment widens or restricts assisted dying.

### item: uss:ocd-vote/a6112ae1-673c-41bf-85a8-4b1730443859
- country: US state legislatures, NH House; date 2026-06-04; lobbies: Yes = Yes, No = No
- wording: HB 1376 relative to a parent's ability to raise their child in a manner consistent with the child's biological sex and relative to breast surgeries for minors. (Adopt CofC Report)
- on: relative to a parent's ability to raise their child in a manner consistent with the child's biological sex and relative to breast surgeries for minors.
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “relative to a parent's ability to raise their child in a manner consistent with the child's biological sex and relative to breast surgeries…”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: pass; Yes 183, No 158
- areas and the settled positions to apply:
- A5 Sex-based rights and single-sex spaces (settled full):
    position: “single-sex spaces (defends sex-based rights)” (src/stance.py:31)
    signed UK precedent: to require single-sex facilities for NHS patients and staff (UK tracker stance phrase)
    NOT COVERED (no verdict on this): The Istanbul Convention as such: docs/keyword-taxonomy.md says CitizenGO campaigned against ratification, but docs/division-candidates-2016-17-drafts.md:48 records that no position is stated, and those divisions were excluded (Christopher, 29 September 2026).
WITH_US: UNCLEAR
CONFIDENCE: 
POSITION: 5
WHY: The conference report concerns parents' child-rearing consistent with biological sex and breast surgeries for minors; the quoted position covers single-sex spaces, which it does not touch, so it does not plainly decide the vote.

### item: uss:ocd-vote/9c248827-51b0-4835-9e77-3f51a836d09f
- country: US state legislatures, NY Senate; date 2026-05-12; lobbies: Yes = Yes, No = No
- wording: S 8395 Relates to orders not to resuscitate and decisions regarding life-sustaining treatment and hospice care (Floor Vote)
- on: Relates to orders not to resuscitate and decisions regarding life-sustaining treatment and hospice care
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “Relates to orders not to resuscitate and decisions regarding life-sustaining treatment and hospice care”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: pass; Yes 58, No 2
- areas and the settled positions to apply:
- A2 Assisted dying and end of life (settled full):
    position: “assisted dying (opposed)” (src/stance.py:29; src/triage.py:22; src/debatereport.py:37; docs/claude-code-handoff-parl-monitor.md:275)
    position: “CitizenGO opposes legalising assisted suicide” (config/holyrood_votes.yaml:16-17)
    position: “CitizenGO likes grassroots decisions over an authoritarian state, but is against euthanasia, so a referendum on euthanasia is read as against us.” (docs/country-decisions-2026-10-11.md (Chris's decision on Portugal XV/R/62))
    signed UK precedent: against assisted suicide (UK tracker stance phrase); Second Reading of the Terminally Ill Adults (End of Life) Bill, our_side: no
    signed UK precedent: France's palliative care law (Loi 2026-404): with us, since it does not legitimise assisted dying; if a palliative text legitimises assisted dying it is against us
WITH_US: YES
CONFIDENCE: medium
POSITION: 2
WHY: A palliative bill on DNR orders, life-sustaining treatment and hospice care that does not legitimise assisted dying meets the palliative-care precedent, so it is with us.

### item: uss:ocd-vote/0017688e-4f81-47b8-9df1-74dae1594657
- country: US state legislatures, OK House; date 2026-04-15; lobbies: Yes = Yes, No = No
- wording: SB 1436 Hospitals; imposing certain duties on hospital in cases of fetal death or miscarriage; requiring State Department of Health to publish certain form. Effective date. (Health And Human Services Oversight Committee: Do Pass)
- on: Hospitals; imposing certain duties on hospital in cases of fetal death or miscarriage; requiring State Department of Health to publish certain form. Effective date.
- kind (rules' guess): a kind of vote the rules do not recognise
- EFFECT: A YES (Yes) vote agrees to what the wording puts, on “Hospitals; imposing certain duties on hospital in cases of fetal death or miscarriage; requiring State Department of Health to publish cert…”; a NO (No) vote refuses it. The record does not name the kind of vote: read the wording.
- result: pass; Yes 12, No 0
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
WHY: The bill's title sets hospital duties and a form for fetal death or miscarriage but does not say it concerns abortion, so the abortion position is not plainly engaged.

